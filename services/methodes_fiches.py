r"""services/methodes_fiches.py — v0.62.2

« **Méthode = objectif** » (décision de Laurent du 6 décembre, 16 h 49 : « méthode =
objectif ! et s'appuie le cas échéant sur notion pour expliquer ») : la fiche de cours d'un
objectif **est** sa méthode ; les livrets « Notions et méthodes » s'en servent tels quels ;
**les anciens référentiels Notions/Méthodes (dont ceux utilisés en classe cette année, PDF
figés compris) ne changent pas** : la fusion vaut pour les référentiels 2027-2028 et
suivants (`doc/redemarrage_v0_62_2.md`).

Constat de l'audit (base d'essai du 1er décembre) : les 157 atomes Méthode du cycle 4 sont
tous rangés dans les séquences d'**archive** Xnn (structure de 2025, archivage v0.59) et
reliés aux objectifs de cette archive (`objectifs.methode_id`) ; les objectifs du
référentiel 2027-2028 (A1…E1) n'ont aucune méthode liée, et chacun a déjà sa fiche de cours,
**rédigée à partir de ces méthodes** par les lots (inventaires de l'étape 3, rubrique
« Fiche de cours » de chaque objectif : « N11/A1/M1 … ; M1 et M5 réécrites en sections de
fiche »). La
correspondance méthode → objectif n'est donc pas en base : elle vient des inventaires.

Décisions :

  - **MF1 Portée** — référentiels dont l'année est 2027-2028 ou suivante (`version`
    « 2027… », ou année « 2027-2028 » d'un externe) : `fusion(conn, ref_id)`. Les autres
    (2025, 2026, historiques) lisent les atomes Méthode comme avant.
  - **MF2 Correspondance** — `outils/methodes_objectifs_2027.json`, extrait des trois
    inventaires de l'étape 3 (4e, 5e, 3e) : pour chaque objectif 2027-2028, les méthodes
    que sa fiche de cours reprend, en codes des inventaires (« N11/A1/M1 ») et en code
    d'archive (« N11/X03/M1 » : A1 ← S03 → X03, `outils/correspondance_codes_2027.json`).
    Résolution en base : objectif (niveau, séquence, code), méthode (niveau, Xnn, numéro).
  - **MF3 Méthode évidente** — citée par **un seul** objectif : reprise. Citée par
    plusieurs objectifs (une méthode partagée entre produit et quotient, ou reprise en 5e
    et en 4e) : **à trancher par Laurent** (rapport), sauf si une citation porte
    `"principale": true` dans le fichier ; jamais citée : **sans objectif** (rapport) ;
    objectif ou méthode introuvable : signalé.
  - **MF4 Reprise sans perte** — table d'atelier `objectif_methodes_reprises` (objectif,
    méthode, action, date) ; une fiche de cours existante n'est **jamais modifiée** (déjà
    rédigée à partir de la méthode : action `deja_dans_la_fiche`) ; un objectif sans fiche
    de cours en reçoit une, en cours, titre = intitulé, une section « Méthode » par méthode
    reprise (corps de la méthode : action `fiche_creee`). La méthode reste en base,
    intacte : les anciens référentiels la lisent toujours. Idempotent.
  - **MF5 Livrets « Notions et méthodes » d'un référentiel 2027-2028 et suivants** —
    livret de cours (récap des notions et méthodes) et livret de séquence du modèle
    « Notions et méthodes » : la partie « Savoir-faire » est faite des **fiches de cours**
    des objectifs de la séquence (version complète), à la place des atomes Méthode.
    Référentiel d'avant 2027-2028, ou sans référentiel (atelier) : inchangé.
  - **MF6 Atelier Objectif** — les méthodes reprises s'affichent pour mémoire, comme
    l'ancienne méthode liée (AO1).
"""
from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

ANNEE_FUSION = 2027
FICHIER_CORRESPONDANCE = (Path(__file__).resolve().parent.parent / "outils"
                          / "methodes_objectifs_2027.json")
TABLE = "objectif_methodes_reprises"
ACTIONS = ("deja_dans_la_fiche", "fiche_creee")
LIBELLES_ACTIONS = {"deja_dans_la_fiche": "déjà rédigée dans la fiche de cours",
                    "fiche_creee": "fiche de cours créée à partir de la méthode"}

SCHEMA = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    objectif_id TEXT NOT NULL REFERENCES objectifs(id) ON DELETE CASCADE,
    methode_id  TEXT NOT NULL,
    action      TEXT NOT NULL DEFAULT 'deja_dans_la_fiche',
    date        TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (objectif_id, methode_id)
);
"""


class MethodesFichesErreur(ValueError):
    pass


def _tables(conn) -> set:
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def migrer(conn) -> list[str]:
    """Table d'atelier vide (base qui a objectifs et méthodes ; jamais une base de classe)."""
    t = _tables(conn)
    if TABLE not in t and {"objectifs", "methodes"} <= t:
        conn.executescript(SCHEMA)
        return [TABLE]
    return []


# ── MF1 Portée ───────────────────────────────────────────────────────────────

def annee_du_referentiel(conn, ref_id: str | None) -> int | None:
    """Première année scolaire du référentiel (2027 pour « 2027-2028 ») ; None inconnue."""
    if not ref_id:
        return None
    try:
        r = conn.execute("SELECT * FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    except sqlite3.Error:
        return None
    if r is None:
        return None
    d = dict(r) if hasattr(r, "keys") else {}
    for v in (d.get("version"), d.get("annee")):
        m = re.match(r"\s*(\d{4})", str(v or ""))
        if m:
            return int(m.group(1))
    return None


def fusion(conn, ref_id: str | None) -> bool:
    """MF1 — « méthode = objectif » s'applique-t-il à ce référentiel ?"""
    a = annee_du_referentiel(conn, ref_id)
    return a is not None and a >= ANNEE_FUSION


# ── MF5 Fiches de cours d'une séquence, à la place des méthodes ──────────────

PAQUET_FICHES = "seqenseigne-style6e"


def fiches_de_sequence(conn, niveau: str, sequence: str) -> list[dict]:
    """Fiches de cours de la séquence, dans l'ordre des objectifs (puis numéro)."""
    from services.livret_sequence_6e import _fiche
    ids = [r[0] for r in conn.execute(
        "SELECT f.id FROM fiches_resume f LEFT JOIN objectifs o ON o.id = f.objectif_id "
        "WHERE f.niveau = ? AND f.sequence = ? ORDER BY COALESCE(o.code, 'zz'), f.num_fiche, "
        "f.id", (niveau, sequence))]
    return [f for f in (_fiche(conn, i) for i in ids) if f]


def latex_fiche_methode(fiche: dict) -> str:
    """Une fiche de cours, version complète, dans le livret « Notions et méthodes »."""
    from services.livret_sequence_6e import latex_fiche
    return ("\\begin{seqFicheResumeSix}{" + (fiche.get("titre") or "") + "}\n"
            + latex_fiche(fiche) + "\n\\end{seqFicheResumeSix}")


def methodes_depuis_fiches(conn, niveau: str, sequence: str) -> list[tuple[str, str]]:
    """MF5 — [(titre, tex)] : la « méthode » de chaque objectif = sa fiche de cours."""
    return [(f.get("titre") or "", latex_fiche_methode(f))
            for f in fiches_de_sequence(conn, niveau, sequence)]


PREAMBULE_FICHES = r"\seqVersionComplete"


# ── MF2, MF3 Correspondance ──────────────────────────────────────────────────

def charger_correspondance(chemin: Path | None = None) -> dict:
    p = Path(chemin or FICHIER_CORRESPONDANCE)
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise MethodesFichesErreur(f"correspondance illisible : {p} ({e})") from None


def _objectif_id(conn, niveau: str, sequence: str, code: str) -> str | None:
    r = conn.execute("SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id = o.partie_id "
                     "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE "
                     "sn.niveau = ? AND sn.sequence_code = ? AND o.code = ?",
                     (niveau, sequence, code)).fetchone()
    return r[0] if r else None


def _methode(conn, niveau: str, archive: str, num: int) -> dict | None:
    r = conn.execute("SELECT id, titre FROM methodes WHERE niveau = ? AND sequence = ? AND "
                     "CAST(num_methode AS INTEGER) = ?", (niveau, archive, int(num))).fetchone()
    return {"id": r[0], "titre": r[1] or "", "code": f"{niveau}/{archive}/M{int(num)}"} \
        if r else None


def _fiche_de(conn, objectif_id: str) -> dict | None:
    from services.objectifs_mer import fiche_de_cours
    return fiche_de_cours(conn, objectif_id)


def plan(conn, correspondance: dict | None = None) -> dict:
    """Ce que ferait la reprise (n'écrit rien) :
    {reprises: [{objectif, objectif_id, intitule, methode, methode_id, titre_methode,
    action, deja}], a_trancher: [{methode, titre, objectifs}], sans_objectif: [{methode,
    titre}], introuvables: [str], par_objectif: {objectif: [méthodes]}}."""
    corr = correspondance if correspondance is not None else charger_correspondance()
    out = {"reprises": [], "a_trancher": [], "sans_objectif": [], "introuvables": [],
           "objectifs_sans_fiche": []}
    citations: dict = {}
    titres: dict = {}
    for niveau, objectifs in (corr.get("niveaux") or {}).items():
        for o in objectifs:
            etiq = f"{niveau}/{o['sequence']}-{o['objectif']}"
            oid = _objectif_id(conn, niveau, o["sequence"], o["objectif"])
            if oid is None and o.get("methodes"):
                out["introuvables"].append(f"objectif {etiq} absent de l'atelier")
                continue
            for m in o.get("methodes") or []:
                meth = _methode(conn, m["niveau"], m["archive"], m["num"])
                if meth is None:
                    out["introuvables"].append(f"méthode {m['niveau']}/{m['archive']}/M"
                                               f"{m['num']} ({m.get('code_inventaire', '')}, "
                                               f"citée par {etiq}) absente de l'atelier")
                    continue
                titres[meth["id"]] = (meth["code"], meth["titre"])
                citations.setdefault(meth["id"], []).append(
                    {"objectif": etiq, "objectif_id": oid, "intitule": o.get("intitule", ""),
                     "principale": bool(m.get("principale"))})
    deja = _reprises_existantes(conn)
    for mid, cits in citations.items():
        code, titre = titres[mid]
        uniques = {c["objectif_id"]: c for c in cits}
        choix = list(uniques.values())
        if len(choix) > 1:
            princ = [c for c in choix if c["principale"]]
            if len(princ) != 1:
                out["a_trancher"].append({"methode": code, "titre": titre,
                                          "objectifs": sorted(c["objectif"] for c in choix)})
                continue
            choix = princ
        c = choix[0]
        a_fiche = _fiche_de(conn, c["objectif_id"]) is not None
        out["reprises"].append({"objectif": c["objectif"], "objectif_id": c["objectif_id"],
                                "intitule": c["intitule"], "methode": code, "methode_id": mid,
                                "titre_methode": titre,
                                "action": "deja_dans_la_fiche" if a_fiche else "fiche_creee",
                                "deja": (c["objectif_id"], mid) in deja})
    out["reprises"].sort(key=lambda r: (r["objectif"], r["methode"]))
    out["a_trancher"].sort(key=lambda r: r["methode"])
    # Méthodes jamais citées (niveaux de la correspondance).
    niveaux = sorted({m["niveau"] for objs in (corr.get("niveaux") or {}).values()
                      for o in objs for m in o.get("methodes") or []})
    if niveaux:
        q = ",".join("?" * len(niveaux))
        for mid, niv, seq, num, titre in conn.execute(
                f"SELECT id, niveau, sequence, num_methode, titre FROM methodes WHERE niveau IN "
                f"({q}) ORDER BY niveau, sequence, CAST(num_methode AS INTEGER)", niveaux):
            if mid not in citations:
                out["sans_objectif"].append({"methode": f"{niv}/{seq}/M{num}",
                                             "titre": titre or ""})
    out["objectifs_sans_fiche"] = sorted({r["objectif"] for r in out["reprises"]
                                          if r["action"] == "fiche_creee"})
    return out


def _reprises_existantes(conn) -> set:
    if TABLE not in _tables(conn):
        return set()
    return {(r[0], r[1]) for r in conn.execute(f"SELECT objectif_id, methode_id FROM {TABLE}")}


# ── MF4 Application ──────────────────────────────────────────────────────────

def _creer_fiche(conn, objectif_id: str, methodes: list[dict]) -> str:
    """Fiche de cours (en cours) d'un objectif qui n'en a pas : une section « Méthode »
    par méthode reprise (corps intact)."""
    from services import fiches_resume as fr
    o = conn.execute("SELECT nom FROM objectifs WHERE id = ?", (objectif_id,)).fetchone()
    sections = []
    for m in methodes:
        corps = conn.execute("SELECT corps FROM methodes WHERE id = ?",
                             (m["methode_id"],)).fetchone()
        sections.append({"titre": "Méthode" if len(methodes) == 1
                         else f"Méthode : {m['titre_methode']}",
                         "items": [(corps[0] if corps else "") or ""]})
    f = fr.creer_fiche(conn, objectif_id=objectif_id, titre=(o[0] if o else "") or "Méthode",
                       sections=sections)
    return f["id"] if isinstance(f, dict) else f


def appliquer(conn, correspondance: dict | None = None) -> dict:
    """MF4 — applique le plan (idempotent) ; retourne le plan calculé avant l'écriture,
    avec `ecrites` = nombre de reprises enregistrées."""
    migrer(conn)
    p = plan(conn, correspondance)
    maintenant = datetime.now().isoformat(timespec="seconds")
    a_creer: dict = {}
    for r in p["reprises"]:
        if r["deja"]:
            continue
        if r["action"] == "fiche_creee":
            a_creer.setdefault(r["objectif_id"], []).append(r)
    for oid, lst in a_creer.items():
        if _fiche_de(conn, oid) is None:
            _creer_fiche(conn, oid, lst)
    n = 0
    for r in p["reprises"]:
        if r["deja"]:
            continue
        conn.execute(f"INSERT OR IGNORE INTO {TABLE} (objectif_id, methode_id, action, date) "
                     "VALUES (?, ?, ?, ?)", (r["objectif_id"], r["methode_id"], r["action"],
                                            maintenant))
        n += 1
    p["ecrites"] = n
    return p


# ── MF6 Lecture (atelier Objectif) ───────────────────────────────────────────

def reprises_de_l_objectif(conn, objectif_id: str) -> list[dict]:
    """[{id, code, titre, action, libelle_action}] des méthodes reprises dans la fiche de
    cours de l'objectif ([] sans table)."""
    if TABLE not in _tables(conn):
        return []
    out = []
    for mid, action in conn.execute(f"SELECT methode_id, action FROM {TABLE} WHERE "
                                    "objectif_id = ? ORDER BY methode_id", (objectif_id,)):
        r = conn.execute("SELECT titre, niveau, sequence, num_methode FROM methodes WHERE id = ?",
                         (mid,)).fetchone()
        out.append({"id": mid, "titre": (r[0] if r else "") or "",
                    "code": f"{r[1]}/{r[2]}/M{r[3]}" if r else mid, "action": action,
                    "libelle_action": LIBELLES_ACTIONS.get(action, action)})
    out.sort(key=lambda d: d["code"])
    return out


def texte_plan(p: dict, appliquer_: bool) -> str:
    L = []
    verbe = "reprises" if appliquer_ else "à reprendre"
    nouvelles = [r for r in p["reprises"] if not r["deja"]]
    L.append(f"Méthodes {verbe} dans la fiche de cours de leur objectif : {len(nouvelles)}"
             f" (déjà enregistrées : {len(p['reprises']) - len(nouvelles)})")
    for r in p["reprises"]:
        L.append(f"  - {r['methode']} « {r['titre_methode']} » → {r['objectif']} : "
                 f"{LIBELLES_ACTIONS[r['action']]}" + (" (déjà enregistrée)" if r["deja"] else ""))
    L.append(f"Méthodes à trancher (citées par plusieurs objectifs) : {len(p['a_trancher'])}")
    for r in p["a_trancher"]:
        L.append(f"  - {r['methode']} « {r['titre']} » : {', '.join(r['objectifs'])}")
    L.append(f"Méthodes sans objectif 2027-2028 (non reprises) : {len(p['sans_objectif'])}")
    for r in p["sans_objectif"]:
        L.append(f"  - {r['methode']} « {r['titre']} »")
    if p["introuvables"]:
        L.append(f"Introuvables : {len(p['introuvables'])}")
        for t in p["introuvables"]:
            L.append(f"  - {t}")
    L.append("Pour trancher : dans outils/methodes_objectifs_2027.json, ajouter "
             "\"principale\": true à la citation retenue (ou retirer les autres), puis relancer.")
    return "\n".join(L)
