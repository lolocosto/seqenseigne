#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/methodes_vers_fiches.py — v0.62.2

« Méthode = objectif » (décision du 6 décembre, 16 h 49) : reprend les **atomes Méthode**
existants dans la **fiche de cours** de l'objectif correspondant du référentiel 2027-2028,
décisions MF2 à MF4 de `services/methodes_fiches.py`.

  - correspondance : `outils/methodes_objectifs_2027.json` (extrait des inventaires de
    l'étape 3 de la 4e, de la 5e et de la 3e) ;
  - une méthode citée par un seul objectif est reprise : lien enregistré (table
    `objectif_methodes_reprises`, affiché dans l'atelier Objectif) ; la fiche de cours
    existante n'est **jamais modifiée** (elle a été rédigée à partir de la méthode par les
    lots) ; un objectif sans fiche de cours en reçoit une (en cours), faite du corps de la
    méthode ;
  - sans perte : aucune méthode, aucune fiche, aucun lien supprimé ou modifié ; les
    anciens référentiels « Notions et méthodes » et leurs PDF figés ne changent pas ;
  - rapport : méthodes **à trancher** (citées par plusieurs objectifs : ajouter
    `"principale": true` à la citation retenue dans le fichier JSON, puis relancer),
    méthodes **sans objectif** 2027-2028, éléments introuvables ;
  - essai à blanc (défaut) : rien n'est écrit (pas même la table) ;
  - --apply : sauvegarde .db (`sauvegardes\avant_methodes_fiches_<date>.db`), une
    transaction, rapport `sauvegardes\methodes_fiches_<date>.txt`.
Idempotent : un second passage ne reprend rien de plus.

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\methodes_vers_fiches.py
    ..\outils\python\python.exe .\outils\methodes_vers_fiches.py --apply
Options : --db CHEMIN (défaut : base du profil atelier), --yes, --correspondance FICHIER.

Codes de sortie : 0 succès / essai, 1 annulé, 2 refus (base), 3 erreur (rien n'est écrit).
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

RACINE_APPLI = Path(__file__).resolve().parent.parent
if str(RACINE_APPLI) not in sys.path:          # lancement par chemin (Windows)
    sys.path.insert(0, str(RACINE_APPLI))

from services import methodes_fiches as mf     # noqa: E402

VERSION = "0.62.2"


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
    cible = _nom_libre(d / f"avant_methodes_fiches_{datetime.now():%Y-%m-%d_%H%M%S}.db")
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    dst = sqlite3.connect(cible)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return cible


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reprendre les méthodes dans les fiches de cours "
                                             "(« méthode = objectif », v0.62.2)")
    ap.add_argument("--apply", action="store_true", help="applique (sinon essai à blanc)")
    ap.add_argument("--yes", action="store_true", help="sans confirmation")
    ap.add_argument("--db", help="chemin de la base (défaut : base du profil atelier)")
    ap.add_argument("--correspondance", help="fichier JSON (défaut : "
                                             "outils/methodes_objectifs_2027.json)")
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
    try:
        corr = mf.charger_correspondance(args.correspondance)
    except mf.MethodesFichesErreur as e:
        print(str(e))
        return 2

    def ouvrir():
        c = sqlite3.connect(db)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        return c

    conn = ouvrir()
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"objectifs", "methodes", "fiches_resume"} <= tables:
            print("Base sans objectifs ni méthodes (base de classe ?) : rien à faire.")
            return 2
        p = mf.plan(conn, corr)
        conn.rollback()                    # rien à annuler : le plan n'écrit rien
        print()
        print(mf.texte_plan(p, appliquer_=False))
        nouvelles = [r for r in p["reprises"] if not r["deja"]]
        if not args.apply:
            print("\n(essai à blanc : rien n'a été écrit — relancer avec --apply pour appliquer)")
            return 0
        if not nouvelles:
            print("\nRien à reprendre.")
            return 0
        if not args.yes:
            rep = input(f"\nEnregistrer {len(nouvelles)} reprise(s) ? [o/N] ").strip().lower()
            if rep not in ("o", "oui", "y", "yes"):
                print("Annulé.")
                return 1
        conn.close()
        sauvegarde = sauvegarder(db)
        print(f"\nSauvegarde : {sauvegarde}")
        conn = ouvrir()
        try:
            p = mf.appliquer(conn, corr)
            conn.commit()
        except Exception as ex:
            conn.rollback()
            print(f"\nErreur, rien n'a été écrit dans la base : {ex}")
            return 3
        texte = mf.texte_plan(p, appliquer_=True)
        chemin = _nom_libre(db.parent / "sauvegardes" /
                            f"methodes_fiches_{datetime.now():%Y-%m-%d_%H%M%S}.txt")
        chemin.write_text(f"methodes_vers_fiches {VERSION}\nBase : {db}\n"
                          f"Sauvegarde : {sauvegarde}\n\n{texte}\n", encoding="utf-8")
        print(f"\n{texte}\n\n{p['ecrites']} reprise(s) enregistrée(s). Rapport : {chemin}")
        print("Vue : Ateliers › portée Séquence › Objectif › l'objectif › « Méthodes reprises ».")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
