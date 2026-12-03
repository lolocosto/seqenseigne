r"""services/seances_referentiel.py — v0.61.3

**Actualiser les séances d'un référentiel figé** depuis l'atelier.

Cause établie (point 2 du brief v0.61.3, `doc/redemarrage_v0_61_3.md`) : un
référentiel interne verrouillé lit son **instantané** (`referentiel_*`, écrit
au verrouillage : décision RI2 de la v0.54.0) et non plus l'atelier — c'est la
règle V2 de la vue d'ensemble, comme de tous les documents figés. Le référentiel
de 4e 2027-2028 a été verrouillé avant l'import des lots qui portent les
séances (clés `seances`, `seances_cours`, v0.59.2) : son instantané garde
`referentiel_objectifs.nb_seances = 0` pour tous les objectifs, alors que
l'atelier en a 90. Même chose pour le principal de 6e (verrouillé le
16 novembre) quand ses lots porteront leurs séances.

Décisions :

  - S1 Les séances (et les semaines qu'on en déduit) sont des **données de
    progression**, pas de contenu : un référentiel figé peut les reprendre de
    l'atelier sans être déverrouillé (déverrouiller retirerait l'instantané et
    la publication figée ; reverrouiller recopierait les PDF figés).
  - S2 Seuls changent `referentiel_objectifs.nb_seances` (objectif présent
    dans l'atelier, même séquence, même code, même partie) et
    `referentiel_parties.nb_seances_R_AE` (séances de révision et d'approche
    de la partie au principal ; somme des objectifs pour une mise en route :
    RI4). Rien d'autre : intitulés, critères, parties, séquences, thèmes,
    documents, PDF figés (`_verrouille\`, `_publication\`), trace du
    verrouillage, état et dates du référentiel ne bougent pas. Un objectif
    absent de l'atelier ou déplacé de partie est signalé et gardé ; un objectif
    nouveau dans l'atelier est signalé, jamais ajouté (contenu figé).
  - S3 Référentiels concernés : internes, verrouillés ou utilisés, dont
    l'instantané a été écrit par l'atelier (`instantane = 'atelier'`). Refus
    motivé sinon : modifiable (il lit déjà l'atelier), externe (séances
    saisies dans le référentiel), instantané historique (import), structure
    archivée (aucune séquence commune : 2025_N11b).
  - S4 Aperçu d'abord (`appliquer=False`), puis application explicite :
    bouton « Actualiser les séances » de l'atelier Référentiel (aperçu puis
    confirmation) ou `outils/actualiser_seances_referentiel.py` (essai à blanc,
    puis `--apply` avec sauvegarde). Idempotent : un second passage répond
    « rien à actualiser ».
  - S5 La publication suit l'instantané : la publication figée du
    référentiel (`referentiels\<id>\_publication\referentiel.json`, resservie
    telle quelle à chaque paquet) reçoit les mêmes séances — et seulement
    elles — puis son empreinte est recalculée (copie de l'ancienne gardée à
    côté : `referentiel_avant_seances_<date>.json`). Le prochain paquet porte
    donc les nouvelles séances (« mise à jour » côté classe, avec le détail
    des durées) ; une progression déjà créée n'est pas recalculée.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

ETATS_FIGES = ("verrouille", "utilise")


class SeancesErreur(ValueError):
    pass


def _nb(x) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def _fmt(x: float) -> str:
    x = float(x or 0)
    return str(int(x)) if x.is_integer() else f"{x:g}".replace(".", ",")


def _ref(conn, ref_id: str) -> dict:
    r = conn.execute("SELECT * FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    if r is None:
        raise SeancesErreur(f"Référentiel introuvable : {ref_id}")
    return dict(r)


def _atelier(conn, ref: dict) -> tuple[dict, dict]:
    """({(seq, code): (séances, partie)}, {(seq, partie): durée}) de l'atelier,
    dans le périmètre du référentiel (même lecture que l'instantané RI2)."""
    from services.mises_en_route_6e import est_sequence_mer
    from services.referentiels_internes import sequences_du_perimetre
    objs, parties = {}, {}
    for s in sequences_du_perimetre(conn, ref["niveau"], ref.get("type_ref") or "principal"):
        for p in conn.execute("SELECT id, numero, nb_seances_R_AE FROM sequence_parties "
                              "WHERE sequence_par_niveau_id = ? ORDER BY numero",
                              (s["sn_id"],)).fetchall():
            somme = 0.0
            for o in conn.execute("SELECT code, nb_seances FROM objectifs WHERE partie_id = ?",
                                  (p[0],)).fetchall():
                objs[(s["code"], o[0])] = (_nb(o[1]), int(p[1]))
                somme += _nb(o[1])
            parties[(s["code"], int(p[1]))] = somme if est_sequence_mer(s["code"]) \
                else _nb(p[2])
    return objs, parties


def ecarts(conn: sqlite3.Connection, ref_id: str) -> dict:
    """Aperçu : ce qu'« Actualiser les séances » changerait (rien n'est écrit)."""
    ref = _ref(conn, ref_id)
    from services.referentiel_principal_externe import nom_calcule
    from services.referentiels_internes import INSTANTANE_ATELIER, instantane_du_referentiel
    out = {"referentiel": ref_id, "nom": nom_calcule(ref), "niveau": ref["niveau"],
           "etat": ref.get("etat") or "", "applicable": False, "raison": "",
           "objectifs": [], "parties": [], "signalements": [],
           "seances_instantane": 0.0, "seances_apres": 0.0}
    if (ref.get("source") or "interne") == "externe":
        out["raison"] = ("référentiel externe : ses séances sont celles saisies dans le "
                         "référentiel, pas celles de l'atelier")
        return out
    if ref.get("etat") not in ETATS_FIGES:
        out["raison"] = ("référentiel modifiable (en cours ou validé) : il lit déjà les "
                         "séances de l'atelier, rien à actualiser")
        return out
    if instantane_du_referentiel(conn, ref_id) != INSTANTANE_ATELIER:
        out["raison"] = ("instantané d'origine historique (import) : il ne correspond pas à "
                         "l'atelier, ses séances ne sont pas reprises")
        return out
    objs_at, parties_at = _atelier(conn, ref)
    snap_o = conn.execute("SELECT seq_code, code, partie_numero, nb_seances FROM "
                          "referentiel_objectifs WHERE referentiel_id = ? "
                          "ORDER BY seq_code, partie_numero, code", (ref_id,)).fetchall()
    snap_p = conn.execute("SELECT seq_code, numero, nb_seances_R_AE FROM referentiel_parties "
                          "WHERE referentiel_id = ? ORDER BY seq_code, numero",
                          (ref_id,)).fetchall()
    seqs_snap = {r[0] for r in snap_o} | {r[0] for r in snap_p}
    seqs_at = {k[0] for k in objs_at} | {k[0] for k in parties_at}
    if not seqs_snap & seqs_at:
        out["raison"] = ("aucune séquence de l'instantané n'est dans l'atelier (structure "
                         "archivée) : rien à reprendre")
        return out
    out["applicable"] = True
    avant_total = apres_total = 0.0
    cles_snap = set()
    for seq, code, num, nb in snap_o:
        cles_snap.add((seq, code))
        avant_total += _nb(nb)
        at = objs_at.get((seq, code))
        if at is None:
            out["signalements"].append(f"{seq}-{code} : absent de l'atelier, séances gardées "
                                       f"({_fmt(_nb(nb))})")
            apres_total += _nb(nb)
            continue
        if at[1] != int(num):
            out["signalements"].append(f"{seq}-{code} : en partie {at[1]} dans l'atelier, "
                                       f"{num} dans l'instantané (contenu figé : gardé)")
            apres_total += _nb(nb)
            continue
        apres_total += at[0]
        if at[0] != _nb(nb):
            out["objectifs"].append({"sequence": seq, "code": code, "partie": int(num),
                                     "avant": _nb(nb), "apres": at[0]})
    for (seq, code), (nb, num) in sorted(objs_at.items()):
        if seq in seqs_snap and (seq, code) not in cles_snap:
            out["signalements"].append(f"{seq}-{code} : nouveau dans l'atelier ({_fmt(nb)} "
                                       "séance(s)), non ajouté (contenu figé)")
    for seq, num, nb in snap_p:
        at = parties_at.get((seq, int(num)))
        if at is not None and at != _nb(nb):
            out["parties"].append({"sequence": seq, "partie": int(num), "avant": _nb(nb),
                                   "apres": at})
    out["seances_instantane"], out["seances_apres"] = avant_total, apres_total
    return out


def nb_changements(e: dict) -> int:
    return len(e.get("objectifs", [])) + len(e.get("parties", []))


def actualiser(conn: sqlite3.Connection, ref_id: str, appliquer: bool = False) -> dict:
    """Aperçu (défaut) ou application (S2) ; ne committe pas : l'appelant
    committe, puis appelle `actualiser_publication` (S5).
    `appliquer` sur un référentiel refusé : SeancesErreur avec la raison."""
    e = ecarts(conn, ref_id)
    e["applique"] = False
    e["publication"] = ""
    if not appliquer:
        return e
    if not e["applicable"]:
        raise SeancesErreur(f"{ref_id} : {e['raison']}")
    for o in e["objectifs"]:
        conn.execute("UPDATE referentiel_objectifs SET nb_seances = ? WHERE referentiel_id = ? "
                     "AND seq_code = ? AND code = ? AND partie_numero = ?",
                     (o["apres"], ref_id, o["sequence"], o["code"], o["partie"]))
    for p in e["parties"]:
        conn.execute("UPDATE referentiel_parties SET nb_seances_R_AE = ? WHERE referentiel_id "
                     "= ? AND seq_code = ? AND numero = ?",
                     (p["apres"], ref_id, p["sequence"], p["partie"]))
    e["applique"] = bool(nb_changements(e))
    return e


def actualiser_publication(conn, ref_id: str, data_dir: Path | str) -> str:
    """S5 (après le commit de `actualiser`) — Séances de la publication figée reprises de l'instantané (objectifs,
    durée des parties, séances saisies sur la partie), empreinte recalculée.
    Retourne ce qui a été fait (texte court ; '' sans publication figée)."""
    from services import format_referentiel as fmt
    chemin = fmt._chemin_publication(Path(data_dir), ref_id)
    if not chemin.is_file():
        return ""
    doc = json.loads(chemin.read_text(encoding="utf-8"))
    objs = {(r[0], r[1]): r[2] for r in conn.execute(
        "SELECT seq_code, code, nb_seances FROM referentiel_objectifs WHERE referentiel_id = ?",
        (ref_id,))}
    parties = {(r[0], int(r[1])): r[2] for r in conn.execute(
        "SELECT seq_code, numero, nb_seances_R_AE FROM referentiel_parties WHERE "
        "referentiel_id = ?", (ref_id,))}
    for s in doc.get("sequences", []):
        for p in s.get("parties", []):
            for o in p.get("objectifs", []):
                if (s["code"], o["code"]) in objs:
                    o["nb_seances"] = fmt._nombre(objs[(s["code"], o["code"])])
            p["nb_seances"] = fmt._nombre(sum(o["nb_seances"] for o in p.get("objectifs", [])))
            if "nb_seances_saisie" in p and (s["code"], int(p["numero"])) in parties:
                p["nb_seances_saisie"] = fmt._nombre(parties[(s["code"], int(p["numero"]))])
    avant = doc.get("empreinte", "")
    doc["empreinte"] = fmt.empreinte(doc)
    if doc["empreinte"] == avant:
        return "publication figée : déjà à jour"
    erreurs = fmt.valider(doc)
    if erreurs:
        raise SeancesErreur("publication figée invalide après actualisation : "
                            + " ; ".join(erreurs[:3]))
    copie = chemin.with_name(f"referentiel_avant_seances_{datetime.now():%Y-%m-%d_%H%M%S}.json")
    copie.write_bytes(chemin.read_bytes())
    tmp = chemin.with_suffix(".tmp")
    tmp.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(chemin)
    return f"publication figée mise à jour (ancienne : {copie.name})"


def texte(e: dict) -> str:
    """Rapport lisible (outil en ligne de commande, journal)."""
    L = [f"Référentiel {e['referentiel']} — {e['nom']} (état : {e['etat']})"]
    if not e["applicable"]:
        L.append(f"  Rien à faire : {e['raison']}.")
        return "\n".join(L)
    n = nb_changements(e)
    L.append(f"  Séances de l'instantané : {_fmt(e['seances_instantane'])} → "
             f"{_fmt(e['seances_apres'])} (objectifs, d'après l'atelier)")
    if not n:
        L.append("  Rien à actualiser : l'instantané a déjà les séances de l'atelier.")
    if e["objectifs"]:
        L.append(f"  {len(e['objectifs'])} objectif(s) dont les séances changent :")
        L += [f"    - {o['sequence']}-{o['code']} (partie {o['partie']}) : "
              f"{_fmt(o['avant'])} → {_fmt(o['apres'])}" for o in e["objectifs"]]
    if e["parties"]:
        L.append(f"  {len(e['parties'])} partie(s) dont les séances de révision et "
                 "d'approche (ou la durée d'une mise en route) changent :")
        L += [f"    - {p['sequence']} partie {p['partie']} : {_fmt(p['avant'])} → "
              f"{_fmt(p['apres'])}" for p in e["parties"]]
    if e["signalements"]:
        L.append(f"  {len(e['signalements'])} signalement(s) (rien n'est changé pour eux) :")
        L += [f"    ! {s}" for s in e["signalements"]]
    if e.get("publication"):
        L.append(f"  {e['publication'][0].upper()}{e['publication'][1:]}.")
    L.append("  Inchangés : intitulés, critères, parties, séquences, documents et PDF figés, "
             "trace du verrouillage, état du référentiel.")
    return "\n".join(L)
