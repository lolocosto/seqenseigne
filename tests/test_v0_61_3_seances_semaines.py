"""tests/test_v0_61_3_seances_semaines.py — v0.61.3

Brief v0.61.3 (`col4/BRIEF_V0613.md`), décisions du 3 décembre :

  1. « 6e : 4 séances d'apprentissage du principal par semaine » (cycle 4 : 3) ;
     30 semaines dans l'année (3e : 28) — un seul endroit,
     `services/rythme_niveau.py`, lu par la vue d'ensemble du référentiel et
     par le calendrier des rituels / séances d'évaluation (et demain par les
     progressions).
  2. Chez Laurent, la vue d'ensemble du référentiel de 4e 2027-2028 affichait
     « --- » (sans séance saisie) partout : le référentiel a été **verrouillé
     avant l'import des lots qui portent les séances** ; figé, il lit son
     instantané (`referentiel_objectifs.nb_seances = 0`), pas l'atelier (90).
     Correctif : « Actualiser les séances » (route, bouton, outil en ligne de
     commande) reprend les séances de l'atelier dans l'instantané et la
     publication figée, sans toucher au reste ni aux PDF figés.

Invariants protégés :
  R1 rythme par niveau (N09 : 4 au principal ; N10, N11, N12 : 3 ; mises en route :
     règle d'avant ; 30 semaines, 3e : 28) ;
  R2 un seul endroit : changer le rythme d'un niveau dans rythme_niveau change
     la vue d'ensemble ET les rituels ;
  R3 vue d'ensemble de 6e : semaines à 4 séances, texte « règle du niveau » ;
     cycle 4 : texte inchangé au caractère près ;
  R4 rituels : paramètres par défaut du niveau, rien d'enregistré quand ils
     valent le défaut du niveau ;
  C  la cause du point 2, reproduite : verrouillé avant les séances → vue à 0 ;
  S1 actualiser : seules les séances de l'instantané changent (intitulés,
     critères, parties, thèmes, état, dates, documents identiques) ;
  S2 rien dans `_verrouille/` (PDF figés, trace) ne bouge ;
  S3 refus motivés (modifiable, externe, historique, structure archivée) ;
  S4 aperçu sans écriture, application idempotente ; route et outil ;
  S5 publication figée : mêmes séances, empreinte recalculée et valide,
     ancienne copie gardée, rien d'autre ne change dans le JSON.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest

from services import progression_rituels as pr
from services import rythme_niveau as rythme
from services import seances_referentiel as sr
from services import vue_ensemble_referentiel as ve
from tests.test_v0_52_0_import_lot6e import base as base_v052  # noqa: F401
from tests.test_v0_58_0_migration_themes_codes import _ins
from tests.test_v0_59_0_ref4e_fiches import base, base4e  # noqa: F401
from tests.test_v0_59_2_vue_encarts import base4e_imp  # noqa: F401

APPLI = Path(__file__).resolve().parent.parent


def _conn(db):
    c = sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    return c


def _seances_a1(c) -> dict:
    return {r[0]: r[1] for r in c.execute(
        "SELECT o.code, o.nb_seances FROM objectifs o JOIN sequence_parties p ON "
        "p.id = o.partie_id JOIN sequences_par_niveau s ON s.id = p.sequence_par_niveau_id "
        "WHERE s.niveau='N11' AND s.sequence_code='A1'")}


def _verrouille_avant_les_seances(db) -> None:
    """Histoire de Laurent : lots de 4e v1 (sans séances) importés, 2027_N11
    verrouillé (instantané pris), puis lots à séances importés (l'atelier a ses
    séances, l'instantané non)."""
    from services import referentiels_internes as ri
    c = _conn(db)
    seances = _seances_a1(c)
    c.execute("UPDATE objectifs SET nb_seances = 0 WHERE partie_id IN (SELECT p.id FROM "
              "sequence_parties p JOIN sequences_par_niveau s ON s.id = "
              "p.sequence_par_niveau_id WHERE s.niveau='N11' AND s.sequence_code='A1')")
    ri.ecrire_instantane(c, "2027_N11")
    c.execute("UPDATE referentiel_niveaux SET etat='verrouille', date_debut='2026-11-17' "
              "WHERE id='2027_N11'")
    for code, n in seances.items():          # import des lots qui portent les séances
        c.execute("UPDATE objectifs SET nb_seances = ? WHERE code = ? AND partie_id IN ("
                  "SELECT p.id FROM sequence_parties p JOIN sequences_par_niveau s ON s.id = "
                  "p.sequence_par_niveau_id WHERE s.niveau='N11' AND s.sequence_code='A1')",
                  (n, code))
    c.commit()
    c.close()


@pytest.fixture
def base_verrouillee(base4e_imp):
    _verrouille_avant_les_seances(base4e_imp)
    return base4e_imp


def _instantane_sans_seances(c, rid) -> dict:
    """Tout l'instantané, hors les deux colonnes de séances (S1)."""
    out = {}
    for t, hors in (("referentiel_objectifs", "nb_seances"),
                    ("referentiel_parties", "nb_seances_R_AE"),
                    ("referentiel_sequences", None), ("referentiel_themes", None),
                    ("referentiel_documents", None), ("referentiel_niveaux", None)):
        col = "id" if t == "referentiel_niveaux" else "referentiel_id"
        rows = [dict(r) for r in c.execute(f"SELECT * FROM {t} WHERE {col} = ?", (rid,))]
        for r in rows:
            r.pop(hors, None)
        out[t] = sorted(json.dumps(r, sort_keys=True, default=str) for r in rows)
    return out


def _empreintes(dossier: Path) -> dict:
    return {str(p.relative_to(dossier)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(dossier.rglob("*")) if p.is_file()}


# ── R1, R2 Rythme par niveau, un seul endroit ────────────────────────────────

def test_rythme_six_e_quatre_seances_cycle4_trois_annee_30_trois_e_28():
    assert [rythme.seances_par_semaine(n) for n in ("N09", "N10", "N11", "N12")] == [4, 3, 3, 3]
    assert [rythme.semaines_annee(n) for n in ("N09", "N10", "N11", "N12")] == [30, 30, 30, 28]
    assert rythme.seances_par_semaine("N99") == 3 and rythme.semaines_annee(None) == 30
    # La décision porte sur le principal (« mises en route à part ») : un référentiel
    # de mises en route de 6e garde la règle d'avant, en attendant la sienne.
    assert rythme.seances_par_semaine("N09", "mer") == 3
    assert rythme.seances_par_semaine("N09", "principal") == 4
    # 6e : 1 semaine = 4, 2 = 8, 3 = 12 ; 30 semaines = 120 séances.
    assert [rythme.semaines(x, "N09") for x in (4, 8, 12, 120)] == [1, 2, 3, 30]
    assert rythme.semaines(6, "N09") == 2 and rythme.semaines(5, "N09") == 1   # 1,5 → 2
    assert rythme.multiple(8, "N09") and not rythme.multiple(6, "N09")
    # Cycle 4 inchangé (règle v0.59.2, même arrondi).
    assert [rythme.semaines(x, "N11") for x in (3, 6, 9, 7, 8, 4.5)] == [1, 2, 3, 2, 3, 2]
    assert rythme.exemples("N09") == "4 = 1, 8 = 2, 12 = 3"
    assert rythme.exemples("N12") == "3 = 1, 6 = 2, 9 = 3"
    # Les noms d'avant restent (cycle 4).
    assert ve.semaines(6) == 2 and ve.multiple_de_3(6) and ve.SEANCES_PAR_SEMAINE == 3


def test_un_seul_endroit_change_vue_et_rituels(base4e_imp, monkeypatch):
    """R2 — Le futur chantier des progressions lira le même endroit : changer
    le rythme de la 4e dans rythme_niveau change la vue d'ensemble et les
    paramètres par défaut des rituels, sans autre constante à suivre."""
    c = _conn(base4e_imp)
    assert ve.structure(c, "2027_N11")["semaines"] == 1                # 4 séances / 3
    assert pr.lire(c, "2027_N11")["parametres"]["seances_par_semaine"] == 3
    monkeypatch.setitem(rythme.SEANCES_PAR_SEMAINE, "N11", 2)
    monkeypatch.setitem(rythme.SEMAINES_ANNEE, "N11", 25)
    st = ve.structure(c, "2027_N11")
    assert (st["seances_par_semaine"], st["semaines_annee"], st["semaines"]) == (2, 25, 2)
    P = pr.lire(c, "2027_N11")["parametres"]
    assert (P["seances_par_semaine"], P["semaines_annee"]) == (2, 25)


# ── R3 Vue d'ensemble : 6e à 4 séances, cycle 4 inchangé ─────────────────────

def _ref_six_e(c, seances_parties=(8, 6)):
    """Référentiel de 6e figé (instantané) : deux parties de A1."""
    _ins(c, "referentiel_niveaux", id="X2027_N09", niveau="N09", version="X2027",
         etat="utilise", source="externe", type_ref="principal", annee="2027-2028")
    _ins(c, "referentiel_sequences", referentiel_id="X2027_N09", code="A1", numero=1,
         nom="Nombres entiers", theme_code=None)
    for n, s in enumerate(seances_parties, start=1):
        _ins(c, "referentiel_parties", referentiel_id="X2027_N09", seq_code="A1", numero=n,
             nb_seances_R_AE=s)
        _ins(c, "referentiel_objectifs", referentiel_id="X2027_N09", seq_code="A1",
             code=f"{n}2", nom=f"obj {n}", partie_numero=n, nb_seances=s)
    c.commit()


def test_vue_six_e_semaines_a_quatre_seances_et_texte_du_niveau(base4e_imp):
    c = _conn(base4e_imp)
    _ref_six_e(c)
    st = ve.structure(c, "X2027_N09")
    p1, p2 = st["domaines"][0]["sequences"][0]["parties"]
    assert (p1["seances"], p1["semaines"], p1["multiple"]) == (8.0, 2, True)
    assert (p2["seances"], p2["semaines"], p2["multiple"]) == (6.0, 2, False)   # 1,5 → 2, *
    assert (st["seances"], st["semaines"], st["seances_par_semaine"]) == (14.0, 4, 4)
    tex = ve.generer_vue_ensemble(c, "X2027_N09")
    assert "à raison de 4 séances par semaine (4 = 1, 8 = 2, 12 = 3)" in tex
    assert "pas un multiple de 4" in tex and "multiple de 3" not in tex


def test_vue_cycle4_texte_inchange_au_caractere_pres(base4e_imp):
    c = _conn(base4e_imp)
    tex = ve.generer_vue_ensemble(c, "2027_N11")
    assert ("convertie en semaines à raison de 3 séances par semaine (3 = 1, 6 = 2, 9 = 3), "
            "arrondie à la semaine la plus proche. \\textbf{*} : nombre de séances qui n'est "
            "pas un multiple de 3. Les séances se saisissent par objectif") in tex
    assert "Séances à actualiser" not in tex


# ── R4 Rituels : paramètres par défaut du niveau ─────────────────────────────

def test_rituels_parametres_par_defaut_du_niveau(base4e_imp):
    assert pr.parametres_defaut("N09")["seances_par_semaine"] == 4
    assert pr.parametres_defaut("N12")["semaines_annee"] == 28
    assert pr.parametres_defaut("N11") == pr.PARAMETRES_DEFAUT          # cycle 4 : inchangé
    assert pr.parametres_defaut("N09", "mer")["seances_par_semaine"] == 3
    c = _conn(base4e_imp)
    _ins(c, "referentiel_niveaux", id="2027_N09", niveau="N09", version="2027",
         etat="en_cours", source="interne", type_ref="principal")
    c.commit()
    P = pr.lire(c, "2027_N09")["parametres"]
    assert (P["seances_par_semaine"], P["semaines_annee"]) == (4, 30)
    # Enregistrer la valeur par défaut du niveau n'écrit rien ; un réglage, si.
    pr.enregistrer(c, "2027_N09", texte="", parametres={"seances_par_semaine": 4})
    assert json.loads(c.execute("SELECT parametres FROM progression_rituels WHERE "
                                "referentiel_id='2027_N09'").fetchone()[0]) == {}
    pr.enregistrer(c, "2027_N09", texte="", parametres={"semaines_annee": 29})
    assert json.loads(c.execute("SELECT parametres FROM progression_rituels WHERE "
                                "referentiel_id='2027_N09'").fetchone()[0]) == \
        {"semaines_annee": 29}


def test_calendrier_des_rituels_partie_en_semaines_du_niveau(base4e_imp, monkeypatch):
    """P1 : ⌈séances / séances par semaine du niveau⌉ (A1-P1 : 4 séances)."""
    c = _conn(base4e_imp)
    pr.enregistrer(c, "2027_N11", texte="A1-P1")
    assert pr.calendrier(c, "2027_N11")["parties"][0]["semaines"] == 2      # ⌈4 / 3⌉
    monkeypatch.setitem(rythme.SEANCES_PAR_SEMAINE, "N11", 4)
    assert pr.calendrier(c, "2027_N11")["parties"][0]["semaines"] == 1      # ⌈4 / 4⌉


# ── C Cause du point 2 ───────────────────────────────────────────────────────

def test_cause_verrouille_avant_les_seances_vue_a_zero(base_verrouillee):
    """La vue d'un référentiel figé lit l'instantané pris au verrouillage :
    les séances importées ensuite dans l'atelier n'y sont pas."""
    c = _conn(base_verrouillee)
    assert sum(_seances_a1(c).values()) == 4                       # l'atelier les a
    st = ve.structure(c, "2027_N11")
    assert (st["source"], st["seances"]) == ("instantane", 0)
    assert st["parties_sans_seance"] == st["nb_parties"] == 1
    assert st["seances_a_actualiser"] == 3                         # Cours, A1-02, A1-03
    tex = ve.generer_vue_ensemble(c, "2027_N11")
    assert "sans séance saisie" in tex and "Séances à actualiser" in tex


# ── S1 à S4 Actualiser les séances ───────────────────────────────────────────

def test_actualiser_ne_change_que_les_seances_de_l_instantane(base_verrouillee):
    c = _conn(base_verrouillee)
    avant = _instantane_sans_seances(c, "2027_N11")
    e = sr.actualiser(c, "2027_N11")                                # aperçu
    assert e["applicable"] and not e["applique"] and sr.nb_changements(e) == 3
    assert ve.structure(c, "2027_N11")["seances"] == 0             # rien d'écrit
    e = sr.actualiser(c, "2027_N11", appliquer=True)
    c.commit()
    assert e["applique"] and (e["seances_instantane"], e["seances_apres"]) == (0, 4)
    assert _instantane_sans_seances(c, "2027_N11") == avant
    st = ve.structure(c, "2027_N11")
    assert (st["etat"], st["source"], st["seances"], st["semaines"]) == \
        ("verrouille", "instantane", 4.0, 1)
    assert st["parties_sans_seance"] == 0 and st["seances_a_actualiser"] == 0
    assert "Séances à actualiser" not in ve.generer_vue_ensemble(c, "2027_N11")
    # Idempotent.
    e2 = sr.actualiser(c, "2027_N11", appliquer=True)
    assert sr.nb_changements(e2) == 0 and not e2["applique"]
    assert "Rien à actualiser" in sr.texte(e2)


def test_objectif_nouveau_ou_absent_signale_jamais_ajoute(base_verrouillee):
    c = _conn(base_verrouillee)
    pid = c.execute("SELECT p.id FROM sequence_parties p JOIN sequences_par_niveau s ON s.id = "
                    "p.sequence_par_niveau_id WHERE s.niveau='N11' AND "
                    "s.sequence_code='A1'").fetchone()[0]
    _ins(c, "objectifs", id="ob_nouveau", partie_id=pid, code="09", nom="nouveau",
         nb_seances=2)
    c.execute("UPDATE referentiel_objectifs SET code='08' WHERE referentiel_id='2027_N11' AND "
              "code='03'")
    n = c.execute("SELECT COUNT(*) FROM referentiel_objectifs WHERE "
                  "referentiel_id='2027_N11'").fetchone()[0]
    e = sr.actualiser(c, "2027_N11", appliquer=True)
    assert any("A1-09 : nouveau dans l'atelier" in s for s in e["signalements"])
    assert any("A1-08 : absent de l'atelier" in s for s in e["signalements"])
    assert c.execute("SELECT COUNT(*) FROM referentiel_objectifs WHERE "
                     "referentiel_id='2027_N11'").fetchone()[0] == n


def test_refus_motives(base4e_imp):
    c = _conn(base4e_imp)
    e = sr.ecarts(c, "2027_N11")                                    # en cours
    assert not e["applicable"] and "modifiable" in e["raison"]
    e = sr.ecarts(c, "2025_N11b")                                   # instantané historique
    assert not e["applicable"] and "historique" in e["raison"]
    c.execute("UPDATE referentiel_niveaux SET instantane='atelier' WHERE id='2025_N11b'")
    e = sr.ecarts(c, "2025_N11b")                                   # S03 archivée
    assert not e["applicable"] and "archivée" in e["raison"]
    _ref_six_e(c)
    assert "externe" in sr.ecarts(c, "X2027_N09")["raison"]
    with pytest.raises(sr.SeancesErreur):
        sr.actualiser(c, "2027_N11", appliquer=True)
    with pytest.raises(sr.SeancesErreur):
        sr.ecarts(c, "inconnu")


def test_route_apercu_puis_actualiser_sans_toucher_verrouille(base_verrouillee):
    from app import create_app
    data = base_verrouillee.parent
    v = data / "referentiels" / "2027_N11" / "_verrouille"
    (v / "pdfs").mkdir(parents=True, exist_ok=True)
    (v / "trace.json").write_text('{"trace": "17 novembre"}', encoding="utf-8")
    (v / "pdfs" / "livret_sequence_4e__N11__A1.pdf").write_bytes(b"%PDF-1.5 fige")
    avant = _empreintes(v)
    app = create_app(data, profil="atelier")
    cl = app.test_client()
    r = cl.get("/api/referentiels/2027_N11/seances")
    j = r.get_json()
    assert r.status_code == 200 and j["nb_changements"] == 3 and "0 → 4" in j["texte"]
    r = cl.post("/api/referentiels/2027_N11/seances/actualiser")
    j = r.get_json()
    assert r.status_code == 200 and j["applique"] and j["publication"] == ""
    assert cl.get("/api/referentiels/2027_N11/seances").get_json()["nb_changements"] == 0
    assert _empreintes(v) == avant                                  # S2
    tex = cl.get("/api/v2/referentiel/2027_N11/vue-ensemble/rendu-tex").get_data(as_text=True)
    assert "sans séance saisie" not in tex
    assert cl.post("/api/referentiels/inconnu/seances/actualiser").status_code == 404
    c = _conn(base_verrouillee)
    c.execute("UPDATE referentiel_niveaux SET etat='valide' WHERE id='2027_N11'")
    c.commit()
    r = cl.post("/api/referentiels/2027_N11/seances/actualiser")
    assert r.status_code == 409 and "modifiable" in r.get_json()["error"]


def test_routes_reservees_a_l_atelier():
    from services.profils import ENDPOINTS
    assert ENDPOINTS["referentiels.api_seances_apercu"] == "atelier"
    assert ENDPOINTS["referentiels.api_seances_actualiser"] == "atelier"


def test_outil_essai_a_blanc_puis_apply_avec_sauvegarde(base_verrouillee, capsys):
    from outils import actualiser_seances_referentiel as outil
    db = base_verrouillee
    assert outil.main(["--db", str(db)]) == 0
    assert "2027_N11" in capsys.readouterr().out
    assert outil.main(["--db", str(db), "--ref", "2027_N11"]) == 0
    out = capsys.readouterr().out
    assert "A1-02 (partie 1) : 0 → 2" in out and "essai à blanc" in out
    assert ve.structure(_conn(db), "2027_N11")["seances"] == 0
    assert outil.main(["--db", str(db), "--ref", "2027_N11", "--apply", "--yes"]) == 0
    assert ve.structure(_conn(db), "2027_N11")["seances"] == 4
    sauv = list((db.parent / "sauvegardes").glob("avant_seances_2027_N11_*.db"))
    assert len(sauv) == 1
    assert ve.structure(_conn(sauv[0]), "2027_N11")["seances"] == 0
    assert outil.main(["--db", str(db), "--ref", "2027_N11", "--apply", "--yes"]) == 0
    assert "Rien à actualiser" in capsys.readouterr().out
    assert outil.main(["--db", str(db), "--ref", "2025_N11b"]) == 2


# ── S5 Publication figée ─────────────────────────────────────────────────────

def test_publication_figee_recoit_les_memes_seances(base_verrouillee):
    from services import format_referentiel as fmt
    data = base_verrouillee.parent
    c = _conn(base_verrouillee)
    doc0 = fmt.exporter(c, "2027_N11", data)                       # première publication
    chemin = fmt._chemin_publication(data, "2027_N11")
    assert chemin.is_file()
    assert sum(p["nb_seances"] for s in doc0["sequences"] for p in s["parties"]) == 0
    sr.actualiser(c, "2027_N11", appliquer=True)
    c.commit()
    msg = sr.actualiser_publication(c, "2027_N11", data)
    assert msg.startswith("publication figée mise à jour")
    doc1 = json.loads(chemin.read_text(encoding="utf-8"))
    assert fmt.valider(doc1) == []
    assert doc1["empreinte"] != doc0["empreinte"]
    a1 = next(s for s in doc1["sequences"] if s["code"] == "A1")
    assert a1["parties"][0]["nb_seances"] == 4
    assert {o["code"]: o["nb_seances"] for o in a1["parties"][0]["objectifs"]} == \
        {"01": 1, "02": 2, "03": 1}
    # Rien d'autre ne change dans le JSON (hors séances, empreinte, export).
    def sans_seances(d):
        d = json.loads(json.dumps(d))
        for k in ("empreinte", "exporte_le", "exporte_par", "publication_figee"):
            d.pop(k, None)
        for s in d["sequences"]:
            for p in s["parties"]:
                p.pop("nb_seances", None)
                p.pop("nb_seances_saisie", None)
                for o in p["objectifs"]:
                    o.pop("nb_seances", None)
        return d
    assert sans_seances(doc1) == sans_seances(doc0)
    assert list(chemin.parent.glob("referentiel_avant_seances_*.json"))
    # Le paquet resservira la publication figée, avec les séances.
    doc2 = fmt.exporter(c, "2027_N11", data)
    assert doc2["empreinte"] == doc1["empreinte"]
    assert sr.actualiser_publication(c, "2027_N11", data) == "publication figée : déjà à jour"
