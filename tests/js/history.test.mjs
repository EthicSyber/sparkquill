import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHistory } from '../../web/assets/js/core/history.js';
import { reportUrl } from '../../web/assets/js/core/report.js';
import { sampleDeck } from './helpers.mjs';

test('undo and redo walk through the states', () => {
  const h = createHistory({ n: 0 });
  assert.equal(h.canUndo, false);
  assert.equal(h.undo(), null);
  h.record({ n: 1 });
  h.record({ n: 2 });
  assert.deepEqual(h.undo(), { n: 1 });
  assert.deepEqual(h.undo(), { n: 0 });
  assert.equal(h.canUndo, false);
  assert.deepEqual(h.redo(), { n: 1 });
  h.record({ n: 9 });
  assert.equal(h.redo(), null, 'a new change ends the redo');
  assert.deepEqual(h.undo(), { n: 1 });
});

test('typing in one field is one step, until you pause or move on', () => {
  const h = createHistory({ t: '' });
  h.record({ t: 'a' }, { key: 'title', now: 0 });
  h.record({ t: 'ab' }, { key: 'title', now: 900 });
  h.record({ t: 'abc' }, { key: 'title', now: 1800 });
  h.record({ t: 'abcd' }, { key: 'title', now: 4000 });
  h.record({ t: 'abcd', p: 'x' }, { key: 'prompt', now: 4100 });
  assert.deepEqual(h.undo(), { t: 'abcd' });
  assert.deepEqual(h.undo(), { t: 'abc' });
  assert.deepEqual(h.undo(), { t: '' });
});

test('nothing changed is not a step, an amendment neither, and old steps are dropped', () => {
  const h = createHistory({ n: 0 }, { limit: 3 });
  h.record({ n: 0 });
  assert.equal(h.canUndo, false);
  h.amend({ n: 0, id: 'saved' });
  assert.equal(h.canUndo, false);
  for (let n = 1; n <= 5; n += 1) h.record({ n });
  const seen = [];
  while (h.canUndo) seen.push(h.undo().n);
  assert.deepEqual(seen, [4, 3, 2]);
});

test('a problem report names the deck, the question and the version', () => {
  const deck = sampleDeck({ title: 'R&D: "ports"' });
  const question = { ...deck.questions[0], prompt: `Line one\n${'x'.repeat(5000)}` };
  const url = new URL(reportUrl(deck, question, '1.2.3'));
  assert.equal(url.origin + url.pathname, 'https://github.com/EthicSyber/sparkquill/issues/new');
  assert.equal(url.searchParams.get('title'), 'Question q1 in R&D: "ports"');
  const body = url.searchParams.get('body');
  assert.match(body, /^> Line one\n> x+…$/m);
  assert.match(body, /Deck: `sample`\nQuestion: `q1`\nSparkQuill: v1\.2\.3$/);
  assert.ok(url.href.length < 2000, 'short enough for every browser and for GitHub');
});
