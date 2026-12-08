# Redémarrage v0.62.4 — préférence « Masquer ce qui est archivé » ; « Plan de mise en route »

Delta par rapport à 3931612 (origin/main = v0.62.3.1). Brief : `col4/BRIEF_V0624.md`.
**Paquet LaTeX inchangé** (`seqenseigne-style6e` v0.16). **Format d'échange inchangé** (1.9).
**Base inchangée** (aucune migration ; une clé de `configuration.json`). Atelier seulement ;
aucun document produit ne change.

## Demande (8 décembre, 14 h 25)

« Avant de passer au suivi de classe, j'aimerais avoir la possibilité dans les préférences de
demander à ce que tout ce qui est archivé soit masqué (dans les ateliers atomiques, les
ateliers d'assemblage, etc.). »

## Où est la préférence

**Système › Préférences › Ateliers d'édition › Éléments archivés › « Masquer ce qui est
archivé »** — décochée par défaut : tant qu'elle n'est pas cochée, rien ne change (réponses
identiques à la v0.62.3.1, vérifié sur quatre bases). Cochée, un indicateur discret apparaît
à droite de la barre des ateliers : « Éléments archivés masqués · **Afficher** » ; le lien
les affiche **le temps de la session** (jusqu'au prochain démarrage de l'appli), sans
décocher la préférence ; l'indicateur devient alors « Éléments archivés affichés (session) ·
**Masquer** ».

## Recensement de ce qui est « archivé » (audit du code et des bases)

| Forme d'archive | Où | Masquée ? |
|---|---|---|
| Séquences `Xnn` du cycle 4 (structures de 2025 archivées, `archivages_structure`, v0.59.0 : N10, N11, N12, X01–X15) | `sequences_par_niveau`, `sequences_du_cycle` (C04) | oui |
| Anciennes séquences de 6e (v0.52.0, X01–X16 du cycle 3, 411 anciens exercices recodés) | `sequences_du_cycle` (C03), atomes N09 | oui |
| Anciennes mises en route M01–M07 devenues X21–X27 (v0.62.3) | N09 | oui |
| Atomes d'une séquence `Xnn` : exercices, notions, méthodes, fiches de cours, cartes d'automatisme, cartes mentales, encarts | colonne `sequence` | oui |
| Parties et objectifs d'une séquence `Xnn` | `sequence_parties`, `objectifs` | déjà hors de l'atelier Objectif ; la séquence disparaît de la liste de l'atelier Séquence |
| Évaluations dont la séquence majoritaire des exercices est `Xnn` (règle RI1 du périmètre des référentiels internes) | `evaluations` | oui (2 en 5e sur la base du 3 décembre : « Représentation de nombres », « Comparaison de nombres ») |
| Référentiels **annulés** (`etat = 'annule'`) — seule forme d'archive des référentiels | `referentiel_niveaux` | oui |
| Référentiels figés (verrouillés, utilisés) | | **non** (brief) |
| Mises en route `Mnn` | | non : vivantes |
| Thèmes | | pas de notion d'archive |
| Années scolaires et salles archivées, envois archivés | appli de classe, échanges | non (hors atelier) |

## Décisions

- **MA1 Archivé** = séquence d'archive `Xnn` (`codes_sequence.est_code_archive`) et ce
  qu'elle porte (atomes, évaluations à séquence majoritaire `Xnn`), référentiel annulé.
- **MA2 Préférence** `masquer_archives` dans `configuration.json` (comme la hauteur des
  zones LaTeX), `False` par défaut. Route `GET/PUT /api/masquage-archives`
  (`{preference, affiche_session, actif}`) ; cocher la case remasque tout de suite.
- **MA3 Bascule de session** gardée sur l'application (`app.extensions`), jamais écrite :
  un redémarrage la referme.
- **MA4 Un seul filtre côté serveur** : `services/masquage_archives.py::installer(app)` pose
  un `after_request` (installé une fois dans `create_app`) qui, quand le masquage est actif,
  retire les éléments archivés des réponses JSON `GET` 200 des routes de liste du registre
  `REGLES` — aucune route retouchée. En-tête `X-Archives-Masquees` (nombre retiré) ; corps
  laissé tel quel quand rien n'est retiré. Le rendu par lot (flux SSE, pas de JSON) passe par
  le même module : `Filtre.masquer_archives` (posé par `_filtre_depuis_query` d'après
  `masquage_archives.actif()`), compte de l'aperçu compris ; ligne « Séquences d'archive :
  masquées » dans le rapport quand c'est le cas.
- **MA5 Accès explicite** : une liste ou un rendu par lot demandé avec `sequence=Xnn`
  n'est pas filtré ; les lectures unitaires (lien direct vers un élément archivé) ne sont
  jamais filtrées.
- **MA6 Inchangés** : documents, compilations (livrets, tout compiler, MER), imports,
  exports, publication, référentiels figés, appli de classe ; outils (`import_lot6e.py`,
  conversions) : ils lisent la base directement. Les **liens** d'un atome vivant vers un
  objectif d'une séquence d'archive (base du 17 novembre, archivage en cours) restent
  affichés : seul l'élément archivé disparaît, pas l'information de rattachement.

### Routes du registre (`REGLES`)

| Atelier / écran | Route | Règle |
|---|---|---|
| Exercice, Notion, Méthode | `/api/exercices`, `/api/notions`, `/api/methodes` | `sequence` = `Xnn` |
| Fiche de cours | `/api/fiches-resume` | idem |
| Carte d'automatisme | `/api/cartes`, `/api/cartes/objectifs-disponibles` | idem |
| Encart | `/api/encarts` | idem |
| Objectif | `/api/objectifs-atelier` | idem (déjà sans archives) |
| Carte mentale (toutes les séquences) | `/api/v2/livret-sequence/<niveau>/cartes-mentales` | idem |
| Évaluation | `/api/evaluations`, `/api/evaluations/niveau/<n>/exos-disponibles` | séquence majoritaire ; clés `Xnn` |
| Sélecteur de séquence des ateliers, précédences | `/api/cycles/<c>/sequences` | `code` = `Xnn` |
| Séquence du cycle | `/api/cycles/<c>/sequences/detail` | idem |
| Séquence (assemblage) | `/api/v2/sequences-par-niveau` | idem |
| Référentiel | `/api/referentiels` | `etat = 'annule'` |
| Recherche | `/api/recherche` | `sequence` = `Xnn`, total recalculé |
| Rendu par lot | `/api/admin/compilation-atomes/preview` et `/run` | `Filtre.masquer_archives` |

Les catalogues propres à une séquence (exercices disponibles d'un objectif, notions,
méthodes, fiches d'une partie) ne contiennent pas d'archive : non filtrés.

## Interface

- `templates/index.html` : case `#pref-masquer-archives` (Préférences › Ateliers d'édition ›
  Éléments archivés), indicateur `#atl-archives-indicateur` dans la barre des ateliers
  (visible dans tous les ateliers, la Recherche et le rendu par lot), script
  `static/masquage_archives.js`.
- `static/masquage_archives.js` : état lu à l'entrée dans les ateliers et dans les
  Préférences ; après un changement, cache des séquences vidé (`atelViderCacheSequences`,
  `app.js`), sélecteurs et atelier visible rechargés (par la garde des modifications non
  enregistrées). Logique pure `MasquageArchivesPur` (texte de l'indicateur).

## Vérifications

- Préférence décochée : 62 routes de liste × 4 bases (6e du 3 décembre, 6e convertie,
  3e du 1er décembre, 17 novembre) identiques octet pour octet à la v0.62.3.1.
- Préférence cochée : aucun `Xnn` ni référentiel annulé en tête de liste sur les quatre
  bases ; aperçu du rendu par lot réduit (6e : N09 1 568 → 1 157 atomes) ; bascule de
  session : tout revient ; décochée de nouveau : identique.
- Banc « mêmes sorties » (documents des référentiels, .tex des atomes, livrets, exports,
  instantanés) v0.62.3.1 / v0.62.4, préférence décochée : 6e 8 177 / 8 177 et 6e convertie
  8 153 / 8 153 identiques ; 6e convertie avec un référentiel en mode objectifs en MER
  (2027_N09) : 8 376 / 8 379 identiques, les 3 différences sont le seul plan de mise en route
  (absent de la v0.62.3.1).
- Interface (Playwright, copie de la base 6e) : sélecteur de séquence 32 → 17 codes (aucun
  `Xnn`) une fois la case cochée, indicateur affiché, « Afficher » rend les 15 `Xnn` le temps
  de la session, décochée : indicateur caché ; aucune erreur JS.
- Tests : `tests/test_v0_62_4_masquage_archives.py` (18), `tests_js/v0_62_4_masquage_archives.test.js`
  (9), `tests/test_v0_62_4_plan_mise_en_route.py` (9) ; pytest 5 455 réussis, 8 ignorés ;
  vitest 496.

## Ajout validé le 8 décembre (22 h 24) : document « Plan de mise en route »

Décision de Laurent (fin de `col4/progressions/DECISIONS_PROGRESSIONS.md`) : les objectifs
traités en MER d'un référentiel forment une **pseudo-séquence** ; un seul document « Plan de
mise en route » par référentiel, l'équivalent du plan de travail. Module
`services/plan_mise_en_route.py` ; décisions PM1 à PM5 :

- **PM1 Catalogue** — type `plan_mise_en_route_6e` (clé nouvelle), dans « Documents à publier »
  **à côté de la vue d'ensemble** (ordre 0, les autres documents gardent leur ordre), décoché,
  sans option ; seulement pour un référentiel qui coche des objectifs traités en MER (même
  condition que le document de MER de la v0.62.2) ; une cible unique ; **aucune** sans objectif
  en MER ou hors du mode « objectifs traités en MER » (cases ignorées). Référentiel Leitner,
  modèle « Notions et méthodes » : catalogue inchangé. Publication : document du référentiel
  (clé de séquence vide), format inchangé (1.9).
- **PM2 Côté élève seulement** : ni corrigé ni version professeur ; mise en forme du plan de
  travail de 6e (titre vert souligné, sous-titre bleu, `document` du modèle Fiches).
- **PM3 Contenu** : en-tête (principe : quelques minutes en début de séance, même méthode
  répétée, fiche collée au début, test court un jour d'évaluation ; consigne de cocher) ;
  tableau **groupé par séquence d'accueil** (ordre du cycle), une ligne par objectif : code et
  intitulé, fiche de cours (titre), exercices de séance MR (codes), « Je m'entraîne » =
  autant de cases que de séances prévues (`objectifs.nb_seances` arrondi ; « séances à saisir »
  sinon), test court (case + « … / n », n = nombre de questions ; test de partie partagé :
  « avec B4-22 ») ; en bas : total des séances et règle des tests courts (1 point par question,
  note sur le nombre de questions, pas de bonus).
- **PM4 Source** : l'atelier, comme le document de MER (objectif disparu : pas de ligne).
- **PM5 Compilation, cache, péremption** comme les autres documents : producteur
  `plan_mise_en_route_6e` de l'orchestrateur ; périmé par les fiches, exercices et évaluations
  du niveau et par un changement de la liste des objectifs en MER (OM9).
- Plus tard (progressions) : date prévue du test court.

Essai sur la 6e convertie (référentiel 2027_N09 au modèle Fiches, mode « objectifs traités en
MER », 25 objectifs issus cochés) : 7 séquences d'accueil, 131 séances, tests partagés signalés
(B4-23, D1-13, F1-23) ; compilé avec pdflatex (3 pages, sans erreur ni boîte trop pleine).
Tests : `tests/test_v0_62_4_plan_mise_en_route.py` (9).

## Pistes non traitées

- Tuiles du tableau de bord « atomes en cours » et « non rattachés » : comptent encore les
  atomes d'archive (pas dans la demande ; même module à brancher si Laurent le souhaite).
- Badges de liens vers des objectifs d'archive : gardés (MA6).
