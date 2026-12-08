r"""services/conversion_mer_6e.py — v0.62.3, v0.62.3.1

Conversion des **mises en route de 6e** (séquences M01 à M07 de l'atelier N09, ancien
modèle à deux référentiels) en **objectifs traités en MER** du référentiel unique
(décisions de Laurent du 6 décembre, 22 h 40 – 22 h 43 ; brief `col4/BRIEF_V0623.md` ;
`doc/redemarrage_v0_62_3.md`). Outil : `outils/convertir_mer_6e.py` (essai à blanc, puis
`--apply`) ; correspondance modifiable : `outils/correspondance_mer_6e.json`.

Décisions :

  - **CV1 Correspondance** — chaque objectif `Mnn-xx` est rattaché à la séquence / partie
    principale de sa notion, sous un code donné par `correspondance_mer_6e.json` ; le code
    d'origine est rendu quand il existe (trous A3-02, A3-32, A3-33, C1-03 laissés en
    octobre ; D1-12, D1-13, A1-06). Séquence **F1 « Grandeurs et mesures »** (thème F du
    cycle 3) créée pour M03 et M04 ; une partie absente est créée avec son objectif
    « Cours » (`(n-1)1`, critères de l'objectif « Cours » du niveau) et son libellé.
    Tous les objectifs Mnn doivent être dans la correspondance (et inversement), les codes
    d'arrivée libres : sinon refus, rien n'est écrit.
  - **CV2 Mêmes objectifs** — l'objectif garde son identifiant (seuls sa partie et son code
    changent) : ses liens (exercices, fiche de cours, test court, `evaluation_objectifs`)
    le suivent sans être recopiés. Table `objectifs_issus_mer` (objectif, ancien code,
    nouveau code, date) : sert au bouton « Cocher les objectifs issus des anciennes mises
    en route » de l'éditeur du référentiel.
  - **CV3 Exercices** — les exercices de séance (série MR) restent la catégorie MER de leur
    objectif (exercices MR) ; avec les questions de tests courts (EV) et les activités
    complémentaires (AC) de la mise en route, ils passent dans la séquence d'arrivée de leur
    objectif (le premier dans l'ordre des codes), renumérotés à la suite de la série
    (ordre : ancienne séquence, ancien numéro) ; les liens `objectif_exos` gardent leur
    ordre (rang de séance). Le fichier LaTeX éventuel n'est pas renommé.
  - **CV4 Fiches de cours** — la fiche de cours d'une partie de mise en route devient la
    fiche de cours de ses objectifs : `objectif_id` = le premier objectif de la partie (les
    autres la gardent par `objectif_fiches`) ; la version complète (« … (version
    complète) ») reste rattachée par `objectif_fiches` (document de MER, version complète).
    Elles passent dans la séquence d'arrivée, renumérotées à la suite. Une fiche attachée à
    aucun objectif reste dans l'archive (signalé).
  - **CV5 Tests courts** — rattachés à leur objectif depuis la v0.62.1 (OM7) : ils restent ;
    un test court encore libre est rattaché ici au premier de ses objectifs qui n'en a pas.
  - **CV6 Archive** — les séquences Mnn passent en archive (`X21` à `X27`, numéro 120 + n,
    nom « … (mise en route, archive) ») avec leurs parties (désormais vides) et ce qui n'a
    pas été déplacé : rien n'est supprimé. Marque `archivages_structure` du niveau N09 :
    un référentiel figé de 6e d'avant (2026_N09) ne se déverrouille plus et ses PDF figés
    font foi (même règle que l'archivage du cycle 4, v0.59.0).
  - **CV7 Préalables** — base d'atelier ; aucun référentiel interne de mises en route de
    N09 encore modifiable (en cours ou validé : son contenu partirait en archive) — à
    annuler d'abord ; les référentiels figés et leurs PDF ne changent pas (contrôlé :
    `referentiel_*`, `referentiel_niveaux` identiques avant / après).
  - **CV8 Idempotence** — plus de séquence Mnn et objectifs déjà convertis : « rien à
    faire ».
  - **CV9 Séquences validables** (v0.62.3.1, signalement du 7 décembre : F1 ne se validait
    pas) — un objectif issu d'une mise en route n'a que des exercices MR (avec EV / AC) :
    objectif « de mise en route », validé par la règle VM1 du hook (`v2_edition`, même
    règle que OM4). La conversion complète ce qui manque pour cette règle : critères F et A
    vides (repris de l'instantané de l'ancienne mise en route — `referentiel_objectifs`
    des référentiels de MER de N09, le plus récent qui l'a —, sinon valeur sobre signalée
    « à revoir »), nom et critères F, A de l'objectif « Cours » des parties concernées
    (ceux de l'objectif « Cours » du niveau, sinon les valeurs habituelles), test court
    libre rattaché (CV5). Ce qui ne se complète pas (fiche de cours, exercice MR absents)
    est signalé « à faire dans l'atelier ». **Repassage** sur une base déjà convertie : plus
    de séquence Mnn, mais des compléments à faire → état « a_completer » (essai à blanc,
    puis `--apply`) ; sinon « rien à faire ». Le rapport donne, dans tous les cas, le
    résultat du contrôle de validation des séquences touchées (simulé, rien n'est écrit).
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

NIVEAU = "N09"
CYCLE = "C03"
FICHIER_CORRESPONDANCE = Path(__file__).resolve().parent.parent / "outils" / \
    "correspondance_mer_6e.json"
SUFFIXE_ARCHIVE = " (mise en route, archive)"
NUMERO_ARCHIVE_BASE = 120
TABLES_INTACTES = ("referentiel_niveaux", "referentiel_themes", "referentiel_sequences",
                   "referentiel_parties", "referentiel_objectifs", "referentiel_obj_exos",
                   "referentiel_parties_seances", "referentiel_fichiers",
                   "referentiel_documents", "referentiel_objectifs_mer")

DDL_ISSUS = """
CREATE TABLE IF NOT EXISTS objectifs_issus_mer (
    objectif_id   TEXT PRIMARY KEY REFERENCES objectifs(id) ON DELETE CASCADE,
    niveau        TEXT NOT NULL,
    ancien_code   TEXT NOT NULL,
    nouveau_code  TEXT NOT NULL,
    converti_le   TEXT NOT NULL DEFAULT ''
)"""


class ConversionErreur(ValueError):
    def __init__(self, message: str, code: str = "refus"):
        super().__init__(message)
        self.code = code


# ── Table des objectifs issus des mises en route ────────────────────────────

def migrer(conn) -> bool:
    """Table d'atelier `objectifs_issus_mer` (vide) ; jamais dans une base de classe."""
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "objectifs_issus_mer" in tables or "objectifs" not in tables:
        return False
    conn.execute(DDL_ISSUS)
    return True


def objectifs_issus(conn, niveau: str) -> list[dict]:
    """[{objectif_id, ancien_code, nouveau_code}] des objectifs du niveau issus des
    anciennes mises en route (présents dans l'atelier)."""
    try:
        return [{"objectif_id": r[0], "ancien_code": r[1], "nouveau_code": r[2]}
                for r in conn.execute(
                    "SELECT i.objectif_id, i.ancien_code, i.nouveau_code FROM "
                    "objectifs_issus_mer i JOIN objectifs o ON o.id = i.objectif_id WHERE "
                    "i.niveau = ? ORDER BY i.nouveau_code", (niveau,))]
    except sqlite3.Error:
        return []


# ── Lecture de la base ──────────────────────────────────────────────────────

def _charger_correspondance(chemin: Path | str | None) -> dict:
    p = Path(chemin) if chemin else FICHIER_CORRESPONDANCE
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ConversionErreur(f"correspondance illisible ({p}) : {e}", "correspondance")


def _sn(conn, seq: str):
    return conn.execute("SELECT id, sequence_code, etat_code FROM sequences_par_niveau WHERE "
                        "niveau = ? AND sequence_code = ?", (NIVEAU, seq)).fetchone()


def _sequences_mer(conn) -> list[str]:
    from services.mises_en_route_6e import est_sequence_mer
    return [r[0] for r in conn.execute("SELECT sequence_code FROM sequences_par_niveau WHERE "
                                       "niveau = ? ORDER BY sequence_code", (NIVEAU,))
            if est_sequence_mer(r[0])]


def _objectifs_mer(conn) -> dict:
    """{« M02-02 »: {id, partie_numero, sequence, code, nom}} des séquences Mnn."""
    from services.mises_en_route_6e import est_sequence_mer
    out = {}
    for r in conn.execute(
            "SELECT o.id, o.code, o.nom, p.numero, sn.sequence_code FROM objectifs o JOIN "
            "sequence_parties p ON p.id = o.partie_id JOIN sequences_par_niveau sn ON "
            "sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? ORDER BY sn.sequence_code, "
            "p.numero, o.code", (NIVEAU,)):
        if est_sequence_mer(r[4]):
            out[f"{r[4]}-{r[1]}"] = {"id": r[0], "code": r[1], "nom": r[2] or "",
                                     "partie_numero": r[3], "sequence": r[4]}
    return out


def _objectif_existant(conn, seq: str, partie: int, code: str):
    return conn.execute(
        "SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id = o.partie_id JOIN "
        "sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? "
        "AND sn.sequence_code = ? AND o.code = ?", (NIVEAU, seq, code)).fetchone()


def _referentiels_mer_modifiables(conn) -> list[dict]:
    return [{"id": r[0], "etat": r[1]} for r in conn.execute(
        "SELECT id, etat FROM referentiel_niveaux WHERE niveau = ? AND COALESCE(source, "
        "'interne') = 'interne' AND COALESCE(type_ref, 'principal') = 'mer' AND etat IN "
        "('en_cours', 'valide') ORDER BY id", (NIVEAU,))]


def _referentiels_mer_externes(conn) -> list[dict]:
    return [{"id": r[0], "etat": r[1]} for r in conn.execute(
        "SELECT id, etat FROM referentiel_niveaux WHERE niveau = ? AND source = 'externe' AND "
        "COALESCE(type_ref, 'principal') = 'mer' AND etat <> 'annule' ORDER BY id", (NIVEAU,))]


def _empreinte_tables(conn) -> dict:
    out = {}
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for t in TABLES_INTACTES:
        if t not in tables:
            continue
        h = hashlib.sha256()
        for r in conn.execute(f"SELECT * FROM {t} ORDER BY rowid"):
            h.update(repr(tuple(r)).encode("utf-8"))
        out[t] = h.hexdigest()
    return out


# ── Plan ────────────────────────────────────────────────────────────────────

def planifier(conn, correspondance: dict | None = None, chemin: str | None = None) -> dict:
    """Ce que ferait la conversion, sans rien écrire : {etat: 'a_faire' | 'rien_a_faire',
    refus: [...], infos: [...], objectifs: [...], parties: [...], sequences: [...],
    archives: {...}}. `refus` non vide : `appliquer` refuse."""
    corr = correspondance if correspondance is not None else _charger_correspondance(chemin)
    plan = {"etat": "a_faire", "refus": [], "infos": [], "a_confirmer": [],
            "objectifs": [], "parties": [], "sequences": [], "archives": {}}
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"objectifs", "sequence_parties", "sequences_par_niveau",
            "referentiel_niveaux"} <= tables:
        plan["refus"].append("base sans atelier (base de classe ?) : rien à convertir ici")
        return plan
    if corr.get("niveau", NIVEAU) != NIVEAU:
        plan["refus"].append(f"correspondance du niveau {corr.get('niveau')}, attendu {NIVEAU}")
        return plan
    seqs = _sequences_mer(conn)
    objs = _objectifs_mer(conn)
    if not seqs:
        n = len(objectifs_issus(conn, NIVEAU))
        plan["infos"].append("aucune séquence de mise en route Mnn dans l'atelier N09"
                             + (f" : déjà convertie ({n} objectif(s) issus des mises en "
                                "route)" if n else ""))
        # v0.62.3.1 (CV9) — repassage : compléter ce qui manque pour la validation.
        convertis = _objectifs_convertis(conn)
        plan["complements"] = _plan_complements(conn, convertis, [])
        plan["tests"] = [t for t in _plan_tests(conn, {"objectifs": convertis})
                         if t["action"] == "à rattacher"]
        plan["etat"] = ("a_completer" if plan["complements"]["criteres"] or plan["tests"]
                        else "rien_a_faire")
        return plan
    for r in _referentiels_mer_modifiables(conn):
        plan["refus"].append(
            f"{r['id']} (référentiel de mises en route interne, {r['etat']}) : son contenu "
            "(séquences Mnn) part en archive ; l'annuler d'abord (Ateliers › Référentiel, "
            "bouton « Annuler ce référentiel »)")
    for r in _referentiels_mer_externes(conn):
        plan["infos"].append(f"{r['id']} (référentiel de mises en route externe, "
                             f"{r['etat']}) : non touché par la conversion ; à annuler "
                             "(décision du 6 décembre)")
    voulus = {o["ancien"]: o for o in corr.get("objectifs", [])}
    for code in objs:
        if code not in voulus:
            plan["refus"].append(f"{code} : absent de la correspondance")
    for code in voulus:
        if code not in objs:
            plan["infos"].append(f"{code} : dans la correspondance, absent de l'atelier (ignoré)")
    creees = {(p["sequence"], int(p["numero"])): p for p in corr.get("parties_creees", [])}
    seq_creees = {s["code"]: s for s in corr.get("sequences_creees", [])}
    for code_s, s in seq_creees.items():
        if _sn(conn, code_s) is None:
            th = conn.execute("SELECT id FROM themes WHERE cycle_code = ? AND code = ?",
                              (CYCLE, s.get("theme", ""))).fetchone()
            if th is None:
                plan["refus"].append(f"{code_s} : thème {s.get('theme')!r} absent du cycle 3")
            pris = conn.execute("SELECT code FROM sequences_du_cycle WHERE cycle_code = ? AND "
                                "numero = ? AND code <> ?",
                                (CYCLE, int(s["numero"]), code_s)).fetchone()
            if pris:
                plan["refus"].append(f"{code_s} : numéro {s['numero']} déjà pris par {pris[0]}")
            plan["sequences"].append({"code": code_s, "numero": int(s["numero"]),
                                      "nom": s["nom"], "theme": s.get("theme", "")})
        else:
            plan["infos"].append(f"{code_s} : séquence déjà présente dans l'atelier N09")
    pris_codes: dict = {}
    parties_vues = set()
    for code, o in objs.items():
        v = voulus.get(code)
        if v is None:
            continue
        seq, partie, nc = v["sequence"], int(v["partie"]), str(v["code"]).zfill(2)
        if _sn(conn, seq) is None and seq not in seq_creees:
            plan["refus"].append(f"{code} → {seq} : séquence absente de l'atelier N09")
            continue
        if nc == f"{partie - 1}1":
            plan["refus"].append(f"{code} → {seq}-{nc} : code réservé à l'objectif « Cours »")
        ex = _objectif_existant(conn, seq, partie, nc) if _sn(conn, seq) else None
        if ex is not None and ex[0] != o["id"]:
            plan["refus"].append(f"{code} → {seq}-{nc} : code déjà pris dans l'atelier")
        if (seq, nc) in pris_codes:
            plan["refus"].append(f"{code} → {seq}-{nc} : même code que {pris_codes[(seq, nc)]}")
        pris_codes[(seq, nc)] = code
        existe_partie = bool(_sn(conn, seq)) and conn.execute(
            "SELECT 1 FROM sequence_parties WHERE sequence_par_niveau_id = ? AND numero = ?",
            (_sn(conn, seq)[0], partie)).fetchone() is not None
        if not existe_partie and (seq, partie) not in parties_vues:
            parties_vues.add((seq, partie))
            p = creees.get((seq, partie))
            if p is None:
                plan["refus"].append(f"{code} → {seq} partie {partie} : partie absente et non "
                                     "listée dans « parties_creees »")
            else:
                plan["parties"].append({"sequence": seq, "numero": partie,
                                        "libelle": p.get("libelle", ""),
                                        "cours": f"{partie - 1}1"})
        ligne = {"ancien": code, "objectif_id": o["id"], "nom": o["nom"],
                 "sequence": seq, "partie": partie, "code": nc,
                 "nouveau": f"{seq}-{nc}", "origine": v.get("origine", ""),
                 "raison": v.get("raison", ""), "a_confirmer": bool(v.get("a_confirmer"))}
        plan["objectifs"].append(ligne)
        if ligne["a_confirmer"]:
            plan["a_confirmer"].append(ligne)
    arch = corr.get("archives") or {}
    from services.codes_sequence import est_code_archive
    for s in seqs:
        x = arch.get(s)
        if not x or not est_code_archive(x):
            plan["refus"].append(f"{s} : code d'archive manquant ou invalide ({x!r})")
            continue
        if conn.execute("SELECT 1 FROM sequences_du_cycle WHERE cycle_code = ? AND code = ?",
                        (CYCLE, x)).fetchone():
            plan["refus"].append(f"{s} → {x} : code d'archive déjà pris dans le cycle 3")
        plan["archives"][s] = x
    plan["exercices"] = _plan_exercices(conn, plan)
    plan["fiches"] = _plan_fiches(conn, plan)
    plan["tests"] = _plan_tests(conn, plan)
    plan["complements"] = _plan_complements(conn, plan["objectifs"], plan["parties"])
    return plan


def _cible_objectif(plan: dict) -> dict:
    return {o["objectif_id"]: o for o in plan["objectifs"]}


def _plan_exercices(conn, plan: dict) -> list[dict]:
    """CV3 — [{id, ancien (« M02/MR03 »), sequence, serie, num (nouveau ou None : reste en
    archive), objectif}] des exercices des séquences Mnn."""
    cibles = _cible_objectif(plan)
    seqs = list(plan["archives"]) or _sequences_mer(conn)
    if not seqs:
        return []
    rows = conn.execute(
        f"SELECT id, sequence, serie_code, num FROM exercices WHERE niveau = ? AND sequence IN "
        f"({','.join('?' * len(seqs))}) ORDER BY sequence, serie_code, num, id",
        [NIVEAU, *seqs]).fetchall()
    out = []
    for eid, seq, serie, num in rows:
        objs = [r[0] for r in conn.execute("SELECT objectif_id FROM objectif_exos WHERE "
                                           "exercice_id = ? ORDER BY ordre", (eid,))]
        if not objs:
            for r in conn.execute(
                    "SELECT ev.objectif_id FROM evaluation_exercices ee JOIN evaluations ev ON "
                    "ev.id = ee.evaluation_id WHERE ee.exercice_id = ?", (eid,)):
                if r[0]:
                    objs.append(r[0])
            for r in conn.execute(
                    "SELECT eo.objectif_id FROM evaluation_exercices ee JOIN "
                    "evaluation_objectifs eo ON eo.evaluation_id = ee.evaluation_id WHERE "
                    "ee.exercice_id = ?", (eid,)):
                objs.append(r[0])
        dest = [cibles[o] for o in objs if o in cibles]
        dest.sort(key=lambda c: (c["sequence"], c["code"]))
        out.append({"id": eid, "ancien": f"{seq}/{serie}{(num or 0):02d}",
                    "ancienne_sequence": seq, "serie": serie, "ancien_num": num,
                    "sequence": dest[0]["sequence"] if dest else None,
                    "objectif": dest[0]["nouveau"] if dest else None,
                    "plusieurs": len({d["sequence"] for d in dest}) > 1})
    # Numérotation à la suite de la série de la séquence d'arrivée.
    suivants: dict = {}
    for e in out:
        if not e["sequence"]:
            e["num"] = None
            continue
        k = (e["sequence"], e["serie"])
        if k not in suivants:
            m = conn.execute("SELECT MAX(num) FROM exercices WHERE niveau = ? AND sequence = ? "
                             "AND serie_code = ?", (NIVEAU, e["sequence"], e["serie"])
                             ).fetchone()[0]
            suivants[k] = int(m or 0)
        suivants[k] += 1
        e["num"] = suivants[k]
        e["nouveau"] = f"{e['sequence']}/{e['serie']}{e['num']:02d}"
    return out


def _plan_fiches(conn, plan: dict) -> list[dict]:
    """CV4 — [{id, titre, ancienne_sequence, sequence, num, objectif_id (posé ou None),
    complete}] des fiches de cours des séquences Mnn."""
    from services.mises_en_route_6e import SUFFIXE_COMPLETE
    cibles = _cible_objectif(plan)
    seqs = list(plan["archives"]) or _sequences_mer(conn)
    if not seqs:
        return []
    out = []
    deja_pose = set()
    for fid, titre, seq, num, oid in conn.execute(
            f"SELECT id, titre, sequence, num_fiche, objectif_id FROM fiches_resume WHERE "
            f"niveau = ? AND sequence IN ({','.join('?' * len(seqs))}) ORDER BY sequence, "
            f"num_fiche, id", [NIVEAU, *seqs]).fetchall():
        objs = [r[0] for r in conn.execute("SELECT objectif_id FROM objectif_fiches WHERE "
                                           "fiche_id = ? ORDER BY ordre", (fid,))]
        if oid and oid not in objs:
            objs.insert(0, oid)
        dest = sorted((cibles[o] for o in objs if o in cibles),
                      key=lambda c: (c["sequence"], c["code"]))
        complete = (titre or "").endswith(SUFFIXE_COMPLETE)
        pose = None
        if dest and not complete and not oid:
            premier = dest[0]["objectif_id"]
            if premier not in deja_pose and conn.execute(
                    "SELECT 1 FROM fiches_resume WHERE objectif_id = ?", (premier,)
                    ).fetchone() is None:
                pose = premier
                deja_pose.add(premier)
        out.append({"id": fid, "titre": titre or "", "ancienne_sequence": seq,
                    "ancien_num": num, "sequence": dest[0]["sequence"] if dest else None,
                    "objectifs": [d["nouveau"] for d in dest], "objectif_pose": pose,
                    "complete": complete})
    suivants: dict = {}
    for f in out:
        if not f["sequence"]:
            f["num"] = None
            continue
        if f["sequence"] not in suivants:
            m = conn.execute("SELECT MAX(num_fiche) FROM fiches_resume WHERE niveau = ? AND "
                             "sequence = ?", (NIVEAU, f["sequence"])).fetchone()[0]
            suivants[f["sequence"]] = int(m or 0)
        suivants[f["sequence"]] += 1
        f["num"] = suivants[f["sequence"]]
    return out


def _plan_tests(conn, plan: dict) -> list[dict]:
    """CV5 — [{id, numero, titre, objectif (nouveau code), action}] des tests courts des
    objectifs convertis : « déjà rattaché » ou « à rattacher »."""
    cibles = _cible_objectif(plan)
    if not cibles:
        return []
    from services.objectifs_mer import colonne_objectif_presente
    col = colonne_objectif_presente(conn)
    out = []
    ids = list(cibles)
    vus = set()
    pris = set()
    if col:
        pris = {r[0] for r in conn.execute("SELECT objectif_id FROM evaluations WHERE "
                                           "objectif_id IS NOT NULL")}
    for ev_id, numero, titre, oid in conn.execute(
            "SELECT DISTINCT ev.id, ev.numero, ev.titre, "
            + ("ev.objectif_id" if col else "NULL")
            + " FROM evaluations ev JOIN evaluation_objectifs eo ON eo.evaluation_id = ev.id "
            f"WHERE eo.objectif_id IN ({','.join('?' * len(ids))}) ORDER BY ev.numero",
            ids).fetchall():
        if ev_id in vus:
            continue
        vus.add(ev_id)
        if oid:
            out.append({"id": ev_id, "numero": numero, "titre": titre or "",
                        "objectif": cibles[oid]["nouveau"] if oid in cibles else oid,
                        "action": "déjà rattaché"})
            continue
        objs = sorted((cibles[r[0]] for r in conn.execute(
            "SELECT objectif_id FROM evaluation_objectifs WHERE evaluation_id = ?", (ev_id,))
            if r[0] in cibles), key=lambda c: (c["sequence"], c["code"]))
        libre = next((c for c in objs if c["objectif_id"] not in pris), None)
        if libre is None:
            out.append({"id": ev_id, "numero": numero, "titre": titre or "",
                        "objectif": objs[0]["nouveau"] if objs else "",
                        "action": "reste libre (ses objectifs ont déjà un test court)"})
            continue
        pris.add(libre["objectif_id"])
        out.append({"id": ev_id, "numero": numero, "titre": titre or "",
                    "objectif": libre["nouveau"], "objectif_id": libre["objectif_id"],
                    "action": "à rattacher"})
    return out


# ── Application ─────────────────────────────────────────────────────────────

def _nid(prefixe: str) -> str:
    return f"{prefixe}_{uuid.uuid4().hex[:8]}"


def _criteres_cours(conn) -> tuple:
    r = conn.execute(
        "SELECT o.nom, o.critere_F, o.critere_A, o.critere_E FROM objectifs o JOIN "
        "sequence_parties p ON p.id = o.partie_id JOIN sequences_par_niveau sn ON "
        "sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? AND o.code = '01' AND "
        "sn.sequence_code NOT LIKE 'X%' ORDER BY sn.sequence_code LIMIT 1", (NIVEAU,)
    ).fetchone()
    if not r:
        return CRITERES_COURS_HABITUELS
    # v0.62.3.1 (CV9) — un champ vide prend la valeur habituelle.
    return tuple((v or "").strip() or d for v, d in zip(r, CRITERES_COURS_HABITUELS))


# v0.62.3.1 (CV9) — valeurs des objectifs « Cours » de 6e (base de l'atelier) et valeurs
# sobres des critères d'un objectif de mise en route sans critère (signalées « à revoir »).
CRITERES_COURS_HABITUELS = ("Connaître le cours", "A noté la trace écrite en classe",
                            "A complété les fiches de cours.",
                            "Sait résumer le cours à l'oral")
CRITERES_SOBRES = {"critere_F": "Réussit seul les exercices de mise en route.",
                   "critere_A": "Réussit le test court."}
CHAMPS_INSTANTANE = {"critere_F": "critere_f", "critere_A": "critere_a"}


def _critere_ancien(conn, ancien: str, champ: str):
    """Critère de l'objectif `Mnn-xx` dans l'instantané le plus récent d'un référentiel de
    mises en route de N09 qui l'a (non vide) : (valeur, référentiel) ou None."""
    if "-" not in ancien:
        return None
    seq, code = ancien.split("-", 1)
    col = CHAMPS_INSTANTANE[champ]
    try:
        r = conn.execute(
            f"SELECT ro.{col}, rn.id FROM referentiel_objectifs ro JOIN referentiel_niveaux rn "
            f"ON rn.id = ro.referentiel_id WHERE rn.niveau = ? AND ro.seq_code = ? AND "
            f"ro.code = ? AND TRIM(COALESCE(ro.{col}, '')) <> '' ORDER BY "
            f"(COALESCE(rn.type_ref, 'principal') = 'mer') DESC, rn.id DESC LIMIT 1",
            (NIVEAU, seq, code)).fetchone()
    except sqlite3.Error:
        return None
    return (r[0].strip(), r[1]) if r else None


def _objectifs_convertis(conn) -> list[dict]:
    """Objectifs issus des mises en route, avec leur place actuelle dans l'atelier (forme
    des lignes `plan["objectifs"]`)."""
    out = []
    try:
        rows = conn.execute(
            "SELECT i.objectif_id, i.ancien_code, sn.sequence_code, p.numero, o.code, o.nom "
            "FROM objectifs_issus_mer i JOIN objectifs o ON o.id = i.objectif_id JOIN "
            "sequence_parties p ON p.id = o.partie_id JOIN sequences_par_niveau sn ON "
            "sn.id = p.sequence_par_niveau_id WHERE i.niveau = ? ORDER BY sn.sequence_code, "
            "o.code", (NIVEAU,)).fetchall()
    except sqlite3.Error:
        return out
    for oid, ancien, seq, partie, code, nom in rows:
        out.append({"ancien": ancien, "objectif_id": oid, "nom": nom or "", "sequence": seq,
                    "partie": partie, "code": code, "nouveau": f"{seq}-{code}"})
    return out


def _plan_complements(conn, objectifs: list[dict], parties_creees: list[dict]) -> dict:
    """CV9 — {criteres: [{objectif_id, etiquette, champ, valeur, source}], a_la_main: [...]}
    pour les objectifs convertis (ou à convertir : mêmes identifiants) et l'objectif « Cours »
    de leurs parties existantes (celles que la conversion crée reçoivent `_criteres_cours`)."""
    out = {"criteres": [], "a_la_main": []}
    from services import objectifs_mer as om
    for o in objectifs:
        r = conn.execute("SELECT nom, critere_F, critere_A FROM objectifs WHERE id = ?",
                         (o["objectif_id"],)).fetchone()
        if r is None:
            continue
        valeurs = {"critere_F": r[1], "critere_A": r[2]}
        for champ, libelle in (("critere_F", "F"), ("critere_A", "A")):
            if (valeurs[champ] or "").strip():
                continue
            anc = _critere_ancien(conn, o["ancien"], champ)
            if anc:
                val, src = anc[0], f"ancienne mise en route ({o['ancien']}, {anc[1]})"
            else:
                val, src = CRITERES_SOBRES[champ], "valeur sobre, à revoir"
            out["criteres"].append({"objectif_id": o["objectif_id"], "etiquette": o["nouveau"],
                                    "champ": champ, "libelle": libelle, "valeur": val,
                                    "source": src})
        if not (r[0] or "").strip():
            out["a_la_main"].append(f"{o['nouveau']} : objectif sans nom")
        if om.fiche_de_cours(conn, o["objectif_id"]) is None:
            out["a_la_main"].append(f"{o['nouveau']} : pas de fiche de cours")
        if not om.exercices_mer(conn, o["objectif_id"]):
            out["a_la_main"].append(f"{o['nouveau']} : pas d'exercice MR")
    # Objectif « Cours » des parties existantes qui reçoivent ces objectifs.
    creees = {(p["sequence"], int(p["numero"])) for p in parties_creees}
    nom_c, cf, ca, _ce = _criteres_cours(conn)
    defauts = {"nom": nom_c, "critere_F": cf, "critere_A": ca}
    vues = set()
    for o in objectifs:
        k = (o["sequence"], int(o["partie"]))
        if k in vues or k in creees:
            continue
        vues.add(k)
        sn = _sn(conn, o["sequence"])
        if sn is None:
            continue
        r = conn.execute(
            "SELECT o.id, o.nom, o.critere_F, o.critere_A FROM objectifs o JOIN "
            "sequence_parties p ON p.id = o.partie_id WHERE p.sequence_par_niveau_id = ? AND "
            "p.numero = ? AND o.code = ?", (sn[0], k[1], f"{k[1] - 1}1")).fetchone()
        if r is None:
            continue
        for champ, libelle, val in (("nom", "nom", r[1]), ("critere_F", "F", r[2]),
                                    ("critere_A", "A", r[3])):
            if not (val or "").strip():
                out["criteres"].append({"objectif_id": r[0],
                                        "etiquette": f"{k[0]}-{k[1] - 1}1 (Cours)",
                                        "champ": champ, "libelle": libelle,
                                        "valeur": defauts[champ],
                                        "source": "objectif « Cours » du niveau"})
    return out


def _appliquer_complements(conn, plan: dict) -> dict:
    comp = plan.get("complements") or {}
    n = 0
    for c in comp.get("criteres", []):
        if c["champ"] not in ("nom", "critere_F", "critere_A"):
            continue
        # Seulement si le champ est encore vide (repassage sûr).
        n += conn.execute(f"UPDATE objectifs SET {c['champ']} = ? WHERE id = ? AND "
                          f"TRIM(COALESCE({c['champ']}, '')) = ''",
                          (c["valeur"], c["objectif_id"])).rowcount
    return {"criteres": n}


def sequences_touchees(conn, plan: dict) -> list[str]:
    seqs = {o["sequence"] for o in plan.get("objectifs", [])}
    seqs |= {o["sequence"] for o in _objectifs_convertis(conn)}
    return sorted(seqs)


def verifier_validation(conn, plan: dict) -> list[dict]:
    """CV9 — contrôle de validation (hook de `v2_edition`) des séquences touchées, **après**
    la conversion / le complément du plan, simulé dans un point de sauvegarde annulé : rien
    n'est écrit. [{sequence, etat, ok, raisons}] ; [] si le plan a des refus."""
    if plan.get("refus"):
        return []
    from services import v2_edition as v2
    out = []
    conn.execute("SAVEPOINT verifier_conversion_mer_6e")
    try:
        appliquer(conn, plan, journal_nom="(simulation)")
        for seq in sequences_touchees(conn, plan):
            sn = _sn(conn, seq)
            if sn is None:
                continue
            try:
                v2._valider_sequence_hook(conn, sn[0])
                out.append({"sequence": seq, "etat": sn[2], "ok": True, "raisons": []})
            except v2.ValidationSequenceErreur as e:
                out.append({"sequence": seq, "etat": sn[2], "ok": False,
                            "raisons": list(getattr(e, "raisons", [str(e)]))})
    finally:
        conn.execute("ROLLBACK TO verifier_conversion_mer_6e")
        conn.execute("RELEASE verifier_conversion_mer_6e")
    return out


def appliquer(conn, plan: dict, maintenant: str | None = None,
              journal_nom: str = "") -> dict:
    """Applique le plan (sans valider la transaction : l'appelant le fait). Retour :
    {objectifs, exercices, fiches, tests, parties, sequences, archives}. Lève
    ConversionErreur si le plan a des refus ou si une table figée a changé."""
    if plan["refus"]:
        raise ConversionErreur("conversion refusée : " + " ; ".join(plan["refus"]))
    if plan["etat"] == "rien_a_faire":
        return {"rien_a_faire": True}
    quand = maintenant or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    avant = _empreinte_tables(conn)
    if plan["etat"] == "a_completer":                    # v0.62.3.1 (CV9) — repassage
        res = _appliquer_complements(conn, plan)
        for t in plan.get("tests", []):
            if t["action"] == "à rattacher":
                conn.execute("UPDATE evaluations SET objectif_id = ? WHERE id = ? AND "
                             "objectif_id IS NULL", (t["objectif_id"], t["id"]))
        res["tests"] = sum(1 for t in plan.get("tests", []) if t["action"] == "à rattacher")
        if _empreinte_tables(conn) != avant:
            raise ConversionErreur("tables figées modifiées : complément annulé", "integrite")
        res["resume"] = (f"complément (v0.62.3.1) : {res['criteres']} champ(s), "
                         f"{res['tests']} test(s) court(s)")
        return res
    migrer(conn)
    from services import mises_en_route_6e as mer6
    mer6.migrer(conn)                                   # sequence_parties.libelle
    from services import fiches_cycle4 as fc4
    fc4.migrer(conn)                                    # archivages_structure
    # 1. Séquences créées (F1).
    for s in plan["sequences"]:
        th = conn.execute("SELECT id FROM themes WHERE cycle_code = ? AND code = ?",
                          (CYCLE, s["theme"])).fetchone()
        r = conn.execute("SELECT id FROM sequences_du_cycle WHERE cycle_code = ? AND code = ?",
                         (CYCLE, s["code"])).fetchone()
        if r is None:
            conn.execute("INSERT INTO sequences_du_cycle (id, cycle_code, code, numero, nom, "
                         "theme_id) VALUES (?,?,?,?,?,?)",
                         (_nid("sc"), CYCLE, s["code"], s["numero"], s["nom"],
                          th[0] if th else None))
        conn.execute("INSERT INTO sequences_par_niveau (id, niveau, sequence_code, etat_code) "
                     "VALUES (?,?,?, 'en_cours')", (_nid("sn"), NIVEAU, s["code"]))
    # 2. Parties créées, avec leur objectif « Cours ».
    nom_c, cf, ca, ce = _criteres_cours(conn)
    for p in plan["parties"]:
        sn = _sn(conn, p["sequence"])
        pid = _nid("pt")
        conn.execute("INSERT INTO sequence_parties (id, sequence_par_niveau_id, numero, "
                     "nb_seances_R_AE, libelle) VALUES (?,?,?,0,?)",
                     (pid, sn[0], p["numero"], p["libelle"]))
        conn.execute("INSERT INTO objectifs (id, partie_id, code, nom, critere_F, critere_A, "
                     "critere_E, nb_seances) VALUES (?,?,?,?,?,?,?,1)",
                     (_nid("ob"), pid, p["cours"], nom_c, cf, ca, ce))
    # 3. Objectifs : même identifiant, nouvelle partie, nouveau code (CV2).
    for o in plan["objectifs"]:
        sn = _sn(conn, o["sequence"])
        pid = conn.execute("SELECT id FROM sequence_parties WHERE sequence_par_niveau_id = ? "
                           "AND numero = ?", (sn[0], o["partie"])).fetchone()[0]
        conn.execute("UPDATE objectifs SET partie_id = ?, code = ? WHERE id = ?",
                     (pid, o["code"], o["objectif_id"]))
        conn.execute("INSERT OR REPLACE INTO objectifs_issus_mer (objectif_id, niveau, "
                     "ancien_code, nouveau_code, converti_le) VALUES (?,?,?,?,?)",
                     (o["objectif_id"], NIVEAU, o["ancien"], o["nouveau"], quand))
    # 4. Exercices (CV3).
    for e in plan["exercices"]:
        if not e["sequence"]:
            continue
        conn.execute("UPDATE exercices SET sequence = ?, num = ? WHERE id = ?",
                     (e["sequence"], e["num"], e["id"]))
        conn.execute("UPDATE objectif_exos SET origin_seq = ?, origin_num = ? WHERE "
                     "exercice_id = ? AND origin_seq = ? AND origin_niveau = ?",
                     (e["sequence"], e["num"], e["id"], e["ancienne_sequence"], NIVEAU))
    # 5. Fiches de cours (CV4).
    for f in plan["fiches"]:
        if not f["sequence"]:
            continue
        conn.execute("UPDATE fiches_resume SET sequence = ?, num_fiche = ? WHERE id = ?",
                     (f["sequence"], f["num"], f["id"]))
        if f["objectif_pose"]:
            conn.execute("UPDATE fiches_resume SET objectif_id = ? WHERE id = ?",
                         (f["objectif_pose"], f["id"]))
    # 6. Tests courts encore libres (CV5).
    for t in plan["tests"]:
        if t["action"] == "à rattacher":
            conn.execute("UPDATE evaluations SET objectif_id = ? WHERE id = ?",
                         (t["objectif_id"], t["id"]))
    # 7. Archive des séquences Mnn (CV6) : codes, numéros, noms ; ce qui reste les suit.
    for m, x in plan["archives"].items():
        n = int(m[1:])
        r = conn.execute("SELECT id, nom FROM sequences_du_cycle WHERE cycle_code = ? AND "
                         "code = ?", (CYCLE, m)).fetchone()
        if r is not None:
            conn.execute("UPDATE sequences_du_cycle SET code = ?, numero = ?, nom = ? WHERE "
                         "id = ?", (x, NUMERO_ARCHIVE_BASE + n,
                                    (r[1] or m) + SUFFIXE_ARCHIVE, r[0]))
        conn.execute("UPDATE sequences_par_niveau SET sequence_code = ? WHERE niveau = ? AND "
                     "sequence_code = ?", (x, NIVEAU, m))
        for table, col in (("exercices", "sequence"), ("fiches_resume", "sequence")):
            conn.execute(f"UPDATE {table} SET {col} = ? WHERE niveau = ? AND {col} = ?",
                         (x, NIVEAU, m))
        conn.execute("UPDATE objectif_exos SET origin_seq = ? WHERE origin_niveau = ? AND "
                     "origin_seq = ?", (x, NIVEAU, m))
    # 7 bis. Compléments pour la validation des séquences (CV9).
    comp = _appliquer_complements(conn, plan)
    # 8. Marque d'archivage du niveau (CV6).
    resume = ("mises en route converties (v0.62.3) : "
              + ", ".join(f"{m}→{x}" for m, x in plan["archives"].items())
              + f" ; {len(plan['objectifs'])} objectif(s) rattaché(s) aux séquences")
    if conn.execute("SELECT 1 FROM archivages_structure WHERE niveau = ?",
                    (NIVEAU,)).fetchone() is None:
        conn.execute("INSERT INTO archivages_structure (niveau, fait_le, journal, resume) "
                     "VALUES (?,?,?,?)", (NIVEAU, quand, journal_nom, resume))
    apres = _empreinte_tables(conn)
    if avant != apres:
        changees = sorted(t for t in avant if avant[t] != apres.get(t))
        raise ConversionErreur("tables figées modifiées (" + ", ".join(changees)
                               + ") : conversion annulée", "integrite")
    return {"objectifs": len(plan["objectifs"]),
            "exercices": sum(1 for e in plan["exercices"] if e["sequence"]),
            "fiches": sum(1 for f in plan["fiches"] if f["sequence"]),
            "tests": sum(1 for t in plan["tests"] if t["action"] == "à rattacher"),
            "parties": len(plan["parties"]), "sequences": len(plan["sequences"]),
            "criteres": comp["criteres"],
            "archives": dict(plan["archives"]), "resume": resume}


# ── Rapport ─────────────────────────────────────────────────────────────────

def _rapport_complements(plan: dict, verification: list | None) -> list[str]:
    L = []
    comp = plan.get("complements") or {}
    if comp.get("criteres"):
        L += ["", f"Compléments pour la validation des séquences ({len(comp['criteres'])}) :"]
        L += [f"  - {c['etiquette']} : {'nom' if c['champ'] == 'nom' else 'critère ' + c['libelle']}"
              f" ← « {c['valeur']} » ({c['source']})" for c in comp["criteres"]]
    if comp.get("a_la_main"):
        L += ["", "À faire dans l'atelier (la conversion ne le complète pas) :"]
        L += [f"  - {x}" for x in comp["a_la_main"]]
    if verification is not None:
        L += ["", "Contrôle de validation des séquences touchées"
              + {"a_faire": " (après conversion, simulé)", "a_completer":
                 " (après complément, simulé)"}.get(plan["etat"], "") + " :"]
        if not verification:
            L.append("  - aucune séquence à contrôler")
        for v in verification:
            L.append(f"  - {v['sequence']} : " + ("validable" if v["ok"] else
                     "NON validable — " + " ; ".join(v["raisons"]))
                     + (" (déjà validée)" if v["etat"] == "valide" else ""))
    return L


def rapport_texte(plan: dict, resultat: dict | None = None,
                  verification: list | None = None) -> str:
    """Rapport précis de chaque déplacement (essai à blanc ou --apply)."""
    L = ["Conversion des mises en route de 6e (v0.62.3.1)", ""]
    if plan["etat"] == "rien_a_faire":
        L += ["Rien à faire."] + [f"  - {x}" for x in plan["infos"]]
        L += _rapport_complements(plan, verification)
        return "\n".join(L) + "\n"
    if plan["etat"] == "a_completer":
        L += ["Déjà convertie : compléments à faire."] + [f"  - {x}" for x in plan["infos"]]
        te = plan.get("tests", [])
        if te:
            L += ["", f"Tests courts à rattacher ({len(te)}) :"]
            L += [f"  - EV{t['numero']:02d} « {t['titre']} » → {t['objectif']}" for t in te]
        L += _rapport_complements(plan, verification)
        if resultat:
            L += ["", "Appliqué : " + json.dumps({k: v for k, v in resultat.items()
                                                   if k != "resume"}, ensure_ascii=False)]
        return "\n".join(L) + "\n"
    if plan["refus"]:
        L.append("REFUS (rien n'est écrit) :")
        L += [f"  - {x}" for x in plan["refus"]]
        L.append("")
    if plan["infos"]:
        L.append("Informations :")
        L += [f"  - {x}" for x in plan["infos"]]
        L.append("")
    if plan["sequences"]:
        L.append("Séquences créées :")
        L += [f"  - {s['code']} « {s['nom']} » (thème {s['theme']}, numéro {s['numero']})"
              for s in plan["sequences"]]
        L.append("")
    if plan["parties"]:
        L.append("Parties créées (avec leur objectif « Cours ») :")
        L += [f"  - {p['sequence']} partie {p['numero']} « {p['libelle']} » (Cours "
              f"{p['sequence']}-{p['cours']})" for p in plan["parties"]]
        L.append("")
    L.append(f"Objectifs rattachés ({len(plan['objectifs'])}) :")
    for o in plan["objectifs"]:
        L.append(f"  - {o['ancien']} → {o['nouveau']} (partie {o['partie']})"
                 + (f" [code d'origine : {o['origine']}]" if o["origine"] else "")
                 + (" [à confirmer]" if o["a_confirmer"] else "")
                 + f" — {o['nom']}")
    if plan["a_confirmer"]:
        L += ["", f"À confirmer ({len(plan['a_confirmer'])}) : rattachement proposé, à modifier "
              "au besoin dans outils/correspondance_mer_6e.json avant --apply :"]
        L += [f"  - {o['ancien']} → {o['nouveau']} : {o['raison']}" for o in plan["a_confirmer"]]
    ex = plan.get("exercices", [])
    if ex:
        L += ["", f"Exercices ({sum(1 for e in ex if e['sequence'])} déplacés) :"]
        for e in ex:
            if e["sequence"]:
                L.append(f"  - {e['ancien']} → {e['nouveau']} ({e['objectif']})"
                         + (" [objectifs dans plusieurs séquences : premier retenu]"
                            if e["plusieurs"] else ""))
            else:
                L.append(f"  - {e['ancien']} : aucun objectif converti, reste dans l'archive")
    fi = plan.get("fiches", [])
    if fi:
        L += ["", f"Fiches de cours ({sum(1 for f in fi if f['sequence'])} déplacées) :"]
        for f in fi:
            if f["sequence"]:
                L.append(f"  - {f['ancienne_sequence']}/FR{(f['ancien_num'] or 0):02d} → "
                         f"{f['sequence']}/FR{f['num']:02d} « {f['titre']} » : "
                         + ("version complète, " if f["complete"] else "")
                         + "fiche de cours de " + ", ".join(f["objectifs"])
                         + (" (objectif désigné)" if f["objectif_pose"] else ""))
            else:
                L.append(f"  - {f['ancienne_sequence']}/FR{(f['ancien_num'] or 0):02d} "
                         f"« {f['titre']} » : attachée à aucun objectif, reste dans l'archive")
    te = plan.get("tests", [])
    if te:
        L += ["", f"Tests courts ({len(te)}) :"]
        L += [f"  - EV{t['numero']:02d} « {t['titre']} » → {t['objectif']} : {t['action']}"
              for t in te]
    if plan["archives"]:
        L += ["", "Archive (rien n'est supprimé) : "
              + ", ".join(f"{m} → {x}" for m, x in plan["archives"].items())]
    L += _rapport_complements(plan, verification)
    L += ["", "Non touchés : référentiels figés (instantanés, publications, PDF figés), "
          "M2026_N09, X2026_N09, base de classe."]
    if resultat:
        L += ["", "Appliqué : " + json.dumps({k: v for k, v in resultat.items()
                                               if k != "resume"}, ensure_ascii=False)]
    return "\n".join(L) + "\n"
