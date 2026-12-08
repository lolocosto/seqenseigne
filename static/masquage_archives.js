// static/masquage_archives.js — v0.62.4 : préférence « Masquer ce qui est archivé ».
//
// Le filtre vit côté serveur (services/masquage_archives.py : un seul after_request sur
// les routes de liste des ateliers, de la Recherche et du rendu par lot). Ici :
//   - la case des Préférences (Système › Préférences › Ateliers d'édition › Éléments
//     archivés, #pref-masquer-archives), désactivée par défaut ;
//   - l'indicateur discret de la barre des ateliers (#atl-archives-indicateur) :
//     « Éléments archivés masqués · Afficher » (bascule le temps de la session, jusqu'au
//     prochain démarrage de l'appli) ou « Éléments archivés affichés (session) · Masquer » ;
//   - après un changement : caches des sélecteurs vidés, sélecteurs et atelier visible
//     rechargés (en passant par la garde des modifications non enregistrées).
//
// MasquageArchivesPur (logique pure, testée sous Vitest) : texte de l'indicateur.

(function (root) {
  'use strict';

  const MasquageArchivesPur = {
    /** {visible, texte, lien, action} de l'indicateur selon l'état du serveur. */
    indicateur(etat) {
      const e = etat || {};
      if (!e.preference) return { visible: false, texte: '', lien: '', action: null };
      if (e.affiche_session) {
        return { visible: true, texte: 'Éléments archivés affichés (session)',
                 lien: 'Masquer', action: { affiche_session: false } };
      }
      return { visible: true, texte: 'Éléments archivés masqués',
               lien: 'Afficher', action: { affiche_session: true } };
    },
    /** Infobulle de l'indicateur. */
    infobulle(etat) {
      const e = etat || {};
      if (!e.preference) return '';
      return e.affiche_session
        ? 'Les séquences d’archive (Xnn), leurs atomes et les référentiels annulés '
          + 'sont affichés jusqu’au prochain démarrage de l’appli.'
        : 'Les séquences d’archive (Xnn), leurs atomes et les référentiels annulés '
          + 'sont masqués des listes (préférence). « Afficher » les montre le temps de la session.';
    },
  };
  root.MasquageArchivesPur = MasquageArchivesPur;
})(typeof window !== 'undefined' ? window : globalThis);

let MASQUAGE_ARCHIVES_ETAT = null;

function _masquageArchivesEsc(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

// Rend la case des Préférences et l'indicateur de la barre des ateliers.
function masquageArchivesRendre() {
  const etat = MASQUAGE_ARCHIVES_ETAT || {};
  const cb = document.getElementById('pref-masquer-archives');
  if (cb) cb.checked = !!etat.preference;
  const zone = document.getElementById('atl-archives-indicateur');
  if (!zone) return;
  const ind = window.MasquageArchivesPur.indicateur(etat);
  if (!ind.visible) { zone.style.display = 'none'; zone.innerHTML = ''; return; }
  zone.style.display = '';
  zone.title = window.MasquageArchivesPur.infobulle(etat);
  const val = ind.action && ind.action.affiche_session ? 'true' : 'false';
  zone.innerHTML = `${_masquageArchivesEsc(ind.texte)} · `
    + `<a href="#" onclick="masquageArchivesSession(${val});return false">`
    + `${_masquageArchivesEsc(ind.lien)}</a>`;
}

async function masquageArchivesCharger() {
  try {
    const r = await fetch('/api/masquage-archives');
    if (r.ok) MASQUAGE_ARCHIVES_ETAT = await r.json();
  } catch (e) { /* hors ligne : rien à afficher */ }
  masquageArchivesRendre();
}

async function _masquageArchivesDefinir(payload) {
  const r = await fetch('/api/masquage-archives', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!r.ok) throw new Error('HTTP ' + r.status);
  MASQUAGE_ARCHIVES_ETAT = await r.json();
  masquageArchivesRendre();
  masquageArchivesRafraichirAteliers();
}

// Recharge les sélecteurs de séquence et l'atelier visible (listes filtrées par le serveur).
function masquageArchivesRafraichirAteliers() {
  const recharger = () => {
    if (typeof atelViderCacheSequences === 'function') atelViderCacheSequences();
    if (typeof atelRenderSelecteursPortee !== 'function') return;
    atelRenderSelecteursPortee();         // portée Séquence : recharge aussi les listes
    if (typeof ATL_PORTEE_ACTIVE !== 'undefined' && ATL_PORTEE_ACTIVE !== 'sequence'
        && typeof atelAppliquerSelectionsPortee === 'function') {
      atelAppliquerSelectionsPortee();
    }
  };
  if (typeof atelGardeAvantTransition === 'function') atelGardeAvantTransition(recharger);
  else recharger();
}

// Case des Préférences.
async function masquageArchivesPreference(coche) {
  try {
    await _masquageArchivesDefinir({ preference: !!coche });
  } catch (e) {
    const cb = document.getElementById('pref-masquer-archives');
    if (cb) cb.checked = !coche;
    alert('Préférence non enregistrée : ' + e.message);
  }
}

// Lien de l'indicateur : afficher / masquer le temps de la session.
async function masquageArchivesSession(afficher) {
  try {
    await _masquageArchivesDefinir({ affiche_session: !!afficher });
  } catch (e) {
    alert('Bascule impossible : ' + e.message);
  }
}
