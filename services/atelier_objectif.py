r"""services/atelier_objectif.py — v0.62.1

Atelier atomique « Objectif » (portée Séquence) : un élément par objectif de
la séquence (l'objectif « Cours » d'une partie n'y figure pas), avec ses
sections (décisions de Laurent du 6 décembre, 16 h 47 et 16 h 49 ;
`doc/redemarrage_v0_62_1.md`) :

  - **AO1 Fiche de cours** — l'ancienne fiche « de résumé » de l'objectif
    (une par objectif) ; elle **est** la méthode de l'objectif (« méthode =
    objectif », 16 h 49) et peut renvoyer aux **notions** utiles (liens
    `objectif_notions`, modifiables ici). Le contenu de la fiche s'écrit dans
    l'éditeur de fiche de cours (bouton « Modifier la fiche de cours ») ; les
    anciennes méthodes (`objectifs.methode_id`) restent affichées pour mémoire
    — leur fusion dans la fiche de cours est prévue en v0.62.2 (ROADMAP), les
    référentiels « Notions et méthodes » d'avant 2027-2028 ne changent pas.
  - **AO2 Test court** — un test court par objectif (`evaluations.objectif_id`,
    `services/objectifs_mer.py`, OM3) : créer, rattacher un test court libre
    du niveau, détacher ; ses questions s'écrivent dans le module Évaluations.
  - **AO3 Exercices MER** — exercices de la catégorie MER reliés à l'objectif
    (« Copier en MER » depuis un exercice de l'objectif) ; impression
    « Exercices de séance ».
  - **AO4 Sections facultatives ou obligatoires** — facultatives quand
    l'objectif reste dans sa séquence ; obligatoires (fiche de cours, test
    court, au moins un exercice MER) quand un référentiel le traite en MER.
  - **AO5 État de l'objectif** — « validé » quand chaque section présente est
    validée et que les sections obligatoires sont là (au moins une section) ;
    « Valider » valide la fiche de cours et le test court présents (mêmes
    contrôles que leurs ateliers) ; « Repasser en cours » les repasse en
    cours. Les exercices MER gardent leur propre état (atelier Exercice).
  - **AO6 Rendu PDF** — fiche de cours (élève / complète), test court (sujet
    A ou B, élève / corrigé), exercices de séance (2, 3 ou 4 par A4) : même
    compilation et même cache que les autres ateliers (le PDF en cache est
    retrouvé par l'empreinte du .tex, donc invalidé dès que le contenu change).
"""
from __future__ import annotations

from services import objectifs_mer as om


class AtelierObjectifErreur(ValueError):
    def __init__(self, message: str, code: str = "atelier_objectif", statut: int = 400,
                 raisons: list | None = None):
        super().__init__(message)
        self.code = code
        self.statut = statut
        self.raisons = raisons or []


DOCUMENTS = ("fiche", "test", "seances")
_MOTIFS_TEST = {"aucun_exercice": "aucune question",
                "bareme_manquant": "barème manquant",
                "bareme_qcm_manquant": "barème de QCM manquant",
                "bareme_negatif": "barème négatif",
                "bareme_zero": "question à 0 point"}


def _etat(fiche, test, exos, requis: bool) -> str:
    sections = [s for s in (fiche, test) if s is not None]
    if requis and (fiche is None or test is None or not exos):
        return "en_cours"
    if not sections:
        return "en_cours"
    return "valide" if all(s["etat_code"] == "valide" for s in sections) else "en_cours"


def _resume(conn, o: dict) -> dict:
    fiche = om.fiche_de_cours(conn, o["id"])
    test = om.test_court(conn, o["id"])
    exos = om.exercices_mer(conn, o["id"])
    refs = om.referentiels_traitant(conn, o["id"])
    requis = bool(refs)
    tags = []
    if fiche:
        tags.append("cours")
    if test:
        tags.append("test")
    if exos:
        tags.append(f"MER ×{len(exos)}")
    return {"id": o["id"], "code": o["etiquette"], "num": o["code"],
            "titre": o["nom"], "sequence": o["sequence"], "niveau": o["niveau"],
            "partie_numero": o["partie_numero"],
            "etat_code": _etat(fiche, test, exos, requis),
            "fiche": fiche, "test_court": test, "nb_exercices_mer": len(exos),
            "traite_en_mer": [r["id"] for r in refs], "requis": requis,
            "manques": om.manques_objectif(conn, o["id"]) if requis else [],
            "tags": tags, "liens": [o["sequence"]]}


def lister(conn, niveau: str, sequence: str | None = None) -> list[dict]:
    """Objectifs (hors « Cours ») du niveau, ou d'une séquence, dans l'ordre
    séquence, partie, code."""
    om.migrer(conn)
    q = ("SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id = o.partie_id "
         "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id "
         "WHERE sn.niveau = ?")
    args: list = [niveau]
    if sequence:
        q += " AND sn.sequence_code = ?"
        args.append(sequence)
    q += " ORDER BY sn.sequence_code, p.numero, o.code"
    out = []
    for (oid,) in conn.execute(q, args).fetchall():
        o = om.objectif(conn, oid)
        if o is None or o["est_cours"]:
            continue
        if not sequence and o["sequence"].startswith("X"):
            continue                                 # archives du cycle 3 (Xnn)
        out.append(_resume(conn, o))
    return out


def _notions(conn, objectif_id: str) -> list[dict]:
    return [{"id": r[0], "titre": r[1] or "",
             "code": f"C{str(r[2]).zfill(2)}" if r[2] else "C??",
             "etat_code": r[3] or "en_cours"}
            for r in conn.execute(
                "SELECT n.id, n.titre, n.num_connaissance, n.etat_code FROM objectif_notions x "
                "JOIN notions n ON n.id = x.notion_id WHERE x.objectif_id = ? "
                "ORDER BY x.ordre, n.num_connaissance, n.id", (objectif_id,))]


def notions_disponibles(conn, niveau: str, sequence: str) -> list[dict]:
    return [{"id": r[0], "titre": r[1] or "",
             "code": f"C{str(r[2]).zfill(2)}" if r[2] else "C??"}
            for r in conn.execute(
                "SELECT id, titre, num_connaissance FROM notions WHERE niveau = ? AND "
                "sequence = ? ORDER BY num_connaissance, id", (niveau, sequence))]


def _methode(conn, objectif_id: str) -> dict | None:
    r = conn.execute("SELECT m.id, m.titre, m.num_methode, m.etat_code FROM objectifs o "
                     "JOIN methodes m ON m.id = o.methode_id WHERE o.id = ?",
                     (objectif_id,)).fetchone()
    if r is None:
        return None
    return {"id": r[0], "titre": r[1] or "",
            "code": f"M{int(r[2]):02d}" if r[2] is not None else "M??",
            "etat_code": r[3] or "en_cours"}


def _reprises(conn, objectif_id: str) -> list[dict]:
    from services.methodes_fiches import reprises_de_l_objectif
    try:
        return reprises_de_l_objectif(conn, objectif_id)
    except Exception:                                  # base sans la table
        return []


def _exercices_a_copier(conn, objectif_id: str) -> list[dict]:
    """Exercices de l'objectif hors catégorie MER (F/A/E, activités…), pour
    « Copier en MER »."""
    out = []
    for r in conn.execute(
            "SELECT DISTINCT e.id, e.titre, e.serie_code, e.num FROM objectif_exos oe JOIN "
            "exercices e ON e.id = oe.exercice_id WHERE oe.objectif_id = ? AND oe.serie <> ? "
            "AND e.serie_code <> ? ORDER BY e.serie_code, e.num", (objectif_id, om.SERIE_MER,
                                                                   om.SERIE_MER)):
        code = f"{r[2]}{int(r[3]):02d}" if r[3] is not None else (r[2] or "?")
        out.append({"id": r[0], "titre": r[1] or "", "code": code})
    return out


def lire(conn, objectif_id: str) -> dict:
    om.migrer(conn)
    o = om.objectif(conn, objectif_id)
    if o is None:
        raise AtelierObjectifErreur(f"objectif introuvable : {objectif_id}",
                                    "objectif_introuvable", 404)
    d = _resume(conn, o)
    d.update({
        "notions": _notions(conn, objectif_id),
        "notions_disponibles": notions_disponibles(conn, o["niveau"], o["sequence"]),
        "methode": _methode(conn, objectif_id),
        # v0.62.2 (MF6) — méthodes reprises dans la fiche de cours (pour mémoire).
        "methodes_reprises": _reprises(conn, objectif_id),
        "exercices_mer": om.exercices_mer(conn, objectif_id),
        "exercices_a_copier": _exercices_a_copier(conn, objectif_id),
        "tests_courts_libres": om.tests_courts_libres(conn, o["niveau"]),
        "est_cours": o["est_cours"],
    })
    return d


def modifier(conn, objectif_id: str, data: dict) -> dict:
    """PATCH : `notions` = liste ordonnée des notions liées (remplace)."""
    o = om.objectif(conn, objectif_id)
    if o is None:
        raise AtelierObjectifErreur(f"objectif introuvable : {objectif_id}",
                                    "objectif_introuvable", 404)
    if "notions" in data:
        ids = [str(x) for x in (data.get("notions") or []) if x]
        connues = {n["id"] for n in notions_disponibles(conn, o["niveau"], o["sequence"])}
        connues |= {n["id"] for n in _notions(conn, objectif_id)}
        inconnues = [i for i in ids if i not in connues]
        if inconnues:
            raise AtelierObjectifErreur(f"notion(s) inconnue(s) pour cette séquence : "
                                        f"{', '.join(inconnues)}", "notion_inconnue")
        conn.execute("DELETE FROM objectif_notions WHERE objectif_id = ?", (objectif_id,))
        for k, nid in enumerate(dict.fromkeys(ids)):
            conn.execute("INSERT INTO objectif_notions (objectif_id, notion_id, ordre) "
                         "VALUES (?, ?, ?)", (objectif_id, nid, k))
    return lire(conn, objectif_id)


def creer_fiche_de_cours(conn, objectif_id: str) -> dict:
    """Fiche de cours vide de l'objectif (titre = intitulé de l'objectif)."""
    o = om.objectif(conn, objectif_id)
    if o is None:
        raise AtelierObjectifErreur(f"objectif introuvable : {objectif_id}",
                                    "objectif_introuvable", 404)
    if o["est_cours"]:
        raise AtelierObjectifErreur("l'objectif « Cours » d'une partie n'a pas de fiche de cours "
                                    "propre", "objectif_cours")
    if om.fiche_de_cours(conn, objectif_id) is not None:
        raise AtelierObjectifErreur(f"l'objectif {o['etiquette']} a déjà sa fiche de cours",
                                    "deja_une_fiche", 409)
    from services import fiches_resume as fr
    f = fr.creer_fiche(conn, objectif_id=objectif_id, titre=o["nom"])
    try:
        fr.attacher_fiche_a_objectif(conn, objectif_id=objectif_id, fiche_id=f["id"])
    except Exception:                          # lien déjà posé : sans objet
        pass
    return lire(conn, objectif_id)


def changer_etat(conn, objectif_id: str, cible: str) -> dict:
    """AO5 — valide (ou repasse en cours) la fiche de cours et le test court."""
    if cible not in ("valide", "en_cours"):
        raise AtelierObjectifErreur(f"état inconnu : {cible!r}", "etat_inconnu")
    d = lire(conn, objectif_id)
    from services import evaluations as svc_eval
    from services.etats_edition import changer_etat_atome, ValidationPedagogiqueErreur
    fiche, test = d["fiche"], d["test_court"]
    if cible == "valide":
        raisons = []
        if d["requis"] and d["manques"]:
            raisons.append("objectif traité en MER (" + ", ".join(d["traite_en_mer"])
                           + ") : manque " + ", ".join(d["manques"]))
        if fiche is None and test is None and not d["requis"]:
            raisons.append("ni fiche de cours ni test court")
        if raisons:
            raise AtelierObjectifErreur("objectif incomplet", "validation_pedagogique_echec",
                                        400, raisons)
        if fiche and fiche["etat_code"] != "valide":
            try:
                changer_etat_atome(conn, "fiche_resume", fiche["id"], "valide")
            except ValidationPedagogiqueErreur as e:
                raise AtelierObjectifErreur("fiche de cours non validable",
                                            "validation_pedagogique_echec", 400,
                                            ["fiche de cours : " + r
                                             for r in (getattr(e, "details", {}).get("raisons") or [str(e)])]) from None
        if test and test["etat_code"] != "valide":
            try:
                svc_eval.valider_evaluation(conn, test["id"])
            except svc_eval.ValidationPedagogiqueErreur as e:
                codes = [r.get("code", "") if isinstance(r, dict) else str(r)
                         for r in (getattr(e, "details", {}).get("raisons") or [])]
                raise AtelierObjectifErreur("test court non validable",
                                            "validation_pedagogique_echec", 400,
                                            ["test court : " + _MOTIFS_TEST.get(c, c or "contrôle échoué")
                                             for c in (codes or [str(e)])]) from None
    else:
        if fiche and fiche["etat_code"] == "valide":
            changer_etat_atome(conn, "fiche_resume", fiche["id"], "en_cours")
        if test and test["etat_code"] == "valide":
            svc_eval.devalider_evaluation(conn, test["id"])
    return lire(conn, objectif_id)
