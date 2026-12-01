"""tests/test_v0_61_1_sujet_c_restes.py — v0.61.1

Brief col4/BRIEF_V0611.md (décisions du 25 novembre) et ajout du coordinateur
(clé `cartes_reactivees` des lots de 4e). Chaque test nomme ce qu'il protège :

  C  sujet C = rattrapage, en plus de A et B, pour les évaluations (pas les tests
     courts) : stockage sans perte, import (même forme que A/B), rendu, document
     « Évaluations », séance d'évaluation, tout-compiler, avertissement (jamais
     un refus) quand il manque ;
  D  durée affichée sur chaque sujet d'évaluation, sans doublon ;
  P  planches de cartes par partie (même générateur que celles de la séquence) ;
  T  tests courts retirés du document « Évaluations » quand « Tests courts » est publié ;
  M  mode de mise en route saisissable dans l'éditeur d'un référentiel externe ;
  E  encarts dans la Recherche et le rendu par lot ;
  R  cartes réactivées : rattachement sans copie d'une carte de 5e (ou 6e) à un
     objectif de 4e, à l'import et dans l'interface.

Décisions : doc/redemarrage_v0_61_1.md.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from outils import import_lot6e as imp
from services import render_evaluation as rev
from services import sujet_c as sc
from tests.test_v0_52_0_import_lot6e import base as base_v052  # noqa: F401
from tests.test_v0_58_0_migration_themes_codes import _ins
from tests.test_v0_59_0_ref4e_fiches import (  # noqa: F401
    _archiver,
    _importer,
    base,
    base4e,
)
from tests.test_v0_60_0_version2_fiches import _lot, b4  # noqa: F401

EV = "Évaluation --- Produits"
TC = "Test court --- Produits"


def _sujet(lettre: str, bonus=1, pts=(6, 4), titre1="Exercice 1") -> str:
    sous = "Sujet C --- rattrapage" if lettre == "C" else f"Sujet {lettre}"
    return ("\\seqTitreEvalSix{%s}{Séquence A1 --- %s --- 20 min}\n"
            "\\seqExoEval{%s}{%g pts --- A1-02}\nQuestion 1 (%s).\n"
            "\\seqExoEval{Exercice 2}{%g pts --- A1-03}\nQuestion 2 (%s).\n"
            "\\seqExoEval{Bonus}{%g pt --- A1-02}\nQuestion bonus (%s).\n"
            % (EV, sous, titre1, pts[0], lettre, pts[1], lettre, bonus, lettre))


def _entree(lettre: str, titre=EV, **kw) -> dict:
    return {"titre": titre, "sujet": lettre, "partie": 1, "calculatrice": "interdite",
            "latex": _sujet(lettre, **kw), "bareme": [["A1-02", 6], ["A1-03", 4], ["Bonus", 1]],
            "total": 10}


def _evaluations(*lettres, **kw_c):
    def modif(lot):
        lot["evaluations"] = [_entree(x, **(kw_c if x == "C" else {})) for x in lettres]
    return modif


def _conn(db):
    c = sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    return c


_PAQUET = """
CREATE TABLE IF NOT EXISTS paquet_definitions (
    nom TEXT PRIMARY KEY, type_latex TEXT, args_spec TEXT, corps TEXT,
    corps_fin TEXT, texte_complet TEXT, fichier_source TEXT, ligne_debut INTEGER,
    macros_appelees TEXT, environnements_utilises TEXT,
    statut_rendu_atome TEXT DEFAULT 'reutilise', contenu_atome TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS paquet_requirepackage (
    fichier_source TEXT NOT NULL, ordre INTEGER NOT NULL, nom TEXT NOT NULL,
    options TEXT NOT NULL DEFAULT '', PRIMARY KEY (fichier_source, ordre));
"""


def _imp(db, lots, capsys, *extra):
    """Import --apply ; tables du paquet (vides) posées pour les rendus."""
    capsys.readouterr()
    assert _importer(db, lots, "--apply", "--yes", *extra) == 0
    c = sqlite3.connect(db)
    c.executescript(_PAQUET)
    c.close()
    return capsys.readouterr().out


def _ev_id(c, titre=EV):
    return c.execute("SELECT id FROM evaluations WHERE niveau='N11' AND titre=?",
                     (titre,)).fetchone()[0]


def _sujets_c(c, titre=EV):
    return [r[0] for r in c.execute(
        "SELECT x.sujet_c_enonce FROM evaluation_exercices ee JOIN exercices x ON "
        "x.id = ee.exercice_id JOIN evaluations e ON e.id = ee.evaluation_id WHERE "
        "e.niveau='N11' AND e.titre=? ORDER BY ee.ordre", (titre,))]


def _app(db):
    from app import create_app
    return create_app(Path(db).parent, profil="atelier")


# ── C2 Stockage et migration ─────────────────────────────────────────────────

def test_c2_migration_ajoute_deux_colonnes_vides_sans_rien_reecrire(tmp_path):
    db = tmp_path / "m.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE exercices (id TEXT PRIMARY KEY, enonce TEXT, mtime TEXT)")
    c.execute("INSERT INTO exercices VALUES ('e1', 'A', '2026-01-01')")
    assert sc.migrer(c, appliquer=False) == ["sujet_c_enonce", "sujet_c_corrige"]
    assert not sc.colonnes_presentes(c)                     # essai : rien d'écrit
    assert sc.migrer(c) == ["sujet_c_enonce", "sujet_c_corrige"]
    assert sc.migrer(c) == []                               # idempotent
    assert c.execute("SELECT enonce, mtime, sujet_c_enonce FROM exercices").fetchone() == \
        ("A", "2026-01-01", "")


def test_c2_outil_migrer_sujet_c_essai_a_blanc_puis_apply_avec_sauvegarde(tmp_path, capsys):
    from outils import migrer_sujet_c as outil
    db = tmp_path / "seqenseigne.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE exercices (id TEXT PRIMARY KEY, enonce TEXT)")
    c.execute("CREATE TABLE evaluations (id TEXT, niveau TEXT, numero INT)")
    c.commit()
    c.close()
    avant = db.read_bytes()
    assert outil.main(["--db", str(db)]) == 0
    assert db.read_bytes() == avant and "Essai à blanc" in capsys.readouterr().out
    assert outil.main(["--db", str(db), "--apply", "--yes"]) == 0
    assert list((tmp_path / "sauvegardes").glob("avant_sujet_c_*.db"))
    assert outil.main(["--db", str(db), "--apply", "--yes"]) == 0
    assert "rien à faire" in capsys.readouterr().out


# ── C1/I1 Import d'un sujet C (même forme que A et B) ────────────────────────

def test_c1_lot_avec_sujet_c_stocke_dans_les_exercices_ev_et_reimport_nul(b4, tmp_path,
                                                                          capsys):
    lots = _lot(tmp_path, _evaluations("A", "B", "C", titre1="Autre titre"))
    out = _imp(b4, lots, capsys)
    assert "sujets A, B et C (rattrapage)" in out
    assert "titre de document en double" not in out          # A, B, C ne sont pas des doublons
    c = _conn(b4)
    s = _sujets_c(c)
    assert len(s) == 3 and all("(C)" in x for x in s)
    assert s[0].startswith(sc.MARQUE_TITRE_C + " Autre titre")   # titre propre au sujet C
    assert "(A)" in c.execute("SELECT x.enonce FROM evaluation_exercices ee JOIN exercices x "
                              "ON x.id=ee.exercice_id ORDER BY ee.ordre").fetchone()[0]
    out2 = _imp(b4, lots, capsys)
    assert "inchangé 3" in out2 and "mis à jour" not in out2.split("== A1 ==")[1].split("==")[0]


def test_i1_sujet_c_non_conforme_anomalie_seul_c_ignore_a_et_b_importes(b4, tmp_path, capsys):
    lots = _lot(tmp_path, _evaluations("A", "B", "C", pts=(5, 5)))
    out = _imp(b4, lots, capsys)
    assert "sujet C non importé (exercice 1 : 6 pts A1-02 au sujet A, 5 pts A1-02 au " \
           "sujet C) ; sujets A et B importés" in out
    c = _conn(b4)
    assert _sujets_c(c) == ["", "", ""] and len(_sujets_c(c)) == 3


def test_i3_sujet_c_absent_avertissement_pas_refus(b4, tmp_path, capsys):
    out = _imp(b4, _lot(tmp_path, _evaluations("A", "B")), capsys)
    assert f"A1 évaluation « {EV} » : sujet C (rattrapage) absent du lot" in out
    assert _sujets_c(_conn(b4)) == ["", "", ""]


def test_c4_sujet_c_d_un_test_court_ignore_et_signale(b4, tmp_path, capsys):
    def modif(lot):
        lot["tests_courts"] = [_entree(x, titre=TC) for x in ("A", "B", "C")]
    out = _imp(b4, _lot(tmp_path, modif), capsys)
    assert f"A1 test court « {TC} » : sujet C ignoré" in out
    assert "sujet C (rattrapage) absent" not in out          # rien n'est attendu d'un test court
    assert _sujets_c(_conn(b4), TC) == ["", "", ""]


def test_i2_lot_sans_sujet_c_garde_celui_redige_dans_l_atelier(b4, tmp_path, capsys):
    lots = _lot(tmp_path, _evaluations("A", "B"))
    _imp(b4, lots, capsys)
    c = _conn(b4)
    c.execute("UPDATE exercices SET sujet_c_enonce='rédigé à la main' WHERE serie_code='EV'")
    c.commit()
    _imp(b4, lots, capsys)
    assert set(_sujets_c(_conn(b4))) == {"rédigé à la main"}


# ── C3 Rendu ─────────────────────────────────────────────────────────────────

def test_c3_rendu_sujet_c_libelle_titre_propre_et_non_redige(b4, tmp_path, capsys):
    _imp(b4, _lot(tmp_path, _evaluations("A", "B", "C", titre1="Titre C")), capsys)
    c = _conn(b4)
    eid = _ev_id(c)
    tex = rev.generer_tex_evaluation_6e(c, eid, {"sujet": "C"})
    assert "--- Sujet C --- rattrapage ---" in tex and "\\seqExoEval{Titre C}" in tex
    assert "Question 1 (C)" in tex and "(A)" not in tex and "(B)" not in tex
    c.execute("UPDATE exercices SET sujet_c_enonce='' WHERE serie_code='EV'")
    assert "Sujet C non rédigé." in rev.generer_tex_evaluation_6e(c, eid, {"sujet": "C"})


def test_c3_sorties_a_et_b_identiques_avec_ou_sans_sujet_c(b4, tmp_path, capsys):
    """Ajouter un sujet C ne change pas un caractère des sujets A et B."""
    _imp(b4, _lot(tmp_path, _evaluations("A", "B")), capsys)
    c = _conn(b4)
    eid = _ev_id(c)
    avant = [rev.generer_tex_evaluation_6e(c, eid, {"sujet": s, "version": v})
             for s in "AB" for v in ("eleve", "corrigee")]
    c.close()
    _imp(b4, _lot(tmp_path, _evaluations("A", "B", "C")), capsys)
    c = _conn(b4)
    assert [rev.generer_tex_evaluation_6e(c, eid, {"sujet": s, "version": v})
            for s in "AB" for v in ("eleve", "corrigee")] == avant


def test_c4_pas_de_sujet_c_pour_un_test_court(b4, tmp_path, capsys):
    def modif(lot):
        lot["tests_courts"] = [_entree(x, titre=TC) for x in ("A", "B")]
    _imp(b4, _lot(tmp_path, modif), capsys)
    c = _conn(b4)
    with pytest.raises(rev.Evaluation6eErreur, match="pas de sujet C pour un test court"):
        rev.generer_tex_evaluation_6e(c, _ev_id(c, TC), {"sujet": "C"})
    from services import documents_evaluation_v2 as dev
    with pytest.raises(rev.Evaluation6eErreur):
        dev.generer_test_court(c, _ev_id(c, TC), {"sujet": "C"})


def test_c1_rendu_d_un_exercice_ev_seul_en_sujet_c(b4, tmp_path, capsys):
    from services.rendu_atome_6e import generer_tex_atome_6e
    _imp(b4, _lot(tmp_path, _evaluations("A", "B", "C")), capsys)
    c = _conn(b4)
    xid = c.execute("SELECT id FROM exercices WHERE serie_code='EV' AND num=1").fetchone()[0]
    tex = generer_tex_atome_6e(c, xid, {"sujet": "C"})
    assert "sujet C (rattrapage)" in tex and "Question 1 (C)" in tex


# ── D Durée sur chaque sujet ─────────────────────────────────────────────────

def test_d1_duree_sur_chaque_sujet_d_evaluation_pas_sur_un_test_court(b4, tmp_path, capsys):
    def modif(lot):
        _evaluations("A", "B", "C")(lot)
        lot["tests_courts"] = [_entree(x, titre=TC) for x in ("A", "B")]
    _imp(b4, _lot(tmp_path, modif), capsys)
    c = _conn(b4)
    for s in "ABC":                                        # 2 objectifs → 20 min
        assert "--- calculatrice interdite --- 20 min}" in rev.generer_tex_evaluation_6e(
            c, _ev_id(c), {"sujet": s})
    assert " min}" not in rev.generer_tex_evaluation_6e(c, _ev_id(c, TC), {"sujet": "A"})
    c.execute("UPDATE evaluations SET duree=35 WHERE id=?", (_ev_id(c),))  # durée réglée
    assert "--- 35 min}" in rev.generer_tex_evaluation_6e(c, _ev_id(c), {"sujet": "A"})


def test_d2_pas_de_doublon_quand_le_titre_porte_deja_la_duree(b4, tmp_path, capsys):
    titre = "Évaluation --- Produits --- 20 min"

    def modif(lot):
        lot["evaluations"] = [_entree(x, titre=titre) for x in ("A", "B")]
    _imp(b4, _lot(tmp_path, modif), capsys)
    c = _conn(b4)
    tex = rev.generer_tex_evaluation_6e(c, _ev_id(c, titre), {"sujet": "A"})
    import re
    titre_tex = re.search(r"\\seqTitreEvalSix\{.*", tex).group(0)
    assert titre_tex.count("20 min") == 1


# ── C5 Module Évaluations : avertissement, jamais un refus ──────────────────

def test_c5_validation_reussit_avec_un_avertissement_quand_le_sujet_c_manque(b4, tmp_path,
                                                                             capsys):
    _imp(b4, _lot(tmp_path, _evaluations("A", "B")), capsys)
    app = _app(b4)
    cl = app.test_client()
    eid = _ev_id(_conn(b4))
    ev = cl.get(f"/api/evaluations/{eid}").get_json()["evaluation"]
    assert ev["sujet_c"]["rediges"] == 0 and ev["sujet_c"]["exercices"] == 3
    assert "Sujet C (rattrapage) non rédigé" in ev["sujet_c_avertissement"]
    r = cl.post(f"/api/evaluations/{eid}/valider")
    assert r.status_code == 200
    assert r.get_json()["evaluation"]["etat_code"] == "valide"
    assert "Sujet C (rattrapage) non rédigé" in r.get_json()["avertissements"][0]


def test_c5_sujet_c_complet_aucun_avertissement(b4, tmp_path, capsys):
    _imp(b4, _lot(tmp_path, _evaluations("A", "B", "C")), capsys)
    c = _conn(b4)
    assert sc.avertissement(c, _ev_id(c)) == ""
    assert sc.etat_evaluation(c, _ev_id(c))["complet"]


def test_c1_atelier_exercice_enregistre_le_sujet_c_et_le_garde_sans_la_cle(b4, tmp_path,
                                                                          capsys):
    _imp(b4, _lot(tmp_path, _evaluations("A", "B")), capsys)
    cl = _app(b4).test_client()
    xid = _conn(b4).execute("SELECT id FROM exercices WHERE serie_code='EV' AND num=1"
                            ).fetchone()[0]
    r = cl.patch(f"/api/exercices/{xid}", json={"sujet_c_enonce": "Énoncé C",
                                                      "sujet_c_corrige": "Corrigé C"})
    assert r.status_code == 200, r.get_json()
    assert cl.get(f"/api/exercices/{xid}").get_json()["sujet_c_enonce"] == "Énoncé C"
    assert cl.patch(f"/api/exercices/{xid}", json={"titre": "autre"}).status_code == 200
    assert tuple(_conn(b4).execute("SELECT sujet_c_enonce, sujet_c_corrige FROM exercices "
                                   "WHERE id=?", (xid,)).fetchone()) == ("Énoncé C", "Corrigé C")


# ── Documents du référentiel, séance, tout-compiler ──────────────────────────

@pytest.fixture
def b4_ref(b4, tmp_path, capsys):
    """Lot A1 : évaluation (A, B, C) et test court (A, B), cartes validées ;
    référentiel 2027_N11 au modèle Fiches avec l'option cartes."""
    def modif(lot):
        _evaluations("A", "B", "C")(lot)
        lot["tests_courts"] = [_entree(x, titre=TC) for x in ("A", "B")]
    _imp(b4, _lot(tmp_path, modif), capsys)
    c = sqlite3.connect(b4)
    c.execute("UPDATE cartes_automatisme SET etat_code='valide' WHERE niveau='N11'")
    _ins(c, "referentiel_niveaux", id="2027_N11", niveau="N11", version="2027",
         etat="en_cours", source="interne", type_ref="principal",
         gabarit_documents="sixieme", cartes_automatisme=1)
    c.commit()
    c.close()
    return b4


def _docs(c, ref="2027_N11"):
    from services import referentiel_documents as rd
    return {d["type_document"]: d for d in rd.lister_documents(c, ref)}


def _cibles(c, doc, ref="2027_N11"):
    from services.referentiel_documents_compilation import lister_cibles_document
    return lister_cibles_document(c, doc["id"], ref, doc["type_document"])


def test_c3_document_evaluations_propose_le_sujet_c(b4_ref):
    c = _conn(b4_ref)
    d = _docs(c)["evaluation_6e"]
    sujet = next(x for x in d["champs"] if x["cle"] == "sujet")
    assert ["C", "C (rattrapage)"] in sujet["valeurs"]
    from services import referentiel_documents as rd
    rd.maj_options(c, d["id"], {"sujet": "C"})
    # en sujet C, le document ne compte plus les tests courts (pas de rattrapage)
    titres = [x["titre_doc"] for x in _cibles(c, _docs(c)["evaluation_6e"])]
    assert titres == [EV]
    with pytest.raises(Exception):
        rd.maj_options(c, _docs(c)["tests_courts_6e"]["id"], {"sujet": "C"})


def test_t1_tests_courts_retires_du_document_evaluations_quand_publies_a_part(b4_ref):
    from services import referentiel_documents as rd
    c = _conn(b4_ref)
    docs = _docs(c)
    assert sorted(x["titre_doc"] for x in _cibles(c, docs["evaluation_6e"])) == sorted([EV, TC])
    rd.maj_options(c, docs["tests_courts_6e"]["id"], {"actif": True})
    assert [x["titre_doc"] for x in _cibles(c, docs["evaluation_6e"])] == [EV]
    # référentiel figé : ses documents ne changent pas
    c.execute("UPDATE referentiel_niveaux SET etat='verrouille' WHERE id='2027_N11'")
    assert len(_cibles(c, docs["evaluation_6e"])) == 2


def test_c4_seance_en_sujet_c_tests_courts_en_sujet_b(b4_ref, monkeypatch):
    from services import documents_evaluation_v2 as dev
    c = _conn(b4_ref)
    se = {"semaine": 3, "jour": "vendredi", "niveau": "N11", "minutes": 30, "objectifs": 2,
          "limites": (50, 5),
          "evaluations": [{"id": _ev_id(c), "titre": EV, "duree": 20, "objectifs": 2},
                          {"id": _ev_id(c, TC), "titre": TC, "duree": 10, "objectifs": 0,
                           "test_court": True}]}
    monkeypatch.setattr(dev, "seance", lambda *a, **k: se)
    tex = dev.generer_seance_evaluation(c, "2027_N11", 3, {"sujet": "C"})
    assert "sujet C (rattrapage)" in tex and "(test court, sujet B)" in tex
    assert "Sujet C --- rattrapage" in tex and "Question 1 (C)" in tex
    assert "Question 1 (B)" in tex                          # le test court, en sujet B


def test_c3_tout_compiler_sequence_sujet_c_eleve_et_corrige_sauf_test_court(b4_ref):
    from services import sequence_tout_compiler as stc
    c = _conn(b4_ref)
    noms = [d["nom"] for d in stc.documents_a_compiler(c, "N11", "A1", "sixieme")]
    assert "N11_A1_eval1_C_eleve.pdf" in noms and "N11_A1_eval1_C_corrige.pdf" in noms
    assert not any(n.startswith("N11_A1_eval2_C") for n in noms)   # eval2 = test court
    assert "N11_A1_eval2_B_eleve.pdf" in noms


# ── P Planches de cartes par partie ──────────────────────────────────────────

def test_p1_planches_par_partie_cibles_cartes_de_la_partie_et_meme_generateur(b4_ref):
    c = _conn(b4_ref)
    docs = _docs(c)
    assert "planches_parties_6e" in docs                  # ajouté à un référentiel existant
    cibles = _cibles(c, docs["planches_parties_6e"])
    assert [x["cible_id"] for x in cibles] == ["N11/A1/p1"]
    assert cibles[0]["nom_fichier"] == "planches_parties_4e__N11__A1__p1.pdf"
    from services import orchestrateur_compilation as orch
    tex = orch.REGISTRE["planches_parties_6e"](c, cibles[0], {}, [], [])
    assert "Séquence A1, partie 1" in tex and tex.count("\\seqCartePlanche") == 2
    # même rendu que les planches de la séquence (une seule partie ici)
    seq = orch.REGISTRE["livret_cartes_planches"](
        c, {"niveau": "N11", "sequence": "A1", "perimetre": "objectifs"}, {}, [], [])
    corps = lambda t: t[t.index("\\begin{document}"):].replace(", partie 1", "")  # noqa: E731
    assert corps(tex) == corps(seq)


def test_p1_partie_sans_carte_validee_pas_de_planche(b4_ref):
    c = _conn(b4_ref)
    c.execute("UPDATE cartes_automatisme SET etat_code='en_cours' WHERE niveau='N11'")
    assert _cibles(c, _docs(c)["planches_parties_6e"]) == []


# ── M Mode de mise en route dans l'éditeur d'un référentiel externe ─────────

def test_m1_editeur_d_un_externe_montre_et_permet_le_mode_de_mise_en_route(b4):
    from services import mise_en_route_referentiel as mer
    from services import referentiel_principal_externe as rpe
    c = _conn(b4)
    mer.migrer(c)
    _ins(c, "referentiel_niveaux", id="X2027_N11", niveau="N11", version="X2027",
         etat="en_cours", source="externe", type_ref="principal")
    m = rpe.lire(c, "X2027_N11")["mise_en_route"]
    assert m["modifiable"] and m["mode"] == "" and m["type_ref"] == "principal"
    mer.poser(c, "X2027_N11", "cartes")
    assert rpe.lire(c, "X2027_N11")["mise_en_route"]["mode"] == "cartes"
    c.execute("UPDATE referentiel_niveaux SET etat='utilise' WHERE id='X2027_N11'")
    assert not rpe.lire(c, "X2027_N11")["mise_en_route"]["modifiable"]


# ── E Encarts dans la Recherche et le rendu par lot ─────────────────────────

@pytest.fixture
def b4_encart(b4, tmp_path, capsys):
    def modif(lot):
        lot["objectifs"][0]["encarts"] = [{"type": "savoir", "titre": "Signes",
                                           "position": "fin_objectif",
                                           "texte": "Le produit de deux négatifs.",
                                           "source": "Calcul."}]
    _imp(b4, _lot(tmp_path, modif), capsys)
    return b4


def test_e1_recherche_trouve_un_encart_par_son_texte(b4_encart):
    from services.recherche_atomes import rechercher
    app = _app(b4_encart)
    r = rechercher(app.json_store, texte="deux négatifs")
    assert [x["titre"] for x in r["encart"]] == ["Signes"]
    assert r["encart"][0]["identifiant"].startswith("N11/A1-02/Encart")
    assert rechercher(app.json_store, type="encart", texte="absent")["encart"] == []


def test_c1_recherche_cherche_aussi_le_sujet_c(b4, tmp_path, capsys):
    from services.recherche_atomes import rechercher
    _imp(b4, _lot(tmp_path, _evaluations("A", "B", "C")), capsys)
    r = rechercher(_app(b4).json_store, type="exercice", texte="Question 1 (C)")
    assert len(r["exercice"]) == 1


def test_e2_rendu_par_lot_recense_et_produit_les_encarts(b4_encart, monkeypatch):
    from services import compilation_batch as cb
    app = _app(b4_encart)
    atomes = cb.recenser_atomes(app.json_store, cb.Filtre(type="encart"))
    assert [a.titre for a in atomes] == ["Signes"]
    vus = {}

    def faux_compiler(**kw):
        vus["tex"] = kw["tex_source"]
        return cb.ResultatCompilation(ok=True, pdf_bytes=b"%PDF", duree_ms=1)
    monkeypatch.setattr(cb, "compiler_atome", faux_compiler)
    with app.json_store._conn() as conn:
        ev = cb.compiler_un_atome(conn, atomes[0], None, None, None, None, None, 30)
    assert ev["statut"] in (cb.STATUT_SUCCES, cb.STATUT_CACHE), ev.get("message")
    assert "deux négatifs" in vus["tex"]


# ── R Cartes réactivées (ajout du coordinateur) ──────────────────────────────

def _carte_5e(c, num=5, titre="Carrés parfaits", etat="valide", seq="A3"):
    _ins(c, "cartes_automatisme", id=f"ca_n10_{seq}_{num}", niveau="N10", sequence=seq,
         num=num, type_pedago="definition", type_tech="fixe", titre=titre, recto="r",
         verso="v", variables="", etat_code=etat, ordre=num, mtime="2026-11-01 10:00:00")


def _liens(c, objectif_code=None):
    sql = ("SELECT c.niveau || '/' || c.sequence || '/CA' || c.num, o.code FROM objectif_cartes "
           "oc JOIN cartes_automatisme c ON c.id = oc.carte_id JOIN objectifs o ON o.id = "
           "oc.objectif_id JOIN sequence_parties p ON p.id = o.partie_id JOIN "
           "sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE sn.niveau='N11' "
           "AND sn.sequence_code='A1'")
    return sorted(tuple(r) for r in c.execute(sql))


def _react(*entrees, objectif=1):
    def modif(lot):
        lot["objectifs"][objectif]["cartes_reactivees"] = list(entrees)
    return modif


def test_r1_carte_de_5e_rattachee_sans_copie_et_idempotent(b4, tmp_path, capsys):
    c = sqlite3.connect(b4)
    _carte_5e(c)
    c.commit()
    c.close()
    lots = _lot(tmp_path, _react({"carte": "N10/A3/CA5", "titre": "Carrés parfaits"}))
    _imp(b4, lots, capsys)
    c = _conn(b4)
    assert ("N10/A3/CA5", "03") in _liens(c)
    n_cartes = c.execute("SELECT COUNT(*) FROM cartes_automatisme").fetchone()[0]
    mtime = c.execute("SELECT mtime, etat_code FROM cartes_automatisme WHERE "
                      "id='ca_n10_A3_5'").fetchone()
    assert tuple(mtime) == ("2026-11-01 10:00:00", "valide")   # carte validée intacte
    out = _imp(b4, lots, capsys)
    assert "liens objectif-carte [créés" not in out.split("A1-03")[1].split("\n")[0]
    assert _conn(b4).execute("SELECT COUNT(*) FROM cartes_automatisme").fetchone()[0] == n_cartes


def test_r1_carte_introuvable_ou_du_niveau_importe_anomalie(b4, tmp_path, capsys):
    out = _imp(b4, _lot(tmp_path, _react({"carte": "N10/A3/CA99"}, {"carte": "N11/A1/CA1"},
                                         {"carte": "carte ?"})), capsys)
    assert "carte réactivée 'N10/A3/CA99' : introuvable dans la base" in out
    assert "carte du niveau importé" in out and "clé illisible" in out


def test_r2_carte_reactivee_deplacee_par_le_lot_perd_l_ancien_objectif(b4, tmp_path, capsys):
    c = sqlite3.connect(b4)
    _carte_5e(c)
    c.commit()
    c.close()
    _imp(b4, _lot(tmp_path, _react({"carte": "N10/A3/CA5"}, objectif=0)), capsys)
    assert ("N10/A3/CA5", "02") in _liens(_conn(b4))
    _imp(b4, _lot(tmp_path, _react({"carte": "N10/A3/CA5"}, objectif=1)), capsys)
    liens = _liens(_conn(b4))
    assert ("N10/A3/CA5", "03") in liens and ("N10/A3/CA5", "02") not in liens


def test_r3_copie_remplacee_detachee_si_en_cours_signalee_si_validee(b4, tmp_path, capsys):
    c = sqlite3.connect(b4)
    _carte_5e(c)
    c.commit()
    c.close()
    _imp(b4, _lot(tmp_path), capsys)                     # CA02 (copie) sous A1-03
    assert ("N11/A1/CA2", "03") in _liens(_conn(b4))

    def sans_copie(lot):
        lot["objectifs"][1]["cartes_automatisme"] = []
        lot["objectifs"][1]["cartes_reactivees"] = [{"carte": "N10/A3/CA5",
                                                     "remplace": "N11/A1/CA2 « x »"}]
    c = sqlite3.connect(b4)
    c.execute("UPDATE cartes_automatisme SET etat_code='valide' WHERE niveau='N11' AND num=2")
    c.commit()
    c.close()
    out = _imp(b4, _lot(tmp_path, sans_copie), capsys)
    assert "N11/A1/CA2" in out.split("Copies de cartes remplacées")[1].split("→")[0]
    assert ("N11/A1/CA2", "03") in _liens(_conn(b4))     # validée : lien gardé
    c = sqlite3.connect(b4)
    c.execute("UPDATE cartes_automatisme SET etat_code='en_cours' WHERE niveau='N11' AND num=2")
    c.commit()
    c.close()
    _imp(b4, _lot(tmp_path, sans_copie), capsys)
    liens = _liens(_conn(b4))
    assert ("N11/A1/CA2", "03") not in liens and ("N10/A3/CA5", "03") in liens
    assert _conn(b4).execute("SELECT 1 FROM cartes_automatisme WHERE niveau='N11' AND "
                             "num=2").fetchone()            # la copie reste en base


def test_r4_test_court_evalue_toutes_les_cartes_de_la_partie_reactivees_comprises(
        b4, tmp_path, capsys):
    from tests.test_v0_60_2_tests_courts_qcm import _test_court_qcm
    c = sqlite3.connect(b4)
    _carte_5e(c)
    c.commit()
    c.close()

    def modif(lot, n2=1):
        lot["objectifs"][1]["cartes_reactivees"] = [{"carte": "N10/A3/CA5"}]
        lot["tests_courts"] = _test_court_qcm(n1=1, n2=n2)
    out = _imp(b4, _lot(tmp_path, modif), capsys)
    assert "2 question(s) pour 3 carte(s) rattachée(s) à la partie 1 (dont 1 réactivée(s) " \
           "d'un autre niveau)" in out
    out = _imp(b4, _lot(tmp_path, lambda l: modif(l, n2=2)), capsys)
    assert "carte(s) rattachée(s) à la partie" not in out
    from services.cartes_partie import cartes_de_partie, partie_id
    c = _conn(b4)
    pid = partie_id(c, "N11", "A1", 1)
    assert "N10" in {x["niveau"] for x in cartes_de_partie(c, pid, valides=False)}


def test_r5_interface_rattache_une_carte_validee_d_un_autre_niveau(b4, tmp_path, capsys):
    _imp(b4, _lot(tmp_path), capsys)
    c = sqlite3.connect(b4)
    _carte_5e(c)
    c.commit()
    c.close()
    cl = _app(b4).test_client()
    objs = cl.get("/api/cartes/objectifs-disponibles?niveau=N11").get_json()["objectifs"]
    assert [o["etiquette"] for o in objs] == ["N11/A1-02", "N11/A1-03"]   # sans « Cours »
    oid = objs[1]["id"]
    r = cl.post("/api/cartes/ca_n10_A3_5/objectifs", json={"objectif_id": oid})
    assert r.status_code == 200 and r.get_json()["cree"] is True
    assert cl.post("/api/cartes/ca_n10_A3_5/objectifs",
                   json={"objectif_id": oid}).get_json()["cree"] is False
    assert "N11/A1-03" in [o["etiquette"] for o in
                           cl.get("/api/cartes/ca_n10_A3_5/objectifs").get_json()["objectifs"]]
    assert _conn(b4).execute("SELECT mtime FROM cartes_automatisme WHERE id='ca_n10_A3_5'"
                             ).fetchone()[0] == "2026-11-01 10:00:00"
    assert cl.delete(f"/api/cartes/ca_n10_A3_5/objectifs/{oid}").get_json()["retire"] is True
    c = sqlite3.connect(b4)
    c.execute("UPDATE sequences_par_niveau SET etat_code='valide' WHERE niveau='N11' AND "
              "sequence_code='A1'")
    c.commit()
    c.close()
    r = cl.post("/api/cartes/ca_n10_A3_5/objectifs", json={"objectif_id": oid})
    assert r.status_code == 409 and r.get_json()["code"] == "sequence_validee"
