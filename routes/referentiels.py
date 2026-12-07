"""
routes/referentiels.py — API REST des référentiels de niveau.

Endpoints :
  GET    /api/referentiels?niveau=N10
        → liste triée par version décroissante.
  POST   /api/referentiels/coquille  body {niveau, description?}
        → crée une coquille en_cours (v0.13.5.1).
  DELETE /api/referentiels/<ref_id>
        → supprime un référentiel en_cours uniquement (v0.13.5.1).
  POST   /api/referentiels/<ref_id>/figer  body {force_confirme: bool}
        → fait passer un valide à fige, écarte les concurrents (v0.13.5.1
          minimal : sans compilation PDF, voir v0.13.5.3 pour effets complets).
  GET    /api/referentiels/<ref_id>/arbre
        → arbre séquence → partie → objectif → atomes du niveau du
          référentiel, pour le tableau de bord de l'atelier (v0.13.5.1).
"""

import datetime
import sqlite3

from flask import Blueprint, request, jsonify, current_app

from services import referentiels as svc

bp = Blueprint("referentiels", __name__)


def _store():
    return current_app.json_store


# Note : SqliteStore._conn() est un context manager (@contextmanager).
# Les routes ci-dessous l'utilisent via `with store._conn() as conn:`
# pour récupérer la vraie connection sqlite3.


# ── Lister ────────────────────────────────────────────────────────────────────

@bp.route("/api/referentiels", methods=["GET"])
def api_lister():
    """
    Liste les référentiels.
    Query :
      niveau (optionnel) : filtre par niveau (N10, N11, N12…).
                           Si absent, retourne la liste complète.
      etats  (optionnel) : liste d'états séparés par des virgules
                           (ex. `verrouille,utilise`). Si présent, ne
                           retourne que les référentiels dont l'état est
                           dans cette liste. Utilisé par l'atelier
                           Progression (v0.19.1) qui ne peut s'appuyer que
                           sur des référentiels `verrouille` ou `utilise`.
    Retour : { referentiels: [{id, niveau, version, description, etat,
                                date_debut, date_fin}, ...] }
    Le plus récent (version décroissante) est en tête pour chaque niveau.
    """
    niveau = request.args.get("niveau", "").strip()
    etats_param = request.args.get("etats", "").strip()
    # Ensemble d'états autorisés (vide → pas de filtre par état).
    etats_filtre = {
        e.strip() for e in etats_param.split(",") if e.strip()
    } if etats_param else None
    store = _store()

    if niveau:
        refs = svc.lister_par_niveau(store, niveau)
    else:
        tous = list(store.lister_referentiels())
        tous.sort(key=lambda r: (r.get("niveau", ""),
                                 r.get("version", "")),
                  reverse=False)
        tous.sort(key=lambda r: (r.get("niveau", ""),
                                 -int(r.get("version") or "0")
                                   if (r.get("version") or "").isdigit()
                                   else 0))
        refs = [
            {"id":          r.get("id"),
             "niveau":      r.get("niveau"),
             "version":     r.get("version"),
             "description": r.get("description", ""),
             "etat":        r.get("etat", ""),
             "date_debut":  r.get("date_debut"),
             "date_fin":    r.get("date_fin")}
            for r in tous
        ]

    # v0.19.1 — Filtre par état (post-filtrage, après l'éventuelle maj lazy
    # de lister_par_niveau, pour que les états reflètent l'éligibilité courante).
    if etats_filtre is not None:
        refs = [r for r in refs if r.get("etat", "") in etats_filtre]

    # v0.48.4 — `type=principal|mer` : filtre par type de référentiel.
    type_f = request.args.get("type", "").strip()
    if type_f:
        refs = [r for r in refs if (r.get("type_ref") or "principal") == type_f]

    # v0.48.2 — `externes=1` (progression principale) : ajoute les
    # référentiels principaux externes du niveau, utilisables dès leur
    # création (même incomplets), quel que soit leur état sauf « annulé ».
    if niveau and request.args.get("externes") == "1":
        from services import referentiel_principal_externe as rpe
        with store._conn() as conn:
            for r in rpe.lister(conn, niveau, type_ref=(type_f or None)):
                refs.append({"id": r["id"], "niveau": r["niveau"], "version": r["version"],
                             "description": r.get("description", ""), "etat": r["etat"],
                             "date_debut": r.get("date_debut"), "date_fin": r.get("date_fin"),
                             "source": "externe", "nom": r["nom"],
                             "type_ref": r.get("type_ref") or "principal"})

    return jsonify({"referentiels": refs})


# v0.62.3 (modèle unique, décisions du 6 décembre 22 h 40) — message commun aux refus de
# création d'un référentiel de mises en route (interne ou externe).
MESSAGE_PLUS_DE_MER = ("Plus de référentiel de mises en route (modèle unique, v0.62.3) : un seul "
                       "référentiel par niveau, avec tous ses objectifs ; choisir son mode de "
                       "mise en route (aucune, cartes d'automatisme ou objectifs traités en "
                       "MER). Les référentiels de mises en route existants restent lisibles et "
                       "publiables.")


# ── v0.13.5.1 — Création coquille ─────────────────────────────────────────────

@bp.route("/api/referentiels/coquille", methods=["POST"])
def api_creer_coquille():
    """
    Crée une coquille de référentiel à l'état `en_cours`.
    Body JSON : { niveau: str, description?: str, type_ref?: str,
                  gabarit?: 'cycle4' | 'sixieme' (v0.52.1),
                  annee?: '2027' | '2027-2028' (v0.59.0 : année en cours ou suivante ; v0.61.2 : ou la suivante encore),
                  cartes_automatisme?: bool (v0.59.0 : option du modèle Fiches) }
    Retour : 201 + { ref: {id, niveau, version, etat, ...} }
             400 si niveau manquant.
             409 si conflit unique (cas extrême : >25 référentiels même
                  niveau-année).
    """
    body = request.get_json(silent=True) or {}
    niveau = (body.get("niveau") or "").strip()
    description = (body.get("description") or "").strip()

    if not niveau:
        return jsonify({"error": "niveau obligatoire"}), 400

    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    from services import gabarits_documents as gd
    gabarit = body.get("gabarit") or None
    if gabarit is not None and gabarit not in gd.GABARITS:
        return jsonify({"error": f"Gabarit de documents inconnu : {gabarit!r}"}), 400
    # v0.62.3 (modèle unique) — plus de référentiel de mises en route à créer : un seul
    # référentiel par niveau, dont le mode de mise en route décide.
    if (body.get("type_ref") or "principal") != "principal":
        return jsonify({"error": MESSAGE_PLUS_DE_MER, "code": "modele_unique"}), 400

    # v0.59.0 (D4) — option « cartes d'automatisme » : modèle Fiches seulement
    # (au modèle « Notions et méthodes », les cartes comptent déjà).
    cartes = bool(body.get("cartes_automatisme"))
    gab_effectif = gabarit or gd.gabarit_par_defaut(niveau)
    if cartes and not gd.est_modele_fiches(gab_effectif):
        return jsonify({"error": "L'option « cartes d'automatisme » ne concerne que le modèle "
                                 "« Fiches de cours par objectif » (au modèle « Notions et "
                                 "méthodes », les cartes comptent déjà)."}), 400
    from services import mise_en_route_referentiel as mer
    mode_demande = mer.normaliser_mode(body.get("mise_en_route"))
    # v0.62.3 (MU1, MU3) — les trois modes s'excluent : « cartes » pose l'option
    # cartes au modèle Fiches ; l'option cartes avec un autre mode est refusée.
    if cartes and mode_demande in ("aucune", "objectifs_mer"):
        return jsonify({"error": "Cartes d'automatisme et mode de mise en route « "
                                 + mer.LIBELLES[mode_demande] + " » s'excluent : choisir le "
                                 "mode « cartes d'automatisme »."}), 400
    if mode_demande == "cartes" and gd.est_modele_fiches(gab_effectif):
        cartes = True
    with store._conn() as conn:
        # v0.60.1 (D18b) — mode de mise en route contrôlé AVANT la création
        # (creer_coquille valide sa transaction) : un refus ne crée rien.
        if body.get("mise_en_route"):
            mer.migrer(conn)
            try:
                mer.valider(conn, None, body.get("mise_en_route"),
                            body.get("mer_referentiel"), niveau=niveau,
                            gabarit=gab_effectif, source="interne")
            except mer.MiseEnRouteErreur as e:
                return jsonify({"error": str(e)}), 400
        try:
            ref = svc.creer_coquille(conn, niveau, description,
                                     type_ref=(body.get("type_ref") or "principal"),
                                     annee=body.get("annee"))
            # v0.52.1 — gabarit de documents choisi à la création (liste
            # préremplie selon le niveau ; absent → valeur du niveau).
            ref["gabarit_documents"] = gd.poser_a_la_creation(
                conn, ref["id"], niveau, gabarit)
            from services import fiches_cycle4 as fc4
            ref["cartes_automatisme"] = fc4.poser_option_cartes(conn, ref["id"], cartes)
            # v0.60.1 (D18b) — mode de mise en route d'un principal, choisi à la
            # création (option cartes sans choix explicite : « cartes »).
            if (body.get("type_ref") or "principal") == "principal":
                mode = body.get("mise_en_route")
                if mode is None and cartes:
                    mode = "cartes"
                if mode:
                    m = mer.poser(conn, ref["id"], mode, body.get("mer_referentiel"),
                                  creation=True)
                    ref["mise_en_route"], ref["mer_referentiel"] = m["mode"], m["mer"]
            conn.commit()
        except ValueError as e:
            conn.rollback()                   # v0.60.1 : rien de créé à moitié
            return jsonify({"error": str(e)}), 400
        except RuntimeError as e:
            return jsonify({"error": str(e)}), 409
        except sqlite3.IntegrityError as e:
            return jsonify({"error": f"conflit BDD : {e}"}), 409

    return jsonify({"ref": ref}), 201


# ── v0.60.1 (D18) — Mode de mise en route d'un référentiel principal ─────────

@bp.route("/api/referentiels/mises-en-route", methods=["GET"])
def api_referentiels_mer():
    """Référentiels de MER d'un niveau (?niveau=N09), pour la saisie du mode."""
    from services import mise_en_route_referentiel as mer
    niveau = (request.args.get("niveau") or "").strip()
    with _store()._conn() as conn:
        # v0.62.3 (MU1) — plus de référentiel de MER à choisir (liste vide).
        return jsonify({"mers": [],
                        "modes": [{"valeur": "", "libelle": mer.LIBELLES[""]}]
                        + [{"valeur": m, "libelle": mer.LIBELLES[m]} for m in mer.MODES]})


@bp.route("/api/referentiels/<ref_id>/mise-en-route", methods=["GET"])
def api_mise_en_route(ref_id):
    """{mode, mer, libelle, modifiable, mers: [{id, version, source, etat}]}."""
    from services import mise_en_route_referentiel as mer
    store = _store()
    with store._conn() as conn:
        mer.migrer(conn)
        r = conn.execute("SELECT niveau, etat, COALESCE(type_ref, 'principal') FROM "
                         "referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
        if r is None:
            return jsonify({"error": "introuvable"}), 404
        return jsonify({**mer.editeur(conn, ref_id), "etat": r[1]})


@bp.route("/api/referentiels/<ref_id>/mise-en-route/consequences", methods=["GET"])
def api_mise_en_route_consequences(ref_id):
    """v0.62.3 (MU4) — ?mode=… : ce que ce mode ignorerait (rien n'est effacé)."""
    from services import mise_en_route_referentiel as mer
    with _store()._conn() as conn:
        mer.migrer(conn)
        if conn.execute("SELECT 1 FROM referentiel_niveaux WHERE id = ?",
                        (ref_id,)).fetchone() is None:
            return jsonify({"error": "introuvable"}), 404
        return jsonify(mer.consequences(conn, ref_id, request.args.get("mode") or ""))


@bp.route("/api/referentiels/<ref_id>/mise-en-route", methods=["PUT"])
def api_poser_mise_en_route(ref_id):
    """Body : {mode: '' | 'aucune' | 'cartes' | 'objectifs_mer' ('progression' lu
    'objectifs_mer', v0.62.3)}. 409 si le référentiel est figé (verrouillé, utilisé) ou
    annulé. Réponse : `lire` + `avertissements` (ce qui est désormais ignoré)."""
    from services import mise_en_route_referentiel as mer
    b = request.get_json(silent=True) or {}
    store = _store()
    with store._conn() as conn:
        try:
            m = mer.poser(conn, ref_id, b.get("mode"), b.get("mer"))
        except mer.MiseEnRouteErreur as e:
            return jsonify({"error": str(e), "code": e.code}), e.statut
        conn.commit()
    return jsonify(m)


# ── v0.54.0 — Aperçu avant création ─────────────────────────────────────────

@bp.route("/api/referentiels/apercu-creation", methods=["GET"])
def api_apercu_creation():
    """v0.54.0 (RI10) — Ce que contiendra un référentiel interne avant sa
    création : type (principal / mises en route), modèle, nombre de
    séquences, parties, objectifs, documents du catalogue, état de
    préparation (séquences validées, atomes et évaluations non validés).
    Query : niveau, type_ref (principal | mer), gabarit (cycle4 | sixieme).
    Lecture seule. 400 si niveau absent ou type inconnu."""
    niveau = (request.args.get("niveau") or "").strip()
    type_ref = (request.args.get("type_ref") or "principal").strip()
    gabarit = (request.args.get("gabarit") or "").strip() or None
    cartes = (request.args.get("cartes") or "").strip() in ("1", "true", "oui")   # v0.59.0
    if not niveau:
        return jsonify({"error": "niveau obligatoire"}), 400
    from services import referentiels_internes as ri
    if type_ref not in ri.TYPES_REF:
        return jsonify({"error": f"Type de référentiel invalide : {type_ref!r}"}), 400
    store = _store()
    with store._conn() as conn:
        return jsonify({"apercu": ri.contenu(conn, niveau, type_ref, gabarit, cartes)})


# ── v0.13.5.1 — Suppression ──────────────────────────────────────────────────

@bp.route("/api/referentiels/<ref_id>", methods=["DELETE"])
def api_supprimer(ref_id):
    """
    Supprime un référentiel `en_cours`. Refuse les autres états.
    Retour : 204 si OK.
             404 si introuvable.
             409 si l'état n'est pas `en_cours`.
    """
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    with store._conn() as conn:
        try:
            svc.supprimer(conn, ref_id)
        except ValueError as e:
            msg = str(e)
            if "introuvable" in msg.lower():
                return jsonify({"error": msg}), 404
            return jsonify({"error": msg}), 409

    return "", 204


# ── v0.62.3 — Annulation explicite ─────────────────────────────────────────────

@bp.route("/api/referentiels/<ref_id>/annuler", methods=["POST"])
def api_annuler(ref_id):
    """v0.62.3 — Annule un référentiel en cours, validé ou verrouillé (interne ou
    externe) : état terminal `annule`, rien n'est effacé (`services.referentiels.
    annuler`). 200 + {id, etat_avant, etat} ; 404 introuvable ; 409 utilisé ou déjà
    annulé."""
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500
    with store._conn() as conn:
        try:
            res = svc.annuler(conn, ref_id)
        except ValueError as e:
            msg = str(e)
            return jsonify({"error": msg}), (404 if "introuvable" in msg.lower() else 409)
        conn.commit()
    return jsonify(res), 200


# ── v0.13.5.1 — Figer (transition d'état seule, pas de PDF) ──────────────────

@bp.route("/api/referentiels/<ref_id>/verrouiller", methods=["POST"])
@bp.route("/api/referentiels/<ref_id>/figer", methods=["POST"])
def api_verrouiller(ref_id):
    """v0.15.3 — Verrouille un référentiel `valide` (transition vers
    `verrouille`).

    L'ancien endpoint `/figer` est conservé en alias rétro-compat
    (Flask permet plusieurs URLs sur une même vue).

    1. Vérifie l'éligibilité (atomes/évals/docs).
    2. Liste les concurrents ; si présents et `force_confirme=False`,
       retourne `confirmation_requise: True` sans rien modifier.
    3. Génère la trace JSON dans `<ref>/_verrouille/trace.json`.
    4. Copie les PDF actifs dans `<ref>/_verrouille/pdfs/`.
    5. Annule les concurrents et passe le référentiel à `verrouille`
       + date_debut.

    Body JSON : { force_confirme?: bool }  default False.
    Retour :
      - 200 + {confirmation_requise: True, concurrents: [...]} si
        concurrents détectés et force_confirme=False.
      - 200 + {confirmation_requise: False, ref: {...},
               concurrents_annules: [...],
               verrouille: {dossier, trace, nb_pdfs_copies,
                            echecs_copie}} sinon.
      - 404 si introuvable.
      - 409 si état pas `valide` OU si non éligible (raisons remontées).
    """
    body = request.get_json(silent=True) or {}
    force_confirme = bool(body.get("force_confirme", False))

    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    from services.referentiel_figeage import verrouiller_complet
    from services.referentiel_documents_compilation import (
        _dossier_du_referentiel, lister_cibles_document,
    )

    with store._conn() as conn:
        try:
            res = verrouiller_complet(
                conn, ref_id,
                dossier_referentiel=_dossier_du_referentiel(store, ref_id),
                lister_cibles=lister_cibles_document,
                force_confirme=force_confirme,
            )
        except ValueError as e:
            msg = str(e)
            if "introuvable" in msg.lower():
                return jsonify({"error": msg}), 404
            return jsonify({"error": msg}), 409

    return jsonify(res), 200


def _refus_deverrouillage_archive(conn, ref_id: str) -> str:
    """v0.59.0 — Message de refus (vide = déverrouillage possible)."""
    r = conn.execute("SELECT niveau, version, source FROM referentiel_niveaux WHERE id = ?",
                     (ref_id,)).fetchone()
    if r is None or (r["source"] or "interne") == "externe":
        return ""
    from services.fiches_cycle4 import archivage
    a = archivage(conn, r["niveau"])
    if a is None:
        return ""
    try:
        an_ref = int(str(r["version"])[:4])
        fait = datetime.date.fromisoformat(a["fait_le"][:10])
    except (TypeError, ValueError):
        return ""
    if an_ref > int(svc.calculer_annee_scolaire(fait)):
        return ""
    # v0.62.3 (CV6) — 6e : marque posée par la conversion des mises en route.
    quoi = ("la structure d'avant de N09 (mises en route converties)" if r["niveau"] == "N09"
            else f"la structure de 2025 de {r['niveau']}")
    return (f"Référentiel {ref_id} : {quoi} est archivée depuis "
            f"le {a['fait_le']} ({a['resume']}). Un déverrouillage recalculerait son instantané "
            "sur l'atelier, qui porte désormais la nouvelle structure : il reste verrouillé "
            "(il peut être annulé s'il ne sert pas).")


@bp.route("/api/referentiels/<ref_id>/deverrouiller", methods=["POST"])
def api_deverrouiller(ref_id):
    """v0.15.3 — Déverrouille un référentiel `verrouille` (transition
    vers `valide`).

    Action utilisateur (bouton « Déverrouiller » côté UI). Le dossier
    `_verrouille/` est conservé pour permettre un re-verrouillage rapide
    à l'identique. Il sera écrasé au prochain verrouillage.

    Refus si l'état n'est pas exactement `verrouille` (par exemple
    `utilise` : on ne peut pas déverrouiller si le référentiel est
    déjà attaché à au moins une progression).

    Retour :
      - 200 + {ref: {id, niveau, version, etat: 'valide'}}.
      - 404 si introuvable.
      - 409 si état différent de `verrouille`.
    """
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    with store._conn() as conn:
        # v0.59.0 (D1, point 16 de l'inventaire de l'étape 3) — un référentiel
        # interne d'une année antérieure ou égale à celle de l'archivage de la
        # structure de 2025 du niveau (2025_N11b) n'est plus déverrouillable :
        # son instantané serait recalculé sur l'atelier, où sa structure est
        # devenue une archive (X01…X15) et a laissé la place à la nouvelle.
        refus = _refus_deverrouillage_archive(conn, ref_id)
        if refus:
            return jsonify({"error": refus}), 409
        try:
            res = svc.deverrouiller(conn, ref_id)
        except ValueError as e:
            msg = str(e)
            if "introuvable" in msg.lower():
                return jsonify({"error": msg}), 404
            return jsonify({"error": msg}), 409
        # v0.54.0 (RI13) — Référentiel créé dans l'atelier : sa publication
        # figée (première exportation après verrouillage) est mise de côté,
        # sinon le prochain verrouillage resservirait l'ancien contenu.
        from services import referentiels_internes as ri
        if ri.instantane_du_referentiel(conn, ref_id) == ri.INSTANTANE_ATELIER:
            from services.referentiel_documents_compilation import _dossier_du_referentiel
            res["publication_mise_de_cote"] = ri.mettre_de_cote_publication(
                _dossier_du_referentiel(store, ref_id))
    return jsonify(res), 200


# ── v0.61.3 — Actualiser les séances d'un référentiel figé ──────────────────

@bp.route("/api/referentiels/<ref_id>/seances", methods=["GET"])
def api_seances_apercu(ref_id):
    """v0.61.3 (S4) — Aperçu de « Actualiser les séances » : séances de
    l'atelier différentes de l'instantané d'un référentiel figé
    (`services/seances_referentiel`). Rien n'est écrit."""
    from services import seances_referentiel as sr
    with _store()._conn() as conn:
        try:
            e = sr.actualiser(conn, ref_id)
        except sr.SeancesErreur as ex:
            return jsonify({"error": str(ex)}), 404
    e["nb_changements"] = sr.nb_changements(e)
    e["texte"] = sr.texte(e)
    return jsonify(e), 200


@bp.route("/api/referentiels/<ref_id>/seances/actualiser", methods=["POST"])
def api_seances_actualiser(ref_id):
    """v0.61.3 (S1-S5) — Reprend les séances de l'atelier dans l'instantané
    d'un référentiel verrouillé ou utilisé (et dans sa publication figée) ;
    rien d'autre ne change. 409 si le référentiel n'est pas concerné."""
    from services import seances_referentiel as sr
    store = _store()
    with store._conn() as conn:
        try:
            if conn.execute("SELECT 1 FROM referentiel_niveaux WHERE id = ?",
                            (ref_id,)).fetchone() is None:
                return jsonify({"error": f"Référentiel introuvable : {ref_id}"}), 404
            e = sr.actualiser(conn, ref_id, appliquer=True)
            conn.commit()
        except sr.SeancesErreur as ex:
            conn.rollback()
            return jsonify({"error": str(ex)}), 409
        if e["applique"]:
            try:
                e["publication"] = sr.actualiser_publication(conn, ref_id, store.data_dir)
            except sr.SeancesErreur as ex:
                e["publication"] = f"publication figée NON mise à jour ({ex})"
    e["nb_changements"] = sr.nb_changements(e)
    e["texte"] = sr.texte(e)
    return jsonify(e), 200


# ── v0.62.0 — Dépendances entre parties d'un niveau (atelier) ──────────────

def _ref_dependances(conn, ref_id):
    """(référentiel, None) ou (None, réponse d'erreur)."""
    r = conn.execute("SELECT id, niveau, etat, COALESCE(source, 'interne') AS source, "
                     "COALESCE(type_ref, 'principal') AS type_ref FROM referentiel_niveaux "
                     "WHERE id = ?", (ref_id,)).fetchone()
    if r is None:
        return None, (jsonify({"error": f"Référentiel introuvable : {ref_id}"}), 404)
    return dict(r), None


@bp.route("/api/referentiels/<ref_id>/dependances", methods=["GET"])
def api_dependances(ref_id):
    """v0.62.0 (DP1) — Parties du niveau du référentiel et leurs dépendances (onglet
    « Dépendances » de l'atelier Référentiel). Données de niveau : les mêmes pour tous les
    référentiels internes du niveau qui lisent l'atelier."""
    from services import dependances_parties as dp
    with _store()._conn() as conn:
        ref, err = _ref_dependances(conn, ref_id)
        if err:
            return err
        if ref["source"] == "externe":
            return jsonify({"referentiel": ref, "disponible": False, "parties": [],
                            "dependances": [],
                            "message": "Les dépendances entre parties se saisissent pour les "
                                       "référentiels internes (parties de l'atelier)."}), 200
        dp.migrer(conn)
        return jsonify({"referentiel": ref, "disponible": dp.disponible(conn),
                        "parties": dp.parties_du_niveau(conn, ref["niveau"], ref["type_ref"]),
                        "dependances": dp.lister(conn, ref["niveau"], ref["type_ref"]),
                        "fige": ref["etat"] in ("verrouille", "utilise")}), 200


@bp.route("/api/referentiels/<ref_id>/dependances", methods=["POST"])
def api_dependances_ajouter(ref_id):
    """v0.62.0 (DP2) — {partie_id, requise_id, objectif?, objectif_requis?, commentaire?}."""
    from services import dependances_parties as dp
    d = request.get_json(silent=True) or {}
    with _store()._conn() as conn:
        ref, err = _ref_dependances(conn, ref_id)
        if err:
            return err
        try:
            a = dp._partie(conn, d.get("partie_id") or "")
            if a is not None and a["niveau"] != ref["niveau"]:
                raise dp.DependanceErreur(f"{a['code']} n'est pas une partie du niveau "
                                          f"{ref['niveau']}")
            res = dp.ajouter(conn, d.get("partie_id") or "", d.get("requise_id") or "",
                             d.get("objectif"), d.get("objectif_requis"), d.get("commentaire"))
            conn.commit()
        except dp.DependanceErreur as e:
            conn.rollback()
            return jsonify({"error": str(e), "code": e.code}), e.statut
    return jsonify(res), 201


@bp.route("/api/dependances-parties/<int:dep_id>", methods=["DELETE"])
def api_dependances_retirer(dep_id):
    from services import dependances_parties as dp
    with _store()._conn() as conn:
        try:
            res = dp.retirer(conn, dep_id)
            conn.commit()
        except dp.DependanceErreur as e:
            return jsonify({"error": str(e), "code": e.code}), e.statut
    return jsonify({"retiree": res}), 200


@bp.route("/api/dependances-parties/<int:dep_id>", methods=["PATCH"])
def api_dependances_commentaire(dep_id):
    from services import dependances_parties as dp
    d = request.get_json(silent=True) or {}
    with _store()._conn() as conn:
        try:
            res = dp.modifier_commentaire(conn, dep_id, d.get("commentaire"))
            conn.commit()
        except dp.DependanceErreur as e:
            return jsonify({"error": str(e), "code": e.code}), e.statut
    return jsonify(res), 200


# ── v0.62.0 (E5) — Compléter la publication figée (format 1.8) ──────────────

@bp.route("/api/referentiels/<ref_id>/publication-1-8", methods=["GET"])
def api_publication_1_8_apercu(ref_id):
    """Aperçu : évaluations, cartes et dépendances que la publication figée recevrait.
    Rien n'est écrit."""
    from services import donnees_progression as dpg
    store = _store()
    with store._conn() as conn:
        try:
            e = dpg.completer_publication(conn, ref_id, store.data_dir)
        except dpg.DonneesErreur as ex:
            return jsonify({"error": str(ex)}), 404
    e["texte"] = dpg.texte_completer(e)
    return jsonify(e), 200


@bp.route("/api/referentiels/<ref_id>/publication-1-8/completer", methods=["POST"])
def api_publication_1_8_completer(ref_id):
    """Écrit les trois blocs dans la publication figée (copie gardée, empreinte
    recalculée) ; 409 si le référentiel n'est pas concerné."""
    from services import donnees_progression as dpg
    store = _store()
    with store._conn() as conn:
        try:
            e = dpg.completer_publication(conn, ref_id, store.data_dir, appliquer=True)
        except dpg.DonneesErreur as ex:
            return jsonify({"error": str(ex)}), 409
    if not e["applicable"]:
        return jsonify({**e, "error": e["raison"], "texte": dpg.texte_completer(e)}), 409
    e["texte"] = dpg.texte_completer(e)
    return jsonify(e), 200


# ── v0.15.3 — Lecture des données verrouillées ──────────────────────────────


@bp.route("/api/referentiels/<ref_id>/trace", methods=["GET"])
def api_trace_verrouillee(ref_id):
    """v0.15.3 — Retourne la trace JSON d'un référentiel verrouillé.

    Lit le fichier `data/referentiels/<ref_id>/_verrouille/trace.json`.

    Retour :
      - 200 + le contenu JSON brut (mime application/json) si trouvé.
      - 404 si référentiel introuvable OU si pas encore verrouillé
        (dossier `_verrouille/` absent).
    """
    import json as _json
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    from services.referentiel_documents_compilation import (
        _dossier_du_referentiel,
    )
    with store._conn() as conn:
        row = conn.execute(
            "SELECT id FROM referentiel_niveaux WHERE id = ?", (ref_id,)
        ).fetchone()
        if row is None:
            return jsonify({"error":
                            f"référentiel introuvable : {ref_id}"}), 404
        chemin = (_dossier_du_referentiel(store, ref_id)
                  / "_verrouille" / "trace.json")
        if not chemin.is_file():
            return jsonify({"error":
                            "trace verrouillée absente (référentiel "
                            "pas encore verrouillé ?)"}), 404
        try:
            trace = _json.loads(chemin.read_text(encoding="utf-8"))
        except Exception as e:
            return jsonify({"error":
                            f"trace illisible : {e}"}), 500
    return jsonify(trace), 200


@bp.route("/api/referentiels/<ref_id>/pdf/<nom_fichier>", methods=["GET"])
def api_pdf_verrouille(ref_id, nom_fichier):
    """v0.15.3 — Sert un PDF figé d'un référentiel verrouillé.

    Lit `data/referentiels/<ref_id>/_verrouille/pdfs/<nom_fichier>` et
    le sert tel quel.

    `nom_fichier` est restreint au pattern PDF métier seqenseigne
    (lettres, chiffres, underscores, point, `.pdf` à la fin) — pas de
    chemin relatif, pas de slash, par sécurité (anti-path-traversal).

    Retour :
      - 200 + body PDF (mime application/pdf).
      - 400 si nom_fichier invalide.
      - 404 si fichier absent.
    """
    import re as _re
    from flask import send_file

    # Anti path-traversal : nom autorisé = caractères alphanumériques,
    # underscores, tirets, point final `.pdf`.
    if not _re.match(r'^[A-Za-z0-9_\-]+\.pdf$', nom_fichier):
        return jsonify({"error": "nom de fichier invalide"}), 400

    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    from services.referentiel_documents_compilation import (
        _dossier_du_referentiel,
    )
    chemin = (_dossier_du_referentiel(store, ref_id)
              / "_verrouille" / "pdfs" / nom_fichier)
    if not chemin.is_file():
        return jsonify({"error":
                        f"PDF verrouillé introuvable : {nom_fichier}"}), 404
    return send_file(chemin, mimetype="application/pdf",
                     as_attachment=False, download_name=nom_fichier)


# ── v0.13.5.1 — Arbre du niveau pour tableau de bord ─────────────────────────

def _om_arbre(conn, om, ref_id: str, arbre: dict) -> dict:
    """v0.62.1 — {eligible, raison, modifiable} ; pose `traite_en_mer`,
    `test_court`, `exos_MER` et `manques_mer` sur chaque objectif (hors Cours)
    d'un référentiel éligible."""
    om.migrer(conn)
    ok, raison = om.eligibilite_referentiel(conn, ref_id)
    etat = conn.execute("SELECT etat FROM referentiel_niveaux WHERE id = ?",
                        (ref_id,)).fetchone()
    res = {"eligible": ok, "raison": raison,
           "modifiable": bool(ok and etat and etat[0] not in om.ETATS_FIGES)}
    if not ok:
        return res
    # v0.62.3 (CV2) — bouton « Cocher les objectifs issus des anciennes mises en route ».
    res["issus_a_cocher"] = om.nb_objectifs_issus_a_cocher(conn, ref_id)
    ids = om.ids_traites_en_mer(conn, ref_id)
    for s in (arbre or {}).get("sequences", []) or []:
        for p in s.get("parties", []) or []:
            for o in p.get("objectifs", []) or []:
                if o.get("est_cours") or o.get("mer"):
                    continue
                t = om.test_court(conn, o["id"])
                if t is None:                      # v0.62.3 (CV5) — test court de la partie
                    t = om.test_court_partage(conn, o["id"])
                    if t is not None:
                        t = {**t, "titre": t["titre"] + " (partagé)"}
                o["traite_en_mer"] = o["id"] in ids
                o["test_court"] = ({"type": "evaluation", "id": t["id"],
                                    "code": f"TC{t['numero']}", "titre": t["titre"],
                                    "etat_code": t["etat_code"]} if t else None)
                o["exos_MER"] = om.exercices_mer(conn, o["id"])
                o["manques_mer"] = (om.manques_objectif(conn, o["id"])
                                    if o["traite_en_mer"] else [])
    return res


@bp.route("/api/referentiels/<ref_id>/arbre", methods=["GET"])
def api_arbre(ref_id):
    """
    Retourne l'arbre séquence → partie → objectif → atomes pour le
    niveau du référentiel donné, pour alimenter le tableau de bord de
    l'atelier Référentiel.

    Lit les tables actives. Le contenu retourné reflète l'état courant
    de la BDD active, indépendamment de l'état du référentiel.

    Retour : { ref: {id, niveau, version, etat}, arbre: {...} }
             404 si référentiel introuvable.
    """
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    with store._conn() as conn:
        row = conn.execute(
            "SELECT id, niveau, version, etat, "
            "COALESCE(type_ref, 'principal') AS type_ref "
            "FROM referentiel_niveaux WHERE id = ?",
            (ref_id,),
        ).fetchone()
        if row is None:
            return jsonify({"error": f"référentiel introuvable : {ref_id}"}), 404
        niveau = row["niveau"]
        # v0.54.0 (RI1) — l'arbre du périmètre du référentiel (principal :
        # sans Xnn ni Mnn ; mises en route : les Mnn).
        arbre = svc.arbre_du_niveau(conn, niveau, row["type_ref"])
        # v0.62.1 (OM1) — objectifs traités en MER par CE référentiel : case de
        # l'éditeur, test court et exercices MER de l'objectif ; clés ajoutées
        # seulement quand le référentiel peut traiter des objectifs en MER.
        from services import objectifs_mer as _om
        mer = _om_arbre(conn, _om, ref_id, arbre)

        return jsonify({
            "objectifs_mer": mer,
            "ref": {
                "id":      row["id"],
                "niveau":  row["niveau"],
                "version": row["version"],
                "etat":    row["etat"],
            },
            "arbre": arbre,
        })


@bp.route("/api/referentiels/<ref_id>/parties", methods=["GET"])
def api_parties(ref_id):
    """
    v0.19.1 — Liste à plat des parties de séquence d'un référentiel figé,
    pour la barre latérale de l'atelier Progression (éléments posables sur
    le calendrier).

    Retour : { ref: {id, niveau, version, etat}, parties: [{seq_code,
              seq_numero, seq_nom, theme_code, partie_numero, nb_objectifs,
              nb_seances_prevues}, ...] }
             404 si référentiel introuvable.
    """
    store = _store()
    if not hasattr(store, "lister_parties_referentiel"):
        return jsonify({"error": "store ne supporte pas les parties"}), 501

    parties = store.lister_parties_referentiel(ref_id)
    if parties is None:
        return jsonify({"error": f"référentiel introuvable : {ref_id}"}), 404

    ref = store.lire_referentiel(ref_id) or {}
    mode_seances = ref.get("mode_seances", "par_objectif")
    # v0.19.1.4 — En mode 'par_serie' (modèle historique), joindre la matrice
    # des séances (niveau-cible × série) par (séquence, partie). Vide sinon.
    seances_par_serie = []
    if mode_seances == "par_serie" and hasattr(store, "lister_seances_par_serie"):
        seances_par_serie = store.lister_seances_par_serie(ref_id)
    return jsonify({
        "ref": {
            "id":           ref.get("id", ref_id),
            "niveau":       ref.get("niveau", ""),
            "version":      ref.get("version", ""),
            "etat":         ref.get("etat", ""),
            "mode_seances": mode_seances,
        },
        "parties": parties,
        "seances_par_serie": seances_par_serie,
    })


# ── v0.15.2.8 : éligibilité à la validation ─────────────────────────────────


@bp.route("/api/referentiels/<ref_id>/eligibilite_validation", methods=["GET"])
def api_eligibilite_validation(ref_id):
    """v0.15.2.8 — Diagnostic d'éligibilité à `valide` (lecture seule).

    Retourne le détail des critères : combien d'atomes non validés, par
    table, combien d'évaluations non validées, combien de documents
    non compilés ou périmés.

    NE MODIFIE PAS l'état du référentiel. Pour déclencher la transition
    (en plus du lazy automatique sur `lister_par_niveau`), utiliser le
    endpoint POST `/revalider`.

    Retour : { eligible, raisons, details, etat_courant, niveau }
             404 si référentiel introuvable.
    """
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    from services.referentiel_validation import evaluer_eligibilite_validation

    with store._conn() as conn:
        try:
            diag = evaluer_eligibilite_validation(conn, ref_id)
        except ValueError as e:
            return jsonify({"error": str(e)}), 404
    return jsonify(diag)


@bp.route("/api/referentiels/<ref_id>/revalider", methods=["POST"])
def api_revalider(ref_id):
    """v0.15.2.8 — Force le recalcul lazy de l'état (bouton manuel
    « Revérifier l'éligibilité » côté UI).

    Applique la transition d'état si applicable :
      - en_cours + éligible  → valide
      - valide   + non éligible → en_cours
      - fige, annule         → JAMAIS modifiés

    Retour : { etat: <nouvel_etat>, diagnostic: { eligible, raisons, ... } }
             404 si référentiel introuvable.
    """
    store = _store()
    if not hasattr(store, "_conn"):
        return jsonify({"error": "store non SQLite"}), 500

    from services.referentiel_validation import (
        evaluer_eligibilite_validation, maj_etat_lazy,
    )

    with store._conn() as conn:
        try:
            nouvel_etat = maj_etat_lazy(conn, ref_id)
            diag = evaluer_eligibilite_validation(conn, ref_id)
        except ValueError as e:
            return jsonify({"error": str(e)}), 404
    return jsonify({"etat": nouvel_etat, "diagnostic": diag})
