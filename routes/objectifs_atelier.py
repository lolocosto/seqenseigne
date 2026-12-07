r"""routes/objectifs_atelier.py — v0.62.1

Atelier atomique « Objectif » (fiche de cours, notions utiles, test court,
exercices MER) et objectifs traités en mise en route par un référentiel.
Services : services/atelier_objectif.py, services/objectifs_mer.py ;
décisions : doc/redemarrage_v0_62_1.md.

  GET    /api/objectifs-atelier?niveau=N10[&sequence=A1]    liste (hors « Cours »)
  GET    /api/objectifs-atelier/<id>                         élément complet
  PATCH  /api/objectifs-atelier/<id>                         {notions: [ids]}
  PATCH  /api/objectifs-atelier/<id>/etat                    {etat_code} : fiche + test
  POST   /api/objectifs-atelier/<id>/fiche-de-cours          créer la fiche de cours
  POST   /api/objectifs-atelier/<id>/test-court              créer {} ou rattacher
                                                             {evaluation_id}
  DELETE /api/objectifs-atelier/<id>/test-court              détacher (redevient ressource)
  POST   /api/objectifs-atelier/<id>/copier-mer              {exercice_id} : copie en MER
  GET    /api/objectifs-atelier/<id>/rendu-pdf/info, POST …/rendu-pdf, GET …/rendu-tex
         ?document=fiche|test|seances&version=eleve|corrigee[&sujet=A|B][&par_page=4]
  POST   /api/exercices/<id>/copier-mer                      copie en MER (atelier Exercice)
  GET    /api/referentiels/<ref>/objectifs-mer               liste, éligibilité, manques
  PUT    /api/referentiels/<ref>/objectifs-mer/<obj>         {traite_en_mer: bool}
  GET    /api/referentiels/<ref>/exercices-seance/rendu-pdf/info, POST …/rendu-pdf,
         GET …/rendu-tex ?version&par_page                   exercices de séance du référentiel
"""
from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify, request

from services import atelier_objectif as ao
from services import objectifs_mer as om

bp = Blueprint("objectifs_atelier", __name__)
_NIVEAUX = ("N09", "N10", "N11", "N12")


def _conn():
    return current_app.json_store._conn()


def _erreur(e):
    corps = {"error": getattr(e, "code", "erreur"), "message": str(e)}
    if getattr(e, "raisons", None):
        corps["raisons"] = e.raisons
    return jsonify(corps), getattr(e, "statut", 400)


@bp.route("/api/objectifs-atelier", methods=["GET"])
def api_lister():
    niveau = request.args.get("niveau", "")
    if niveau not in _NIVEAUX:
        return jsonify({"error": "niveau_invalide", "message": f"niveau invalide : {niveau!r}"}), 400
    with _conn() as conn:
        lst = ao.lister(conn, niveau, request.args.get("sequence") or None)
        conn.commit()
    return jsonify(lst)


@bp.route("/api/objectifs-atelier/<obj_id>", methods=["GET"])
def api_lire(obj_id):
    try:
        with _conn() as conn:
            return jsonify(ao.lire(conn, obj_id))
    except ao.AtelierObjectifErreur as e:
        return _erreur(e)


@bp.route("/api/objectifs-atelier/<obj_id>", methods=["PATCH", "PUT"])
def api_modifier(obj_id):
    data = request.get_json(silent=True) or {}
    try:
        with _conn() as conn:
            d = ao.modifier(conn, obj_id, data)
            conn.commit()
            return jsonify(d)
    except ao.AtelierObjectifErreur as e:
        return _erreur(e)


@bp.route("/api/objectifs-atelier/<obj_id>/etat", methods=["PATCH"])
def api_etat(obj_id):
    data = request.get_json(silent=True) or {}
    try:
        with _conn() as conn:
            d = ao.changer_etat(conn, obj_id, data.get("etat_code") or "")
            conn.commit()
            return jsonify(d)
    except ao.AtelierObjectifErreur as e:
        return _erreur(e)


@bp.route("/api/objectifs-atelier/<obj_id>/fiche-de-cours", methods=["POST"])
def api_creer_fiche(obj_id):
    try:
        with _conn() as conn:
            d = ao.creer_fiche_de_cours(conn, obj_id)
            conn.commit()
            return jsonify(d), 201
    except ao.AtelierObjectifErreur as e:
        return _erreur(e)


@bp.route("/api/objectifs-atelier/<obj_id>/test-court", methods=["POST"])
def api_test_court(obj_id):
    data = request.get_json(silent=True) or {}
    try:
        with _conn() as conn:
            if data.get("evaluation_id"):
                om.rattacher_test_court(conn, str(data["evaluation_id"]), obj_id)
            else:
                om.creer_test_court(conn, obj_id)
            conn.commit()
            return jsonify(ao.lire(conn, obj_id)), 201
    except (om.ObjectifMerErreur, ao.AtelierObjectifErreur) as e:
        return _erreur(e)


@bp.route("/api/objectifs-atelier/<obj_id>/test-court", methods=["DELETE"])
def api_detacher_test(obj_id):
    try:
        with _conn() as conn:
            om.detacher_test_court(conn, obj_id)
            conn.commit()
            return jsonify(ao.lire(conn, obj_id))
    except (om.ObjectifMerErreur, ao.AtelierObjectifErreur) as e:
        return _erreur(e)


@bp.route("/api/objectifs-atelier/<obj_id>/copier-mer", methods=["POST"])
def api_copier_mer_objectif(obj_id):
    data = request.get_json(silent=True) or {}
    try:
        with _conn() as conn:
            copie = om.copier_en_mer(conn, str(data.get("exercice_id") or ""), [obj_id])
            conn.commit()
            d = ao.lire(conn, obj_id)
            d["copie"] = copie
            return jsonify(d), 201
    except (om.ObjectifMerErreur, ao.AtelierObjectifErreur) as e:
        return _erreur(e)


@bp.route("/api/exercices/<exo_id>/copier-mer", methods=["POST"])
def api_copier_mer(exo_id):
    try:
        with _conn() as conn:
            copie = om.copier_en_mer(conn, exo_id)
            conn.commit()
            return jsonify(copie), 201
    except om.ObjectifMerErreur as e:
        return _erreur(e)


# ── Rendu (onglet « Rendu PDF ») : même compilation et même cache que le livret ──

def _tex_objectif(conn, obj_id: str) -> str:
    from routes.livret_sequence import _configuration
    config = _configuration()
    document = request.args.get("document") or "fiche"
    version = request.args.get("version") or "eleve"
    d = ao.lire(conn, obj_id)
    if document == "fiche":
        if not d["fiche"]:
            raise ao.AtelierObjectifErreur("pas de fiche de cours : la créer d'abord",
                                           "fiche_absente")
        from services.latex_rendu_atome import generer_tex_par_type
        return generer_tex_par_type(conn, "fiche", d["fiche"]["id"],
                                    config.chemin_sources_livrets(),
                                    tikz_libraries=config.tikz_libraries(),
                                    tblr_libraries=config.tblr_libraries(),
                                    options={"version": version})
    if document == "test":
        if not d["test_court"]:
            raise ao.AtelierObjectifErreur("pas de test court : le créer ou le rattacher d'abord",
                                           "test_absent")
        from routes.evaluations import _tex_evaluation
        return _tex_evaluation(conn, d["test_court"]["id"], config)
    if document == "seances":
        return om.generer_exercices_seance(conn, objectif_id=obj_id,
                                           par_page=request.args.get("par_page") or 4,
                                           version=version,
                                           tikz_libraries=config.tikz_libraries(),
                                           tblr_libraries=config.tblr_libraries())
    raise ao.AtelierObjectifErreur(f"document inconnu : {document!r} (fiche, test, seances)",
                                   "document_inconnu")


def _info(fabrique):
    from routes.livret_sequence import _cache_dir
    from services.compilateur_pdf import chemin_pdf_cache, hash_tex
    try:
        with _conn() as conn:
            tex = fabrique(conn)
    except Exception as e:                      # route d'introspection : robuste
        return jsonify({"cache_valide": False, "raison": "tex_indisponible",
                        "message": str(e)}), 200
    return jsonify({"cache_valide": chemin_pdf_cache(_cache_dir(), hash_tex(tex)).is_file()})


def _refus(e: Exception):
    return jsonify({"error": getattr(e, "code", "options_invalides"), "message": str(e),
                    "erreurs": [{"ligne": None, "message": str(e), "contexte": ""}]}), \
        getattr(e, "statut", 400)


def _pdf(fabrique):
    from routes.livret_sequence import _configuration, _reponse_compilation
    try:
        with _conn() as conn:
            tex = fabrique(conn)
    except (ao.AtelierObjectifErreur, om.ObjectifMerErreur, ValueError, LookupError) as e:
        return _refus(e)
    return _reponse_compilation(tex, _configuration())


def _tex(fabrique):
    try:
        with _conn() as conn:
            tex = fabrique(conn)
    except (ao.AtelierObjectifErreur, om.ObjectifMerErreur, ValueError, LookupError) as e:
        return _refus(e)
    return Response(tex, mimetype="text/plain; charset=utf-8")


@bp.route("/api/objectifs-atelier/<obj_id>/rendu-pdf/info", methods=["GET"])
def api_rendu_info(obj_id):
    return _info(lambda conn: _tex_objectif(conn, obj_id))


@bp.route("/api/objectifs-atelier/<obj_id>/rendu-pdf", methods=["POST"])
def api_rendu_pdf(obj_id):
    return _pdf(lambda conn: _tex_objectif(conn, obj_id))


@bp.route("/api/objectifs-atelier/<obj_id>/rendu-tex", methods=["GET"])
def api_rendu_tex(obj_id):
    return _tex(lambda conn: _tex_objectif(conn, obj_id))


# ── Référentiel : objectifs traités en MER ─────────────────────────────────

def _liste_ref(conn, ref_id: str) -> dict:
    ok, raison = om.eligibilite_referentiel(conn, ref_id)
    r = conn.execute("SELECT etat FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    objs = om.objectifs_traites_en_mer(conn, ref_id)
    for d in objs:
        d["manques"] = om.manques_objectif(conn, d["objectif_id"]) if d["present"] else []
    return {"referentiel_id": ref_id, "eligible": ok, "raison": raison,
            "modifiable": bool(ok and r and r[0] not in om.ETATS_FIGES),
            "objectifs": objs}


@bp.route("/api/referentiels/<ref_id>/objectifs-mer", methods=["GET"])
def api_ref_mer(ref_id):
    with _conn() as conn:
        om.migrer(conn)
        conn.commit()
        if conn.execute("SELECT 1 FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone() \
                is None:
            return jsonify({"error": "introuvable", "message": f"Référentiel introuvable : "
                                                               f"{ref_id}"}), 404
        return jsonify(_liste_ref(conn, ref_id))


@bp.route("/api/referentiels/<ref_id>/objectifs-mer/<obj_id>", methods=["PUT"])
def api_ref_mer_poser(ref_id, obj_id):
    data = request.get_json(silent=True) or {}
    try:
        with _conn() as conn:
            om.definir_traite_en_mer(conn, ref_id, obj_id, bool(data.get("traite_en_mer")))
            conn.commit()
            return jsonify(_liste_ref(conn, ref_id))
    except om.ObjectifMerErreur as e:
        return _erreur(e)


@bp.route("/api/referentiels/<ref_id>/objectifs-mer/issus-mer", methods=["POST"])
def api_ref_mer_issus(ref_id):
    """v0.62.3 — « Cocher les objectifs issus des anciennes mises en route » (6e)."""
    try:
        with _conn() as conn:
            res = om.cocher_objectifs_issus(conn, ref_id)
            conn.commit()
            return jsonify({**_liste_ref(conn, ref_id), "coches": res["coches"],
                            "deja": res["deja"]})
    except om.ObjectifMerErreur as e:
        return _erreur(e)


def _tex_ref(conn, ref_id: str) -> str:
    from routes.livret_sequence import _configuration
    config = _configuration()
    return om.generer_exercices_seance(conn, ref_id=ref_id,
                                       par_page=request.args.get("par_page") or 4,
                                       version=request.args.get("version") or "eleve",
                                       tikz_libraries=config.tikz_libraries(),
                                       tblr_libraries=config.tblr_libraries())


@bp.route("/api/referentiels/<ref_id>/exercices-seance/rendu-pdf/info", methods=["GET"])
def api_ref_seances_info(ref_id):
    return _info(lambda conn: _tex_ref(conn, ref_id))


@bp.route("/api/referentiels/<ref_id>/exercices-seance/rendu-pdf", methods=["POST", "GET"])
def api_ref_seances_pdf(ref_id):
    return _pdf(lambda conn: _tex_ref(conn, ref_id))


@bp.route("/api/referentiels/<ref_id>/exercices-seance/rendu-tex", methods=["GET"])
def api_ref_seances_tex(ref_id):
    return _tex(lambda conn: _tex_ref(conn, ref_id))
