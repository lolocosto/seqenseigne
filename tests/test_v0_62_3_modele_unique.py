"""tests/test_v0_62_3_modele_unique.py — v0.62.3

Brief `col4/BRIEF_V0623.md` ; décisions de Laurent du 6 décembre, 22 h 40 – 22 h 43
(`col4/progressions/DECISIONS_PROGRESSIONS.md`) : **un unique référentiel par niveau**,
mode de mise en route à trois valeurs exclusives (aucune ; cartes d'automatisme ;
objectifs traités en MER) ; plus de couple principal / référentiel de MER.

Invariants protégés (le nom de chaque test dit pourquoi) :
  MU1 trois modes ; `progression` devient `objectifs_mer` (migration idempotente, alias à la
      saisie) ; le lien d'un référentiel d'avant (2026_N09 ↔ 2026_N09b) est gardé et
      affiché comme avant ;
  MU2 le nom ne voyage pas changé : `progression` dans le format d'échange (empreinte des
      référentiels figés identique) ; l'import le range `objectifs_mer` ;
  MU3 le mode commande : case « traité en MER » seulement en mode `objectifs_mer`, sinon
      les cases sont ignorées (rien ne sort des documents, aucune règle OM4) ; cartes
      ignorées en mode `aucune` ou `objectifs_mer` ; rien n'est effacé ;
  MU4 changer de mode : ce qui sera ignoré est annoncé (avant et après) ; « cartes » au
      modèle Fiches pose l'option cartes ; les documents compilés deviennent périmés ;
  MU5 `objectifs_mer` sans référentiel de MER ; modèle Fiches seulement ; avertissements
      non bloquants à la validation ;
  FIN plus de création de référentiel de type « mer » (interne, externe) ni de séquence Mnn
      dans l'interface ; les anciens restent lisibles ;
  AN  annulation explicite d'un référentiel (en cours, validé, verrouillé ; jamais utilisé),
      sans rien effacer.
"""
from __future__ import annotations

import json
import sqlite3

import pytest

from services import mise_en_route_referentiel as mer
from services import objectifs_mer as om


def _ins(c, table, **v):
    c.execute(f"INSERT INTO {table} ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",
              tuple(v.values()))


def _conn(app):
    c = sqlite3.connect(app.json_store.db_path)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def _ref(c, rid, niveau="N11", etat="en_cours", gabarit="sixieme", source="interne",
         type_ref="principal", mode="", mer_ref="", cartes=0):
    _ins(c, "referentiel_niveaux", id=rid, niveau=niveau, version=rid, etat=etat,
         source=source, type_ref=type_ref, gabarit_documents=gabarit, mise_en_route=mode,
         mer_referentiel=mer_ref, cartes_automatisme=cartes)


@pytest.fixture
def base(app):
    """N11/A1 : partie 1 (Cours 01, objectifs 02, 03) ; fiche de cours, test court et
    exercice MR de A1-02 ; une carte rattachée à A1-03 ; référentiels : équipe (mode
    objectifs_mer), Leitner (cartes, option posée), sans mode, figé d'avant (lien MER)."""
    c = _conn(app)
    mer.migrer(c)
    om.migrer(c)
    _ins(c, "sequences_du_cycle", id="sc_a1", cycle_code="C04", code="A1", numero=11,
         nom="Nombres relatifs")
    _ins(c, "sequences_par_niveau", id="sn_a1", niveau="N11", sequence_code="A1")
    _ins(c, "sequence_parties", id="pt1", sequence_par_niveau_id="sn_a1", numero=1)
    for code in ("01", "02", "03"):
        _ins(c, "objectifs", id=f"ob{code}", partie_id="pt1", code=code,
             nom=f"Objectif A1-{code}")
    _ref(c, "2027_N11", mode="objectifs_mer")
    _ref(c, "2027_N11L", mode="cartes", cartes=1)
    _ref(c, "2027_N11S")
    _ref(c, "2026_N11", etat="verrouille", mode="progression", mer_ref="2026_N11b")
    _ref(c, "2026_N11b", etat="valide", type_ref="mer")
    c.commit()
    yield c
    c.close()


def _cocher_brut(c, rid, oid="ob02"):
    c.execute("INSERT INTO referentiel_objectifs_mer (referentiel_id, objectif_id, seq_code, "
              "objectif_code) VALUES (?, ?, 'A1', '02')", (rid, oid))


# ── MU1 ───────────────────────────────────────────────────────────────────

def test_mu1_progression_devient_objectifs_mer_et_le_lien_d_avant_est_garde(base):
    faits = mer.migrer(base)
    assert any("objectifs_mer" in f for f in faits)
    r = base.execute("SELECT mise_en_route, mer_referentiel FROM referentiel_niveaux WHERE "
                     "id = '2026_N11'").fetchone()
    assert tuple(r) == ("objectifs_mer", "2026_N11b")
    assert mer.migrer(base) == []                                   # idempotente


def test_mu1_libelle_d_un_referentiel_d_avant_inchange(base):
    mer.migrer(base)
    assert mer.lire(base, "2026_N11")["libelle"] == "progression de mise en route (2026_N11b)"
    assert mer.lire(base, "2027_N11")["libelle"] == "objectifs traités en MER"


def test_mu1_trois_modes_et_progression_lu_comme_objectifs_mer(base):
    assert mer.MODES == ("aucune", "cartes", "objectifs_mer")
    assert mer.valider(base, "2027_N11S", "progression", "")[0] == "objectifs_mer"
    with pytest.raises(mer.MiseEnRouteErreur):
        mer.valider(base, "2027_N11S", "rituels", "")


# ── MU2 ───────────────────────────────────────────────────────────────────

def test_mu2_le_format_d_echange_garde_le_nom_progression(base):
    mer.migrer(base)
    assert mer.pour_echange(base, "2026_N11") == {"mode": "progression", "mer": "2026_N11b"}
    assert mer.pour_echange(base, "2027_N11") == {"mode": "progression"}
    assert mer.pour_echange(base, "2027_N11L") == {"mode": "cartes"}
    assert mer.pour_echange(base, "2027_N11S") is None


def test_mu2_l_import_range_progression_en_objectifs_mer():
    assert mer.normaliser_mode("progression") == "objectifs_mer"
    assert mer.normaliser_mode("") == ""
    from pathlib import Path
    src = (Path(__file__).resolve().parent.parent / "services" / "import_publication.py"
           ).read_text(encoding="utf-8")
    assert "_mer.normaliser_mode(mer.get(\"mode\")" in src


# ── MU3 ───────────────────────────────────────────────────────────────────

def test_mu3_cases_cochees_ignorees_hors_du_mode_objectifs_mer(base):
    from services.filtrage_mer import objectifs_exclus
    _cocher_brut(base, "2027_N11")
    _cocher_brut(base, "2027_N11L")
    assert objectifs_exclus(base, "2027_N11") == {"ob02"}
    assert objectifs_exclus(base, "2027_N11L") == frozenset()       # ignorées, gardées
    assert om.objectifs_traites_en_mer(base, "2027_N11L") == []
    assert len(om.objectifs_traites_en_mer(base, "2027_N11L", meme_ignores=True)) == 1
    assert om.raisons_validation(base, "2027_N11L") == []           # pas de règle OM4


def test_mu3_la_case_n_existe_qu_en_mode_objectifs_mer(base):
    assert om.eligibilite_referentiel(base, "2027_N11")[0] is True
    ok, raison = om.eligibilite_referentiel(base, "2027_N11L")
    assert not ok and "cartes d'automatisme" in raison
    with pytest.raises(om.ObjectifMerErreur) as e:
        om.definir_traite_en_mer(base, "2027_N11S", "ob02", True)
    assert e.value.code == "non_eligible"


def test_mu3_cartes_ignorees_en_mode_aucune_ou_objectifs_mer(base):
    from services.fiches_cycle4 import option_cartes
    assert option_cartes(base, "2027_N11L") is True
    base.execute("UPDATE referentiel_niveaux SET cartes_automatisme = 1 WHERE id = '2027_N11'")
    assert option_cartes(base, "2027_N11") is False                 # option gardée, ignorée
    base.execute("UPDATE referentiel_niveaux SET mise_en_route = 'aucune' WHERE id = '2027_N11'")
    assert option_cartes(base, "2027_N11") is False
    base.execute("UPDATE referentiel_niveaux SET mise_en_route = '' WHERE id = '2027_N11'")
    assert option_cartes(base, "2027_N11") is True                  # non renseigné : comme avant


def test_mu3_pas_de_cible_de_cartes_quand_elles_sont_ignorees(base):
    from services.referentiel_documents_compilation import TYPES_CARTES_FM7, lister_cibles_document
    base.execute("UPDATE referentiel_niveaux SET cartes_automatisme = 1 WHERE id = '2027_N11'")
    for t in TYPES_CARTES_FM7:
        assert lister_cibles_document(base, "doc", "2027_N11", t) == []


def test_mu3_un_objectif_en_mer_d_un_referentiel_ignore_n_est_pas_requis(base):
    _cocher_brut(base, "2027_N11L")
    assert om.referentiels_traitant(base, "ob02") == []
    _cocher_brut(base, "2027_N11")
    assert [r["id"] for r in om.referentiels_traitant(base, "ob02")] == ["2027_N11"]


# ── MU4 ───────────────────────────────────────────────────────────────────

def test_mu4_changer_de_mode_annonce_ce_qui_sera_ignore(base):
    _cocher_brut(base, "2027_N11")
    c = mer.consequences(base, "2027_N11", "cartes")
    assert c["objectifs_coches"] == 1
    assert any("ignoré" in x and "traité en MER" in x for x in c["ignores"])
    assert mer.consequences(base, "2027_N11", "objectifs_mer")["ignores"] == []


def test_mu4_poser_renvoie_les_avertissements_sans_rien_effacer(base):
    _cocher_brut(base, "2027_N11")
    m = mer.poser(base, "2027_N11", "aucune")
    assert m["mode"] == "aucune" and m["avertissements"]
    assert base.execute("SELECT COUNT(*) FROM referentiel_objectifs_mer WHERE referentiel_id "
                        "= '2027_N11'").fetchone()[0] == 1          # case gardée
    m = mer.poser(base, "2027_N11", "objectifs_mer")
    assert m["avertissements"] == []


def test_mu4_mode_cartes_au_modele_fiches_pose_l_option_cartes(base):
    m = mer.poser(base, "2027_N11S", "cartes")
    assert m["option_cartes_posee"] is True
    assert base.execute("SELECT cartes_automatisme FROM referentiel_niveaux WHERE id = "
                        "'2027_N11S'").fetchone()[0] == 1


def test_mu4_changer_de_mode_perime_les_documents(base):
    assert om.date_maj(base, "2027_N11S") is None
    mer.poser(base, "2027_N11S", "aucune")
    assert om.date_maj(base, "2027_N11S") is not None


def test_mu4_route_consequences(app, base, client):
    _cocher_brut(base, "2027_N11")
    base.commit()
    r = client.get("/api/referentiels/2027_N11/mise-en-route/consequences?mode=aucune")
    assert r.status_code == 200 and r.get_json()["objectifs_coches"] == 1


# ── MU5 ───────────────────────────────────────────────────────────────────

def test_mu5_objectifs_mer_sans_referentiel_de_mer(base):
    assert mer.valider(base, "2027_N11S", "objectifs_mer", "") == ("objectifs_mer", "")
    with pytest.raises(mer.MiseEnRouteErreur) as e:
        mer.valider(base, "2027_N11S", "objectifs_mer", "2026_N11b")
    assert "plus de référentiel de mise en route séparé" in str(e.value)


def test_mu5_objectifs_mer_au_modele_fiches_seulement(base):
    _ref(base, "2027_N11C", gabarit="cycle4")
    with pytest.raises(mer.MiseEnRouteErreur):
        mer.poser(base, "2027_N11C", "objectifs_mer")
    assert mer.poser(base, "2027_N11C", "cartes")["mode"] == "cartes"


def test_mu5_avertissements_non_bloquants_a_la_validation(base):
    from services.referentiel_validation import evaluer_eligibilite_validation
    e = evaluer_eligibilite_validation(base, "2027_N11")
    assert any("aucun objectif coché" in a for a in e["avertissements"])
    _cocher_brut(base, "2027_N11L")
    e = evaluer_eligibilite_validation(base, "2027_N11L")
    assert any("ignoré" in a for a in e["avertissements"])
    assert not any("traité en MER" in r for r in e["raisons"])


def test_mu5_la_raison_d18e_n_existe_plus(base):
    _cocher_brut(base, "2027_N11S")
    assert mer.raison_objectifs_mer(base, "2027_N11S") == ""


# ── FIN du modèle à deux référentiels ────────────────────────────────────

def test_fin_plus_de_creation_de_referentiel_de_mises_en_route(client):
    r = client.post("/api/referentiels/coquille", json={"niveau": "N09", "type_ref": "mer",
                                                        "gabarit": "sixieme"})
    assert r.status_code == 400 and r.get_json()["code"] == "modele_unique"
    r = client.post("/api/referentiels-principaux-externes",
                    json={"niveau": "N09", "annee": "2026-2027", "type_ref": "mer"})
    assert r.status_code == 400
    assert "Plus de référentiel de mises en route" in json.dumps(r.get_json(),
                                                                 ensure_ascii=False)


def test_fin_creation_principal_objectifs_mer_sans_mer(client):
    r = client.post("/api/referentiels/coquille", json={
        "niveau": "N09", "gabarit": "sixieme", "mise_en_route": "objectifs_mer"})
    assert r.status_code == 201, r.get_json()
    ref = r.get_json()["ref"]
    assert ref["mise_en_route"] == "objectifs_mer" and ref["mer_referentiel"] == ""
    assert ref["cartes_automatisme"] is False


def test_fin_creation_mode_cartes_pose_l_option_et_exclut_les_autres(client):
    r = client.post("/api/referentiels/coquille", json={
        "niveau": "N11", "gabarit": "sixieme", "mise_en_route": "cartes"})
    assert r.status_code == 201 and r.get_json()["ref"]["cartes_automatisme"] is True
    r = client.post("/api/referentiels/coquille", json={
        "niveau": "N11", "gabarit": "sixieme", "mise_en_route": "objectifs_mer",
        "cartes_automatisme": True})
    assert r.status_code == 400 and "s'excluent" in r.get_json()["error"]
    r = client.post("/api/referentiels/coquille", json={
        "niveau": "N11", "gabarit": "cycle4", "mise_en_route": "objectifs_mer"})
    assert r.status_code == 400


def test_fin_plus_de_sequence_mnn_creee_dans_l_interface(app):
    from services import sequences_du_cycle as sdc
    c = _conn(app)
    try:
        if c.execute("SELECT 1 FROM cycles WHERE code = 'C03'").fetchone() is None:
            _ins(c, "cycles", code="C03", nom="Cycle 3")
        with pytest.raises(sdc.SequenceErreur) as e:
            sdc.creer_sequence(c, "C03", "M08", 208, "Mise en route 8")
        assert e.value.code == "code_mer"
    finally:
        c.close()


def test_fin_les_anciens_referentiels_de_mer_restent_lisibles(base):
    assert mer.referentiels_mer(base, "N11")[0]["id"] == "2026_N11b"
    assert mer.editeur(base, "2026_N11")["modifiable"] is False


# ── Annulation ───────────────────────────────────────────────────────────

@pytest.mark.parametrize("etat", ["en_cours", "valide", "verrouille"])
def test_an_annuler_sans_rien_effacer(base, etat):
    from services import referentiels as svc
    base.execute("UPDATE referentiel_niveaux SET etat = ? WHERE id = '2027_N11S'", (etat,))
    _cocher_brut(base, "2027_N11S")
    res = svc.annuler(base, "2027_N11S")
    assert res == {"id": "2027_N11S", "etat_avant": etat, "etat": "annule"}
    assert base.execute("SELECT COUNT(*) FROM referentiel_objectifs_mer WHERE referentiel_id "
                        "= '2027_N11S'").fetchone()[0] == 1


@pytest.mark.parametrize("etat", ["utilise", "annule"])
def test_an_jamais_un_referentiel_utilise_ni_deja_annule(base, etat):
    from services import referentiels as svc
    base.execute("UPDATE referentiel_niveaux SET etat = ? WHERE id = '2027_N11S'", (etat,))
    with pytest.raises(ValueError):
        svc.annuler(base, "2027_N11S")


def test_an_route_annuler(app, base, client):
    r = client.post("/api/referentiels/2026_N11b/annuler")
    assert r.status_code == 200 and r.get_json()["etat"] == "annule"
    assert client.post("/api/referentiels/2026_N11b/annuler").status_code == 409
    assert client.post("/api/referentiels/inconnu/annuler").status_code == 404


def test_an_boutons_annuler_dans_l_interface():
    from pathlib import Path
    racine = Path(__file__).resolve().parent.parent
    html = (racine / "templates" / "index.html").read_text(encoding="utf-8")
    assert 'id="atl-ref-btn-annuler"' in html
    assert "rpeAnnuler(" in (racine / "static" / "referentiel_pe.js").read_text(encoding="utf-8")
    assert 'value="mer"' not in html[html.index('id="atl-ref-type"'):
                                     html.index('id="atl-ref-type"') + 400]
