#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/convertir_mer_6e.py — v0.62.3

Convertit les **mises en route de 6e** (séquences M01 à M07 de l'atelier, ancien modèle à
deux référentiels) en **objectifs traités en MER** du référentiel unique : décisions CV1 à
CV8 de `services/conversion_mer_6e.py` (décisions de Laurent du 6 décembre, 22 h 40 –
22 h 43 ; `doc/redemarrage_v0_62_3.md`).

  - crée la séquence F1 « Grandeurs et mesures » (thème F du cycle 3) et les parties
    nécessaires (avec leur objectif « Cours ») ;
  - rattache chaque objectif de M01–M07 à la séquence / partie de sa notion, sous le code
    de `outils/correspondance_mer_6e.json` (code d'origine rendu quand il existe : A3-02,
    A3-32, A3-33, C1-03…) ; l'objectif garde son identifiant ;
  - ses exercices de séance deviennent ses exercices MR, sa fiche de partie devient sa fiche
    de cours, ses tests courts restent rattachés ;
  - les séquences Mnn passent en archive (X21 à X27) : rien n'est supprimé ;
  - rien ne change pour les référentiels figés ni leurs PDF figés (contrôlé) ;
  - essai à blanc (défaut) : rapport de chaque déplacement, rien n'est écrit ;
  - --apply : sauvegarde .db (`sauvegardes\avant_conversion_mer_6e_<date>.db`), une
    transaction, journal `sauvegardes\conversion_mer_6e_<date>.json` et rapport `.txt`.
Idempotent : une fois convertie, « rien à faire ». Retour arrière : la sauvegarde.

Préalable : annuler les référentiels de mises en route encore modifiables (interne
2026_N09b ; externe M2026_N09, décision du 6 décembre) — Ateliers › Référentiel ›
« Annuler ce référentiel ».

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\convertir_mer_6e.py
    ..\outils\python\python.exe .\outils\convertir_mer_6e.py --apply
Options : --db CHEMIN (défaut : base du profil atelier), --correspondance FICHIER, --yes.

Codes de sortie : 0 succès / essai / rien à faire, 1 annulé, 2 refus (base, préalables,
correspondance), 3 erreur (rien n'est écrit).
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

RACINE_APPLI = Path(__file__).resolve().parent.parent
if str(RACINE_APPLI) not in sys.path:          # lancement par chemin (Windows)
    sys.path.insert(0, str(RACINE_APPLI))

from services import conversion_mer_6e as cv   # noqa: E402

VERSION = "0.62.3"


def resoudre_base(db: str | None) -> Path:
    if db:
        return Path(db).resolve()
    from services.bascule import NOM_DB, dossier_par_defaut
    return dossier_par_defaut(RACINE_APPLI, "atelier") / NOM_DB


def _nom_libre(p: Path) -> Path:
    k, q = 1, p
    while q.exists():
        k += 1
        q = p.with_name(f"{p.stem}_{k}{p.suffix}")
    return q


def sauvegarder(db: Path, horodatage: str) -> Path:
    d = db.parent / "sauvegardes"
    d.mkdir(parents=True, exist_ok=True)
    cible = _nom_libre(d / f"avant_conversion_mer_6e_{horodatage}.db")
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    dst = sqlite3.connect(cible)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return cible


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convertir les mises en route de 6e en objectifs "
                                             "traités en MER (v0.62.3)")
    ap.add_argument("--apply", action="store_true", help="applique (sinon essai à blanc)")
    ap.add_argument("--yes", action="store_true", help="sans confirmation")
    ap.add_argument("--db", help="chemin de la base (défaut : base du profil atelier)")
    ap.add_argument("--correspondance", help="fichier de correspondance (défaut : "
                                             "outils/correspondance_mer_6e.json)")
    args = ap.parse_args(argv)
    for flux in (sys.stdout, sys.stderr):
        try:
            flux.reconfigure(encoding="utf-8")
        except Exception:
            pass
    db = resoudre_base(args.db)
    if not db.is_file():
        print(f"Base introuvable : {db}")
        return 2
    print(f"Base : {db}")

    def ouvrir():
        c = sqlite3.connect(db)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        return c

    conn = ouvrir()
    try:
        try:
            plan = cv.planifier(conn, chemin=args.correspondance)
        except cv.ConversionErreur as e:
            print(f"Refus : {e}")
            return 2
        conn.rollback()                        # le plan n'écrit rien
        print()
        print(cv.rapport_texte(plan))
        if plan["etat"] == "rien_a_faire":
            return 0
        if plan["refus"]:
            print("Refus : rien n'a été écrit (voir « REFUS » ci-dessus).")
            return 2
        if not args.apply:
            print("(essai à blanc : rien n'a été écrit — relancer avec --apply pour appliquer)")
            return 0
        if not args.yes:
            rep = input(f"Convertir {len(plan['objectifs'])} objectif(s) de mise en route ? "
                        "[o/N] ").strip().lower()
            if rep not in ("o", "oui", "y", "yes"):
                print("Annulé.")
                return 1
        conn.close()
        horodatage = f"{datetime.now():%Y-%m-%d_%H%M%S}"
        sauvegarde = sauvegarder(db, horodatage)
        print(f"Sauvegarde : {sauvegarde}")
        journal = _nom_libre(db.parent / "sauvegardes" / f"conversion_mer_6e_{horodatage}.json")
        conn = ouvrir()
        try:
            plan = cv.planifier(conn, chemin=args.correspondance)
            res = cv.appliquer(conn, plan, journal_nom=journal.name)
            conn.commit()
        except Exception as ex:
            conn.rollback()
            print(f"\nErreur, rien n'a été écrit dans la base : {ex}")
            return 3
        journal.write_text(json.dumps({"version": VERSION, "base": str(db),
                                       "sauvegarde": str(sauvegarde), "plan": plan,
                                       "resultat": res}, ensure_ascii=False, indent=1,
                                      default=str), encoding="utf-8")
        texte = cv.rapport_texte(plan, res)
        rapport = journal.with_suffix(".txt")
        rapport.write_text(f"convertir_mer_6e {VERSION}\nBase : {db}\nSauvegarde : "
                           f"{sauvegarde}\n\n{texte}", encoding="utf-8")
        print(f"Conversion faite. Journal : {journal}\nRapport : {rapport}")
        print("Suite : Ateliers › Référentiel › créer le référentiel de 6e (mode « objectifs "
              "traités en MER »), puis « Cocher les objectifs issus des anciennes mises en "
              "route ».")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
