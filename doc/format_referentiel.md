# Format d'échange d'un référentiel — `seqenseigne.referentiel` v1

> Version du format : **1.9** (seqenseigne v0.62.2 : blocs facultatifs
> `objectifs_mer` et `tests_courts_objectifs` — objectifs qu'un référentiel traite en
> mise en route, tests courts rattachés à un objectif). Version 1.8 (seqenseigne v0.62.0 :
> blocs facultatifs `evaluations`, `cartes`, `dependances` — données de progression d'un
> référentiel au modèle « Fiches »). Version 1.7 : seqenseigne v0.60.1, champ facultatif
> `referentiel.mise_en_route`, mode de mise en route d'un référentiel principal.
> Version 1.6 : seqenseigne v0.56.0, champ facultatif
> `partie.facultatifs`, exercices de mention F. Version 1.5 : seqenseigne v0.55.0,
> champ facultatif `partie.carte_mentale`, carte mentale de la partie. Version 1.4 :
> seqenseigne v0.54.0, documents compilés
> rattachés à une **partie**, référentiel interne de mises en route. Version
> 1.3 : seqenseigne v0.52.7, champ facultatif
> `partie.materiel`, exercices marqués ordinateur / calculatrice. Version
> 1.2 : seqenseigne v0.52.4, champ facultatif
> `partie.fiches`, modèle « Fiches de résumé par objectif ». Version 1.1 :
> seqenseigne v0.52.1, champ facultatif `referentiel.gabarit_documents`.
> Version 1.0 : seqenseigne v0.51.1 ;
> précisions v0.51.2 : durée d'une partie, documents sans PDF, type des
> objectifs internes, accents. Transport : paquet de publication, voir `doc/format_paquet.md`.
> Schéma officiel : `schemas/referentiel-1.json` (JSON Schema 2020-12).
> Code : `services/format_referentiel.py` (export, empreintes, validation),
> `services/texte_latex.py` (textes sans LaTeX), `services/schema_json.py`
> (validateur sans dépendance).

## Rôle

Le format transporte un référentiel de l'appli locale (profil **atelier**, où
tous les référentiels sont conçus) vers l'appli en ligne (profil **classe**,
sans LaTeX), qui le reçoit en lecture seule. Il est la base du paquet de
publication (v0.51.2) et de la future API de publication.

Un fichier = un référentiel : interne ou externe, principal ou de MER. Le
fichier **se suffit à lui-même** : il décrit la structure qu'il utilise
(cycle, niveau, thèmes, découpage en séquences du niveau), puis le détail de
chaque séquence. L'appli en ligne n'a besoin d'aucune table de cycle, de
thèmes ou de séquences en dehors des référentiels publiés.

Seuls les référentiels de la **structure figée** sont exportables. L'ancien
modèle de MER ne l'est pas : il faut d'abord le recréer.

## Vue d'ensemble

```json
{
  "format": "seqenseigne.referentiel",
  "format_version": "1.1",
  "exporte_le": "2026-10-08T17:40:00+02:00",
  "exporte_par": "seqenseigne 0.51.1 (atelier)",
  "empreinte": "sha256:…",
  "referentiel": { … },
  "structure": { … },
  "types_documents": [ … ],
  "sequences": [ … ],
  "documents_annuels": [ … ],
  "publication_figee": true
}
```

| Champ | Contenu |
|---|---|
| `format`, `format_version` | Identifiant et version du format (voir « Versions »). |
| `exporte_le`, `exporte_par` | Date de l'export (ISO 8601) et appli qui l'a produit (version, profil). |
| `empreinte` | Empreinte du contenu (voir « Empreintes »). |
| `referentiel` | Fiche du référentiel. |
| `structure` | Structure utilisée : cycle, niveau, thèmes, découpage. |
| `types_documents` | Types de documents utilisés par les fichiers du référentiel. |
| `sequences` | Détail de chaque séquence du découpage : parties, objectifs, documents. |
| `documents_annuels` | Documents rattachés à l'année (ni séquence ni partie). |
| `evaluations`, `cartes`, `dependances` | Facultatifs (1.8) : données de progression (voir « Données de progression »). |
| `objectifs_mer`, `tests_courts_objectifs` | Facultatifs (1.9) : objectifs traités en mise en route, tests courts par objectif (voir « Objectifs traités en mise en route »). |
| `publication_figee` | Facultatif : `true` si le document vient d'une publication conservée. |

## `referentiel`

```json
{ "id": "2025_N11", "nom": "4e — 2025-2026 — Principal", "niveau": "N11",
  "annee": "2025-2026", "type": "principal", "source": "interne",
  "version": "2025", "etat": "verrouille", "description": "",
  "mode_seances": "par_objectif", "gabarit_documents": "cycle4" }
```

- `id` : identifiant **stable** du référentiel, inchangé d'une publication à
  l'autre (`2025_N11`, `X2026_N11a` pour un externe, `M2026_N09` pour une
  MER…). C'est la clé qu'utilisent les progressions côté classe.
- `type` : `principal` ou `mer` ; `source` : `interne` ou `externe`.
- `etat` : `en_cours`, `valide`, `verrouille`, `utilise`, `annule`.
- `mode_seances` (facultatif, internes) : mode de calcul des séances repris
  tel quel (`par_objectif`, `par_serie`).
- `gabarit_documents` (facultatif, 1.1) : modèle du référentiel (v0.52.4),
  `cycle4` = « Notions et méthodes » (les 9 documents historiques) ou
  `sixieme` = « Fiches de résumé par objectif » (pas de notions ni de
  méthodes ; une fiche de résumé par objectif ; séries TP, AC, AT, EV). Le
  modèle ne dépend pas du niveau. Un fichier 1.0, sans le champ, est
  lu comme `cycle4`. L'appli en ligne le stocke à l'import et ne propose,
  dans la progression, que les documents de ce gabarit.

## `structure`

```json
{
  "empreinte": "sha256:…",
  "cycle":  { "code": "C04", "nom": "Cycle 4" },
  "niveau": { "code": "N11", "nom_court": "4e", "nom_long": "quatrième",
              "annee_dans_cycle": 2 },
  "themes": [ { "code": "A", "nom": "Nombres et calculs", "couleur": "nombres", "ordre": 1 } ],
  "decoupage": [ { "code": "S05", "numero": 5, "nom": "Calcul littéral", "theme": "A" } ]
}
```

- Décrit la structure **telle qu'elle était quand le référentiel a été
  figé** (tables figées du référentiel), limitée au niveau : seules les
  séquences de ce niveau figurent dans `decoupage`.
- `numero` : numéro de la séquence dans le cycle ; `theme` : code d'un thème
  de `themes`, ou `null` (externes et MER n'ont en général pas de thèmes).
- `cycle` vaut `null` si le niveau n'est rattaché à aucun cycle connu.
- `empreinte` : empreinte du bloc (hors ce champ). Deux référentiels de même
  empreinte de structure ont la même structure et se comparent séquence par
  séquence.

**Un code de séquence n'a de sens que dans son référentiel** : le « S05 » de
2025 et celui de 2026 peuvent désigner deux séquences différentes. Côté
classe, une séquence est toujours repérée par le couple (référentiel, code).

### Quand la structure change

- **Nombre de thèmes, découpage en séquences, renumérotation** : on crée un
  nouveau référentiel dans l'atelier, avec sa nouvelle structure (nouvelle
  empreinte). Les référentiels déjà publiés gardent la leur ; les classes qui
  les utilisent ne sont pas touchées. Les nouvelles progressions se
  rattachent au nouveau référentiel.
- **Référentiel externe qui évolue** (séquence ou fichiers ajoutés en cours
  d'année) : même identifiant ; l'import côté classe (v0.51.3) compare les
  structures, rapporte les ajouts et modifications, et refuse la suppression
  ou la réorganisation d'une séquence déjà commencée.

## `sequences`

Une entrée par séquence du découpage, dans le même ordre.

```json
{ "code": "S05",
  "parties": [ {
    "numero": 1, "libelle": "Développer", "nb_seances": 3, "nb_seances_saisie": 4,
    "objectifs": [ {
      "code": "01", "type": "connaissance", "nom": "Connaître le cours",
      "nb_seances": 1, "fin_cycle": false,
      "criteres": { "F": "…", "A": "…", "E": "…" }
    } ],
    "notions":  [ { "id": "n_dist", "titre": "Distributivité" } ],
    "methodes": [ { "id": "m_dev", "titre": "Développer un produit" } ],
    "documents": [ … ]
  } ],
  "documents": [ … ] }
```

- Partie : `numero` (clé), `libelle` (facultatif, peut être vide),
  `nb_seances` = **somme des séances de ses objectifs** (règle : la durée
  d'une partie se calcule ; la progression en déduit un nombre de semaines
  selon le nombre de séances par semaine du niveau), `nb_seances_saisie`
  (valeur saisie sur la partie, pour information ; un écart est signalé dans
  la vérification et le rapport de publication), `seances_par_serie`
  (internes en mode `par_serie` seulement : `niveau_cible`, `serie`,
  `nb_seances`).
- Objectif : `code` (clé dans la séquence), `type` (`connaissance` ou
  `capacite`), `nom`, `nb_seances`, `fin_cycle`, `criteres` F / A / E. Pour
  un référentiel **interne**, le type se déduit du code (v0.52.4) : l'objectif
  « Cours » de la partie *n* porte le code *(n-1)*1 (`01`, `11`, `21`…, nom
  par défaut « Connaître le cours », « Connaître les notions et les
  méthodes » avant v0.52.4) et est la `connaissance` ; les autres sont des
  capacités ; pour un externe, c'est le type saisi.
- `notions`, `methodes` : **titres seulement**, pour la synthèse Pronote
  (ligne « Cours : ») — identifiants et titres, pas de contenu. Vides pour un
  référentiel externe. Le contenu (cours, exercices, fiches, cartes) est porté
  par les documents PDF.
- `fiches` (facultatif, 1.2) : modèle « Fiches de résumé par objectif »
  seulement — titres des fiches de résumé de la partie (fiche de chaque
  objectif, puis celles rattachées à l'objectif « Cours »), qui forment la
  partie « cours » de la synthèse Pronote (« Cours : fiches de résumé (…) ») ;
  `notions` et `methodes` y sont vides. Absent pour « Notions et méthodes ».
- `carte_mentale` (facultatif, 1.5, seqenseigne v0.55.0) : tout modèle,
  référentiel interne — `{id, titre}` de la carte mentale de la partie (la
  source LaTeX reste dans l'atelier ; la carte voyage dans les PDF : livret
  de séquence, document « Cartes mentales »). **Absent** pour une partie sans
  carte (document et empreinte inchangés).
- `facultatifs` (facultatif, 1.6, seqenseigne v0.56.0) : référentiel interne —
  exercices de **mention F** (facultatif : il fait travailler la même procédure
  qu'une remédiation placée juste avant) des séries F, A, E de la partie :
  `{objectif, serie, exercice, titre}`, avec les **codes internes** (`F`, `A`, `E`,
  « F03 ») ; les codes affichés EN/AP/EX du modèle Fiches ne sont qu'un affichage.
  **Absent** quand tous les exercices de la partie sont obligatoires (O, valeur
  par défaut) : document et empreinte inchangés.
- `materiel` (facultatif, 1.3, seqenseigne v0.52.7) : exercices **marqués**
  de la partie (champs `ordinateur` et `calculatrice` de l'atelier), pour le
  tableau de bord de l'appli de classe (réserver la salle informatique, le
  chariot mobile…). Une entrée par exercice : `objectif` (code ; `''` pour
  un exercice de révision ou d'approche de la partie), `serie` (F, A, E, AE,
  AC, AT, EV ; R, EA pour la partie), `exercice` (code, ex. `F03`),
  `sequence` (séquence de l'exercice), `titre`, `ordinateur` (`''`,
  `scratch`, `geogebra`, `tableur`, `autre`), `calculatrice` (`''`,
  `autorisee`, `interdite`). Interne seulement ; **absent** quand aucun
  exercice de la partie n'est marqué. Côté classe : table
  `referentiel_materiel_publie` (`import_publication.materiel_publie`).
  v0.52.8 (décision T1) : les travaux personnels (série TP), faits sur le
  temps personnel, n'y figurent plus (rien à réserver) ; une publication
  de la v0.52.7 qui en contient est lue sans eux. Version inchangée (1.3).

## Documents

```json
{ "ref": "rnf_8a1…", "origine": "fichier", "type": "td_x",
  "libelle": "Fiche d'activité : activite.pdf",
  "fichier": { "nom": "activite.pdf", "mime": "application/pdf", "taille": 120443,
               "sha256": "…" },
  "placement": { "seance": 2, "retour": "rendre", "delai": { "type": "semaines", "n": 1 } } }
```

- Rattachement : par sa place dans le fichier (partie, séquence ou
  `documents_annuels`).
- `ref` : clé **stable**, celle qu'utilisent déjà les associations de
  documents côté classe : identifiant du fichier pour un fichier déposé
  (`origine: "fichier"`), `type|cible` pour un PDF compilé d'un interne
  (`origine: "compile"`, ex. `livret_sequence|N11/S05`,
  `evaluation|ev_12`).
- `type` : identifiant d'un type de `types_documents` (fichiers), ou type de
  document compilé (`livret_cours`, `evaluation`…) ; `null` si non typé.
- v0.54.0 (1.4) — Un PDF compilé d'un référentiel interne **de mises en
  route** (modèle « Fiches ») est rangé dans `documents` de **sa partie**
  (une partie = un bloc de séances placé librement côté classe) : `ref`
  `mer_fiches_cours_6e|N09/M03/p1`, `mer_seances_6e|N09/M03/p1`,
  `mer_tests_courts_6e|N09/M03/p1/T1`, `mer_activites_6e|N09/M03/p2`,
  `mer_dossiers_6e|N09/M03/p1`. Les documents compilés des autres
  référentiels restent rangés par séquence ou annuels (inchangé).
- `fichier` : nom, type MIME, taille, `sha256` du contenu. **Le contenu
  n'est pas dans le JSON** : il voyage dans le paquet de publication
  (v0.51.2), vérifié par son empreinte. Un document **compilé sans PDF**
  n'est pas publié (il figure seulement dans le rapport : pour un référentiel
  verrouillé, il ne viendra plus) ; `sha256` manque si un fichier déposé est
  absent du disque (la publication est alors refusée).
- `placement` (fichiers de partie, facultatif) : séance de distribution dans
  la partie, retour attendu (`faire`, `rendre` ou `null`), délai (`prochaine`,
  `jours`, `semaines`, `fin_creneau`, `fin_partie` ; `n` pour jours et
  semaines). `null` si aucun placement par défaut.

## Données de progression (1.8)

seqenseigne v0.62.0 (`services/donnees_progression.py`, décisions E1 à E5 ; cadrage des
progressions, § 5, et décisions du 6 décembre 2026). Premier pas du suivi de classe :
l'appli de classe connaît désormais, pour chaque partie, ses évaluations, ses cartes
d'automatisme et les parties qu'elle suppose. Trois blocs facultatifs, au niveau du
document, **absents quand ils sont vides** (document et empreinte inchangés), publiés
seulement par les référentiels **internes au modèle « Fiches »** (gabarit `sixieme` :
ceux de 2027-2028 et 2028-2029, principal et mises en route). Un référentiel « Notions et
méthodes » ou externe n'en publie aucun.

```json
"evaluations": [
  { "id": "0d94e9ec…", "titre": "Évaluation — Produits et quotients de relatifs",
    "type": "evaluation", "partie": "A1-P1", "objectifs": ["A1-02", "A1-03", "A1-04"],
    "duree": 30,
    "sujets": { "A": "evaluation_6e|EV01/N11/A1/sujet-A",
                "B": "evaluation_6e|EV01/N11/A1/sujet-B",
                "C": "evaluation_6e|EV01/N11/A1/sujet-C" } },
  { "id": "…", "titre": "Test court — A1", "type": "test_court", "partie": "A1-P1",
    "objectifs": [], "duree": 10, "sujets": { "A": "tests_courts_6e|TC/N11/A1/p1", "B": null } }
],
"cartes": [
  { "id": "ca_e5b7…", "code": "N10/A1/CA05", "titre": "Produit de décimaux",
    "niveau_creation": "N10", "parties": ["A1-P1"], "reactivee": true }
],
"dependances": [
  { "partie": "A2-P1", "requiert": "A1-P1", "objectif": "A2-03", "objectif_requis": "A1-03",
    "commentaire": "signe d'un quotient pour −a/b = −(a/b)" }
]
```

- **`evaluations`** — évaluations et tests courts (`type` : `evaluation` | `test_court`,
  type de l'atelier Évaluations) rattachés aux parties du référentiel. `id` : identifiant
  de l'évaluation dans l'atelier (stable). `partie` : partie de son **dernier objectif**
  (« A1-P1 » ; règle des rituels), sinon partie de son document (test court d'une mise en
  route). `objectifs` : codes « séquence-objectif » des objectifs évalués. `duree` :
  minutes — durée réglée dans l'atelier, sinon 10 min par objectif, 10 min pour un test
  court. `sujets` : A, B et (évaluations seulement) C = rattrapage ; chaque sujet porte la
  `ref` du **document publié** de ce sujet, ou `null` s'il n'est pas publié. Ordre :
  parties du référentiel, puis ordre des évaluations.
- **Sujets comme cibles distinctes** — l'option « Sujet » des documents « Évaluations »
  (`evaluation_6e`) et « Tests courts » (`tests_courts_6e`, `mer_tests_courts_6e`) accepte
  « A, B et C » (`ABC`) / « A et B » (`AB`) : chaque cible devient une cible par sujet,
  identifiant `<cible>/sujet-A`, fichier `…__A.pdf` (pas de sujet C pour un test court).
  Une option à un seul sujet garde les cibles d'avant (même identifiant, même fichier) :
  seule la `ref` de ce sujet est remplie. Un référentiel figé publie les sujets compilés
  au verrouillage (pour publier A, B et C : déverrouiller, option « A, B et C », compiler,
  reverrouiller).
- **`cartes`** — cartes d'automatisme **validées** (règle P7) rattachées aux objectifs des
  parties : `id` (atelier), `code` « niveau/séquence/CAnn », `titre`, `niveau_creation`,
  `parties` (toutes ses parties dans le référentiel, dans l'ordre), `reactivee` = créée à
  un niveau inférieur (carte d'une année précédente).
- **`dependances`** — « la partie `partie` suppose la partie `requiert` », parties du même
  référentiel ; `objectif` (de la partie qui dépend) et `objectif_requis` (de la partie
  requise) facultatifs ; `commentaire`. Saisies dans l'atelier Référentiel (onglet
  « Dépendances ») ou importées (`outils/importer_dependances.py`) : données de niveau
  (`services/dependances_parties.py`, décisions DP1 à DP5). Côté classe : avertissement
  seulement, jamais de blocage (versions suivantes).
- **Mode de mise en route** — il voyage avec le référentiel depuis la 1.7
  (`referentiel.mise_en_route`) et se choisit **pour tout le référentiel** (décision du
  6 décembre) : `cartes` = cartes travaillées en **Leitner** (elles ne servent qu'aux
  enveloppes : pas de rappel collectif ; tests courts non programmés, ils restent des
  ressources) ; `progression` = progression de mise en route (les **tests courts de la
  MER** vont les jours d'évaluation) ; `aucune`. Le contenu publié ne dépend pas du mode :
  c'est l'appli de classe qui en tirera la programmation. La vérification avertit quand
  un principal publie des données sans mode.
- **Publication figée** — un interne ne se publie que figé, et sa publication est figée au
  premier export. Un référentiel exporté avant la v0.62.0 reçoit les trois blocs par
  **« Compléter la publication (1.8) »** (bouton de « Format d'échange › Vérifier », ou
  `outils/completer_publication_1_8.py`) : seuls les trois blocs changent, l'empreinte est
  recalculée, l'ancienne publication est gardée (`referentiel_avant_1_8_<date>.json`) ;
  les `ref` des sujets se limitent aux documents de la publication figée. Idempotent.
- **Côté classe** (`services/import_publication.py`) : tables
  `referentiel_evaluations_publiees` (une ligne par évaluation : `ref_a`, `ref_b`,
  `ref_c`), `referentiel_cartes_publiees` (une ligne par carte et partie),
  `referentiel_dependances_publiees` ; rapport d'import (« Données de progression : … »,
  mode de mise en route ; « retirées » si une publication suivante n'en a plus) ; lecture
  par partie : `GET /api/import-publication/referentiels/<id>/donnees-progression`
  (Système › Administration › Import de référentiels › « Évaluations, cartes,
  dépendances »).

## Objectifs traités en mise en route (1.9)

seqenseigne v0.62.2 (`services/donnees_progression.py`, décisions E6, E7 ;
`services/filtrage_mer.py`, FM1 à FM8 ; décisions de Laurent du 6 décembre 2026, 15 h 25 et
16 h 47 : un seul référentiel, qui coche les objectifs qu'il traite en mise en route). Deux
blocs facultatifs de plus, **absents quand ils sont vides** (document, version — 1.8 au
plus — et empreinte inchangés) :

```json
"objectifs_mer": [
  { "objectif": "A1-03", "partie": "A1-P1", "nb_seances": 1, "test_court": "0d94e9ec…" }
],
"tests_courts_objectifs": [
  { "objectif": "A1-03", "evaluation": "0d94e9ec…" }
]
```

- **`objectifs_mer`** — objectifs que le référentiel traite en MER (codes figés au
  verrouillage) : `partie` de l'objectif, `nb_seances` (séances de **mise en route**, celles
  de l'objectif dans l'atelier), `test_court` = id de l'évaluation (type `test_court`)
  rattachée à l'objectif, ou `null`. Ces objectifs restent dans `sequences` (même structure,
  mêmes codes) mais **sortent des documents de leur séquence** (livret, plan de travail,
  fiches de cours, corrigés, évaluations allégées, TP/AC/AT dont tous les objectifs sont en
  MER) ; leurs documents propres sont publiés dans leur **partie** : « Mise en route —
  fiches de cours » (`objectifs_mer_fiches_6e`), « — exercices de séance »
  (`objectifs_mer_seances_6e`), « — tests courts » (`objectifs_mer_tests_courts_6e`, sujets
  A et B), une cible par objectif (« N11/A1/A1-03 »).
- **Durée d'une partie** — `partie.nb_seances` = séances des objectifs **restants** (une
  partie dont tous les objectifs de capacité sont en MER : 0, « Cours » compris) ; la
  validation contrôle cette somme d'après `objectifs_mer`.
- **`evaluations`** (E7) — une évaluation allégée ne liste plus les objectifs en MER et dure
  10 min par objectif restant ; une évaluation dont tous les objectifs sont en MER n'y est
  plus, sauf le **test court d'un objectif en MER** (programmé les jours d'évaluation ; ses
  sujets : document « Mise en route — tests courts ») ; `cartes` : vide (les cartes ne
  servent qu'avec Leitner).
- **`tests_courts_objectifs`** — tout test court rattaché à un objectif du document
  (atelier Objectif, `evaluations.objectif_id`), objectif en MER ou non (6e : tests courts
  convertis par `outils/convertir_tests_courts_6e.py`).
- **Mode de mise en route** — un principal qui coche des objectifs en MER est en mode
  `progression` **sans** `mer` (pas de référentiel de MER séparé : `{"mode": "progression"}`).
- **v0.62.3 (modèle unique, MU2)** — dans l'appli, le mode s'appelle désormais
  `objectifs_mer` (« objectifs traités en MER ») ; **le nom ne voyage pas changé** : le
  format d'échange écrit toujours `progression` (formats 1.7 à 1.9 inchangés, schéma
  inchangé, empreinte des référentiels figés identique, appli de classe 1.9 compatible) ;
  l'import range `progression` en `objectifs_mer`. Un `mer` n'apparaît plus que pour un
  référentiel d'avant (2026_N09 ↔ 2026_N09b).
- **Côté classe** — tables `referentiel_objectifs_mer_publies` et
  `referentiel_tests_courts_publies` ; rapport d'import (« … objectif(s) traité(s) en mise en
  route », « … test(s) court(s) rattaché(s) à un objectif ») ; lecture
  (`donnees_progression` : clés `objectifs_mer`, `tests_courts_objectifs`). La programmation
  (tests courts les jours d'évaluation, blocs de séances de MER) vient avec les progressions
  (v0.62.3 et suivantes).

## `types_documents`

Types utilisés par les fichiers du référentiel : `{ "id": "td_x", "libelle":
"Livret de cours" }`. Ils se définissent dans l'atelier (Système ›
Préférences) et sont publiés avec les référentiels.

## Textes

L'appli en ligne n'a pas LaTeX. Tous les textes (noms de thèmes, de
séquences, de parties et d'objectifs, critères, titres de notions et de
méthodes) sont exportés en **texte lisible** (Unicode : `\frac{1}{2}` → 1/2,
`a^2` → a², `\times` → ×, `\og … \fg` → « … », `~` → espace insécable,
`\'E` → É, `\oe uvre` → œuvre…).
Quand la source LaTeX diffère, elle est conservée à côté dans un champ
`…_latex` (`nom_latex`, `libelle_latex`, `criteres_latex`), pour un rendu
mathématique éventuel plus tard.

## Empreintes

- `empreinte` : `sha256:` + hachage SHA-256 du document en JSON canonique
  (clés triées, sans espaces, UTF-8), **sans** `exporte_le`, `exporte_par`,
  `empreinte`, `publication_figee` ni `referentiel.etat`. Deux publications
  identiques ont la même empreinte : l'appli en ligne sait qu'il n'y a rien à
  mettre à jour. Le changement d'état (verrouillé → utilisé) ne change pas
  l'empreinte.
- `structure.empreinte` : même calcul sur le seul bloc `structure`.
- `fichier.sha256` : hachage du contenu du fichier.

## Publication figée

Un référentiel **interne verrouillé ou utilisé est publié une fois pour
toutes**. À son premier export, le document est conservé dans
`data/referentiels/<id>/_publication/referentiel.json` ; les exports suivants
le resservent à l'identique (seuls l'état et les métadonnées d'export sont mis
à jour), même si les atomes ont changé depuis (cas d'un nouveau référentiel en
cours sur le même niveau). La vérification ne fige rien. Une publication
figée produite par un exporteur corrigé depuis (liste `EXPORTEURS_PERIMES`,
aujourd'hui la v0.51.1) est régénérée au prochain export. Un référentiel
externe est toujours exporté à partir de son état du moment.

## Versions

- Historique : 1.0 (v0.51.1) ; 1.1 (v0.52.1) ajoute
  `referentiel.gabarit_documents` ; 1.2 (v0.52.4) ajoute `partie.fiches` ;
  1.3 (v0.52.7) ajoute `partie.materiel` ; 1.4 (v0.54.0) range des
  documents compilés dans une partie (mises en route internes) ; 1.5
  (v0.55.0) ajoute `partie.carte_mentale` ; 1.6 (v0.56.0) ajoute
  `partie.facultatifs` ; 1.7 (v0.60.1) ajoute `referentiel.mise_en_route`
  (`{"mode": "aucune" | "cartes" | "progression", "mer": id}`, `mer` pour une
  progression seulement ; absent quand le mode n'est pas renseigné : document et
  empreinte inchangés) ; 1.8 (v0.62.0) ajoute `evaluations`, `cartes`,
  `dependances` (référentiels internes au modèle Fiches ; absents quand vides) ;
  1.9 (v0.62.2) ajoute `objectifs_mer`, `tests_courts_objectifs` (absents quand vides).
  Une publication figée produite en 1.0 est resservie telle quelle (sans le
  champ, donc lue `cycle4`).
- Un document déclare la plus petite version qui décrit son contenu : un
  référentiel « Notions et méthodes » reste en **1.1** (rien ne change pour
  lui, empreinte comprise) ; « Fiches de résumé par objectif » est en 1.2 ;
  un référentiel dont au moins un exercice est marqué est en 1.3 (sans
  marqueur, document et empreinte sont ceux de la v0.52.6) ; un référentiel
  qui a des documents compilés de partie (mises en route internes) est en 1.4
  (aucun référentiel existant : document et empreinte inchangés) ; un
  référentiel dont au moins une partie a une carte mentale est en 1.5 (sans
  carte : document et empreinte inchangés) ; un référentiel dont au moins un exercice est
  de mention F est en 1.6 (tout à O : document et empreinte inchangés) ; un référentiel
  principal dont le mode de mise en route est renseigné est en 1.7 ; un référentiel qui
  publie au moins un des trois blocs de données de progression est en 1.8 ; un référentiel
  qui publie `objectifs_mer` ou `tests_courts_objectifs` est en 1.9.
- `format_version` = `majeure.mineure`. Ajout d'un champ **facultatif** :
  version mineure (1.1, 1.2…) ; changement incompatible : version majeure
  (2.0).
- Un lecteur refuse une version majeure qu'il ne connaît pas. Le schéma v1 est
  strict (champs inconnus refusés) : il est mis à jour à chaque version mineure.
- **Compatibilité ascendante (décision v0.62.0) : refus propre, jamais d'import partiel.**
  Une appli de classe d'avant la v0.62.0 (format 1.7) **refuse le paquet entier** qui
  contient un document 1.8 (« Le paquet est invalide : rien n'a été importé. » ;
  « champ inconnu « evaluations » », « « cartes » », « « dependances » ») : rien n'est
  importé, aucune donnée n'est perdue. Un document sans les blocs (1.7 et moins) passe
  toujours. Depuis la v0.62.0, une version mineure plus récente que celle de l'appli
  (1.9…) est refusée avec un seul message clair (« format_version 1.9 plus récent que
  cette appli (format 1.8) : mettre à jour l'appli avant d'importer ce référentiel »),
  avant le schéma. **Mettre à jour l'appli de classe avant de publier en 1.8.**
- **1.9 (v0.62.2)** : une appli de classe 1.8 (v0.62.0, v0.62.1) refuse un document 1.9
  avec le message « format_version 1.9 plus récent que cette appli (format 1.8) … » (rien
  n'est importé). **Mettre à jour l'appli de classe avant de publier en 1.9.**

## Validation

`services.format_referentiel.valider(doc)` renvoie la liste des erreurs (vide
= valide) :

1. conformité au schéma `schemas/referentiel-1.json` (validateur interne,
   sans dépendance ; les tests vérifient aussi avec la bibliothèque
   `jsonschema`) ;
2. cohérence : version majeure, codes uniques (thèmes, séquences, parties,
   objectifs, `ref` des documents), thème de chaque séquence connu, séquences
   présentes dans le découpage, types de documents déclarés, empreintes
   exactes ; 1.8 : parties, objectifs et documents des trois blocs connus, ids
   uniques, pas de sujet C pour un test court, pas de dépendance d'une partie
   sur elle-même ; 1.9 : objectifs et parties de `objectifs_mer` connus, sans
   doublon ; objectifs de `tests_courts_objectifs` connus, une évaluation une fois ;
   durée des parties sans les objectifs en MER.

## Dans l'appli

- Conception › Niveau › Référentiel : sous le nom du référentiel choisi,
  **Exporter (JSON)** (téléchargement) et **Vérifier** (format valide,
  nombre de séquences, parties et documents, documents sans fichier,
  empreinte, publication figée).
- Routes (profil atelier ou complet) :
  `GET /api/publication/referentiels/<id>.json`,
  `GET /api/publication/referentiels/<id>/verification`.
