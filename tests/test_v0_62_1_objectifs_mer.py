"""tests/test_v0_62_1_objectifs_mer.py — v0.62.1

Brief v0.62.1 (`col4/BRIEF_V0621.md`) et décisions de Laurent du 6 décembre (16 h 47 :
modèle à un seul référentiel ; 16 h 49 : « méthode = objectif »). Un référentiel marque les
objectifs qu'il traite en mise en route (MER) ; un atelier atomique « Objectif » réunit la
fiche de cours (ex-fiche de résumé, qui est la méthode de l'objectif et renvoie aux notions
utiles) et le test court ; une catégorie d'exercices « MER » s'imprime avec la mise en forme
« Exercices de séance ».

Invariants protégés (le nom de chaque test dit pourquoi) :
  OM1 la case « traité en MER » appartient au référentiel (deux référentiels du même niveau
      peuvent différer) ; jamais pour l'objectif « Cours » ni une séquence Mnn ; seulement
      pour un interne principal au modèle « Fiches » non figé ;
  OM2 au verrouillage, les codes sont figés : la liste ne dépend plus de l'atelier ;
  OM3 un test court par objectif ; rattacher ne touche ni le contenu ni `mtime` ;
  OM4 règle de validation : fiche de cours + test court + exercice MER par objectif en MER ;
      un référentiel sans objectif en MER : aucune raison de plus (rien ne change) ;
  OM5 « Copier en MER » : l'original ne change pas ; clé de lot `exercices_mer` ;
  OM6 « Exercices de séance » : la planche de la 6e, une fiche par exercice, dans l'ordre ;
  OM7 conversion des tests courts de 6e : essai à blanc sans écriture, premier objectif,
      cycle 4 non touché, sans perte, idempotente, sauvegarde ;
  AO  atelier Objectif : sections facultatives / obligatoires, état, validation groupée,
      notions utiles (méthode = objectif), routes et rendu ;
  R   « fiche de cours » partout : plus aucun « fiche de résumé » visible.
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pytest

from services import atelier_objectif as ao
from services import objectifs_mer as om

APPLI = Path(__file__).resolve().parent.parent


def _ins(c, table, **v):
    c.execute(f"INSERT INTO {table} ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",
              tuple(v.values()))


def _conn(app):
    c = sqlite3.connect(app.json_store.db_path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def _ref(c, rid, niveau="N11", etat="en_cours", gabarit="sixieme", source="interne",
         type_ref="principal"):
    _ins(c, "referentiel_niveaux", id=rid, niveau=niveau, version=rid,
         etat=etat, source=source, type_ref=type_ref, gabarit_documents=gabarit)


@pytest.fixture
def base(app):
    """N11/A1 : partie 1 (Cours 01, objectifs 02 et 03), partie 2 (Cours 11, 12) ; fiche
    de cours de A1-02 ; exercice F01 de A1-02 ; deux tests courts libres (N11, N10) ;
    une évaluation ordinaire ; référentiels 2027_N11 (équipe) et 2027_N11L (Leitner)."""
    c = _conn(app)
    _ins(c, "sequences_du_cycle", id="sc_a1", cycle_code="C04", code="A1", numero=11,
         nom="Nombres relatifs")
    _ins(c, "sequences_par_niveau", id="sn_a1", niveau="N11", sequence_code="A1")
    _ins(c, "sequences_par_niveau", id="sn_m1", niveau="N11", sequence_code="M01")
    for num, codes in ((1, ("01", "02", "03")), (2, ("11", "12"))):
        _ins(c, "sequence_parties", id=f"pt{num}", sequence_par_niveau_id="sn_a1", numero=num)
        for code in codes:
            _ins(c, "objectifs", id=f"ob{code}", partie_id=f"pt{num}", code=code,
                 nom=f"Objectif A1-{code}")
    _ins(c, "sequence_parties", id="ptm", sequence_par_niveau_id="sn_m1", numero=1)
    _ins(c, "objectifs", id="obm", partie_id="ptm", code="02", nom="Objectif de MER Mnn")
    from services import fiches_resume as fr
    fr.creer_fiche(c, objectif_id="ob02", titre="Fiche A1-02",
                   sections=[{"titre": "Méthode", "items": ["contenu"]}])
    _ins(c, "exercices", id="exf", serie="fondamental", titre="Calculer", enonce="E",
         corrige="C", variables=r"\xintdefvar a:=2;", niveau="N11", sequence="A1", num=1,
         serie_code="F", etat_code="valide")
    _ins(c, "objectif_exos", objectif_id="ob02", serie="F", exercice_id="exf", ordre=1)
    for eid, niv, num, typ in (("tc1", "N11", 1, "test_court"), ("tc2", "N10", 1, "test_court"),
                               ("ev1", "N11", 2, "evaluation")):
        _ins(c, "evaluations", id=eid, niveau=niv, numero=num, ordre=num,
             titre=f"{typ} {eid}", type_evaluation=typ, mode_notation="aucun",
             mtime="2026-01-01 00:00:00")
    _ins(c, "exercices", id="exq", serie="évaluation", titre="Q", enonce="Q", niveau="N11",
         sequence="A1", num=1, serie_code="EV", etat_code="en_cours")
    _ins(c, "evaluation_exercices", evaluation_id="tc1", exercice_id="exq", ordre=1)
    _ref(c, "2027_N11")
    _ref(c, "2027_N11L")
    # v0.62.3 (MU3) — la case « traité en MER » n'existe qu'en mode « objectifs traités en
    # MER » : le référentiel de l'équipe est dans ce mode, le Leitner en mode cartes.
    c.execute("UPDATE referentiel_niveaux SET mise_en_route = 'objectifs_mer' WHERE id = "
              "'2027_N11'")
    c.execute("UPDATE referentiel_niveaux SET mise_en_route = 'cartes' WHERE id = '2027_N11L'")
    c.commit()
    yield c
    c.close()


# ── OM1 ───────────────────────────────────────────────────────────────────

def test_om1_la_case_mer_appartient_au_referentiel_pas_a_l_objectif(base):
    om.definir_traite_en_mer(base, "2027_N11", "ob02", True)
    assert om.ids_traites_en_mer(base, "2027_N11") == {"ob02"}
    assert om.ids_traites_en_mer(base, "2027_N11L") == set()     # Leitner : aucune case
    om.definir_traite_en_mer(base, "2027_N11", "ob02", False)
    assert om.ids_traites_en_mer(base, "2027_N11") == set()


@pytest.mark.parametrize("obj,code", [("ob01", "objectif_cours"), ("ob11", "objectif_cours"),
                                      ("obm", "sequence_mer")])
def test_om1_jamais_l_objectif_cours_ni_une_sequence_mnn(base, obj, code):
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.definir_traite_en_mer(base, "2027_N11", obj, True)
    assert e.value.code == code


@pytest.mark.parametrize("etat,gabarit,source,type_ref,code", [
    ("verrouille", "sixieme", "interne", "principal", "referentiel_fige"),
    ("utilise", "sixieme", "interne", "principal", "referentiel_fige"),
    ("en_cours", "cycle4", "interne", "principal", "non_eligible"),
    ("en_cours", "sixieme", "externe", "principal", "non_eligible"),
    ("en_cours", "sixieme", "interne", "mer", "non_eligible")])
def test_om1_seulement_un_interne_principal_au_modele_fiches_non_fige(
        base, etat, gabarit, source, type_ref, code):
    _ref(base, "2027_N11x", etat=etat, gabarit=gabarit, source=source, type_ref=type_ref)
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.definir_traite_en_mer(base, "2027_N11x", "ob02", True)
    assert e.value.code == code


def test_om1_objectif_d_un_autre_niveau_refuse(base):
    _ref(base, "2027_N10", niveau="N10")
    base.execute("UPDATE referentiel_niveaux SET mise_en_route = 'objectifs_mer' WHERE id = "
                 "'2027_N10'")                                     # v0.62.3 (MU3)
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.definir_traite_en_mer(base, "2027_N10", "ob02", True)
    assert e.value.code == "niveau_incoherent"


# ── OM2 ───────────────────────────────────────────────────────────────────

def test_om2_au_verrouillage_les_codes_sont_figes_et_survivent_a_l_atelier(base):
    om.definir_traite_en_mer(base, "2027_N11", "ob03", True)
    base.execute("UPDATE objectifs SET code = '04' WHERE id = 'ob03'")
    assert om.figer(base, "2027_N11") == 1
    assert tuple(base.execute("SELECT seq_code, objectif_code FROM referentiel_objectifs_mer"
                              ).fetchone()) == ("A1", "04")
    base.execute("DELETE FROM objectifs WHERE id = 'ob03'")
    d = om.objectifs_traites_en_mer(base, "2027_N11")
    assert d[0]["etiquette"] == "A1-04" and d[0]["present"] is False


def test_om2_le_verrouillage_complet_appelle_le_figeage_des_objectifs_mer():
    src = (APPLI / "services" / "referentiel_figeage.py").read_text(encoding="utf-8")
    i = src.index("ri.ecrire_instantane(conn, ref_id) if par_atelier")
    assert "_om.figer(conn, ref_id)" in src[i:i + 400]


# ── OM3 ───────────────────────────────────────────────────────────────────

def test_om3_rattacher_ne_touche_ni_contenu_ni_mtime_et_ajoute_le_lien(base):
    t = om.rattacher_test_court(base, "tc1", "ob02")
    assert t["id"] == "tc1" and t["nb_questions"] == 1
    assert tuple(base.execute("SELECT mtime, objectif_id FROM evaluations WHERE id='tc1'"
                              ).fetchone()) == ("2026-01-01 00:00:00", "ob02")
    assert base.execute("SELECT COUNT(*) FROM evaluation_objectifs WHERE evaluation_id='tc1' "
                        "AND objectif_id='ob02'").fetchone()[0] == 1
    assert om.rattacher_test_court(base, "tc1", "ob02")["id"] == "tc1"     # idempotent


@pytest.mark.parametrize("eid,obj,code", [("ev1", "ob02", "pas_un_test_court"),
                                          ("tc2", "ob02", "niveau_incoherent"),
                                          ("tc1", "ob01", "objectif_cours")])
def test_om3_refus_motives(base, eid, obj, code):
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.rattacher_test_court(base, eid, obj)
    assert e.value.code == code


def test_om3_un_seul_test_court_par_objectif_et_un_objectif_par_test(base):
    om.rattacher_test_court(base, "tc1", "ob02")
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.creer_test_court(base, "ob02")
    assert e.value.code == "objectif_a_deja_un_test"
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.rattacher_test_court(base, "tc1", "ob03")
    assert e.value.code == "deja_rattache"
    with pytest.raises(sqlite3.IntegrityError):              # garde de la base aussi
        base.execute("UPDATE evaluations SET objectif_id='ob02' WHERE id='ev1'")


def test_om3_creer_puis_detacher_le_test_court_redevient_une_ressource(base):
    t = om.creer_test_court(base, "ob03")
    r = base.execute("SELECT type_evaluation, niveau, titre FROM evaluations WHERE id=?",
                     (t["id"],)).fetchone()
    assert tuple(r) == ("test_court", "N11", "Test court --- Objectif A1-03")
    om.detacher_test_court(base, "ob03")
    assert om.test_court(base, "ob03") is None
    assert t["id"] in {x["id"] for x in om.tests_courts_libres(base, "N11")}


# ── OM4 ───────────────────────────────────────────────────────────────────

def test_om4_objectif_en_mer_exige_fiche_test_et_exercice_mer(base):
    om.definir_traite_en_mer(base, "2027_N11", "ob02", True)
    om.definir_traite_en_mer(base, "2027_N11", "ob03", True)
    # v0.62.2 (D18e) — un référentiel en MER est en mode « progression de mise en route »
    # (sinon une raison de plus, testée dans test_v0_62_2_objectifs_mer_documents.py).
    from services.mise_en_route_referentiel import poser
    poser(base, "2027_N11", "progression", "")
    r = om.raisons_validation(base, "2027_N11")
    assert r == ["objectif traité en MER A1-02 sans test court, exercice MER",
                 "objectif traité en MER A1-03 sans fiche de cours, test court, exercice MER"]
    om.rattacher_test_court(base, "tc1", "ob02")
    om.copier_en_mer(base, "exf")
    assert om.raisons_validation(base, "2027_N11") == [
        "objectif traité en MER A1-03 sans fiche de cours, test court, exercice MER"]


def test_om4_la_validation_du_referentiel_porte_la_regle_et_rien_sans_mer(base):
    from services.referentiel_validation import evaluer_eligibilite_validation
    sans = evaluer_eligibilite_validation(base, "2027_N11L")
    assert sans["details"]["objectifs_mer_incomplets"] == []
    om.definir_traite_en_mer(base, "2027_N11", "ob03", True)
    avec = evaluer_eligibilite_validation(base, "2027_N11")
    assert any("A1-03" in r for r in avec["raisons"])
    assert not avec["eligible"]
    # Le référentiel Leitner du même niveau n'est pas concerné.
    assert evaluer_eligibilite_validation(base, "2027_N11L")["raisons"] == sans["raisons"]


# ── OM5 ───────────────────────────────────────────────────────────────────

def test_om5_copier_en_mer_ne_change_pas_l_original(base):
    avant = tuple(base.execute("SELECT * FROM exercices WHERE id='exf'").fetchone())
    copie = om.copier_en_mer(base, "exf")
    assert tuple(base.execute("SELECT * FROM exercices WHERE id='exf'").fetchone()) == avant
    r = base.execute("SELECT serie, serie_code, num, enonce, corrige, variables, etat_code "
                     "FROM exercices WHERE id=?", (copie["id"],)).fetchone()
    assert tuple(r) == ("mise en route", "MR", 1, "E", "C", r"\xintdefvar a:=2;", "en_cours")
    assert copie["code"] == "MR01" and copie["objectifs"] == ["ob02"]
    assert [x["code"] for x in om.exercices_mer(base, "ob02")] == ["MR01"]
    assert om.copier_en_mer(base, "exf")["code"] == "MR02"
    with pytest.raises(om.ObjectifMerErreur):
        om.copier_en_mer(base, copie["id"])


def test_om5_cle_de_lot_exercices_mer_dans_la_serie_mr():
    import outils.import_lot6e as imp
    assert ("exercices_mer", "MR", "exercice MER") in imp.DOCUMENTS_LOT
    assert imp.SERIE_TEXTE["MR"] == "mise en route"


# ── OM6 ───────────────────────────────────────────────────────────────────

def _deux_exercices_mer(base):
    for k, fmt in ((1, ""), (2, "demi")):
        _ins(base, "exercices", id=f"mr{k}", serie="mise en route", titre=f"Répéter {k}",
             enonce=f"ENONCE{k}", corrige=f"CORRIGE{k}", niveau="N11", sequence="A1", num=k,
             serie_code="MR", etat_code="en_cours", format_planche=fmt)
        _ins(base, "objectif_exos", objectif_id="ob02", serie="MR", exercice_id=f"mr{k}",
             ordre=k)


def test_om6_exercices_de_seance_reprennent_la_planche_de_la_6e(base):
    _deux_exercices_mer(base)
    objs = [om.objectif(base, "ob02")]
    corps = "\n".join(om.corps_exercices_seance(base, objs, 3, "eleve"))
    assert corps.count(r"\begin{seqBande}") == 2
    assert r"\begin{seqPlancheFiches}{3}" in corps and r"\begin{seqPlancheFiches}{2}" in corps
    assert corps.index("ENONCE1") < corps.index("ENONCE2")
    assert "Mise en route A1-02 --- séance 2" in corps and "CORRIGE1" not in corps
    corrige = "\n".join(om.corps_exercices_seance(base, objs, 4, "corrigee"))
    assert "CORRIGE1" in corrige and "Corrigés rédigés --- A1-02" in corrige


def test_om6_refus_par_page_invalide_ou_sans_exercice(base):
    with pytest.raises(om.ObjectifMerErreur):
        om.corps_exercices_seance(base, [om.objectif(base, "ob03")], 4)
    _deux_exercices_mer(base)
    with pytest.raises(om.ObjectifMerErreur):
        om.corps_exercices_seance(base, [om.objectif(base, "ob02")], 5)


@pytest.fixture
def document_simple(monkeypatch):
    """`livret_sequence_6e.document` réduit au corps (le préambule réel lit le paquet
    LaTeX indexé, absent d'une base de test) : on vérifie le corps émis."""
    import services.livret_sequence_6e as l6
    monkeypatch.setattr(l6, "document", lambda conn, niveau, titre, corps, corrige, *a, **k:
                        "\\begin{document}\n" + "\n".join(corps) + "\n\\end{document}")


def test_om6_document_du_referentiel_rassemble_ses_objectifs_en_mer(base, document_simple):
    _deux_exercices_mer(base)
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.generer_exercices_seance(base, ref_id="2027_N11")
    assert e.value.code == "aucun_objectif_mer"
    om.definir_traite_en_mer(base, "2027_N11", "ob02", True)
    tex = om.generer_exercices_seance(base, ref_id="2027_N11", par_page=2)
    assert r"\begin{document}" in tex and "ENONCE2" in tex
    assert r"objectifs en MER (2027\_N11)" in tex                  # « _ » échappé (en-tête)


# ── OM7 ───────────────────────────────────────────────────────────────────

@pytest.fixture
def base6e(base):
    """Trois tests courts de 6e : à un objectif, à deux objectifs (le premier par code est
    rattaché), sans objectif ; un test court de 4e (cycle 4) relié à un objectif."""
    c = base
    _ins(c, "sequences_par_niveau", id="sn6", niveau="N09", sequence_code="B1")
    _ins(c, "sequence_parties", id="pt6", sequence_par_niveau_id="sn6", numero=1)
    for code in ("01", "02", "03", "04"):
        _ins(c, "objectifs", id=f"o6_{code}", partie_id="pt6", code=code, nom=f"B1-{code}")
    for eid, num, objs in (("t61", 9, ("o6_04",)), ("t62", 10, ("o6_03", "o6_02")),
                           ("t63", 11, ())):
        _ins(c, "evaluations", id=eid, niveau="N09", numero=num, ordre=num,
             titre=f"Test court --- {eid}", type_evaluation="test_court",
             mtime="2026-02-02 00:00:00")
        for o in objs:
            _ins(c, "evaluation_objectifs", evaluation_id=eid, objectif_id=o)
    _ins(c, "evaluation_objectifs", evaluation_id="tc1", objectif_id="ob03")
    c.commit()
    return c


def test_om7_plan_premier_objectif_cycle4_non_touche(base6e):
    p = om.plan_conversion_tests_courts(base6e)
    assert [(e["numero"], e["cible"]) for e in p["a_rattacher"]] == [(9, "B1-04"), (10, "B1-02")]
    assert p["a_rattacher"][1]["objectifs"] == ["B1-02", "B1-03"]
    assert [e["numero"] for e in p["ignores"]] == [11]
    assert p["cycle4"] == 2


def test_om7_appliquer_sans_perte_et_idempotent(base6e):
    liens = base6e.execute("SELECT * FROM evaluation_objectifs ORDER BY 1, 2").fetchall()
    mtimes = base6e.execute("SELECT id, mtime FROM evaluations ORDER BY id").fetchall()
    om.appliquer_conversion_tests_courts(base6e)
    assert base6e.execute("SELECT * FROM evaluation_objectifs ORDER BY 1, 2").fetchall() == liens
    assert base6e.execute("SELECT id, mtime FROM evaluations ORDER BY id").fetchall() == mtimes
    assert om.test_court(base6e, "o6_02")["id"] == "t62"
    assert om.test_court(base6e, "ob03") is None                      # cycle 4 non touché
    assert om.plan_conversion_tests_courts(base6e)["a_rattacher"] == []


def test_om7_outil_essai_a_blanc_n_ecrit_rien_puis_apply_sauvegarde(tmp_path, base6e, capsys):
    base6e.commit()
    db = tmp_path / "copie.db"
    dst = sqlite3.connect(db)
    base6e.backup(dst)
    dst.execute("DROP INDEX IF EXISTS idx_evaluations_objectif")
    dst.execute("ALTER TABLE evaluations DROP COLUMN objectif_id")
    dst.commit()
    dst.close()
    from outils import convertir_tests_courts_6e as outil
    assert outil.main(["--db", str(db)]) == 0
    c = sqlite3.connect(db)
    assert "objectif_id" not in {r[1] for r in c.execute("PRAGMA table_info(evaluations)")}
    c.close()
    assert "à rattacher à leur objectif : 2" in capsys.readouterr().out
    assert outil.main(["--db", str(db), "--apply", "--yes"]) == 0
    assert list((tmp_path / "sauvegardes").glob("avant_tests_courts_objectif_*.db"))
    c = sqlite3.connect(db)
    assert dict(c.execute("SELECT id, objectif_id FROM evaluations WHERE niveau='N09'")) == {
        "t61": "o6_04", "t62": "o6_02", "t63": None}
    c.close()
    assert outil.main(["--db", str(db), "--apply", "--yes"]) == 0
    assert "Rien à rattacher." in capsys.readouterr().out


# ── AO Atelier Objectif ───────────────────────────────────────────────────

def test_ao_liste_sans_cours_sections_facultatives(base):
    lst = ao.lister(base, "N11", "A1")
    assert [o["code"] for o in lst] == ["A1-02", "A1-03", "A1-12"]
    o2 = lst[0]
    assert o2["fiche"]["titre"] == "Fiche A1-02" and o2["test_court"] is None
    assert o2["requis"] is False and o2["manques"] == []
    assert lst[1]["etat_code"] == "en_cours"                        # aucune section


def test_ao_sections_obligatoires_quand_un_referentiel_traite_en_mer(base):
    om.definir_traite_en_mer(base, "2027_N11", "ob02", True)
    d = ao.lire(base, "ob02")
    assert d["requis"] and d["traite_en_mer"] == ["2027_N11"]
    assert d["manques"] == ["test court", "exercice MER"]
    with pytest.raises(ao.AtelierObjectifErreur) as e:
        ao.changer_etat(base, "ob02", "valide")
    assert "manque test court, exercice MER" in e.value.raisons[0]


def test_ao_valider_valide_fiche_et_test_puis_repasser_en_cours(base):
    om.rattacher_test_court(base, "tc1", "ob02")
    d = ao.changer_etat(base, "ob02", "valide")
    assert d["etat_code"] == "valide"
    assert d["fiche"]["etat_code"] == "valide" and d["test_court"]["etat_code"] == "valide"
    d = ao.changer_etat(base, "ob02", "en_cours")
    assert d["fiche"]["etat_code"] == "en_cours" and d["test_court"]["etat_code"] == "en_cours"


def test_ao_methode_egale_objectif_notions_utiles_modifiables(base):
    _ins(base, "notions", id="n1", titre="Relatifs", niveau="N11", sequence="A1",
         num_connaissance=1)
    _ins(base, "notions", id="n2", titre="Ailleurs", niveau="N11", sequence="B1",
         num_connaissance=1)
    d = ao.modifier(base, "ob02", {"notions": ["n1"]})
    assert [n["code"] for n in d["notions"]] == ["C01"]
    with pytest.raises(ao.AtelierObjectifErreur):
        ao.modifier(base, "ob02", {"notions": ["n2"]})            # autre séquence


def test_ao_creer_fiche_de_cours_une_seule_par_objectif(base):
    d = ao.creer_fiche_de_cours(base, "ob03")
    assert d["fiche"]["titre"] == "Objectif A1-03"
    with pytest.raises(ao.AtelierObjectifErreur):
        ao.creer_fiche_de_cours(base, "ob03")
    with pytest.raises(ao.AtelierObjectifErreur):
        ao.creer_fiche_de_cours(base, "ob01")


# ── Routes, profils, arbre ────────────────────────────────────────────────

def test_routes_atelier_objectif(client, base, document_simple):
    r = client.get("/api/objectifs-atelier?niveau=N11&sequence=A1")
    assert r.status_code == 200 and len(r.get_json()) == 3
    assert client.get("/api/objectifs-atelier?niveau=X").status_code == 400
    r = client.post("/api/objectifs-atelier/ob02/test-court", json={"evaluation_id": "tc1"})
    assert r.status_code == 201 and r.get_json()["test_court"]["id"] == "tc1"
    r = client.put("/api/referentiels/2027_N11/objectifs-mer/ob03", json={"traite_en_mer": True})
    assert r.status_code == 200 and r.get_json()["objectifs"][0]["etiquette"] == "A1-03"
    r = client.patch("/api/objectifs-atelier/ob03/etat", json={"etat_code": "valide"})
    assert r.status_code == 400 and r.get_json()["raisons"]
    r = client.get("/api/objectifs-atelier/ob02/rendu-tex?document=seances")
    assert r.status_code == 400                                     # aucun exercice MER
    r = client.post("/api/exercices/exf/copier-mer")
    assert r.status_code == 201 and r.get_json()["code"] == "MR01"
    r = client.get("/api/objectifs-atelier/ob02/rendu-tex?document=seances&par_page=2")
    assert r.status_code == 200 and r"\begin{seqPlancheFiches}{2}" in r.get_data(as_text=True)
    lst = client.get("/api/evaluations?niveau=N11").get_json()["evaluations"]
    assert {e["id"]: e.get("objectif_rattache") for e in lst}["tc1"] == "A1-02"


def test_arbre_porte_la_case_seulement_pour_un_referentiel_eligible(client, base):
    om.definir_traite_en_mer(base, "2027_N11", "ob02", True)
    base.commit()
    d = client.get("/api/referentiels/2027_N11/arbre").get_json()
    # v0.62.3 (CV2) — + nombre d'objectifs issus des anciennes mises en route à cocher.
    assert d["objectifs_mer"] == {"eligible": True, "raison": "", "modifiable": True,
                                  "issus_a_cocher": 0}
    objs = {o["code"]: o for s in d["arbre"]["sequences"] for p in s["parties"]
            for o in p["objectifs"]}
    assert objs["02"]["traite_en_mer"] is True and objs["03"]["traite_en_mer"] is False
    assert "traite_en_mer" not in objs["01"]                         # Cours
    _ref(base, "2027_N11c", gabarit="cycle4")
    base.commit()
    d = client.get("/api/referentiels/2027_N11c/arbre").get_json()
    assert d["objectifs_mer"]["eligible"] is False
    assert all("traite_en_mer" not in o for s in d["arbre"]["sequences"]
               for p in s["parties"] for o in p["objectifs"])


def test_profil_le_blueprint_est_de_l_atelier():
    from services import profils
    assert profils.categorie_blueprint("objectifs_atelier") == "atelier"


def test_migration_ajoute_colonne_et_table_vides(base):
    assert "objectif_id" in {r[1] for r in base.execute("PRAGMA table_info(evaluations)")}
    assert base.execute("SELECT COUNT(*) FROM referentiel_objectifs_mer").fetchone()[0] == 0
    assert om.migrer(base) == []                                    # idempotente


# ── R « fiche de cours » partout ──────────────────────────────────────────

def test_r_plus_aucune_fiche_de_resume_visible():
    motif = re.compile(r"[Ff]iches?\s+de\s+résumé")
    fichiers = [APPLI / "templates" / "index.html"]
    fichiers += sorted((APPLI / "static").glob("*.js"))
    for d in ("services", "routes", "persistence", "outils"):
        fichiers += sorted((APPLI / d).rglob("*.py"))
    trouves = [f"{f.name}:{i}" for f in fichiers
               for i, ligne in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
               if motif.search(ligne) and "avant la v0.62.1" not in ligne
               and "fiche « de résumé »" not in ligne]
    assert trouves == []
    assert ">Fiche de cours</button>" in (APPLI / "templates" / "index.html").read_text(
        encoding="utf-8")


def test_migration_jamais_la_table_d_atelier_dans_une_base_de_classe(tmp_path):
    """Base de classe (référentiels importés, pas d'objectifs d'atelier) : la table des
    objectifs en MER, table d'atelier (`repartition.TABLES_ATELIER`), n'y est pas créée."""
    from services import repartition
    assert "referentiel_objectifs_mer" in repartition.TABLES_ATELIER
    c = sqlite3.connect(tmp_path / "classe.db")
    c.execute("CREATE TABLE referentiel_niveaux (id TEXT PRIMARY KEY, niveau TEXT, etat TEXT)")
    assert om.migrer(c) == []
    assert c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='referentiel_objectifs_mer'"
                     ).fetchone()[0] == 0
    c.close()
