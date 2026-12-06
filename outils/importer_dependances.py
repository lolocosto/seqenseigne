#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/importer_dependances.py — v0.62.0

Importe dans l'atelier les **dépendances entre parties d'un même niveau** écrites dans un
fichier JSON (format `seqenseigne.dependances`, codes de la base : parties « A2-P1 »,
objectifs « A2-03 »). Fichier par défaut : `outils\dependances_2027.json` (référentiels
2027-2028 de 6e, 5e et 4e, 2028-2029 de 3e, tirés des documents de conception).
Décisions DP1 à DP5 : `services/dependances_parties.py`.

  - essai à blanc (défaut) : ce qui serait ajouté, ce qui est déjà présent, les erreurs
    (partie ou objectif absent de la base, cycle) ; rien n'est écrit ;
  - --apply : sauvegarde .db (`sauvegardes\avant_dependances_<date>.db`), une transaction,
    rapport `sauvegardes\dependances_<date>.txt`.
Idempotent : un second passage n'ajoute rien (« déjà présente »). Une dépendance de la base
absente du fichier est signalée et gardée (elle se retire dans l'atelier Référentiel ›
Dépendances).

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\importer_dependances.py
    ..\outils\python\python.exe .\outils\importer_dependances.py --apply
Options : --fichier CHEMIN, --niveau N11 (répétable), --db CHEMIN (défaut : base du profil
atelier), --yes.

Codes de sortie : 0 succès / essai, 1 annulé, 2 refus (base, fichier), 3 erreur (rien n'est
écrit). Des entrées en erreur n'empêchent pas les autres : elles sont rapportées (code 0).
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

from services import dependances_parties as dp     # noqa: E402

VERSION = "0.62.0"
FICHIER_DEFAUT = Path(__file__).resolve().parent / "dependances_2027.json"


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


def sauvegarder(db: Path) -> Path:
    d = db.parent / "sauvegardes"
    d.mkdir(parents=True, exist_ok=True)
    cible = _nom_libre(d / f"avant_dependances_{datetime.now():%Y-%m-%d_%H%M%S}.db")
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    dst = sqlite3.connect(cible)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return cible


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Importer les dépendances entre parties "
                                             "(v0.62.0)")
    ap.add_argument("--fichier", help="fichier JSON (défaut : outils/dependances_2027.json)")
    ap.add_argument("--niveau", action="append", help="niveau à importer (N09…N12), répétable")
    ap.add_argument("--apply", action="store_true", help="applique (sinon essai à blanc)")
    ap.add_argument("--yes", action="store_true", help="sans confirmation")
    ap.add_argument("--db", help="chemin de la base (défaut : base du profil atelier)")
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
    fichier = Path(args.fichier).resolve() if args.fichier else FICHIER_DEFAUT
    try:
        donnees = json.loads(fichier.read_text(encoding="utf-8"))
        dp.lire_fichier(donnees)
    except (OSError, ValueError) as ex:
        print(f"Fichier illisible : {fichier} ({ex})")
        return 2
    print(f"Base : {db}\nFichier : {fichier}")
    conn = sqlite3.connect(db)
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        dp.migrer(conn)
        if not dp.disponible(conn):
            print("Base sans parties de séquence (base de classe ?) : rien à faire.")
            return 2
        conn.commit()
        niveaux = [n.strip().upper() for n in (args.niveau or [])] or None
        rapport = dp.importer(conn, donnees, niveaux, appliquer=False)
        print()
        print(dp.texte_import(rapport, appliquer=False))
        if not args.apply:
            print("\n(essai à blanc : rien n'a été écrit — relancer avec --apply pour appliquer)")
            return 0
        if not rapport["nb_ajoutees"]:
            print("\nRien à ajouter.")
            return 0
        if not args.yes:
            rep = input(f"\nAjouter {rapport['nb_ajoutees']} dépendance(s) ? [o/N] ").strip().lower()
            if rep not in ("o", "oui", "y", "yes"):
                print("Annulé.")
                return 1
        conn.close()
        sauvegarde = sauvegarder(db)
        print(f"\nSauvegarde : {sauvegarde}")
        conn = sqlite3.connect(db)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            rapport = dp.importer(conn, donnees, niveaux, appliquer=True)
            conn.commit()
        except Exception as ex:
            conn.rollback()
            print(f"\nErreur, rien n'a été écrit dans la base : {ex}")
            return 3
        texte = dp.texte_import(rapport, appliquer=True)
        chemin = _nom_libre(db.parent / "sauvegardes" /
                            f"dependances_{datetime.now():%Y-%m-%d_%H%M%S}.txt")
        chemin.write_text(f"importer_dependances {VERSION}\nBase : {db}\nFichier : {fichier}\n"
                          f"Sauvegarde : {sauvegarde}\n\n{texte}\n", encoding="utf-8")
        print(f"\n{texte}\n\nDépendances importées. Rapport : {chemin}")
        print("Vue : atelier Référentiel › le référentiel › onglet « Dépendances ». "
              "Référentiel verrouillé déjà publié : outils\\completer_publication_1_8.py.")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
