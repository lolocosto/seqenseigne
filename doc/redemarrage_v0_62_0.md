# Redémarrage v0.62.0 — format d'échange 1.8 (évaluations, cartes, dépendances) : premier pas du suivi de classe

Delta par rapport à 5f5ae14 (origin/main = v0.61.3 déployée et poussée). Brief :
`col4/BRIEF_V0620.md` ; cadrage `col4/progressions/CADRAGE_PROGRESSIONS.md` (§ 5, ligne
v0.62.0) et décisions du 6 décembre (`col4/progressions/DECISIONS_PROGRESSIONS.md`, qui
priment). **Paquet LaTeX inchangé** (`seqenseigne-style6e` v0.16). **Base** : une table
d'atelier (`partie_dependances`) et trois tables de classe, créées vides au démarrage ;
aucune donnée existante ne change. **Format d'échange : 1.8** (blocs facultatifs).

## Ce que Laurent peut faire de plus

Publier les référentiels 2027 (6e, 5e, 4e) et 2028 (3e) avec leurs évaluations, leurs cartes
d'automatisme et les dépendances entre parties, et les voir côté classe, partie par partie.
Saisir ou importer les dépendances entre parties d'un niveau. Publier les sujets A, B et C
d'une évaluation (un PDF par sujet). Pas encore de progression en semaines (v0.62.1).

## Décisions

### Format 1.8 (`services/donnees_progression.py`, `services/format_referentiel.py`)

- **E1 Périmètre** — trois blocs facultatifs, `evaluations`, `cartes`, `dependances`,
  publiés par les référentiels **internes au modèle « Fiches »** (principal et mises en
  route) ; aucun pour « Notions et méthodes » ni pour un externe.
- **E2 Absents quand vides** — sans évaluation, carte ni dépendance : document, version
  (1.7 au plus) et empreinte inchangés ; paquets 1.7 inchangés.
- **E3 Le contenu publié ne dépend pas du mode de mise en route** — le mode voyage déjà
  avec le référentiel (`referentiel.mise_en_route`, 1.7) et se choisit pour tout le
  référentiel (décision du 6 décembre) : `cartes` = Leitner (cartes dans les enveloppes
  seulement, pas de rappel collectif, tests courts non programmés), `progression` = MER
  (tests courts de la MER les jours d'évaluation), `aucune`. L'appli de classe en tirera
  la programmation (v0.62.2, v0.62.3). La vérification avertit quand un principal publie
  des données sans mode.
- **E4 Sujets A, B, C comme cibles distinctes** — option « Sujet » des documents
  « Évaluations » (`ABC` : A, B et C) et « Tests courts » (`AB`) : une cible par sujet
  (`<cible>/sujet-A`, `…__A.pdf`), sujet imposé au générateur par le compilateur ; un test
  court n'a jamais de sujet C ; option à un sujet : cibles d'avant inchangées. Dans le bloc
  `evaluations`, un sujet porte la `ref` de son document publié, ou `null`.
- **E5 Publication figée** — un interne ne se publie que **figé** (verrouillé, utilisé), et
  sa publication est figée au **premier export** : un référentiel exporté avant la v0.62.0
  resterait en 1.7. **« Compléter la publication (1.8) »** (aperçu, puis application
  explicite) n'ajoute que les trois blocs (données de progression, comme les séances en
  v0.61.3), recalcule l'empreinte, garde une copie (`referentiel_avant_1_8_<date>.json`),
  limite les `ref` des sujets aux documents figés ; idempotent. Un référentiel verrouillé
  après la v0.62.0 est publié directement en 1.8.
- **Compatibilité ascendante — refus propre** : une appli de classe d'avant la v0.62.0
  **refuse le paquet entier** qui contient un document 1.8 (« Le paquet est invalide : rien
  n'a été importé », « champ inconnu « evaluations » »…) ; rien n'est importé. Une appli
  1.8 refuse d'un seul message clair une version mineure plus récente (« format_version
  1.9 plus récent que cette appli… »). **Déployer l'appli de classe avant de publier en
  1.8.** Détail : `doc/format_referentiel.md`, « Données de progression (1.8) » et
  « Versions ».

### Dépendances entre parties (`services/dependances_parties.py`)

- **DP1** table d'atelier `partie_dependances` : partie qui dépend → partie requise, même
  niveau, même périmètre (principal ou mises en route), objectifs en cause facultatifs des
  deux côtés (« A4-12 → A1-04 »), commentaire ; suppression d'une partie en cascade.
  Distinct de « séquences précédentes » (prérequis d'un niveau précédent).
- **DP2** refus : autre niveau, autre périmètre, partie sur elle-même, objectif hors de sa
  partie, doublon, **cycle**.
- **DP3** données de niveau, saisissables même référentiel figé (elles ne changent ni la
  validation ni les documents) ; publiées dans le bloc `dependances`.
- **DP4** import idempotent depuis un fichier (`outils/importer_dependances.py`) :
  dépendance déjà présente non réécrite ; dépendance de la base absente du fichier
  signalée et gardée.
- **DP5** côté classe : avertissement seulement, jamais de blocage (v0.62.1).

### `outils/dependances_2027.json` (95 dépendances)

Tiré des documents de conception, en codes de la base (parties « A1-P1 », objectifs
« A1-02 ») : 4e `ref4e_v1.md` (contraintes de progression : entre séquences, internes,
inventaire de l'étape 3) — 26 ; 5e `ref5e_v1.md` — 27 ; 3e `ref3e_v1.md`, avec **B2 → A4
du 1er décembre** (exercice N12/B2/E01, relié à B2-02 : B2-P1 → A4-P1 et A4-P2) — 9 ; 6e
`seances_6e.md` (dépendances strictes, au niveau des parties ; objectifs en cause repris de
`ref6e_v2.md` ramenés aux codes de la base) — 33. Une dépendance d'objectifs d'une même
partie n'est pas une dépendance entre parties (écartée). Écartées aussi : les « ↔ » (pas de
dépendance stricte), « lien avec », les dépendances vers un autre niveau, **A3-05 → B2-12
(4e)** — souple (« sans B2-12, garder la première question seulement »), elle ferait un
cycle avec la stricte B2-12 → A3-05 —, et les contraintes entre la MER et le principal de
6e (M02-12 avant C2, M02-22 avant A3-P4, M06-02 ↔ C1-02 : deux référentiels). Vérifié sur
une base d'essai (copie de `col4/essai_3e_complet`) : 95 ajoutées, aucune erreur, aucun
cycle ; second passage : 0.

### Classe (`services/import_publication.py`)

Tables `referentiel_evaluations_publiees`, `referentiel_cartes_publiees` (une ligne par
carte et partie), `referentiel_dependances_publiees` (`services/repartition.py` :
`TABLES_CLASSE`) ; rapport d'import : « Données de progression : n évaluation(s), n test(s)
court(s), n carte(s) d'automatisme dont n réactivée(s), n dépendance(s) entre parties » et
« Mise en route du référentiel : … » (« retirées » si une publication suivante n'en a plus) ;
lecture simple par partie : Système › Administration › Import de référentiels ›
« Évaluations, cartes, dépendances » (route `GET /api/import-publication/referentiels/<id>/
donnees-progression`). Rien de plus (pas de progression en semaines).

## Écrans

- **Atelier › Référentiels › un référentiel › onglet « Dépendances »** (nouveau) : liste
  « A2-P1 suppose A1-P1 (A2-03 → A1-03) — commentaire » (✕ pour retirer), ajout (partie,
  objectif facultatif, partie requise, objectif facultatif, commentaire). Données du niveau.
- **Onglet Référentiel › référentiel choisi › « Format d'échange » › Vérifier** : ligne « Format 1.8 — données de
  progression : … », avertissements (mode non renseigné, sujets sans PDF) et, pour une
  publication figée qui ne les a pas, bouton **« Compléter la publication (1.8) »**
  (aperçu, confirmation).
- **Documents à publier › « Évaluations » / « Tests courts »** : option « Sujet » « A, B et
  C (un PDF par sujet) » / « A et B (un PDF par sujet) ».
- **Classe › Système › Administration › Import de référentiels** : rapport d'import enrichi,
  bouton « Évaluations, cartes, dépendances » par référentiel importé.

## Vérifications

- Scénarios sur une copie de la base d'essai (`livraison_v0620/scripts/scenario_v0620.py`) :
  2026_N09 exporté par la v0.61.3 (publication figée 1.7) → v0.62.0 : « à compléter :
  evaluations 0 → 21, cartes 0 → 15, dependances 0 → 33 », complément, export 1.8, second
  aperçu « rien » ; 2027_N11 (option « A, B et C », PDF factices, verrouillé) : premier export
  en 1.8, 16 évaluations (A, B, C publiés), 16 tests courts (A, B), 180 cartes dont 88
  réactivées, 26 dépendances ; paquet → appli de classe v0.62.0 : « nouveau », rapport,
  lecture par partie, second envoi « identique » ; appli de classe v0.61.3 : paquet refusé,
  rien importé.
- Banc « mêmes sorties » v0.61.3 → v0.62.0 (documents de toutes les cibles, atomes,
  livrets, exports, instantanés) : base d'essai du 1er décembre (8 175 sorties) et base du
  17 novembre (5 750) — **une seule différence sur chacune, voulue** : l'export de
  2026_N09 (blocs `evaluations` et `cartes`, version 1.8, empreinte). Listes de cibles des
  documents d'évaluations (option à un sujet) identiques.
- Tests : `tests/test_v0_62_0_format_1_8.py` (28), `tests_js/v0_62_0_format_1_8.test.js`
  (10). Trois tests d'avant ajustés, parce que la version d'un document change voulument :
  `test_v0_54_0…ri7…format_1_4` (référentiel de mises en route : ses tests courts le
  passent en 1.8), `test_v0_55_0…format_1_5…` (règle 1.5 vérifiée sans les blocs 1.8),
  `test_v0_60_1…d18d…` (le mode seul reste en 1.7 : `FORMAT_VERSION_MISE_EN_ROUTE`).

## Commandes (Windows)

0. Appli fermée : sauvegarder `data_atelier\seqenseigne.db` (et la base de classe), dézipper
   à la racine (à côté d'`appli\`). **Déployer aussi l'appli de classe** (une appli de classe
   v0.61 refuse les paquets 1.8).
1. Dépendances (depuis `appli\`, base de l'atelier) :
   `..\outils\python\python.exe .\outils\importer_dependances.py` (essai à blanc), puis
   `..\outils\python\python.exe .\outils\importer_dependances.py --apply`.
   Vue : Atelier › Référentiels › le référentiel › onglet « Dépendances ».
2. Sujets A, B et C (facultatif) : Documents à publier › « Évaluations » › Sujet « A, B et
   C », compiler (référentiel figé : options en lecture seule — déverrouiller, régler,
   compiler, reverrouiller ; sinon seuls les sujets déjà figés sont publiés).
3. Référentiels figés déjà publiés (2026_N09, 2027_N11…) :
   `..\outils\python\python.exe .\outils\completer_publication_1_8.py` (liste),
   `… --ref 2027_N11` (essai à blanc), `… --ref 2027_N11 --apply` ; idem pour 2026_N09.
   Ou : onglet Référentiel › le référentiel › « Format d'échange » › Vérifier ›
   « Compléter la publication (1.8) ». Un référentiel verrouillé
   après la v0.62.0 (5e, 3e) est publié directement en 1.8.
4. Publication : Tableau de bord › tuile « Publication » › cocher les référentiels ›
   « Créer le paquet » (ou envoi par l'API).
5. Classe : Système › Administration › Import de référentiels › choisir le paquet ›
   Analyser (rapport : « Données de progression : … ») › Importer ; puis « Évaluations,
   cartes, dépendances » sur la ligne du référentiel.
