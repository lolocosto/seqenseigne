"""services/gabarits_documents.py — v0.52.1 (types 6e complétés en v0.52.2)

Gabarit de documents d'un référentiel : la liste des documents qu'il
publie et leur mise en forme. Champ `referentiel_niveaux.gabarit_documents` :

  - « cycle4 »  : les 9 types historiques (services/referentiel_documents.py),
                  mêmes clés, mêmes options — **rien ne change** ;
  - « sixieme » : documents au style de l'équipe de 6e (module LaTeX
                  `seqenseigne-style6e`) : livret de séquence 6e, fiches de
                  cours 6e, corrigés enseignant 6e ; v0.52.2 : évaluations,
                  travaux personnels, activités complémentaires, séances
                  d'atelier.

Décisions (cadrage du 19 octobre, `doc/redemarrage_v0_52_1.md`) :

  - G1 Défaut `cycle4` pour tous les référentiels existants (colonne ajoutée
    avec DEFAULT) ; à la création, valeur proposée selon le niveau : N09 →
    `sixieme`, N10 à N12 → `cycle4`.
  - G2 Modifiable tant que le référentiel est « en_cours », figé ensuite.
  - G3 Aucune clé de type n'est renommée : les chaînes `type|cible` sont
    enregistrées côté classe (progression_doc). Les types du gabarit 6e ont
    des clés nouvelles.
  - G4 La contrainte CHECK qui figeait les 9 types sur
    `referentiel_documents.type_document` est levée (reconstruction unique,
    sauvegarde JSON) ; la validation se fait ici, d'après le catalogue.
  - G5 Changer de gabarit ne supprime rien : les lignes de l'autre gabarit
    restent en base (options conservées), simplement non affichées ni
    compilées ni proposées.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

GABARITS = ("cycle4", "sixieme")
GABARIT_DEFAUT = "cycle4"

# v0.52.4 (M1) — Le gabarit est un **modèle de référentiel** (conception et
# mise en forme), indépendant du niveau : tout référentiel de N09 à N12 peut
# choisir l'un ou l'autre. Les valeurs techniques (`cycle4`, `sixieme`)
# restent en base et dans le format d'échange ; seuls les libellés changent.
LIBELLES_GABARITS = {"cycle4": "Notions et méthodes",
                     "sixieme": "Fiches de cours par objectif"}

# Description affichée à la création et dans « Documents à publier » :
# documents produits, séries proposées, règles de complétude.
MODELES = {
    "cycle4": {
        "libelle": LIBELLES_GABARITS["cycle4"],
        "resume": ("Chaque objectif reçoit une méthode et des notions ; "
                   "livrets du cycle 4."),
        "documents": ("livret de séquence, livrets d'exercices, de cours, de fiches, "
                      "de plans de travail et de corrigés, évaluations, cartes "
                      "d'automatisme"),
        "series": "F, A, E ; révisions et activités d'approche",
        "completude": ("par objectif d'exercices : au moins un exercice F, A et E, "
                       "critères F, A et E ; notions, méthodes et cartes validées"),
    },
    "sixieme": {
        "libelle": LIBELLES_GABARITS["sixieme"],
        "resume": ("Pas de notions ni de méthodes : une fiche de cours par objectif, "
                   "à compléter dans le livret d'exercices, complète dans le plan de "
                   "travail, distribuée pour le cahier de cours."),
        "documents": ("livret de séquence (fiches à compléter), fiches de cours, plans "
                      "de travail, corrigés, évaluations par compétence, travaux "
                      "personnels, activités complémentaires, séances d'atelier"),
        "series": ("F, A, E (facultative) ; activités d'introduction ; TP, AC, AT ; "
                   "EV (sujet B dans la remédiation)"),
        "completude": ("par objectif d'exercices : au moins un exercice F et un "
                       "exercice A, critères F et A, la fiche de cours de l'objectif"),
    },
}


def est_modele_fiches(gabarit) -> bool:
    """Modèle « Fiches de cours par objectif » (valeur technique `sixieme`)."""
    return normaliser(gabarit) == "sixieme"

# Niveaux dont le gabarit proposé à la création est « sixieme ».
NIVEAUX_SIXIEME = ("N09",)


class GabaritErreur(Exception):
    def __init__(self, message: str, code: str = "gabarit_invalide"):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class TypeDocument:
    """Un type de document d'un gabarit.

    - `cle`        : type_document en base (jamais renommé, G3) ;
    - `libelle`    : titre affiché dans « Documents à publier » ;
    - `description`: sous-titre ;
    - `options`    : options par défaut (dont `actif`) ;
    - `valeurs`    : valeurs permises des options énumérées ;
    - `generateur` : producteur enregistré dans
                     services/orchestrateur_compilation.REGISTRE (même clé) ;
    - `champs`     : options à afficher (clé, libellé), pour l'interface
                     générique des nouveaux types (les 9 types du cycle 4
                     gardent leur interface propre).
    """
    cle: str
    libelle: str
    description: str
    options: dict
    valeurs: dict = field(default_factory=dict)
    generateur: str = ""
    champs: tuple = ()

    def options_par_defaut(self) -> dict:
        return dict(self.options)


# ── Gabarit cycle 4 : les 9 types historiques, à l'identique ────────────────

_LIBELLES_CYCLE4 = {
    "livret_sequence": ("Livret de séquence",
                        "Un livret par séquence. Mêmes options pour toutes les séquences."),
    "livret_exercices": ("Livret d'exercices",
                         "Tous les exercices du niveau, organisés par séquence."),
    "livret_cours": ("Livret de cours",
                     "Toutes les notions et méthodes du niveau, par séquence."),
    "livret_fiches": ("Livret de fiches de cours",
                      "Toutes les fiches de cours du niveau, par séquence."),
    "livret_plans": ("Livret de plans de travail",
                     "Plans de travail des séquences du niveau."),
    "livret_corriges": ("Livret de corrigés d'exercices",
                        "Tous les corrigés du niveau, organisés par séquence."),
    "evaluation": ("Évaluations",
                   "Une page par évaluation déclarée."),
    "livret_cartes_recap": ("Récap des cartes d'automatisme",
                            "Pour l'enseignant : 8 cartes par page."),
    "livret_cartes_planches": ("Planches de cartes d'automatisme",
                               "Pour les élèves : 16 exemplaires par carte par feuille."),
}

_GENERATEURS_CYCLE4 = {
    "livret_sequence": "services.livret_sequence.generer_livret_sequence",
    "livret_exercices": "services.livret_recap_exos.generer_recap_exos",
    "livret_cours": "services.livret_recap_cours.generer_recap_cours",
    "livret_fiches": "services.livret_fiches.generer_livret_fiches",
    "livret_plans": "services.livret_plans_de_travail.generer_livret_plans_de_travail",
    "livret_corriges": "services.livret_corriges.generer_livret_corriges",
    "evaluation": "services.render_evaluation.generer_tex_evaluation",
    "livret_cartes_recap": "services.livret_cartes_recap.generer_livret_cartes_recap",
    "livret_cartes_planches":
        "services.livret_cartes_planches.generer_livret_cartes_planches",
}


def _catalogue_cycle4() -> tuple:
    # Source des clés et options : services/referentiel_documents.py
    # (TYPES_DOCUMENT, OPTIONS_PAR_DEFAUT, ENUMS), inchangé depuis v0.48.1.
    from services import referentiel_documents as rd
    out = []
    for cle in rd.TYPES_DOCUMENT:
        defaut = rd.OPTIONS_PAR_DEFAUT[cle]
        valeurs = {k: tuple(v) for k, v in rd.ENUMS.items() if k in defaut}
        lib, desc = _LIBELLES_CYCLE4[cle]
        out.append(TypeDocument(cle=cle, libelle=lib, description=desc,
                                options=dict(defaut), valeurs=valeurs,
                                generateur=_GENERATEURS_CYCLE4[cle]))
    return tuple(out)


# ── Gabarit 6e ───────────────────────────────────────────────────────────────

VERSIONS_6E = ("eleve", "corrigee")
FICHES_PLAN_6E = ("texte_complet", "titre")             # v0.52.3
REMEDIATIONS_6E = ("apres_exercice", "en_fin", "aucune")
DECOUPAGES_6E = ("par_sequence", "annuel", "les_deux")
SUJETS_6E = ("A", "B")                                   # v0.52.2 (tests courts)
# v0.61.1 (C3, C4) — Évaluations : trois sujets, C = rattrapage (décision du
# 25 novembre) ; les tests courts gardent A et B.
SUJETS_EVALUATION_6E = ("A", "B", "C")
# v0.62.0 (E4) — valeurs de l'option « Sujet » des documents : plusieurs sujets = une
# cible par sujet (services/referentiel_documents_compilation.SUJETS_MULTIPLES) ; les
# générateurs ne reçoivent toujours qu'un sujet (A, B ou C).
OPTION_SUJET_EVALUATION_6E = SUJETS_EVALUATION_6E + ("ABC",)
OPTION_SUJET_TEST_COURT_6E = SUJETS_6E + ("AB",)
# v0.52.8 (C2) — « selon_evaluation » (nouveau défaut) : chaque évaluation
# suit son réglage, sinon le marquage de ses exercices (règle C1) ; les autres
# valeurs imposent la mention à toutes les évaluations du niveau.
CALCULATRICE_6E = ("selon_evaluation", "interdite", "autorisee", "non_precisee")

_CATALOGUE_SIXIEME = (
    TypeDocument(
        cle="livret_sequence_6e",
        libelle="Livret de séquence",
        description=("Un livret d'exercices par séquence : par objectif, "
                     "activités d'introduction, fiche de cours à compléter, "
                     "exercices F, A, E et remédiations."),
        options={"actif": False, "version": "eleve", "inclure_activites": True,
                 "inclure_serie_E": True, "remediations": "apres_exercice"},
        valeurs={"version": VERSIONS_6E, "remediations": REMEDIATIONS_6E},
        generateur="services.livret_sequence_6e.generer_livret_sequence_6e",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),
                ("inclure_activites", "Activités d'introduction", None),
                ("inclure_serie_E", "Exercices d'expertise (E)", None),
                ("remediations", "Remédiations",
                 (("apres_exercice", "après l'exercice"), ("en_fin", "en fin de livret"),
                  ("aucune", "aucune")))),
    ),
    TypeDocument(
        cle="fiches_cours_6e",
        libelle="Fiches de cours",
        description="Les fiches de cours en version complète.",
        options={"actif": False, "decoupage": "par_sequence"},
        valeurs={"decoupage": DECOUPAGES_6E},
        generateur="services.livret_sequence_6e.generer_fiches_cours_6e",
        champs=(("decoupage", "Découpage",
                 (("par_sequence", "par séquence"), ("annuel", "un livret annuel"),
                  ("les_deux", "les deux"))),),
    ),
    # v0.55.0 — Cartes mentales de partie (services/cartes_mentales.py).
    TypeDocument(
        cle="cartes_mentales_6e",
        libelle="Cartes mentales",
        description=("Une carte mentale par partie de séquence, une par page "
                     "(élève : à compléter ; complète)."),
        options={"actif": False, "version": "eleve", "decoupage": "par_sequence"},
        valeurs={"version": VERSIONS_6E, "decoupage": DECOUPAGES_6E},
        generateur="services.cartes_mentales.generer_cartes_mentales_6e",
        champs=(("version", "Version", (("eleve", "élève (à compléter)"),
                                        ("corrigee", "complète"))),
                ("decoupage", "Découpage",
                 (("par_sequence", "par séquence"), ("annuel", "un livret annuel"),
                  ("les_deux", "les deux")))),
    ),
    TypeDocument(
        cle="corriges_6e",
        libelle="Corrigés enseignant",
        description="Le livret en version corrigée, remédiations comprises.",
        options={"actif": False, "decoupage": "par_sequence", "inclure_activites": True,
                 "inclure_serie_E": True},
        valeurs={"decoupage": DECOUPAGES_6E},
        generateur="services.livret_sequence_6e.generer_corriges_6e",
        champs=(("decoupage", "Découpage",
                 (("par_sequence", "par séquence"), ("annuel", "un livret annuel"),
                  ("les_deux", "les deux"))),
                ("inclure_activites", "Activités d'introduction", None),
                ("inclure_serie_E", "Exercices d'expertise (E)", None)),
    ),
    # v0.52.2 — Évaluations (module Évaluations, exercices de la série EV :
    # sujet A dans l'énoncé, sujet B dans la remédiation) et documents rangés
    # dans l'atelier d'exercices (séries TP, AC, AT : un atome = un document).
    TypeDocument(
        cle="evaluation_6e",
        libelle="Évaluations",
        description=("Une par évaluation du niveau : barème par compétence, "
                     "sujet A, B ou C (C : rattrapage ; un test court n'a que A et B)."),
        options={"actif": False, "sujet": "A", "version": "eleve",
                 "calculatrice": "selon_evaluation"},
        valeurs={"sujet": OPTION_SUJET_EVALUATION_6E, "version": VERSIONS_6E,
                 "calculatrice": CALCULATRICE_6E},
        generateur="services.render_evaluation.generer_tex_evaluation_6e",
        champs=(("sujet", "Sujet", (("A", "A"), ("B", "B"), ("C", "C (rattrapage)"),
                                    ("ABC", "A, B et C (un PDF par sujet)"))),
                ("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),
                ("calculatrice", "Calculatrice",
                 (("selon_evaluation", "selon l'évaluation"), ("interdite", "interdite"),
                  ("autorisee", "autorisée"), ("non_precisee", "non précisée")))),
    ),
    TypeDocument(
        cle="travaux_personnels_6e",
        libelle="Travaux personnels",
        description="Un document par travail personnel (série TP de l'atelier d'exercices).",
        options={"actif": False, "version": "eleve"},
        valeurs={"version": VERSIONS_6E},
        generateur="services.documents_6e.generer_document_6e",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),),
    ),
    TypeDocument(
        cle="activites_complementaires_6e",
        libelle="Activités complémentaires",
        description="Un document par activité complémentaire (série AC).",
        options={"actif": False, "version": "eleve"},
        valeurs={"version": VERSIONS_6E},
        generateur="services.documents_6e.generer_document_6e",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),),
    ),
    # v0.52.3 — Plan de travail de l'équipe de 6e (une cible par séquence).
    TypeDocument(
        cle="plans_travail_6e",
        libelle="Plans de travail",
        description=("Un plan de travail par séquence : "
                     "objectifs, activités, à retenir, exercices du livret O / ( ) / [ ], "
                     "travaux personnels, synthèse et évaluation."),
        options={"actif": False, "fiches": "texte_complet"},
        valeurs={"fiches": FICHES_PLAN_6E},
        generateur="services.plan_travail_6e.generer_plan_travail_6e",
        champs=(("fiches", "À retenir",
                 (("texte_complet", "fiche en entier"), ("titre", "titre seulement"))),),
    ),
    TypeDocument(
        cle="seances_atelier_6e",
        libelle="Séances d'atelier",
        description="Un document par séance d'atelier (série AT).",
        options={"actif": False, "version": "eleve"},
        valeurs={"version": VERSIONS_6E},
        generateur="services.documents_6e.generer_document_6e",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),),
    ),
)


# ── v0.54.0 (RI6) — Référentiel de mises en route au modèle « Fiches » ──────
#
# Documents d'une séquence de mise en route (services/mises_en_route_6e.py,
# MR5, D-DOS, D-AC), publiés **par partie** : une partie de mise en route est
# un bloc de séances placé librement dans la progression de la classe (décision
# du 22 octobre 2026), ses documents la suivent. Clés nouvelles (G3), toutes
# préfixées « mer_ ». Même générateur que l'onglet « Rendu PDF » de l'atelier
# (`generer_document_mer`) : mêmes PDF.

EXEMPLAIRES_MER = ("1", "2")
PAR_PAGE_MER = ("2", "3", "4")

_CATALOGUE_MER_FICHES = (
    TypeDocument(
        cle="mer_fiches_cours_6e",
        libelle="Fiches de cours",
        description=("Une par partie : la fiche de cours de la mise en route, à coller "
                     "dans le cahier (élève : à compléter ; corrigée : complète)."),
        options={"actif": False, "version": "eleve", "exemplaires": "1"},
        valeurs={"version": VERSIONS_6E, "exemplaires": EXEMPLAIRES_MER},
        generateur="services.mises_en_route_6e.generer_document_mer",
        champs=(("version", "Version", (("eleve", "élève (à compléter)"),
                                        ("corrigee", "complète"))),
                ("exemplaires", "Par A4", (("1", "1 (A4)"), ("2", "2 (A5)")))),
    ),
    TypeDocument(
        cle="mer_seances_6e",
        libelle="Exercices de séance",
        description=("Une planche par partie : un exercice par séance, 2, 3 ou 4 par "
                     "A4 avec traits de coupe."),
        options={"actif": False, "version": "eleve", "par_page": "4"},
        valeurs={"version": VERSIONS_6E, "par_page": PAR_PAGE_MER},
        generateur="services.mises_en_route_6e.generer_document_mer",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),
                ("par_page", "Par A4", (("2", "2"), ("3", "3"), ("4", "4")))),
    ),
    TypeDocument(
        cle="mer_tests_courts_6e",
        libelle="Tests courts",
        description="Un par test court sur 10 (un par partie) : sujet A ou B.",
        options={"actif": False, "version": "eleve", "sujet": "A", "exemplaires": "1"},
        valeurs={"version": VERSIONS_6E, "sujet": OPTION_SUJET_TEST_COURT_6E,
                 "exemplaires": EXEMPLAIRES_MER},
        generateur="services.mises_en_route_6e.generer_test_court",
        champs=(("sujet", "Sujet", (("A", "A"), ("B", "B"), ("AB", "A et B (un PDF par sujet)"))),
                ("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),
                ("exemplaires", "Par A4", (("1", "1 (A4)"), ("2", "2 (A5)")))),
    ),
    TypeDocument(
        cle="mer_activites_6e",
        libelle="Activités complémentaires",
        description="Une par partie qui en a (série AC) : pour les élèves en avance.",
        options={"actif": False, "version": "eleve"},
        valeurs={"version": VERSIONS_6E},
        generateur="services.mises_en_route_6e.generer_document_mer",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),),
    ),
    TypeDocument(
        cle="mer_dossiers_6e",
        libelle="Dossier enseignant",
        description=("Un par partie : plan, fiche complète, corrigés des exercices de "
                     "séance, tests courts corrigés A et B, activités corrigées."),
        options={"actif": False},
        generateur="services.mises_en_route_6e.generer_document_mer",
    ),
)

# Description du référentiel de mises en route (création, « Documents à publier »).
MODELE_MER = {
    "libelle": "Mises en route — " + "Fiches de cours par objectif",
    "resume": ("Les séquences de mise en route (Mnn) de l'atelier : une partie = un "
               "bloc de séances placé librement dans la progression de mise en route."),
    "documents": ("par partie : fiche de cours, exercices de séance (2, 3 ou 4 par A4), "
                  "test court sur 10, activités complémentaires, dossier enseignant"),
    "series": "MR (un exercice par séance) ; AC ; tests courts (module Évaluations)",
    "completude": ("par partie : la fiche de cours, au moins un exercice de séance par "
                   "objectif (contrôle MR6)"),
}


# ── v0.59.2 — Vue d'ensemble du référentiel (tous les catalogues) ──────────
#
# Demande de Laurent du 17 novembre : un document chapeau, pour l'enseignant,
# généré automatiquement pour tous les référentiels
# (services/vue_ensemble_referentiel.py, décisions V1 à V5). Clé nouvelle
# (G3), ajoutée en TÊTE de chaque catalogue (ordre 0 en base : les autres
# documents gardent leur ordre), décochée, sans option. Pas dans
# `referentiel_documents.TYPES_DOCUMENT` (les 9 types historiques du cycle 4
# et leur interface propre) : interface générique de l'onglet.
TYPE_VUE_ENSEMBLE = TypeDocument(
    cle="vue_ensemble",
    libelle="Vue d'ensemble du référentiel",
    description=("Pour l'enseignant : par domaine, les séquences, la durée de chaque "
                 "partie en semaines (3 séances par semaine, 4 en 6e) et ses objectifs "
                 "avec leurs séances ; totaux par séquence, par domaine et pour l'année."),
    options={"actif": False},
    generateur="services.vue_ensemble_referentiel.generer_vue_ensemble",
)
ORDRE_VUE_ENSEMBLE = 0


def _avec_vue(cat: tuple) -> tuple:
    return (TYPE_VUE_ENSEMBLE,) + tuple(cat)


def catalogue(gabarit: str) -> tuple:
    """Types de documents du gabarit, dans l'ordre d'affichage.
    v0.59.2 — la vue d'ensemble en tête."""
    g = normaliser(gabarit)
    return _avec_vue(_catalogue_cycle4() if g == "cycle4" else _CATALOGUE_SIXIEME)


# ── v0.59.1 — Option « cartes d'automatisme » du modèle Fiches ──────────────
#
# Signalement du 17 novembre : un référentiel principal au modèle Fiches créé
# avec l'option cartes (v0.59.0, `fiches_cycle4.option_cartes`) ne proposait
# ni le récap ni les planches. Avec l'option, le catalogue Fiches reçoit, en
# fin de liste, les deux types du cycle 4 **sous leurs clés** (G3 : mêmes
# chaînes `type|cible` côté classe, mêmes options, mêmes producteurs) ; leurs
# cibles et leurs cartes suivent alors les rattachements aux objectifs
# (`referentiel_documents_compilation`, `fiches_cycle4.cartes_du_perimetre`).
# Sans l'option, en 6e comme ailleurs, le catalogue Fiches est inchangé.
TYPES_CARTES = ("livret_cartes_recap", "livret_cartes_planches")


def _types_cartes() -> tuple:
    return tuple(t for t in _catalogue_cycle4() if t.cle in TYPES_CARTES)


# v0.60.1 (D17a) — Tests courts du principal, associés aux cartes d'automatisme
# de la partie (décision 17 du 18 novembre) : avec l'option cartes seulement,
# après le récap et les planches (services/documents_evaluation_v2.py).
TYPE_TESTS_COURTS = TypeDocument(
    cle="tests_courts_6e",
    libelle="Tests courts",
    # v0.60.2 (décision 17) — QCM, 1 pt par carte : plus « sur 10 ».
    description=("Un par partie (QCM sur les cartes d'automatisme de la partie, 1 pt "
                 "par carte) : sujet A ou B ; la version corrigée liste les cartes évaluées."),
    options={"actif": False, "sujet": "A", "version": "eleve"},
    valeurs={"sujet": OPTION_SUJET_TEST_COURT_6E, "version": VERSIONS_6E},
    generateur="services.documents_evaluation_v2.generer_test_court",
    champs=(("sujet", "Sujet", (("A", "A"), ("B", "B"), ("AB", "A et B (un PDF par sujet)"))),
            ("version", "Version", (("eleve", "élève"),
                                    ("corrigee", "corrigée (cartes évaluées)")))),
)


# v0.61.1 (P1) — Planches de cartes **par partie** (une planche se distribue au
# début de la partie, plan de travail E9) : même générateur et même mise en page
# que les planches de la séquence (16 copies au recto, réponses au verso en
# miroir), cartes validées rattachées aux objectifs de la partie. Avec l'option
# cartes seulement, en fin de liste (les autres documents gardent leur ordre).
TYPE_PLANCHES_PARTIES = TypeDocument(
    cle="planches_parties_6e",
    libelle="Planches de cartes par partie",
    description=("Une par partie qui a des cartes validées : 16 copies de chaque carte au "
                 "recto, réponses au verso (recto-verso en miroir, comme les planches de "
                 "la séquence)."),
    options={"actif": False},
    generateur="services.livret_cartes_planches.generer_livret_cartes_planches",
)
# Types ajoutés en fin de catalogue après la création des référentiels Fiches
# avec l'option cartes : posés en base au premier affichage d'un référentiel
# modifiable qui ne les a pas (`referentiel_documents._types_cartes_manquants`).
TYPES_AJOUTES_OPTION_CARTES = TYPES_CARTES + ("tests_courts_6e", "planches_parties_6e")


# ── v0.62.2 — Document de MER d'un référentiel qui traite des objectifs en MER ──
#
# Modèle à un seul référentiel (décisions du 6 décembre, 16 h 47) : le principal
# publie lui-même, pour chaque objectif qu'il traite en mise en route, sa fiche de
# cours, ses exercices de séance (catégorie MER, série MR) et son test court (sujets A
# et B). Trois clés nouvelles (G3), une cible par objectif, rattachée à la partie de
# l'objectif (côté classe : documents de la partie) ; ajoutées en fin de catalogue,
# seulement quand le référentiel coche au moins un objectif « traité en MER » (sans :
# catalogue inchangé). Générateurs : services/objectifs_mer.py (OM8).
_CATALOGUE_OBJECTIFS_MER = (
    TypeDocument(
        cle="objectifs_mer_fiches_6e",
        libelle="Mise en route — fiches de cours",
        description=("Une par objectif traité en mise en route : sa fiche de cours "
                     "(élève : à compléter ; corrigée : complète), à coller dans le cahier."),
        options={"actif": False, "version": "eleve"},
        valeurs={"version": VERSIONS_6E},
        generateur="services.objectifs_mer.generer_fiche_mer",
        champs=(("version", "Version", (("eleve", "élève (à compléter)"),
                                        ("corrigee", "complète"))),),
    ),
    TypeDocument(
        cle="objectifs_mer_seances_6e",
        libelle="Mise en route — exercices de séance",
        description=("Une planche par objectif traité en mise en route : ses exercices de "
                     "la catégorie MER, un par séance, 2, 3 ou 4 par A4 avec traits de coupe."),
        options={"actif": False, "version": "eleve", "par_page": "4"},
        valeurs={"version": VERSIONS_6E, "par_page": PAR_PAGE_MER},
        generateur="services.objectifs_mer.generer_exercices_seance",
        champs=(("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée"))),
                ("par_page", "Par A4", (("2", "2"), ("3", "3"), ("4", "4")))),
    ),
    TypeDocument(
        cle="objectifs_mer_tests_courts_6e",
        libelle="Mise en route — tests courts",
        description=("Un par objectif traité en mise en route : son test court, sujet A "
                     "ou B (ou les deux), programmé un jour d'évaluation."),
        options={"actif": False, "version": "eleve", "sujet": "A"},
        valeurs={"version": VERSIONS_6E, "sujet": OPTION_SUJET_TEST_COURT_6E},
        generateur="services.render_evaluation.generer_tex_evaluation_6e",
        champs=(("sujet", "Sujet", (("A", "A"), ("B", "B"), ("AB", "A et B (un PDF par sujet)"))),
                ("version", "Version", (("eleve", "élève"), ("corrigee", "corrigée")))),
    ),
)
TYPES_OBJECTIFS_MER = tuple(t.cle for t in _CATALOGUE_OBJECTIFS_MER)

# v0.62.4 (PM1) — « Plan de mise en route » : les objectifs traités en MER d'un
# référentiel forment une pseudo-séquence ; un document par référentiel, à côté de la
# vue d'ensemble (ordre 0), côté élève seulement (services/plan_mise_en_route.py,
# décision du 8 décembre). Même condition que le document de MER.
TYPE_PLAN_MER = TypeDocument(
    cle="plan_mise_en_route_6e",
    libelle="Plan de mise en route",
    description=("Pour l'élève, l'équivalent du plan de travail des objectifs traités en "
                 "mise en route : principe, par séquence d'accueil chaque objectif avec sa "
                 "fiche de cours, ses exercices de séance, une case par séance prévue et son "
                 "test court ; total des séances."),
    options={"actif": False},
    generateur="services.plan_mise_en_route.generer_plan_mise_en_route",
)
ORDRE_PLAN_MER = 0


def catalogue_type(gabarit: str, type_ref: str | None, cartes: bool = False,
                   objectifs_mer: bool = False) -> tuple:
    """v0.54.0 (RI6) — Catalogue d'un référentiel selon son modèle **et son
    type** : une mise en route au modèle « Fiches » publie les documents de
    mise en route ; tout le reste est inchangé (gabarit seul).
    v0.59.1 — `cartes` (option du référentiel) : un principal au modèle Fiches
    publie en plus le récap et les planches de cartes d'automatisme.
    v0.62.2 — `objectifs_mer` (le référentiel coche des objectifs traités en
    MER) : un principal au modèle Fiches publie en plus le document de MER."""
    tr = type_ref or "principal"
    if tr == "mer" and normaliser(gabarit) == "sixieme":
        return _avec_vue(_CATALOGUE_MER_FICHES)                      # v0.59.2
    mer = (_CATALOGUE_OBJECTIFS_MER if objectifs_mer and tr == "principal"
           and normaliser(gabarit) == "sixieme" else ())
    plan = (TYPE_PLAN_MER,) if mer else ()                          # v0.62.4 (PM1)
    if cartes and tr == "principal" and normaliser(gabarit) == "sixieme":
        cat = _avec_vue(_CATALOGUE_SIXIEME + _types_cartes()         # v0.59.2
                        + (TYPE_TESTS_COURTS,)                       # v0.60.1 (D17a)
                        + (TYPE_PLANCHES_PARTIES,)                   # v0.61.1 (P1)
                        + mer)                                       # v0.62.2
        return cat[:1] + plan + cat[1:]
    if mer:
        cat = catalogue(gabarit)
        return cat[:1] + plan + cat[1:] + mer
    return catalogue(gabarit)


def types(gabarit: str) -> tuple:
    return tuple(t.cle for t in catalogue(gabarit))


def tous_les_types() -> dict:
    """{clé: TypeDocument} de tous les gabarits (les clés sont uniques) ;
    v0.54.0 : et du catalogue des mises en route."""
    out = {}
    for g in GABARITS:
        for t in catalogue(g):
            out[t.cle] = t
    for t in _CATALOGUE_MER_FICHES:
        out[t.cle] = t
    for t in _CATALOGUE_OBJECTIFS_MER:                              # v0.62.2
        out[t.cle] = t
    out[TYPE_PLAN_MER.cle] = TYPE_PLAN_MER                          # v0.62.4 (PM1)
    out[TYPE_TESTS_COURTS.cle] = TYPE_TESTS_COURTS                  # v0.60.1
    out[TYPE_PLANCHES_PARTIES.cle] = TYPE_PLANCHES_PARTIES          # v0.61.1 (P1)
    return out


def type_du_referentiel_ref(conn, ref_id: str) -> str:
    try:
        r = conn.execute("SELECT type_ref FROM referentiel_niveaux WHERE id=?",
                         (ref_id,)).fetchone()
    except Exception:
        r = None
    return ((r[0] if r else None) or "principal")


def catalogue_du_referentiel(conn, ref_id: str) -> tuple:
    """v0.54.0 (RI6) — Catalogue du référentiel (modèle et type) ;
    v0.59.1 : et son option « cartes d'automatisme »."""
    from services.fiches_cycle4 import option_cartes
    return catalogue_type(gabarit_du_referentiel(conn, ref_id),
                          type_du_referentiel_ref(conn, ref_id),
                          option_cartes(conn, ref_id),
                          _a_objectifs_mer(conn, ref_id))                # v0.62.2


def _a_objectifs_mer(conn, ref_id: str) -> bool:
    """v0.62.2 — le référentiel coche-t-il au moins un objectif traité en MER ?"""
    try:
        return conn.execute("SELECT 1 FROM referentiel_objectifs_mer WHERE referentiel_id = ? "
                            "LIMIT 1", (ref_id,)).fetchone() is not None
    except Exception:
        return False


def type_document(cle: str) -> TypeDocument | None:
    return tous_les_types().get(cle)


def gabarit_du_type(cle: str) -> str | None:
    for g in GABARITS:
        if cle in types(g):
            return g
    return None


def normaliser(valeur) -> str:
    """Valeur absente (fichier d'échange 1.0, base ancienne) → `cycle4`."""
    v = (valeur or "").strip() if isinstance(valeur, str) else ""
    return v if v in GABARITS else GABARIT_DEFAUT


def valider_gabarit(valeur) -> str:
    if valeur not in GABARITS:
        raise GabaritErreur(f"Gabarit de documents inconnu : {valeur!r} "
                            f"(attendu : {', '.join(GABARITS)}).")
    return valeur


def gabarit_par_defaut(niveau: str) -> str:
    """G1 — Valeur proposée à la création d'un référentiel."""
    return "sixieme" if (niveau or "").strip() in NIVEAUX_SIXIEME else GABARIT_DEFAUT


def referentiel_atelier_du_niveau(conn, niveau: str) -> str | None:
    """Règle R1b (v0.52.4) — référentiel de l'atelier d'un niveau : le
    référentiel **interne principal** du niveau, **quel que soit son état
    sauf « annule »** (en_cours, valide, verrouille, utilise), le plus récent
    (version décroissante, puis id). Avant v0.52.4 (R1), seul l'état
    « en_cours » comptait : un référentiel auto-validé ou verrouillé faisait
    retomber l'atelier sur le défaut du niveau."""
    try:
        r = conn.execute(
            "SELECT id FROM referentiel_niveaux WHERE niveau = ? AND etat <> 'annule' "
            "AND COALESCE(source, 'interne') <> 'externe' "
            "AND COALESCE(type_ref, 'principal') = 'principal' "
            "ORDER BY version DESC, id DESC LIMIT 1", (niveau,)).fetchone()
    except Exception:
        r = None
    return r[0] if r is not None else None


def gabarit_atelier_du_niveau(conn, niveau: str) -> str:
    """Décision R1 (v0.52.1), partagée en v0.52.2 avec le module
    Évaluations, règle R1b depuis v0.52.4 : gabarit des documents que
    l'atelier produit pour un niveau sans paramètre explicite = celui du
    référentiel de l'atelier (`referentiel_atelier_du_niveau`), sinon la
    valeur proposée pour le niveau (N09 → sixieme, N10 à N12 → cycle4)."""
    ref = referentiel_atelier_du_niveau(conn, niveau)
    if ref is not None:
        return gabarit_du_referentiel(conn, ref)
    return gabarit_par_defaut(niveau)


def gabarits_atelier(conn) -> dict:
    """{niveau: gabarit} de l'atelier (R1b) pour les niveaux connus
    (param_niveaux, sinon N09 à N12) — mis à disposition de l'interface."""
    try:
        niveaux = [r[0] for r in conn.execute("SELECT code FROM param_niveaux ORDER BY ordre")]
    except Exception:
        niveaux = []
    niveaux = niveaux or ["N09", "N10", "N11", "N12"]
    return {n: gabarit_atelier_du_niveau(conn, n) for n in niveaux}


def types_du_referentiel(conn, ref_id: str) -> tuple:
    """D2 (v0.52.4) — Types de documents du gabarit du référentiel : seuls
    ceux-là comptent pour la validation, le figeage et la publication (un
    document actif d'un autre gabarit reste en base, sans effet).
    v0.54.0 (RI6) — selon le type aussi (mises en route)."""
    return tuple(t.cle for t in catalogue_du_referentiel(conn, ref_id))


# ── Validation des options (G4) ──────────────────────────────────────────────

def valider_options(cle_type: str, options: dict) -> dict:
    """Valide un dict d'options *partiel* d'après le catalogue du type.

    Clés autorisées : celles des options par défaut ; type conservé (bool,
    str) ; valeurs énumérées dans `valeurs`. Lève
    referentiel_documents.DocumentErreur (même contrat que v0.13.6.4)."""
    from services.referentiel_documents import DocumentErreur
    t = type_document(cle_type)
    if t is None:
        raise DocumentErreur(f"Type de document inconnu : {cle_type!r}",
                             code="type_inconnu")
    if not isinstance(options, dict):
        raise DocumentErreur("Options doit être un objet/dict", code="options_non_dict")
    autorisees = t.options
    erreurs, sortie = [], {}
    for cle, val in options.items():
        if cle not in autorisees:
            erreurs.append(f"clé inconnue pour {cle_type!r} : {cle!r}")
            continue
        attendu = type(autorisees[cle])
        if attendu is bool:
            if not isinstance(val, bool):
                erreurs.append(f"{cle!r} attend bool, reçu {type(val).__name__}")
                continue
        elif attendu is str:
            if not isinstance(val, str):
                erreurs.append(f"{cle!r} attend str, reçu {type(val).__name__}")
                continue
            if cle in t.valeurs and val not in t.valeurs[cle]:
                erreurs.append(f"{cle!r} : valeur {val!r} non autorisée "
                               f"(attendu : {', '.join(t.valeurs[cle])})")
                continue
        else:
            erreurs.append(f"{cle!r} : type interne inattendu")
            continue
        sortie[cle] = val
    if erreurs:
        raise DocumentErreur("Options invalides", code="options_invalides",
                             details={"erreurs": erreurs})
    return sortie


def description_interface(cle_type: str) -> dict:
    """Libellé, sous-titre et champs d'options (interface générique)."""
    t = type_document(cle_type)
    if t is None:
        return {"libelle": cle_type, "description": "", "champs": []}
    champs = []
    for cle, lib, choix in t.champs:
        if choix is None:
            champs.append({"cle": cle, "libelle": lib, "type": "bool"})
        else:
            champs.append({"cle": cle, "libelle": lib, "type": "choix",
                           "valeurs": [list(c) for c in choix]})
    return {"libelle": t.libelle, "description": t.description, "champs": champs}


# ── Lecture / écriture du champ ──────────────────────────────────────────────

def _a_colonne(conn) -> bool:
    return "gabarit_documents" in {r[1] for r in conn.execute(
        "PRAGMA table_info(referentiel_niveaux)")}


def gabarit_du_referentiel(conn, ref_id: str) -> str:
    """Gabarit d'un référentiel (`cycle4` si inconnu ou colonne absente)."""
    if not ref_id or not _a_colonne(conn):
        return GABARIT_DEFAUT
    r = conn.execute("SELECT gabarit_documents FROM referentiel_niveaux WHERE id=?",
                     (ref_id,)).fetchone()
    return normaliser(r[0] if r else None)


def poser_a_la_creation(conn, ref_id: str, niveau: str, gabarit=None) -> str:
    """Gabarit choisi à la création (liste préremplie selon le niveau, G1).
    `gabarit` absent → valeur proposée pour le niveau."""
    g = gabarit_par_defaut(niveau) if gabarit in (None, "") else valider_gabarit(gabarit)
    if _a_colonne(conn):
        conn.execute("UPDATE referentiel_niveaux SET gabarit_documents=? WHERE id=?",
                     (g, ref_id))
    return g


# G2b (v0.52.4) — États où le modèle se modifie : « en_cours » et
# « valide » (auto-validation, qui retombe en « en_cours » dès que les
# documents ne sont plus à jour) ; figé au verrouillage.
ETATS_MODIFIABLES = ("en_cours", "valide")


def modifier(conn, ref_id: str, gabarit: str) -> str:
    """G2 / G2b — Change le gabarit d'un référentiel « en_cours » ou
    « valide » ; figé au verrouillage. Un référentiel « valide » est réévalué
    aussitôt (ses documents du nouveau modèle ne sont pas compilés)."""
    valider_gabarit(gabarit)
    r = conn.execute("SELECT etat FROM referentiel_niveaux WHERE id=?", (ref_id,)).fetchone()
    if r is None:
        raise GabaritErreur(f"Référentiel introuvable : {ref_id}", code="introuvable")
    if r[0] not in ETATS_MODIFIABLES:
        raise GabaritErreur("Le modèle du référentiel est figé : il ne se modifie plus "
                            "après le verrouillage.", code="fige")
    conn.execute("UPDATE referentiel_niveaux SET gabarit_documents=? WHERE id=?",
                 (gabarit, ref_id))
    conn.commit()
    if r[0] == "valide":
        try:
            from services.referentiel_documents import initialiser_documents_defaut
            from services.referentiel_validation import maj_etat_lazy
            initialiser_documents_defaut(conn, ref_id)
            maj_etat_lazy(conn, ref_id)
        except Exception:
            pass
    return gabarit


def documents_actifs_hors_modele(conn, ref_id: str) -> int:
    """Nombre de documents actifs d'un autre modèle que celui du référentiel
    (restés en base après un changement de modèle, sans effet)."""
    import json
    garder = set(types_du_referentiel(conn, ref_id))
    n = 0
    for t, o in conn.execute("SELECT type_document, options FROM referentiel_documents "
                             "WHERE referentiel_id=?", (ref_id,)).fetchall():
        if t in garder:
            continue
        try:
            if json.loads(o or "{}").get("actif"):
                n += 1
        except (TypeError, ValueError):
            pass
    return n


def description_modeles() -> list:
    """M1 — Les deux modèles, pour l'interface (création, Documents à publier)."""
    return [{"valeur": g, **MODELES[g]} for g in GABARITS]


# ── Migration (idempotente, appelée par persistence/sqlite_store.py) ─────────

def _ddl_referentiel_documents(conn) -> str:
    r = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' "
                     "AND name='referentiel_documents'").fetchone()
    return (r[0] if r else "") or ""


_RE_CHECK_TYPES = re.compile(r"CHECK\s*\(\s*type_document\s+IN\s*\(", re.IGNORECASE)


def contrainte_types_presente(conn) -> bool:
    """La contrainte CHECK historique (9 types) est-elle encore là ?"""
    return bool(_RE_CHECK_TYPES.search(_ddl_referentiel_documents(conn)))


def migrer(conn, data_dir=None) -> dict:
    """1. colonne `gabarit_documents` (DEFAULT 'cycle4') ;
    2. G4 — reconstruction unique de `referentiel_documents` sans la
       contrainte CHECK sur `type_document`, après sauvegarde JSON du contenu
       dans `<data>/sauvegardes/` (même procédure que les reconstructions de
       sqlite_store : nouvelle table, INSERT … SELECT, DROP, RENAME, FK
       désactivées le temps de l'opération). Détectée par la présence de la
       contrainte : ne se refait jamais."""
    res = {"colonne": False, "reconstruction": False, "sauvegarde": ""}
    cols = {r[1] for r in conn.execute("PRAGMA table_info(referentiel_niveaux)")}
    if cols and "gabarit_documents" not in cols:
        conn.execute("ALTER TABLE referentiel_niveaux ADD COLUMN gabarit_documents "
                     "TEXT NOT NULL DEFAULT 'cycle4'")
        conn.commit()
        res["colonne"] = True
    if not contrainte_types_presente(conn):
        return res
    if data_dir is not None:
        from services.retraits import _sauvegarder
        res["sauvegarde"] = str(_sauvegarder(conn, data_dir, "contrainte_referentiel_documents",
                                             ("referentiel_documents",)))
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        conn.executescript("""
            BEGIN;
            CREATE TABLE referentiel_documents_v0521 (
                id              TEXT PRIMARY KEY,
                referentiel_id  TEXT NOT NULL
                                REFERENCES referentiel_niveaux(id) ON DELETE CASCADE,
                type_document   TEXT NOT NULL,
                options         TEXT NOT NULL DEFAULT '{}',
                ordre           INTEGER NOT NULL DEFAULT 0,
                mtime           DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                compile_ok       INTEGER,
                compile_date     DATETIME,
                compile_log      TEXT,
                compile_en_cours INTEGER NOT NULL DEFAULT 0,
                UNIQUE (referentiel_id, type_document)
            );
            INSERT INTO referentiel_documents_v0521
                (id, referentiel_id, type_document, options, ordre, mtime,
                 compile_ok, compile_date, compile_log, compile_en_cours)
            SELECT id, referentiel_id, type_document, options, ordre, mtime,
                   compile_ok, compile_date, compile_log, compile_en_cours
              FROM referentiel_documents;
            DROP TABLE referentiel_documents;
            ALTER TABLE referentiel_documents_v0521 RENAME TO referentiel_documents;
            CREATE INDEX IF NOT EXISTS idx_referentiel_documents_referentiel_id
                ON referentiel_documents(referentiel_id);
            COMMIT;
        """)
        res["reconstruction"] = True
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.execute("PRAGMA foreign_keys = ON")
    return res

