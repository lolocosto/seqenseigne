#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/migrer_sujet_c.py — v0.61.1

Sujet C (rattrapage) des évaluations (décision de Laurent du 25 novembre,
`doc/redemarrage_v0_61_1.md`, décisions C1 et C2) : le sujet C de chaque
exercice d'évaluation (série EV) se range, comme le sujet B, dans l'exercice
lui-même, dans deux colonnes nouvelles de la table `exercices` :
`sujet_c_enonce` et `sujet_c_corrige` (texte, vide = sujet C non rédigé).

La migration **ajoute ces deux colonnes, vides**, et rien d'autre : aucun
contenu existant n'est lu ni réécrit, aucun `mtime` ne change, les sujets A
et B sont identiques avant / après (rien à recompiler). Elle se fait d'elle-
même au démarrage de l'appli (v0.61.1) et à l'import des lots ; cet outil
permet de la voir avant (essai à blanc) et de la faire avec une sauvegarde.
L'essai à blanc compte aussi les évaluations (hors tests courts) et les
exercices EV qui attendent un sujet C. Une base déjà migrée : « rien à
faire ».

Modes : essai à blanc (défaut, copie en mémoire, rien n'est écrit) ;
--apply (sauvegarde .db dans `sauvegardes\`, une transaction).

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\migrer_sujet_c.py
    ..\outils\python\python.exe .\outils\migrer_sujet_c.py --apply
Options : --db CHEMIN, --yes.

Codes de sortie : 0 succès / essai / rien à faire, 1 annulé, 2 base
introuvable, 3 erreur (rien n'est écrit).
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

RACINE_APPLI = Path(__file__).resolve().parent.parent
if str(RACINE_APPLI) not in sys.path:
    sys.path.insert(0, str(RACINE_APPLI))


def bilan(conn) -> dict:
    """Évaluations (hors tests courts) et exercices EV qui attendent un
    sujet C, sur une base migrée (ou une copie migrée)."""
    from services import evaluations_v2 as ev2
    from services import sujet_c as sc
    evals = conn.execute("SELECT id, niveau FROM evaluations ORDER BY niveau, numero").fetchall()
    par_niveau: dict = {}
    for eid, niveau in evals:
        if ev2.colonnes_presentes(conn) and ev2.type_evaluation(conn, eid) == "test_court":
            continue
        e = sc.etat_evaluation(conn, eid)
        if not e["exercices"]:
            continue
        d = par_niveau.setdefault(niveau, {"evaluations": 0, "completes": 0, "exercices": 0,
                                           "rediges": 0})
        d["evaluations"] += 1
        d["completes"] += 1 if e["complet"] else 0
        d["exercices"] += e["exercices"]
        d["rediges"] += e["rediges"]
    return par_niveau


def rapport_texte(manquantes: list, par_niveau: dict, applique: bool) -> str:
    L = ["== Sujet C (rattrapage) des évaluations (v0.61.1) =="]
    if manquantes:
        L.append("  colonnes ajoutées à la table exercices (vides) : " + ", ".join(manquantes)
                 + (" — appliqué" if applique else ""))
    else:
        L.append("  rien à faire : colonnes déjà présentes (base déjà migrée)")
    L.append("  aucun contenu réécrit ; sujets A et B inchangés (rien à recompiler)")
    for niveau, d in sorted(par_niveau.items()):
        L.append(f"  {niveau} : {d['evaluations']} évaluation(s) (hors tests courts), "
                 f"{d['completes']} avec un sujet C complet ; exercices EV : {d['rediges']} "
                 f"sujet(s) C rédigé(s) sur {d['exercices']}")
    return "\n".join(L)


def resoudre_base(db: str | None) -> Path:
    if db:
        return Path(db).resolve()
    from services.bascule import NOM_DB, dossier_par_defaut
    return dossier_par_defaut(RACINE_APPLI, "atelier") / NOM_DB


def _copie_memoire(db: Path) -> sqlite3.Connection:
    src = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    mem = sqlite3.connect(":memory:")
    try:
        src.backup(mem)
    finally:
        src.close()
    return mem


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Sujet C (rattrapage) : colonnes (v0.61.1).")
    ap.add_argument("--db")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    db = resoudre_base(a.db)
    if not db.is_file():
        print(f"Base introuvable : {db}")
        return 2
    from services import sujet_c as sc
    if not a.apply:
        mem = _copie_memoire(db)
        try:
            manquantes = sc.migrer(mem)
            print(rapport_texte(manquantes, bilan(mem), False))
        finally:
            mem.close()
        print("\nEssai à blanc : rien n'est écrit. Relancer avec --apply pour appliquer.")
        return 0
    conn = sqlite3.connect(db)
    try:
        manquantes = sc.migrer(conn, appliquer=False)
        if not manquantes:
            print(rapport_texte([], bilan(conn), False))
            return 0
        print(rapport_texte(manquantes, {}, False))
        if not a.yes and input("Appliquer ? (o/N) ").strip().lower() not in ("o", "oui"):
            return 1
        d = db.parent / "sauvegardes"
        d.mkdir(parents=True, exist_ok=True)
        cible = d / f"avant_sujet_c_{datetime.now():%Y-%m-%d_%H%M%S}.db"
        dst = sqlite3.connect(cible)
        conn.backup(dst)
        dst.close()
        try:
            sc.migrer(conn)
            conn.commit()
        except Exception as e:                                  # pragma: no cover
            conn.rollback()
            print(f"Erreur, rien n'est écrit : {e}")
            return 3
        print(rapport_texte(manquantes, bilan(conn), True))
        print(f"Sauvegarde : {cible}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
