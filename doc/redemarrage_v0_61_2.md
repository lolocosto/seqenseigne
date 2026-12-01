# Redémarrage v0.61.2 — import des lots de 3e (N12) ; référentiel de 3e de 2028-2029

Delta par rapport à 9b34956 « v0.61.1 » (origin/main, déployée et poussée par Laurent). Brief :
`col4/BRIEF_V0612.md` ; décisions du 1er décembre (étape 3 de la 3e, fin de
`col4/DECISIONS_CYCLE4.md`) ; besoins : `col4/3e/besoins_appli_3e.md`. **Paquet LaTeX
inchangé** (`seqenseigne-style6e` v0.16). **Base inchangée** (aucune migration). **Format
d'échange inchangé** (1.7).

## Décisions de Laurent (1er décembre, 14 h 05)

- 1 : créer les 79 cartes de 3e (niveau de création N12).
- 3 : A3-04 réactive ce qui a été vu en 4e (carte réactivée, rappel de fiche) et va au-delà.
- 12 : **annuler 2025_N12** (Laurent, dans l'appli) avant l'archivage de N12.
- 14 : « 3e — 2028-2029 — Principal » (2028_N12), modèle Fiches avec cartes.
- 15 : 28 semaines par défaut pour les progressions de 3e (noté dans la ROADMAP, chantier
  suivi de classe).

## Ce qui change pour Laurent

### Import des lots de 3e (G1)

`outils/import_lot6e.py --niveau N12` importe les lots de `..\reference\lot3e\A2\A2.json`…
d'après `outils/objectifs_3e.json` (11 séquences, **pas de A1** : l'arithmétique est en A2 ;
cycle C04 ; thèmes et séquences du cycle lus en base, jamais écrits). Tout ce que N10 et N11
savent faire vaut pour N12 : cartes d'automatisme (niveau de création N12), `cartes_reactivees`
vers des cartes N09, N10 ou N11 (rattachées sans copie, même validées), tests courts QCM,
sujets A, B et C, encarts et clé `apres`, séances, variables, figures d'origine déjà présentes
dans `images\`, bonus de 1 point contrôlé. L'import refuse de s'appliquer tant que la
structure de 2025 de N12 n'est pas archivée (message avec la commande).

**Ordre d'import** : lots de 6e, 5e et 4e importés et validés **avant** ceux de 3e (les lots de
3e réactivent 99 cartes de ces niveaux ; carte absente : anomalie, entrée ignorée ; carte non
validée : absente des rituels).

### Archivage de N12

Rien de nouveau dans l'outil (N12 déjà pris en charge) ; aide de `--niveau` corrigée.
Vérifié sur deux copies (base de test des lots, base du 17 novembre) après suppression de
2025_N12 : 12 séquences archivées (A1 → X03, A2 → X15, A3 → X01, A4 → X05, B1 → X11,
B2 → X12, B3 → X13, C1 → X06, C2 → X07, D1 → X09, D2 → X08, E1 → X14), 385 lignes au journal,
45 empreintes identiques (instantanés N12_v2022 et N12_v2024 compris), aucune anomalie ; essai
à blanc sans écriture (empreinte de la base identique) ; second passage « rien à faire ».

**Annuler 2025_N12 dans l'appli** : un référentiel « en cours » n'a pas d'état « annulé »
accessible à la main (l'état « annulé » n'est posé qu'aux concurrents écartés au verrouillage) ;
l'action offerte est **Supprimer** (Atelier › Référentiels › « 3e — 2025-2026 — Principal »
› Supprimer), qui retire aussi ses 9 lignes de documents (cascade). Aucune progression ne
l'utilise dans les copies ; aucun instantané. Les 3e de 2027-2028 (ancien programme)
gardent N12_v2024 et ses PDF publiés.

### Référentiel « 3e — 2028-2029 — Principal » (H1)

L'année se choisit maintenant **jusqu'à deux ans d'avance** (2026-2027, 2027-2028, 2028-2029
en décembre 2026) : la v0.61.1 refusait 2028-2029 (« choisir l'année en cours ou la
suivante »). Création vérifiée : 2028_N12, modèle Fiches, option cartes, mise en route
« cartes d'automatisme », nom « 3e — 2028-2029 — Principal ». Le reste était déjà prévu pour
la 3e : gabarit (niveau affiché « 3e »), titres courts (livret, vue d'ensemble), documents
(les 14 types de 2027_N11, dont tests courts et planches par partie), noms de PDF au niveau 3e
(`livret_sequence_3e__N12__A3.pdf`, `tests_courts_3e__N12__A3__p1.pdf`…), bonus de 1 pt
(« Le bonus s'ajoute dans la limite de 10 »), durée 10 min par objectif.

## Décisions (codes cités dans le code)

- **G1** — `NIVEAUX_LOTS["N12"]` (C04, `objectifs_3e.json`, `lot3e`) ; le reste du chemin
  N10 / N11 sert tel quel.
- **H1** — `normaliser_annee_choisie` accepte l'année en cours et les deux suivantes (la
  docstring le disait déjà) ; `annees_proposees` et la liste du formulaire en proposent trois.
- G2 (28 semaines pour N12 dans les paramètres d'une progression) : **non codé**, noté dans la
  ROADMAP pour le chantier suivi de classe.

## Sorties identiques avant / après

Banc v0.61.1 → v0.61.2 (`sorties.py` : documents des référentiels, atomes, livrets, exports,
instantanés, sujets d'évaluation) : base de test des lots 7 034 sorties, base du 17 novembre
5 734 : **aucune différence**. Essais à blanc des lots actuels de 6e, 5e et 4e avec les deux
versions sur la même copie : sorties identiques.

## Commandes (Windows, depuis `appli\`)

1. Appli : Atelier › Référentiels › « 3e — 2025-2026 — Principal » › **Supprimer**.
2. Archivage de N12 :
   ```
   ..\outils\python\python.exe .\outils\archiver_structure_niveau.py --niveau N12
   ..\outils\python\python.exe .\outils\archiver_structure_niveau.py --niveau N12 --apply
   ```
   (retour arrière possible tant qu'aucun lot de 3e n'est importé : `--annuler`).
3. Appli : Atelier › Référentiels, niveau 3e : Interne, Référentiel principal, modèle
   « Fiches de résumé par objectif », case « Cartes d'automatisme rattachées aux objectifs », Année 2028-2029, mise en
   route « cartes d'automatisme » ; « + Créer », puis « Confirmer la création ».
4. Quand les lots de 3e sont dans `..\reference\lot3e` (après ceux de 6e, 5e et 4e) :
   ```
   ..\outils\python\python.exe .\outils\import_lot6e.py --niveau N12
   ..\outils\python\python.exe .\outils\import_lot6e.py --niveau N12 --apply
   ```

## Tests

`tests/test_v0_61_2_import_n12.py` (15) sur le lot d'essai `tests/donnees/lot3e_essai/A3`
(carte de 4e réactivée, cartes N12, sujet C, test court QCM, encart `apres`, séances,
variables, figure d'origine) ; mis à jour (changement voulu H1) :
`tests/test_v0_59_0_ref4e_fiches.py`, `tests_js/referentiel_4e_v0_59_0.test.js`.

pytest complet : 5 233 réussis, 8 ignorés (v0.61.1 : 5 217 + 1 échec intermittent ; +15) ;
vitest : 449 réussis (48 fichiers).
