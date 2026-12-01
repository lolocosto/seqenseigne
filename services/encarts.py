r"""services/encarts.py — v0.59.2, v0.61.0

Encarts du livret d'exercices au modèle « Fiches » (demande de Laurent du
17 novembre 2026 : une collègue trouve le livret « trop uniforme, presque
triste ») : « Le saviez-vous ? », « Point histoire », « Les maths dans la
vraie vie », « Défi », **quand ça a un sens**, sans nombre cible. Format
LaTeX : environnement `seqEncartSix` et `\seqSolutionDefiSix` du module
`seqenseigne-style6e` v0.15 ; format des lots : `lot6e/FORMAT_ENCARTS.md`.

Décisions v0.59.2 (doc/redemarrage_v0_59_2.md) :

  - E1 API LaTeX — un seul environnement paramétré
    `\begin{seqEncartSix}[pleine|demi]{type}{titre}` (types `savoir`,
    `histoire`, `vraievie`, `defi`).
  - E2 Stockage — une table dédiée `encarts`, rattachée à une partie
    (`partie_id`, suppression en cascade) et, pour un encart d'objectif, à
    l'objectif ; `mtime` (péremption du livret et des corrigés), `niveau` et
    `sequence` dénormalisés.
  - E4 Rendu — livret d'exercices élève et corrigé, corrigés enseignant (même
    corps) ; jamais dans les tests courts ni les évaluations. Deux encarts
    `demi` consécutifs à la même place sont côte à côte. Un livret sans encart
    produit exactement le même `.tex` qu'avant.

v0.61.0 — les encarts deviennent des ATOMES (demande de Laurent du
19 novembre, 16 h 03 : « Créer un atelier pour les encarts (à considérer
comme des atomes) selon les mêmes règles que les autres ateliers d'atomes »),
décisions de doc/redemarrage_v0_61_0.md :

  - A1 Stockage — même table (identifiants, péremption, répartition atelier
    inchangés) ; colonnes ajoutées `etat_code` (`en_cours` / `valide`, comme
    les atomes : un encart validé est en lecture seule) et `ancre`. Les
    anciennes colonnes (`position`, `exercice`, `exercice_id`) restent (trace
    de la migration) mais le livret ne les lit plus.
  - A2 Ancre — « après tel élément » du livret, désigné par l'IDENTIFIANT de
    l'atome (activité ou exercice `ex_…`, fiche de résumé, carte mentale
    `cm_…`), pas par son numéro : elle résiste aux renumérotations. `''` =
    fin de l'objectif (défaut ; encart de partie : fin de la partie, avant la
    carte mentale) ; `debut` = juste après le bandeau de l'objectif (le titre
    de la partie). Un élément d'ancrage qui n'est plus dans l'objectif (la
    partie) : l'encart passe en fin d'objectif (de partie) et la validation
    l'avertit (encart et séquence). Une activité que l'option du livret
    n'imprime pas garde sa place (l'encart reste où il était) ; un exercice
    de série E non incluse renvoie l'encart en fin d'objectif (règle E3 de la
    v0.59.2, même sortie qu'avant).
  - A3 Corrigé — la colonne `solution` est le corrigé de l'encart, pour tous
    les types (facultatif ; le défi sans solution est signalé) ; il est
    imprimé par `\seqSolutionDefiSix`, dans la version corrigée seulement :
    aucun changement du paquet.
  - A4 Migration (`migrer_atomes`, au démarrage et par
    `outils/migrer_encarts_atomes.py`) — `apres_activite` → dernière activité
    de l'objectif dans le livret (`debut` sans activité) ; `apres_exercice` →
    l'exercice ; `fin_objectif` / `fin_partie` → `''` ; ordre renuméroté dans
    l'ordre d'émission d'avant ; état = celui de la séquence. Sorties
    identiques ; `mtime` inchangé (rien n'est à recompiler).
"""

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import datetime, timezone

TABLE = "encarts"
ENV = "seqEncartSix"
TYPE_ATOME = "encart"                 # v0.61.0 : services/etats_edition.TABLES_ATOMES

TYPES = {
    "savoir": "Le saviez-vous ?",
    "histoire": "Point histoire",
    "vraievie": "Les maths dans la vraie vie",
    "defi": "Défi",
}
# Positions des lots (v0.59.2) : toujours lues par l'import (clé `position`),
# traduites en ancre (A2).
POSITIONS_OBJECTIF = ("apres_activite", "apres_exercice", "fin_objectif")
POSITIONS_PARTIE = ("fin_partie",)
POSITIONS = POSITIONS_OBJECTIF + POSITIONS_PARTIE
LIBELLES_POSITIONS = {"apres_activite": "après les activités de l'objectif",
                      "apres_exercice": "après l'exercice",
                      "fin_objectif": "en fin d'objectif",
                      "fin_partie": "en fin de partie"}
LARGEURS = ("pleine", "demi")
ETATS = ("en_cours", "valide")
ANCRE_FIN = ""
ANCRE_DEBUT = "debut"
# Repère de longueur (« une demi-douzaine de lignes au plus ») : nombre de
# caractères du texte au-delà duquel l'import avertit (sans refuser).
LONGUEUR_CONSEILLEE = {"pleine": 520, "demi": 240}

DDL = f"""
CREATE TABLE IF NOT EXISTS {TABLE} (
    id           TEXT PRIMARY KEY,                  -- 'en_xxxxxxxx'
    partie_id    TEXT NOT NULL
                 REFERENCES sequence_parties(id) ON DELETE CASCADE,
    objectif_id  TEXT REFERENCES objectifs(id) ON DELETE CASCADE,
    niveau       TEXT NOT NULL DEFAULT '',
    sequence     TEXT NOT NULL DEFAULT '',
    position     TEXT NOT NULL DEFAULT 'fin_partie',
    exercice_id  TEXT NOT NULL DEFAULT '',
    exercice     TEXT NOT NULL DEFAULT '',          -- code du lot (« F03 »)
    type         TEXT NOT NULL DEFAULT 'savoir',
    titre        TEXT NOT NULL DEFAULT '',
    texte        TEXT NOT NULL DEFAULT '',
    solution     TEXT NOT NULL DEFAULT '',
    largeur      TEXT NOT NULL DEFAULT 'pleine',
    source       TEXT NOT NULL DEFAULT '',
    ordre        INTEGER NOT NULL DEFAULT 0,
    mtime        TEXT NOT NULL DEFAULT ''
)"""

# v0.61.0 (A1) — colonnes des atomes ; leur présence marque la migration faite.
COLONNES_ATOME = (("etat_code", "TEXT NOT NULL DEFAULT 'en_cours'"),
                  ("ancre", "TEXT NOT NULL DEFAULT ''"))

CHAMPS_CONTENU = ("type", "titre", "texte", "solution", "largeur", "source")


class EncartErreur(ValueError):
    def __init__(self, message: str, code: str = "encart_invalide"):
        super().__init__(message)
        self.code = code


# ── Migration ────────────────────────────────────────────────────────────────

def table_presente(conn: sqlite3.Connection) -> bool:
    try:
        return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                            (TABLE,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _colonnes(conn) -> set:
    return {r[1] for r in conn.execute(f"PRAGMA table_info({TABLE})")}


def est_atome(conn: sqlite3.Connection) -> bool:
    """v0.61.0 — La table a-t-elle les colonnes des atomes (migration faite) ?"""
    return table_presente(conn) and "ancre" in _colonnes(conn)


def migrer(conn: sqlite3.Connection, atomes: bool = True) -> bool:
    """Crée la table et son index (idempotent) ; v0.61.0 : une table d'avant
    (sans ancre) est migrée en atomes (`migrer_atomes`), sauf `atomes=False`
    (démarrage : la traduction se fait en fin de migration, quand toutes les
    tables que lit le livret sont à jour). True si la table vient d'être créée."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' "
                        "AND name='sequence_parties'").fetchone():
        return False
    neuve = not table_presente(conn)
    conn.execute(DDL)
    conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{TABLE}_niveau_seq "
                 f"ON {TABLE} (niveau, sequence)")
    if neuve:
        for col, decl in COLONNES_ATOME:
            conn.execute(f"ALTER TABLE {TABLE} ADD COLUMN {col} {decl}")
    elif atomes and not est_atome(conn):
        migrer_atomes(conn)
    return neuve


def maintenant() -> str:
    """mtime au format des atomes (UTC, « AAAA-MM-JJ HH:MM:SS »)."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def nid() -> str:
    return f"en_{uuid.uuid4().hex[:8]}"


_RANG_POSITION = {"apres_activite": 0, "apres_exercice": 1, "fin_objectif": 2, "fin_partie": 3}


def _dernieres_activites(conn, niveau: str, sequence: str) -> dict:
    """{(numéro de partie, code d'objectif): identifiant de la dernière activité
    imprimée sous l'objectif} d'après le livret (lire_sequence_6e) ; repli SQL
    (objectif_exos, série AE, ordre) si le livret ne se lit pas."""
    out = {}
    try:
        from services.livret_sequence_6e import lire_sequence_6e
        seq = lire_sequence_6e(conn, niveau, sequence)
        for p in seq["parties"]:
            for o in p["objectifs"]:
                if o.get("activites"):
                    out[(p["numero"], o["code"])] = o["activites"][-1]["id"]
        return out
    except Exception:
        pass
    for r in conn.execute(
            "SELECT p.numero, o.code, oe.exercice_id FROM objectif_exos oe "
            "JOIN objectifs o ON o.id = oe.objectif_id JOIN sequence_parties p ON "
            "p.id = o.partie_id JOIN sequences_par_niveau s ON s.id = "
            "p.sequence_par_niveau_id JOIN exercices x ON x.id = oe.exercice_id "
            "WHERE s.niveau = ? AND s.sequence_code = ? AND oe.serie = 'AE' "
            "ORDER BY p.numero, o.code, oe.ordre", (niveau, sequence)).fetchall():
        out[(r[0], r[1])] = r[2]
    return out


def plan_migration(conn: sqlite3.Connection) -> list[dict]:
    """A4 — Traduction des encarts d'avant la v0.61.0 (positions) en atomes
    (ancre, ordre, état), sans rien écrire. [] si la table est déjà migrée ou
    absente. Une entrée par encart : {id, niveau, sequence, partie, objectif,
    titre, type, position, exercice, ancre, ordre, etat_code, note}."""
    if not table_presente(conn) or est_atome(conn):
        return []
    rf = conn.row_factory
    conn.row_factory = sqlite3.Row
    try:
        rows = [dict(r) for r in conn.execute(
            f"SELECT e.id, e.partie_id, e.objectif_id, e.position, e.exercice_id, "
            "e.exercice, e.type, e.titre, e.ordre, p.numero AS partie, "
            "COALESCE(o.code, '') AS objectif, s.niveau AS niveau, "
            "s.sequence_code AS sequence, COALESCE(s.etat_code, 'en_cours') AS etat_seq "
            f"FROM {TABLE} e JOIN sequence_parties p ON p.id = e.partie_id "
            "JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
            "LEFT JOIN objectifs o ON o.id = e.objectif_id "
            "ORDER BY s.niveau, s.sequence_code, p.numero, COALESCE(o.code, 'zz'), "
            "e.position, e.ordre, e.id").fetchall()]
        activites: dict = {}
        plan = []
        for r in rows:
            note = ""
            pos = r["position"] or ""
            ancre = ANCRE_FIN
            if r["objectif_id"] and pos == "apres_activite":
                cle = (r["niveau"], r["sequence"])
                if cle not in activites:
                    activites[cle] = _dernieres_activites(conn, *cle)
                ancre = activites[cle].get((r["partie"], r["objectif"]), ANCRE_DEBUT)
                if ancre == ANCRE_DEBUT:
                    note = "aucune activité : début de l'objectif"
            elif r["objectif_id"] and pos == "apres_exercice":
                ex = None
                if r["exercice_id"]:
                    ex = conn.execute("SELECT id FROM exercices WHERE id = ?",
                                      (r["exercice_id"],)).fetchone()
                m = _RE_EXO.match(r["exercice"] or "")
                if ex is None and m:
                    ex = conn.execute("SELECT id FROM exercices WHERE niveau = ? AND "
                                      "sequence = ? AND serie_code = ? AND num = ?",
                                      (r["niveau"], r["sequence"], m.group(1),
                                       int(m.group(2)))).fetchone()
                if ex is not None:
                    ancre = ex[0]
                else:
                    note = f"exercice {r['exercice'] or '?'} introuvable : fin d'objectif"
            plan.append({**{k: r[k] for k in ("id", "niveau", "sequence", "partie", "objectif",
                                                "titre", "type", "position", "exercice")},
                         "partie_id": r["partie_id"], "objectif_id": r["objectif_id"] or "",
                         "ancre": ancre, "etat_code": "valide" if r["etat_seq"] == "valide"
                         else "en_cours", "note": note,
                         "_rang": (_RANG_POSITION.get(pos, 9), int(r["ordre"] or 0), r["id"])})
        groupes: dict = {}
        for e in plan:
            groupes.setdefault((e["partie_id"], e["objectif_id"], e["ancre"]), []).append(e)
        for lst in groupes.values():
            for k, e in enumerate(sorted(lst, key=lambda x: x["_rang"]), start=1):
                e["ordre"] = k
        for e in plan:
            e.pop("_rang")
        return plan
    finally:
        conn.row_factory = rf


def migrer_atomes(conn: sqlite3.Connection) -> list[dict]:
    """A4 — Ajoute `etat_code` et `ancre` et traduit chaque encart (plan de
    `plan_migration`). Idempotent : rien à faire si les colonnes existent.
    `mtime` inchangé (même place dans le livret : rien n'est périmé). Ne
    valide pas la transaction (l'appelant le fait)."""
    if not table_presente(conn) or est_atome(conn):
        return []
    plan = plan_migration(conn)
    cols = _colonnes(conn)
    for col, decl in COLONNES_ATOME:
        if col not in cols:
            conn.execute(f"ALTER TABLE {TABLE} ADD COLUMN {col} {decl}")
    for e in plan:
        conn.execute(f"UPDATE {TABLE} SET ancre = ?, ordre = ?, etat_code = ? WHERE id = ?",
                     (e["ancre"], e["ordre"], e["etat_code"], e["id"]))
    return plan


# ── Contrôle d'une entrée (lot, atelier, validation) ─────────────────────────

_RE_SEQ_MACRO = re.compile(r"\\(seq[A-Za-z]+)")
_RE_EXO = re.compile(r"^(F|A|E)(\d{1,2})$")
_RE_ACT = re.compile(r"^(?:ACTIVITE:)?AE(\d{1,2})$")


def normaliser_exercice(code) -> str:
    """« F3 », « f03 », « F03 » → « F03 » ; '' si invalide."""
    m = _RE_EXO.match(str(code or "").strip().upper())
    return f"{m.group(1)}{int(m.group(2)):02d}" if m else ""


def normaliser_apres(valeur) -> tuple[str, str] | None:
    """v0.61.0 — Clé `apres` d'un lot : (genre, code) avec genre parmi
    `exercice` (« F03 »), `activite` (« AE01 », « activite:AE01 »), `fiche`,
    `carte_mentale`, `debut`, `fin` ; None si la valeur n'est pas reconnue."""
    v = str(valeur or "").strip()
    u = v.upper()
    if not v:
        return None
    if u in ("FIN", "FIN_OBJECTIF", "FIN_PARTIE"):
        return ("fin", "")
    if u in ("DEBUT", "DÉBUT"):
        return ("debut", "")
    if u in ("FICHE", "FICHE_RESUME", "FICHE_DE_RESUME"):
        return ("fiche", "")
    if u in ("CARTE_MENTALE", "CARTE"):
        return ("carte_mentale", "")
    m = _RE_ACT.match(u)
    if m:
        return ("activite", f"AE{int(m.group(1)):02d}")
    code = normaliser_exercice(u.split(":", 1)[1] if u.startswith("EXERCICE:") else u)
    return ("exercice", code) if code else None


def controler_contenu(type_: str, texte: str, solution: str = "", titre: str = "",
                      largeur: str = "pleine", source: str = "",
                      exiger_texte: bool = True) -> tuple[list[str], list[str]]:
    r"""(erreurs, avertissements) du contenu d'un encart.

    Erreurs : type inconnu, texte vide (`exiger_texte`), largeur inconnue,
    environnement `seqEncartSix` écrit dans le texte (l'appli l'ajoute), macro
    `\seq…` inconnue du module. Avertissements : texte long (repère d'une
    demi-douzaine de lignes), défi sans solution, encart sans source (sauf
    défi). v0.61.0 (A3) : un corrigé est permis pour tous les types."""
    from services import style6e
    err, av = [], []
    t = (type_ or "").strip()
    if t not in TYPES:
        err.append(f"type {t!r} inconnu (attendu : {', '.join(TYPES)})")
    texte = (texte or "").strip()
    if exiger_texte and not texte:
        err.append("texte vide")
    larg = (largeur or "pleine").strip()
    if larg not in LARGEURS:
        err.append(f"largeur {larg!r} inconnue (attendu : pleine, demi)")
    sol = (solution or "").strip()
    tout = texte + "\n" + sol + "\n" + (titre or "")
    if "\\begin{" + ENV + "}" in tout or "\\end{" + ENV + "}" in tout:
        err.append("le texte ne doit pas contenir l'environnement seqEncartSix (l'appli l'ajoute)")
    connues = set(style6e.MACROS) | {"seqLocSiCorrige"}
    inconnues = sorted({m for m in _RE_SEQ_MACRO.findall(tout)
                        if m not in connues and not m.startswith("seqLoc")})
    if inconnues:
        err.append("macro(s) inconnue(s) du module : " + ", ".join("\\" + m for m in inconnues))
    if t == "defi" and not sol:
        av.append("défi sans solution (le corrigé n'en donnera pas)")
    if t in TYPES and t != "defi" and not (source or "").strip():
        av.append("encart sans source (faits à vérifier et à sourcer)")
    if larg in LONGUEUR_CONSEILLEE and len(texte) > LONGUEUR_CONSEILLEE[larg]:
        av.append(f"texte long ({len(texte)} caractères, repère {LONGUEUR_CONSEILLEE[larg]} "
                  f"en {larg} largeur : une demi-douzaine de lignes au plus)")
    return err, av


def controler(src: dict, niveau_objectif: bool) -> tuple[dict, list[str], list[str]]:
    """(entrée normalisée, erreurs, avertissements) d'une entrée de lot.

    Erreurs (encart non importé) : celles de `controler_contenu`, position
    inconnue ou d'un autre niveau (objectif / partie), exercice manquant ou
    invalide pour `apres_exercice`, clé `apres` non reconnue ou d'un autre
    niveau. v0.61.0 : la clé `apres` (prioritaire sur `position`) désigne
    l'élément du lot après lequel l'encart se place (`entree['apres']` =
    (genre, code) ou None)."""
    err, av = [], []
    t = str(src.get("type") or "").strip()
    texte = (src.get("texte") or "").strip()
    defaut = "fin_objectif" if niveau_objectif else "fin_partie"
    pos = str(src.get("position") or defaut).strip()
    apres = None
    exo = ""
    if src.get("apres") not in (None, ""):
        apres = normaliser_apres(src.get("apres"))
        if apres is None:
            err.append(f"apres {src.get('apres')!r} non reconnu (attendu : code d'exercice "
                       "« F03 », « activite:AE01 », « fiche », « carte_mentale », « debut », "
                       "« fin »)")
        elif niveau_objectif and apres[0] == "carte_mentale":
            err.append("apres « carte_mentale » réservé aux encarts de partie")
        elif not niveau_objectif and apres[0] == "exercice":
            err.append("apres : un encart de partie ne suit pas un exercice")
        if apres is not None and apres[0] == "exercice":
            exo = apres[1]
    else:
        permises = POSITIONS_OBJECTIF if niveau_objectif else POSITIONS_PARTIE
        if pos not in permises:
            err.append(f"position {pos!r} impossible ici (attendu : {', '.join(permises)})")
        if pos == "apres_exercice":
            exo = normaliser_exercice(src.get("exercice"))
            if not exo:
                err.append(f"exercice {src.get('exercice')!r} invalide (attendu « F03 », "
                           "« A01 »…)")
    larg = str(src.get("largeur") or "pleine").strip()
    sol = (src.get("solution") or "").strip()
    e2, a2 = controler_contenu(t, texte, sol, str(src.get("titre") or ""), larg,
                               str(src.get("source") or ""))
    err += e2
    av += a2
    entree = {"type": t, "titre": str(src.get("titre") or "").strip(), "texte": texte,
              "position": pos, "exercice": exo, "largeur": larg, "solution": sol,
              "source": str(src.get("source") or "").strip(), "apres": apres}
    return entree, err, av


# ── Lecture ──────────────────────────────────────────────────────────────────

def _cols_lecture(conn) -> str:
    extra = ", e.etat_code, e.ancre" if est_atome(conn) else ", 'en_cours' AS etat_code, '' AS ancre"
    return ("e.id, e.partie_id, e.objectif_id, e.position, e.exercice_id, e.exercice, "
            "e.type, e.titre, e.texte, e.solution, e.largeur, e.source, e.ordre, e.mtime"
            + extra)


def encarts_de_sequence(conn: sqlite3.Connection, niveau: str, sequence: str) -> list[dict]:
    """Encarts d'une séquence-niveau, dans l'ordre (partie, objectif, ordre),
    avec le numéro de partie et le code d'objectif. [] sans table, ou avant la
    migration v0.61.0 (le livret ne sait plus lire les positions)."""
    if not est_atome(conn):
        return []
    return _rows(conn,
                 f"SELECT {_cols_lecture(conn)}, p.numero AS partie_numero, "
                 "COALESCE(o.code, '') AS objectif_code "
                 f"FROM {TABLE} e JOIN sequence_parties p ON p.id = e.partie_id "
                 "JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
                 "LEFT JOIN objectifs o ON o.id = e.objectif_id "
                 "WHERE s.niveau = ? AND s.sequence_code = ? "
                 "ORDER BY p.numero, COALESCE(o.code, 'zz'), e.ordre, e.id",
                 (niveau, sequence))


def repartir(encarts: list[dict]) -> dict:
    """{'partie': {numero: [encarts de partie]}, 'objectif': {(numero, code):
    [encarts]}} pour le livret (listes dans l'ordre de lecture)."""
    out: dict = {"partie": {}, "objectif": {}}
    for e in encarts:
        if e.get("objectif_id"):
            out["objectif"].setdefault((e["partie_numero"], e["objectif_code"]), []).append(e)
        else:
            out["partie"].setdefault(e["partie_numero"], []).append(e)
    return out


# ── Placement dans le livret (A2) ────────────────────────────────────────────

class Placeur:
    """Encarts d'un objectif (ou d'une partie) répartis selon leur ancre.

    `ids` : identifiants des éléments de l'objectif (de la partie) dans le
    livret ; `hors_livret` : éléments que les options du livret n'impriment
    pas et dont les encarts vont en fin (exercices de série E non incluse).
    Le livret appelle `debut`, puis `apres(id)` après chaque élément (imprimé
    ou non), puis `fin` : ancre introuvable (repli) puis fin (`''`)."""

    def __init__(self, encarts: list, ids=(), hors_livret=()):
        self.debut_l, self.fin_l, self.repli = [], [], []
        self.par_ancre: dict = {}
        ids, hors = set(ids), set(hors_livret)
        for e in encarts or []:
            a = e.get("ancre") or ANCRE_FIN
            if a == ANCRE_FIN:
                self.fin_l.append(e)
            elif a == ANCRE_DEBUT:
                self.debut_l.append(e)
            elif a in ids and a not in hors:
                self.par_ancre.setdefault(a, []).append(e)
            else:
                self.repli.append(e)

    def debut(self, L: list) -> None:
        if self.debut_l:
            emettre(L, self.debut_l)

    def apres(self, L: list, element_id) -> None:
        lst = self.par_ancre.pop(element_id, None)
        if lst:
            emettre(L, lst)

    def fin(self, L: list, a_venir=()) -> None:
        """Repli (ancre introuvable), puis fin (`''`). `a_venir` : éléments
        imprimés après la fin (carte mentale de la partie), dont les encarts
        restent à leur place."""
        a_venir = set(a_venir)
        orphelins = [e for k in list(self.par_ancre) if k not in a_venir
                     for e in self.par_ancre.pop(k)]
        reste = self.repli + orphelins + self.fin_l
        self.repli, self.fin_l = [], []
        if reste:
            emettre(L, reste)


def ids_objectif(o: dict) -> list[str]:
    """Identifiants des éléments d'un objectif du livret (lire_sequence_6e),
    dans l'ordre d'impression : activités, fiches, exercices F, A, E."""
    out = [a["id"] for a in o.get("activites") or []]
    out += [f["id"] for f in o.get("fiches") or []]
    for s in ("F", "A", "E"):
        out += [x["id"] for x in (o.get("series") or {}).get(s) or []]
    return out


def ids_partie(p: dict) -> list[str]:
    """Éléments propres à une partie : activités et fiches de la partie, carte mentale."""
    out = [a["id"] for a in p.get("activites") or []] + [f["id"] for f in p.get("fiches") or []]
    if p.get("carte"):
        out.append(p["carte"]["id"])
    return out


# ── Rendu LaTeX ──────────────────────────────────────────────────────────────

def latex_encart(e: dict) -> str:
    r"""v0.61.0 (A3) — le corrigé (`solution`) suit le texte quel que soit le
    type ; `\seqSolutionDefiSix` ne l'imprime que dans la version corrigée."""
    opt = "[demi]" if e.get("largeur") == "demi" else ""
    corps = (e.get("texte") or "").strip()
    if (e.get("solution") or "").strip():
        corps += "\n\\seqSolutionDefiSix{" + e["solution"].strip() + "}"
    return ("\\begin{" + ENV + "}" + opt + "{" + e.get("type", "savoir") + "}{"
            + (e.get("titre") or "") + "}\n" + corps + "\n\\end{" + ENV + "}")


def emettre(L: list, encarts: list[dict]) -> None:
    """Ajoute les encarts à L (lignes LaTeX). Deux encarts `demi` qui se
    suivent sont placés côte à côte ; un `demi` seul est centré."""
    i = 0
    while i < len(encarts):
        e = encarts[i]
        if e.get("largeur") == "demi":
            suivant = encarts[i + 1] if i + 1 < len(encarts) else None
            L.append(r"\par\addvspace{6pt}\needspace{8\baselineskip}")
            if suivant is not None and suivant.get("largeur") == "demi":
                L.append(r"\noindent" + latex_encart(e) + r"\hfill" + latex_encart(suivant)
                         + r"\par\addvspace{6pt}")
                i += 2
                continue
            L.append(r"{\centering" + latex_encart(e) + r"\par}\addvspace{6pt}")
            i += 1
            continue
        L.append(latex_encart(e))
        i += 1


# ── Écriture (import des lots) ───────────────────────────────────────────────

def lire_existants(conn: sqlite3.Connection, sn_id: str) -> list[dict]:
    if not table_presente(conn):
        return []
    cur = conn.execute(
        f"SELECT e.* FROM {TABLE} e JOIN sequence_parties p ON p.id = e.partie_id "
        "WHERE p.sequence_par_niveau_id = ? ORDER BY e.id", (sn_id,))
    noms = [d[0] for d in cur.description]
    return [dict(zip(noms, tuple(r))) for r in cur.fetchall()]


def cle(e: dict) -> tuple:
    """Repère d'un encart pour l'idempotence (v0.61.0) : place (partie,
    objectif, ancre) et rang à cette place."""
    return (e["partie_id"], e.get("objectif_id") or "", e.get("ancre") or "",
            int(e.get("ordre") or 0))


def aligner(conn: sqlite3.Connection, sn_id: str, niveau: str, sequence: str,
            voulus: list[dict]) -> dict:
    """Le lot fait foi pour les encarts de la séquence : crée, met à jour,
    retire. `voulus` : entrées complètes (partie_id, objectif_id, ancre, ordre,
    CHAMPS_CONTENU, et position / exercice / exercice_id pour mémoire).

    v0.61.0 (règles des atomes) : un encart validé n'est jamais modifié ni
    retiré par l'import (`valides_gardes` : signalé) ; les encarts créés sont
    « en cours ». Retourne {'crees', 'maj', 'inchanges', 'retires': [lignes
    retirées], 'valides_gardes': [(encart, motif)]}."""
    migrer(conn)
    existants = {cle(e): e for e in lire_existants(conn, sn_id)}
    res = {"crees": 0, "maj": 0, "inchanges": 0, "retires": [], "valides_gardes": []}
    vus = set()
    for v in voulus:
        k = cle(v)
        vus.add(k)
        e = existants.get(k)
        if e is None:
            conn.execute(
                f"INSERT INTO {TABLE} (id, partie_id, objectif_id, niveau, sequence, position, "
                "exercice_id, exercice, type, titre, texte, solution, largeur, source, ordre, "
                "mtime, etat_code, ancre) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (nid(), v["partie_id"], v.get("objectif_id") or None, niveau, sequence,
                 v.get("position") or "", v.get("exercice_id") or "", v.get("exercice") or "",
                 v["type"], v["titre"], v["texte"], v["solution"], v["largeur"], v["source"],
                 int(v.get("ordre") or 0), maintenant(), "en_cours", v.get("ancre") or ""))
            res["crees"] += 1
        elif any((e.get(c) or "") != (v.get(c) or "") for c in CHAMPS_CONTENU):
            if e.get("etat_code") == "valide":
                res["valides_gardes"].append((e, "validé dans l'atelier, non modifié"))
                continue
            conn.execute(
                f"UPDATE {TABLE} SET " + ", ".join(f"{c}=?" for c in CHAMPS_CONTENU)
                + ", mtime=? WHERE id=?",
                (*[(v.get(c) or "") for c in CHAMPS_CONTENU], maintenant(), e["id"]))
            res["maj"] += 1
        else:
            res["inchanges"] += 1
    for k, e in existants.items():
        if k not in vus:
            if e.get("etat_code") == "valide":
                res["valides_gardes"].append((e, "validé dans l'atelier, non retiré"))
                continue
            conn.execute(f"DELETE FROM {TABLE} WHERE id=?", (e["id"],))
            res["retires"].append(e)
    return res


def max_mtime(conn: sqlite3.Connection, niveau: str) -> str | None:
    if not table_presente(conn):
        return None
    r = conn.execute(f"SELECT MAX(mtime) FROM {TABLE} WHERE niveau=?", (niveau,)).fetchone()
    return r[0] if r and r[0] else None


# ══ v0.61.0 — Atelier « Encarts » (atomes) ═══════════════════════════════════

def _row(conn, sql: str, args=()) -> dict | None:
    cur = conn.execute(sql, args)
    r = cur.fetchone()
    if r is None:
        return None
    return dict(zip([d[0] for d in cur.description], tuple(r)))


def _rows(conn, sql: str, args=()) -> list[dict]:
    cur = conn.execute(sql, args)
    noms = [d[0] for d in cur.description]
    return [dict(zip(noms, tuple(r))) for r in cur.fetchall()]


_SELECT_ATELIER = (
    f"SELECT e.*, p.numero AS partie_numero, COALESCE(o.code, '') AS objectif_code, "
    "COALESCE(o.nom, '') AS objectif_nom, s.niveau AS niveau_sn, "
    "s.sequence_code AS sequence_sn, s.id AS sn_id "
    f"FROM {TABLE} e JOIN sequence_parties p ON p.id = e.partie_id "
    "JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
    "LEFT JOIN objectifs o ON o.id = e.objectif_id ")


def lire(conn: sqlite3.Connection, encart_id: str) -> dict | None:
    """Encart complet (avec partie, objectif, séquence) ; None s'il n'existe pas."""
    if not est_atome(conn):
        return None
    e = _row(conn, _SELECT_ATELIER + "WHERE e.id = ?", (encart_id,))
    if e is not None:
        e["niveau"], e["sequence"] = e.pop("niveau_sn"), e.pop("sequence_sn")
    return e


def code_place(e: dict) -> str:
    """« A1-02 » (encart d'objectif) ou « A1/P1 » (encart de partie)."""
    if e.get("objectif_code"):
        return f"{e['sequence']}-{e['objectif_code']}"
    return f"{e['sequence']}/P{e['partie_numero']}"


def element_liste(e: dict) -> dict:
    """Élément de la liste de l'atelier (contrat d'AtelierEditeur)."""
    return {"id": e["id"], "titre": e.get("titre") or "", "type": e.get("type") or "",
            "type_libelle": TYPES.get(e.get("type") or "", e.get("type") or ""),
            "etat_code": e.get("etat_code") or "en_cours", "niveau": e["niveau"],
            "sequence": e["sequence"], "partie_numero": e["partie_numero"],
            "partie_id": e["partie_id"], "objectif_id": e.get("objectif_id") or "",
            "objectif_code": e.get("objectif_code") or "", "code": code_place(e),
            "ancre": e.get("ancre") or "", "largeur": e.get("largeur") or "pleine",
            "ordre": int(e.get("ordre") or 0)}


def lister(conn: sqlite3.Connection, niveau: str, sequence: str | None = None) -> list[dict]:
    """Encarts du niveau (d'une séquence), ordonnés comme dans le livret
    (séquence, partie, objectif, ordre). Séquences d'archive et de mise en
    route exclues (pas de livret au modèle Fiches)."""
    if not est_atome(conn):
        return []
    from services.mises_en_route_6e import hors_principal
    sql = _SELECT_ATELIER + "WHERE s.niveau = ?"
    args: list = [niveau]
    if sequence:
        sql += " AND s.sequence_code = ?"
        args.append(sequence)
    sql += " ORDER BY s.sequence_code, p.numero, COALESCE(o.code, 'zz'), e.ordre, e.id"
    out = []
    for e in _rows(conn, sql, args):
        e["niveau"], e["sequence"] = e.pop("niveau_sn"), e.pop("sequence_sn")
        if hors_principal(e["sequence"]):
            continue
        out.append(element_liste(e))
    return out


def structure_sequence(conn: sqlite3.Connection, niveau: str, sequence: str) -> dict:
    """Parties et objectifs (hors « Cours ») d'une séquence pour les listes de
    l'atelier : {parties: [{numero, partie_id, libelle, objectifs: [{id,
    code, nom}]}], modifiable}."""
    from services.livret_sequence_6e import _est_objectif_cours, libelles_parties
    sn = _row(conn, "SELECT id, etat_code FROM sequences_par_niveau WHERE niveau = ? AND "
                    "sequence_code = ?", (niveau, sequence))
    if sn is None:
        raise EncartErreur(f"{niveau}/{sequence} : séquence absente de l'atelier",
                           "sequence_introuvable")
    try:
        libelles = libelles_parties(niveau, sequence)
    except Exception:
        libelles = {}
    parties = []
    for p in _rows(conn, "SELECT id, numero, COALESCE(libelle, '') AS libelle FROM "
                         "sequence_parties WHERE sequence_par_niveau_id = ? ORDER BY numero",
                   (sn["id"],)) if _a_colonne(conn, "sequence_parties", "libelle") else \
            _rows(conn, "SELECT id, numero, '' AS libelle FROM sequence_parties WHERE "
                        "sequence_par_niveau_id = ? ORDER BY numero", (sn["id"],)):
        objs = [o for o in _rows(conn, "SELECT id, code, COALESCE(nom, '') AS nom FROM "
                                       "objectifs WHERE partie_id = ? ORDER BY code", (p["id"],))
                if not _est_objectif_cours(o["code"], int(p["numero"]))]
        parties.append({"numero": int(p["numero"]), "partie_id": p["id"],
                        "libelle": libelles.get(int(p["numero"])) or p["libelle"] or "",
                        "objectifs": objs})
    return {"niveau": niveau, "sequence": sequence, "parties": parties,
            "etat_sequence": sn["etat_code"] or "en_cours"}


def _a_colonne(conn, table: str, col: str) -> bool:
    return col in {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}


def _livret(conn, niveau: str, sequence: str):
    """(structure du livret, numéros, options) de la séquence, avec les options
    du livret du référentiel de l'atelier du niveau."""
    from services.livret_sequence_6e import (lire_sequence_6e, normaliser_options,
                                             numeros_livret, options_livret)
    seq = lire_sequence_6e(conn, niveau, sequence)
    try:
        opts = normaliser_options(options_livret(conn, niveau))
    except Exception:
        opts = normaliser_options({})
    return seq, numeros_livret(seq, opts), opts


def ancres_disponibles(conn: sqlite3.Connection, niveau: str, sequence: str,
                       partie_numero: int, objectif_code: str = "") -> list[dict]:
    """A2 — Éléments après lesquels un encart peut se placer, dans l'ordre du
    livret, libellés avec leur numéro du livret : [{ancre, libelle, genre,
    hors_livret}], début et fin compris. Encart de partie (`objectif_code`
    vide) : activités et fiches de la partie, fin de partie, carte mentale."""
    seq, N, opts = _livret(conn, niveau, sequence)
    p = next((x for x in seq["parties"] if x["numero"] == int(partie_numero)), None)
    if p is None:
        raise EncartErreur(f"{niveau}/{sequence} : pas de partie {partie_numero}",
                           "partie_introuvable")

    def act(a):
        n = N.activites.get(a["id"])
        return {"ancre": a["id"], "genre": "activite", "hors_livret": not opts["inclure_activites"],
                "libelle": (f"Activité {n}" if n else f"Activité {a.get('code') or ''}".strip())
                + (f" — {a.get('titre')}" if a.get("titre") else "")}

    def fiche(f):
        return {"ancre": f["id"], "genre": "fiche", "hors_livret": False,
                "libelle": "Fiche de résumé" + (f" — {f.get('titre')}" if f.get("titre") else "")}

    if objectif_code:
        o = next((x for x in p["objectifs"] if x["code"] == objectif_code), None)
        if o is None:
            raise EncartErreur(f"{sequence}-{objectif_code} : objectif absent du livret",
                               "objectif_introuvable")
        out = [{"ancre": ANCRE_DEBUT, "genre": "debut", "hors_livret": False,
                "libelle": "Début de l'objectif (après le bandeau)"}]
        out += [act(a) for a in o.get("activites") or []]
        out += [fiche(f) for f in o.get("fiches") or []]
        for s in ("F", "A", "E"):
            for x in (o.get("series") or {}).get(s) or []:
                n = N.exercices.get(x["id"])
                hors = s == "E" and not opts["inclure_serie_E"]
                out.append({"ancre": x["id"], "genre": "exercice", "hors_livret": hors,
                            "libelle": (f"Exercice {n} ({x.get('code')})" if n
                                        else f"Exercice {x.get('code')} (hors livret)")
                            + (f" — {x.get('titre')}" if x.get("titre") else "")})
        out.append({"ancre": ANCRE_FIN, "genre": "fin", "hors_livret": False,
                    "libelle": "Fin de l'objectif (par défaut)"})
        return out
    out = [{"ancre": ANCRE_DEBUT, "genre": "debut", "hors_livret": False,
            "libelle": "Début de la partie (après son titre)"}]
    out += [act(a) for a in p.get("activites") or []]
    out += [fiche(f) for f in p.get("fiches") or []]
    out.append({"ancre": ANCRE_FIN, "genre": "fin", "hors_livret": False,
                "libelle": "Fin de la partie, avant la carte mentale (par défaut)"})
    if p.get("carte"):
        out.append({"ancre": p["carte"]["id"], "genre": "carte_mentale", "hors_livret": False,
                    "libelle": "Après la carte mentale de la partie"})
    return out


def libelle_ancre(conn, e: dict) -> tuple[str, bool]:
    """(libellé de l'ancre de l'encart, trouvée ?) ; ancre absente de l'objectif
    (de la partie) : libellé du repli, False."""
    try:
        lst = ancres_disponibles(conn, e["niveau"], e["sequence"], e["partie_numero"],
                                 e.get("objectif_code") or "")
    except Exception:
        return ("(livret illisible)", True)
    a = e.get("ancre") or ANCRE_FIN
    for x in lst:
        if x["ancre"] == a:
            if x.get("hors_livret") and x["genre"] == "exercice":
                return (x["libelle"] + " : placé en fin d'objectif", True)
            return (x["libelle"], True)
    fin = "fin d'objectif" if e.get("objectif_code") else "fin de partie"
    return (f"élément d'ancrage absent du livret : placé en {fin}", False)


def avertissement_ancre(conn, e: dict) -> str | None:
    """A2 — Avertissement de validation si l'élément d'ancrage n'est plus dans
    l'objectif (la partie) : l'encart est imprimé en fin."""
    lib, ok = libelle_ancre(conn, e)
    if ok:
        return None
    return f"Encart « {e.get('titre') or TYPES.get(e.get('type'), '')} » ({code_place(e)}) : {lib}."


def element_atelier(conn, e: dict) -> dict:
    """Élément complet pour le formulaire de l'atelier."""
    d = element_liste(e)
    lib, ok = libelle_ancre(conn, e)
    d.update({"texte": e.get("texte") or "", "solution": e.get("solution") or "",
              "source": e.get("source") or "", "objectif_nom": e.get("objectif_nom") or "",
              "ancre_libelle": lib, "ancre_trouvee": ok, "mtime": e.get("mtime") or ""})
    return d


def _partie_et_objectif(conn, niveau: str, sequence: str, partie_numero, objectif_id):
    sn = _row(conn, "SELECT id FROM sequences_par_niveau WHERE niveau = ? AND "
                    "sequence_code = ?", (niveau, sequence))
    if sn is None:
        raise EncartErreur(f"{niveau}/{sequence} : séquence absente de l'atelier",
                           "sequence_introuvable")
    try:
        numero = int(partie_numero)
    except (TypeError, ValueError):
        raise EncartErreur("numéro de partie attendu", "partie_invalide")
    p = _row(conn, "SELECT id, numero FROM sequence_parties WHERE sequence_par_niveau_id = ? "
                   "AND numero = ?", (sn["id"], numero))
    if p is None:
        raise EncartErreur(f"{niveau}/{sequence} : pas de partie {numero}", "partie_introuvable")
    o = None
    if objectif_id:
        o = _row(conn, "SELECT id, code FROM objectifs WHERE id = ? AND partie_id = ?",
                 (objectif_id, p["id"]))
        if o is None:
            raise EncartErreur("objectif absent de cette partie", "objectif_introuvable")
        from services.livret_sequence_6e import _est_objectif_cours
        if _est_objectif_cours(o["code"], numero):
            raise EncartErreur("l'objectif « Cours » n'a pas de bandeau dans le livret : "
                               "rattacher l'encart à la partie", "objectif_cours")
    return p, o


def _ordre_suivant(conn, partie_id: str, objectif_id, ancre: str) -> int:
    r = conn.execute(f"SELECT COALESCE(MAX(ordre), 0) + 1 FROM {TABLE} WHERE partie_id = ? "
                     "AND COALESCE(objectif_id, '') = ? AND ancre = ?",
                     (partie_id, objectif_id or "", ancre or "")).fetchone()
    return int(r[0])


def creer(conn: sqlite3.Connection, niveau: str, sequence: str, partie_numero=None,
          objectif_id: str | None = None, type_: str = "savoir", titre: str = "",
          texte: str = "", solution: str = "", source: str = "", largeur: str = "pleine",
          ancre: str = "") -> str:
    """Crée un encart « en cours » (champs facultatifs à la création, exigés à
    la validation). Partie par défaut : la première ; objectif par défaut :
    le premier objectif de capacité de la partie (encart de partie si elle
    n'en a pas)."""
    migrer(conn)
    if type_ not in TYPES:
        raise EncartErreur(f"type {type_!r} inconnu (attendu : {', '.join(TYPES)})",
                           "type_invalide")
    if largeur not in LARGEURS:
        raise EncartErreur(f"largeur {largeur!r} inconnue", "largeur_invalide")
    st = structure_sequence(conn, niveau, sequence)
    if not st["parties"]:
        raise EncartErreur(f"{niveau}/{sequence} : aucune partie", "partie_introuvable")
    if partie_numero in (None, ""):
        partie_numero = st["parties"][0]["numero"]
    if objectif_id is None:
        p = next((x for x in st["parties"] if x["numero"] == int(partie_numero)), None)
        objectif_id = p["objectifs"][0]["id"] if p and p["objectifs"] else ""
    p, o = _partie_et_objectif(conn, niveau, sequence, partie_numero, objectif_id)
    if ancre:
        _verifier_ancre(conn, niveau, sequence, p["numero"], o["code"] if o else "", ancre)
    eid = nid()
    conn.execute(
        f"INSERT INTO {TABLE} (id, partie_id, objectif_id, niveau, sequence, position, type, "
        "titre, texte, solution, largeur, source, ordre, mtime, etat_code, ancre) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (eid, p["id"], o["id"] if o else None, niveau, sequence, "", type_, titre or "",
         texte or "", solution or "", largeur, source or "",
         _ordre_suivant(conn, p["id"], o["id"] if o else "", ancre), maintenant(),
         "en_cours", ancre or ""))
    return eid


def _verifier_ancre(conn, niveau, sequence, partie_numero, objectif_code, ancre) -> None:
    permises = {a["ancre"] for a in ancres_disponibles(conn, niveau, sequence, partie_numero,
                                                        objectif_code)}
    if (ancre or "") not in permises:
        raise EncartErreur("élément d'ancrage absent de cet objectif (de cette partie) dans "
                           "le livret", "ancre_invalide")


CHAMPS_MODIFIABLES = ("type", "titre", "texte", "solution", "source", "largeur", "partie_numero",
                      "objectif_id", "ancre")


def modifier(conn: sqlite3.Connection, encart_id: str, champs: dict) -> dict:
    """Modification partielle (clés de CHAMPS_MODIFIABLES ; les autres sont
    ignorées). Encart validé : ItemVerrouille (le repasser en cours).
    Changement de partie ou d'objectif : l'ancre doit appartenir à la
    nouvelle place (sinon fin) ; ancre changée : contrôlée. Le `mtime` change
    seulement si quelque chose change."""
    from services.etats_edition import assert_atome_modifiable
    e = lire(conn, encart_id)
    if e is None:
        raise EncartErreur(f"encart {encart_id!r} introuvable", "encart_introuvable")
    assert_atome_modifiable(conn, TYPE_ATOME, encart_id)
    nv = {k: champs[k] for k in CHAMPS_MODIFIABLES if k in champs}
    t = nv.get("type", e["type"])
    if t not in TYPES:
        raise EncartErreur(f"type {t!r} inconnu (attendu : {', '.join(TYPES)})", "type_invalide")
    larg = nv.get("largeur", e["largeur"]) or "pleine"
    if larg not in LARGEURS:
        raise EncartErreur(f"largeur {larg!r} inconnue", "largeur_invalide")
    numero = nv.get("partie_numero")
    if numero in (None, ""):
        numero = e["partie_numero"]                # place inchangée
    oid = nv.get("objectif_id", e.get("objectif_id") or "") or ""
    p, o = _partie_et_objectif(conn, e["niveau"], e["sequence"], numero, oid)
    place_change = (p["id"], (o or {}).get("id") or "") != (e["partie_id"],
                                                           e.get("objectif_id") or "")
    ancre = nv.get("ancre", e.get("ancre") or "") or ""
    if "ancre" in nv and ancre != (e.get("ancre") or "") or place_change and ancre:
        try:
            _verifier_ancre(conn, e["niveau"], e["sequence"], p["numero"],
                            o["code"] if o else "", ancre)
        except EncartErreur:
            if "ancre" in nv and ancre != (e.get("ancre") or ""):
                raise
            ancre = ANCRE_FIN                   # la place change, l'ancre n'y est pas
    valeurs = {"type": t, "titre": (nv.get("titre", e["titre"]) or "").strip(),
               "texte": nv.get("texte", e["texte"]) or "",
               "solution": nv.get("solution", e["solution"]) or "",
               "source": nv.get("source", e["source"]) or "", "largeur": larg,
               "partie_id": p["id"], "objectif_id": (o or {}).get("id") or None, "ancre": ancre}
    avant = {k: (e.get(k) if k != "objectif_id" else (e.get("objectif_id") or None))
             for k in valeurs}
    if avant == valeurs:
        return lire(conn, encart_id)
    ordre = e["ordre"]
    if (valeurs["partie_id"], valeurs["objectif_id"] or "", ancre) != (
            e["partie_id"], e.get("objectif_id") or "", e.get("ancre") or ""):
        ordre = _ordre_suivant(conn, p["id"], valeurs["objectif_id"] or "", ancre)
    conn.execute(f"UPDATE {TABLE} SET type=?, titre=?, texte=?, solution=?, source=?, "
                 "largeur=?, partie_id=?, objectif_id=?, ancre=?, ordre=?, mtime=? WHERE id=?",
                 (valeurs["type"], valeurs["titre"], valeurs["texte"], valeurs["solution"],
                  valeurs["source"], larg, p["id"], valeurs["objectif_id"], ancre, ordre,
                  maintenant(), encart_id))
    return lire(conn, encart_id)


def supprimer(conn: sqlite3.Connection, encart_id: str) -> bool:
    """Supprime l'encart (permis même validé, après confirmation dans
    l'interface, comme les autres atomes). Les encarts restants du niveau
    reçoivent un nouveau `mtime` pour que le livret et les corrigés publiés
    deviennent périmés (le `mtime` de l'encart supprimé disparaît avec lui)."""
    e = lire(conn, encart_id)
    if e is None:
        return False
    conn.execute(f"DELETE FROM {TABLE} WHERE id = ?", (encart_id,))
    conn.execute(f"UPDATE {TABLE} SET mtime = ? WHERE id = (SELECT id FROM {TABLE} "
                 "WHERE niveau = ? ORDER BY mtime DESC LIMIT 1)", (maintenant(), e["niveau"]))
    return True


def controle_validation(conn: sqlite3.Connection, encart_id: str) -> tuple[list, list]:
    """(erreurs, avertissements) du passage à « validé » : contenu complet
    (type, texte, macros connues) ; avertissements : ancre absente du livret,
    défi sans corrigé, sans source, texte long."""
    e = lire(conn, encart_id)
    if e is None:
        return ["encart introuvable"], []
    err, av = controler_contenu(e["type"], e["texte"], e["solution"], e["titre"],
                                e["largeur"], e["source"])
    a = avertissement_ancre(conn, e)
    if a:
        av.insert(0, a)
    return err, av


def hook_validation(conn, encart_id: str) -> None:
    """Hook de services/etats_edition (passage → validé)."""
    from services.etats_edition import ValidationPedagogiqueErreur
    err, _ = controle_validation(conn, encart_id)
    if err:
        raise ValidationPedagogiqueErreur(
            f"L'encart {encart_id} ne peut pas être validé.", err, atome_id=encart_id)


def avertissements_validation(conn, encart_id: str) -> list[str]:
    return controle_validation(conn, encart_id)[1]


def avertissements_sequence(conn, niveau: str, sequence: str) -> list[str]:
    """Validation d'une séquence (avertissements, non bloquants) : encarts dont
    l'élément d'ancrage n'est plus dans le livret."""
    if not est_atome(conn):
        return []
    out = []
    for x in lister(conn, niveau, sequence):
        e = lire(conn, x["id"])
        a = avertissement_ancre(conn, e) if e else None
        if a:
            out.append(a)
    return out


def generer_tex_encart(conn: sqlite3.Connection, encart_id: str, version: str = "eleve",
                       tikz_libraries=None, tblr_libraries=None) -> str:
    """Onglet « Rendu PDF » de l'atelier : l'encart seul, au format du livret
    (même environnement, même préambule), version élève ou corrigée."""
    from services.livret_sequence_6e import document, niveau_court
    e = lire(conn, encart_id)
    if e is None:
        raise EncartErreur(f"encart {encart_id!r} introuvable", "encart_introuvable")
    if version not in ("eleve", "corrigee"):
        raise EncartErreur(f"version invalide : {version!r}", "version_invalide")
    err, _ = controler_contenu(e["type"], e["texte"], e["solution"], e["titre"], e["largeur"],
                               e["source"], exiger_texte=False)
    if err:
        raise EncartErreur("; ".join(err))
    L = [r"\fancyhead[R]{\small\bfseries " + code_place(e)
         + (r" -- \textcolor{seqSixRouge}{corrigé}" if version == "corrigee" else "") + "}"]
    emettre(L, [e])
    titre = f"Encart {niveau_court(conn, e['niveau'])} — {code_place(e)} — {e['titre'] or e['type']}"
    return document(conn, e["niveau"], titre, L, version == "corrigee", tikz_libraries,
                    tblr_libraries)


# ── Enregistrement auprès des états d'édition (v0.61.0) ──────────────────────

def _enregistrer_hooks() -> None:
    from services import etats_edition as ee
    ee.enregistrer_hook_validation(TYPE_ATOME, hook_validation)
    ee.enregistrer_avertissements_validation(TYPE_ATOME, avertissements_validation)


_enregistrer_hooks()
