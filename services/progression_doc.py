"""services/progression_doc.py — v0.32.5

Association de documents à distribuer à un point de la progression, au NIVEAU
(pas par classe). Un doc est rattaché à (type de progression, progression,
créneau/partie, rang de séance). Toutes les classes du niveau en héritent ;
les décalages réels restent gérés par les indisponibilités.

Sources de documents (toutes existantes) :
  - interne (référentiel principal) : documents compilés par cible séquence, ou
    annuels (cible « unique ») — cartes d'automatisme incluses via le type
    `livret_cartes_planches`.
  - externe (référentiel principal OU MER) : docs de partie (séquence) et docs
    annuels.

Les référentiels MER internes n'existent pas encore (cf. ROADMAP).
"""

from __future__ import annotations
import uuid


def _rid() -> str:
    return "pgd_" + uuid.uuid4().hex[:12]


# ── Associations : CRUD ──────────────────────────────────────────────────────

def lister(conn, prog_kind: str, prog_ref: str,
           creneau_ref: str | None = None) -> list:
    """Associations d'une progression (optionnellement filtrées par créneau)."""
    if creneau_ref is None:
        rows = conn.execute(
            "SELECT * FROM progression_doc WHERE prog_kind=? AND prog_ref=? "
            "ORDER BY creneau_ref, rang_seance, ordre", (prog_kind, prog_ref)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM progression_doc WHERE prog_kind=? AND prog_ref=? "
            "AND creneau_ref=? ORDER BY rang_seance, ordre",
            (prog_kind, prog_ref, creneau_ref)).fetchall()
    return [dict(r) for r in rows]


# v0.48.0 — Retour attendu d'un document associé et délai de réalisation.
RETOURS = ("", "faire", "rendre")
# v0.49.1 — « fin_partie » : fin de la partie de MER (dernière séance de MER
# de la partie, même échéance pour tous).
DELAIS = ("", "prochaine", "jours", "semaines", "fin_creneau", "fin_partie")


def migrer_v0_48(conn) -> None:
    cols = {r[1] for r in conn.execute("PRAGMA table_info(progression_doc)")}
    for nom, decl in (("retour", "TEXT NOT NULL DEFAULT ''"),
                      ("delai_type", "TEXT NOT NULL DEFAULT ''"),
                      ("delai_n", "INTEGER NOT NULL DEFAULT 1")):
        if cols and nom not in cols:
            conn.execute(f"ALTER TABLE progression_doc ADD COLUMN {nom} {decl}")


def _valider_retour(retour: str, delai_type: str, delai_n) -> tuple:
    retour = retour or ""
    if retour not in RETOURS:
        raise ValueError(f"retour invalide : {retour!r}")
    if not retour:
        return "", "", 1
    delai_type = delai_type or "prochaine"
    if delai_type not in DELAIS[1:]:
        raise ValueError(f"délai invalide : {delai_type!r}")
    try:
        n = max(1, int(delai_n or 1))
    except (TypeError, ValueError):
        raise ValueError(f"nombre invalide : {delai_n!r}")
    return retour, delai_type, n


def delai_en_jours(delai_type: str, delai_n: int) -> int:
    """Délai en jours (prochaine séance = 1) ; 0 pour « fin du créneau »
    (échéance fixe, calculée à part)."""
    return {"prochaine": 1, "jours": int(delai_n or 1),
            "semaines": 7 * int(delai_n or 1)}.get(delai_type, 0)


def modifier_retour(conn, assoc_id: str, retour: str, delai_type: str = "",
                    delai_n: int = 1) -> dict:
    r = conn.execute("SELECT * FROM progression_doc WHERE id=?", (assoc_id,)).fetchone()
    if r is None:
        raise ValueError("Association introuvable.")
    retour, delai_type, n = _valider_retour(retour, delai_type, delai_n)
    conn.execute("UPDATE progression_doc SET retour=?, delai_type=?, delai_n=? WHERE id=?",
                 (retour, delai_type, n, assoc_id))
    return dict(conn.execute("SELECT * FROM progression_doc WHERE id=?",
                             (assoc_id,)).fetchone())


def ajouter(conn, *, prog_kind: str, prog_ref: str, creneau_ref: str,
            rang_seance: int, doc_source: str, doc_ref: str,
            doc_libelle: str = "", retour: str = "", delai_type: str = "",
            delai_n: int = 1) -> dict:
    if prog_kind not in ("principale", "mer"):
        raise ValueError(f"prog_kind invalide : {prog_kind!r}")
    if doc_source not in ("interne", "externe"):
        raise ValueError(f"doc_source invalide : {doc_source!r}")
    retour, delai_type, delai_n = _valider_retour(retour, delai_type, delai_n)
    did = _rid()
    n = conn.execute(
        "SELECT COALESCE(MAX(ordre), -1) + 1 FROM progression_doc "
        "WHERE prog_kind=? AND prog_ref=? AND creneau_ref=?",
        (prog_kind, prog_ref, creneau_ref)).fetchone()[0]
    conn.execute(
        "INSERT INTO progression_doc (id, prog_kind, prog_ref, creneau_ref, "
        "rang_seance, doc_source, doc_ref, doc_libelle, ordre, retour, delai_type, "
        "delai_n) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
        (did, prog_kind, prog_ref, creneau_ref, int(rang_seance or 1),
         doc_source, doc_ref, doc_libelle, n, retour, delai_type, delai_n))
    return dict(conn.execute("SELECT * FROM progression_doc WHERE id=?",
                             (did,)).fetchone())


def supprimer(conn, assoc_id: str) -> None:
    conn.execute("DELETE FROM progression_doc WHERE id=?", (assoc_id,))


# ── Documents disponibles pour une séquence (les sources) ────────────────────

def documents_disponibles(conn, niveau: str, annee: str, sequence: str,
                          sequence_suivante: str | None = None,
                          prog_ref: str | None = None) -> dict:
    """Documents proposables pour un créneau dont la séquence est `sequence`.

    Retour : {
      "sequence":   [ {source, doc_ref, libelle, categorie:'sequence'}, ... ],
      "suivante":   [ ... ]  (docs de la séquence suivante, si fournie),
      "annuels":    [ ... ],
    }
    Couvre : interne (réf. principal, par cible), externe (réf. principal ET
    MER, docs de partie + annuels).

    v0.52.1 — `prog_ref` (progression principale) : les documents internes
    viennent du référentiel DE LA PROGRESSION ; sans progression (appels
    historiques), du référentiel interne le plus récent du niveau.
    """
    ref_id = _referentiel_interne(conn, niveau, prog_ref)
    seq = _docs_pour_sequence(conn, niveau, annee, sequence, ref_id)
    suiv = (_docs_pour_sequence(conn, niveau, annee, sequence_suivante, ref_id)
            if sequence_suivante else [])
    annuels = _docs_annuels(conn, niveau, annee, ref_id)
    return {"sequence": seq, "suivante": suiv, "annuels": annuels}


def _referentiel_interne(conn, niveau: str, prog_ref: str | None) -> str | None:
    """Référentiel dont on propose les documents internes.

    - Progression connue : son référentiel s'il est interne ; s'il est
      externe, aucun document interne (ses fichiers sont proposés à part).
    - Sinon (appel sans progression) : le plus récent interne du niveau
      (comportement d'avant v0.52.1)."""
    if prog_ref:
        try:
            r = conn.execute("SELECT referentiel_id FROM progressions WHERE id=?",
                             (prog_ref,)).fetchone()
        except Exception:
            r = None
        if r is not None:
            rid = r["referentiel_id"]
            if not rid:
                return None
            ext = conn.execute("SELECT COALESCE(source, 'interne') FROM referentiel_niveaux "
                               "WHERE id=?", (rid,)).fetchone()
            return rid if ext is not None and ext[0] != "externe" else None
    ref = conn.execute(
        "SELECT id FROM referentiel_niveaux WHERE niveau=? "
        "AND COALESCE(source, 'interne') <> 'externe' "
        "ORDER BY id DESC LIMIT 1", (niveau,)).fetchone()
    return ref["id"] if ref is not None else None


def _docs_pour_sequence(conn, niveau: str, annee: str, sequence: str,
                        ref_id: str | None = None) -> list:
    docs = []
    docs.extend(_docs_internes(conn, ref_id, sequence, annuels=False))
    docs.extend(_docs_principal_externe(conn, niveau, annee, sequence))   # v0.48.2
    return docs


def _docs_principal_externe(conn, niveau: str, annee: str, sequence: str) -> list:
    """v0.48.2 — Fichiers déposés dans un référentiel principal externe
    (structure figée, source externe) pour cette séquence."""
    from services import referentiel_principal_externe as rpe
    try:
        fichiers = rpe.fichiers_de_sequence(conn, niveau, annee, sequence)
    except Exception:
        return []
    # v0.48.3 — Le type du fichier préfixe son libellé (« Livret de cours :
    # cours.pdf »).
    return [{"source": "externe", "doc_ref": f["id"],
             "libelle": (f"{f['type_libelle']} : " if f.get("type_libelle") else "")
                        + f["nom_fichier"] + (f" (partie {f['partie_numero']})"
                                              if f["partie_numero"] else ""),
             "categorie": "sequence"} for f in fichiers]


def _docs_annuels(conn, niveau: str, annee: str, ref_id: str | None = None) -> list:
    docs = []
    docs.extend(_docs_internes(conn, ref_id, "", annuels=True))
    # v0.51.11 — Documents annuels des référentiels de la structure figée
    # (l'ancien modèle de MER est retiré).
    docs.extend({**d, "categorie": "annuel"}
                for d in _docs_principal_externe(conn, niveau, annee, ""))
    return docs


# ── Source interne (référentiel principal) ───────────────────────────────────

def _docs_internes(conn, ref_id: str | None, sequence: str, annuels: bool) -> list:
    """Documents du référentiel principal INTERNE `ref_id` (celui de la
    progression, v0.52.1). Chaque document compilable a des cibles : soit
    par séquence (cible_id = 'N11/S05'), soit unique (annuel). On expose une
    entrée par (document, cible pertinente).

    v0.52.1 — Seuls les documents **actifs** et **du gabarit** du
    référentiel sont proposés (rd.lister_documents ne renvoie que ceux du
    gabarit)."""
    from services import referentiel_documents as rd
    from services.referentiel_documents_compilation import (
        lister_cibles_document)
    if not ref_id:
        return []
    # v0.51.3 — Référentiel importé d'un paquet de publication (appli en
    # ligne) : ses PDF compilés sont listés dans referentiel_docs_publies (les
    # cibles ne se recalculent pas sans les atomes de l'atelier).
    publies = _docs_internes_publies(conn, ref_id, sequence, annuels)
    if publies is not None:
        return publies
    from services.repartition import table_existe
    if not table_existe(conn, "referentiel_documents"):
        return []                        # v0.51.12 — base classe, ref. non publié
    out = []
    try:
        documents = rd.lister_documents(conn, ref_id)
    except Exception:
        documents = []
    # v0.52.1 — Documents actifs seulement, tant que le référentiel se
    # conçoit. Un référentiel figé (verrouillé / utilisé) garde le
    # comportement d'avant : ses PDF ont été figés au verrouillage ou à
    # l'import (v0.32.7) et la case « actif » n'y est pas tenue (ex. N11_v2025,
    # en classe cette année, importé avec toutes ses cases décochées).
    etat = conn.execute("SELECT etat FROM referentiel_niveaux WHERE id=?",
                        (ref_id,)).fetchone()
    fige = etat is not None and etat["etat"] in ("verrouille", "utilise")
    for doc in documents:
        type_doc = doc.get("type_document", "")
        if not fige and not (doc.get("options") or {}).get("actif"):
            continue
        try:
            cibles = lister_cibles_document(conn, doc["id"], ref_id, type_doc)
        except Exception:
            cibles = []
        for c in cibles:
            cid = c.get("cible_id", "")
            est_annuel = (cid == "unique")
            if annuels and not est_annuel:
                continue
            if not annuels:
                # ne garder que la cible de la séquence demandée
                # v0.62.0 (E4) — une cible par sujet : « …/S01/sujet-B ».
                from services.referentiel_documents_compilation import sans_sujet
                if est_annuel or not sans_sujet(cid).endswith("/" + sequence):
                    continue
            libelle = _libelle_type_doc(type_doc)
            if not est_annuel:
                libelle += f" — {sequence}"
            if c.get("titre_doc"):
                # v0.52.2 — évaluations, travaux personnels… de 6e : un
                # document par cible dans la séquence, nommé par son titre.
                libelle += f" : {c['titre_doc']}"
            out.append({
                "source": "interne",
                "doc_ref": f"{type_doc}|{cid}",
                "libelle": libelle,
                "categorie": "annuel" if est_annuel else "sequence",
            })
    return out


def _docs_internes_publies(conn, ref_id: str, sequence: str, annuels: bool):
    """None si le référentiel n'est pas importé ; sinon ses documents publiés
    de la séquence (ou annuels)."""
    try:
        r = conn.execute("SELECT origine FROM referentiel_niveaux WHERE id=?",
                         (ref_id,)).fetchone()
    except Exception:
        return None
    if r is None or (r["origine"] or "locale") != "publication":
        return None
    seq = "" if annuels else sequence
    # v0.52.1 — seulement les types du gabarit du référentiel (stocké à
    # l'import ; fichier 1.0 sans le champ → cycle4).
    # v0.54.0 (RI6) — et selon le type (référentiel de mises en route).
    from services.gabarits_documents import types_du_referentiel
    permis = types_du_referentiel(conn, ref_id)
    return [{"source": "interne", "doc_ref": d["ref"], "libelle": d["libelle"],
             "categorie": "annuel" if annuels else "sequence"}
            for d in conn.execute("SELECT * FROM referentiel_docs_publies WHERE "
                                  "referentiel_id=? AND seq_code=? ORDER BY ordre",
                                  (ref_id, seq)).fetchall()
            if (d["type_document"] or d["ref"].split("|", 1)[0]) in permis]


_LIBELLES_TYPE_DOC = {
    "livret_sequence": "Livret de séquence",
    "livret_cours": "Livret de cours",
    "livret_fiches": "Livret de fiches",
    "livret_plans": "Livret de plans de travail",
    "livret_corriges": "Livret de corrigés",
    "livret_exercices": "Livret d'exercices",
    "livret_cartes_planches": "Planches de cartes d'automatisme",
    "livret_cartes_recap": "Récap des cartes d'automatisme",
    "evaluation": "Évaluation",
}


def _libelle_type_doc(type_doc: str) -> str:
    if type_doc in _LIBELLES_TYPE_DOC:
        return _LIBELLES_TYPE_DOC[type_doc]
    from services.gabarits_documents import type_document   # v0.52.1
    t = type_document(type_doc)
    return t.libelle if t is not None else type_doc


