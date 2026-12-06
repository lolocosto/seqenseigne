r"""services/donnees_progression.py — v0.62.0

**Données de progression d'un référentiel publié** (format d'échange 1.8 ;
`doc/format_referentiel.md`, `doc/redemarrage_v0_62_0.md`) : premier pas du suivi de classe
(cadrage des progressions § 5, ligne v0.62.0 ; décisions du 6 décembre).

L'appli de classe ne connaissait d'une évaluation qu'un PDF (`evaluation_6e|EV01/N09/A1`) et
des cartes que les planches : ni les objectifs, ni la durée, ni le type (test court), ni les
cartes d'une partie, ni l'ordre imposé entre parties. Trois blocs facultatifs, calculés depuis
l'atelier, les portent :

  - `evaluations` — évaluations et tests courts rattachés aux parties du référentiel : id,
    titre, type (`evaluation` | `test_court`), partie de rattachement (« A1-P1 » : partie de
    son dernier objectif, règle des rituels), objectifs (« A1-02 »), durée (minutes : réglée,
    sinon 10 min par objectif, 10 min pour un test court), sujets A, B, C (C : évaluations
    seulement) avec la `ref` du document publié de chaque sujet, ou null ;
  - `cartes` — cartes d'automatisme **validées** (règle P7) rattachées aux objectifs des
    parties : id, code (« N11/A3/CA05 »), titre, niveau de création, parties, réactivée
    (créée à un niveau inférieur) ;
  - `dependances` — dépendances entre parties (`services/dependances_parties.py`).

Décisions :

  - **E1 Périmètre** — référentiels **internes au modèle « Fiches »** (gabarit `sixieme` :
    ceux de 2027-2028 et 2028-2029, principal et mises en route), seuls à porter types,
    durées, sujets A/B/C et cartes rattachées aux objectifs. Les autres (modèle « Notions et
    méthodes », externes) : aucun bloc, document et empreinte inchangés.
  - **E2 Blocs absents quand vides** — un référentiel sans évaluation, sans carte et sans
    dépendance garde sa version (1.7 au plus) et son empreinte.
  - **E3 Le contenu publié ne dépend pas du mode de mise en route** — le mode (cartes =
    Leitner, progression de MER, aucune) voyage déjà dans `referentiel.mise_en_route` (1.7) ;
    c'est l'appli de classe qui en tirera la programmation (versions suivantes : en Leitner,
    cartes dans les enveloppes, tests courts non programmés ; en MER, tests courts de la
    MER les jours d'évaluation). Les tests courts du principal sont donc publiés (type
    `test_court`) même en Leitner : ils restent des ressources.
  - **E4 Sujets comme cibles distinctes** — un sujet n'a une `ref` que si son PDF est publié.
    Option « Sujet » à un seul sujet : seule sa `ref` est remplie (cible d'avant, inchangée) ;
    option « A, B et C » (« A et B » pour un test court) : une cible, donc une `ref`, par
    sujet (`services/referentiel_documents_compilation.lister_cibles_document`).
  - **E5 Référentiel figé** (verrouillé, utilisé) — sa publication est figée (resservie à
    l'identique) : les blocs n'y entrent que par **« Compléter la publication (1.8) »**
    (aperçu, puis application explicite ; bouton de l'atelier Référentiel ou
    `outils/completer_publication_1_8.py`), qui ne touche qu'aux trois blocs (données de
    progression, comme les séances en v0.61.3), recalcule l'empreinte et garde une copie.
    Les `ref` des sujets se limitent aux documents de la publication figée.

v0.62.2 — **format 1.9** (objectifs traités en mise en route, modèle à un seul référentiel ;
`doc/redemarrage_v0_62_2.md`) :

  - **E6 Deux blocs facultatifs de plus** — `objectifs_mer` (objectifs que le référentiel
    traite en MER : partie, séances de MER, id de son test court ou null) et
    `tests_courts_objectifs` (tout test court rattaché à un objectif du document, OM3 :
    `{objectif, evaluation}`). Absents quand vides : document, version (1.8 au plus) et
    empreinte inchangés.
  - **E7 Évaluations d'un référentiel qui traite des objectifs en MER** — bloc
    `evaluations` : une évaluation allégée (FM4) ne liste plus les objectifs en MER et dure
    10 min par objectif restant ; une évaluation dont tous les objectifs sont en MER n'y est
    plus, **sauf le test court rattaché à un objectif en MER** (il est programmé les jours
    d'évaluation ; ses sujets : document « Mise en route — tests courts »).
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

BLOCS_1_8 = ("evaluations", "cartes", "dependances")
BLOCS_1_9 = ("objectifs_mer", "tests_courts_objectifs")                   # v0.62.2 (E6)
BLOCS = BLOCS_1_8 + BLOCS_1_9
FORMAT_VERSION_BLOCS = "1.8"
FORMAT_VERSION_OBJECTIFS_MER = "1.9"


def version_des_blocs(doc_ou_blocs: dict) -> str:
    """'1.9' avec un bloc 1.9, '1.8' avec un bloc 1.8 seulement, '' sans bloc."""
    if any(doc_ou_blocs.get(n) for n in BLOCS_1_9):
        return FORMAT_VERSION_OBJECTIFS_MER
    if any(doc_ou_blocs.get(n) for n in BLOCS_1_8):
        return FORMAT_VERSION_BLOCS
    return ""
TYPES_DOCUMENTS_EVALUATION = ("evaluation_6e", "tests_courts_6e", "mer_tests_courts_6e",
                              "objectifs_mer_tests_courts_6e")          # v0.62.2
ETATS_FIGES = ("verrouille", "utilise")


class DonneesErreur(ValueError):
    pass


def concerne(ref: dict) -> bool:
    """E1 — référentiel interne au modèle Fiches."""
    from services.gabarits_documents import normaliser
    return ((ref.get("source") or "interne") == "interne"
            and normaliser(ref.get("gabarit_documents")) == "sixieme")


def _texte(src: str) -> str:
    """Texte lisible d'un titre (« --- » → « — » avant `vers_texte`, qui ne traite que
    « -- » ; changer `vers_texte` changerait les empreintes des publications existantes)."""
    from services.texte_latex import vers_texte
    return vers_texte((src or "").replace("---", "\u2014"))


def _rang_niveau(code: str) -> int:
    try:
        return int(str(code or "").lstrip("N"))
    except ValueError:
        return 0


def _parties_du_doc(doc: dict) -> list[tuple[str, int]]:
    return [(s["code"], int(p["numero"])) for s in doc.get("sequences", [])
            for p in s.get("parties", [])]


def _refs_du_doc(doc: dict) -> set:
    refs = {d["ref"] for d in doc.get("documents_annuels", [])}
    for s in doc.get("sequences", []):
        refs |= {d["ref"] for d in s.get("documents", [])}
        for p in s.get("parties", []):
            refs |= {d["ref"] for d in p.get("documents", [])}
    return refs


def _partie_atelier(conn, partie_id: str) -> tuple[str, int] | None:
    r = conn.execute("SELECT sn.sequence_code, p.numero FROM sequence_parties p JOIN "
                     "sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id WHERE p.id = ?",
                     (partie_id,)).fetchone()
    return (r[0], int(r[1])) if r else None


def _sujets_publies(conn, ref: dict, refs_doc: set) -> tuple[dict, dict]:
    """({eval_id: {sujet: ref}}, {eval_id: (sequence, partie)}) d'après les cibles des
    documents d'évaluations du référentiel (E4) ; seules les `ref` présentes dans le
    document publié comptent."""
    from services.referentiel_documents_compilation import (
        lister_cibles_document, _options_document)
    sujets: dict = {}
    parties: dict = {}
    try:
        docs = conn.execute("SELECT id, type_document FROM referentiel_documents WHERE "
                            "referentiel_id = ? ORDER BY ordre, type_document",
                            (ref["id"],)).fetchall()
    except Exception:
        return sujets, parties
    for doc_id, type_doc in docs:
        if type_doc not in TYPES_DOCUMENTS_EVALUATION:
            continue
        defaut = str(_options_document(conn, doc_id).get("sujet") or "A")
        try:
            cibles = lister_cibles_document(conn, doc_id, ref["id"], type_doc)
        except Exception:
            cibles = []
        for c in cibles:
            eid = c.get("eval_id")
            if not eid:
                continue
            if c.get("sequence") and c.get("partie"):
                parties.setdefault(eid, (c["sequence"], int(c["partie"])))
            r = f"{type_doc}|{c.get('cible_id', '')}"
            if r not in refs_doc:
                continue
            s = c.get("sujet") or (defaut if len(defaut) == 1 else "A")
            sujets.setdefault(eid, {}).setdefault(s, r)
    return sujets, parties


def _parties_mer(conn, niveau: str) -> dict:
    """{eval_id: (sequence, partie)} des tests courts des mises en route du niveau."""
    try:
        from services.referentiel_documents_compilation import _cibles_mer
        return {c["eval_id"]: (c["sequence"], int(c["partie"]))
                for c in _cibles_mer(conn, niveau, "mer_tests_courts_6e") if c.get("eval_id")}
    except Exception:
        return {}


def evaluations(conn, ref: dict, doc: dict) -> list[dict]:
    """Bloc `evaluations` : dans l'ordre des parties du document, puis des évaluations."""
    from services import evaluations_v2 as ev2
    from services.progression_rituels import partie_d_evaluation
    niveau = ref["niveau"]
    ordre_parties = {pp: i for i, pp in enumerate(_parties_du_doc(doc))}
    sujets, parties_cibles = _sujets_publies(conn, ref, _refs_du_doc(doc))
    parties_mer = None
    from services.filtrage_mer import MINUTES_PAR_OBJECTIF, objectifs_exclus   # v0.62.2 (E7)
    exclus = objectifs_exclus(conn, ref["id"])
    tests_mer = _tests_courts_rattaches(conn, exclus) if exclus else {}
    out = []
    for rang, (eid, titre) in enumerate(conn.execute(
            "SELECT id, titre FROM evaluations WHERE niveau = ? ORDER BY ordre, numero, id",
            (niveau,)).fetchall()):
        pid = partie_d_evaluation(conn, eid)
        pp = _partie_atelier(conn, pid) if pid else None
        if pp is None:
            pp = parties_cibles.get(eid)
        if pp is None:
            if parties_mer is None:
                parties_mer = _parties_mer(conn, niveau)
            pp = parties_mer.get(eid)
        if pp is None or pp not in ordre_parties:
            continue
        type_ev = ev2.type_evaluation(conn, eid)
        objectifs = [f"{r[0]}-{r[1]}" for r in conn.execute(
            "SELECT sn.sequence_code, o.code FROM evaluation_objectifs eo JOIN objectifs o "
            "ON o.id = eo.objectif_id JOIN sequence_parties p ON p.id = o.partie_id "
            "JOIN sequences_par_niveau sn ON sn.id = p.sequence_par_niveau_id "
            "WHERE eo.evaluation_id = ? ORDER BY sn.sequence_code, o.code", (eid,))]
        lettres = ("A", "B") if type_ev == "test_court" else ("A", "B", "C")
        publies = sujets.get(eid, {})
        duree = int(ev2.duree(conn, eid, type_ev))
        if exclus and eid not in tests_mer:                         # v0.62.2 (E7, FM4)
            ids = [r[0] for r in conn.execute("SELECT objectif_id FROM evaluation_objectifs "
                                              "WHERE evaluation_id = ?", (eid,))]
            restants = [i for i in ids if i not in exclus]
            if ids and not restants:
                continue
            if len(restants) < len(ids):
                retires = {_etiquette_objectif(conn, i) for i in ids if i in exclus}
                objectifs = [o for o in objectifs if o not in retires]
                if type_ev != "test_court":
                    duree = MINUTES_PAR_OBJECTIF * len(restants)
        out.append((ordre_parties[pp], rang, {
            "id": eid, "titre": _texte(titre), "type": type_ev,
            "partie": f"{pp[0]}-P{pp[1]}", "objectifs": objectifs,
            "duree": duree,
            "sujets": {s: publies.get(s) for s in lettres}}))
    return [e for *_, e in sorted(out, key=lambda x: (x[0], x[1]))]


def _etiquette_objectif(conn, objectif_id: str) -> str:
    r = conn.execute("SELECT sn.sequence_code, o.code FROM objectifs o JOIN sequence_parties p "
                     "ON p.id = o.partie_id JOIN sequences_par_niveau sn ON "
                     "sn.id = p.sequence_par_niveau_id WHERE o.id = ?", (objectif_id,)).fetchone()
    return f"{r[0]}-{r[1]}" if r else objectif_id


def _tests_courts_rattaches(conn, objectifs: set | frozenset | None = None) -> dict:
    """{eval_id: objectif_id} des tests courts rattachés à un objectif (OM3) ; restreint
    aux objectifs donnés."""
    try:
        rows = conn.execute("SELECT id, objectif_id FROM evaluations WHERE objectif_id IS NOT "
                            "NULL").fetchall()
    except Exception:                            # colonne absente (base d'avant la v0.62.1)
        return {}
    return {r[0]: r[1] for r in rows if objectifs is None or r[1] in objectifs}


def objectifs_mer(conn, ref: dict, doc: dict) -> list[dict]:
    """E6 — Bloc `objectifs_mer` : objectifs que le référentiel traite en MER (codes
    figés au verrouillage), dans l'ordre des parties du document ; séances de
    l'instantané ; test court rattaché (id) ou null."""
    from services.objectifs_mer import objectifs_traites_en_mer
    liste = objectifs_traites_en_mer(conn, ref["id"])
    if not liste:
        return []
    seances, parties = {}, {}
    for s in doc.get("sequences", []):
        for p in s.get("parties", []):
            for o in p.get("objectifs", []):
                cle = (s["code"], str(o["code"]))
                seances[cle] = o.get("nb_seances", 0)
                parties[cle] = f"{s['code']}-P{p['numero']}"
    tests = {v: k for k, v in _tests_courts_rattaches(conn).items()}
    ordre = {pp: i for i, pp in enumerate(f"{a}-P{b}" for a, b in _parties_du_doc(doc))}
    out = []
    for d in liste:
        cle = (d["seq_code"], str(d["objectif_code"]))
        if cle not in parties:
            continue
        out.append((ordre.get(parties[cle], 0), d["etiquette"], {
            "objectif": d["etiquette"], "partie": parties[cle],
            "nb_seances": seances.get(cle, 0),
            "test_court": tests.get(d["objectif_id"]) if d["present"] else None}))
    return [e for *_, e in sorted(out, key=lambda x: (x[0], x[1]))]


def tests_courts_objectifs(conn, ref: dict, doc: dict) -> list[dict]:
    """E6 — Bloc `tests_courts_objectifs` : tests courts rattachés à un objectif du
    document (OM3), dans l'ordre des objectifs."""
    codes = [f"{s['code']}-{o['code']}" for s in doc.get("sequences", [])
             for p in s.get("parties", []) for o in p.get("objectifs", [])]
    connus = set(codes)
    rang = {c: i for i, c in enumerate(codes)}
    out = []
    for eid, oid in _tests_courts_rattaches(conn).items():
        etiq = _etiquette_objectif(conn, oid)
        if etiq in connus:
            out.append((rang[etiq], {"objectif": etiq, "evaluation": eid}))
    return [e for _, e in sorted(out, key=lambda x: (x[0], x[1]["evaluation"]))]


def cartes(conn, ref: dict, doc: dict) -> list[dict]:
    """Bloc `cartes` : cartes validées des parties, dans l'ordre de leur première partie."""
    from services.cartes_partie import cartes_de_partie, partie_id
    from services.filtrage_mer import objectifs_exclus
    if objectifs_exclus(conn, ref["id"]):        # v0.62.2 (FM7) — pas de cartes en MER
        return []
    niveau = ref["niveau"]
    rang_ref = _rang_niveau(niveau)
    par_id: dict = {}
    for seq, num in _parties_du_doc(doc):
        pid = partie_id(conn, niveau, seq, num)
        if not pid:
            continue
        for c in cartes_de_partie(conn, pid, valides=True):
            code_partie = f"{seq}-P{num}"
            if c["id"] in par_id:
                if code_partie not in par_id[c["id"]]["parties"]:
                    par_id[c["id"]]["parties"].append(code_partie)
                continue
            creation = c.get("niveau_creation") or c.get("niveau") or niveau
            par_id[c["id"]] = {
                "id": c["id"], "code": f"{c['niveau']}/{c['sequence']}/CA{int(c['num']):02d}",
                "titre": _texte(c.get("titre")), "niveau_creation": creation,
                "parties": [code_partie],
                "reactivee": _rang_niveau(creation) < rang_ref}
    return list(par_id.values())


def dependances(conn, ref: dict, doc: dict) -> list[dict]:
    from services.dependances_parties import pour_echange
    return pour_echange(conn, ref["niveau"], {f"{s}-P{n}" for s, n in _parties_du_doc(doc)})


def blocs(conn, ref: dict, doc: dict) -> dict:
    """{bloc: liste} — seulement les blocs non vides (E2) d'un référentiel concerné (E1)."""
    if not concerne(ref):
        return {}
    out = {}
    for nom, fn in (("evaluations", evaluations), ("cartes", cartes),
                    ("dependances", dependances), ("objectifs_mer", objectifs_mer),
                    ("tests_courts_objectifs", tests_courts_objectifs)):
        try:
            liste = fn(conn, ref, doc)
        except Exception:                        # base sans les tables d'atelier
            liste = []
        if liste:
            out[nom] = liste
    return out


def poser(doc: dict, nouveaux: dict) -> None:
    """Remplace les trois blocs du document (absents si vides)."""
    for nom in BLOCS:
        doc.pop(nom, None)
        if nouveaux.get(nom):
            doc[nom] = nouveaux[nom]


def resume(doc: dict) -> dict:
    ev = doc.get("evaluations") or []
    ca = doc.get("cartes") or []
    return {"evaluations": sum(1 for e in ev if e["type"] == "evaluation"),
            "tests_courts": sum(1 for e in ev if e["type"] == "test_court"),
            "cartes": len(ca), "reactivees": sum(1 for c in ca if c.get("reactivee")),
            "dependances": len(doc.get("dependances") or []),
            "sujets_manquants": sum(1 for e in ev for v in e["sujets"].values() if not v)}


def texte_resume(r: dict) -> str:
    return (f"{r['evaluations']} évaluation(s), {r['tests_courts']} test(s) court(s), "
            f"{r['cartes']} carte(s) dont {r['reactivees']} réactivée(s), "
            f"{r['dependances']} dépendance(s)")


# ── E5 — Compléter une publication figée ────────────────────────────────────

def completer_publication(conn, ref_id: str, data_dir, appliquer: bool = False) -> dict:
    """Aperçu (ou application) des blocs 1.8 d'une publication figée.
    {referentiel, nom, etat, applicable, raison, avant, apres, changements, applique,
    copie}. DonneesErreur si le référentiel est introuvable."""
    from services import format_referentiel as fmt
    r = conn.execute("SELECT * FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    if r is None:
        raise DonneesErreur(f"Référentiel introuvable : {ref_id}")
    ref = dict(r)
    from services.referentiel_principal_externe import nom_calcule
    e = {"referentiel": ref_id, "nom": nom_calcule(ref), "etat": ref.get("etat") or "",
         "applicable": False, "raison": "", "avant": {}, "apres": {}, "changements": [],
         "applique": False, "copie": ""}
    if (ref.get("source") or "interne") != "interne":
        e["raison"] = "référentiel externe (aucune donnée d'atelier)"
        return e
    if not concerne(ref):
        e["raison"] = "modèle « Notions et méthodes » : pas de données de progression publiées"
        return e
    if ref.get("etat") not in ETATS_FIGES:
        e["raison"] = ("référentiel modifiable : chaque publication calcule déjà les données "
                       "de progression (format 1.8)")
        return e
    chemin = fmt._chemin_publication(Path(data_dir), ref_id)
    if not chemin.is_file():
        e["raison"] = ("pas encore de publication figée : la prochaine publication la "
                       "construit directement en 1.8")
        return e
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    e["applicable"] = True
    e["avant"] = resume(doc)
    nouveaux = blocs(conn, ref, doc)
    apres = dict(doc)
    poser(apres, nouveaux)
    e["apres"] = resume(apres)
    for nom in BLOCS:
        if (doc.get(nom) or []) != (nouveaux.get(nom) or []):
            e["changements"].append(f"{nom} : {len(doc.get(nom) or [])} → "
                                    f"{len(nouveaux.get(nom) or [])}")
    if not e["changements"] or not appliquer:
        return e
    poser(doc, nouveaux)
    if any(doc.get(n) for n in BLOCS):
        doc["format_version"] = version_des_blocs(doc)              # v0.62.2 : 1.8 ou 1.9
    doc["empreinte"] = fmt.empreinte(doc)
    erreurs = fmt.valider(doc)
    if erreurs:
        raise DonneesErreur("publication figée invalide après ajout des blocs : "
                            + " ; ".join(erreurs[:3]))
    copie = chemin.with_name(f"referentiel_avant_1_8_{datetime.now():%Y-%m-%d_%H%M%S}.json")
    copie.write_bytes(chemin.read_bytes())
    tmp = chemin.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(chemin)
    e["applique"] = True
    e["copie"] = copie.name
    return e


def texte_completer(e: dict) -> str:
    L = [f"Référentiel {e['referentiel']} — {e['nom']} (état : {e['etat']})"]
    if not e["applicable"]:
        L.append(f"  Rien à faire : {e['raison']}.")
        return "\n".join(L)
    L.append(f"  Publication figée : {texte_resume(e['avant'])}")
    L.append(f"  D'après l'atelier : {texte_resume(e['apres'])}")
    if e["apres"].get("sujets_manquants"):
        L.append(f"  Sujets sans PDF publié : {e['apres']['sujets_manquants']} (sujets B ou C "
                 "non compilés ; voir l'option « Sujet » du document)")
    if not e["changements"]:
        L.append("  Rien à compléter : la publication figée a déjà ces données.")
    for c in e["changements"]:
        L.append(f"  - {c}")
    if e["applique"]:
        L.append(f"  Publication figée complétée (format 1.8 ; ancienne : {e['copie']}).")
    return "\n".join(L)
