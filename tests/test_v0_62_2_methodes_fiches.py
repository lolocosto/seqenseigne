"""tests/test_v0_62_2_methodes_fiches.py — v0.62.2

« Méthode = objectif » (décision de Laurent du 6 décembre, 16 h 49) : la fiche de cours de
l'objectif est sa méthode ; les livrets « Notions et méthodes » des référentiels 2027-2028 et
suivants lisent les fiches de cours ; les anciens référentiels et leurs PDF figés ne changent
pas (`services/methodes_fiches.py`, `outils/methodes_vers_fiches.py`).

Invariants protégés :
  MF1 la fusion vaut pour 2027-2028 et suivants, jamais pour un référentiel d'avant ;
  MF2 la correspondance livrée se résout entièrement (codes d'archive) ;
  MF3 une méthode citée par plusieurs objectifs est à trancher, sauf citation « principale » ;
      une méthode jamais citée est signalée ;
  MF4 reprise sans perte : aucune fiche existante modifiée, aucune méthode touchée, fiche
      créée seulement pour un objectif qui n'en a pas ; idempotente ; l'essai à blanc
      n'écrit rien (pas même la table) ;
  MF5 livret de cours et livret de séquence : fiches de cours à la place des méthodes pour
      un référentiel 2027+, inchangés sinon ;
  MF6 l'atelier Objectif montre les méthodes reprises.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from services import methodes_fiches as mf

APPLI = Path(__file__).resolve().parent.parent


def _ins(c, table, **v):
    c.execute(f"INSERT INTO {table} ({', '.join(v)}) VALUES ({', '.join('?' * len(v))})",
              tuple(v.values()))


@pytest.fixture
def base(app):
    """N11 : archive X03 (méthodes M1, M2, M3) ; séquence A1 de 2027 : objectifs 02 (avec
    fiche), 03 (sans fiche), 04 (avec fiche) ; référentiels 2025_N11 (Notions et méthodes,
    figé) et 2027_N11C (Notions et méthodes, 2027)."""
    c = sqlite3.connect(app.json_store.db_path)
    c.row_factory = sqlite3.Row
    from tests.test_v0_52_1_gabarits_documents import SQL_PAQUET
    c.executescript(SQL_PAQUET)
    c.execute("INSERT OR IGNORE INTO themes (id, cycle_code, code, nom, code_couleur) "
              "VALUES ('th_mf', 'C04', 'Z', 'Nombres', 'nombres')")
    th = "th_mf"
    for code, num in (("A1", 11), ("X03", 103)):
        _ins(c, "sequences_du_cycle", id=f"sc_{code}", cycle_code="C04", code=code,
             numero=num, nom=f"Séquence {code}", theme_id=th)
        _ins(c, "sequences_par_niveau", id=f"sn_{code}", niveau="N11", sequence_code=code)
    _ins(c, "sequence_parties", id="ptA", sequence_par_niveau_id="sn_A1", numero=1)
    _ins(c, "sequence_parties", id="ptX", sequence_par_niveau_id="sn_X03", numero=1)
    for code in ("01", "02", "03", "04"):
        _ins(c, "objectifs", id=f"ob{code}", partie_id="ptA", code=code,
             nom=f"Objectif A1-{code}")
    for n in (1, 2, 3):
        _ins(c, "methodes", id=f"me{n}", niveau="N11", sequence="X03", num_methode=n,
             titre=f"Méthode {n}", corps=f"Corps de la méthode {n}", fichier="")
        _ins(c, "objectifs", id=f"obx{n}", partie_id="ptX", code=f"0{n + 1}",
             nom=f"Ancien {n}", methode_id=f"me{n}")
    from services import fiches_resume as fr
    fr.creer_fiche(c, objectif_id="ob02", titre="Fiche A1-02",
                   sections=[{"titre": "Méthode", "items": ["déjà rédigée"]}])
    fr.creer_fiche(c, objectif_id="ob04", titre="Fiche A1-04",
                   sections=[{"titre": "Règle", "items": ["texte"]}])
    for rid, ver in (("2025_N11", "2025"), ("2027_N11C", "2027")):
        _ins(c, "referentiel_niveaux", id=rid, niveau="N11", version=ver, etat="en_cours",
             source="interne", type_ref="principal", gabarit_documents="cycle4")
    c.commit()
    yield c
    c.close()


def _corr(*citations):
    """{"niveaux": {"N11": [objectifs]}} ; citations = (objectif, [(num, principale)])."""
    objs = []
    for code, meths in citations:
        objs.append({"sequence": "A1", "objectif": code, "intitule": f"Objectif A1-{code}",
                     "methodes": [{"code_inventaire": f"N11/A1/M{n}", "niveau": "N11",
                                   "archive": "X03", "num": n, **({"principale": True}
                                                                  if p else {})}
                                  for n, p in meths]})
    return {"version": 1, "niveaux": {"N11": objs}}


def _etat(c):
    return {t: [tuple(r) for r in c.execute(f"SELECT * FROM {t} ORDER BY 1")]
            for t in ("methodes", "fiches_resume", "atome_sections", "atome_section_items",
                      "objectifs")}


# ── MF1 ────────────────────────────────────────────────────────────────────

def test_mf1_la_fusion_vaut_pour_2027_2028_et_suivants_seulement(base):
    assert mf.fusion(base, "2027_N11C") and not mf.fusion(base, "2025_N11")
    assert not mf.fusion(base, None) and not mf.fusion(base, "inconnu")
    _ins(base, "referentiel_niveaux", id="X2028", niveau="N11", version="", annee="2028-2029",
         etat="en_cours", source="externe", type_ref="principal")
    assert mf.fusion(base, "X2028")


# ── MF2 ────────────────────────────────────────────────────────────────────

def test_mf2_la_correspondance_livree_est_lisible_et_en_codes_d_archive():
    corr = mf.charger_correspondance()
    assert set(corr["niveaux"]) == {"N10", "N11", "N12"}
    meths = [m for objs in corr["niveaux"].values() for o in objs for m in o["methodes"]]
    assert len(meths) > 100
    assert all(m["archive"].startswith("X") and int(m["num"]) >= 1 for m in meths)


# ── MF3, MF4 ───────────────────────────────────────────────────────────────

def test_mf3_methode_citee_par_plusieurs_objectifs_a_trancher_et_methode_sans_objectif(base):
    p = mf.plan(base, _corr(("02", [(1, False)]), ("03", [(2, False)]), ("04", [(2, False)])))
    assert [(r["methode"], r["objectif"]) for r in p["reprises"]] == [("N11/X03/M1",
                                                                      "N11/A1-02")]
    assert p["a_trancher"] == [{"methode": "N11/X03/M2", "titre": "Méthode 2",
                                "objectifs": ["N11/A1-03", "N11/A1-04"]}]
    assert [m["methode"] for m in p["sans_objectif"]] == ["N11/X03/M3"]


def test_mf3_une_citation_principale_tranche(base):
    p = mf.plan(base, _corr(("03", [(2, False)]), ("04", [(2, True)])))
    assert [(r["methode"], r["objectif"]) for r in p["reprises"]] == [("N11/X03/M2",
                                                                      "N11/A1-04")]
    assert p["a_trancher"] == []


def test_mf3_objectif_ou_methode_introuvable_signale(base):
    corr = _corr(("02", [(9, False)]))
    corr["niveaux"]["N11"].append({"sequence": "A1", "objectif": "99", "methodes": [
        {"niveau": "N11", "archive": "X03", "num": 1}]})
    p = mf.plan(base, corr)
    assert len(p["introuvables"]) == 2 and p["reprises"] == []


def test_mf4_essai_a_blanc_n_ecrit_rien_pas_meme_la_table(base):
    base.execute(f"DROP TABLE IF EXISTS {mf.TABLE}")
    base.commit()
    avant = _etat(base)
    mf.plan(base, _corr(("02", [(1, False)]), ("03", [(2, False)])))
    assert _etat(base) == avant
    assert mf.TABLE not in {r[0] for r in base.execute("SELECT name FROM sqlite_master")}


def test_mf4_reprise_sans_perte_fiche_existante_intacte_fiche_creee_si_absente(base):
    corr = _corr(("02", [(1, False)]), ("03", [(2, False), (3, False)]))
    avant = _etat(base)
    p = mf.appliquer(base, corr)
    assert p["ecrites"] == 3
    actions = {(r["objectif"], r["methode"]): r["action"] for r in p["reprises"]}
    assert actions[("N11/A1-02", "N11/X03/M1")] == "deja_dans_la_fiche"
    assert actions[("N11/A1-03", "N11/X03/M2")] == "fiche_creee"
    apres = _etat(base)
    assert apres["methodes"] == avant["methodes"]                  # méthodes intactes
    assert apres["objectifs"] == avant["objectifs"]                # liens methode_id intacts
    fiches = {r[2]: r for r in apres["fiches_resume"]}
    assert {r[2] for r in avant["fiches_resume"]} == {"ob02", "ob04"}
    for oid in ("ob02", "ob04"):                                   # fiches existantes intactes
        assert fiches[oid] in avant["fiches_resume"]
    from services.fiches_resume import lire_fiche
    f3 = lire_fiche(base, fiches["ob03"][0])
    assert f3["etat_code"] == "en_cours" and f3["titre"] == "Objectif A1-03"
    assert [s["items"] for s in f3["sections"]] == [["Corps de la méthode 2"],
                                                    ["Corps de la méthode 3"]]
    # idempotente
    p2 = mf.appliquer(base, corr)
    assert p2["ecrites"] == 0 and all(r["deja"] for r in p2["reprises"])
    assert _etat(base) == apres


def test_mf4_outil_essai_a_blanc_puis_apply_avec_sauvegarde(base, tmp_path):
    from outils import methodes_vers_fiches as outil
    db = Path(base.execute("PRAGMA database_list").fetchone()[2])
    fichier = tmp_path / "corr.json"
    fichier.write_text(json.dumps(_corr(("02", [(1, False)]))), encoding="utf-8")
    base.execute(f"DROP TABLE IF EXISTS {mf.TABLE}")
    base.commit()
    assert outil.main(["--db", str(db), "--correspondance", str(fichier)]) == 0
    assert mf.TABLE not in {r[0] for r in base.execute("SELECT name FROM sqlite_master")}
    assert outil.main(["--db", str(db), "--correspondance", str(fichier), "--apply",
                       "--yes"]) == 0
    assert list((db.parent / "sauvegardes").glob("avant_methodes_fiches_*.db"))
    assert base.execute(f"SELECT COUNT(*) FROM {mf.TABLE}").fetchone()[0] == 1


# ── MF5 ────────────────────────────────────────────────────────────────────

def test_mf5_livrets_notions_methodes_2027_lisent_les_fiches_les_anciens_les_methodes(base):
    from services import orchestrateur_compilation as orch
    base.execute("UPDATE methodes SET sequence='A1' WHERE id='me1'")   # une méthode en A1
    base.commit()

    def tex(typ, rid):
        return orch.REGISTRE[typ](base, {"niveau": "N11", "sequence": "A1",
                                         "referentiel_id": rid}, {}, [], ["booktabs"])
    for typ in ("livret_cours", "livret_sequence"):
        ancien, sans_ref, nouveau = tex(typ, "2025_N11"), tex(typ, None), tex(typ, "2027_N11C")
        assert ancien == sans_ref                                    # d'avant : inchangé
        assert "Corps de la méthode 1" in ancien
        assert r"\begin{seqFicheResumeSix}" not in ancien
        assert "Corps de la méthode 1" not in nouveau
        assert r"\begin{seqFicheResumeSix}{Fiche A1-02}" in nouveau
        assert r"\seqVersionComplete" in nouveau


def test_mf5_publication_d_un_referentiel_2027_notions_methodes_cite_les_fiches(base):
    from services.format_referentiel import _notions_methodes
    n, m, f = _notions_methodes(base, "N11", "A1", 1, False, fusion=True)
    assert [x["titre"] for x in m] == ["Fiche A1-02", "Fiche A1-04"] and f == []
    n0, m0, _ = _notions_methodes(base, "N11", "A1", 1, False)
    assert m0 == []                              # 2027 sans fusion : aucune méthode liée


# ── MF6 ────────────────────────────────────────────────────────────────────

def test_mf6_l_atelier_objectif_montre_les_methodes_reprises(base):
    from services import atelier_objectif as ao
    mf.appliquer(base, _corr(("02", [(1, False)])))
    d = ao.lire(base, "ob02")
    assert d["methodes_reprises"] == [{"id": "me1", "titre": "Méthode 1",
                                       "code": "N11/X03/M1", "action": "deja_dans_la_fiche",
                                       "libelle_action": "déjà rédigée dans la fiche de cours"}]
    assert ao.lire(base, "ob04")["methodes_reprises"] == []


def test_mf_migration_table_d_atelier_jamais_dans_une_base_sans_methodes():
    c = sqlite3.connect(":memory:")
    assert mf.migrer(c) == []
    c.execute("CREATE TABLE objectifs (id TEXT PRIMARY KEY)")
    c.execute("CREATE TABLE methodes (id TEXT PRIMARY KEY)")
    assert mf.migrer(c) == [mf.TABLE] and mf.migrer(c) == []
