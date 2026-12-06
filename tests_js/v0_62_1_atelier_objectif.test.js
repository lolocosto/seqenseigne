// tests_js/v0_62_1_atelier_objectif.test.js — v0.62.1
//
// Décisions de Laurent (6 décembre 2026, 16 h 47 et 16 h 49), doc/redemarrage_v0_62_1.md :
// un atelier atomique « Objectif » avec une section « Fiche de cours » (l'ancienne fiche de
// résumé, qui est la méthode de l'objectif et renvoie aux notions utiles) et une section
// « Test court », facultatives quand l'objectif reste dans sa séquence, obligatoires quand
// un référentiel le traite en mise en route ; la case « traité en MER » est dans l'éditeur
// du référentiel ; « fiche de résumé » devient « fiche de cours » partout.
//
//   1. l'atelier réutilise AtelierEditeur (multisélection, validation groupée, rendu avec
//      cache) ; validation par sa propre route ; ni création ni suppression ;
//   2. filtres, étiquettes, paramètres du rendu (document, version, sujet, par A4) ;
//   3. formulaire : sections obligatoires signalées, notions utiles collectées ;
//   4. inscription partout où les ateliers d'atomes le sont ; case MER du référentiel ;
//      étiquette de l'objectif dans la liste des évaluations ; « fiche de cours ».

import { describe, it, expect, beforeAll, beforeEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const lire = rel => readFileSync(join(__dirname, '..', rel), 'utf-8');
function charger(rel) { new Function(lire(join('static', rel)))(); }   // eslint-disable-line no-new-func
const json = (d, status = 200) => new Response(JSON.stringify(d), { status, headers: { 'Content-Type': 'application/json' } });

const HTML = `<aside><select id="atl-objectif-f-section"></select><div id="atl-objectif-list"></div></aside>
  <span id="atl-objectif-toolbar-title"></span><span id="atl-objectif-badge-modifie"></span>
  <span id="atl-objectif-etat-badge"></span><button id="atl-objectif-btn-valider"></button>
  <button id="atl-objectif-btn-suppr"></button><button id="atl-objectif-btn-save"></button>
  <div id="atl-objectif-tabs"></div><button id="atl-objectif-tab-btn-edition"></button>
  <button id="atl-objectif-tab-btn-rendu"></button><div id="atl-objectif-empty"></div>
  <div id="atl-objectif-form" style="display:none"><div id="atl-objectif-info"></div>
    <div id="atl-objectif-sections"></div></div>
  <div id="atl-objectif-rendu" style="display:none"><div id="atl-objectif-rendu-toolbar"></div>
    <iframe id="atl-objectif-pdf-iframe"></iframe><div id="atl-objectif-rendu-erreur"></div>
    <div id="atl-objectif-rendu-loading"></div><div id="atl-objectif-rendu-placeholder"></div></div>`;

const obj = (id, o) => ({ id, code: 'A1-' + id, titre: 'Objectif ' + id, sequence: 'A1', niveau: 'N11',
  etat_code: 'en_cours', fiche: null, test_court: null, traite_en_mer: [], manques: [], requis: false,
  tags: [], ...o });
const LISTE = [
  obj('02', { fiche: { id: 'f2', code: 'FR01', titre: 'F', etat_code: 'valide' }, tags: ['cours'] }),
  obj('03', { traite_en_mer: ['2027_N11'], requis: true, manques: ['test court'] }),
  obj('12', { etat_code: 'valide', fiche: { id: 'f12' }, test_court: { id: 't' }, tags: ['cours', 'test'] })];
const DETAIL = { ...LISTE[1], notions: [{ id: 'n1', code: 'C01', titre: 'Relatifs' }],
  notions_disponibles: [{ id: 'n1', code: 'C01', titre: 'Relatifs' }, { id: 'n2', code: 'C02', titre: 'Opposés' }],
  methode: { id: 'm1', code: 'M01', titre: 'Ancienne', etat_code: 'valide' },
  exercices_mer: [], exercices_a_copier: [{ id: 'x1', code: 'F01', titre: 'Calculer' }],
  tests_courts_libres: [{ id: 'tc9', numero: 9, titre: 'Test court --- Relatifs' }] };

let A, P, appels, toasts;
beforeAll(() => {
  globalThis.window.atelGardeEnregistrer = globalThis.window.atelGardeEnregistrer || (() => {});
  charger('atelier.js');
  charger('atelier_editeur.js');
  charger('atelier_objectif.js');
  A = globalThis.window.ATELIER_OBJECTIF;
  P = globalThis.window.ObjectifPur;
});

beforeEach(() => {
  appels = []; toasts = [];
  document.body.innerHTML = HTML;
  A.itemActif = null; A._snapshotForm = null; A._snapshotInvalide = false; A._listenerInstalle = false;
  A.selectionMulti.clear(); A.filtres = { etat: '', section: '' }; A._contexteListe = undefined;
  A.toast = (m, niveau) => toasts.push({ m, niveau: niveau || 'info' });
  globalThis.window.ATL_FILTRE_NIVEAU = 'N11';
  globalThis.window.ATL_FILTRE_SEQ = 'A1';
  globalThis.window.atelGardeAvantAction = async () => true;
  globalThis.confirm = () => true;
  globalThis.fetch = async (url, init) => {
    const method = (init && init.method) || 'GET';
    appels.push({ url, method, body: init && init.body && JSON.parse(init.body) });
    if (url.includes('/api/objectifs-atelier?')) return json(LISTE);
    if (/\/api\/objectifs-atelier\/03$/.test(url)) return json(DETAIL);
    if (/\/etat$/.test(url)) return json({ ...DETAIL, etat_code: 'valide' });
    return json({});
  };
});

describe('v0.62.1 — 1. atelier d\'atomes « Objectif »', () => {
  it('hérite d\'AtelierEditeur ; état par sa propre route ; ni création ni suppression', async () => {
    expect(Object.getPrototypeOf(A.constructor)).toBe(globalThis.window.AtelierEditeur);
    expect(A.urlEtat('ob 1')).toBe('/api/objectifs-atelier/ob%201/etat');
    await A.nouvelItem();
    await A.supprimer();
    expect(appels.filter(a => a.method !== 'GET')).toEqual([]);
    expect(toasts.map(t => t.m).join(' ')).toMatch(/atelier Séquence/);
  });

  it('validation groupée de la sélection par la route de l\'objectif', async () => {
    await A.chargerListe();
    A.selectionMulti.add('02'); A.selectionMulti.add('03');
    await A.selectionMultiAppliquerEtat('valide');
    const patchs = appels.filter(a => a.method === 'PATCH').map(a => a.url);
    expect(patchs).toEqual(['/api/objectifs-atelier/02/etat', '/api/objectifs-atelier/03/etat']);
  });
});

describe('v0.62.1 — 2. filtres, étiquettes, rendu', () => {
  it('filtres de section et d\'état', () => {
    const ids = f => LISTE.filter(o => P.garder(o, f)).map(o => o.id);
    expect(ids({ section: 'sans_fiche' })).toEqual(['03']);
    expect(ids({ section: 'sans_test' })).toEqual(['02', '03']);
    expect(ids({ section: 'mer' })).toEqual(['03']);
    expect(ids({ section: 'mer_incomplet' })).toEqual(['03']);
    expect(ids({ etat: 'valide' })).toEqual(['12']);
  });

  it('étiquettes de la liste et sidebar', async () => {
    expect(P.etiquettes(LISTE[1])).toEqual(['en MER']);
    await A.chargerListe();
    const html = document.getElementById('atl-objectif-list').innerHTML;
    expect(html).toMatch(/A1-03/);
    expect(html).toMatch(/en MER/);
  });

  it('paramètres du rendu : document, version, sujet du test, fiches par A4', () => {
    expect(P.parametres('fiche', 'corrigee')).toBe('?document=fiche&version=corrigee');
    expect(P.parametres('test', 'eleve', 'B')).toBe('?document=test&version=eleve&sujet=B');
    expect(P.parametres('seances', 'eleve', 'A', '3')).toBe('?document=seances&version=eleve&par_page=3');
    expect(P.parametres('seances', 'x', 'A', '7')).toBe('?document=seances&version=eleve&par_page=4');
    expect(P.parametres('autre')).toBe('?document=fiche&version=eleve');
  });
});

describe('v0.62.1 — 3. formulaire', () => {
  it('sections obligatoires signalées pour un objectif traité en MER ; méthode pour mémoire', async () => {
    await A.chargerListe();
    await A.ouvrirItem('03');
    const h = document.getElementById('atl-objectif-sections').innerHTML;
    expect(h).toMatch(/Fiche de cours/);
    expect(h).toMatch(/obligatoire : objectif traité en MER/);
    expect(h).toMatch(/Créer la fiche de cours/);
    expect(h).toMatch(/Créer le test court/);
    expect(h).toMatch(/Rattacher/);
    expect(h).toMatch(/Copier en MER/);
    expect(h).toMatch(/Ancienne méthode \(pour mémoire\)/);
    expect(document.getElementById('atl-objectif-info').innerHTML).toMatch(/traité en MER : 2027_N11/);
  });

  it('sections facultatives sinon', () => {
    A.remplirFormulaire({ ...DETAIL, requis: false, traite_en_mer: [] });
    expect(document.getElementById('atl-objectif-sections').innerHTML).toMatch(/facultative/);
  });

  it('notions utiles : cases collectées (méthode = objectif)', async () => {
    await A.chargerListe();
    await A.ouvrirItem('03');
    expect(A.collecterFormulaire()).toEqual({ notions: ['n1'] });
    document.querySelector('input[data-notion="n2"]').checked = true;
    expect(A.collecterFormulaire()).toEqual({ notions: ['n1', 'n2'] });
    expect(A.modifie).toBe(true);
  });

  it('rattacher un test court libre : POST puis rechargement', async () => {
    await A.chargerListe();
    await A.ouvrirItem('03');
    await A.rattacherTest();
    const post = appels.find(a => a.method === 'POST');
    expect(post.url).toBe('/api/objectifs-atelier/03/test-court');
    expect(post.body).toEqual({ evaluation_id: 'tc9' });
  });
});

describe('v0.62.1 — 4. inscription, référentiel, évaluations, libellés', () => {
  const APP = lire('static/app.js');
  const IDX = lire('templates/index.html');
  it('inscrit dans la portée Séquence, les inits, le lien direct, Ctrl+L, les poignées', () => {
    expect(APP).toMatch(/ateliers: \['exercice', 'notion', 'methode', 'objectif'/);
    expect(APP).toMatch(/objectif:\s+'atelObjectifInit'/);
    expect(APP).toMatch(/'objectif':\s+'ATELIER_OBJECTIF'/);
    expect(APP).toMatch(/#atl-objectif \.atl-shell/);
    expect(lire('static/atelier_filtres_hook.js')).toMatch(/'objectif':\s+'ATELIER_OBJECTIF'/);
    expect(IDX).toMatch(/id="atl-btn-objectif"/);
    expect(IDX).toMatch(/<script src="\/static\/atelier_objectif\.js"><\/script>/);
    expect(IDX.indexOf('<script src="/static/atelier_editeur.js"'))
      .toBeLessThan(IDX.indexOf('<script src="/static/atelier_objectif.js"'));
  });

  it('éditeur du référentiel : case « traité en MER » seulement pour un référentiel éligible', () => {
    const code = lire('static/atelier_referentiel.js');
    const debut = code.indexOf('function atelRefLigneMerHtml');
    const fin = code.indexOf('async function atelRefBasculerMer');
    const f = new Function('ATL_REF_MER',
      'function atelRefEscape(s) { return String(s); } function atelRefAtomeLibHtml(a, l) { return l + " " + a.code; }'
      + code.slice(debut, fin) + '; return atelRefLigneMerHtml;');
    const o = { id: 'o3', traite_en_mer: true, test_court: null, exos_MER: [] };
    expect(f(null)(o)).toBe('');
    expect(f({ eligible: false })(o)).toBe('');
    const h = f({ eligible: true, modifiable: true })(o);
    expect(h).toMatch(/type="checkbox" checked/);
    expect(h).toMatch(/Test court \(manquant\)/);
    expect(h).toMatch(/Exercice MER \(manquant\)/);
    expect(f({ eligible: true, modifiable: false })(o)).toMatch(/ disabled/);
  });

  it('liste des évaluations : étiquette de l\'objectif d\'un test court rattaché', () => {
    const code = lire('static/atelier_evaluation_oo.js');
    const debut = code.indexOf('AtelierEvaluation.etiquetteObjectif = function');
    const fin = code.indexOf('};', debut) + 2;
    const AtelierEvaluation = {};
    new Function('AtelierEvaluation', code.slice(debut, fin))(AtelierEvaluation);
    expect(AtelierEvaluation.etiquetteObjectif({ objectif_rattache: 'B1-02' })).toMatch(/→ B1-02/);
    expect(AtelierEvaluation.etiquetteObjectif({})).toBe('');
    expect(code).toMatch(/\$\{AtelierEvaluation\.etiquetteObjectif\(ev\)\}/);
  });

  it('« fiche de cours » partout : bouton de l\'atelier, atelier Fiche, catégorie MER', () => {
    expect(IDX).toMatch(/>Fiche de cours<\/button>/);
    expect(IDX).not.toMatch(/[Ff]iches? de résumé/);
    expect(lire('static/atelier_fiche.js')).toMatch(/titreToolbar:\s+'Atelier Fiche de cours'/);
    expect(IDX).toMatch(/id="atl-exercice-btn-copier-mer"/);
    expect(lire('static/atelier_exercice.js')).toMatch(/copierEnMer\(\)/);
  });
});
