/** Color themes: the list, the stylesheet and the saved settings agree, and every theme can be read. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { THEMES, cleanSettings, loadSettings, saveSettings } from '../../web/assets/js/core/settings.js';
import { Keys, NAMESPACE, createStore } from '../../web/assets/js/core/storage.js';
import { FakeStorage } from './helpers.mjs';

const read = (file) => readFile(new URL(`../../web/assets/${file}`, import.meta.url), 'utf8');
const css = await read('css/sparkquill.css');

const colorsIn = (block) => Object.fromEntries([...block.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g)].map(([, name, value]) => [name, value]));
/** { neon: { bg: '#05060a', … }, … } from the blocks that set --bg. */
const themes = Object.fromEntries(
  [...css.matchAll(/\[data-theme='(\w+)'\] \{\n([^}]*)\}/g)].map(([, id, block]) => [id, colorsIn(block)]).filter(([, colors]) => colors.bg),
);

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
const mix = (over, under, share) => rgb(over).map((c, i) => c * share + rgb(under)[i] * (1 - share));
const luminance = (color) => {
  const [r, g, b] = color.map((c) => (c / 255 <= 0.04045 ? c / 255 / 12.92 : ((c / 255 + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
/** The WCAG contrast ratio of two [r, g, b] colors. */
const contrast = (a, b) => {
  const [dark, light] = [luminance(a), luminance(b)].sort((x, y) => x - y);
  return (light + 0.05) / (dark + 0.05);
};

const SURFACES = ['bg', 'bg-2', 'panel-solid', 'well', 'screen', 'screen-blue'];
const ACCENTS = ['cyan', 'cyan-bright', 'magenta', 'lime', 'amber', 'red', 'violet'];

test('every theme in the list is in the stylesheet, and sets every color', () => {
  assert.deepEqual(Object.keys(themes).sort(), THEMES.map((t) => t.id).sort());
  const names = Object.keys(themes.neon).filter((n) => !n.startsWith('tok-'));
  assert.ok(names.length >= SURFACES.length + ACCENTS.length + 4);
  for (const [id, colors] of Object.entries(themes)) for (const name of names) assert.ok(colors[name], `${id} has no --${name}`);
});

test('text can be read on every surface of every theme', () => {
  for (const [id, colors] of Object.entries(themes)) {
    const least = id === 'contrast' ? 7 : 4.5; // WCAG AAA and AA
    const texts = ['text', 'muted', ...ACCENTS, ...Object.keys(colors).filter((n) => n.startsWith('tok-'))];
    for (const surface of SURFACES) {
      for (const name of texts) {
        const ratio = contrast(rgb(colors[name]), rgb(colors[surface]));
        assert.ok(ratio >= least, `${id}: --${name} on --${surface} is ${ratio.toFixed(2)}`);
      }
      // Marked answers, tags and buttons: a color on a tint of itself.
      for (const name of ACCENTS) {
        const ratio = contrast(rgb(colors[name]), mix(colors[name], colors[surface], 0.12));
        assert.ok(ratio >= 4.5, `${id}: --${name} on its tint over --${surface} is ${ratio.toFixed(2)}`);
      }
    }
  }
});

test('charts stand out from the panel in every theme', () => {
  const series = [...css.matchAll(/--series: (#[0-9a-f]{6});/g)].map((m) => m[1]);
  assert.equal(series.length, 5);
  for (const [id, colors] of Object.entries(themes)) {
    for (const color of series) assert.ok(contrast(rgb(color), rgb(colors['panel-solid'])) >= 3, `${id}: ${color}`);
  }
});

test('right and wrong never look alike', () => {
  for (const [id, { lime, red, cyan }] of Object.entries(themes)) {
    const apart = (a, b) => Math.hypot(...rgb(a).map((c, i) => c - rgb(b)[i]));
    assert.ok(apart(lime, red) > 120, `${id}: right and wrong`);
    assert.ok(apart(cyan, red) > 90, `${id}: links and wrong`);
  }
});

test('colors outside the theme blocks come from the theme', () => {
  const rest = css.slice(css.indexOf('- base */'));
  for (const [, value] of Object.entries(themes.neon)) assert.ok(!rest.includes(value), `${value} is written out`);
  assert.deepEqual(
    [...new Set(rest.match(/rgb\([^)]*\)/g))].filter((c) => !/^rgb\((0 0 0|255 255 255) \//.test(c)),
    [],
  );
});

test('settings keep only what makes sense, and one change keeps the others', async () => {
  assert.deepEqual(cleanSettings({ theme: 'plaid', keys: 'no', other: 1 }), {});
  assert.deepEqual(cleanSettings(['amber']), {});
  const backend = new FakeStorage();
  const store = createStore({ backend });
  assert.deepEqual(loadSettings(store), { theme: 'neon', keys: true });
  saveSettings(store, { theme: 'amber' });
  saveSettings(store, { keys: false });
  assert.deepEqual(loadSettings(store), { theme: 'amber', keys: false });
  // guard.js can't import, so it spells out the key.
  assert.ok((await read('js/ui/guard.js')).includes(`'${NAMESPACE}${Keys.settings}'`));
});
