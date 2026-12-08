// tests_js/v0_62_4_masquage_archives.test.js — v0.62.4 : « Masquer ce qui est archivé »
//
// Demande de Laurent (8 décembre) : une préférence pour masquer tout ce qui est archivé
// dans les ateliers. Le filtre est côté serveur ; ici :
//  - préférence décochée : aucun indicateur (rien ne change tant qu'elle n'est pas cochée) ;
//  - cochée : indicateur discret « Éléments archivés masqués · Afficher », pour ne pas
//    croire qu'ils ont disparu ; bascule de session « … affichés (session) · Masquer » ;
//  - la case vit dans Préférences › Ateliers d'édition › Éléments archivés, l'indicateur
//    dans la barre des ateliers (visible dans tous les ateliers, Recherche et rendu par lot) ;
//  - changer la préférence vide le cache des séquences du sélecteur (sinon les Xnn
//    resteraient proposées jusqu'au rechargement de la page).

import { describe, it, expect, beforeAll, beforeEach, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const STATIC = join(__dirname, '..', 'static');
const CODE = readFileSync(join(STATIC, 'masquage_archives.js'), 'utf-8');
const APP = readFileSync(join(STATIC, 'app.js'), 'utf-8');
const HTML = readFileSync(join(__dirname, '..', 'templates', 'index.html'), 'utf-8');
let P;

beforeAll(() => {
  // Script classique : on expose ses fonctions de haut niveau sur window pour le test.
  new Function(CODE + `
    window.masquageArchivesRendre = masquageArchivesRendre;
    window.masquageArchivesCharger = masquageArchivesCharger;
    window.masquageArchivesPreference = masquageArchivesPreference;
    window.masquageArchivesSession = masquageArchivesSession;`)();
  P = window.MasquageArchivesPur;
});

describe('indicateur (logique pure)', () => {
  it('préférence décochée : pas d’indicateur, rien ne change', () => {
    expect(P.indicateur({ preference: false, affiche_session: false }).visible).toBe(false);
    expect(P.indicateur(null).visible).toBe(false);
    expect(P.infobulle({ preference: false })).toBe('');
  });
  it('préférence cochée : « masqués » avec un lien pour les afficher le temps de la session', () => {
    const i = P.indicateur({ preference: true, affiche_session: false, actif: true });
    expect(i).toMatchObject({ visible: true, texte: 'Éléments archivés masqués', lien: 'Afficher',
                              action: { affiche_session: true } });
  });
  it('bascule de session ouverte : « affichés (session) » et un lien pour remasquer', () => {
    const i = P.indicateur({ preference: true, affiche_session: true, actif: false });
    expect(i).toMatchObject({ visible: true, lien: 'Masquer', action: { affiche_session: false } });
    expect(i.texte).toMatch(/session/);
  });
});

describe('rendu dans la page', () => {
  beforeEach(() => {
    document.body.innerHTML = `<input type="checkbox" id="pref-masquer-archives">
      <span id="atl-archives-indicateur" style="display:none"></span>`;
  });
  it('charge l’état du serveur, coche la case et affiche l’indicateur', async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true,
      json: async () => ({ preference: true, affiche_session: false, actif: true }) }));
    await window.masquageArchivesCharger();
    expect(document.getElementById('pref-masquer-archives').checked).toBe(true);
    const z = document.getElementById('atl-archives-indicateur');
    expect(z.style.display).toBe('');
    expect(z.textContent).toMatch(/Éléments archivés masqués · Afficher/);
    expect(z.innerHTML).toMatch(/masquageArchivesSession\(true\)/);
  });
  it('décocher la case envoie la préférence au serveur et cache l’indicateur', async () => {
    const appels = [];
    globalThis.fetch = vi.fn(async (url, opts) => {
      appels.push([url, opts && opts.method, opts && opts.body]);
      return { ok: true, json: async () => ({ preference: false, affiche_session: false, actif: false }) };
    });
    await window.masquageArchivesPreference(false);
    expect(appels[0]).toEqual(['/api/masquage-archives', 'PUT', '{"preference":false}']);
    expect(document.getElementById('atl-archives-indicateur').style.display).toBe('none');
  });
});

describe('câblage', () => {
  it('la case est dans Préférences › Ateliers d’édition › Éléments archivés, décochée par défaut', () => {
    const i = HTML.indexOf("Ateliers d'édition</div>");
    const j = HTML.indexOf('id="pref-masquer-archives"');
    expect(i).toBeGreaterThan(0);
    expect(j).toBeGreaterThan(i);
    expect(HTML.slice(i, j)).toMatch(/Éléments archivés/);
    const debut = HTML.lastIndexOf('<input', j);
    const balise = HTML.slice(debut, HTML.indexOf('>', j) + 1).replace(/onchange="[^"]*"/, '');
    expect(balise).not.toMatch(/checked/);
    expect(HTML).toMatch(/Masquer ce qui est archivé/);
  });
  it('l’indicateur est dans la barre des ateliers et le script est chargé', () => {
    expect(HTML).toMatch(/id="atl-archives-indicateur"/);
    expect(HTML).toMatch(/<script src="\/static\/masquage_archives.js"><\/script>/);
  });
  it('les Préférences et l’entrée dans les ateliers chargent l’état', () => {
    const n = (APP.match(/masquageArchivesCharger\(\)/g) || []).length;
    expect(n).toBeGreaterThanOrEqual(2);
  });
  it('le cache des séquences du sélecteur se vide (sinon les Xnn resteraient proposées)', () => {
    expect(APP).toMatch(/function atelViderCacheSequences\(\)/);
    expect(CODE).toMatch(/atelViderCacheSequences\(\)/);
  });
});
