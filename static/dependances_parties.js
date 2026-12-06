// ============================================================================
// static/dependances_parties.js — v0.62.0
// Atelier Référentiel › onglet « Dépendances » : dépendances entre parties d'un
// même niveau (« la partie A4-P1 suppose la partie A1-P1 : A4-12 → A1-04 »).
// Liste, ajout, retrait. Données de niveau (communes aux référentiels internes
// du niveau qui lisent l'atelier), saisies quel que soit l'état du référentiel ;
// un référentiel figé déjà publié les reçoit par « Compléter la publication
// (1.8) ». Côté classe : avertissement seulement, jamais de blocage.
// Routes : GET/POST /api/referentiels/<id>/dependances,
//          DELETE /api/dependances-parties/<id>.
// Service : services/dependances_parties.py (décisions DP1 à DP5).
// ============================================================================

let DEP_DONNEES = null;

function _depE(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// Libellé d'une partie : « A1-P1 — libellé de la partie ».
function depLibellePartie(p) {
  return p.code + (p.libelle ? ' — ' + p.libelle : '');
}

function depOptionsParties(parties, selection) {
  return '<option value="">— partie —</option>' + (parties || []).map(p =>
    `<option value="${_depE(p.id)}"${p.id === selection ? ' selected' : ''}>`
    + `${_depE(depLibellePartie(p))}</option>`).join('');
}

// Objectifs d'une partie (facultatif : « — »), code affiché « A1-03 ».
function depOptionsObjectifs(partie) {
  if (!partie) return '<option value="">—</option>';
  return '<option value="">— (toute la partie)</option>' + (partie.objectifs || []).map(o =>
    `<option value="${_depE(o.code)}">${_depE(partie.sequence + '-' + o.code)}`
    + `${o.nom ? ' ' + _depE(o.nom.slice(0, 60)) : ''}</option>`).join('');
}

// Une ligne de la liste : « A4-P1 suppose A1-P1 (A4-12 → A1-04) — commentaire ».
function depLigneHtml(d) {
  const objs = (d.objectif_code || d.objectif_requis_code)
    ? ` <span class="dep-objs">(${_depE(d.objectif_code || '—')} → `
      + `${_depE(d.objectif_requis_code || '—')})</span>` : '';
  return `<tr data-id="${d.id}"><td><b>${_depE(d.partie)}</b></td><td>suppose</td>`
    + `<td><b>${_depE(d.requiert)}</b>${objs}</td>`
    + `<td class="dep-com">${_depE(d.commentaire || '')}</td>`
    + `<td><button class="btn-sm" type="button" title="Retirer cette dépendance"`
    + ` onclick="depRetirer(${d.id})">✕</button></td></tr>`;
}

function depRendreHtml(data) {
  if (!data) return '';
  if (!data.disponible) {
    return `<div class="atl-cadre" style="padding:16px;color:var(--text-muted)">`
      + `${_depE(data.message || 'Dépendances indisponibles pour ce référentiel.')}</div>`;
  }
  const deps = data.dependances || [];
  const fige = data.fige
    ? `<p class="dep-note">Référentiel figé : s'il est déjà publié, sa publication reçoit ces `
      + `dépendances par « Compléter la publication (1.8) » (onglet Référentiel › Format d'échange › Vérifier) ou `
      + `<code>outils\\completer_publication_1_8.py</code>.</p>` : '';
  const liste = deps.length
    ? `<table class="dep-table"><tbody>${deps.map(depLigneHtml).join('')}</tbody></table>`
    : '<p class="dep-vide">Aucune dépendance saisie pour ce niveau.</p>';
  const parties = data.parties || [];
  return `<div class="atl-cadre">
      <div class="atl-cadre-titre">Dépendances entre parties du niveau ${_depE(data.referentiel.niveau)}
        (${deps.length})</div>
      <p class="dep-note">Le référentiel n'impose aucun ordre : une dépendance dit seulement qu'une
        partie en suppose une autre. Communes aux référentiels internes du niveau ; côté classe,
        un avertissement si la progression ne la respecte pas.</p>
      ${fige}${liste}
    </div>
    <div class="atl-cadre atl-cadre--compact">
      <div class="atl-cadre-titre">Ajouter une dépendance</div>
      <div class="dep-form">
        <label>La partie <select id="dep-partie" onchange="depMajObjectifs('partie')">
          ${depOptionsParties(parties)}</select></label>
        <label>objectif <select id="dep-objectif">${depOptionsObjectifs(null)}</select></label>
        <label>suppose la partie <select id="dep-requise" onchange="depMajObjectifs('requise')">
          ${depOptionsParties(parties)}</select></label>
        <label>objectif <select id="dep-objectif-requis">${depOptionsObjectifs(null)}</select></label>
        <label>commentaire <input id="dep-commentaire" type="text" maxlength="500"
          placeholder="raison (facultatif)"></label>
        <button class="btn-prim" type="button" onclick="depAjouter()">Ajouter</button>
        <span id="dep-status" role="status" aria-live="polite"></span>
      </div>
    </div>`;
}

function _depPartie(id) {
  return ((DEP_DONNEES && DEP_DONNEES.parties) || []).find(p => p.id === id) || null;
}

function depMajObjectifs(cote) {
  const sel = document.getElementById(cote === 'partie' ? 'dep-partie' : 'dep-requise');
  const cible = document.getElementById(cote === 'partie' ? 'dep-objectif' : 'dep-objectif-requis');
  if (sel && cible) cible.innerHTML = depOptionsObjectifs(_depPartie(sel.value));
}

async function depChargerEtRendre() {
  const cont = document.getElementById('atl-ref-panneau-dependances');
  if (!cont || typeof ATL_REF_SELECTION === 'undefined' || !ATL_REF_SELECTION) return;
  cont.innerHTML = '<div class="atl-cadre" style="padding:16px;color:var(--text-muted)">'
    + 'Chargement des dépendances…</div>';
  try {
    DEP_DONNEES = await api(`/api/referentiels/${encodeURIComponent(ATL_REF_SELECTION.id)}/dependances`);
    if (DEP_DONNEES.error) throw new Error(DEP_DONNEES.error);
    cont.innerHTML = depRendreHtml(DEP_DONNEES);
  } catch (e) {
    cont.innerHTML = `<div class="atl-cadre" style="padding:16px;color:#8b1a1a">`
      + `Échec du chargement : ${_depE(e.message || e)}</div>`;
  }
}

async function depAjouter() {
  const v = id => (document.getElementById(id) || {}).value || '';
  const st = document.getElementById('dep-status');
  const corps = { partie_id: v('dep-partie'), requise_id: v('dep-requise'),
    objectif: v('dep-objectif'), objectif_requis: v('dep-objectif-requis'),
    commentaire: v('dep-commentaire') };
  if (!corps.partie_id || !corps.requise_id) {
    if (st) st.textContent = 'Choisir les deux parties.';
    return;
  }
  const r = await fetch(`/api/referentiels/${encodeURIComponent(ATL_REF_SELECTION.id)}/dependances`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corps) });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) {
    if (st) st.textContent = '✗ ' + (d.error || 'Erreur');
    return;
  }
  await depChargerEtRendre();
}

async function depRetirer(id) {
  if (!confirm('Retirer cette dépendance ?')) return;
  const r = await fetch(`/api/dependances-parties/${id}`, { method: 'DELETE' });
  if (!r.ok) {
    const d = await r.json().catch(() => ({}));
    alert('Échec : ' + (d.error || r.status));
    return;
  }
  await depChargerEtRendre();
}

window.depChargerEtRendre = depChargerEtRendre;
window.depAjouter = depAjouter;
window.depRetirer = depRetirer;
window.depMajObjectifs = depMajObjectifs;
