// tests_js/v0_62_0_format_1_8.test.js — v0.62.0
//
// Format d'échange 1.8 : (1) atelier Référentiel › onglet « Dépendances » (liste,
// ajout, retrait ; note pour un référentiel figé ; externe : message) ; (2) « Vérifier »
// la publication : ligne « données de progression » et bouton « Compléter la
// publication (1.8) » seulement quand la publication figée ne les a pas ; (3) classe,
// Import de référentiels : lecture simple par partie (évaluations, cartes, dépendances).

import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const lire = (f) => readFileSync(join(__dirname, '..', 'static', f), 'utf-8');
const DEP = lire('dependances_parties.js');
const REFU = lire('referentiel_unifie.js');
const IMP = lire('import_publication.js');
const ATL = lire('atelier_referentiel.js');
const HTML = readFileSync(join(__dirname, '..', 'templates', 'index.html'), 'utf-8');

function extraireFonction(src, nom) {
  const re = new RegExp('(async\\s+)?function\\s+' + nom + '\\s*\\(');
  const m = re.exec(src);
  if (!m) throw new Error('fonction introuvable : ' + nom);
  const i = src.indexOf('{', m.index);
  let prof = 0;
  for (let j = i; j < src.length; j++) {
    if (src[j] === '{') prof++;
    else if (src[j] === '}') {
      prof--;
      if (prof === 0) return src.slice(m.index, j + 1);
    }
  }
  throw new Error('accolade de fin introuvable pour : ' + nom);
}

const fn = (src, noms, appel, pre = '') => new Function('ARG',
  pre + noms.map(n => extraireFonction(src, n)).join('\n') + `\nreturn ${appel}(ARG);`);

const depRendre = fn(DEP, ['_depE', 'depLibellePartie', 'depOptionsParties',
  'depOptionsObjectifs', 'depLigneHtml', 'depRendreHtml'], 'depRendreHtml');

const PARTIES = [
  { id: 'p1', code: 'A1-P1', sequence: 'A1', libelle: 'Relatifs', objectifs: [{ code: '02', nom: 'Signe' }] },
  { id: 'p2', code: 'A2-P1', sequence: 'A2', libelle: '', objectifs: [] }];

describe('atelier Référentiel › Dépendances', () => {
  it('liste « A2-P1 suppose A1-P1 (A2-03 → A1-03) », bouton de retrait, formulaire d’ajout', () => {
    const h = depRendre({ disponible: true, referentiel: { niveau: 'N11' }, fige: false,
      parties: PARTIES, dependances: [{ id: 7, partie: 'A2-P1', requiert: 'A1-P1',
        objectif_code: 'A2-03', objectif_requis_code: 'A1-03', commentaire: 'signe <b>' }] });
    expect(h).toContain('<b>A2-P1</b>');
    expect(h).toContain('(A2-03 → A1-03)');
    expect(h).toContain('depRetirer(7)');
    expect(h).toContain('signe &lt;b&gt;');                      // échappé
    expect(h).toContain('depAjouter()');
    expect(h).toContain('A1-P1 — Relatifs');
    expect(h).not.toContain('Référentiel figé');
  });
  it('référentiel figé : rappel « Compléter la publication (1.8) » ; externe : message', () => {
    const h = depRendre({ disponible: true, referentiel: { niveau: 'N11' }, fige: true,
      parties: PARTIES, dependances: [] });
    expect(h).toContain('Compléter la publication (1.8)');
    expect(h).toContain('Aucune dépendance');
    expect(depRendre({ disponible: false, message: 'internes seulement' })).toContain('internes seulement');
  });
  it('objectifs d’une partie : facultatifs, codes affichés A1-02', () => {
    const o = fn(DEP, ['_depE', 'depOptionsObjectifs'], 'depOptionsObjectifs')(PARTIES[0]);
    expect(o).toContain('toute la partie');
    expect(o).toContain('value="02"');
    expect(o).toContain('A1-02');
  });
  it('troisième onglet branché : bouton, panneau, script, bascule', () => {
    expect(HTML).toContain('data-tab="dependances"');
    expect(HTML).toContain('id="atl-ref-panneau-dependances"');
    expect(HTML).toContain('/static/dependances_parties.js');
    const bascule = extraireFonction(ATL, 'atelRefChangerOnglet');
    expect(bascule).toContain('depChargerEtRendre()');
    expect(ATL).toContain("const ATL_REF_ONGLETS = ['dashboard', 'documents', 'dependances'];");
  });
});

const refuDonnees = fn(REFU, ['refuDonneesProgressionHtml'], 'refuDonneesProgressionHtml',
  "const _refuE = s => String(s == null ? '' : s).replace(/</g, '&lt;');\n");

describe('Vérifier la publication : données de progression (1.8)', () => {
  it('compte les blocs et avertit (mode de mise en route, sujets sans PDF)', () => {
    const h = refuDonnees({ format_version: '1.8', evaluations: 16, tests_courts: 16, cartes: 180,
      reactivees: 88, dependances: 26, avertissements: ['mode de mise en route non renseigné'] });
    expect(h).toContain('Format 1.8');
    expect(h).toContain('16 évaluation(s), 16 test(s) court(s), 180 carte(s) dont 88 réactivée(s), 26 dépendance(s)');
    expect(h).toContain('mode de mise en route non renseigné');
    expect(h).not.toContain('refuCompleterPublication');
  });
  it('bouton « Compléter la publication (1.8) » seulement s’il y a à compléter', () => {
    const h = refuDonnees({ format_version: '1.7', evaluations: 0, tests_courts: 0, cartes: 0,
      reactivees: 0, dependances: 0, a_completer: ['evaluations : 0 → 21'] });
    expect(h).toContain('aucune');
    expect(h).toContain('evaluations : 0 → 21');
    expect(h).toContain('refuCompleterPublication()');
    expect(refuDonnees(null)).toBe('');
  });
  it('aperçu puis confirmation avant d’écrire', () => {
    const src = extraireFonction(REFU, 'refuCompleterPublication');
    const iApercu = src.indexOf('await (await fetch(url)).json()');
    const iConfirm = src.indexOf('confirm(');
    const iPost = src.indexOf("method: 'POST'");
    expect(iApercu).toBeGreaterThan(0);
    expect(iConfirm).toBeGreaterThan(iApercu);
    expect(iPost).toBeGreaterThan(iConfirm);
  });
});

const impDonnees = fn(IMP, ['impPubDonneesHtml'], 'impPubDonneesHtml',
  "const _impE = s => String(s == null ? '' : s).replace(/</g, '&lt;');\n"
  + "const IMPPUB_MER = { cartes: 'cartes d\\'automatisme (Leitner)', progression: 'progression de mise en route', aucune: 'aucune' };\n");

describe('classe : lecture simple par partie', () => {
  const d = {
    referentiel: { id: '2027_N11', nom: '4e — 2027-2028', type: 'principal' },
    mise_en_route: { mode: 'cartes', mer: '' },
    totaux: { evaluations: 1, tests_courts: 1, cartes: 1, reactivees: 1, dependances: 1 },
    parties: [
      { code: 'A1-P1', sequence_nom: 'Calcul numérique', libelle: '', suppose: [],
        suppose_par: [{ partie: 'A2-P1', objectif: 'A2-03', objectif_requis: 'A1-03', commentaire: '' }],
        evaluations: [{ type: 'evaluation', titre: 'Relatifs', duree: 30, objectifs: ['A1-02'],
          sujets: { A: 'r', B: 'r', C: 'r' } }],
        cartes: [{ code: 'N10/A1/CA05', titre: 'Produit', reactivee: true, niveau_creation: 'N10' }] },
      { code: 'B1-P1', sequence_nom: 'Transformations', libelle: '', suppose: [], suppose_par: [],
        evaluations: [], cartes: [] }] };
  it('évaluations (durée, objectifs, sujets publiés), cartes réactivées, dépendances', () => {
    const h = impDonnees(d);
    expect(h).toContain('mise en route : cartes d\'automatisme (Leitner)');
    expect(h).toContain('Évaluation :');
    expect(h).toContain('30 min');
    expect(h).toContain('sujets A, B, C');
    expect(h).toContain('réactivée, N10');
    expect(h).toContain('supposée par A2-P1 (A2-03 → A1-03)');
    expect(h).not.toContain('B1-P1');                    // partie sans donnée : non affichée
  });
  it('référentiel publié avant le format 1.8 : message', () => {
    const h = impDonnees({ ...d, totaux: { evaluations: 0, tests_courts: 0, cartes: 0, dependances: 0 } });
    expect(h).toContain('avant le format 1.8');
  });
  it('bouton dans la liste des référentiels importés', () => {
    expect(extraireFonction(IMP, 'impPubChargerEtat')).toContain('impPubDonnees(');
  });
});
