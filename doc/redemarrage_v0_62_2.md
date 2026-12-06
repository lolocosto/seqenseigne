# Redémarrage v0.62.2 — objectifs traités en mise en route, seconde partie (documents, publication 1.9, « méthode = objectif »)

Delta par rapport à 944ee93 (origin/main = v0.62.1 déployée et poussée). Brief :
`col4/BRIEF_V0622.md` ; décisions de Laurent du 6 décembre
(`col4/progressions/DECISIONS_PROGRESSIONS.md`) : 15 h 25 (sortir les objectifs traités en MER
des exercices, fiches de cours, TP et évaluations sommatives de leur séquence), 16 h 47 (un seul
référentiel, qui coche ses objectifs en MER ; catégorie MER = série MR ; « fiche de cours »
partout), 16 h 49 (« méthode = objectif » ; anciens référentiels Notions/Méthodes non touchés).
Analyse : `col4/mer/CADRAGE_OBJECTIFS_MER.md` § 2.3, réponses par défaut des questions 4 à 7
(barème ramené à 20 par proportion, 10 min par objectif restant, avertissement pour les TP /
activités touchant en partie un objectif en MER). **Paquet LaTeX inchangé**
(`seqenseigne-style6e` v0.16). **Base** : deux tables vides d'atelier (`objectif_methodes_reprises`,
`referentiel_objectifs_mer_maj`) créées au démarrage, deux tables côté classe (`referentiel_objectifs_mer_publies`,
`referentiel_tests_courts_publies`) ; aucune donnée existante ne change tant que l'outil
`methodes_vers_fiches.py` n'est pas appliqué. **Format d'échange 1.9** (blocs facultatifs :
absents, document et empreinte inchangés).

## Ce que Laurent (et ses collègues) peuvent faire de plus

- Compiler les documents d'un référentiel qui coche des objectifs « traités en MER » : ces
  objectifs **sortent** du livret de séquence, des corrigés, des fiches de cours, du plan de
  travail, des évaluations (version allégée, barème sur 20) et des TP / AC / AT qui ne
  portent que sur eux ; une partie toute en MER disparaît (carte mentale comprise).
- Publier, dans « Documents à publier », le **document de MER** : pour chaque objectif traité
  en MER, sa fiche de cours, ses exercices de séance et son test court (sujets A, B).
- Choisir le mode « progression de mise en route » **sans référentiel de MER séparé** (la MER,
  ce sont les objectifs cochés).
- Publier en **1.9** (objectifs en MER, tests courts par objectif) et l'importer côté classe.
- Reprendre les **méthodes** dans les fiches de cours (outil, essai à blanc puis `--apply`) ;
  voir dans l'atelier Objectif les méthodes reprises ; les livrets « Notions et méthodes » des
  référentiels 2027-2028 et suivants impriment les fiches de cours à la place des méthodes.
- Sans objectif en MER (référentiels Leitner de Laurent, tous ceux d'avant) : **rien ne
  change** (banc « mêmes sorties » : identiques au caractère près).

## Décisions

### Filtrage des documents (`services/filtrage_mer.py`)

- **FM1 Qui filtre** — chaque document compilé pour un référentiel reçoit `referentiel_id` dans
  sa cible ; `objectifs_exclus(conn, ref_id)` = objectifs traités en MER par ce référentiel
  (présents dans l'atelier). Sans référentiel (rendu d'un atome, « Tout compiler » d'une
  séquence) ou sans objectif en MER : ensemble vide, **document d'avant au caractère près**.
- **FM2 Livret, corrigés, fiches de cours** — la section d'un objectif en MER disparaît
  (bandeau, ligne du tableau de suivi, activités d'introduction, fiche de cours, exercices
  EN/AP/EX et remédiations, encarts de l'objectif). Un exercice relié aussi à un objectif
  restant reste, sous le premier objectif restant (règle L4) ; une activité d'introduction de
  l'objectif aussi rattachée à la partie ne « remonte » pas en tête de partie. Une partie dont
  tous les objectifs (hors « Cours ») sont en MER disparaît entière (activités et fiches de
  partie, carte mentale, encarts de partie). Une séquence qui n'a plus d'objectif n'est plus
  une cible (fiches de cours, cartes mentales : seulement s'il en reste).
- **FM3 Plan de travail** — lu sur le livret filtré (mêmes numéros) ; durée = séances des
  objectifs restants + séances de révision des parties restantes ; TP/AC/AT placés après le
  dernier objectif restant qu'ils touchent ; évaluations allégées, évaluation toute en MER
  retirée ; pas de cartes d'automatisme (FM7).
- **FM4 Évaluations allégées** (sujets A, B, C ; document « Évaluations », plan de travail,
  publication) — exercices des objectifs en MER retirés, colonnes de ces objectifs retirées ;
  **barème ramené à 20 par proportion** (points de chaque exercice × 20 / total restant, au
  demi-point, reste réparti au plus grand reste : total exactement 20) ; **bonus inchangé** ;
  **durée = 10 min par objectif restant** (une durée réglée vaut pour l'évaluation entière).
  Évaluation dont tous les objectifs sont en MER : plus une cible. Un **test court** (QCM,
  1 point par question) perd seulement ses questions des objectifs en MER (points, durée
  inchangés).
- **FM5 TP, activités complémentaires, séances d'atelier** — retirés seulement si **tous**
  leurs objectifs sont en MER ; s'ils n'en touchent qu'une partie, gardés, avec un
  **avertissement** à la validation (non bloquant : clé `avertissements` de l'éligibilité,
  affichée dans l'éditeur du référentiel).
- **FM6 Cartes mentales** — retirée avec sa partie ; partie en partie en MER : gardée, avec
  avertissement.
- **FM7 Cartes d'automatisme** — un référentiel qui traite des objectifs en MER n'a plus de
  cible pour le récap, les planches, les planches par partie et les tests courts de cartes ;
  bloc `cartes` vide (les cartes ne servent qu'avec Leitner, décision du 6 décembre).
- **FM8 Vue d'ensemble** (V7) — objectif marqué « (MER) », ses séances entre parenthèses ne
  comptent plus ; partie toute en MER : « (traitée en mise en route) », 0 séance ; ligne
  « Objectifs en MER » dans l'en-tête.

### Document de MER (`services/objectifs_mer.py`, OM8)

Trois types nouveaux (clés G3), ajoutés **en fin du catalogue** d'un principal au modèle Fiches
**seulement quand il coche des objectifs en MER** (lignes posées au premier affichage d'un
référentiel modifiable, comme les types de l'option cartes) : « Mise en route — fiches de
cours » (`objectifs_mer_fiches_6e`, élève à compléter / complète), « — exercices de séance »
(`objectifs_mer_seances_6e`, 2, 3 ou 4 par A4, OM6), « — tests courts »
(`objectifs_mer_tests_courts_6e`, sujet A, B ou « A et B » : une cible par sujet). Une cible par
objectif qui a ce qu'il faut (« N11/A1/A1-03 »), rattachée à sa **partie** (publication,
documents de la partie côté classe) ; noms de fichiers au niveau réel
(`objectifs_mer_fiches_4e__N11__A1__A1-03.pdf`).

### Mode de mise en route (`services/mise_en_route_referentiel.py`, D18e)

Un principal qui coche des objectifs en MER peut être en mode « progression de mise en
route » **sans référentiel de MER** (`mer` vide ; publication `{"mode": "progression"}`). Dans un
autre mode (cartes, aucune, non renseigné), sa validation le signale (« objectifs traités en
MER : mode de mise en route « progression de mise en route » attendu »).

### Publication 1.9 (`services/donnees_progression.py`, E6, E7 ; `services/format_referentiel.py`)

- **E6** Blocs facultatifs `objectifs_mer` (`{objectif, partie, nb_seances, test_court}`) et
  `tests_courts_objectifs` (`{objectif, evaluation}`, tout test court rattaché à un objectif du
  document) ; absents quand vides : version (1.8 au plus) et empreinte inchangées.
  `partie.nb_seances` sans les objectifs en MER (0 pour une partie toute en MER) ; la
  validation contrôle cette somme d'après `objectifs_mer`. Schéma `schemas/referentiel-1.json`
  mis à jour ; documentation : `doc/format_referentiel.md` (« Objectifs traités en mise en
  route (1.9) »).
- **E7** Bloc `evaluations` : évaluation allégée (objectifs restants, 10 min par objectif) ;
  évaluation toute en MER absente, **sauf le test court d'un objectif en MER**.
- Côté classe : tables `referentiel_objectifs_mer_publies`, `referentiel_tests_courts_publies`
  (classées « classe » dans `services/repartition.py`), rapport d'import, lecture
  (`donnees_progression` : `objectifs_mer`, `tests_courts_objectifs`). Une appli de classe 1.8
  refuse un document 1.9 avec un message clair (rien importé) : **déployer la v0.62.2 côté
  classe avant de publier en 1.9**.
- « Compléter la publication » d'un référentiel figé : les cinq blocs (la version devient 1.9
  si un bloc 1.9 est ajouté).

### « Méthode = objectif » (`services/methodes_fiches.py`, `outils/methodes_vers_fiches.py`)

Constat de l'audit : les 157 atomes Méthode du cycle 4 sont tous dans les séquences
d'**archive** Xnn (structure de 2025), reliés aux objectifs de l'archive ; les objectifs
2027-2028 (A1…E1) n'ont aucune méthode liée et ont **déjà leur fiche de cours, rédigée à partir
de ces méthodes** par les lots (inventaires de l'étape 3). La correspondance ne pouvait donc
pas venir de `objectifs.methode_id` (prévu en v0.62.1) : elle vient des inventaires.

- **MF1 Portée** — référentiels 2027-2028 et suivants (année de la version, ou année d'un
  externe) ; les autres lisent les méthodes comme avant (PDF figés compris).
- **MF2 Correspondance** — `outils/methodes_objectifs_2027.json` (extrait des inventaires de
  l'étape 3 de la 4e, de la 5e et de la 3e : 159 objectifs, 145 citations, codes d'archive
  « N11/X03/M1 » ; A1 ← S03 → X03).
- **MF3 Méthode évidente** — citée par un seul objectif : reprise ; par plusieurs : **à
  trancher par Laurent** (rapport ; trancher = `"principale": true` sur la citation retenue
  dans le fichier JSON) ; jamais citée : signalée. Base d'essai : 109 reprises, 17 à trancher,
  31 sans objectif, 0 introuvable.
- **MF4 Sans perte** — lien enregistré (`objectif_methodes_reprises`) ; **aucune fiche
  existante n'est modifiée** (action « déjà rédigée dans la fiche de cours ») ; un objectif
  sans fiche de cours en reçoit une, en cours, faite du corps de la ou des méthodes (« fiche
  créée ») ; les méthodes restent intactes. Idempotent ; essai à blanc sans aucune écriture.
- **MF5 Livrets « Notions et méthodes » 2027+** — livret de cours et livret de séquence du
  modèle « Notions et méthodes » : « Savoir-faire » = fiches de cours (version complète) des
  objectifs ; livret de cours sans les séquences d'archive ; titres des « méthodes » publiés
  = titres des fiches de cours. Référentiel d'avant 2027-2028, ou sans référentiel : inchangé.
- **MF6 Atelier Objectif** — « Méthodes reprises (pour mémoire) », à côté de l'ancienne méthode
  liée.

## Écrans

- **Atelier Référentiel › un référentiel** : avertissements (objectifs traités en MER) sous les
  raisons de l'éligibilité ; « Documents à publier » : trois documents « Mise en route — … »
  en fin de liste quand des objectifs sont cochés.
- **Ateliers › Séquence › Objectif** : « Méthodes reprises (pour mémoire) ».

## Vérifications

- Banc « mêmes sorties » v0.62.1 → v0.62.2 (`livraison_v0622/scripts/banc.sh`) : base d'essai du
  1er décembre, **8 176 sorties identiques sur 8 176** ; base du 17 novembre, **5 751 sur
  5 751** ; une sortie en plus (instantané vide `referentiel_objectifs_mer_maj`). Même base
  après `methodes_vers_fiches.py --apply` (109 reprises ; 41 sur la base du 17 novembre) :
  **identiques** (aucune fiche modifiée).
- Base d'essai, 2027_N11 avec A1-03, A2-12, A2-13 cochés : livrets, plans, évaluations (EV01
  allégée sur 20, EV04 retirée), vue d'ensemble, fiche de MER compilés avec pdflatex sans
  erreur (hors images absentes de la copie).
- Tests : `tests/test_v0_62_2_objectifs_mer_documents.py` (37), `tests/test_v0_62_2_methodes_fiches.py`
  (12), `tests_js/v0_62_2_methodes_reprises.test.js` (5) ; pytest complet **5 363 réussis**,
  8 ignorés, 0 échec (v0.62.1 : 5 314) ; vitest **480 réussis**. Tests d'avant ajustés pour
  les changements voulus : OM4 (mode « progression » posé), mapping de péremption (3 types),
  version « trop récente » (1.10), référentiel R11B des tests golden « Notions et méthodes »
  (version 2026b : référentiel d'avant 2027-2028).
- Péremption (OM9) : cocher ou décocher « traité en MER » périme les documents compilés du
  référentiel (table `referentiel_objectifs_mer_maj`, atelier).

## Commandes (Windows, depuis `appli\`)

0. Appli fermée : sauvegarder `data_atelier\seqenseigne.db`, dézipper à la racine, démarrer
   l'appli une fois (tables vides ajoutées), la fermer. **Côté classe aussi** (format 1.9).
1. Méthodes → fiches de cours, essai à blanc :
   `..\outils\python\python.exe .\outils\methodes_vers_fiches.py`
2. Trancher au besoin dans `outils\methodes_objectifs_2027.json` (`"principale": true`), puis :
   `..\outils\python\python.exe .\outils\methodes_vers_fiches.py --apply`
3. Référentiel de l'équipe : cocher « traité en MER », mode « progression de mise en route »
   (sans référentiel de MER), compiler « Documents à publier » (documents « Mise en route — … »
   compris), publier.
