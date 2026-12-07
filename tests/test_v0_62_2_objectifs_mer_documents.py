"""tests/test_v0_62_2_objectifs_mer_documents.py — v0.62.2

Brief v0.62.2 (`col4/BRIEF_V0622.md`) : objectifs traités en mise en route (MER), seconde
partie. Décisions de Laurent du 6 décembre (15 h 25 : « sortir ces objectifs des exercices,
des fiches de cours, des TP, des évaluations sommatives » ; 16 h 47 : un seul référentiel ;
16 h 49 : « méthode = objectif ») ; réponses par défaut du cadrage (questions 4 à 7).

Invariants protégés (le nom de chaque test dit pourquoi) :
  FM1 sans objectif en MER (ou sans référentiel), chaque document est produit exactement
      comme avant (même .tex) : c'est la garantie de non-régression du filtrage ;
  FM2 livret, corrigés, fiches de cours : la section d'un objectif en MER disparaît
      (bandeau, suivi, activités, fiche, exercices, encarts) ; un exercice partagé reste sous
      l'objectif restant ; une partie toute en MER disparaît avec sa carte mentale ;
  FM3 plan de travail : durée hors MER, numéros du livret filtré ;
  FM4 évaluation allégée : barème ramené à 20 par proportion au demi-point, bonus inchangé,
      10 min par objectif restant ; retirée si tous ses objectifs sont en MER ; un test court
      perd ses questions sans barème sur 20 ;
  FM5 TP / AC / AT : retirés seulement si tous leurs objectifs sont en MER, avertissement
      sinon ;
  FM7 cartes d'automatisme non publiées ; FM8 vue d'ensemble ;
  OM8 document de MER du référentiel (fiche de cours, exercices de séance, test court) ;
  D18e mode « progression de mise en route » sans référentiel séparé ;
  E6, E7 publication 1.9 (blocs facultatifs, empreinte inchangée sans eux), import classe.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from services import filtrage_mer as fm
from services import objectifs_mer as om
from services import orchestrateur_compilation as orch

APPLI = Path(__file__).resolve().parent.parent
TBLR = ["booktabs", "varwidth"]
RID, RIDL = "2027_N11", "2027_N11L"


def _ins(c, table, **v):
    c.execute(f"INSERT INTO {table} ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",
              tuple(v.values()))


def _conn(app):
    c = sqlite3.connect(app.json_store.db_path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def _exo(c, eid, serie, num, titre, liens, serie_lien=None, **kw):
    _ins(c, "exercices", id=eid, serie=serie, titre=titre, enonce=f"Énoncé {titre}",
         corrige="", niveau="N11", sequence="A1", num=num, serie_code=serie,
         etat_code="valide", **kw)
    for oid in liens:
        _ins(c, "objectif_exos", objectif_id=oid, serie=serie_lien or serie, exercice_id=eid,
             ordre=num)


@pytest.fixture
def base(app):
    """N11/A1 : partie 1 (Cours 01, objectifs 02 et 03), partie 2 (Cours 11, objectifs 12 et
    13). Fiches de cours de 02, 03, 12 ; exercices EN de 02 et 03, un exercice partagé
    03 + 12 ; activité d'introduction de 03 (aussi rattachée à la partie) ; TP de 03 seul, TP
    de 02 + 03, AC de 02 ; encart de 03 ; carte mentale de la partie 2 ; évaluation de 02 et
    03 (8 + 12 points, bonus 2) ; évaluation de 12 et 13 ; test court rattaché à 03 ;
    exercice MER de 03. Référentiels 2027_N11 (équipe, Fiches) et 2027_N11L (Leitner)."""
    c = _conn(app)
    from tests.test_v0_52_1_gabarits_documents import SQL_PAQUET
    c.executescript(SQL_PAQUET)                  # tables du paquet LaTeX indexé (vides)
    _ins(c, "sequences_du_cycle", id="sc_a1", cycle_code="C04", code="A1", numero=11,
         nom="Calcul numérique")
    _ins(c, "sequences_par_niveau", id="sn_a1", niveau="N11", sequence_code="A1")
    seances = {"01": 1, "02": 2, "03": 1, "11": 1, "12": 1, "13": 2}
    for num, codes in ((1, ("01", "02", "03")), (2, ("11", "12", "13"))):
        _ins(c, "sequence_parties", id=f"pt{num}", sequence_par_niveau_id="sn_a1", numero=num)
        for code in codes:
            _ins(c, "objectifs", id=f"ob{code}", partie_id=f"pt{num}", code=code,
                 nom=f"Objectif A1-{code}", nb_seances=seances[code])
    from services import fiches_resume as fr
    for o in ("02", "03", "12"):
        fr.creer_fiche(c, objectif_id=f"ob{o}", titre=f"Fiche A1-{o}",
                       sections=[{"titre": "Méthode", "items": [f"contenu {o}"]}])
    _exo(c, "ex2", "F", 1, "Exo deux", ["ob02"])
    _exo(c, "ex3", "F", 2, "Exo trois", ["ob03"])
    _exo(c, "exs", "F", 3, "Exo partage", ["ob03", "ob12"])
    _exo(c, "ae3", "AE", 1, "Activite trois", ["ob03"])
    _ins(c, "partie_exos_revision_approche", partie_id="pt1", type="EA", exercice_id="ae3",
         ordre=1)
    _exo(c, "tp3", "TP", 1, "TP trois", ["ob03"])
    _exo(c, "tp23", "TP", 2, "TP deux trois", ["ob02", "ob03"])
    _exo(c, "ac2", "AC", 1, "AC deux", ["ob02"])
    _exo(c, "mr3", "MR", 1, "MER trois", ["ob03"])
    from services import encarts as en
    en.migrer(c)
    en.creer(c, "N11", "A1", 1, objectif_id="ob03", titre="Encart de trois", texte="Texte")
    from services import cartes_mentales as cm
    cm.migrer(c)
    _ins(c, "cartes_mentales", id="cm_p2", partie_id="pt2", niveau="N11", sequence="A1",
         titre="Carte P2", latex="\\begin{seqCarteMentaleSix}{P2}\\seqCMBranche{a}{b}"
         "\\end{seqCarteMentaleSix}", etat_code="valide", mtime="2026-01-01")
    for eid, num, typ, objs in (("ev1", 1, "evaluation", ("ob02", "ob03")),
                                ("ev2", 2, "evaluation", ("ob12", "ob13")),
                                ("tc3", 3, "test_court", ("ob03",))):
        _ins(c, "evaluations", id=eid, niveau="N11", numero=num, ordre=num,
             titre=f"{typ} {eid}", type_evaluation=typ, mode_notation="note_criteres",
             mtime="2026-01-01 00:00:00")
        for o in objs:
            _ins(c, "evaluation_objectifs", evaluation_id=eid, objectif_id=o)
    for eid, ev, obj, pts, ordre in (("q2", "ev1", "ob02", 8, 1), ("q3", "ev1", "ob03", 12, 2),
                                     ("qb", "ev1", None, 2, 3), ("q12", "ev2", "ob12", 10, 1),
                                     ("q13", "ev2", "ob13", 10, 2), ("t3", "tc3", "ob03", 1, 1)):
        _ins(c, "exercices", id=eid, serie="évaluation", titre=f"Q {eid}", enonce="Q",
             niveau="N11", sequence="A1", num=ordre, serie_code="EV", etat_code="valide")
        _ins(c, "evaluation_exercices", evaluation_id=ev, exercice_id=eid, ordre=ordre,
             bareme_points=pts)
        if obj:
            _ins(c, "objectif_exos", objectif_id=obj, serie="EV", exercice_id=eid, ordre=ordre)
    for rid in (RID, RIDL):
        _ins(c, "referentiel_niveaux", id=rid, niveau="N11", version=rid, etat="en_cours",
             source="interne", type_ref="principal", gabarit_documents="sixieme")
    # v0.62.3 (MU3) — la case « traité en MER » ne compte qu'en mode « objectifs traités en
    # MER » : le référentiel de l'équipe est dans ce mode.
    c.execute("UPDATE referentiel_niveaux SET mise_en_route = 'objectifs_mer' WHERE id = ?",
              (RID,))
    om.rattacher_test_court(c, "tc3", "ob03")
    c.commit()
    yield c
    c.close()


def _mer(c, *codes):
    for code in codes:
        om.definir_traite_en_mer(c, RID, f"ob{code}", True)
    c.commit()


def _produire(c, typ, rid, **cible):
    cible = {"niveau": "N11", **cible, "referentiel_id": rid, "gabarit": "sixieme"}
    return orch.REGISTRE[typ](c, cible, {}, [], TBLR)


# ── FM1 Sans objectif en MER : rien ne change ────────────────────────────────

@pytest.mark.parametrize("typ,cible", [
    ("livret_sequence_6e", {"sequence": "A1"}), ("corriges_6e", {"sequence": "A1"}),
    ("fiches_cours_6e", {"sequence": "A1"}), ("plans_travail_6e", {"sequence": "A1"}),
    ("cartes_mentales_6e", {"sequence": "A1"}), ("evaluation_6e", {"eval_id": "ev1"}),
    ("evaluation_6e", {"eval_id": "ev2"})])
def test_fm1_sans_objectif_en_mer_le_document_est_celui_d_avant(base, typ, cible):
    """Un référentiel qui ne coche rien (Leitner) produit le même .tex que sans référentiel,
    même quand un autre référentiel du niveau coche des objectifs."""
    avant = _produire(base, typ, None, **cible)
    _mer(base, "03", "12", "13")
    assert _produire(base, typ, RIDL, **cible) == avant
    assert _produire(base, typ, None, **cible) == avant
    assert fm.objectifs_exclus(base, RIDL) == frozenset()


def test_fm1_alleger_sans_exclus_rend_la_structure_elle_meme(base):
    from services.render_evaluation import structure_evaluation_6e
    st = structure_evaluation_6e(base, "ev1")
    assert fm.alleger(st, frozenset()) is st
    assert fm.filtrer_sequence(base, {"parties": []}, frozenset()) == {"parties": []}


# ── FM2 Livret de séquence ───────────────────────────────────────────────────

def test_fm2_la_section_d_un_objectif_en_mer_disparait_du_livret(base):
    _mer(base, "03")
    tex = _produire(base, "livret_sequence_6e", RID, sequence="A1")
    assert r"\seqBandeauCapacite{A1-03}" not in tex
    assert "A1-03/{" not in tex                          # tableau de suivi de la couverture
    assert "Fiche A1-03" not in tex and "Encart de trois" not in tex
    assert "Exo trois" not in tex
    assert r"\seqBandeauCapacite{A1-02}" in tex and "Fiche A1-02" in tex


def test_fm2_un_exercice_partage_reste_sous_l_objectif_restant(base):
    """L4 : un exercice relié à un objectif en MER et à un objectif restant sert encore."""
    _mer(base, "03")
    tex = _produire(base, "livret_sequence_6e", RID, sequence="A1")
    i12, ip = tex.index(r"\seqBandeauCapacite{A1-12}"), tex.index("Exo partage")
    assert ip > i12


def test_fm2_l_activite_d_un_objectif_en_mer_ne_remonte_pas_en_tete_de_partie(base):
    """L1 : l'activité de A1-03, aussi rattachée à la partie, s'affichait sous son bandeau ;
    l'objectif retiré, elle ne doit pas réapparaître comme activité de partie."""
    avant = _produire(base, "livret_sequence_6e", RID, sequence="A1")
    assert "Activite trois" in avant
    _mer(base, "03")
    assert "Activite trois" not in _produire(base, "livret_sequence_6e", RID, sequence="A1")


def test_fm2_une_partie_toute_en_mer_disparait_avec_sa_carte_mentale(base):
    avant = _produire(base, "livret_sequence_6e", RID, sequence="A1")
    assert "Partie 2" in avant and "seqCarteMentaleSix" in avant
    _mer(base, "12", "13")
    tex = _produire(base, "livret_sequence_6e", RID, sequence="A1")
    assert "Partie 2" not in tex and "seqCarteMentaleSix" not in tex
    assert "Exo partage" in tex                          # encore relié à A1-03, restant
    with pytest.raises(Exception):
        _produire(base, "cartes_mentales_6e", RID, sequence="A1")   # plus aucune carte


def test_fm2_corriges_et_fiches_de_cours_sans_les_objectifs_en_mer(base):
    _mer(base, "03")
    assert "Fiche A1-03" not in _produire(base, "fiches_cours_6e", RID, sequence="A1")
    assert "Fiche A1-03" not in _produire(base, "corriges_6e", RID, sequence="A1")
    assert "Fiche A1-02" in _produire(base, "fiches_cours_6e", RID, sequence="A1")


def test_fm2_une_sequence_sans_objectif_restant_n_est_plus_une_cible(base):
    from services.referentiel_documents_compilation import _lister_cibles
    assert [x["sequence"] for x in _lister_cibles(base, "d", RID, "livret_sequence_6e")] == ["A1"]
    _mer(base, "02", "03", "12", "13")
    assert _lister_cibles(base, "d", RID, "livret_sequence_6e") == []
    assert _lister_cibles(base, "d", RIDL, "livret_sequence_6e") != []


# ── FM3 Plan de travail ──────────────────────────────────────────────────────

def test_fm3_plan_de_travail_duree_hors_mer_et_numeros_du_livret_filtre(base):
    avant = _produire(base, "plans_travail_6e", RID, sequence="A1")
    assert "8 séances" in avant                          # 1+2+1 + 1+1+2
    _mer(base, "12", "13")
    tex = _produire(base, "plans_travail_6e", RID, sequence="A1")
    assert "4 séances" in tex                            # partie 2 retirée (Cours compris)
    assert "A1-12" not in tex and "A1-13" not in tex
    assert "évaluation «~evaluation ev2~»" not in tex    # toute en MER : retirée


# ── FM4 Évaluations allégées ─────────────────────────────────────────────────

def test_fm4_repartir_points_au_demi_point_somme_exacte():
    assert fm.repartir_points([8.0], 20) == [20.0]
    r = fm.repartir_points([3.0, 3.0, 3.0], 20)
    assert sum(r) == 20 and all((x * 2).is_integer() for x in r)
    assert fm.repartir_points([1.0, 2.0, 3.0], 20) == [3.5, 6.5, 10.0]
    assert fm.repartir_points([], 20) == []


def test_fm4_bareme_ramene_a_20_bonus_inchange_duree_10_min_par_objectif_restant(base):
    _mer(base, "03")
    st = fm.structure_evaluation(base, "ev1", fm.objectifs_exclus(base, RID))
    assert [o["etiquette"] for o in st["objectifs"]] == ["A1-02"]
    assert st["total"] == 20 and st["bonus"] == 2
    assert [(e["exercice_id"], e["points"]) for e in st["exercices"]] == [("q2", 20.0),
                                                                         ("qb", 2.0)]
    assert st["allegee"] == {"retires": ["A1-03"], "total_origine": 20.0, "duree": 10}
    tex = _produire(base, "evaluation_6e", RID, eval_id="ev1")
    assert r"\seqBaremeCompetences{A1-02/{20},Bonus/{2}}{20}" in tex
    assert "10 min" in tex and "Q q3" not in tex


def test_fm4_evaluation_toute_en_mer_retiree_des_cibles(base):
    from services.referentiel_documents_compilation import _lister_cibles
    _mer(base, "12", "13")
    ids = [x["eval_id"] for x in _lister_cibles(base, "d", RID, "evaluation_6e")]
    assert "ev2" not in ids and "ev1" in ids
    assert "ev2" in [x["eval_id"] for x in _lister_cibles(base, "d", RIDL, "evaluation_6e")]


def test_fm4_un_test_court_perd_ses_questions_sans_bareme_sur_20(base):
    from services.render_evaluation import structure_evaluation_6e
    st = structure_evaluation_6e(base, "ev1")
    st = {**st, "id": "tc3"}                             # même structure, lue comme test court
    lt = fm.alleger(st, {"ob03"}, bareme_20=False)
    assert lt["total"] == 8 and lt["allegee"]["duree"] is None


# ── FM5 TP, AC, AT ; FM6 avertissements ─────────────────────────────────────

def test_fm5_tp_retire_si_tous_ses_objectifs_en_mer_sinon_avertissement(base):
    from services.referentiel_documents_compilation import _lister_cibles
    _mer(base, "03")
    tps = [x["exercice_id"] for x in _lister_cibles(base, "d", RID, "travaux_personnels_6e")]
    assert "tp3" not in tps and "tp23" in tps
    av = fm.avertissements(base, RID)
    assert any("TP02" in a and "A1-03" in a for a in av)
    assert not any("TP01" in a for a in av)
    from services.referentiel_validation import evaluer_eligibilite_validation
    assert evaluer_eligibilite_validation(base, RID)["avertissements"] == av
    assert evaluer_eligibilite_validation(base, RIDL)["avertissements"] == []


def test_fm6_carte_mentale_d_une_partie_en_partie_en_mer_gardee_avec_avertissement(base):
    _mer(base, "12")
    assert any("carte mentale A1 partie 2" in a for a in fm.avertissements(base, RID))
    assert "seqCarteMentaleSix" in _produire(base, "livret_sequence_6e", RID, sequence="A1")


# ── FM7, FM8 ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("typ", ["livret_cartes_recap", "livret_cartes_planches",
                                 "planches_parties_6e", "tests_courts_6e"])
def test_fm7_pas_de_cartes_d_automatisme_pour_un_referentiel_qui_traite_des_objectifs_en_mer(
        base, typ):
    from services.referentiel_documents_compilation import _lister_cibles
    _mer(base, "03")
    assert _lister_cibles(base, "d", RID, typ) == []


def test_fm8_vue_ensemble_marque_mer_et_ne_compte_pas_ses_seances(base):
    from services.vue_ensemble_referentiel import generer_vue_ensemble, structure
    avant = generer_vue_ensemble(base, RID)
    avant_leitner = generer_vue_ensemble(base, RIDL)
    assert structure(base, RID)["seances"] == 8
    _mer(base, "03", "12", "13")
    st = structure(base, RID)
    assert st["seances"] == 3 and st["nb_objectifs_mer"] == 3 and st["nb_objectifs"] == 1
    p2 = st["domaines"][0]["sequences"][0]["parties"][1]
    assert p2["mer"] and p2["seances"] == 0
    tex = generer_vue_ensemble(base, RID)
    assert "(MER)" in tex and "Objectifs en MER & 3" in tex
    assert generer_vue_ensemble(base, RIDL) == avant_leitner
    assert tex != avant


# ── OM8 Document de MER du référentiel ───────────────────────────────────────

def test_om8_document_de_mer_au_catalogue_seulement_avec_des_objectifs_en_mer(base):
    from services.gabarits_documents import TYPES_OBJECTIFS_MER, types_du_referentiel
    from services.referentiel_documents import lister_documents
    assert not set(TYPES_OBJECTIFS_MER) & set(types_du_referentiel(base, RID))
    lister_documents(base, RID)
    _mer(base, "03")
    types = [d["type_document"] for d in lister_documents(base, RID)]
    assert types[-3:] == list(TYPES_OBJECTIFS_MER)        # posés en fin de liste
    assert not set(TYPES_OBJECTIFS_MER) & set(types_du_referentiel(base, RIDL))


def test_om8_une_cible_par_objectif_en_mer_rattachee_a_sa_partie(base):
    from services.referentiel_documents_compilation import _lister_cibles
    _mer(base, "03", "13")
    fiches = _lister_cibles(base, "d", RID, "objectifs_mer_fiches_6e")
    assert [(x["cible_id"], x["partie"]) for x in fiches] == [("N11/A1/A1-03", 1)]  # 13 : sans fiche
    seances = _lister_cibles(base, "d", RID, "objectifs_mer_seances_6e")
    assert [x["cible_id"] for x in seances] == ["N11/A1/A1-03"]
    tests = _lister_cibles(base, "d", RID, "objectifs_mer_tests_courts_6e")
    assert [(x["cible_id"], x["eval_id"]) for x in tests] == [("N11/A1/A1-03", "tc3")]
    assert fiches[0]["nom_fichier"] == "objectifs_mer_fiches_4e__N11__A1__A1-03.pdf"


def test_om8_documents_produits_fiche_complete_planche_et_test_court(base):
    _mer(base, "03")
    fiche = _produire(base, "objectifs_mer_fiches_6e", RID, objectif_id="ob03")
    assert "Fiche A1-03" in fiche and r"\seqVersionACompleter" in fiche
    complete = orch.REGISTRE["objectifs_mer_fiches_6e"](
        base, {"objectif_id": "ob03"}, {"version": "corrigee"}, [], TBLR)
    assert r"\seqVersionComplete" in complete
    planche = _produire(base, "objectifs_mer_seances_6e", RID, objectif_id="ob03")
    assert r"\begin{seqPlancheFiches}" in planche and "Mise en route A1-03" in planche
    test = _produire(base, "objectifs_mer_tests_courts_6e", RID, eval_id="tc3")
    assert "Q t3" in test


# ── OM9 Péremption ───────────────────────────────────────────────────────────

def test_om9_cocher_un_objectif_en_mer_perime_les_documents_compiles_avant(base):
    from services.referentiel_documents_compilation import etat_effectif_document
    doc = {"referentiel_id": RID, "type_document": "livret_sequence_6e", "compile_ok": 1,
           "compile_date": "2099-01-01 00:00:00"}
    assert etat_effectif_document(base, doc) == "ok"
    assert om.date_maj(base, RID) is None
    _mer(base, "03")
    assert om.date_maj(base, RID) is not None
    assert etat_effectif_document(base, {**doc, "compile_date": "2000-01-01 00:00:00"}) == \
        "perime"
    assert etat_effectif_document(base, doc) == "ok"                 # recompilé depuis
    om.definir_traite_en_mer(base, RID, "ob03", False)                # décocher aussi
    assert etat_effectif_document(base, {**doc, "compile_date": "2000-01-01 00:00:00"}) == \
        "perime"
    assert om.date_maj(base, RIDL) is None                            # l'autre référentiel


# ── D18e Mode de mise en route ───────────────────────────────────────────────

def test_d18e_devenue_mu5_objectifs_mer_sans_referentiel_separe(base):
    """v0.62.3 — D18e remplacée par MU1 / MU5 : le mode `objectifs_mer` ne demande ni
    référentiel de MER ni objectif coché (avertissement) ; le format d'échange garde le nom
    `progression` (MU2)."""
    from services import mise_en_route_referentiel as mer
    assert mer.poser(base, RID, "progression", "")["mode"] == "objectifs_mer"
    assert mer.pour_echange(base, RID) == {"mode": "progression"}
    assert mer.raison_objectifs_mer(base, RID) == ""


def test_d18e_devenue_mu3_en_mode_cartes_les_cases_sont_ignorees(base):
    from services import mise_en_route_referentiel as mer
    _mer(base, "03")
    mer.poser(base, RID, "cartes")
    assert mer.raison_objectifs_mer(base, RID) == ""
    assert om.raisons_validation(base, RID) == []                # ignorées, pas bloquantes
    assert any("ignoré" in a for a in mer.avertissements(base, RID))


# ── E6, E7 Publication 1.9, import côté classe ───────────────────────────────

def _export(c, rid):
    from services import format_referentiel as fmt
    return fmt.construire(c, rid)


def test_e6_publication_sans_objectif_en_mer_ni_test_rattache_inchangee(base):
    from services import format_referentiel as fmt
    om.detacher_test_court(base, "ob03")
    doc = _export(base, RIDL)
    assert "objectifs_mer" not in doc and "tests_courts_objectifs" not in doc
    assert doc["format_version"] in ("1.2", "1.8")
    assert fmt.valider(doc) == []


def test_e6_publication_1_9_objectifs_mer_et_tests_courts_par_objectif(base):
    from services import format_referentiel as fmt
    from services.referentiels_internes import ecrire_instantane
    ecrire_instantane(base, RID)
    ecrire_instantane(base, RIDL)
    leitner = _export(base, RIDL)
    assert leitner["tests_courts_objectifs"] == [{"objectif": "A1-03", "evaluation": "tc3"}]
    assert "objectifs_mer" not in leitner and leitner["format_version"] == "1.9"
    _mer(base, "03")
    doc = _export(base, RID)
    assert doc["format_version"] == "1.9" and fmt.valider(doc) == []
    assert doc["objectifs_mer"] == [{"objectif": "A1-03", "partie": "A1-P1", "nb_seances": 1,
                                     "test_court": "tc3"}]
    p1 = doc["sequences"][0]["parties"][0]
    assert p1["nb_seances"] == 3                         # 1 (Cours) + 2 (A1-02), sans A1-03
    ev = {e["id"]: e for e in doc.get("evaluations", [])}
    assert ev["ev1"]["objectifs"] == ["A1-02"] and ev["ev1"]["duree"] == 10      # E7
    assert "tc3" in ev                                   # test court d'un objectif en MER


def test_e6_une_version_plus_recente_est_refusee_proprement(base):
    from services import format_referentiel as fmt
    assert fmt.FORMAT_VERSION == "1.9"
    assert "plus récent" in fmt._version_trop_recente("1.10")
    assert fmt._version_trop_recente("1.9") == ""


def test_e6_import_cote_classe_stocke_et_relit_les_blocs_1_9(base):
    from services import import_publication as ip
    ip.migrer(base)
    doc = {"objectifs_mer": [{"objectif": "A1-03", "partie": "A1-P1", "nb_seances": 1,
                              "test_court": "tc3"}],
           "tests_courts_objectifs": [{"objectif": "A1-03", "evaluation": "tc3"}]}
    ip._appliquer_donnees_progression(base, RID, doc)
    assert ip._compter_actuel(base, RID)["objectifs_mer"] == 1
    assert ip._compter_donnees(doc)["tests_courts_objectifs"] == 1
    assert "objectifs_mer" not in ip._compter_donnees({})            # 1.8 : rapport inchangé
    lu = ip.donnees_progression(base, RID)
    assert lu["objectifs_mer"][0]["objectif"] == "A1-03"
    assert lu["tests_courts_objectifs"] == {"tc3": "A1-03"}


def test_e6_tables_classees_dans_la_repartition():
    from services import repartition as rp
    for t in ("referentiel_objectifs_mer_publies", "referentiel_tests_courts_publies"):
        assert t in rp.TABLES_CLASSE
    assert "objectif_methodes_reprises" in rp.TABLES_ATELIER
    assert "referentiel_objectifs_mer_maj" in rp.TABLES_ATELIER
