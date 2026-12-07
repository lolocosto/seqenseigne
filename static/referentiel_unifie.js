// ============================================================================
// static/referentiel_unifie.js — v0.49.2 (v0.51.1 : format d'échange)
// Conception › Niveau › « Référentiel » : UN SEUL onglet pour tous les
// référentiels du niveau de la portée — internes et externes, principaux et
// MER (v0.51.11 : ancien modèle de MER retiré).
//   - liste à gauche : filtres Année, Type, Source ; pour chaque filtre sans
//     valeur choisie, groupage dans cet ordre (année, puis type, puis source) ;
//   - création : source (interne / externe), type (principal / MER),
//     description ; nom calculé ;
//   - détail à droite : interne → détail historique (static/
//     atelier_referentiel.js) ; externe → éditeur commun (static/
//     referentiel_pe.js).
//   - v0.51.6 : structure de départ d'un référentiel externe (programme du
//     cycle, référentiels existants du même type) avec aperçu dépliable.
// ============================================================================

const REFU = { f: { annee: '', type: '', source: '' }, sel: null, actif: false,
  modeles: [], apercu: null, creation: null };

function _refuE(s) { return escapeHtml(String(s == null ? '' : s)); }
function _refuAnneeInterne(version) {
  const y = parseInt(String(version || '').slice(0, 4), 10);
  return Number.isFinite(y) ? `${y}-${y + 1}` : '';
}

function _refuItems() {
  const items = [];
  (typeof ATL_REF_LISTE !== 'undefined' ? ATL_REF_LISTE : []).forEach(r => items.push({
    cle: 'I:' + r.id, id: r.id, source: 'interne', type: r.type_ref || 'principal',
    annee: _refuAnneeInterne(r.version), nom: r.nom || r.id, desc: r.description || '',
    etat: r.etat, modele: r.gabarit_documents || 'cycle4',
    cartes: !!r.cartes_automatisme }));                       // v0.59.0 (D4)
  (typeof RPE !== 'undefined' ? RPE.liste : []).forEach(r => items.push({
    cle: 'E:' + r.id, id: r.id, source: 'externe', type: r.type_ref || 'principal',
    annee: r.annee || '', nom: r.nom, desc: r.description || '',
    etat: r.utilise ? 'utilise' : r.etat }));
  return items;
}

async function refuInit() {
  REFU.actif = true;
  // Données : internes (déjà chargés par atelRefInit), externes (structure
  // figée).
  if (typeof rpeCharger === 'function') await rpeCharger();
  await refuChargerModeles();
  if (typeof atlChargerGabarits === 'function') await atlChargerGabarits();  // v0.52.4
  refuRendre();
}

// ── v0.51.6 — Structures modèles ────────────────────────────────────────────

async function refuChargerModeles() {
  const sel = document.getElementById('refu-c-modele');
  if (!sel) return;
  const source = (document.getElementById('refu-c-source') || {}).value;
  const type = (document.getElementById('atl-ref-type') || {}).value || 'principal';
  const niveau = (typeof ATL_FILTRE_NIVEAU !== 'undefined' && ATL_FILTRE_NIVEAU) || '';
  sel.style.display = source === 'externe' ? '' : 'none';
  REFU.modeles = [];
  if (source === 'externe' && niveau) {
    try {
      REFU.modeles = (await _rpeApi(`${_RPE_API}/modeles?niveau=${encodeURIComponent(niveau)}`
        + `&type=${encodeURIComponent(type)}`)).modeles || [];
    } catch (e) { REFU.modeles = []; }
  }
  sel.innerHTML = '<option value="">Structure vide</option>' + REFU.modeles.map(m =>
    `<option value="${_refuE(m.cle)}">${_refuE(m.nom)}${m.description ? ' — ' + _refuE(m.description) : ''}</option>`).join('');
  if (REFU.apercu) { REFU.apercu = null; _refuRendreDetailExterne(); }
}

function refuApercuModele(cle) {
  REFU.apercu = cle || null;
  _refuRendreDetailExterne();
}

function _refuArbre(m) {
  const themes = m.themes || [];
  const seqs = m.sequences || [];
  const n = (x) => String(+x || 0).replace('.', ',');
  const seq = (s) => {
    const parties = s.parties || [];
    const duree = parties.reduce((a, p) => a + (p.objectifs || []).reduce((b, o) => b + (+o.nb_seances || 0), 0), 0);
    return `<details class="refu-arbre-seq"><summary>${_refuE(s.nom)}
        <span class="rx-petit">${parties.length} partie(s) · ${n(duree)} séance(s)</span></summary>
      ${parties.map((p, i) => `<div class="refu-arbre-partie">P${i + 1}${p.libelle ? ' · ' + _refuE(p.libelle) : ''}
          <span class="rx-petit">${n((p.objectifs || []).reduce((b, o) => b + (+o.nb_seances || 0), 0))} séance(s)</span>
        <ul>${(p.objectifs || []).map(o => `<li><span class="rpe-badge">${o.type === 'connaissance' ? 'connaissance' : 'capacité'}</span>
          ${_refuE(o.nom)} <span class="rx-petit">${n(o.nb_seances)} séance(s)</span></li>`).join('')}</ul></div>`).join('')}
    </details>`;
  };
  const groupes = themes.map(t => ({ t, ss: seqs.filter(s => s.theme === t.code) }));
  const sans = seqs.filter(s => !themes.some(t => t.code === s.theme));
  if (sans.length) groupes.push({ t: null, ss: sans });
  return groupes.map(({ t, ss }) => `<details class="refu-arbre-theme" open
      ${t && typeof _rpeCouleur === 'function' ? `style="--theme:${_rpeCouleur(t.couleur)}"` : ''}>
    <summary>${t ? `Thème ${_refuE(t.code)} — ${_refuE(t.nom)}` : 'Sans thème'}
      <span class="rx-petit">${ss.length} séquence(s)</span></summary>
    ${ss.map(seq).join('') || '<div class="rpe-vide">Aucune séquence.</div>'}</details>`).join('');
}

function _refuRendreApercu(ext) {
  const m = REFU.modeles.find(x => x.cle === REFU.apercu);
  if (!m) { REFU.apercu = null; return false; }
  ext.style.display = '';
  ext.innerHTML = `<div class="card refu-apercu">
    <div class="rpe-ref-tete"><strong>Aperçu : ${_refuE(m.nom)}</strong>
      <span class="rx-petit">${_refuE(m.resume)}</span></div>
    <div class="rxa-aide">Créer recopie cette structure (thèmes, séquences, parties, objectifs avec
      critères et séances) dans un nouveau référentiel externe en conception, sans les documents ;
      vous pourrez ensuite tout modifier. Choisissez « Structure vide » pour partir de rien.</div>
    ${_refuArbre(m.modele)}
    <div class="rx-ajout"><button class="btn-prim" onclick="refuCreer()">+ Créer à partir de ce modèle</button></div>
  </div>`;
  const empty = document.getElementById('atl-ref-empty');
  if (empty) empty.style.display = 'none';
  return true;
}

function refuFiltre(cle, v) { REFU.f[cle] = v; refuRendre(); }

const _REFU_LIB = {
  type: { principal: 'Principal', mer: 'Mises en route' },
  source: { interne: 'Interne', externe: 'Externe' },
};

function refuRendre() {
  const liste = document.getElementById('atl-ref-liste');
  if (!REFU.actif || !liste) return;
  refuPreremplirGabarit();                                      // v0.52.1
  refuMajChoixModele();                                         // v0.52.4
  const tous = _refuItems();
  // Années connues (filtre).
  const selA = document.getElementById('refu-f-annee');
  if (selA) {
    const annees = [...new Set(tous.map(i => i.annee).filter(Boolean))].sort().reverse();
    selA.innerHTML = '<option value="">Toutes</option>' + annees.map(a =>
      `<option value="${a}"${a === REFU.f.annee ? ' selected' : ''}>${a}</option>`).join('');
  }
  const items = tous.filter(i => (!REFU.f.annee || i.annee === REFU.f.annee)
    && (!REFU.f.type || i.type === REFU.f.type) && (!REFU.f.source || i.source === REFU.f.source));
  if (REFU.sel && !tous.some(i => i.cle === REFU.sel)) REFU.sel = null;
  if (!REFU.sel) refuRendrePublication();          // v0.51.1
  const groupes = ['annee', 'type', 'source'].filter(k => !REFU.f[k]);
  const lib = (k, v) => k === 'annee' ? (v || 'Sans année') : ((_REFU_LIB[k] || {})[v] || v);
  const pastille = e => {
    const c = { utilise: '#276749', valide: '#276749', verrouille: '#3730a3' }[e] || '#976100';
    return `<span class="rxa-pastille" style="background:${c}"></span>`;
  };
  const ligne = i => `<div class="asm-item asm-item--clickable${i.cle === REFU.sel ? ' active' : ''}"
      onclick="refuChoisir('${i.cle}')">
      <div class="atl-item-id" style="display:flex;align-items:center;gap:6px">${pastille(i.etat)}<span>${_refuE(i.nom)}</span></div>
      ${_refuBadgeModele(i)}
      ${i.desc ? `<div class="rxa-item-desc">${_refuE(i.desc)}</div>` : ''}</div>`;
  // Groupage récursif dans l'ordre année → type → source.
  const rendre = (lst, niv) => {
    if (niv >= groupes.length) return lst.map(ligne).join('');
    const k = groupes[niv];
    const vals = [...new Set(lst.map(i => i[k]))].sort((a, b) =>
      k === 'annee' ? String(b).localeCompare(String(a)) : String(a).localeCompare(String(b)));
    return vals.map(v => `<div class="refu-groupe refu-g${niv}">
        <div class="refu-groupe-titre">${_refuE(lib(k, v))}</div>
        ${rendre(lst.filter(i => i[k] === v), niv + 1)}</div>`).join('');
  };
  liste.innerHTML = items.length ? rendre(items, 0)
    : '<div style="padding:14px;font-size:12px;color:var(--text-muted)">Aucun référentiel pour ces critères.</div>';
  _refuRendreDetailExterne();
}

function refuChoisir(cle) {
  REFU.sel = cle;
  REFU.apercu = null;                                          // v0.51.6
  REFU.creation = null;                                        // v0.54.0
  const mod = document.getElementById('refu-c-modele');
  if (mod) mod.value = '';
  const [k, id] = [cle.slice(0, 1), cle.slice(2)];
  const ext = document.getElementById('refu-ext');
  if (k === 'I') {
    if (ext) ext.style.display = 'none';
    ATL_REF_SELECTION = (ATL_REF_LISTE || []).find(r => r.id === id) || null;
    if (typeof atelRefRendreDetail === 'function') atelRefRendreDetail();
  } else {
    ATL_REF_SELECTION = null;
    if (typeof atelRefRendreDetail === 'function') atelRefRendreDetail();
    const empty = document.getElementById('atl-ref-empty');
    if (empty) empty.style.display = 'none';
  }
  refuRendre();
  refuRendrePublication();
}

// v0.51.1 — Format d'échange : export JSON et vérification du référentiel
// choisi (structure figée seulement ; l'ancien modèle de MER n'est pas
// exportable). La vérification ne fige rien ; l'export d'un référentiel
// interne verrouillé conserve sa première publication (resservie ensuite).
function refuRendrePublication() {
  const z = document.getElementById('refu-publication');
  if (!z) return;
  if (!REFU.sel) { z.style.display = 'none'; z.innerHTML = ''; return; }
  const [k, id] = [REFU.sel.slice(0, 1), REFU.sel.slice(2)];
  z.style.display = '';
  const url = '/api/publication/referentiels/' + encodeURIComponent(id);
  z.innerHTML = `<div class="refu-pub"><span class="refu-pub-titre">Format d'échange</span>
    <a class="btn-sm" href="${url}.json" download>Exporter (JSON)</a>
    <button type="button" class="btn-sm" onclick="refuVerifierPublication()">Vérifier</button>
    <span id="refu-pub-res" class="refu-pub-info" role="status" aria-live="polite"></span></div>
    <div id="refu-mer" class="refu-pub" style="display:none"></div>`;
  refuMerCharger(id);                                          // v0.60.1 (D18b)
}

// v0.60.1 (D18b) — Mode de mise en route d'un référentiel principal (interne ou
// externe) : modifiable tant que le référentiel n'est pas figé (verrouillé,
// utilisé : lecture seule). Affiché dans la vue d'ensemble et les rituels.
async function refuMerCharger(id) {
  const z = document.getElementById('refu-mer');
  if (!z) return;
  let d;
  try {
    const r = await fetch(`/api/referentiels/${encodeURIComponent(id)}/mise-en-route`);
    if (!r.ok) { z.style.display = 'none'; return; }
    d = await r.json();
  } catch (e) { z.style.display = 'none'; return; }
  if (d.type_ref !== 'principal') { z.style.display = 'none'; return; }
  z.style.display = '';
  z.innerHTML = refuMerHtml(d);
}

// v0.62.3 (MU1, MU4) — Trois modes exclusifs : aucune, cartes d'automatisme (Leitner),
// objectifs traités en MER. Plus de référentiel de MER à choisir ; un référentiel d'avant
// lié à un référentiel de MER (2026_N09 ↔ 2026_N09b) l'affiche tel quel. Changer de mode
// montre d'abord ce qui sera ignoré (rien n'est effacé).
const REFU_MODES_MER = [['aucune', 'aucune MER'], ['cartes', "cartes d'automatisme (Leitner)"],
                        ['objectifs_mer', 'objectifs traités en MER']];

function refuModeNormalise(m) {
  return m === 'progression' ? 'objectifs_mer' : (m || '');
}

function refuMerHtml(d) {
  const actuel = refuModeNormalise(d.mode);
  const modes = (actuel ? [] : [['', 'non renseigné']]).concat(REFU_MODES_MER);
  const dis = d.modifiable ? '' : ' disabled';
  const optM = modes.map(([v, l]) => `<option value="${v}"${v === actuel ? ' selected' : ''}>${_refuE(l)}</option>`).join('');
  const lien = d.mer ? `<span class="refu-pub-info">(ancien modèle : référentiel de MER ${_refuE(d.mer)})</span>` : '';
  return `<span class="refu-pub-titre">Mise en route</span>
    <select id="refu-mer-mode"${dis} data-actuel="${_refuE(actuel)}">${optM}</select>
    ${lien}
    ${d.modifiable ? '<button type="button" class="btn-sm" onclick="refuMerEnregistrer()">Enregistrer</button>'
                   : '<span class="refu-pub-info">(référentiel figé : lecture seule)</span>'}
    <span id="refu-mer-res" class="refu-pub-info" role="status" aria-live="polite"></span>`;
}

// v0.62.3 (MU4) — Texte de l'avertissement avant un changement de mode ('' : rien d'ignoré).
function refuMerTexteAvertissement(c) {
  const ign = (c && c.ignores) || [];
  if (!ign.length) return '';
  return 'Avec ce mode de mise en route :\n\n- ' + ign.join('\n- ')
    + "\n\nRien n'est effacé : revenir au mode d'avant rend tout. Enregistrer quand même ?";
}

async function refuMerEnregistrer() {
  if (!REFU.sel) return;
  const id = REFU.sel.slice(2);
  const sel = document.getElementById('refu-mer-mode') || {};
  const mode = sel.value || '';
  const res = document.getElementById('refu-mer-res');
  try {
    if (mode !== ((sel.dataset && sel.dataset.actuel) || '')) {
      const rc = await fetch(`/api/referentiels/${encodeURIComponent(id)}/mise-en-route/consequences?mode=${encodeURIComponent(mode)}`);
      const c = rc.ok ? await rc.json() : {};
      const texte = refuMerTexteAvertissement(c);
      if (texte && !confirm(texte)) { if (res) res.textContent = 'Mode inchangé.'; return; }
    }
    const r = await fetch(`/api/referentiels/${encodeURIComponent(id)}/mise-en-route`, {
      method: 'PUT', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode }) });
    const d = await r.json().catch(() => ({}));
    if (res) {
      res.textContent = r.ok
        ? `Enregistré : ${d.libelle}.` + ((d.avertissements || []).length ? ` Ignoré : ${d.avertissements.join(' ; ')}.` : '')
        : (d.error || `Erreur ${r.status}`);
    }
    if (r.ok && sel.dataset) sel.dataset.actuel = refuModeNormalise(d.mode);
    // v0.61.1 (M1) — l'éditeur d'un référentiel externe montre le même réglage.
    if (r.ok && REFU.sel[0] === 'E' && typeof rpeCharger === 'function') await rpeCharger();
    // v0.62.3 (MU3) — la case « traité en MER » dépend du mode : arbre redessiné.
    if (r.ok && REFU.sel[0] === 'I' && typeof atelRefRendreArbre === 'function') {
      await atelRefRendreArbre();
    }
  } catch (e) { if (res) res.textContent = 'Erreur réseau.'; }
}

async function refuVerifierPublication() {
  const res = document.getElementById('refu-pub-res');
  if (!REFU.sel || !res) return;
  const id = REFU.sel.slice(2);
  res.textContent = 'Vérification…';
  try {
    const r = await fetch('/api/publication/referentiels/' + encodeURIComponent(id)
      + '/verification');
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || 'Erreur');
    const b = d.bilan || {};
    if (!d.valide) {
      res.innerHTML = '<span class="refu-pub-ko">✗ Format invalide :</span> '
        + (d.erreurs || []).slice(0, 5).map(_refuE).join(' ; ');
      return;
    }
    const sans = b.documents_sans_fichier || [];
    res.innerHTML = '<span class="refu-pub-ok">✓ Format valide</span> — '
      + `${b.nb_sequences} séquence(s), ${b.nb_parties} partie(s), ${b.nb_documents} document(s)`
      + (sans.length ? ` — <span class="refu-pub-ko">${sans.length} sans fichier</span>`
        + ` (${sans.slice(0, 3).map(_refuE).join(', ')}${sans.length > 3 ? '…' : ''})` : '')
      + ` — empreinte <code>${_refuE(String(b.empreinte || '').slice(7, 15))}</code>`
      + (b.publication_figee ? ' — publication figée' : '')
      // v0.51.2 — documents compilés sans PDF (non publiés), écarts de durée.
      + ((b.documents_sans_pdf || []).length
        ? `<br>${b.documents_sans_pdf.length} document(s) compilé(s) sans PDF, non publié(s)`
          + ` (${b.documents_sans_pdf.slice(0, 3).map(_refuE).join(', ')}`
          + `${b.documents_sans_pdf.length > 3 ? '…' : ''})` : '')
      + ((b.parties_ecart || []).length
        ? `<br><span class="refu-pub-ko">${b.parties_ecart.length} partie(s) dont la durée`
          + ` saisie diffère de la somme des objectifs</span> (la durée publiée est la somme) :`
          + ` ${b.parties_ecart.slice(0, 4).map(_refuE).join(' ; ')}`
          + `${b.parties_ecart.length > 4 ? '…' : ''}` : '')
      + refuDonneesProgressionHtml(b.donnees_progression);
  } catch (e) {
    res.textContent = e.message;
  }
}
window.refuVerifierPublication = refuVerifierPublication;

// v0.62.0 (format 1.8) — Données de progression de la publication (évaluations,
// cartes, dépendances), avertissements, et bouton « Compléter la publication
// (1.8) » quand la publication figée ne les a pas encore.
function refuDonneesProgressionHtml(dp) {
  if (!dp) return '';
  const n = (dp.evaluations || 0) + (dp.tests_courts || 0) + (dp.cartes || 0) + (dp.dependances || 0);
  let h = `<br>Format ${_refuE(dp.format_version || '')} — données de progression : `
    + (n ? `${dp.evaluations} évaluation(s), ${dp.tests_courts} test(s) court(s), `
      + `${dp.cartes} carte(s) dont ${dp.reactivees} réactivée(s), ${dp.dependances} dépendance(s)`
      : 'aucune');
  (dp.avertissements || []).forEach(a => { h += `<br><span class="refu-pub-ko">${_refuE(a)}</span>`; });
  if ((dp.a_completer || []).length) {
    h += `<br><span class="refu-pub-ko">Publication figée à compléter (1.8) : `
      + `${dp.a_completer.map(_refuE).join(' ; ')}</span> `
      + `<button class="btn-sm" type="button" onclick="refuCompleterPublication()">`
      + `Compléter la publication (1.8)</button>`;
  }
  return h;
}

async function refuCompleterPublication() {
  if (!REFU.sel) return;
  const url = '/api/referentiels/' + encodeURIComponent(REFU.sel.slice(2)) + '/publication-1-8';
  try {
    const ap = await (await fetch(url)).json();
    if (ap.error) throw new Error(ap.error);
    if (!ap.applicable || !(ap.changements || []).length) { alert(ap.texte); return; }
    if (!confirm(ap.texte + '\n\nCompléter la publication figée de ce référentiel ?')) return;
    const r = await fetch(url + '/completer', { method: 'POST' });
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || 'Erreur');
    alert(d.texte + '\n\nLe prochain paquet porte ces données (tuile Publication).');
    refuVerifierPublication();
  } catch (e) {
    alert('Échec : ' + (e.message || e));
  }
}
window.refuCompleterPublication = refuCompleterPublication;
window.refuChargerModeles = refuChargerModeles;
window.refuApercuModele = refuApercuModele;

function _refuRendreDetailExterne() {
  const ext = document.getElementById('refu-ext');
  if (!ext) return;
  if (REFU.creation) {                                          // v0.54.0 (RI10)
    ext.style.display = '';
    ext.innerHTML = refuApercuCreationHtml(REFU.creation);
    const empty = document.getElementById('atl-ref-empty');
    if (empty) empty.style.display = 'none';
    const det = document.getElementById('atl-ref-detail');
    if (det) det.style.display = 'none';
    return;
  }
  if (REFU.apercu && _refuRendreApercu(ext)) return;          // v0.51.6
  if (!REFU.sel || REFU.sel[0] === 'I') { ext.style.display = 'none'; return; }
  const [k, id] = [REFU.sel.slice(0, 1), REFU.sel.slice(2)];
  ext.style.display = '';
  if (k === 'E') {
    const r = RPE.liste.find(x => x.id === id);
    if (r) RPE.ouverts.add(id);
    ext.innerHTML = r ? `<div class="rxa-aide">Référentiel externe : séquences → parties → objectifs
      (connaissance, capacités ; critères F/A/E) ; documents par séquence, par partie, annuels.
      Une séquence commencée ne se modifie plus (libellés et ajout de documents seulement).</div>
      <div style="margin:4px 0 8px;font-size:12px"><a class="btn-sm" target="_blank" rel="noopener"
        href="/api/v2/referentiel/${encodeURIComponent(id)}/vue-ensemble/rendu-pdf"
        title="Par domaine : séquences, parties (semaines : 3 séances par semaine, 4 en 6e), objectifs et séances">
        📋 Vue d'ensemble (PDF)</a></div>
      ${_rpeRef(r)}` : '';
  }
  const empty = document.getElementById('atl-ref-empty');
  if (empty) empty.style.display = 'none';
}

// v0.52.1 — Gabarit de documents proposé à la création, selon le niveau
// (N09 → « sixieme », N10 à N12 → « cycle4 ») ; un choix manuel est gardé
// tant que le niveau ne change pas.
function refuGabaritParDefaut(niveau) {
  return niveau === 'N09' ? 'sixieme' : 'cycle4';
}

// v0.52.4 (M1) — Le gabarit est le MODÈLE du référentiel, indépendant du
// niveau, avec sa description : documents produits, séries proposées, règles
// de complétude. v0.54.0 (RI10) — proposé pour tout référentiel INTERNE,
// principal ou de mises en route (un référentiel de mises en route au modèle
// « Fiches » publie ses documents par partie) ; pas pour un externe.
function refuModeleProposable(source, type) {
  return source === 'interne';
}

// v0.54.0 (RI10) — Référentiel de mises en route au modèle « Fiches » : ses
// documents et sa règle de complétude (même texte que le serveur, MODELE_MER).
const REFU_MODELE_MER = {
  resume: "Les séquences de mise en route (Mnn) de l'atelier : une partie = un bloc de "
    + 'séances placé librement dans la progression de mise en route.',
  documents: 'par partie : fiche de cours, exercices de séance (2, 3 ou 4 par A4), test court '
    + 'sur 10, activités complémentaires, dossier enseignant',
  series: 'MR (un exercice par séance) ; AC ; tests courts (module Évaluations)',
  completude: 'par partie : la fiche de cours, au moins un exercice de séance par objectif '
    + '(contrôle MR6)',
};

function refuDescriptionModele(m) {
  if (!m) return '';
  const l = (titre, v) => v ? `<p><strong>${titre} :</strong> ${_refuE(v)}</p>` : '';
  return `${m.resume ? `<p>${_refuE(m.resume)}</p>` : ''}`
    + l('Documents', m.documents) + l('Séries', m.series) + l('Pour valider', m.completude);
}

// v0.59.0 (D4) — Années proposées à la création d'un référentiel interne :
// l'année scolaire en cours (bascule en août) et la suivante ; v0.61.2 (H1) :
// et la suivante encore (« 3e — 2028-2029 — Principal » créé en décembre 2026).
function refuAnneesProposees(maintenant) {
  const d = maintenant || new Date();
  const y = d.getMonth() >= 7 ? d.getFullYear() : d.getFullYear() - 1;
  return [`${y}-${y + 1}`, `${y + 1}-${y + 2}`, `${y + 2}-${y + 3}`];
}

function refuRemplirAnnees() {
  const sel = document.getElementById('refu-c-annee');
  if (!sel || sel.options.length) return;
  refuAnneesProposees().forEach((a, i) => {
    const o = document.createElement('option');
    o.value = a; o.textContent = a + (i === 0 ? ' (en cours)' : '');
    sel.appendChild(o);
  });
}

// L'option « cartes d'automatisme » n'a de sens qu'au modèle Fiches, pour un
// référentiel interne principal ; l'année ne se choisit que pour un interne
// (l'externe garde l'année active).
function refuOptionCartesProposable(source, type, gabarit) {
  return source === 'interne' && type === 'principal' && gabarit === 'sixieme';
}

function refuMajChoixModele() {
  const bloc = document.getElementById('refu-c-modele-bloc');
  const sel = document.getElementById('refu-c-gabarit');
  if (!bloc || !sel) return;
  const source = (document.getElementById('refu-c-source') || {}).value || 'interne';
  const type = (document.getElementById('atl-ref-type') || {}).value || 'principal';
  const visible = refuModeleProposable(source, type);
  bloc.style.display = visible ? '' : 'none';
  refuRemplirAnnees();
  const blocA = document.getElementById('refu-c-annee-bloc');
  if (blocA) blocA.style.display = source === 'interne' ? '' : 'none';
  // v0.60.1 (D18b) — mode de mise en route : référentiel principal seulement.
  const blocM = document.getElementById('refu-c-mer-bloc');
  if (blocM) blocM.style.display = type === 'principal' ? '' : 'none';
  // v0.62.3 (MU1) — plus de case « cartes » à part : c'est le mode « cartes d'automatisme ».
  const blocC = document.getElementById('refu-c-cartes-bloc');
  if (blocC) blocC.style.display = 'none';
  const desc = document.getElementById('refu-c-modele-desc');
  if (desc) {
    let m = (typeof atlModele === 'function') ? atlModele(sel.value) : null;
    if (type === 'mer') {
      m = sel.value === 'sixieme' ? REFU_MODELE_MER
        : { resume: 'Au modèle « Notions et méthodes », les mises en route sont les cartes '
            + "d'automatisme (Leitner) : un référentiel de mises en route interne n'y a pas de "
            + 'documents. Choisissez « Fiches de cours par objectif » pour la 6e.' };
    }
    desc.innerHTML = visible ? refuDescriptionModele(m) : '';
  }
}

// v0.54.0 (RI10) — Aperçu avant création d'un référentiel interne : type,
// modèle, état de départ et contenu (séquences, parties, objectifs,
// documents, préparation), puis « Confirmer la création ».
function refuApercuCreationHtml(a) {
  if (!a) return '';
  const n = x => String(+x || 0).replace('.', ',');
  const docs = (a.documents || []).map(d => _refuE(d.libelle)).join(', ') || 'aucun';
  const seqs = (a.sequences || []).map(s => `<li><strong>${_refuE(s.code)}</strong> ${_refuE(s.nom)}
      <span class="rx-petit">${s.parties} partie(s), ${s.objectifs} objectif(s)${s.validee ? ' — validée' : ''}</span></li>`).join('');
  const alertes = [];
  if (!a.nb_sequences) {
    alertes.push(a.type_ref === 'mer'
      ? "Aucune séquence de mise en route (Mnn) dans l'atelier de ce niveau : importez d'abord les lots."
      : "Aucune séquence dans l'atelier de ce niveau.");
  }
  if (a.type_ref === 'mer' && a.gabarit !== 'sixieme') {
    alertes.push('Au modèle « Notions et méthodes », ce référentiel de mises en route n\'aura aucun document.');
  }
  return `<div class="card refu-apercu" id="refu-apercu-creation">
    <div class="rpe-ref-tete"><strong>Avant de créer : ${_refuE(a.libelle_type)}</strong>
      <span class="rx-petit">modèle « ${_refuE(a.libelle_modele)} »</span></div>
    <p>Le référentiel sera créé à l'état <strong>en cours</strong>. Son contenu vient de l'atelier du
      niveau ; il est figé au verrouillage.</p>
    <p><strong>${a.nb_sequences}</strong> séquence(s), <strong>${a.nb_parties}</strong> partie(s),
      <strong>${a.nb_objectifs}</strong> objectif(s)${a.nb_objectifs_cours ? ` (+ ${a.nb_objectifs_cours} « Connaître le cours »)` : ''},
      ${n(a.nb_seances)} séance(s) prévue(s).</p>
    <p><strong>Documents :</strong> ${docs}.</p>
    ${a.annee ? `<p><strong>Année :</strong> ${_refuE(a.annee)}.</p>` : ''}
    ${a.cartes_automatisme ? `<p><strong>Cartes d'automatisme :</strong> ${a.nb_cartes} rattachée(s) aux
      objectifs, dont ${a.cartes_non_valides} non validée(s) (comptées dans la validation).</p>` : ''}
    ${a.nb_encarts ? `<p><strong>Encarts du livret :</strong> ${a.nb_encarts}, dont
      ${a.encarts_non_valides} non validé(s) (comptés dans la validation).</p>` : ''}
    <p><strong>Préparation :</strong> ${a.nb_sequences_validees} / ${a.nb_sequences} séquence(s) validée(s) ;
      ${a.atomes_non_valides} atome(s) non validé(s) sur ${a.atomes_total} ;
      ${a.evaluations_non_valides} évaluation(s) ou test(s) court(s) non validé(s) sur ${a.nb_evaluations}.</p>
    ${alertes.map(x => `<p class="refu-pub-ko">${_refuE(x)}</p>`).join('')}
    <details><summary>Séquences</summary><ul>${seqs}</ul></details>
    <div class="rx-ajout"><button class="btn-prim" onclick="refuCreer(true)">Confirmer la création</button>
      <button class="btn-sm" onclick="refuAnnulerCreation()">Annuler</button></div>
  </div>`;
}

async function refuApercuCreation(niveau, type, gabarit, annee, cartes) {
  const q = `niveau=${encodeURIComponent(niveau)}&type_ref=${encodeURIComponent(type)}`
    + (gabarit ? `&gabarit=${encodeURIComponent(gabarit)}` : '')
    + (cartes ? '&cartes=1' : '');
  const r = await fetch('/api/referentiels/apercu-creation?' + q);
  const d = await r.json();
  if (!r.ok) throw new Error(d.error || 'Erreur');
  REFU.creation = Object.assign({}, d.apercu, annee ? { annee } : {});   // v0.59.0
  REFU.apercu = null;
  _refuRendreDetailExterne();
}

function refuAnnulerCreation() {
  if (!REFU.creation) return;
  REFU.creation = null;
  _refuRendreDetailExterne();
  if (typeof atelRefRendreDetail === 'function' && REFU.sel && REFU.sel[0] === 'I') atelRefRendreDetail();
}
if (typeof window !== 'undefined') window.refuAnnulerCreation = refuAnnulerCreation;

function _refuBadgeModele(i) {
  if (i.source !== 'interne') return '';                       // v0.54.0 : MER interne aussi
  const lib = (typeof atlLibelleModele === 'function') ? atlLibelleModele(i.modele)
    : (i.modele === 'sixieme' ? 'Fiches de cours par objectif' : 'Notions et méthodes');
  return `<span class="refu-modele-badge${i.modele === 'sixieme' ? ' refu-modele-badge--fiches' : ''}"
    title="Modèle du référentiel">${_refuE(lib)}${i.cartes && i.modele === 'sixieme'
      ? ' + cartes' : ''}</span>`;
}

function refuPreremplirGabarit() {
  const sel = document.getElementById('refu-c-gabarit');
  const niveau = (typeof ATL_FILTRE_NIVEAU !== 'undefined' && ATL_FILTRE_NIVEAU) || '';
  if (!sel || sel.dataset.niveau === niveau) return;
  sel.dataset.niveau = niveau;
  sel.dataset.manuel = '';
  sel.value = refuGabaritParDefaut(niveau);
}

// v0.60.1 (D18b) — Mode de mise en route choisi à la création (principal).
// v0.62.3 (MU1) — trois modes exclusifs, plus de référentiel de MER à choisir ;
// « cartes d'automatisme » pose l'option cartes au modèle Fiches.
function refuMajChoixMer() {
  const sel = document.getElementById('refu-c-mer-ref');
  if (sel) sel.style.display = 'none';
}

function refuChoixMer(type) {
  if (type !== 'principal') return {};
  const mode = (document.getElementById('refu-c-mer-mode') || {}).value || '';
  if (!mode) return {};
  return { mise_en_route: refuModeNormalise(mode) };
}

async function refuCreer(confirme) {
  const source = document.getElementById('refu-c-source').value;
  refuPreremplirGabarit();
  const selG = document.getElementById('refu-c-gabarit');
  const type = document.getElementById('atl-ref-type').value;
  // v0.52.4 — modèle envoyé seulement s'il est proposé (interne) ; sinon le
  // serveur applique la valeur par défaut du niveau.
  const gabarit = (selG && refuModeleProposable(source, type)) ? selG.value : undefined;
  // v0.59.0 (D4) — année choisie (interne) et option « cartes d'automatisme ».
  refuRemplirAnnees();
  const selA = document.getElementById('refu-c-annee');
  const annee = (source === 'interne' && selA && selA.value) ? selA.value : undefined;
  // v0.62.3 (MU1) — l'option cartes suit le mode « cartes d'automatisme » (modèle Fiches).
  const cartes = !!(refuChoixMer(type).mise_en_route === 'cartes'
                    && refuOptionCartesProposable(source, type, gabarit));
  const desc = document.getElementById('refu-c-desc');
  const st = document.getElementById('refu-status');
  const niveau = (typeof ATL_FILTRE_NIVEAU !== 'undefined' && ATL_FILTRE_NIVEAU) || '';
  if (!niveau) { if (st) st.textContent = 'Choisissez d\'abord un niveau.'; return; }
  try {
    // v0.54.0 (RI10) — interne : aperçu du contenu d'abord, création après
    // « Confirmer la création ».
    if (source === 'interne' && confirme !== true) {
      await refuApercuCreation(niveau, type, gabarit, annee, cartes);
      if (st) st.textContent = 'Vérifiez le contenu, puis confirmez la création.';
      return;
    }
    REFU.creation = null;
    if (source === 'interne') {
      const r = await fetch('/api/referentiels/coquille', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        // v0.59.0 (D4) — année choisie et option « cartes d'automatisme » ;
        // v0.60.1 (D18b) — mode de mise en route (principal).
        body: JSON.stringify(Object.assign({ niveau, description: desc.value, type_ref: type, gabarit },
          refuChoixMer(type), { annee, cartes_automatisme: cartes })) });
      const d = await r.json();
      if (!r.ok) throw new Error(d.error || 'Erreur');
      await atelRefRechargerListe();
      REFU.sel = 'I:' + ((d.ref && d.ref.id) || d.id);
    } else {
      const modele = (document.getElementById('refu-c-modele') || {}).value || '';
      const r = await _rpeApi(_RPE_API, { method: 'POST', body: JSON.stringify(Object.assign({
        niveau, annee: _rpeAnnee(), description: desc.value, type_ref: type, modele, gabarit },
        refuChoixMer(type))) });                                      // v0.60.1 (D18b)
      await rpeCharger();
      await refuChargerModeles();
      REFU.sel = 'E:' + r.id;
    }
    desc.value = '';
    if (st) st.textContent = 'Référentiel créé.';
    if (typeof atlChargerGabarits === 'function') await atlChargerGabarits();   // v0.52.4
    refuChoisir(REFU.sel);
  } catch (e) { if (st) st.textContent = e.message; }
}

// L'écran interne historique rafraîchit sa liste via atelRefRendreSidebar()
// (après création, suppression, changement d'état…) : dans l'onglet unique,
// c'est la liste commune qui est rendue.
atelRefRendreSidebar = function () { refuRendre(); };   // eslint-disable-line no-global-assign

// Ouverture de l'onglet : atelRefInit (chargement des internes) puis la vue
// unifiée.
(function () {
  const initInterne = window.atelRefInit;
  if (typeof initInterne !== 'function') return;
  window.atelRefInit = async function () {
    await initInterne();
    await refuInit();
  };
})();
