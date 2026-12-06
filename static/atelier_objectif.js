/**
 * static/atelier_objectif.js — v0.62.1, v0.62.2 (méthodes reprises, MF6)
 *
 * Atelier atomique « Objectif » (portée Séquence). Décisions de Laurent du
 * 6 décembre 2026 (16 h 47 et 16 h 49) : un atelier « Objectif » avec une section
 * « Fiche de cours » (l'ancienne fiche « de résumé », qui est aussi la méthode de
 * l'objectif et renvoie aux notions utiles) et une section « Test court » —
 * facultatives quand l'objectif reste dans sa séquence, obligatoires quand un
 * référentiel le traite en mise en route (MER), avec alors au moins un exercice
 * de la catégorie MER.
 *
 * Classe AtelierObjectif ← AtelierEditeur, comme Encart, Fiche, Carte : liste et
 * « toutes séquences » groupées par séquence, GET unitaire, PATCH (notions
 * utiles), Valider / Repasser en cours (fiche de cours et test court ensemble,
 * route propre /api/objectifs-atelier/<id>/etat), verrou lecture seule d'un
 * objectif validé, badge « modifié », garde de sortie, multisélection (Ctrl+clic,
 * Maj+clic, clic droit) et validation groupée, onglets Édition / Rendu PDF,
 * compilation avec cache (empreinte du .tex), « Recompiler sans cache », .tex
 * brut, « LaTeX généré ».
 *
 * Spécificités :
 *   - pas de création ni de suppression (les objectifs se créent dans l'atelier
 *     Séquence) ;
 *   - filtres : état (boutons) et « section » (sans fiche de cours, sans test
 *     court, traités en MER, MER incomplets) ;
 *   - formulaire : sections Fiche de cours (créer / modifier dans l'éditeur de
 *     fiche de cours), Notions utiles (cases), ancienne méthode (pour mémoire),
 *     Test court (créer, rattacher un test court libre, détacher, modifier dans le
 *     module Évaluations), Exercices MER (copier un exercice de l'objectif en MER,
 *     ouvrir) ;
 *   - rendu : fiche de cours (élève / complète), test court (sujet A ou B, élève /
 *     corrigé), exercices de séance (2, 3 ou 4 par A4, élève / corrigé).
 *
 * Routes : /api/objectifs-atelier (GET ?niveau[&sequence]), /api/objectifs-atelier/<id>
 * (GET, PATCH), …/etat, …/fiche-de-cours, …/test-court (POST, DELETE),
 * …/copier-mer, …/rendu-pdf[/info], …/rendu-tex.
 */

// ── Logique pure (testée par tests_js/v0_62_1_atelier_objectif.test.js) ─────

const ObjectifPur = {
  FILTRES_SECTION: {
    '': 'Toutes les sections',
    sans_fiche: 'Sans fiche de cours',
    sans_test: 'Sans test court',
    mer: 'Traités en MER',
    mer_incomplet: 'MER incomplets',
  },

  /** Filtres de la liste : {etat, section} ('' = tous). */
  garder(o, f) {
    const filtres = f || {};
    if (filtres.etat && (o.etat_code || 'en_cours') !== filtres.etat) return false;
    switch (filtres.section || '') {
      case 'sans_fiche': return !o.fiche;
      case 'sans_test': return !o.test_court;
      case 'mer': return (o.traite_en_mer || []).length > 0;
      case 'mer_incomplet': return (o.traite_en_mer || []).length > 0
        && (o.manques || []).length > 0;
      default: return true;
    }
  },

  /** Étiquettes de la liste : « cours », « test », « MER ×3 », « en MER ». */
  etiquettes(o) {
    const t = (o.tags || []).slice();
    if ((o.traite_en_mer || []).length) t.push('en MER');
    return t;
  },

  /** v0.62.2 (MF6) — Infobulle d'une méthode reprise dans la fiche de cours. */
  libelleReprise(m) {
    const action = (m && m.libelle_action) || 'reprise dans la fiche de cours';
    return `${(m && m.code) || ''} : ${action}`.trim();
  },

  /** Paramètres du rendu. */
  parametres(document, version, sujet, parPage) {
    const doc = ['fiche', 'test', 'seances'].includes(document) ? document : 'fiche';
    let q = `?document=${doc}&version=${version === 'corrigee' ? 'corrigee' : 'eleve'}`;
    if (doc === 'test') q += `&sujet=${sujet === 'B' ? 'B' : 'A'}`;
    if (doc === 'seances') q += `&par_page=${[2, 3, 4].includes(Number(parPage)) ? Number(parPage) : 4}`;
    return q;
  },

  /** Statut d'une section : « présente », « facultative », « obligatoire (manquante) ». */
  statutSection(present, requis) {
    if (present) return { cls: 'ok', texte: '' };
    return requis ? { cls: 'manque', texte: 'obligatoire : objectif traité en MER' }
      : { cls: 'facultatif', texte: 'facultative' };
  },

  /** Notions cochées (ids) d'un conteneur de cases. */
  notionsCochees(conteneur) {
    if (!conteneur) return [];
    return Array.from(conteneur.querySelectorAll('input[type="checkbox"][data-notion]'))
      .filter(c => c.checked).map(c => c.getAttribute('data-notion'));
  },

  libelle(o) {
    if (!o) return '';
    return `${o.code || ''}${o.titre ? ' « ' + o.titre + ' »' : ''}`.trim();
  },
};


class AtelierObjectif extends AtelierEditeur {
  constructor() {
    super({
      id:                 'objectif',
      prefixe:            'atl-objectif',
      titreToolbar:       'Atelier Objectif',
      endpointBase:       '/api/objectifs-atelier',
      endpointRenduPdf:   '/api/objectifs-atelier',
      labelExistant:      "Objectif",
      labelNouveau:       'Objectif',
      confirmSuppression: '',
      messageEnregistre:  'Objectif enregistré.',
      messageSupprime:    '',
      typeApi:            'objectif',
      typeBadge:          'objectif',
    });
    this.filtres = { etat: '', section: '' };
  }

  urlEtat(id) {
    return `/api/objectifs-atelier/${encodeURIComponent(id)}/etat`;
  }

  // ── Liste ───────────────────────────────────────────────────────────────

  async chargerListe() {
    await super.chargerListe();
    const contexte = `${window.ATL_FILTRE_NIVEAU || ''}|${window.ATL_FILTRE_SEQ || ''}`;
    if (this._contexteListe !== undefined && this._contexteListe !== contexte) {
      this.selectionMulti.clear();
      this.ancreSelectionId = null;
    }
    this._contexteListe = contexte;
    this._majFiltres();
    this.rendreSidebar();
    if (typeof this._majSelectionToolbar === 'function') this._majSelectionToolbar();
  }

  _majFiltres() {
    const sel = this.$('f-section');
    if (sel && !sel.dataset.rempli) {
      sel.innerHTML = Object.entries(ObjectifPur.FILTRES_SECTION)
        .map(([v, l]) => `<option value="${v}">${Atelier.escHtml(l)}</option>`).join('');
      sel.dataset.rempli = '1';
    }
    if (sel) sel.value = this.filtres.section;
  }

  filtrerListe(liste) {
    return (liste || []).filter(o => ObjectifPur.garder(o, this.filtres));
  }

  filtrerSection(v) {
    this.filtres.section = v || '';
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
      : (this.liste.length === 0 ? 'Aucun objectif.' : 'Aucun objectif avec ces filtres.');
    return '<div class="atl-list-vide" style="padding:14px 10px;color:var(--text-muted);'
         + `font-size:12px;text-align:center">${Atelier.escHtml(msg)}</div>`;
  }

  rendreItem(o) {
    return Atelier.rendreItemHtml({
      actif: this.itemActif && this.itemActif.id === o.id,
      selected: this.estSelectionne(o.id),
      dataId: o.id,
      onclick: `ATELIER_OBJECTIF.gererClicItem(event, '${Atelier.escAttr(o.id)}')`,
      oncontextmenu: `ATELIER_OBJECTIF.gererClicDroitItem(event, '${Atelier.escAttr(o.id)}')`,
      id: o.code || '',
      titre: o.titre || { html: '(sans intitulé)', derive: true },
      titleAttr: `${o.code || ''} — ${o.titre || ''}`
        + ((o.manques || []).length ? ` (manque : ${o.manques.join(', ')})` : ''),
      placedTags: ObjectifPur.etiquettes(o),
      etatCode: o.etat_code,
    });
  }

  libelleItem(o) {
    return ObjectifPur.libelle(o);
  }

  // ── Pas de création ni de suppression ici ─────────────────────────────

  async nouvelItem() {
    this.toast("Les objectifs se créent dans l'atelier Séquence (assemblage de la séquence).",
               'erreur');
  }

  async supprimer() {
    this.toast("Un objectif se supprime dans l'atelier Séquence.", 'erreur');
  }

  majToolbar() {
    super.majToolbar();
    const btnSuppr = this.$('btn-suppr');
    if (btnSuppr) btnSuppr.style.display = 'none';
    const titre = this.$('toolbar-title');
    if (titre && this.itemActif) {
      titre.textContent = `Objectif ${this.itemActif.code || ''}`;
    }
  }

  // ── Formulaire ─────────────────────────────────────────────────────────

  remplirFormulaire(o) {
    const zone = this.$('sections');
    if (!zone) return;
    const esc = Atelier.escHtml;
    const attr = Atelier.escAttr;
    const info = this.$('info');
    if (info) {
      info.innerHTML = `<strong>${esc(o.code || '')}</strong> ${esc(o.titre || '')}`
        + ((o.traite_en_mer || []).length
          ? ` <span class="atl-obj-mer" title="Référentiel(s) qui traitent cet objectif en mise en route">`
            + `traité en MER : ${esc(o.traite_en_mer.join(', '))}</span>` : '');
    }
    const st = (present) => ObjectifPur.statutSection(present, !!o.requis);
    const statutHtml = (s) => s.texte
      ? ` <span class="atl-obj-statut atl-obj-statut--${s.cls}">${esc(s.texte)}</span>` : '';
    const chip = (a, onclick, titre) => a
      ? `<a href="#" class="atl-obj-chip atome-etat--${a.etat_code === 'valide' ? 'valide' : 'en_cours'}" `
        + `data-verrou-exempt onclick="${attr(onclick)};return false" title="${attr(titre || '')}">`
        + `${esc(a.code || '')} ${esc(a.titre || '')}</a>` : '';
    // v0.62.2 (MF6) — méthodes reprises dans la fiche de cours (« méthode = objectif »).
    const methodesReprisesHtml = (liste) => (liste && liste.length)
      ? `<div class="atl-obj-ligne" title="Atomes Méthode de l'ancienne structure repris dans cette fiche de cours (outil methodes_vers_fiches.py) ; ils restent lus par les référentiels d'avant 2027-2028">
           Méthodes reprises (pour mémoire) : ${liste.map(m => chip({ code: m.code, titre: m.titre, etat_code: 'valide' },
             `ATELIER_OBJECTIF.ouvrirAtome('methode', '${attr(m.id)}')`, ObjectifPur.libelleReprise(m))).join(' ')}</div>`
      : '';

    // Fiche de cours (= méthode de l'objectif) + notions utiles
    const f = o.fiche;
    const ficheHtml = f
      ? `${chip(f, `ATELIER_OBJECTIF.ouvrirFiche('${attr(f.id)}')`, 'Modifier la fiche de cours dans son éditeur')}
         <button type="button" class="btn-sm" data-verrou-exempt
                 onclick="ATELIER_OBJECTIF.ouvrirFiche('${attr(f.id)}')">Modifier la fiche de cours</button>`
      : `<button type="button" class="btn-sm btn-prim" onclick="ATELIER_OBJECTIF.creerFiche()">Créer la fiche de cours</button>`;
    const coches = new Set((o.notions || []).map(n => n.id));
    const dispo = (o.notions_disponibles || []).slice();
    for (const n of (o.notions || [])) if (!dispo.some(d => d.id === n.id)) dispo.push(n);
    const notionsHtml = dispo.length
      ? dispo.map(n => `<label class="atl-obj-notion"><input type="checkbox" data-notion="${attr(n.id)}"`
          + `${coches.has(n.id) ? ' checked' : ''}> ${esc(n.code || '')} ${esc(n.titre || '')}</label>`).join('')
      : '<span class="atl-obj-vide">aucune notion dans cette séquence</span>';
    const methodeHtml = (o.methode
      ? `<div class="atl-obj-ligne" title="Ancienne méthode liée (modèle « Notions et méthodes ») : les référentiels d'avant 2027-2028 la lisent toujours">
           Ancienne méthode (pour mémoire) : ${chip(o.methode, `ATELIER_OBJECTIF.ouvrirAtome('methode', '${attr(o.methode.id)}')`, "Ouvrir dans l'atelier Méthode")}</div>`
      : '') + methodesReprisesHtml(o.methodes_reprises);

    // Test court
    const t = o.test_court;
    const libres = o.tests_courts_libres || [];
    const testHtml = t
      ? `${chip({ code: `n° ${t.numero}`, titre: t.titre, etat_code: t.etat_code },
                `ATELIER_OBJECTIF.ouvrirTest('${attr(t.id)}')`, 'Modifier dans le module Évaluations')}
         <span class="atl-obj-vide">${t.nb_questions} question(s)</span>
         <button type="button" class="btn-sm" data-verrou-exempt
                 onclick="ATELIER_OBJECTIF.ouvrirTest('${attr(t.id)}')">Modifier les questions</button>
         <button type="button" class="btn-sm" onclick="ATELIER_OBJECTIF.detacherTest()"
                 title="Le test court redevient une ressource du module Évaluations">Détacher</button>`
      : `<button type="button" class="btn-sm btn-prim" onclick="ATELIER_OBJECTIF.creerTest()">Créer le test court</button>
         ${libres.length ? `<select id="atl-objectif-test-libre" class="btn-sm" title="Tests courts du niveau rattachés à aucun objectif">
             ${libres.map(x => `<option value="${attr(x.id)}">n° ${x.numero} — ${esc(x.titre)}</option>`).join('')}
           </select>
           <button type="button" class="btn-sm" onclick="ATELIER_OBJECTIF.rattacherTest()">Rattacher</button>` : ''}`;

    // Exercices MER
    const exos = o.exercices_mer || [];
    const copiables = o.exercices_a_copier || [];
    const merHtml = (exos.length
      ? exos.map(x => chip(x, `ATELIER_OBJECTIF.ouvrirAtome('exercice', '${attr(x.id)}')`,
                           x.parametre ? 'Exercice paramétré' : 'Ouvrir dans l\'atelier Exercice')).join(' ')
      : '<span class="atl-obj-vide">aucun exercice de la catégorie MER</span>')
      + (copiables.length ? `<div class="atl-obj-ligne">
           <select id="atl-objectif-copiable" class="btn-sm" title="Exercices de l'objectif hors catégorie MER">
             ${copiables.map(x => `<option value="${attr(x.id)}">${esc(x.code)} — ${esc(x.titre)}</option>`).join('')}
           </select>
           <button type="button" class="btn-sm" onclick="ATELIER_OBJECTIF.copierEnMer()"
                   title="Crée une copie dans la catégorie MER (l'original ne change pas)">Copier en MER</button></div>` : '');

    zone.innerHTML = `
      <div class="atl-cadre" style="margin-bottom:12px">
        <div class="atl-cadre-titre">Fiche de cours${statutHtml(st(!!f))}</div>
        <div class="atl-obj-ligne">${ficheHtml}</div>
        <div class="atl-obj-aide">La fiche de cours est la méthode de l'objectif ; elle peut renvoyer aux notions utiles.</div>
        <div class="atl-obj-sous-titre">Notions utiles</div>
        <div id="atl-objectif-notions" class="atl-obj-notions">${notionsHtml}</div>
        ${methodeHtml}
      </div>
      <div class="atl-cadre" style="margin-bottom:12px">
        <div class="atl-cadre-titre">Test court${statutHtml(st(!!t))}</div>
        <div class="atl-obj-ligne">${testHtml}</div>
      </div>
      <div class="atl-cadre" style="margin-bottom:12px">
        <div class="atl-cadre-titre">Exercices MER${statutHtml(st(exos.length > 0))}</div>
        <div class="atl-obj-ligne">${merHtml}</div>
        <div class="atl-obj-aide">Impression : onglet « Rendu PDF », document « Exercices de séance ».</div>
      </div>`;
  }

  collecterFormulaire() {
    return { notions: ObjectifPur.notionsCochees(this.$('notions')) };
  }

  // ── Actions de section (appel immédiat puis rechargement) ─────────────

  async _action(url, method, body, messageOk) {
    if (!this.itemActif) return null;
    if (this.modifie && !(await this.sauvegarder({ silencieuse: true }))) return null;
    try {
      const resp = await fetch(url, {
        method, headers: { 'Content-Type': 'application/json' },
        body: body ? JSON.stringify(body) : undefined,
      });
      const data = await AtelierEditeur.jsonSur(resp);
      if (!resp.ok) {
        this.toast(`Erreur : ${data.message || data.error || 'HTTP ' + resp.status}`, 'erreur');
        return null;
      }
      this._appliquerItem(data.id ? data : null);
      if (!data.id) await this._recharger();
      if (messageOk) this.toast(messageOk);
      await this.chargerListe();
      return data;
    } catch (e) {
      this.toast(`Erreur réseau : ${e.message}`, 'erreur');
      return null;
    }
  }

  _appliquerItem(item) {
    if (!item) return;
    this.itemActif = item;
    this.remplirFormulaire(item);
    this.modifie = false;
    this._installerListenerForm();
    this.majToolbar();
  }

  async _recharger() {
    if (!this.itemActif) return;
    try {
      const r = await fetch(this.urlItem(this.itemActif.id));
      if (r.ok) this._appliquerItem(await r.json());
    } catch (_) { /* rien */ }
  }

  _url(suffixe) {
    return `${this.urlItem(this.itemActif.id)}/${suffixe}`;
  }

  creerFiche() {
    return this._action(this._url('fiche-de-cours'), 'POST', {}, 'Fiche de cours créée.');
  }

  creerTest() {
    return this._action(this._url('test-court'), 'POST', {}, 'Test court créé (questions : module Évaluations).');
  }

  rattacherTest() {
    const sel = document.getElementById('atl-objectif-test-libre');
    if (!sel || !sel.value) return null;
    return this._action(this._url('test-court'), 'POST', { evaluation_id: sel.value },
                        'Test court rattaché.');
  }

  detacherTest() {
    if (!window.confirm('Détacher ce test court ? Il redevient une ressource du module Évaluations.')) return null;
    return this._action(this._url('test-court'), 'DELETE', null, 'Test court détaché.');
  }

  copierEnMer() {
    const sel = document.getElementById('atl-objectif-copiable');
    if (!sel || !sel.value) return null;
    return this._action(this._url('copier-mer'), 'POST', { exercice_id: sel.value },
                        "Copie créée dans la catégorie MER (l'original ne change pas).");
  }

  async basculerValidation() {
    await super.basculerValidation();
    await this._recharger();
  }

  // ── Navigation vers les éditeurs ──────────────────────────────────────

  _ouvrir(type, id) {
    const o = this.itemActif || {};
    if (typeof window.compilBatchOuvrirAtelier === 'function') {
      window.compilBatchOuvrirAtelier(type, id, o.niveau || window.ATL_FILTRE_NIVEAU || '',
                                      o.sequence || window.ATL_FILTRE_SEQ || '');
    }
  }

  ouvrirFiche(id) { this._ouvrir('fiche', id); }

  ouvrirAtome(type, id) { this._ouvrir(type, id); }

  ouvrirTest(id) {
    if (typeof window.atelSwitch === 'function') window.atelSwitch('evaluation');
    let essais = 0;
    const t = setInterval(() => {
      essais += 1;
      const ev = window.ATELIER_EVALUATION;
      if (ev && typeof ev.ouvrirItem === 'function' && (ev.liste || []).length) {
        clearInterval(t);
        ev.ouvrirItem(id);
      } else if (essais > 30) {
        clearInterval(t);
      }
    }, 150);
  }

  // ── Rendu : document, version, sujet, fiches par A4 ───────────────────

  _assurerToolbarRendu() {
    super._assurerToolbarRendu();
    const conteneur = this.$('rendu-toolbar');
    if (!conteneur || document.getElementById('atl-objectif-rendu-document')) return;
    const status = conteneur.querySelector('[id$="-rendu-status"]');
    const select = (id, titre, options) => {
      const s = document.createElement('select');
      s.id = id;
      s.className = 'btn-sm';
      s.title = titre;
      for (const [v, lib] of options) {
        const o = document.createElement('option');
        o.value = v;
        o.textContent = lib;
        s.appendChild(o);
      }
      s.addEventListener('change', () => { this._majToolbarRendu(); this.verifierCacheEtAfficher(); });
      conteneur.insertBefore(s, status);
      return s;
    };
    select('atl-objectif-rendu-document', 'Document',
           [['fiche', 'Fiche de cours'], ['test', 'Test court'], ['seances', 'Exercices de séance (MER)']]);
    select('atl-objectif-rendu-version', 'Version',
           [['eleve', 'Élève'], ['corrigee', 'Complète / corrigée']]);
    select('atl-objectif-rendu-sujet', 'Sujet du test court', [['A', 'Sujet A'], ['B', 'Sujet B']]);
    select('atl-objectif-rendu-parpage', 'Fiches par A4', [['4', '4 par A4'], ['3', '3 par A4'], ['2', '2 par A4']]);
    this._majToolbarRendu();
  }

  _majToolbarRendu() {
    const v = (id) => (document.getElementById(id) || {}).value;
    const doc = v('atl-objectif-rendu-document') || 'fiche';
    const s = document.getElementById('atl-objectif-rendu-sujet');
    const p = document.getElementById('atl-objectif-rendu-parpage');
    if (s) s.style.display = doc === 'test' ? '' : 'none';
    if (p) p.style.display = doc === 'seances' ? '' : 'none';
  }

  parametresRendu() {
    const v = (id) => (document.getElementById(id) || {}).value;
    return ObjectifPur.parametres(v('atl-objectif-rendu-document') || 'fiche',
                                  v('atl-objectif-rendu-version') || 'eleve',
                                  v('atl-objectif-rendu-sujet') || 'A',
                                  v('atl-objectif-rendu-parpage') || '4');
  }
}

// ── Instance et exposition globale ─────────────────────────────────────────

window.ObjectifPur = ObjectifPur;
window.AtelierObjectif = AtelierObjectif;
window.ATELIER_OBJECTIF = new AtelierObjectif();
window.atelObjectifInit = () => window.ATELIER_OBJECTIF.chargerListe();
if (typeof window.atelGardeEnregistrer === 'function') {
  window.atelGardeEnregistrer('Objectif', window.ATELIER_OBJECTIF);
}
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { ObjectifPur, AtelierObjectif };
}
