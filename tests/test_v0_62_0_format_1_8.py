"""tests/test_v0_62_0_format_1_8.py — v0.62.0

Brief v0.62.0 (`col4/BRIEF_V0620.md`), cadrage des progressions (§ 5, ligne v0.62.0) et
décisions du 6 décembre : premier pas du suivi de classe. Le format d'échange 1.8 porte les
données de progression d'un référentiel (évaluations et tests courts, cartes d'automatisme,
dépendances entre parties) ; l'atelier saisit (ou importe) les dépendances ; la classe importe
les trois blocs et les lit par partie.

Invariants protégés :
  F1 sans évaluation, carte ni dépendance : aucun bloc, version et empreinte d'avant (1.7 au
     plus) — avec des données, le reste du document est identique, octet pour octet ;
  F2 publication 1.8 : évaluations (partie de rattachement, objectifs, durée, sujets),
     cartes **validées** seulement (réactivée = créée à un niveau inférieur), dépendances ;
     document valide (validateur interne et `jsonschema`) ;
  F3 sujets A, B, C comme cibles distinctes : un sujet n'a une `ref` que si son PDF est
     publié ; option « A, B et C » = une cible par sujet, sujet imposé au générateur ; pas de
     sujet C pour un test court ; option à un sujet : cibles d'avant, inchangées ;
  F4 cohérence vérifiée (partie, objectif, document inconnus ; test court avec C ; dépendance
     d'une partie sur elle-même) ; version mineure plus récente : refus net ;
  F5 le modèle « Notions et méthodes » et les externes ne publient aucun bloc (E1) ;
  D1 dépendances : même niveau, même périmètre, objectifs de leur partie, pas de doublon, pas
     de cycle ; retrait ; une partie supprimée emporte ses dépendances ;
  D2 import depuis un fichier : essai à blanc sans écriture, `--apply` avec sauvegarde,
     idempotent, erreurs rapportées sans bloquer le reste, dépendances hors fichier gardées ;
  P  publication figée (seule publiable pour un interne) : « Compléter la publication (1.8) »
     ajoute les trois blocs et rien d'autre, garde une copie, est idempotente, limite les
     `ref` des sujets aux documents figés, refuse motivé ce qui n'est pas concerné ;
  C  classe : import des trois blocs dans leurs tables, rapport d'import, lecture par partie,
     second import « identique », republication sans bloc = lignes retirées ;
  R  routes et profils ; tables classées dans `repartition`.
"""
from __future__ import annotations

import io
import json
import shutil
import sqlite3
from pathlib import Path

import pytest

from services import dependances_parties as dp
from services import donnees_progression as dpg
from services import format_referentiel as fmt
from services import import_publication as imp
from services import paquet_publication as pqt
from tests.test_v0_52_0_import_lot6e import base as base_v052  # noqa: F401
from tests.test_v0_58_0_migration_themes_codes import _ins
from tests.test_v0_59_0_ref4e_fiches import base, base4e  # noqa: F401
from tests.test_v0_59_2_vue_encarts import base4e_imp  # noqa: F401

APPLI = Path(__file__).resolve().parent.parent
RID = "2027_N11"


def _conn(db):
    c = sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def _cartes(db) -> dict:
    """{niveau de création: id} des deux cartes de A1 (ids tirés à l'import du lot)."""
    c = _conn(db)
    try:
        return {r[1]: r[0] for r in c.execute(
            "SELECT id, niveau_creation FROM cartes_automatisme WHERE niveau='N11' AND "
            "sequence='A1' ORDER BY num")}
    finally:
        c.close()


def _pid(c, seq, num):
    return c.execute("SELECT p.id FROM sequence_parties p JOIN sequences_par_niveau sn ON "
                     "sn.id = p.sequence_par_niveau_id WHERE sn.niveau='N11' AND "
                     "sn.sequence_code=? AND p.numero=?", (seq, num)).fetchone()[0]


def _oid(c, seq, code):
    return c.execute("SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id=o.partie_id "
                     "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE "
                     "sn.niveau='N11' AND sn.sequence_code=? AND o.code=?",
                     (seq, code)).fetchone()[0]


def _ajouter_a2(c):
    """Séquence A2 de 4e : partie 1 (objectifs 01, 02), partie 2 (11, 12)."""
    _ins(c, "sequences_par_niveau", id="sn_a2", niveau="N11", sequence_code="A2",
         etat_code="en_cours")
    for num, codes in ((1, ("01", "02")), (2, ("11", "12"))):
        _ins(c, "sequence_parties", id=f"pt_a2_{num}", sequence_par_niveau_id="sn_a2",
             numero=num)
        for code in codes:
            _ins(c, "objectifs", id=f"ob_a2_{code}", partie_id=f"pt_a2_{num}", code=code,
                 nom=f"Objectif A2-{code}", nb_seances=1)


def _evaluations(c):
    """ev1 : évaluation sur A1-02, A1-03 (20 min) ; ev2 : test court de A2-P2 (10 min)."""
    for eid, num, titre, typ, seq, objs in (
            ("ev1", 1, "Évaluation --- Relatifs", "evaluation", "A1", ("02", "03")),
            ("ev2", 2, "Test court --- Fractions", "test_court", "A2", ("12",))):
        _ins(c, "evaluations", id=eid, niveau="N11", numero=num, ordre=num, titre=titre,
             type_evaluation=typ)
        _ins(c, "exercices", id=f"x_{eid}", serie="evaluation", titre="t", enonce="e",
             niveau="N11", sequence=seq, num=num, serie_code="EV", etat_code="en_cours")
        _ins(c, "evaluation_exercices", evaluation_id=eid, exercice_id=f"x_{eid}", ordre=1)
        for o in objs:
            _ins(c, "evaluation_objectifs", evaluation_id=eid, objectif_id=_oid(c, seq, o))


def _documents(c, sujet_ev="A", sujet_tc="A"):
    for did, t, sj, k in (("rd_ev", "evaluation_6e", sujet_ev, 1),
                          ("rd_tc", "tests_courts_6e", sujet_tc, 2)):
        c.execute("DELETE FROM referentiel_documents WHERE id = ?", (did,))
        _ins(c, "referentiel_documents", id=did, referentiel_id=RID, type_document=t,
             options=json.dumps({"actif": True, "sujet": sj, "version": "eleve"}), ordre=k)


def _pdfs(c, data_dir: Path, sujets=None):
    """PDF factices des cibles des documents d'évaluations (sujets donnés, sinon tous)."""
    from services.referentiel_documents_compilation import lister_cibles_document
    d = data_dir / "referentiels" / RID
    d.mkdir(parents=True, exist_ok=True)
    noms = []
    for did, t in (("rd_ev", "evaluation_6e"), ("rd_tc", "tests_courts_6e")):
        for cb in lister_cibles_document(c, did, RID, t):
            if sujets and cb.get("sujet", "A") not in sujets:
                continue
            (d / cb["nom_fichier"]).write_bytes(b"%PDF-1.4 " + cb["cible_id"].encode())
            noms.append(cb["nom_fichier"])
    return noms


def _figer(c):
    from services import referentiels_internes as ri
    ri.ecrire_instantane(c, RID)
    c.execute("UPDATE referentiel_niveaux SET etat='verrouille', date_debut='2026-12-06' "
              "WHERE id=?", (RID,))


@pytest.fixture
def b62(base4e_imp, tmp_path):
    """4e : A1-P1 (fixture d'origine : cartes N11 et N10 rattachées, ici validées), A2-P1,
    A2-P2 ; une évaluation, un test court ; documents « Évaluations » et « Tests courts »
    (sujet A) ; mode de mise en route « cartes » ; données dans `tmp_path/data`."""
    c = _conn(base4e_imp)
    dp.migrer(c)
    _ajouter_a2(c)
    c.execute("UPDATE cartes_automatisme SET etat_code='valide' WHERE niveau='N11' AND "
              "sequence='A1'")
    _evaluations(c)
    _documents(c)
    from services import mise_en_route_referentiel as mer
    mer.migrer(c)
    c.execute("UPDATE referentiel_niveaux SET mise_en_route='cartes' WHERE id=?", (RID,))
    # Instantané (structure publiée) écrit comme au verrouillage ; état « en cours ».
    from services import referentiels_internes as ri
    ri.ecrire_instantane(c, RID)
    c.commit()
    c.close()
    data = tmp_path / "data"
    data.mkdir()
    return base4e_imp, data


def _doc(db, data, **kw):
    c = _conn(db)
    try:
        return fmt.construire(c, RID, data, **kw)
    finally:
        c.close()


# ── F1 Sans données : document d'avant ───────────────────────────────────────

def test_sans_donnees_aucun_bloc_version_et_empreinte_d_avant(base4e_imp, tmp_path,
                                                              monkeypatch):
    """Référentiel Fiches sans évaluation, sans carte validée, sans dépendance : le document
    est celui de la v0.61.3 (même version, même empreinte que sans le calcul des blocs)."""
    from services import referentiels_internes as ri
    c = _conn(base4e_imp)
    ri.ecrire_instantane(c, RID)
    doc = fmt.construire(c, RID, tmp_path)
    assert doc["sequences"] and doc["sequences"][0]["parties"]
    monkeypatch.setattr(dpg, "blocs", lambda *a, **k: {})
    avant = fmt.construire(c, RID, tmp_path)
    c.close()
    assert not any(b in doc for b in dpg.BLOCS)
    assert doc["format_version"] == avant["format_version"] != "1.8"
    assert doc["empreinte"] == avant["empreinte"]


def test_avec_donnees_le_reste_du_document_ne_change_pas(b62, monkeypatch):
    """Les blocs s'ajoutent ; sans eux (et à la version d'avant), même empreinte qu'un
    document calculé sans le calcul des blocs."""
    db, data = b62
    _pdfs(_conn(db), data)
    doc = _doc(db, data)
    assert doc["format_version"] == "1.8" and all(b in doc for b in ("evaluations", "cartes"))
    monkeypatch.setattr(dpg, "blocs", lambda *a, **k: {})
    sans = _doc(db, data)
    for b in dpg.BLOCS:
        doc.pop(b, None)
    doc["format_version"] = sans["format_version"]
    assert fmt.empreinte(doc) == sans["empreinte"]


# ── F2 Publication 1.8 ───────────────────────────────────────────────────────

def test_publication_1_8_evaluations_cartes_dependances(b62):
    db, data = b62
    c = _conn(db)
    _pdfs(c, data)
    dp.ajouter(c, _pid(c, "A2", 2), _pid(c, "A1", 1), "12", "03", "signe d'un quotient")
    c.commit()
    c.close()
    doc = _doc(db, data)
    assert fmt.valider(doc) == []
    ev = {e["id"]: e for e in doc["evaluations"]}
    assert [e["id"] for e in doc["evaluations"]] == ["ev1", "ev2"]      # ordre des parties
    assert ev["ev1"] == {"id": "ev1", "titre": "Évaluation — Relatifs", "type": "evaluation",
                         "partie": "A1-P1", "objectifs": ["A1-02", "A1-03"], "duree": 20,
                         "sujets": {"A": "evaluation_6e|EV01/N11/A1", "B": None, "C": None}}
    assert ev["ev2"]["type"] == "test_court" and ev["ev2"]["duree"] == 10
    assert ev["ev2"]["partie"] == "A2-P2" and set(ev["ev2"]["sujets"]) == {"A", "B"}
    ids = _cartes(db)
    cartes = {x["id"]: x for x in doc["cartes"]}
    assert set(cartes) == set(ids.values())                             # validées seulement
    assert cartes[ids["N10"]]["reactivee"] is True                      # créée en 5e
    assert cartes[ids["N10"]]["niveau_creation"] == "N10"
    assert cartes[ids["N11"]] == {
        "id": ids["N11"], "code": "N11/A1/CA01", "titre": "Signe d'un produit de relatifs",
        "niveau_creation": "N11", "parties": ["A1-P1"], "reactivee": False}
    assert doc["dependances"] == [{"partie": "A2-P2", "requiert": "A1-P1", "objectif": "A2-12",
                                   "objectif_requis": "A1-03",
                                   "commentaire": "signe d'un quotient"}]


def test_carte_non_validee_jamais_publiee(b62):
    db, data = b62
    c = _conn(db)
    ids = _cartes(db)
    c.execute("UPDATE cartes_automatisme SET etat_code='en_cours' WHERE id=?", (ids["N10"],))
    c.commit()
    c.close()
    assert [x["id"] for x in _doc(db, data)["cartes"]] == [ids["N11"]]


def test_document_1_8_conforme_au_schema_json_officiel(b62):
    jsonschema = pytest.importorskip("jsonschema")
    db, data = b62
    _pdfs(_conn(db), data)
    doc = _doc(db, data)
    schema = json.loads((APPLI / "schemas" / "referentiel-1.json").read_text(encoding="utf-8"))
    jsonschema.validate(doc, schema)


# ── F3 Sujets comme cibles distinctes ────────────────────────────────────────

def test_option_a_b_et_c_une_cible_par_sujet_pas_de_c_pour_un_test_court(b62):
    from services.referentiel_documents_compilation import lister_cibles_document
    db, data = b62
    c = _conn(db)
    avant = [x["cible_id"] for x in lister_cibles_document(c, "rd_ev", RID, "evaluation_6e")]
    _documents(c, "ABC", "AB")
    ev = lister_cibles_document(c, "rd_ev", RID, "evaluation_6e")
    tc = lister_cibles_document(c, "rd_tc", RID, "tests_courts_6e")
    c.close()
    assert avant == ["EV01/N11/A1", "EV02/N11/A2"]         # un sujet : identifiants d'avant
    assert [x["cible_id"] for x in ev if x["eval_id"] == "ev1"] == [
        "EV01/N11/A1/sujet-A", "EV01/N11/A1/sujet-B", "EV01/N11/A1/sujet-C"]
    # Test court dans « Évaluations » : A et B seulement (C4).
    assert [x["sujet"] for x in ev if x["eval_id"] == "ev2"] == ["A", "B"]
    assert [x["sujet"] for x in tc] == ["A", "B"]
    noms = [x["nom_fichier"] for x in ev if x["eval_id"] == "ev1"]
    assert len(set(noms)) == 3 and all(n.endswith(f"__{s}.pdf") for n, s in zip(noms, "ABC"))


def test_un_sujet_n_a_une_ref_que_si_son_pdf_est_publie(b62):
    db, data = b62
    c = _conn(db)
    _documents(c, "ABC", "AB")
    _pdfs(c, data, sujets={"A", "C"})          # B non compilé
    c.commit()
    c.close()
    ev1 = next(e for e in _doc(db, data)["evaluations"] if e["id"] == "ev1")
    assert ev1["sujets"] == {"A": "evaluation_6e|EV01/N11/A1/sujet-A", "B": None,
                             "C": "evaluation_6e|EV01/N11/A1/sujet-C"}


def test_le_compilateur_impose_le_sujet_de_la_cible_au_generateur(monkeypatch):
    from services import orchestrateur_compilation as oc
    vus = []

    def faux(conn, cible, options, tikz, tblr):
        vus.append(dict(options))
        raise oc.ProducteurErreur("arrêt du test", code="test")
    monkeypatch.setitem(oc.REGISTRE, "evaluation_6e", faux)
    oc.compiler(None, "evaluation_6e", {"eval_id": "ev1", "sujet": "C"},
                {"sujet": "ABC", "version": "eleve"})
    oc.compiler(None, "evaluation_6e", {"eval_id": "ev1"}, {"sujet": "B"})
    assert vus == [{"sujet": "C", "version": "eleve"}, {"sujet": "B"}]


def test_option_sujet_a_plusieurs_valeurs_acceptee_generateurs_inchanges():
    from services import gabarits_documents as gd
    assert "ABC" in gd.type_document("evaluation_6e").valeurs["sujet"]
    assert "AB" in gd.type_document("tests_courts_6e").valeurs["sujet"]
    assert "AB" in gd.type_document("mer_tests_courts_6e").valeurs["sujet"]
    assert gd.SUJETS_6E == ("A", "B") and gd.SUJETS_EVALUATION_6E == ("A", "B", "C")


# ── F4 Cohérence, version plus récente ───────────────────────────────────────

def test_validation_refuse_les_blocs_incoherents(b62):
    db, data = b62
    _pdfs(_conn(db), data)
    doc = _doc(db, data)
    doc["evaluations"][0]["partie"] = "A9-P1"
    doc["evaluations"][0]["objectifs"] = ["A1-99"]
    doc["evaluations"][0]["sujets"]["B"] = "evaluation_6e|absent"
    doc["evaluations"][1]["sujets"]["C"] = None
    doc["cartes"][0]["parties"] = ["Z1-P1"]
    doc["dependances"] = [{"partie": "A1-P1", "requiert": "A1-P1", "commentaire": ""}]
    doc["empreinte"] = fmt.empreinte(doc)
    e = " | ".join(fmt.valider(doc))
    for attendu in ("partie A9-P1 inconnue", "objectif A1-99 inconnu",
                    "document evaluation_6e|absent absent", "un test court n'a pas de sujet C",
                    "partie Z1-P1 inconnue", "A1-P1 dépend d'elle-même"):
        assert attendu in e


def test_version_mineure_plus_recente_refus_net_sans_liste_de_champs(b62):
    db, data = b62
    doc = _doc(db, data)
    doc["format_version"] = "1.10"         # v0.62.2 : la 1.9 est la version de l'appli
    doc["nouveau_bloc"] = []
    erreurs = fmt.valider(doc)
    assert len(erreurs) == 1 and "plus récent que cette appli" in erreurs[0]
    doc["format_version"] = "2.0"
    assert any("non pris en charge" in x or "inconnu" in x for x in fmt.valider(doc))


# ── F5 Périmètre ─────────────────────────────────────────────────────────────

def test_modele_notions_et_methodes_et_externe_sans_bloc(b62):
    db, data = b62
    c = _conn(db)
    c.execute("UPDATE referentiel_niveaux SET gabarit_documents='cycle4' WHERE id=?", (RID,))
    c.commit()
    ref = dict(c.execute("SELECT * FROM referentiel_niveaux WHERE id=?", (RID,)).fetchone())
    assert dpg.blocs(c, ref, {"sequences": [], "documents_annuels": []}) == {}
    ext = dict(ref, source="externe", gabarit_documents="sixieme")
    assert not dpg.concerne(ext)
    c.close()
    assert not any(b in _doc(db, data) for b in dpg.BLOCS)


# ── D1 Dépendances ───────────────────────────────────────────────────────────

def test_dependance_meme_niveau_objectifs_de_leur_partie_doublon_et_cycle_refuses(b62):
    db, _ = b62
    c = _conn(db)
    a1, a2p1, a2p2 = _pid(c, "A1", 1), _pid(c, "A2", 1), _pid(c, "A2", 2)
    d = dp.ajouter(c, a2p1, a1, "A2-02", "03")
    assert (d["partie"], d["requiert"], d["objectif_code"], d["objectif_requis_code"]) == \
        ("A2-P1", "A1-P1", "A2-02", "A1-03")
    with pytest.raises(dp.DependanceErreur, match="déjà"):
        dp.ajouter(c, a2p1, a1, "02", "03")
    dp.ajouter(c, a2p2, a2p1)
    with pytest.raises(dp.DependanceErreur, match="cycle"):       # A1 → A2-P2 → A2-P1 → A1
        dp.ajouter(c, a1, a2p2)
    with pytest.raises(dp.DependanceErreur, match="elle-même"):
        dp.ajouter(c, a1, a1)
    with pytest.raises(dp.DependanceErreur, match="absent de la partie"):
        dp.ajouter(c, a2p2, a1, "02")                 # A2-02 est dans la partie 1
    with pytest.raises(dp.DependanceErreur, match="pas dans la séquence"):
        dp.ajouter(c, a2p2, a1, "A1-12")
    x03 = _pid(c, "X03", 1)                       # archive : autre périmètre que le principal
    _ins(c, "sequences_par_niveau", id="sn_n10_t", niveau="N10", sequence_code="E1")
    _ins(c, "sequence_parties", id="pt_n10_t", sequence_par_niveau_id="sn_n10_t", numero=1)
    with pytest.raises(dp.DependanceErreur, match="même niveau"):
        dp.ajouter(c, a1, "pt_n10_t")
    assert [x["partie"] for x in dp.lister(c, "N11")] == ["A2-P1", "A2-P2"]
    assert x03 not in {p["id"] for p in dp.parties_du_niveau(c, "N11")}
    c.close()


def test_retrait_et_suppression_de_partie_en_cascade(b62):
    db, _ = b62
    c = _conn(db)
    d1 = dp.ajouter(c, _pid(c, "A2", 1), _pid(c, "A1", 1))
    dp.ajouter(c, _pid(c, "A2", 2), _pid(c, "A2", 1))
    assert dp.retirer(c, d1["id"])["partie"] == "A2-P1"
    c.execute("DELETE FROM sequence_parties WHERE id = 'pt_a2_1'")
    assert dp.lister(c, "N11") == []
    assert c.execute("SELECT COUNT(*) FROM partie_dependances").fetchone()[0] == 0
    c.close()


# ── D2 Import depuis un fichier ──────────────────────────────────────────────

def _fichier(tmp_path, entrees):
    p = tmp_path / "dependances.json"
    p.write_text(json.dumps({"format": "seqenseigne.dependances", "version": 1,
                             "niveaux": {"N11": entrees}}), encoding="utf-8")
    return p


def test_outil_import_essai_a_blanc_apply_idempotent_erreurs_rapportees(b62, tmp_path,
                                                                        capsys):
    from outils import importer_dependances as outil
    db, _ = b62
    entrees = [{"partie": "A2-P1", "requiert": "A1-P1", "objectif": "A2-02",
                "objectif_requis": "A1-03", "commentaire": "sens de la division"},
               {"partie": "A2-P2", "requiert": "A2-P1"},
               {"partie": "B9-P1", "requiert": "A1-P1"},                 # partie absente
               {"partie": "A1-P1", "requiert": "A2-P2"}]                 # cycle
    f = _fichier(tmp_path, entrees)
    assert outil.main(["--db", str(db), "--fichier", str(f)]) == 0
    sortie = capsys.readouterr().out
    assert "2 à ajouter" in sortie and "2 erreur(s)" in sortie and "B9-P1" in sortie
    assert "cycle" in sortie
    c = _conn(db)
    assert c.execute("SELECT COUNT(*) FROM partie_dependances").fetchone()[0] == 0
    c.close()
    assert outil.main(["--db", str(db), "--fichier", str(f), "--apply", "--yes"]) == 0
    assert "2 ajoutée(s)" in capsys.readouterr().out
    assert list((Path(db).parent / "sauvegardes").glob("avant_dependances_*.db"))
    assert outil.main(["--db", str(db), "--fichier", str(f), "--apply", "--yes"]) == 0
    sortie = capsys.readouterr().out
    assert "0 à ajouter, 2 déjà présente(s)" in sortie and "Rien à ajouter" in sortie
    # Une dépendance saisie dans l'atelier, absente du fichier : signalée, gardée.
    c = _conn(db)
    dp.ajouter(c, _pid(c, "A2", 2), _pid(c, "A1", 1), commentaire="saisie à la main")
    c.commit()
    c.close()
    assert outil.main(["--db", str(db), "--fichier", str(f), "--apply", "--yes"]) == 0
    assert "pas dans le fichier (gardées) : 1" in capsys.readouterr().out
    c = _conn(db)
    assert c.execute("SELECT COUNT(*) FROM partie_dependances").fetchone()[0] == 3
    c.close()


def test_fichier_livre_lisible_codes_de_la_base_quatre_niveaux():
    d = json.loads((APPLI / "outils" / "dependances_2027.json").read_text(encoding="utf-8"))
    niveaux = dp.lire_fichier(d)
    assert set(niveaux) == {"N09", "N10", "N11", "N12"}
    for liste in niveaux.values():
        assert liste
        for e in liste:
            assert dp.RE_PARTIE.match(e["partie"]) and dp.RE_PARTIE.match(e["requiert"])
            assert e["partie"] != e["requiert"]
    # B2 → A4 du 1er décembre (3e).
    assert any(e["partie"].startswith("B2-") and e["requiert"].startswith("A4-")
               for e in niveaux["N12"])


# ── P Publication figée complétée ────────────────────────────────────────────

def _fige_en_1_7(db, data, monkeypatch):
    """Publication figée écrite avant la v0.62.0 (sans blocs)."""
    c = _conn(db)
    _figer(c)
    c.commit()
    with monkeypatch.context() as m:
        m.setattr(dpg, "blocs", lambda *a, **k: {})
        doc = fmt.exporter(c, RID, data)
    c.close()
    assert doc["publication_figee"] and "evaluations" not in doc
    return fmt._chemin_publication(data, RID)


def test_completer_publication_figee_aperçu_application_idempotente(b62, monkeypatch):
    db, data = b62
    c = _conn(db)
    _pdfs(c, data)
    c.close()
    chemin = _fige_en_1_7(db, data, monkeypatch)
    avant = json.loads(chemin.read_text(encoding="utf-8"))
    c = _conn(db)
    dp.ajouter(c, _pid(c, "A2", 1), _pid(c, "A1", 1))
    c.commit()
    e = dpg.completer_publication(c, RID, data)               # aperçu
    assert e["applicable"] and e["changements"] == ["evaluations : 0 → 2", "cartes : 0 → 2",
                                                    "dependances : 0 → 1"]
    assert json.loads(chemin.read_text(encoding="utf-8")) == avant      # rien d'écrit
    e = dpg.completer_publication(c, RID, data, appliquer=True)
    assert e["applique"] and (chemin.parent / e["copie"]).is_file()
    apres = json.loads(chemin.read_text(encoding="utf-8"))
    assert apres["format_version"] == "1.8" and fmt.valider(apres) == []
    for k in avant:                       # rien d'autre ne change
        if k not in ("format_version", "empreinte"):
            assert apres[k] == avant[k], k
    assert dpg.completer_publication(c, RID, data)["changements"] == []
    doc = fmt.exporter(c, RID, data)       # le paquet resservira la publication complétée
    assert doc["empreinte"] == apres["empreinte"] and len(doc["evaluations"]) == 2
    c.close()


def test_completer_limite_les_sujets_aux_documents_figes(b62, monkeypatch):
    db, data = b62
    c = _conn(db)
    _pdfs(c, data)
    c.close()
    _fige_en_1_7(db, data, monkeypatch)
    c = _conn(db)
    _documents(c, "ABC", "AB")            # option changée après le figeage
    _pdfs(c, data)
    c.commit()
    dpg.completer_publication(c, RID, data, appliquer=True)
    doc = fmt.exporter(c, RID, data)
    c.close()
    ev1 = next(e for e in doc["evaluations"] if e["id"] == "ev1")
    assert ev1["sujets"]["B"] is None and ev1["sujets"]["C"] is None
    assert fmt.valider(doc) == []


def test_completer_refus_motives(b62, tmp_path):
    db, data = b62
    c = _conn(db)
    e = dpg.completer_publication(c, RID, data)
    assert not e["applicable"] and "modifiable" in e["raison"]
    _figer(c)
    e = dpg.completer_publication(c, RID, data)
    assert not e["applicable"] and "pas encore de publication figée" in e["raison"]
    e = dpg.completer_publication(c, "N11_v2025", data)
    assert not e["applicable"] and "Notions et méthodes" in e["raison"]
    with pytest.raises(dpg.DonneesErreur):
        dpg.completer_publication(c, "inconnu", data)
    c.close()


def test_premier_export_apres_verrouillage_directement_en_1_8(b62):
    db, data = b62
    c = _conn(db)
    _figer(c)
    c.commit()
    doc = fmt.exporter(c, RID, data)
    c.close()
    assert doc["publication_figee"] and doc["format_version"] == "1.8"
    assert json.loads(fmt._chemin_publication(data, RID).read_text())["format_version"] == "1.8"


def test_outil_completer_essai_puis_apply(b62, monkeypatch, capsys):
    from outils import completer_publication_1_8 as outil
    db, data = b62
    chemin = _fige_en_1_7(db, data, monkeypatch)
    # L'outil lit les publications dans le dossier de la base.
    cible = Path(db).parent / "referentiels" / RID / "_publication"
    cible.mkdir(parents=True, exist_ok=True)
    shutil.copy(chemin, cible / "referentiel.json")
    assert outil.main(["--db", str(db)]) == 0
    assert "à compléter" in capsys.readouterr().out
    assert outil.main(["--db", str(db), "--ref", RID]) == 0
    assert "essai à blanc" in capsys.readouterr().out
    assert json.loads((cible / "referentiel.json").read_text())["format_version"] != "1.8"
    assert outil.main(["--db", str(db), "--ref", RID, "--apply", "--yes"]) == 0
    assert "Publication figée complétée" in capsys.readouterr().out
    assert json.loads((cible / "referentiel.json").read_text())["format_version"] == "1.8"
    assert outil.main(["--db", str(db), "--ref", "N11_v2025"]) == 2


# ── C Classe ─────────────────────────────────────────────────────────────────

@pytest.fixture
def classe(tmp_path):
    from app import create_app
    d = tmp_path / "classe"
    d.mkdir()
    a = create_app(d, profil="classe")
    a.config["TESTING"] = True
    return a


def _paquet(db, data):
    c = _conn(db)
    try:
        return pqt.creer(c, data, [RID])[0]
    finally:
        c.close()


def test_import_classe_tables_rapport_lecture_par_partie_identique(b62, classe):
    db, data = b62
    c = _conn(db)
    _pdfs(c, data)
    dp.ajouter(c, _pid(c, "A2", 2), _pid(c, "A1", 1), "12", "03", "signe")
    _figer(c)
    c.commit()
    c.close()
    contenu = _paquet(db, data)
    st = classe.json_store
    with st._conn() as cc:
        a = imp.analyser(cc, st.data_dir, contenu)
    r = a["referentiels"][0]
    assert r["statut"] == "nouveau"
    assert ("Données de progression : 1 évaluation(s), 1 test(s) court(s), 2 carte(s) "
            "d'automatisme dont 1 réactivée(s), 1 dépendance(s) entre parties.") in r["changements"]
    assert "Mise en route du référentiel : cartes d'automatisme." in r["changements"]
    res = imp.importer(st._conn, st.data_dir, contenu)
    assert res["referentiels"][0]["importe"]
    with st._conn() as cc:
        lu = imp.donnees_progression(cc, RID)
        n = {t: cc.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in (
            "referentiel_evaluations_publiees", "referentiel_cartes_publiees",
            "referentiel_dependances_publiees")}
    assert n == {"referentiel_evaluations_publiees": 2, "referentiel_cartes_publiees": 2,
                 "referentiel_dependances_publiees": 1}
    assert lu["totaux"] == {"evaluations": 1, "tests_courts": 1, "cartes": 2, "reactivees": 1,
                            "dependances": 1}
    assert lu["mise_en_route"]["mode"] == "cartes"
    p = {x["code"]: x for x in lu["parties"]}
    assert [e["id"] for e in p["A1-P1"]["evaluations"]] == ["ev1"]
    assert p["A1-P1"]["evaluations"][0]["sujets"] == {"A": "evaluation_6e|EV01/N11/A1"}
    assert p["A1-P1"]["evaluations"][0]["objectifs"] == ["A1-02", "A1-03"]
    assert {x["id"] for x in p["A1-P1"]["cartes"]} == set(_cartes(db).values())
    assert p["A2-P2"]["suppose"] == [{"partie": "A1-P1", "objectif": "A2-12",
                                      "objectif_requis": "A1-03", "commentaire": "signe"}]
    assert p["A1-P1"]["suppose_par"][0]["partie"] == "A2-P2"
    assert p["A2-P2"]["evaluations"][0]["type"] == "test_court"
    with st._conn() as cc:
        assert imp.analyser(cc, st.data_dir, contenu)["referentiels"][0]["statut"] == "identique"


def test_republication_sans_bloc_retire_les_lignes_et_le_dit(b62, classe, monkeypatch):
    db, data = b62
    c = _conn(db)
    _figer(c)
    c.commit()
    c.close()
    st = classe.json_store
    imp.importer(st._conn, st.data_dir, _paquet(db, data))
    # Publication suivante sans données de progression (même référentiel, autre contenu).
    shutil.rmtree(data / "referentiels" / RID / "_publication")
    monkeypatch.setattr(dpg, "blocs", lambda *a, **k: {})
    contenu = _paquet(db, data)
    with st._conn() as cc:
        r = imp.analyser(cc, st.data_dir, contenu)["referentiels"][0]
    assert r["statut"] == "mise_a_jour"
    assert any("Données de progression retirées" in x for x in r["changements"])
    imp.importer(st._conn, st.data_dir, contenu)
    with st._conn() as cc:
        assert imp.donnees_progression(cc, RID)["totaux"]["evaluations"] == 0


def test_document_1_7_rapport_sans_ligne_de_donnees(b62, classe, monkeypatch):
    db, data = b62
    c = _conn(db)
    _figer(c)
    c.commit()
    c.close()
    monkeypatch.setattr(dpg, "blocs", lambda *a, **k: {})
    st = classe.json_store
    with st._conn() as cc:
        r = imp.analyser(cc, st.data_dir, _paquet(db, data))["referentiels"][0]
    assert not any("Données de progression" in x or "Mise en route" in x
                   for x in r["changements"])


# ── R Routes, profils, répartition ───────────────────────────────────────────

def test_routes_atelier_dependances_et_completer(b62):
    from app import create_app
    db, data = b62
    d = Path(db).parent
    if Path(db).name != "seqenseigne.db":
        shutil.copy(db, d / "seqenseigne.db")
    app = create_app(d, profil="atelier")
    cl = app.test_client()
    j = cl.get(f"/api/referentiels/{RID}/dependances").get_json()
    assert j["disponible"] and [p["code"] for p in j["parties"]] == ["A1-P1", "A2-P1", "A2-P2"]
    r = cl.post(f"/api/referentiels/{RID}/dependances",
                json={"partie_id": "pt_a2_2", "requise_id": "pt_a2_1", "objectif": "12"})
    assert r.status_code == 201 and r.get_json()["objectif_code"] == "A2-12"
    r = cl.post(f"/api/referentiels/{RID}/dependances",
                json={"partie_id": "pt_a2_1", "requise_id": "pt_a2_2"})
    assert r.status_code == 409 and r.get_json()["code"] == "cycle"
    dep = cl.get(f"/api/referentiels/{RID}/dependances").get_json()["dependances"][0]["id"]
    assert cl.patch(f"/api/dependances-parties/{dep}", json={"commentaire": "x"}).get_json()[
        "commentaire"] == "x"
    assert cl.delete(f"/api/dependances-parties/{dep}").status_code == 200
    assert cl.delete(f"/api/dependances-parties/{dep}").status_code == 404
    j = cl.get(f"/api/referentiels/{RID}/publication-1-8").get_json()
    assert not j["applicable"] and "modifiable" in j["texte"]
    assert cl.post(f"/api/referentiels/{RID}/publication-1-8/completer").status_code == 409
    v = cl.get(f"/api/publication/referentiels/{RID}/verification").get_json()
    assert "donnees_progression" in v["bilan"]


def test_profil_classe_sans_routes_d_atelier_et_avec_la_lecture(classe):
    cl = classe.test_client()
    assert cl.get(f"/api/referentiels/{RID}/dependances").status_code in (403, 404)
    assert cl.post(f"/api/referentiels/{RID}/publication-1-8/completer").status_code in (403,
                                                                                         404)
    assert cl.get(f"/api/import-publication/referentiels/{RID}/donnees-progression"
                  ).status_code == 404                       # route présente, référentiel absent


def test_tables_classees_dans_la_repartition():
    from services import repartition as rp
    for t in ("referentiel_evaluations_publiees", "referentiel_cartes_publiees",
              "referentiel_dependances_publiees"):
        assert t in rp.TABLES_CLASSE
    assert "partie_dependances" in rp.TABLES_ATELIER


def test_base_sans_parties_de_sequence_pas_de_table_de_dependances():
    """Base de classe (tables d'atelier retirées) : la migration ne crée rien."""
    c = sqlite3.connect(":memory:")
    assert dp.migrer(c) == [] and not dp.disponible(c)
    assert dp.pour_echange(c, "N11", {"A1-P1"}) == []
    c.close()
