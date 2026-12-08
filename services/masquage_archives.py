"""services/masquage_archives.py — v0.62.4 : préférence « Masquer ce qui est archivé ».

Demande de Laurent (8 décembre) : « avoir la possibilité dans les préférences de demander à
ce que tout ce qui est archivé soit masqué (dans les ateliers atomiques, les ateliers
d'assemblage, etc.) ». Audit et décisions : doc/redemarrage_v0_62_4.md.

Décisions :

  - MA1 Ce qui est « archivé » (recensement de la v0.62.4) :
      * une séquence d'archive `Xnn` (`codes_sequence.est_code_archive`) : structures de
        2025 archivées du cycle 4 (`archivages_structure`, v0.59.0), anciennes séquences
        de 6e (v0.52.0), anciennes mises en route M01–M07 devenues X21–X27 (v0.62.3) ;
        au niveau (`sequences_par_niveau`) comme au cycle (`sequences_du_cycle`) ;
      * tout ce qu'elle porte : atomes dont la séquence est `Xnn` (exercices, notions,
        méthodes, fiches de cours, cartes d'automatisme, cartes mentales, encarts),
        parties et objectifs (déjà hors de l'atelier Objectif), évaluations dont la
        séquence majoritaire des exercices est `Xnn` (même règle que le périmètre des
        référentiels internes, RI1) ;
      * un référentiel **annulé** (`referentiel_niveaux.etat = 'annule'`), seule forme
        d'archive des référentiels ; les référentiels figés (verrouillés, utilisés) restent.
    Pas d'archive ailleurs dans l'atelier : les thèmes n'en ont pas ; les mises en route
    `Mnn` sont vivantes ; années scolaires et salles archivées, envois archivés relèvent
    de l'appli de classe et des échanges (inchangés).
  - MA2 Préférence `masquer_archives` de `configuration.json` (comme la hauteur des zones
    LaTeX), **désactivée par défaut** : tant que Laurent ne la coche pas, rien ne change.
    Interface : Système › Préférences › Ateliers d'édition › Éléments archivés.
  - MA3 Bascule de session : « afficher les éléments archivés » le temps de la session
    (jusqu'au prochain démarrage de l'appli) sans toucher la préférence ; gardée sur
    l'application (`app.extensions`), jamais écrite.
  - MA4 Un seul filtre, côté serveur : `installer(app)` pose un `after_request` qui, quand
    le masquage est actif, retire les éléments archivés des réponses JSON des routes de
    liste recensées dans `REGLES` (listes, filtres, sélecteurs et arbres des ateliers, la
    Recherche) ; aucune route n'est retouchée. En-tête `X-Archives-Masquees` : nombre
    d'éléments retirés. Le rendu par lot (flux SSE) lit `actif()` dans son filtre.
  - MA5 Accès explicite : une demande qui nomme une séquence `Xnn` (paramètre
    `sequence=Xnn` d'une liste, du rendu par lot) n'est pas filtrée ; les lectures
    unitaires (lien direct vers un élément) ne sont jamais filtrées.
  - MA6 Inchangés : documents, compilations, imports, exports, publication, référentiels
    figés, appli de classe, tableau de bord ; les outils (`import_lot6e.py`, conversions)
    lisent la base directement et ignorent la préférence.
"""
from __future__ import annotations

import json

from services.codes_sequence import est_code_archive

CLE_PREFERENCE = "masquer_archives"
EXTENSION = "masquage_archives"
ENTETE = "X-Archives-Masquees"


# ── État (MA2, MA3) ─────────────────────────────────────────────────────────

def _config(app):
    from services.configuration import Configuration
    return Configuration(app.json_store.data_dir)


def preference(app) -> bool:
    """Préférence enregistrée (False par défaut)."""
    try:
        return bool(_config(app).get(CLE_PREFERENCE, False))
    except Exception:                                     # configuration illisible
        return False


def definir_preference(app, valeur: bool) -> None:
    _config(app).enregistrer({CLE_PREFERENCE: bool(valeur)})


def _session(app) -> dict:
    return app.extensions.setdefault(EXTENSION, {"affiche_session": False})


def affiche_session(app) -> bool:
    return bool(_session(app)["affiche_session"])


def definir_affiche_session(app, valeur: bool) -> None:
    _session(app)["affiche_session"] = bool(valeur)


def etat(app) -> dict:
    """{preference, affiche_session, actif} — `actif` : les archives sont masquées."""
    p, s = preference(app), affiche_session(app)
    return {"preference": p, "affiche_session": s, "actif": p and not s}


def actif(app=None) -> bool:
    if app is None:
        from flask import current_app
        app = current_app._get_current_object()
    return preference(app) and not affiche_session(app)


# ── Ce qui est archivé (MA1) ────────────────────────────────────────────────

def est_sequence_archivee(code) -> bool:
    return est_code_archive(code)


def est_referentiel_archive(ref: dict) -> bool:
    return (ref or {}).get("etat") == "annule"


# ── Règles par route de liste (MA4) ─────────────────────────────────────────
# Chaque règle reçoit la réponse décodée (et une connexion paresseuse) et renvoie
# (réponse filtrée, nombre d'éléments retirés). Les liens d'un élément (objectifs
# rattachés…) ne sont pas touchés : seul l'élément archivé disparaît.

def _liste(cle: str):
    def regle(data, _conn):
        if not isinstance(data, list):
            return data, 0
        garde = [x for x in data if not (isinstance(x, dict) and est_code_archive(x.get(cle)))]
        return garde, len(data) - len(garde)
    return regle


def _sous_liste(champ: str, predicat):
    def regle(data, _conn):
        if not isinstance(data, dict) or not isinstance(data.get(champ), list):
            return data, 0
        avant = data[champ]
        garde = [x for x in avant if not (isinstance(x, dict) and predicat(x))]
        return {**data, champ: garde}, len(avant) - len(garde)
    return regle


def _par_sequence(champ: str):
    """{champ: {code de séquence: [...]}} : les clés `Xnn` disparaissent."""
    def regle(data, _conn):
        if not isinstance(data, dict) or not isinstance(data.get(champ), dict):
            return data, 0
        d = data[champ]
        retire = [k for k in d if est_code_archive(k)]
        n = sum(len(d[k]) if isinstance(d[k], list) else 1 for k in retire)
        return {**data, champ: {k: v for k, v in d.items() if k not in retire}}, n
    return regle


def _recherche(data, _conn):
    """{type: [atomes], total} : atomes d'archive retirés, total recalculé."""
    if not isinstance(data, dict):
        return data, 0
    out, n, total = {}, 0, 0
    for k, v in data.items():
        if k == "total":
            continue
        if isinstance(v, list):
            garde = [x for x in v if not (isinstance(x, dict) and est_code_archive(x.get("sequence")))]
            n += len(v) - len(garde)
            total += len(garde)
            out[k] = garde
        else:
            out[k] = v
    if "total" in data:
        out["total"] = total
    return out, n


def _evaluations(data, conn):
    """{evaluations: [...]} : évaluations dont la séquence majoritaire est `Xnn`."""
    if not isinstance(data, dict) or not isinstance(data.get("evaluations"), list):
        return data, 0
    from services.referentiels_internes import sequence_majoritaire_evaluation
    c = conn()
    avant = data["evaluations"]
    garde = [e for e in avant if not (isinstance(e, dict) and e.get("id") and est_code_archive(
        sequence_majoritaire_evaluation(c, e["id"])))]
    return {**data, "evaluations": garde}, len(avant) - len(garde)


_seq_code = lambda x: est_code_archive(x.get("code"))          # noqa: E731
_seq_sequence = lambda x: est_code_archive(x.get("sequence"))  # noqa: E731

#: Routes de liste filtrées (nom d'endpoint Flask → règle). Toute nouvelle liste
#: d'atelier s'ajoute ici ; un test vérifie que chaque endpoint existe.
REGLES = {
    # Ateliers atomiques (listes de la barre latérale, mode « toutes les séquences »)
    "atomes.api_get_exercices": _liste("sequence"),
    "atomes.api_get_notions": _liste("sequence"),
    "atomes.api_get_methodes": _liste("sequence"),
    "fiches_resume.api_lister_fiches": _liste("sequence"),
    "cartes_automatisme.api_lister": _liste("sequence"),
    "encarts.api_lister": _liste("sequence"),
    "objectifs_atelier.api_lister": _liste("sequence"),
    "livret_sequence.api_cartes_mentales_niveau": _sous_liste("sequences", _seq_sequence),
    "evaluations.api_lister": _evaluations,
    "evaluations.api_exos_disponibles": _par_sequence("par_sequence"),
    "cartes_automatisme.api_objectifs_disponibles": _sous_liste("objectifs", _seq_sequence),
    # Sélecteurs de séquence (barre des ateliers, précédences) et atelier Séquence du cycle
    "cycle.api_lister_sequences": _sous_liste("sequences", _seq_code),
    "sequences_du_cycle.api_lister_sequences_detail": _sous_liste("sequences", _seq_code),
    # Ateliers d'assemblage : Séquence (liste du niveau), Référentiel (annulés)
    "v2_edition.api_lister_sequences_etats": _sous_liste("sequences", _seq_code),
    "referentiels.api_lister": _sous_liste("referentiels", est_referentiel_archive),
    # Recherche
    "recherche.api_recherche": _recherche,
}


def demande_explicite(args) -> bool:
    """MA5 — La requête nomme une séquence d'archive : pas de filtre."""
    return est_code_archive((args.get("sequence") or "").strip())


def filtrer(endpoint: str, data, conn_fabrique):
    """(données filtrées, nombre retiré) selon la règle de l'endpoint (sans règle : inchangé)."""
    regle = REGLES.get(endpoint)
    if regle is None:
        return data, 0
    return regle(data, conn_fabrique)


def installer(app) -> None:
    """MA4 — Le filtre central : un `after_request` sur les routes de `REGLES`."""
    from flask import request

    @app.after_request
    def _masquer_archives(rep):
        if (request.method != "GET" or rep.status_code != 200 or rep.direct_passthrough
                or rep.mimetype != "application/json" or request.endpoint not in REGLES):
            return rep
        if not actif(app) or demande_explicite(request.args):
            return rep
        data = rep.get_json(silent=True)
        if data is None:
            return rep
        ouverte = []

        def conn():
            if not ouverte:
                cm = app.json_store._conn()
                ouverte.append((cm, cm.__enter__()))
            return ouverte[0][1]
        try:
            data, n = filtrer(request.endpoint, data, conn)
        finally:
            for cm, _c in ouverte:
                cm.__exit__(None, None, None)
        if n:                                   # rien retiré : réponse laissée telle quelle
            rep.set_data(app.json.response(data).get_data())
        rep.headers[ENTETE] = str(n)
        return rep
