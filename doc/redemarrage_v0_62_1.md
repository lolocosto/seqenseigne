# Redémarrage v0.62.1 — objectifs traités en mise en route (modèle à un seul référentiel), première partie

Delta par rapport à 1731336 (origin/main = v0.62.0 déployée et poussée). Brief :
`col4/BRIEF_V0621.md` ; décisions de Laurent du 6 décembre
(`col4/progressions/DECISIONS_PROGRESSIONS.md`) : 15 h 25 (objectifs traités en MER, plus de
séquences de MER), **16 h 47 (un seul référentiel, qui marque ses objectifs en MER ; atelier
« Objectif » ; catégorie d'exercices « MER » ; « fiche de résumé » → « fiche de cours »)**,
**16 h 49 (« méthode = objectif »)**. Le cadrage à deux référentiels
(`col4/mer/CADRAGE_OBJECTIFS_MER.md`) est remplacé ; il reste utile pour l'analyse (filtrage
des documents, évaluations allégées, 6e). **Paquet LaTeX inchangé** (`seqenseigne-style6e`
v0.16). **Base** : une colonne vide (`evaluations.objectif_id`) et une table vide
(`referentiel_objectifs_mer`), créées au démarrage ; aucune donnée existante ne change tant
que la conversion des tests courts de 6e n'est pas appliquée. **Format d'échange inchangé**
(1.8 ; les objectifs en MER entreront dans la publication en 1.9, v0.62.2).

## Ce que Laurent (et ses collègues) peuvent faire de plus

- Atelier **Objectif** (Ateliers › portée Séquence › « Objectif ») : pour chaque objectif,
  sa fiche de cours (qui est sa méthode) et ses notions utiles, son test court, ses exercices
  de mise en route ; valider fiche de cours et test court d'un coup (ou une sélection
  d'objectifs) ; voir en PDF la fiche de cours, le test court (sujet A / B) et les
  « Exercices de séance ».
- Cocher, dans l'éditeur d'un référentiel (modèle Fiches, interne, principal, non figé), les
  objectifs **traités en MER** ; le référentiel n'est validable que si chacun a sa fiche de
  cours, son test court et au moins un exercice MER. Les référentiels Leitner de Laurent
  n'en cochent aucune : rien ne change pour eux.
- Mettre des exercices répétitifs existants dans la catégorie **« Mise en route (MER) »**
  (« Copier en MER » : l'original ne bouge pas) ou les importer par lot (clé
  `exercices_mer`) ; les imprimer avec la mise en forme « Exercices de séance ».
- Rattacher les **tests courts de 6e** à leur objectif (outil, essai à blanc d'abord).

Pas encore (v0.62.2, `doc/ROADMAP.md`) : les objectifs en MER ne sortent pas encore des
documents de la séquence (livret, plan de travail, fiches, évaluations allégées) ; pas de
document de MER du référentiel dans « Documents à publier » ; pas de publication 1.9 ;
fusion des méthodes existantes dans les fiches de cours.

## Décisions

### Objectifs traités en MER (`services/objectifs_mer.py`)

- **OM1 Un seul référentiel** — table d'atelier `referentiel_objectifs_mer` (référentiel,
  objectif, codes) ; case « traité en MER » de l'éditeur du référentiel. Seulement pour un
  référentiel **interne, principal, au modèle « Fiches »**, non figé ; jamais pour
  l'objectif « Cours » d'une partie ni pour une séquence de mise en route `Mnn` (ancien
  modèle de la 6e). Deux référentiels du même niveau peuvent différer (Laurent : aucun ;
  l'équipe : les siens).
- **OM2 Instantané au verrouillage** — les codes de séquence et d'objectif sont recopiés au
  verrouillage (`referentiel_figeage.verrouiller_complet`, après l'instantané) ; la liste ne
  dépend plus de l'atelier ; elle reste au déverrouillage.
- **OM3 Test court d'un objectif** — `evaluations.objectif_id` (index unique partiel : un
  test court par objectif, un objectif par test court). Le test court reste une évaluation
  de type « test court » : mêmes exercices, mêmes documents, même bloc `evaluations` (1.8) ;
  le rattacher ne touche ni son contenu ni `mtime` (aucun document périmé). Le lien
  « objectifs évalués » est ajouté s'il manque. Détacher = il redevient une ressource du
  module Évaluations.
- **OM4 Règle de validation** — chaque objectif traité en MER : fiche de cours, test court,
  au moins un exercice MER (raison de non-validation par objectif : « objectif traité en MER
  A1-03 sans fiche de cours, test court, exercice MER »). Sans objectif en MER : aucune
  raison de plus.
- **OM5 Catégorie MER = série `MR`** (« mise en route », existante depuis v0.53.0 : les
  exercices de séance de 6e en sont déjà) — hors de tout livret, reliée à l'objectif
  (`objectif_exos.serie = 'MR'`), affichée « Mise en route — MER (MR) » ; proposée au modèle
  Fiches. **« Copier en MER »** (atelier Exercice, atelier Objectif) : copie du contenu, des
  variables, des marqueurs et du format dans la série MR de la même séquence, numéro MRnn
  suivant, liens de série MR vers les objectifs de l'original ; **l'original ne change
  pas** (il sert encore aux référentiels qui ne traitent pas l'objectif en MER). **Clé de
  lot `exercices_mer`** (`outils/import_lot6e.py`, comme `travaux_personnels` : `titre`,
  `latex`, `corrige`, `variables`, `objectifs`, marqueurs, `origine` ; MR01… dans l'ordre du
  lot ; idempotent par niveau, séquence, série, numéro).
- **OM6 Exercices de séance** — la planche de la 6e (`seqPlancheFiches` / `seqBande`) :
  quarts d'A4 à 2, 3 ou 4 par feuille, puis demi-A4 à 2 par feuille, rang = séance ; ligne
  de référence « Mise en route A1-02 --- séance 2 » ; version corrigée : réponses en rouge,
  corrigés rédigés à la suite. D'un objectif (atelier Objectif › Rendu PDF) ou de tous les
  objectifs en MER d'un référentiel (éditeur du référentiel, bouton « Exercices de séance
  (PDF) »).
- **OM7 Conversion des tests courts de 6e** — `outils/convertir_tests_courts_6e.py` : chaque
  test court de 6e (niveaux du cycle 3) relié à des objectifs est rattaché à son objectif ;
  à plusieurs objectifs, au **premier dans l'ordre des codes** (les autres liens restent).
  Sans perte : aucune ligne supprimée, aucun lien retiré, `mtime` inchangé ; documents et
  publications identiques. Les tests courts du **cycle 4** (une question par carte, par
  partie) ne sont pas touchés : ressources du module Évaluations, non programmés. Essai à
  blanc sans aucune écriture (pas même la colonne) ; `--apply` : sauvegarde
  `sauvegardes\avant_tests_courts_objectif_<date>.db`, rapport ; idempotent.
  Base d'essai du 1er décembre : 25 tests courts de 6e rattachés (6 à plusieurs objectifs :
  n° 9 → B1-02, 10 → B1-12, 13 → B4-02, 36 → M02-12, 41 → M03-22, 48 → M05-22), 48 du
  cycle 4 non touchés.

### Atelier Objectif (`services/atelier_objectif.py`, `static/atelier_objectif.js`)

- **AO1 Fiche de cours** — l'ancienne fiche « de résumé » de l'objectif (une par objectif ;
  noms internes inchangés : table `fiches_resume`, type `fiche_resume`). Elle **est la
  méthode** de l'objectif (16 h 49) et renvoie aux **notions utiles** (cases, liens
  `objectif_notions`, notions de la séquence). « Créer la fiche de cours » (titre =
  intitulé de l'objectif) ; « Modifier la fiche de cours » ouvre l'éditeur de fiche de cours
  (atelier « Fiche de cours », ex-« Fiche de résumé »). L'ancienne méthode liée
  (`objectifs.methode_id`) est affichée **pour mémoire** ; sa reprise dans la fiche de cours
  est planifiée en **v0.62.2** (ROADMAP), pour les référentiels 2027-2028 et suivants ; les
  référentiels « Notions et méthodes » d'avant (dont ceux en classe cette année, PDF figés)
  ne changent pas.
- **AO2 Test court** — créer (titre « Test court --- <intitulé> », note et critères), ou
  rattacher un test court libre du niveau, ou détacher ; « Modifier les questions » ouvre le
  module Évaluations (où la liste affiche « → B1-02 » pour un test court rattaché).
- **AO3 Exercices MER** — liste, « Copier en MER » depuis un exercice de l'objectif.
- **AO4 Sections facultatives / obligatoires** — obligatoires (fiche de cours, test court,
  au moins un exercice MER) dès qu'un référentiel non annulé traite l'objectif en MER.
- **AO5 État** — « validé » quand chaque section présente est validée et que les sections
  obligatoires sont là ; « Valider » valide la fiche de cours et le test court présents
  (contrôles de leurs ateliers : fiche avec titre et contenu ; test court avec au moins une
  question et des barèmes cohérents) ; « Repasser en cours » les repasse en cours ;
  multisélection et validation groupée comme les autres ateliers. Pas de création ni de
  suppression ici (les objectifs se gèrent dans l'atelier Séquence).
- **AO6 Rendu PDF** — document Fiche de cours (élève / complète), Test court (sujet A ou B,
  élève / corrigé), Exercices de séance (2, 3 ou 4 par A4) : même compilation, même cache
  (empreinte du .tex), « Recompiler sans cache », LaTeX généré.

### « Fiche de cours » partout

Interface, messages, documents produits (libellés LaTeX : « fiche de cours à compléter »…),
modèle « Fiches de cours par objectif », option « Fiches de cours en fin de livret »,
validation (« fiches de cours non validé(e)s ») : plus aucun « fiche de résumé » visible
(test `test_r_plus_aucune_fiche_de_resume_visible`). Gardés : noms internes (tables,
routes `/api/fiches-resume`, types `fiche_resume`, codes FR01), documentation historique
`doc/redemarrage_v0_*.md`. Une préférence déjà enregistrée dans la base (critère
d'assemblage « A complété les fiches de résumé. ») garde le texte saisi (Système ›
Préférences pour le changer) ; la valeur par défaut est devenue « … fiches de cours. ».

## Écrans

- **Ateliers › Séquence › Objectif** (nouveau, entre « Méthode » et « Fiche de cours ») :
  liste des objectifs (filtres « Sections » : sans fiche de cours, sans test court, traités
  en MER, MER incomplets ; état), sections Fiche de cours (notions utiles), Test court,
  Exercices MER ; onglet Rendu PDF.
- **Ateliers › Séquence › Fiche de cours** (ex-« Fiche de résumé ») : inchangé hors libellés.
- **Ateliers › Exercice** : bouton « Copier en MER » ; catégorie « Mise en route — MER ».
- **Atelier Référentiel › un référentiel en cours ou validé** : cadre « Objectifs traités en
  mise en route (n) » (manques par objectif, bouton « Exercices de séance (PDF) ») ; sur
  chaque objectif, case « traité en MER », test court, exercices MER.
- **Évaluations** : « → B1-02 » sur un test court rattaché à un objectif.

## Vérifications

- Banc « mêmes sorties » v0.62.0 → v0.62.1 (`livraison_v0621/scripts/banc.sh`, documents de
  toutes les cibles, atomes, livrets, exports, instantanés) : base d'essai du 1er décembre,
  8 175 sorties — 7 793 identiques, 382 différentes **par le seul libellé « fiche de
  cours »**, aucune autre différence, une sortie en plus (instantané vide
  `referentiel_objectifs_mer`) ; base du 17 novembre, 5 750 sorties — 5 426 identiques,
  324 libellé seul, aucune autre. Même base après la conversion des tests courts de 6e
  (25 rattachés, 48 du cycle 4 non touchés) : sorties **identiques** à celles d'avant la
  conversion.
- Exercices de séance compilés avec pdflatex (base d'essai, M01-02 et M02-12, élève et
  corrigé) : sans erreur.
- Tests : `tests/test_v0_62_1_objectifs_mer.py` (39), `tests_js/v0_62_1_atelier_objectif.test.js`
  (13) ; pytest complet **5 314 réussis**, 8 ignorés, 0 échec ; vitest **475 réussis**.
  Tests d'avant ajustés pour les changements voulus : libellés « fiche de cours » (pytest
  48_1, 52_4, 55_0, 61_0 et les `.tex` de référence `tests/donnees_v0_52_1/
  cycle4_livret_fiches.tex`, `tests/donnees_v0_52_2/cycle4b_livret_sequence.tex` ; vitest
  `gabarit_documents`, `recherche_outil`, `referentiels_6e`, `referentiel_4e_v0_59_0`,
  `mises_en_route_6e`), atelier Objectif dans la liste du lien direct
  (`v0_56_3_carte_mentale_fonctions_communes`) ; la nouvelle table est classée dans
  `services/repartition.py` (test 51_12).

## Commandes (Windows, depuis `appli\`)

0. Appli fermée : sauvegarder `data_atelier\seqenseigne.db`, dézipper à la racine (à côté
   d'`appli\`), démarrer l'appli une fois (colonne et table ajoutées, vides), la fermer.
1. Tests courts de 6e, essai à blanc :
   `..\outils\python\python.exe .\outils\convertir_tests_courts_6e.py`
2. Puis : `..\outils\python\python.exe .\outils\convertir_tests_courts_6e.py --apply`
   (sauvegarde et rapport dans `data_atelier\sauvegardes\`). Vue : Ateliers › Séquence ›
   Objectif › l'objectif › « Test court ».
3. Objectifs en MER (collègues) : Atelier Référentiel › le référentiel (modèle Fiches, en
   cours) › cocher « traité en MER » ; compléter dans l'atelier Objectif.
