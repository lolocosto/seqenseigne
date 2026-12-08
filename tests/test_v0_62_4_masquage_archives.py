"""tests/test_v0_62_4_masquage_archives.py — v0.62.4

Demande de Laurent (8 décembre, 14 h 25) : « avoir la possibilité dans les préférences de
demander à ce que tout ce qui est archivé soit masqué (dans les ateliers atomiques, les
ateliers d'assemblage, etc.) ».

Invariants protégés (le nom de chaque test dit pourquoi) :
  MA1 archivé = séquence `Xnn` et ce qu'elle porte (atomes, évaluations à séquence
      majoritaire `Xnn`), référentiel annulé ; les référentiels figés restent ;
  MA2 préférence désactivée par défaut : réponses identiques octet pour octet tant que
      Laurent ne la coche pas ;
  MA3 bascule de session : les archives reviennent sans toucher la préférence, jusqu'au
      redémarrage (état gardé sur l'application, jamais écrit) ;
  MA4 un seul filtre côté serveur (registre des routes de liste) : aucun `X…` dans les
      listes de chaque atelier quand la préférence est cochée, en-tête indicateur ;
      chaque route du registre existe ; le rendu par lot écarte aussi les archives ;
  MA5 demande explicite (`sequence=Xnn`, lien direct vers un élément) jamais filtrée ;
  MA6 les écritures (POST…) et les routes hors registre ne sont pas touchées.
"""
from __future__ import annotations

import json
import sqlite3

import pytest

from services import masquage_archives as ma


def _ins(c, table, **v):
    c.execute(f"INSERT INTO {table} ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",
              tuple(v.values()))


@pytest.fixture
def base(app):
    """N10 : une séquence vivante S01 et une archive X01 avec un atome de chaque type,
    deux évaluations (l'une sur S01, l'autre sur X01), un référentiel annulé et un figé."""
    c = sqlite3.connect(app.json_store.db_path)
    c.execute("PRAGMA foreign_keys = OFF")
    if not c.execute("SELECT 1 FROM sequences_du_cycle WHERE cycle_code = 'C04' AND "
                     "code = 'S01'").fetchone():
        _ins(c, "sequences_du_cycle", id="sc_s01", cycle_code="C04", code="S01", numero=1,
             nom="Représentations d'un nombre")
    _ins(c, "sequences_du_cycle", id="sc_x01", cycle_code="C04", code="X01", numero=101,
         nom="Représentations d'un nombre (archive)")
    for sn, code in (("sn_s01", "S01"), ("sn_x01", "X01")):
        _ins(c, "sequences_par_niveau", id=sn, niveau="N10", sequence_code=code)
    for seq in ("S01", "X01"):
        s = seq.lower()
        _ins(c, "exercices", id=f"ex_{s}", serie="fondamental", serie_code="F", num=1,
             titre=f"Exercice {seq}", niveau="N10", sequence=seq)
        _ins(c, "notions", id=f"no_{s}", titre=f"Notion {seq}", niveau="N10", sequence=seq,
             num_connaissance="01")
        _ins(c, "methodes", id=f"me_{s}", titre=f"Méthode {seq}", niveau="N10", sequence=seq,
             num_methode=1)
        _ins(c, "fiches_resume", id=f"fi_{s}", titre=f"Fiche {seq}", niveau="N10",
             sequence=seq, num_fiche=1)
        _ins(c, "cartes_automatisme", id=f"ca_{s}", niveau="N10", sequence=seq, num=1,
             titre=f"Carte {seq}", recto="r", verso="v")
        _ins(c, "evaluations", id=f"ev_{s}", niveau="N10", numero=1 if seq == "S01" else 2,
             ordre=1, titre=f"Évaluation {seq}", mode_notation="note",
             mtime="2026-12-08 00:00:00")
        _ins(c, "evaluation_exercices", evaluation_id=f"ev_{s}", exercice_id=f"ex_{s}", ordre=1)
    _ins(c, "referentiel_niveaux", id="2025_N10", niveau="N10", version="2025", etat="annule")
    _ins(c, "referentiel_niveaux", id="N10_v2021", niveau="N10", version="2021",
         etat="verrouille")
    c.commit()
    c.close()
    return app


LISTES = [
    "/api/exercices?niveau=N10",
    "/api/notions?niveau=N10",
    "/api/methodes?niveau=N10",
    "/api/fiches-resume?niveau=N10",
    "/api/cartes?niveau=N10",
    "/api/evaluations?niveau=N10",
    "/api/evaluations/niveau/N10/exos-disponibles",
    "/api/v2/sequences-par-niveau?niveau=N10",
    "/api/cycles/C04/sequences",
    "/api/cycles/C04/sequences/detail",
    "/api/referentiels?niveau=N10",
    "/api/recherche",
    "/api/encarts?niveau=N10",
    "/api/objectifs-atelier?niveau=N10",
    "/api/v2/livret-sequence/N10/cartes-mentales",
    "/api/cartes/objectifs-disponibles?niveau=N10",
]


def _texte_archive(t: str) -> bool:
    return any(m in t for m in ('"X01"', "Évaluation X01", '"annule"'))


def _cocher(client, **v):
    r = client.put("/api/masquage-archives", json=v)
    assert r.status_code == 200
    return r.get_json()


# ── MA1 ─────────────────────────────────────────────────────────────────────

def test_ma1_ce_qui_est_archive():
    assert ma.est_sequence_archivee("X01") and ma.est_sequence_archivee("X27")
    assert not ma.est_sequence_archivee("S01")
    assert not ma.est_sequence_archivee("A1")
    assert not ma.est_sequence_archivee("M03")          # mises en route : vivantes
    assert ma.est_referentiel_archive({"etat": "annule"})
    for etat in ("en_cours", "valide", "verrouille", "utilise"):   # figés : restent
        assert not ma.est_referentiel_archive({"etat": etat})


# ── MA2 ─────────────────────────────────────────────────────────────────────

def test_ma2_preference_desactivee_par_defaut(base):
    assert ma.etat(base) == {"preference": False, "affiche_session": False, "actif": False}
    assert base.test_client().get("/api/masquage-archives").get_json()["preference"] is False


def test_ma2_preference_off_les_listes_sont_identiques_octet_pour_octet(base):
    """Tant que Laurent ne coche pas la case, rien ne change : même corps, pas d'en-tête."""
    cl = base.test_client()
    avant = {u: cl.get(u) for u in LISTES}
    for u, r in avant.items():
        assert r.status_code == 200, u
        assert ma.ENTETE not in r.headers, u
    # Les archives sont bien là (sinon le test ne prouverait rien).
    assert _texte_archive(avant["/api/exercices?niveau=N10"].get_data(as_text=True))
    assert _texte_archive(avant["/api/referentiels?niveau=N10"].get_data(as_text=True))
    # Cocher puis décocher : de nouveau identiques.
    _cocher(cl, preference=True)
    _cocher(cl, preference=False)
    for u in LISTES:
        assert cl.get(u).get_data() == avant[u].get_data(), u


def test_ma2_preference_enregistree_dans_la_configuration(base):
    _cocher(base.test_client(), preference=True)
    cfg = json.loads((base.json_store.data_dir / "configuration.json").read_text("utf-8"))
    assert cfg["masquer_archives"] is True


# ── MA4 ─────────────────────────────────────────────────────────────────────

def test_ma4_preference_on_aucun_x_dans_les_listes_de_chaque_atelier(base):
    cl = base.test_client()
    _cocher(cl, preference=True)
    for u in LISTES:
        r = cl.get(u)
        assert r.status_code == 200, u
        assert not _texte_archive(r.get_data(as_text=True)), u
        assert ma.ENTETE in r.headers, u                       # indicateur côté serveur


def test_ma4_ce_qui_n_est_pas_archive_reste(base):
    cl = base.test_client()
    _cocher(cl, preference=True)
    assert [x["sequence"] for x in cl.get("/api/exercices?niveau=N10").get_json()] == ["S01"]
    assert [e["titre"] for e in cl.get("/api/evaluations?niveau=N10").get_json()["evaluations"]] \
        == ["Évaluation S01"]
    refs = cl.get("/api/referentiels?niveau=N10").get_json()["referentiels"]
    assert [r["id"] for r in refs] == ["N10_v2021"]             # le figé reste
    codes = [s["code"] for s in cl.get("/api/cycles/C04/sequences").get_json()["sequences"]]
    assert "S01" in codes and "X01" not in codes
    rech = cl.get("/api/recherche").get_json()
    assert rech["total"] == sum(len(v) for k, v in rech.items() if k != "total")
    assert all(a["sequence"] != "X01" for k, v in rech.items() if k != "total" for a in v)


def test_ma4_l_entete_compte_les_elements_masques(base):
    cl = base.test_client()
    _cocher(cl, preference=True)
    assert cl.get("/api/exercices?niveau=N10").headers[ma.ENTETE] == "1"
    assert cl.get("/api/cycles/C04/sequences").headers[ma.ENTETE] == "1"


def test_ma4_chaque_route_du_registre_existe(base):
    """Un endpoint renommé sortirait du filtre sans bruit : on le vérifie ici."""
    connus = {r.endpoint for r in base.url_map.iter_rules()}
    assert set(ma.REGLES) <= connus, set(ma.REGLES) - connus


def test_ma4_un_seul_filtre_installe_au_demarrage(base):
    noms = [f.__name__ for f in base.after_request_funcs.get(None, [])]
    assert noms.count("_masquer_archives") == 1


def test_ma4_rendu_par_lot_ecarte_les_archives(base):
    cl = base.test_client()
    off = cl.get("/api/admin/compilation-atomes/preview?niveau=N10").get_json()["total"]
    _cocher(cl, preference=True)
    on = cl.get("/api/admin/compilation-atomes/preview?niveau=N10").get_json()["total"]
    assert on < off
    explicite = cl.get("/api/admin/compilation-atomes/preview?niveau=N10&sequence=X01")
    assert explicite.get_json()["total"] > 0                   # MA5


def test_ma4_filtre_du_rendu_par_lot():
    from services.compilation_batch import Atome, Filtre
    a = Atome(type="exercice", id="e", niveau="N10", sequence="X01", identifiant="", titre="")
    assert Filtre().correspond(a)
    assert not Filtre(masquer_archives=True).correspond(a)
    assert Filtre(sequence="X01", masquer_archives=True).correspond(a)


# ── MA3 ─────────────────────────────────────────────────────────────────────

def test_ma3_bascule_de_session_sans_toucher_la_preference(base):
    cl = base.test_client()
    _cocher(cl, preference=True)
    et = _cocher(cl, affiche_session=True)
    assert et == {"preference": True, "affiche_session": True, "actif": False}
    assert _texte_archive(cl.get("/api/exercices?niveau=N10").get_data(as_text=True))
    cfg = json.loads((base.json_store.data_dir / "configuration.json").read_text("utf-8"))
    assert cfg["masquer_archives"] is True                     # préférence intacte
    assert _cocher(cl, affiche_session=False)["actif"] is True
    assert not _texte_archive(cl.get("/api/exercices?niveau=N10").get_data(as_text=True))


def test_ma3_la_bascule_ne_survit_pas_au_redemarrage(base, data_dir):
    _cocher(base.test_client(), preference=True, affiche_session=True)
    from app import create_app
    neuve = create_app(data_dir)
    assert ma.etat(neuve) == {"preference": True, "affiche_session": False, "actif": True}


def test_ma3_cocher_la_case_remasque_tout_de_suite(base):
    cl = base.test_client()
    _cocher(cl, preference=True, affiche_session=True)
    _cocher(cl, preference=False)
    assert _cocher(cl, preference=True)["actif"] is True


def test_ma3_valeurs_non_booleennes_refusees(base):
    r = base.test_client().put("/api/masquage-archives", json={"preference": "oui"})
    assert r.status_code == 400


# ── MA5 ─────────────────────────────────────────────────────────────────────

def test_ma5_une_demande_explicite_n_est_pas_filtree(base):
    cl = base.test_client()
    _cocher(cl, preference=True)
    r = cl.get("/api/exercices?niveau=N10&sequence=X01")
    assert [x["id"] for x in r.get_json()] == ["ex_x01"]
    assert ma.ENTETE not in r.headers


def test_ma5_le_lien_direct_vers_un_element_archive_marche(base):
    cl = base.test_client()
    _cocher(cl, preference=True)
    assert cl.get("/api/exercices/ex_x01").status_code == 200
    assert cl.get("/api/evaluations/ev_x01").status_code == 200


# ── MA6 ─────────────────────────────────────────────────────────────────────

def test_ma6_routes_hors_registre_inchangees(base):
    cl = base.test_client()
    avant = cl.get("/api/sequences").get_data()
    _cocher(cl, preference=True)
    r = cl.get("/api/sequences")
    assert r.get_data() == avant and ma.ENTETE not in r.headers
