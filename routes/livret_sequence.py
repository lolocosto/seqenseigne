r"""
routes/livret_sequence.py — Génération du Livret de séquence (v0.11.2).

Expose :
  POST /api/v2/livret-sequence/<niveau>/<sequence>/rendu-tex
    body JSON optionnel : {"options": {...}, "gabarit": "cycle4"|"sixieme"}
    v0.52.1 : sans `gabarit`, celui du référentiel interne en cours du
    niveau, sinon celui du niveau (N09 → livret 6e) ; voir _gabarit_demande.
    → renvoie le source .tex (utile pour debug/inspection)

  GET  /api/v2/livret-sequence/<niveau>/<sequence>/mer  (v0.53.1)
    → parties et contrôle MR6 d'une séquence de mise en route (Mnn)

  GET  /api/v2/livret-sequence/<niveau>/<Mnn>/mer/tout-compiler  (v0.53.3)
  GET  /api/v2/livret-sequence/<niveau>/<Snn>/tout-compiler      (v0.54.2)
    → « Tout compiler » (flux SSE), archive et logs d'échec : mer/archive,
      mer/echec (communs)

  GET/PUT/DELETE /api/v2/livret-sequence/<niveau>/<Snn>/cartes-mentales[/<n>]  (v0.55.0)
    → cartes mentales de partie (liste, enregistrement, suppression) ;
      rendu PDF : rendu-pdf ou rendu-tex ?document=cartes_mentales
      &version=eleve|corrigee[&partie=n] (tout modèle ; atelier « Carte mentale »)
    v0.56.1 (atelier harmonisé, contrat d'AtelierEditeur) : POST …/cartes-mentales
      (créer, {numero}), GET / PATCH …/cartes-mentales/<n> (élément, enregistrement
      partiel), …/cartes-mentales/<n>/rendu-pdf[/info] et /rendu-tex
      (?version=eleve|corrigee&portee=partie|sequence)
    v0.56.2 : GET /api/v2/livret-sequence/<niveau>/cartes-mentales (toutes les
      séquences du niveau, atelier sans séquence choisie).

  v0.56.2 : toute route de compilation accepte ?sans_cache=1 (ignorer et
  remplacer le PDF en cache, services/cache_rendus.py), y compris les deux
  « Tout compiler ».

  POST /api/v2/livret-sequence/<niveau>/<sequence>/rendu-pdf
    body JSON optionnel : {"options": {...}}
    → compile et renvoie le PDF en application/pdf
      ou 422 JSON avec les erreurs de compilation
      ou 503 JSON si pdflatex introuvable / timeout

Le format `options` est piloté par services.livret_sequence.normaliser_options.
Cf. options_par_defaut() pour la structure complète. Une option absente vaut
True (toggle actif) — le caller peut donc envoyer juste `{}` pour le livret
« tout en un ».

Le mécanisme de cache de compilation (services/compilateur_pdf.py) est
réutilisé tel quel : la clé étant le hash sha256 du .tex, deux générations
identiques renverront le PDF depuis le cache. NB : le hash inclut les
options puisqu'elles font partie du .tex généré.
"""

from __future__ import annotations
from pathlib import Path

from flask import Blueprint, jsonify, request, current_app, Response

from services.livret_sequence import generer_livret_sequence, normaliser_options
from services.compilateur_pdf import compiler_atome
from services.configuration import Configuration
from services.cache_rendus import sans_cache_demande   # v0.56.2


bp = Blueprint('livret_sequence', __name__)


# ── Helpers (alignés sur routes/recap_cours.py) ──────────────────────────────

def _configuration() -> Configuration:
    if not hasattr(current_app, 'configuration'):
        current_app.configuration = Configuration(
            current_app.json_store.data_dir
        )
    return current_app.configuration


def _cache_dir() -> Path:
    return current_app.json_store.data_dir / 'cache_rendus'


def _racine_appli() -> Path:
    return Path(current_app.root_path)


_NIVEAUX_VALIDES = ('N09', 'N10', 'N11', 'N12')


def _valider_niveau_sequence(niveau: str, sequence: str):
    """Validation de surface : niveau dans la liste connue, sequence au
    format S01..S14. Le service lève une erreur si la combinaison
    niveau/sequence n'existe pas en BDD ; on laisse cette responsabilité
    au service plutôt que de re-vérifier ici (DRY).
    """
    if niveau not in _NIVEAUX_VALIDES:
        return jsonify({
            'error': f"niveau invalide : {niveau!r}",
            'valeurs_attendues': list(_NIVEAUX_VALIDES),
        }), 400
    # Format S01..S14 : on accepte un peu plus large pour ne pas avoir
    # à mettre à jour ici à chaque ajout de séquence en BDD.
    # v0.53.0 (MR5) — et M01…M07 : documents d'une séquence de mise en route.
    # v0.57.0 (L1) — et les codes de thème A1…F9 (services.codes_sequence).
    from services.codes_sequence import est_code_sequence
    if not est_code_sequence(sequence, mer=True, ancien_large=True):
        return jsonify({
            'error': f"sequence invalide : {sequence!r}",
            'format_attendu': "A1…F9 (code de thème), S<numero> (ex. S01, S14) "
                              "ou M<numero> (mise en route)",
        }), 400
    return None


def _options_depuis_request() -> dict:
    """Lit les options depuis le body JSON de la requête.

    Tolérant : si pas de body, body vide, ou pas de clé 'options', on
    retombe sur les défauts (livret « tout en un »). Si options est mal
    formé, normaliser_options absorbera les valeurs malformées.
    """
    if not request.is_json:
        return normaliser_options(None)
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return normaliser_options(None)
    return normaliser_options(payload.get('options'))


# ── v0.52.1 — Gabarit de documents (livret 6e) ──────────────────────────────

def _gabarit_demande(conn, niveau: str) -> str:
    """Décision R1 (v0.52.1) — gabarit du livret produit par l'atelier :
      1. paramètre explicite `gabarit` (body JSON ou query string) ;
      2. sinon le gabarit du référentiel interne principal « en_cours » le
         plus récent du niveau ;
      3. sinon la valeur proposée pour le niveau (N09 → sixieme, N10 à N12
         → cycle4).
    Sans paramètre, un niveau du cycle 4 dont aucun référentiel en cours
    n'a choisi « sixieme » produit donc le livret du cycle 4, comme avant."""
    from services import gabarits_documents as gd
    payload = request.get_json(silent=True) if request.is_json else None
    explicite = (payload or {}).get('gabarit') if isinstance(payload, dict) else None
    explicite = explicite or request.args.get('gabarit')
    if explicite:
        return gd.valider_gabarit(explicite)
    return gd.gabarit_atelier_du_niveau(conn, niveau)     # v0.52.2 : partagé


def _options_6e_depuis_request() -> dict:
    """Options du livret 6e : `options` du body (clés du cycle 4 ignorées),
    `version` aussi accepté en query string (?version=corrigee)."""
    payload = request.get_json(silent=True) if request.is_json else None
    opts = dict((payload or {}).get('options') or {}) if isinstance(payload, dict) else {}
    if request.args.get('version'):
        opts['version'] = request.args.get('version')
    return opts


def _options_mer_depuis_request() -> dict:
    """v0.53.0 (MR5) — options d'un document de mise en route : `options.mer`
    du body (document, version, par_page, exemplaires, sujet, test), les
    mêmes clés acceptées en query string (?document=planche&par_page=2)."""
    payload = request.get_json(silent=True) if request.is_json else None
    opts = {}
    if isinstance(payload, dict):
        o = payload.get('options') or {}
        if isinstance(o, dict) and isinstance(o.get('mer'), dict):
            opts.update(o['mer'])
    # v0.53.1 (MR5 révisé) — `partie` (absente ou 0 : toute la séquence).
    for k in ('document', 'version', 'par_page', 'exemplaires', 'sujet', 'test', 'partie'):
        if request.args.get(k):
            opts[k] = request.args.get(k)
    return opts


def _generer_tex(conn, niveau: str, sequence: str, config) -> str:
    """.tex du livret selon le gabarit (R1). Lève ValueError si options
    ou gabarit invalides.

    v0.53.0 (MR5) — Séquence de mise en route (Mnn) : le document demandé
    (fiche de cours, exercices de séance, test court, plan de séquence),
    au modèle « Fiches » (services/mises_en_route_6e.py)."""
    from services.mises_en_route_6e import est_sequence_mer, generer_document_mer
    if est_sequence_mer(sequence):
        return generer_document_mer(
            conn, niveau, sequence, options=_options_mer_depuis_request(),
            tikz_libraries=config.tikz_libraries(),
            tblr_libraries=config.tblr_libraries())
    from services.gabarits_documents import GabaritErreur
    try:
        gabarit = _gabarit_demande(conn, niveau)
    except GabaritErreur as e:
        raise ValueError(str(e)) from e
    if request.args.get('document') == 'cartes_mentales':
        # v0.55.0 — document « Cartes mentales » de la séquence (une partie
        # avec ?partie=n), tout modèle ; même générateur que « Tout compiler ».
        from services.cartes_mentales import generer_cartes_mentales_6e
        return generer_cartes_mentales_6e(
            conn, niveau, sequence,
            options={'version': request.args.get('version') or 'eleve',
                     'partie': request.args.get('partie') or ''},
            tikz_libraries=config.tikz_libraries(),
            tblr_libraries=config.tblr_libraries())
    if gabarit == 'sixieme':
        from services.livret_sequence_6e import generer_livret_sequence_6e
        return generer_livret_sequence_6e(
            conn, niveau, sequence, options=_options_6e_depuis_request(),
            tikz_libraries=config.tikz_libraries(),
            tblr_libraries=config.tblr_libraries())
    return generer_livret_sequence(
        conn, niveau, sequence,
        options=_options_depuis_request(),
        tikz_libraries=config.tikz_libraries(),
        tblr_libraries=config.tblr_libraries(),
    )


# ── Route : .tex source ──────────────────────────────────────────────────────

@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/rendu-tex',
          methods=['POST', 'GET'])
def api_livret_sequence_tex(niveau: str, sequence: str):
    """Renvoie le .tex source qui serait compilé pour le livret de la séquence.

    Réponses :
      200 text/plain         : source .tex
      400 JSON               : niveau/sequence invalide
      500 JSON               : erreur lors de la génération

    On accepte GET pour faciliter l'inspection rapide depuis un navigateur.
    """
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur

    config = _configuration()

    try:
        with current_app.json_store._conn() as conn:
            tex = _generer_tex(conn, niveau, sequence, config)
    except ValueError as e:
        # v0.11.3 — Options invalides (ex : ni cours ni exercices à inclure).
        # Cas distinct des erreurs internes : c'est l'appelant qui a tort.
        return jsonify({
            'error': 'options_invalides',
            'message': str(e),
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'erreur_generation_tex',
            'message': str(e),
        }), 500

    return Response(tex, mimetype='text/plain; charset=utf-8')


# ── v0.55.0 — Routes : cartes mentales de partie ────────────────────────────

def _sn_etat(conn, niveau: str, sequence: str):
    return conn.execute("SELECT id, etat_code FROM sequences_par_niveau WHERE niveau = ? "
                        "AND sequence_code = ?", (niveau, sequence)).fetchone()


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/cartes-mentales', methods=['GET'])
def api_cartes_mentales(niveau: str, sequence: str):
    """v0.55.0 — Parties de la séquence et leur carte mentale (ou null) ;
    `modifiable` : faux quand la séquence est validée (lecture seule)."""
    from services import cartes_mentales as cm
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    try:
        with current_app.json_store._conn() as conn:
            parties = cm.parties_de_sequence(conn, niveau, sequence)
            sn = _sn_etat(conn, niveau, sequence)
    except cm.CarteMentaleErreur as e:
        return jsonify({'error': e.code, 'message': str(e)}), 404
    return jsonify({'parties': parties,
                    'modifiable': bool(sn) and sn['etat_code'] != 'valide'})


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/encarts', methods=['GET'])
def api_encarts(niveau: str, sequence: str):
    """v0.59.2 — Encarts de la séquence (« Le saviez-vous ? »…), en lecture.
    v0.61.0 : l'onglet « Rendu PDF » de l'assemblage ne les liste plus (atelier
    Encarts, routes/encarts.py) ; la route reste (lecture, compatibilité) et
    donne aussi l'identifiant, l'ancre et l'état de chaque encart."""
    from services import encarts as enc
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    with current_app.json_store._conn() as conn:
        lignes = enc.encarts_de_sequence(conn, niveau, sequence)
    champs = ("id", "partie_numero", "objectif_code", "position", "exercice", "type", "titre",
              "texte", "solution", "largeur", "source", "ordre", "ancre", "etat_code")
    return jsonify({'encarts': [{k: e.get(k) for k in champs} for e in lignes],
                    'types': enc.TYPES, 'positions': enc.LIBELLES_POSITIONS})


@bp.route('/api/v2/livret-sequence/<niveau>/cartes-mentales', methods=['GET'])
def api_cartes_mentales_niveau(niveau: str):
    """v0.56.2 — Atelier « Carte mentale » sans séquence choisie (comme les
    autres ateliers) : les parties de toutes les séquences principales du
    niveau, {sequences: [{sequence, modifiable, parties}]}. Catégorie
    « atelier » (blueprint)."""
    from services import cartes_mentales as cm
    if niveau not in _NIVEAUX_VALIDES:
        return jsonify({'error': f"niveau invalide : {niveau!r}",
                        'valeurs_attendues': list(_NIVEAUX_VALIDES)}), 400
    with current_app.json_store._conn() as conn:
        return jsonify({'niveau': niveau, 'sequences': cm.parties_du_niveau(conn, niveau)})


def _partie_de(conn, sn, numero: int):
    return conn.execute("SELECT id FROM sequence_parties WHERE sequence_par_niveau_id = ? "
                        "AND numero = ?", (sn['id'], numero)).fetchone() if sn else None


def _element_carte(conn, niveau: str, sequence: str, numero: int, sn) -> dict | None:
    """v0.56.1 — Élément de l'atelier « Carte mentale » pour la partie `numero`."""
    from services import cartes_mentales as cm
    for p in cm.parties_de_sequence(conn, niveau, sequence):
        if p['numero'] == numero:
            return cm.element_atelier(p, niveau, sequence,
                                      bool(sn) and sn['etat_code'] != 'valide')
    return None


def _refus_carte(niveau, sequence, numero, sn, p):
    if p is None:
        return jsonify({'error': 'partie_introuvable',
                        'message': f"{niveau}/{sequence} : pas de partie {numero}"}), 404
    if sn['etat_code'] == 'valide':
        return jsonify({'error': 'sequence_validee',
                        'message': "Séquence validée : la repasser en cours pour "
                                   "modifier sa carte mentale."}), 409
    return None


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/cartes-mentales', methods=['POST'])
def api_carte_mentale_creer(niveau: str, sequence: str):
    """v0.56.1 — « + Créer » de l'atelier (AtelierEditeur.nouvelItem) : crée la
    carte de la partie `numero` (body JSON) à partir du modèle proposé.
    201 + élément ; 409 si la partie a déjà sa carte ou si la séquence est
    validée ; 404 partie inconnue."""
    from services import cartes_mentales as cm
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    body = request.get_json(silent=True) or {}
    try:
        numero = int(body.get('numero'))
    except (TypeError, ValueError):
        return jsonify({'error': 'numero_invalide', 'message': 'numéro de partie attendu'}), 400
    with current_app.json_store._conn() as conn:
        sn = _sn_etat(conn, niveau, sequence)
        p = _partie_de(conn, sn, numero)
        refus = _refus_carte(niveau, sequence, numero, sn, p)
        if refus:
            return refus
        if cm.lire_partie(conn, p['id']):
            return jsonify({'error': 'carte_existante',
                            'message': f"La partie {numero} a déjà sa carte mentale."}), 409
        cm.enregistrer(conn, p['id'], (body.get('titre') or '').strip(),
                       body.get('latex') or cm.MODELE, 'en_cours')
        conn.commit()
        return jsonify(_element_carte(conn, niveau, sequence, numero, sn)), 201


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/cartes-mentales/<int:numero>',
          methods=['GET', 'PUT', 'PATCH', 'DELETE'])
def api_carte_mentale(niveau: str, sequence: str, numero: int):
    """v0.55.0 — Carte mentale de la partie `numero`.

    v0.56.1 (atelier harmonisé, contrat d'AtelierEditeur) :
      GET          → élément (carte, ou modèle proposé si la partie n'en a pas) ;
      PATCH / PUT  → crée ou met à jour ; clés absentes (titre, latex, etat_code)
                     = valeurs actuelles (« Valider » n'envoie que etat_code) ;
                     renvoie l'élément + `etat` et `avertissements` ;
      DELETE       → supprime.
    409 si la séquence est validée ; 400 si la source est refusée (CM-CONTROLE) ;
    404 partie inconnue. v0.56.3 : 409 `carte_absente` pour un changement d'état
    seul ({etat_code}) d'une partie sans carte."""
    from services import cartes_mentales as cm
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    body = request.get_json(silent=True) or {}
    with current_app.json_store._conn() as conn:
        sn = _sn_etat(conn, niveau, sequence)
        p = _partie_de(conn, sn, numero)
        if request.method == 'GET':
            if p is None:
                return jsonify({'error': 'partie_introuvable',
                                'message': f"{niveau}/{sequence} : pas de partie {numero}"}), 404
            return jsonify(_element_carte(conn, niveau, sequence, numero, sn))
        refus = _refus_carte(niveau, sequence, numero, sn, p)
        if refus:
            return refus
        if request.method == 'DELETE':
            ok = cm.supprimer(conn, p['id'])
            conn.commit()
            return jsonify({'supprimee': ok})
        actuelle = cm.lire_partie(conn, p['id']) or {}
        # v0.56.3 — changement d'état seul (Valider / Repasser en cours, unitaire
        # ou groupé) d'une partie sans carte : rien à valider, refus explicite
        # (sinon l'appel tenterait de créer une carte vide).
        if not actuelle and set(body) <= {'etat_code'}:
            return jsonify({'error': 'carte_absente',
                            'message': f"La partie {numero} n'a pas de carte mentale : "
                                       "rien à valider."}), 409
        titre = body['titre'] if 'titre' in body else actuelle.get('titre', '')
        latex = body['latex'] if 'latex' in body else actuelle.get('latex', '')
        try:
            _, etat = cm.enregistrer(conn, p['id'], titre or '', latex or '',
                                     body.get('etat_code') or None, forcer_valide=True)
        except cm.CarteMentaleErreur as e:
            return jsonify({'error': e.code, 'message': str(e)}), 400
        conn.commit()
        _, avert = cm.controler_latex(latex or '')
        element = _element_carte(conn, niveau, sequence, numero, sn)
    element.update({'etat': etat, 'avertissements': avert})
    return jsonify(element)


# ── v0.56.1 — Rendu d'une carte mentale (onglet « Rendu PDF » de l'atelier) ──
#
# Même générateur que le document « Cartes mentales » de la séquence
# (services.cartes_mentales.generer_cartes_mentales_6e) et même compilation /
# même cache que le livret (_reponse_compilation) : ?version=eleve|corrigee,
# ?portee=partie (défaut) ou sequence (toutes les cartes de la séquence).

def _tex_carte_mentale(conn, niveau: str, sequence: str, numero: int, config) -> str:
    from services.cartes_mentales import generer_cartes_mentales_6e
    portee = request.args.get('portee') or 'partie'
    return generer_cartes_mentales_6e(
        conn, niveau, sequence,
        options={'version': request.args.get('version') or 'eleve',
                 'partie': '' if portee == 'sequence' else str(numero)},
        tikz_libraries=config.tikz_libraries(),
        tblr_libraries=config.tblr_libraries())


def _refus_tex(e: Exception):
    """Pas de carte (partie sans carte) ou option invalide : 400 au format des
    erreurs de compilation, affiché par l'onglet Rendu PDF."""
    return jsonify({'error': 'options_invalides', 'message': str(e),
                    'erreurs': [{'ligne': None, 'message': str(e), 'contexte': ''}]}), 400


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/cartes-mentales/<int:numero>/rendu-pdf/info',
          methods=['GET'])
def api_carte_mentale_rendu_info(niveau: str, sequence: str, numero: int):
    """v0.56.1 — PDF déjà en cache ? (même contrat que /api/atomes/<type>/<id>/rendu-pdf/info)."""
    from services.compilateur_pdf import chemin_pdf_cache, hash_tex
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    try:
        with current_app.json_store._conn() as conn:
            tex = _tex_carte_mentale(conn, niveau, sequence, numero, _configuration())
    except Exception as e:                      # route d'introspection : robuste
        return jsonify({'cache_valide': False, 'raison': 'tex_indisponible',
                        'message': str(e)}), 200
    return jsonify({'cache_valide': chemin_pdf_cache(_cache_dir(), hash_tex(tex)).is_file()})


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/cartes-mentales/<int:numero>/rendu-pdf',
          methods=['POST'])
def api_carte_mentale_rendu_pdf(niveau: str, sequence: str, numero: int):
    """v0.56.1 — Compile la carte de la partie (ou toutes celles de la séquence)."""
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    config = _configuration()
    try:
        with current_app.json_store._conn() as conn:
            tex = _tex_carte_mentale(conn, niveau, sequence, numero, config)
    except ValueError as e:
        return _refus_tex(e)
    except Exception as e:
        return jsonify({'error': 'erreur_generation_tex', 'message': str(e)}), 500
    return _reponse_compilation(tex, config)


@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/cartes-mentales/<int:numero>/rendu-tex',
          methods=['GET'])
def api_carte_mentale_rendu_tex(niveau: str, sequence: str, numero: int):
    """v0.56.1 — .tex de la carte (« LaTeX généré », Ctrl+L, .tex brut)."""
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    try:
        with current_app.json_store._conn() as conn:
            tex = _tex_carte_mentale(conn, niveau, sequence, numero, _configuration())
    except ValueError as e:
        return _refus_tex(e)
    return Response(tex, mimetype='text/plain; charset=utf-8')


# ── v0.53.1 — Route : résumé d'une séquence de mise en route ────────────────

@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/mer', methods=['GET'])
def api_livret_sequence_mer(niveau: str, sequence: str):
    """v0.53.1 (MR5, MR6 révisés) — Pour l'onglet « Rendu PDF » d'une
    séquence de mise en route : ses parties (choix de la partie du document)
    et son contrôle MR6 par partie (affiché dans l'atelier). Catégorie
    « atelier » (blueprint livret_sequence, services/profils.py).

    Réponses : 200 JSON (services.mises_en_route_6e.resume_mer) ; 400 si la
    séquence n'est pas une mise en route ; 404 si elle est absente de
    l'atelier."""
    from services.mises_en_route_6e import MiseEnRouteErreur, est_sequence_mer, resume_mer
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    if not est_sequence_mer(sequence):
        return jsonify({'error': 'pas_une_mise_en_route',
                        'message': f"{sequence} n'est pas une séquence de mise en route"}), 400
    try:
        with current_app.json_store._conn() as conn:
            return jsonify(resume_mer(conn, niveau, sequence))
    except MiseEnRouteErreur as e:
        return jsonify({'error': 'mise_en_route_absente', 'message': str(e)}), 404


# ── Route : compilation PDF ──────────────────────────────────────────────────

@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/rendu-pdf',
          methods=['POST', 'GET'])
def api_livret_sequence_pdf(niveau: str, sequence: str):
    """Compile le livret de la séquence et renvoie le PDF.

    Réponses :
      200 application/pdf    : PDF compilé (ou servi depuis le cache)
      400 JSON               : niveau/sequence invalide
      422 JSON               : compilation échouée, détail des erreurs
      500 JSON               : erreur lors de la génération du .tex
      503 JSON               : pdflatex introuvable ou timeout

    Pattern aligné sur routes/recap_cours.py : timeout long (un livret de
    séquence peut agréger ~15-30 atomes, dont du TikZ). Le cache de
    compilation côté compilateur_pdf est réutilisé tel quel.
    """
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur

    config = _configuration()

    # 1. Génération du .tex (v0.52.1 : selon le gabarit, cf. _gabarit_demande)
    try:
        with current_app.json_store._conn() as conn:
            tex = _generer_tex(conn, niveau, sequence, config)
    except ValueError as e:
        return jsonify({
            'error': 'options_invalides',
            'message': str(e),
        }), 400
    except Exception as e:
        return jsonify({
            'error': 'erreur_generation_tex',
            'message': str(e),
        }), 500

    # 2. Compilation et réponse (v0.56.1 : factorisées, partagées avec le rendu
    # d'une carte mentale de l'atelier).
    return _reponse_compilation(tex, config)


def _reponse_compilation(tex: str, config):
    """Compile `tex` (cache de compilateur_pdf) : 200 PDF, 422 erreurs LaTeX,
    503 pdflatex introuvable ou timeout."""
    racine_sources = config.chemin_sources_livrets()
    dossier_images = Path(current_app.json_store.data_dir) / 'images'
    # Timeout long : un livret de séquence agrège de nombreux atomes.
    # Pas autant qu'un récap annuel mais largement plus qu'un atome
    # isolé — le timeout court (~30s) ne suffit pas en pratique.
    resultat = compiler_atome(
        tex_source=tex,
        racine_sources=racine_sources,
        cache_dir=_cache_dir(),
        pdflatex=config.chemin_pdflatex(),
        racine_appli=_racine_appli(),
        timeout=config.timeout_compilation_long(),
        dossier_images=dossier_images if dossier_images.is_dir() else None,
        ignorer_cache=sans_cache_demande(request.args),   # v0.56.2
    )

    if resultat.ok:
        return Response(
            resultat.pdf_bytes,
            mimetype='application/pdf',
            headers={
                'X-Seq-Depuis-Cache': '1' if resultat.depuis_cache else '0',
                'X-Seq-Duree-Ms': str(resultat.duree_ms),
            },
        )

    # 3. Échec : distinguer infrastructure vs erreur LaTeX.
    msg_principal = (
        resultat.erreurs[0].message if resultat.erreurs
        else 'Erreur inconnue de compilation.'
    )
    code_http = 422
    if 'pdflatex introuvable' in msg_principal.lower():
        code_http = 503
    elif 'timeout' in msg_principal.lower():
        code_http = 503

    return jsonify({
        'error': 'compilation_echouee',
        'message': msg_principal,
        'erreurs': [
            {'ligne': e.ligne, 'message': e.message, 'contexte': e.contexte}
            for e in resultat.erreurs
        ],
        # Log complet exposé pour faciliter le diagnostic des erreurs LaTeX
        # qui se manifestent uniquement en mode agrégé (cf. recap_cours.py).
        'log_complet': resultat.log_complet,
        'duree_ms': resultat.duree_ms,
    }), code_http


# ── v0.59.2 (V5) — Vue d'ensemble d'un référentiel, calculée à la volée ─────
#
# GET /api/v2/referentiel/<ref_id>/vue-ensemble/rendu-pdf (ou rendu-tex) :
# tout référentiel, figé compris (instantané), interne ou externe. Rien n'est
# écrit dans le dossier du référentiel (cache du compilateur seulement) :
# documents figés et empreintes inchangés.

@bp.route('/api/v2/referentiel/<ref_id>/vue-ensemble/rendu-tex', methods=['GET'])
def api_vue_ensemble_tex(ref_id: str):
    from services.vue_ensemble_referentiel import VueEnsembleErreur, generer_vue_ensemble
    try:
        with current_app.json_store._conn() as conn:
            tex = generer_vue_ensemble(conn, ref_id)
    except VueEnsembleErreur as e:
        return jsonify({'error': 'referentiel_introuvable', 'message': str(e)}), 404
    return Response(tex, mimetype='text/plain; charset=utf-8')


@bp.route('/api/v2/referentiel/<ref_id>/vue-ensemble/rendu-pdf', methods=['GET'])
def api_vue_ensemble_pdf(ref_id: str):
    from services.vue_ensemble_referentiel import VueEnsembleErreur, generer_vue_ensemble
    try:
        with current_app.json_store._conn() as conn:
            tex = generer_vue_ensemble(conn, ref_id)
    except VueEnsembleErreur as e:
        return jsonify({'error': 'referentiel_introuvable', 'message': str(e)}), 404
    return _reponse_compilation(tex, _configuration())


# ── v0.53.3 (D-TOUT) — « Tout compiler » d'une séquence de mise en route ─────
#
# GET /api/v2/livret-sequence/<niveau>/<Mnn>/mer/tout-compiler?partie=n
#     → text/event-stream (EventSource) : debut, un événement par document,
#       puis fin (archive ZIP) ou abandon ; la fermeture de la connexion par
#       le navigateur annule (comme le rendu par lot, routes/admin.py).
# GET /api/v2/livret-sequence/mer/archive/<nom>.zip → l'archive des PDF.
# GET /api/v2/livret-sequence/mer/echec/<nom>.log|.tex → log d'un échec.
# Catégorie « atelier » (blueprint livret_sequence, services/profils.py).

@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/mer/tout-compiler', methods=['GET'])
def api_livret_sequence_mer_tout_compiler(niveau: str, sequence: str):
    from services.mer_tout_compiler import iter_tout_compiler
    from services.mises_en_route_6e import (MiseEnRouteErreur, _partie_option,
                                            est_sequence_mer, lire_sequence_mer, partie_de)
    from services.compilation_batch import evenement_vers_sse
    from flask import stream_with_context
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    if not est_sequence_mer(sequence):
        return jsonify({'error': 'pas_une_mise_en_route',
                        'message': f"{sequence} n'est pas une séquence de mise en route"}), 400
    js = current_app.json_store
    try:
        partie = _partie_option(request.args.get('partie'))
        with js._conn() as conn:
            s = lire_sequence_mer(conn, niveau, sequence)
            if partie is not None:
                partie_de(s, partie)
    except MiseEnRouteErreur as e:
        return jsonify({'error': 'options_invalides', 'message': str(e)}), 400
    config = _configuration()
    dossier_images = Path(js.data_dir) / 'images'
    racine_sources = config.chemin_sources_livrets()
    pdflatex = config.chemin_pdflatex()
    timeout = config.timeout_compilation_long()
    cache_dir = _cache_dir()
    racine_appli = _racine_appli()
    sans_cache = sans_cache_demande(request.args)   # v0.56.2 : option « sans cache »

    def compiler(tex):
        return compiler_atome(tex_source=tex, racine_sources=racine_sources,
                              cache_dir=cache_dir, pdflatex=pdflatex,
                              racine_appli=racine_appli, timeout=timeout,
                              dossier_images=dossier_images if dossier_images.is_dir() else None,
                              ignorer_cache=sans_cache)

    def generateur():
        try:
            for ev in iter_tout_compiler(
                    js._conn, niveau, sequence, partie, compiler=compiler,
                    tikz_libraries=config.tikz_libraries(),
                    tblr_libraries=config.tblr_libraries(),
                    dossier_echecs=cache_dir / 'echecs_mer',
                    dossier_archives=Path(js.data_dir) / 'rapports',
                    max_erreurs_consecutives=config.compilation_batch_max_erreurs_consecutives()):
                yield evenement_vers_sse(ev)
        except GeneratorExit:                       # annulation depuis l'interface
            raise
        except Exception as e:
            yield evenement_vers_sse({'kind': 'erreur_serveur',
                                      'message': f"{type(e).__name__}: {e}"})

    return Response(stream_with_context(generateur()), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


# ── v0.54.2 (D-TOUT-SEQ) — « Tout compiler » de toute séquence (Snn) ──────────
#
# GET /api/v2/livret-sequence/<niveau>/<Snn>/tout-compiler[?gabarit=…]
#     → text/event-stream, mêmes événements que celui des mises en route ;
#       la liste des documents est celle de la table du modèle
#       (services/sequence_tout_compiler.py, D-LISTE) ; le modèle est celui de
#       l'onglet (_gabarit_demande, règle R1b). L'archive et les logs d'échec
#       sont servis par les deux routes « mer/archive » et « mer/echec »
#       ci-dessous (mêmes dossiers). Catégorie « atelier » (blueprint).

@bp.route('/api/v2/livret-sequence/<niveau>/<sequence>/tout-compiler', methods=['GET'])
def api_livret_sequence_tout_compiler(niveau: str, sequence: str):
    from services.sequence_tout_compiler import iter_tout_compiler
    from services.mises_en_route_6e import est_sequence_mer
    from services.compilation_batch import evenement_vers_sse
    from services.gabarits_documents import GabaritErreur
    from flask import stream_with_context
    erreur = _valider_niveau_sequence(niveau, sequence)
    if erreur:
        return erreur
    if est_sequence_mer(sequence):
        return jsonify({'error': 'mise_en_route',
                        'message': f"{sequence} est une mise en route : "
                                   f"…/{sequence}/mer/tout-compiler"}), 400
    js = current_app.json_store
    try:
        with js._conn() as conn:
            gabarit = _gabarit_demande(conn, niveau)
            if conn.execute("SELECT 1 FROM sequences_par_niveau WHERE niveau=? "
                            "AND sequence_code=?", (niveau, sequence)).fetchone() is None:
                return jsonify({'error': 'sequence_introuvable',
                                'message': f"{niveau}/{sequence} n'est pas dans l'atelier"}), 404
    except GabaritErreur as e:
        return jsonify({'error': 'options_invalides', 'message': str(e)}), 400
    config = _configuration()
    dossier_images = Path(js.data_dir) / 'images'
    racine_sources = config.chemin_sources_livrets()
    pdflatex = config.chemin_pdflatex()
    timeout = config.timeout_compilation_long()
    cache_dir = _cache_dir()
    racine_appli = _racine_appli()
    sans_cache = sans_cache_demande(request.args)   # v0.56.2 : option « sans cache »

    def compiler(tex):
        return compiler_atome(tex_source=tex, racine_sources=racine_sources,
                              cache_dir=cache_dir, pdflatex=pdflatex,
                              racine_appli=racine_appli, timeout=timeout,
                              dossier_images=dossier_images if dossier_images.is_dir() else None,
                              ignorer_cache=sans_cache)

    def generateur():
        try:
            for ev in iter_tout_compiler(
                    js._conn, niveau, sequence, gabarit, compiler=compiler,
                    tikz_libraries=config.tikz_libraries(),
                    tblr_libraries=config.tblr_libraries(),
                    dossier_echecs=cache_dir / 'echecs_mer',
                    dossier_archives=Path(js.data_dir) / 'rapports',
                    max_erreurs_consecutives=config.compilation_batch_max_erreurs_consecutives()):
                yield evenement_vers_sse(ev)
        except GeneratorExit:                       # annulation depuis l'interface
            raise
        except Exception as e:
            yield evenement_vers_sse({'kind': 'erreur_serveur',
                                      'message': f"{type(e).__name__}: {e}"})

    return Response(stream_with_context(generateur()), mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


@bp.route('/api/v2/livret-sequence/mer/archive/<nom>', methods=['GET'])
def api_livret_sequence_mer_archive(nom: str):
    from flask import send_file
    from services.mer_tout_compiler import nom_sur
    if not nom_sur(nom, ('.zip',)):
        return jsonify({'error': 'Nom d\'archive invalide.'}), 400
    chemin = Path(current_app.json_store.data_dir) / 'rapports' / nom
    if not chemin.is_file():
        return jsonify({'error': 'Archive introuvable.'}), 404
    return send_file(chemin, mimetype='application/zip', as_attachment=True, download_name=nom)


@bp.route('/api/v2/livret-sequence/mer/echec/<nom>', methods=['GET'])
def api_livret_sequence_mer_echec(nom: str):
    from flask import send_file
    from services.mer_tout_compiler import nom_sur
    if not nom_sur(nom, ('.log', '.tex')):
        return jsonify({'error': 'Nom de fichier invalide.'}), 400
    chemin = _cache_dir() / 'echecs_mer' / nom
    if not chemin.is_file():
        return jsonify({'error': 'Fichier introuvable.'}), 404
    return send_file(chemin, mimetype='text/plain; charset=utf-8', as_attachment=False,
                     download_name=nom)
