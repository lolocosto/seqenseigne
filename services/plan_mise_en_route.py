r"""services/plan_mise_en_route.py — v0.62.4 : document « Plan de mise en route ».

Décision de Laurent du 8 décembre (22 h 24, `col4/progressions/DECISIONS_PROGRESSIONS.md`) :
l'ensemble des objectifs traités en MER d'un référentiel forme une **pseudo-séquence** ;
un seul document « Plan de mise en route » par référentiel, l'équivalent du plan de travail.

Décisions (`doc/redemarrage_v0_62_4.md`) :

  - PM1 Catalogue — type `plan_mise_en_route_6e` (clé nouvelle, G3), dans « Documents à
    publier » à côté de la vue d'ensemble (ordre 0, comme elle), décoché, sans option ;
    seulement pour un référentiel qui coche des objectifs traités en MER (même condition que
    le document de MER, OM8) ; une cible unique (document du référentiel), aucune quand le
    référentiel n'a pas d'objectif en MER (hors du mode « objectifs traités en MER » : les
    cases sont ignorées, MU3).
  - PM2 Côté élève seulement — pas de corrigé ni de version professeur. Mise en forme du
    plan de travail de 6e (`plan_travail_6e` : titre vert souligné, sous-titre bleu,
    `document` du modèle Fiches).
  - PM3 Contenu — en-tête : le principe (quelques minutes en début de séance, même méthode
    répétée, test court un jour d'évaluation) ; tableau **groupé par séquence d'accueil**
    (ordre du cycle), une ligne par objectif : code et intitulé, fiche de cours (titre),
    exercices de séance de la catégorie MER (codes), « Je m'entraîne » = autant de cases que
    de séances prévues (`objectifs.nb_seances`, arrondi ; « séances à saisir » sans séance),
    test court (case et note sur le nombre de questions ; test de partie partagé :
    « avec A3-32 ») ; total des séances en bas ; rappel de la règle des tests courts
    (1 point par question, pas de bonus).
  - PM4 Source — l'atelier, comme le document de MER (OM8) : objectifs présents, leur fiche,
    leurs exercices MR, leur test court. Un objectif disparu de l'atelier (référentiel figé)
    n'a pas de ligne.
  - PM5 Compilation, cache et péremption comme les autres documents du référentiel :
    périmé par les fiches de cours, les exercices et les évaluations du niveau, et par un
    changement de la liste des objectifs en MER (OM9).
  - Plus tard (progressions) : date prévue du test court.
"""
from __future__ import annotations

import sqlite3

TYPE_DOCUMENT = "plan_mise_en_route_6e"

PRINCIPE = (
    "Chaque séance commence par quelques minutes de mise en route : on répète la même "
    "méthode, un exercice de séance à la fois, jusqu'à ce qu'elle devienne automatique. "
    "La fiche de cours de l'objectif se colle dans le cahier au début de l'entraînement. "
    "Quand l'entraînement est terminé, un test court le vérifie, un jour d'évaluation.")
CONSIGNE = "Coche une case « Je m'entraîne » à chaque séance, puis la case du test court."
REGLE_TESTS_COURTS = ("Tests courts : 1 point par question, note sur le nombre de questions "
                      "du test ; pas de bonus.")

PREAMBULE = (
    r"\newcommand{\seqPlanMerCase}{\framebox[0.95em]{\rule{0pt}{0.62em}}}",
)


class PlanMiseEnRouteErreur(ValueError):
    def __init__(self, message: str, code: str = "aucun_objectif_mer"):
        super().__init__(message)
        self.code = code


def _fmt(x: float) -> str:
    return str(int(x)) if float(x).is_integer() else str(x).replace(".", ",")


def _sequence(conn, niveau: str, code: str) -> tuple[str, int]:
    r = conn.execute(
        "SELECT sdc.nom, sdc.numero FROM sequences_par_niveau sn "
        "JOIN param_niveaux pn ON pn.code = sn.niveau "
        "JOIN sequences_du_cycle sdc ON sdc.code = sn.sequence_code "
        "AND sdc.cycle_code = pn.cycle_code WHERE sn.niveau = ? AND sn.sequence_code = ?",
        (niveau, code)).fetchone()
    return ((r[0] or "", r[1] or 0) if r else ("", 0))


def lignes(conn: sqlite3.Connection, ref_id: str) -> list[dict]:
    """PM3 — [{sequence, nom, objectifs: [{etiquette, nom, fiche, exercices, seances,
    test}]}] dans l'ordre du cycle ; vide sans objectif en MER (PM1)."""
    from services import objectifs_mer as om
    groupes: dict[str, dict] = {}
    for d in om.objectifs_traites_en_mer(conn, ref_id):
        if not d["present"]:
            continue                                             # PM4
        o = om.objectif(conn, d["objectif_id"])
        if o is None:
            continue
        if o["sequence"] not in groupes:
            nom, numero = _sequence(conn, o["niveau"], o["sequence"])
            groupes[o["sequence"]] = {"sequence": o["sequence"], "nom": nom, "numero": numero,
                                      "niveau": o["niveau"], "objectifs": []}
        f = om.fiche_de_cours(conn, o["id"])
        t = om.test_court(conn, o["id"])
        partage = None
        if t is None:
            tp = om.test_court_partage(conn, o["id"])
            if tp is not None:
                autre = om.objectif(conn, tp["objectif_id"])
                partage = autre["etiquette"] if autre else ""
                t = om.test_court(conn, tp["objectif_id"])
        r = conn.execute("SELECT nb_seances FROM objectifs WHERE id = ?", (o["id"],)).fetchone()
        try:
            seances = float(r[0]) if r and r[0] is not None else 0.0
        except (TypeError, ValueError):
            seances = 0.0
        groupes[o["sequence"]]["objectifs"].append({
            "etiquette": o["etiquette"], "code": o["code"], "nom": o["nom"],
            "fiche": f["titre"] if f else "",
            "exercices": [x["code"] for x in om.exercices_mer(conn, o["id"])],
            "seances": seances,
            "test": ({"nb_questions": t["nb_questions"], "partage": partage}
                     if t is not None else None)})
    out = sorted(groupes.values(), key=lambda g: (g["numero"], g["sequence"]))
    for g in out:
        g["objectifs"].sort(key=lambda x: x["code"])
    return out


def total_seances(groupes: list[dict]) -> float:
    return sum(o["seances"] for g in groupes for o in g["objectifs"])


def _cases(seances: float) -> str:
    n = int(round(seances))
    if n <= 0:
        return r"{\footnotesize\color{seqSixGrisTexte}séances à saisir}"
    return " ".join([r"\seqPlanMerCase{}"] * n)              # coupure possible entre cases


def _test(t: dict | None) -> str:
    if t is None:
        return r"{\footnotesize\color{seqSixGrisTexte}---}"
    n = t["nb_questions"]
    s = r"\seqPlanMerCase{} \ldots{}\,/\," + str(n)
    if t.get("partage"):
        s += r"\newline{\scriptsize avec " + t["partage"] + "}"
    return s


def corps(groupes: list[dict], titre: str) -> list[str]:
    from services.plan_travail_6e import souligner
    total = total_seances(groupes)
    nb = sum(len(g["objectifs"]) for g in groupes)
    L = [r"\fancyhead[R]{\small\bfseries Plan de mise en route -- page \thepage}",
         r"\begin{center}{\Large\bfseries\color{seqSixVert}" + souligner(titre) + r"}\\[3pt]",
         r"{\small\color{seqSixBleu}" + f"{nb} objectif{'s' if nb > 1 else ''} en mise en route"
         + f" --- {_fmt(total)} séance{'s' if total > 1 else ''}" + "}",
         r"\end{center}",
         r"\begin{tcolorbox}[enhanced, colback=white, colframe=seqSixBleu, boxrule=0.8pt,"
         r" sharp corners, left=4pt, right=4pt, top=3pt, bottom=3pt]",
         PRINCIPE + r"\par\smallskip{\itshape " + CONSIGNE + "}",
         r"\end{tcolorbox}", r"\medskip"]
    entete = (r"\textbf{Objectif} & \textbf{Fiche de cours} & \textbf{Exercices de séance} & "
              r"\textbf{Je m'entraîne} & \textbf{Test court}\\ \hline")
    for g in groupes:
        L.append(r"\needspace{6\baselineskip}")
        L.append(r"\noindent{\bfseries\itshape " + souligner(
            r"\textgreater{} " + " : ".join(x for x in (g["sequence"], g["nom"]) if x))
            + r"}\par\smallskip")
        L.append(r"\noindent{\small\renewcommand{\arraystretch}{1.35}"
                 r"\begin{tabular}{|p{5.2cm}|p{3.2cm}|p{2.2cm}|p{3.7cm}|p{1.7cm}|}\hline")
        L.append(entete)
        for o in g["objectifs"]:
            L.append(r"\textbf{" + o["etiquette"] + "} " + o["nom"]
                     + " & " + (o["fiche"] or r"{\color{seqSixGrisTexte}---}")
                     + " & " + (", ".join(o["exercices"]) or r"{\color{seqSixGrisTexte}---}")
                     + " & " + _cases(o["seances"])
                     + " & " + _test(o["test"]) + r"\\ \hline")
        L.append(r"\end{tabular}}\par\medskip")
    L += [r"\vfill",
          r"\noindent{\bfseries\color{seqSixBleu}Total : " + _fmt(total)
          + f" séance{'s' if total > 1 else ''} de mise en route" + r"}\par\smallskip",
          r"\noindent{\small " + REGLE_TESTS_COURTS + r"}\par"]
    return L


def generer_plan_mise_en_route(conn: sqlite3.Connection, ref_id: str, tikz_libraries=None,
                               tblr_libraries=None) -> str:
    """PM2 — .tex du plan de mise en route du référentiel (version élève seulement)."""
    from services.livret_sequence_6e import document, niveau_court
    from services.plan_travail_6e import PREAMBULE_PLAN
    groupes = lignes(conn, ref_id)
    if not groupes:
        raise PlanMiseEnRouteErreur(f"{ref_id} : aucun objectif traité en MER")
    niveau = groupes[0]["niveau"]
    titre = f"Plan de mise en route --- {niveau_court(conn, niveau)}"
    return document(conn, niveau, f"Plan de mise en route {niveau_court(conn, niveau)} — {ref_id}",
                    corps(groupes, titre), False, tikz_libraries, tblr_libraries,
                    preambule_sup=tuple(PREAMBULE_PLAN) + PREAMBULE)
