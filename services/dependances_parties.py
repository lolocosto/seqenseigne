r"""services/dependances_parties.py — v0.62.0

**Dépendances entre parties d'un même niveau** (atelier ; `doc/redemarrage_v0_62_0.md`,
cadrage des progressions § 6 question 9, décisions du 6 décembre).

Référentiel et progression sont disjoints : le référentiel n'impose aucun ordre, seulement des
dépendances (« la partie A4-P1 suppose la partie A1-P1 : A4-12 → A1-04 »). Elles étaient écrites
dans les documents de conception (`ref4e_v1.md`, `ref5e_v1.md`, `ref3e_v1.md`, `seances_6e.md`)
et dans aucune table. Le champ « séquences précédentes » (`partie_precedences`,
`sequence_par_niveau_precedences`) sert à autre chose : les prérequis d'un **niveau précédent**
(récupérer des exercices en révision) ; il n'est pas touché.

Décisions :

  - **DP1 Stockage** — table d'atelier `partie_dependances` : partie qui dépend (`partie_id`),
    partie requise (`requise_id`), toutes deux des parties (`sequence_parties`) de séquences
    du **même niveau** et du même périmètre (principal ou mises en route) ; objectif en cause,
    facultatif, des deux côtés (`objectif` : code d'un objectif de la partie qui dépend,
    `objectif_requis` : code d'un objectif de la partie requise, « 12 », « 04 ») ; commentaire
    libre. Une partie supprimée emporte ses dépendances (ON DELETE CASCADE).
  - **DP2 Contrôles** — refus : parties inconnues, d'un autre niveau ou d'un autre périmètre,
    partie qui dépend d'elle-même, objectif absent de sa partie, doublon (mêmes parties, mêmes
    objectifs), **cycle** (la partie requise suppose déjà, directement ou non, la partie qui
    dépend : aucune progression ne pourrait respecter les deux).
  - **DP3 Données de niveau** — comme les séances (décision S1 de la v0.61.3), les dépendances
    sont des données de progression, pas du contenu : elles se saisissent quel que soit l'état
    du référentiel (même verrouillé) et ne changent ni la validation des séquences ni les
    documents. Elles voyagent dans le format d'échange 1.8 (bloc `dependances`) : un référentiel
    figé les reçoit par « Compléter la publication (1.8) » (`services/donnees_progression.py`).
  - **DP4 Import** — depuis un fichier JSON en codes de la base (« A2-P1 », objectifs
    « A2-03 ») : `outils/importer_dependances.py` (essai à blanc, puis `--apply`), idempotent :
    une dépendance déjà présente n'est pas réécrite ; une dépendance de la base absente du
    fichier est signalée et gardée.
  - **DP5 Côté classe** — avertissement seulement, jamais de blocage (question 9 du cadrage) :
    rien dans cette version (lecture seule des dépendances reçues).
"""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone

DDL = """
CREATE TABLE IF NOT EXISTS partie_dependances (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    partie_id       TEXT NOT NULL REFERENCES sequence_parties(id) ON DELETE CASCADE,
    requise_id      TEXT NOT NULL REFERENCES sequence_parties(id) ON DELETE CASCADE,
    objectif        TEXT NOT NULL DEFAULT '',
    objectif_requis TEXT NOT NULL DEFAULT '',
    commentaire     TEXT NOT NULL DEFAULT '',
    cree_le         TEXT NOT NULL DEFAULT '',
    UNIQUE (partie_id, requise_id, objectif, objectif_requis)
)"""

RE_PARTIE = re.compile(r"^\s*([A-Z]\d{1,2}|M\d{2})\s*-\s*P\s*(\d+)\s*$", re.IGNORECASE)
RE_OBJECTIF = re.compile(r"^\s*(?:([A-Z]\d{1,2}|M\d{2})\s*-\s*)?(\d{2})\s*$", re.IGNORECASE)
LONGUEUR_COMMENTAIRE = 500


class DependanceErreur(ValueError):
    def __init__(self, message: str, code: str = "dependance_invalide", statut: int = 400):
        super().__init__(message)
        self.code = code
        self.statut = statut


def _table_existe(conn, nom: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                        (nom,)).fetchone() is not None


def migrer(conn) -> list[str]:
    """Crée la table (base d'atelier ou partagée seulement : il faut `sequence_parties`)."""
    if not _table_existe(conn, "sequence_parties") or _table_existe(conn, "partie_dependances"):
        return []
    conn.execute(DDL)
    return ["partie_dependances"]


def disponible(conn) -> bool:
    return _table_existe(conn, "partie_dependances")


# ── Parties ────────────────────────────────────────────────────────────────

def code_partie(sequence: str, numero: int) -> str:
    return f"{sequence}-P{int(numero)}"


def _perimetre(sequence: str) -> str:
    from services.mises_en_route_6e import est_sequence_mer
    return "mer" if est_sequence_mer(sequence) else "principal"


def _sequences(conn, niveau: str, type_ref: str) -> list[dict]:
    """`sequences_du_perimetre` (lignes nommées exigées, quelle que soit la connexion)."""
    from services.referentiels_internes import sequences_du_perimetre
    rf = conn.row_factory
    conn.row_factory = sqlite3.Row
    try:
        return sequences_du_perimetre(conn, niveau, type_ref or "principal")
    finally:
        conn.row_factory = rf


def parties_du_niveau(conn, niveau: str, type_ref: str = "principal") -> list[dict]:
    """Parties des séquences du niveau dans le périmètre (principal : hors archives Xnn et
    mises en route Mnn ; mer : Mnn), dans l'ordre du cycle :
    [{id, code « A1-P1 », sequence, numero, libelle, objectifs: [{code, nom}]}]."""
    out = []
    for s in _sequences(conn, niveau, type_ref):
        for pid, num, lib in conn.execute(
                "SELECT id, numero, COALESCE(libelle, '') FROM sequence_parties WHERE "
                "sequence_par_niveau_id = ? ORDER BY numero", (s["sn_id"],)).fetchall():
            objs = [{"code": r[0], "nom": r[1] or ""} for r in conn.execute(
                "SELECT code, nom FROM objectifs WHERE partie_id = ? ORDER BY code", (pid,))]
            out.append({"id": pid, "code": code_partie(s["code"], num), "sequence": s["code"],
                        "numero": int(num), "libelle": lib, "objectifs": objs})
    return out


def _partie(conn, partie_id: str) -> dict | None:
    r = conn.execute(
        "SELECT p.id, p.numero, sn.niveau, sn.sequence_code FROM sequence_parties p "
        "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE p.id = ?",
        (partie_id,)).fetchone()
    if r is None:
        return None
    return {"id": r[0], "numero": int(r[1]), "niveau": r[2], "sequence": r[3],
            "code": code_partie(r[3], r[1])}


def resoudre_partie(conn, niveau: str, code: str) -> dict:
    """« A2-P1 » (niveau donné) → partie ; DependanceErreur si illisible ou absente."""
    m = RE_PARTIE.match(code or "")
    if not m:
        raise DependanceErreur(f"partie « {code} » illisible (attendu A1-P1)")
    seq, num = m.group(1).upper(), int(m.group(2))
    r = conn.execute(
        "SELECT p.id FROM sequence_parties p JOIN sequences_par_niveau sn "
        "ON sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? AND sn.sequence_code = ? "
        "AND p.numero = ?", (niveau, seq, num)).fetchone()
    if r is None:
        raise DependanceErreur(f"partie {seq}-P{num} absente du niveau {niveau}",
                               "partie_inconnue", 404)
    return _partie(conn, r[0])


def _code_objectif(valeur, partie: dict, cote: str) -> str:
    """Code d'objectif normalisé (« 03 ») ; accepte « 03 » ou « A2-03 » (séquence de la
    partie). '' si vide. Refus si l'objectif n'est pas dans la partie."""
    v = (valeur or "").strip() if isinstance(valeur, str) or valeur is None else str(valeur)
    if not v:
        return ""
    m = RE_OBJECTIF.match(v)
    if not m:
        raise DependanceErreur(f"objectif « {v} » illisible (attendu 03 ou A2-03)")
    if m.group(1) and m.group(1).upper() != partie["sequence"]:
        raise DependanceErreur(f"objectif {v} : pas dans la séquence {partie['sequence']} "
                               f"({cote})")
    return m.group(2)


def _verifier_objectif(conn, partie: dict, code: str, cote: str) -> None:
    if code and conn.execute("SELECT 1 FROM objectifs WHERE partie_id = ? AND code = ?",
                             (partie["id"], code)).fetchone() is None:
        raise DependanceErreur(f"objectif {partie['sequence']}-{code} absent de la partie "
                               f"{partie['code']} ({cote})", "objectif_inconnu")


# ── Lecture ────────────────────────────────────────────────────────────────

def _ligne(r) -> dict:
    d = {"id": r["id"], "partie_id": r["partie_id"], "requise_id": r["requise_id"],
         "partie": code_partie(r["seq_a"], r["num_a"]),
         "requiert": code_partie(r["seq_b"], r["num_b"]),
         "objectif": r["objectif"] or "", "objectif_requis": r["objectif_requis"] or "",
         "commentaire": r["commentaire"] or "", "niveau": r["niveau"]}
    d["objectif_code"] = f"{r['seq_a']}-{d['objectif']}" if d["objectif"] else ""
    d["objectif_requis_code"] = (f"{r['seq_b']}-{d['objectif_requis']}"
                                 if d["objectif_requis"] else "")
    return d


_SELECT = (
    "SELECT d.*, sa.sequence_code AS seq_a, pa.numero AS num_a, sb.sequence_code AS seq_b, "
    "pb.numero AS num_b, sa.niveau AS niveau FROM partie_dependances d "
    "JOIN sequence_parties pa ON pa.id = d.partie_id "
    "JOIN sequences_par_niveau sa ON sa.id = pa.sequence_par_niveau_id "
    "JOIN sequence_parties pb ON pb.id = d.requise_id "
    "JOIN sequences_par_niveau sb ON sb.id = pb.sequence_par_niveau_id ")


def lister(conn, niveau: str, type_ref: str = "principal") -> list[dict]:
    """Dépendances du niveau (périmètre donné), dans l'ordre du cycle des parties qui
    dépendent, puis des parties requises."""
    if not disponible(conn):
        return []
    parties = parties_du_niveau(conn, niveau, type_ref)
    rang = {p["id"]: i for i, p in enumerate(parties)}
    conn_rf = conn.row_factory
    conn.row_factory = sqlite3.Row
    try:
        rows = [_ligne(r) for r in conn.execute(_SELECT + "WHERE sa.niveau = ?", (niveau,))]
    finally:
        conn.row_factory = conn_rf
    rows = [d for d in rows if d["partie_id"] in rang and d["requise_id"] in rang]
    rows.sort(key=lambda d: (rang[d["partie_id"]], rang[d["requise_id"]], d["objectif"],
                             d["objectif_requis"], d["id"]))
    return rows


def graphe(conn, niveau: str, type_ref: str = "principal") -> dict:
    """{partie_id: {requise_id, …}}."""
    g: dict = {}
    for d in lister(conn, niveau, type_ref):
        g.setdefault(d["partie_id"], set()).add(d["requise_id"])
    return g


def _atteint(g: dict, depart: str, cible: str) -> bool:
    """Un chemin depart → … → cible existe-t-il dans le graphe « suppose » ?"""
    vus, pile = set(), [depart]
    while pile:
        x = pile.pop()
        if x == cible:
            return True
        if x in vus:
            continue
        vus.add(x)
        pile.extend(g.get(x, ()))
    return False


# ── Écriture ───────────────────────────────────────────────────────────────

def preparer(conn, partie_id: str, requise_id: str, objectif=None, objectif_requis=None,
             commentaire=None, graphe_courant: dict | None = None) -> dict:
    """DP1-DP2 — Valide une dépendance (sans rien écrire) ; retourne les valeurs normalisées
    {partie, requise, objectif, objectif_requis, commentaire, existe}. `existe` : même
    dépendance déjà en base (l'import l'ignore, l'ajout manuel la refuse)."""
    if not disponible(conn):
        raise DependanceErreur("dépendances indisponibles dans cette base (base de classe ?)",
                               "indisponible", 409)
    a, b = _partie(conn, partie_id), _partie(conn, requise_id)
    if a is None or b is None:
        raise DependanceErreur("partie introuvable", "partie_inconnue", 404)
    if a["niveau"] != b["niveau"]:
        raise DependanceErreur(f"{a['code']} ({a['niveau']}) et {b['code']} ({b['niveau']}) : "
                               "une dépendance relie deux parties du même niveau")
    if _perimetre(a["sequence"]) != _perimetre(b["sequence"]):
        raise DependanceErreur(f"{a['code']} et {b['code']} : l'une est une mise en route, "
                               "l'autre non (référentiels différents)")
    if a["id"] == b["id"]:
        raise DependanceErreur(f"{a['code']} ne peut pas dépendre d'elle-même")
    o = _code_objectif(objectif, a, "partie qui dépend")
    orq = _code_objectif(objectif_requis, b, "partie requise")
    _verifier_objectif(conn, a, o, "partie qui dépend")
    _verifier_objectif(conn, b, orq, "partie requise")
    com = " ".join(str(commentaire or "").split())[:LONGUEUR_COMMENTAIRE]
    existe = conn.execute(
        "SELECT id FROM partie_dependances WHERE partie_id = ? AND requise_id = ? AND "
        "objectif = ? AND objectif_requis = ?", (a["id"], b["id"], o, orq)).fetchone()
    g = graphe(conn, a["niveau"], _perimetre(a["sequence"])) if graphe_courant is None \
        else graphe_courant
    if not existe and _atteint(g, b["id"], a["id"]):
        raise DependanceErreur(f"cycle : {b['code']} suppose déjà {a['code']} (directement ou "
                               "par d'autres parties) ; aucune progression ne respecterait les "
                               "deux", "cycle", 409)
    return {"partie": a, "requise": b, "objectif": o, "objectif_requis": orq,
            "commentaire": com, "existe": existe[0] if existe else None}

def _inserer(conn, v: dict) -> int:
    maintenant = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        "INSERT INTO partie_dependances (partie_id, requise_id, objectif, objectif_requis, "
        "commentaire, cree_le) VALUES (?,?,?,?,?,?)",
        (v["partie"]["id"], v["requise"]["id"], v["objectif"], v["objectif_requis"],
         v["commentaire"], maintenant))
    return cur.lastrowid


def ajouter(conn, partie_id: str, requise_id: str, objectif=None, objectif_requis=None,
            commentaire=None) -> dict:
    """Ajout manuel (atelier Référentiel › Dépendances) : refus d'un doublon (409)."""
    v = preparer(conn, partie_id, requise_id, objectif, objectif_requis, commentaire)
    if v["existe"]:
        raise DependanceErreur(f"{v['partie']['code']} suppose déjà {v['requise']['code']} "
                               "(mêmes objectifs)", "doublon", 409)
    nid = _inserer(conn, v)
    return lire(conn, nid)


def lire(conn, dep_id: int) -> dict:
    conn_rf = conn.row_factory
    conn.row_factory = sqlite3.Row
    try:
        r = conn.execute(_SELECT + "WHERE d.id = ?", (int(dep_id),)).fetchone()
    finally:
        conn.row_factory = conn_rf
    if r is None:
        raise DependanceErreur(f"dépendance {dep_id} introuvable", "introuvable", 404)
    return _ligne(r)


def retirer(conn, dep_id: int) -> dict:
    d = lire(conn, dep_id)
    conn.execute("DELETE FROM partie_dependances WHERE id = ?", (int(dep_id),))
    return d


def modifier_commentaire(conn, dep_id: int, commentaire) -> dict:
    lire(conn, dep_id)
    conn.execute("UPDATE partie_dependances SET commentaire = ? WHERE id = ?",
                 (" ".join(str(commentaire or "").split())[:LONGUEUR_COMMENTAIRE], int(dep_id)))
    return lire(conn, dep_id)


# ── Import (DP4) ───────────────────────────────────────────────────────────

FORMAT_FICHIER = "seqenseigne.dependances"


def lire_fichier(donnees: dict) -> dict:
    """Valide l'enveloppe du fichier : {niveau: [entrée, …]}."""
    if not isinstance(donnees, dict) or donnees.get("format") != FORMAT_FICHIER:
        raise DependanceErreur(f"fichier de dépendances attendu (format « {FORMAT_FICHIER} »)")
    niveaux = donnees.get("niveaux")
    if not isinstance(niveaux, dict):
        raise DependanceErreur("clé « niveaux » absente ou invalide")
    for niv, liste in niveaux.items():
        if not re.fullmatch(r"N\d{2}", str(niv)) or not isinstance(liste, list):
            raise DependanceErreur(f"niveau « {niv} » : liste d'entrées attendue")
    return niveaux


def importer(conn, donnees: dict, niveaux: list[str] | None = None,
             appliquer: bool = False) -> dict:
    """DP4 — Import idempotent. Retourne {niveaux: {N11: {ajoutees, presentes, erreurs,
    hors_fichier}}, nb_ajoutees, nb_erreurs}. Rien n'est écrit si `appliquer` est faux.
    Une entrée en erreur n'empêche pas les autres (elle est rapportée)."""
    par_niveau = lire_fichier(donnees)
    rapport: dict = {"niveaux": {}, "nb_ajoutees": 0, "nb_presentes": 0, "nb_erreurs": 0}
    for niv, entrees in sorted(par_niveau.items()):
        if niveaux and niv not in niveaux:
            continue
        r = {"ajoutees": [], "presentes": [], "erreurs": [], "hors_fichier": []}
        vus_fichier: set = set()
        g = {k: set(v) for k, v in graphe(conn, niv).items()}
        for k, e in enumerate(entrees, start=1):
            etiquette = (f"{e.get('partie', '?')} → {e.get('requiert', '?')}"
                         + (f" ({e.get('objectif') or '—'} → {e.get('objectif_requis') or '—'})"
                            if e.get("objectif") or e.get("objectif_requis") else ""))
            try:
                a = resoudre_partie(conn, niv, e.get("partie", ""))
                b = resoudre_partie(conn, niv, e.get("requiert", ""))
                v = preparer(conn, a["id"], b["id"], e.get("objectif"), e.get("objectif_requis"),
                             e.get("commentaire"), graphe_courant=g)
            except DependanceErreur as ex:
                r["erreurs"].append(f"entrée {k} ({etiquette}) : {ex}")
                continue
            cle = (v["partie"]["id"], v["requise"]["id"], v["objectif"], v["objectif_requis"])
            if cle in vus_fichier:
                r["erreurs"].append(f"entrée {k} ({etiquette}) : en double dans le fichier")
                continue
            vus_fichier.add(cle)
            if v["existe"]:
                r["presentes"].append(etiquette)
                continue
            if appliquer:
                _inserer(conn, v)
            g.setdefault(v["partie"]["id"], set()).add(v["requise"]["id"])
            r["ajoutees"].append(etiquette)
        for d in lister(conn, niv):
            cle = (d["partie_id"], d["requise_id"], d["objectif"], d["objectif_requis"])
            if cle not in vus_fichier:
                r["hors_fichier"].append(
                    f"{d['partie']} → {d['requiert']}"
                    + (f" ({d['objectif_code'] or '—'} → {d['objectif_requis_code'] or '—'})"
                       if d["objectif"] or d["objectif_requis"] else ""))
        rapport["niveaux"][niv] = r
        rapport["nb_ajoutees"] += len(r["ajoutees"])
        rapport["nb_presentes"] += len(r["presentes"])
        rapport["nb_erreurs"] += len(r["erreurs"])
    return rapport


def texte_import(rapport: dict, appliquer: bool) -> str:
    L = []
    for niv, r in rapport["niveaux"].items():
        L.append(f"{niv} : {len(r['ajoutees'])} {'ajoutée(s)' if appliquer else 'à ajouter'}, "
                 f"{len(r['presentes'])} déjà présente(s), {len(r['erreurs'])} erreur(s)")
        for x in r["ajoutees"]:
            L.append(f"  + {x}")
        for x in r["erreurs"]:
            L.append(f"  ✗ {x}")
        if r["hors_fichier"]:
            L.append(f"  Dans la base mais pas dans le fichier (gardées) : "
                     f"{len(r['hors_fichier'])}")
            for x in r["hors_fichier"]:
                L.append(f"    = {x}")
    L.append(f"Total : {rapport['nb_ajoutees']} {'ajoutée(s)' if appliquer else 'à ajouter'}, "
             f"{rapport['nb_presentes']} déjà présente(s), {rapport['nb_erreurs']} erreur(s).")
    return "\n".join(L)


# ── Pour le format d'échange (donnees_progression) ─────────────────────────

def pour_echange(conn, niveau: str, parties: set) -> list[dict]:
    """Bloc `dependances` (format 1.8) : dépendances dont les deux parties (codes « A1-P1 »)
    sont dans `parties` (celles du référentiel publié)."""
    out = []
    if not disponible(conn):
        return out
    for perimetre in ("principal", "mer"):
        for d in lister(conn, niveau, perimetre):
            if d["partie"] not in parties or d["requiert"] not in parties:
                continue
            e = {"partie": d["partie"], "requiert": d["requiert"]}
            if d["objectif"]:
                e["objectif"] = d["objectif_code"]
            if d["objectif_requis"]:
                e["objectif_requis"] = d["objectif_requis_code"]
            e["commentaire"] = d["commentaire"]
            out.append(e)
    return out
