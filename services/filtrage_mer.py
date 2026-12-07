r"""services/filtrage_mer.py — v0.62.2

Documents d'un référentiel dont des objectifs sont **traités en mise en route** (MER) :
ces objectifs sortent des documents de leur séquence (décision de Laurent du 6 décembre,
15 h 25 : « sortir ces objectifs des exercices, des fiches de cours, des TP, des
évaluations sommatives » ; modèle à un seul référentiel, 16 h 47 ;
`doc/redemarrage_v0_62_2.md`). Les objectifs traités en MER sont ceux que le référentiel
coche (`services/objectifs_mer.py`, OM1) ; analyse : `col4/mer/CADRAGE_OBJECTIFS_MER.md`
§ 2.3, questions 4 à 7 (réponses par défaut acceptées).

Décisions :

  - **FM1 Qui filtre** — chaque document compilé pour un référentiel reçoit déjà
    `referentiel_id` dans sa cible ; `objectifs_exclus(conn, ref_id)` donne les objectifs
    traités en MER par ce référentiel (présents dans l'atelier). Sans référentiel (rendu
    d'un atome, « Tout compiler » d'une séquence) ou sans objectif en MER : ensemble vide,
    et **chaque document est produit exactement comme avant** (même .tex au caractère
    près : banc « mêmes sorties »).
  - **FM2 Livret de séquence, corrigés, fiches de cours** — la section d'un objectif en
    MER disparaît : bandeau, ligne du tableau de suivi de la couverture, activités
    d'introduction, fiche de cours, exercices EN/AP/EX et leurs remédiations, encarts de
    l'objectif. Un exercice relié aussi à un objectif restant reste (sous le premier
    objectif restant, règle L4). Une partie dont **tous** les objectifs (hors « Cours »)
    sont en MER disparaît entière (activités et fiches de partie, carte mentale, encarts
    de partie) ; une séquence qui n'a plus rien n'est plus une cible.
  - **FM3 Plan de travail** — lu sur le livret filtré (mêmes numéros) ; durée = séances
    des objectifs restants (+ séances de révision des parties restantes) ; TP, AC, AT
    selon FM5 ; évaluations allégées (FM4), évaluation retirée si tous ses objectifs sont
    en MER.
  - **FM4 Évaluations allégées** (sujets A, B, C) — exercices des objectifs en MER
    retirés (objectif d'un exercice : règle E1 du rendu), colonnes de ces objectifs
    retirées du barème ; **barème ramené à 20 par proportion** (points de chaque exercice
    × 20 / total restant, au demi-point, reste réparti au plus grand reste pour que le
    total fasse exactement 20) ; **bonus inchangé** ; **durée = 10 min par objectif
    restant** (une durée réglée dans l'atelier vaut pour l'évaluation entière, pas pour
    la version allégée). Une évaluation dont tous les objectifs sont en MER n'est plus une
    cible (le test court rattaché à un objectif en MER va au document de MER). Une
    évaluation sans objectif en MER : inchangée. Un **test court** (QCM, 1 point par
    question, total jamais ramené à 20) perd seulement ses questions des objectifs en MER
    (points et durée inchangés).
  - **FM5 TP, activités complémentaires, séances d'atelier** (atomes d'un seul tenant,
    séries TP, AC, AT) — retirés seulement si **tous** leurs objectifs sont en MER ;
    s'ils n'en touchent qu'une partie, ils restent et la validation du référentiel
    l'**avertit** (le concepteur le garde si la question sur l'objectif en MER reste utile,
    ou en écrit un autre) ; un atome sans objectif reste.
  - **FM6 Cartes mentales** — une par partie : retirée avec la partie (FM2) ; une partie
    qui n'a qu'une partie de ses objectifs en MER garde sa carte, avec un avertissement.
  - **FM7 Cartes d'automatisme** — un référentiel qui traite des objectifs en MER est en
    mode « progression de mise en route » (les cartes ne servent qu'avec les enveloppes
    Leitner, décision du 6 décembre) : récap, planches, planches par partie et tests
    courts de cartes n'ont plus de cible.
  - **FM8 Vue d'ensemble** — un objectif en MER est marqué « MER » ; ses séances ne
    comptent plus dans la partie ; une partie dont tous les objectifs sont en MER ne
    compte plus de séance (son « Cours » non plus).
"""
from __future__ import annotations

import sqlite3
from decimal import ROUND_HALF_UP, Decimal

TOTAL_ALLEGE = 20.0
MINUTES_PAR_OBJECTIF = 10
SERIES_MONOBLOCS = ("TP", "AC", "AT")
LIBELLES_SERIES = {"TP": "travail personnel", "AC": "activité complémentaire",
                   "AT": "séance d'atelier"}


# ── FM1 Objectifs exclus ─────────────────────────────────────────────────────

def objectifs_exclus(conn: sqlite3.Connection, ref_id: str | None) -> frozenset:
    """Identifiants des objectifs (présents dans l'atelier) que le référentiel traite en
    MER ; vide sans référentiel, sans table, sans objectif coché ou hors du mode
    « objectifs traités en MER » (v0.62.3, MU3)."""
    if not ref_id:
        return frozenset()
    try:
        # v0.62.3 (MU3) — seulement en mode « objectifs traités en MER » : dans un autre
        # mode, les objectifs cochés sont ignorés (gardés, sans effet).
        from services.mise_en_route_referentiel import objectifs_mer_actifs
        if not objectifs_mer_actifs(conn, ref_id):
            return frozenset()
        from services.objectifs_mer import objectifs_traites_en_mer
        return frozenset(d["objectif_id"] for d in objectifs_traites_en_mer(conn, ref_id)
                         if d["present"])
    except sqlite3.Error:
        return frozenset()


def _objectifs_atome(conn, exercice_id: str) -> set:
    return {r[0] for r in conn.execute("SELECT DISTINCT objectif_id FROM objectif_exos "
                                       "WHERE exercice_id = ?", (exercice_id,))}


def sort_atome(conn, exercice_id: str, exclus) -> str:
    """FM5 — 'garder' | 'avertir' (une partie de ses objectifs en MER) | 'retirer' (tous
    ses objectifs en MER)."""
    if not exclus:
        return "garder"
    objs = _objectifs_atome(conn, exercice_id)
    touches = objs & set(exclus)
    if not touches:
        return "garder"
    return "retirer" if touches == objs else "avertir"


# ── FM2 Parties ──────────────────────────────────────────────────────────────

def _est_cours(code: str, numero_partie: int, sequence: str = "") -> bool:
    from services.mises_en_route_6e import est_objectif_cours
    return est_objectif_cours(code, numero_partie, sequence)


def objectifs_de_partie(conn, partie_id: str) -> list[tuple[str, str]]:
    """[(id, code)] des objectifs de capacité de la partie (hors « Cours »)."""
    r = conn.execute("SELECT p.numero, sn.sequence_code FROM sequence_parties p JOIN "
                     "sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE p.id = ?",
                     (partie_id,)).fetchone()
    if r is None:
        return []
    return [(o[0], o[1]) for o in conn.execute("SELECT id, code FROM objectifs WHERE "
                                               "partie_id = ? ORDER BY code", (partie_id,))
            if not _est_cours(o[1], r[0], r[1])]


def partie_entierement_en_mer(conn, partie_id: str, exclus) -> bool:
    """FM2 — tous les objectifs de capacité de la partie sont en MER (et elle en a)."""
    if not exclus:
        return False
    objs = objectifs_de_partie(conn, partie_id)
    return bool(objs) and all(o[0] in exclus for o in objs)


def partie_en_partie_en_mer(conn, partie_id: str, exclus) -> bool:
    """FM6 — au moins un objectif de la partie en MER, pas tous."""
    if not exclus:
        return False
    objs = objectifs_de_partie(conn, partie_id)
    n = sum(1 for o in objs if o[0] in exclus)
    return 0 < n < len(objs)


def _partie_id(conn, niveau: str, sequence: str, numero: int) -> str | None:
    r = conn.execute("SELECT p.id FROM sequence_parties p JOIN sequences_par_niveau sn ON "
                     "sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? AND "
                     "sn.sequence_code = ? AND p.numero = ?", (niveau, sequence, numero)
                     ).fetchone()
    return r[0] if r else None


def numeros_parties_retirees(conn, niveau: str, sequence: str, exclus) -> set:
    """Numéros des parties de la séquence retirées entières (FM2)."""
    if not exclus:
        return set()
    out = set()
    for pid, num in conn.execute(
            "SELECT p.id, p.numero FROM sequence_parties p JOIN sequences_par_niveau sn ON "
            "sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? AND sn.sequence_code = ?",
            (niveau, sequence)).fetchall():
        if partie_entierement_en_mer(conn, pid, exclus):
            out.add(int(num))
    return out


def filtrer_sequence(conn, seq: dict, exclus) -> dict:
    """FM2 — structure du livret (`livret_sequence_6e.lire_sequence_6e`, objectifs portant
    leur `id`) sans les objectifs en MER ni les parties retirées entières. Exclus vide :
    `seq` tel quel (même objet)."""
    if not exclus:
        return seq
    retirees = numeros_parties_retirees(conn, seq["niveau"], seq["code"], exclus)
    parties = []
    for p in seq["parties"]:
        if p["numero"] in retirees:
            continue
        q = dict(p)
        q["objectifs"] = [o for o in p["objectifs"] if o.get("id") not in exclus]
        parties.append(q)
    return {**seq, "parties": parties}


def sequence_vide(conn, niveau: str, sequence: str, exclus) -> bool:
    """Plus aucun objectif de capacité restant dans la séquence (FM2 : plus une cible)."""
    if not exclus:
        return False
    restants = 0
    for pid, num in conn.execute(
            "SELECT p.id, p.numero FROM sequence_parties p JOIN sequences_par_niveau sn ON "
            "sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? AND sn.sequence_code = ?",
            (niveau, sequence)).fetchall():
        restants += sum(1 for o in objectifs_de_partie(conn, pid) if o[0] not in exclus)
    total = conn.execute("SELECT COUNT(*) FROM sequence_parties p JOIN sequences_par_niveau sn "
                         "ON sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? AND "
                         "sn.sequence_code = ?", (niveau, sequence)).fetchone()[0]
    return total > 0 and restants == 0


# ── FM4 Évaluations allégées ─────────────────────────────────────────────────

def _demi(x: float) -> float:
    return float((Decimal(str(x)) * 2).to_integral_value(ROUND_HALF_UP) / 2)


def repartir_points(points: list[float], total: float) -> list[float]:
    """Points ramenés à `total` par proportion, au demi-point, somme exacte (plus grands
    restes). Liste vide ou somme nulle : inchangée."""
    s = sum(points)
    if not points or s <= 0:
        return list(points)
    bruts = [p * total / s for p in points]
    demis = [int(b * 2) for b in bruts]                 # au demi-point inférieur
    manque = int(round(total * 2)) - sum(demis)
    ordre = sorted(range(len(points)), key=lambda i: (-(bruts[i] * 2 - demis[i]), i))
    for i in ordre[:max(0, manque)]:
        demis[i] += 1
    return [d / 2 for d in demis]


def evaluation_retiree(st: dict, exclus) -> bool:
    """Tous les objectifs (évalués) de l'évaluation sont en MER."""
    if not exclus or not st.get("objectifs"):
        return False
    return all(o["id"] in exclus for o in st["objectifs"])


def alleger(st: dict, exclus, bareme_20: bool = True) -> dict | None:
    """FM4 — structure (`render_evaluation.structure_evaluation_6e`) sans les objectifs en
    MER : None si tous ses objectifs y sont ; `st` tel quel (même objet) si aucun ;
    sinon copie avec `allegee` = {retires, total_origine, duree}. `bareme_20=False`
    (test court) : points et durée gardés (`duree` None)."""
    if not exclus:
        return st
    retires = [o for o in st.get("objectifs") or [] if o["id"] in exclus]
    if not retires:
        return st
    if len(retires) == len(st["objectifs"]):
        return None
    et_retirees = {o["etiquette"] for o in retires}
    gardes = [o for o in st["objectifs"] if o["id"] not in exclus]
    exos = [dict(e) for e in st["exercices"] if e.get("objectif") not in et_retirees]
    avec_obj = [e for e in exos if e.get("objectif")]
    if bareme_20:
        nouveaux = repartir_points([float(e["points"]) for e in avec_obj], TOTAL_ALLEGE)
        for e, p in zip(avec_obj, nouveaux):
            e["points"] = p
    par_obj = {o["etiquette"]: 0.0 for o in gardes}
    for e in avec_obj:
        par_obj[e["objectif"]] = par_obj.get(e["objectif"], 0.0) + e["points"]
    objectifs = [{**o, "points": par_obj.get(o["etiquette"], 0.0)} for o in gardes]
    return {**st, "objectifs": objectifs, "exercices": exos,
            "total": sum(par_obj.values()),
            "allegee": {"retires": [o["etiquette"] for o in retires],
                        "total_origine": st.get("total"),
                        "duree": (MINUTES_PAR_OBJECTIF * len(gardes)) if bareme_20 else None}}


def est_test_court(conn, evaluation_id: str) -> bool:
    from services.evaluations_v2 import type_evaluation
    return type_evaluation(conn, evaluation_id) == "test_court"


def alleger_pour(conn, st: dict, exclus) -> dict | None:
    """`alleger` selon le type de l'évaluation (test court : sans barème sur 20)."""
    if not exclus:
        return st
    return alleger(st, exclus, bareme_20=not est_test_court(conn, st["id"]))


def structure_evaluation(conn, evaluation_id: str, exclus) -> dict | None:
    """Structure de l'évaluation pour un référentiel (FM4) : None = retirée."""
    from services.render_evaluation import structure_evaluation_6e
    return alleger_pour(conn, structure_evaluation_6e(conn, evaluation_id), exclus)


def objectifs_evaluation_ids(conn, evaluation_id: str) -> set:
    return {r[0] for r in conn.execute("SELECT objectif_id FROM evaluation_objectifs WHERE "
                                       "evaluation_id = ?", (evaluation_id,))}


def evaluation_toute_en_mer(conn, evaluation_id: str, exclus) -> bool:
    """Objectifs évalués (liens `evaluation_objectifs`) tous en MER (et au moins un)."""
    if not exclus:
        return False
    objs = objectifs_evaluation_ids(conn, evaluation_id)
    return bool(objs) and objs <= set(exclus)


# ── FM5, FM6 Avertissements ──────────────────────────────────────────────────

def avertissements(conn, ref_id: str) -> list[str]:
    """Atomes d'un seul tenant (TP, AC, AT) qui touchent une partie seulement de leurs
    objectifs en MER ; cartes mentales des parties qui n'ont qu'une partie de leurs
    objectifs en MER. Vide sans objectif en MER."""
    exclus = objectifs_exclus(conn, ref_id)
    if not exclus:
        return []
    r = conn.execute("SELECT niveau FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    if r is None:
        return []
    niveau = r[0]
    from services.mises_en_route_6e import hors_principal
    out = []
    for eid, serie, num, seq in conn.execute(
            "SELECT id, serie_code, num, sequence FROM exercices WHERE niveau = ? AND "
            "serie_code IN ('TP', 'AC', 'AT') ORDER BY sequence, serie_code, num",
            (niveau,)).fetchall():
        if hors_principal(seq):
            continue
        if sort_atome(conn, eid, exclus) == "avertir":
            touches = sorted(_etiquette(conn, o) for o in _objectifs_atome(conn, eid) & exclus)
            out.append(f"{LIBELLES_SERIES[serie]} {seq} {serie}{int(num or 0):02d} : touche "
                       f"aussi {', '.join(touches)} (traité(s) en MER) — gardé")
    try:
        from services.cartes_mentales import table_presente
        cartes = table_presente(conn)
    except sqlite3.Error:
        cartes = False
    if cartes:
        for pid, seq, num in conn.execute(
                "SELECT c.partie_id, sn.sequence_code, p.numero FROM cartes_mentales c JOIN "
                "sequence_parties p ON p.id = c.partie_id JOIN sequences_par_niveau sn ON "
                "sn.id = p.sequence_par_niveau_id WHERE sn.niveau = ? ORDER BY 2, 3",
                (niveau,)).fetchall():
            if partie_en_partie_en_mer(conn, pid, exclus):
                touches = sorted(f"{seq}-{c}" for i, c in objectifs_de_partie(conn, pid)
                                 if i in exclus)
                out.append(f"carte mentale {seq} partie {num} : des branches peuvent "
                           f"porter sur {', '.join(touches)} (traité(s) en MER) — gardée")
    return out


def _etiquette(conn, objectif_id: str) -> str:
    from services.objectifs_mer import objectif
    o = objectif(conn, objectif_id)
    return o["etiquette"] if o else objectif_id


# ── FM3, FM8 Séances ─────────────────────────────────────────────────────────

def seances_objectif_comptees(code: str, numero_partie: int, sequence: str, objectif_id: str,
                              exclus, partie_retiree: bool) -> bool:
    """Les séances de cet objectif comptent-elles au principal ? Non s'il est en MER, ni
    (pour le « Cours ») si sa partie est retirée entière."""
    if not exclus:
        return True
    if objectif_id in exclus:
        return False
    return not partie_retiree
