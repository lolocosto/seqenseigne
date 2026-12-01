/**
 * static/atelier_encart.js — v0.61.0
 *
 * Atelier « Encarts » (portée Séquence). Demande de Laurent du 19 novembre 2026,
 * 16 h 03 : « Créer un atelier pour les encarts (à considérer comme des atomes)
 * selon les mêmes règles que les autres ateliers d'atomes, où on choisit le type
 * d'encart, le texte et le corrigé le cas échéant. […] positionner l'encart dans
 * le livret […] après tel élément. »
 *
 * Classe AtelierEncart ← AtelierEditeur, comme Fiche, Carte d'automatisme et Carte
 * mentale : tout le comportement commun est hérité, aucune copie (liste et
 * « toutes séquences » groupées par séquence, ouverture par GET unitaire, création
 * POST-direct, PATCH, suppression, Valider / Repasser en cours, verrou lecture
 * seule d'un encart validé, badge « modifié », garde de sortie, multisélection
 * (Ctrl+clic, Maj+clic, clic droit, Échap) et validation groupée, onglets Édition /
 * Rendu PDF, compilation avec cache, « Recompiler sans cache », .tex brut,
 * « LaTeX généré » (Ctrl+L), mode côte-à-côte, poignée de redimensionnement, lien
 * direct ?atelier=encart&niveau&seq&atome=<id>).
 *
 * Spécificités (seules surcharges) :
 *   - filtres de la liste : partie, objectif (ou « encarts de partie »), type, état
 *     (niveau et séquence : barre de portée) ; partie et objectif seulement quand
 *     une séquence est choisie ;
 *   - formulaire : type, largeur, titre, place (partie, objectif, « Après » : les
 *     éléments de l'objectif tels qu'ils apparaissent dans le livret, avec leur
 *     numéro du livret, désignés par leur identifiant), texte, corrigé, sources ;
 *     les listes de la place sont chargées AVANT remplirFormulaire (ouvrirItem),
 *     pour que l'instantané « non modifié » soit pris sur le formulaire complet ;
 *   - rendu : version élève ou corrigée de l'encart seul, au format du livret ;
 *   - avertissements du contrôle après l'enregistrement et à la validation (route
 *     d'état commune : élément d'ancrage absent du livret, défi sans corrigé…).
 *
 * Routes : /api/encarts (GET ?niveau[&sequence], POST), /api/encarts/structure,
 * /api/encarts/<id> (GET, PATCH, DELETE), /api/encarts/<id>/ancres,
 * /api/encarts/<id>/rendu-pdf[/info], /rendu-tex ; état : /api/atomes/encart/<id>/etat.
 */

// ── Logique pure (testée par tests_js/v0_61_0_atelier_encarts.test.js) ─────

const EncartPur = {
  TYPES: {
    savoir: 'Le saviez-vous ?',
    histoire: 'Point histoire',
    vraievie: 'Les maths dans la vraie vie',
    defi: 'Défi',
  },
  /** Valeur du filtre d'objectif qui désigne les encarts de partie. */
  PARTIE: '__partie',

  /** Filtres de la liste : {partie, objectif, type, etat} ('' = tous). */
  garder(el, f) {
    const filtres = f || {};
    if (filtres.etat && (el.etat_code || 'en_cours') !== filtres.etat) return false;
    if (filtres.type && el.type !== filtres.type) return false;
    if (filtres.partie && String(el.partie_numero) !== String(filtres.partie)) return false;
    if (filtres.objectif === EncartPur.PARTIE) return !el.objectif_id;
    if (filtres.objectif && el.objectif_id !== filtres.objectif) return false;
    return true;
  },

  /** Corps du POST de création : séquence de la portée, partie et objectif des
   *  filtres (objectif absent : premier objectif de la partie, choisi par le
   *  serveur ; « encarts de partie » : encart de partie), type du filtre. */
  payloadCreation(niveau, sequence, f) {
    const filtres = f || {};
    const p = { niveau, sequence, type: filtres.type || 'savoir' };
    if (filtres.partie) p.partie_numero = Number(filtres.partie);
    if (filtres.objectif === EncartPur.PARTIE) p.objectif_id = '';
    else if (filtres.objectif) p.objectif_id = filtres.objectif;
    return p;
  },

  /** Libellé court d'un encart dans un résumé d'action groupée. */
  libelle(el) {
    if (!el) return '';
    return `${el.code || ''}${el.titre ? ' « ' + el.titre + ' »' : ''}`.trim();
  },

  /** Paramètres du rendu (version). */
  parametres(version) {
    return '?version=' + (version === 'corrigee' ? 'corrigee' : 'eleve');
  },

  /** Options <option> d'une liste [{valeur, libelle}] (valeur courante cochée). */
  optionsHtml(liste, courant) {
    const esc = (t) => String(t == null ? '' : t).replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    return (liste || []).map(o => `<option value="${esc(o.valeur)}"${String(o.valeur) === String(courant == null ? '' : courant) ? ' selected' : ''}>${esc(o.libelle)}</option>`).join('');
  },

  /** Choix de l'ancre : les éléments renvoyés par le serveur ; une ancre qui
   *  n'y est plus (élément sorti du livret) reste proposée, signalée, pour ne
   *  pas être changée à l'insu de l'utilisateur. */
  choixAncres(ancres, courante) {
    const out = (ancres || []).map(a => ({
      valeur: a.ancre,
      libelle: a.libelle + (a.hors_livret && a.genre !== 'activite' ? ' (hors livret : fin d\'objectif)' : ''),
    }));
    const c = courante == null ? '' : String(courante);
    if (!out.some(o => String(o.valeur) === c)) {
      out.unshift({ valeur: c, libelle: '⚠ élément d\'ancrage absent du livret : placé en fin' });
    }
    return out;
  },

  /** Choix de l'objectif d'une partie (premier choix : encart de partie). */
  choixObjectifs(partie, sequence) {
    const out = [{ valeur: '', libelle: '(aucun : encart de partie)' }];
    for (const o of (partie && partie.objectifs) || []) {
      out.push({ valeur: o.id, libelle: `${sequence ? sequence + '-' : ''}${o.code} ${o.nom || ''}`.trim() });
    }
    return out;
  },
};


class AtelierEncart extends AtelierEditeur {
  constructor() {
    super({
      id:                 'encart',
      prefixe:            'atl-encart',
      titreToolbar:       'Atelier Encarts',
      endpointBase:       '/api/encarts',
      endpointRenduPdf:   '/api/encarts',
      labelExistant:      "Modifier l'encart",
      labelNouveau:       'Nouvel encart',
      confirmSuppression: 'Supprimer cet encart ?',
      messageEnregistre:  'Encart enregistré.',
      messageSupprime:    'Encart supprimé.',
      typeApi:            'encart',
      typeBadge:          'encart',
    });
    this.filtres = { partie: '', objectif: '', type: '', etat: '' };
    this._structures = {};       // séquence → {parties, …} (GET /api/encarts/structure)
    this._ancres = {};           // `${id}|${partie}|${objectif}` → [ancres]
  }

  // ── Liste ───────────────────────────────────────────────────────────────

  async chargerListe() {
    await super.chargerListe();
    const niv = window.ATL_FILTRE_NIVEAU || '';
    const seq = window.ATL_FILTRE_SEQ || '';
    // Nouvelle portée : sélection multiple et filtres de place vidés (une partie
    // « 2 » ou un objectif d'une autre séquence n'ont plus de sens).
    const contexte = `${niv}|${seq}`;
    if (this._contexteListe !== undefined && this._contexteListe !== contexte) {
      this.selectionMulti.clear();
      this.ancreSelectionId = null;
      this.filtres.partie = '';
      this.filtres.objectif = '';
    }
    this._contexteListe = contexte;
    if (niv && seq) await this._structure(seq);
    this._majFiltres();
    this.rendreSidebar();
    if (typeof this._majSelectionToolbar === 'function') this._majSelectionToolbar();
  }

  async _structure(seq, niveau) {
    const niv = niveau || window.ATL_FILTRE_NIVEAU || '';
    const cle = `${niv}|${seq}`;
    if (this._structures[cle]) return this._structures[cle];
    try {
      const r = await fetch(`/api/encarts/structure?niveau=${encodeURIComponent(niv)}`
        + `&sequence=${encodeURIComponent(seq)}`);
      if (!r.ok) return null;
      const d = await r.json();
      if (d && d.types) EncartPur.TYPES = Object.assign({}, EncartPur.TYPES, d.types);
      this._structures[cle] = d;
      return d;
    } catch (_) {
      return null;
    }
  }

  _structureCourante(seq) {
    const niv = window.ATL_FILTRE_NIVEAU || '';
    return this._structures[`${niv}|${seq || window.ATL_FILTRE_SEQ || ''}`] || null;
  }

  _majFiltres() {
    const seq = window.ATL_FILTRE_SEQ || '';
    const st = seq ? this._structureCourante(seq) : null;
    const parties = (st && st.parties) || [];
    const selP = this.$('f-partie');
    if (selP) {
      selP.innerHTML = EncartPur.optionsHtml(
        [{ valeur: '', libelle: 'Toutes les parties' }].concat(
          parties.map(p => ({ valeur: p.numero, libelle: `Partie ${p.numero}${p.libelle ? ' — ' + p.libelle : ''}` }))),
        this.filtres.partie);
      selP.disabled = !seq;
    }
    const selO = this.$('f-objectif');
    if (selO) {
      const objs = [];
      for (const p of parties) {
        if (this.filtres.partie && String(p.numero) !== String(this.filtres.partie)) continue;
        for (const o of p.objectifs || []) objs.push({ valeur: o.id, libelle: `${seq}-${o.code} ${o.nom || ''}`.trim() });
      }
      selO.innerHTML = EncartPur.optionsHtml(
        [{ valeur: '', libelle: 'Tous les objectifs' }, { valeur: EncartPur.PARTIE, libelle: 'Encarts de partie' }]
          .concat(objs), this.filtres.objectif);
      selO.disabled = !seq;
    }
    const selT = this.$('f-type');
    if (selT) {
      selT.innerHTML = EncartPur.optionsHtml(
        [{ valeur: '', libelle: 'Tous les types' }].concat(
          Object.entries(EncartPur.TYPES).map(([v, l]) => ({ valeur: v, libelle: l }))),
        this.filtres.type);
    }
  }

  filtrerListe(liste) {
    return (liste || []).filter(el => EncartPur.garder(el, this.filtres));
  }

  filtrerPartie(v) {
    this.filtres.partie = v || '';
    this.filtres.objectif = '';
    this._majFiltres();
    this.rendreSidebar();
  }

  filtrerObjectif(v) {
    this.filtres.objectif = v || '';
    this.rendreSidebar();
  }

  filtrerType(v) {
    this.filtres.type = v || '';
    this.rendreSidebar();
  }

  filtrerEtat(btn, etat) {
    if (btn && btn.parentElement) {
      btn.parentElement.querySelectorAll('.exo-etat').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    }
    this.filtres.etat = etat || '';
    this.rendreSidebar();
  }

  _htmlListeVide() {
    const msg = !(window.ATL_FILTRE_NIVEAU || '') ? 'Choisir un niveau.'
      : (this.liste.length === 0 ? 'Aucun encart.' : 'Aucun encart avec ces filtres.');
    return '<div class="atl-list-vide" style="padding:14px 10px;color:var(--text-muted);'
         + `font-size:12px;text-align:center">${Atelier.escHtml(msg)}</div>`;
  }

  rendreItem(el) {
    const idLib = [window.ATL_FILTRE_NIVEAU || '', el.code || ''].filter(Boolean).join('/');
    const type = EncartPur.TYPES[el.type] || el.type || '';
    return Atelier.rendreItemHtml({
      actif: this.itemActif && this.itemActif.id === el.id,
      selected: this.estSelectionne(el.id),
      dataId: el.id,
      onclick: `ATELIER_ENCART.gererClicItem(event, '${Atelier.escAttr(el.id)}')`,
      oncontextmenu: `ATELIER_ENCART.gererClicDroitItem(event, '${Atelier.escAttr(el.id)}')`,
      id: idLib,
      titre: el.titre || { html: Atelier.escHtml(type), derive: true },
      titleAttr: `${el.code || ''} · ${type}${el.titre ? ' — ' + el.titre : ''}`,
      placedTags: [type].concat(el.largeur === 'demi' ? ['demi'] : []),
      etatCode: el.etat_code,
    });
  }

  libelleItem(el) {
    return EncartPur.libelle(el);
  }

  // ── Création ────────────────────────────────────────────────────────────

  _payloadCreation() {
    return EncartPur.payloadCreation(window.ATL_FILTRE_NIVEAU || '',
                                     window.ATL_FILTRE_SEQ || '', this.filtres);
  }

  // ── Ouverture : listes de la place chargées avant le formulaire ────────

  async ouvrirItem(id) {
    let el = (this.liste || []).find(x => x.id === id);
    if (!el) {
      // Lien direct ou Recherche : l'encart n'est pas (encore) dans la liste.
      try {
        const r = await fetch(this.urlItem(id));
        el = r.ok ? await r.json() : null;
      } catch (_) {
        el = null;
      }
    }
    if (el) {
      await this._structure(el.sequence);
      await this._chargerAncres(id, el.partie_numero, el.objectif_id || '');
    }
    return super.ouvrirItem(id);
  }

  async _chargerAncres(id, partie, objectif) {
    const cle = `${id}|${partie}|${objectif}`;
    if (this._ancres[cle]) return this._ancres[cle];
    try {
      const r = await fetch(`/api/encarts/${encodeURIComponent(id)}/ancres?partie_numero=`
        + `${encodeURIComponent(partie)}&objectif_id=${encodeURIComponent(objectif || '')}`);
      const d = r.ok ? await r.json() : {};
      this._ancres[cle] = d.ancres || [];
    } catch (_) {
      this._ancres[cle] = [];
    }
    return this._ancres[cle];
  }

  remplirFormulaire(item) {
    const set = (suffixe, v) => { const e = this.$(suffixe); if (e) e.value = v == null ? '' : v; };
    const selType = this.$('type');
    if (selType) {
      selType.innerHTML = EncartPur.optionsHtml(
        Object.entries(EncartPur.TYPES).map(([v, l]) => ({ valeur: v, libelle: l })), item.type);
    }
    set('type', item.type || 'savoir');
    set('largeur', item.largeur || 'pleine');
    set('titre', item.titre);
    set('texte', item.texte);
    set('solution', item.solution);
    set('source', item.source);
    this._remplirPlace(item, item.partie_numero, item.objectif_id || '', item.ancre || '');
    const info = this.$('info');
    if (info) {
      const type = EncartPur.TYPES[item.type] || item.type || '';
      info.textContent = `${item.niveau || ''}/${item.code || ''} · ${type}`
        + (item.objectif_nom ? ` · ${item.objectif_nom}` : '');
    }
  }

  _remplirPlace(item, partie, objectif, ancre) {
    const st = this._structureCourante(item.sequence) || { parties: [] };
    const selP = this.$('partie');
    if (selP) {
      selP.innerHTML = EncartPur.optionsHtml(
        st.parties.map(p => ({ valeur: p.numero, libelle: `Partie ${p.numero}${p.libelle ? ' — ' + p.libelle : ''}` })),
        partie);
      selP.value = String(partie);
    }
    const p = st.parties.find(x => String(x.numero) === String(partie));
    const selO = this.$('objectif');
    if (selO) {
      selO.innerHTML = EncartPur.optionsHtml(EncartPur.choixObjectifs(p, item.sequence), objectif);
      selO.value = objectif || '';
    }
    const ancres = this._ancres[`${item.id}|${partie}|${objectif || ''}`] || [];
    const selA = this.$('ancre');
    if (selA) {
      selA.innerHTML = EncartPur.optionsHtml(EncartPur.choixAncres(ancres, ancre), ancre);
      selA.value = ancre || '';
    }
    const ai = this.$('ancre-info');
    if (ai) {
      ai.textContent = (item.ancre_trouvee === false && String(ancre) === String(item.ancre || ''))
        ? `Actuellement : ${item.ancre_libelle || ''}` : '';
    }
  }

  /** Changement de partie ou d'objectif dans le formulaire : objectifs de la
   *  partie, puis éléments de la nouvelle place (ancre : fin, par défaut). */
  async changerPlace(quoi) {
    const it = this.itemActif;
    if (!it) return;
    const partie = (this.$('partie') || {}).value || it.partie_numero;
    let objectif = (this.$('objectif') || {}).value || '';
    if (quoi === 'partie') {
      const st = this._structureCourante(it.sequence) || { parties: [] };
      const p = st.parties.find(x => String(x.numero) === String(partie));
      objectif = (p && p.objectifs && p.objectifs[0]) ? p.objectifs[0].id : '';
    }
    await this._chargerAncres(it.id, partie, objectif);
    const meme = String(partie) === String(it.partie_numero) && objectif === (it.objectif_id || '');
    this._remplirPlace(it, partie, objectif, meme ? (it.ancre || '') : '');
    this.marquerModifie && this.marquerModifie();
    this.majToolbar();
  }

  collecterFormulaire() {
    const v = (s) => { const e = this.$(s); return e ? e.value : ''; };
    const partie = v('partie');
    return {
      type: v('type') || 'savoir',
      largeur: v('largeur') || 'pleine',
      titre: v('titre'),
      texte: v('texte'),
      solution: v('solution'),
      source: v('source'),
      partie_numero: partie === '' ? null : Number(partie),
      objectif_id: v('objectif'),
      ancre: v('ancre'),
    };
  }

  async sauvegarder(options = {}) {
    const ok = await super.sauvegarder(options);
    if (ok && this.itemActif) {
      // Les éléments de la place peuvent avoir changé (nouvelle place, ancre remise
      // en fin par le serveur) : la liste est rechargée pour cette place.
      delete this._ancres[`${this.itemActif.id}|${this.itemActif.partie_numero}|${this.itemActif.objectif_id || ''}`];
      await this._chargerAncres(this.itemActif.id, this.itemActif.partie_numero,
                                this.itemActif.objectif_id || '');
      this.remplirFormulaire(this.itemActif);
      this.modifie = false;
      this.majToolbar();
      const av = this.itemActif.avertissements || [];
      if (av.length && !options.silencieuse) this.toast('Attention : ' + av.join(' ; '), 'erreur');
    }
    return ok;
  }

  // ── Rendu : version élève ou corrigée ──────────────────────────────────

  _assurerToolbarRendu() {
    super._assurerToolbarRendu();
    const conteneur = this.$('rendu-toolbar');
    if (!conteneur || document.getElementById('atl-encart-rendu-version')) return;
    const sel = document.createElement('select');
    sel.id = 'atl-encart-rendu-version';
    sel.className = 'btn-sm';
    sel.title = 'Version';
    for (const [v, lib] of [['eleve', 'Élève'], ['corrigee', 'Corrigée (avec le corrigé)']]) {
      const o = document.createElement('option');
      o.value = v;
      o.textContent = lib;
      sel.appendChild(o);
    }
    sel.addEventListener('change', () => this.verifierCacheEtAfficher());
    const status = conteneur.querySelector('[id$="-rendu-status"]');
    conteneur.insertBefore(sel, status);
  }

  parametresRendu() {
    const v = document.getElementById('atl-encart-rendu-version');
    return EncartPur.parametres(v ? v.value : 'eleve');
  }
}

// ── Instance et exposition globale ─────────────────────────────────────────

window.EncartPur = EncartPur;
window.AtelierEncart = AtelierEncart;
window.ATELIER_ENCART = new AtelierEncart();
window.atelEncartInit = () => window.ATELIER_ENCART.chargerListe();
if (typeof window.atelGardeEnregistrer === 'function') {
  window.atelGardeEnregistrer('Encart', window.ATELIER_ENCART);
}
