// v0.62.3 — modèle unique (décisions du 6 décembre, 22 h 40) : trois modes de mise en
// route exclusifs, changement de mode annoncé (MU4), bouton « Cocher les objectifs issus des
// anciennes mises en route » (CV2), annulation d'un référentiel.
import { describe, it, expect, beforeAll } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const lire = (p) => readFileSync(resolve(__dirname, '..', p), 'utf8');
function extraire(src, nom) {
  const m = src.match(new RegExp(`function ${nom}\\([^)]*\\) \\{[\\s\\S]*?\\n\\}\\n`));
  if (!m) throw new Error(`${nom} introuvable`);
  return m[0];
}

describe('MU4 — avertissement avant un changement de mode', () => {
  let texte;
  beforeAll(() => {
    const src = lire('static/referentiel_unifie.js');
    texte = new Function(`${extraire(src, 'refuMerTexteAvertissement')}; return refuMerTexteAvertissement;`)();   // eslint-disable-line no-new-func
  });
  it('rien d\'ignoré : pas de question', () => {
    expect(texte({ ignores: [] })).toBe('');
    expect(texte(null)).toBe('');
  });
  it('liste ce qui sera ignoré et rappelle que rien n\'est effacé', () => {
    const t = texte({ ignores: ['3 objectif(s) coché(s) « traité en MER » ignoré(s)'] });
    expect(t).toMatch(/3 objectif\(s\) coché\(s\)/);
    expect(t).toMatch(/Rien n'est effacé/);
  });
  it('l\'enregistrement demande les conséquences avant le PUT', () => {
    const src = extraire(lire('static/referentiel_unifie.js'), 'refuMerEnregistrer');
    expect(src.indexOf('/mise-en-route/consequences')).toBeGreaterThan(-1);
    expect(src.indexOf('/mise-en-route/consequences')).toBeLessThan(src.indexOf("method: 'PUT'"));
    expect(src).toMatch(/confirm\(texte\)/);
  });
});

describe('CV2 — bouton « Cocher les objectifs issus des anciennes mises en route »', () => {
  let bouton;
  beforeAll(() => {
    const src = lire('static/atelier_referentiel.js');
    bouton = new Function(`${extraire(src, 'atelRefBoutonIssusHtml')}; return atelRefBoutonIssusHtml;`)();   // eslint-disable-line no-new-func
  });
  it('affiché seulement s\'il reste des objectifs issus à cocher et que le référentiel est modifiable', () => {
    expect(bouton({ modifiable: true, issus_a_cocher: 25 })).toMatch(/Cocher les objectifs issus des anciennes mises en route \(25\)/);
    expect(bouton({ modifiable: true, issus_a_cocher: 0 })).toBe('');
    expect(bouton({ modifiable: false, issus_a_cocher: 25 })).toBe('');
    expect(bouton(null)).toBe('');
  });
});

describe('Annulation d\'un référentiel', () => {
  let annulable;
  beforeAll(() => {
    const src = lire('static/atelier_referentiel.js');
    annulable = new Function(`${extraire(src, 'atelRefAnnulable')}; return atelRefAnnulable;`)();   // eslint-disable-line no-new-func
  });
  it('en cours, validé ou verrouillé ; jamais utilisé ni annulé (même règle que le service)', () => {
    expect(['en_cours', 'valide', 'verrouille'].every(annulable)).toBe(true);
    expect(annulable('utilise')).toBe(false);
    expect(annulable('annule')).toBe(false);
  });
  it('la route POST …/annuler est appelée après confirmation', () => {
    const src = extraire(lire('static/atelier_referentiel.js'), 'atelRefAnnuler');
    expect(src).toMatch(/confirm\(atelRefTexteAnnulation\(r\)\)/);
    expect(src).toMatch(/\/annuler`, \{ method: 'POST' \}/);
  });
});
