// tests_js/v0_61_0_atelier_encarts.test.js — v0.61.0
//
// Demande de Laurent (19 novembre 2026, 16 h 03), doc/redemarrage_v0_61_0.md :
// « Créer un atelier pour les encarts (à considérer comme des atomes) selon les
// mêmes règles que les autres ateliers d'atomes […] positionner l'encart dans le
// livret […] après tel élément. Ceci permettra d'enlever la ligne "encarts du
// livret" de l'atelier d'assemblage de séquence. »
//
//   1. l'atelier réutilise AtelierEditeur (aucune copie du code commun) : liste,
//      filtres (partie, objectif, type, état), multisélection et validation groupée,
//      avertissements de validation (élément d'ancrage absent du livret) ;
//   2. le formulaire choisit la place « après tel élément » parmi les éléments de
//      l'objectif (numéros du livret), chargés avant l'instantané « non modifié » ;
//   3. la ligne « Encarts du livret » a quitté l'assemblage ; l'atelier est inscrit
//      partout où les autres ateliers d'atomes le sont ;
//   4. « Documents à publier » dit quelle version du PDF est montrée (compilée le…,
//      figée le…), donne les deux pour un référentiel verrouillé et y permet « Tester ».

import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const lire = rel => readFileSync(join(__dirname, '..', rel), 'utf-8');
function charger(rel) { new Function(lire(join('static', rel)))(); }   // eslint-disable-line no-new-func
const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { 'Content-Type': 'application/json' } });

const champs = ['type', 'largeur', 'titre', 'partie', 'objectif', 'ancre', 'texte', 'solution', 'source'];
const HTML = `<aside><select id="atl-encart-f-partie"></select><select id="atl-encart-f-objectif"></select>
  <select id="atl-encart-f-type"></select><div id="atl-encart-list"></div></aside>
  <span id="atl-encart-toolbar-title"></span><span id="atl-encart-badge-modifie"></span>
  <span id="atl-encart-etat-badge"></span><button id="atl-encart-btn-valider"></button>
  <button id="atl-encart-btn-suppr"></button><button id="atl-encart-btn-save"></button>
  <div id="atl-encart-tabs"></div><button id="atl-encart-tab-btn-edition"></button>
  <button id="atl-encart-tab-btn-rendu"></button><div id="atl-encart-empty"></div>
  <div id="atl-encart-form" style="display:none"><div id="atl-encart-info"></div>
    ${champs.map(c => (['titre'].includes(c) ? `<input id="atl-encart-${c}">`
      : ['texte', 'solution', 'source'].includes(c) ? `<textarea id="atl-encart-${c}"></textarea>`
        : `<select id="atl-encart-${c}"></select>`)).join('')}
    <div id="atl-encart-ancre-info"></div></div>
  <div id="atl-encart-rendu" style="display:none"><div id="atl-encart-rendu-toolbar"></div>
    <iframe id="atl-encart-pdf-iframe"></iframe><div id="atl-encart-rendu-erreur"></div>
    <div id="atl-encart-rendu-loading"></div><div id="atl-encart-rendu-placeholder"></div></div>`;

const STRUCT = { parties: [
  { numero: 1, partie_id: 'p1', libelle: 'Produits', objectifs: [{ id: 'o2', code: '02', nom: 'Multiplier' },
                                                                 { id: 'o3', code: '03', nom: 'Diviser' }] },
  { numero: 2, partie_id: 'p2', libelle: 'Quotients', objectifs: [{ id: 'o4', code: '04', nom: 'Diviser' }] }],
  types: { savoir: 'Le saviez-vous ?', histoire: 'Point histoire', vraievie: 'Les maths dans la vraie vie', defi: 'Défi' } };
const el = (id, o) => ({ id, titre: 'T' + id, type: 'savoir', etat_code: 'en_cours', niveau: 'N11', sequence: 'A1',
  partie_numero: 1, objectif_id: 'o2', objectif_code: '02', code: 'A1-02', ancre: '', largeur: 'pleine', ...o });
const LISTE = [el('e1'), el('e2', { type: 'defi', objectif_id: 'o3', objectif_code: '03', code: 'A1-03' }),
  el('e3', { objectif_id: '', objectif_code: '', code: 'A1/P2', partie_numero: 2 }),
  el('e4', { etat_code: 'valide' })];
const ANCRES = [{ ancre: 'debut', libelle: "Début de l'objectif (après le bandeau)", genre: 'debut' },
  { ancre: 'ex_f1', libelle: 'Exercice 1 (EN01) — Relier', genre: 'exercice' },
  { ancre: 'ex_f2', libelle: 'Exercice 3 (EN02) — Signe', genre: 'exercice' },
  { ancre: '', libelle: "Fin de l'objectif (par défaut)", genre: 'fin' }];

let A, P, appels, toasts, etatRep;
beforeAll(() => {
  globalThis.window.atelGardeEnregistrer = globalThis.window.atelGardeEnregistrer || (() => {});
  charger('atelier.js');
  charger('atelier_editeur.js');
  charger('atelier_encart.js');
  A = globalThis.window.ATELIER_ENCART;
  P = globalThis.window.EncartPur;
});

function serveur() {
  globalThis.fetch = async (url, init) => {
    const method = (init && init.method) || 'GET';
    appels.push({ url, method, body: init && init.body && JSON.parse(init.body) });
    if (url.startsWith('/api/encarts/structure')) return json(STRUCT);
    if (/\/api\/encarts\?niveau=N11/.test(url) || url.includes('/api/encarts?')) return json(LISTE);
    if (/\/api\/encarts\/e\d\/ancres/.test(url)) return json({ ancres: ANCRES });
    const m = /\/api\/atomes\/encart\/(e\d)\/etat$/.exec(url);
    if (m) return etatRep(m[1]);
    const u = /\/api\/encarts\/(e\d)$/.exec(url);
    if (u && method === 'GET') {
      return json({ ...LISTE.find(x => x.id === u[1]), texte: 'x', solution: '', source: 's',
                    ancre: u[1] === 'e1' ? 'ex_f2' : 'ex_perdu', ancre_trouvee: u[1] === 'e1',
                    ancre_libelle: u[1] === 'e1' ? 'Exercice 3 (EN02) — Signe' : 'élément d\'ancrage absent du livret : placé en fin d\'objectif' });
    }
    if (url === '/api/encarts' && method === 'POST') return json({ ...el('e9'), texte: '' }, 201);
    return json({});
  };
}

beforeEach(() => {
  appels = []; toasts = [];
  document.body.innerHTML = HTML;
  A.itemActif = null; A._snapshotForm = null; A._snapshotInvalide = false; A._listenerInstalle = false;
  A.selectionMulti.clear(); A.ancreSelectionId = null; A._contexteListe = undefined;
  A.filtres = { partie: '', objectif: '', type: '', etat: '' }; A._structures = {}; A._ancres = {};
  A.toast = (m, niveau) => toasts.push({ m, niveau: niveau || 'info' });
  globalThis.window.ATL_FILTRE_NIVEAU = 'N11';
  globalThis.window.ATL_FILTRE_SEQ = 'A1';
  globalThis.window.atelGardeAvantAction = async () => true;
  globalThis.window.prefAutoCompileEstActive = () => false;
  globalThis.confirm = () => true;
  etatRep = () => json({ etat_code: 'valide' });
  serveur();
});

describe('v0.61.0 — 1. atelier d\'atomes : briques communes, filtres, validation groupée', () => {
  it('hérite d\'AtelierEditeur sans recopier la multisélection, le rendu ni la validation', () => {
    expect(Object.getPrototypeOf(A.constructor)).toBe(globalThis.window.AtelierEditeur);
    const src = lire('static/atelier_encart.js');
    expect(src).not.toMatch(/(selectionMulti(AppliquerEtat|Toggle|Plage|OuvrirMenu)|compilerRendu|basculerValidation|verifierCacheEtAfficher)\s*\([^)]*\)\s*\{/);
    expect(A.urlEtat('e1')).toBe('/api/atomes/encart/e1/etat');
    expect(A.urlRenduItem('e1')).toBe('/api/encarts/e1');
  });

  it('filtres partie, objectif (ou encarts de partie), type et état', async () => {
    await A.chargerListe();
    const ids = () => A.filtrerListe(A.liste).map(x => x.id);
    expect(ids()).toEqual(['e1', 'e2', 'e3', 'e4']);
    A.filtrerPartie('2');
    expect(ids()).toEqual(['e3']);
    A.filtrerPartie('');
    A.filtrerObjectif(P.PARTIE);
    expect(ids()).toEqual(['e3']);
    A.filtrerObjectif('o2');
    expect(ids()).toEqual(['e1', 'e4']);
    A.filtrerObjectif('');
    A.filtrerType('defi');
    expect(ids()).toEqual(['e2']);
    A.filtrerType('');
    A.filtrerEtat(null, 'valide');
    expect(ids()).toEqual(['e4']);
    const opts = [...document.querySelectorAll('#atl-encart-f-objectif option')].map(o => o.textContent);
    expect(opts).toEqual(['Tous les objectifs', 'Encarts de partie', 'A1-02 Multiplier', 'A1-03 Diviser', 'A1-04 Diviser']);
  });

  it('toutes séquences : filtres de place désactivés, liste groupée par séquence (rendu commun)', async () => {
    globalThis.window.ATL_FILTRE_SEQ = '';
    await A.chargerListe();
    expect(document.getElementById('atl-encart-f-partie').disabled).toBe(true);
    expect(document.querySelector('#atl-encart-list .atl-list-groupe').textContent).toBe('A1');
    expect(appels.some(a => a.url.startsWith('/api/encarts/structure'))).toBe(false);
  });

  it('création : séquence, partie et objectif des filtres, type du filtre', () => {
    expect(P.payloadCreation('N11', 'A1', { partie: '2', objectif: '', type: 'defi' }))
      .toEqual({ niveau: 'N11', sequence: 'A1', type: 'defi', partie_numero: 2 });
    expect(P.payloadCreation('N11', 'A1', { objectif: P.PARTIE }))
      .toEqual({ niveau: 'N11', sequence: 'A1', type: 'savoir', objectif_id: '' });
    expect(P.payloadCreation('N11', 'A1', { objectif: 'o3' }).objectif_id).toBe('o3');
  });

  it('validation groupée : un PATCH par encart sur la route d\'état commune, avertissements cités', async () => {
    await A.chargerListe();
    etatRep = (id) => (id === 'e2'
      ? json({ etat_code: 'valide', avertissements: ['Encart « Te2 » (A1-03) : élément d\'ancrage absent du livret : placé en fin d\'objectif.'] })
      : id === 'e3' ? json({ error: 'refus', raisons: ['texte vide'] }, 400) : json({ etat_code: 'valide' }));
    ['e1', 'e2', 'e3', 'e4'].forEach(id => A.selectionMultiToggleId(id));
    await A.selectionMultiAppliquerEtat('valide');
    expect(appels.filter(a => a.method === 'PATCH').map(a => a.url)).toEqual([
      '/api/atomes/encart/e1/etat', '/api/atomes/encart/e2/etat', '/api/atomes/encart/e3/etat']);
    const m = toasts.at(-1);
    expect(m.niveau).toBe('erreur');
    expect(m.m).toMatch(/^2 validé, 1 déjà à jour, 1 en échec : A1\/P2 « Te3 » : refus — texte vide, 1 avertissement : Encart « Te2 »/);
  });

  it('validation unitaire : l\'avertissement du serveur est montré', async () => {
    await A.chargerListe();
    A.itemActif = { ...LISTE[0] };
    etatRep = () => json({ etat_code: 'valide', avertissements: ['élément absent'] });
    await A.basculerValidation();
    expect(toasts.some(t => t.m === 'Validé. Attention : élément absent' && t.niveau === 'erreur')).toBe(true);
  });
});

describe('v0.61.0 — 2. formulaire : place « après tel élément »', () => {
  it('à l\'ouverture, parties, objectifs et éléments (numéros du livret) sont là avant l\'instantané : pas « modifié »', async () => {
    await A.chargerListe();
    await A.ouvrirItem('e1');
    const ancres = [...document.querySelectorAll('#atl-encart-ancre option')].map(o => o.textContent);
    expect(ancres).toEqual(["Début de l'objectif (après le bandeau)", 'Exercice 1 (EN01) — Relier',
      'Exercice 3 (EN02) — Signe', "Fin de l'objectif (par défaut)"]);
    expect(document.getElementById('atl-encart-ancre').value).toBe('ex_f2');
    expect(document.getElementById('atl-encart-objectif').value).toBe('o2');
    expect(A.modifie).toBe(false);
    expect(A.collecterFormulaire()).toMatchObject({ partie_numero: 1, objectif_id: 'o2', ancre: 'ex_f2', type: 'savoir' });
  });

  it('ancre disparue du livret : gardée telle quelle et signalée (rien ne change à l\'insu)', async () => {
    await A.chargerListe();
    await A.ouvrirItem('e2');
    const sel = document.getElementById('atl-encart-ancre');
    expect(sel.value).toBe('ex_perdu');
    expect(sel.options[0].textContent).toMatch(/absent du livret/);
    expect(document.getElementById('atl-encart-ancre-info').textContent).toMatch(/placé en fin/);
    expect(A.modifie).toBe(false);
  });

  it('changer de partie propose ses objectifs, recharge les éléments et remet l\'ancre en fin', async () => {
    await A.chargerListe();
    await A.ouvrirItem('e1');
    document.getElementById('atl-encart-partie').value = '2';
    await A.changerPlace('partie');
    expect(document.getElementById('atl-encart-objectif').value).toBe('o4');
    expect(document.getElementById('atl-encart-ancre').value).toBe('');
    expect(appels.some(a => a.url === '/api/encarts/e1/ancres?partie_numero=2&objectif_id=o4')).toBe(true);
    expect(A.modifie).toBe(true);
  });

  it('rendu : version élève ou corrigée de l\'encart seul', () => {
    expect(P.parametres('corrigee')).toBe('?version=corrigee');
    expect(P.parametres('')).toBe('?version=eleve');
  });
});

describe('v0.61.0 — 3. ligne retirée de l\'assemblage, atelier inscrit comme les autres', () => {
  it('l\'assemblage ne liste plus les encarts', () => {
    const src = lire('static/atelier_seqniv_assemblage.js');
    expect(src).not.toMatch(/id="livret-seq-encarts"/);
    expect(src).not.toMatch(/encartsCharger\(\)|_encartsAfficher\(/);
  });

  it('portée Séquence, init, lien direct, onglet Rendu, Ctrl+L, poignées, côte-à-côte, filtres, Échap', () => {
    const app = lire('static/app.js');
    expect(app).toMatch(/'carte_mentale', 'encart'\];/);                      // lien direct
    expect(app).toMatch(/'encart':\s+'ATELIER_ENCART'/);
    expect(app).toMatch(/encart:\s+'atelEncartInit'/);
    expect(app).toMatch(/#atl-encart \.atl-shell', cle: 'split:atl-encart:aside'/);
    expect(app).toMatch(/split:atl-encart:formrendu/);
    expect(app).toMatch(/'encart',\s+\/\/ v0\.61\.0\n\s+'livret'\]/);
    expect(lire('static/app.css')).toMatch(/#atl-encart-form \{/);
    expect(lire('static/atelier_filtres_hook.js')).toMatch(/'encart':\s+'ATELIER_ENCART'/);
    expect(lire('static/atelier_editeur.js')).toMatch(/'ATELIER_ENCART'\];/);
  });
});

describe('v0.61.0 — 4. Documents à publier : version du PDF montrée', () => {
  let R;
  beforeAll(() => {
    globalThis.escHtml = (t) => String(t);
    // Fonctions du script (déclarations locales au chargement) et sélection courante.
    R = new Function(lire('static/atelier_referentiel.js')   // eslint-disable-line no-new-func
      + '\nreturn { atelRefVersionsPdfHtml, atelRefDocumentCadreHtml, atelRefDateLisible,'
      + ' choisir: (r) => { ATL_REF_SELECTION = r; } };')();
  });

  it('référentiel verrouillé : version compilée active et version figée, datées, liens distincts, Tester expliqué', () => {
    R.choisir({ id: '2026_N09', etat: 'verrouille' });
    const doc = { id: 'rd1', type_document: 'livret_sequence_6e', options: { actif: true }, etat_effectif: 'ok',
      compile_date: '2026-11-18 09:34:22', cibles: [{ cible_id: 'N09/A1', libelle: 'Livret 6e N09/A1' }],
      versions_pdf: { compilee: { presente: true, date: '2026-11-18 09:34:22' },
        figee: { presente: true, date: '2026-11-17T08:00:00Z' }, montree: 'compilee', recompilable: true } };
    const h = R.atelRefVersionsPdfHtml(doc);
    expect(h).toMatch(/Version compilée active<\/strong> le \d\d\/11\/2026 à \d\d h 34/);
    expect(h).toMatch(/Version figée<\/strong> au verrouillage le 17\/11\/2026/);
    expect(h).toMatch(/cible=N09%2FA1&version=compilee&v=2026-11-18%2009%3A34%3A22/);
    expect(h).toMatch(/cible=N09%2FA1&version=figee&v=2026-11-17T08%3A00%3A00Z/);
    expect(h).toMatch(/« Tester » recompile la version active[^<]*la version figée au verrouillage \(celle de la publication\) ne change pas/);
    const cadre = R.atelRefDocumentCadreHtml(doc, false);
    expect(cadre).toMatch(/>\s*Tester\s*</);
  });

  it('référentiel modifiable : « Compilé le … », un seul jeu de liens ; structure archivée : pas de Tester', () => {
    R.choisir({ id: '2027_N11', etat: 'valide' });
    const doc = { id: 'rd2', type_document: 'plans_travail_6e', options: { actif: true }, etat_effectif: 'ok',
      compile_date: '2026-11-19 15:00:00', cibles: [{ cible_id: 'unique', libelle: 'x' }],
      versions_pdf: { compilee: { presente: true, date: '2026-11-19 15:00:00' }, figee: null, montree: 'compilee', recompilable: true } };
    const h = R.atelRefVersionsPdfHtml(doc);
    expect(h).toMatch(/<strong>Compilé<\/strong> le 19\/11\/2026/);
    expect(h).not.toMatch(/figée/);
    R.choisir({ id: 'N11_v2025', etat: 'utilise' });
    const fige = { ...doc, versions_pdf: { compilee: { presente: false, date: null },
      figee: { presente: true, date: '2026-06-30T10:00:00Z' }, montree: 'figee', recompilable: false } };
    const cadre = R.atelRefDocumentCadreHtml(fige, false);
    expect(cadre).not.toMatch(/>\s*Tester\s*</);
    expect(cadre).toMatch(/la version figée fait foi/);
  });
});
