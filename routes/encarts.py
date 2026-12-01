r"""routes/encarts.py — v0.61.0

Atelier « Encarts » (demande de Laurent du 19 novembre 2026, 16 h 03) : les
encarts du livret (« Le saviez-vous ? », « Point histoire », « Les maths dans
la vraie vie », « Défi ») sont des atomes, avec un atelier comme les autres
(contrat d'AtelierEditeur, static/atelier_encart.js). Service :
services/encarts.py ; décisions : doc/redemarrage_v0_61_0.md.

  GET    /api/encarts?niveau=N09[&sequence=A1]   liste (toutes séquences sans `sequence`)
  GET    /api/encarts/structure?niveau&sequence   parties et objectifs (filtres, formulaire)
  POST   /api/encarts                             créer {niveau, sequence, partie_numero?,
                                                  objectif_id?, type?} → 201 + élément
  GET    /api/encarts/<id>                        élément complet
  PATCH  /api/encarts/<id>                        modification partielle (409 si validé)
  DELETE /api/encarts/<id>
  GET    /api/encarts/<id>/ancres[?partie_numero&objectif_id]
                                                  éléments du livret après lesquels placer
                                                  l'encart (numéros du livret)
  GET    /api/encarts/<id>/rendu-pdf/info, POST …/rendu-pdf, GET …/rendu-tex
                                                  rendu de l'encart seul (?version=eleve|corrigee)

Changement d'état : route commune PATCH /api/atomes/encart/<id>/etat
(services/etats_edition, hook de validation et avertissements).
"""

from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify, request

from services import encarts as enc
from services.etats_edition import EtatEditionErreur

bp = Blueprint("encarts", __name__)

_NIVEAUX = ("N09", "N10", "N11", "N12")


def _conn():
    return current_app.json_store._conn()


def _erreur(e: enc.EncartErreur):
    code = 404 if e.code.endswith("_introuvable") else 400
    return jsonify({"error": e.code, "message": str(e)}), code


def _element(conn, encart_id: str):
    e = enc.lire(conn, encart_id)
    return enc.element_atelier(conn, e) if e else None


@bp.route("/api/encarts", methods=["GET"])
def api_lister():
    niveau = request.args.get("niveau", "")
    if niveau not in _NIVEAUX:
        return jsonify({"error": "niveau_invalide", "message": f"niveau invalide : {niveau!r}"}), 400
    with _conn() as conn:
        enc.migrer(conn)
        return jsonify(enc.lister(conn, niveau, request.args.get("sequence") or None))


@bp.route("/api/encarts/structure", methods=["GET"])
def api_structure():
    niveau = request.args.get("niveau", "")
    sequence = request.args.get("sequence", "")
    if niveau not in _NIVEAUX or not sequence:
        return jsonify({"error": "portee_invalide",
                        "message": "niveau et séquence attendus"}), 400
    try:
        with _conn() as conn:
            st = enc.structure_sequence(conn, niveau, sequence)
    except enc.EncartErreur as e:
        return _erreur(e)
    st.update({"types": enc.TYPES, "largeurs": list(enc.LARGEURS)})
    return jsonify(st)


@bp.route("/api/encarts", methods=["POST"])
def api_creer():
    b = request.get_json(silent=True) or {}
    niveau, sequence = b.get("niveau") or "", b.get("sequence") or ""
    if niveau not in _NIVEAUX or not sequence:
        return jsonify({"error": "portee_invalide",
                        "message": "Choisir une séquence précise pour créer un encart."}), 400
    try:
        with _conn() as conn:
            eid = enc.creer(conn, niveau, sequence, b.get("partie_numero"),
                            b.get("objectif_id") if "objectif_id" in b else None,
                            b.get("type") or "savoir", b.get("titre") or "",
                            b.get("texte") or "", b.get("solution") or "",
                            b.get("source") or "", b.get("largeur") or "pleine",
                            b.get("ancre") or "")
            conn.commit()
            return jsonify(_element(conn, eid)), 201
    except enc.EncartErreur as e:
        return _erreur(e)


@bp.route("/api/encarts/<encart_id>", methods=["GET", "PATCH", "PUT", "DELETE"])
def api_encart(encart_id: str):
    with _conn() as conn:
        e = enc.lire(conn, encart_id)
        if e is None:
            return jsonify({"error": "encart_introuvable",
                            "message": f"encart {encart_id!r} introuvable"}), 404
        if request.method == "GET":
            return jsonify(enc.element_atelier(conn, e))
        if request.method == "DELETE":
            ok = enc.supprimer(conn, encart_id)
            conn.commit()
            return jsonify({"supprime": ok})
        b = request.get_json(silent=True) or {}
        try:
            e = enc.modifier(conn, encart_id, b)
        except enc.EncartErreur as x:
            return _erreur(x)
        except EtatEditionErreur as x:          # ItemVerrouille : encart validé
            return jsonify({"error": x.code, "message": str(x)}), 409
        conn.commit()
        d = enc.element_atelier(conn, e)
        _, av = enc.controler_contenu(e["type"], e["texte"], e["solution"], e["titre"],
                                      e["largeur"], e["source"], exiger_texte=False)
        d["avertissements"] = av
        return jsonify(d)


@bp.route("/api/encarts/<encart_id>/ancres", methods=["GET"])
def api_ancres(encart_id: str):
    """Ancres de la place demandée (partie_numero, objectif_id ; défaut : la
    place actuelle de l'encart)."""
    with _conn() as conn:
        e = enc.lire(conn, encart_id)
        if e is None:
            return jsonify({"error": "encart_introuvable", "message": "encart introuvable"}), 404
        numero = request.args.get("partie_numero") or e["partie_numero"]
        oid = request.args["objectif_id"] if "objectif_id" in request.args \
            else (e.get("objectif_id") or "")
        code = ""
        if oid:
            r = conn.execute("SELECT code FROM objectifs WHERE id = ?", (oid,)).fetchone()
            if r is None:
                return jsonify({"error": "objectif_introuvable",
                                "message": "objectif introuvable"}), 404
            code = r[0]
        try:
            lst = enc.ancres_disponibles(conn, e["niveau"], e["sequence"], int(numero), code)
        except enc.EncartErreur as x:
            return _erreur(x)
        except (TypeError, ValueError):
            return jsonify({"error": "partie_invalide", "message": "numéro de partie attendu"}), 400
    return jsonify({"ancres": lst, "ancre": e.get("ancre") or ""})


# ── Rendu (onglet « Rendu PDF ») : même compilation et même cache que le livret ──

def _tex(conn, encart_id: str) -> str:
    from routes.livret_sequence import _configuration
    config = _configuration()
    return enc.generer_tex_encart(conn, encart_id, request.args.get("version") or "eleve",
                                  config.tikz_libraries(), config.tblr_libraries())


def _refus(e: Exception):
    return jsonify({"error": "options_invalides", "message": str(e),
                    "erreurs": [{"ligne": None, "message": str(e), "contexte": ""}]}), 400


@bp.route("/api/encarts/<encart_id>/rendu-pdf/info", methods=["GET"])
def api_rendu_info(encart_id: str):
    from routes.livret_sequence import _cache_dir
    from services.compilateur_pdf import chemin_pdf_cache, hash_tex
    try:
        with _conn() as conn:
            tex = _tex(conn, encart_id)
    except Exception as e:                      # route d'introspection : robuste
        return jsonify({"cache_valide": False, "raison": "tex_indisponible",
                        "message": str(e)}), 200
    return jsonify({"cache_valide": chemin_pdf_cache(_cache_dir(), hash_tex(tex)).is_file()})


@bp.route("/api/encarts/<encart_id>/rendu-pdf", methods=["POST"])
def api_rendu_pdf(encart_id: str):
    from routes.livret_sequence import _configuration, _reponse_compilation
    try:
        with _conn() as conn:
            tex = _tex(conn, encart_id)
    except enc.EncartErreur as e:
        if e.code == "encart_introuvable":
            return _erreur(e)
        return _refus(e)
    return _reponse_compilation(tex, _configuration())


@bp.route("/api/encarts/<encart_id>/rendu-tex", methods=["GET"])
def api_rendu_tex(encart_id: str):
    try:
        with _conn() as conn:
            tex = _tex(conn, encart_id)
    except enc.EncartErreur as e:
        if e.code == "encart_introuvable":
            return _erreur(e)
        return _refus(e)
    return Response(tex, mimetype="text/plain; charset=utf-8")
