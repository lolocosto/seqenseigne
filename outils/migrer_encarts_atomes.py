#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""outils/migrer_encarts_atomes.py — v0.61.0

Les encarts du livret (« Le saviez-vous ? », « Point histoire », « Les maths
dans la vraie vie », « Défi ») deviennent des ATOMES (atelier « Encarts »,
`doc/redemarrage_v0_61_0.md`, décision A4) : chaque encart reçoit un état
d'édition et une ancre (l'élément du livret après lequel il s'imprime,
désigné par son identifiant), traduite de sa position d'avant :

  - « après les activités de l'objectif » → après la dernière activité de
    l'objectif dans le livret (début de l'objectif s'il n'en a pas) ;
  - « après l'exercice F03 » → après cet exercice (son identifiant) ;
  - « en fin d'objectif » / « en fin de partie » → fin (défaut).

L'ordre des encarts à une même place est celui d'avant ; l'état est celui de
la séquence (séquence validée → encart validé). Le livret et les corrigés
sont identiques (même place pour chaque encart) et le `mtime` des encarts ne
change pas : rien n'est à recompiler. Les anciennes colonnes restent en base.

La même migration se fait d'elle-même au démarrage de l'appli (v0.61.0) :
cet outil permet de la voir avant (essai à blanc) et de la faire avec une
sauvegarde. Une base déjà migrée : « rien à faire ».

Modes : essai à blanc (défaut, copie en mémoire, rien n'est écrit) ;
--apply (sauvegarde .db dans `sauvegardes\`, une transaction, journal JSON).

Usage (Windows, depuis `appli\`) :
    ..\outils\python\python.exe .\outils\migrer_encarts_atomes.py
    ..\outils\python\python.exe .\outils\migrer_encarts_atomes.py --apply
Options : --db CHEMIN, --yes.

Codes de sortie : 0 succès / essai / rien à faire, 1 annulé, 2 base
introuvable, 3 erreur (rien n'est écrit).
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

RACINE_APPLI = Path(__file__).resolve().parent.parent
if str(RACINE_APPLI) not in sys.path:
    sys.path.insert(0, str(RACINE_APPLI))

LIBELLES = {"apres_activite": "après les activités", "apres_exercice": "après l'exercice",
            "fin_objectif": "fin d'objectif", "fin_partie": "fin de partie"}


def _libelle_ancre(conn, e: dict) -> str:
    a = e["ancre"]
    if a == "":
        return "fin d'objectif" if e["objectif"] else "fin de partie"
    if a == "debut":
        return "début de l'objectif"
    r = conn.execute("SELECT serie_code, num, titre FROM exercices WHERE id = ?", (a,)).fetchone()
    if r is not None:
        from services.series_fiches import code_affiche
        quoi = "activité" if r[0] == "AE" else "exercice"
        return f"après l'{quoi} {code_affiche(r[0], r[1])} ({a})"
    return f"après {a}"


def rapport_texte(conn, plan: list[dict], applique: bool) -> str:
    L = ["== Encarts du livret devenus des atomes (v0.61.0) =="]
    if not plan:
        return "\n".join(L + ["  rien à faire (base déjà migrée, ou aucun encart)"])
    seq = None
    for e in plan:
        if (e["niveau"], e["sequence"]) != seq:
            seq = (e["niveau"], e["sequence"])
            L.append(f"  {e['niveau']}/{e['sequence']} :")
        place = f"{e['sequence']}-{e['objectif']}" if e["objectif"] else f"partie {e['partie']}"
        avant = LIBELLES.get(e["position"], e["position"]) + (f" {e['exercice']}"
                                                              if e["exercice"] else "")
        L.append(f"    {place} « {e['titre'] or e['type']} » : {avant} → "
                 f"{_libelle_ancre(conn, e)} [ordre {e['ordre']}, {e['etat_code']}]"
                 + (f" — {e['note']}" if e["note"] else ""))
    n_val = sum(1 for e in plan if e["etat_code"] == "valide")
    notes = [e for e in plan if e["note"]]
    L.append(f"  {len(plan)} encart(s) : {n_val} validé(s) (séquence validée), "
             f"{len(plan) - n_val} en cours ; {len(notes)} remarque(s)")
    L.append("  livret et corrigés identiques ; mtime des encarts inchangé (rien à recompiler)")
    if applique:
        L.append("  appliqué")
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
    mem.row_factory = sqlite3.Row
    return mem


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Encarts du livret → atomes (v0.61.0).")
    ap.add_argument("--db")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    db = resoudre_base(a.db)
    if not db.is_file():
        print(f"Base introuvable : {db}")
        return 2
    from services import encarts as enc
    if not a.apply:
        mem = _copie_memoire(db)
        try:
            plan = enc.migrer_atomes(mem)
            print(rapport_texte(mem, plan, False))
        finally:
            mem.close()
        print("\nEssai à blanc : rien n'est écrit. Relancer avec --apply pour appliquer.")
        return 0
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        plan = enc.plan_migration(conn)
        if not plan and (enc.est_atome(conn) or not enc.table_presente(conn)):
            print(rapport_texte(conn, [], False))
            return 0
        print(rapport_texte(conn, plan, False))
        if not a.yes and input("Appliquer ? (o/N) ").strip().lower() not in ("o", "oui"):
            return 1
        d = db.parent / "sauvegardes"
        d.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        cible = d / f"avant_encarts_atomes_{stamp}.db"
        dst = sqlite3.connect(cible)
        conn.backup(dst)
        dst.close()
        try:
            plan = enc.migrer_atomes(conn)
            conn.commit()
        except Exception as e:                                  # pragma: no cover
            conn.rollback()
            print(f"Erreur, rien n'est écrit : {e}")
            return 3
        (d / f"journal_encarts_atomes_{stamp}.json").write_text(
            json.dumps({"sauvegarde": str(cible), "encarts": plan}, ensure_ascii=False,
                       indent=1), encoding="utf-8")
        print(rapport_texte(conn, plan, True))
        print(f"Sauvegarde : {cible}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
