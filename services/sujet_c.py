r"""services/sujet_c.py — v0.61.1 : sujet C (rattrapage) des évaluations

Décision de Laurent du 25 novembre : « Ok pour un sujet de rattrapage
systématique. » Chaque **évaluation** (pas les tests courts) a trois sujets :
A, B et **C = rattrapage** (`doc/redemarrage_v0_61_1.md`, décisions C1 à C8).

  - **C1 Stockage** — comme les sujets A et B, dans les exercices de la série
    EV de l'évaluation : sujet A dans `enonce` / `corrige`, sujet B dans
    `remed_enonce` / `remed_corrige` (inchangés), **sujet C dans deux
    colonnes nouvelles `exercices.sujet_c_enonce` / `sujet_c_corrige`**
    (TEXT, défaut '' = sujet C non rédigé). Une première ligne
    « % titre C : … » de `sujet_c_enonce` donne un titre propre au sujet C
    (sinon titre de l'atome), comme « % titre B : » pour B.
  - **C2 Migration** — ajout des deux colonnes, idempotent, sans rien
    réécrire : au démarrage de l'appli et par `outils/migrer_sujet_c.py`
    (essai à blanc, --apply avec sauvegarde). Aucune valeur existante ne
    change : les sorties A et B sont identiques avant / après.
  - **C3 Libellé** — « Sujet C --- rattrapage » dans le sous-titre du sujet ;
    « sujet C (rattrapage) » dans les listes et les noms de fichiers
    (`…_C_eleve.pdf`).
  - **C4 Tests courts** — pas de sujet C : l'option « C » est refusée pour un
    test court (le document « Tests courts » et le rendu d'un test court ne
    la proposent pas) ; dans une séance d'évaluation en sujet C, un test court
    est imprimé en sujet B (mention dans l'en-tête de la séance).
  - **C5 Sujet C manquant** — avertissement (jamais un refus) à la
    validation de l'évaluation et à l'import, tant que les lots ne l'ont pas
    tous ; le rendu d'un exercice sans sujet C imprime « Sujet C non
    rédigé. » (comme B).
"""
from __future__ import annotations

import sqlite3

COLONNES = ("sujet_c_enonce", "sujet_c_corrige")
MARQUE_TITRE_C = "% titre C :"
LIBELLE_COURT = "Sujet C --- rattrapage"          # sous-titre LaTeX (C3)
LIBELLE = "Sujet C — rattrapage"                  # interface
SUJETS_EVALUATION = ("A", "B", "C")
SUJETS_TEST_COURT = ("A", "B")
MOTIF_ABSENT = "sujet C (rattrapage) absent"


def colonnes_presentes(conn: sqlite3.Connection) -> bool:
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(exercices)")}
    except sqlite3.Error:
        return False
    return all(c in cols for c in COLONNES)


def migrer(conn: sqlite3.Connection, appliquer: bool = True) -> list[str]:
    """C2 — Colonnes manquantes ajoutées (défaut '') ; retourne leur liste
    (à ajouter si `appliquer` est faux). Idempotent ; rien d'autre n'est
    touché (ni `mtime`, ni les contenus)."""
    try:
        cols = {r[1] for r in conn.execute("PRAGMA table_info(exercices)")}
    except sqlite3.Error:
        return []
    if not cols:
        return []
    manquantes = [c for c in COLONNES if c not in cols]
    if appliquer:
        for c in manquantes:
            conn.execute(f"ALTER TABLE exercices ADD COLUMN {c} TEXT NOT NULL DEFAULT ''")
    return manquantes


def sql_colonnes(conn: sqlite3.Connection, alias: str = "") -> str:
    """Fragment SELECT `, sujet_c_enonce, sujet_c_corrige` ; chaînes vides
    sur une base pas encore migrée (les lecteurs n'ont pas à tester)."""
    p = f"{alias}." if alias else ""
    if colonnes_presentes(conn):
        return "".join(f", {p}{c}" for c in COLONNES)
    return "".join(f", '' AS {c}" for c in COLONNES)


def titre_et_enonce(sujet_c_enonce: str, titre_a: str) -> tuple[str, str]:
    """(titre, énoncé) du sujet C : ligne « % titre C : … » en tête."""
    texte = sujet_c_enonce or ""
    premiere, _, reste = texte.partition("\n")
    if premiere.strip().startswith(MARQUE_TITRE_C):
        return premiere.strip()[len(MARQUE_TITRE_C):].strip() or titre_a, reste
    return titre_a, texte


def lire(conn: sqlite3.Connection, exercice_id: str) -> tuple[str, str]:
    """(sujet_c_enonce, sujet_c_corrige) d'un exercice ('' , '' sans les
    colonnes ou sans l'exercice)."""
    if not colonnes_presentes(conn):
        return "", ""
    r = conn.execute("SELECT sujet_c_enonce, sujet_c_corrige FROM exercices WHERE id = ?",
                     (exercice_id,)).fetchone()
    return ((r[0] or ""), (r[1] or "")) if r else ("", "")


def etat_evaluation(conn: sqlite3.Connection, evaluation_id: str) -> dict:
    """{applicable, exercices, rediges, manquants: [titres], complet} — le
    sujet C d'une évaluation (C5). `applicable` faux pour un test court (pas
    de sujet C) ; `exercices` compte les exercices EV de l'évaluation."""
    from services import evaluations_v2 as ev2
    applicable = ev2.type_evaluation(conn, evaluation_id) != "test_court"
    rows = conn.execute(
        "SELECT x.id, x.titre, x.serie_code" + sql_colonnes(conn, "x") + " FROM "
        "evaluation_exercices ee JOIN exercices x ON x.id = ee.exercice_id WHERE "
        "ee.evaluation_id = ? ORDER BY ee.ordre", (evaluation_id,)).fetchall()
    ev = [r for r in rows if (r[2] or "") == "EV"]
    manquants = [r[1] or r[0] for r in ev if not (r[3] or "").strip()]
    return {"applicable": applicable, "exercices": len(ev),
            "rediges": len(ev) - len(manquants), "manquants": manquants,
            "complet": bool(ev) and not manquants}


def avertissement(conn: sqlite3.Connection, evaluation_id: str) -> str:
    """C5 — Texte d'avertissement (vide si rien à signaler : test court,
    évaluation sans exercice EV, sujet C complet)."""
    e = etat_evaluation(conn, evaluation_id)
    if not e["applicable"] or not e["exercices"] or e["complet"]:
        return ""
    if not e["rediges"]:
        return ("Sujet C (rattrapage) non rédigé : aucun des "
                f"{e['exercices']} exercice(s) n'a de sujet C.")
    return (f"Sujet C (rattrapage) incomplet : {len(e['manquants'])} exercice(s) sur "
            f"{e['exercices']} sans sujet C ({', '.join(e['manquants'])}).")


def sujet_valide_pour(conn: sqlite3.Connection, evaluation_id: str, sujet: str) -> bool:
    """C4 — Le sujet C n'existe pas pour un test court."""
    if sujet != "C":
        return True
    from services import evaluations_v2 as ev2
    return ev2.type_evaluation(conn, evaluation_id) != "test_court"
