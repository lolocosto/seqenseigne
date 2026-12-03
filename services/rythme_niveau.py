r"""services/rythme_niveau.py — v0.61.3

Rythme de l'année selon le niveau : **séances d'apprentissage par semaine** et
**semaines utilisables dans l'année**. Seul endroit où ces nombres sont écrits ;
la vue d'ensemble du référentiel, le calendrier des rituels et des séances
d'évaluation (`progression_rituels`) et le futur chantier des progressions
(plan d'évaluation, suivi de classe) les lisent ici.

Décisions de Laurent (`col4/DECISIONS_CYCLE4.md`) :

  - 14 novembre, 8 h 03 — cycle 4 : 3 séances d'apprentissage par semaine
    (1 semaine = 3, 2 = 6, 3 = 9) ; une séance d'évaluation toutes les deux
    semaines, en plus.
  - 3 décembre — **6e : 4 séances d'apprentissage du principal par semaine**
    (4 h 30 : 4 séances + ½ séance d'évaluation par semaine en moyenne ; mises
    en route à part) → 1 semaine = 4, 2 = 8, 3 = 12 ; cycle 4 inchangé.
  - 14 novembre, 7 h 57 et 1er décembre (point 15) — **30 semaines**
    réellement utilisables par an ; **3e : 28** (stage d'observation, épreuves
    communes et révisions).

Un niveau inconnu (ou absent) prend la règle du cycle 4 : 3 séances par
semaine, 30 semaines.

Mises en route (référentiel `type_ref = 'mer'`) : la décision du 3 décembre
porte sur le **principal** (« mises en route à part ») ; un référentiel de
mises en route garde la règle d'avant (3 séances par semaine) tant que Laurent
n'a pas fixé la sienne (question ouverte, ROADMAP : une mise en route par
séance de classe, soit 4 à 5 par semaine en 6e ?).
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

SEANCES_PAR_SEMAINE_DEFAUT = 3
SEANCES_PAR_SEMAINE = {"N09": 4, "N10": 3, "N11": 3, "N12": 3}

SEMAINES_ANNEE_DEFAUT = 30
SEMAINES_ANNEE = {"N09": 30, "N10": 30, "N11": 30, "N12": 28}


def seances_par_semaine(niveau: str | None, type_ref: str | None = None) -> int:
    """Séances d'apprentissage par semaine du niveau (6e : 4 ; cycle 4 : 3) ;
    référentiel de mises en route : règle d'avant (3), non décidée."""
    if (type_ref or "principal") == "mer":
        return SEANCES_PAR_SEMAINE_DEFAUT
    return SEANCES_PAR_SEMAINE.get(niveau or "", SEANCES_PAR_SEMAINE_DEFAUT)


def semaines_annee(niveau: str | None) -> int:
    """Semaines utilisables dans l'année (30 ; 3e : 28)."""
    return SEMAINES_ANNEE.get(niveau or "", SEMAINES_ANNEE_DEFAUT)


def semaines(seances: float, niveau: str | None = None, type_ref: str | None = None) -> int:
    """Séances → semaines entières, arrondi au plus proche (demi au-dessus)."""
    n = seances_par_semaine(niveau, type_ref)
    return int((Decimal(str(seances or 0)) / n).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def multiple(seances: float, niveau: str | None = None, type_ref: str | None = None) -> bool:
    """Le nombre de séances fait-il des semaines entières (multiple du rythme) ?"""
    s = Decimal(str(seances or 0))
    return s == s.to_integral_value() and int(s) % seances_par_semaine(niveau, type_ref) == 0


def exemples(niveau: str | None, type_ref: str | None = None) -> str:
    """« 3 = 1, 6 = 2, 9 = 3 » (cycle 4) ; « 4 = 1, 8 = 2, 12 = 3 » (6e)."""
    n = seances_par_semaine(niveau, type_ref)
    return ", ".join(f"{n * k} = {k}" for k in (1, 2, 3))


def regle(niveau: str | None, type_ref: str | None = None) -> dict:
    """Résumé du rythme du niveau (pour les API et les documents)."""
    return {"niveau": niveau or "", "type_ref": type_ref or "principal",
            "seances_par_semaine": seances_par_semaine(niveau, type_ref),
            "semaines_annee": semaines_annee(niveau), "exemples": exemples(niveau, type_ref)}
