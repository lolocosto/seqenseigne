# CHANGELOG — seqenseigne

Toutes les modifications notables sont documentées ici.  
Format : [Keep a Changelog](https://keepachangelog.com/fr/1.0.0/)  
Versionnement : [Semantic Versioning](https://semver.org/lang/fr/)

---

## [Unreleased] — En cours de développement

### À faire (feuille de route)

- **C1** — Flashcards imprimables (`seqFlashcard`, recto notion / verso exemple)
- **C2** — Fiche de différenciation (colonnes F/A/E par objectif, générée depuis les bases)
- **C3** — Document d'auto-évaluation élève (can-do statements depuis les objectifs CSV)
- **D1** — Script CLI Python : génère un `.tex` prérempli à partir de questions interactives
- **D2** — Templates annotés avec commentaires `% ← MODIFIER ICI` pour utilisateurs non-LaTeX
- Synchronisation des dates de version entre `seqenseigne.sty` (2025-01-11) et les modules `.dtx` (2025-10-24)
- Rendre le paquet utilisable hors mathématiques (option de discipline)
- Documenter les nouvelles macros de remédiation et le cadre de réponse dans `seqenseigne-doc.dtx`

---

## Appli v0.62.4 — 2026-12-08 : préférence « Masquer ce qui est archivé », « Plan de mise en route » (paquet inchangé)

- Aucun changement du paquet LaTeX, du format d'échange (1.9) ni de la base.
- Demande du 8 décembre : **Système › Préférences › Ateliers d'édition › Éléments archivés ›
  « Masquer ce qui est archivé »**, décochée par défaut (clé `masquer_archives` de
  `configuration.json`) : tant qu'elle n'est pas cochée, rien ne change.
- Archivé : séquences d'archive `Xnn` (structures de 2025 du cycle 4, anciennes séquences de
  6e, anciennes mises en route X21–X27) et ce qu'elles portent (atomes, évaluations à séquence
  majoritaire `Xnn`), référentiels annulés ; les référentiels figés restent.
- Cochée : retirés des listes, filtres, sélecteurs et arbres de tous les ateliers (atomiques,
  Séquence, Séquence du cycle, Référentiel), de la Recherche et du rendu par lot, par un seul
  filtre serveur (`services/masquage_archives.py`, registre des routes de liste) ;
  indicateur « Éléments archivés masqués · Afficher » dans la barre des ateliers (affichage le
  temps de la session) ; route `GET/PUT /api/masquage-archives`.
- Demande explicite (`sequence=Xnn`, lien direct vers un élément) jamais filtrée ; documents,
  compilations, imports, exports, publication, appli de classe, tableau de bord et outils
  inchangés.
- Ajout validé le 8 décembre : document **« Plan de mise en route »** (`plan_mise_en_route_6e`,
  `services/plan_mise_en_route.py`), un par référentiel en mode « objectifs traités en MER »,
  dans « Documents à publier » à côté de la vue d'ensemble ; côté élève seulement ; mise en
  forme du plan de travail de 6e : principe, tableau par séquence d'accueil (objectif, fiche
  de cours, exercices de séance MR, une case par séance prévue, test court sur le nombre de
  questions), total des séances, règle des tests courts. Rien pour un référentiel sans
  objectif en MER.

## Appli v0.62.3.1 — 2026-12-07 : correctif, validation des séquences de 6e converties (paquet inchangé)

- Aucun changement du paquet LaTeX, du format d'échange (1.9) ni de la base.
- Signalement du 7 décembre : F1 ne se validait pas après la conversion des mises en route
  (A1, A3, B1, B4, C1, D1 non plus) — le contrôle exigeait des exercices EN et AP d'objectifs
  qui n'ont que des exercices MR.
- Modèle Fiches : un objectif « de mise en route » (exercices MR seulement, avec EV / AC) est
  valide avec sa fiche de cours (la sienne ou celle de sa partie), son test court (le sien ou
  celui de sa partie), un exercice MR et ses critères F et A (règle OM4) ; objectif mixte :
  règle ordinaire ; cycle 4 inchangé.
- `outils/convertir_mer_6e.py` : complète les critères vides des objectifs convertis
  (ancienne mise en route, sinon valeur sobre « à revoir ») et de l'objectif « Cours » de
  leurs parties ; rapport avec le contrôle de validation des séquences touchées (simulé) ;
  repassage sur une base déjà convertie : essai à blanc, puis `--apply`, sinon « rien à faire ».
- Détail : `doc/redemarrage_v0_62_3_1.md`.

## Appli v0.62.3 — 2026-12-06 : modèle unique (un référentiel par niveau, mode de mise en route), conversion des mises en route de 6e (paquet inchangé)

- Aucun changement du paquet LaTeX ni du format d'échange (1.9 ; le mode « objectifs traités
  en MER » voyage toujours sous le nom `progression`).
- **Mode de mise en route à trois valeurs exclusives** : aucune, cartes d'automatisme
  (Leitner), objectifs traités en MER (`progression` devenu `objectifs_mer` au démarrage).
  La case « traité en MER » n'existe qu'en mode objectifs en MER, les cartes qu'en mode
  cartes ; le reste est ignoré, jamais effacé ; avertissement avant de changer de mode.
- **Fin du modèle à deux référentiels** : plus de création de référentiel de mises en route
  ni de séquence Mnn ; les anciens restent lisibles et publiables ; la validation ne réclame
  plus de référentiel de MER lié.
- **Annuler un référentiel** (en cours, validé, verrouillé ; jamais utilisé) : rien n'est
  effacé.
- **Conversion des mises en route de 6e** : `outils/convertir_mer_6e.py` (essai à blanc /
  `--apply`, sauvegarde, idempotent ; correspondance `outils/correspondance_mer_6e.json`) —
  séquence F1 « Grandeurs et mesures », objectifs de M01–M07 rattachés à leur séquence avec
  leur code d'origine (A3-02, A3-32, A3-33, C1-03…), exercices MR, fiches de cours, tests
  courts gardés, M01–M07 en archive X21–X27 ; référentiels figés et PDF figés inchangés.
- Lots de 6e : un lot Mnn n'est plus importé après la conversion (message clair) ; la clé
  `exercices_mer` d'un lot S saute les numéros des exercices convertis.
- Référentiel au nouveau modèle : bouton « Cocher les objectifs issus des anciennes mises en
  route ».
- Détail : `doc/redemarrage_v0_62_3.md`.

## Appli v0.62.2 — 2026-12-06 : objectifs traités en mise en route (documents, publication 1.9), « méthode = objectif » (paquet inchangé)

- Aucun changement du paquet LaTeX ; format d'échange **1.9** (blocs facultatifs
  `objectifs_mer`, `tests_courts_objectifs` ; absents : document et empreinte inchangés).
- Un référentiel qui coche des objectifs « traités en MER » les **sort de ses documents** :
  livret de séquence, corrigés, fiches de cours, plan de travail, évaluations **allégées**
  (barème ramené à 20 par proportion, bonus inchangé, 10 min par objectif restant ; retirées
  si tous leurs objectifs sont en MER), TP / AC / AT retirés seulement si tous leurs objectifs
  sont en MER (avertissement sinon), cartes mentales des parties toutes en MER, cartes
  d'automatisme non publiées ; vue d'ensemble : objectifs marqués « MER ». Sans objectif en
  MER : documents identiques au caractère près.
- **Document de MER** du référentiel (« Documents à publier ») : fiche de cours, exercices de
  séance et test court (A/B) de chaque objectif traité en MER.
- Mode « progression de mise en route » **sans référentiel de MER séparé** ; la validation
  signale un référentiel en MER dans un autre mode.
- **« Méthode = objectif »** : outil `outils/methodes_vers_fiches.py` (essai à blanc /
  `--apply`, sans perte : aucune fiche existante modifiée ; rapport des méthodes à trancher) ;
  livrets « Notions et méthodes » des référentiels 2027-2028 et suivants lus sur les fiches de
  cours ; méthodes reprises affichées dans l'atelier Objectif. Anciens référentiels et PDF
  figés inchangés.

## Appli v0.62.1 — 2026-12-06 : objectifs traités en mise en route (un seul référentiel), atelier Objectif, « fiche de cours » (paquet inchangé)

- Aucun changement du paquet LaTeX ; format d'échange inchangé (1.8).
- Atelier atomique **« Objectif »** (portée Séquence) : fiche de cours (= méthode de
  l'objectif, notions utiles), test court, exercices de mise en route ; sections facultatives,
  obligatoires quand un référentiel traite l'objectif en MER ; valider fiche de cours et test
  court ensemble, multisélection, rendu PDF (fiche de cours, test court A/B, exercices de
  séance) avec cache.
- **« Fiche de résumé » devient « fiche de cours »** dans toute l'interface, les messages et
  les documents produits (noms internes inchangés).
- Test court d'un objectif (`evaluations.objectif_id`, un par objectif) ; conversion des tests
  courts de 6e (`outils/convertir_tests_courts_6e.py`, essai à blanc / `--apply`, sans perte,
  idempotente ; tests courts du cycle 4 non touchés).
- Catégorie d'exercices **« Mise en route (MER) »** (série MR) : « Copier en MER » (l'original
  ne change pas), clé de lot `exercices_mer` ; document **« Exercices de séance »** (planche
  de la 6e) d'un objectif ou des objectifs en MER d'un référentiel.
- Éditeur du référentiel : case **« traité en MER »** par objectif (référentiel interne,
  principal, modèle Fiches, non figé ; codes figés au verrouillage) ; règle de validation :
  fiche de cours, test court et au moins un exercice MER par objectif traité en MER.

## Appli v0.62.0 — 2026-12-06 : format d'échange 1.8 (évaluations, cartes, dépendances) — premier pas du suivi de classe (paquet inchangé)

- Aucun changement du paquet LaTeX.
- Format d'échange **1.8** : blocs facultatifs `evaluations` (type évaluation / test court,
  partie de rattachement, objectifs, durée, sujets A/B/C avec la `ref` de leur document),
  `cartes` (cartes validées, niveau de création, parties, réactivée) et `dependances`
  (partie → partie, objectifs en cause, commentaire), pour les référentiels internes au
  modèle Fiches ; absents quand vides (document, version et empreinte d'avant). Une appli de
  classe 1.7 refuse un paquet 1.8 sans rien importer ; une version mineure plus récente est
  refusée d'un message clair. Option « Sujet : A, B et C » (« A et B » pour les tests courts) :
  une cible, un PDF par sujet. « Compléter la publication (1.8) » d'un référentiel figé déjà
  publié (bouton de « Vérifier », `outils/completer_publication_1_8.py`).
- Atelier : dépendances entre parties d'un même niveau (onglet « Dépendances » de l'atelier
  Référentiel ; `outils/importer_dependances.py`, essai à blanc / `--apply`, idempotent ;
  `outils/dependances_2027.json` : 95 dépendances des référentiels 2027-2028 et 2028-2029).
- Classe : tables des données de progression reçues, rapport d'import, lecture par partie
  (« Évaluations, cartes, dépendances »).

## Appli v0.61.3 — 2026-12-03 : séances par semaine selon le niveau ; actualiser les séances d'un référentiel figé (paquet inchangé)

- Aucun changement du paquet LaTeX.
- Appli : `services/rythme_niveau.py`, seul endroit des séances d'apprentissage par semaine
  (6e : 4 au principal ; cycle 4 : 3) et des semaines de l'année (30 ; 3e : 28), lu par la
  vue d'ensemble du référentiel (semaines à 4 séances en 6e, phrase de la règle du niveau)
  et par les paramètres par défaut du calendrier des rituels ; « Actualiser les séances »
  d'un référentiel verrouillé ou utilisé (`services/seances_referentiel.py` : bouton de
  l'onglet « Documents à publier », routes `…/seances`, outil
  `outils/actualiser_seances_referentiel.py`) : seules les séances de l'instantané et de la
  publication figée changent, PDF figés et trace intacts ; la vue d'ensemble d'un
  référentiel figé signale les séances à actualiser. Base et format d'échange inchangés.

## Appli v0.61.2 — 2026-12-01 : import des lots de 3e ; référentiel de 3e de 2028-2029 (paquet inchangé)

- Aucun changement du paquet LaTeX.
- Appli : `outils/import_lot6e.py --niveau N12` (lots de 3e, `outils/objectifs_3e.json`,
  `..\reference\lot3e`) ; aide de `--niveau` de l'archivage ; année d'un référentiel
  interne choisie jusqu'à deux ans d'avance (« 3e — 2028-2029 — Principal ») ; lot d'essai
  de 3e et tests. Base et format d'échange inchangés.

## Appli v0.61.1 — 2026-11-25 : sujet C de rattrapage ; restes de la v0.60 ; cartes réactivées (paquet inchangé)

- Aucun changement du paquet LaTeX.
- Appli : sujet C (rattrapage) des évaluations (stockage dans les exercices EV, migration
  sans perte, ateliers Exercice et Évaluation, documents, séance, tout-compiler, import,
  avertissement s'il manque) ; durée sur chaque sujet ; planches de cartes par partie ;
  tests courts hors du document « Évaluations » quand « Tests courts » est publié ; mode
  de mise en route dans l'éditeur d'un référentiel externe ; encarts dans la Recherche et
  le rendu par lot ; clé `cartes_reactivees` des lots de 4e et rattachement d'une carte
  d'un autre niveau depuis l'atelier Carte. Le zip contient aussi le code de la v0.61.0
  (absent du commit « v0.61 »).

## Appli v0.61.0 — 2026-11-19 : atelier Encarts ; PDF servis à jour (paquet inchangé)

- Aucun changement du paquet LaTeX (le corrigé d'un encart de tout type utilise
  `\seqSolutionDefiSix`, version corrigée seulement).
- Appli : les encarts du livret sont des atomes (état d'édition, validation, atelier
  « Encart » avec filtres, sélection multiple, validation groupée, Rendu PDF) placés « après
  tel élément » du livret désigné par son identifiant ; migration sans changement de sortie
  (`outils/migrer_encarts_atomes.py`) ; import des lots : clé `apres` ; ligne « Encarts du
  livret » retirée de l'assemblage. « Documents à publier » : version du PDF montrée et datée
  (compilée / figée au verrouillage), « Tester » pour un référentiel verrouillé (version
  active), `Cache-Control: no-cache` sur tous les PDF. Détails : `doc/redemarrage_v0_61_0.md`.

## Appli v0.60.3 — 2026-11-19 : filets des tableaux ; noms des documents par niveau

- **seqenseigne-style6e v0.16** — page de garde « Suivi par objectif » : la couleur gris
  clair (`black!30`) des filets du tableau de suivi ne fuit plus dans les tableaux suivants.
  Avec colortbl, `\arrayrulecolor` est global (`\gdef\CT@arc@`) malgré le groupe de la
  boîte : tous les tableaux du livret et des corrigés avaient des filets gris clair,
  invisibles sur les cellules colorées (`\rowcolor`, `\cellcolor`, `\seqLocCellule`). La
  couleur d'avant le tableau est sauvée puis rétablie après lui ; le suivi garde son gris.
- **seqenseigne-data v1.2** — `\seqTableauObjectifs` : couleur des filets posée dans le
  groupe de `center` (elle restait en vigueur pour la suite du document).
- Inventaire : aucune autre commande de couleur ou d'épaisseur de filets globale dans le
  paquet ni dans les gabarits de l'appli.
- Appli : noms des PDF et libellés du modèle Fiches au niveau réel (`livret_sequence_4e__N11__C2.pdf`
  au lieu de `livret_sequence_6e__N11__C2.pdf`), 6e inchangée ; ancien nom lu en secours
  jusqu'à la recompilation, qui le supprime. Détails : `doc/redemarrage_v0_60_3.md`.

## Appli v0.60.2 — 2026-11-18 : tests courts en QCM, rituels hors de l'atelier (paquet inchangé)

- Aucun changement du paquet LaTeX. Appli : l'import des lots pose le barème QCM (bonne
  réponse / partielle / mauvaise) des exercices QCM d'évaluation et de test court, exigé par
  la validation ; un réimport des mêmes lots répare les tests courts en cours ; évaluation
  validée identique au lot sans anomalie ; plus d'avertissement « sur 10 » ni « bonus » pour
  les tests courts ; figure d'origine absente du lot mais déjà dans images : signalée,
  plus une anomalie ; cadre des rituels retiré de l'atelier Référentiel (service et routes
  gardés pour les progressions). Détails : `doc/redemarrage_v0_60_2.md`.

## Appli v0.60.1 — 2026-11-18 : suite de la version 2 du modèle Fiches (paquet inchangé)

- Aucun changement du paquet LaTeX. Appli : mode de mise en route du référentiel principal
  (format d'échange 1.7) ; documents « Tests courts » (cartes évaluées) et « séance
  d'évaluation » ; cartes de la partie dans le plan de travail Fiches ; titre court saisi
  dans l'atelier ; avertissement « objectif sans carte » ; bonus 1 pt sur le cycle 4 ;
  bloc « Carte mentale » retiré du Rendu PDF de l'assemblage ; rendu par lot avec cartes
  mentales et « Sans cache » ; réimport sûr des évaluations et tests courts, multisélection
  du module Évaluations, « 1 pt » accordé. Détails : `doc/redemarrage_v0_60_1.md`.

## Appli v0.60.0 — 2026-11-18 : version 2 du modèle Fiches avec cartes, correctifs d'import (paquet inchangé)

- Aucun changement du paquet LaTeX (le document de rituels utilise
  `seqenseigne-carte-automatisme` tel quel). Appli : ordre des parties de la progression
  saisi dans l'atelier Référentiel et document « Rituels d'automatismes » (cartes nouvelles,
  rappels espacés, réactivation, séances d'évaluation) ; type « test court » et durée des
  évaluations ; import : clé `tests_courts`, activités sous « Cours », clé `variables`,
  avertissements (bonus, un test court par partie) ; durée de la partie sans calculatrice
  calculée sur la durée de l'évaluation (10 min par objectif) ; outil
  `outils/migrer_ae_cours.py`. Détails : `doc/redemarrage_v0_60_0.md`.

## Appli v0.59.3 — 2026-11-17 : multisélection des séquences (paquet inchangé)

- Aucun changement du paquet LaTeX. Appli : atelier Séquence, « — Toutes les séquences — » :
  liste des séquences du niveau, multisélection et actions groupées Valider / Repasser en
  cours (avertissement avant de repasser en cours) ; atelier Référentiel : liste qui défile,
  poignée de largeur, explication du modèle en infobulle. Détails :
  `doc/redemarrage_v0_59_3.md`.

---

## Appli v0.59.2 — 2026-11-17 : `seqenseigne-style6e` v0.15 (encarts du livret)

- Environnement `seqEncartSix`[`pleine`|`demi`]{*type*}{*titre*} : « Le saviez-vous ? »
  (`savoir`, bleu, point d'interrogation), « Point histoire » (`histoire`, brun, sablier),
  « Les maths dans la vraie vie » (`vraievie`, vert, maison), « Défi » (`defi`, orange,
  étoile) ; cadre léger, police du document, insécable ; demi-largeur 48,5 % (deux encarts
  côte à côte) ; type inconnu : erreur de compilation qui nomme les types permis.
- `\seqSolutionDefiSix{…}` : solution d'un défi, version corrigée seulement ;
  `\seqPictoEncartSix{type}` : pictogramme seul. Couleurs `seqSixEncartSavoir`,
  `seqSixEncartHistoire`, `seqSixEncartVraievie`, `seqSixEncartDefi`.
- Seul `seqenseigne-style6e.sty` change à la régénération (`tex seqenseigne.ins`).
- La vue d'ensemble du référentiel (appli) n'utilise pas le paquet (document autonome).

## Appli v0.59.1 — 2026-11-17 : aucune modification du paquet

- Récap et planches de cartes d'automatisme pour un référentiel au modèle « Fiches » avec
  l'option cartes : mêmes macros (`seqCarteRecap`, `\seqCarteRecapAjouteLigneCartes`,
  `\seqCartePlanche`) ; verso des planches toujours mis en miroir côté Python (v0.56.1).
  Constat : la clé `nom` de `\seqCarteAutomatisme` est déclarée mais jamais composée.

---

## Appli v0.59.0 — 2026-11-16 : aucune modification du paquet

- Référentiel de 4e au modèle « Fiches » : le module `seqenseigne-style6e` (v0.14) sert tel
  quel à la 4e (niveau « 4e », couleur du thème de la séquence A à E) ; livret, corrigé,
  fiches de cours et plan de travail du lot d'essai de 4e compilés sans changement du
  paquet. Les cartes d'automatisme n'entrent pas dans le livret.

## Appli v0.58.2 — 2026-11-16 : aucune modification du paquet

- Import des `.tex` (scanner de l'appli) : les macros nommantes des titres
  (`\seqObjectifGetNom`, `\seqConnaissanceGetNom`, `\seqSequenceGetNom`…) sont résolues
  d'après les tables vivantes de l'appli, puis les CSV de départ ; une séquence en code
  A1 n'est plus importée « [à saisir] ». Les `.dbtex` (`\seqLoadData`) restent non
  régénérés.

---

## Appli v0.58.1 — 2026-11-16 : aucune modification du paquet

- Rendu d'un atome isolé : `\seqSetColorsTheme{…}` reçoit de nouveau la couleur du thème
  de la séquence (lue dans les tables vivantes de l'appli) au lieu de `gris` pour les
  séquences en codes A1.

---

## Appli v0.58.0 — 2026-11-16 : aucune modification du paquet

- Migration des codes de séquences (S03 → A1…) par l'outil de l'appli
  (`outils/migrer_themes_codes_2027.py`) : il réécrit `\seqSetCodeSequence{…}` et les
  `\input{…}` des `.tex` du cycle 4 ; les bases d'objectifs de `seqenseigne-data` v1.1
  sont déjà nommées par le code entier.
- Les `.dbtex` (`\seqLoadData`) ne sont pas régénérés : seuls des livrets compilés à la
  main hors de l'appli les lisent. À refaire avec datatooltk à partir des CSV si l'on
  compile encore ainsi un livret en codes A1.

---

## seqenseigne-data v1.1 — 2026-11-15 (appli v0.57.0)

### Corrigé

- Bases d'objectifs par séquence nommées par le **code entier** de la séquence
  (`seq@objectifs@S03`, `seq@objectifs@A1`) au lieu du numéro (`seq@objectifs@s3`) :
  avec les codes de thème de la rentrée 2027 (A1, B1, C1…), deux séquences de même rang
  tombaient dans la même base (ou, selon le contexte, provoquaient des erreurs datatool
  `seq@objectifs@s0A1`). Concerne `\seqSuiviAnnuelParEleve`,
  `\seqSuiviAnnuelParSequence` et `\seqSuiviPeriodiqueParSequence` ; les livrets ne
  passent pas par ces bases.

### Modifié

- Bases créées à la demande (`\seq@basesequence@assure`) ; borne `\seq@maxsequences`
  (16) retirée : aucune limite sur le nombre de séquences. `\seq@seqcode@tonumber`
  gardée, obsolète. Rendu identique pour les codes S01 à S16 (PDF comparés octet pour
  octet).

## seqenseigne-style6e v0.14 — 2026-11-13

### Ajouté

- Page de garde avec suivi par objectif (décision de Laurent du 13 novembre 2026, les
  collègues trouvaient la page de garde vide) : `\seqSuiviObjectifsSix{parties}`, où
  `parties` est une suite de `\seqPartieSuiviSix{titre de la partie}{C1/{texte},C2/{texte}}`.
  Tableau : une ligne par objectif (code et intitulé), trois cases à cocher, une par série
  (« Je me suis entraîné », « J'ai approfondi », « Je suis expert ») et la note du test court
  (« … / 10 ») ; au-dessus, la consigne « Coche une case seulement quand tu as fini toute la
  série. » ; au-dessous, la légende « O : obligatoire — R : remédiation — F : facultatif »
  (mention des exercices dans l'en-tête du livret) ; en-têtes
  écrits une fois, titre de partie et code de l'objectif à la couleur du thème
  (`seqSixTheme`). Cases vides dans toutes les versions. Le tableau tient toujours sur une
  page : interligne réduit, puis `\footnotesize`, puis réduction de la boîte en dernier
  recours. `\seqPartieCouvertureSix` reste disponible.
- `\seqSepColonnesSix` : trait vertical gris entre deux colonnes (minipages) d'un énoncé,
  à la place du `\hfill` (« sinon c'est très compliqué à suivre », S06 A05).

### Modifié

- Carte mentale à sa taille naturelle : plus d'étirement à la hauteur de la page (« le rendu
  est trop étiré ») ; toujours réduite, jamais agrandie.
- Cadre de la fiche de résumé (`seqFicheResumeSix`) insécable (« quitte à perdre le bas de
  la page », S01-12).

## seqenseigne-style6e v0.13 — 2026-11-12

### Ajouté

- Carte mentale de partie (demande de Laurent du 12 novembre 2026, une carte par partie des
  séquences S01 à S13) : environnement `seqCarteMentaleSix`[contenu sous le titre]{titre central}
  et `\seqCMBranche{titre}{contenu}`. Bulle centrale ; branches en deux colonnes, dans le sens
  anti-horaire (gauche de haut en bas, puis droite de bas en haut) ; 5 mm au moins entre deux
  branches d'une colonne ; un trait de la couleur de la branche la relie à la bulle ; palette de huit couleurs
  `seqSixCM1` à `seqSixCM8` (bord épais, fond à 10 %, lisible en noir et blanc). Dessinée sur
  20 cm de large puis réduite (jamais agrandie) pour tenir dans la ligne, puis étirée en
  hauteur jusqu'à la place restante sur la page (une page entière si moins de la moitié reste
  libre) : les branches se répartissent sur toute la hauteur. Chaque branche est
  composée dans une boîte avant le dessin : `\seqACompleter`, tableaux, formules, TikZ et
  tkz-euclide y sont permis sans `tikzpicture` imbriqué (`\foreach` compris). La bulle prend
  la largeur du mot le plus long du titre (2,9 cm au moins, sans césure) et la gouttière
  s'élargit d'autant. Aucune macro existante modifiée.

## seqenseigne-style6e v0.12 — 2026-11-12

### Ajouté

- `\seqLocTableauDecimal[4]{lignes}` : tableau décimal à quatre classes (milliards, millions,
  milliers, unités, virgule, dixièmes, centièmes, millièmes ; 16 cellules par ligne), demandé
  par Laurent le 12 novembre 2026 pour les fiches de cours de S01. Couleurs des classes :
  `seqLocMilliards` (nouvelle, blanc, comme la classe des milliards de
  `\seqLocTableauNumeration`), `seqLocMillions`, `seqLocMilliers`, `seqLocUnites`,
  `seqLocDecimale`. Colonnes de 0,6 cm, espacement réduit, rangs et noms de classes en
  `\footnotesize`, filet épais entre les classes (lisible en noir et blanc) : environ 12,5 cm.

### Inchangé

- `\seqLocTableauDecimal{lignes}` (sans argument optionnel, ou `[2]`) : même code, même rendu
  qu'en v0.11 (le corps est passé tel quel dans `\seqLoc@TableauDecimalDeux`). Une autre
  valeur que 2 ou 4 est une erreur (`\PackageError`).
- `.sty` régénéré par `tex seqenseigne.ins` (seqenseigne v0.54.3).

---

## seqenseigne-style6e v0.11 — 2026-10-25

### Ajouté

- `\seqTableauConversionSix[options]{lignes}` et `\seqLigneConversionSix[note]{nombre}{unité}`
  (forme étoilée : réponse) : tableau de conversion commun, pour une mise en forme homogène
  de tous les tableaux de conversion (décision de Laurent du 25 octobre 2026). Grandeurs
  `longueur` (par défaut), `masse`, `contenance`, `aire` (deux colonnes par unité, filet gris
  entre elles ; ligne ha, a, ca avec `hectares` ou `hectares=ha-a-ca`) ; lignes `prefixes` et
  `valeurs` ; colonne de commentaire `note` ; `compact` (exercice au quart d'A4) ; largeur `colonne` (0,8 cm par défaut, tient dans
  un exercice au quart d'A4) ou `largeur`. Le nombre est placé un chiffre par colonne, le
  chiffre des unités dans la colonne de l'unité donnée ; chiffres donnés (noirs, dans les
  deux versions) ou réponse (cases vides en version élève, rouge gras en version corrigée,
  comme `\seqLocCellule`). Pas de tableau de durées (aucun lot n'en a besoin).
- `.sty` régénéré par `tex seqenseigne.ins` (seqenseigne v0.53.3).

---

## seqenseigne-style6e v0.10 — 2026-10-22

### Ajouté

- `\seqDefinirTitreCM{titre}` : titre du bandeau des fiches `seqCalculMental` suivantes
  (`\seqTitreCM`, « CALCUL MENTAL » par défaut) ; l'appli émet `\seqDefinirTitreCM{MISE EN
  ROUTE}` en tête des planches des mises en route autres que M01 (seqenseigne v0.53.1).
- `\seqLocItemGeo{contenu}` : item numéroté sans ligne de recherche (figure, tracé, mot à
  compléter), même compteur et mêmes colonnes que `\seqItemCM` ; macro locale du lot M05
  « Géométrie » versée dans le module. Les lots M01 à M04, M06 et M07 n'ont pas de macro
  locale nouvelle.
- `.sty` régénéré par `tex seqenseigne.ins` (seqenseigne v0.53.1).

---

## seqenseigne-style6e v0.9 — 2026-10-21

### Ajouté

- `\seqLocItemCM{contenu}` : item de calcul mental sans « = … » final (calcul à trou
  `68 + … = 100`, `… × 7 = 56`, arrondi `3,581 ≈ …`), même numérotation, mêmes colonnes et
  même ligne de recherche que `\seqItemCM` ; macro locale du lot M01 « Calcul mental »
  versée dans le module (les `macros_locales` d'un lot ne sont pas importées par l'appli).
- `.sty` régénéré par `tex seqenseigne.ins` (seqenseigne v0.53.0).

---

## seqenseigne-style6e v0.8 — 2026-10-20

### Ajouté

- `\seqAstuceSix{texte}` : astuce à la fin d'un énoncé (consigne habituelle de Laurent :
  « Pour mieux comprendre ce que fait le programme, tu peux le construire dans Scratch et
  le tester. ») ; paragraphe à part, ampoule au trait, « Astuce. » en gras, texte en
  `\small`, retrait suspendu, sans cadre ; identique en version élève et corrigée.
- `\seqPictoAstuceSix` : l'ampoule seule, lisible en noir et blanc.
- Documentation et `\changes` dans le `.dtx` ; `.sty` régénéré par `tex seqenseigne.ins`
  (seqenseigne v0.52.8).

---

## seqenseigne-style6e v0.7 — 2026-10-20

### Ajouté

- Marqueurs de l'exercice, dans le titre de `seqExoSix` ou de `seqActiviteSix`, avant le code :
  - `\seqMaterielSix{outil}{calculatrice}` : « Ordinateur --- outil » puis « calculatrice
    autorisée » ou « calculatrice interdite » ; un argument vide n'affiche rien ; police droite
    et normale, petits caractères gris foncé, lisible en noir et blanc ;
  - `\seqOrdinateurSix{outil}` (écran sur son pied, « Ordinateur --- Scratch ») et
    `\seqCalculatriceSix{autorisee|interdite}` (calculatrice, barrée si interdite) ;
  - pictogrammes seuls : `\seqPictoOrdinateurSix`, `\seqPictoCalculatriceSix` (étoilée : barrée).
- Documentation et `\changes` dans le `.dtx` ; `.sty` régénéré par `tex seqenseigne.ins`
  (seqenseigne v0.52.7).

---

## seqenseigne-style6e v0.6 — 2026-10-19

### Ajouté

- Macros de géométrie plane du lot S05 (noms gardés : les énoncés du lot les utilisent tels quels) :
  - `\seqLocCadreTrace[hauteur]{figure}` : zone de tracé, vide en version élève, avec la figure
    en version corrigée, même hauteur dans les deux versions (5 cm par défaut) ;
  - `\seqLocAngle{ABC}` : angle géométrique avec chapeau, en texte ou en maths ;
  - `\seqLocRapporteur[rayon]{centre}{orientation}` : demi-rapporteur semi-transparent à double
    graduation, dans un `tikzpicture` (remplace `\tkzProtractor`) ;
  - style TikZ `seqLocCorr` : tracés du corrigé (rouge, 0,8 pt).
- Macros de pré-algèbre du lot S04 (noms gardés) :
  - styles TikZ `seqLocBarre` (bleu), `seqLocBarreR` (rouge), `seqLocBarreV` (vert),
    `seqLocBarreQ` (pointillé : quantité cherchée) des schémas en barres ;
  - `\seqLocBloc[style]{x}{y}{longueur}{étiquette}` : bloc de barre ;
  - `\seqLocAccolade[below|above]{x1}{x2}{y}{étiquette}` : accolade horizontale ;
  - `\seqLocBalance[demi-largeur]{gauche}{droite}` : balance de Roberval en équilibre ;
  - `\seqLocSac{nom}`, `\seqLocMasse{valeur}`, `\seqLocObjet[couleur]{texte}` : objets de la balance.
  Bibliothèque TikZ `decorations.pathreplacing` chargée par le module.
- Page de garde du livret par partie : forme étoilée `\seqCouvertureLivretSix*{titre}{parties}`,
  où chaque partie est un `\seqPartieCouvertureSix{titre de la partie}{liste}` (titre de partie, puis
  ses objectifs avec un trait vertical de la couleur `seqSixTheme`, bleu du module par défaut,
  redéfinie par l'appli avec la couleur du thème). La forme sans étoile est inchangée.
- Documentation et `\changes` dans le `.dtx` ; `.sty` régénéré par `tex seqenseigne.ins`
  (seqenseigne v0.52.5).

---

## seqenseigne-style6e v0.5 — 2026-10-19

### Modifié

- Niveau paramétrable : `\seqNiveauCourt` (`6e`) et `\seqNiveauExposant` (`6\textsuperscript{e}`)
  remplacent « 6e » écrit en dur dans `\seqCouvertureLivretSix`, `\seqIdentEleve`,
  `\seqTitreTravailSix` et `\seqTitreComplementSix`. L'appli les redéfinit avec le nom court
  du niveau du référentiel (seqenseigne v0.52.4). Rendu inchangé en 6e.

---

## [1.0.5-dev] — 2026-05-04 — Module CORE-EXOS et remédiation

### Ajouté

- **`seqenseigne-core-exos.dtx`** — nouveau module dédié aux exercices et à la remédiation, chargé par `seqenseigne.sty` après `core` et avant `legacy`
- **Mécanisme de remédiation** — pour chaque exercice (typiquement en série fondamentale), possibilité d'attacher un énoncé et un corrigé de remédiation qui sortiront dans deux sections distinctes en fin de livret
  - `\seqInitRemediation` : ouvre les flux d'écriture pour les fichiers `RemedEnonceList.tex` et `RemedCorrigeList.tex`
  - `\seqRemediation{énoncé}{corrigé}` : se place dans un `seqExercice`, à la suite de `\seqCorrige`. Le numéro de l'exercice principal est repris automatiquement. Les exercices sans `\seqRemediation` n'apparaissent pas dans la sortie de remédiation (trous autorisés dans la numérotation).
  - `\seqAfficheRemediations` : produit la section « Exercices de remédiation »
  - `\seqAfficheCorrigesRemediation` : produit la section « Corrigés des exercices de remédiation »
  - Si `\seqInitRemediation` n'est pas appelée, les macros d'affichage et `\seqRemediation` sont silencieuses (compilation possible avec ou sans remédiation depuis le même source)
- **Cadre de réponse pour l'élève** — `\seqCadreReponse{N}` produit un cadre `boiteVariableTitre` avec titre « Réponse » et hauteur de N lignes, à placer après l'énoncé d'un exercice quand on veut que l'élève réponde directement dans le livret imprimé

### Modifié

- **`seqenseigne-core.dtx`** allégé — les macros et environnements suivants ont été déplacés vers `seqenseigne-core-exos.dtx` (refacto sans changement de comportement, les macros restent accessibles à l'identique pour l'utilisateur final) :
  - environnements `seqSerieExos`, `seqExercice`
  - macros `\seqCorrige`, `\seqInitCorriges`, `\seqAfficheCorriges`, `\seqCorrigesExos`
  - helpers internes `\seq@ecrit@corrige@serieExos`, `\seq@ecrit@corrige@Exo`
- **Patch des sauts de page entre séries de corrigés** — `\seq@ecrit@corrige@serieExos` écrit désormais `\clearpage` au lieu de `\newpage` avant le titre de chaque section de corrigés. Cela force la sortie des flottants en attente et garantit qu'une nouvelle série de corrigés démarre sur une page propre, sans superposition possible avec la fin de la série précédente (correctif d'un comportement gênant observé en présence de figures TikZ ou tableaux flottants)

### Compatibilité

- **Aucun changement de syntaxe pour l'utilisateur** — les macros déplacées conservent leur nom et leur comportement. Tous les livrets existants compilent sans modification.
- **Modules supplémentaires à installer** — `seqenseigne-core-exos.sty` doit être présent dans l'arbre TeX au même titre que les autres modules (cf. `seqenseigne.ins`)

---

## [1.0-dev] — 2025-10-24 — Refactoring modulaire

Version de développement actuelle. Architecture interne entièrement restructurée.

### Ajouté

- **Architecture modulaire** : `seqenseigne.sty` agit comme coordinateur et charge quatre sous-modules dans l'ordre `data` → `theme` → `core` → `legacy`
- **`seqenseigne-data.dtx`** : nouveau module dédié au chargement, filtrage et accès aux données pédagogiques
  - `\seqLoadData` : chargement des bases `.dbtex` pour les cycles 3 et 4
  - `\seqLoadDataSuivi{codeNiveau}` : chargement combiné bases + CSV pour les documents de suivi
  - `\seqSetDataPath{chemin/}` : configuration du chemin vers les bases
  - Famille de macros d'accès : `\seqSequenceGetNom`, `\seqSequenceGetNumero`, `\seqSequenceGetTheme`, `\seqObjectifGetNom`, `\seqObjectifGetMaitriseTB/S/F`, `\seqConnaissanceGetNom`, `\seqNiveauGetNomCourt`, `\seqNiveauGetNomLong`, `\seqNiveauGetCodeCycle`, `\seqThemeGetNom`, `\seqThemeGetCodeCouleur`
  - `\seqTableauObjectifs[niveau=, sequence=]` : tableau des critères de maîtrise généré depuis les bases
  - `\seqTableauPrerequis[niveau=, sequence=]` : tableau de prérequis adapté au niveau
  - `\seqSuiviAnnuelParEleve`, `\seqSuiviAnnuelParSequence`, `\seqSuiviPeriodiqueParSequence` : tableaux de suivi utilisant `longtblr`
  - `\seqSetColors{niv}{seq}` : règle le thème de couleur automatiquement depuis les bases
  - `\seq@maxsequences` : constante configurable (défaut : 16) pour le nombre de séquences par an
- **`seqenseigne-core.dtx`** : séparation claire entre logique structurelle et présentation
  - `\seqTitreLivret[codeNiveau=, codeSequence=, corriges=]` : titre de livret utilisant les bases
  - `\seqBoiteTitrePlan[titre=, afficheSeq=, affichePlan=]` : titre de plan automatique
  - `\seqPlanObjectif{niv}{seq}{obj}{notions}{F}{A}{E}` : bloc plan par objectif
  - `\seqSuiviSequence{niv}{seq}` : raccourci suivi + saut de page
  - `\seqTitreSuivi{classe}{titre}{annee}` : configuration en-têtes pour documents de suivi
  - Environnements sémantiques : `seqNotion`, `seqDefinition`, `seqPropriete`, `seqMethode` (numérotés automatiquement)
  - `seqBilanQCM` : QCM pour évaluations bilan (utilise `longtblr` et `expand=\repCodes`)
  - `seqBilanExo`, `seqBilanObjectifs` : exercices et tableau de maîtrise pour bilans de compétences
- **`seqenseigne-theme.dtx`** : module de présentation
  - Palette de 6 thèmes de couleur (`nombres`, `donnees`, `grandeurs`, `geometrie`, `algorithmique`, `gris`)
  - `\seqBoiteTitreFlashcard{niv}{seq}{obj}{complément}` : titre de flashcard avec données des bases
  - `\seqBoiteFlashcardVide` : flashcard vide pour impression recto-verso
  - Environnements `seqBoiteContenuFlashcard`, `seqBoiteFillContenuFlashcard`
  - Option `ltxdoc` : géométrie alternative pour la compilation de la documentation
- **`seqenseigne-legacy.dtx`** : module de compatibilité ascendante
  - Alias `\codeSequence` → `\seqCodeSequence`
  - Alias `\colEnum` → `\seqColEnum`, `\colItem` → `\seqColItem`
  - Alias `prerequisN2` → `seqPrerequisN2`, `objectifsN2` → `seqObjectifsN2`
  - `titreFiche` et `\seq@ligne@eleve` : fiche de suivi de classe imprimable
  - `\seqBilanPeriodiqueParEleve` : bilan périodique par élève avec colorisation
  - `\seqDecodeSerie` : décode les codes de séries (AE/F/A/E) en texte lisible

### Modifié

- **Séparation data/core/theme** : les macros qui accèdent aux données ne sont plus mélangées avec les macros de présentation
- **Chargement des modules** : l'ordre `data` → `theme` → `core` → `legacy` remplace le chargement monolithique
- Les tableaux de suivi utilisent désormais `longtblr` (bibliothèque `longtable` de `tabularray`) en remplacement de `longtabu`

### Technique interne (invisible pour l'utilisateur)

- `\seq@maxsequences` : constante remplaçant les 16 bases `seq@objectifs@sequenceun…seize` explicites
- `\seq@seqcode@tonumber` + `\seq@seqcode@tobasename` : conversion S01→1→`seq@objectifs@s1` par `\number` + `\csname`, suppression de la cascade de 16 `\DTLifstringeq`
- `\seq@bases@filter@cycle`, `\seq@bases@filter@sequence`, `\seq@bases@filter` : système de cache à trois niveaux (cycle / niveau / séquence) pour les filtres datatool
- `\seq@basesobjectifs@filter@niveau` : reconstruction des bases par séquence en boucle `\forloop`

---

## [0.x] — 2018–2024 — Phase pré-modulaire

### Contexte

Le code de cette période est conservé dans `seqenseigne-legacy.dtx` sous forme d'alias et dans certaines macros non préfixées encore présentes dans `seqenseigne-core.dtx`. Aucun numéro de version formel n'a été attribué à cette période.

### Repères chronologiques reconstitués depuis les sources

**2018-05-02** — Première version identifiable dans les sources (`\changes{v1.0}{2018/05/02}` dans `seqenseigne-theme.dtx`)
- Macros TikZ de base : `\seqOrigine`, `\seqAxeX`, `\seqAxeY`
- Premier système de séries d'exercices

**2017–2018** — Apparition des plans de travail
- Environnement `titrePlan` avec colonnes libres
- Exemples datés 2017/2018 dans `seqenseigne-doc.dtx`

**2021–2023** — Extension aux documents de suivi
- Tableaux de suivi de classe avec `longtabu`
- Intégration de `datatool` pour le chargement des bases CSV

**2024** — Préparation de la modularisation
- Identification des couches data / theme / core
- Création du module `legacy` pour préserver la compatibilité

---

## Anciens noms — Table de correspondance

Pour faciliter la migration des documents existants :

| Ancien nom | Nouveau nom | Module |
|-----------|-------------|--------|
| `\codeSequence` | `\seqCodeSequence` | variable globale (core) |
| `\colEnum` | `\seqColEnum` | theme |
| `\colItem` | `\seqColItem` | theme |
| `prerequisN2` | `seqPrerequisN2` | data |
| `objectifsN2` | `seqObjectifsN2` | core |
| `longtabu` | `longtblr` (tabularray) | — (migration A3) |
| `\tabucline{-}` | `\hline` dans longtblr | — (migration A3) |
| `\tabulinesep=Npt` | `rowsep=Npt` (option longtblr) | — (migration A3) |
| `\multicolumn{N}{c}{...}` dans QCM | `\SetCell[c=N]{c}{...}` | — (migration A3) |

Les alias sont maintenus dans `seqenseigne-legacy.dtx` et seront supprimés à partir de la version 2.0.

---

## Corrections de bugs notables (chantiers A1–A3)

Ces corrections ont été apportées lors de la refactorisation et ne correspondaient pas à un comportement intentionnel.

**A1 — `\newif\ifdocstd` déclaré quatre fois**  
Dans la version pré-refactoring, `\newif\ifdocstd\docstdtrue` était présent dans `seqenseigne.sty`, `seqenseigne-core.dtx`, `seqenseigne-theme.dtx` et `seqenseigne-legacy.dtx`. Chaque redéclaration réinitialisait silencieusement le flag à `false`, écrasant la valeur fixée par le coordinateur. En pratique : l'option `ltxdoc` était ignorée pour la géométrie dans `theme` et les sauts de page dans `core`. Corrigé : `\newif` uniquement dans `seqenseigne.sty`, les sous-modules déclarent `\DeclareOption{ltxdoc}{}` vide pour éviter l'avertissement « option inconnue ».

**A1 — `\RequirePackage{datatool}` chargé deux fois**  
Double chargement ligne 29–30 de `seqenseigne-data.dtx`. Aucun effet de bord grâce à la déduplication de `\RequirePackage`, mais indicateur d'un copier-coller résiduel. Corrigé.

**A1 — `\PassOptionsToPackage` manquant pour `seqenseigne-data`**  
L'option `ltxdoc` était passée à `theme`, `core` et `legacy` mais pas à `data`. Corrigé.

**A2 — `\DTLcleardb` incomplet dans `\seq@basesobjectifs@filter@niveau`**  
La fonction vidait les bases S01 à S14 explicitement mais oubliait S15 et S16. Lors d'un changement de niveau (ex. N11 → N07), les bases S15 et S16 conservaient les données du niveau précédent, ce qui pouvait produire des tableaux de suivi incorrects. Corrigé par la boucle `\forloop` sur `\seq@maxsequences`.

**A3 — `longtabu` obsolète**  
`longtabu` (paquet `tabu`) est absent de nombreuses distributions récentes. Les environnements `titreFiche` (legacy) et `seqEvalQCM` (core) ont été migrés vers `longtblr` et `tblr` de `tabularray`.
