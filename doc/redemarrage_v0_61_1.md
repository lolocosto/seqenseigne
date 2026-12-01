# Redémarrage v0.61.1 — sujet C de rattrapage ; restes rapides de la v0.60 ; cartes réactivées

Delta par rapport à 42d8eee « v0.61 » (origin/main). Brief : `col4/BRIEF_V0611.md` ; ajout du
coordinateur en cours de livraison (clé `cartes_reactivees` des lots de 4e). **Paquet LaTeX
inchangé** (`seqenseigne-style6e` v0.16). Base : deux colonnes ajoutées à `exercices`
(migration automatique, outil d'essai à blanc). **Format d'échange inchangé** (1.7) : aucun
sujet n'y figure.

## Attention : le commit « v0.61 » ne contient pas le code de la v0.61.0

Le commit 42d8eee ne contient que trois fichiers posés **à la racine** de `appli\`
(`ETAT_COURANT.md`, `ROADMAP.md`, `redemarrage_v0_61_0.md`, doublons de ceux de `doc\`) ; les
33 fichiers de code de la v0.61.0 (atelier Encarts…) n'y sont pas. Le zip de la v0.61.1 est un
delta par rapport à 42d8eee : **il contient aussi les fichiers de la v0.61.0** (identiques à
ceux de la livraison v0.61.0, ou plus récents quand la v0.61.1 les a modifiés). Les trois
doublons de la racine sont à supprimer (`MANIFEST_SUPPRESSIONS.md`). Si la v0.61.0 était déjà
déployée chez Laurent, rien ne change pour elle (migration des encarts déjà faite : « rien à
faire »).

## Décisions de Laurent (25 novembre)

- « Ok pour un sujet de rattrapage systématique » : chaque évaluation (pas les tests courts)
  a trois sujets, A, B et **C = rattrapage**.
- Ordre : v0.61.1 (restes rapides) → référentiel de 3e → suivi de classe (progressions).

## Ce qui change pour Laurent

### Sujet C (rattrapage)
- **Atelier Exercice**, série EV : sous le cadre « Sujet B », un cadre **« Sujet C —
  rattrapage »** (énoncé, corrigé facultatif). Une première ligne `% titre C : …` donne un
  titre propre au sujet C (comme `% titre B :`). Sélecteur « Sujet C (rattrapage) » dans le
  Rendu PDF de l'exercice.
- **Atelier Évaluation** : sélecteur A / B / **C (rattrapage)** du Rendu PDF (élève et
  corrigé) ; l'option C est masquée pour un test court. Ligne d'état sous le type et la
  durée : « Sujet C (rattrapage) : rédigé pour les 6 exercice(s). » ou l'avertissement « …
  non rédigé » / « … incomplet : 2 exercice(s) sur 6 sans sujet C (…) ». La validation
  **n'est jamais refusée** pour un sujet C absent : elle réussit et affiche l'avertissement.
- **Sous-titre du sujet C** : « Séquence A1 --- Sujet C --- rattrapage --- calculatrice
  interdite --- 30 min ». Exercice sans sujet C : « Sujet C non rédigé. » (comme B).
- **Documents du référentiel** : l'option « Sujet » du document « Évaluations » offre « C
  (rattrapage) » (en sujet C, le document ne compte pas les tests courts) ; « Tout compiler »
  d'une séquence : `…_eval1_C_eleve.pdf` et `…_eval1_C_corrige.pdf` pour chaque évaluation
  (pas pour un test court). Séance d'évaluation (route, sans interface depuis la v0.60.2) en
  sujet C : les évaluations en C, les tests courts en B (« test court, sujet B »).
- **Import des lots** : entrée `evaluations` de même forme que A et B, même `titre`,
  `"sujet": "C"` (`W/col4/FORMAT_SUJET_C.md`). Mis en correspondance avec le sujet A
  (nombre d'exercices, points et objectif à chaque position) ; non conforme : anomalie, seul
  le sujet C n'est pas importé. Sujet C absent d'une évaluation : **avertissement**. Entrée C
  d'un test court : ignorée, signalée. Lot sans sujet C : le sujet C rédigé dans l'atelier est
  gardé. Évaluation validée que le lot complète d'un sujet C : listée « À repasser en cours ».
- **Recherche** : le texte du sujet C est cherché comme celui du sujet B.

### Restes rapides
- **Durée sur chaque sujet** d'évaluation (A, B, C) : « --- 30 min » en fin du sous-titre (durée
  réglée, sinon 10 min par objectif évalué : celle de la séance d'évaluation et du module) ;
  rien pour un test court ; rien si le titre de l'évaluation porte déjà une durée.
- **Planches de cartes par partie** : document « Planches de cartes par partie » (référentiel
  au modèle Fiches avec l'option cartes ; en fin de liste, ajouté aux référentiels modifiables
  au premier affichage, avec « Tests courts » s'il manquait) ; une planche par partie qui a
  des cartes validées, 16 copies au recto, réponses au verso **en miroir comme les planches de
  la séquence** (même générateur) ; « Tout compiler » : `…_cartes_planches_p1.pdf`.
- **Tests courts** : quand le document « Tests courts » est coché pour un référentiel
  modifiable, ils ne figurent plus dans le document « Évaluations » (un référentiel figé garde
  ses documents) ; sinon inchangé.
- **Mode de mise en route** dans l'éditeur d'un référentiel externe (Conception › référentiel
  externe principal ouvert) : sélecteur, référentiel de MER, « Enregistrer » ; lecture seule
  quand il est utilisé ; la barre du référentiel choisi montre le même réglage.
- **Encarts** dans la **Recherche** (type « Encarts », texte, corrigé, source) et dans le
  **rendu par lot** (type « Encarts », version élève).

### Cartes réactivées (ajout du 25 novembre)
- **Import** : clé `cartes_reactivees` d'un objectif (lots de 4e,
  `col4/RAPPORT_LOTS_1125.md`) : `[{"carte": "N10/A3/CA5", "titre": …, "remplace":
  "N11/A3/CA13 « … »"}]`. La carte existante (créée en 5e ou en 6e) est **rattachée** à
  l'objectif de 4e, sans copie, même validée (elle ne change pas) ; idempotent ; carte
  introuvable : anomalie. La **copie remplacée** (`remplace`) du niveau importé, si le lot ne
  la cite plus, est détachée de l'objectif quand elle est en cours ; validée, elle est listée
  « À repasser en cours » (sinon le test court et les planches la comptent en double).
- **Test court** : il évalue toutes les cartes rattachées à la partie, réactivées comprises
  (une question par carte) ; un écart est signalé à l'import (avertissement).
- **Atelier Carte** : cadre « Objectifs rattachés (tous niveaux) » : liste (marque
  « réactivation » pour un objectif d'un autre niveau), ✕ pour retirer, « Rattacher à » niveau
  + objectif. Permis sur une carte validée ; refusé quand la séquence de l'objectif est validée.

## Décisions (codes cités dans le code)

- **C1 Stockage** — sujet C dans `exercices.sujet_c_enonce` / `sujet_c_corrige` des atomes EV
  (A dans `enonce`, B dans `remed_enonce`, inchangés) ; `services/sujet_c.py`.
- **C2 Migration** — ajout des deux colonnes (défaut ''), rien d'autre ; au démarrage, dans
  `ecrire_exercices` (UPDATE en COALESCE : un appel sans les clés garde la valeur), à l'import,
  et par `outils/migrer_sujet_c.py` (essai à blanc / --apply avec sauvegarde).
- **C3 Libellé** — « Sujet C --- rattrapage » (sous-titre), « sujet C (rattrapage) »
  (listes), `_C_` dans les noms de fichiers.
- **C4 Tests courts** — jamais de sujet C (refus 400 du rendu ; option absente du document
  « Tests courts » ; séance en C → test court en B).
- **C5 Avertissement** — sujet C absent ou incomplet : `sujet_c_avertissement` du module,
  `avertissements` de la validation (routes POST …/valider et PATCH …/etat), avertissement de
  l'import ; jamais un refus.
- **I1–I3 Import** — correspondance par position avec A ; non conforme → anomalie, C seul
  ignoré ; clé absente → valeur en base gardée ; C absent → avertissement.
- **D1–D2 Durée** — `render_evaluation.mention_duree` ; pas de doublon (« NN min » dans le titre).
- **P1** — type `planches_parties_6e`, cibles « N11/A1/p2 », `generer_livret_cartes_planches(…,
  partie=n)` (cartes validées rattachées aux objectifs de la partie).
- **T1** — `referentiel_documents_compilation._filtrer_tests_courts` (référentiels non figés).
- **M1** — `mise_en_route_referentiel.editeur`, champ `mise_en_route` de la lecture d'un externe.
- **R1–R3 (encarts)** — Recherche (`_charger_encarts`), rendu par lot (type `encart`).
- **R1–R5 (cartes réactivées)** — `outils/import_lot6e.py` (`cartes_reactivees_lot`,
  `aligner_cartes_reactivees`, contrôle du test court) ; `services/cartes_rattachements.py`,
  routes `/api/cartes/<id>/objectifs` (GET, POST), `/api/cartes/<id>/objectifs/<objectif>`
  (DELETE), `/api/cartes/objectifs-disponibles?niveau=`.

## Format d'échange et appli de classe

Aucun sujet n'y figure : la publication porte les PDF compilés des documents (le document
« Évaluations » publie le sujet choisi dans son option) ; l'appli de classe ne connaît pas les
sujets. Pas de version de format à monter. Le nouveau document « Planches de cartes par
partie » est publié comme les autres documents de partie (clé `type|cible`, rangé sous la
partie).

## Sorties identiques avant / après (banc v0.61.0 → v0.61.1, base de test)

Base de test (état de Laurent rejoué : 6e, 5e, 4e importés) : 7 034 sorties, dont les sujets A
et B (élève, corrigé) de 75 évaluations et tests courts ; base `atelier_ro_1711` : 5 734.
Différences, toutes voulues : **188 fichiers par la seule durée** en fin du sous-titre des
sujets d'évaluation (retirée, ils sont identiques) ; **26 listes** : « Tout compiler » de
25 séquences (ajouts seulement : sujets C élève / corrigé, planches par partie) et
« Documents à publier » de 2027_N11 (ajouts : « Tests courts », « Planches de cartes par
partie », décochés). Aucune autre sortie ne change (exports, instantanés, livrets, plans,
atomes, vue d'ensemble).

## Commandes (Windows, depuis `appli\`)

```
..\outils\python\python.exe .\outils\verifier_md5.py --racine . --manifest MANIFEST.md5
..\outils\python\python.exe .\outils\migrer_sujet_c.py
..\outils\python\python.exe .\outils\migrer_sujet_c.py --apply
..\outils\python\python.exe .\outils\import_lot6e.py --niveau N11
..\outils\python\python.exe .\outils\import_lot6e.py --niveau N11 --apply
```
(la migration se fait aussi d'elle-même au démarrage ; l'import : essai à blanc d'abord, puis
repasser en cours ce qu'il liste, `--apply`, revalider).

## Tests

`tests/test_v0_61_1_sujet_c_restes.py` (32), `tests_js/v0_61_1_sujet_c_restes.test.js` (15) ;
`tests_js/v0_56_3_carte_mentale_fonctions_communes.test.js` mis à jour (groupe « Encarts »
après les cartes mentales).
