#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/completer_publication_1_8.py — v0.62.0

Ajoute à la **publication figée** d'un référentiel interne verrouillé ou utilisé
(`referentiels\<id>\_publication\referentiel.json`, resservie à l'identique à chaque paquet)
les données de progression du format 1.8 : évaluations et tests courts des parties, cartes
d'automatisme, dépendances entre parties. Rien d'autre ne change (structure, objectifs,
documents, PDF figés) ; l'empreinte est recalculée, l'ancienne publication est gardée à côté
(`referentiel_avant_1_8_<date>.json`). Le prochain paquet porte ces données (« mise à jour »
côté classe). Décisions E1 à E5 : `services/donnees_progression.py`.

Pourquoi : seuls les référentiels internes figés se publient, et leur publication est figée
au premier export. Un référentiel exporté avant la v0.62.0 resterait en 1.7.

Modes :
  sans --ref : liste des référentiels figés et de ce qu'il y aurait à compléter ;
  --ref ID : essai à blanc (défaut) ;
  --ref ID --apply : écrit la publication figée (la base n'est pas modifiée).
Idempotent : un second passage répond « rien à compléter ».

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\completer_publication_1_8.py
    ..\outils\python\python.exe .\outils\completer_publication_1_8.py --ref 2027_N11
    ..\outils\python\python.exe .\outils\completer_publication_1_8.py --ref 2027_N11 --apply
Options : --db CHEMIN (défaut : base du profil atelier ; les publications sont dans son
dossier), --yes.

Codes de sortie : 0 succès / essai / rien à faire, 1 annulé, 2 refus (base, référentiel non
concerné), 3 erreur (rien n'est écrit).
"""

from __future__ import annotations

import argparse
import sqlite3
import sys
from pathlib import Path

RACINE_APPLI = Path(__file__).resolve().parent.parent
if str(RACINE_APPLI) not in sys.path:          # lancement par chemin (Windows)
    sys.path.insert(0, str(RACINE_APPLI))

from services import donnees_progression as dpg     # noqa: E402


def resoudre_base(db: str | None) -> Path:
    if db:
        return Path(db).resolve()
    from services.bascule import NOM_DB, dossier_par_defaut
    return dossier_par_defaut(RACINE_APPLI, "atelier") / NOM_DB


def _connexion(db: Path) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def lister(db: Path) -> int:
    c = _connexion(db)
    try:
        refs = [r[0] for r in c.execute(
            "SELECT id FROM referentiel_niveaux WHERE etat IN ('verrouille', 'utilise') "
            "AND COALESCE(source, 'interne') <> 'externe' ORDER BY niveau, id")]
        print("\nRéférentiels figés (internes) :")
        for rid in refs:
            e = dpg.completer_publication(c, rid, db.parent)
            if not e["applicable"]:
                print(f"  {rid:<12} {e['etat']:<10} — rien à faire : {e['raison']}")
            elif e["changements"]:
                print(f"  {rid:<12} {e['etat']:<10} — à compléter : "
                      f"{', '.join(e['changements'])}")
            else:
                print(f"  {rid:<12} {e['etat']:<10} — publication figée à jour "
                      f"({dpg.texte_resume(e['avant'])})")
    finally:
        c.close()
    print("\nDétail et application : --ref ID (essai à blanc), puis --ref ID --apply.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Compléter la publication figée d'un référentiel "
                                             "(format 1.8, v0.62.0)")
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
    c = _connexion(db)
    try:
        e = dpg.completer_publication(c, ref_id, db.parent)
    except dpg.DonneesErreur as ex:
        print(f"\n{ex}")
        return 2
    finally:
        c.close()
    print()
    print(dpg.texte_completer(e))
    if not e["applicable"]:
        return 2
    if not e["changements"]:
        return 0
    if not args.apply:
        print("\n(essai à blanc : rien n'a été écrit — relancer avec --apply pour appliquer)")
        return 0
    if not args.yes:
        rep = input(f"\nCompléter la publication figée de {ref_id} ? [o/N] ").strip().lower()
        if rep not in ("o", "oui", "y", "yes"):
            print("Annulé.")
            return 1
    c = _connexion(db)
    try:
        e = dpg.completer_publication(c, ref_id, db.parent, appliquer=True)
    except dpg.DonneesErreur as ex:
        print(f"\nErreur, rien n'a été écrit : {ex}")
        return 3
    finally:
        c.close()
    print()
    print(dpg.texte_completer(e))
    print("\nPublication : Tableau de bord › tuile « Publication » › cocher le référentiel › "
          "« Créer le paquet » ; côté classe : Système › Administration › « Import de "
          "référentiels » › Analyser, puis Importer.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
