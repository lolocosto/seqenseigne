#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/convertir_tests_courts_6e.py — v0.62.1

Rattache chaque **test court de 6e** à son objectif (atelier Objectif, section « Test
court ») : décision OM7 de `services/objectifs_mer.py`.

  - un test court de 6e (niveau du cycle 3) relié à un seul objectif est rattaché à cet
    objectif ; relié à plusieurs, au premier dans l'ordre des codes (les autres liens
    « objectifs évalués » restent : rien n'est retiré) ;
  - sans perte : aucune évaluation, aucun exercice, aucun lien supprimé ; ni le contenu ni
    la date de modification des tests courts ne changent : documents, PDF et publications
    identiques ;
  - les tests courts du cycle 4 (une question par carte, par partie) ne sont pas touchés :
    ils restent des ressources du module Évaluations, non programmés ;
  - essai à blanc (défaut) : liste de ce qui serait rattaché, déjà rattaché, ignoré ;
  - --apply : sauvegarde .db (`sauvegardes\avant_tests_courts_objectif_<date>.db`), une
    transaction, rapport `sauvegardes\tests_courts_objectif_<date>.txt`.
Idempotent : un second passage ne rattache rien. Retour arrière : atelier Objectif ›
« Détacher » (ou la sauvegarde).

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\convertir_tests_courts_6e.py
    ..\outils\python\python.exe .\outils\convertir_tests_courts_6e.py --apply
Options : --db CHEMIN (défaut : base du profil atelier), --yes.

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

from services import objectifs_mer as om       # noqa: E402

VERSION = "0.62.1"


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
    cible = _nom_libre(d / f"avant_tests_courts_objectif_{datetime.now():%Y-%m-%d_%H%M%S}.db")
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    dst = sqlite3.connect(cible)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return cible


def texte_plan(plan: dict, appliquer: bool) -> str:
    verbe = "rattaché(s)" if appliquer else "à rattacher"
    L = [f"Tests courts de 6e {verbe} à leur objectif : {len(plan['a_rattacher'])}"]
    for e in plan["a_rattacher"]:
        L.append(f"  - n° {e['numero']} « {e['titre']} » → {e['cible']}"
                 + (f"   ({e['raison']} : {', '.join(e['objectifs'])})" if e["raison"] else ""))
    L.append(f"Déjà rattachés : {len(plan['deja'])}")
    for e in plan["deja"]:
        L.append(f"  - n° {e['numero']} « {e['titre']} » → {e['cible']}")
    if plan["ignores"]:
        L.append(f"Ignorés (restent des ressources du module Évaluations) : "
                 f"{len(plan['ignores'])}")
        for e in plan["ignores"]:
            L.append(f"  - n° {e['numero']} « {e['titre']} » : {e['raison']}")
    L.append(f"Tests courts du cycle 4 non touchés (ressources, non programmés) : "
             f"{plan['cycle4']}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Rattacher les tests courts de 6e à leur objectif "
                                             "(v0.62.1)")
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

    def ouvrir():
        c = sqlite3.connect(db)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys = ON")
        return c

    conn = ouvrir()
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if not {"evaluations", "evaluation_objectifs", "objectifs"} <= tables:
            print("Base sans évaluations ni objectifs (base de classe ?) : rien à faire.")
            return 2
        if "type_evaluation" not in {r[1] for r in conn.execute("PRAGMA table_info(evaluations)")}:
            print("Base pas encore migrée (type des évaluations absent) : démarrer l'appli une "
                  "fois, puis relancer.")
            return 2
        plan = om.plan_conversion_tests_courts(conn)
        conn.rollback()                    # rien à annuler : le plan n'écrit rien
        print()
        print(texte_plan(plan, appliquer=False))
        if not args.apply:
            print("\n(essai à blanc : rien n'a été écrit — relancer avec --apply pour appliquer)")
            return 0
        if not plan["a_rattacher"]:
            print("\nRien à rattacher.")
            return 0
        if not args.yes:
            rep = input(f"\nRattacher {len(plan['a_rattacher'])} test(s) court(s) ? [o/N] "
                        ).strip().lower()
            if rep not in ("o", "oui", "y", "yes"):
                print("Annulé.")
                return 1
        conn.close()
        sauvegarde = sauvegarder(db)
        print(f"\nSauvegarde : {sauvegarde}")
        conn = ouvrir()
        try:
            plan = om.appliquer_conversion_tests_courts(conn)
            conn.commit()
        except Exception as ex:
            conn.rollback()
            print(f"\nErreur, rien n'a été écrit dans la base : {ex}")
            return 3
        texte = texte_plan(plan, appliquer=True)
        chemin = _nom_libre(db.parent / "sauvegardes" /
                            f"tests_courts_objectif_{datetime.now():%Y-%m-%d_%H%M%S}.txt")
        chemin.write_text(f"convertir_tests_courts_6e {VERSION}\nBase : {db}\n"
                          f"Sauvegarde : {sauvegarde}\n\n{texte}\n", encoding="utf-8")
        print(f"\n{texte}\n\nTests courts rattachés. Rapport : {chemin}")
        print("Vue : Ateliers › portée Séquence › Objectif › l'objectif › section « Test court ».")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
