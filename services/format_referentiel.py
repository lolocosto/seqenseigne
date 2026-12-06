"""services/format_referentiel.py — v0.51.1

Format d'échange JSON d'un référentiel : `seqenseigne.referentiel` v1.
Description complète : doc/format_referentiel.md ; schéma :
schemas/referentiel-1.json.

Un fichier par référentiel (interne ou externe, principal ou MER), qui se
suffit à lui-même : il décrit la structure qu'il utilise (cycle, niveau,
thèmes, découpage en séquences du niveau), puis le détail des séquences
(parties, objectifs, titres des notions et méthodes, documents).

Règles :
  - identifiants stables = clés déjà utilisées par l'appli (id du
    référentiel, code de séquence, numéro de partie, code d'objectif, `ref`
    des documents : id de fichier externe, ou « type|cible » pour un PDF
    compilé) ;
  - textes en texte lisible (sans LaTeX) ; la source LaTeX est ajoutée dans
    un champ `…_latex` seulement quand elle diffère ;
  - le contenu des fichiers n'est pas dans le JSON (nom, taille, sha256) ;
  - `empreinte` : sha256 du contenu canonique, hors métadonnées d'export et
    hors état — deux publications identiques ont la même empreinte ;
  - un référentiel interne verrouillé (ou utilisé) est publié une fois pour
    toutes : la première publication est conservée dans
    data/referentiels/<id>/_publication/referentiel.json et resservie à
    l'identique (seul l'état est mis à jour).

Seuls les référentiels de la structure figée (table referentiel_niveaux) sont
exportables (l'ancien modèle de MER est retiré en v0.51.11).
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from services.texte_latex import vers_texte

FORMAT = "seqenseigne.referentiel"
FORMAT_VERSION = "1.9"   # v0.52.1 : + referentiel.gabarit_documents (facultatif)
#                          v0.52.4 : + partie.fiches (modèle « Fiches de cours »)
#                          v0.52.7 : + partie.materiel (exercices marqués)
#                          v0.54.0 : documents compilés rattachés à une partie
#                                    (référentiel interne de mises en route)
#                          v0.55.0 : + partie.carte_mentale (facultatif)
#                          v0.56.0 : + partie.facultatifs (exercices de mention F)
#                          v0.60.1 : + referentiel.mise_en_route (facultatif, D18)
#                          v0.62.0 : + evaluations, cartes, dependances (facultatifs,
#                                    services/donnees_progression.py)
#                          v0.62.2 : + objectifs_mer, tests_courts_objectifs (facultatifs,
#                                    objectifs traités en mise en route)
FORMAT_VERSION_DONNEES_PROGRESSION = "1.8"
FORMAT_VERSION_MISE_EN_ROUTE = "1.7"
FORMAT_VERSION_FACULTATIFS = "1.6"
FORMAT_VERSION_CARTES = "1.5"
FORMAT_VERSION_DOCS_PARTIE = "1.4"
FORMAT_VERSION_MATERIEL = "1.3"
FORMAT_VERSION_FICHES = "1.2"
# v0.52.4 (F2) — Un document ne déclare que la version dont il a besoin : un
# référentiel « Notions et méthodes » (gabarit cycle4) n'a pas de `fiches` et
# reste en 1.1, à l'identique (même empreinte) ; « Fiches de cours par
# objectif » passe en 1.2.
FORMAT_VERSION_SANS_FICHES = "1.1"
VERSION_APPLI = "0.51.2"
# v0.51.2 — Publications figées produites par un exporteur corrigé depuis
# (accents LaTeX non convertis, type des objectifs internes) : régénérées au
# prochain export (aucune n'a encore été importée côté classe).
EXPORTEURS_PERIMES = ("seqenseigne 0.51.1 ",)

ETATS_FIGES = ("verrouille", "utilise")
_NIVEAUX_DEFAUT = {"N07": ("CM1", "cours moyen 1re année"),
                   "N08": ("CM2", "cours moyen 2e année"),
                   "N09": ("6e", "sixième"), "N10": ("5e", "cinquième"),
                   "N11": ("4e", "quatrième"), "N12": ("3e", "troisième")}
_ANNEE_DANS_CYCLE = {"anneeun": 1, "anneedeux": 2, "anneetrois": 3}

_LIBELLES_COMPILES = {
    "livret_sequence": "Livret de séquence",
    "livret_cours": "Livret de cours",
    "livret_fiches": "Livret de fiches",
    "livret_plans": "Livret de plans de travail",
    "livret_corriges": "Livret de corrigés",
    "livret_exercices": "Livret d'exercices",
    "livret_cartes_planches": "Planches de cartes d'automatisme",
    "livret_cartes_recap": "Récap des cartes d'automatisme",
    "evaluation": "Évaluation",
}


def _libelle_gabarit(type_doc: str) -> str:
    """v0.52.2 — Libellé d'un type du gabarit 6e (catalogue)."""
    from services.gabarits_documents import type_document
    t = type_document(type_doc)
    return t.libelle if t is not None else type_doc


class FormatErreur(Exception):
    def __init__(self, message: str, code: str = "donnees_invalides"):
        super().__init__(message)
        self.code = code


# ── Textes ───────────────────────────────────────────────────────────────────

def _texte(cible: dict, cle: str, valeur) -> None:
    """cible[cle] = texte lisible ; cible[cle_latex] = source si différente."""
    src = valeur or ""
    txt = vers_texte(src)
    cible[cle] = txt
    if re.sub(r"\s+", " ", src).strip() != txt:
        cible[cle + "_latex"] = src


def _nombre(v):
    if v is None:
        return 0
    f = float(v)
    return int(f) if f.is_integer() else f


# ── Empreintes ───────────────────────────────────────────────────────────────

def _canonique(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def _sha(obj) -> str:
    return "sha256:" + hashlib.sha256(_canonique(obj)).hexdigest()


def empreinte(doc: dict) -> str:
    """Empreinte du contenu : hors métadonnées d'export, hors état."""
    d = copy.deepcopy(doc)
    for k in ("exporte_le", "exporte_par", "empreinte", "publication_figee"):
        d.pop(k, None)
    d.get("referentiel", {}).pop("etat", None)
    return _sha(d)


def empreinte_structure(structure: dict) -> str:
    d = {k: v for k, v in structure.items() if k != "empreinte"}
    return _sha(d)


def sha256_fichier(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 16), b""):
            h.update(bloc)
    return h.hexdigest()


# ── Lecture de la base ───────────────────────────────────────────────────────

def _ref(conn, rid: str) -> dict:
    r = conn.execute("SELECT * FROM referentiel_niveaux WHERE id=?", (rid,)).fetchone()
    if r is None:
        raise FormatErreur(f"Référentiel introuvable : {rid}", "introuvable")
    return dict(r)


def _table_existe(conn, nom: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (nom,)).fetchone() is not None


def _colonnes(conn, table: str) -> set:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def _annee(ref: dict) -> str:
    if (ref.get("source") or "interne") == "externe" and ref.get("annee"):
        return ref["annee"]
    try:
        y = int(str(ref.get("version") or "")[:4])
        return f"{y}-{y + 1}"
    except ValueError:
        return ref.get("annee") or ""


def _structure(conn, ref: dict) -> dict:
    rid, niveau = ref["id"], ref["niveau"]
    niv = None
    if _table_existe(conn, "param_niveaux"):
        niv = conn.execute("SELECT * FROM param_niveaux WHERE code=?", (niveau,)).fetchone()
    court, long_ = _NIVEAUX_DEFAUT.get(niveau, (niveau, ""))
    cycle_code = niv["cycle_code"] if niv else ""
    cycle_nom = ""
    if cycle_code and _table_existe(conn, "cycles"):
        c = conn.execute("SELECT nom FROM cycles WHERE code=?", (cycle_code,)).fetchone()
        cycle_nom = c["nom"] if c else ""
    niveau_bloc = {"code": niveau,
                   "nom_court": (niv["nom_court"] if niv else court) or court,
                   "nom_long": (niv["nom_long"] if niv else long_) or long_}
    if niv and niv["annee_dans_cycle"] in _ANNEE_DANS_CYCLE:
        niveau_bloc["annee_dans_cycle"] = _ANNEE_DANS_CYCLE[niv["annee_dans_cycle"]]
    themes = []
    for i, t in enumerate(conn.execute(
            "SELECT * FROM referentiel_themes WHERE referentiel_id=? ORDER BY "
            + ("ordre, code" if "ordre" in _colonnes(conn, "referentiel_themes") else "code"),
            (rid,)).fetchall(), start=1):
        th = {"code": t["code"]}
        _texte(th, "nom", t["nom"])
        th["couleur"] = t["couleur"] or ""
        th["ordre"] = i
        themes.append(th)
    decoupage = []
    for s in conn.execute("SELECT * FROM referentiel_sequences WHERE referentiel_id=? "
                          "ORDER BY numero, code", (rid,)).fetchall():
        d = {"code": s["code"], "numero": int(s["numero"])}
        _texte(d, "nom", s["nom"])
        d["theme"] = s["theme_code"] or None
        decoupage.append(d)
    st = {"cycle": {"code": cycle_code, "nom": cycle_nom} if cycle_code else None,
          "niveau": niveau_bloc, "themes": themes, "decoupage": decoupage}
    st["empreinte"] = empreinte_structure(st)
    return st


def _notions_methodes(conn, niveau: str, seq: str, numero: int,
                      modele_fiches: bool = False,
                      fusion: bool = False) -> tuple[list, list, list]:
    """Titres des notions et méthodes rattachées aux objectifs de la partie
    (mêmes règles que la synthèse Pronote). Vide pour un référentiel externe.

    v0.52.4 (M4) — Modèle « Fiches de cours par objectif » : la partie
    « cours » est faite des fiches de cours (troisième liste) ; notions et
    méthodes sont vides."""
    if not (_table_existe(conn, "objectifs") and _table_existe(conn, "sequence_parties")):
        return [], [], []
    from services.synthese_seance import _fiches_des_objectifs, candidats
    if modele_fiches:
        ids = [r[0] for r in conn.execute(
            "SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id=o.partie_id "
            "JOIN sequences_par_niveau s ON s.id=p.sequence_par_niveau_id "
            "WHERE s.niveau=? AND s.sequence_code=? AND p.numero=? ORDER BY o.code",
            (niveau, seq, numero)).fetchall()]
        fiches = [{"id": f["id"], "titre": f["titre"]} for f in _fiches_des_objectifs(conn, ids)]
        # v0.54.0 — mise en route : la « version complète » d'une fiche de
        # cours (MR4) est la même fiche, pas une fiche de plus.
        from services.mises_en_route_6e import SUFFIXE_COMPLETE, est_sequence_mer
        if est_sequence_mer(seq):
            fiches = [f for f in fiches
                      if not (f["titre"] or "").endswith(SUFFIXE_COMPLETE.strip())]
        return [], [], fiches
    try:
        c = candidats(conn, niveau, seq, numero, numero)
    except Exception:
        return [], [], []
    notions = [{"id": n["id"], "titre": n["titre"]} for n in c.get("notions", [])]
    methodes = [{"id": m["id"], "titre": m["titre"]} for m in c.get("methodes", [])]
    if fusion:
        # v0.62.2 (MF5) — « méthode = objectif » (référentiel 2027-2028 et suivants) : les
        # méthodes de la partie sont les fiches de cours de ses objectifs.
        ids = [r[0] for r in conn.execute(
            "SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id=o.partie_id "
            "JOIN sequences_par_niveau s ON s.id=p.sequence_par_niveau_id "
            "WHERE s.niveau=? AND s.sequence_code=? AND p.numero=? ORDER BY o.code",
            (niveau, seq, numero)).fetchall()]
        methodes = [{"id": f["id"], "titre": f["titre"]}
                    for f in _fiches_des_objectifs(conn, ids)]
    return notions, methodes, []


def _carte_mentale(conn, niveau: str, seq: str, numero: int) -> dict | None:
    """v0.55.0 (format 1.5) — {id, titre} de la carte mentale de la partie
    (comme les fiches : la source LaTeX reste dans l'atelier), None sans carte."""
    from services.cartes_mentales import cartes_de_sequence
    try:
        c = cartes_de_sequence(conn, niveau, seq).get(numero)
    except Exception:
        return None
    if not c:
        return None
    d = {"id": c["id"]}
    _texte(d, "titre", c.get("titre") or "")
    return d


_ORDRE_SERIES = ("R", "EA", "AE", "F", "A", "E", "TP", "AC", "AT", "EV")


def _materiel(conn, niveau: str, seq: str, numero: int) -> list[dict]:
    """v0.52.7 (format 1.3) — Exercices marqués (ordinateur, calculatrice)
    de la partie : ceux reliés à ses objectifs (`objectif_exos`, toutes
    séries : F, A, E, activités, documents, évaluations) et ses exercices de
    révision et d'approche ; v0.52.8 (T1) : sans les travaux personnels (TP). Une entrée : objectif ('' pour la partie),
    série, code de l'exercice (« F03 »), séquence de l'exercice, titre, et
    les deux marqueurs. Vide pour une base sans marqueurs."""
    from services import marqueurs_exercices as mq
    if not (_table_existe(conn, "objectifs") and _table_existe(conn, "sequence_parties")
            and mq.colonnes_presentes(conn)):
        return []
    rows = conn.execute(
        "SELECT o.code AS lien_objectif, oe.serie AS lien_serie, oe.ordre AS lien_ordre, e.* "
        "FROM objectif_exos oe JOIN objectifs o ON o.id = oe.objectif_id "
        "JOIN sequence_parties p ON p.id = o.partie_id "
        "JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
        "JOIN exercices e ON e.id = oe.exercice_id "
        "WHERE s.niveau = ? AND s.sequence_code = ? AND p.numero = ? "
        "AND (e.ordinateur <> '' OR e.calculatrice <> '')",
        (niveau, seq, numero)).fetchall()
    if _table_existe(conn, "partie_exos_revision_approche"):
        rows += conn.execute(
            "SELECT '' AS lien_objectif, r.type AS lien_serie, r.ordre AS lien_ordre, e.* "
            "FROM partie_exos_revision_approche r "
            "JOIN sequence_parties p ON p.id = r.partie_id "
            "JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
            "JOIN exercices e ON e.id = r.exercice_id "
            "WHERE s.niveau = ? AND s.sequence_code = ? AND p.numero = ? "
            "AND (e.ordinateur <> '' OR e.calculatrice <> '')",
            (niveau, seq, numero)).fetchall()
    out, vus = [], set()
    for r in sorted(rows, key=lambda r: (
            r["lien_objectif"], _ORDRE_SERIES.index(r["lien_serie"])
            if r["lien_serie"] in _ORDRE_SERIES else 99, r["lien_ordre"] or 0, r["num"] or 0)):
        cle = (r["lien_objectif"], r["id"])
        if cle in vus:
            continue
        # v0.52.8 (T1) — travail personnel : rien à réserver, hors du
        # tableau de bord (son marqueur reste sur la fiche élève).
        if mq.hors_materiel(r["lien_serie"]) or mq.hors_materiel(r["serie_code"]):
            continue
        vus.add(cle)
        try:
            code_ex = f"{r['serie_code']}{int(r['num']):02d}"
        except (TypeError, ValueError):
            code_ex = r["serie_code"] or ""
        out.append({"objectif": r["lien_objectif"], "serie": r["lien_serie"],
                    "exercice": code_ex,
                    "sequence": r["sequence"] or "", "titre": vers_texte(r["titre"] or ""),
                    "ordinateur": r["ordinateur"] or "",
                    "calculatrice": r["calculatrice"] or ""})
    return out


def _facultatifs(conn, niveau: str, seq: str, numero: int) -> list[dict]:
    """v0.56.0 (format 1.6) — Exercices de mention F (facultatif) des séries F, A, E
    reliés aux objectifs de la partie : objectif, série (code interne F, A, E),
    code interne de l'exercice (« F03 »), titre. Vide quand tout est O (le
    document et son empreinte ne changent pas), ou sur une base sans la colonne."""
    from services import series_fiches as sf
    if not (_table_existe(conn, "objectifs") and _table_existe(conn, "sequence_parties")
            and sf.colonne_presente(conn)):
        return []
    rows = conn.execute(
        "SELECT o.code AS lien_objectif, oe.serie AS lien_serie, oe.ordre AS lien_ordre, "
        "e.serie_code, e.num, e.titre FROM objectif_exos oe "
        "JOIN objectifs o ON o.id = oe.objectif_id "
        "JOIN sequence_parties p ON p.id = o.partie_id "
        "JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
        "JOIN exercices e ON e.id = oe.exercice_id "
        "WHERE s.niveau = ? AND s.sequence_code = ? AND p.numero = ? "
        "AND oe.serie IN ('F', 'A', 'E') AND e.mention = 'F'",
        (niveau, seq, numero)).fetchall()
    out = []
    for r in sorted(rows, key=lambda r: (r["lien_objectif"],
                                         _ORDRE_SERIES.index(r["lien_serie"]),
                                         r["lien_ordre"] or 0)):
        try:
            code_ex = f"{r['serie_code']}{int(r['num']):02d}"
        except (TypeError, ValueError):
            code_ex = r["serie_code"] or ""
        out.append({"objectif": r["lien_objectif"], "serie": r["lien_serie"],
                    "exercice": code_ex, "titre": vers_texte(r["titre"] or "")})
    return out


def _doc_fichier(f: dict, data_dir: Path | None) -> dict:
    d = {"ref": f["id"], "origine": "fichier", "type": f.get("type_id") or None}
    lib = (f"{f['type_libelle']} : " if f.get("type_libelle") else "") + f["nom_fichier"]
    d["libelle"] = lib
    fich = {"nom": f["nom_fichier"], "mime": f.get("mime") or "",
            "taille": int(f.get("taille") or 0)}
    if data_dir is not None and f.get("chemin"):
        p = Path(data_dir) / f["chemin"]
        if p.is_file():
            fich["taille"] = p.stat().st_size
            fich["sha256"] = sha256_fichier(p)
    d["fichier"] = fich
    seance = int(f.get("seance_n") or 0)
    retour = f.get("retour") or ""
    if seance or retour:
        pl = {"seance": seance or None, "retour": retour or None, "delai": None}
        if f.get("delai_type"):
            pl["delai"] = {"type": f["delai_type"], "n": int(f.get("delai_n") or 1)}
        d["placement"] = pl
    else:
        d["placement"] = None
    return d


def _fichiers(conn, rid: str, seq: str, partie: int) -> list[dict]:
    if not _table_existe(conn, "referentiel_fichiers"):
        return []
    jointure = _table_existe(conn, "types_documents")
    q = ("SELECT f.*" + (", COALESCE(t.libelle, '') AS type_libelle" if jointure else "")
         + " FROM referentiel_fichiers f"
         + (" LEFT JOIN types_documents t ON t.id=f.type_id" if jointure else "")
         + " WHERE f.referentiel_id=? AND f.seq_code=? AND f.partie_numero=?"
           " ORDER BY f.ordre, f.nom_fichier")
    return [dict(r) for r in conn.execute(q, (rid, seq, partie)).fetchall()]


def _pdf_compile(data_dir: Path | None, rid: str, nom: str, fige: bool,
                 anciens: list | tuple = ()) -> dict | None:
    """v0.60.3 (N2) — `anciens` : noms d'avant la v0.60.3 (« …_6e… » d'un document
    de 4e), cherchés après le nom courant ; `nom` du résultat = nom trouvé (la
    publication relit le fichier sous ce nom)."""
    if data_dir is None:
        return None
    base = Path(data_dir) / "referentiels" / rid
    for n in dict.fromkeys([nom, *anciens]):
        if not n:
            continue
        for p in ((base / "_verrouille" / "pdfs" / n) if fige else None, base / n,
                  base / "_verrouille" / "pdfs" / n):
            if p is not None and p.is_file():
                return {"nom": n, "mime": "application/pdf", "taille": p.stat().st_size,
                        "sha256": sha256_fichier(p)}
    return None


def _documents_compiles(conn, ref: dict, data_dir: Path | None,
                        omis: list | None = None) -> dict:
    """{(seq_code or ''): [doc, ...]} — PDF compilés d'un référentiel interne.
    v0.54.0 (RI7) — une cible qui porte sa `partie` (documents d'un
    référentiel de mises en route) est rangée sous la clé (seq_code, partie)."""
    out: dict[str, list] = {}
    if (ref.get("source") or "interne") == "externe" or \
            not _table_existe(conn, "referentiel_documents"):
        return out
    from services.referentiel_documents_compilation import lister_cibles_document
    from services.gabarits_documents import types_du_referentiel
    fige = ref.get("etat") in ETATS_FIGES
    du_gabarit = set(types_du_referentiel(conn, ref["id"]))     # v0.52.4 (D2)
    for doc in conn.execute("SELECT * FROM referentiel_documents WHERE referentiel_id=? "
                            "ORDER BY ordre, type_document", (ref["id"],)).fetchall():
        type_doc = doc["type_document"]
        if type_doc not in du_gabarit:
            continue
        try:
            cibles = lister_cibles_document(conn, doc["id"], ref["id"], type_doc)
        except Exception:
            cibles = []
        for c in cibles:
            cid = c.get("cible_id", "")
            seq = c.get("sequence") or (cid.split("/", 1)[1] if "/" in cid else "")
            lib = _LIBELLES_COMPILES.get(type_doc) or _libelle_gabarit(type_doc)
            if seq:
                lib += f" — {seq}"
            elif type_doc == "evaluation":
                lib = c.get("libelle") or lib
            if c.get("titre_doc"):
                # v0.52.2 — plusieurs documents d'un type dans une séquence
                # (évaluations, travaux personnels… de 6e) : leur titre.
                lib += f" : {c['titre_doc']}"
            fichier = _pdf_compile(data_dir, ref["id"], c.get("nom_fichier", ""), fige,
                                   c.get("noms_anciens") or ())
            if fichier is None:
                # v0.51.2 — Un document compilé sans PDF n'est pas publié
                # (signalé dans le rapport).
                if omis is not None:
                    omis.append(lib)
                continue
            cle = (seq, int(c["partie"])) if (seq and c.get("partie")) else seq
            out.setdefault(cle, []).append({
                "ref": f"{type_doc}|{cid}", "origine": "compile", "type": type_doc,
                "libelle": lib, "fichier": fichier, "placement": None})
    return out


def _types_utilises(conn, doc: dict) -> list[dict]:
    ids = set()

    def _parcourir(docs):
        for d in docs:
            if d["origine"] == "fichier" and d.get("type"):
                ids.add(d["type"])
    _parcourir(doc["documents_annuels"])
    for s in doc["sequences"]:
        _parcourir(s["documents"])
        for p in s["parties"]:
            _parcourir(p["documents"])
    if not ids or not _table_existe(conn, "types_documents"):
        return []
    q = "SELECT * FROM types_documents WHERE id IN (%s) ORDER BY ordre, libelle" % \
        ",".join("?" * len(ids))
    return [{"id": t["id"], "libelle": t["libelle"]}
            for t in conn.execute(q, sorted(ids)).fetchall()]


def construire(conn, rid: str, data_dir: Path | None = None,
               omis: list | None = None) -> dict:
    """Document JSON d'un référentiel, calculé depuis la base (sans tenir
    compte d'une publication figée)."""
    ref = _ref(conn, rid)
    from services.referentiel_principal_externe import nom_calcule
    source = ref.get("source") or "interne"
    entete = {"id": rid, "nom": nom_calcule(ref), "niveau": ref["niveau"],
              "annee": _annee(ref), "type": ref.get("type_ref") or "principal",
              "source": source, "version": ref.get("version") or "",
              "etat": ref.get("etat") or "en_cours",
              "description": ref.get("description") or ""}
    if ref.get("mode_seances"):
        entete["mode_seances"] = ref["mode_seances"]
    # v0.52.1 (format 1.1) — gabarit de documents ; facultatif à la lecture :
    # un fichier 1.0 sans le champ est lu comme « cycle4 ».
    from services.gabarits_documents import normaliser as _gabarit
    entete["gabarit_documents"] = _gabarit(ref.get("gabarit_documents"))
    modele_fiches = entete["gabarit_documents"] == "sixieme"          # v0.52.4
    # v0.60.1 (D18d, format 1.7) — mode de mise en route d'un principal ;
    # absent quand il n'est pas renseigné (document et empreinte inchangés).
    from services.mise_en_route_referentiel import pour_echange as _mise_en_route
    mise_en_route = _mise_en_route(conn, rid)
    if mise_en_route:
        entete["mise_en_route"] = mise_en_route
    structure = _structure(conn, ref)
    compiles = _documents_compiles(conn, ref, data_dir, omis)
    cols_obj = _colonnes(conn, "referentiel_objectifs")
    par_serie = _table_existe(conn, "referentiel_parties_seances")
    from services.methodes_fiches import fusion as _fusion           # v0.62.2 (MF5)
    fusion = not modele_fiches and _fusion(conn, rid)
    # v0.62.2 (format 1.9) — objectifs traités en MER par le référentiel (codes figés au
    # verrouillage) : leurs séances ne comptent plus dans la durée de leur partie (elles
    # se font en mise en route, bloc `objectifs_mer`) ; une partie dont tous les objectifs
    # sont en MER ne compte plus de séance. Sans objectif en MER : rien ne change.
    from services.objectifs_mer import objectifs_traites_en_mer as _om
    codes_mer = ({(d["seq_code"], str(d["objectif_code"])) for d in _om(conn, rid)}
                 if source == "interne" else set())
    sequences = []
    for s in structure["decoupage"]:
        code = s["code"]
        parties = []
        for p in conn.execute("SELECT * FROM referentiel_parties WHERE referentiel_id=? "
                              "AND seq_code=? ORDER BY numero", (rid, code)).fetchall():
            p = dict(p)
            num = int(p["numero"])
            partie = {"numero": num}
            _texte(partie, "libelle", p.get("libelle") or "")
            saisie = _nombre(p.get("nb_seances_R_AE"))
            objectifs = []
            interne = source == "interne"
            for rang, o in enumerate(conn.execute(
                    "SELECT * FROM referentiel_objectifs WHERE referentiel_id=? AND "
                    "seq_code=? AND partie_numero=? ORDER BY code", (rid, code, num)).fetchall()):
                o = dict(o)
                # Interne : l'objectif « Cours » de la partie (code (n-1)1,
                # « Connaître le cours ») est la connaissance ; v0.52.4 (M5) :
                # règle de l'objectif Cours, et non plus le rang (le 1er
                # objectif d'une partie sans Cours n'est pas une connaissance).
                # Externe : type saisi.
                if interne:
                    # v0.53.0 (MR1b) — pas d'objectif Cours dans une mise en route.
                    from services.mises_en_route_6e import est_objectif_cours
                    type_obj = ("connaissance"
                                if est_objectif_cours(str(o["code"]), num, code)
                                else "capacite")
                else:
                    type_obj = (o.get("type_obj") if "type_obj" in cols_obj else None) \
                        or "capacite"
                ob = {"code": o["code"], "type": type_obj}
                _texte(ob, "nom", o["nom"])
                ob["nb_seances"] = _nombre(o.get("nb_seances"))
                ob["fin_cycle"] = bool(o.get("fin_cycle"))
                crit, crit_src = {}, {}
                for lettre in ("F", "A", "E"):
                    src = o.get("critere_" + lettre.lower()) or ""
                    crit[lettre] = vers_texte(src)
                    if re.sub(r"\s+", " ", src).strip() != crit[lettre]:
                        crit_src[lettre] = src
                ob["criteres"] = crit
                if crit_src:
                    ob["criteres_latex"] = crit_src
                objectifs.append(ob)
            # v0.51.2 — Durée d'une partie = somme des séances de ses objectifs
            # (règle de l'auteur) ; la valeur saisie sur la partie est gardée
            # pour information, l'écart est signalé dans le rapport.
            if codes_mer:                                            # v0.62.2
                en_mer = {str(o["code"]) for o in objectifs
                          if (code, str(o["code"])) in codes_mer}
                capa = [o for o in objectifs if o["type"] != "connaissance"]
                toute = bool(capa) and all(str(o["code"]) in en_mer for o in capa)
                partie["nb_seances"] = _nombre(0 if toute else sum(
                    o["nb_seances"] for o in objectifs if str(o["code"]) not in en_mer))
            else:
                partie["nb_seances"] = _nombre(sum(o["nb_seances"] for o in objectifs))
            partie["nb_seances_saisie"] = saisie
            partie["objectifs"] = objectifs
            if par_serie and ref.get("mode_seances") == "par_serie":
                partie["seances_par_serie"] = [
                    {"niveau_cible": r["niveau_cible"], "serie": r["serie"],
                     "nb_seances": _nombre(r["nb_seances"])}
                    for r in conn.execute(
                        "SELECT * FROM referentiel_parties_seances WHERE referentiel_id=? "
                        "AND seq_code=? AND partie_numero=? ORDER BY niveau_cible, serie",
                        (rid, code, num)).fetchall()]
            notions, methodes, fiches = (
                _notions_methodes(conn, ref["niveau"], code, num, modele_fiches, fusion)
                if source == "interne" else ([], [], []))
            partie["notions"] = notions
            partie["methodes"] = methodes
            if modele_fiches:
                partie["fiches"] = fiches                 # v0.52.4 (format 1.2)
            # v0.55.0 (format 1.5) — carte mentale de la partie (tout modèle,
            # interne) ; absente sans carte (document et empreinte inchangés).
            if source == "interne":
                carte = _carte_mentale(conn, ref["niveau"], code, num)
                if carte:
                    partie["carte_mentale"] = carte
            partie["documents"] = [_doc_fichier(f, data_dir)
                                   for f in _fichiers(conn, rid, code, num)]
            # v0.54.0 (RI7, format 1.4) — documents compilés de la partie
            # (mises en route) ; aucun ailleurs (document inchangé).
            partie["documents"] += compiles.get((code, num), [])
            # v0.52.7 (format 1.3, M5) — exercices marqués de la partie, pour
            # le tableau de bord de l'appli de classe ; absent s'il n'y en a
            # pas (document et empreinte inchangés).
            materiel = (_materiel(conn, ref["niveau"], code, num)
                        if source == "interne" else [])
            if materiel:
                partie["materiel"] = materiel
            # v0.56.0 (format 1.6) — exercices facultatifs (mention F) de la
            # partie ; absent quand tout est O (document et empreinte inchangés).
            facultatifs = (_facultatifs(conn, ref["niveau"], code, num)
                           if source == "interne" else [])
            if facultatifs:
                partie["facultatifs"] = facultatifs
            parties.append(partie)
        sequences.append({
            "code": code, "parties": parties,
            "documents": [_doc_fichier(f, data_dir) for f in _fichiers(conn, rid, code, 0)]
            + compiles.get(code, [])})
    annuels = [_doc_fichier(f, data_dir) for f in _fichiers(conn, rid, "", 0)]
    annuels += compiles.get("", [])
    codes_decoupage = {s["code"] for s in sequences}
    parties_connues = {(s["code"], p["numero"]) for s in sequences for p in s["parties"]}
    for code, docs in compiles.items():          # séquence (ou partie) hors découpage
        if isinstance(code, tuple):
            if code not in parties_connues:
                annuels += docs
        elif code and code not in codes_decoupage:
            annuels += docs
    # Un document déclare la plus petite version qui décrit son contenu (F2).
    avec_materiel = any("materiel" in p for s in sequences for p in s["parties"])
    avec_docs_partie = any(d["origine"] == "compile" for s in sequences
                           for p in s["parties"] for d in p["documents"])
    avec_cartes = any("carte_mentale" in p for s in sequences for p in s["parties"])
    avec_facultatifs = any("facultatifs" in p for s in sequences for p in s["parties"])
    # v0.62.0 (format 1.8) — données de progression (évaluations, cartes,
    # dépendances) : référentiels internes au modèle Fiches, blocs absents quand
    # vides (document et empreinte inchangés).
    from services import donnees_progression as _dp
    blocs = _dp.blocs(conn, ref, {"sequences": sequences, "documents_annuels": annuels})
    version = (_dp.version_des_blocs(blocs) if blocs else          # v0.62.2 : 1.8 ou 1.9
               FORMAT_VERSION_MISE_EN_ROUTE if mise_en_route else
               FORMAT_VERSION_FACULTATIFS if avec_facultatifs else
               FORMAT_VERSION_CARTES if avec_cartes else
               FORMAT_VERSION_DOCS_PARTIE if avec_docs_partie else
               FORMAT_VERSION_MATERIEL if avec_materiel else
               FORMAT_VERSION_FICHES if modele_fiches else FORMAT_VERSION_SANS_FICHES)
    doc = {"format": FORMAT,
           "format_version": version,
           "exporte_le": datetime.now().astimezone().isoformat(timespec="seconds"),
           "exporte_par": f"seqenseigne {VERSION_APPLI}",
           "empreinte": "", "referentiel": entete, "structure": structure,
           "types_documents": [], "sequences": sequences,
           "documents_annuels": annuels}
    _dp.poser(doc, blocs)
    doc["types_documents"] = _types_utilises(conn, doc)
    doc["empreinte"] = empreinte(doc)
    return doc


# ── Publication figée (référentiels internes verrouillés) ────────────────────

def _chemin_publication(data_dir: Path, rid: str) -> Path:
    return Path(data_dir) / "referentiels" / rid / "_publication" / "referentiel.json"


def exporter(conn, rid: str, data_dir: Path | None = None,
             profil: str = "atelier", figer: bool = True,
             omis: list | None = None) -> dict:
    """Document à publier. Un référentiel interne verrouillé ou utilisé est
    publié une fois pour toutes : sa première publication est conservée et
    resservie (état et métadonnées d'export mis à jour). `figer=False`
    (simple vérification) : ne conserve rien. `omis` (liste) reçoit les
    libellés des documents compilés non publiés faute de PDF."""
    ref = _ref(conn, rid)
    fige = (ref.get("source") or "interne") == "interne" and ref.get("etat") in ETATS_FIGES
    chemin = _chemin_publication(data_dir, rid) if (fige and data_dir) else None
    if chemin is not None and chemin.is_file():
        doc = json.loads(chemin.read_text(encoding="utf-8"))
        if str(doc.get("exporte_par", "")).startswith(EXPORTEURS_PERIMES):
            chemin.unlink()                      # régénérée ci-dessous
    if chemin is not None and chemin.is_file():
        if omis is not None:
            r = chemin.with_name("omis.json")
            if r.is_file():
                omis.extend(json.loads(r.read_text(encoding="utf-8")))
        doc["referentiel"]["etat"] = ref.get("etat")
        doc["exporte_le"] = datetime.now().astimezone().isoformat(timespec="seconds")
        doc["exporte_par"] = f"seqenseigne {VERSION_APPLI} ({profil})"
        doc["publication_figee"] = True
        return doc
    locaux: list = []
    doc = construire(conn, rid, data_dir, locaux)
    if omis is not None:
        omis.extend(locaux)
    doc["exporte_par"] = f"seqenseigne {VERSION_APPLI} ({profil})"
    if chemin is not None and figer:
        erreurs = valider(doc)
        if not erreurs:
            chemin.parent.mkdir(parents=True, exist_ok=True)
            chemin.write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                              encoding="utf-8")
            chemin.with_name("omis.json").write_text(
                json.dumps(locaux, ensure_ascii=False), encoding="utf-8")
            doc["publication_figee"] = True
    return doc


# ── Validation ───────────────────────────────────────────────────────────────

_SCHEMA = None


def schema() -> dict:
    global _SCHEMA
    if _SCHEMA is None:
        p = Path(__file__).resolve().parent.parent / "schemas" / "referentiel-1.json"
        _SCHEMA = json.loads(p.read_text(encoding="utf-8"))
    return _SCHEMA


def valider(doc: dict) -> list[str]:
    """Erreurs (liste vide = valide) : schéma + cohérence interne."""
    from services.schema_json import valider as valider_schema
    d = {k: v for k, v in doc.items() if k != "publication_figee"}
    # v0.62.0 — Version plus récente que cette appli (même majeure) : refus net, avant le
    # schéma (strict : il refuserait les champs nouveaux un par un, sans dire pourquoi).
    trop_recente = _version_trop_recente(d.get("format_version"))
    if trop_recente:
        return [trop_recente]
    erreurs = valider_schema(d, schema())
    if erreurs:
        return erreurs
    major = str(doc["format_version"]).split(".")[0]
    if major != FORMAT_VERSION.split(".")[0]:
        erreurs.append(f"format_version {doc['format_version']} non pris en charge "
                       f"(attendu {FORMAT_VERSION.split('.')[0]}.x)")
    st = doc["structure"]
    themes = {t["code"] for t in st["themes"]}
    if len(themes) != len(st["themes"]):
        erreurs.append("structure.themes : codes en double")
    codes = [s["code"] for s in st["decoupage"]]
    if len(set(codes)) != len(codes):
        erreurs.append("structure.decoupage : codes de séquence en double")
    for s in st["decoupage"]:
        if s["theme"] is not None and s["theme"] not in themes:
            erreurs.append(f"structure.decoupage {s['code']} : thème {s['theme']} inconnu")
    if st.get("empreinte") != empreinte_structure(st):
        erreurs.append("structure.empreinte ne correspond pas au contenu")
    vus_seq = set()
    refs = []
    types = {t["id"] for t in doc["types_documents"]}
    en_mer = {m["objectif"] for m in doc.get("objectifs_mer") or []}       # v0.62.2

    def _docs(chemin, docs):
        for d in docs:
            refs.append(d["ref"])
            if d["origine"] == "fichier" and d.get("type") and d["type"] not in types:
                erreurs.append(f"{chemin} : type de document {d['type']} absent de "
                               "types_documents")
    for s in doc["sequences"]:
        if s["code"] not in codes:
            erreurs.append(f"sequences {s['code']} : absente du découpage")
        if s["code"] in vus_seq:
            erreurs.append(f"sequences {s['code']} : en double")
        vus_seq.add(s["code"])
        nums = [p["numero"] for p in s["parties"]]
        if len(set(nums)) != len(nums):
            erreurs.append(f"sequences {s['code']} : numéros de partie en double")
        _docs(f"sequences {s['code']}", s["documents"])
        for p in s["parties"]:
            # v0.62.2 (format 1.9) — sans les objectifs traités en MER (bloc
            # `objectifs_mer`) ; partie dont tous les objectifs y sont : 0.
            objs = [o for o in p["objectifs"] if f"{s['code']}-{o['code']}" not in en_mer]
            capa = [o for o in p["objectifs"] if o.get("type") != "connaissance"]
            toute = bool(en_mer) and bool(capa) and all(
                f"{s['code']}-{o['code']}" in en_mer for o in capa)
            somme = 0 if toute else sum(o["nb_seances"] for o in objs)
            if abs(p["nb_seances"] - somme) > 1e-9:
                erreurs.append(f"{s['code']} partie {p['numero']} : nb_seances ({p['nb_seances']}) "
                               f"≠ somme des objectifs ({somme})")
            obj = [o["code"] for o in p["objectifs"]]
            if len(set(obj)) != len(obj):
                erreurs.append(f"{s['code']} partie {p['numero']} : codes d'objectif en double")
            _docs(f"{s['code']} partie {p['numero']}", p["documents"])
    _docs("documents_annuels", doc["documents_annuels"])
    doublons = sorted({r for r in refs if refs.count(r) > 1})
    if doublons:
        erreurs.append("documents : ref en double : " + ", ".join(doublons))
    erreurs += _valider_donnees_progression(doc, set(refs))
    if doc.get("empreinte") != empreinte(doc):
        erreurs.append("empreinte ne correspond pas au contenu")
    return erreurs


def _version(v) -> tuple[int, int]:
    try:
        a, b = str(v).split(".", 1)
        return int(a), int(b)
    except (ValueError, TypeError):
        return (0, 0)


def _version_trop_recente(v) -> str:
    """v0.62.0 — Message de refus d'une version mineure plus récente que celle de l'appli
    ('' sinon). Une appli d'avant la v0.62.0 (1.7) refuse un document 1.8 par son schéma
    (« propriété inconnue »), sans rien importer."""
    lue, connue = _version(v), _version(FORMAT_VERSION)
    if lue[0] == connue[0] and lue[1] > connue[1]:
        return (f"format_version {v} plus récent que cette appli (format {FORMAT_VERSION}) : "
                "mettre à jour l'appli avant d'importer ce référentiel")
    return ""


def _valider_donnees_progression(doc: dict, refs: set) -> list[str]:
    """v0.62.0 (format 1.8) — Cohérence des blocs `evaluations`, `cartes`, `dependances` :
    parties connues, ids uniques, `ref` des sujets présentes dans les documents, objectifs
    connus, pas de dépendance d'une partie sur elle-même."""
    erreurs = []
    parties = {f"{s['code']}-P{p['numero']}" for s in doc["sequences"] for p in s["parties"]}
    objectifs = {f"{s['code']}-{o['code']}" for s in doc["sequences"] for p in s["parties"]
                 for o in p["objectifs"]}
    vus = set()
    for e in doc.get("evaluations") or []:
        if e["id"] in vus:
            erreurs.append(f"evaluations : id {e['id']} en double")
        vus.add(e["id"])
        if e["partie"] not in parties:
            erreurs.append(f"evaluations {e['id']} : partie {e['partie']} inconnue")
        for o in e["objectifs"]:
            if o not in objectifs:
                erreurs.append(f"evaluations {e['id']} : objectif {o} inconnu")
        for lettre, r in e["sujets"].items():
            if r is not None and r not in refs:
                erreurs.append(f"evaluations {e['id']} : sujet {lettre}, document {r} absent")
        if e["type"] == "test_court" and "C" in e["sujets"]:
            erreurs.append(f"evaluations {e['id']} : un test court n'a pas de sujet C")
    vus = set()
    for c in doc.get("cartes") or []:
        if c["id"] in vus:
            erreurs.append(f"cartes : id {c['id']} en double")
        vus.add(c["id"])
        for p in c["parties"]:
            if p not in parties:
                erreurs.append(f"cartes {c['code']} : partie {p} inconnue")
    # v0.62.2 (format 1.9) — objectifs traités en MER et tests courts par objectif.
    vus = set()
    for m in doc.get("objectifs_mer") or []:
        if m["objectif"] in vus:
            erreurs.append(f"objectifs_mer : {m['objectif']} en double")
        vus.add(m["objectif"])
        if m["objectif"] not in objectifs:
            erreurs.append(f"objectifs_mer : objectif {m['objectif']} inconnu")
        if m["partie"] not in parties:
            erreurs.append(f"objectifs_mer {m['objectif']} : partie {m['partie']} inconnue")
    vus = set()
    for t in doc.get("tests_courts_objectifs") or []:
        if t["evaluation"] in vus:
            erreurs.append(f"tests_courts_objectifs : évaluation {t['evaluation']} en double")
        vus.add(t["evaluation"])
        if t["objectif"] not in objectifs:
            erreurs.append(f"tests_courts_objectifs : objectif {t['objectif']} inconnu")
    vus = set()
    for d in doc.get("dependances") or []:
        cle = (d["partie"], d["requiert"], d.get("objectif", ""), d.get("objectif_requis", ""))
        if cle in vus:
            erreurs.append(f"dependances : {d['partie']} → {d['requiert']} en double")
        vus.add(cle)
        for k in ("partie", "requiert"):
            if d[k] not in parties:
                erreurs.append(f"dependances : partie {d[k]} inconnue")
        if d["partie"] == d["requiert"]:
            erreurs.append(f"dependances : {d['partie']} dépend d'elle-même")
        for k in ("objectif", "objectif_requis"):
            if d.get(k) and d[k] not in objectifs:
                erreurs.append(f"dependances : objectif {d[k]} inconnu")
    return erreurs


def bilan(doc: dict, omis: list | None = None) -> dict:
    """Résumé lisible (vérification avant publication)."""
    nb_parties = sum(len(s["parties"]) for s in doc["sequences"])
    docs = list(doc["documents_annuels"])
    for s in doc["sequences"]:
        docs += s["documents"]
        for p in s["parties"]:
            docs += p["documents"]
    return {"empreinte": doc["empreinte"],
            "structure_empreinte": doc["structure"]["empreinte"],
            "nb_sequences": len(doc["sequences"]), "nb_parties": nb_parties,
            "nb_documents": len(docs),
            "documents_sans_fichier": [d["libelle"] for d in docs
                                       if not (d.get("fichier") or {}).get("sha256")],
            "documents_sans_pdf": list(omis or []),
            "parties_ecart": [
                f"{s['code']} partie {p['numero']} : {p['nb_seances_saisie']} saisie(s) "
                f"sur la partie, {p['nb_seances']} d'après les objectifs"
                for s in doc["sequences"] for p in s["parties"]
                if p.get("nb_seances_saisie", p["nb_seances"]) != p["nb_seances"]],
            "publication_figee": bool(doc.get("publication_figee")),
            # v0.62.0 (format 1.8) — données de progression publiées.
            "donnees_progression": _resume_donnees(doc)}


def _resume_donnees(doc: dict) -> dict:
    from services import donnees_progression as dp
    r = dp.resume(doc)
    r["format_version"] = doc.get("format_version", "")
    mer = (doc.get("referentiel") or {}).get("mise_en_route")
    r["mise_en_route"] = (mer or {}).get("mode", "")
    r["avertissements"] = []
    if (doc.get("referentiel") or {}).get("type") == "principal" and not r["mise_en_route"] \
            and any(doc.get(b) for b in dp.BLOCS):
        r["avertissements"].append("mode de mise en route non renseigné (Leitner, progression "
                                   "de MER ou aucune) : à choisir pour tout le référentiel")
    if r["sujets_manquants"]:
        r["avertissements"].append(f"{r['sujets_manquants']} sujet(s) d'évaluation sans PDF "
                                   "publié")
    return r
