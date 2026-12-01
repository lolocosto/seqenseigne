"""tests/test_v0_61_2_import_n12.py — v0.61.2

Brief col4/BRIEF_V0612.md (décisions du 1er décembre 2026, étape 3 de la 3e),
évolution G1 : import des lots de 3e (`outils/import_lot6e.py --niveau N12`).
Chaque test nomme ce qu'il protège :

  G1 N12 est un niveau de lots comme N10 et N11 (cycle C04, référentiel
     `outils/objectifs_3e.json`, dossier `reference\\lot3e`), avec tout ce que
     la 5e et la 4e savent faire ; les globaux reviennent à la 6e après coup ;
  R  une carte de 4e (N11) réactivée en 3e est rattachée sans copie
     (décision 3 : A3-04 réactive « aire et côté d'un carré » vu en 4e) ;
  C  sujet C de rattrapage importé pour une évaluation de 3e ;
  T  test court QCM : une question par carte de la partie, réactivées comprises ;
  A  archivage de N12 avant import (refus sinon), contenu de 2025 intact ;
  I  réimport des mêmes lots : rien ne change.
"""
from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest

from outils import archiver_structure_niveau as arch
from outils import import_lot6e as imp
from services import fiches_cycle4 as fc4
from tests.test_v0_52_0_import_lot6e import base as base_v052  # noqa: F401
from tests.test_v0_58_0_migration_themes_codes import _ins, _migrer, _q
from tests.test_v0_59_0_ref4e_fiches import _table_reduite, base  # noqa: F401

APPLI = Path(__file__).resolve().parent.parent
LOT_ESSAI = APPLI / "tests" / "donnees" / "lot3e_essai"
EV = "Évaluation --- Puissances et racine carrée"
TC = "Test court --- Puissances et racine carrée"
FIGURE = "N12S01F03_enonce.png"          # image d'origine d'un exercice repris


@pytest.fixture
def base3e(base):
    """Base migrée (codes A1) + une 3e de 2025 en N12 (A3 : partie, objectif
    « 02 » ancien lié à l'exercice F01 et à une carte CA1), une carte de 4e
    validée N11/A3/CA5 (créée en 4e), la figure d'origine dans images\\."""
    r, _, _ = _migrer(base)
    assert not r.anomalies
    c = sqlite3.connect(base)
    _ins(c, "sequences_par_niveau", id="sn_n12_a3", niveau="N12", sequence_code="A3",
         parametres="")
    _ins(c, "sequence_parties", id="pt_n12_a3", sequence_par_niveau_id="sn_n12_a3", numero=1)
    _ins(c, "objectifs", id="ob_n12_a3_02", partie_id="pt_n12_a3", code="02",
         nom="Ancien objectif de 2025")
    _ins(c, "exercices", id="ex_n12_a3_f1", serie="fondamental", titre="ancien F01",
         enonce="ancien énoncé", niveau="N12", sequence="A3", num=1, serie_code="F",
         fichier="N12A3F01.tex", variables="", etat_code="valide")
    _ins(c, "objectif_exos", objectif_id="ob_n12_a3_02", serie="F", exercice_id="ex_n12_a3_f1",
         ordre=1)
    _ins(c, "cartes_automatisme", id="crt_n12_a3", niveau="N12", sequence="A3", num=1,
         titre="ancienne carte", recto="r", verso="v", ordre=1)
    _ins(c, "objectif_cartes", objectif_id="ob_n12_a3_02", carte_id="crt_n12_a3", ordre=1)
    _ins(c, "cartes_automatisme", id="ca_n11_a3_5", niveau="N11", sequence="A3", num=5,
         type_pedago="definition", type_tech="fixe", titre="Aire et côté d'un carré",
         recto="r", verso="v", variables="", etat_code="valide", ordre=5,
         niveau_creation="N11", mtime="2026-11-01 10:00:00")
    c.commit()
    c.close()
    images = base.parent / "images"
    images.mkdir(exist_ok=True)
    (images / FIGURE).write_bytes(b"png d'origine")
    return base


def _archiver(db, *extra) -> int:
    return arch.main(["--niveau", "N12", "--db", str(db), *extra])


def _importer(db, lots, *extra) -> int:
    return imp.main(["--niveau", "N12", "--db", str(db), "--lots", str(lots), *extra])


def _lots(tmp_path) -> Path:
    d = tmp_path / "lot3e"
    if not d.exists():
        shutil.copytree(LOT_ESSAI, d)
    return d


@pytest.fixture
def b3(base3e):
    assert _archiver(base3e, "--apply", "--yes") == 0
    return base3e


def _imp(db, lots, capsys) -> str:
    capsys.readouterr()
    assert _importer(db, lots, "--apply", "--yes") == 0
    return capsys.readouterr().out


def _conn(db):
    c = sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    return c


def _liens(c):
    return sorted(tuple(r) for r in c.execute(
        "SELECT c.niveau || '/' || c.sequence || '/CA' || c.num, o.code FROM objectif_cartes oc "
        "JOIN cartes_automatisme c ON c.id = oc.carte_id JOIN objectifs o ON o.id = "
        "oc.objectif_id JOIN sequence_parties p ON p.id = o.partie_id JOIN "
        "sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE sn.niveau='N12' "
        "AND sn.sequence_code='A3'"))


# ── G1 Niveau N12 ────────────────────────────────────────────────────────────

def test_g1_n12_est_un_niveau_de_lots_du_cycle_4_et_les_globaux_reviennent_a_la_6e():
    """Sans l'entrée N12, `--niveau N12` était refusé (« lots non pris en
    charge ») : les lots de 3e ne pouvaient pas s'importer."""
    with imp.niveau_actif("n12"):
        assert (imp.NIVEAU, imp.CYCLE) == ("N12", "C04")
        assert Path(imp.REFERENTIEL).name == "objectifs_3e.json"
        assert Path(imp.LOTS_DEFAUT).parts[-2:] == ("reference", "lot3e")
        assert not imp.est_sixieme()
        assert "N12" in imp.NIVEAUX_BONUS_1 and "N12" in imp.NIVEAUX_CREATION
    assert (imp.NIVEAU, imp.CYCLE, Path(imp.REFERENTIEL).name) == ("N09", "C03",
                                                                   "objectifs_6e.json")


def test_g1_objectifs_3e_json_se_charge_onze_sequences_sans_a1():
    """Référentiel de 3e (col4/3e/ref3e_v1.md) : pas de séquence A1 (l'arithmétique
    est en A2), niveau N12, cycle C04 ; chargé par le même code que la 4e."""
    with imp.niveau_actif("N12"):
        ref = imp.charger_referentiel()
    brut = __import__("json").loads((APPLI / "outils" / "objectifs_3e.json").read_text("utf-8"))
    assert (brut["niveau"], brut["cycle"]) == ("N12", "C04")
    codes = [s["code"] for s in brut["sequences"]]
    assert codes == ["A2", "A3", "A4", "B1", "B2", "B3", "C1", "C2", "D1", "D2", "E1"]
    assert ref is not None


def test_g1_aide_de_niveau_cite_la_3e_dans_l_import_et_l_archivage(capsys):
    with pytest.raises(SystemExit):
        imp.main(["--help"])
    assert "N12 (3e" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        arch.main(["--help"])
    assert "N12 (3e)" in capsys.readouterr().out


# ── A Archivage avant import ─────────────────────────────────────────────────

def test_a_import_3e_refuse_sans_archivage_avec_la_commande_n12(base3e, tmp_path, capsys):
    """Sinon l'import réécrirait l'objectif « 02 » et l'exercice F01 de 2025."""
    avant = base3e.read_bytes()
    assert _importer(base3e, _lots(tmp_path), "--apply", "--yes") == 2
    out = capsys.readouterr().out
    assert "structure de 2025 de N12 non archivée" in out and "--niveau N12 --apply" in out
    assert base3e.read_bytes() == avant


def test_a_contenu_de_2025_intact_dans_l_archive_apres_import(b3, tmp_path, capsys):
    _imp(b3, _lots(tmp_path), capsys)
    assert _q(b3, "SELECT sequence, titre, enonce FROM exercices WHERE id='ex_n12_a3_f1'") \
        == [("X01", "ancien F01", "ancien énoncé")]
    assert _q(b3, "SELECT carte_id FROM objectif_cartes WHERE objectif_id='ob_n12_a3_02'") \
        == [("crt_n12_a3",)]
    c = sqlite3.connect(b3)
    assert fc4.archivage(c, "N12")["resume"] == "A3→X01"


# ── Import d'un petit lot de 3e ──────────────────────────────────────────────

def test_g1_lot_de_3e_cree_la_sequence_ses_objectifs_seances_variables_et_figure(b3, tmp_path,
                                                                                 capsys):
    out = _imp(b3, _lots(tmp_path), capsys)
    assert "== Anomalies (0) ==" in out
    c = _conn(b3)
    sn = c.execute("SELECT titre_court FROM sequences_par_niveau WHERE niveau='N12' AND "
                   "sequence_code='A3'").fetchone()
    assert sn["titre_court"] == "Puissances, notation scientifique et racine carrée"
    obj = {r["code"]: r["nb_seances"] for r in c.execute(
        "SELECT o.code, o.nb_seances FROM objectifs o JOIN sequence_parties p ON p.id = "
        "o.partie_id JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id "
        "WHERE sn.niveau='N12' AND sn.sequence_code='A3'")}
    assert {k: v for k, v in obj.items() if k != "01"} == {"02": 3, "03": 3, "04": 3}
    assert c.execute("SELECT variables FROM exercices WHERE niveau='N12' AND sequence='A3' "
                     "AND serie_code='F' AND num=1").fetchone()[0] == \
        "\\xintdefiivar N12A3F01_n := 3;"
    assert f"{FIGURE} : déjà présente dans images (non fournie par le lot)" in out
    # Le cycle n'est jamais écrit hors 6e ; aucune séquence A1 en 3e.
    assert "séquence A1 " not in out.split("== A3 ==")[0]


def test_r_carte_de_4e_reactivee_rattachee_sans_copie_carte_intacte(b3, tmp_path, capsys):
    """Décision 3 (1er décembre) : A3-04 réactive la carte de 4e « aire et côté
    d'un carré » ; elle est rattachée telle quelle, jamais recopiée en N12."""
    _imp(b3, _lots(tmp_path), capsys)
    c = _conn(b3)
    assert ("N11/A3/CA5", "04") in _liens(c)
    assert tuple(c.execute("SELECT mtime, etat_code FROM cartes_automatisme WHERE "
                           "id='ca_n11_a3_5'").fetchone()) == ("2026-11-01 10:00:00", "valide")
    assert c.execute("SELECT COUNT(*) FROM cartes_automatisme WHERE niveau='N12' AND "
                     "sequence='A3' AND titre LIKE 'Aire%'").fetchone()[0] == 0


def test_g1_cartes_de_3e_creees_en_n12_niveau_de_creation_n12(b3, tmp_path, capsys):
    """Décision 1 (1er décembre) : les cartes de 3e sont créées au niveau N12
    (nouvelles dans les rituels de 3e, quand les N09 à N11 sont réactivées)."""
    _imp(b3, _lots(tmp_path), capsys)
    c = _conn(b3)
    rows = {r["num"]: r["niveau_creation"] for r in c.execute(
        "SELECT num, niveau_creation FROM cartes_automatisme WHERE niveau='N12' AND "
        "sequence='A3'")}
    assert rows == {1: "N12", 2: "N12"}
    assert {("N12/A3/CA1", "02"), ("N12/A3/CA2", "03")} <= set(_liens(c))


def test_c_sujet_c_de_l_evaluation_de_3e_importe_bonus_1_pt_sans_avertissement(b3, tmp_path,
                                                                             capsys):
    out = _imp(b3, _lots(tmp_path), capsys)
    assert "total 10 + bonus 1 — sujets A, B et C (rattrapage)" in out
    assert "bonus" not in out.split("== Avertissements")[1] if "== Avertissements" in out \
        else True
    c = _conn(b3)
    sujets_c = [r[0] for r in c.execute(
        "SELECT x.sujet_c_enonce FROM evaluation_exercices ee JOIN exercices x ON x.id = "
        "ee.exercice_id JOIN evaluations e ON e.id = ee.evaluation_id WHERE e.niveau='N12' "
        "AND e.titre=? ORDER BY ee.ordre", (EV,))]
    assert len(sujets_c) == 4 and all("(C)" in s for s in sujets_c)


def test_t_test_court_qcm_une_question_par_carte_reactivee_comprise(b3, tmp_path, capsys):
    """3 questions pour 3 cartes rattachées à la partie (2 de 3e + 1 de 4e
    réactivée) : aucun avertissement ; type test_court, barème QCM posé."""
    out = _imp(b3, _lots(tmp_path), capsys)
    assert "carte(s) rattachée(s) à la partie" not in out
    assert "total 3 — QCM : 3 exercice(s), barème bonne/partielle/mauvaise posé" in out
    c = _conn(b3)
    assert c.execute("SELECT type_evaluation FROM evaluations WHERE niveau='N12' AND titre=?",
                     (TC,)).fetchone()[0] == "test_court"


def test_t_test_court_signale_quand_une_question_manque_pour_la_carte_reactivee(
        b3, tmp_path, capsys):
    import json
    lots = _lots(tmp_path)
    f = lots / "A3" / "A3.json"
    lot = json.loads(f.read_text(encoding="utf-8"))
    for t in lot["tests_courts"]:                 # plus de question sur A3-04
        t["latex"] = t["latex"].split("\\seqExoEval{Racine carrée}")[0]
        t["bareme"] = t["bareme"][:2]
        t["total"] = 2
    f.write_text(json.dumps(lot, ensure_ascii=False), encoding="utf-8")
    out = _imp(b3, lots, capsys)
    assert "2 question(s) pour 3 carte(s) rattachée(s) à la partie 1 (dont 1 réactivée(s) " \
           "d'un autre niveau)" in out


def test_g1_encart_place_apres_l_exercice_choisi(b3, tmp_path, capsys):
    from services import encarts as enc
    _imp(b3, _lots(tmp_path), capsys)
    c = _conn(b3)
    e = enc.encarts_de_sequence(c, "N12", "A3")
    assert [x["titre"] for x in e] == ["Les préfixes"]
    f01 = c.execute("SELECT id FROM exercices WHERE niveau='N12' AND sequence='A3' AND "
                    "serie_code='F' AND num=1").fetchone()[0]
    assert f01 in {str(v) for v in dict(e[0]).values()}


# ── I Idempotence ────────────────────────────────────────────────────────────

def test_i_reimport_des_memes_lots_ne_change_rien(b3, tmp_path, capsys):
    lots = _lots(tmp_path)
    _imp(b3, lots, capsys)
    tables = ("objectifs", "exercices", "cartes_automatisme", "objectif_cartes",
              "objectif_exos", "evaluations", "evaluation_exercices", "encarts", "fiches_resume")
    avant = {t: _q(b3, f"SELECT * FROM {t} ORDER BY 1") for t in tables}
    out = _imp(b3, lots, capsys)
    assert {t: _q(b3, f"SELECT * FROM {t} ORDER BY 1") for t in tables} == avant
    assert "objectif créé" not in out and "créée 2" not in out


# ── H1 Référentiel « 3e — 2028-2029 — Principal » ────────────────────────────

def _client(db):
    from app import create_app
    return create_app(db.parent, profil="atelier").test_client()


def _annee_courante() -> int:
    import datetime
    t = datetime.date.today()
    return t.year if t.month >= 8 else t.year - 1


def test_h1_annee_jusqu_a_deux_ans_d_avance_3e_de_2028_creee_en_decembre_2026():
    """Le nouveau programme de 3e s'applique à la rentrée 2028 : son référentiel
    se prépare en décembre 2026 (décision 14), deux ans d'avance ; au-delà, refus."""
    import datetime
    from services import referentiels as svc
    dec = datetime.date(2026, 12, 1)
    assert svc.annees_proposees(dec)[-1] == "2028-2029"
    assert svc.normaliser_annee_choisie("2028-2029", dec) == "2028"
    with pytest.raises(ValueError, match="2028-2029"):
        svc.normaliser_annee_choisie("2029-2030", dec)


def test_h1_creation_2028_n12_fiches_cartes_mer_cartes_documents_au_niveau_3e(b3, tmp_path,
                                                                             capsys):
    _imp(b3, _lots(tmp_path), capsys)
    an = _annee_courante() + 2
    cl = _client(b3)
    r = cl.post("/api/referentiels/coquille", json={
        "niveau": "N12", "type_ref": "principal", "gabarit": "sixieme",
        "annee": f"{an}-{an + 1}", "cartes_automatisme": True, "mise_en_route": "cartes"})
    assert r.status_code == 201, r.get_json()
    ref = r.get_json()["ref"]
    assert (ref["id"], ref["gabarit_documents"], ref["cartes_automatisme"],
            ref["mise_en_route"]) == (f"{an}_N12", "sixieme", True, "cartes")
    liste = cl.get("/api/referentiels?niveau=N12").get_json()["referentiels"]
    assert [x["nom"] for x in liste if x["id"] == ref["id"]] == [f"3e — {an}-{an + 1} — Principal"]
    docs = cl.get(f"/api/referentiels/{ref['id']}/documents").get_json()["documents"]
    types = {d["type_document"]: [c["nom_fichier"] for c in d["cibles"]] for d in docs}
    assert {"tests_courts_6e", "planches_parties_6e", "livret_cartes_planches"} <= set(types)
    assert types["livret_sequence_6e"] == ["livret_sequence_3e__N12__A3.pdf"]
    assert types["tests_courts_6e"] == ["tests_courts_3e__N12__A3__p1.pdf"]
    r = cl.post("/api/referentiels/coquille", json={"niveau": "N12", "gabarit": "sixieme",
                                                     "annee": f"{an + 1}-{an + 2}"})
    assert r.status_code == 400
