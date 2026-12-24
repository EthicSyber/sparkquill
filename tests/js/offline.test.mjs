import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CHOICES, percentOf, problemText, readSizes, sizeText, stateText } from '../../web/assets/js/core/offline.js';

const sizes = { core: { bytes: 7_300_000, download: 2_000_000 }, all: { bytes: 61_500_000, download: 14_200_000 } };
const idle = { want: null, saved: null, progress: null, problem: null };

test('sizes are read from offline.json, and a damaged list is refused', () => {
  assert.deepEqual(readSizes({ format: 'sparkquill.offline/1', sizes }), sizes);
  for (const list of [null, [], {}, { format: 'other/1', sizes }, { format: 'sparkquill.offline/1', sizes: { core: sizes.core } }]) {
    assert.throws(() => readSizes(list), { code: 'SQ_OFFLINE' });
  }
});

test('sizes and progress in words', () => {
  assert.deepEqual([0, 850_000, 1_998_691, 61_539_701].map(sizeText), ['1 KB', '850 KB', '2.0 MB', '62 MB']);
  assert.deepEqual(
    [
      { done: 0, total: 0 },
      { done: 1, total: 3 },
      { done: 5, total: 3 },
    ].map(percentOf),
    [0, 33, 100],
  );
});

test('every state has its own line, and an unknown problem still says something', () => {
  const saved = { version: '1.2.3', choice: 'core', files: 3, bytes: 7_300_000 };
  assert.match(stateText(idle), /^Nothing is saved yet/);
  assert.equal(stateText({ ...idle, want: 'core' }), 'Starting…');
  assert.equal(stateText({ ...idle, want: 'core', progress: { done: 1, total: 2 } }), 'Saving…');
  assert.equal(stateText({ ...idle, want: 'core', saved, progress: { done: 1, total: 2 } }), 'Updating the offline copy…');
  assert.equal(stateText({ ...idle, want: 'core', saved }), `Ready to use offline: ${CHOICES[0].name}, version 1.2.3, 7.3 MB on this device.`);
  assert.match(stateText({ ...idle, want: 'all', saved, problem: 'full' }), /free space/);
  assert.equal(problemText('constructor'), problemText('storage'));
});
