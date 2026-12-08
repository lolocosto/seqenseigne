# ÉTAT COURANT — seqenseigne

> Fichier de synthèse pour retrouver rapidement l'état du projet au début d'une
> session. À lire en premier. Mis à jour à chaque livraison.

## Version déployée

**v0.62.4** (dernière livrée, delta par rapport à 3931612 = origin/main « v0.62.3.1 », à déployer par Laurent ; atelier seulement, base et format d'échange inchangés, paquet inchangé) : préférence **« Masquer ce qui est archivé »** (demande du 8 décembre, avant le suivi de classe), dans **Système › Préférences › Ateliers d'édition › Éléments archivés**, décochée par défaut (rien ne change tant qu'elle n'est pas cochée ; clé `masquer_archives` de `configuration.json`). Archivé = séquences d'archive `Xnn` (structures de 2025, anciennes séquences de 6e, anciennes mises en route X21–X27) et ce qu'elles portent (atomes, évaluations à séquence majoritaire `Xnn`), référentiels annulés ; les référentiels figés restent. Cochée : ces éléments disparaissent des listes, filtres, sélecteurs et arbres de tous les ateliers (atomiques, Séquence, Séquence du cycle, Référentiel), de la Recherche et du rendu par lot — **un seul filtre serveur** (`services/masquage_archives.py`, `after_request` sur un registre de routes de liste) ; indicateur discret « Éléments archivés masqués · Afficher » dans la barre des ateliers (bascule le temps de la session, jusqu'au redémarrage). Demande explicite (`sequence=Xnn`, lien direct) jamais filtrée ; documents, compilations, imports, exports, publication, appli de classe, tableau de bord et outils inchangés. Tests : pytest 5 455 (+27), vitest 496 (+9) ; listes identiques à la v0.62.3.1 préférence décochée (quatre bases). Ajout validé le 8 décembre : document **« Plan de mise en route »** (`plan_mise_en_route_6e`) d'un référentiel en mode « objectifs traités en MER », à côté de la vue d'ensemble dans « Documents à publier », côté élève seulement (tableau par séquence d'accueil : objectif, fiche de cours, exercices MR, une case par séance prévue, test court sur le nombre de questions ; total ; règle des tests courts) ; rien sans objectif en MER. Suite : progressions en semaines (v0.62.5). Détail : `doc/redemarrage_v0_62_4.md`.

**v0.62.3.1** (livrée, correctif, delta par rapport à def01a7 = origin/main « v0.62.3 », déployée et poussée par Laurent ; atelier seulement, base et format inchangés) : les séquences de 6e converties (F1, A1, A3, B1, B4, C1, D1) **se valident** — au modèle Fiches, un objectif « de mise en route » (exercices MR seulement, avec EV / AC) suit la règle OM4 (fiche de cours, test court — le sien ou celui de sa partie —, un exercice MR, critères F et A) au lieu d'exiger des exercices EN et AP ; objectif mixte : règle ordinaire. `outils/convertir_mer_6e.py` complète les critères vides (ancienne mise en route, sinon valeur sobre « à revoir ») et donne le contrôle de validation des séquences touchées ; repassage sur une base convertie : essai à blanc, puis `--apply`. Banc « mêmes sorties » identique. Détail : `doc/redemarrage_v0_62_3_1.md`.

**v0.62.3** (livrée, delta par rapport à 4a2ecb7 = origin/main « v0.62.2 », poussée par Laurent ; atelier seulement, format inchangé) : **modèle unique** (décisions du 6 décembre, 22 h 40 – 22 h 43). Un référentiel par niveau ; **mode de mise en route** aucune / cartes d'automatisme / objectifs traités en MER (`progression` devenu `objectifs_mer` au démarrage, nom d'échange inchangé) : la case « traité en MER » n'existe qu'en mode objectifs en MER, les cartes qu'en mode cartes (le reste ignoré, jamais effacé ; avertissement avant de changer de mode) ; plus de création de référentiel de MER ni de séquence Mnn ; **annulation** d'un référentiel ; **conversion des mises en route de 6e** (`outils/convertir_mer_6e.py`, `outils/correspondance_mer_6e.json` : F1 « Grandeurs et mesures », 25 objectifs rattachés à leur séquence avec leur code d'origine, exercices MR, fiches de cours, tests courts, M01–M07 → X21–X27, marque d'archivage de N09) ; lots Mnn refusés après conversion ; bouton « Cocher les objectifs issus des anciennes mises en route ». Base : une table d'atelier vide. Banc « mêmes sorties » identique (hors valeur brute du mode de 2026_N09). Paquet inchangé. Suite : progressions en semaines (v0.62.4). Détail : `doc/redemarrage_v0_62_3.md`.

**v0.62.2** (livrée, delta par rapport à 944ee93 = origin/main « v0.62.1 », déployée et poussée par Laurent, **atelier et classe** : format 1.9) : objectifs traités en mise en route, seconde partie. **Filtrage des documents** d'un référentiel qui coche des objectifs en MER (`services/filtrage_mer.py`, FM1 à FM8 : livret, corrigés, fiches de cours, plan de travail, évaluations allégées — barème sur 20, bonus inchangé, 10 min par objectif restant —, TP/AC/AT, cartes mentales, cartes d'automatisme non publiées, vue d'ensemble ; sorties identiques sans objectif en MER, banc vérifié) ; **document de MER** (fiche de cours, exercices de séance, test court A/B par objectif) ; mode « progression de mise en route » sans référentiel séparé ; **publication 1.9** (`objectifs_mer`, `tests_courts_objectifs`) et import côté classe ; **« méthode = objectif »** (`outils/methodes_vers_fiches.py`, essai à blanc puis `--apply`, sans perte ; livrets « Notions et méthodes » 2027+ sur les fiches de cours ; méthodes reprises dans l'atelier Objectif). Base : deux tables d'atelier vides, deux tables de classe. Tests : pytest 5 363, vitest 480 ; banc « mêmes sorties » identique. Paquet inchangé. Suite : progressions en semaines (v0.62.3), avec le calendrier des objectifs en MER. Détail : `doc/redemarrage_v0_62_2.md`.

**v0.62.1** (livrée, delta par rapport à 1731336 = origin/main « v0.62.0 », déployée et poussée par Laurent) : objectifs traités en mise en route, modèle à un seul référentiel (décisions du 6 décembre, 16 h 47 et 16 h 49 « méthode = objectif »), première partie. Atelier atomique **« Objectif »** (portée Séquence : fiche de cours = méthode de l'objectif avec ses notions utiles, test court, exercices MER ; facultatifs, obligatoires quand un référentiel traite l'objectif en MER ; validation, multisélection, rendu PDF avec cache) ; **« fiche de résumé » → « fiche de cours » partout** (noms internes gardés) ; test court d'un objectif (`evaluations.objectif_id`) et conversion des tests courts de 6e (`outils/convertir_tests_courts_6e.py`, essai à blanc puis `--apply` ; cycle 4 non touché) ; catégorie d'exercices **« Mise en route (MER) »** = série MR (« Copier en MER », clé de lot `exercices_mer`) ; document **« Exercices de séance »** d'un objectif ou d'un référentiel ; case **« traité en MER »** dans l'éditeur du référentiel (`referentiel_objectifs_mer`, codes figés au verrouillage) et règle de validation (fiche de cours + test court + exercice MER). Base : une colonne et une table vides au démarrage. Format d'échange inchangé (1.8). Paquet inchangé. Suite : v0.62.2 (filtrage des documents, document de MER, publication 1.9, migration des méthodes), puis progressions en semaines. Détail : `doc/redemarrage_v0_62_1.md`.

**v0.62.0** (livrée, delta par rapport à 5f5ae14 = origin/main « v0.61.3 », déployée et poussée par Laurent, **atelier et classe**) : premier pas du suivi de classe (cadrage `col4/progressions/CADRAGE_PROGRESSIONS.md`, décisions du 6 décembre). Format d'échange **1.8** : blocs facultatifs `evaluations`, `cartes`, `dependances` (référentiels internes au modèle Fiches ; absents quand vides, empreinte d'avant) ; sujets A, B, C comme cibles distinctes (option « Sujet : A, B et C ») ; « Compléter la publication (1.8) » d'un référentiel figé déjà publié (`outils/completer_publication_1_8.py`). Atelier : dépendances entre parties d'un niveau (table `partie_dependances`, onglet « Dépendances », `outils/importer_dependances.py`, `outils/dependances_2027.json`). Classe : trois tables, rapport d'import, lecture par partie. Une appli de classe 1.7 refuse un paquet 1.8 (rien importé). Paquet inchangé : `seqenseigne-style6e` v0.16. Détails : `doc/redemarrage_v0_62_0.md`.

**v0.61.3** (livrée, delta par rapport à db83de7 = origin/main « v0.61.2 », déployée et poussée par Laurent) : séances par semaine selon le niveau (6e : 4 au principal ; cycle 4 : 3) et semaines de l'année (30 ; 3e : 28) en un seul endroit, `services/rythme_niveau.py` (vue d'ensemble, rituels, futures progressions) ; « Actualiser les séances » d'un référentiel figé (cause du « séances à saisir » de la 4e 2027-2028 : verrouillé avant l'import des séances, il lit son instantané) — bouton de « Documents à publier », outil `outils/actualiser_seances_referentiel.py`. Base et format d'échange inchangés. Paquet inchangé : `seqenseigne-style6e` v0.16. Historique complet : `doc/redemarrage_v0_*.md`.

**v0.61.2** (livrée, delta par rapport à 9b34956 « v0.61.1 », déployée et poussée par Laurent) : import des lots de 3e (`import_lot6e.py --niveau N12`), archivage de N12 vérifié, référentiel « 3e — 2028-2029 — Principal » créable (année jusqu'à deux ans d'avance). Base et format d'échange inchangés. Paquet inchangé : `seqenseigne-style6e` v0.16, `seqenseigne-data` v1.2. Historique complet : `doc/redemarrage_v0_*.md`.

**Ordre décidé (25 novembre)** : v0.61.1 (restes rapides) → référentiel de 3e (v0.61.2 : appli prête ; lots de 3e à importer après ceux de 6e, 5e et 4e) → v0.61.3 (rythme par niveau, séances d'un référentiel figé) → suivi de classe (progressions ; rythme et semaines lus dans `services/rythme_niveau.py`).

**Suivi de classe (décisions du 6 décembre)** : progression commune par niveau, calculée par classe ; mode de mise en route choisi pour tout le référentiel (Leitner : cartes dans les enveloppes seulement, pas de rappel collectif, pas de test court programmé, passage oral un élève par séance les jours d'enveloppe 1 seule, barème sur 10 ; MER : tests courts les jours d'évaluation) ; mention du cahier de textes à la première séance de chaque créneau. Découpage (renuméroté le 6 décembre au soir) : v0.62.0 (fait) → v0.62.1 à v0.62.3 objectifs traités en MER et modèle unique (faits) → v0.62.4 masquer ce qui est archivé (fait, demande du 8 décembre) → v0.62.5 progression en semaines → v0.62.6 séances d'évaluation → v0.62.7 Leitner par classe → v0.62.8 documents → v0.62.9 année réelle → v0.62.10 ménage (`doc/ROADMAP.md`).

## Chantier en cours : référentiel de 6e (v0.52)

Cadrage : `doc/redemarrage_v0_52_0.md`. Les séquences de 6e (nouveau
programme, contenus de l'équipe de 6e repris en LaTeX, lots S01, S02, S03…)
sont importées dans l'atelier interne (N09) ; le découpage du cycle 3 est
remplacé par 10 séquences groupées en 6 thèmes (A à F).
- v0.52.0 livrée : outil `outils/import_lot6e.py` (essai à blanc / --apply,
  sauvegarde, idempotent), référentiel `outils/objectifs_6e.json`, archivage
  réversible de l'ancien cycle 3 (codes X01…X16, thèmes XA…XC, 411 anciens
  exercices de 6e recodés Snn → Xnn), couleur de thème `proportionnalite` ;
  travaux personnels, activités complémentaires, séances d'atelier et
  évaluations écrits en `.tex` (hors base). Exige `seqenseigne-style6e` v0.4
  et l'option `sixieme` du paquet (livrés à part dans `paquet/`).
- Correctif v0.52.0 (18 octobre, soir) : `services/retraits.py`
  (`rediriger_objectifs_v2`) redirige vers `objectifs` les clés étrangères de
  7 tables de liens restées sur `objectifs_v2` dans les bases d'avant v0.14.7
  (cause du « FOREIGN KEY constraint failed » de l'import 6e, et de tout lien
  vers un objectif créé depuis v0.51.13) ; `objectifs_v2` est ensuite retirée
  au démarrage. Détails : `doc/redemarrage_v0_52_0.md`.
- Correctif 2 v0.52.0 : `services/style6e.py` — le module
  `seqenseigne-style6e` est chargé en entier par `\usepackage` quand ses
  macros sont utilisées (pas importé par « Import mise en forme ») ;
  `reference\paquet` ajouté au TEXINPUTS ; dossier `Remediation\` créé avant
  pdflatex ; titres de section de fiche avec virgule entre accolades.
- v0.52.1 livrée : gabarit de documents par référentiel
  (`referentiel_niveaux.gabarit_documents` : `cycle4` défaut, `sixieme`
  proposé en 6e ; catalogue `services/gabarits_documents.py` ; CHECK des 9
  types levée) ; livret de séquence 6e, fiches de cours 6e, corrigés 6e
  (`services/livret_sequence_6e.py`) ; format d'échange 1.1 ; côté classe,
  documents du référentiel de la progression, actifs, du gabarit. Cycle 4
  inchangé au caractère près. Détails : `doc/redemarrage_v0_52_1.md`.
- v0.52.2 livrée : documents de 6e hors livret dans les ateliers existants —
  séries EV (sujet A dans l'énoncé, sujet B dans la remédiation, cadre
  « Sujet B »), TP, AC, AT de l'atelier d'exercices (hors de tous les
  livrets : listes fermées, audit), évaluations 6e (module Évaluations,
  barème par compétence, bonus hors total, sujet A/B, version), catalogue
  `sixieme` complété (évaluations, travaux personnels, activités
  complémentaires, séances d'atelier ; proposés côté classe avec leur
  séquence, délai sur l'association) ; import 6e en base (plus de `.tex`,
  activités reliées à leur objectif). Cycle 4 inchangé au caractère près.
  Détails : `doc/redemarrage_v0_52_2.md`.
- v0.52.3 livrée (retours de Laurent sur v0.52.2) : activité d'approche
  enregistrée dans l'atelier qui changeait de code (AE03 → EA01, mapping
  `atomes._SERIE_VERS_CODE`) et disparaissait de la liste — corrigé, outil
  `outils/reparer_series_approche.py` à lancer AVANT tout réimport des lots ;
  onglet « Rendu PDF » du module Évaluations qui restait figé ; rendu
  d'atome des exercices de 6e au format de l'équipe
  (`services/rendu_atome_6e.py`) ; plan de travail de séquence 6e au format
  de l'équipe (`services/plan_travail_6e.py`, type `plans_travail_6e`) ;
  lots S01–S03 complétés de leurs corrigés (`reference\lot6e`). Cycle 4
  inchangé au caractère près. Détails : `doc/redemarrage_v0_52_3.md`.
- v0.52.4 livrée : le gabarit devient un **modèle de référentiel**,
  indépendant du niveau — « Notions et méthodes » (`cycle4`) ou « Fiches de
  résumé par objectif » (`sixieme`), choisi à la création avec sa
  description ; atelier piloté par le modèle du référentiel interne
  principal du niveau quel que soit son état (R1b), plus par « N09 » ;
  série E facultative et fiche exigée au modèle « Fiches » ; synthèse
  Pronote et format d'échange 1.2 (fiches de résumé de la partie) ; objectif
  sans méthode, fiche de l'objectif et séries EV/TP/AC/AT dans
  l'assemblage ; « Connaître le cours » ; module `seqenseigne-style6e` v0.5
  (niveau paramétrable : `tex seqenseigne.ins` à relancer). Cycle 4
  inchangé au caractère près. Détails : `doc/redemarrage_v0_52_4.md`.
- v0.52.5 livrée : `outils/objectifs_6e.json` complété de S01 à S13
  après le découpage de la géométrie (19 octobre 2026 : S05 Points,
  segments, droites ; S06 Cercles ; S07 Angles ; S08 Triangles ; anciennes
  S06 à S10 → S09 à S13 ; l'import renomme sur place les séquences du
  cycle 3 et crée S11 à S13) (52 objectifs, transcription exacte de `outils/ref6e_v2.md`, protégée par
  un test ; séquence sans partie déclarée = une partie « nom de la
  séquence ») ; module `seqenseigne-style6e` v0.6 (macros du lot S05 :
  `\seqLocCadreTrace`, `\seqLocAngle`, `\seqLocRapporteur`, style TikZ
  `seqLocCorr` ; du lot S04 : schémas en barres et balance ;
  `tex seqenseigne.ins` à relancer) ; lots S04 « Pré-algèbre », S05 à S08
  (géométrie découpée) et S09 « Symétrie axiale » dans `reference\lot6e` ; l'import signale une macro `\seqLoc`
  absente du module ; page de garde du livret 6e par partie (titre « Partie
  n — libellé », trait de la couleur du thème). Cycle 4 inchangé au
  caractère près. Détails : `doc/redemarrage_v0_52_5.md`.
- v0.52.6 livrée : référentiel principal de 6e complet — lots S01 à S13
  dans `reference\lot6e` (S01 à S03 recomposés : une évaluation sur 20 par
  séquence, tests courts réservés aux mises en route) ; l'import retire les
  évaluations listées dans `evaluations_retirees` (si non validées) et les
  exercices EV devenus orphelins, avec sauvegarde et journal de restauration
  (décisions R1 à R4 : retirer avant d'importer, numéro EV occupé jamais
  réattribué, liens EV périmés retirés, évaluation validée intouchée) ;
  dépendances entre objectifs des lots S04 à S13 ajoutées aux « Contraintes
  de progression » de `outils/ref6e_v2.md` ; `doc/doublons_6e_5e.md`
  (exercices de 5e copiés en 6e, pour la migration du référentiel de 5e).
  Cycle 4 inchangé au caractère près. Détails : `doc/redemarrage_v0_52_6.md`.
- v0.52.7 livrée : marqueurs « ordinateur » (Scratch, GeoGebra, tableur,
  autre) et « calculatrice » (autorisée, interdite) des exercices
  (`exercices.ordinateur`, `exercices.calculatrice`,
  `services/marqueurs_exercices.py`) : listes dans l'en-tête de l'atelier
  d'exercices et indicateur dans la liste ; pictogrammes dans l'en-tête de
  l'exercice du livret 6e (module `seqenseigne-style6e` v0.7 :
  `tex seqenseigne.ins` à relancer) ; mention dans `nom=` au cycle 4 si
  marqué ; plans de travail 6e et cycle 4 (mention + encadré « Matériel à
  prévoir ») ; format d'échange 1.3 (`partie.materiel`) et table classe
  `referentiel_materiel_publie` pour le futur tableau de bord ; import des
  clés `ordinateur` / `calculatrice` des lots. Remédiation et sujet B
  suivent le marquage de l'exercice. Cycle 4 inchangé au caractère près sans
  marqueur. Détails : `doc/redemarrage_v0_52_7.md`.
- v0.52.8 livrée (décisions de Laurent du 20 octobre) : la mention
  « calculatrice » du sujet d'une évaluation 6e suit le marquage de ses
  exercices EV (un « autorisée » suffit, sinon interdite) sauf réglage de
  l'évaluation (`evaluations.calculatrice`, écrit par l'import, liste
  « Calculatrice » du module Évaluations, avertissement si contraire aux
  exercices) ; option du document « Évaluations » « selon l'évaluation » ;
  travaux personnels hors « Matériel à prévoir » et hors données du tableau
  de bord ; astuce `\seqAstuceSix` (module `seqenseigne-style6e` v0.8 :
  `tex seqenseigne.ins` à relancer) ; critères de S05-12 (référentiel 6e
  du 20 octobre), mise à jour des critères signalée par l'import ; lots
  S01–S13 (astuces, bonus). Cycle 4 inchangé au caractère près. Détails :
  `doc/redemarrage_v0_52_8.md`.
- v0.52.9 livrée (besoin de Laurent du 20 octobre) : évaluation 6e en deux
  parties, façon DNB, quand des exercices EV interdisent la calculatrice et
  d'autres l'autorisent (D1) : partie 1 « sans calculatrice » ramassée au
  bout de N min (55 × points partie 1 / total hors bonus, arrondi aux 5 min,
  au moins 10 ; réglable, `evaluations.duree_partie1`), partie 2
  « calculatrice autorisée » sur une nouvelle feuille (page impaire),
  numérotation continue, barème unique en tête de la partie 1 ; sujets A/B,
  élève/corrigé ; indication et durée dans le module Évaluations ; clé de
  lot `calculatrice_exercices` (marquage par exercice) ; lots S01–S13
  (astuces Scratch avec lien, S03 « Ordre de grandeur et multiplication »
  coupée). Sujet d'un seul tenant et cycle 4 inchangés au caractère près ;
  module LaTeX inchangé. Détails : `doc/redemarrage_v0_52_9.md`.
- v0.53.0 livrée (21 octobre) : rendu par lot en 6e (« niveau invalide :
  'N09' » : niveaux N09 à N12 et de `param_niveaux`, séquences Snn, Mnn, Xnn ;
  fiche de résumé au modèle « Fiches » rendue au format de l'équipe, B2) ;
  mises en route de 6e au modèle « Fiches » (MR1 à MR7) : séquences `Mnn` de
  l'atelier N09 (C03 Mnn n° 200 + n, une partie, objectifs 01… sans objectif
  Cours), série `MR` (exercice de séance, numéro = séance), fiche de cours de
  séquence (fiche sans objectif), tests courts sur 10 (module Évaluations),
  documents par séquence Mnn dans l'onglet « Rendu PDF » de l'assemblage
  (fiche de cours, exercices de séance 2/3/4 par A4, test court, plan de
  séquence ; `services/mises_en_route_6e.py`), validation MR6, hors du
  principal (MR7) ; import des lots `Mnn` par `import_lot6e.py`
  (`outils/import_lot6e_mer.py`, ref6e_v2 « Mises en route » fait foi) ;
  module `seqenseigne-style6e` v0.9 (`\seqLocItemCM`, `tex seqenseigne.ins`
  à relancer) ; lot M01 « Calcul mental » dans `reference\lot6e`. Leitner,
  cartes et cycle 4 inchangés au caractère près. Détails :
  `doc/redemarrage_v0_53_0.md`.
- v0.53.1 livrée (22 octobre) : mises en route **en parties** (décision de
  Laurent : chaque objectif à un moment différent de l'année) — une partie par
  objectif (paires liées en M02, M03, M05), codes de la règle du principal
  (M01-02, M01-12…), libellé de partie (`sequence_parties.libelle`), une
  fiche de cours et un test court par partie (fiche attachée aux objectifs de
  sa partie), documents par partie dans l'onglet « Rendu PDF » et contrôle
  MR6 par partie affiché dans l'atelier (route `…/mer`) ; restructuration à
  l'import des Mnn importées en une partie (I-MR7 : mêmes objectifs, rien de
  supprimé) ; arbre du niveau : code Mnn/Xnn au lieu de « S201 » ; lots
  M01 à M07 au format v2 ; module `seqenseigne-style6e` v0.10. Cycle 4 et
  principal 6e inchangés au caractère près. Détails :
  `doc/redemarrage_v0_53_1.md`.
- v0.53.2 livrée (25 octobre) : π brut (critère F de M04-22) qui cassait le
  plan de M04 partie 3 — échappement LaTeX commun `services/latex_texte.py`
  (E1 : caractères inconnus de pdfLaTeX → `\ensuremath{…}`, sur tout le corps
  des documents 6e et dans les échappements du cycle 4 ; `& % # _` dans le
  plan et le dossier des Mnn) ; **dossier enseignant** par partie (plan,
  fiche complète, corrigés des exercices de séance, tests courts corrigés A
  et B, activités complémentaires) ; **activités complémentaires** (série AC)
  dans les Mnn (clé de lot `activites_complementaires`, `objectif`), hors
  contrôle MR6, document `activite` ; bonus de test court ≠ 1 : anomalie ;
  référentiel du 25 octobre (S10-02 F, dépendances M03-12 → M04-12,
  M05-12 → S06-03). Module LaTeX inchangé. Cycle 4 et principal 6e inchangés
  au caractère près. Détails : `doc/redemarrage_v0_53_2.md`.
- v0.53.3 livrée (25 octobre) : **tableau de conversion commun** — module
  `seqenseigne-style6e` v0.11, `\seqTableauConversionSix[options]{lignes}` et
  `\seqLigneConversionSix[note]{nombre}{unité}` (étoile : réponse, vide en version
  élève, rouge au corrigé ; longueurs, masses, contenances, aires avec ha/a/ca,
  préfixes, valeurs, note) ; tous les tableaux de conversion des lots (M03 :
  fiches des parties 1 et 2) passent par la macro, et les séances 3 et 7 de M03
  ont un tableau à remplir ; fiche de M04 partie 3 : touche π (TI : touche
  directe à gauche de sin ; Casio : SECONDE puis 7) ; M02 séance 4 entièrement
  au critère F (90,4 − 52,3). Appli : `services/style6e.py` (macros, `VERSION`),
  messages de l'import ; onglet « Rendu PDF » d'une Mnn : sélecteurs affichés selon le
  document (D-SEL), « Test n° » borné (serveur : 400), bouton **Tout compiler** (D-TOUT : flux
  SSE comme le rendu par lot, statuts, log des échecs, archive ZIP des PDF). Cycle 4 et principal 6e inchangés au caractère près.
  Détails : `doc/redemarrage_v0_53_3.md`.
- v0.54.0 livrée (25 octobre) : les **deux référentiels internes de 6e** se
  créent dans l'appli (RI1 à RI12) — périmètre selon le type (principal : sans
  Xnn ni Mnn ; mises en route : les Mnn), instantané complet au verrouillage
  (`services/referentiels_internes.py`, colonne `referentiel_niveaux.instantane`),
  séquences validées exigées au modèle Fiches, catalogue de documents des mises
  en route par partie (`mer_*_6e`), format d'échange 1.4 (documents de partie),
  concurrents du même type, aperçu avant création, valider une Mnn = MR6,
  progression de MER de la classe ouverte aux MER internes. Cycle 4 et 6e :
  même `.tex`. Détails : `doc/redemarrage_v0_54_0.md`.
- v0.54.1 livrée (25 octobre) : lots S01–S03 complétés des **12 corrigés rédigés** de
  leurs TP, AC et atelier (vérifiés en Python) ; TP de S12 renommé « Proportionnalité : les
  achats de la kermesse » (doublon avec S04) ; l'import signale tout **titre de document en
  double** (D-DOUBLON, `titres_documents_en_double`) ; `outils/ref6e_v2.md` du 25 octobre
  (19 dépendances des mises en route, 3 lignes corrigées, cycle M06-02 / S10-02 « à trancher »,
  durée de S12, code AE, récapitulatif = état réel) ; intitulés et critères inchangés. Rien à
  migrer ; réimport des lots. Détails : `doc/redemarrage_v0_54_1.md`.
- v0.54.2 livrée (26 octobre) : **« Tout compiler » pour toute séquence** (onglet « Rendu PDF »),
  modèle Fiches (livret élève/corrigé, fiches de cours, plan de travail, évaluations A/B élève/corrigé,
  TP, AC, AT) et modèle Notions et méthodes (livret, notions et méthodes, plan de travail, fiches,
  planches de cartes, évaluations) ; une table par modèle rattachée au catalogue (D-LISTE), boucle
  partagée avec les mises en route (inchangées) ; aucune écriture en base, aucun générateur modifié.
  Détails : `doc/redemarrage_v0_54_2.md`.
- v0.54.3 livrée (12 novembre) : **tableau décimal à quatre classes** — module
  `seqenseigne-style6e` v0.12, `\seqLocTableauDecimal[4]{lignes}` (milliards, millions,
  milliers, unités, virgule, partie décimale ; 16 cellules ; colonnes de 0,6 cm, filets épais
  entre classes, lisible en noir et blanc) ; sans argument optionnel, le tableau à deux classes
  garde son code et son rendu (D-OPTION) ; fiche de cours de S01-02 passée à 4 classes (lot S01) ;
  exercices, S02, S03 inchangés. `services/style6e.py` (`VERSION`). Réimport des lots (seule la
  fiche S01-02 est mise à jour). Détails : `doc/redemarrage_v0_54_3.md`.
- v0.55.0 livrée (12 novembre) : **cartes mentales de partie** — module `seqenseigne-style6e`
  v0.13 (`seqCarteMentaleSix`, `\seqCMBranche` : bulle, deux colonnes anti-horaires, réduction
  à une page) ; table `cartes_mentales` (une par partie) ; carte en fin de partie du livret 6e
  (élève à compléter, corrigé complète ; sans carte : même `.tex`) ; document « Cartes
  mentales » (catalogue Fiches, « Tout compiler ») ; atelier dédié « Carte mentale » (portée
  Séquence, tous modèles) ; au cycle 4, cartes après le cours (livret) ; validation :
  avertissement si une partie n'a pas de carte ; format d'échange 1.5 ; import (clé
  `cartes_mentales`). Fiches de cours de S01–S13 et M01–M07 réécrites (plus graphiques) par
  les lots. Détails : `doc/redemarrage_v0_55_0.md`.
- v0.56.0 livrée (13 novembre, refaite à 12 h 12) : **séries Entraînement /
  Approfondissement / Expertise** au modèle Fiches (codes affichés EN06 / AP05 / EX02 dans
  les documents et l'interface ; codes internes F / A / E inchangés) ; **mention O / F**
  des exercices (`exercices.mention`, atelier, clé de lot `mention`, format d'échange 1.6
  `partie.facultatifs`, en-tête (O) / (F) / (R) du livret) ; **page de garde de suivi**
  (module `seqenseigne-style6e` v0.14 : `\seqSuiviObjectifsSix`, colonnes « Je me suis
  entraîné », « J'ai approfondi », « Je suis expert », « Test court … / 10 », consigne,
  légende O / R / F, une page au plus) ; fiche de résumé insécable ; carte mentale à sa
  taille naturelle ; `\seqSepColonnesSix`. Corrigés en phrases complètes et séparations par
  les lots. Le champ `corrige` d'une évaluation n'est pas importé (le corrigé rendu est dans
  son `latex`). Détails : `doc/redemarrage_v0_56_0.md`.
- v0.56.1 livrée (13 novembre) : **atelier Carte mentale harmonisé** sur les autres
  ateliers (`AtelierCarteMentale` ← `AtelierEditeur`, même template que Fiche de résumé et
  Carte d'automatisme : filtre d'état, barre d'outils, onglets Édition / Rendu PDF ; API au
  contrat d'AtelierEditeur, une entrée par partie) ; **miroir du verso des planches** de
  cartes d'automatisme rétabli (`_miroir_horizontal_verso`, perdu entre v0.29.0 et
  v0.32.5). Détails : `doc/redemarrage_v0_56_1.md`.
- v0.56.2 livrée (13 novembre) : atelier Carte mentale avec **poignée de
  redimensionnement** de la liste et **« toutes les séquences »** (parties de toutes les
  séquences du niveau) ; **invalidation du rendu PDF** : « Recompiler sans cache » dans
  l'onglet Rendu PDF de tous les ateliers (brique `AtelierEditeur`), case « Sans cache »
  de l'atelier Séquence (Compiler, cartes mentales, Tout compiler), « Vider le cache des
  rendus PDF » (Administration › Base de données) ; la **clé du cache** contient
  l'empreinte des `.sty`/`.dtx` du paquet. Détails : `doc/redemarrage_v0_56_2.md`.
- v0.56.3 livrée (13 novembre) : atelier Carte mentale au niveau des autres ateliers
  atomiques (inventaire fonctionnalité × atelier) : **multisélection et validation /
  repassage en cours groupés** (briques d'`AtelierEditeur` ; parties sans carte et
  séquences validées ignorées), mode côte-à-côte, lien direct, Recherche, ouverture de la
  partie choisie depuis l'atelier Séquence ; corrigés au passage : côte-à-côte de la
  Carte d'automatisme, portée posée par le lien direct. Détails :
  `doc/redemarrage_v0_56_3.md`.
- v0.57.0 livrée (15 novembre) : **thèmes communs et codes A1, livraison 1 — code
  tolérant, aucune donnée migrée** (plan de migration validé le 15 novembre, 22 h 41) :
  `services/codes_sequence.py` (source unique des codes A1…F9, S…, M…, X…) utilisé par
  les validations, le scanner, les imports, les outils, l'interface (listes lues en
  base) et les documents (« Séquence A1 ») ; paquet `seqenseigne-data` v1.1 (bases
  d'objectifs nommées par le code entier : A1 et B1 ne partagent plus leurs objectifs) ;
  table `outils/correspondance_codes_2027.json` (cycles 3 et 4, ancien → nouveau,
  thèmes) lue par les outils de lots de 6e, qui ramènent lots et référentiel aux codes de
  la base (jamais de S01… recréé après la migration). Sorties identiques octet pour
  octet sur la base d'atelier (3 794 `.tex`, exports, instantanés). Détails :
  `doc/redemarrage_v0_57_0.md`.
- v0.58.0 livrée (16 novembre) : **thèmes communs et codes A1, livraison 2 — outil de
  migration** (feu vert du 16 novembre, 7 h 36 : pas de période d'essai de la v0.57) :
  `outils/migrer_themes_codes_2027.py` (essai à blanc par défaut, `--apply` avec
  sauvegarde et journal, `--annuler`, idempotent, refus d'une base de classe et d'un
  référentiel figé non publié) ; cycle 3 (thèmes permutés, S01…S13 → A1…E1) ; cycle 4
  (thème D « Proportionnalité, fonctions » créé, A2 créée, S02, S04, S10 → X02, X04, X10) ;
  tables vivantes recodées ; reclassement des contenus de S02, S04, S10
  (`outils/reclassement_2027.json`) ; fichiers LaTeX du cycle 4 renommés (aucun doublon
  au scan). Jamais touchés, vérifiés par empreinte : instantanés, publications,
  `_verrouille\`, référentiels externes, archives X01–X16. Correctif des outils de lots
  (étiquettes d'évaluation seules traduites). Données de départ non réécrites (M8).
  pytest 4974 réussis (+35), vitest 386. Détails : `doc/redemarrage_v0_58_0.md`.
- v0.58.1 livrée (16 novembre) : **correctif — atomes compilés en gris après la
  migration**. `resoudre_theme` (`services/latex_rendu_atome.py`) ne lisait que les
  instantanés `referentiel_*` (S…) : une séquence A1 n'y est pas → gris. La couleur d'un
  atome vient maintenant des tables vivantes (comme livrets et cartes), repli sur les
  instantanés, gris en dernier ; même ordre pour `\seqSequenceGetNom/Numero/Theme` et
  `\seqThemeGetNom` (numéro d'une séquence A1 = « A1 »). Audit : les autres lectures de
  `referentiel_sequences` sont des instantanés voulus (inchangées). Sur la base migrée,
  seuls les `.tex` d'atomes changent (ligne de couleur). Le commit 520eaf0 avait rangé la
  v0.58 dans un sous-dossier `v0.58\` : fichiers remis à la racine, sous-dossier à
  supprimer. Conséquence repérée non corrigée : un nouveau `.tex` en A1 scanné prend le
  titre « [à saisir] » s'il est fait de macros (CSV de départ en S…). pytest 4988 réussis
  (+14), vitest 386. Détails : `doc/redemarrage_v0_58_1.md`.
- v0.58.2 livrée (16 novembre) : **le scanner et les données de départ après la
  migration**. Titres-macros des `.tex` scannés lus dans les tables vivantes d'abord,
  CSV de départ en repli rattachés au code A1 quand la séquence a le même nom (une
  méthode A1 `\seqObjectifGetNom{06}` n'est plus « [à saisir] ») ; le scan ne recrée
  plus N11/S01…S14 depuis l'instantané verrouillé 2025_N11b ; scan additif (avant : 26
  liens méthode ↔ objectif des contenus reclassés cassés et 77 liens objectif ↔ notion
  effacés à chaque scan) ; libellés de parties de 6e et critères du modèle « programme
  du cycle » retrouvés (`objectifs_6e.json`, CSV lus sous l'ancien code). Données de
  départ non réécrites. Q1 : l'outil de migration (0.58.2) crée, de façon idempotente
  et journalisée, la séquence-niveau A2 (en cours, vide) des niveaux qui ont des
  contenus A2 — absente depuis la v0.58.0, l'atelier Séquence ne pouvait pas l'ouvrir ;
  **à relancer chez Laurent** (`--sans-fichiers`, puis `--apply`). Traces S… signalées :
  codes S01… des référentiels externes, textes d'exemple de l'interface. pytest 5007
  réussis (+19), vitest 386. Détails : `doc/redemarrage_v0_58_2.md`.
- v0.59.0 livrée (16 novembre) : **version 1 « 4e au modèle Fiches »**, avant le premier
  lot de 4e (décisions du 16 novembre, point 10). Outil
  `outils/archiver_structure_niveau.py --niveau N11` (structure de 2025 de la 4e rangée en
  X01…X15 avec parties, objectifs, liens et contenus ; essai à blanc, `--apply`,
  `--annuler`, idempotent ; référentiels figés vérifiés intacts) ; import des lots ouvert
  à la 4e (`import_lot6e.py --niveau N11`, `outils/objectifs_4e.json` transcrit de
  `outils/ref4e_v1.md`), **refusé tant que l'archivage n'est pas fait** ; cartes
  d'automatisme des lots rattachées aux objectifs (niveau de création gardé), absentes du
  livret ; référentiel interne : année choisie à la création (« 4e — 2027-2028 —
  Principal »), option « cartes d'automatisme » du modèle Fiches comptée dans la
  validation ; titre court et libellés de parties de 4e dans les documents Fiches ;
  2025_N11b ni déverrouillable ni recompilable après l'archivage ; livret de cours de 5e
  et de 3e sans les archives de la 4e. Lot d'essai `tests/donnees/lot4e_essai`. Détails et
  marche à suivre : `doc/redemarrage_v0_59_0.md`.
- v0.59.1 livrée (17 novembre, signalement de Laurent) : un principal au modèle Fiches
  **avec l'option cartes** publie le **récap** et les **planches** de cartes d'automatisme
  (clés du cycle 4 ; ajoutés à la première lecture au référentiel 2027_N11 déjà créé) :
  planches par séquence, récap annuel et par séquence, cartes **validées rattachées aux
  objectifs** (cartes de 5e reprises comprises), verso en miroir, couleur du thème ; aussi
  dans « Tout compiler » d'une séquence. Import des lots : le lot fait foi pour les cartes
  qu'il cite (lien vers un autre objectif de la même séquence retiré, signalé par l'essai à
  blanc ; jamais pour une carte validée). Titre de carte : `& % # _` échappés
  (`latex_texte.speciaux_latex`). Sans l'option, 6e, cycle 4 et référentiels figés :
  sorties identiques (banc, 5 030 sorties). pytest 5049 réussis, 8 sautés (+18) ; vitest
  392 (42 fichiers). Détails : `doc/redemarrage_v0_59_1.md`.
- v0.59.2 livrée (17 novembre, demandes de Laurent) : **vue d'ensemble du référentiel**
  (type `vue_ensemble` en tête de tous les catalogues, ordre 0 ; par domaine : séquences,
  parties en semaines — 3 séances = 1 semaine, non-multiple signalé —, objectifs et séances ;
  instantané pour un figé, atelier sinon ; calculée à la volée pour un figé, sans rien
  écrire) ; clés de lot `seances` / `seances_cours` (lots de 4e complétés : 90 séances, 30
  semaines ; 6e : séances du principal non fixées) ; **encarts** du livret (module
  `seqenseigne-style6e` v0.15, `seqEncartSix` : savoir, histoire, vraievie, defi ; table
  `encarts`, clé de lot `encarts`, lecture seule dans l'atelier ; format
  `lot6e/FORMAT_ENCARTS.md`) ; horodatage de l'import en UTC. Détails :
  `doc/redemarrage_v0_59_2.md`.
- v0.59.3 livrée (17 novembre, demandes de Laurent) : **multisélection des séquences** —
  atelier Séquence, « — Toutes les séquences — » : liste des séquences du niveau avec les
  briques d'AtelierEditeur (Ctrl/Maj+clic, menu, barre ✓ Valider / ⟲ En cours, Échap,
  résumé) ; route unitaire PATCH …/<id>/etat ; avertissement avant « Repasser en cours »
  (référentiels validés qui retombent en cours, verrouillés inchangés) ; refus cités avec
  séquence et raisons (`raisons` au premier niveau de la réponse) ; `GET
  /api/v2/sequences-par-niveau?niveau=`. Atelier Référentiel : liste qui défile, poignée de
  largeur (`split:atl-referentiel:aside`), explication du modèle en infobulle ⓘ. Fichiers
  v0.59.1 absents de GitHub repris. Marche à suivre (4e, puis 6e avec déverrouillage de
  2026_N09) : `doc/redemarrage_v0_59_3.md`.
- v0.60.0 livrée (18 novembre) : **version 2 du modèle Fiches**, première moitié —
  ordre des parties de la progression saisi dans l'atelier Référentiel (table
  `progression_rituels`, une ligne par référentiel ; aucune progression ordonnée dans
  l'atelier) et document « Rituels d'automatismes » hors catalogue (cartes nouvelles,
  rappels espacés, réactivation, séances d'évaluation ; décisions P0 à P7,
  `services/progression_rituels.py`) ; `evaluations.type_evaluation` (test court) et
  `evaluations.duree` (10 min par objectif) — `services/evaluations_v2.py` ; import : clé
  `tests_courts`, activités sous « Cours », clé `variables`, avertissements non bloquants ;
  durée de la partie sans calculatrice sur la durée de l'évaluation (B8) ; outil
  `outils/migrer_ae_cours.py` ; 5e : import `--niveau N10`, avertissement de l'archivage
  (référentiels non figés), niveau de création des cartes corrigible. Reste en v0.60.1 (E9, titre court, avertissement objectif
  sans carte, documents « séance d'évaluation » et « Tests courts », petits manques des
  ateliers, traces S…) : `doc/ROADMAP.md`. Détails : `doc/redemarrage_v0_60_0.md`.
- v0.60.1 livrée (18 novembre) : **version 2 du modèle Fiches**, seconde moitié, et
  décisions 15 à 19 du 18 novembre — mode de mise en route du référentiel principal
  (`referentiel_niveaux.mise_en_route`, `mer_referentiel` ; déduit une fois : 2027_N11 →
  cartes, 2026_N09 → progression 2026_N09b ; saisie à la création et dans l'onglet,
  lecture seule quand figé ; vue d'ensemble, rituels ; format d'échange 1.7 si renseigné) ;
  document « Tests courts » (option cartes ; corrigé : cartes évaluées) et tests courts
  placés dans les séances d'évaluation au choix ; document « séance d'évaluation » ; cartes
  de la partie dans le plan de travail Fiches (E9) ; titre court saisi dans l'atelier ;
  avertissement « objectif sans carte » (propriété `sans_carte` des lots) ; bonus 1 pt sur
  le cycle 4 (absent compris), rien en 6e ; bloc « Carte mentale » retiré du Rendu PDF de
  l'assemblage ; rendu par lot avec cartes mentales et « Sans cache » ; petits manques et
  traces S… ; réimport sûr des évaluations et tests courts (contenu du lot qui fait foi,
  orphelins retirés, section « À repasser en cours » de l'essai à blanc), multisélection
  du module Évaluations, « 1 pt » accordé. Détails : `doc/redemarrage_v0_60_1.md`.
- v0.60.2 livrée (18 novembre, soir) : **tests courts en QCM** — l'import pose le barème
  QCM (bonne réponse = points d'une question, 1 pt ; partielle 0 ; mauvaise 0) exigé par la
  validation (« bareme_qcm_manquant » des 16 tests courts de 4e) ; un nouvel `--apply` des
  mêmes lots répare les tests courts en cours ; évaluation validée identique au lot : plus
  d'anomalie ; plus d'avertissement « sur 10 » ni « bonus » pour un test court (décisions 16
  et 17) ; figure absente du lot mais déjà dans images : signalée, plus une anomalie ;
  cadre « Rituels d'automatismes et séances d'évaluation » retiré de l'atelier
  Référentiel (relève des progressions, côté classe ; service et routes gardés).
  Détails : `doc/redemarrage_v0_60_2.md`.
- **À faire par Laurent (4e, v0.60.2)** : `--apply` des 12 lots QCM déjà importés, puis
  revalider les 16 tests courts (marche à suivre de `doc/redemarrage_v0_60_2.md`).
- v0.60.3 livrée (19 novembre) : **filets des tableaux** — la couleur gris clair des
  filets du tableau « Suivi par objectif » (page de garde des livrets et corrigés du modèle
  Fiches) fuyait dans tous les tableaux suivants (`\arrayrulecolor` global avec colortbl) :
  filets invisibles sur les cellules colorées ; `seqenseigne-style6e` v0.16 la rétablit
  après le suivi, `seqenseigne-data` v1.2 rend locale celle de `\seqTableauObjectifs`.
  **Noms des documents par niveau** : PDF et libellés du modèle Fiches au niveau réel
  (`livret_sequence_4e__N11__C2.pdf`), 6e inchangée, ancien nom servi jusqu'à la
  recompilation qui le supprime. Détails : `doc/redemarrage_v0_60_3.md`.
- **À faire par Laurent (v0.60.3)** : copier les `.dtx`/`.sty` de `appli\paquet` dans
  `reference\paquet` avant toute compilation, puis « Tester » le livret de séquence et les
  corrigés enseignant du référentiel de 4e 2027-2028.
- v0.61.0 livrée (19 novembre) : **atelier Encarts** — les encarts du livret deviennent des
  atomes (état, validation, lecture seule une fois validés) avec un atelier comme les autres
  (filtres partie, objectif, type, état ; sélection multiple, validation groupée, Rendu PDF
  élève / corrigé) ; place « après tel élément » du livret, désigné par son identifiant
  (résiste aux renumérotations), fin d'objectif par défaut et en repli (avertissement) ;
  corrigé permis pour tous les types ; migration sans changement de sortie
  (`outils/migrer_encarts_atomes.py`, ou au démarrage) ; import : clé `apres`, encart validé
  jamais modifié ; ligne « Encarts du livret » retirée de l'assemblage ; encarts comptés dans
  la validation des référentiels Fiches. **PDF du référentiel** : version montrée datée
  (compilée le… / figée au verrouillage le…), les deux pour un référentiel verrouillé,
  « Tester » possible (version active seulement), `Cache-Control: no-cache` sur tous les PDF.
  Détails : `doc/redemarrage_v0_61_0.md`.
- **À faire par Laurent (v0.61.0)** : essai à blanc puis `--apply` de
  `outils/migrer_encarts_atomes.py`, puis valider les encarts de 4e (en cours) avec leurs
  séquences ; vérifier dans « Documents à publier » l'état et la date du livret de 6e.
- v0.61.1 livrée (25 novembre) : **sujet C de rattrapage** pour chaque évaluation (pas les
  tests courts) — colonnes `exercices.sujet_c_enonce` / `sujet_c_corrige` (migration au
  démarrage ou `outils/migrer_sujet_c.py`), cadre « Sujet C — rattrapage » de l'atelier
  Exercice (série EV), sélecteur C des rendus (élève / corrigé), état du sujet C et
  avertissement (jamais un refus) à la validation, option C du document « Évaluations »,
  séance en C (tests courts en B), tout-compiler `…_C_eleve/corrige`, import `"sujet": "C"`
  (`W/col4/FORMAT_SUJET_C.md`) ; **durée** sur chaque sujet ; **planches de cartes par
  partie** ; tests courts retirés du document « Évaluations » quand « Tests courts » est
  publié ; **mode de mise en route** dans l'éditeur d'un externe ; **encarts** dans la
  Recherche et le rendu par lot ; **cartes réactivées** (clé `cartes_reactivees` des lots
  de 4e, rattachement sans copie ; cadre « Objectifs rattachés (tous niveaux) » de l'atelier
  Carte). Format d'échange inchangé. Détails : `doc/redemarrage_v0_61_1.md`.
- **À faire par Laurent (v0.61.1)** : supprimer les trois doublons de la racine
  (`MANIFEST_SUPPRESSIONS.md`) ; `outils/migrer_sujet_c.py` (essai à blanc puis `--apply`) ;
  réimport des lots qui ont reçu des sujets C et des cartes réactivées (essai à blanc,
  repasser en cours ce qu'il liste — dont les copies de cartes remplacées —, `--apply`,
  revalider).
- v0.61.2 livrée (1er décembre) : **lots de 3e** — `outils/import_lot6e.py --niveau N12`
  (`outils/objectifs_3e.json`, `..\reference\lot3e`), avec tout ce que la 5e et la 4e
  savent faire (cartes N12, cartes réactivées N09 à N11, tests courts QCM, sujets A/B/C,
  encarts `apres`, séances, variables, figures d'origine) ; **archivage de N12** vérifié sur
  deux copies (12 séquences, instantanés intacts) ; **année d'un référentiel interne jusqu'à
  deux ans d'avance** (« 3e — 2028-2029 — Principal », 2028_N12, créé et vérifié : Fiches,
  cartes, mise en route « cartes d'automatisme », PDF nommés en 3e). Détails :
  `doc/redemarrage_v0_61_2.md`.
- **À faire par Laurent (v0.61.2)** : supprimer 2025_N12 (Atelier › Référentiels ›
  « 3e — 2025-2026 — Principal » › Supprimer) ; archiver N12 (essai à blanc puis `--apply`) ;
  créer 2028_N12 ; importer les lots de 3e après ceux de 6e, 5e et 4e.
- **À faire par Laurent (4e)** : ranger les activités de découverte sous « Cours »
  (`outils/migrer_ae_cours.py`, séquences repassées en cours).
- **À faire par Laurent** : la création des référentiels 2027 en codes A1 (6e :
  `marche_a_suivre_referentiels_6e_v0_58.md`) ; ne pas déverrouiller les référentiels de
  cette année.
- À venir : progressions (séances des objectifs du principal, documents des
  mises en route internes dans la progression de MER, passage de M2026_N09 au
  référentiel interne) ; tuile « Matériel à réserver » du tableau de bord de classe (avec
  les progressions) ; migration du référentiel de 5e
  (doublons) ; dépendances entre objectifs dans l'appli ; outil d'import
  paramétré par niveau. La mise en ligne (prévue en v0.52) prendra le
  numéro suivant.

## Comment reprendre (pour l'assistant)

1. Lire ce fichier + le dernier `doc/redemarrage_v0_*.md`.
2. Le code de l'appli est sous `appli/` dans le zip (racine = `appli/app.py`).
3. Les zips envoyés N'INCLUENT PAS : cache de compilation d'atomes, images, la
   plupart des dossiers de référentiels (dont les PDF figés). Ces éléments
   existent chez l'utilisateur — ne pas conclure « absent » depuis le zip.
4. Protocole : reconstruire, auditer, cadrer, coder, tester (pytest + vitest),
   livrer un ZIP delta + MANIFEST md5. Jamais de .db dans une livraison.
5. Le dépôt GitHub (lolocosto/seqenseigne) contient `appli/` à la racine ; il
   est à jour à chaque livraison poussée : partir d'un `git pull`.

## Chantier en cours : séparation en deux outils (v0.51)

Cadrage : `doc/redemarrage_v0_51_0.md`. Appli locale « atelier » (conception,
LaTeX) et appli en ligne « classe » (suivi, sans LaTeX), sur un seul code.
- v0.51.0 livrée : profils `complet` (défaut) / `atelier` / `classe`
  (`services/profils.py`, `lancer.bat atelier|classe`).
- v0.51.1 livrée : format d'échange JSON des référentiels
  (`doc/format_referentiel.md`, `schemas/referentiel-1.json`, export et
  vérification dans Conception › Référentiel).
- v0.51.2 livrée : paquet de publication (`doc/format_paquet.md`), tuile
  « Publication » du tableau de bord atelier ; durée d'une partie = somme des
  objectifs ; corrections après le premier export réel.
- v0.51.3 livrée : import des paquets dans le profil classe (Système ›
  Administration › Import référentiels) ; base séparée d'essai
  (`lancer.bat classe --base-classe`).
- v0.51.4 livrée : atelier des référentiels externes et MER — codes de
  séquence recalculés tant que le référentiel est en conception, documents
  déplaçables (sauf distribués), durée de partie calculée en lecture seule.
- v0.51.5 livrée : thèmes dans l'éditeur des référentiels externes et MER
  (séquences regroupées par thème ; thèmes publiés dans le JSON).
- v0.51.6 livrée : création d'un référentiel externe à partir d'une
  structure modèle (programme du cycle, référentiels du même type), aperçu
  dépliable ; contenu identique à un autre référentiel signalé.
- v0.51.7 livrée : protocole d'échange appliqué aux paquets (identité des
  instances, paquets numérotés, réception dans l'ordre, archive et renvoi).
- v0.51.8 livrée : retour d'usage (tuile de l'appli en ligne, import dans la
  tuile Publication de l'atelier), acquittements dans les deux sens, états
  de synchronisation ; verrous de l'atelier = base locale + retours.
- v0.51.9 livrée : boîte aux lettres (dossiers d'entrée et de sortie,
  relève au démarrage et périodique, confirmation / automatique).
- v0.51.10 livrée : réglages des échanges dans les Préférences, boîte aux
  lettres seule côté atelier, base partagée signalée.
- v0.51.11 livrée : retrait de l'ancien modèle de MER et des anciens livrets
  (sauvegarde JSON dans `data\sauvegardes\`) ; onglet « Import retours
  d'usage » (atelier).
- v0.51.12 livrée : bascule de la base partagée vers `data_atelier\` et
  `data_classe\` (Système › Administration › Bascule, profil complet ;
  `data\` intact) ; rôle de chaque base, tables de l'autre côté retirées au
  démarrage ; chaque profil ouvre son dossier.
- v0.51.13 livrée : résidus `items_texte` et `objectifs_v2` retirés ;
  écran Système › Administration › Échanges ; tuiles Publication et Retour
  d'usage résumées ; tuiles Journée, Classes, Établissements (classe).
- v0.51.14 livrée : résumé de chaque séance (MER, principale, documents) dans
  la planification hebdo et la tuile Journée ; tuile Journée → Suivi.
- v0.51.15 livrée : ordre des créneaux = position dans la journée (une
  indisponibilité « de M4 à M5 » ne raye plus l'après-midi).
- v0.51.16 livrée : échange automatique par API (l'atelier appelle l'appli
  de classe avec un jeton à expiration ; `doc/api_boite.md`).
- v0.51.17 livrée : livret de séquence — objectifs en page 1, une boîte
  par partie (titrée « 1re partie »…), même sans critères ; prérequis sous
  « Révisions » via le crochet paquet `\seqContenuAvantSerie`
  (`doc/redemarrage_v0_51_17.md` ; exige `seqenseigne-theme` et
  `seqenseigne-core-exos` à jour).
- v0.51.17.1 livrée : correctif — `\seqContenuAvantSerie` recopiée dans le
  préambule du livret (liste `FRAGMENT_SQUELETTE_LIVRET`, test
  `TestSqueletteLivret` avec paquet indexé simulé).
- v0.51.18 livrée : livret de séquence, exercices dans l'ordre des
  objectifs (plus de tri par identifiant) ; plan de travail aux numéros du
  livret — numérotation commune `services/numerotation_livret.py`.
- v0.51.19 livrée : fiches de résumé — zone d'exemple de N lignes sous
  chaque zone de texte (fiche sur plusieurs pages), zone « Exemples » de
  fin de page optionnelle (cochée par défaut).
- À venir : mise en ligne (authentification, HTTPS, VPS ; transport des
  envois : dossier synchronisé ou API réduite à la boîte aux lettres) —
  après le chantier 6e (v0.52).

## Chantier précédent : documents imprimables sans LaTeX (v0.50, terminé)

Hors ateliers, plus de LaTeX : pages HTML + CSS d'impression, imprimées ou
enregistrées en PDF par le navigateur (cadrage : `doc/redemarrage_v0_50_0.md`).
- v0.50.0 livrée : planning des automatismes, planning MER d'une classe,
  aperçu théorique MER (`templates/impression/`, `static/impression.css`,
  routes `/impression/...`) ; anciens PDF LaTeX en lien « ancien PDF ».
  Rendu validé par l'auteur sous Firefox.
- v0.50.1 livrée : plans de classe en HTML + SVG (une page A4 par plan,
  `/impression/plans-classe`). Rendu validé par l'auteur.
- v0.50.2 livrée : générateurs LaTeX hors ateliers et routes `.pdf`
  retirés ; LaTeX ne sert plus qu'aux ateliers de conception.

## Chantier précédent : suivi en séance

Découpage validé dans `doc/ROADMAP.md` (section « Suivi en séance »).
- v0.42.0 livrée : navigation (Paramétrage, Système ; Suivi › Début de
  séance, Observation, Compétences). v0.42.1 : sélecteurs (Suivi : Année,
  Établissement, Niveau, Classe partagée ; Observables : Niveau).
- v0.43.0 livrée : Début de séance (séance en cours / prochaine /
  dernière, mise en route affichée, absents sur le plan ou la liste) ;
  v0.43.1 : séances du jour (toutes classes) toujours affichées ;
  v0.43.2 : début effectif des mises en route, case « MER non faite ».
- v0.44.0 livrée : documents du début de séance (prévus et ajoutés à la
  volée, report, distribution, rattrapage des absents).
- v0.45.0 livrée : observables par niveau (communs / individuels, périodes,
  exceptions masquer / attribuer avec commentaire, copie, aperçu).
- v0.46.0 livrée : observation en séance (même séance que le début de
  séance, plan, liste effective de l'élève, occurrences, compteurs).
- v0.47.0 livrée : Suivi › Travail (à faire / à rendre, échéance
  individualisée depuis la remise, à rattraper, documents à rapporter,
  clôture, retards de la classe) ; v0.47.1 : synthèse pour le cahier de
  textes Pronote ; v0.47.2 : délai « prochaine séance / x jours / x semaines » ;
  v0.47.3–v0.47.4 : liste des classes refiltrée (Progression de MER, Mises en
  route + sélecteur Niveau, établissement affiché).
- v0.48.0 livrée : retour (à faire / à rendre) et délai (dont « fin du
  créneau ») sur les documents associés à la progression principale ;
  conversion en travail à la distribution.
- v0.48.1 livrée : livret de fiches de résumé par séquence (option
  « Découpage »).
- v0.48.2 livrée : référentiel principal externe = référentiel figé de
  source externe (nom calculé, objectifs auto-numérotés, fichiers tous
  formats, utilisable dès sa création, séquence commencée verrouillée).
- v0.48.3 livrée : types des documents attachés (liste extensible dans
  Système › Préférences), un fichier par ligne avec son type.
- v0.48.4 livrée : nom calculé et type principal / MER pour tous les
  référentiels ; écran externe en liste / détail.
- v0.48.5 livrée : fichiers de partie externes portant séance / retour /
  délai, placement automatique (remplacé par une association manuelle) ;
  documents de MER typés.
- v0.48.6 livrée : présentation commune des référentiels externes (modèle
  MER), documents un par ligne, objectifs typés (connaissance en tête,
  capacités), critères repliés.
- Unification des référentiels (plan validé : B, v0.49.1, C, D).
  v0.49.0 livrée (B) : MER externes dans la structure figée (même éditeur
  que les principaux, codes M01…, libellé de partie, documents annuels,
  alerte « au moins une capacité par partie »), Progression de MER sur la
  source `fige` ; ancien modèle de MER en retrait.
- v0.49.1 livrée : documents de MER (séance, retour, délai dont « fin de
  la partie », placement automatique, panneau « documents » d'une partie
  dans la Progression de MER).
- v0.49.2 livrée (C) : onglet unique « Référentiel » dans Conception ›
  Niveau (internes et externes, principaux et MER ; filtres année / type /
  source avec groupage ; création par source et type).
- Prochaines étapes : D — découpage progressif du détail interne en blocs
  communs ; retrait de l'ancien modèle de MER après recréation par l'auteur.

## Derniers chantiers terminés

- **Plans de classe (v0.37 → v0.40)** — cadrage : `doc/cadrage_plans_de_classe.md`.
  Salles et éditeur libre de plan (v0.37), EdT versionné avec salle et AESH
  (v0.38), plans de classe hebdomadaires (v0.39), sexe des élèves, aléatoire
  mixte, places AESH (v0.40). Suites notées dans `doc/ROADMAP.md`.
- **Revue des dettes techniques (v0.41.0 → v0.41.3)** : suite de tests au vert
  et pdf.js versionné (v0.41.0) ; préparation de la projection unique (v0.41.1) ;
  semaine vue par la projection, report MER, sélecteur d'établissement, fusion
  encadrée (v0.41.2) ; nettoyage (v0.41.3).

## Chantier précédent : planification de la distribution de documents

- Modèle + service + route : `progression_doc` (v0.32.5).
- Affichage dans la Planification hebdo : détail de séance → docs prévus (v0.32.6/8).
- Correctif état « verrouillé/utilisé » des référentiels importés (v0.32.7).
- UI de saisie : Suivi → Progression principale → détail du créneau → section
  « Documents à distribuer » (v0.32.8).
- Association posée AU NIVEAU (créneau + rang de séance), pas par classe ; les
  décalages restent gérés par les indisponibilités.
- Sources de docs : référentiel principal interne (dont planches de cartes),
  référentiels externes (principal ET MER). Référentiels MER internes :
  créés et publiés depuis v0.54.0 (documents par partie) ; leur association
  aux séances reste à faire (progressions).

## Prochaines étapes possibles

- Rappels d'impression (todo dérivée, délai 7 j configurable) — cadré, à coder.
- Tuile « Séances de la semaine » cliquable.
- Réorganisation des onglets de 1er niveau : Tableau de bord · Suivi ·
  Planification · Conception · Administration · Configuration (idée à cadrer).
- Suivi « en séance » (observations élèves par pictogrammes, mobile/tablette) —
  gros chantier, cadrage consigné dans reflexion_metier_enseignant_roadmap.md.

## Règles à respecter (acquis de la revue des dettes)

- **Projection** : toute préparation passe par `services/contexte_projection.py`
  (calendrier hors transaction, `projeter_classe`, `seances_de_la_semaine`) ;
  ne jamais recopier la séquence calendrier/EdT/grille/indisponibilités.
- **Palette des niveaux** : source unique = variables `--niv-*` du §20 de
  `app.css` (v0.36.2).
- **Libellés LaTeX des niveaux** : `param_niveaux.LIBELLES_NIVEAUX_LATEX`
  (v0.41.3) ; ne pas recréer de table locale.
- **Outils CLI** qui importent `services`/`persistence` : amorce `sys.path` dans
  le script et lancement par chemin
  (`..\outils\python\python.exe .\outils\x.py`), jamais `python -m` (v0.37.1).
- **Suppressions** : push-to-github.html crée des commits additifs ; tout
  fichier listé dans `MANIFEST_SUPPRESSIONS.md` est aussi à supprimer à la main
  sur GitHub.
- **Tests figés** : `tests/test_v0_41_1_projection_figee.py` ; ne régénérer la
  capture que pour un changement de comportement voulu, et le documenter.
- **Profils** (v0.51) : toute nouvelle route doit avoir une catégorie
  (`services/profils.py` : blueprint ou exception dans `ENDPOINTS`) ; tout
  nouvel élément d'interface propre à un côté porte `data-profils="…"`.
- **Format d'échange** (v0.51.1) : tout changement du format met à jour le
  schéma, la doc et `FORMAT_VERSION` (mineure = champ facultatif ajouté,
  majeure = incompatible) ; textes en ligne via `services/texte_latex.py`.
- **Documents hors ateliers** (v0.50) : HTML + `static/impression.css`
  (gabarits `templates/impression/`, format par `@page`, routes
  `/impression/...`), jamais de LaTeX ;
  tout dessiner en traits et texte (pas de fond, Firefox ne l'imprime pas).
- **Établissements** : création uniquement par sélecteur + « Ajouter un
  collège » (académie dans la liste connue) ; fusion refusée si la source a un
  EdT, des indisponibilités ou une grille personnalisée.
- **Gabarits de documents** (v0.52.1) : tout nouveau type de document
  s'ajoute au catalogue `services/gabarits_documents.py` (et à
  `peremption_atomes`) ; ne jamais renommer une clé de type (chaînes
  `type|cible` enregistrées côté classe).
- **Séries « documents »** (v0.52.2) : EV, TP, AC, AT
  (`services/atomes.SERIES_DOCUMENTS`) ne vont dans aucun livret ; tout
  générateur ou liste qui lit `objectif_exos` ou `exercices.serie_code` lit
  une liste fermée de séries (ou exclut `SERIES_HORS_LIVRET`).
- **Série approche** : code `AE` partout (base, `atomes._SERIE_VERS_CODE`,
  JS) ; `EA` n'est qu'un RÔLE dans `partie_exos_revision_approche`.
  Enregistrer un exercice sans changer sa série ne touche jamais à son code
  ni à son numéro (l'import 6e retrouve un exercice par niveau, séquence,
  code, numéro).
- **Modèle de référentiel** (v0.52.4) : `cycle4` = « Notions et méthodes »,
  `sixieme` = « Fiches de résumé par objectif » ; ne dépend PAS du niveau.
  Ne jamais tester `N09` pour décider d'un rendu ou d'une interface : côté
  serveur `gabarits_documents.gabarit_atelier_du_niveau` (règle R1b :
  référentiel interne principal hors « annulé », le plus récent), côté
  interface `atlModeleFiches(niveau)` (`static/gabarits_atelier.js`). Le
  niveau imprimé vient de `\seqNiveauCourt` / `\seqNiveauExposant`
  (`livret_sequence_6e.macros_niveau`).
- **Rendu 6e** (v0.52.3) : tout rendu de l'atelier pour la 6e suit la règle
  R1 (`gabarit_atelier_du_niveau`, R1b depuis v0.52.4) : livret, évaluations, atomes, plan de
  travail ; les numéros d'exercices et d'activités sont ceux du livret 6e
  (`livret_sequence_6e.numeros_livret`).
- **Archives du cycle 3** (v0.52.0) : codes de séquence `Xnn` et thèmes
  `XA`… = ancien découpage archivé ; ne pas les réutiliser pour du neuf ;
  exclus du modèle « programme du cycle ».
- **Mises en route de 6e** (v0.53.0) : séquences `Mnn` de l'atelier du
  niveau, hors du référentiel principal : tout ce qui énumère les séquences
  du principal passe par `mises_en_route_6e.hors_principal` (Xnn ou Mnn) ;
  pas d'objectif « Cours » dans une Mnn (`est_objectif_cours`) ; série `MR`
  (série « documents », dans aucun livret), numéro = séance ; fiche de cours
  = fiche sans objectif de la séquence. Leitner et cartes du cycle 4 : ne pas
  les mêler aux Mnn. v0.53.1 : une partie par objectif (ref6e\_v2 « — partie
  n »), codes (p − 1) × 10 + 2… ; fiche de cours **par partie** = fiche sans
  objectif attachée (`objectif_fiches`) aux objectifs de sa partie ; partie
  d'un test court = celle de ses objectifs évalués ; ne jamais recréer une
  Mnn pour la restructurer (I-MR7 garde les identifiants). v0.53.2 : série AC
  dans une Mnn (partie = celle de son objectif, hors MR6, hors catalogue du
  principal) ; dossier enseignant (`corps_dossier`).
- **Texte venu de la base dans un document** (v0.53.2, E1) : toujours par
  `services/latex_texte.py` (`texte_latex` pour du texte simple,
  `unicode_latex` quand le LaTeX volontaire doit passer) ; jamais de
  `\newunicodechar` dans le préambule commun (le `.tex` du cycle 4 et du
  principal changerait).

- **Référentiels internes** (v0.54.0) : tout ce qui énumère le contenu d'un
  référentiel interne passe par `referentiels_internes.sequences_du_perimetre`
  / `evaluations_du_perimetre` (type principal ou mer) ; l'instantané d'un
  référentiel créé dans l'appli est écrit au verrouillage (`ecrire_instantane`),
  jamais à la main ; le catalogue de documents dépend du modèle ET du type
  (`gabarits_documents.catalogue_du_referentiel`) ; un document de partie a une
  cible qui porte `partie` (format 1.4).

- **Séries du modèle Fiches** (v0.56.0) : afficher un code d'exercice par
  `series_fiches.code_affiche` (Python) ou `atlCodeExercice` (JS) ; ne jamais écrire EN/AP/EX
  en base, dans un lot ou dans le format d'échange. Mention : `series_fiches` (O par défaut).
- **Page de garde 6e** (v0.56.0) : toujours `\seqSuiviObjectifsSix` (une page au plus,
  aucune différence élève / corrigé) ; `\seqPartieCouvertureSix` gardé pour les anciens `.tex`.

- **Cartes mentales** (v0.55.0) : une carte par partie de séquence principale, table
  `cartes_mentales` (jamais une fiche de résumé) ; tout ce qui la lit passe par
  `services/cartes_mentales.py` ; une source est contrôlée (`controler_latex`) avant
  d'être enregistrée (import et atelier).
  Atelier (v0.56.1) : classe fille d'`AtelierEditeur`, identifiant d'élément = numéro
  de partie ; ne jamais lui redonner un mécanisme propre (fetch, onglets, rendu).
  v0.56.2 : sans séquence choisie, identifiant « Snn:n » ; les URL d'un élément passent
  par `urlItem` / `urlRenduItem` (AtelierEditeur), jamais construites à la main.
  v0.56.3 : changement d'état (unitaire et groupé) par `urlEtat`, exclusions des
  actions groupées par `raisonHorsEtat` (AtelierEditeur) ; un PATCH `{etat_code}` seul
  sur une partie sans carte est refusé (409 `carte_absente`). Toute fonctionnalité
  ajoutée à un atelier atomique se vérifie dans les six (inventaire v0.56.3).
- **Cache des rendus PDF** (v0.56.2) : `data/cache_rendus/<clé>.pdf|.log`, clé =
  `compilateur_pdf.hash_tex` (sha256 du `.tex` + empreinte des `.sty`/`.dtx` de
  `appli/paquet` et `reference/paquet`) ; toute nouvelle route de compilation passe
  `ignorer_cache=sans_cache_demande(request.args)` à `compiler_atome`
  (`services/cache_rendus.py`).
- **Planches de cartes** (v0.29.0, rétabli v0.56.1) : le verso est le miroir gauche-droite
  du recto ligne par ligne (`render_carte_centralise._miroir_horizontal_verso`) ;
  `\seqCartePlanche` ne réordonne rien (seul le récap est mis en miroir côté LaTeX).
  Protégé par `tests/test_v0_56_1_verso_miroir_planches.py`.

- **Codes de séquences** (v0.57.0) : reconnaître, valider, chercher, afficher ou trier
  un code de séquence par `services/codes_sequence.py` (A1…F9, S…, M…, X…), jamais par
  une expression `S\d…` écrite à la main ; titre « Séquence … » par `libelle_numero` ;
  un lot ou un référentiel de 6e passe par `outils/correspondance_codes_2027.json`
  (`import_lot6e.normaliser_codes`) ; une base de cycle aux codes mêlés est refusée.
  Depuis la migration (v0.58.0), les tables vivantes sont en codes A1 ; les instantanés
  figés, les publications et les référentiels externes gardent leurs codes S… : ne jamais
  les recoder. Les champs de contenu (variables xint, images) gardent l'ancien nom ; seule
  la colonne `fichier` suit les `.tex`. Une nouvelle écriture « en masse » de codes passe
  par un outil à journal sur le modèle de `outils/migrer_themes_codes_2027.py`.
  Un contenu vivant (atome, livret, carte) se rend d'après les tables vivantes
  (`sequences_du_cycle`, `themes`), jamais d'après les instantanés seuls (v0.58.1,
  `tests/test_v0_58_1_couleur_atomes.py`).
  Le scanner résout les titres d'après les tables vivantes, CSV de départ en repli
  (rattachés au code vivant seulement à nom de séquence égal), et n'ajoute que les
  nouveaux atomes : il ne réécrit jamais les notions et méthodes existantes ni ne crée de
  séquence absente du cycle (v0.58.2, `tests/test_v0_58_2_scanner_apres_migration.py`).

- **Lots hors 6e** (v0.59.0) : l'import d'un niveau du cycle 4 exige l'archivage de sa
  structure de 2025 (`archivages_structure`) et n'écrit jamais dans les thèmes ni les
  séquences du cycle ; les archives de structure gardent identifiants et `fichier` ; un
  référentiel figé d'un niveau archivé ne se déverrouille ni ne se recompile
  (`tests/test_v0_59_0_ref4e_fiches.py`).

- **Cartes au modèle Fiches** (v0.59.1) : avec l'option cartes, récap et planches suivent
  les rattachements `objectif_cartes` du principal (jamais `cartes_automatisme.sequence`,
  qui désigne en 4e archivée les cartes de 2025) ; sans l'option, catalogue Fiches
  inchangé ; le lot fait foi pour les rattachements des cartes qu'il cite
  (`tests/test_v0_59_1_cartes_fiches.py`).

- **Vue d'ensemble et encarts** (v0.59.2) : la vue d'ensemble est commune à tous les
  catalogues (ordre 0) et ne compte jamais pour décider d'initialiser les documents d'un
  modèle ; `nb_seances_R_AE` d'un instantané externe ou d'une Mnn = somme des objectifs (ne
  jamais l'ajouter) ; un lot qui porte `encarts` fait foi pour sa séquence, sans clé rien ne
  bouge ; un livret sans encart garde le même `.tex` ; tout `mtime` écrit par un outil est en
  UTC (`tests/test_v0_59_2_vue_encarts.py`).

- **Multisélection des séquences** (v0.59.3) : aucune copie du code de sélection
  d'AtelierEditeur (crochets seulement) ; chaque changement d'état passe par la route
  unitaire ; un référentiel verrouillé ne change jamais quand on repasse ses séquences en
  cours ; l'avertissement cite les référentiels validés et verrouillés touchés
  (`tests/test_v0_59_3_multiselection_sequences.py`,
  `tests_js/v0_59_3_multiselection_sequences.test.js`).

- **Tableaux de conversion** (v0.53.3) : toujours `\seqTableauConversionSix` du
  module (jamais de `tabular` écrit à la main dans un lot) ; une ligne d'exercice
  à remplir est étoilée (réponse). Les durées n'ont pas de tableau (on compte par 60).

## Dettes restantes (mineures)

- Installation neuve : `param_niveaux` amorce la table `cycles` avant
  l'auto-import des cycles, qui croit alors C03/C04 déjà importés (thèmes et
  séquences du cycle restent vides ; repli CSV dans les modèles). Constaté
  en v0.52.0, sans effet sur une base existante ; non corrigé.
- v0.52.1 : `v2_lecture` joint `sequences_du_cycle` sur le seul code : depuis
  v0.52.0 (S01…S10 en C03 et C04), le livret du cycle 4 d'un niveau N09 prend
  le nom de la séquence du cycle 4 (le livret 6e lit le cycle du niveau).
  Non corrigé pour ne rien changer au cycle 4.
- v0.52.0 : les précédences du cycle 4 vers N09/Snn (anciens codes) ne sont
  pas modifiées par l'import ; l'outil les liste, à revoir dans l'atelier.
- v0.52.2 : les liens objectif ↔ EV/TP/AC/AT ne se voient pas dans
  l'assemblage (posés par l'import, ou par l'API `objectif_exos`) ;
  évaluation de l'import repérée par son titre (la renommer puis relancer
  l'import en créerait une seconde).
- Antérieur (constaté en v0.52.2) : l'aperçu d'un exercice **sans corrigé**
  dans l'atelier d'exercices s'arrête sur « Corriges/cNeM.tex not found ».
  Réglé pour la 6e en v0.52.3 (rendu 6e) ; reste vrai au cycle 4.
- v0.52.3 : notions, méthodes et fiches de 6e gardent le rendu d'atome du
  cycle 4 ; plan de travail 6e sans référence du manuel, pages du livret ni
  déroulé des activités (aucune donnée en base).

- `services/tableau_bord.py` (`_NIVEAU_LABEL`) et
  `services/latex_rendu_atome.py` ont encore leurs propres libellés de niveaux
  (formes différentes : « 4ème », « 4e », « Quatrième ») ; à rapprocher de
  `param_niveaux` à l'occasion.
- `tests/test_paquet_parseur.py::TestIntegration` (5) : cherche le paquet dans
  `../reference/paquet` ; ignoré sur un clone GitHub (seul `appli/` y est).

## Points d'attention récurrents

- Bien vérifier le zip reçu : plusieurs fois une version obsolète a été envoyée
  (vérifier la présence des derniers `doc/redemarrage_*.md`).
- Après chaque str_replace, vérifier le code de sortie ET l'absence de message
  d'erreur (des coquilles JS/py ont été introduites puis corrigées).
