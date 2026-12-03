# Redémarrage v0.61.3 — séances par semaine selon le niveau ; séances d'un référentiel figé

Delta par rapport à db83de7 (origin/main = v0.61.2 déployée et poussée, doublons de la racine
supprimés). Brief : `col4/BRIEF_V0613.md` ; décisions du 3 décembre (fin de
`col4/DECISIONS_CYCLE4.md`). **Paquet LaTeX inchangé** (`seqenseigne-style6e` v0.16).
**Base inchangée** (aucune migration). **Format d'échange inchangé** (1.7). Outil d'import
des lots inchangé.

## Décisions de Laurent (3 décembre)

- **6e : 4 séances d'apprentissage du principal par semaine** (4 h 30 : 4 séances + ½ séance
  d'évaluation par semaine en moyenne ; mises en route à part) → 30 semaines = 120 séances ;
  1 semaine = 4, 2 = 8, 3 = 12. Cycle 4 inchangé : 3 séances par semaine (3e : 28 semaines).
- 4e : la vue d'ensemble du référentiel 2027-2028 affiche « séances à saisir » partout alors
  que les lots portent leurs 90 séances : à diagnostiquer et corriger.

## 1. Rythme de l'année selon le niveau (un seul endroit)

`services/rythme_niveau.py` (nouveau) est le seul endroit des **séances d'apprentissage par
semaine** (N09 : 4 ; N10, N11, N12 : 3) et des **semaines de l'année** (30 ; N12 : 28).
Fonctions : `seances_par_semaine`, `semaines_annee`, `semaines` (arrondi au plus proche,
demi au-dessus), `multiple`, `exemples` (« 4 = 1, 8 = 2, 12 = 3 »), `regle`.

Lecteurs :
- **vue d'ensemble du référentiel** : semaines d'une partie au rythme du niveau ; « * » si le
  nombre de séances n'est pas un multiple du rythme ; la phrase d'explication dit la règle
  du niveau (« à raison de 4 séances par semaine (4 = 1, 8 = 2, 12 = 3) » en 6e ; texte du
  cycle 4 inchangé au caractère près) ;
- **calendrier des rituels et des séances d'évaluation** (`progression_rituels`, gardé pour
  le chantier des progressions) : `parametres_defaut(niveau)` (6e : 4 séances par semaine ;
  3e : 28 semaines — évolution G2 de la 3e faite) ; un paramètre égal au défaut du niveau
  n'est pas enregistré ;
- infobulles « Vue d'ensemble (PDF) » et description du document : « 3 séances par semaine,
  4 en 6e ».
- Le chantier des progressions (rituels, plan d'évaluation) lira ce module : aucune autre
  constante « 3 séances = 1 semaine » ne reste dans le code (recherche faite :
  `vue_ensemble_referentiel`, `progression_rituels`, `gabarits_documents`, deux infobulles
  JS ; `decalage_progression`, `edt`, `projection_seances` comptent des semaines civiles,
  sans rapport).

**Mises en route** : la décision porte sur le principal ; un référentiel de **mises en
route** garde la règle d'avant (3 par semaine) — question ouverte notée dans la ROADMAP.

## 2. « Séances à saisir » dans la vue d'ensemble de 4e 2027-2028 : cause et correctif

### Cause

Un référentiel interne **verrouillé** (ou utilisé) ne lit plus l'atelier : sa vue
d'ensemble, comme tous ses documents figés, lit son **instantané** (`referentiel_*`), écrit
**une fois, au verrouillage** (décision RI2 de la v0.54.0 ; règle V2 de la vue d'ensemble).
« 4e — 2027-2028 — Principal » (2027_N11, créé le 17 novembre) a été verrouillé alors que les
objectifs de 4e n'avaient pas encore de séances (lots v1 du 17 novembre, sans clé
`seances`) : son instantané garde `referentiel_objectifs.nb_seances = 0` pour ses 70
objectifs. Les lots suivants (à partir de celui du 17 novembre au soir) ont bien écrit les
90 séances **dans l'atelier** (`objectifs.nb_seances`), que l'instantané ne voit pas. Rien
dans l'appli ne reprenait ces séances sans déverrouiller (ce qui retire l'instantané et la
publication figée, puis recopie les PDF figés au reverrouillage).

Reproduit (`scripts/scenario_seances.py`, copie de `atelier_copie/atelier_ro_1711.db` + les
lots de 4e livrés, dans l'ordre : 1711, 1811, 1811b, 1811c, 1811d, 1911, 1911b, 2511, état
courant) :
- verrouillé le 17 novembre puis lots importés (séquences repassées en cours) : atelier 90
  séances, instantané 0, vue d'ensemble « --- » sur les 16 parties ;
- témoin non verrouillé : vue d'ensemble 90 séances, 30 semaines ;
- autre cause possible, écartée pour Laurent : lots importés **sans** repasser A1…E1 en cours
  → « séquence-niveau N11 validée dans l'atelier, non modifiée » à chaque import, atelier à 0
  (mais alors aucun des contenus livrés depuis — tests courts, QCM, sujets C — ne serait
  arrivé). Le diagnostic se lit dans la vue d'ensemble : ligne « État : verrouillé ;
  instantané du référentiel (figé) » et, désormais, l'encadré rouge « Séances à
  actualiser ».

### Correctif — « Actualiser les séances » (décisions S1 à S5, `services/seances_referentiel.py`)

- **S1** Les séances (et les semaines qu'on en déduit) sont des données de progression, pas de
  contenu : un référentiel figé peut les reprendre de l'atelier sans être déverrouillé.
- **S2** Seuls changent `referentiel_objectifs.nb_seances` (même séquence, même code, même
  partie) et `referentiel_parties.nb_seances_R_AE` (révisions et approche ; durée d'une
  mise en route). Intitulés, critères, parties, séquences, thèmes, documents, **PDF figés**
  (`_verrouille\`), trace du verrouillage, état et dates : inchangés. Objectif absent de
  l'atelier ou déplacé : signalé, gardé ; objectif nouveau dans l'atelier : signalé, jamais
  ajouté.
- **S3** Concernés : internes verrouillés ou utilisés à instantané écrit par l'atelier.
  Refus motivé sinon (modifiable : lit déjà l'atelier ; externe ; instantané historique ;
  structure archivée, ex. 2025_N11b).
- **S4** Aperçu d'abord, puis application explicite ; idempotent.
- **S5** La **publication figée** (`referentiels\<id>\_publication\referentiel.json`,
  resservie à chaque paquet) reçoit les mêmes séances, empreinte recalculée (copie
  `referentiel_avant_seances_<date>.json` gardée) : le prochain paquet porte les séances
  (« mise à jour » côté classe, durées détaillées). Une progression déjà créée n'est pas
  recalculée.

Accès :
- **atelier Référentiel › onglet « Documents à publier »**, cadre de la vue d'ensemble :
  bouton **« ⟳ Actualiser les séances »** (référentiel verrouillé ou utilisé seulement) →
  aperçu (liste des changements) → OK ;
- **outil** `outils/actualiser_seances_referentiel.py` : sans `--ref`, liste des référentiels
  figés et de ce qu'il y a à actualiser ; `--ref ID` essai à blanc ; `--ref ID --apply`
  (sauvegarde `sauvegardes\avant_seances_<ID>_<date>.db`, rapport `.txt`) ;
- routes `GET /api/referentiels/<id>/seances` (aperçu), `POST …/seances/actualiser`
  (profil atelier) ;
- la vue d'ensemble d'un référentiel figé dont l'atelier a d'autres séances affiche
  « Séances à actualiser : … » (décision V6).

Vérifié sur la copie : 2027_N11 → 70 objectifs, 0 → 90 séances, **30 semaines**, aucune
partie sans séance ; `_verrouille\` identique ; second passage « rien à actualiser ».
**6e** : sur la même copie, A1…E1 de 6e repassées en cours, lots de 6e actuels (séances du
3 décembre, 120) importés, puis « Actualiser les séances » de 2026_N09 (verrouillé le
16 novembre) : 72 objectifs, 0 → 120 séances, **30 semaines à 4 séances**, aucune partie
hors multiple de 4.

## Sorties identiques avant / après

Banc v0.61.2 → v0.61.3 (`scripts/banc.sh`, `sorties.py` : documents des référentiels,
atomes, livrets, exports, instantanés, vues d'ensemble, paramètres des rituels) sur la base
de test des lots et sur la base du 17 novembre : seules différences, les voulues — vues
d'ensemble des référentiels **principaux de 6e** (phrase « 4 séances par semaine », semaines
à 4 séances : X2026_N09 14 séances → 4 semaines au lieu de 5) et paramètres par défaut des
rituels (6e principal : 4 séances par semaine ; 3e : 28 semaines). Cycle 4 et mises en route
identiques au caractère près.

## Commandes (Windows)

0. Appli fermée : sauvegarder `data_atelier\seqenseigne.db`, dézipper à la racine (à côté
   d'`appli\`).
1. Depuis `appli\`, diagnostic (rien n'est écrit) :
   `..\outils\python\python.exe .\outils\actualiser_seances_referentiel.py`
   → « 2027_N11 verrouille — séances à actualiser pour 70 objectif(s)… (instantané 0 → 90) ».
2. 4e : `..\outils\python\python.exe .\outils\actualiser_seances_referentiel.py --ref 2027_N11`
   (essai à blanc), puis la même commande avec `--apply`. Ou, dans l'appli : Atelier ›
   Référentiels › « 4e — 2027-2028 — Principal » › **Documents à publier** › **⟳ Actualiser
   les séances** › OK, puis **📋 Vue d'ensemble (PDF)**.
3. 6e, après l'import des lots de 6e à séances (A1…E1 de 6e repassées en cours,
   `import_lot6e.py` à blanc puis `--apply`, revalidation) : même chose avec l'identifiant
   du principal de 6e donné par la liste du point 1 (2026_N09 dans les copies).
4. Publication : le prochain paquet porte les séances (aucune autre action).
5. Si la liste du point 1 dit « référentiel modifiable » pour 2027_N11 et que sa vue reste
   vide : l'atelier n'a pas les séances (A1…E1 restées validées pendant les imports) →
   repasser A1…E1 en cours, réimporter les lots de 4e, revalider.
