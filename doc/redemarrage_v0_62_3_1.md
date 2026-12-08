# Redémarrage v0.62.3.1 — correctif : les séquences de 6e converties se valident

Delta par rapport à def01a7 (origin/main = v0.62.3). Brief : `col4/BRIEF_V06231.md`.
**Paquet LaTeX inchangé** (`seqenseigne-style6e` v0.16). **Format d'échange inchangé** (1.9).
**Base inchangée** (aucune migration). Atelier seulement ; aucun document produit ne change.

## Signalement (7 décembre, 6 h 48)

Après la conversion des mises en route de 6e (v0.62.3, `outils/convertir_mer_6e.py`) : « La
séquence F1 ne se valide pas parce que les exercices ne sont pas rattachés aux objectifs. »

## Constat (copie de la base 6e du 3 décembre, conversion du journal de la v0.62.3)

Les exercices **sont** rattachés (catégorie MER, série MR, avec les questions EV et les AC) ;
c'est le contrôle de validation d'une séquence au modèle « Fiches »
(`services/v2_edition.py::_valider_sequence_hook`) qui exigeait, pour chaque objectif, des
exercices **Entraînement (EN)** et **Approfondissement (AP)** et une fiche de cours qui le
**désigne**. Messages exacts, après conversion :

- F1 : « L'objectif 02 n'a pas d'exercice dans la série Entraînement (EN), Approfondissement
  (AP). » (de même 03, 04, 12, 13, 22, 23, 32) ; « L'objectif 23 n'a pas de fiche de cours. »
  (fiche partagée avec F1-22 : partie à deux objectifs) ;
- mêmes raisons pour **A1** (06), **A3** (02, 04, 05, 15, 32, 33), **B1** (05), **B4** (03,
  22, 23 ; 23 sans fiche désignée), **C1** (03), **D1** (06, 07, 08, 12, 13 ; 13 sans fiche
  désignée). Les autres séquences de 6e se validaient et se valident toujours.

Les objectifs « Cours » des parties créées par la conversion avaient bien nom et critères
(repris de l'objectif « Cours » du niveau) ; les critères F et A des 25 objectifs convertis
étaient remplis (ceux des anciennes mises en route : l'objectif garde sa ligne).

## Décisions

- **VM1 Objectif de mise en route** (`services/objectifs_mer.py::est_objectif_de_mise_en_route`,
  hook de `v2_edition`) — au modèle « Fiches », un objectif dont les exercices sont
  uniquement de la catégorie MER (au moins un MR ; EV = questions de test court et AC =
  activités complémentaires admis, aucune autre série) est valide avec : sa **fiche de
  cours** (celle qui le désigne ou, à défaut, celle de sa partie par `objectif_fiches`), son
  **test court** (le sien ou celui de sa partie), **au moins un exercice MR** — règle OM4 de
  la v0.62.1 (`manques_objectif`) — et, comme les autres, un nom et ses **critères F et A**
  (E seulement s'il a des exercices E). Message : « L'objectif 03 (objectif de mise en route)
  n'a pas de test court. »
- **Objectif mixte** (F/A… et MR) : règle ordinaire. **Modèle « Notions et méthodes »**
  (cycle 4), séquences Mnn d'avant : inchangés.
- **Choix signalé** : la règle VM1 vaut pour tout objectif de ce type au modèle Fiches, pas
  seulement pour ceux issus de la conversion (un objectif de mise en route créé plus tard
  dans l'atelier se valide de la même façon). Vérifié : sur les bases d'essai (6e du
  3 décembre non convertie, 3e du 1er décembre, atelier du 17 novembre), aucune séquence ne
  change de résultat ; seules changent A1, A3, B1, B4, C1, D1, F1 après conversion.
- **CV9 Séquences validables** (`services/conversion_mer_6e.py`, outil
  `outils/convertir_mer_6e.py`) — la conversion complète ce que VM1 demande :
  - critères F et A vides d'un objectif converti : repris de l'instantané de l'ancienne mise
    en route (`referentiel_objectifs` d'un référentiel de MER de N09 qui l'a, le plus
    récent), sinon **valeur sobre** signalée « à revoir » (F : « Réussit seul les exercices
    de mise en route. » ; A : « Réussit le test court. ») ; un critère rempli ne change
    jamais ;
  - nom et critères F, A vides de l'objectif « Cours » des parties qui reçoivent ces
    objectifs : ceux de l'objectif « Cours » du niveau, sinon les valeurs habituelles ;
  - test court encore libre : rattaché (CV5) ;
  - fiche de cours ou exercice MR absents : signalés « à faire dans l'atelier » (rien
    d'inventé).
  Le rapport (essai à blanc comme `--apply`) se termine par le **contrôle de validation des
  séquences touchées**, simulé dans une transaction annulée (rien n'est écrit).
- **Repassage** sur une base déjà convertie (idempotent) : plus de séquence Mnn, mais des
  compléments à faire → « Déjà convertie : compléments à faire » (essai à blanc, puis
  `--apply` avec sauvegarde `sauvegardes\avant_conversion_mer_6e_<date>.db`, journal
  `complement_mer_6e_<date>.json` / `.txt`) ; sinon « Rien à faire. » avec le contrôle de
  validation. Sur la base convertie par la v0.62.3 : rien à faire (critères déjà remplis),
  les sept séquences sont validables avec l'appli v0.62.3.1.

## Ce que Laurent fait (Windows, depuis `appli\`)

1. Déployer le zip (remplace les fichiers de `appli\`), fermer l'appli si elle tourne.
2. Repasser l'outil sur la base déjà convertie, à blanc :
   `..\outils\python\python.exe .\outils\convertir_mer_6e.py`
   → « Rien à faire » ou la liste des compléments, puis « Contrôle de validation des
   séquences touchées : A1, A3, B1, B4, C1, D1, F1 : validable ».
3. S'il propose des compléments : `..\outils\python\python.exe .\outils\convertir_mer_6e.py --apply`
   (confirmer par `o`) ; revoir ensuite les critères marqués « valeur sobre, à revoir ».
4. Relancer l'appli (`lancer.bat`), Ateliers › séquence F1 › **Valider** ; de même A1, A3,
   B1, B4, C1, D1.

## Fichiers

`services/v2_edition.py` (hook), `services/objectifs_mer.py` (VM1),
`services/conversion_mer_6e.py` (CV9), `outils/convertir_mer_6e.py`,
`tests/test_v0_62_3_1_validation_mer.py` (14 tests), `doc/redemarrage_v0_62_3_1.md`,
`doc/ETAT_COURANT.md`, `doc/ROADMAP.md`, `paquet/CHANGELOG.md`, `MANIFEST.md5`.
