# Redémarrage v0.62.3 — modèle unique : un référentiel par niveau, mode de mise en route, conversion des mises en route de 6e

Delta par rapport à 4a2ecb7 (origin/main = v0.62.2, déployée et poussée). Brief :
`col4/BRIEF_V0623.md` ; décisions de Laurent du 6 décembre, 22 h 40 – 22 h 43
(`col4/progressions/DECISIONS_PROGRESSIONS.md`) : **un unique référentiel par niveau**, avec
tous les objectifs du niveau ; mise en route = **aucune**, **cartes d'automatisme** (Leitner)
ou **objectifs traités en MER**, les trois s'excluent ; plus de couple principal /
référentiel de MER ; 6e : séquence **F1 « Grandeurs et mesures »** pour M03 et M04 ; Laurent
annule M2026_N09 et crée un référentiel de 6e au nouveau modèle.
**Paquet LaTeX inchangé** (`seqenseigne-style6e` v0.16). **Format d'échange inchangé**
(1.9 ; le nom du mode ne voyage pas changé). **Base** : au démarrage, mode `progression` →
`objectifs_mer` (seule donnée changée) ; une table d'atelier vide (`objectifs_issus_mer`).
La conversion de la 6e ne se fait qu'avec l'outil (essai à blanc, puis `--apply`).

## Ce que Laurent peut faire de plus

- Choisir le **mode de mise en route** d'un référentiel parmi trois : aucune, cartes
  d'automatisme (Leitner), objectifs traités en MER. La case « traité en MER » n'apparaît
  qu'en mode objectifs en MER ; les cartes ne servent qu'en mode cartes. Changer de mode
  annonce d'abord ce qui sera ignoré ; rien n'est effacé.
- **Annuler** un référentiel (en cours, validé ou verrouillé ; jamais un référentiel utilisé) :
  bouton « Annuler ce référentiel » (interne), « Annuler » (externe).
- **Convertir les mises en route de 6e** en objectifs traités en MER (outil
  `outils/convertir_mer_6e.py`), puis créer le référentiel de 6e au nouveau modèle et cocher
  d'un clic « les objectifs issus des anciennes mises en route ».
- Ne plus créer de référentiel de mises en route ni de séquence Mnn (les anciens restent
  lisibles et publiables).

## Décisions

### Mode de mise en route (`services/mise_en_route_referentiel.py`)

- **MU1 Trois valeurs exclusives** — `aucune`, `cartes`, `objectifs_mer`. Migration au
  démarrage, idempotente : `progression` → `objectifs_mer` (`cartes`, `aucune` inchangés ;
  '' reste « non renseigné » : comportement d'avant). Une saisie `progression` est lue
  `objectifs_mer`. Le lien `mer_referentiel` d'un référentiel d'avant (2026_N09 ↔
  2026_N09b) est gardé et affiché tel quel (« progression de mise en route (2026_N09b) ») ;
  aucun nouveau lien ne se pose.
- **MU2 Format d'échange** — le nom ne voyage pas changé : `referentiel.mise_en_route.mode`
  vaut toujours `progression` pour `objectifs_mer` (1.7 à 1.9, schéma inchangés ; empreinte
  des référentiels figés identique ; appli de classe 1.9 compatible) ; l'import le range
  `objectifs_mer` (`doc/format_referentiel.md`).
- **MU3 Le mode commande** — case « traité en MER » et cadre « Objectifs traités en mise en
  route » seulement en mode `objectifs_mer` ; dans un autre mode, les cases cochées sont
  **ignorées** (gardées, sans effet : documents d'avant, aucune règle OM4, atelier Objectif
  sans section obligatoire). Cartes d'automatisme (option cartes) : seulement en mode
  `cartes` ou non renseigné ; en mode `aucune` ou `objectifs_mer`, **ignorées** (ni cible,
  ni validation). Rien n'est effacé.
- **MU4 Changer de mode** — avertissement explicite avant d'enregistrer (route
  `GET …/mise-en-route/consequences?mode=…` : objectifs cochés, cartes rattachées ignorés) ;
  la réponse du PUT le redit (`avertissements`) ; passer en mode `cartes` un référentiel au
  modèle Fiches pose l'option cartes ; les documents compilés deviennent périmés (même date
  que OM9).
- **MU5 Validation** — le mode `objectifs_mer` ne réclame plus de référentiel de MER lié ; il
  n'est possible qu'au modèle « Fiches » (interne). Avertissements (non bloquants) : cases ou
  cartes ignorées, mode objectifs en MER sans objectif coché. La raison D18e de la v0.62.2
  n'existe plus.

### Fin du modèle à deux référentiels

- Plus de création de référentiel de type `mer` (route interne et externe : refus avec
  message ; choix retiré de la création) ni de séquence `Mnn` dans l'interface (séquences du
  cycle). Les anciens référentiels de mises en route restent lisibles et publiables tels
  quels ; le filtre « Type : Mises en route » reste pour les retrouver.
- **Annulation** (`services/referentiels.annuler`, `POST /api/referentiels/<id>/annuler`) :
  état terminal `annule`, depuis en cours, validé, verrouillé ; refusée pour un référentiel
  utilisé ou déjà annulé ; rien n'est effacé (instantané, publications, PDF figés).

### Conversion des mises en route de 6e (`services/conversion_mer_6e.py`, `outils/convertir_mer_6e.py`)

- **CV1 Correspondance** (`outils/correspondance_mer_6e.json`, modifiable avant `--apply`) —
  chaque objectif `Mnn-xx` va à la séquence / partie de sa notion ; code d'origine rendu
  quand il existe (A3-02, A3-32, A3-33, C1-03 : trous d'octobre comblés ; D1-12, D1-13 ;
  A1-06). F1 « Grandeurs et mesures » (thème F, numéro 61) créée ; une partie absente est
  créée avec son « Cours » et son libellé. 10 rattachements « à confirmer » (aucun code
  d'origine) : M01-02 → A3-15, M01-12 → A3-04, M01-22 → A3-05, M05-02 → B1-05, M05-12 →
  B4-03, M05-22 → B4-22, M05-23 → B4-23 (nouvelle partie B4-P3 « Solides… »), M07-02 →
  D1-06, M07-12 → D1-07, M07-22 → D1-08. F1 : P1 longueurs et périmètres (F1-02 ← M03-02,
  F1-03 ← M04-02, F1-04 ← M04-22), P2 aires (F1-12 ← M03-12, F1-13 ← M04-12), P3 durées
  (F1-22, F1-23 ← M03-22, M03-23), P4 volumes (F1-32 ← M04-32). Correspondance incomplète,
  code pris, partie non déclarée : refus, rien n'est écrit.
- **CV2 Mêmes objectifs** — identifiant gardé (partie et code changent) : exercices, fiche,
  test court, `evaluation_objectifs` suivent. Table `objectifs_issus_mer` → bouton « Cocher
  les objectifs issus des anciennes mises en route ».
- **CV3 Exercices** — MR (exercices de séance → exercices MR de l'objectif), EV (questions des
  tests courts), AC : séquence d'arrivée du premier objectif, renumérotés à la suite.
- **CV4 Fiches de cours** — la fiche de la partie devient la fiche de cours de l'objectif
  (`objectif_id` = premier objectif) ; la version complète (« … (version complète) ») reste
  rattachée et sert à la version complète du document de MER. Une fiche attachée à rien
  reste dans l'archive.
- **CV5 Tests courts** — rattachés (OM7) : ils restent ; un test libre est rattaché au premier
  objectif qui n'en a pas. Un test de partie rattaché à un objectif compte aussi pour l'autre
  objectif de la partie qu'il évalue (`test_court_partage` : D1-13, F1-23, B4-23) pour la
  règle OM4 ; les documents le donnent avec son objectif.
- **CV6 Archive** — M01–M07 → X21–X27 (numéro 120 + n, « … (mise en route, archive) »), avec
  leurs parties (vides) : rien n'est supprimé. Marque `archivages_structure` de N09 : 2026_N09
  (figé d'avant) ne se déverrouille plus et ses PDF figés font foi.
- **CV7 Préalables** — base d'atelier ; aucun référentiel interne de mises en route de N09 en
  cours ou validé (2026_N09b : à annuler d'abord) ; tables figées contrôlées identiques.
- **CV8 Idempotence** — une fois convertie : « rien à faire ».

### Lots de 6e

- Un lot `Mnn` n'est plus importé après la conversion : anomalie claire (« lot M02 ignoré :
  … M02-02 → A3-02, … ; ranger le dossier hors de reference\lot6e »), rien n'est écrit. Les
  lots S s'importent comme avant (rapport identique, hors des lignes Mnn).
- Clé `exercices_mer` d'un lot S : ses numéros MR sautent ceux des exercices de séance
  convertis (un MR01 du lot ne réécrit jamais un exercice converti).
- **À faire de `reference\lot6e\M01` … `M07`** : les déplacer dans
  `reference\lot6e_mer_archive\` (ils ne servent plus ; de nouveaux exercices de séance vont
  dans la clé `exercices_mer` du lot de la séquence).

## Écrans

- **Ateliers › Référentiel › création** : type « Référentiel principal » seulement ; « Mise en
  route » : à choisir / aucune MER / cartes d'automatisme (Leitner) / objectifs traités en
  MER ; plus de case « cartes » à part (c'est le mode).
- **Ateliers › Référentiel › un référentiel** : barre « Mise en route » à trois modes
  (avertissement avant changement) ; boutons « Annuler ce référentiel » ; cadre « Objectifs
  traités en mise en route » (mode objectifs en MER) avec « Cocher les objectifs issus des
  anciennes mises en route (n) » ; test court partagé affiché « (partagé) ».
- **Éditeur d'un référentiel externe** : mêmes trois modes ; bouton « Annuler ».

## Vérifications

- Banc « mêmes sorties » v0.62.2 → v0.62.3 (`livraison_v0623/scripts/banc.sh`) : base d'essai
  du 1er décembre **8 176 identiques sur 8 177**, base du 17 novembre **5 751 sur 5 752**,
  base 6e du 3 décembre **8 176 sur 8 177** : seule différence, la valeur brute de la colonne
  `referentiel_niveaux.mise_en_route` de 2026_N09 (`progression` → `objectifs_mer`, MU1) ;
  exports au format d'échange, documents, atomes : identiques au caractère près.
- Conversion sur une copie de la base 6e du 3 décembre (après annulation de M2026_N09 et de
  2026_N09b) : 25 objectifs, 209 exercices, 44 fiches, 22 tests courts, 6 parties, F1 ;
  second passage « rien à faire » ; import des lots du 3 décembre : lots M refusés, rapport
  des lots S identique à celui d'avant la conversion.
- Référentiel 2027_N09 créé par l'API (mode objectifs en MER), 25 objectifs cochés d'un clic,
  validation : seule raison, les séquences en cours de la copie (A1 à E1, F1) ; vue
  d'ensemble : 120 séances, 30 semaines, 4 par semaine, séances des objectifs en MER hors
  semaines du principal (B4-P3, D1-P2, F1 : 0 séance). pdflatex (paquet de `paquet/`) :
  fiches de cours, exercices de séance, tests courts de MER, livret D1, plans de travail,
  fiches de cours, cartes mentales, vue d'ensemble, AC, TP : sans erreur ; échecs seulement
  d'environnement (TikZ `tkz-euclide` du conteneur, aussi sur des documents non touchés ;
  image absente de la copie).
- Tests : `tests/test_v0_62_3_modele_unique.py` (30), `tests/test_v0_62_3_conversion_mer_6e.py`
  (21), `tests_js/v0_62_3_modele_unique.test.js` (7) ; pytest complet **5 414 réussis**,
  8 ignorés, 0 échec (v0.62.2 : 5 363) ; vitest **487 réussis** ; tests d'avant ajustés pour les changements voulus
  (création d'un référentiel de MER refusée, mode `progression` lu `objectifs_mer`, case
  « traité en MER » en mode objectifs en MER, D18e remplacée par MU3 / MU5).

## Commandes (Windows)

0. Appli fermée : sauvegarder `data_atelier\seqenseigne.db`, dézipper à la racine. Côté
   classe : rien d'obligatoire (format inchangé).
1. Démarrer l'appli. Ateliers › Référentiel › niveau 6e › filtre Type « Tous » : cliquer
   **M2026_N09** › « Annuler » › OK ; cliquer **2026_N09b** › « Annuler ce référentiel » › OK.
2. Fermer l'appli. Depuis `appli\` :
   `..\outils\python\python.exe .\outils\convertir_mer_6e.py` (essai à blanc ; lire les
   10 « à confirmer », corriger au besoin `outils\correspondance_mer_6e.json`), puis
   `..\outils\python\python.exe .\outils\convertir_mer_6e.py --apply` (répondre « o »).
3. Démarrer l'appli. Ateliers › Référentiel › niveau 6e : Interne, Référentiel principal,
   modèle « Fiches de cours par objectif », Année 2027-2028, Mise en route « objectifs
   traités en MER » › « + Créer » › « Confirmer la création ».
4. Dans 6e — 2027-2028 — Principal : cadre « Objectifs traités en mise en route » ›
   « Cocher les objectifs issus des anciennes mises en route (25) ».
5. Compléter (critères E des objectifs issus, F1), valider les séquences (Ateliers › portée
   Séquence › 6e › « Valider »), compiler « Documents à publier », « Revérifier » : validé.
6. Ranger les lots : `New-Item -ItemType Directory ..\reference\lot6e_mer_archive` puis
   `Move-Item ..\reference\lot6e\M0? ..\reference\lot6e_mer_archive\`.
