"""tests/test_v0_62_3_1_validation_mer.py — v0.62.3.1

Signalement de Laurent (7 décembre, 6 h 48) : après la conversion des mises en route de 6e,
« la séquence F1 ne se valide pas parce que les exercices ne sont pas rattachés aux
objectifs » — le hook exigeait des exercices F et A (et une fiche désignée) d'objectifs qui
n'ont que des exercices MR.

Invariants protégés (le nom de chaque test dit pourquoi) :
  VM1 modèle Fiches : un objectif « de mise en route » (exercices MR, avec EV / AC) est
      valide avec fiche de cours (la sienne ou celle de sa partie), test court (le sien ou
      celui de sa partie), un exercice MR et ses critères F et A (règle OM4) ; un objectif
      mixte (F/A et MR) garde la règle ordinaire ; le modèle « Notions et méthodes » ne
      change pas ;
  CV9 la conversion produit des séquences validables : critères vides repris de l'ancienne
      mise en route, sinon valeur sobre ; « Cours » des parties complété ; repassage sur une
      base convertie : complète ce qui manque (essai à blanc sans écriture, puis apply),
      puis « rien à faire » ; contrôle de validation simulé sans écriture.
"""
from __future__ import annotations

import pytest

from services import conversion_mer_6e as cv
from services import objectifs_mer as om
from services import v2_edition as v2
from tests.test_v0_62_3_conversion_mer_6e import (  # noqa: F401
    CORR, _annuler_mer, _ins, base)


def _test_court_libre(c, oid, eid="tc3", num=3):
    _ins(c, "exercices", id=f"q_{eid}", serie="évaluation", titre="Q", enonce="Q",
         niveau="N09", sequence="M03", num=10 + num, serie_code="EV", etat_code="valide")
    _ins(c, "evaluations", id=eid, niveau="N09", numero=num, ordre=num,
         titre=f"Test court {eid}", type_evaluation="test_court", mode_notation="note",
         mtime="2026-01-01 00:00:00")
    _ins(c, "evaluation_exercices", evaluation_id=eid, exercice_id=f"q_{eid}", ordre=1)
    _ins(c, "evaluation_objectifs", evaluation_id=eid, objectif_id=oid)


def _convertir(c):
    _annuler_mer(c)
    plan = cv.planifier(c, CORR)
    res = cv.appliquer(c, plan, maintenant="2026-12-07 08:00:00")
    c.commit()
    return plan, res


def _sn(c, seq):
    return c.execute("SELECT id FROM sequences_par_niveau WHERE niveau = 'N09' AND "
                     "sequence_code = ?", (seq,)).fetchone()[0]


def _raisons(c, seq):
    try:
        v2._valider_sequence_hook(c, _sn(c, seq))
        return []
    except v2.ValidationSequenceErreur as e:
        return list(e.raisons)


# ── VM1 ──────────────────────────────────────────────────────────────────

def test_vm1_definition_de_l_objectif_de_mise_en_route():
    assert om.est_objectif_de_mise_en_route({"MR"})
    assert om.est_objectif_de_mise_en_route({"MR", "EV", "AC"})
    assert not om.est_objectif_de_mise_en_route({"EV"})            # pas d'exercice MR
    assert not om.est_objectif_de_mise_en_route(set())
    assert not om.est_objectif_de_mise_en_route({"MR", "F"})       # mixte
    assert not om.est_objectif_de_mise_en_route({"MR", "TP"})


def test_vm1_f1_se_valide_apres_conversion(base):
    _test_court_libre(base, "ob_M03_02")
    base.commit()
    _convertir(base)
    assert _raisons(base, "F1") == []
    rep = v2.valider_sequence_niveau(base, _sn(base, "F1"))
    assert rep["etat_code"] == "valide"


def test_vm1_objectif_de_mise_en_route_sans_fiche_ni_test_bloque(base):
    _convertir(base)                         # C1-03 (ex-M06-02) : ni fiche, ni test court
    r = _raisons(base, "C1")
    assert "L'objectif 03 (objectif de mise en route) n'a pas de fiche de cours." in r
    assert "L'objectif 03 (objectif de mise en route) n'a pas de test court." in r
    assert not any(x.startswith("L'objectif 03") and "série" in x for x in r)  # ni F / A


def test_vm1_test_court_de_partie_compte_pour_les_deux_objectifs(base):
    _ins(base, "exercices", id="mr13", serie="mise en route", titre="S", enonce="E",
         niveau="N09", sequence="M02", num=9, serie_code="MR", etat_code="valide")
    _ins(base, "objectif_exos", objectif_id="ob_M02_13", serie="MR", exercice_id="mr13",
         ordre=1)
    base.commit()
    _convertir(base)                         # A3-04 / A3-05 : un test, une fiche par partie
    r = _raisons(base, "A3")
    assert not any(x.startswith("L'objectif 04") or x.startswith("L'objectif 05") for x in r)


def test_vm1_objectif_mixte_garde_la_regle_ordinaire(base):
    _test_court_libre(base, "ob_M03_02")
    base.commit()
    _convertir(base)
    _ins(base, "exercices", id="fF1", serie="entraînement", titre="F", enonce="E",
         niveau="N09", sequence="F1", num=1, serie_code="F", etat_code="valide")
    _ins(base, "objectif_exos", objectif_id="ob_M03_02", serie="F", exercice_id="fF1",
         ordre=9)
    r = _raisons(base, "F1")
    assert any(x.startswith("L'objectif 02 n'a pas d'exercice dans la série") and
               "AP" in x for x in r)


def test_vm1_criteres_toujours_exiges(base):
    _test_court_libre(base, "ob_M03_02")
    base.commit()
    _convertir(base)
    base.execute("UPDATE objectifs SET critere_A = '' WHERE id = 'ob_M03_02'")
    assert "L'objectif 02 n'a pas de critère A." in _raisons(base, "F1")


def test_vm1_modele_notions_et_methodes_inchange(base, monkeypatch):
    _test_court_libre(base, "ob_M03_02")
    base.commit()
    _convertir(base)
    from services import gabarits_documents as gd
    monkeypatch.setattr(gd, "gabarit_atelier_du_niveau", lambda conn, niveau: "cycle4")
    r = _raisons(base, "F1")
    assert "L'objectif 02 n'a pas d'exercice dans la série F, A, E." in r


# ── CV9 ──────────────────────────────────────────────────────────────────

def test_cv9_criteres_vides_remplis_valeur_sobre(base):
    _convertir(base)
    f, a = base.execute("SELECT critere_F, critere_A FROM objectifs WHERE id = 'ob_M03_02'"
                        ).fetchone()
    assert (f, a) == (cv.CRITERES_SOBRES["critere_F"], cv.CRITERES_SOBRES["critere_A"])


def test_cv9_criteres_repris_de_l_ancienne_mise_en_route(base):
    _ins(base, "referentiel_niveaux", id="M2026_N09", niveau="N09", version="M2026",
         etat="en_cours", source="externe", type_ref="mer", gabarit_documents="sixieme")
    _ins(base, "referentiel_sequences", referentiel_id="M2026_N09", code="M03", numero=203,
         nom="Mesures")
    _ins(base, "referentiel_objectifs", referentiel_id="M2026_N09", seq_code="M03",
         code="02", nom="Convertir des longueurs", critere_f="Convertit seul.",
         critere_a="")
    base.commit()
    plan = cv.planifier(base, {**CORR})
    srcs = {(c["etiquette"], c["libelle"]): c for c in plan["complements"]["criteres"]}
    assert srcs[("F1-02", "F")]["valeur"] == "Convertit seul."
    assert "M2026_N09" in srcs[("F1-02", "F")]["source"]
    assert srcs[("F1-02", "A")]["source"] == "valeur sobre, à revoir"


def test_cv9_cours_des_parties_existantes_complete(base):
    _convertir(base)                         # A3-01 : critère A vide dans la fixture
    a = base.execute("SELECT critere_A FROM objectifs WHERE id = 'ob_A3_01'").fetchone()[0]
    assert a == cv.CRITERES_COURS_HABITUELS[2]


def test_cv9_criteres_deja_remplis_ne_changent_pas(base):
    base.execute("UPDATE objectifs SET critere_F = 'Mien', critere_A = 'Mien A' WHERE "
                 "id = 'ob_M03_02'")
    base.commit()
    _convertir(base)
    assert tuple(base.execute("SELECT critere_F, critere_A FROM objectifs WHERE "
                              "id = 'ob_M03_02'").fetchone()) == ("Mien", "Mien A")


def test_cv9_repassage_complete_ce_qui_manque_puis_rien_a_faire(base):
    _test_court_libre(base, "ob_M03_02")
    base.commit()
    _convertir(base)
    base.execute("UPDATE objectifs SET critere_F = '' WHERE id = 'ob_M03_02'")
    base.execute("UPDATE evaluations SET objectif_id = NULL WHERE id = 'tc3'")
    base.commit()
    plan = cv.planifier(base, CORR)
    verif = cv.verifier_validation(base, plan)
    base.rollback()
    # essai à blanc et simulation : rien d'écrit
    assert base.execute("SELECT critere_F FROM objectifs WHERE id = 'ob_M03_02'"
                        ).fetchone()[0] == ""
    assert base.execute("SELECT objectif_id FROM evaluations WHERE id = 'tc3'"
                        ).fetchone()[0] is None
    assert plan["etat"] == "a_completer"
    assert [t["id"] for t in plan["tests"]] == ["tc3"]
    assert {v["sequence"]: v["ok"] for v in verif}["F1"] is True
    assert _raisons(base, "F1")              # toujours bloquée tant que rien n'est appliqué
    res = cv.appliquer(base, plan)
    base.commit()
    assert res["criteres"] == 1 and res["tests"] == 1
    assert _raisons(base, "F1") == []
    assert cv.planifier(base, CORR)["etat"] == "rien_a_faire"


def test_cv9_rapport_donne_le_controle_de_validation(base):
    _annuler_mer(base)
    base.commit()
    plan = cv.planifier(base, CORR)
    verif = cv.verifier_validation(base, plan)
    base.rollback()
    texte = cv.rapport_texte(plan, verification=verif)
    assert "Contrôle de validation des séquences touchées (après conversion, simulé)" in texte
    assert "F1 : NON validable" in texte     # pas de test court pour F1-02 dans la fixture
    assert "Compléments pour la validation des séquences" in texte
    assert cv.planifier(base, CORR)["objectifs"][0]["ancien"] == "M02-02"   # rien écrit


def test_cv9_outil_repassage_a_blanc_puis_apply(base, app):
    from outils import convertir_mer_6e as outil
    import json as _json
    p = app.json_store.db_path.parent / "corr.json"
    p.write_text(_json.dumps(CORR), encoding="utf-8")
    _convertir(base)
    base.execute("UPDATE objectifs SET critere_A = '' WHERE id = 'ob_M03_02'")
    base.commit()
    db = app.json_store.db_path
    assert outil.main(["--db", str(db), "--correspondance", str(p)]) == 0
    assert base.execute("SELECT critere_A FROM objectifs WHERE id = 'ob_M03_02'"
                        ).fetchone()[0] == ""                      # essai à blanc
    assert outil.main(["--db", str(db), "--correspondance", str(p), "--apply",
                       "--yes"]) == 0
    assert base.execute("SELECT critere_A FROM objectifs WHERE id = 'ob_M03_02'"
                        ).fetchone()[0] == cv.CRITERES_SOBRES["critere_A"]
    assert list((db.parent / "sauvegardes").glob("avant_conversion_mer_6e_*.db"))
    assert list((db.parent / "sauvegardes").glob("complement_mer_6e_*.txt"))
    assert cv.planifier(base, CORR)["etat"] == "rien_a_faire"
