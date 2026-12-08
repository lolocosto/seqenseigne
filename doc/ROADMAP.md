# Roadmap seqenseigne — chantiers en attente

Ce fichier suit les chantiers ouverts, mis en pause ou planifiés. Il complète
les notes `redemarrage_vX.md` (qui documentent chaque livraison faite).

## Chantiers planifiés — ordre décidé (25 novembre 2026)

1. **v0.61.1 (restes rapides)** — livrée (`doc/redemarrage_v0_61_1.md`) : sujet C de
   rattrapage, durée sur chaque sujet, planches par partie, tests courts hors du document
   « Évaluations », mode de mise en route dans l'éditeur externe, encarts dans la Recherche
   et le rendu par lot, cartes réactivées (`cartes_reactivees`).
2. **Référentiel de 3e** (nouveau programme, même méthode que la 4e et la 5e) — v0.61.2
   (`doc/redemarrage_v0_61_2.md`) : import des lots de 3e (`import_lot6e.py --niveau
   N12`), archivage de N12 vérifié, « 3e — 2028-2029 — Principal » créable (année jusqu'à
   deux ans d'avance). **Ordre d'import : lots de 6e, 5e et 4e d'abord (importés et
   validés), puis ceux de 3e** : les lots de 3e réactivent 99 cartes de 6e, 5e et 4e, qui
   doivent exister en base (sinon anomalie, entrée ignorée) et être validées pour entrer
   dans les rituels.
   v0.61.3 (`doc/redemarrage_v0_61_3.md`) : séances par semaine selon le niveau (6e : 4) et
   semaines de l'année (3e : 28) en un seul endroit (`services/rythme_niveau.py`) ;
   « Actualiser les séances » d'un référentiel figé (4e 2027-2028, puis 6e après l'import
   des lots de 6e à séances).
3. **Suivi de classe (progressions)** — cadrage `col4/progressions/CADRAGE_PROGRESSIONS.md`
   (3 décembre) et décisions du 6 décembre (`col4/progressions/DECISIONS_PROGRESSIONS.md`,
   qui priment) ; découpage v0.62.0 à v0.62.10 (renuméroté le 6 décembre au soir, puis le 8 décembre : v0.62.4 = masquer ce qui est archivé, demande de Laurent avant le suivi de classe). **v0.62.0 livrée** (format d'échange 1.8 :
   évaluations, cartes, dépendances ; dépendances entre parties dans l'atelier ; lecture
   côté classe) : voir « Progressions : rituels et séances d'évaluation » plus bas.
4. **Objectifs traités en mise en route** (décisions du 6 décembre, 15 h 25, 16 h 47 et
   16 h 49 ; passe **avant** la progression en semaines) — **v0.62.1 et v0.62.2 livrées**
   (`doc/redemarrage_v0_62_1.md`, `doc/redemarrage_v0_62_2.md` : filtrage des documents,
   document de MER, publication 1.9, « méthode = objectif ») ; **v0.62.3 livrée — modèle
   unique** (décisions du 6 décembre, 22 h 40 – 22 h 43 ; `doc/redemarrage_v0_62_3.md` : un
   référentiel par niveau, mode de mise en route aucune / cartes / objectifs en MER, fin du
   couple principal / MER, conversion des mises en route de 6e, F1 « Grandeurs et
   mesures ») ; **v0.62.4 livrée** (`doc/redemarrage_v0_62_4.md`) : préférence « Masquer ce
   qui est archivé » (demande du 8 décembre, avant le suivi de classe) ; **suite :
   progressions en semaines (v0.62.5)**, avec le calendrier des
   objectifs en MER : voir « Progressions :
   rituels et séances d'évaluation » et « Objectifs traités en mise en route (modèle à un
   seul référentiel) » plus bas.

## En pause — à reprendre

### Import des données historiques (classe par classe)

**Déjà importé** : 4e3 2021-22 (N11_v2021, v0.19.1.5), 5e2 2021-22 (N10_v2021,
v0.19.1.7), 5e2 2022-23 (N10_v2022, v0.19.1.9), 3e3 2022-23 (N12_v2022,
v0.19.1.10), 5e1 2023-24 (N10_v2023, v0.19.1.13).

**Vérifié / consolidé** : audit d'alignement + livrets (`verifier_referentiels`,
v0.19.1.8/.11) ; cohérence des états `verrouille → utilise`
(`coherence_etats_referentiels`, v0.19.1.12).

**À REPRENDRE ET FINIR — 4e3 2023-24 (N11_v2023)** : chantier interrompu. La
structure FIGÉE des objectifs de `N11_v2023` en base est **désynchronisée des
livrets PDF 2023-24** (numérotation et nombre d'objectifs différents sur ~12/14
séquences). Cause probable : déverrouillage manuel ayant re-lié la structure
figée au modèle vivant 2025. Rappel : deux structures parallèles indépendantes
(vivante en construction / figée verrouillée-utilisée) ; ici seule la figée de
`N11_v2023` est concernée. Décision en attente : restaurer depuis les PDF
(lourd + re-mapping du suivi élève, risqué) OU laisser tel quel et ne traiter
que parties/dates/séances/état. S07/S13 sans livret. **Rien codé pour cette
classe** — laissé en l'état sur décision de l'auteur.

**Livraison « modèle plan de travail par séquence »** (identifiée) : pour copier
les plans PDF par séquence/partie dans les référentiels figés, il faut un type
de document « plan par séquence » puis étendre `verifier_referentiels.py`.

Classes jumelles (4e4/4e6, 3e8/5e4) : inutiles (progressions partagées).

## Planifié / en cours — Progressions « à la séance »

Mises en route + automatismes (Leitner). Voir
`doc/cadrage_mises_en_route_automatismes.md`. Prioritaire.

La saisie de l'emploi du temps de l'enseignant s'est imposée comme socle : le
nombre de séances/semaine ne suffit pas, il faut connaître les créneaux réels.
Découpage réel des livraisons :

- **Livraison 1 (v0.19.1.15)** : modèle & préférences (rythme A/B par classe +
  types de mise en route extensibles). **Faite.**
- **Livraison 2 (v0.19.1.16)** : grille horaire par établissement (créneaux
  M1..M4 / S1..S4, défauts Hautes Ourmes). **Faite.**
- **Livraison 3 (v0.19.1.17)** : EDT de l'enseignant (`edt_creneaux` : quels
  créneaux M1..S4, quel jour, semaine A/B/AB, `usage`), comptage séances/semaine
  dérivé. **Faite.**
- **Livraison 4 (v0.19.1.18)** : projection séance→date+heure (EDT × calendrier
  vacances/fériés). **Faite.** Fonction pure `projection_seances.projeter` +
  route `/api/classes/<id>/projection`. Borne basse systématique au 1er
  septembre (les données officielles ne contiennent jamais les vacances d'été
  de début d'année scolaire). L'API remonte `vacances_absentes` +
  `avertissements` ; **l'affichage de cette alerte dans l'UI reste à faire**
  (quand l'interface des progressions sera construite).
- **Livraison 5 (v0.19.1.19)** : règle d'affectation des mises en route /
  automatismes aux séances. **Faite.** Deux modes par classe/année :
  `par_seance` (affectation case par case de l'EDT, défaut neutre = tout
  `aucun`) et `par_repartition` (motif cyclique). Valeurs : `automatisme`
  (→ L7), `progression` (→ L6), `aucun` (réservées), ou `mer:<id>` (étiquette
  personnalisée pointant un `preferences_items type_mise_en_route`, contenu géré
  hors logiciel). Exceptions ponctuelles (dates → `aucun`, ex. évaluation).
  Fonction pure `affectation.affecter` + endpoint composé
  `/api/classes/<id>/planning-affecte` (projection + affectation). La projection
  L4 expose désormais `edt_creneau_id` par séance.
- Livraison 6 : progression de séquences de mise en route (nb de séances fixe).
- Livraison 7 : ordonnancement Leitner (enveloppes à réviser par séance d'auto).
- Puis : UI intuitive (une fois le modèle stabilisé).
- Ultérieur : convergence vers le référentiel (verrouillage/utilisation).

### Cadré mais non codé (à traiter plus tard)

- **Archivage EDT + grille horaire des années passées** (décision Qc, L3) : la
  cohérence est garantie sur l'année courante ; pour les années passées, prévoir
  un mécanisme qui fige l'EDT **avec** la grille horaire, embarqué avec la
  progression (sur le modèle des référentiels millésimés). Non implémenté.
- **Traitement fin des groupes** (L3) : les 3ᵉ ont des heures en demi-classe
  (`usage` demi_classe_A/_B, groupe_option, groupe_horaire_ordinaire) — à terme
  une même séance répétée pour 2 groupes doit compter **une seule fois** dans
  les progressions. Il y a différentes raisons d'avoir des groupes, à ne pas
  toutes traiter pareil. Pour l'instant, seul `usage='classe_entiere'` est
  compté ; les autres usages sont saisis/affichés mais non comptés.

## Cœur v0.19.1 (non terminé)

- Drag-drop parties → calendrier (transport typé seqniv).
- Changement de référentiel support d'une progression (purge créneaux,
  confirmation, restreint à `en_cours`, rétrogradation de l'ancien référentiel).

## Décalages de progression (v0.21.4+)

- **Résorption des débordements** (à cadrer) : quand les décalages par classe
  repoussent la progression au-delà de la fin de l'année scolaire, proposer des
  stratégies : supprimer un décalage, réorganiser la progression, ou retirer une
  séquence « moins importante ». Pour l'instant on affiche le débordement sans
  le résorber.
- **Option 2 (plan B)** : si l'option 3 (progression commune + décalages par
  classe dérivés) rencontre des blocages, basculer vers « progression théorique
  commune + progression réalisée par classe ». Le modèle de décalages actuel
  peut servir de base à cette bascule.
- **v0.21.5** : vue « progression annuelle réalisée » par classe (sélecteur de
  classe → décalages appliqués) + bouton « décaler pour cette classe » depuis
  une indisponibilité de portée « classes ».

## Mises en route — automatismes (v0.22.x) et suite

- **Filtrage de la liste des classes** (année / établissement / niveau) : la
  liste peut devenir longue (plusieurs années × niveaux × classes). À traiter
  dans sa propre version (candidat : avec les correctifs UX / v0.23.x). Sans
  rapport direct avec les MER.
- **Tableau de bord hebdomadaire** : vue synthétique du contenu de chaque séance
  de la semaine (automatismes : enveloppes à réviser ; progression : séquence en
  cours), en un coup d'œil. À cadrer.
- **Panachage automatismes / progression** : sélectionner sur l'EdT quelles
  séances sont « automatisme » et lesquelles sont « progression » (mode
  `panache`). À planifier (dépend de l'affectation des séances).
- **Progression de séquences de mise en route** (mode `progression`) : v0.24.x.

## Chantier UX — réorganisation du Suivi annuel (à cadrer quand le périmètre sera stable)

Observation (usage réel) : le Suivi annuel mêle trois natures de choses :
- **enseignant** : EdT, indisponibilités de l'enseignant ;
- **planification théorique par niveau** : progressions de MER, progression
  principale ;
- **suivi réel par classe** : indisponibilités de classe, plannings réels (MER,
  progression), suivi des évaluations.

Une réorganisation de l'UI selon ces axes est envisageable, MAIS à ne mener
qu'une fois le périmètre fonctionnel stabilisé (après le panachage, en usage
réel sur une année) : la bonne structure émergera de l'usage, pas de la théorie.
En attendant, on ajoute les fonctionnalités là où c'est cohérent localement,
sans grande réorganisation.

## SEGPA (à cadrer)

Les classes SEGPA suivent des programmes différents des classes ordinaires.
Comme référentiels et progressions diffèrent, elles doivent être traitées comme
des **niveaux distincts** (pas comme des classes d'un niveau ordinaire). À
prendre en compte dans la gestion des niveaux quand le besoin se présentera
(remarque de l'utilisateur, chantier panachage v0.28).

## v0.29 — Bug impression recto-verso des cartes d'automatismes

En recto-verso paysage avec retournement sur le bord court, l'ordre des rectos
est inversé par rapport aux versos : chaque verso ne tombe pas derrière son
recto. À corriger dans la génération LaTeX des planches d'atomes/cartes
(ordre/miroir des pages verso, ou option d'imposition). Signalé après impression
réelle de la séquence S03.

## v0.35+ — Homogénéisation des sélecteurs (étape B)

- B1 (v0.35.0, FAIT) : Gestion ralliée au pool partagé (filtres en dur retirés).
- B2 (v0.36, à faire) : unifier la Conception (sequence/cycle dynamiques).

### Détail initial :

Objectif : un moteur de sélecteurs unique et homogène (présentation + code) entre
Suivi, Planification et Conception. Aujourd'hui : 3 mécanismes parallèles —
`suiviRenderSelecteurs` (pool de labels, Suivi/Planif), `atelRenderSelecteursPortee`
(crée les selects en JS, Conception), et filtres codés en dur dans la Gestion.
À faire : fusionner en un seul moteur déclaratif, retirer les filtres en dur de
la Gestion (les brancher sur le pool partagé). L'étape A (v0.34) a déjà rendu le
Suivi cohérent avec la Planification (mêmes sélecteurs etab/niveau/classe).

## Plans de classe — suites notées pendant le chantier v0.37–v0.40

- v0.40.0 (livrée) : sexe à l'import élèves, aléatoire mixte, places AESH.
- Modéliser les élèves accompagnés par un AESH (placement automatique du
  binôme) si le besoin se confirme.
- Plans de classe pour les **demi-groupes et groupes** (aujourd'hui seuls les
  cours en classe entière ouvrent un plan) ; suppose de modéliser
  l'appartenance des élèves aux groupes.
- **Préférence** « statut par défaut d'un élève placé » (libre / imposé) :
  certains collègues imposent tout le plan.
- Remplacements ponctuels (classe d'un collègue, autre salle).
- Classe flexible : îlots à destination, places surnuméraires, ressources
  (casques, culbutos, pédaliers) attribuées à l'élève.
- Usage au doigt (tablette, responsive) pour le suivi en séance.

## Réorganisation de la navigation (à cadrer)

- Créer un onglet principal **Configuration** regroupant la partie Gestion
  du Suivi (Classe, Établissement) et l'actuel onglet Administration.

## Suivi en séance (chantier ouvert oct. 2026)

Découpage validé : v0.42 navigation (Paramétrage, Système ; Suivi › Début de
séance, Observation, Compétences) ; v0.43 Début de séance (séance en cours,
mise en route affichée, absences) ; v0.44 documents (prévus et ponctuels —
administratifs, sorties —, remise, rattrapage des absents, reste dû) ;
v0.45 observables par niveau (communs ou individuels, périodes, exceptions
masquer/attribuer) ; v0.46 observation sur le plan de classe ; v0.47 retours
attendus et travail à faire (fait / rendu).

Notés pour plus tard :
- Signaler facilement que le prévu d'une séance a été chamboulé (MER non
  faite, séance raccourcie…) et replanifier en conséquence.
- Raccourci « séance en cours » depuis le tableau de bord.
- Processus complet de conservation / purge des données en fin d'année
  scolaire (absences, observations, sanctions : données de mineurs).
- Application tablette pour l'enseignant (saisie en classe au doigt).
- Séances hors cours en classe entière (demi-groupes, remplacements).
- Documents associés à la progression de MER (câblage de l'association,
  puis distribution en début de séance comme les documents principaux).

## Mode d'emploi et conduite assistée (à cadrer après le suivi en séance)

- Mode d'emploi rédigé, en partie intégré aux écrans : infobulles, accès
  direct aux rubriques d'aide de l'écran et aux rubriques connexes.
- Deux modes :
  - **conduite assistée** : l'appli propose les actions selon le moment de
    l'année (rentrée → construction des progressions ; début de séquence →
    distribution des documents ; début de séance → appel ; fin de période →
    préparation du conseil de classe…) et pour la conception des
    référentiels ;
  - **expert** : tout en manuel (fonctionnement actuel).
- Suppose de modéliser le calendrier de l'année (périodes, conseils de
  classe).
- Les **types explicites des documents** (v0.48.3, v0.48.5) servent de
  déterminant : savoir ce qu'on fait de chaque document dans la progression
  (distribuer, faire faire, évaluer) sans le deviner d'après son nom ; avec
  les thèmes, envisager de **proposer une progression** (spiralée, par
  exemple).

## Séparation en deux outils (v0.51, en cours)

Appli locale « atelier » (conception de tous les référentiels, LaTeX) et appli
en ligne « classe » (suivi, sans LaTeX), un seul code, trois profils.
- v0.51.0 : profils complet / atelier / classe (fait).
- v0.51.1 : format JSON des référentiels (schéma versionné, documenté) — base
  de la future API (fait).
- v0.51.2 : paquet de publication (JSON + PDF compilés + fichiers externes,
  empreintes, rapport) ; tuile « Publication » au tableau de bord atelier
  (fait).
- Passe « durées » (validée, en partie faite) : la durée d'une partie est la
  somme des séances de ses objectifs. Faits : export (v0.51.2), éditeur des
  référentiels externes et MER — durée calculée, en lecture seule (v0.51.4).
  Reste : figeage des internes, progression principale et Progression de
  MER en semaines (semaines = séances ÷ séances par semaine du niveau).
- v0.51.4 : atelier — codes de séquence recalculés tant que le référentiel
  est en conception ; documents déplaçables ; durée de partie calculée (fait).
- v0.51.5 : thèmes dans l'éditeur des référentiels externes et MER
  (codes A, B… en conception, couleur, séquences regroupées par thème,
  alerte « sans thème ») (fait).
- v0.51.6 : structures modèles (fait ; cadrage validé : modèles du même type
  seulement — principal ↔ principal, MER ↔ MER — plus le programme du cycle
  pour les principaux ; programme du cycle = une partie par séquence, 0
  séance, ou les parties de l'atelier de conception quand elles existent ;
  documents jamais copiés ; détection de doublon : un nouveau référentiel
  identique à un existant est signalé — pour reconduire, la progression de
  l'année suivante se base sur le même référentiel). Demande initiale : proposer les structures connues du niveau (thèmes → séquences
  → parties → objectifs, arbre dépliable) ; en choisir une préremplit le
  référentiel, ensuite utilisable tel quel (ajout des documents) ou modifié
  (réordonner, ajouter, supprimer à tous les niveaux) ; ou partir de vide en
  définissant tout, **thèmes compris** (absents aujourd'hui des référentiels
  externes). Objectif : la structure complète dans le JSON publié, pour le
  suivi et la création des progressions.
- v0.51.3 : import côté classe (structure en lecture seule, rapport des
  changements, documents orphelins signalés) (fait).
- Retour d'usage classe → atelier (validé, v0.51.8) : référentiel utilisé,
  date de début du premier créneau de chaque séquence planifiée, parties de
  MER posées — sans donnée d'élève, ni classe, ni établissement ; verrous
  jamais perdus ; remplace la
  lecture directe des progressions par l'atelier (verrou des séquences
  commencées, état « utilisé »). Par fichier ou boîte aux lettres (v0.51.9).
- Protocole d'échange (validé, sur le modèle des datagrammes acquittés) :
  identité de chaque instance (identifiant, nom), lien un atelier ↔ une
  appli en ligne, en-tête (émetteur, destinataire, numéro d'ordre, accusé),
  réception dans l'ordre (trou refusé, numéros manquants à redemander),
  archive et renvoi, retrait de l'archive à l'acquittement ; états de
  synchronisation par référentiel (synchronisé, modifié depuis la
  publication, publication en attente, en retard, désynchronisé).
  - v0.51.7 : protocole appliqué aux paquets (fait).
  - v0.51.8 : retour d'usage (classe → atelier) sur ce protocole ;
    acquittements ; états de synchronisation (fait, `doc/format_usage.md`).
- v0.51.9 : boîte aux lettres (fait) — dossier d'entrée relevé au
  démarrage puis périodiquement (5 min par défaut), copie de chaque envoi
  dans un dossier de sortie, mode confirmation / automatique, tampon de
  réception (un envoi hors séquence attend le manquant). Échange asynchrone :
  les deux applis n'ont pas à tourner en même temps.
- v0.51.10 : retours du premier essai (fait) — réglages des échanges dans
  Système › Préférences › Échanges ; plus d'import manuel de retour d'usage
  dans l'atelier (boîte aux lettres seulement) ; pas de retour d'usage sans
  référentiel importé ; base partagée expliquée.
- v0.51.11 : retraits (fait) — ancien modèle de MER (`referentiel_externe*`)
  et anciens livrets (`livrets_de_sequence`, `livret_revisions`, `versions`,
  `versions_classes`), contenu sauvegardé en JSON ; onglet Administration ›
  « Import retours d'usage » dans l'atelier.
- v0.51.12 : bascule (fait ; répartition validée table par table : 43 tables
  classe, 33 atelier, 18 des deux côtés ; dossiers `data_atelier\` et
  `data_classe\`, `data\` intact) — rôle de chaque base, structures absentes
  de chaque côté (gardes sur les lectures croisées), outil (aperçu,
  sauvegarde, paquet n° 1, retour d'usage, nettoyage), tests des données
  attendues côté classe (titres, noms et PDF des documents, cases du suivi).
- v0.51.13 : tableau de bord (fait) — tuiles Publication / Retour d'usage
  simplifiées (détail dans un écran dédié), tuiles Établissements (salles,
  lien « plan »), Classes (liste des élèves, lien « plan »), Journée (modèle
  de la planification hebdo, flèches de navigation).
- v0.51.14 : résumé des séances (fait) — planification hebdo et tuile Journée
  (MER, principale, documents) ; Journée → Début de séance, Observation,
  Travail, Compétences.
- v0.51.16 : échange automatique par API (fait) — l'atelier appelle l'appli
  de classe (adresse + jeton à expiration, montré une fois), envoi immédiat
  des paquets, retours d'usage produits et rapatriés automatiquement,
  secours par dossiers ; cible multi-enseignants : appli de classe
  multi-utilisateur (plus tard).
- v0.52.x : mise en ligne — compte unique (mot de passe haché, second
  facteur), HTTPS, VPS. Transport des envois entre le PC et le serveur (la
  boîte aux lettres rend inutile l'API générale prévue au départ) — à
  choisir : dossier synchronisé (Syncthing, Nextcloud…, sans code) ou API
  réduite à la boîte aux lettres (« déposer », « relever », jeton), l'atelier
  poussant ses paquets et rapatriant les retours à chaque relève.
- Tableau de bord atelier : pilotage de la conception (état des
  référentiels, compilation, publication) à enrichir dès la v0.51.2.
- Import suivi (classes historiques) : profil complet seulement, à retirer
  après la bascule.
- Multi-utilisateur (collègues) : plus tard, chantier à part.

## Documents imprimables sans LaTeX (v0.50, terminé)

But : outil « classe » sans distribution LaTeX (préalable à la mise en ligne).
- v0.50.0 : plannings automatismes / MER / aperçu théorique en HTML (fait).
- v0.50.1 : plans de classe en SVG (fait).
- v0.50.2 : retrait des générateurs `.tex` hors ateliers et des routes `.pdf` (fait).
- Plus tard, si un téléchargement direct de PDF devient nécessaire en ligne :
  WeasyPrint côté serveur sur les mêmes gabarits HTML.

## Mode « pur externe » (sans LaTeX)

- Préférence « Désactiver la construction de référentiels en LaTeX » : masque
  toute la partie LaTeX (écrans de conception interne, compilation, tuiles du
  tableau de bord, préférences et administration liées). Objectif : rendre
  l'appli accessible aux collègues qui ne connaissent pas LaTeX ou y sont
  réfractaires (référentiels externes uniquement).

## Changement de salle exceptionnel (hors EdT)

- Besoin : utiliser ponctuellement une autre salle sans changer l'EdT (ex. :
  salle multimédia, quand elle est disponible, pendant la séquence S14).
- Dans la planification hebdo : changer la salle d'une séance (ou d'une série
  de séances) d'une classe, y compris vers une salle **pas encore déclarée**
  dans le paramétrage de l'établissement → création à la volée du nom de la
  salle (sans plan) ; pour lui associer un plan de salle, passer par
  Paramétrage › Établissement › Salles.
- À cadrer : portée (une séance, plusieurs, « jusqu'à la fin de la
  séquence ») ; effet sur le plan de classe (plan de la semaine dans la salle
  de remplacement, ou liste alphabétique si la salle n'a pas de plan) ;
  affichage dans le Début de séance / l'Observation ; une salle créée à la
  volée devient-elle « utilisée » (non supprimable) ?

## Référentiel interne de MER (LaTeX)

- Concevoir les documents LaTeX propres aux mises en route : activités de
  5-10 min en début de séance ; fiches de cours (2 par page), séries de calcul
  mental (5 questions, score /5), corrigés et tests (/10) séparés — modèles
  fournis par l'auteur (oct. 2026). Probablement de nouveaux ateliers. Le type
  « MER » des référentiels internes est ouvert dès v0.48.3.

## Ateliers atomiques — petits manques repérés (inventaire v0.56.3, 13 nov. 2026)

- v0.61.0 — **Encarts** devenus des atomes (atelier « Encart ») ; v0.61.1 : dans la
  Recherche et dans le rendu par lot (fait).
- Sujet C (rattrapage) : il se rédige dans l'atelier Exercice (série EV, à côté du sujet B) ;
  l'atelier Évaluation n'en montre que l'état (n exercices rédigés sur m). Une édition des
  trois sujets côte à côte dans l'atelier Évaluation reste possible plus tard.
- Publication : le document « Évaluations » publie le sujet choisi dans son option (A, B
  ou C) ; **v0.62.0** : option « A, B et C » (« A et B » pour les tests courts), une cible
  par sujet, et format 1.8 (bloc `evaluations` : `ref` de chaque sujet publié).

Voir `inventaire_ateliers.md` de la livraison v0.56.3.
- Atelier **Exercice**, mode « toutes les séquences » : la liste n'indique pas la
  séquence de chaque exercice (les autres ateliers l'affichent).
- **Rendu par lot** : cartes mentales et « sans cache » (v0.60.1), encarts (v0.61.1) : fait.
- Atelier **Exercice** : règle CSS du mode côte-à-côte visant un identifiant
  disparu (`#atl-exo-form`) — sans effet visible, à nettoyer.

## Référentiels internes de 6e et progression 2027-2028 (13 nov. 2026)

- Aucun référentiel interne de 6e dans la base de l'atelier au 13 novembre
  (X2026_N09 externe et M2026_N09 seulement). Création par l'appli selon la
  marche à suivre v0.54.0 mise à jour (validation des atomes, des séquences,
  création principal + MER, documents, verrouillage, publication).
- Ensuite : chantier « progressions » (séances par objectif, placement des
  MER, bascule depuis M2026_N09, dépendances, tuile matériel) pour construire
  la progression 6e 2027-2028.

## Référentiel de 4e — nouveau programme (rentrée 2027), modèle Fiches (13 nov. 2026)

- Programme : arrêté du 18 février 2026 (BO n° 10 du 5 mars 2026), en 4e à la
  rentrée 2027-2028.
- Modèle « Fiches de cours » avec **cartes d'automatisme** dans la progression
  principale (pas de référentiel de MER séparé).
- Méthode du référentiel de 6e : structure en séquences (créer / supprimer) →
  parties → objectifs détaillés (`ref4e`) → réutilisation (notions, méthodes,
  fiches de résumé → fiches de cours et cartes mentales ; exercices ; cartes
  d'automatisme) → création (activités de découverte, activités
  complémentaires, TP, tests courts, évaluations).
- N11_v2025 reste intouchable (en classe cette année).
- **Version 1 livrée (v0.59.0, 16 novembre)** : archivage de la structure de 2025 de N11,
  import des lots de 4e (`--niveau N11`), cartes rattachées aux objectifs (niveau de
  création gardé), année et option « cartes » du référentiel interne, titres courts
  (`doc/redemarrage_v0_59_0.md`). Ensuite : les 12 lots de 4e (un par séquence), écrits
  d'après `col4/ref4e_v1.md` et l'inventaire de l'étape 3, importés et validés.
- **Version 2 — v0.60 (avant la rentrée 2027, avec le chantier des progressions)** —
  découpée en deux livraisons :
  - **v0.60.0 livrée (18 novembre)** (`doc/redemarrage_v0_60_0.md`) : document de rituels
    d'automatismes et séances d'évaluation calculé depuis un **ordre des parties saisi**
    dans l'atelier Référentiel (aucune progression ordonnée n'existe dans l'atelier ;
    décisions P0 à P7 : cartes nouvelles la semaine qui suit la partie, rappels à 1 et
    4 semaines puis toutes les 6 semaines, réactivation des cartes des années précédentes
    au début de la partie, séance d'évaluation toutes les deux semaines, 50 min et
    5 objectifs au plus, au moins une semaine après la partie, dernière séquence non
    évaluée) ; type d'évaluation « test court » (clé `tests_courts` des lots, tests courts
    déjà importés reconnus par leur titre) ; durée d'une évaluation (10 min par objectif) ;
    correctifs d'import B6 à B10 (activités sous « Cours » + outil de migration, variables,
    durée de la partie sans calculatrice, titres échappés, bonus de 1 point) ; essai de
    l'archivage de N10 ; ajoutés (étape 3 de la 5e) : import `--niveau N10` (F1),
    avertissement de l'archivage pour les référentiels non figés (F2), niveau de création
    des cartes corrigible dans l'atelier et par l'import (F3) ;
  - **v0.60.1 livrée (18 novembre)** (`doc/redemarrage_v0_60_1.md`) : cartes de la partie
    dans le plan de travail Fiches (E9) ; titre court saisi dans l'atelier ; avertissement
    « objectif sans carte » (propriété `sans_carte` lue dans les lots) ; document « Tests
    courts » (option cartes, cartes évaluées dans le corrigé) et document « séance
    d'évaluation » ; tests courts placés dans les séances au choix de l'enseignant ; mode
    de mise en route du référentiel principal (décision 18, format d'échange 1.7) ; bonus
    1 pt sur le cycle 4 ; bloc « Carte mentale » retiré du Rendu PDF de l'assemblage ;
    atelier Exercice (séquence en « toutes les séquences », `#atl-exercice-form`) ; rendu
    par lot avec cartes mentales et « Sans cache » ; traces S… (externe documenté en S01…,
    exemples « A1 », `/api/admin/cycle/importer` protégé) ; réimport sûr des évaluations
    et tests courts (R5 à R7), multisélection du module Évaluations, accord « pt » ;
  - **v0.60.2 livrée (18 novembre, soir)** (`doc/redemarrage_v0_60_2.md`) : tests courts en
    QCM (barème QCM posé par l'import, réimport qui répare, plus de contrôle « sur 10 » ni
    de bonus pour un test court ; figure d'origine déjà dans images non bloquante) ; cadre des rituels retiré de l'atelier Référentiel (voir
    « Progressions : rituels et séances d'évaluation » ci-dessous) ;
  - **v0.60.3 livrée (19 novembre)** (`doc/redemarrage_v0_60_3.md`) : filets des tableaux
    (couleur du tableau de suivi qui fuyait, `seqenseigne-style6e` v0.16, `seqenseigne-data`
    v1.2) ; noms des PDF et libellés du modèle Fiches au niveau réel (6e inchangée) ;
    reste possible : renommer les clés internes des types (`livret_sequence_6e`…, jamais
    affichées) — migration de `referentiel_documents` et des références `type|cible` côté
    classe, sans gain visible aujourd'hui ;
  - **v0.61.0 livrée (19 novembre)** : atelier Encarts (encarts devenus des atomes),
    version et date des PDF des « Documents à publier » ;
  - **v0.61.1 livrée (25 novembre)** (`doc/redemarrage_v0_61_1.md`) — les restes de la
    v0.60 sont faits : durée affichée sur chaque sujet (A, B, C ; sans doublon) ; planches
    de cartes par partie (document « Planches de cartes par partie ») ; tests courts
    retirés du document « Évaluations » quand « Tests courts » est publié (référentiel
    modifiable) ; mode de mise en route dans l'éditeur d'un référentiel externe. En plus :
    sujet C de rattrapage (décision du 25 novembre) et cartes réactivées des lots de 4e ;
  - restent : rien de la v0.60 ;
  - plus tard, avec le chantier des progressions côté classe : voir ci-dessous.

### Progressions : rituels et séances d'évaluation (décision du 18 novembre, 22 h 39)

**Suivi de classe — état au 6 décembre 2026** (cadrage `col4/progressions/
CADRAGE_PROGRESSIONS.md` ; décisions du 6 décembre, `DECISIONS_PROGRESSIONS.md`, qui
priment sur le cadrage) :

- **Décisions du 6 décembre** : progression **commune par niveau**, calculée par classe
  (Q1) ; semaines comptées selon le défaut (Q2), plus une **mention dans le cahier de
  textes à la première séance de chaque créneau** (créneau = plage de semaines d'une
  partie pour la classe) : « Cette séquence <nom, « partie n » s'il y en a plusieurs>
  comportera le nombre de séances prévu. Le plan de travail pourra être réalisé
  normalement. », sinon « … comportera <n> séances au lieu de <nombre théorique pour le
  nombre de semaines du créneau>. Le plan de travail va être adapté en conséquence et des
  exercices, notamment d'approfondissement et d'expertise, devront être réalisés à la
  maison. » ; défauts acceptés pour Q3 (case d'évaluation, report), Q4 (n° 1 libre, pas de
  mise en route le jour d'évaluation), Q7 (dernière séquence non évaluée, débordement
  signalé), Q8 (sujets A, B, C publiés), Q9 (dépendances saisies dans l'atelier,
  avertissement seulement côté classe), Q10, Q11 (calcul des rituels de l'atelier retiré
  en v0.62.10), Q12 (progressions anciennes inchangées).
- **Mode de mise en route choisi pour tout le référentiel** (donc toute la progression),
  pas par partie (Q6) : **Leitner** (cartes) ou **progression de MER** (ou aucune) ; il
  voyage avec le référentiel publié (`referentiel.mise_en_route`, format 1.7).
  - **Leitner** : les cartes ne servent **qu'aux enveloppes** — **pas de rappel
    collectif** (règle P3 abandonnée), pas de test court programmé (les tests courts QCM
    des lots restent des ressources), interrogation **orale** ; les cartes réactivées
    entrent dans les enveloppes (la réactivation de début de séquence est à revoir dans ce
    cadre) ; **planning de passage** : seulement les jours où **seule l'enveloppe 1** est
    révisée, **un élève par séance**, **ordre alphabétique** (les autres travaillent
    l'enveloppe 1) ; l'élève présente les cartes sorties de son enveloppe 4, les cartes non
    sues retournent dans son enveloppe 1 ; **barème sur 10** : maîtrise = 6 × k / n
    (k cartes sues sur n présentées), régularité = 4 × min(1, n / n_attendu),
    n_attendu = moitié des cartes distribuées à la classe depuis le dernier passage de
    l'élève (depuis la rentrée pour le premier) ; au plus 12 cartes tirées au hasard si n
    est grand ; n = 0 : à préciser (proposition : « aucune carte », régularité 0, maîtrise
    non évaluée).
  - **Progression de MER** : ses **tests courts** vont **les jours d'évaluation**.
  - Temps libéré les jours d'évaluation (évaluations < 50 min, pas de test court en
    Leitner) : **retour sur l'évaluation précédente** (correction avec le corrigé ou fiche
    de remédiation).
- **v0.62.0 — fait** (`doc/redemarrage_v0_62_0.md`) : format d'échange **1.8** (blocs
  `evaluations`, `cartes`, `dependances` des référentiels internes au modèle Fiches ;
  sujets A, B, C comme cibles distinctes, option « Sujet : A, B et C ») ; « Compléter la
  publication (1.8) » d'un référentiel figé déjà publié ; dépendances entre parties d'un
  niveau (atelier Référentiel › Dépendances ; `outils/importer_dependances.py`,
  `outils/dependances_2027.json` : 95 dépendances des quatre référentiels) ; classe : trois
  tables, rapport d'import, lecture par partie. Une appli de classe 1.7 refuse un paquet
  1.8 (rien importé) : mettre à jour l'appli de classe d'abord.
- **Suite (renumérotée le 6 décembre : les objectifs traités en MER passent avant ; puis le
  soir, v0.62.3 = modèle unique)** : v0.62.1, v0.62.2 et v0.62.3 = objectifs traités en
  mise en route (faites, section suivante) ; puis :
  - **v0.62.5 — progression en semaines** (ancienne v0.62.1 du cadrage
    `col4/progressions/CADRAGE_PROGRESSIONS.md` § 5) : mode `semaines` (parties posées dans
    l'ordre, enchaînées en semaines entières sur les semaines de l'année, vacances sautées),
    budget 30 / 28 (`services/rythme_niveau.py`), marge, allongement d'une partie,
    avertissements (dépendances entre parties, budget), dates des créneaux, mention du cahier
    de textes à la première séance de chaque créneau (décision du 6 décembre, point 2) ;
    progressions anciennes inchangées ; écran E1. **Calendrier des objectifs en MER**
    intégré dès cette version : durée des parties **sans** les objectifs en MER
    (`partie.nb_seances` publié en 1.9), arrondi à la semaine entière au-dessus (réponse
    par défaut de la question 4 du cadrage MER : séances de marge laissées en consolidation,
    aucune fusion automatique de parties) ; les objectifs en MER (bloc `objectifs_mer` :
    partie, séances de MER, test court) posés en **blocs de séances de MER** dans la
    progression de mise en route (un bloc = un objectif, par période ; pas de MER le jour
    d'une séance d'évaluation, question 4 du cadrage des progressions) ; avertissement
    quand un objectif en MER n'est pas posé avant la fin de sa partie (dépendances).
  - **v0.62.6 — séances d'évaluation par classe** (case d'évaluation, placement P5/P6,
    corrections, rang n/N sans la séance d'évaluation) : **tests courts des objectifs en MER
    les jours d'évaluation** (première séance d'évaluation après le dernier bloc de MER de
    l'objectif, 10 min ; sujets A/B du document « Mise en route — tests courts ») ; en
    Leitner, pas de test court : **temps libéré = retour sur l'évaluation précédente**
    (correction avec le corrigé ou fiche de remédiation).
  - **v0.62.7 — Leitner par classe** (décisions du 6 décembre ; remplace « rituels » : plus
    de rappels collectifs, les cartes ne servent qu'aux enveloppes) : enveloppes par élève ;
    **interrogation orale** les jours où **seule l'enveloppe 1** est révisée, **deux élèves
    par séance**, ordre alphabétique (les autres travaillent l'enveloppe 1) ; l'élève
    présente les cartes **sorties de son enveloppe 4** (au plus 12 tirées au hasard), les
    cartes non sues retournent dans son enveloppe 1 ; sans carte sortie de l'enveloppe 4 :
    au plus 12 cartes piochées dans son enveloppe 3, note réduite de 2 points (au minimum
    0 ; enveloppe 3 vide : 0/10) ; **barème sur 10** : maîtrise = 6 × k / n, régularité =
    4 × min(1, n / n_attendu), n_attendu = moitié des cartes distribuées à la classe depuis
    son dernier passage (depuis la rentrée pour le premier) ; tests courts QCM des lots du
    cycle 4 non programmés (ressources).
  - v0.62.8 documents (calendrier annuel A3, feuille de séance d'évaluation, sujet C pour
    les absents) ; v0.62.9 année réelle ; v0.62.10 ménage de `progression_rituels`.
- Ouvert : contraintes de la 6e entre mises en route et principal (M02-12 avant C2,
  M02-22 avant A3-P4, cycle M06-02 ↔ C1-02 à trancher) — avec la conversion de la v0.62.3,
  ce sont des dépendances ordinaires du même atelier (D1-P2 avant C2, A3-32 dans A3-P4,
  C1-03 ↔ C1-02), à saisir dans l'onglet « Dépendances » ; n = 0 du barème Leitner (proposition : « aucune carte », régularité 0,
  maîtrise non évaluée).

### Objectifs traités en mise en route (modèle à un seul référentiel)

Décisions de Laurent du 6 décembre (`col4/progressions/DECISIONS_PROGRESSIONS.md`) : 15 h 25
(on ne crée plus de séquences de mise en route : des **objectifs** sont traités en MER, sortis
des exercices, fiches de cours, TP et évaluations sommatives de leur séquence, avec fiches
d'exercices répétitifs, fiche de cours et test court propres) ; **16 h 47 — un seul
référentiel**, qui coche ses objectifs traités en MER (remplace le cadrage à deux
référentiels `col4/mer/CADRAGE_OBJECTIFS_MER.md`, gardé pour l'analyse) ; **16 h 49 —
« méthode = objectif »** (la fiche de cours de l'objectif est sa méthode, elle renvoie aux
notions ; anciens référentiels « Notions et méthodes » inchangés, fusion pour 2027-2028 et
suivants). Base pour la 5e de l'équipe : `col4/mer/CORRESPONDANCE_5E_EQUIPE.md`.

- **v0.62.1 — fait** (`doc/redemarrage_v0_62_1.md`) : atelier atomique **« Objectif »**
  (fiche de cours + notions utiles, test court, exercices MER ; facultatifs, obligatoires
  quand un référentiel traite l'objectif en MER ; validation, multisélection, rendu PDF avec
  cache) ; **« fiche de résumé » → « fiche de cours » partout** (noms internes gardés :
  `fiches_resume`, `fiche_resume`) ; test court d'un objectif (`evaluations.objectif_id`) et
  **conversion des tests courts de 6e** (`outils/convertir_tests_courts_6e.py`, essai à blanc
  puis `--apply`) ; **catégorie d'exercices « Mise en route (MER) »** = série MR (« Copier en
  MER », clé de lot `exercices_mer`) ; document **« Exercices de séance »** d'un objectif ou
  des objectifs en MER d'un référentiel ; case **« traité en MER »** par objectif dans
  l'éditeur du référentiel (`referentiel_objectifs_mer`, codes figés au verrouillage) et
  **règle de validation** (fiche de cours + test court + au moins un exercice MER).
- **v0.62.2 — fait** (`doc/redemarrage_v0_62_2.md`) : **filtrage des documents** d'un
  référentiel qui coche des objectifs en MER (`services/filtrage_mer.py`, FM1 à FM8 :
  livret, corrigés, fiches de cours, plan de travail, évaluations allégées — barème ramené à
  20, bonus inchangé, 10 min par objectif restant —, TP/AC/AT retirés si tous leurs objectifs
  sont en MER, avertissement sinon, cartes mentales, cartes d'automatisme non publiées, vue
  d'ensemble ; sorties identiques sans objectif en MER) ; **document de MER** (fiches de
  cours, exercices de séance, tests courts A/B, une cible par objectif) ; mode « progression
  de mise en route » sans référentiel séparé ; **publication 1.9** (`objectifs_mer`,
  `tests_courts_objectifs`) et import côté classe ; **« méthode = objectif »** : outil
  `outils/methodes_vers_fiches.py` (correspondance des inventaires de l'étape 3,
  `outils/methodes_objectifs_2027.json` ; sans perte : aucune fiche existante modifiée ;
  rapport des méthodes à trancher), livrets « Notions et méthodes » 2027+ lus sur les fiches
  de cours, méthodes reprises dans l'atelier Objectif.
- **À trancher par Laurent (v0.62.2)** : les 17 méthodes citées par plusieurs objectifs
  (rapport de `methodes_vers_fiches.py`) ; les 31 méthodes sans objectif 2027-2028.
- **Plus tard (objectifs en MER)** : édition du contenu de la fiche de cours dans l'atelier
  Objectif même (aujourd'hui : bouton vers l'éditeur de fiche de cours) ; fiches d'exercices
  répétitifs **paramétrées à tirages** (une fiche différente par séance, cadrage MER § 2.2) ;
  livret de séquence « Notions et méthodes » des structures 2027 (compteur
  `\theHDefinitionNum` non défini dans le préambule : constaté à la compilation d'essai,
  aussi sans la v0.62.2).
- **v0.62.3 — fait** (`doc/redemarrage_v0_62_3.md`) : **modèle unique** (décisions du
  6 décembre, 22 h 40 – 22 h 43) — un référentiel par niveau ; mode de mise en route
  **aucune / cartes d'automatisme / objectifs traités en MER** (`progression` devenu
  `objectifs_mer`, nom d'échange inchangé) ; la case « traité en MER » n'existe qu'en mode
  objectifs en MER, les cartes qu'en mode cartes (le reste est ignoré, jamais effacé ;
  avertissement avant de changer de mode) ; plus de création de référentiel de MER ni de
  séquence Mnn ; **annulation** d'un référentiel ; **conversion des mises en route de 6e**
  (`outils/convertir_mer_6e.py`, `outils/correspondance_mer_6e.json` : séquence F1
  « Grandeurs et mesures », objectifs rattachés à leur séquence avec leur code d'origine,
  exercices MR, fiches de cours, tests courts, M01–M07 en archive X21–X27) ; lots Mnn refusés
  après la conversion ; bouton « Cocher les objectifs issus des anciennes mises en route ».
- **v0.62.3.1 — fait** (`doc/redemarrage_v0_62_3_1.md`) : correctif — F1 et les séquences de
  6e qui reçoivent des objectifs convertis se valident (objectif « de mise en route » : règle
  OM4 ; objectif mixte : règle ordinaire) ; l'outil de conversion complète les critères vides
  et contrôle la validation (repassage idempotent sur une base convertie).
- **À confirmer par Laurent (v0.62.3)** : les 10 rattachements « à confirmer » de
  `outils/correspondance_mer_6e.json` (M01-02, M01-12, M01-22 → A3 ; M05-02 → B1 ; M05-12,
  M05-22, M05-23 → B4 ; M07 → D1) ; critères E des objectifs issus des mises en route (vides) ;
  dépendances maintenant exprimables (A3-32 avant A3-P4, D1-P2 avant C2, cycle C1-03 ↔ C1-02).
- **v0.62.4 — fait** (`doc/redemarrage_v0_62_4.md`) : préférence « Masquer ce qui est
  archivé » (Système › Préférences › Ateliers d'édition › Éléments archivés, décochée par
  défaut) : séquences Xnn et ce qu'elles portent, référentiels annulés retirés des listes des
  ateliers, de la Recherche et du rendu par lot (un seul filtre serveur,
  `services/masquage_archives.py`) ; indicateur « Éléments archivés masqués · Afficher » (le
  temps de la session) ; document « Plan de mise en route » d'un référentiel en mode
  « objectifs traités en MER » (décision du 8 décembre, 22 h 24 ; date prévue des tests courts
  avec les progressions). Pistes laissées : tuiles du tableau de bord (atomes en cours, non
  rattachés) qui comptent encore les archives ; liens d'un atome vivant vers un objectif
  d'archive gardés (affichés comme avant).
- **Progressions en semaines (v0.62.5…)** : voir la suite plus haut ; **calendrier des
  objectifs en MER** (blocs de séances de MER, tests courts les jours d'évaluation, pas de
  MER le jour d'une séance d'évaluation) en v0.62.6.
- **Plus tard** : progressions distinctes par enseignant (Laurent Leitner, collègues MER)
  dans l'appli de classe multi-utilisateur ; **la 6e de cette année n'est jamais touchée**
  (X2026_N09 et la base de classe).

**Notes du 18 novembre (gardées pour mémoire ; les décisions du 6 décembre priment)** :

Le cadre « Rituels d'automatismes et séances d'évaluation (progression) » de l'atelier
Référentiel (v0.60.0 à v0.60.1) n'y a pas sa place : il relève des **progressions**, donc
du **suivi de classe**. Retiré de l'interface en v0.60.2 ; à reconstruire côté classe :
- **rituels d'automatismes** : cartes nouvelles après la partie où la notion est enseignée,
  puis **rappels espacés** jusqu'en juin (Leitner à l'oral en mise en route), réactivation
  des cartes des années précédentes au début des séquences qui en ont besoin
  (décisions 10 et 17) ;
- **séances d'évaluation par classe** : jour choisi pour chaque classe d'après son **emploi
  du temps** (créneaux réels, projection séance → date déjà en place), une séance toutes
  les deux semaines, 50 min et 5 objectifs au plus, au moins une semaine après la fin de la
  séquence (règles P2 à P5 de la v0.60.0) ;
- **tests courts possibles à l'écrit** (QCM, un par partie, sur les cartes de la partie) au
  lieu de Leitner, « n cartes, 6 séances pour les connaître, puis évaluation » : choix
  Leitner / écrit et rappels intégrés ou non quand on cale la progression (décision 17) ;
- l'ordre des parties viendra de la progression ordonnée par semaines de la classe, pas
  d'une saisie dans l'atelier ; cartes de la partie au début de séance (rappel Leitner) ;
- **rythme de l'année selon le niveau — fait en v0.61.3** : `services/rythme_niveau.py`
  est le seul endroit des **séances d'apprentissage par semaine** (6e : 4, décision du
  3 décembre ; cycle 4 : 3) et des **semaines de l'année** (30 ; **3e : 28**, décision 15
  du 1er décembre, évolution G2 de `col4/3e/besoins_appli_3e.md`). La vue d'ensemble et
  les paramètres par défaut du calendrier des rituels (`progression_rituels.
  parametres_defaut(niveau)`) le lisent ; les progressions côté classe (plan d'évaluation,
  rituels, durées des parties) devront le lire aussi, sans nouvelle constante.
  **Question ouverte** : rythme d'un référentiel de **mises en route** de 6e (la décision
  du 3 décembre porte sur le principal ; règle d'avant gardée, 3 par semaine, soit 43
  semaines pour les 131 séances de mise en route de 2026_N09b ; une mise en route par
  séance de classe donnerait 4 à 5 par semaine).
  Semaines banalisées de 3e : `decalage_progression` suffit.
- les séances d'un référentiel figé viennent de son instantané : si des séances changent
  dans l'atelier après le verrouillage, « Actualiser les séances » (v0.61.3) les reprend
  avant de caler les progressions.

Gardé pour ce chantier : `services/progression_rituels.py` (calendrier, document .tex,
séance d'évaluation), routes `/api/progression-rituels/…`, producteur `rituels_progression`
de l'orchestrateur, données saisies (ordre des parties, paramètres jour d'évaluation,
cartes du document, tests courts placés ou non, délai). Ancienne interface : fonctions
`atelRefRituels*` de `static/atelier_referentiel.js` en v0.60.1 (0abb41f).

  - archivage de la structure de 2025 de N10 et N12 (même outil) au moment des
    référentiels de 5e et de 3e : outil essayé sur N10 en v0.60.0, sur N12 en v0.61.2
    (copies de la base, 2025_N12 supprimé) ; `outils/objectifs_5e.json` (v0.60.0) et
    `outils/objectifs_3e.json` (v0.61.2) sont livrés.

## Thèmes communs et codes A1 (cycles 3 et 4) — migration en deux livraisons (15 nov. 2026)

Décisions 6 à 9 du cycle 4 (thèmes = domaines du programme, A à F communs aux deux
cycles ; codes de séquences A1) ; plan `plan_migration_themes_codes.md` validé le
15 novembre (22 h 41), N11_v2025 et 2025_N11b figés et publiés.
- **v0.57.0 livrée** : code tolérant aux codes A1, aucune donnée migrée
  (`doc/redemarrage_v0_57_0.md`) ; table `outils/correspondance_codes_2027.json`.
- Usage de la v0.57.0 : écourté (feu vert du 16 novembre, 7 h 36 : livrets compilés,
  référentiel de cette année figé, PDF disponibles).
- **v0.58.0 livrée** (16 novembre) : outil `outils/migrer_themes_codes_2027.py` (essai à
  blanc, `--apply`, `--annuler`, idempotent, sauvegarde, journal, empreinte de ce qui
  n'est jamais touché), reclassement `outils/reclassement_2027.json`, fichiers LaTeX du
  cycle 4, correctif des outils de lots (`doc/redemarrage_v0_58_0.md`). Données de
  départ non réécrites (décision M8 : l'atelier lit ses copies de `data_atelier\`) ;
  `.dbtex` non régénérés (lus seulement par les livrets compilés à la main).
- **Jour de migration** (Laurent) : sauvegardes, essai à blanc, `--apply`, contrôles
  (marche à suivre de la livraison v0.58.0).
- Ensuite : nouveaux référentiels 2027 (5e, 4e, 6e ; 3e en 2028) saisis en codes A1,
  PDF compilés, verrouillés et publiés avant la rentrée.
