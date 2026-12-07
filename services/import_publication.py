"""services/import_publication.py — v0.51.3

Import d'un paquet de publication (profil classe) : les référentiels conçus
dans l'appli locale arrivent en lecture seule dans l'appli en ligne.

Étapes :
  1. vérification complète du paquet (paquet_publication.verifier : formats,
     empreintes de tous les fichiers et référentiels) — rien n'est importé si
     elle échoue ;
  2. analyse, référentiel par référentiel :
       - « nouveau », « mise à jour » (rapport des changements), « identique »
         (même empreinte : rien à faire) ;
       - « refusé » : référentiel d'origine locale (base partagée avec
         l'atelier) différent du paquet, conflit niveau/version, ou mise à
         jour qui supprimerait une séquence ou une partie déjà commencée ;
       - documents orphelins : associations de documents (progression) dont
         le document disparaît — signalées, jamais supprimées ;
  3. import des référentiels acceptés, chacun dans sa transaction : fichiers
     écrits là où l'appli les lit, structure figée remplacée (tables
     referentiel_*), documents compilés et titres des notions / méthodes dans
     des tables dédiées, journal.

Un référentiel importé porte origine='publication' (table
referentiel_niveaux) ; il ne se modifie que par un nouvel import.
"""

from __future__ import annotations

import io
import json
import uuid
import zipfile
from datetime import date, datetime
from pathlib import Path

from services import format_referentiel as fmt
from services import paquet_publication as pqt


class ImportErreur(Exception):
    def __init__(self, message: str, code: str = "donnees_invalides", erreurs=None):
        super().__init__(message)
        self.code = code
        self.erreurs = erreurs or []


SCHEMA = """
CREATE TABLE IF NOT EXISTS referentiel_docs_publies (
    referentiel_id TEXT NOT NULL,
    ref            TEXT NOT NULL,        -- « type|cible » (PDF compilé)
    type_document  TEXT NOT NULL DEFAULT '',
    seq_code       TEXT NOT NULL DEFAULT '',   -- '' = document annuel
    partie_numero  INTEGER NOT NULL DEFAULT 0,
    libelle        TEXT NOT NULL DEFAULT '',
    nom_fichier    TEXT NOT NULL DEFAULT '',
    chemin         TEXT NOT NULL DEFAULT '',
    mime           TEXT NOT NULL DEFAULT '',
    taille         INTEGER NOT NULL DEFAULT 0,
    sha256         TEXT NOT NULL DEFAULT '',
    ordre          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, ref)
);
CREATE TABLE IF NOT EXISTS referentiel_titres_publies (
    referentiel_id TEXT NOT NULL,
    seq_code       TEXT NOT NULL,
    partie_numero  INTEGER NOT NULL,
    nature         TEXT NOT NULL,        -- 'notion' | 'methode' | 'fiche' (v0.52.4)
    atome_id       TEXT NOT NULL,
    titre          TEXT NOT NULL DEFAULT '',
    ordre          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, seq_code, partie_numero, nature, atome_id)
);
-- v0.52.7 (format 1.3) — exercices marqués (ordinateur, calculatrice) d'une
-- partie, pour le futur tableau de bord (réserver salle info, chariot…).
CREATE TABLE IF NOT EXISTS referentiel_materiel_publie (
    referentiel_id TEXT NOT NULL,
    seq_code       TEXT NOT NULL,
    partie_numero  INTEGER NOT NULL,
    objectif_code  TEXT NOT NULL DEFAULT '',   -- '' = exercice de la partie (R, EA)
    serie          TEXT NOT NULL DEFAULT '',   -- F, A, E, AE, R, EA, TP, AC, AT, EV
    exercice       TEXT NOT NULL,              -- code de l'exercice (« F03 »)
    exercice_seq   TEXT NOT NULL DEFAULT '',   -- séquence de l'exercice
    titre          TEXT NOT NULL DEFAULT '',
    ordinateur     TEXT NOT NULL DEFAULT '',   -- '' | scratch | geogebra | tableur | autre
    calculatrice   TEXT NOT NULL DEFAULT '',   -- '' | autorisee | interdite
    ordre          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, seq_code, partie_numero, objectif_code, exercice_seq, exercice)
);
-- v0.62.0 (format 1.8) — données de progression d'un référentiel publié : évaluations
-- et tests courts des parties, cartes d'automatisme (une ligne par partie de
-- rattachement), dépendances entre parties (services/donnees_progression.py).
CREATE TABLE IF NOT EXISTS referentiel_evaluations_publiees (
    referentiel_id TEXT NOT NULL,
    evaluation_id  TEXT NOT NULL,
    titre          TEXT NOT NULL DEFAULT '',
    type           TEXT NOT NULL DEFAULT 'evaluation',   -- evaluation | test_court
    seq_code       TEXT NOT NULL,
    partie_numero  INTEGER NOT NULL,
    objectifs      TEXT NOT NULL DEFAULT '[]',           -- JSON : ["A1-02", …]
    duree          INTEGER NOT NULL DEFAULT 0,           -- minutes
    ref_a          TEXT NOT NULL DEFAULT '',             -- '' = sujet non publié
    ref_b          TEXT NOT NULL DEFAULT '',
    ref_c          TEXT NOT NULL DEFAULT '',
    ordre          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, evaluation_id)
);
CREATE TABLE IF NOT EXISTS referentiel_cartes_publiees (
    referentiel_id  TEXT NOT NULL,
    carte_id        TEXT NOT NULL,
    seq_code        TEXT NOT NULL,
    partie_numero   INTEGER NOT NULL,
    code            TEXT NOT NULL DEFAULT '',            -- « N11/A3/CA05 »
    titre           TEXT NOT NULL DEFAULT '',
    niveau_creation TEXT NOT NULL DEFAULT '',
    reactivee       INTEGER NOT NULL DEFAULT 0,
    ordre           INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, carte_id, seq_code, partie_numero)
);
CREATE TABLE IF NOT EXISTS referentiel_dependances_publiees (
    referentiel_id   TEXT NOT NULL,
    seq_code         TEXT NOT NULL,                      -- partie qui dépend
    partie_numero    INTEGER NOT NULL,
    requis_seq_code  TEXT NOT NULL,                      -- partie requise
    requis_partie    INTEGER NOT NULL,
    objectif         TEXT NOT NULL DEFAULT '',           -- « A2-03 » ou ''
    objectif_requis  TEXT NOT NULL DEFAULT '',
    commentaire      TEXT NOT NULL DEFAULT '',
    ordre            INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, seq_code, partie_numero, requis_seq_code, requis_partie,
                 objectif, objectif_requis)
);
-- v0.62.2 (format 1.9) — objectifs que le référentiel traite en mise en route (sortis des
-- documents de leur séquence) et tests courts rattachés à un objectif.
CREATE TABLE IF NOT EXISTS referentiel_objectifs_mer_publies (
    referentiel_id TEXT NOT NULL,
    objectif       TEXT NOT NULL,                        -- « A1-03 »
    seq_code       TEXT NOT NULL,
    partie_numero  INTEGER NOT NULL,
    nb_seances     REAL NOT NULL DEFAULT 0,              -- séances de mise en route
    test_court     TEXT NOT NULL DEFAULT '',             -- id d'évaluation, '' sans
    ordre          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, objectif)
);
CREATE TABLE IF NOT EXISTS referentiel_tests_courts_publies (
    referentiel_id TEXT NOT NULL,
    evaluation_id  TEXT NOT NULL,
    objectif       TEXT NOT NULL,                        -- « B1-02 »
    ordre          INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (referentiel_id, evaluation_id)
);
CREATE TABLE IF NOT EXISTS imports_publication (
    id             TEXT PRIMARY KEY,
    importe_le     TEXT NOT NULL,
    nom_paquet     TEXT NOT NULL DEFAULT '',
    referentiel_id TEXT NOT NULL,
    nom            TEXT NOT NULL DEFAULT '',
    empreinte      TEXT NOT NULL DEFAULT '',
    statut         TEXT NOT NULL,        -- nouveau | mise_a_jour | identique | refuse
    rapport        TEXT NOT NULL DEFAULT '{}'
);
"""


def migrer(conn) -> None:
    conn.executescript(SCHEMA)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(referentiel_niveaux)")}
    for nom, decl in (("origine", "TEXT NOT NULL DEFAULT 'locale'"),
                      ("publication_empreinte", "TEXT NOT NULL DEFAULT ''"),
                      ("publication_importe_le", "TEXT NOT NULL DEFAULT ''")):
        if cols and nom not in cols:
            conn.execute(f"ALTER TABLE referentiel_niveaux ADD COLUMN {nom} {decl}")


# ── Lecture du paquet ────────────────────────────────────────────────────────

def _lire(contenu: bytes) -> tuple[dict, dict, zipfile.ZipFile]:
    manifeste, erreurs = pqt.verifier(contenu)
    if erreurs:
        raise ImportErreur("Le paquet est invalide : rien n'a été importé.",
                           "paquet_invalide", erreurs)
    z = zipfile.ZipFile(io.BytesIO(contenu))
    docs = {r["id"]: json.loads(z.read(r["chemin"]).decode("utf-8"))
            for r in manifeste["referentiels"]}
    return manifeste, docs, z


def _documents(doc: dict) -> list[tuple[str, int, dict]]:
    """[(seq_code, partie_numero, document)] ('' / 0 : annuel ou séquence)."""
    out = [("", 0, d) for d in doc["documents_annuels"]]
    for s in doc["sequences"]:
        out += [(s["code"], 0, d) for d in s["documents"]]
        for p in s["parties"]:
            out += [(s["code"], p["numero"], d) for d in p["documents"]]
    return out


# ── Analyse ──────────────────────────────────────────────────────────────────

def _refs_actuelles(conn, rid: str) -> set:
    refs = {r["id"] for r in conn.execute(
        "SELECT id FROM referentiel_fichiers WHERE referentiel_id=?", (rid,))}
    refs |= {r["ref"] for r in conn.execute(
        "SELECT ref FROM referentiel_docs_publies WHERE referentiel_id=?", (rid,))}
    return refs


def _structure_actuelle(conn, rid: str) -> dict:
    seqs = {}
    for s in conn.execute("SELECT code, nom FROM referentiel_sequences WHERE "
                          "referentiel_id=?", (rid,)):
        seqs[s["code"]] = {"nom": s["nom"], "parties": {}}
    for p in conn.execute("SELECT seq_code, numero, nb_seances_R_AE FROM referentiel_parties "
                          "WHERE referentiel_id=?", (rid,)):
        if p["seq_code"] in seqs:
            seqs[p["seq_code"]]["parties"][p["numero"]] = p["nb_seances_R_AE"]
    return seqs


def _analyser_un(conn, data_dir: Path, rid: str, doc: dict, aujourd_hui: date) -> dict:
    from services.referentiel_principal_externe import sequence_commencee
    nom = doc["referentiel"]["nom"]
    res = {"id": rid, "nom": nom, "empreinte": doc["empreinte"], "statut": "",
           "raisons": [], "changements": [], "orphelins": []}
    r = conn.execute("SELECT * FROM referentiel_niveaux WHERE id=?", (rid,)).fetchone()
    autre = conn.execute("SELECT id FROM referentiel_niveaux WHERE niveau=? AND version=? "
                         "AND id<>?", (doc["referentiel"]["niveau"],
                                       doc["referentiel"]["version"], rid)).fetchone()
    if autre is not None:
        res["statut"] = "refuse"
        res["raisons"].append(f"Un autre référentiel ({autre['id']}) a déjà le niveau "
                              f"{doc['referentiel']['niveau']} et la version "
                              f"{doc['referentiel']['version']}.")
        return res
    if r is None:
        res["statut"] = "nouveau"
        nb_s = len(doc["sequences"])
        res["changements"].append(f"{nb_s} séquence(s), "
                                  f"{sum(len(s['parties']) for s in doc['sequences'])} partie(s), "
                                  f"{len(_documents(doc))} document(s).")
        _rapport_donnees(conn, rid, doc, res, nouveau=True)
        return res
    r = dict(r)
    if (r.get("origine") or "locale") != "publication":
        # Base partagée avec l'atelier : le référentiel local est la source.
        try:
            local = fmt.exporter(conn, rid, data_dir, figer=False)["empreinte"]
        except fmt.FormatErreur:
            local = ""
        if local == doc["empreinte"]:
            res["statut"] = "identique"
            res["raisons"].append("Référentiel déjà présent dans cette base (conçu ici), "
                                  "identique au paquet.")
        else:
            res["statut"] = "refuse"
            res["raisons"].append("Référentiel conçu dans cette base (base partagée avec "
                                  "l'atelier) : il n'est pas remplacé par le paquet.")
        return res
    if r.get("publication_empreinte") == doc["empreinte"]:
        res["statut"] = "identique"
        return res
    res["statut"] = "mise_a_jour"
    avant = _structure_actuelle(conn, rid)
    apres = {s["code"]: s for s in doc["sequences"]}
    noms = {d["code"]: d["nom"] for d in doc["structure"]["decoupage"]}
    for code in avant:
        commencee = sequence_commencee(conn, rid, code, aujourd_hui)
        if code not in apres:
            if commencee:
                res["raisons"].append(f"La séquence {code} a commencé : elle ne peut pas "
                                      "être retirée.")
            res["changements"].append(f"Séquence {code} retirée.")
            continue
        nums_avant = set(avant[code]["parties"])
        nums_apres = {p["numero"] for p in apres[code]["parties"]}
        for n in sorted(nums_avant - nums_apres):
            if commencee:
                res["raisons"].append(f"La séquence {code} a commencé : sa partie {n} ne "
                                      "peut pas être retirée.")
            res["changements"].append(f"{code} : partie {n} retirée.")
        for n in sorted(nums_apres - nums_avant):
            res["changements"].append(f"{code} : partie {n} ajoutée.")
        for p in apres[code]["parties"]:
            if p["numero"] in avant[code]["parties"] and \
                    float(avant[code]["parties"][p["numero"]] or 0) != float(p["nb_seances"]):
                res["changements"].append(f"{code} partie {p['numero']} : durée "
                                          f"{_fmt(avant[code]['parties'][p['numero']])} → "
                                          f"{_fmt(p['nb_seances'])} séance(s).")
        if avant[code]["nom"] != noms.get(code, avant[code]["nom"]):
            res["changements"].append(f"{code} renommée : {noms[code]}.")
    for code in apres:
        if code not in avant:
            res["changements"].append(f"Séquence {code} ajoutée ({noms.get(code, '')}).")
    refs_avant = _refs_actuelles(conn, rid)
    refs_apres = {d["ref"] for _, _, d in _documents(doc)}
    nb_plus, nb_moins = len(refs_apres - refs_avant), len(refs_avant - refs_apres)
    if nb_plus or nb_moins:
        res["changements"].append(f"Documents : {nb_plus} ajouté(s), {nb_moins} retiré(s).")
    _rapport_donnees(conn, rid, doc, res, nouveau=False)
    disparus = refs_avant - refs_apres
    if disparus:
        q = "SELECT DISTINCT doc_ref, doc_libelle FROM progression_doc WHERE doc_ref IN (%s)" % \
            ",".join("?" * len(disparus))
        try:
            res["orphelins"] = [f"{x['doc_libelle'] or x['doc_ref']}"
                                for x in conn.execute(q, sorted(disparus)).fetchall()]
        except Exception:
            res["orphelins"] = []
    if res["raisons"]:
        res["statut"] = "refuse"
    return res


# ── v0.62.0 (format 1.8) — données de progression ─────────────────────────

def _compter_donnees(doc: dict) -> dict:
    ev = doc.get("evaluations") or []
    ca = doc.get("cartes") or []
    c = {"evaluations": sum(1 for e in ev if e.get("type") != "test_court"),
         "tests_courts": sum(1 for e in ev if e.get("type") == "test_court"),
         "cartes": len(ca), "reactivees": sum(1 for c in ca if c.get("reactivee")),
         "dependances": len(doc.get("dependances") or [])}
    return _avec_1_9(c, len(doc.get("objectifs_mer") or []),
                     len(doc.get("tests_courts_objectifs") or []))


def _avec_1_9(c: dict, n_mer: int, n_tests: int) -> dict:
    """v0.62.2 (format 1.9) — compteurs des deux blocs nouveaux, seulement quand ils ne
    sont pas nuls (rapport d'un document 1.8 inchangé)."""
    if n_mer:
        c["objectifs_mer"] = n_mer
    if n_tests:
        c["tests_courts_objectifs"] = n_tests
    return c


def _compter_actuel(conn, rid: str) -> dict:
    def n(sql):
        try:
            return conn.execute(sql, (rid,)).fetchone()[0] or 0
        except Exception:
            return 0
    c = {"evaluations": n("SELECT COUNT(*) FROM referentiel_evaluations_publiees WHERE "
                             "referentiel_id=? AND type <> 'test_court'"),
            "tests_courts": n("SELECT COUNT(*) FROM referentiel_evaluations_publiees WHERE "
                              "referentiel_id=? AND type = 'test_court'"),
            "cartes": n("SELECT COUNT(DISTINCT carte_id) FROM referentiel_cartes_publiees WHERE "
                        "referentiel_id=?"),
            "reactivees": n("SELECT COUNT(DISTINCT carte_id) FROM referentiel_cartes_publiees "
                            "WHERE referentiel_id=? AND reactivee=1"),
            "dependances": n("SELECT COUNT(*) FROM referentiel_dependances_publiees WHERE "
                             "referentiel_id=?")}
    return _avec_1_9(c, n("SELECT COUNT(*) FROM referentiel_objectifs_mer_publies WHERE "
                          "referentiel_id=?"),
                     n("SELECT COUNT(*) FROM referentiel_tests_courts_publies WHERE "
                       "referentiel_id=?"))


def _texte_donnees(c: dict) -> str:
    t = (f"{c['evaluations']} évaluation(s), {c['tests_courts']} test(s) court(s), "
         f"{c['cartes']} carte(s) d'automatisme dont {c['reactivees']} réactivée(s), "
         f"{c['dependances']} dépendance(s) entre parties")
    if c.get("objectifs_mer"):                                    # v0.62.2 (format 1.9)
        t += f", {c['objectifs_mer']} objectif(s) traité(s) en mise en route"
    if c.get("tests_courts_objectifs"):
        t += f", {c['tests_courts_objectifs']} test(s) court(s) rattaché(s) à un objectif"
    return t


def _rapport_donnees(conn, rid: str, doc: dict, res: dict, nouveau: bool) -> None:
    """Rapport d'import : données de progression reçues (format 1.8) et mode de mise en
    route. Un document sans les blocs (1.7) ne dit rien de plus qu'avant."""
    apres = _compter_donnees(doc)
    res["donnees_progression"] = apres
    mer = (doc["referentiel"].get("mise_en_route") or {}).get("mode", "")
    avant = None if nouveau else _compter_actuel(conn, rid)
    if any(apres.values()):
        if avant is None or not any(avant.values()):
            res["changements"].append("Données de progression : " + _texte_donnees(apres) + ".")
        elif avant != apres:
            res["changements"].append("Données de progression : " + _texte_donnees(avant)
                                      + " → " + _texte_donnees(apres) + ".")
        if doc["referentiel"].get("type") == "principal":
            from services.mise_en_route_referentiel import libelle
            res["changements"].append("Mise en route du référentiel : "
                                      + (libelle(mer, (doc["referentiel"].get("mise_en_route")
                                                       or {}).get("mer", ""))
                                         if mer else "non renseignée") + ".")
    elif avant and any(avant.values()):
        res["changements"].append("Données de progression retirées (publication sans "
                                  "évaluations, cartes ni dépendances).")


def _appliquer_donnees_progression(conn, rid: str, doc: dict) -> None:
    """v0.62.0 — Blocs `evaluations`, `cartes`, `dependances` (absents : rien)."""
    def num(code: str) -> tuple[str, int]:
        seq, _, p = code.rpartition("-P")
        return seq, int(p)
    for i, e in enumerate(doc.get("evaluations") or []):
        seq, p = num(e["partie"])
        sj = e.get("sujets") or {}
        conn.execute(
            "INSERT OR REPLACE INTO referentiel_evaluations_publiees (referentiel_id, "
            "evaluation_id, titre, type, seq_code, partie_numero, objectifs, duree, ref_a, "
            "ref_b, ref_c, ordre) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, e["id"], e.get("titre") or "", e.get("type") or "evaluation", seq, p,
             json.dumps(e.get("objectifs") or [], ensure_ascii=False), int(e.get("duree") or 0),
             sj.get("A") or "", sj.get("B") or "", sj.get("C") or "", i))
    for i, c in enumerate(doc.get("cartes") or []):
        for code in c.get("parties") or []:
            seq, p = num(code)
            conn.execute(
                "INSERT OR IGNORE INTO referentiel_cartes_publiees (referentiel_id, carte_id, "
                "seq_code, partie_numero, code, titre, niveau_creation, reactivee, ordre) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (rid, c["id"], seq, p, c.get("code") or "", c.get("titre") or "",
                 c.get("niveau_creation") or "", int(bool(c.get("reactivee"))), i))
    for i, m in enumerate(doc.get("objectifs_mer") or []):        # v0.62.2 (format 1.9)
        seq, p = num(m["partie"])
        conn.execute(
            "INSERT OR REPLACE INTO referentiel_objectifs_mer_publies (referentiel_id, objectif, "
            "seq_code, partie_numero, nb_seances, test_court, ordre) VALUES (?,?,?,?,?,?,?)",
            (rid, m["objectif"], seq, p, float(m.get("nb_seances") or 0),
             m.get("test_court") or "", i))
    for i, t in enumerate(doc.get("tests_courts_objectifs") or []):
        conn.execute(
            "INSERT OR REPLACE INTO referentiel_tests_courts_publies (referentiel_id, "
            "evaluation_id, objectif, ordre) VALUES (?,?,?,?)",
            (rid, t["evaluation"], t["objectif"], i))
    for i, d in enumerate(doc.get("dependances") or []):
        seq, p = num(d["partie"])
        rseq, rp = num(d["requiert"])
        conn.execute(
            "INSERT OR IGNORE INTO referentiel_dependances_publiees (referentiel_id, seq_code, "
            "partie_numero, requis_seq_code, requis_partie, objectif, objectif_requis, "
            "commentaire, ordre) VALUES (?,?,?,?,?,?,?,?,?)",
            (rid, seq, p, rseq, rp, d.get("objectif") or "", d.get("objectif_requis") or "",
             d.get("commentaire") or "", i))


def donnees_progression(conn, referentiel_id: str) -> dict:
    """v0.62.0 — Lecture simple côté classe : par partie du référentiel publié, ses
    évaluations (et tests courts), ses cartes, les parties qu'elle suppose et celles qui la
    supposent. {referentiel, mise_en_route, totaux, parties: […]} ; ImportErreur si le
    référentiel n'est pas présent."""
    migrer(conn)
    r = conn.execute("SELECT * FROM referentiel_niveaux WHERE id=?", (referentiel_id,)).fetchone()
    if r is None:
        raise ImportErreur(f"Référentiel introuvable : {referentiel_id}", "introuvable")
    from services.referentiel_principal_externe import nom_calcule
    from services import mise_en_route_referentiel as _mer
    mer = _mer.lire(conn, referentiel_id)
    libelles = {(x[0], int(x[1])): x[2] or "" for x in conn.execute(
        "SELECT seq_code, numero, COALESCE(libelle, '') FROM referentiel_parties WHERE "
        "referentiel_id=?", (referentiel_id,))}
    noms_seq = {x[0]: x[1] or "" for x in conn.execute(
        "SELECT code, nom FROM referentiel_sequences WHERE referentiel_id=?", (referentiel_id,))}
    ordre = [(x[0], int(x[1])) for x in conn.execute(
        "SELECT p.seq_code, p.numero FROM referentiel_parties p LEFT JOIN referentiel_sequences s "
        "ON s.referentiel_id = p.referentiel_id AND s.code = p.seq_code WHERE p.referentiel_id=? "
        "ORDER BY s.numero, p.seq_code, p.numero", (referentiel_id,))]
    parties = {k: {"code": f"{k[0]}-P{k[1]}", "sequence": k[0], "numero": k[1],
                   "sequence_nom": noms_seq.get(k[0], ""), "libelle": libelles.get(k, ""),
                   "evaluations": [], "cartes": [], "suppose": [], "suppose_par": []}
               for k in ordre}

    def partie(seq, num):
        k = (seq, int(num))
        if k not in parties:
            parties[k] = {"code": f"{seq}-P{num}", "sequence": seq, "numero": int(num),
                          "sequence_nom": noms_seq.get(seq, ""), "libelle": "",
                          "evaluations": [], "cartes": [], "suppose": [], "suppose_par": []}
            ordre.append(k)
        return parties[k]
    for e in conn.execute("SELECT * FROM referentiel_evaluations_publiees WHERE referentiel_id=? "
                          "ORDER BY ordre", (referentiel_id,)).fetchall():
        partie(e["seq_code"], e["partie_numero"])["evaluations"].append({
            "id": e["evaluation_id"], "titre": e["titre"], "type": e["type"],
            "objectifs": json.loads(e["objectifs"] or "[]"), "duree": e["duree"],
            "sujets": {k: v for k, v in (("A", e["ref_a"]), ("B", e["ref_b"]),
                                         ("C", e["ref_c"])) if v}})
    for c in conn.execute("SELECT * FROM referentiel_cartes_publiees WHERE referentiel_id=? "
                          "ORDER BY ordre, seq_code, partie_numero", (referentiel_id,)).fetchall():
        partie(c["seq_code"], c["partie_numero"])["cartes"].append({
            "id": c["carte_id"], "code": c["code"], "titre": c["titre"],
            "niveau_creation": c["niveau_creation"], "reactivee": bool(c["reactivee"])})
    for d in conn.execute("SELECT * FROM referentiel_dependances_publiees WHERE "
                          "referentiel_id=? ORDER BY ordre", (referentiel_id,)).fetchall():
        lien = {"objectif": d["objectif"], "objectif_requis": d["objectif_requis"],
                "commentaire": d["commentaire"]}
        partie(d["seq_code"], d["partie_numero"])["suppose"].append(
            {"partie": f"{d['requis_seq_code']}-P{d['requis_partie']}", **lien})
        partie(d["requis_seq_code"], d["requis_partie"])["suppose_par"].append(
            {"partie": f"{d['seq_code']}-P{d['partie_numero']}", **lien})
    liste = [parties[k] for k in ordre]
    # v0.62.2 (format 1.9) — objectifs traités en MER, tests courts par objectif.
    objectifs_mer = [{"objectif": m["objectif"], "partie": f"{m['seq_code']}-P{m['partie_numero']}",
                      "nb_seances": m["nb_seances"], "test_court": m["test_court"] or None}
                     for m in conn.execute("SELECT * FROM referentiel_objectifs_mer_publies "
                                           "WHERE referentiel_id=? ORDER BY ordre",
                                           (referentiel_id,)).fetchall()]
    tests = {t["evaluation_id"]: t["objectif"] for t in conn.execute(
        "SELECT * FROM referentiel_tests_courts_publies WHERE referentiel_id=? ORDER BY ordre",
        (referentiel_id,)).fetchall()}
    return {"referentiel": {"id": referentiel_id, "nom": nom_calcule(dict(r)),
                            "niveau": r["niveau"], "type": r["type_ref"] or "principal"},
            "mise_en_route": mer, "totaux": _compter_actuel(conn, referentiel_id),
            "parties": liste, "objectifs_mer": objectifs_mer,
            "tests_courts_objectifs": tests}


def _fmt(v) -> str:
    f = float(v or 0)
    return str(int(f)) if f.is_integer() else str(f)


def analyser(conn, data_dir: Path, contenu: bytes,
             aujourd_hui: date | None = None) -> dict:
    migrer(conn)
    manifeste, docs, z = _lire(contenu)
    z.close()
    aujourd_hui = aujourd_hui or date.today()
    from services import echanges as ech
    return {"echange": ech.controler(conn, "paquet", manifeste.get("echange")),   # v0.51.7
            "paquet": {"nom": manifeste.get("nom", ""), "cree_le": manifeste.get("cree_le", ""),
                       "cree_par": manifeste.get("cree_par", ""),
                       "nb_fichiers": len(manifeste.get("fichiers", [])),
                       "rapport": manifeste.get("rapport", {})},
            "referentiels": [_analyser_un(conn, data_dir, rid, doc, aujourd_hui)
                             for rid, doc in docs.items()]}


# ── Import ───────────────────────────────────────────────────────────────────

def _nom_sur(nom: str) -> str:
    return (nom or "document").strip().replace("/", "_").replace("\\", "_")


def _appliquer(conn, data_dir: Path, rid: str, doc: dict, z: zipfile.ZipFile,
               chemins: dict, maintenant: str) -> None:
    ref = doc["referentiel"]
    st = doc["structure"]
    data_dir = Path(data_dir)
    # Fichiers d'abord (si l'écriture échoue, la base n'est pas touchée).
    fichiers_ext, docs_compiles = [], []
    for seq, partie, d in _documents(doc):
        f = d["fichier"]
        contenu = z.read(chemins[f["sha256"]])
        if d["origine"] == "fichier":
            rel = f"referentiels_fichiers/{rid}/{d['ref']}_{_nom_sur(f['nom'])}"
            fichiers_ext.append((seq, partie, d, rel))
        else:
            rel = f"referentiels/{rid}/_verrouille/pdfs/{_nom_sur(f['nom'])}"
            docs_compiles.append((seq, partie, d, rel))
        cible = data_dir / rel
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_bytes(contenu)
    # Structure figée : remplacée en entier pour ce référentiel.
    for t in ("referentiel_objectifs", "referentiel_parties", "referentiel_sequences",
              "referentiel_themes", "referentiel_fichiers", "referentiel_docs_publies",
              "referentiel_titres_publies", "referentiel_materiel_publie",
              "referentiel_evaluations_publiees", "referentiel_cartes_publiees",
              "referentiel_dependances_publiees", "referentiel_objectifs_mer_publies",
              "referentiel_tests_courts_publies"):
        conn.execute(f"DELETE FROM {t} WHERE referentiel_id=?", (rid,))
    existe = conn.execute("SELECT 1 FROM referentiel_niveaux WHERE id=?", (rid,)).fetchone()
    valeurs = (ref["niveau"], ref["version"], ref["description"], ref["etat"], ref["source"],
               ref["type"], ref["annee"] if ref["source"] == "externe" else "",
               ref.get("mode_seances") or "par_objectif", doc["empreinte"], maintenant)
    if existe:
        conn.execute("UPDATE referentiel_niveaux SET niveau=?, version=?, description=?, "
                     "etat=?, source=?, type_ref=?, annee=?, mode_seances=?, "
                     "origine='publication', publication_empreinte=?, "
                     "publication_importe_le=? WHERE id=?", valeurs + (rid,))
    else:
        conn.execute("INSERT INTO referentiel_niveaux (niveau, version, description, etat, "
                     "source, type_ref, annee, mode_seances, origine, publication_empreinte, "
                     "publication_importe_le, id) VALUES (?,?,?,?,?,?,?,?,'publication',?,?,?)",
                     valeurs + (rid,))
    # v0.52.1 — gabarit de documents (format 1.1) ; absent (1.0) → cycle4.
    from services import gabarits_documents as _gd
    if "gabarit_documents" in {r[1] for r in conn.execute(
            "PRAGMA table_info(referentiel_niveaux)")}:
        conn.execute("UPDATE referentiel_niveaux SET gabarit_documents=? WHERE id=?",
                     (_gd.normaliser(ref.get("gabarit_documents")), rid))
    # v0.60.1 (D18d, format 1.7) — mode de mise en route du principal ;
    # absent → non renseigné.
    from services import mise_en_route_referentiel as _mer
    _mer.migrer(conn)
    mer = ref.get("mise_en_route") or {}
    # v0.62.3 (MU2) — `progression` (nom d'échange) rangé `objectifs_mer`.
    conn.execute("UPDATE referentiel_niveaux SET mise_en_route=?, mer_referentiel=? WHERE id=?",
                 (_mer.normaliser_mode(mer.get("mode") or ""), mer.get("mer") or "", rid))
    for t in st["themes"]:
        conn.execute("INSERT INTO referentiel_themes (referentiel_id, code, nom, couleur, "
                     "ordre) VALUES (?,?,?,?,?)",
                     (rid, t["code"], t["nom"], t["couleur"], int(t.get("ordre") or 0)))
    for s in st["decoupage"]:
        conn.execute("INSERT INTO referentiel_sequences (referentiel_id, code, numero, nom, "
                     "theme_code) VALUES (?,?,?,?,?)",
                     (rid, s["code"], s["numero"], s["nom"], s["theme"]))
    for s in doc["sequences"]:
        for p in s["parties"]:
            conn.execute("INSERT INTO referentiel_parties (referentiel_id, seq_code, numero, "
                         "nb_seances_R_AE, libelle) VALUES (?,?,?,?,?)",
                         (rid, s["code"], p["numero"], p["nb_seances"], p["libelle"]))
            for o in p["objectifs"]:
                c = o["criteres"]
                conn.execute(
                    "INSERT INTO referentiel_objectifs (referentiel_id, seq_code, code, nom, "
                    "fin_cycle, critere_f, critere_a, critere_e, partie_numero, nb_seances, "
                    "type_obj) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (rid, s["code"], o["code"], o["nom"], int(o["fin_cycle"]), c["F"], c["A"],
                     c["E"], p["numero"], o["nb_seances"], o["type"]))
            # v0.52.4 (format 1.2) — fiches de cours de la partie (modèle
            # « Fiches de cours par objectif ») : nature 'fiche'.
            for nature, liste in (("notion", p["notions"]), ("methode", p["methodes"]),
                                  ("fiche", p.get("fiches") or [])):
                for i, a in enumerate(liste):
                    conn.execute(
                        "INSERT OR IGNORE INTO referentiel_titres_publies (referentiel_id, "
                        "seq_code, partie_numero, nature, atome_id, titre, ordre) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (rid, s["code"], p["numero"], nature, a["id"], a["titre"], i))
            # v0.52.7 (format 1.3) — exercices marqués de la partie ;
            # v0.52.8 (T1) : un travail personnel (publication v0.52.7) n'est
            # pas du matériel à réserver.
            from services.marqueurs_exercices import hors_materiel
            for i, m in enumerate(x for x in (p.get("materiel") or [])
                                  if not hors_materiel(x.get("serie"), x.get("exercice"))):
                conn.execute(
                    "INSERT OR IGNORE INTO referentiel_materiel_publie (referentiel_id, "
                    "seq_code, partie_numero, objectif_code, serie, exercice, exercice_seq, "
                    "titre, ordinateur, calculatrice, ordre) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (rid, s["code"], p["numero"], m["objectif"], m["serie"], m["exercice"],
                     m["sequence"], m["titre"], m["ordinateur"], m["calculatrice"], i))
    _appliquer_donnees_progression(conn, rid, doc)
    for t in doc["types_documents"]:
        conn.execute("INSERT INTO types_documents (id, libelle, ordre, actif) VALUES "
                     "(?, ?, (SELECT COALESCE(MAX(ordre), 0) + 10 FROM types_documents), 1) "
                     "ON CONFLICT(id) DO UPDATE SET libelle=excluded.libelle", (t["id"], t["libelle"]))
    for i, (seq, partie, d, rel) in enumerate(fichiers_ext):
        f, pl = d["fichier"], d.get("placement") or {}
        delai = pl.get("delai") or {}
        conn.execute(
            "INSERT INTO referentiel_fichiers (id, referentiel_id, seq_code, partie_numero, "
            "nom_fichier, chemin, mime, taille, ordre, type_id, seance_n, retour, "
            "delai_type, delai_n) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (d["ref"], rid, seq, partie, f["nom"], rel, f["mime"], f["taille"], (i + 1) * 10,
             d.get("type") or "", int(pl.get("seance") or 0), pl.get("retour") or "",
             delai.get("type") or "", int(delai.get("n") or 1)))
    for i, (seq, partie, d, rel) in enumerate(docs_compiles):
        f = d["fichier"]
        conn.execute(
            "INSERT INTO referentiel_docs_publies (referentiel_id, ref, type_document, seq_code, "
            "partie_numero, libelle, nom_fichier, chemin, mime, taille, sha256, ordre) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (rid, d["ref"], d.get("type") or "", seq, partie, d["libelle"], f["nom"], rel,
             f.get("mime") or "", f["taille"], f["sha256"], i))
    # Fichiers d'un import précédent qui ne servent plus.
    gardes = {rel for *_, rel in fichiers_ext}
    dossier = data_dir / "referentiels_fichiers" / rid
    if dossier.is_dir():
        for p in dossier.iterdir():
            if p.is_file() and f"referentiels_fichiers/{rid}/{p.name}" not in gardes:
                p.unlink()


def importer(conn_fabrique, data_dir: Path, contenu: bytes,
             aujourd_hui: date | None = None) -> dict:
    """Importe les référentiels acceptés du paquet. `conn_fabrique` : appelable
    qui ouvre une connexion transactionnelle (store._conn) ; un référentiel =
    une transaction. Retourne l'analyse complétée (statut final, erreurs)."""
    from services import echanges as ech
    with conn_fabrique() as conn:
        migrer(conn)
        manifeste, docs, z = _lire(contenu)
        # v0.51.7 — Séquence des envois : n° attendu seulement.
        controle = ech.controler(conn, "paquet", manifeste.get("echange"))
        if controle["statut"] not in ech.ACCEPTES:
            z.close()
            raise ImportErreur(controle["message"], "sequence", [controle["message"]])
        analyse = {"echange": controle, "paquet": {"nom": manifeste.get("nom", ""),
                              "cree_le": manifeste.get("cree_le", "")},
                   "referentiels": [_analyser_un(conn, data_dir, rid, doc,
                                                 aujourd_hui or date.today())
                                    for rid, doc in docs.items()]}
    chemins = {f["sha256"]: f["chemin"] for f in manifeste["fichiers"]}
    maintenant = datetime.now().astimezone().isoformat(timespec="seconds")
    with z:
        for res in analyse["referentiels"]:
            rid = res["id"]
            res["importe"] = False
            if res["statut"] in ("nouveau", "mise_a_jour"):
                try:
                    with conn_fabrique() as conn:
                        _appliquer(conn, data_dir, rid, docs[rid], z, chemins, maintenant)
                    res["importe"] = True
                except Exception as e:                       # pragma: no cover
                    res["statut"] = "refuse"
                    res["raisons"].append(f"Échec de l'import : {e}")
            with conn_fabrique() as conn:
                conn.execute(
                    "INSERT INTO imports_publication (id, importe_le, nom_paquet, "
                    "referentiel_id, nom, empreinte, statut, rapport) VALUES (?,?,?,?,?,?,?,?)",
                    ("imp_" + uuid.uuid4().hex[:10], maintenant, analyse["paquet"]["nom"], rid,
                     res["nom"], res["empreinte"], res["statut"],
                     json.dumps({k: res[k] for k in ("raisons", "changements", "orphelins")},
                                ensure_ascii=False)))
    with conn_fabrique() as conn:
        ech.enregistrer_reception(conn, "paquet", manifeste.get("echange"),
                                  analyse["paquet"]["nom"])
        # v0.51.8 — L'accusé du paquet acquitte les retours d'usage reçus par l'atelier.
        if controle["statut"] == "attendu":
            analyse["usages_acquittes"] = ech.acquitter(
                conn, data_dir, "usage", (manifeste.get("echange") or {}).get("accuse"))
    return analyse


def journal(conn, limite: int = 30) -> list[dict]:
    migrer(conn)
    return [{**dict(r), "rapport": json.loads(r["rapport"] or "{}")}
            for r in conn.execute("SELECT * FROM imports_publication ORDER BY importe_le DESC, "
                                  "rowid DESC LIMIT ?", (limite,)).fetchall()]


def importes(conn) -> list[dict]:
    """Référentiels présents issus d'une publication."""
    migrer(conn)
    from services.referentiel_principal_externe import nom_calcule
    return [{"id": r["id"], "nom": nom_calcule(dict(r)), "niveau": r["niveau"],
             "type": r["type_ref"], "source": r["source"], "etat": r["etat"],
             "empreinte": r["publication_empreinte"], "importe_le": r["publication_importe_le"]}
            for r in conn.execute("SELECT * FROM referentiel_niveaux WHERE origine='publication' "
                                  "ORDER BY niveau, annee, version").fetchall()]


def materiel_publie(conn, referentiel_id: str, seq_code: str | None = None,
                    partie_numero: int | None = None) -> list[dict]:
    """v0.52.7 — Exercices marqués (ordinateur, calculatrice) d'un
    référentiel publié, pour le futur tableau de bord de la progression :
    filtrables par séquence et partie, dans l'ordre de la publication.
    v0.52.8 (T1) : sans les travaux personnels (lignes TP déjà stockées par
    la v0.52.7)."""
    sql = ("SELECT * FROM referentiel_materiel_publie WHERE referentiel_id=? "
           "AND serie <> 'TP' AND exercice NOT LIKE 'TP%'")
    args: list = [referentiel_id]
    if seq_code is not None:
        sql += " AND seq_code=?"
        args.append(seq_code)
    if partie_numero is not None:
        sql += " AND partie_numero=?"
        args.append(int(partie_numero))
    try:
        rows = conn.execute(sql + " ORDER BY seq_code, partie_numero, ordre", args).fetchall()
    except Exception:                    # table absente (base atelier non migrée)
        return []
    return [dict(r) for r in rows]
