r"""services/mise_en_route_referentiel.py — v0.60.1 (décision 18 du 18 novembre)

Mode de mise en route d'un **référentiel principal** (`doc/redemarrage_v0_60_1.md`) :
au collège, on n'a pas le temps de faire deux mises en route ; soit des cartes
d'automatisme tirées du cours principal (révisées par Leitner ou évaluées à
l'écrit), soit une progression de mise en route séparée (6e : référentiel de
MER), soit aucune.

  - Colonnes `referentiel_niveaux.mise_en_route` ('' = non renseigné,
    `aucune`, `cartes`, `progression`) et `mer_referentiel` (id du
    référentiel de MER, pour `progression` seulement). Table « structure »
    (atelier et classe).
  - **D18a Déduction** — une seule fois, à l'ajout des colonnes, et seulement
    quand elle est sûre : principal avec l'option « cartes d'automatisme »
    (v0.59.0) → `cartes` ; principal interne de version `V` et référentiel
    de MER interne **unique** du même niveau de version `Vb` →
    `progression` + ce référentiel (2026_N09 ↔ 2026_N09b) ; sinon non
    renseigné. Les instantanés (`referentiel_niveaux.instantane`, tables
    `referentiel_*`) et les publications figées ne sont jamais réécrits.
  - **D18b Saisie** — à la création (principal), dans l'onglet du
    référentiel et (v0.61.1, M1) dans l'éditeur d'un référentiel externe,
    tant qu'il n'est pas figé (verrouillé, utilisé : lecture
    seule ; annulé : refusé aussi). Une MER désignée doit être un référentiel
    de type « mer » du même niveau, non annulé.
  - **D18c Affichage** — vue d'ensemble (ligne « Mise en route ») et document
    de rituels ; rien quand le mode n'est pas renseigné (documents inchangés).
  - **D18d Format d'échange** — `referentiel.mise_en_route` = {"mode",
    "mer"?} seulement si renseigné (version 1.7) ; absent : document et
    empreinte inchangés (`format_referentiel.construire`).
  - **D18e** (v0.62.2, objectifs traités en MER, modèle à un seul référentiel) —
    un principal qui coche des objectifs « traités en MER » est en mode
    « progression de mise en route » **sans référentiel de MER séparé** (`mer`
    vide : la MER, ce sont ses objectifs). Remplacée par MU1 à MU5 (v0.62.3).

Modèle unique (v0.62.3, décisions de Laurent du 6 décembre, 22 h 40 – 22 h 43 :
un unique référentiel par niveau ; `doc/redemarrage_v0_62_3.md`) :

  - **MU1 Trois valeurs exclusives** — `aucune`, `cartes` (cartes d'automatisme,
    Leitner), `objectifs_mer` (objectifs traités en MER : case « traité en MER »,
    fiches de cours, exercices MR, tests courts). Plus de couple principal /
    référentiel de MER. **Migration** (au démarrage, idempotente) : `progression`
    → `objectifs_mer` ; `cartes` et `aucune` inchangés ; '' reste « non renseigné »
    (référentiels d'avant : comportement d'avant). Une saisie `progression` est lue
    `objectifs_mer` (alias). Le lien `mer_referentiel` d'un référentiel d'avant
    (2026_N09 ↔ 2026_N09b) est gardé et affiché tel quel (« progression de mise en
    route (2026_N09b) ») ; aucun nouveau lien ne se pose.
  - **MU2 Format d'échange** — le nom ne voyage pas changé : `referentiel.mise_en_route
    .mode` vaut toujours `progression` pour `objectifs_mer` (formats 1.7 à 1.9
    inchangés, document et empreinte des référentiels figés identiques, appli de
    classe 1.9 compatible) ; à l'import, `progression` est rangé `objectifs_mer`.
  - **MU3 Le mode commande** — la case « traité en MER » et le cadre récapitulatif
    n'existent qu'en mode `objectifs_mer` (sinon les objectifs cochés sont
    **ignorés** : rien ne sort des documents, aucune règle OM4) ; les cartes
    d'automatisme (option cartes du modèle Fiches) ne servent qu'en mode `cartes`
    (ou non renseigné : référentiels d'avant) : en mode `aucune` ou `objectifs_mer`
    elles sont **ignorées** (ni cible, ni validation). Rien n'est effacé : revenir au
    mode d'avant rend tout.
  - **MU4 Changer de mode** — `consequences(conn, ref_id, mode)` dit ce qui sera
    ignoré (objectifs cochés, cartes rattachées) : l'interface le montre avant
    d'enregistrer ; `poser` le renvoie (`avertissements`). Passer en mode `cartes` un
    référentiel au modèle Fiches pose l'option cartes (les documents de cartes
    reviennent au catalogue).
  - **MU5 Validation** — le mode `objectifs_mer` ne réclame plus de référentiel de
    MER lié ; il n'est possible qu'au modèle « Fiches » (référentiel interne). Les
    situations ignorées sont des **avertissements** (non bloquants) de la validation.
"""
from __future__ import annotations

import sqlite3

MODES = ("aucune", "cartes", "objectifs_mer")
# v0.62.3 (MU1) — ancienne valeur, lue comme `objectifs_mer` (saisie, import, base).
ALIAS = {"progression": "objectifs_mer"}
# v0.62.3 (MU2) — nom du mode dans le format d'échange (inchangé depuis la 1.7).
NOM_ECHANGE = {"objectifs_mer": "progression"}
LIBELLES = {"": "non renseigné", "aucune": "aucune mise en route",
            "cartes": "cartes d'automatisme",
            "objectifs_mer": "objectifs traités en MER",
            "progression": "progression de mise en route"}
ETATS_FIGES = ("verrouille", "utilise")


class MiseEnRouteErreur(ValueError):
    def __init__(self, message: str, code: str = "mise_en_route_invalide", statut: int = 400):
        super().__init__(message)
        self.code = code
        self.statut = statut


def _cols(conn) -> set:
    try:
        return {r[1] for r in conn.execute("PRAGMA table_info(referentiel_niveaux)")}
    except sqlite3.Error:
        return set()


def colonnes_presentes(conn) -> bool:
    return {"mise_en_route", "mer_referentiel"} <= _cols(conn)


def migrer(conn) -> list[str]:
    """Ajouts idempotents ; la déduction (D18a) n'a lieu qu'à l'ajout."""
    cols = _cols(conn)
    if not cols:
        return []
    faits = []
    ajout = "mise_en_route" not in cols
    if ajout:
        conn.execute("ALTER TABLE referentiel_niveaux ADD COLUMN mise_en_route TEXT NOT NULL "
                     "DEFAULT ''")
        faits.append("referentiel_niveaux.mise_en_route")
    if "mer_referentiel" not in cols:
        conn.execute("ALTER TABLE referentiel_niveaux ADD COLUMN mer_referentiel TEXT NOT NULL "
                     "DEFAULT ''")
        faits.append("referentiel_niveaux.mer_referentiel")
    if ajout:
        n = len(deduire(conn, appliquer=True))
        faits.append(f"modes de mise en route déduits : {n}")
    # v0.62.3 (MU1) — `progression` → `objectifs_mer` (idempotent ; le lien
    # `mer_referentiel` d'un référentiel d'avant est gardé).
    n = conn.execute("UPDATE referentiel_niveaux SET mise_en_route = 'objectifs_mer' "
                     "WHERE mise_en_route = 'progression'").rowcount
    if n:
        faits.append(f"modes « progression » devenus « objectifs_mer » : {n}")
    return faits


def normaliser_mode(mode) -> str:
    """MU1 — '' / valeur connue ; `progression` → `objectifs_mer`."""
    m = (mode or "").strip() if isinstance(mode, str) or mode is None else mode
    return ALIAS.get(m, m)


def deduire(conn, appliquer: bool = False) -> list[dict]:
    """D18a — [{id, mode, mer}] des principaux dont le mode se déduit sûrement
    (et encore non renseigné)."""
    cols = _cols(conn)
    lignes = [dict(zip(("id", "niveau", "version", "source", "type_ref", "etat", "cartes",
                        "mode"), r)) for r in conn.execute(
        "SELECT id, niveau, version, COALESCE(source, 'interne'), "
        "COALESCE(type_ref, 'principal'), etat, "
        + ("COALESCE(cartes_automatisme, 0)" if "cartes_automatisme" in cols else "0") + ", "
        + ("COALESCE(mise_en_route, '')" if "mise_en_route" in cols else "''")
        + " FROM referentiel_niveaux")]
    out = []
    for r in lignes:
        if r["type_ref"] != "principal" or r["mode"] or r["etat"] == "annule":
            continue
        if r["cartes"]:
            out.append({"id": r["id"], "mode": "cartes", "mer": ""})
            continue
        if r["source"] != "interne" or not r["version"]:
            continue
        mers = [m for m in lignes if m["type_ref"] == "mer" and m["source"] == "interne"
                and m["niveau"] == r["niveau"] and m["etat"] != "annule"
                and m["version"] == r["version"] + "b"]
        if len(mers) == 1:
            out.append({"id": r["id"], "mode": "progression", "mer": mers[0]["id"]})
    if appliquer and colonnes_presentes(conn):
        for d in out:
            conn.execute("UPDATE referentiel_niveaux SET mise_en_route = ?, mer_referentiel = ? "
                         "WHERE id = ?", (d["mode"], d["mer"], d["id"]))
    return out


def lire(conn, ref_id: str) -> dict:
    """{mode, mer, libelle} ('' si non renseigné ou colonnes absentes) ; `mer` :
    lien d'un référentiel d'avant le modèle unique (MU1), '' sinon."""
    if not colonnes_presentes(conn):
        return {"mode": "", "mer": "", "libelle": LIBELLES[""]}
    r = conn.execute("SELECT mise_en_route, mer_referentiel FROM referentiel_niveaux "
                     "WHERE id = ?", (ref_id,)).fetchone()
    mode = normaliser_mode((r[0] if r else "") or "")
    mer = (r[1] if r else "") or ""
    mer = mer if mode == "objectifs_mer" else ""
    return {"mode": mode, "mer": mer, "libelle": libelle(mode, mer)}


def libelle(mode: str, mer: str = "") -> str:
    """Libellé du mode ; un référentiel d'avant lié à un référentiel de MER garde le
    libellé d'avant (« progression de mise en route (2026_N09b) »)."""
    mode = normaliser_mode(mode)
    if mode == "objectifs_mer" and mer:
        return f"{LIBELLES['progression']} ({mer})"
    return LIBELLES.get(mode or "", mode or "")


def _ref(conn, ref_id: str | None):
    if not ref_id:
        return None
    cols = _cols(conn)
    sel = ", ".join(c if c in cols else f"'' AS {c}" for c in
                    ("niveau", "etat", "type_ref", "source", "gabarit_documents",
                     "mer_referentiel"))
    return conn.execute(f"SELECT {sel} FROM referentiel_niveaux WHERE id = ?",
                        (ref_id,)).fetchone()


def valider(conn, ref_id: str | None, mode, mer, niveau: str | None = None,
            gabarit: str | None = None, source: str | None = None) -> tuple[str, str]:
    """(mode, mer) normalisés ; MiseEnRouteErreur sinon. `niveau`, `gabarit`,
    `source` : ceux du référentiel (lus d'après `ref_id` s'ils ne sont pas donnés ;
    avant la création, l'appelant les donne). MU5 : `objectifs_mer` sans référentiel
    de MER (le lien d'un référentiel d'avant est seulement gardé)."""
    mode = normaliser_mode(mode)
    if mode not in ("",) + MODES:
        raise MiseEnRouteErreur(f"mode de mise en route inconnu : {mode!r} "
                                f"(attendu : {', '.join(MODES)} ou vide)")
    mer = (mer or "").strip() if isinstance(mer, str) or mer is None else ""
    if mode != "objectifs_mer":
        return mode, ""
    r = _ref(conn, ref_id)
    actuel = ((r[5] if r else "") or "") if r is not None else ""
    if mer and mer != actuel:
        raise MiseEnRouteErreur("plus de référentiel de mise en route séparé (modèle unique, "
                                "v0.62.3) : en mode « objectifs traités en MER », cocher les "
                                "objectifs « traité en MER » de ce référentiel")
    src = source or ((r[3] if r else "") or "interne")
    gab = gabarit if gabarit is not None else ((r[4] if r else "") or "")
    if src == "interne" and gab and gab != "sixieme":
        raise MiseEnRouteErreur("objectifs traités en MER : modèle « Fiches de cours par "
                                "objectif » seulement (au modèle « Notions et méthodes », "
                                "choisir « cartes d'automatisme » ou « aucune »)")
    return mode, mer


def _traite_des_objectifs_en_mer(conn, ref_id: str) -> bool:
    try:
        return conn.execute("SELECT 1 FROM referentiel_objectifs_mer WHERE referentiel_id = ? "
                            "LIMIT 1", (ref_id,)).fetchone() is not None
    except sqlite3.Error:
        return False


def _nb_objectifs_coches(conn, ref_id: str) -> int:
    try:
        return conn.execute("SELECT COUNT(*) FROM referentiel_objectifs_mer WHERE "
                            "referentiel_id = ?", (ref_id,)).fetchone()[0]
    except sqlite3.Error:
        return 0


def objectifs_mer_actifs(conn, ref_id: str | None) -> bool:
    """MU3 — les objectifs cochés « traité en MER » comptent-ils ? (mode
    `objectifs_mer`)."""
    return bool(ref_id) and lire(conn, ref_id)["mode"] == "objectifs_mer"


def cartes_ignorees(conn, ref_id: str | None) -> bool:
    """MU3 — les cartes d'automatisme sont-elles ignorées ? (mode `aucune` ou
    `objectifs_mer` ; non renseigné : comme avant)."""
    return bool(ref_id) and lire(conn, ref_id)["mode"] in ("aucune", "objectifs_mer")


def _option_cartes_brute(conn, ref_id: str) -> bool:
    if "cartes_automatisme" not in _cols(conn):
        return False
    r = conn.execute("SELECT cartes_automatisme FROM referentiel_niveaux WHERE id = ?",
                     (ref_id,)).fetchone()
    return bool(r and r[0])


def _nb_cartes(conn, ref_id: str) -> int:
    """Cartes d'automatisme rattachées aux objectifs du niveau (périmètre principal)."""
    r = _ref(conn, ref_id)
    if r is None:
        return 0
    try:
        from services.fiches_cycle4 import cartes_rattachees
        return len(cartes_rattachees(conn, r[0]))
    except sqlite3.Error:
        return 0


def consequences(conn, ref_id: str, mode) -> dict:
    """MU4 — ce qu'un passage au mode `mode` ignorera (rien n'est effacé) :
    {mode, objectifs_coches, cartes, ignores: [phrases], option_cartes_posee}."""
    mode = normaliser_mode(mode)
    n_obj = _nb_objectifs_coches(conn, ref_id)
    option = _option_cartes_brute(conn, ref_id)
    n_cartes = _nb_cartes(conn, ref_id) if option else 0
    ignores = []
    if n_obj and mode != "objectifs_mer":
        ignores.append(f"{n_obj} objectif(s) coché(s) « traité en MER » ignoré(s) : ils "
                       "restent dans les documents de leur séquence (les cases sont "
                       "gardées, elles revivront en mode « objectifs traités en MER »)")
    if option and mode in ("aucune", "objectifs_mer") and n_cartes:
        ignores.append(f"{n_cartes} carte(s) d'automatisme rattachée(s) ignorée(s) : ni "
                       "récapitulatif, ni planches, ni tests courts de cartes, ni validation "
                       "(les cartes et leurs rattachements sont gardés)")
    r = _ref(conn, ref_id)
    pose = bool(mode == "cartes" and not option and r is not None
                and (r[4] or "") == "sixieme" and (r[2] or "principal") == "principal")
    return {"mode": mode, "objectifs_coches": n_obj, "cartes": n_cartes,
            "ignores": ignores, "option_cartes_posee": pose}


def avertissements(conn, ref_id: str) -> list[str]:
    """MU3, MU5 — avertissements (non bloquants) de la validation d'un principal."""
    m = lire(conn, ref_id)
    if not m["mode"]:
        return []
    out = list(consequences(conn, ref_id, m["mode"])["ignores"])
    if m["mode"] == "objectifs_mer" and not m["mer"] \
            and not _traite_des_objectifs_en_mer(conn, ref_id):
        out.append("mode « objectifs traités en MER » : aucun objectif coché « traité en "
                   "MER » (bouton « Cocher les objectifs issus des anciennes mises en route » "
                   "en 6e)")
    return out


def raison_objectifs_mer(conn, ref_id: str) -> str:
    """v0.62.2 (D18e) — remplacée par MU3 (v0.62.3) : des objectifs cochés hors du
    mode `objectifs_mer` sont ignorés (avertissement), plus une raison de
    non-validation. Toujours ''."""
    return ""


def poser(conn, ref_id: str, mode, mer=None, creation: bool = False) -> dict:
    """D18b — Écrit le mode d'un référentiel principal non figé (à la création :
    sans contrôle d'état). Retourne `lire` + `avertissements` (MU4 : ce qui est
    désormais ignoré) + `option_cartes_posee`."""
    migrer(conn)
    r = conn.execute("SELECT COALESCE(type_ref, 'principal'), etat FROM referentiel_niveaux "
                     "WHERE id = ?", (ref_id,)).fetchone()
    if r is None:
        raise MiseEnRouteErreur(f"Référentiel introuvable : {ref_id}", "introuvable", 404)
    if r[0] != "principal":
        raise MiseEnRouteErreur("le mode de mise en route ne concerne que les référentiels "
                                "principaux", "type_ref_invalide")
    if not creation and (r[1] in ETATS_FIGES or r[1] == "annule"):
        raise MiseEnRouteErreur("référentiel figé : mode de mise en route en lecture seule",
                                "referentiel_fige", 409)
    mode, mer = valider(conn, ref_id, mode, mer)
    cons = consequences(conn, ref_id, mode)
    avant = lire(conn, ref_id)["mode"]
    if avant != mode and not creation:
        _dater_changement(conn, ref_id)
    conn.execute("UPDATE referentiel_niveaux SET mise_en_route = ?, mer_referentiel = ? "
                 "WHERE id = ?", (mode, mer, ref_id))
    if cons["option_cartes_posee"]:                      # MU4 — mode cartes au modèle Fiches
        conn.execute("UPDATE referentiel_niveaux SET cartes_automatisme = 1 WHERE id = ?",
                     (ref_id,))
    return {**lire(conn, ref_id), "avertissements": cons["ignores"],
            "option_cartes_posee": cons["option_cartes_posee"]}


def _dater_changement(conn, ref_id: str) -> None:
    """MU4 — changer de mode change les documents (objectifs en MER, cartes) : ceux
    compilés avant deviennent « périmés » (même date que OM9, v0.62.2)."""
    try:
        conn.execute("INSERT INTO referentiel_objectifs_mer_maj (referentiel_id, date) VALUES "
                     "(?, strftime('%Y-%m-%d %H:%M:%S', 'now')) ON CONFLICT(referentiel_id) DO "
                     "UPDATE SET date = excluded.date", (ref_id,))
    except sqlite3.Error:
        pass


def pour_echange(conn, ref_id: str) -> dict | None:
    """D18d, MU2 — {"mode", "mer"?} pour le format d'échange (nom d'échange :
    `progression` pour `objectifs_mer`) ; None si non renseigné."""
    m = lire(conn, ref_id)
    if not m["mode"]:
        return None
    return {"mode": NOM_ECHANGE.get(m["mode"], m["mode"]),
            **({"mer": m["mer"]} if m["mer"] else {})}


def editeur(conn, ref_id: str) -> dict:
    """v0.61.1 (M1) — Ce que l'éditeur d'un référentiel (externe compris)
    affiche : `lire` + `modifiable` (principal ni figé ni annulé, même règle
    que `poser` et la route GET …/mise-en-route) + `modes` (MU1) + ce que chaque
    mode ignorerait (MU4 : `consequences`)."""
    migrer(conn)
    r = conn.execute("SELECT niveau, etat, COALESCE(type_ref, 'principal') FROM "
                     "referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    if r is None:
        return {**lire(conn, ref_id), "modifiable": False, "mers": [], "type_ref": "",
                "modes": _modes()}
    return {**lire(conn, ref_id), "type_ref": r[2],
            "modifiable": r[2] == "principal" and r[1] not in ETATS_FIGES and r[1] != "annule",
            "mers": [],                                  # v0.62.3 (MU1) — plus de choix
            "modes": _modes(),
            "objectifs_mer": _traite_des_objectifs_en_mer(conn, ref_id),
            "consequences": {m: consequences(conn, ref_id, m)["ignores"]
                             for m in ("",) + MODES}}


def _modes() -> list[dict]:
    return [{"valeur": m, "libelle": LIBELLES[m]} for m in MODES]


def referentiels_mer(conn, niveau: str) -> list[dict]:
    """Référentiels de MER du niveau (ancien modèle : lecture seulement depuis la
    v0.62.3)."""
    return [{"id": r[0], "version": r[1], "source": r[2], "etat": r[3]} for r in conn.execute(
        "SELECT id, version, COALESCE(source, 'interne'), etat FROM referentiel_niveaux WHERE "
        "niveau = ? AND COALESCE(type_ref, 'principal') = 'mer' AND etat <> 'annule' "
        "ORDER BY version, id", (niveau,))]
