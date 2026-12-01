"""tests/test_v0_61_0_atelier_encarts_pdf.py — v0.61.0

Demandes de Laurent du 19 novembre 2026 (brief col4/BRIEF_V0610.md) :

  A  Atelier « Encarts » : les encarts du livret deviennent des ATOMES (état,
     validation, atelier comme les autres), placés « après tel élément » du
     livret désigné par son identifiant (résiste aux renumérotations) ;
     migration sans perte et sans changement de sortie ; import des lots avec
     la clé `apres`, réimport nul ; ligne « Encarts du livret » retirée de
     l'assemblage ; péremption et référentiel à jour.
  P  PDF des documents du référentiel : la version montrée (compilée / figée au
     verrouillage) est dite et datée, `Cache-Control: no-cache` sur tous les PDF.

Décisions : doc/redemarrage_v0_61_0.md.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

import pytest
from flask import Response

from services import encarts as enc
from tests.test_v0_59_2_vue_encarts import (  # noqa: F401
    _conn,
    _encarts,
    _importer,
    _livret,
    _lot,
    _seances,
    base4e_imp,
)
from tests.test_v0_52_0_import_lot6e import base as base_v052  # noqa: F401
from tests.test_v0_59_0_ref4e_fiches import _archiver, base, base4e  # noqa: F401
from tests.test_v0_58_0_migration_themes_codes import _ins  # noqa: F401

APPLI = Path(__file__).resolve().parent.parent


def _app(db):
    from app import create_app
    return create_app(Path(db).parent, profil="atelier")


def _ids(db) -> dict:
    """{(série, num): id} des exercices N11/A1, et id des objectifs 02, 03."""
    c = _conn(db)
    ex = {(r["serie_code"], r["num"]): r["id"] for r in c.execute(
        "SELECT id, serie_code, num FROM exercices WHERE niveau='N11' AND sequence='A1'")}
    ob = {r["code"]: r["id"] for r in c.execute(
        "SELECT o.id, o.code FROM objectifs o JOIN sequence_parties p ON p.id=o.partie_id "
        "JOIN sequences_par_niveau s ON s.id=p.sequence_par_niveau_id "
        "WHERE s.niveau='N11' AND s.sequence_code='A1'")}
    return {"ex": ex, "ob": ob}


def _vers_ancien_schema(db) -> None:
    """Base d'avant la v0.61.0 : table `encarts` sans `etat_code` ni `ancre`
    (positions seules, comme l'écrivait la v0.59.2)."""
    c = sqlite3.connect(db)
    c.execute("ALTER TABLE encarts DROP COLUMN ancre")
    c.execute("ALTER TABLE encarts DROP COLUMN etat_code")
    c.commit()
    c.close()


# ── A4 Migration ─────────────────────────────────────────────────────────────

def test_migration_traduit_les_positions_en_ancres_sans_changer_le_livret(base4e_imp):
    """Chaque position devient une ancre (identifiant d'atome), l'ordre est gardé,
    l'état suit celui de la séquence, et le livret (élève, corrigé, options qui
    déplacent les encarts) est identique au caractère près ; mtime inchangé."""
    variantes = ({}, {"version": "corrigee"}, {"inclure_activites": False},
                 {"inclure_serie_E": False}, {"remediations": "en_fin"})
    from services.livret_sequence_6e import corps_livret, lire_sequence_6e, normaliser_options

    def livrets():
        c = _conn(base4e_imp)
        return ["\n".join(corps_livret(lire_sequence_6e(c, "N11", "A1"), normaliser_options(o)))
                for o in variantes]
    avant = livrets()
    c = _conn(base4e_imp)
    mtimes = {r[0]: r[1] for r in c.execute("SELECT id, mtime FROM encarts")}
    c.close()
    _vers_ancien_schema(base4e_imp)
    c = _conn(base4e_imp)
    assert not enc.est_atome(c) and enc.encarts_de_sequence(c, "N11", "A1") == []
    plan = enc.migrer_atomes(c)
    c.commit()
    ids = _ids(base4e_imp)
    par_titre = {e["titre"]: e for e in plan}
    assert par_titre["Signes"]["ancre"] == ids["ex"][("F", 1)]          # apres_exercice F01
    assert par_titre["Énigme"]["ancre"] == ""                           # fin_objectif
    assert par_titre["Brahmagupta"]["ancre"] == "debut"                 # aucune activité
    assert par_titre["Températures"]["ancre"] == "" and par_titre["Mer Morte"]["ancre"] == ""
    assert [par_titre[t]["ordre"] for t in ("Températures", "Mer Morte")] == [1, 2]
    assert {e["etat_code"] for e in plan} == {"en_cours"}                # séquence en cours
    assert livrets() == avant
    assert {r[0]: r[1] for r in c.execute("SELECT id, mtime FROM encarts")} == mtimes
    assert enc.migrer_atomes(c) == []                                    # idempotent


def test_migration_activite_devient_la_derniere_activite_et_l_etat_celui_de_la_sequence(
        base4e_imp):
    c = _conn(base4e_imp)
    ids = _ids(base4e_imp)
    oid = ids["ob"]["03"]
    # Deux activités sous A1-03 (ordre 1 puis 2) : l'encart « après les activités »
    # vient après la seconde ; séquence validée → encart validé.
    for k, num in enumerate((1, 2), start=1):
        _ins(c, "exercices", id=f"ex_ae{num}", niveau="N11", sequence="A1", serie_code="AE",
             serie="AE", num=num, titre=f"Activité {num}", enonce="x", corrige="", etat_code="en_cours",
             mtime="2026-01-01 00:00:00")
        c.execute("INSERT INTO objectif_exos (objectif_id, serie, exercice_id, ordre) "
                  "VALUES (?, 'AE', ?, ?)", (oid, f"ex_ae{num}", k))
    c.execute("UPDATE sequences_par_niveau SET etat_code='valide' WHERE niveau='N11' AND "
              "sequence_code='A1'")
    c.commit()
    c.close()
    _vers_ancien_schema(base4e_imp)
    c = _conn(base4e_imp)
    plan = {e["titre"]: e for e in enc.migrer_atomes(c)}
    c.commit()
    assert plan["Brahmagupta"]["ancre"] == "ex_ae2"
    assert {e["etat_code"] for e in plan.values()} == {"valide"}
    # Même place qu'en v0.59.2 (« après les activités de l'objectif, avant sa fiche »).
    tex = _livret(base4e_imp)
    i2 = tex.index("Activité 2")
    assert i2 < tex.index("{histoire}{Brahmagupta}") < tex.index("seqFicheResumeSix", i2)


def test_demarrage_migre_une_base_d_avant_et_l_outil_fait_un_essai_a_blanc(base4e_imp, capsys):
    """L'outil : essai à blanc sans rien écrire (base identique à l'octet), même
    rapport que --apply, sauvegarde ; second --apply : rien à faire. Le
    démarrage de l'appli fait la même migration (idempotente)."""
    from outils import migrer_encarts_atomes as outil
    _vers_ancien_schema(base4e_imp)
    h = hashlib.sha256(base4e_imp.read_bytes()).hexdigest()
    assert outil.main(["--db", str(base4e_imp)]) == 0
    essai = capsys.readouterr().out
    assert hashlib.sha256(base4e_imp.read_bytes()).hexdigest() == h
    assert "5 encart(s) : 0 validé(s)" in essai and "après l'exercice F01 → après l'exercice EN01" in essai
    assert outil.main(["--db", str(base4e_imp), "--apply", "--yes"]) == 0
    applique = capsys.readouterr().out
    debut = essai.split("\n\nEssai")[0]
    assert applique.startswith(debut)
    assert list((base4e_imp.parent / "sauvegardes").glob("avant_encarts_atomes_*.db"))
    assert outil.main(["--db", str(base4e_imp), "--apply", "--yes"]) == 0
    assert "rien à faire" in capsys.readouterr().out
    # Démarrage sur une base d'avant : migrée d'elle-même.
    c = sqlite3.connect(base4e_imp)
    c.execute("ALTER TABLE encarts DROP COLUMN ancre")
    c.execute("ALTER TABLE encarts DROP COLUMN etat_code")
    c.commit()
    c.close()
    _app(base4e_imp)
    c = _conn(base4e_imp)
    assert enc.est_atome(c) and len(enc.encarts_de_sequence(c, "N11", "A1")) == 5


def test_base_sans_table_encarts_la_cree_en_atomes(base4e):
    c = _conn(base4e)
    c.execute("DROP TABLE IF EXISTS encarts")
    c.commit()
    assert enc.migrer(c) is True and enc.est_atome(c)
    assert {"etat_code", "ancre"} <= {r[1] for r in c.execute("PRAGMA table_info(encarts)")}


# ── A2 Ancre : placement et repli ────────────────────────────────────────────

def _creer(cl, **kw):
    r = cl.post("/api/encarts", json={"niveau": "N11", "sequence": "A1", **kw})
    assert r.status_code == 201, r.get_json()
    return r.get_json()


def test_atelier_cree_place_apres_l_element_choisi_et_rend_l_encart(base4e_imp):
    """Création (champs facultatifs), liste des ancres avec les numéros du
    livret, placement après l'exercice choisi (sa remédiation comprise), rendu
    élève / corrigé de l'encart seul."""
    cl = _app(base4e_imp).test_client()
    ids = _ids(base4e_imp)
    e = _creer(cl, type="vraievie")
    assert e["etat_code"] == "en_cours" and e["code"] == "A1-02" and e["ancre"] == ""
    ancres = cl.get(f"/api/encarts/{e['id']}/ancres").get_json()["ancres"]
    libs = [a["libelle"] for a in ancres]
    assert libs[0].startswith("Début de l'objectif") and libs[-1].startswith("Fin de l'objectif")
    assert any(lib.startswith("Fiche de résumé") for lib in libs)
    f02 = next(a for a in ancres if a["ancre"] == ids["ex"][("F", 2)])
    assert f02["libelle"].startswith("Exercice 3 (EN02)")             # F01 + sa remédiation
    r = cl.patch(f"/api/encarts/{e['id']}", json={
        "titre": "Au marché", "texte": "Un prix au kilo.", "solution": "Trois euros.",
        "ancre": f02["ancre"]})
    assert r.status_code == 200 and r.get_json()["ancre_libelle"] == f02["libelle"]
    assert any("sans source" in a for a in r.get_json()["avertissements"])
    tex = _livret(base4e_imp)
    i_enc = tex.index("{vraievie}{Au marché}")
    assert tex.index("EN02") < i_enc < tex.index("AP01")                # après F02 (et sa remédiation)
    assert tex.rfind("\\end{seqExoSix}", 0, i_enc) > tex.index("EN02")
    assert "\\seqSolutionDefiSix{Trois euros.}" in tex                  # corrigé (A3)
    # Ancre d'un autre objectif refusée ; place inchangée.
    r = cl.patch(f"/api/encarts/{e['id']}", json={"ancre": ids["ex"][("F", 3)]})
    assert r.status_code == 400 and r.get_json()["error"] == "ancre_invalide"
    # Rendu : la base d'essai n'a pas le paquet importé (préambule) ; on capte le
    # corps passé au gabarit du livret (même fonction `document`).
    from services import livret_sequence_6e as l6
    l6_document = l6.document
    l6.document = lambda conn, niv, titre, corps, corr, *a, **k: (
        ("\\seqVersionCorrigee\n" if corr else "") + "\n".join(corps))
    try:
        eleve = cl.get(f"/api/encarts/{e['id']}/rendu-tex").data.decode()
        corr = cl.get(f"/api/encarts/{e['id']}/rendu-tex?version=corrigee").data.decode()
    finally:
        l6.document = l6_document
    assert "\\begin{seqEncartSix}{vraievie}{Au marché}" in eleve
    assert "\\seqVersionCorrigee" not in eleve and "\\seqVersionCorrigee" in corr


def test_ancre_par_identifiant_resiste_aux_renumerotations(base4e_imp):
    """L'encart suit son exercice quand un exercice est ajouté avant lui (son
    numéro du livret change, pas sa place relative)."""
    cl = _app(base4e_imp).test_client()
    ids = _ids(base4e_imp)
    e = _creer(cl, titre="Repère", texte="x", source="s")
    cl.patch(f"/api/encarts/{e['id']}", json={"ancre": ids["ex"][("A", 1)]})
    avant = [a["libelle"] for a in cl.get(f"/api/encarts/{e['id']}/ancres").get_json()["ancres"]
             if a["ancre"] == ids["ex"][("A", 1)]][0]
    c = _conn(base4e_imp)
    _ins(c, "exercices", id="ex_nouveau", niveau="N11", sequence="A1", serie_code="F", serie="F", num=9,
         titre="Nouveau", enonce="y", corrige="", etat_code="en_cours",
         mtime="2026-01-01 00:00:00")
    c.execute("INSERT INTO objectif_exos (objectif_id, serie, exercice_id, ordre) VALUES "
              "(?, 'F', 'ex_nouveau', 0)", (ids["ob"]["02"],))
    c.commit()
    apres = cl.get(f"/api/encarts/{e['id']}").get_json()
    assert apres["ancre"] == ids["ex"][("A", 1)] and apres["ancre_libelle"] != avant
    tex = _livret(base4e_imp)
    i = tex.index("{savoir}{Repère}")
    assert tex.index("EN09") < tex.index("AP01") < i < tex.index("EX01")


def test_element_d_ancrage_disparu_repli_en_fin_et_avertissement_a_la_validation(base4e_imp):
    from services.v2_edition import avertissements_validation
    cl = _app(base4e_imp).test_client()
    ids = _ids(base4e_imp)
    e = _creer(cl, titre="Perdu", texte="x", source="s")
    cl.patch(f"/api/encarts/{e['id']}", json={"ancre": ids["ex"][("A", 1)]})
    c = _conn(base4e_imp)
    c.execute("DELETE FROM objectif_exos WHERE exercice_id = ?", (ids["ex"][("A", 1)],))
    c.commit()
    tex = _livret(base4e_imp)
    i = tex.index("{savoir}{Perdu}")
    assert tex.index("{defi}{Énigme}") > i > tex.rfind("\\seqPartieSix", 0, i)   # fin d'objectif
    el = cl.get(f"/api/encarts/{e['id']}").get_json()
    assert el["ancre_trouvee"] is False and "absent du livret" in el["ancre_libelle"]
    r = cl.patch(f"/api/atomes/encart/{e['id']}/etat", json={"etat_code": "valide"})
    assert r.status_code == 200
    assert any("absent du livret" in a for a in r.get_json()["avertissements"])
    sn = c.execute("SELECT id FROM sequences_par_niveau WHERE niveau='N11' AND "
                   "sequence_code='A1'").fetchone()[0]
    assert any("Perdu" in a for a in avertissements_validation(c, sn))


def test_validation_groupee_exige_type_et_texte_et_un_encart_valide_est_en_lecture_seule(
        base4e_imp):
    cl = _app(base4e_imp).test_client()
    ok = _creer(cl, titre="Complet", texte="x", source="s")
    vide = _creer(cl, titre="Vide")
    codes = [cl.patch(f"/api/atomes/encart/{i}/etat", json={"etat_code": "valide"})
             for i in (ok["id"], vide["id"])]
    assert codes[0].status_code == 200 and "avertissements" not in codes[0].get_json()
    assert codes[1].status_code == 400 and codes[1].get_json()["raisons"] == ["texte vide"]
    r = cl.patch(f"/api/encarts/{ok['id']}", json={"texte": "y"})
    assert r.status_code == 409 and r.get_json()["error"] == "item_verrouille"
    assert cl.patch(f"/api/atomes/encart/{ok['id']}/etat",
                    json={"etat_code": "en_cours"}).status_code == 200
    assert cl.patch(f"/api/encarts/{ok['id']}", json={"texte": "y"}).status_code == 200
    liste = cl.get("/api/encarts?niveau=N11").get_json()              # toutes séquences
    assert {x["id"] for x in liste} >= {ok["id"], vide["id"]} and len(liste) == 7


def test_encart_de_partie_ancre_carte_mentale_et_objectif_cours_refuse(base4e_imp):
    cl = _app(base4e_imp).test_client()
    e = _creer(cl, objectif_id="", titre="Après la carte", texte="x", source="s")
    assert e["code"] == "A1/P1"
    ancres = cl.get(f"/api/encarts/{e['id']}/ancres").get_json()["ancres"]
    carte = next(a for a in ancres if a["genre"] == "carte_mentale")
    cl.patch(f"/api/encarts/{e['id']}", json={"ancre": carte["ancre"]})
    tex = _livret(base4e_imp)
    assert tex.index("seqCarteMentaleSix") < tex.index("{savoir}{Après la carte}")
    c = _conn(base4e_imp)
    cours = c.execute("SELECT o.id FROM objectifs o JOIN sequence_parties p ON p.id=o.partie_id "
                      "WHERE o.code='01' AND p.numero=1 AND o.partie_id IN (SELECT id FROM "
                      "sequence_parties WHERE sequence_par_niveau_id=(SELECT id FROM "
                      "sequences_par_niveau WHERE niveau='N11' AND sequence_code='A1'))"
                      ).fetchone()
    if cours:
        r = cl.post("/api/encarts", json={"niveau": "N11", "sequence": "A1",
                                          "objectif_id": cours[0]})
        assert r.status_code == 400 and r.get_json()["error"] == "objectif_cours"


# ── E5 Import : clé `apres`, réimport nul, encart validé gardé ───────────────

def _lot_apres(lot):
    _seances(lot)
    _encarts(lot)
    o2 = lot["objectifs"][0]
    o2["encarts"] = [
        {"type": "savoir", "titre": "Après F02", "apres": "F02", "texte": "a", "source": "s"},
        {"type": "histoire", "titre": "Après la fiche", "apres": "fiche", "texte": "b",
         "source": "s"},
        {"type": "defi", "titre": "Au début", "apres": "debut", "texte": "c", "solution": "d"},
    ]
    lot["encarts"] = [{"partie": 1, "type": "vraievie", "titre": "Après la carte",
                       "apres": "carte_mentale", "texte": "e", "source": "s"}]


def test_import_cle_apres_place_chaque_encart_et_le_reimport_ne_change_rien(base4e, tmp_path,
                                                                           capsys):
    assert _archiver(base4e, "--apply", "--yes") == 0
    assert _importer(base4e, _lot(tmp_path, _lot_apres), "--apply", "--yes") == 0
    ids = _ids(base4e)
    c = _conn(base4e)
    par = {e["titre"]: e for e in enc.encarts_de_sequence(c, "N11", "A1")}
    fiche = c.execute("SELECT id FROM fiches_resume WHERE objectif_id = ?",
                      (ids["ob"]["02"],)).fetchone()[0]
    carte = c.execute("SELECT id FROM cartes_mentales").fetchone()[0]
    assert par["Après F02"]["ancre"] == ids["ex"][("F", 2)]
    assert par["Après la fiche"]["ancre"] == fiche
    assert par["Au début"]["ancre"] == "debut" and par["Après la carte"]["ancre"] == carte
    assert {e["etat_code"] for e in par.values()} == {"en_cours"}
    tex = _livret(base4e)
    i_band = tex.index("\\seqBandeauCapacite{A1-02}")
    assert i_band < tex.index("{defi}{Au début}") < tex.index("seqFicheResumeSix", i_band) \
        < tex.index("{histoire}{Après la fiche}") < tex.index("\\begin{seqExoSix}", i_band)
    assert tex.index("seqCarteMentaleSix") < tex.index("{vraievie}{Après la carte}")
    capsys.readouterr()
    assert _importer(base4e, _lot(tmp_path, _lot_apres), "--apply", "--yes") == 0
    # 5 encarts : 3 sous A1-02, « Brahmagupta » sous A1-03 (lot d'essai), 1 de partie.
    assert "A1 : créés 0, mis à jour 0, inchangés 5, retirés 0" in capsys.readouterr().out


def test_import_apres_introuvable_ou_non_reconnu_refuse(base4e, tmp_path, capsys):
    assert _archiver(base4e, "--apply", "--yes") == 0

    def faux(lot):
        lot["objectifs"][0]["encarts"] = [
            {"type": "savoir", "texte": "x", "apres": "F09"},
            {"type": "savoir", "texte": "y", "apres": "activite:AE04"},
            {"type": "savoir", "texte": "z", "apres": "n'importe"},
            {"type": "savoir", "texte": "t", "apres": "carte_mentale"}]
    capsys.readouterr()
    assert _importer(base4e, _lot(tmp_path, faux), "--apply", "--yes") == 0
    out = capsys.readouterr().out
    assert "exercice F09 absent de N11/A1" in out and "activité AE04 absente de N11/A1" in out
    assert "apres \"n'importe\" non reconnu" in out
    assert "réservé aux encarts de partie" in out
    assert enc.encarts_de_sequence(_conn(base4e), "N11", "A1") == []


def test_reimport_des_lots_apres_migration_ne_change_rien(base4e_imp, tmp_path, capsys):
    _vers_ancien_schema(base4e_imp)
    _app(base4e_imp)                                                   # migration au démarrage
    capsys.readouterr()
    assert _importer(base4e_imp, _lot(tmp_path, lambda l: (_seances(l), _encarts(l))),
                     "--apply", "--yes") == 0
    assert "A1 : créés 0, mis à jour 0, inchangés 5, retirés 0" in capsys.readouterr().out


def test_import_ne_modifie_ni_ne_retire_un_encart_valide(base4e_imp, tmp_path, capsys):
    c = _conn(base4e_imp)
    c.execute("UPDATE encarts SET etat_code='valide' WHERE titre IN ('Énigme', 'Mer Morte')")
    c.commit()

    def change(lot):
        _seances(lot)
        _encarts(lot)
        lot["objectifs"][0]["encarts"][1]["texte"] = "Autre énigme."
        lot["encarts"] = lot["encarts"][:1]                              # retire « Mer Morte »
    capsys.readouterr()
    assert _importer(base4e_imp, _lot(tmp_path, change), "--apply", "--yes") == 0
    out = capsys.readouterr().out
    assert "« Énigme » : validé dans l'atelier, non modifié" in out
    assert "« Mer Morte » : validé dans l'atelier, non retiré" in out
    par = {e["titre"]: e for e in enc.encarts_de_sequence(_conn(base4e_imp), "N11", "A1")}
    assert par["Énigme"]["texte"] == "Trouve deux relatifs." and "Mer Morte" in par


# ── Péremption, référentiel, assemblage ─────────────────────────────────────

def test_modifier_valider_supprimer_un_encart_perime_le_livret(base4e_imp):
    from services.peremption_atomes import max_mtime_atomes_pertinents as mx
    cl = _app(base4e_imp).test_client()
    c = _conn(base4e_imp)
    c.execute("UPDATE encarts SET mtime='2020-01-01 00:00:00'")
    c.commit()
    e = cl.get("/api/encarts?niveau=N11&sequence=A1").get_json()[0]
    for action in (lambda: cl.patch(f"/api/encarts/{e['id']}", json={"titre": "T2"}),
                   lambda: cl.patch(f"/api/atomes/encart/{e['id']}/etat",
                                    json={"etat_code": "valide"}),
                   lambda: cl.delete(f"/api/encarts/{e['id']}")):
        c.execute("UPDATE encarts SET mtime='2020-01-01 00:00:00'")
        c.execute("UPDATE exercices SET mtime='2020-01-01 00:00:00'")
        c.execute("UPDATE fiches_resume SET mtime='2020-01-01 00:00:00'")
        c.execute("UPDATE cartes_mentales SET mtime='2020-01-01 00:00:00'")
        c.commit()
        action()
        assert mx(c, "livret_sequence_6e", "N11") > "2020-01-01 00:00:00"


def test_referentiel_fiches_compte_les_encarts_non_valides(base4e_imp):
    from services.referentiel_validation import compter_atomes_perimetre
    c = _conn(base4e_imp)
    fiches = compter_atomes_perimetre(c, "N11", "sixieme", "principal")
    assert fiches["total"]["encarts"] == 5 and fiches["non_valides"]["encarts"] == 5
    assert compter_atomes_perimetre(c, "N11", "cycle4", "principal")["total"]["encarts"] == 0
    assert compter_atomes_perimetre(c, "N11", "sixieme", "mer")["total"]["encarts"] == 0
    from services.referentiels_internes import contenu
    a = contenu(c, "N11", "principal", "sixieme")
    assert a["nb_encarts"] == 5 and a["encarts_non_valides"] == 5


def test_ligne_encarts_du_livret_retiree_de_l_assemblage_et_atelier_present():
    js = (APPLI / "static" / "atelier_seqniv_assemblage.js").read_text(encoding="utf-8")
    assert 'id="livret-seq-encarts"' not in js and "encartsCharger()" not in js
    html = (APPLI / "templates" / "index.html").read_text(encoding="utf-8")
    assert 'id="atl-btn-encart"' in html and 'id="atl-encart"' in html
    assert "/static/atelier_encart.js" in html
    from services.etats_edition import TABLES_ATOMES
    assert TABLES_ATOMES["encart"] == "encarts"


# ── P Référentiel : version du PDF montrée, Cache-Control ────────────────────

@pytest.fixture
def ref_verrouille(base4e_imp):
    """2027_N11 verrouillé, livret compilé le 18/11 (PDF « ANCIEN ») et copie figée
    au verrouillage (PDF « FIGE », trace du 17/11)."""
    from services.referentiel_documents_compilation import lister_cibles_document
    c = _conn(base4e_imp)
    c.execute("UPDATE referentiel_niveaux SET etat='verrouille' WHERE id='2027_N11'")
    # Comme la 6e : structure du niveau non archivée (recompilation acceptée).
    c.execute("DELETE FROM archivages_structure")
    _ins(c, "referentiel_documents", id="rd_livret", referentiel_id="2027_N11",
         type_document="livret_sequence_6e", options=json.dumps({"actif": True}), ordre=1,
         compile_ok=1, compile_date="2026-11-18 09:34:22", compile_en_cours=0)
    c.commit()
    cibles = lister_cibles_document(c, "rd_livret", "2027_N11", "livret_sequence_6e")
    d = base4e_imp.parent / "referentiels" / "2027_N11"
    (d / "_verrouille" / "pdfs").mkdir(parents=True)
    nom = cibles[0]["nom_fichier"]
    (d / nom).write_bytes(b"%PDF-1.4 ANCIEN")
    (d / "_verrouille" / "pdfs" / nom).write_bytes(b"%PDF-1.4 FIGE")
    (d / "_verrouille" / "trace.json").write_text(json.dumps(
        {"date_figeage": "2026-11-17T08:00:00Z"}), encoding="utf-8")
    return base4e_imp, cibles[0]


def test_cause_le_referentiel_verrouille_montre_sa_derniere_compilation_sans_date(
        ref_verrouille):
    """Cause établie (v0.60.3) : pour un référentiel verrouillé, « Documents à
    publier » sert le PDF de la dernière compilation (ici d'avant le nouveau
    paquet), sans en donner la date, et ne propose pas « Tester » ; la copie
    figée (publiée) en est une autre. v0.61.0 : les deux versions sont datées,
    accessibles, et « Tester » est possible (version active seulement)."""
    db, cible = ref_verrouille
    cl = _app(db).test_client()
    docs = cl.get("/api/referentiels/2027_N11/documents").get_json()["documents"]
    vp = next(d for d in docs if d["id"] == "rd_livret")["versions_pdf"]
    assert vp["compilee"] == {"presente": True, "date": "2026-11-18 09:34:22"}
    assert vp["figee"] == {"presente": True, "date": "2026-11-17T08:00:00Z"}
    assert vp["montree"] == "compilee" and vp["recompilable"] is True
    url = f"/api/referentiels/2027_N11/documents/rd_livret/pdf?cible={cible['cible_id']}"
    r = cl.get(url)
    assert r.data.endswith(b"ANCIEN") and r.headers["X-Seq-Version-Pdf"] == "compilee"
    assert r.headers["X-Seq-Pdf-Date"] == "2026-11-18 09:34:22"
    r = cl.get(url + "&version=figee")
    assert r.data.endswith(b"FIGE") and r.headers["X-Seq-Pdf-Date"] == "2026-11-17T08:00:00Z"
    assert cl.get(url + "&version=autre").status_code == 400
    # Sans PDF compilé (référentiel importé), la copie figée est servie (avant : 404).
    (db.parent / "referentiels" / "2027_N11" / cible["nom_fichier"]).unlink()
    r = cl.get(url)
    assert r.status_code == 200 and r.data.endswith(b"FIGE")
    assert cl.get(url + "&version=compilee").status_code == 404


def test_structure_archivee_le_referentiel_fige_ne_se_recompile_plus(ref_verrouille):
    db, _ = ref_verrouille
    c = _conn(db)
    from services.referentiel_documents_compilation import versions_pdf
    doc = {"id": "rd_livret", "referentiel_id": "2027_N11", "compile_ok": 1,
           "compile_date": "x"}
    assert versions_pdf(c, doc, db.parent, [])["recompilable"] is True
    _ins(c, "archivages_structure", niveau="N11", fait_le="2026-11-17 09:09:38",
         journal="j.json", resume="A1→X03")
    c.commit()
    assert versions_pdf(c, doc, db.parent, [])["recompilable"] is False


def test_tous_les_pdf_servis_portent_cache_control_no_cache(ref_verrouille):
    db, cible = ref_verrouille
    app = _app(db)

    @app.route("/_essai_pdf_memoire")
    def _essai():
        return Response(b"%PDF-1.4 x", mimetype="application/pdf")
    cl = app.test_client()
    r = cl.get(f"/api/referentiels/2027_N11/documents/rd_livret/pdf?cible={cible['cible_id']}")
    assert r.headers["Cache-Control"] == "no-cache" and r.headers.get("ETag")
    r = cl.get(f"/api/referentiels/2027_N11/pdf/{cible['nom_fichier']}")     # PDF verrouillé
    assert r.status_code == 200 and r.headers["Cache-Control"] == "no-cache"
    assert cl.get("/_essai_pdf_memoire").headers["Cache-Control"] == "no-cache"
    assert "no-cache" not in (cl.get("/api/etats-edition").headers.get("Cache-Control") or "")
