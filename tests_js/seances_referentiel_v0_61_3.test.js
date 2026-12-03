// tests_js/seances_referentiel_v0_61_3.test.js — v0.61.3 (S4)
//
// Atelier Référentiel › Documents à publier : un référentiel FIGÉ (verrouillé,
// utilisé) lit son instantané ; verrouillé avant l'import des séances, sa vue
// d'ensemble est vide. Le bouton « ⟳ Actualiser les séances » n'apparaît que
// pour un référentiel figé (un modifiable lit déjà l'atelier), demande un
// aperçu (GET …/seances) et une confirmation avant d'écrire (POST
// …/seances/actualiser).

import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const REF = readFileSync(join(__dirname, '..', 'static', 'atelier_referentiel.js'), 'utf-8');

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

const bouton = (selection) => new Function('ATL_REF_SELECTION',
  "const ATL_REF_ETATS_FIGES = ['verrouille', 'utilise'];\n"
  + extraireFonction(REF, 'atelRefSeancesBoutonHtml')
  + '\nreturn atelRefSeancesBoutonHtml();')(selection);

describe('bouton « Actualiser les séances »', () => {
  it('seulement pour un référentiel figé (verrouillé, utilisé)', () => {
    expect(bouton({ id: '2027_N11', etat: 'verrouille' })).toContain('Actualiser les séances');
    expect(bouton({ id: 'N11_v2025', etat: 'utilise' })).toContain('atelRefActualiserSeances()');
    expect(bouton({ id: '2027_N11', etat: 'valide' })).toBe('');
    expect(bouton({ id: '2027_N11', etat: 'en_cours' })).toBe('');
    expect(bouton(null)).toBe('');
  });

  it('aperçu puis confirmation avant d’écrire', () => {
    const src = extraireFonction(REF, 'atelRefActualiserSeances');
    const iApercu = src.indexOf('await api(url)');
    const iConfirm = src.indexOf('confirm(');
    const iPost = src.indexOf("method: 'POST'");
    expect(iApercu).toBeGreaterThan(0);
    expect(iConfirm).toBeGreaterThan(iApercu);
    expect(iPost).toBeGreaterThan(iConfirm);
    expect(src).toContain('/seances');
  });

  it('le bouton est dans le cadre de la vue d’ensemble (Documents à publier)', () => {
    expect(extraireFonction(REF, 'atelRefVueEnsembleHtml')).toContain('atelRefSeancesBoutonHtml()');
  });
});
