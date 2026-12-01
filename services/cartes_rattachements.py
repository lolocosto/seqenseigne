r"""services/cartes_rattachements.py — v0.61.1 (décision du 25 novembre)

Rattacher une carte d'automatisme à un objectif **de n'importe quel niveau**
(`doc/redemarrage_v0_61_1.md`, décisions R1 à R5). Cas visé : une carte créée
en 5e (N10) ou en 6e (N09), là où la notion est un objectif, que l'objectif de
4e réutilise (réactivation) sans copie. Avant : seulement par l'API PATCH de la
carte (refusée sur une carte validée) ou par l'import (clé `cartes_reactivees`
des lots de 4e).

  - **R5a** Un rattachement (`objectif_cartes`) ne modifie pas la carte : permis
    sur une carte validée, sans toucher à son `mtime` ni à son contenu.
  - **R5b** Refusé quand la séquence-niveau de l'objectif est validée (lecture
    seule, comme à l'import) ; objectif « Cours » exclu (on rattache une carte
    à un objectif d'exercices).
  - **R5c** Rattacher deux fois = rien (idempotent) ; le nouveau lien vient en
    fin des cartes de l'objectif.
"""
from __future__ import annotations

import sqlite3


class RattachementErreur(ValueError):
    def __init__(self, message: str, code: str = "rattachement_invalide", statut: int = 400):
        super().__init__(message)
        self.code = code
        self.statut = statut


_SELECT = (
    "SELECT o.id, o.code, COALESCE(o.nom, '') AS nom, sn.niveau, sn.sequence_code, "
    "COALESCE(sn.etat_code, 'en_cours') AS etat_sn, p.numero AS partie "
    "FROM objectifs o JOIN sequence_parties p ON p.id = o.partie_id "
    "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id ")


def _dict(r) -> dict:
    return {"id": r[0], "code": r[1], "nom": r[2], "niveau": r[3], "sequence": r[4],
            "partie": r[6], "etiquette": f"{r[3]}/{r[4]}-{r[1]}",
            "sequence_validee": r[5] == "valide"}


def objectifs_de_carte(conn: sqlite3.Connection, carte_id: str) -> list[dict]:
    """Objectifs auxquels la carte est rattachée, tous niveaux (ordre :
    niveau, séquence, code)."""
    return [_dict(r) for r in conn.execute(
        _SELECT + "JOIN objectif_cartes oc ON oc.objectif_id = o.id WHERE oc.carte_id = ? "
        "ORDER BY sn.niveau, sn.sequence_code, o.code", (carte_id,))]


def objectifs_disponibles(conn: sqlite3.Connection, niveau: str) -> list[dict]:
    """Objectifs d'exercices des séquences principales du niveau (ni archives
    Xnn, ni mises en route Mnn, ni objectifs « Cours »)."""
    from services.fiches_cycle4 import _filtre_principal
    from services.mises_en_route_6e import est_objectif_cours
    return [_dict(r) for r in conn.execute(
        _SELECT + "WHERE sn.niveau = ?" + _filtre_principal("sn")
        + " ORDER BY sn.sequence_code, o.code", (niveau,))
        if not est_objectif_cours(r[1], r[6], r[4])]


def _verifier(conn, carte_id: str, objectif_id: str) -> dict:
    if conn.execute("SELECT 1 FROM cartes_automatisme WHERE id = ?",
                    (carte_id,)).fetchone() is None:
        raise RattachementErreur(f"carte introuvable : {carte_id}", "carte_introuvable", 404)
    r = conn.execute(_SELECT + "WHERE o.id = ?", (objectif_id,)).fetchone()
    if r is None:
        raise RattachementErreur(f"objectif introuvable : {objectif_id}",
                                 "objectif_introuvable", 404)
    o = _dict(r)
    if o["sequence_validee"]:
        raise RattachementErreur(f"séquence {o['niveau']}/{o['sequence']} validée : "
                                 "rattachements en lecture seule", "sequence_validee", 409)
    return o


def rattacher(conn: sqlite3.Connection, carte_id: str, objectif_id: str) -> bool:
    """R5 — Rattache la carte à l'objectif ; True si le lien vient d'être créé."""
    from services.mises_en_route_6e import est_objectif_cours
    o = _verifier(conn, carte_id, objectif_id)
    if est_objectif_cours(o["code"], o["partie"], o["sequence"]):
        raise RattachementErreur("objectif « Cours » : rattacher la carte à un objectif "
                                 "d'exercices", "objectif_cours")
    if conn.execute("SELECT 1 FROM objectif_cartes WHERE objectif_id = ? AND carte_id = ?",
                    (objectif_id, carte_id)).fetchone():
        return False
    n = conn.execute("SELECT COALESCE(MAX(ordre), 0) FROM objectif_cartes WHERE "
                     "objectif_id = ?", (objectif_id,)).fetchone()[0]
    conn.execute("INSERT INTO objectif_cartes (objectif_id, carte_id, ordre) VALUES (?,?,?)",
                 (objectif_id, carte_id, int(n or 0) + 1))
    return True


def detacher(conn: sqlite3.Connection, carte_id: str, objectif_id: str) -> bool:
    """Retire le lien ; True s'il existait."""
    _verifier(conn, carte_id, objectif_id)
    cur = conn.execute("DELETE FROM objectif_cartes WHERE objectif_id = ? AND carte_id = ?",
                       (objectif_id, carte_id))
    return cur.rowcount > 0
