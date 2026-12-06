// tests_js/v0_62_2_methodes_reprises.test.js — v0.62.2
//
// « Méthode = objectif » (décision de Laurent du 6 décembre 2026, 16 h 49 ;
// doc/redemarrage_v0_62_2.md, MF6) : l'atelier Objectif montre, pour mémoire, les atomes
// Méthode de l'ancienne structure repris dans la fiche de cours de l'objectif (outil
// outils/methodes_vers_fiches.py) ; l'éditeur du référentiel affiche les avertissements
// (non bloquants) des TP, AC, AT et cartes mentales qui touchent en partie des objectifs
// traités en MER (FM5, FM6).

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

const DETAIL = { id: '02', code: 'A1-02', titre: 'Objectif 02', sequence: 'A1', niveau: 'N11',
  etat_code: 'en_cours', fiche: { id: 'f2', code: 'FR01', titre: 'Fiche', etat_code: 'valide' },
  test_court: null, traite_en_mer: [], manques: [], requis: false, tags: [], notions: [],
  notions_disponibles: [], methode: null, exercices_mer: [], exercices_a_copier: [],
  tests_courts_libres: [],
  methodes_reprises: [{ id: 'me1', code: 'N11/X03/M1', titre: 'Calculer avec des relatifs',
    action: 'deja_dans_la_fiche', libelle_action: 'déjà rédigée dans la fiche de cours' }] };

let A, P;
beforeAll(() => {
  globalThis.window.atelGardeEnregistrer = globalThis.window.atelGardeEnregistrer || (() => {});
  charger('atelier.js');
  charger('atelier_editeur.js');
  charger('atelier_objectif.js');
  A = globalThis.window.ATELIER_OBJECTIF;
  P = globalThis.window.ObjectifPur;
});

beforeEach(() => {
  document.body.innerHTML = HTML;
  A.itemActif = null; A._snapshotForm = null; A._snapshotInvalide = false; A._listenerInstalle = false;
  A.toast = () => {};
  globalThis.window.ATL_FILTRE_NIVEAU = 'N11';
  globalThis.window.ATL_FILTRE_SEQ = 'A1';
  globalThis.window.atelGardeAvantAction = async () => true;
  globalThis.fetch = async (url) => {
    if (/\/api\/objectifs-atelier\/02$/.test(url)) return json(DETAIL);
    if (/\/api\/objectifs-atelier\/04$/.test(url)) return json({ ...DETAIL, id: '04', methodes_reprises: [] });
    return json([]);
  };
});

describe('v0.62.2 — méthodes reprises dans la fiche de cours (MF6)', () => {
  it('infobulle : code de la méthode et ce que l\'outil a fait', () => {
    expect(P.libelleReprise(DETAIL.methodes_reprises[0]))
      .toBe('N11/X03/M1 : déjà rédigée dans la fiche de cours');
    expect(P.libelleReprise({ code: 'N12/X01/M2' })).toBe('N12/X01/M2 : reprise dans la fiche de cours');
  });

  it('la section Fiche de cours liste les méthodes reprises, pour mémoire', async () => {
    await A.ouvrirItem('02');
    const h = document.getElementById('atl-objectif-sections').innerHTML;
    expect(h).toMatch(/Méthodes reprises \(pour mémoire\)/);
    expect(h).toMatch(/N11\/X03\/M1/);
    expect(h).toMatch(/ouvrirAtome\('methode', 'me1'\)/);
  });

  it('rien de plus quand aucune méthode n\'a été reprise', async () => {
    await A.ouvrirItem('04');
    expect(document.getElementById('atl-objectif-sections').innerHTML).not.toMatch(/Méthodes reprises/);
  });
});

describe('v0.62.2 — avertissements des objectifs traités en MER (FM5, FM6)', () => {
  it('l\'éditeur du référentiel affiche les avertissements de l\'éligibilité', () => {
    const src = lire('static/atelier_referentiel.js');
    expect(src).toMatch(/diag\.avertissements/);
    expect(src).toMatch(/Avertissements \(objectifs traités en MER\)/);
  });
});

describe('v0.62.2 — mode « progression de MER » sans référentiel séparé (D18e)', () => {
  it('le choix « objectifs traités en MER de ce référentiel » est proposé quand il y en a', () => {
    charger('referentiel_unifie.js');
    const html = globalThis.window.refuMerHtml
      ? globalThis.window.refuMerHtml({ mode: 'progression', mer: '', modifiable: true,
        mers: [], objectifs_mer: true })
      : null;
    if (html === null) {
      expect(lire('static/referentiel_unifie.js')).toMatch(/objectifs traités en MER de ce référentiel/);
      return;
    }
    expect(html).toMatch(/<option value="" selected>objectifs traités en MER de ce référentiel<\/option>/);
  });
});
