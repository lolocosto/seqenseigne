"""tests/test_v0_62_3_conversion_mer_6e.py — v0.62.3

Conversion des mises en route de 6e (M01 à M07, ancien modèle à deux référentiels) en
objectifs traités en MER du référentiel unique : décisions CV1 à CV8 de
`services/conversion_mer_6e.py`, outil `outils/convertir_mer_6e.py`.

Invariants protégés (le nom de chaque test dit pourquoi) :
  CV1 chaque objectif Mnn va à la séquence / partie de sa notion, sous le code de la
      correspondance (code d'origine rendu : les trous se comblent) ; F1 créée ; partie
      créée avec son « Cours » ; correspondance incomplète ou code pris : refus, rien écrit ;
  CV2 l'objectif garde son identifiant (liens gardés) ; table `objectifs_issus_mer` ;
      bouton « Cocher les objectifs issus des anciennes mises en route » ;
  CV3 exercices MR, EV, AC : séquence d'arrivée, renumérotés à la suite ;
  CV4 la fiche de partie devient la fiche de cours de l'objectif ; version complète gardée ;
  CV5 tests courts rattachés ; un test de partie compte pour les deux objectifs (OM4) ;
  CV6 Mnn en archive (Xnn), rien supprimé ; marque d'archivage : référentiel figé d'avant
      non déverrouillable ;
  CV7 un référentiel interne de mises en route encore modifiable bloque ; tables figées
      intactes ;
  CV8 idempotente ; essai à blanc sans écriture ;
  LOT un lot Mnn ne s'importe plus après la conversion (message clair) ; la clé
      `exercices_mer` d'un lot S saute les numéros MR des exercices convertis.
"""
from __future__ import annotations

import sqlite3

import pytest

from services import conversion_mer_6e as cv
from services import objectifs_mer as om

CORR = {
    "niveau": "N09",
    "sequences_creees": [{"code": "F1", "numero": 61, "nom": "Grandeurs et mesures",
                          "theme": "F"}],
    "parties_creees": [{"sequence": "F1", "numero": 1, "libelle": "Longueurs"}],
    "objectifs": [
        {"ancien": "M02-02", "sequence": "A3", "partie": 1, "code": "02",
         "origine": "ancien S09-02"},
        {"ancien": "M02-12", "sequence": "A3", "partie": 1, "code": "04", "a_confirmer": True},
        {"ancien": "M02-13", "sequence": "A3", "partie": 1, "code": "05", "a_confirmer": True},
        {"ancien": "M03-02", "sequence": "F1", "partie": 1, "code": "02"},
        {"ancien": "M06-02", "sequence": "C1", "partie": 1, "code": "03",
         "origine": "ancien S05-03"},
    ],
    "archives": {"M02": "X22", "M03": "X23", "M06": "X26"},
}


def _ins(c, table, **v):
    c.execute(f"INSERT INTO {table} ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",
              tuple(v.values()))


def _conn(app):
    c = sqlite3.connect(app.json_store.db_path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


@pytest.fixture
def base(app):
    c = _conn(app)
    om.migrer(c)
    cv.migrer(c)
    from services import mises_en_route_6e as m6
    m6.migrer(c)
    if c.execute("SELECT 1 FROM cycles WHERE code = 'C03'").fetchone() is None:
        _ins(c, "cycles", code="C03", nom="Cycle 3")
    for tid, code in (("thA", "A"), ("thC", "C"), ("thF", "F")):
        _ins(c, "themes", id=tid, cycle_code="C03", code=code, nom=f"Thème {code}", ordre=1)
    for code, num, th in (("A3", 13, "thA"), ("C1", 31, "thC"), ("M02", 202, "thA"),
                          ("M03", 203, "thF"), ("M06", 206, "thC")):
        _ins(c, "sequences_du_cycle", id=f"sc_{code}", cycle_code="C03", code=code,
             numero=num, nom=f"Séquence {code}", theme_id=th)
        _ins(c, "sequences_par_niveau", id=f"sn_{code}", niveau="N09", sequence_code=code,
             etat_code="valide")
    parties = {("A3", 1): ("01", "03"), ("C1", 1): ("01", "02"), ("M02", 1): ("02",),
               ("M02", 2): ("12", "13"), ("M03", 1): ("02",), ("M06", 1): ("02",)}
    for (seq, num), codes in parties.items():
        pid = f"pt_{seq}_{num}"
        _ins(c, "sequence_parties", id=pid, sequence_par_niveau_id=f"sn_{seq}", numero=num)
        for code in codes:
            _ins(c, "objectifs", id=f"ob_{seq}_{code}", partie_id=pid, code=code,
                 nom=f"Objectif {seq}-{code}", critere_F="F" if code == "01" else "")
    # Exercices de séance (MR), une question de test court (EV), une AC.
    for k, (oid, seq) in enumerate((("ob_M02_02", "M02"), ("ob_M02_02", "M02"),
                                    ("ob_M02_12", "M02"), ("ob_M03_02", "M03"),
                                    ("ob_M06_02", "M06")), start=1):
        num = sum(1 for r in c.execute("SELECT 1 FROM exercices WHERE sequence = ? AND "
                                       "serie_code = 'MR'", (seq,))) + 1
        _ins(c, "exercices", id=f"mr{k}", serie="mise en route", titre=f"Séance {k}",
             enonce="E", niveau="N09", sequence=seq, num=num, serie_code="MR",
             etat_code="valide")
        _ins(c, "objectif_exos", objectif_id=oid, serie="MR", exercice_id=f"mr{k}", ordre=k)
    _ins(c, "exercices", id="mrA3", serie="mise en route", titre="Déjà là", enonce="E",
         niveau="N09", sequence="A3", num=1, serie_code="MR", etat_code="valide")
    _ins(c, "exercices", id="ev1", serie="évaluation", titre="Q", enonce="Q", niveau="N09",
         sequence="M02", num=1, serie_code="EV", etat_code="valide")
    _ins(c, "exercices", id="ev2", serie="évaluation", titre="Q", enonce="Q", niveau="N09",
         sequence="M02", num=2, serie_code="EV", etat_code="valide")
    _ins(c, "exercices", id="evA3", serie="évaluation", titre="Q", enonce="Q", niveau="N09",
         sequence="A3", num=7, serie_code="EV", etat_code="valide")
    for eid, num, oids, ex in (("tc1", 1, ("ob_M02_02",), "ev1"),
                               ("tc2", 2, ("ob_M02_12", "ob_M02_13"), "ev2")):
        _ins(c, "evaluations", id=eid, niveau="N09", numero=num, ordre=num,
             titre=f"Test court {eid}", type_evaluation="test_court", mode_notation="note",
             mtime="2026-01-01 00:00:00")
        _ins(c, "evaluation_exercices", evaluation_id=eid, exercice_id=ex, ordre=1)
        for o in oids:
            _ins(c, "evaluation_objectifs", evaluation_id=eid, objectif_id=o)
    c.execute("UPDATE evaluations SET objectif_id = 'ob_M02_02' WHERE id = 'tc1'")   # OM7 fait
    # Fiches de partie (élève + version complète) ; fiche d'une partie à deux objectifs.
    for fid, seq, num, titre, oids in (
            ("fr1", "M02", 1, "Additionner", ("ob_M02_02",)),
            ("fr2", "M02", 2, "Additionner (version complète)", ("ob_M02_02",)),
            ("fr3", "M02", 3, "Pourcentages", ("ob_M02_12", "ob_M02_13")),
            ("fr4", "M03", 1, "Longueurs", ("ob_M03_02",)),
            ("fr5", "M06", 1, "Ancienne fiche de séquence", ())):
        _ins(c, "fiches_resume", id=fid, titre=titre, niveau="N09", sequence=seq,
             num_fiche=num, etat_code="valide")
        for k, o in enumerate(oids):
            _ins(c, "objectif_fiches", objectif_id=o, fiche_id=fid, ordre=k)
    # Référentiels : principal figé d'avant (instantané), MER interne modifiable.
    for rid, typ, etat in (("2026_N09", "principal", "verrouille"),
                           ("2026_N09b", "mer", "valide")):
        _ins(c, "referentiel_niveaux", id=rid, niveau="N09", version=rid[:4] + rid[8:],
             etat=etat, source="interne", type_ref=typ, gabarit_documents="sixieme")
    _ins(c, "referentiel_sequences", referentiel_id="2026_N09", code="A3", numero=13,
         nom="Opérations")
    c.commit()
    yield c
    c.close()


def _annuler_mer(c):
    from services import referentiels as svc
    svc.annuler(c, "2026_N09b")


def _convertir(c):
    _annuler_mer(c)
    plan = cv.planifier(c, CORR)
    res = cv.appliquer(c, plan, maintenant="2026-12-07 08:00:00")
    c.commit()
    return plan, res


def _objectif(c, oid):
    return c.execute("SELECT sn.sequence_code, p.numero, o.code FROM objectifs o JOIN "
                     "sequence_parties p ON p.id = o.partie_id JOIN sequences_par_niveau sn ON "
                     "sn.id = p.sequence_par_niveau_id WHERE o.id = ?", (oid,)).fetchone()


# ── CV7, CV8 ─────────────────────────────────────────────────────────────

def test_cv7_un_referentiel_de_mer_interne_modifiable_bloque(base):
    plan = cv.planifier(base, CORR)
    assert any("2026_N09b" in r and "annuler" in r.lower() for r in plan["refus"])
    with pytest.raises(cv.ConversionErreur):
        cv.appliquer(base, plan)


def test_cv8_essai_a_blanc_n_ecrit_rien(base):
    _annuler_mer(base)
    base.commit()
    avant = base.total_changes
    plan = cv.planifier(base, CORR)
    assert plan["refus"] == [] and len(plan["objectifs"]) == 5
    assert base.total_changes == avant
    assert _objectif(base, "ob_M02_02")[0] == "M02"


def test_cv8_idempotente(base):
    _convertir(base)
    plan = cv.planifier(base, CORR)
    assert plan["etat"] == "rien_a_faire"
    assert cv.appliquer(base, plan) == {"rien_a_faire": True}


# ── CV1, CV2 ─────────────────────────────────────────────────────────────

def test_cv1_code_d_origine_rendu_les_trous_se_comblent(base):
    _convertir(base)
    assert tuple(_objectif(base, "ob_M02_02")) == ("A3", 1, "02")
    assert tuple(_objectif(base, "ob_M06_02")) == ("C1", 1, "03")


def test_cv1_sequence_f1_et_partie_creees_avec_leur_cours(base):
    plan, res = _convertir(base)
    assert res["sequences"] == 1 and res["parties"] == 1
    assert tuple(_objectif(base, "ob_M03_02")) == ("F1", 1, "02")
    cours = base.execute("SELECT o.code, o.critere_F FROM objectifs o JOIN sequence_parties p "
                         "ON p.id = o.partie_id JOIN sequences_par_niveau sn ON "
                         "sn.id = p.sequence_par_niveau_id WHERE sn.sequence_code = 'F1' AND "
                         "o.code = '01'").fetchone()
    assert cours is not None and cours[1] == "F"           # critères du « Cours » du niveau
    th = base.execute("SELECT t.code FROM sequences_du_cycle s JOIN themes t ON t.id = "
                      "s.theme_id WHERE s.code = 'F1'").fetchone()
    assert th[0] == "F"


def test_cv1_correspondance_incomplete_refusee(base):
    _annuler_mer(base)
    corr = dict(CORR, objectifs=[o for o in CORR["objectifs"] if o["ancien"] != "M06-02"])
    plan = cv.planifier(base, corr)
    assert any("M06-02 : absent de la correspondance" in r for r in plan["refus"])


def test_cv1_code_d_arrivee_deja_pris_refuse(base):
    _annuler_mer(base)
    corr = dict(CORR, objectifs=[dict(o, code="03") if o["ancien"] == "M02-02" else o
                                 for o in CORR["objectifs"]])
    plan = cv.planifier(base, corr)
    assert any("A3-03 : code déjà pris" in r for r in plan["refus"])


def test_cv2_meme_objectif_les_liens_suivent(base):
    _convertir(base)
    assert om.test_court(base, "ob_M02_02")["id"] == "tc1"
    assert [e["id"] for e in om.exercices_mer(base, "ob_M02_02")] == ["mr1", "mr2"]
    issus = {d["ancien_code"]: d["nouveau_code"] for d in cv.objectifs_issus(base, "N09")}
    assert issus["M02-02"] == "A3-02" and len(issus) == 5


def test_cv2_bouton_cocher_les_objectifs_issus(base):
    _convertir(base)
    from services import mise_en_route_referentiel as mer
    mer.migrer(base)
    base.execute("INSERT INTO referentiel_niveaux (id, niveau, version, etat, source, type_ref, "
                 "gabarit_documents, mise_en_route) VALUES ('2027_N09', 'N09', '2027', "
                 "'en_cours', 'interne', 'principal', 'sixieme', 'objectifs_mer')")
    assert om.nb_objectifs_issus_a_cocher(base, "2027_N09") == 5
    res = om.cocher_objectifs_issus(base, "2027_N09")
    assert len(res["coches"]) == 5
    assert om.cocher_objectifs_issus(base, "2027_N09")["coches"] == []      # idempotent
    assert om.nb_objectifs_issus_a_cocher(base, "2027_N09") == 0


# ── CV3, CV4, CV5 ────────────────────────────────────────────────────────

def test_cv3_exercices_renumerotes_a_la_suite_dans_la_sequence_d_arrivee(base):
    _convertir(base)
    r = {x["id"]: (x["sequence"], x["serie_code"], x["num"]) for x in base.execute(
        "SELECT id, sequence, serie_code, num FROM exercices")}
    assert r["mrA3"] == ("A3", "MR", 1)                     # l'existant ne bouge pas
    assert r["mr1"] == ("A3", "MR", 2) and r["mr2"] == ("A3", "MR", 3)
    assert r["mr3"] == ("A3", "MR", 4)
    assert r["mr4"] == ("F1", "MR", 1) and r["mr5"] == ("C1", "MR", 1)
    assert r["ev1"] == ("A3", "EV", 8)                      # après EV07 de A3


def test_cv4_la_fiche_de_partie_devient_la_fiche_de_cours(base):
    _convertir(base)
    f = {x["id"]: (x["sequence"], x["objectif_id"]) for x in base.execute(
        "SELECT id, sequence, objectif_id FROM fiches_resume")}
    assert f["fr1"] == ("A3", "ob_M02_02")
    assert f["fr2"] == ("A3", None)                         # version complète : par lien
    assert f["fr3"][1] == "ob_M02_12"
    assert om.fiche_de_cours(base, "ob_M02_13")["id"] == "fr3"   # partagée par le lien
    assert f["fr5"] == ("X26", None)                        # attachée à rien : archive


def test_cv5_test_de_partie_compte_pour_les_deux_objectifs(base):
    plan, _ = _convertir(base)
    assert om.test_court(base, "ob_M02_12")["id"] == "tc2"  # rattaché ici (CV5)
    assert om.test_court(base, "ob_M02_13") is None
    assert om.test_court_partage(base, "ob_M02_13")["id"] == "tc2"
    assert "test court" not in om.manques_objectif(base, "ob_M02_13")


# ── CV6, CV7 ─────────────────────────────────────────────────────────────

def test_cv6_mnn_en_archive_rien_supprime(base):
    n_obj = base.execute("SELECT COUNT(*) FROM objectifs").fetchone()[0]
    n_ex = base.execute("SELECT COUNT(*) FROM exercices").fetchone()[0]
    _convertir(base)
    seqs = {r[0] for r in base.execute("SELECT sequence_code FROM sequences_par_niveau WHERE "
                                       "niveau = 'N09'")}
    assert {"X22", "X23", "X26"} <= seqs and not ({"M02", "M03", "M06"} & seqs)
    assert base.execute("SELECT COUNT(*) FROM sequence_parties WHERE sequence_par_niveau_id = "
                        "'sn_M02'").fetchone()[0] == 2
    nom = base.execute("SELECT numero, nom FROM sequences_du_cycle WHERE code = 'X22'").fetchone()
    assert nom[0] == 122 and nom[1].endswith("(mise en route, archive)")
    assert base.execute("SELECT COUNT(*) FROM objectifs").fetchone()[0] == n_obj + 1   # + Cours F1
    assert base.execute("SELECT COUNT(*) FROM exercices").fetchone()[0] == n_ex


def test_cv6_marque_d_archivage_le_figee_d_avant_ne_se_deverrouille_plus(base, client):
    _convertir(base)
    from services.fiches_cycle4 import archivage
    a = archivage(base, "N09")
    assert a is not None and "mises en route converties" in a["resume"]
    r = client.post("/api/referentiels/2026_N09/deverrouiller")
    assert r.status_code == 409
    assert "mises en route converties" in r.get_json()["error"]


def test_cv7_les_tables_figees_ne_changent_pas(base):
    _annuler_mer(base)
    avant = cv._empreinte_tables(base)
    cv.appliquer(base, cv.planifier(base, CORR))
    assert cv._empreinte_tables(base) == avant


def test_cv7_refus_en_base_de_classe(tmp_path):
    c = sqlite3.connect(tmp_path / "classe.db")
    c.execute("CREATE TABLE classes (id TEXT)")
    assert cv.planifier(c, CORR)["refus"]
    assert cv.migrer(c) is False


# ── Lots ─────────────────────────────────────────────────────────────────

def test_lot_mnn_ne_s_importe_plus_apres_la_conversion(base):
    import importlib
    _convertir(base)
    imp = importlib.import_module("outils.import_lot6e")
    imp.niveau_actif("N09") if hasattr(imp, "niveau_actif") else None
    assert imp.mises_en_route_converties(base) is True
    msg = imp.message_lot_mer_converti(base, "M02")
    assert "lot M02 ignoré" in msg and "M02-02 → A3-02" in msg and "exercices_mer" in msg


def test_lot_exercices_mer_saute_les_numeros_des_exercices_convertis(base):
    import importlib
    _convertir(base)
    imp = importlib.import_module("outils.import_lot6e")
    assert imp.nums_mr_reserves(base, "A3") == {2, 3, 4}
    assert 1 not in imp.nums_mr_reserves(base, "A3")        # MR01 d'avant : pas converti


def test_outil_essai_a_blanc_puis_apply(base, app, tmp_path):
    import json as _json
    from outils import convertir_mer_6e as outil
    p = tmp_path / "corr.json"
    p.write_text(_json.dumps(CORR), encoding="utf-8")
    _annuler_mer(base)
    base.commit()
    db = app.json_store.db_path
    assert outil.main(["--db", str(db), "--correspondance", str(p)]) == 0
    assert _objectif(base, "ob_M02_02")[0] == "M02"         # essai à blanc
    assert outil.main(["--db", str(db), "--correspondance", str(p), "--apply", "--yes"]) == 0
    assert _objectif(base, "ob_M02_02")[0] == "A3"
    assert list((db.parent / "sauvegardes").glob("avant_conversion_mer_6e_*.db"))
    assert list((db.parent / "sauvegardes").glob("conversion_mer_6e_*.txt"))
    assert outil.main(["--db", str(db), "--correspondance", str(p)]) == 0   # rien à faire


def test_cv4_version_complete_servie_pour_la_version_complete(base):
    _convertir(base)
    assert om.fiche_complete(base, "ob_M02_02")["id"] == "fr2"
    assert om.fiche_de_cours(base, "ob_M02_02")["id"] == "fr1"     # élève : la fiche désignée
    assert om.fiche_complete(base, "ob_M03_02") is None
