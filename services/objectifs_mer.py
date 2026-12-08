r"""services/objectifs_mer.py — v0.62.1, v0.62.2

Objectifs traités en mise en route (MER), modèle à un seul référentiel
(décisions de Laurent du 6 décembre, 16 h 47 et 16 h 49,
`col4/progressions/DECISIONS_PROGRESSIONS.md` ; `doc/redemarrage_v0_62_1.md`).

Décisions :

  - **OM1 Un seul référentiel** — c'est le référentiel (interne, principal,
    modèle « Fiches ») qui marque, objectif par objectif, ceux qu'il traite en
    MER : table d'atelier `referentiel_objectifs_mer` (référentiel, objectif),
    case « traité en MER » de l'éditeur du référentiel. Un référentiel Leitner
    n'en coche aucune : rien ne change pour lui. L'objectif « Cours » d'une
    partie n'est jamais traité en MER ; une séquence de mise en route `Mnn`
    (ancien modèle de la 6e) non plus (elle reste au référentiel de MER).
  - **OM2 Instantané au verrouillage** — tant que le référentiel n'est pas
    figé (verrouillé, utilisé, annulé), la liste se modifie ; au verrouillage,
    le code de la séquence et de l'objectif de chaque ligne est recopié
    (`seq_code`, `objectif_code`) : la liste ne dépend plus de l'atelier. Au
    déverrouillage, la liste reste (c'est une décision, pas un calcul).
  - **OM3 Test court d'un objectif** — colonne `evaluations.objectif_id`
    (facultative) : un test court (type `test_court`) rattaché à **un**
    objectif, au plus un test court par objectif (index unique partiel). Le
    test court reste une évaluation (mêmes exercices, mêmes documents, même
    publication 1.8) ; seul son rattachement change, sans toucher `mtime` :
    aucun document ne devient périmé, aucun .tex ne change.
  - **OM4 Règle de validation** — un référentiel qui traite des objectifs en
    MER n'est validable que si chacun a une **fiche de cours**, un **test
    court** et **au moins un exercice de la catégorie MER** (série MR) : raison
    de non-validation, objectif par objectif.
  - **OM5 Catégorie d'exercices « MER »** — la série `MR` (« mise en route »,
    v0.53.0) devient la catégorie MER de toutes les séquences : exercices
    répétitifs (souvent paramétrés), hors de tout livret, reliés à leur
    objectif (`objectif_exos.serie = 'MR'`). « Copier en MER » crée une copie
    d'un exercice existant (l'original ne bouge pas : il sert encore aux
    référentiels qui ne traitent pas l'objectif en MER) ; clé de lot
    `exercices_mer` (`outils/import_lot6e.py`).
  - **OM6 Exercices de séance** — impression des exercices MER d'un objectif
    ou de tous les objectifs en MER d'un référentiel avec la mise en forme
    LaTeX existante « Exercices de séance » (planche `seqPlancheFiches` /
    `seqBande`, 2, 3 ou 4 par A4, demi-A4 à 2 par A4, version corrigée).
  - **OM8 Document de MER du référentiel** (v0.62.2) — « Documents à publier » d'un
    référentiel qui coche des objectifs traités en MER : pour chacun, sa **fiche de
    cours** (`generer_fiche_mer`, élève à compléter / complète), ses **exercices de
    séance** (`generer_exercices_seance`, OM6) et son **test court** (sujets A, B ;
    rendu des évaluations de 6e) — catalogue `gabarits_documents._CATALOGUE_OBJECTIFS_MER`,
    une cible par objectif rattachée à sa partie.
  - **OM9 Péremption** (v0.62.2) — cocher ou décocher « traité en MER » date le changement
    (`referentiel_objectifs_mer_maj`) : les documents du référentiel compilés avant sont
    « périmés » (à recompiler), comme après la modification d'un atome.
  - **OM7 Conversion des tests courts de 6e** — chaque test court de 6e
    (niveau du cycle 3) relié à des objectifs est rattaché à son objectif
    (le premier dans l'ordre des codes quand il en a plusieurs ; les autres
    liens `evaluation_objectifs` restent) ; sans perte : aucune ligne
    supprimée, aucun lien retiré, `mtime` inchangé. Les tests courts du
    cycle 4 (une question par carte, par partie) ne sont pas rattachés : ils
    restent des ressources du module Évaluations. Essai à blanc d'abord
    (`outils/convertir_tests_courts_6e.py`).
"""
from __future__ import annotations

import sqlite3

SERIE_MER = "MR"
SERIE_MER_TEXTE = "mise en route"
LIBELLE_CATEGORIE = "Mise en route (MER)"
ETATS_FIGES = ("verrouille", "utilise", "annule")
NIVEAUX_TESTS_A_CONVERTIR_CYCLE = "C03"
PAR_PAGE = (2, 3, 4)


class ObjectifMerErreur(ValueError):
    def __init__(self, message: str, code: str = "objectif_mer_invalide", statut: int = 400):
        super().__init__(message)
        self.code = code
        self.statut = statut


# ── Migration ────────────────────────────────────────────────────────────────

SCHEMA = """
CREATE TABLE IF NOT EXISTS referentiel_objectifs_mer (
    referentiel_id TEXT NOT NULL
                   REFERENCES referentiel_niveaux(id) ON DELETE CASCADE,
    objectif_id    TEXT NOT NULL,
    seq_code       TEXT NOT NULL DEFAULT '',
    objectif_code  TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (referentiel_id, objectif_id)
);
"""
# v0.62.2 (OM9) — date de la dernière modification de la liste d'un référentiel : ses
# documents compilés avant deviennent « périmés » (les objectifs en MER sortent des
# documents de la séquence, FM2 à FM8).
SCHEMA_MAJ = """
CREATE TABLE IF NOT EXISTS referentiel_objectifs_mer_maj (
    referentiel_id TEXT PRIMARY KEY
                   REFERENCES referentiel_niveaux(id) ON DELETE CASCADE,
    date           TEXT NOT NULL DEFAULT ''
);
"""


def _cols(conn, table: str) -> set:
    try:
        return {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    except sqlite3.Error:
        return set()


def colonne_objectif_presente(conn) -> bool:
    return "objectif_id" in _cols(conn, "evaluations")


def migrer(conn) -> list[str]:
    """Ajouts idempotents : `evaluations.objectif_id` (+ index unique partiel)
    et la table `referentiel_objectifs_mer` (vide ; base d'atelier ou partagée).
    Aucune donnée ne change."""
    faits = []
    cols = _cols(conn, "evaluations")
    if cols and "objectif_id" not in cols:
        conn.execute("ALTER TABLE evaluations ADD COLUMN objectif_id TEXT")
        faits.append("evaluations.objectif_id")
    if cols:
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_evaluations_objectif "
                     "ON evaluations (objectif_id) WHERE objectif_id IS NOT NULL")
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    # Table d'atelier (`repartition.TABLES_ATELIER`) : créée seulement dans une base qui a
    # les objectifs de l'atelier (base d'atelier ou partagée), jamais dans une base de classe.
    if "referentiel_objectifs_mer" not in tables and {"referentiel_niveaux", "objectifs"} <= tables:
        conn.executescript(SCHEMA)
        faits.append("referentiel_objectifs_mer")
    if ("referentiel_objectifs_mer_maj" not in tables
            and {"referentiel_niveaux", "objectifs"} <= tables):
        conn.executescript(SCHEMA_MAJ)                               # v0.62.2 (OM9)
        faits.append("referentiel_objectifs_mer_maj")
    return faits


def date_maj(conn, ref_id: str) -> str | None:
    """OM9 — date (UTC, « AAAA-MM-JJ HH:MM:SS », comme `compile_date`) de la dernière
    modification de la liste des objectifs en MER du référentiel ; None sinon."""
    try:
        r = conn.execute("SELECT date FROM referentiel_objectifs_mer_maj WHERE "
                         "referentiel_id = ?", (ref_id,)).fetchone()
    except sqlite3.Error:
        return None
    return (r[0] or None) if r else None


# ── Objectifs ────────────────────────────────────────────────────────────────

def objectif(conn, objectif_id: str) -> dict | None:
    """{id, code, nom, partie_id, partie_numero, sequence, niveau, etiquette,
    est_cours, sequence_mer} ; None si inconnu."""
    r = conn.execute(
        "SELECT o.id, o.code, o.nom, o.partie_id, p.numero, sn.sequence_code, sn.niveau "
        "FROM objectifs o JOIN sequence_parties p ON p.id = o.partie_id "
        "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE o.id = ?",
        (objectif_id,)).fetchone()
    if r is None:
        return None
    from services.mises_en_route_6e import est_objectif_cours, est_sequence_mer
    return {"id": r[0], "code": r[1], "nom": r[2] or "", "partie_id": r[3],
            "partie_numero": r[4], "sequence": r[5], "niveau": r[6],
            "etiquette": f"{r[5]}-{r[1]}",
            "est_cours": est_objectif_cours(r[1], r[4], r[5]),
            "sequence_mer": est_sequence_mer(r[5])}


def _exiger_objectif(conn, objectif_id: str) -> dict:
    o = objectif(conn, objectif_id)
    if o is None:
        raise ObjectifMerErreur(f"objectif introuvable : {objectif_id}", "objectif_introuvable",
                                404)
    return o


def fiche_de_cours(conn, objectif_id: str) -> dict | None:
    """Fiche de cours de l'objectif (appelée « fiche de résumé » avant la v0.62.1) : celle qui le
    désigne (`fiches_resume.objectif_id`), sinon la première attachée
    (`objectif_fiches`) — même règle que l'arbre du référentiel."""
    r = conn.execute("SELECT id, titre, num_fiche, etat_code, niveau, sequence FROM "
                     "fiches_resume WHERE objectif_id = ? ORDER BY num_fiche, id LIMIT 1",
                     (objectif_id,)).fetchone()
    if r is None:
        r = conn.execute(
            "SELECT f.id, f.titre, f.num_fiche, f.etat_code, f.niveau, f.sequence FROM "
            "objectif_fiches x JOIN fiches_resume f ON f.id = x.fiche_id WHERE "
            "x.objectif_id = ? ORDER BY (f.titre LIKE '%(version complète)'), x.ordre, "
            "f.num_fiche LIMIT 1", (objectif_id,)).fetchone()
    if r is None:
        return None
    return {"id": r[0], "titre": r[1] or "",
            "code": f"FR{int(r[2]):02d}" if r[2] is not None else "FR??",
            "etat_code": r[3] or "en_cours", "niveau": r[4] or "", "sequence": r[5] or ""}


def fiche_complete(conn, objectif_id: str) -> dict | None:
    """v0.62.3 (CV4) — version complète rédigée à part de la fiche de cours (titre
    « … (version complète) », rattachée par `objectif_fiches`, sans `objectif_id`) :
    fiches des anciennes mises en route de 6e ; None sinon."""
    from services.mises_en_route_6e import SUFFIXE_COMPLETE
    for r in conn.execute(
            "SELECT f.id, f.titre FROM objectif_fiches x JOIN fiches_resume f ON f.id = "
            "x.fiche_id WHERE x.objectif_id = ? AND f.objectif_id IS NULL ORDER BY x.ordre, "
            "f.num_fiche", (objectif_id,)):
        if (r[1] or "").endswith(SUFFIXE_COMPLETE):
            return {"id": r[0], "titre": r[1]}
    return None


def test_court(conn, objectif_id: str) -> dict | None:
    """Test court rattaché à l'objectif (OM3) ; None sinon."""
    if not colonne_objectif_presente(conn):
        return None
    r = conn.execute("SELECT id, numero, titre, etat_code, niveau FROM evaluations "
                     "WHERE objectif_id = ?", (objectif_id,)).fetchone()
    if r is None:
        return None
    n = conn.execute("SELECT COUNT(*) FROM evaluation_exercices WHERE evaluation_id = ?",
                     (r[0],)).fetchone()[0]
    return {"id": r[0], "numero": r[1], "titre": r[2] or "", "etat_code": r[3] or "en_cours",
            "niveau": r[4], "nb_questions": n}


def test_court_partage(conn, objectif_id: str) -> dict | None:
    """v0.62.3 (CV5) — test court rattaché à un **autre** objectif de la même partie qui
    évalue aussi celui-ci (`evaluation_objectifs`) : cas des tests courts de partie des
    anciennes mises en route de 6e (M02 partie 2 : proportion et pourcentage d'une
    quantité). Il compte pour la règle OM4 ; les documents le donnent avec son objectif.
    None sinon."""
    if not colonne_objectif_presente(conn) or "type_evaluation" not in _cols(conn,
                                                                           "evaluations"):
        return None
    r = conn.execute(
        "SELECT ev.id, ev.numero, ev.titre, ev.etat_code, ev.objectif_id FROM evaluations ev "
        "JOIN evaluation_objectifs eo ON eo.evaluation_id = ev.id JOIN objectifs a ON "
        "a.id = ev.objectif_id JOIN objectifs b ON b.id = eo.objectif_id WHERE "
        "eo.objectif_id = ? AND ev.objectif_id IS NOT NULL AND ev.objectif_id <> ? AND "
        "a.partie_id = b.partie_id AND COALESCE(ev.type_evaluation, '') = 'test_court' "
        "ORDER BY ev.numero LIMIT 1", (objectif_id, objectif_id)).fetchone()
    if r is None:
        return None
    return {"id": r[0], "numero": r[1], "titre": r[2] or "", "etat_code": r[3] or "en_cours",
            "objectif_id": r[4]}


def exercices_mer(conn, objectif_id: str) -> list[dict]:
    """Exercices de la catégorie MER reliés à l'objectif (ordre du lien)."""
    rows = conn.execute(
        "SELECT e.id, e.titre, e.serie_code, e.num, e.etat_code, e.sequence, e.niveau, "
        "e.variables FROM objectif_exos oe JOIN exercices e ON e.id = oe.exercice_id "
        "WHERE oe.objectif_id = ? AND oe.serie = ? ORDER BY oe.ordre, e.num, e.id",
        (objectif_id, SERIE_MER)).fetchall()
    out = []
    for r in rows:
        code = f"{r[2] or SERIE_MER}{int(r[3]):02d}" if r[3] is not None else f"{SERIE_MER}??"
        out.append({"id": r[0], "titre": r[1] or "", "code": code,
                    "etat_code": r[4] or "en_cours", "sequence": r[5], "niveau": r[6],
                    "parametre": bool((r[7] or "").strip())})
    return out


# ── OM3 Test court d'un objectif ─────────────────────────────────────────────

def _type_evaluation(conn, eval_id: str) -> str:
    from services.evaluations_v2 import type_evaluation
    return type_evaluation(conn, eval_id)


def rattacher_test_court(conn, eval_id: str, objectif_id: str,
                         ajouter_lien_objectif: bool = True) -> dict:
    """Rattache un test court existant à un objectif (OM3). Refus : pas un test
    court, autre niveau, objectif « Cours », objectif qui a déjà son test court,
    test court déjà rattaché à un autre objectif. `mtime` inchangé ; le lien
    `evaluation_objectifs` est ajouté s'il manque (`ajouter_lien_objectif`)."""
    migrer(conn)
    o = _exiger_objectif(conn, objectif_id)
    r = conn.execute("SELECT niveau, objectif_id FROM evaluations WHERE id = ?",
                     (eval_id,)).fetchone()
    if r is None:
        raise ObjectifMerErreur(f"évaluation introuvable : {eval_id}", "evaluation_introuvable",
                                404)
    if _type_evaluation(conn, eval_id) != "test_court":
        raise ObjectifMerErreur("seul un test court se rattache à un objectif",
                                "pas_un_test_court")
    if r[0] != o["niveau"]:
        raise ObjectifMerErreur(f"le test court est du niveau {r[0]}, l'objectif du niveau "
                                f"{o['niveau']}", "niveau_incoherent")
    if o["est_cours"]:
        raise ObjectifMerErreur("l'objectif « Cours » d'une partie n'a pas de test court",
                                "objectif_cours")
    if r[1] == objectif_id:
        return test_court(conn, objectif_id)
    if r[1]:
        autre = objectif(conn, r[1])
        raise ObjectifMerErreur("ce test court est déjà rattaché à l'objectif "
                                f"{autre['etiquette'] if autre else r[1]}", "deja_rattache", 409)
    if test_court(conn, objectif_id) is not None:
        raise ObjectifMerErreur(f"l'objectif {o['etiquette']} a déjà son test court",
                                "objectif_a_deja_un_test", 409)
    conn.execute("UPDATE evaluations SET objectif_id = ? WHERE id = ?", (objectif_id, eval_id))
    if ajouter_lien_objectif and conn.execute(
            "SELECT 1 FROM evaluation_objectifs WHERE evaluation_id = ? AND objectif_id = ?",
            (eval_id, objectif_id)).fetchone() is None:
        conn.execute("INSERT INTO evaluation_objectifs (evaluation_id, objectif_id) "
                     "VALUES (?, ?)", (eval_id, objectif_id))
    return test_court(conn, objectif_id)


def detacher_test_court(conn, objectif_id: str) -> dict | None:
    """Le test court de l'objectif redevient une ressource du module
    Évaluations (rien d'autre ne change) ; retourne ce qui était rattaché."""
    t = test_court(conn, objectif_id)
    if t is not None:
        conn.execute("UPDATE evaluations SET objectif_id = NULL WHERE id = ?", (t["id"],))
    return t


def creer_test_court(conn, objectif_id: str) -> dict:
    """Nouveau test court vide de l'objectif : type `test_court`, titre « Test
    court --- <intitulé> », notation des tests courts existants (note et
    critères), lien `evaluation_objectifs` ; en cours."""
    migrer(conn)
    o = _exiger_objectif(conn, objectif_id)
    if o["est_cours"]:
        raise ObjectifMerErreur("l'objectif « Cours » d'une partie n'a pas de test court",
                                "objectif_cours")
    if test_court(conn, objectif_id) is not None:
        raise ObjectifMerErreur(f"l'objectif {o['etiquette']} a déjà son test court",
                                "objectif_a_deja_un_test", 409)
    from services import evaluations as svc_eval
    ev = svc_eval.creer_evaluation(conn, niveau=o["niveau"],
                                   titre=f"Test court --- {o['nom']}".strip(),
                                   mode_notation="note_criteres")
    if "type_evaluation" in _cols(conn, "evaluations"):
        conn.execute("UPDATE evaluations SET type_evaluation = 'test_court' WHERE id = ?",
                     (ev["id"],))
    conn.execute("UPDATE evaluations SET objectif_id = ? WHERE id = ?", (objectif_id, ev["id"]))
    conn.execute("INSERT INTO evaluation_objectifs (evaluation_id, objectif_id) VALUES (?, ?)",
                 (ev["id"], objectif_id))
    return test_court(conn, objectif_id)


def tests_courts_libres(conn, niveau: str) -> list[dict]:
    """Tests courts du niveau rattachés à aucun objectif (ressources du module
    Évaluations), pour « Rattacher un test court existant »."""
    if not colonne_objectif_presente(conn) or "type_evaluation" not in _cols(conn,
                                                                               "evaluations"):
        return []
    return [{"id": r[0], "numero": r[1], "titre": r[2] or "", "etat_code": r[3] or "en_cours"}
            for r in conn.execute(
                "SELECT id, numero, titre, etat_code FROM evaluations WHERE niveau = ? AND "
                "type_evaluation = 'test_court' AND objectif_id IS NULL ORDER BY ordre, numero",
                (niveau,))]


# ── OM7 Conversion des tests courts de 6e ───────────────────────────────────

def _niveaux_cycle(conn, cycle: str) -> list[str]:
    try:
        return [r[0] for r in conn.execute("SELECT code FROM param_niveaux WHERE "
                                           "cycle_code = ? ORDER BY code", (cycle,))]
    except sqlite3.Error:
        return []


def plan_conversion_tests_courts(conn) -> dict:
    """OM7 — ce que ferait la conversion : {a_rattacher: [...], deja: [...],
    ignores: [...], cycle4: n}. Chaque entrée : {id, niveau, numero, titre,
    objectifs: [étiquettes], cible: étiquette, cible_id, raison}. N'écrit rien
    (pas même la colonne : l'essai à blanc laisse la base intacte)."""
    niveaux = _niveaux_cycle(conn, NIVEAUX_TESTS_A_CONVERTIR_CYCLE) or ["N09"]
    out = {"a_rattacher": [], "deja": [], "ignores": [], "cycle4": 0}
    if "type_evaluation" not in _cols(conn, "evaluations"):
        return out
    col = colonne_objectif_presente(conn)
    pris = {r[0] for r in conn.execute("SELECT objectif_id FROM evaluations WHERE "
                                       "objectif_id IS NOT NULL")} if col else set()
    for r in conn.execute("SELECT id, niveau, numero, titre, "
                          + ("objectif_id" if col else "NULL") + " FROM evaluations "
                          "WHERE type_evaluation = 'test_court' ORDER BY niveau, numero, id"
                          ).fetchall():
        if r[1] not in niveaux:
            out["cycle4"] += 1
            continue
        objs = []
        for (oid,) in conn.execute("SELECT objectif_id FROM evaluation_objectifs WHERE "
                                   "evaluation_id = ?", (r[0],)):
            o = objectif(conn, oid)
            if o is not None:
                objs.append(o)
        objs.sort(key=lambda o: (o["sequence"], o["partie_numero"], o["code"]))
        e = {"id": r[0], "niveau": r[1], "numero": r[2], "titre": r[3] or "",
             "objectifs": [o["etiquette"] for o in objs], "cible": "", "cible_id": "",
             "raison": ""}
        if r[4]:
            o = objectif(conn, r[4])
            e["cible"], e["cible_id"] = (o["etiquette"] if o else r[4]), r[4]
            out["deja"].append(e)
            continue
        candidats = [o for o in objs if not o["est_cours"]]
        libre = next((o for o in candidats if o["id"] not in pris), None)
        if not objs:
            e["raison"] = "aucun objectif relié"
            out["ignores"].append(e)
        elif libre is None:
            e["raison"] = "objectif(s) déjà pourvu(s) d'un test court"
            out["ignores"].append(e)
        else:
            e["cible"], e["cible_id"] = libre["etiquette"], libre["id"]
            if len(objs) > 1:
                e["raison"] = (f"{len(objs)} objectifs reliés : rattaché au premier, "
                               "les autres liens restent")
            pris.add(libre["id"])
            out["a_rattacher"].append(e)
    return out


def appliquer_conversion_tests_courts(conn) -> dict:
    """OM7 — applique le plan (idempotent : un second passage ne fait rien)."""
    migrer(conn)
    plan = plan_conversion_tests_courts(conn)
    for e in plan["a_rattacher"]:
        conn.execute("UPDATE evaluations SET objectif_id = ? WHERE id = ? AND "
                     "objectif_id IS NULL", (e["cible_id"], e["id"]))
    return plan


# ── OM1, OM2 Objectifs traités en MER par un référentiel ─────────────────────

def _ref(conn, ref_id: str):
    cols = _cols(conn, "referentiel_niveaux")
    sel = ", ".join(c if c in cols else f"'' AS {c}" for c in
                    ("id", "niveau", "etat", "source", "type_ref", "gabarit_documents"))
    return conn.execute(f"SELECT {sel} FROM referentiel_niveaux WHERE id = ?",
                        (ref_id,)).fetchone()


def eligibilite_referentiel(conn, ref_id: str) -> tuple[bool, str]:
    """(True, '') si le référentiel peut traiter des objectifs en MER : interne,
    principal, modèle « Fiches », mode « objectifs traités en MER » (v0.62.3, MU3) ;
    sinon (False, raison)."""
    r = _ref(conn, ref_id)
    if r is None:
        return False, "référentiel introuvable"
    if (r["source"] or "interne") != "interne":
        return False, "référentiel externe"
    if (r["type_ref"] or "principal") != "principal":
        return False, "référentiel de mises en route (ancien modèle)"
    if (r["gabarit_documents"] or "") != "sixieme":
        return False, "modèle « Notions et méthodes » (objectifs en MER : modèle « Fiches »)"
    # v0.62.3 (MU3) — la case n'existe qu'en mode « objectifs traités en MER ».
    from services.mise_en_route_referentiel import lire as _lire_mode
    m = _lire_mode(conn, ref_id)
    if m["mode"] != "objectifs_mer":
        return False, ("mode de mise en route « " + m["libelle"] + " » (la case « traité en "
                       "MER » n'existe qu'en mode « objectifs traités en MER »)")
    return True, ""


def objectifs_traites_en_mer(conn, ref_id: str, meme_ignores: bool = False) -> list[dict]:
    """[{objectif_id, seq_code, objectif_code, etiquette, present}] dans
    l'ordre séquence, code ; `present` : l'objectif existe encore dans
    l'atelier (sinon les codes figés au verrouillage le désignent).
    v0.62.3 (MU3) — vide hors du mode « objectifs traités en MER » (cases
    ignorées), sauf `meme_ignores`."""
    if "referentiel_objectifs_mer" not in {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'")}:
        return []
    if not meme_ignores:
        from services.mise_en_route_referentiel import objectifs_mer_actifs
        if not objectifs_mer_actifs(conn, ref_id):
            return []
    out = []
    for oid, sc, oc in conn.execute("SELECT objectif_id, seq_code, objectif_code FROM "
                                    "referentiel_objectifs_mer WHERE referentiel_id = ?",
                                    (ref_id,)).fetchall():
        o = objectif(conn, oid)
        seq = o["sequence"] if o else sc
        code = o["code"] if o else oc
        out.append({"objectif_id": oid, "seq_code": seq, "objectif_code": code,
                    "etiquette": f"{seq}-{code}", "present": o is not None,
                    "nom": o["nom"] if o else ""})
    out.sort(key=lambda d: (d["seq_code"], d["objectif_code"]))
    return out


def ids_traites_en_mer(conn, ref_id: str) -> set:
    return {d["objectif_id"] for d in objectifs_traites_en_mer(conn, ref_id)}


def definir_traite_en_mer(conn, ref_id: str, objectif_id: str, traite: bool) -> dict:
    """OM1 — coche (ou décoche) « traité en MER » pour un objectif du niveau du
    référentiel. Refus : référentiel figé, non éligible, objectif d'un autre
    niveau, objectif « Cours », séquence de mise en route `Mnn`."""
    migrer(conn)
    r = _ref(conn, ref_id)
    if r is None:
        raise ObjectifMerErreur(f"Référentiel introuvable : {ref_id}", "introuvable", 404)
    if r["etat"] in ETATS_FIGES:
        raise ObjectifMerErreur("référentiel figé : objectifs en MER en lecture seule",
                                "referentiel_fige", 409)
    ok, raison = eligibilite_referentiel(conn, ref_id)
    if not ok:
        raise ObjectifMerErreur(f"objectifs en MER impossibles : {raison}", "non_eligible")
    o = _exiger_objectif(conn, objectif_id)
    if o["niveau"] != r["niveau"]:
        raise ObjectifMerErreur(f"l'objectif {o['etiquette']} est du niveau {o['niveau']}",
                                "niveau_incoherent")
    if traite:
        if o["est_cours"]:
            raise ObjectifMerErreur("l'objectif « Cours » d'une partie n'est jamais traité en "
                                    "MER", "objectif_cours")
        if o["sequence_mer"]:
            raise ObjectifMerErreur("objectif d'une séquence de mise en route (Mnn) : il reste "
                                    "au référentiel de mises en route", "sequence_mer")
        conn.execute("INSERT OR IGNORE INTO referentiel_objectifs_mer (referentiel_id, "
                     "objectif_id, seq_code, objectif_code) VALUES (?, ?, ?, ?)",
                     (ref_id, objectif_id, o["sequence"], o["code"]))
    else:
        conn.execute("DELETE FROM referentiel_objectifs_mer WHERE referentiel_id = ? AND "
                     "objectif_id = ?", (ref_id, objectif_id))
    # v0.62.2 (OM9) — les documents compilés avant ce changement sont périmés.
    conn.execute("INSERT INTO referentiel_objectifs_mer_maj (referentiel_id, date) VALUES "
                 "(?, strftime('%Y-%m-%d %H:%M:%S', 'now')) ON CONFLICT(referentiel_id) DO "
                 "UPDATE SET date = excluded.date", (ref_id,))
    return {"referentiel_id": ref_id, "objectif_id": objectif_id, "traite_en_mer": bool(traite),
            "objectifs": objectifs_traites_en_mer(conn, ref_id)}


def cocher_objectifs_issus(conn, ref_id: str) -> dict:
    """v0.62.3 (CV2) — « Cocher les objectifs issus des anciennes mises en route » :
    coche « traité en MER » chaque objectif du niveau converti par
    `outils/convertir_mer_6e.py` (table `objectifs_issus_mer`). Mêmes refus que la case
    (référentiel figé, non éligible : mode autre que « objectifs traités en MER »…).
    Idempotent. Retour : {coches: [codes], deja: [codes], objectifs: [...]}."""
    from services.conversion_mer_6e import objectifs_issus
    r = _ref(conn, ref_id)
    if r is None:
        raise ObjectifMerErreur(f"Référentiel introuvable : {ref_id}", "introuvable", 404)
    issus = objectifs_issus(conn, r["niveau"])
    if not issus:
        raise ObjectifMerErreur("aucun objectif issu des anciennes mises en route dans ce "
                                "niveau (outil outils/convertir_mer_6e.py)", "aucun_issu")
    deja_ids = ids_traites_en_mer(conn, ref_id)
    coches, deja = [], []
    for d in issus:
        if d["objectif_id"] in deja_ids:
            deja.append(d["nouveau_code"])
            continue
        definir_traite_en_mer(conn, ref_id, d["objectif_id"], True)
        coches.append(d["nouveau_code"])
    return {"referentiel_id": ref_id, "coches": coches, "deja": deja,
            "objectifs": objectifs_traites_en_mer(conn, ref_id)}


def nb_objectifs_issus_a_cocher(conn, ref_id: str) -> int:
    """v0.62.3 — objectifs issus des anciennes mises en route pas encore cochés."""
    from services.conversion_mer_6e import objectifs_issus
    r = _ref(conn, ref_id)
    if r is None:
        return 0
    deja = ids_traites_en_mer(conn, ref_id)
    return sum(1 for d in objectifs_issus(conn, r["niveau"]) if d["objectif_id"] not in deja)


def figer(conn, ref_id: str) -> int:
    """OM2 — au verrouillage : codes de séquence et d'objectif recopiés depuis
    l'atelier (les lignes dont l'objectif a disparu gardent les leurs)."""
    n = 0
    for d in objectifs_traites_en_mer(conn, ref_id, meme_ignores=True):
        if d["present"]:
            conn.execute("UPDATE referentiel_objectifs_mer SET seq_code = ?, objectif_code = ? "
                         "WHERE referentiel_id = ? AND objectif_id = ?",
                         (d["seq_code"], d["objectif_code"], ref_id, d["objectif_id"]))
            n += 1
    return n


def referentiels_traitant(conn, objectif_id: str) -> list[dict]:
    """Référentiels (non annulés) qui traitent l'objectif en MER (v0.62.3 : en mode
    « objectifs traités en MER » ; ailleurs la case est ignorée)."""
    if "referentiel_objectifs_mer" not in {r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'")}:
        return []
    from services.mise_en_route_referentiel import objectifs_mer_actifs   # v0.62.3 (MU3)
    return [{"id": r[0], "etat": r[1]} for r in conn.execute(
        "SELECT r.id, r.etat FROM referentiel_objectifs_mer m JOIN referentiel_niveaux r "
        "ON r.id = m.referentiel_id WHERE m.objectif_id = ? AND r.etat <> 'annule' "
        "ORDER BY r.id", (objectif_id,)) if objectifs_mer_actifs(conn, r[0])]


# ── OM4 Règle de validation ─────────────────────────────────────────────────

def manques_objectif(conn, objectif_id: str) -> list[str]:
    """Ce qui manque à un objectif traité en MER : « fiche de cours », « test
    court », « exercice MER »."""
    manque = []
    if fiche_de_cours(conn, objectif_id) is None:
        manque.append("fiche de cours")
    if test_court(conn, objectif_id) is None and test_court_partage(conn, objectif_id) is None:
        manque.append("test court")
    if not exercices_mer(conn, objectif_id):
        manque.append("exercice MER")
    return manque


# v0.62.3.1 (VM1) — séries qui accompagnent la catégorie MER sans en faire un objectif
# « d'exercices » ordinaire : questions de tests courts (EV), activités complémentaires (AC).
SERIES_COMPAGNES_MER = ("EV", "AC")


def est_objectif_de_mise_en_route(series: set | list | tuple) -> bool:
    """v0.62.3.1 (VM1) — objectif « de mise en route » de l'atelier : au moins un exercice de la
    catégorie MER (série MR) et aucun exercice d'une autre série que MR, EV (questions de test
    court) ou AC (activités complémentaires). Cas des objectifs issus des anciennes mises en
    route de 6e (v0.62.3). Un objectif mixte (F/A… et MR) n'en est pas un. `series` = séries
    présentes dans `objectif_exos` pour l'objectif."""
    s = {x for x in series if x}
    return SERIE_MER in s and s <= {SERIE_MER, *SERIES_COMPAGNES_MER}


def series_objectif(conn, objectif_id: str) -> set:
    return {r[0] for r in conn.execute("SELECT DISTINCT serie FROM objectif_exos WHERE "
                                       "objectif_id = ?", (objectif_id,))}


def raisons_validation(conn, ref_id: str) -> list[str]:
    """OM4 — une raison par objectif traité en MER incomplet (vide sinon, et vide hors
    du mode « objectifs traités en MER », v0.62.3)."""
    raisons = []
    # v0.62.3 (MU3) — hors du mode « objectifs traités en MER », les cases cochées sont
    # ignorées (avertissement de `mise_en_route_referentiel.avertissements`).
    from services.mise_en_route_referentiel import objectifs_mer_actifs
    if not objectifs_mer_actifs(conn, ref_id):
        return raisons
    for d in objectifs_traites_en_mer(conn, ref_id):
        if not d["present"]:
            raisons.append(f"objectif traité en MER {d['etiquette']} absent de l'atelier")
            continue
        m = manques_objectif(conn, d["objectif_id"])
        if m:
            raisons.append(f"objectif traité en MER {d['etiquette']} sans "
                           + ", ".join(m))
    return raisons


# ── OM5 Catégorie MER : copie d'un exercice existant ────────────────────────

_CHAMPS_NON_COPIES = {"id", "serie", "serie_code", "num", "etat_code", "mtime", "fichier"}


def copier_en_mer(conn, exercice_id: str, objectif_ids: list[str] | None = None) -> dict:
    """OM5 — copie d'un exercice dans la catégorie MER (série MR) de la même
    séquence : contenu, variables, marqueurs, format copiés ; nouveau numéro
    MRnn ; reliée (série MR) aux objectifs donnés, sinon à ceux de l'original.
    L'original ne change pas."""
    src = conn.execute("SELECT * FROM exercices WHERE id = ?", (exercice_id,)).fetchone()
    if src is None:
        raise ObjectifMerErreur(f"exercice introuvable : {exercice_id}", "exercice_introuvable",
                                404)
    d = dict(src)
    if (d.get("serie_code") or "") == SERIE_MER:
        raise ObjectifMerErreur("cet exercice est déjà dans la catégorie MER", "deja_mer")
    from persistence.ids import nouveau_id_exercice
    nid = nouveau_id_exercice()
    num = (conn.execute("SELECT MAX(num) FROM exercices WHERE niveau = ? AND sequence = ? AND "
                        "serie_code = ?", (d["niveau"], d["sequence"], SERIE_MER)
                        ).fetchone()[0] or 0) + 1
    champs = {k: v for k, v in d.items() if k not in _CHAMPS_NON_COPIES}
    champs.update({"id": nid, "serie": SERIE_MER_TEXTE, "serie_code": SERIE_MER, "num": num,
                   "etat_code": "en_cours", "fichier": ""})
    cols = list(champs)
    conn.execute(f"INSERT INTO exercices ({', '.join(cols)}) VALUES "
                 f"({', '.join('?' for _ in cols)})", [champs[c] for c in cols])
    cibles = objectif_ids
    if not cibles:
        cibles = [r[0] for r in conn.execute("SELECT DISTINCT objectif_id FROM objectif_exos "
                                             "WHERE exercice_id = ?", (exercice_id,))]
    liens = []
    for oid in cibles:
        if objectif(conn, oid) is None:
            continue
        ordre = (conn.execute("SELECT MAX(ordre) FROM objectif_exos WHERE objectif_id = ? AND "
                              "serie = ?", (oid, SERIE_MER)).fetchone()[0] or 0) + 1
        conn.execute("INSERT OR IGNORE INTO objectif_exos (objectif_id, serie, exercice_id, "
                     "ordre) VALUES (?, ?, ?, ?)", (oid, SERIE_MER, nid, ordre))
        liens.append(oid)
    return {"id": nid, "code": f"{SERIE_MER}{num:02d}", "niveau": d["niveau"],
            "sequence": d["sequence"], "objectifs": liens, "origine": exercice_id}


# ── OM6 Exercices de séance (mise en forme existante) ───────────────────────

def _exercices_complets(conn, objectif_id: str) -> list[dict]:
    from services.marqueurs_exercices import sql_colonnes
    from services.mises_en_route_6e import _exercice, colonne_format_presente
    cur = conn.execute(
        "SELECT e.id, e.titre, e.enonce, e.corrige, e.remed_enonce, e.remed_corrige, "
        "e.variables, e.niveau, e.sequence, e.serie_code, e.num, e.etat_code"
        + sql_colonnes(conn, "e")
        + (", e.format_planche" if colonne_format_presente(conn) else ", '' AS format_planche")
        + " FROM objectif_exos oe JOIN exercices e ON e.id = oe.exercice_id WHERE "
        "oe.objectif_id = ? AND oe.serie = ? ORDER BY oe.ordre, e.num, e.id",
        (objectif_id, SERIE_MER))
    noms = [c[0] for c in cur.description]
    return [_exercice(dict(zip(noms, tuple(r)))) for r in cur.fetchall()]


def _ligne_reference(o: dict, ex: dict, rang: int) -> str:
    from services.marqueurs_exercices import latex_6e
    marques = latex_6e(ex)
    ref = " --- ".join(x for x in (f"Mise en route {o['etiquette']}", f"séance {rang}") if x)
    return (r"{\footnotesize\color{seqSixGrisTexte}" + ref + r"\hfill{}"
            + (marques + r"\quad{}" if marques else "") + ex["code"] + r"}\par")


def _bande(L: list, o: dict, ex: dict, rang: int) -> None:
    """Même fiche de séance que `mises_en_route_6e.emettre_bande` ; ligne de
    référence : l'objectif traité en MER et le rang de la séance."""
    from services.mises_en_route_6e import _echapper
    L.append(r"\begin{seqBande}")
    L.append(r"\setcounter{seqItemCM}{0}")
    L.append(_ligne_reference(o, ex, rang))
    enonce = (ex.get("enonce") or "").strip()
    if "seqCalculMental" not in enonce and (ex.get("titre") or "").strip():
        L.append(r"{\bfseries\color{seqSixBleu}" + _echapper(ex["titre"].strip())
                 + r"}\par\smallskip")
    if (ex.get("variables") or "").strip():
        L.append(ex["variables"].rstrip())
    L.append(enonce)
    L.append(r"\end{seqBande}")


def _objectifs_du_document(conn, objectif_id: str | None, ref_id: str | None) -> list[dict]:
    if objectif_id:
        return [_exiger_objectif(conn, objectif_id)]
    if not ref_id:
        raise ObjectifMerErreur("objectif ou référentiel attendu")
    objs = [objectif(conn, d["objectif_id"]) for d in objectifs_traites_en_mer(conn, ref_id)
            if d["present"]]
    if not objs:
        raise ObjectifMerErreur(f"{ref_id} : aucun objectif traité en MER", "aucun_objectif_mer")
    return objs


def corps_exercices_seance(conn, objectifs: list[dict], par_page: int = 4,
                           version: str = "eleve") -> list[str]:
    """OM6 — planche(s) « Exercices de séance » : pour chaque objectif, ses
    exercices MER dans l'ordre (rang = séance), quarts d'A4 à `par_page` par
    feuille puis demi-A4 à 2 par feuille (règle F1 de la 6e), une nouvelle
    page par objectif ; version corrigée : corrigés rédigés à la suite."""
    from services.mises_en_route_6e import format_exercice, _echapper
    if par_page not in PAR_PAGE:
        raise ObjectifMerErreur(f"par A4 : {par_page!r} (attendu 2, 3 ou 4)")
    L: list[str] = [r"\seqDefinirTitreCM{MISE EN ROUTE}"]
    vide = True
    for i, o in enumerate(objectifs):
        exos = _exercices_complets(conn, o["id"])
        if not exos:
            continue
        vide = False
        if i and len(L) > 1:
            L.append(r"\clearpage")
        rangs = {ex["id"]: k for k, ex in enumerate(exos, start=1)}
        for fmt, n in (("quart", par_page), ("demi", 2)):
            groupe = [ex for ex in exos if format_exercice(ex) == fmt]
            if not groupe:
                continue
            L.append(r"\begin{seqPlancheFiches}{%d}" % n)
            for ex in groupe:
                _bande(L, o, ex, rangs[ex["id"]])
            L.append(r"\end{seqPlancheFiches}")
        if version == "corrigee":
            avec = [ex for ex in exos if (ex.get("corrige") or "").strip()]
            if avec:
                L.append(r"\begin{center}{\Large\bfseries\color{seqSixVert}Corrigés rédigés --- "
                         + o["etiquette"] + r"}\end{center}")
                for ex in avec:
                    L.append(r"\needspace{5\baselineskip}")
                    L.append(r"\seqPartieSix{" + " --- ".join(
                        x for x in (f"Séance {rangs[ex['id']]}",
                                    _echapper((ex.get("titre") or "").strip()), ex["code"])
                        if x) + "}")
                    L.append(r"\seqLocExplication{" + ex["corrige"].strip() + "}")
    if vide:
        raise ObjectifMerErreur("aucun exercice de la catégorie MER", "aucun_exercice_mer")
    return L


def generer_exercices_seance(conn, *, objectif_id: str | None = None,
                             ref_id: str | None = None, par_page: int = 4,
                             version: str = "eleve", tikz_libraries=None,
                             tblr_libraries=None) -> str:
    """OM6 — .tex « Exercices de séance » d'un objectif ou des objectifs en MER
    d'un référentiel (mise en forme de la 6e : `document`)."""
    from services.livret_sequence_6e import document, entete
    version = "corrigee" if version == "corrigee" else "eleve"
    try:
        par_page = int(par_page)
    except (TypeError, ValueError):
        raise ObjectifMerErreur(f"par A4 : {par_page!r} (attendu 2, 3 ou 4)") from None
    objs = _objectifs_du_document(conn, objectif_id, ref_id)
    niveau = objs[0]["niveau"]
    if objectif_id:
        nom = f"Exercices de séance --- {objs[0]['etiquette']}"
    else:
        from services.mises_en_route_6e import _echapper
        nom = f"Exercices de séance --- objectifs en MER ({_echapper(ref_id)})"
    corps = [entete({"nom": nom}, version == "corrigee")]
    corps += corps_exercices_seance(conn, objs, par_page, version)
    titre = (f"Exercices de séance — {objs[0]['etiquette']}" if objectif_id
             else f"Exercices de séance — objectifs en MER ({ref_id})") + f" — {par_page} par A4"
    return document(conn, niveau, titre, corps, version == "corrigee",
                    tikz_libraries, tblr_libraries)


# ── OM8 Fiche de cours d'un objectif traité en MER (document du référentiel) ──

def generer_fiche_mer(conn, objectif_id: str, version: str = "eleve", tikz_libraries=None,
                      tblr_libraries=None) -> str:
    """OM8 — .tex de la fiche de cours d'un objectif traité en MER : version élève
    (à compléter) ou complète (`corrigee`), mise en forme des fiches de cours du
    modèle Fiches (`livret_sequence_6e`)."""
    from services.livret_sequence_6e import _emettre_fiche, _fiche, document, niveau_court
    from services.mises_en_route_6e import _echapper
    o = _exiger_objectif(conn, objectif_id)
    f = fiche_de_cours(conn, objectif_id)
    fiche = _fiche(conn, f["id"]) if f else None
    if fiche is None:
        raise ObjectifMerErreur(f"l'objectif {o['etiquette']} n'a pas de fiche de cours",
                                "fiche_absente")
    complete = version in ("corrigee", "complete")
    # v0.62.3 (CV4) — version complète rédigée à part (fiches des anciennes mises en route
    # de 6e, « … (version complète) », rattachée par lien) : elle sert à la version complète.
    fc = fiche_complete(conn, objectif_id) if complete else None
    if fc is not None:
        from services.mises_en_route_6e import SUFFIXE_COMPLETE
        fiche = dict(_fiche(conn, fc["id"]) or fiche)
        if (fiche.get("titre") or "").endswith(SUFFIXE_COMPLETE):
            fiche["titre"] = fiche["titre"][:-len(SUFFIXE_COMPLETE)]
    titre_page = f"Mise en route {o['etiquette']}"
    L = [r"\seqVersionComplete" if complete else r"\seqVersionACompleter",
         r"\fancyhead[R]{\small\bfseries " + _echapper(titre_page) + r" -- page \thepage}",
         r"\seqTitreFicheSix{" + _echapper(titre_page) + "}"]
    _emettre_fiche(L, fiche)
    titre = (f"Fiche de cours (MER) {niveau_court(conn, o['niveau'])} — {o['etiquette']}"
             + (" — complète" if complete else ""))
    return document(conn, o["niveau"], titre, L, False, tikz_libraries, tblr_libraries)
