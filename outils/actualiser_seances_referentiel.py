#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/actualiser_seances_referentiel.py — v0.61.3

Reprend dans l'instantané d'un référentiel **figé** (verrouillé ou utilisé)
les séances saisies dans l'atelier ou importées par les lots (clés `seances`,
`seances_cours`), sans rien changer d'autre : intitulés, critères, parties,
séquences, documents et PDF figés, trace du verrouillage, état. La
publication figée (`referentiels\<id>\_publication\referentiel.json`) reçoit
les mêmes séances (empreinte recalculée, ancienne copie gardée).
Décisions S1 à S5 : `services/seances_referentiel.py`.

Pourquoi : un référentiel verrouillé lit son instantané (pris au
verrouillage) ; verrouillé avant l'import des lots qui portent les séances,
sa vue d'ensemble affiche « --- » (sans séance saisie) partout.

Modes :
  sans --ref : liste des référentiels figés et de ce qu'il y aurait à
      actualiser (rien n'est écrit) ;
  --ref ID : essai à blanc (défaut) — ce qui changerait ;
  --ref ID --apply : sauvegarde .db (`sauvegardes\avant_seances_<ID>_<date>.db`),
      une transaction, rapport `sauvegardes\seances_<ID>_<date>.txt`.
Idempotent : un second passage répond « rien à actualiser ».

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\actualiser_seances_referentiel.py
    ..\outils\python\python.exe .\outils\actualiser_seances_referentiel.py --ref 2027_N11
    ..\outils\python\python.exe .\outils\actualiser_seances_referentiel.py --ref 2027_N11 --apply
Options : --db CHEMIN (défaut : base du profil atelier), --yes.

Codes de sortie : 0 succès / essai / rien à faire, 1 annulé par
l'utilisateur, 2 refus (base, référentiel non concerné), 3 erreur (rien
n'est écrit).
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

from services import seances_referentiel as sr     # noqa: E402

VERSION = "0.61.3"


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


def sauvegarder(db: Path, ref_id: str) -> Path:
    d = db.parent / "sauvegardes"
    d.mkdir(parents=True, exist_ok=True)
    cible = _nom_libre(d / f"avant_seances_{ref_id}_{datetime.now():%Y-%m-%d_%H%M%S}.db")
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    dst = sqlite3.connect(cible)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return cible


def _connexion(db: Path, lecture_seule: bool) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True) if lecture_seule else sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    return c


def lister(db: Path) -> int:
    c = _connexion(db, True)
    try:
        refs = [r[0] for r in c.execute(
            "SELECT id FROM referentiel_niveaux WHERE etat IN ('verrouille', 'utilise') "
            "AND COALESCE(source, 'interne') <> 'externe' ORDER BY niveau, id")]
        print("\nRéférentiels figés (internes) :")
        for rid in refs:
            e = sr.ecarts(c, rid)
            if not e["applicable"]:
                print(f"  {rid:<12} {e['etat']:<10} — rien à faire : {e['raison']}")
            else:
                n = sr.nb_changements(e)
                quoi = (f"séances à actualiser pour {n} objectif(s) ou partie(s) (instantané "
                        f"{e['seances_instantane']:g} → {e['seances_apres']:g})"
                        if n else "séances à jour")
                print(f"  {rid:<12} {e['etat']:<10} — {quoi}")
    finally:
        c.close()
    print("\nDétail et application : --ref ID (essai à blanc), puis --ref ID --apply.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Actualiser les séances d'un référentiel figé "
                                             "depuis l'atelier (v0.61.3)")
    ap.add_argument("--ref", help="identifiant du référentiel (ex. 2027_N11) ; sans : liste")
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
    print(f"Base : {db}")
    if not args.ref:
        return lister(db)
    ref_id = args.ref.strip()
    c = _connexion(db, True)
    try:
        e = sr.ecarts(c, ref_id)
    except sr.SeancesErreur as ex:
        print(f"\n{ex}")
        return 2
    finally:
        c.close()
    print()
    print(sr.texte(e))
    if not e["applicable"]:
        return 2
    if not sr.nb_changements(e):
        return 0
    if not args.apply:
        print("\n(essai à blanc : rien n'a été écrit — relancer avec --apply pour appliquer)")
        return 0
    if not args.yes:
        rep = input(f"\nActualiser les séances de {ref_id} ? [o/N] ").strip().lower()
        if rep not in ("o", "oui", "y", "yes"):
            print("Annulé.")
            return 1
    sauvegarde = sauvegarder(db, ref_id)
    print(f"\nSauvegarde : {sauvegarde}")
    conn = _connexion(db, False)
    try:
        e = sr.actualiser(conn, ref_id, appliquer=True)
        conn.commit()
    except Exception as ex:
        conn.rollback()
        conn.close()
        print(f"\nErreur, rien n'a été écrit dans la base : {ex}")
        return 3
    try:
        e["publication"] = sr.actualiser_publication(conn, ref_id, db.parent)
    except sr.SeancesErreur as ex:
        e["publication"] = f"publication figée NON mise à jour ({ex})"
    finally:
        conn.close()
    rapport = sr.texte(e)
    chemin = _nom_libre(db.parent / "sauvegardes" /
                        f"seances_{ref_id}_{datetime.now():%Y-%m-%d_%H%M%S}.txt")
    chemin.write_text(f"actualiser_seances_referentiel {VERSION}\nBase : {db}\n"
                      f"Sauvegarde : {sauvegarde}\n\n{rapport}\n", encoding="utf-8")
    print(f"\n{rapport}\n\nSéances actualisées. Rapport : {chemin}")
    print("Vue d'ensemble : atelier Référentiel › le référentiel › Documents à publier › "
          "« 📋 Vue d'ensemble (PDF) ».")
    return 0


if __name__ == "__main__":
    sys.exit(main())
