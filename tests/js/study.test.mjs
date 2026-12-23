/** Flags on single questions. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createStore, Keys } from '../../web/assets/js/core/storage.js';
import { isFlagged, loadFlags, setFlag } from '../../web/assets/js/core/study.js';

const memory = () => createStore({ backend: null });

test('flags are kept per deck and can be taken off', () => {
  const store = memory();
  assert.equal(setFlag(store, 'python', 'q1', true), true);
  setFlag(store, 'python', 'q1', true);
  setFlag(store, 'python', 'q2', true);
  setFlag(store, 'custom:mine', 'q1', true);
  assert.deepEqual(loadFlags(store), { python: ['q1', 'q2'], 'custom:mine': ['q1'] });
  assert.ok(isFlagged(loadFlags(store), 'python', 'q2') && !isFlagged(loadFlags(store), 'constructor', 'name'));
  setFlag(store, 'custom:mine', 'q1', false);
  assert.deepEqual(loadFlags(store), { python: ['q1', 'q2'] });
});

test('damaged flags are dropped', () => {
  const store = memory();
  store.set(Keys.flags, { a: 'q1', b: [1, null, 'q2', 'q2'], c: [] });
  assert.deepEqual(loadFlags(store), { b: ['q2'] });
  store.set(Keys.flags, ['a']);
  assert.deepEqual(loadFlags(store), {});
});
