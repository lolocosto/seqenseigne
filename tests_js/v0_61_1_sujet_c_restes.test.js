// tests_js/v0_61_1_sujet_c_restes.test.js — v0.61.1
//
// Brief col4/BRIEF_V0611.md (décisions du 25 novembre), doc/redemarrage_v0_61_1.md :
//   C  sujet C = rattrapage : choisi dans les rendus des ateliers Évaluation et
//      Exercice, jamais pour un test court ; état du sujet C (avertissement, pas
//      un refus) dans l'atelier Évaluation ; cadre « Sujet C — rattrapage » de
//      l'atelier Exercice (série EV seulement), envoyé à l'enregistrement ;
//   M  mode de mise en route saisissable dans l'éditeur d'un référentiel externe ;
//   E  encarts dans les filtres de la Recherche et du rendu par lot ;
//   R  rattacher une carte d'un autre niveau à un objectif (atelier Carte).

import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const lire = rel => readFileSync(join(__dirname, '..', rel), 'utf-8');

// Affectation « Classe.nom = function (…) { … };» extraite du source.
function statique(src, classe, nom) {
  const debut = src.indexOf(`${classe}.${nom} = function`);
  if (debut < 0) throw new Error(`${classe}.${nom} introuvable`);
  const fin = src.indexOf('\n};', debut);
  const corps = src.slice(debut, fin + 3);
  const Classe = {};
  new Function(classe, 'escapeHtml', corps)(Classe, s => String(s));   // eslint-disable-line no-new-func
  return Classe[nom];
}

describe('C — atelier Évaluation : sujet C', () => {
  const SRC = lire('static/atelier_evaluation_oo.js');
  const texte = statique(SRC, 'AtelierEvaluation', 'texteSujetC');
  const testCourt = statique(SRC, 'AtelierEvaluation', 'estTestCourt');

  it('le rendu propose A, B et C (rattrapage)', () => {
    expect(SRC).toContain("['C', 'Sujet C (rattrapage)']");
  });
  it("C4 : l'option C est masquée et désactivée pour un test court", () => {
    expect(testCourt({ type_evaluation: 'test_court' })).toBe(true);
    expect(testCourt({ type_evaluation: 'evaluation' })).toBe(false);
    expect(SRC).toMatch(/optC\.hidden = optC\.disabled = testCourt/);
  });
  it("C5 : sujet C absent → texte d'avertissement du serveur ; complet → rédigé ; test court → rien", () => {
    const ev = { sujet_c: { applicable: true, exercices: 3, rediges: 0, complet: false },
                 sujet_c_avertissement: 'Sujet C (rattrapage) non rédigé : …' };
    expect(texte(ev, true)).toBe('Sujet C (rattrapage) non rédigé : …');
    expect(texte({ sujet_c: { applicable: true, exercices: 3, rediges: 3, complet: true } }, true))
      .toBe('Sujet C (rattrapage) : rédigé pour les 3 exercice(s).');
    expect(texte({ sujet_c: { applicable: false, exercices: 2, rediges: 0 } }, true)).toBe('');
    expect(texte(ev, false)).toBe('');                       // cycle 4 : rien
  });
  it('C5 : la validation réussie affiche les avertissements renvoyés', () => {
    expect(SRC).toMatch(/data\.avertissements \|\| \[\]\)\.join/);
  });
});

describe('C — atelier Exercice : cadre « Sujet C — rattrapage »', () => {
  const SRC = lire('static/atelier_exercice.js');
  const HTML = lire('templates/index.html');
  it('cadre présent, masqué hors série EV', () => {
    expect(HTML).toContain('id="atl-exercice-cadre-sujet-c"');
    expect(HTML).toContain('id="atl-exercice-sujet-c-enonce"');
    expect(SRC).toMatch(/cadreC\.style\.display = estEval \? '' : 'none'/);
  });
  it('envoyé à l\'enregistrement en série EV seulement (ailleurs : valeur en base gardée)', () => {
    expect(SRC).toMatch(/this\.serieCourante === AtelierExercice\.SERIE_DOCUMENT\.EV \? \{\s*sujet_c_enonce/);
  });
  it('sélecteur du rendu : A, B, C', () => {
    expect(SRC).toContain("AtelierExercice.CHOIX_SUJETS = [['A', 'Sujet A'], ['B', 'Sujet B'], ['C', 'Sujet C (rattrapage)']]");
  });
});

describe('M — éditeur d\'un référentiel externe : mode de mise en route', () => {
  const SRC = lire('static/referentiel_pe.js');
  const debut = SRC.indexOf('function _rpeMiseEnRoute(r)');
  const corps = SRC.slice(debut, SRC.indexOf('\n}\n', debut) + 2);
  const f = new Function('_rpeE', corps + '\nreturn _rpeMiseEnRoute;')(s => String(s));   // eslint-disable-line no-new-func
  it('principal modifiable : sélecteurs actifs et bouton Enregistrer', () => {
    const h = f({ id: 'X1', mise_en_route: { type_ref: 'principal', mode: 'cartes', modifiable: true, mers: [] } });
    expect(h).toContain('<option value="cartes" selected>');
    expect(h).toContain("rpeMerEnregistrer('X1', this)");
  });
  it('figé : lecture seule ; type MER : rien', () => {
    const h = f({ id: 'X1', mise_en_route: { type_ref: 'principal', mode: '', modifiable: false } });
    expect(h).toContain('disabled');
    expect(h).toContain('lecture seule');
    expect(f({ id: 'M1', mise_en_route: { type_ref: 'mer' } })).toBe('');
  });
});

describe('E — encarts dans la Recherche et le rendu par lot', () => {
  const HTML = lire('templates/index.html');
  const APP = lire('static/app.js');
  it('filtres de type', () => {
    for (const id of ['rech-filtre-type', 'rdl-filtre-type']) {
      const i = HTML.indexOf(`id="${id}"`);
      expect(HTML.slice(i, HTML.indexOf('</select>', i))).toContain('<option value="encart">Encarts</option>');
    }
  });
  it('groupe « Encarts » des résultats et compteur du rendu par lot', () => {
    expect(APP).toMatch(/_RECH_ORDRE_TYPES = \[[^\]]*'encart'/);
    expect(APP).toContain("encart:   'Encarts'");
    expect(APP).toContain('d.par_type.encart || 0');
  });
});

describe('R — atelier Carte : objectifs rattachés, tous niveaux', () => {
  const SRC = lire('static/atelier_carte_automatisme.js');
  const html = statique(SRC, 'AtelierCarte', 'htmlObjectifs');
  it('un objectif d\'un autre niveau que la carte est marqué « réactivation », retirable', () => {
    const h = html([{ id: 'o1', etiquette: 'N11/A3-02', nom: 'Puissances', niveau: 'N11' }], 'N10');
    expect(h).toContain('réactivation');
    expect(h).toContain("detacherObjectif('o1')");
  });
  it('séquence validée : pas de bouton de retrait', () => {
    const h = html([{ id: 'o1', etiquette: 'N10/A3-02', nom: '', niveau: 'N10', sequence_validee: true }], 'N10');
    expect(h).not.toContain('detacherObjectif');
    expect(h).not.toContain('réactivation');
  });
  it('aucun lien : message', () => {
    expect(html([], 'N10')).toContain('Aucun objectif rattaché');
  });
  it('les commandes de rattachement ne sont jamais verrouillées (carte validée comprise)', () => {
    const HTML = lire('templates/index.html');
    const i = HTML.indexOf('id="atl-carte-cadre-objectifs"');
    expect(HTML.slice(i - 60, i + 80)).toContain('data-verrou-exempt');
    expect(SRC).toContain('/objectifs-disponibles?niveau=');
  });
});
