"""services/referentiel_documents_compilation.py — v0.13.6.5.1

Compilation des documents publiables d'un référentiel.

Pipeline
--------

Un document publiable du catalogue (cf. services/referentiel_documents.py)
peut être :
  - **Unitaire** (un seul PDF) : livret_cours, livret_exercices,
    livret_fiches, livret_plans, livret_corriges, livret_cartes_recap,
    livret_cartes_planches
  - **Multi-cible** (N PDFs) :
    - `livret_sequence` : 14 PDFs (un par séquence du niveau)
    - `evaluation` : N PDFs (un par évaluation déclarée pour le niveau)

Pour chaque cible :
  1. Le service de génération métier produit un .tex
     (ex: services.livret_sequence.generer_livret_sequence)
  2. compilateur_pdf.compiler_atome compile en PDF
  3. Le PDF est écrit dans data/referentiels/<ref_id>/<nom>.pdf
  4. Le log pdflatex (tronqué) est conservé

À la fin :
  - compile_ok = 1 si toutes les cibles ont compilé OK, 0 sinon
  - compile_date = maintenant
  - compile_log = log textuel tronqué (~5000 char)
  - compile_en_cours = 0

Statut de progression
---------------------

Un dict global `_STATUTS_COMPILATION` indexé par doc_id permet à l'UI
de poller `/api/.../compiler/statut` pour récupérer l'avancement
(cible courante, nb cibles faites, nb total).

Compilation asynchrone (thread)
-------------------------------

`compiler_document_async(store, doc_id)` lance la compilation dans un
thread daemon et retourne immédiatement. L'UI poll ensuite.

État effectif d'un document
---------------------------

`etat_effectif_document(doc, conn) → str` parmi :
  - 'non_compile' : compile_date est NULL
  - 'en_cours'    : compile_en_cours = 1
  - 'ko'          : compile_ok = 0
  - 'perime'      : compile_ok = 1 mais des atomes ont été modifiés depuis
  - 'ok'          : compile_ok = 1 et aucun atome modifié depuis

Pour v0.13.6.5.1, le calcul de péremption est **large** : on compare
compile_date avec le max des mtime de tous les atomes du niveau. Une
finesse atome→documents sera ajoutée plus tard.

Types non implémentés
---------------------

Les 4 services métier suivants n'existent pas encore et seront créés
en v0.13.6.5.2 :
  - livret_fiches
  - livret_corriges
  - livret_cartes_recap
  - livret_cartes_planches

Une tentative de compilation sur ces types renvoie une erreur claire
('type_non_implemente') et pose compile_ok=0 avec un log explicite.
"""
from __future__ import annotations

import json
import logging
import sqlite3
import threading
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any

from services.compilateur_pdf import compiler_atome, detecter_pdflatex

logger = logging.getLogger(__name__)


# ── Statut de progression en mémoire ────────────────────────────────────────
#
# Clé : doc_id. Valeur : dict {en_cours, total, fait, etape_courante,
# erreur_globale (str|None)}.
#
# Le statut est créé à l'entrée de compiler_document_async, mis à jour à
# chaque cible compilée, et finalisé à la sortie. L'UI poll ce dict via
# l'API.

_STATUTS_COMPILATION: dict[str, dict[str, Any]] = {}
_LOCK_STATUTS = threading.Lock()


_TOTAL_PASSES_PDFLATEX = 2  # cf. _lancer_pdflatex appelé 2 fois (compilateur_pdf.py)


def _statut_initial(doc_id: str, total: int, type_document: str) -> dict:
    return {
        'doc_id':           doc_id,
        'type_document':    type_document,
        'en_cours':         True,
        'total':            total,
        'fait':             0,
        'etape_courante':   f"Préparation de {type_document}",
        'erreur_globale':   None,
        # v0.15.2.6 + v0.15.2.7 — compteur de pages pdflatex.
        # `chemin_log_courant` pointe sur le LIVE log dans le workdir
        # pdflatex (cf. orch.chemin_log_courant_cible), pas sur
        # l'artefact final qui n'est écrit qu'APRÈS la compilation.
        'cible_en_cours_key':  None,
        'chemin_log_courant':  None,
        'page_courante':       None,
        # v0.15.2.8 — numéro de passe pdflatex en cours (1 ou 2) +
        # nombre total de passes (constant, exposé pour affichage UI
        # `passe N/2`).
        'passe_courante':      None,
        'passes_total':        _TOTAL_PASSES_PDFLATEX,
    }


def _maj_statut(doc_id: str, **kwargs) -> None:
    """Met à jour le statut courant d'une compilation."""
    with _LOCK_STATUTS:
        s = _STATUTS_COMPILATION.get(doc_id)
        if s is None:
            return
        s.update(kwargs)


def lire_statut(doc_id: str) -> dict | None:
    """API de lecture du statut courant. Renvoie None si aucune compilation
    en cours ou tracée pour ce doc.

    v0.15.2.6 — Enrichit avec `page_courante` lu depuis le `.log` pdflatex
    pour donner à l'UI un signal de vie quasi-temps-réel (polling 700ms).

    v0.15.2.7 — Bugfix : on lit le LIVE log dans le workdir
    (`chemin_log_courant`) et plus l'artefact final qui n'est écrit
    qu'APRÈS la compilation. Sans ce correctif, on parsait toujours le
    log de la compilation PRÉCÉDENTE de la même cible (d'où l'affichage
    figé sur « la page totale » du précédent compile, ou rien si c'était
    le premier compile).
    """
    with _LOCK_STATUTS:
        s = _STATUTS_COMPILATION.get(doc_id)
        if s is None:
            return None
        s = dict(s)  # copie défensive avant de relâcher le lock

    # Enrichissement hors lock : I/O sur le fichier .log live.
    if s.get('en_cours') and s.get('chemin_log_courant'):
        from services.log_pdflatex_parser import progression_courante
        prog = progression_courante(Path(s['chemin_log_courant']))
        if prog and 'page_courante' in prog:
            s['page_courante'] = prog['page_courante']
    return s


def _finaliser_statut(doc_id: str, erreur: str | None = None) -> None:
    """Marque la compilation comme terminée mais garde l'état accessible
    quelques secondes pour que l'UI puisse récupérer le résultat final
    avant d'arrêter le polling.

    On n'efface pas tout de suite : l'UI a besoin de voir un dernier
    `en_cours=false` pour stopper son polling. On compte sur l'écriture
    en BDD (compile_ok, compile_date) pour la persistance — le statut
    en mémoire est purement transitoire.
    """
    with _LOCK_STATUTS:
        s = _STATUTS_COMPILATION.get(doc_id)
        if s is None:
            return
        s['en_cours'] = False
        if erreur:
            s['erreur_globale'] = erreur


# ── v0.60.3 — Noms des PDF du modèle « Fiches » : niveau réel ───────────────
#
# Signalement de Laurent (19 novembre) : « les livrets, corrections enseignant
# et plans de travail sont nommés avec "6e" même en 4e ». Les clés des types
# du modèle Fiches finissent par `_6e` (nom interne du module LaTeX
# `seqenseigne-style6e`, clés G3 partagées avec l'appli de classe : elles ne
# changent pas) ; seuls les noms de fichiers et les libellés prennent le niveau
# réel. Décisions (doc/redemarrage_v0_60_3.md) :
#   - N1 : nom = clé dont le suffixe `_6e` devient le niveau du référentiel
#     (`livret_sequence_4e__N11__C2.pdf`) ; le reste du nom est inchangé ; en
#     6e le nom ne change pas (PDF figés, publications et liens intacts) ;
#   - N2 : une cible dont le nom a changé garde l'ancien dans `noms_anciens` :
#     les lectures (téléchargement, PDF figés, publication) le cherchent en
#     secours tant que le document n'a pas été recompilé ; la compilation pose
#     le nouveau nom et supprime l'ancien PDF (plus de fichier orphelin) ;
#   - N3 : identifiant de cible (`cible_id`) et clé d'artefact inchangés : ni
#     recompilation forcée, ni lien côté classe à refaire.

_NIVEAUX_FICHIER = {"N09": "6e", "N10": "5e", "N11": "4e", "N12": "3e"}
SUFFIXE_CLE_FICHES = "_6e"


def niveau_fichier(conn: sqlite3.Connection, niveau: str) -> str:
    """Niveau en ASCII pour un nom de fichier : « 4ème » → « 4e », « CM1 » →
    « CM1 » (d'après `param_niveaux.nom_court`) ; N09…N12 sans table : 6e…3e ;
    inconnu : le code du niveau."""
    import re
    try:
        from services.param_niveaux import lire_nom_court
        nc = (lire_nom_court(conn, niveau) or "").strip()
    except Exception:
        nc = ""
    if not nc or nc == niveau:
        nc = _NIVEAUX_FICHIER.get(niveau, niveau or "")
    m = re.fullmatch(r"(\d+)\s*(?:ème|eme|e)", nc)
    if m:
        return f"{m.group(1)}e"
    return re.sub(r"[^A-Za-z0-9]", "", nc) or re.sub(r"[^A-Za-z0-9]", "", niveau or "") \
        or "niveau"


def racine_fichier(type_document: str, nf: str) -> str:
    """Racine du nom de fichier d'un type : `livret_sequence_6e` → `livret_sequence_4e`
    (clés du modèle Fiches) ; les autres clés sont reprises telles quelles."""
    if type_document.endswith(SUFFIXE_CLE_FICHES):
        return type_document[:-len(SUFFIXE_CLE_FICHES)] + "_" + nf
    return type_document


def noms_cible(type_document: str, nf: str, suite: str = "") -> dict:
    """{'nom_fichier', ['noms_anciens']} d'une cible : `suite` = ce qui suit la
    racine (`__N11__C2`, vide pour une cible annuelle)."""
    nom = f"{racine_fichier(type_document, nf)}{suite}.pdf"
    ancien = f"{type_document}{suite}.pdf"
    return {"nom_fichier": nom, **({"noms_anciens": [ancien]} if ancien != nom else {})}


def noms_pdf(cible: dict) -> list[str]:
    """Noms possibles du PDF d'une cible, le nom courant d'abord (N2)."""
    noms = [cible.get("nom_fichier")] + list(cible.get("noms_anciens") or [])
    return [n for n in dict.fromkeys(noms) if n]


def trouver_pdf(dossier: Path, cible: dict) -> Path | None:
    """Premier PDF existant de la cible dans `dossier` (nom courant, puis
    anciens noms) ; None sinon."""
    for n in noms_pdf(cible):
        p = Path(dossier) / n
        if p.is_file():
            return p
    return None


# ── Cibles d'un document : pour les types multi-cible ───────────────────────


# v0.62.0 (E4) — Sujets publiés comme cibles distinctes (cadrage des progressions,
# question 8 ; ROADMAP : « publier les trois sujets ensemble demanderait des cibles par
# sujet »). L'option « Sujet » d'un document d'évaluations accepte une valeur à plusieurs
# sujets (« ABC » : A, B et C ; « AB » pour les tests courts) : chaque cible devient une
# cible par sujet, d'identifiant `<cible>/sujet-A` (suffixe), de fichier `…__A.pdf`, de
# clé `sujet` (le compilateur l'impose au générateur). Un test court n'a pas de sujet C
# (C4). Une valeur à un seul sujet (A, B ou C) : cibles inchangées (identifiants, noms).
SUJETS_MULTIPLES = {"ABC": ("A", "B", "C"), "AB": ("A", "B")}
TYPES_SUJETS = ("evaluation_6e", "tests_courts_6e", "mer_tests_courts_6e",
                "objectifs_mer_tests_courts_6e")                 # v0.62.2
# v0.62.2 (FM7) — documents des cartes d'automatisme : sans cible pour un référentiel
# qui traite des objectifs en MER (cartes réservées aux enveloppes Leitner).
TYPES_CARTES_FM7 = ("livret_cartes_recap", "livret_cartes_planches", "planches_parties_6e",
                    "tests_courts_6e")
from services.gabarits_documents import TYPES_OBJECTIFS_MER  # noqa: E402  (v0.62.2)
SUFFIXE_SUJET = "/sujet-"


def sujet_de_cible(cible_id: str) -> str:
    """« EV01/N09/A1/sujet-B » → « B » ; '' sans suffixe de sujet."""
    i = (cible_id or "").rfind(SUFFIXE_SUJET)
    return cible_id[i + len(SUFFIXE_SUJET):] if i >= 0 else ""


def sans_sujet(cible_id: str) -> str:
    """Identifiant de la cible sans son suffixe de sujet."""
    i = (cible_id or "").rfind(SUFFIXE_SUJET)
    return cible_id[:i] if i >= 0 else (cible_id or "")


def _options_document(conn: sqlite3.Connection, doc_id: str | None) -> dict:
    import json as _json
    if not doc_id:
        return {}
    try:
        r = conn.execute("SELECT options FROM referentiel_documents WHERE id = ?",
                         (doc_id,)).fetchone()
        return (_json.loads(r[0] or '{}') if r else {}) or {}
    except (sqlite3.Error, TypeError, ValueError):
        return {}


def _par_sujet(conn: sqlite3.Connection, cibles: list[dict], sujets: tuple) -> list[dict]:
    from services import evaluations_v2 as ev2
    out = []
    for c in cibles:
        test_court = (c.get('eval_id') is not None
                      and ev2.type_evaluation(conn, c['eval_id']) == 'test_court')
        for s in sujets:
            if s == 'C' and test_court:
                continue
            d = dict(c)
            d['sujet'] = s
            d['cible_id'] = f"{c['cible_id']}{SUFFIXE_SUJET}{s}"
            d['libelle'] = f"{c.get('libelle', '')} — sujet {s}"
            if c.get('titre_doc'):
                d['titre_doc'] = f"{c['titre_doc']} — sujet {s}"
            d['nom_fichier'] = c['nom_fichier'][:-4] + f"__{s}.pdf" \
                if c.get('nom_fichier', '').endswith('.pdf') else f"{c.get('nom_fichier', '')}__{s}"
            if c.get('noms_anciens'):
                d['noms_anciens'] = [n[:-4] + f"__{s}.pdf" for n in c['noms_anciens']
                                     if n.endswith('.pdf')]
            out.append(d)
    return out


def lister_cibles_document(conn: sqlite3.Connection, doc_id: str,
                           ref_id: str, type_document: str
                           ) -> list[dict]:
    """Cibles du document (`_lister_cibles`), une par sujet quand l'option « Sujet » vaut
    plusieurs sujets (v0.62.0, E4)."""
    cibles = _lister_cibles(conn, doc_id, ref_id, type_document)
    if type_document in TYPES_SUJETS:
        sujets = SUJETS_MULTIPLES.get(str(_options_document(conn, doc_id).get('sujet') or ''))
        if sujets:
            cibles = _par_sujet(conn, cibles, sujets)
    return cibles


def _lister_cibles(conn: sqlite3.Connection, doc_id: str,
                   ref_id: str, type_document: str
                   ) -> list[dict]:
    """Liste les cibles à compiler pour ce document.

    Retourne une liste de dicts avec au moins :
      - 'cible_id'  : identifiant unique de la cible (ex: 'N10/S01' ou eval_id)
      - 'libelle'   : texte court pour l'UI
      - 'nom_fichier' : nom du PDF dans le dossier référentiel
                        (ex: 'livret_sequence__N10__S01.pdf')

    Pour les types unitaires, renvoie une liste à 1 élément avec cible_id
    = 'unique' et nom_fichier = '<type>.pdf'.
    """
    niveau = _niveau_du_referentiel(conn, ref_id)
    # v0.62.2 (FM1) — objectifs traités en MER par ce référentiel (vide : cibles d'avant).
    from services.filtrage_mer import objectifs_exclus
    exclus = objectifs_exclus(conn, ref_id)
    if type_document in TYPES_CARTES_FM7:
        # FM7 — pas de cartes d'automatisme ; v0.62.3 (MU3) — ni en mode « aucune » ou
        # « objectifs traités en MER » (cartes ignorées, gardées).
        from services.mise_en_route_referentiel import cartes_ignorees
        if exclus or cartes_ignorees(conn, ref_id):
            return []
    if type_document in TYPES_OBJECTIFS_MER:       # v0.62.2 — document de MER
        return _cibles_objectifs_mer(conn, ref_id, niveau, type_document)

    if type_document == 'livret_sequence':
        # 14 séquences du niveau (codes S01..S14 réellement présents)
        rows = conn.execute("""
            SELECT DISTINCT sequence_code FROM sequences_par_niveau
             WHERE niveau = ?
             ORDER BY sequence_code
        """, (niveau,)).fetchall()
        cibles = []
        for r in rows:
            seq = r['sequence_code']
            cibles.append({
                'cible_id':    f"{niveau}/{seq}",
                'libelle':     f"Livret {niveau}/{seq}",
                'nom_fichier': f"livret_sequence__{niveau}__{seq}.pdf",
                'niveau':      niveau,
                'sequence':    seq,
            })
        return cibles

    if type_document == 'livret_fiches':
        # v0.48.1 — Découpage : un livret annuel (cible 'unique'), un livret
        # par séquence ayant des fiches (cible 'N11/S05'), ou les deux.
        import json as _json
        r = conn.execute("SELECT options FROM referentiel_documents WHERE id = ?",
                         (doc_id,)).fetchone()
        try:
            opts = _json.loads(r['options']) if r and r['options'] else {}
        except (TypeError, ValueError):
            opts = {}
        decoupage = opts.get('decoupage_fiches') or 'annuel'
        cibles = []
        if decoupage in ('annuel', 'les_deux'):
            cibles.append({'cible_id': 'unique', 'libelle': 'Livret Fiches',
                           'nom_fichier': 'livret_fiches.pdf', 'niveau': niveau})
        if decoupage in ('par_sequence', 'les_deux'):
            for row in conn.execute("""
                SELECT DISTINCT sequence FROM fiches_resume
                 WHERE niveau = ? ORDER BY sequence
            """, (niveau,)).fetchall():
                seq = row['sequence']
                cibles.append({
                    'cible_id':    f"{niveau}/{seq}",
                    'libelle':     f"Fiches {niveau}/{seq}",
                    'nom_fichier': f"livret_fiches__{niveau}__{seq}.pdf",
                    'niveau':      niveau,
                    'sequence':    seq,
                })
        return cibles

    if type_document in ('livret_sequence_6e', 'fiches_cours_6e', 'corriges_6e',
                         'plans_travail_6e', 'cartes_mentales_6e'):
        return _cibles_6e(conn, doc_id, niveau, type_document, exclus)
    if type_document == 'evaluation_6e':
        cibles = _filtrer_tests_courts(conn, doc_id, ref_id,
                                       _cibles_evaluations_6e(conn, niveau))
        if exclus:                                 # v0.62.2 (FM4)
            from services.filtrage_mer import evaluation_toute_en_mer
            cibles = [c for c in cibles
                      if not evaluation_toute_en_mer(conn, c['eval_id'], exclus)]
        return cibles
    if type_document == 'planches_parties_6e':                   # v0.61.1 (P1)
        return _cibles_planches_parties(conn, niveau)
    if type_document == 'tests_courts_6e':                       # v0.60.1 (D17a)
        from services.documents_evaluation_v2 import cibles_tests_courts
        return cibles_tests_courts(conn, niveau)
    if type_document in ('travaux_personnels_6e', 'activites_complementaires_6e',
                         'seances_atelier_6e'):
        cibles = _cibles_documents_6e(conn, niveau, type_document)
        if exclus:                                 # v0.62.2 (FM5)
            from services.filtrage_mer import sort_atome
            cibles = [c for c in cibles
                      if sort_atome(conn, c['exercice_id'], exclus) != 'retirer']
        return cibles
    if type_document in TYPES_MER:                      # v0.54.0 (RI6)
        return _cibles_mer(conn, niveau, type_document)

    if type_document in ('livret_cartes_recap', 'livret_cartes_planches'):
        from services.fiches_cycle4 import perimetre_cartes_objectifs
        if perimetre_cartes_objectifs(conn, ref_id):                 # v0.59.1
            return _cibles_cartes_fiches(niveau, type_document,
                                         _sequences_cartes_fiches(conn, niveau))

    if type_document == 'livret_cartes_planches':
        # v0.15.2.5 — uniquement des cibles par séquence.
        #
        # Historique :
        # - v0.15.2.3 : 1 unique cible (toutes planches) — 5min40 sur N10,
        #   dépassait le timeout (300s) et échouait.
        # - v0.15.2.4 : ajout d'une cible 'unique' + 14 cibles par séquence.
        #   Test terrain : la cible 'unique' s'exécutait en premier, bloquait
        #   la barre de progression à 0/15 pendant >5min, puis échouait.
        #   Les cibles par séquence (~25-30s chacune) fonctionnent.
        # - v0.15.2.5 : suppression de la cible 'unique'. Le générateur garde
        #   son support de `sequence=None` (utilisable via script si besoin),
        #   mais l'orchestrateur n'expose plus que les cibles par séquence.
        rows = conn.execute("""
            SELECT DISTINCT sequence FROM cartes_automatisme
             WHERE niveau = ? AND etat_code = 'valide'
             ORDER BY sequence
        """, (niveau,)).fetchall()
        cibles = []
        for r in rows:
            seq = r['sequence']
            cibles.append({
                'cible_id':    f"{niveau}/{seq}",
                'libelle':     f"Planches {niveau}/{seq}",
                'nom_fichier': f"livret_cartes_planches__{niveau}__{seq}.pdf",
                'niveau':      niveau,
                'sequence':    seq,
            })
        return cibles

    if type_document == 'evaluation':
        # Toutes les évaluations du niveau
        rows = conn.execute("""
            SELECT id, numero, titre FROM evaluations
             WHERE niveau = ?
             ORDER BY ordre, numero, id
        """, (niveau,)).fetchall()
        cibles = []
        for r in rows:
            cibles.append({
                'cible_id':    r['id'],
                'libelle':     f"Éval {r['numero']:02d} : {r['titre'] or '(sans titre)'}",
                'nom_fichier': f"evaluation__{r['id']}.pdf",
                'niveau':      niveau,
                'eval_id':     r['id'],
            })
        return cibles

    if type_document == 'plan_mise_en_route_6e':          # v0.62.4 (PM1)
        from services.objectifs_mer import objectifs_traites_en_mer
        if not [d for d in objectifs_traites_en_mer(conn, ref_id) if d['present']]:
            return []                                     # rien sans objectif en MER
        return [{'cible_id': 'unique', 'libelle': "Plan de mise en route", 'niveau': niveau,
                 **noms_cible(type_document, niveau_fichier(conn, niveau))}]

    if type_document == 'vue_ensemble':                   # v0.59.2 (V1)
        return [{'cible_id': 'unique', 'libelle': "Vue d'ensemble",
                 'nom_fichier': 'vue_ensemble.pdf', 'niveau': niveau}]

    # Types unitaires
    return [{
        'cible_id':    'unique',
        'libelle':     type_document.replace('_', ' ').title(),
        'nom_fichier': f"{type_document}.pdf",
        'niveau':      niveau,
    }]


def _sequences_cartes_fiches(conn: sqlite3.Connection, niveau: str) -> list[str]:
    from services.fiches_cycle4 import sequences_avec_cartes
    return sequences_avec_cartes(conn, niveau, valides=True)


def _cibles_cartes_fiches(niveau: str, type_document: str, sequences: list[str]) -> list[dict]:
    """v0.59.1 — Cibles du récap et des planches d'un référentiel principal
    au modèle Fiches avec l'option cartes. Comme au cycle 4 : planches **par
    séquence** (une cible par séquence qui a des cartes validées), récap
    **annuel** (cible `unique`) — et, en plus, un récap par séquence (document
    enseignant de la séquence, aussi compilé par « Tout compiler »). Les cartes
    sont celles rattachées aux objectifs de la séquence
    (`fiches_cycle4.cartes_du_perimetre`), validées seulement (règle
    existante). La cible porte `perimetre='objectifs'`, que lisent les
    producteurs ; noms de fichiers des cibles du cycle 4."""
    racine = 'Récap' if type_document == 'livret_cartes_recap' else 'Planches'
    cibles = []
    if type_document == 'livret_cartes_recap' and sequences:
        cibles.append({'cible_id': 'unique', 'libelle': 'Récap des cartes (annuel)',
                       'nom_fichier': 'livret_cartes_recap.pdf', 'niveau': niveau,
                       'perimetre': 'objectifs'})
    for seq in sequences:
        cibles.append({
            'cible_id':    f"{niveau}/{seq}",
            'libelle':     f"{racine} {niveau}/{seq}",
            'nom_fichier': f"{type_document}__{niveau}__{seq}.pdf",
            'niveau':      niveau,
            'sequence':    seq,
            'perimetre':   'objectifs',
        })
    return cibles


def _cibles_planches_parties(conn: sqlite3.Connection, niveau: str) -> list[dict]:
    """v0.61.1 (P1) — Une cible par partie d'une séquence du principal qui a
    des cartes validées rattachées à ses objectifs : « N11/A1/p2 » ; `sequence`
    et `partie` rattachent le document (côté classe : documents de la partie)."""
    from services.livret_cartes_planches import parties_avec_cartes
    nf = niveau_fichier(conn, niveau)
    cibles = []
    for seq in _sequences_cartes_fiches(conn, niveau):
        for n in parties_avec_cartes(conn, niveau, seq):
            cibles.append({
                'cible_id':  f"{niveau}/{seq}/p{n}",
                'libelle':   f"Planches {niveau}/{seq} partie {n}",
                **noms_cible('planches_parties_6e', nf, f"__{niveau}__{seq}__p{n}"),
                'niveau':    niveau,
                'sequence':  seq,
                'partie':    n,
                'perimetre': 'objectifs',
            })
    return cibles


def _cibles_6e(conn: sqlite3.Connection, doc_id: str, niveau: str,
               type_document: str, exclus=frozenset()) -> list[dict]:
    """v0.52.1 — Cibles des documents du gabarit « sixieme ».

    - livret_sequence_6e : une cible par séquence du niveau ;
    - corriges_6e, fiches_cours_6e : option `decoupage` (par séquence,
      annuel — cible 'unique' —, ou les deux) ; les fiches de cours ne
      retiennent que les séquences qui ont des fiches de cours.

    Les séquences d'archive du cycle 3 (codes `Xnn`, v0.52.0 D1) ne sont
    jamais des cibles : ce sont d'anciens contenus, pas des séquences du
    référentiel.
    """
    from services.gabarits_documents import type_document as _type
    r = conn.execute("SELECT options FROM referentiel_documents WHERE id = ?",
                     (doc_id,)).fetchone()
    try:
        opts = json.loads(r['options']) if r and r['options'] else {}
    except (TypeError, ValueError):
        opts = {}
    opts = {**_type(type_document).options, **opts}
    if type_document == 'fiches_cours_6e':
        rows = conn.execute("""
            SELECT DISTINCT sequence AS seq FROM fiches_resume
             WHERE niveau = ? ORDER BY sequence
        """, (niveau,)).fetchall()
    elif type_document == 'cartes_mentales_6e':            # v0.55.0
        from services.cartes_mentales import table_presente
        rows = conn.execute("""
            SELECT DISTINCT sequence AS seq FROM cartes_mentales
             WHERE niveau = ? ORDER BY sequence
        """, (niveau,)).fetchall() if table_presente(conn) else []
    else:
        rows = conn.execute("""
            SELECT DISTINCT sequence_code AS seq FROM sequences_par_niveau
             WHERE niveau = ? ORDER BY sequence_code
        """, (niveau,)).fetchall()
    # v0.53.0 (MR7) — ni archives Xnn ni mises en route Mnn (hors principal).
    from services.mises_en_route_6e import hors_principal
    sequences = [x['seq'] for x in rows if x['seq'] and not hors_principal(x['seq'])]
    if exclus:                       # v0.62.2 (FM2) — séquences qui n'ont plus rien
        sequences = [q for q in sequences
                     if _sequence_a_contenu(conn, niveau, q, type_document, exclus)]
    nf = niveau_fichier(conn, niveau)                          # v0.60.3 (N1)
    libelles = {'livret_sequence_6e': 'Livret', 'fiches_cours_6e': 'Fiches de cours',
                'plans_travail_6e': 'Plan de travail',
                'corriges_6e': 'Corrigés', 'cartes_mentales_6e': 'Cartes mentales'}
    libelles = {k: f"{v} {nf}" for k, v in libelles.items()}
    decoupage = ('par_sequence' if type_document in ('livret_sequence_6e', 'plans_travail_6e')
                 else opts.get('decoupage') or 'par_sequence')
    cibles = []
    if decoupage in ('annuel', 'les_deux'):
        cibles.append({'cible_id': 'unique',
                       'libelle': f"{libelles[type_document]} (annuel)",
                       **noms_cible(type_document, nf), 'niveau': niveau})
    if decoupage in ('par_sequence', 'les_deux'):
        for seq in sequences:
            cibles.append({
                'cible_id':    f"{niveau}/{seq}",
                'libelle':     f"{libelles[type_document]} {niveau}/{seq}",
                **noms_cible(type_document, nf, f"__{niveau}__{seq}"),
                'niveau':      niveau,
                'sequence':    seq,
            })
    return cibles


def _sequence_a_contenu(conn: sqlite3.Connection, niveau: str, sequence: str,
                        type_document: str, exclus) -> bool:
    """v0.62.2 (FM2) — la séquence a-t-elle encore de quoi faire ce document
    sans les objectifs traités en MER ?"""
    from services import filtrage_mer as fm
    if fm.sequence_vide(conn, niveau, sequence, exclus):
        return False
    if type_document == 'fiches_cours_6e':
        from services.livret_sequence_6e import corps_fiches, lire_sequence_6e
        return bool(corps_fiches(lire_sequence_6e(conn, niveau, sequence, exclus)))
    if type_document == 'cartes_mentales_6e':
        from services.cartes_mentales import cartes_de_sequence
        retirees = fm.numeros_parties_retirees(conn, niveau, sequence, exclus)
        return any(n not in retirees for n in cartes_de_sequence(conn, niveau, sequence))
    return True


def _cibles_evaluations_6e(conn: sqlite3.Connection, niveau: str) -> list[dict]:
    """v0.52.2 — Une cible par évaluation du niveau (options du type :
    sujet, version). Identifiant « EV01/N09/S01 » : le numéro de
    l'évaluation (stable) et la séquence de ses exercices — la cible se
    termine par « /S01 », comme celles des livrets, pour être proposée côté
    classe avec cette séquence ; `titre_doc` distingue les documents d'une
    même séquence."""
    from collections import Counter
    nf = niveau_fichier(conn, niveau)                          # v0.60.3 (N1)
    cibles = []
    for r in conn.execute("SELECT id, numero, titre FROM evaluations WHERE niveau = ? "
                          "ORDER BY ordre, numero, id", (niveau,)).fetchall():
        seqs = Counter(x[0] for x in conn.execute(
            "SELECT e.sequence FROM evaluation_exercices ee JOIN exercices e "
            "ON e.id = ee.exercice_id WHERE ee.evaluation_id = ? AND e.sequence <> ''",
            (r['id'],)))
        seq = seqs.most_common(1)[0][0] if seqs else ''
        # v0.53.0 (MR7) — tests courts des mises en route : documents de la
        # mise en route, pas des évaluations du principal.
        from services.mises_en_route_6e import hors_principal
        if hors_principal(seq):
            continue
        code = f"EV{int(r['numero']):02d}"
        titre = r['titre'] or '(sans titre)'
        c = {'cible_id':    f"{code}/{niveau}/{seq}" if seq else code,
             'libelle':     f"Évaluation {code} : {titre}",
             **noms_cible('evaluation_6e', nf, f"__{niveau}__{seq or 'sans_sequence'}__{code}"),
             'niveau':      niveau,
             'eval_id':     r['id'],
             'titre_doc':   titre}
        if seq:
            c['sequence'] = seq
        cibles.append(c)
    return cibles


def tests_courts_publies(conn: sqlite3.Connection, ref_id: str) -> bool:
    """v0.61.1 (T1) — Le référentiel publie-t-il le document « Tests courts »
    (`tests_courts_6e`, catalogue Fiches avec l'option cartes) ? Oui s'il a ce
    document, coché (`actif`) et offert par son catalogue."""
    import json as _json
    from services.gabarits_documents import types_du_referentiel
    try:
        if 'tests_courts_6e' not in set(types_du_referentiel(conn, ref_id)):
            return False
        rows = conn.execute("SELECT options FROM referentiel_documents WHERE "
                            "referentiel_id = ? AND type_document = 'tests_courts_6e'",
                            (ref_id,)).fetchall()
    except sqlite3.Error:
        return False
    for r in rows:
        try:
            if _json.loads(r[0] or '{}').get('actif'):
                return True
        except (TypeError, ValueError):
            continue
    return False


def _filtrer_tests_courts(conn: sqlite3.Connection, doc_id: str, ref_id: str,
                          cibles: list[dict]) -> list[dict]:
    """v0.61.1 — Cibles du document « Évaluations » sans les tests courts :
      - T1 : quand le document « Tests courts » est publié pour ce
        référentiel (ils n'y figurent plus en double) ;
      - C4 : quand l'option « Sujet » du document vaut C (pas de sujet de
        rattrapage pour un test court).
    Sinon : inchangé. Un référentiel figé (verrouillé, utilisé) garde ses
    documents tels qu'ils ont été figés : T1 ne s'y applique pas."""
    import json as _json
    sujet = ''
    try:
        r = conn.execute("SELECT options FROM referentiel_documents WHERE id = ?",
                         (doc_id,)).fetchone()
        sujet = (_json.loads(r[0] or '{}') if r else {}).get('sujet') or ''
    except (sqlite3.Error, TypeError, ValueError):
        sujet = ''
    r = conn.execute("SELECT etat FROM referentiel_niveaux WHERE id = ?", (ref_id,)).fetchone()
    fige = bool(r) and r[0] in ('verrouille', 'utilise')
    if sujet != 'C' and (fige or not tests_courts_publies(conn, ref_id)):
        return cibles
    from services import evaluations_v2 as ev2
    return [c for c in cibles
            if ev2.type_evaluation(conn, c['eval_id']) != 'test_court']


def _cibles_documents_6e(conn: sqlite3.Connection, niveau: str,
                         type_document: str) -> list[dict]:
    """v0.52.2 — Une cible par atome de la série (TP, AC ou AT) du niveau,
    hors archives Xnn. Identifiant « TP01/N09/S01 » (cf. évaluations)."""
    from services.documents_6e import TYPES_SERIES, LIBELLES_COURTS, atomes_de_la_serie
    serie = TYPES_SERIES[type_document]
    nf = niveau_fichier(conn, niveau)                          # v0.60.3 (N1)
    cibles = []
    for a in atomes_de_la_serie(conn, niveau, serie):
        code = f"{serie}{int(a['num'] or 0):02d}"
        seq = a['sequence']
        titre = a['titre'] or '(sans titre)'
        cibles.append({
            'cible_id':    f"{code}/{niveau}/{seq}",
            'libelle':     f"{LIBELLES_COURTS[serie]} {seq} {code} : {titre}",
            **noms_cible(type_document, nf, f"__{niveau}__{seq}__{code}"),
            'niveau':      niveau,
            'sequence':    seq,
            'exercice_id': a['id'],
            'titre_doc':   titre,
        })
    return cibles


# v0.54.0 (RI6) — Documents d'un référentiel de mises en route (modèle
# « Fiches ») : `type_document` → document de `mises_en_route_6e`.
TYPES_MER = {
    'mer_fiches_cours_6e': 'fiche_cours',
    'mer_seances_6e':      'planche',
    'mer_tests_courts_6e': 'test_court',
    'mer_activites_6e':    'activite',
    'mer_dossiers_6e':     'dossier',
}
_LIBELLES_MER = {
    'mer_fiches_cours_6e': 'Fiche de cours',
    'mer_seances_6e':      'Exercices de séance',
    'mer_tests_courts_6e': 'Test court',
    'mer_activites_6e':    'Activités complémentaires',
    'mer_dossiers_6e':     'Dossier enseignant',
}


def _cibles_mer(conn: sqlite3.Connection, niveau: str, type_document: str) -> list[dict]:
    """v0.54.0 (RI6) — Une cible **par partie** de chaque séquence de mise en
    route du niveau (une par test court pour les tests courts), seulement si
    la partie a ce qu'il faut (fiche, exercices de séance, activités) ; le
    dossier enseignant existe pour chaque partie. Identifiant
    « N09/M03/p1 » (« N09/M03/p1/T1 » pour un test court) ; `partie` porte la
    partie, à laquelle le document est rattaché dans la publication."""
    from services import mises_en_route_6e as mer
    from services.referentiels_internes import sequences_du_perimetre
    nf = niveau_fichier(conn, niveau)                          # v0.60.3 (N1)
    cibles = []
    for sq in sequences_du_perimetre(conn, niveau, 'mer'):
        seq = sq['code']
        try:
            s = mer.lire_sequence_mer(conn, niveau, seq)
        except mer.MiseEnRouteErreur:
            continue
        for p in s['parties']:
            n = p['numero']
            base = {'niveau': niveau, 'sequence': seq, 'partie': n}
            titre = mer.titre_partie(p).replace(' --- ', ' — ')
            if type_document == 'mer_tests_courts_6e':
                for rang, t in enumerate(p['tests'], start=1):
                    cibles.append({**base, 'test': rang, 'eval_id': t['id'],
                                   'cible_id': f"{niveau}/{seq}/p{n}/T{rang}",
                                   'libelle': f"{_LIBELLES_MER[type_document]} {seq} p{n} n° {rang}",
                                   **noms_cible(type_document, nf,
                                                f"__{niveau}__{seq}__p{n}__T{rang}"),
                                   'titre_doc': f"{titre} — test n° {rang}"})
                continue
            if type_document == 'mer_fiches_cours_6e' and p.get('fiche') is None:
                continue
            if type_document == 'mer_seances_6e' and not p['exercices']:
                continue
            if type_document == 'mer_activites_6e' and not p.get('activites'):
                continue
            cibles.append({**base, 'cible_id': f"{niveau}/{seq}/p{n}",
                           'libelle': f"{_LIBELLES_MER[type_document]} {seq} p{n}",
                           **noms_cible(type_document, nf, f"__{niveau}__{seq}__p{n}"),
                           'titre_doc': titre})
    return cibles


_LIBELLES_OBJECTIFS_MER = {
    'objectifs_mer_fiches_6e':       'Fiche de cours (MER)',
    'objectifs_mer_seances_6e':      'Exercices de séance (MER)',
    'objectifs_mer_tests_courts_6e': 'Test court (MER)',
}


def _cibles_objectifs_mer(conn: sqlite3.Connection, ref_id: str, niveau: str,
                          type_document: str) -> list[dict]:
    """v0.62.2 (OM8) — Une cible par objectif traité en MER par le référentiel,
    seulement s'il a ce qu'il faut (fiche de cours, exercices MER, test court) ;
    identifiant « N10/A1/A1-03 » ; `sequence` et `partie` rattachent le document
    à la partie de l'objectif (publication, côté classe)."""
    from services import objectifs_mer as om
    nf = niveau_fichier(conn, niveau)
    cibles = []
    for d in om.objectifs_traites_en_mer(conn, ref_id):
        if not d["present"]:
            continue
        o = om.objectif(conn, d["objectif_id"])
        if o is None or o["niveau"] != niveau:
            continue
        seq, etiq = o["sequence"], o["etiquette"]
        base = {'niveau': niveau, 'sequence': seq, 'partie': o["partie_numero"],
                'objectif_id': o["id"], 'cible_id': f"{niveau}/{seq}/{etiq}",
                'libelle': f"{_LIBELLES_OBJECTIFS_MER[type_document]} {etiq}",
                **noms_cible(type_document, nf, f"__{niveau}__{seq}__{etiq}"),
                'titre_doc': f"{etiq} — {o['nom']}".strip(" —")}
        if type_document == 'objectifs_mer_fiches_6e':
            if om.fiche_de_cours(conn, o["id"]) is None:
                continue
        elif type_document == 'objectifs_mer_seances_6e':
            if not om.exercices_mer(conn, o["id"]):
                continue
        else:
            t = om.test_court(conn, o["id"])
            if t is None:
                continue
            base['eval_id'] = t["id"]
        cibles.append(base)
    return cibles


def _niveau_du_referentiel(conn: sqlite3.Connection, ref_id: str) -> str:
    row = conn.execute(
        "SELECT niveau FROM referentiel_niveaux WHERE id = ?",
        (ref_id,),
    ).fetchone()
    if row is None:
        raise CompilationErreur(
            f"Référentiel introuvable : {ref_id}",
            code='referentiel_introuvable',
        )
    return row['niveau']


# ── Erreurs métier ──────────────────────────────────────────────────────────


class CompilationErreur(Exception):
    def __init__(self, message: str, code: str = 'compilation_erreur',
                 details: dict | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}


# ── Producteur .tex selon type_document (DÉPRÉCIÉ v0.13.6.5.1.1) ────────────
#
# Cette fonction est conservée pour compatibilité avec les tests
# existants, mais elle délègue désormais à l'orchestrateur centralisé
# (services/orchestrateur_compilation.py). Les producteurs spécifiques
# y sont enregistrés via le décorateur @enregistrer_producteur.


def _generer_tex(conn: sqlite3.Connection, type_document: str,
                 options: dict, cible: dict,
                 tikz_libraries: list[str],
                 tblr_libraries: list[str]) -> str:
    """[DÉPRÉCIÉ v0.13.6.5.1.1] Aiguille vers le producteur enregistré
    dans l'orchestrateur de compilation.

    Conservé tel quel pour la rétrocompatibilité avec les tests
    v0.13.6.5.1 qui appellent directement cette fonction. La logique
    réelle de production est désormais dans
    services.orchestrateur_compilation.

    Lève CompilationErreur si le type n'est pas implémenté (mapping
    direct depuis ProducteurErreur).
    """
    from services import orchestrateur_compilation as orch

    producteur = orch.REGISTRE.get(type_document)
    if producteur is None:
        raise CompilationErreur(
            f"Type de document inconnu : {type_document}",
            code='type_inconnu',
        )
    try:
        return producteur(
            conn, cible, options,
            tikz_libraries or [], tblr_libraries or [],
        )
    except orch.ProducteurErreur as e:
        # Mapping ProducteurErreur → CompilationErreur (rétrocompat).
        raise CompilationErreur(str(e), code=e.code, details=e.details) from e


# ── Compilation orchestrée ──────────────────────────────────────────────────


def compiler_document(store, doc_id: str,
                      racine_sources: Path | None = None,
                      dossier_images: Path | None = None,
                      racine_appli: Path | None = None,
                      tikz_libraries: list[str] | None = None,
                      tblr_libraries: list[str] | None = None
                      ) -> dict:
    """Compile un document publiable et tous ses sous-fichiers.

    Workflow (v0.13.6.5.1.1 — refonte via orchestrateur) :
      1. Lit le document, vérifie qu'il est `actif=true`, pose
         `compile_en_cours=1` (verrou)
      2. Détermine les cibles (1 ou plusieurs PDFs)
      3. Pour chaque cible :
         - Appelle `orchestrateur_compilation.compiler(...)` qui :
           * génère le .tex via le producteur enregistré
           * compile via compilateur_pdf.compiler_atome
           * persiste sur disque : .tex, .log, .pdf
         - Accumule l'info de cibles dans une structure JSON
      4. Pose `compile_ok`, `compile_date`, `compile_log` (JSON), `compile_en_cours=0`
      5. Met à jour le statut de progression à chaque étape

    Le PDF final est posé sous deux noms :
      - `<dossier_ref>/<nom_fichier>` (nom métier ; cf. lister_cibles)
        — c'est le chemin retourné par chemin_pdf()
      - `<dossier_ref>/_artefacts/<cible_key>.pdf` (nom orchestrateur ;
        cohérent avec .tex/.log dans le même dossier)
    On garde les deux pour ne pas casser l'API GET /pdf existante.

    Cette fonction est **synchrone** — elle bloque jusqu'à la fin de la
    compilation. Utiliser `compiler_document_async` pour un thread.
    """
    from services import orchestrateur_compilation as orch

    # Chargement initial via une connexion dédiée (on aura une autre
    # connexion à chaque étape pour ne pas tenir la BDD verrouillée).
    with store._conn() as conn:
        row = conn.execute("""
            SELECT id, referentiel_id, type_document, options
              FROM referentiel_documents WHERE id = ?
        """, (doc_id,)).fetchone()
        if row is None:
            raise CompilationErreur(
                f"Document introuvable : {doc_id}",
                code='document_introuvable',
            )
        doc_dict = dict(row)
        try:
            options = json.loads(doc_dict['options']) if doc_dict['options'] else {}
        except (TypeError, json.JSONDecodeError):
            options = {}

        if not options.get('actif', False):
            raise CompilationErreur(
                "Le document doit être actif (`actif=true`) pour être compilé.",
                code='document_inactif',
            )

        ref_id = doc_dict['referentiel_id']
        type_document = doc_dict['type_document']

        # Verrou
        en_cours = conn.execute(
            "SELECT compile_en_cours FROM referentiel_documents WHERE id = ?",
            (doc_id,),
        ).fetchone()
        if en_cours and en_cours['compile_en_cours']:
            raise CompilationErreur(
                "Compilation déjà en cours pour ce document.",
                code='compilation_en_cours',
            )
        conn.execute(
            "UPDATE referentiel_documents SET compile_en_cours = 1 WHERE id = ?",
            (doc_id,),
        )
        conn.commit()

        cibles = lister_cibles_document(conn, doc_id, ref_id, type_document)

        # v0.52.1 — Le producteur reçoit le référentiel, donc son gabarit
        # de documents (clés ajoutées à une copie de la cible : les
        # producteurs du cycle 4 les ignorent, leur .tex ne change pas).
        from services.gabarits_documents import gabarit_du_referentiel, types_du_referentiel
        gabarit = gabarit_du_referentiel(conn, ref_id)
        # v0.54.0 (RI6) — catalogue selon le modèle et le type du référentiel.
        if type_document not in types_du_referentiel(conn, ref_id):
            conn.execute("UPDATE referentiel_documents SET compile_en_cours = 0 "
                         "WHERE id = ?", (doc_id,))
            conn.commit()
            raise CompilationErreur(
                f"« {type_document} » n'est pas un document du gabarit "
                f"« {gabarit} » de ce référentiel.",
                code='hors_gabarit',
            )

    # Initialiser le statut
    with _LOCK_STATUTS:
        _STATUTS_COMPILATION[doc_id] = _statut_initial(
            doc_id, len(cibles), type_document
        )

    # Détecter pdflatex une seule fois
    pdflatex = detecter_pdflatex(racine_appli)

    # Dossier de stockage : structure (v0.13.6.5.2.1) :
    #   data/referentiels/<ref_id>/<nom_metier>.pdf
    #   data/referentiels/<ref_id>/_artefacts/<doc_id>/<cible_key>.tex
    #   data/referentiels/<ref_id>/_artefacts/<doc_id>/<cible_key>.log
    #   data/referentiels/<ref_id>/_artefacts/<doc_id>/<cible_key>.pdf
    #
    # v0.13.6.5.2.1 — Bugfix : les types unitaires (livret_fiches,
    # livret_corriges, livret_cartes_recap, livret_cartes_planches,
    # livret_cours, etc.) avaient tous un cible_id='unique' et donc
    # tous leurs artefacts s'écrasaient mutuellement dans
    # _artefacts/unique.{tex,log,pdf}. On isole maintenant par doc_id.
    dossier_ref = _dossier_du_referentiel(store, ref_id)
    dossier_ref.mkdir(parents=True, exist_ok=True)
    dossier_artefacts = dossier_ref / '_artefacts' / doc_id
    dossier_artefacts.mkdir(parents=True, exist_ok=True)

    # Accumulateur structuré du résultat (sera sérialisé en JSON).
    # Format : {'cibles': [{cible_id, libelle, ok, type_echec, duree_ms,
    #                       nb_erreurs, premieres_erreurs, cible_key}, ...]}
    resume_cibles = []
    ok_global = True

    try:
        for i, cible in enumerate(cibles, start=1):
            # cible_key = identifiant filesystem-safe pour les artefacts.
            # Calculé AVANT _maj_statut pour pouvoir le stocker.
            cible_key = orch.slug_cible(cible['cible_id'])

            # v0.15.2.7 — chemin du LIVE log que pdflatex va écrire pendant
            # cette cible (dans le workdir, pas dans l'artefact final).
            # C'est CE chemin que lire_statut() doit lire pour extraire
            # page_courante en temps réel. page_courante=None remet à
            # zéro entre deux cibles (évite l'affichage de la page de la
            # cible précédente sur celle qui démarre).
            chemin_log_courant = orch.chemin_log_courant_cible(
                dossier_artefacts, cible_key
            )
            _maj_statut(doc_id, fait=i - 1,
                        etape_courante=f"Compilation : {cible['libelle']}",
                        cible_en_cours_key=cible_key,
                        chemin_log_courant=str(chemin_log_courant),
                        page_courante=None,
                        passe_courante=None)

            # v0.15.2.8 — callback pour propager le numéro de passe
            # pdflatex au statut. lambda capture doc_id par défaut (sinon
            # cellule fermée sur la variable de boucle, classique piège
            # Python).
            def _maj_passe(num: int, _doc=doc_id):
                _maj_statut(_doc, passe_courante=num, page_courante=None)

            # Compilation orchestrée
            try:
                with store._conn() as conn:
                    res = orch.compiler(
                        conn=conn,
                        type_cible=type_document,
                        cible={**cible, 'referentiel_id': ref_id,
                               'gabarit': gabarit},
                        options=options,
                        dossier_artefacts=dossier_artefacts,
                        cible_key=cible_key,
                        racine_sources=racine_sources,
                        dossier_images=dossier_images,
                        racine_appli=racine_appli,
                        pdflatex=pdflatex,
                        timeout=300,
                        tikz_libraries=tikz_libraries or [],
                        tblr_libraries=tblr_libraries or [],
                        on_passe_demarree=_maj_passe,
                    )
            except Exception as e:
                # L'orchestrateur ne devrait pas lever (il renvoie un
                # ResultatOrchestration avec ko), mais ceinture+bretelles.
                ok_global = False
                resume_cibles.append({
                    'cible_id':  cible['cible_id'],
                    'libelle':   cible['libelle'],
                    'cible_key': cible_key,
                    'ok':        False,
                    'type_echec': 'orchestration',
                    'duree_ms':  0,
                    'nb_erreurs': 1,
                    'premieres_erreurs': [{
                        'ligne': None,
                        'message': f"Exception inattendue : {e}",
                    }],
                })
                continue

            if not res.ok:
                ok_global = False

            # Si OK, copier le PDF au nom métier (compatibilité API GET /pdf).
            # v0.15.2.2.3 — Bugfix : auparavant une exception ici était
            # avalée silencieusement (ok_global=False mais aucun message),
            # produisant un « toast rouge sans détail » côté UI alors que
            # le PDF existait sur disque. On capture désormais le message
            # pour le remonter dans premieres_erreurs.
            erreur_copie = None
            if res.ok:
                if not res.chemin_pdf:
                    # res.ok mais pas de chemin PDF : l'écriture de
                    # l'artefact a échoué côté orchestrateur. Anomalie à
                    # signaler explicitement.
                    erreur_copie = (
                        "Compilation réussie mais aucun PDF d'artefact "
                        "produit (échec d'écriture côté orchestrateur)."
                    )
                    ok_global = False
                else:
                    try:
                        nom_metier = dossier_ref / cible['nom_fichier']
                        nom_metier.write_bytes(res.chemin_pdf.read_bytes())
                        # v0.60.3 (N2) — l'ancien nom (« …_6e… » d'un
                        # document de 4e) ne reste pas à côté du nouveau.
                        for ancien in cible.get('noms_anciens') or ():
                            (dossier_ref / ancien).unlink(missing_ok=True)
                    except Exception as e:
                        erreur_copie = (
                            f"PDF compilé mais copie vers le nom métier "
                            f"« {cible['nom_fichier']} » échouée : "
                            f"{type(e).__name__}: {e}"
                        )
                        ok_global = False
                        logger.warning(
                            "Copie PDF nom métier échouée (doc=%s, cible=%s): %s",
                            doc_id, cible.get('cible_id'), e,
                        )

            # Format compact des erreurs pour stockage en BDD
            premieres_erreurs = [
                {
                    'ligne':    e.ligne,
                    'message':  (e.message or '')[:500],
                    'contexte': (e.contexte or '')[:200],
                }
                for e in res.erreurs[:10]
            ]
            # v0.15.2.2.3 : injecter l'erreur de copie dans les erreurs
            # remontées à l'UI (sinon « toast rouge sans détail »).
            if erreur_copie:
                premieres_erreurs.append({
                    'ligne':    None,
                    'message':  erreur_copie[:500],
                    'contexte': '',
                })

            # La cible est « ok » seulement si la compilation ET la copie
            # ont réussi (cohérence avec ok_global).
            cible_ok = res.ok and (erreur_copie is None)

            resume_cibles.append({
                'cible_id':         cible['cible_id'],
                'libelle':          cible['libelle'],
                'cible_key':        cible_key,
                'ok':               cible_ok,
                'type_echec':       res.type_echec or (
                    'copie_pdf' if erreur_copie else None),
                'duree_ms':         res.duree_ms,
                'nb_erreurs':       len(premieres_erreurs),
                'premieres_erreurs': premieres_erreurs,
            })

    finally:
        # Sérialisation JSON du résumé. Stocké en clair dans
        # compile_log (la colonne est TEXT, le contenu peut être lu
        # comme JSON par l'UI).
        log_json = json.dumps({
            'version': '1',
            'type_document': type_document,
            'cibles': resume_cibles,
        }, ensure_ascii=False)

        # Garde-fou taille
        if len(log_json) > 50000:
            # Tronquer les contextes/messages si nécessaire (pathologique)
            log_json = log_json[:48000] + '... [log tronqué]"}'

        with store._conn() as conn:
            conn.execute("""
                UPDATE referentiel_documents
                   SET compile_ok       = ?,
                       compile_date     = CURRENT_TIMESTAMP,
                       compile_log      = ?,
                       compile_en_cours = 0
                 WHERE id = ?
            """, (1 if ok_global else 0, log_json, doc_id))
            conn.commit()

        _maj_statut(doc_id, fait=len(cibles),
                    etape_courante='Terminé')
        _finaliser_statut(
            doc_id,
            erreur=None if ok_global else "Erreurs de compilation (voir log)",
        )

    return {
        'doc_id':    doc_id,
        'compile_ok': ok_global,
        'log_json':  log_json,
        'nb_cibles': len(cibles),
    }


def compiler_document_async(store, doc_id: str,
                            racine_sources: Path | None = None,
                            dossier_images: Path | None = None,
                            racine_appli: Path | None = None,
                            tikz_libraries: list[str] | None = None,
                            tblr_libraries: list[str] | None = None
                            ) -> None:
    """Lance compiler_document dans un thread daemon. Retourne immédiatement.

    Pour suivre la progression, poller `lire_statut(doc_id)`. À la fin,
    relire le document via lister_documents pour récupérer le compile_ok
    persistant.
    """
    def _worker():
        try:
            compiler_document(
                store, doc_id,
                racine_sources=racine_sources,
                dossier_images=dossier_images,
                racine_appli=racine_appli,
                tikz_libraries=tikz_libraries,
                tblr_libraries=tblr_libraries,
            )
        except CompilationErreur as e:
            # Le verrou compile_en_cours peut être resté à 1 si l'erreur
            # est survenue très tôt. On le réinitialise par sécurité.
            try:
                with store._conn() as conn:
                    conn.execute("""
                        UPDATE referentiel_documents
                           SET compile_en_cours = 0,
                               compile_log = ?
                         WHERE id = ?
                    """, (f"{e.code}: {e}", doc_id))
                    conn.commit()
            except Exception:
                pass
            _finaliser_statut(doc_id, erreur=str(e))
        except Exception as e:
            try:
                with store._conn() as conn:
                    conn.execute("""
                        UPDATE referentiel_documents
                           SET compile_en_cours = 0,
                               compile_log = ?
                         WHERE id = ?
                    """, (f"Erreur inattendue: {e}\n{traceback.format_exc()}",
                          doc_id))
                    conn.commit()
            except Exception:
                pass
            _finaliser_statut(doc_id, erreur=f"Erreur inattendue : {e}")

    t = threading.Thread(target=_worker, daemon=True,
                         name=f"compile-{doc_id}")
    t.start()


def _dossier_du_referentiel(store, ref_id: str) -> Path:
    """Retourne le dossier où sont stockés les PDFs d'un référentiel."""
    return Path(store.data_dir) / 'referentiels' / ref_id


def chemin_pdf(store, ref_id: str, nom_fichier: str) -> Path:
    """Retourne le chemin attendu d'un PDF compilé pour ce référentiel."""
    return _dossier_du_referentiel(store, ref_id) / nom_fichier


def chemin_artefact(store, ref_id: str, doc_id: str, cible_key: str,
                    extension: str) -> Path:
    """v0.13.6.5.2.1 — Retourne le chemin d'un artefact de compilation.

    Les artefacts sont posés par l'orchestrateur de compilation dans
    `data/referentiels/<ref_id>/_artefacts/<doc_id>/<cible_key>.<extension>` :
      - extension='tex' : source LaTeX effectivement compilé
      - extension='log' : log pdflatex complet
      - extension='pdf' : PDF compilé (doublon avec le chemin métier)

    Le sous-dossier par doc_id (ajouté en v0.13.6.5.2.1) évite que
    plusieurs documents partageant le même cible_key (typiquement les
    types unitaires qui utilisent tous cible_id='unique') ne s'écrasent
    mutuellement.

    Utilisé par les routes GET /compilation/.../tex et /log pour
    récupérer ces artefacts après-coup et les afficher dans l'UI.
    """
    return (_dossier_du_referentiel(store, ref_id) / '_artefacts' / doc_id
            / f"{cible_key}.{extension}")


# ── v0.61.0 — Version du PDF montrée (compilée ou figée au verrouillage) ────
#
# Signalement de Laurent (19 novembre) : avec la v0.60.3 et le paquet à jour,
# le livret N09 A1 compilé dans l'atelier a des filets noirs, celui affiché
# depuis le référentiel de 6e non. Le .tex est le même : la différence vient
# du PDF montré. Un référentiel a deux jeux de PDF : ceux de la dernière
# compilation (`referentiels/<ref>/<nom>.pdf`, « Tester ») et, s'il est
# verrouillé ou utilisé, la copie figée au verrouillage
# (`referentiels/<ref>/_verrouille/pdfs/`, celle de la publication et du bloc
# « Données verrouillées ») ; la liste « Documents à publier » montrait le
# premier sans dire de quand il datait, et n'offrait pas « Tester » pour un
# référentiel verrouillé (le serveur l'accepte pourtant). Décisions P1–P4
# (doc/redemarrage_v0_61_0.md).

ETATS_FIGES_PDF = ("verrouille", "utilise")


def dossier_pdfs_figes(store_ou_data_dir, ref_id: str) -> Path:
    base = getattr(store_ou_data_dir, "data_dir", store_ou_data_dir)
    return Path(base) / "referentiels" / ref_id / "_verrouille" / "pdfs"


def date_verrouillage(data_dir, ref_id: str) -> str | None:
    """Date (ISO, UTC) de la copie figée : `date_figeage` de la trace
    `_verrouille/trace.json`, sinon date du plus récent PDF figé ; None sans
    copie figée."""
    d = Path(data_dir) / "referentiels" / ref_id / "_verrouille"
    t = d / "trace.json"
    if t.is_file():
        try:
            v = json.loads(t.read_text(encoding="utf-8")).get("date_figeage")
            if v:
                return str(v)
        except (OSError, ValueError):
            pass
    pdfs = sorted((d / "pdfs").glob("*.pdf"), key=lambda p: p.stat().st_mtime) \
        if (d / "pdfs").is_dir() else []
    if pdfs:
        from datetime import datetime, timezone
        return datetime.fromtimestamp(pdfs[-1].stat().st_mtime, timezone.utc) \
            .strftime("%Y-%m-%dT%H:%M:%SZ")
    return None


def versions_pdf(conn: sqlite3.Connection, doc: dict, data_dir, cibles: list) -> dict:
    """P2 — Versions du PDF d'un document : {compilee: {presente, date},
    figee: {presente, date} | None (référentiel modifiable), montree :
    'compilee' | 'figee' | None (lien par défaut), recompilable : bool
    (« Tester » possible : référentiel modifiable, ou figé dont la structure
    n'est pas archivée — la recompilation ne touche pas la copie figée)}."""
    ref_id = doc.get("referentiel_id")
    r = conn.execute("SELECT niveau, etat FROM referentiel_niveaux WHERE id = ?",
                     (ref_id,)).fetchone() if ref_id else None
    etat = r[1] if r else ""
    dossier = Path(data_dir) / "referentiels" / (ref_id or "_")
    compilee = bool(cibles) and any(trouver_pdf(dossier, c) for c in cibles)
    fige = etat in ETATS_FIGES_PDF
    figee = None
    if fige:
        df = dossier / "_verrouille" / "pdfs"
        figee = {"presente": bool(cibles) and df.is_dir()
                 and any(trouver_pdf(df, c) for c in cibles),
                 "date": date_verrouillage(data_dir, ref_id)}
    recompilable = True
    if fige:
        from services.fiches_cycle4 import archivage
        recompilable = archivage(conn, r[0]) is None
    montree = "compilee" if compilee else ("figee" if figee and figee["presente"] else None)
    return {"compilee": {"presente": compilee,
                         "date": doc.get("compile_date") if doc.get("compile_ok") else None},
            "figee": figee, "montree": montree, "etat_referentiel": etat,
            "recompilable": recompilable}


def chemin_pdf_version(store, ref_id: str, cible: dict, version: str = "") -> tuple:
    """P3 — (chemin, version servie) du PDF d'une cible : `compilee` (dernière
    compilation, ancien nom en secours), `figee` (copie du verrouillage), ou
    '' (défaut : la compilée, sinon la figée d'un référentiel figé)."""
    dossier = _dossier_du_referentiel(store, ref_id)
    if version in ("", "compilee"):
        p = trouver_pdf(dossier, cible)
        if p is not None:
            return p, "compilee"
        if version == "compilee":
            return None, "compilee"
    p = trouver_pdf(dossier_pdfs_figes(store, ref_id), cible)
    return (p, "figee") if p is not None else (None, version or "compilee")


# ── État effectif ───────────────────────────────────────────────────────────


def _pdfs_figes_presents(conn: sqlite3.Connection, doc: dict, data_dir) -> bool:
    """v0.32.7 — True si le référentiel du document est verrouillé/utilisé et
    que TOUTES les cibles du document ont leur PDF figé dans
    `<data_dir>/referentiels/<ref_id>/_verrouille/pdfs/<nom_fichier>`.
    """
    from pathlib import Path
    ref_id = doc.get('referentiel_id')
    if not ref_id:
        return False
    row = conn.execute(
        "SELECT etat FROM referentiel_niveaux WHERE id=?", (ref_id,)).fetchone()
    if row is None or row["etat"] not in ("verrouille", "utilise"):
        return False
    dossier = Path(data_dir) / "referentiels" / ref_id / "_verrouille" / "pdfs"
    if not dossier.is_dir():
        return False
    try:
        cibles = lister_cibles_document(conn, doc["id"], ref_id,
                                        doc.get("type_document", ""))
    except Exception:
        return False
    if not cibles:
        return False
    for c in cibles:
        if trouver_pdf(dossier, c) is None:                     # v0.60.3 (N2)
            return False
    return True


def etat_effectif_document(conn: sqlite3.Connection, doc: dict,
                           data_dir=None) -> str:
    """Calcule l'état effectif d'un document selon ses colonnes
    compile_* et les mtime des atomes du niveau.

    Renvoie une string parmi :
      'non_compile' | 'en_cours' | 'ko' | 'perime' | 'ok'

    `doc` est le dict tel que retourné par services.referentiel_documents
    .lister_documents, étendu par les colonnes compile_* lues directement
    en BDD (cf. service appelant qui injecte ces colonnes).

    v0.15.2.6 — Péremption ciblée par type de document : on ne consulte
    que les mtime des tables d'atomes pertinentes (cf.
    services.peremption_atomes). Modifier une notion ne périme plus le
    livret de cartes.

    v0.32.7 — Cas des référentiels importés (verrouille/utilise) : leurs PDF
    ont été FIGÉS dans `_verrouille/pdfs/` sans passer par la compilation, donc
    `compile_ok`/`compile_date` sont vides alors que les PDF existent. Si le
    référentiel est verrouillé/utilisé et que les PDF figés du document sont
    présents sur disque, on considère l'état « ok » (verrouillé) plutôt que
    « non_compile ». Nécessite `data_dir`.
    """
    if doc.get('compile_en_cours'):
        return 'en_cours'
    compile_date = doc.get('compile_date')
    if not compile_date:
        # Référentiel verrouillé/utilisé avec PDF figés présents → « ok ».
        if data_dir is not None and _pdfs_figes_presents(conn, doc, data_dir):
            return 'ok'
        return 'non_compile'
    if not doc.get('compile_ok'):
        return 'ko'

    # Périmé si un atome PERTINENT du niveau a été modifié après
    # compile_date. La pertinence dépend du type de document
    # (cf. services.peremption_atomes).
    ref_id = doc.get('referentiel_id')
    if not ref_id:
        return 'ok'  # sécurité : pas de quoi vérifier
    # v0.62.2 (OM9) — liste des objectifs traités en MER modifiée après la compilation.
    from services.objectifs_mer import date_maj
    maj = date_maj(conn, ref_id)
    if maj and maj > compile_date:
        return 'perime'
    from services.peremption_atomes import max_mtime_atomes_pertinents
    niveau = _niveau_du_referentiel(conn, ref_id)
    max_mtime = max_mtime_atomes_pertinents(
        conn, doc.get('type_document', ''), niveau
    )
    if max_mtime is None:
        # Soit aucun atome pertinent défini (livret_plans), soit niveau
        # vide. Dans les deux cas, pas de péremption par atome.
        return 'ok'

    # compile_date est en UTC stocké en string SQLite "YYYY-MM-DD HH:MM:SS".
    # Les mtime des atomes le sont aussi. Comparaison string fonctionne
    # tant que les deux sont au même format.
    if max_mtime > compile_date:
        return 'perime'
    return 'ok'


def _max_mtime_atomes_du_niveau(conn: sqlite3.Connection,
                                 niveau: str) -> str | None:
    """Retourne le max(mtime) parmi tous les atomes du niveau.

    .. deprecated:: v0.15.2.6
       Remplacé par
       `services.peremption_atomes.max_mtime_atomes_pertinents` qui cible
       les tables pertinentes par type de document. Conservé pour
       rétrocompat (scripts d'audit éventuels) mais n'est plus appelé
       par `etat_effectif_document`.

    Atomes pris en compte :
      - notions, methodes, exercices, fiches_resume, cartes_automatisme
      - tous filtrés par niveau

    None si aucun atome trouvé (cas pathologique).
    """
    tables = ['notions', 'methodes', 'exercices', 'fiches_resume',
              'cartes_automatisme']
    maxima = []
    for t in tables:
        try:
            row = conn.execute(
                f"SELECT MAX(mtime) FROM {t} WHERE niveau = ?",
                (niveau,),
            ).fetchone()
            if row and row[0]:
                maxima.append(row[0])
        except sqlite3.OperationalError:
            # Table absente : on ignore (rétrocompat tests minimalistes)
            continue
    return max(maxima) if maxima else None
