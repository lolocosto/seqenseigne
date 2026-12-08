"""tests/test_v0_62_4_plan_mise_en_route.py — v0.62.4

Décision de Laurent du 8 décembre (22 h 24) : les objectifs traités en MER d'un référentiel
forment une pseudo-séquence ; un seul document « Plan de mise en route » par référentiel,
l'équivalent du plan de travail, côté élève seulement.

Invariants protégés (le nom de chaque test dit pourquoi) :
  PM1 au catalogue (à côté de la vue d'ensemble) seulement si le référentiel coche des
      objectifs en MER ; une cible unique ; rien sans objectif en MER, rien hors du mode
      « objectifs traités en MER » ; un référentiel Leitner ne change pas ;
  PM2 version élève seulement (pas de corrigé, pas d'option de version) ;
  PM3 contenu : principe, groupement par séquence d'accueil, une ligne par objectif (code,
      intitulé, fiche de cours, exercices MR, une case par séance prévue, test court sur le
      nombre de questions), total des séances, règle des tests courts (1 pt par question,
      pas de bonus) ;
  PM5 péremption par les fiches, exercices, évaluations et par la liste des objectifs en MER.
"""
from __future__ import annotations

import pytest

from services import objectifs_mer as om
from services import orchestrateur_compilation as orch
from services import plan_mise_en_route as pm
from tests.test_v0_62_2_objectifs_mer_documents import (  # noqa: F401
    RID, RIDL, TBLR, _exo, _ins, _mer, base)

TYPE = "plan_mise_en_route_6e"


def _plan(c, rid=RID):
    return orch.REGISTRE[TYPE](c, {"referentiel_id": rid, "niveau": "N11"}, {}, [], TBLR)


def _cibles(c, rid=RID):
    from services.referentiel_documents_compilation import _lister_cibles
    return _lister_cibles(c, "d", rid, TYPE)


# ── PM1 ─────────────────────────────────────────────────────────────────────

def test_pm1_au_catalogue_a_cote_de_la_vue_seulement_avec_des_objectifs_en_mer(base):
    from services.gabarits_documents import types_du_referentiel
    from services.referentiel_documents import lister_documents
    assert TYPE not in types_du_referentiel(base, RID)
    sans = [d["type_document"] for d in lister_documents(base, RID)]
    _mer(base, "03")
    avec = [d["type_document"] for d in lister_documents(base, RID)]
    assert avec[:2] == [TYPE, "vue_ensemble"]                    # à côté de la vue d'ensemble
    assert [t for t in avec if t != TYPE][:len(sans)] == sans    # les autres gardent leur ordre
    assert TYPE not in types_du_referentiel(base, RIDL)          # Leitner : inchangé


def test_pm1_une_cible_unique_et_rien_sans_objectif_en_mer(base):
    assert _cibles(base) == []
    _mer(base, "03", "13")
    c = _cibles(base)
    assert [x["cible_id"] for x in c] == ["unique"]
    assert c[0]["nom_fichier"] == "plan_mise_en_route_4e.pdf"
    om.definir_traite_en_mer(base, RID, "ob03", False)
    om.definir_traite_en_mer(base, RID, "ob13", False)
    base.commit()
    assert _cibles(base) == []


def test_pm1_hors_du_mode_objectifs_en_mer_les_cases_sont_ignorees(base):
    from services import mise_en_route_referentiel as mer
    _mer(base, "03")
    mer.poser(base, RID, "cartes")
    base.commit()
    assert _cibles(base) == []
    with pytest.raises(orch.ProducteurErreur):
        _plan(base)


def test_pm1_sans_objectif_en_mer_le_producteur_refuse_proprement(base):
    with pytest.raises(orch.ProducteurErreur) as e:
        _plan(base)
    assert e.value.code == "aucun_objectif_mer"


# ── PM2 ─────────────────────────────────────────────────────────────────────

def test_pm2_version_eleve_seulement(base):
    from services.gabarits_documents import TYPE_PLAN_MER
    assert TYPE_PLAN_MER.champs == () and TYPE_PLAN_MER.options == {"actif": False}
    _mer(base, "03")
    tex = _plan(base)
    assert r"\seqVersionCorrigee" not in tex and "corrigé" not in tex


# ── PM3 ─────────────────────────────────────────────────────────────────────

def test_pm3_une_ligne_par_objectif_groupee_par_sequence_d_accueil(base):
    _exo(base, "mr13a", "MR", 2, "MER treize a", ["ob13"])
    _exo(base, "mr13b", "MR", 3, "MER treize b", ["ob13"])
    _mer(base, "03", "13")
    g = pm.lignes(base, RID)
    assert [x["sequence"] for x in g] == ["A1"] and g[0]["nom"] == "Calcul numérique"
    o3, o13 = g[0]["objectifs"]
    assert (o3["etiquette"], o3["fiche"], o3["exercices"], o3["seances"]) == \
        ("A1-03", "Fiche A1-03", ["MR01"], 1.0)
    assert o3["test"] == {"nb_questions": 1, "partage": None}
    assert (o13["etiquette"], o13["fiche"], o13["exercices"], o13["seances"], o13["test"]) == \
        ("A1-13", "", ["MR02", "MR03"], 2.0, None)
    assert pm.total_seances(g) == 3.0


def test_pm3_le_document_contient_principe_cases_test_total_et_regle(base):
    _mer(base, "03", "13")
    tex = _plan(base)
    assert "Plan de mise en route" in tex
    assert "quelques minutes de mise en route" in tex and "un jour d'évaluation" in tex
    from services.plan_travail_6e import souligner
    assert souligner(r"\textgreater{} A1 : Calcul numérique") in tex    # titre souligné du plan
    assert r"\textbf{A1-03} Objectif A1-03" in tex
    ligne13 = next(l for l in tex.splitlines() if l.startswith(r"\textbf{A1-13}"))
    assert ligne13.count(r"\seqPlanMerCase") == 2                # 2 séances prévues
    ligne3 = next(l for l in tex.splitlines() if l.startswith(r"\textbf{A1-03}"))
    assert ligne3.count(r"\seqPlanMerCase") == 2                 # 1 séance + test court
    assert r"/\,1" in ligne3                                     # note sur 1 question
    assert "Total : 3 séances de mise en route" in tex
    assert "1 point par question" in tex and "pas de bonus" in tex
    assert r"\newcommand{\seqPlanMerCase}" in tex


def test_pm3_objectif_sans_seance_signale(base):
    base.execute("UPDATE objectifs SET nb_seances = 0 WHERE id = 'ob03'")
    _mer(base, "03")
    assert "séances à saisir" in _plan(base)


# ── PM5 ─────────────────────────────────────────────────────────────────────

def test_pm5_perime_par_les_atomes_et_la_liste_des_objectifs_en_mer(base):
    from services.peremption_atomes import tables_atomes_pertinentes
    from services.referentiel_documents_compilation import etat_effectif_document
    assert tables_atomes_pertinentes(TYPE) == ["fiches_resume", "exercices", "evaluations"]
    doc = {"referentiel_id": RID, "type_document": TYPE, "compile_ok": 1,
           "compile_date": "2000-01-01 00:00:00"}
    _mer(base, "03")
    assert etat_effectif_document(base, doc) == "perime"
