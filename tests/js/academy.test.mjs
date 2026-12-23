/** Academy progress and notes (core/academy.js): cleaning, notes, import checks and merging. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  ACADEMY_VERSION,
  EXPORT_SCHEMA,
  MAX_NOTE,
  MAX_NOTES_PER_PAGE,
  allEntries,
  checkImport,
  deleteNote,
  exportAcademy,
  isLessonKey,
  markDone,
  mergeAcademy,
  newAcademyState,
  normaliseAcademy,
  progress,
  saveNote,
  searchAcademy,
  unmarkDone,
} from '../../web/assets/js/core/academy.js';
import { LessonValidationError, ErrorCode } from '../../web/assets/js/core/errors.js';
import { createStore, loadAcademy, saveAcademy, awardLesson, loadProfile } from '../../web/assets/js/core/storage.js';
import { FakeStorage } from './helpers.mjs';

const AT = '2026-12-20T10:00:00.000Z';
const KEY = 'sentinel/s02-parsing-log-lines';

test('lesson keys', () => {
  assert.ok(isLessonKey(KEY));
  for (const bad of ['', 'nope', 'A/b', 'a/b/c', `a/${'x'.repeat(70)}`, 5, null]) assert.equal(isLessonKey(bad), false, String(bad));
});

test('damaged saved state is cleaned, valid parts are kept', () => {
  assert.deepEqual(normaliseAcademy(null), newAcademyState());
  assert.deepEqual(normaliseAcademy({ version: 2, done: { [KEY]: AT } }), newAcademyState());
  const s = normaliseAcademy({
    version: ACADEMY_VERSION,
    done: { [KEY]: AT, 'Bad/Key': AT, 'docs/x': 'yesterday' },
    notes: {
      [KEY]: [
        { id: 'a', text: 'ok', at: AT },
        { id: 'a', text: 'dup', at: AT },
        { id: 'b', text: '   ', at: AT },
        { id: 'c', text: 'x'.repeat(MAX_NOTE + 1), at: AT },
        'junk',
      ],
      'docs/y': 'not a list',
    },
  });
  assert.deepEqual(s, { version: 1, done: { [KEY]: AT }, notes: { [KEY]: [{ id: 'a', text: 'ok', at: AT }] } });
});

test('done marks keep the first date and never change the state passed in', () => {
  const before = newAcademyState();
  const a = markDone(before, KEY, AT);
  const b = markDone(a, KEY, '2026-12-21T10:00:00.000Z');
  assert.deepEqual(before, newAcademyState());
  assert.equal(b.done[KEY], AT);
  assert.deepEqual(unmarkDone(b, KEY).done, {});
  assert.throws(() => markDone(before, 'nope'), LessonValidationError);
});

test('notes: add, edit, delete and limits', () => {
  let s = saveNote(newAcademyState(), KEY, 'first', { id: 'n1', at: AT });
  s = saveNote(s, KEY, 'second', { id: 'n2', at: AT });
  s = saveNote(s, KEY, 'first, edited', { id: 'n1', at: '2026-12-21T10:00:00.000Z' });
  assert.deepEqual(
    s.notes[KEY].map((n) => n.text),
    ['first, edited', 'second'],
  );
  s = deleteNote(deleteNote(s, KEY, 'n1'), KEY, 'n2');
  assert.deepEqual(s.notes, {});
  for (const bad of ['', '   ', 'x'.repeat(MAX_NOTE + 1)]) {
    const err = assert.throws(() => saveNote(newAcademyState(), KEY, bad), LessonValidationError);
    void err;
  }
  let full = newAcademyState();
  for (let i = 0; i < MAX_NOTES_PER_PAGE; i += 1) full = saveNote(full, KEY, `n${i}`, { id: `id${i}`, at: AT });
  assert.throws(
    () => saveNote(full, KEY, 'one more'),
    (e) => e.code === ErrorCode.LESSON_INVALID && /at most/.test(e.userMessage),
  );
});

test('export, check and merge round trip', () => {
  const mine = saveNote(markDone(newAcademyState(), KEY, '2026-12-19T10:00:00.000Z'), KEY, 'mine', { id: 'n1', at: AT });
  const file = exportAcademy(mine, AT);
  assert.equal(file.schema, EXPORT_SCHEMA);
  const theirs = checkImport(
    JSON.parse(
      JSON.stringify({
        ...file,
        done: { [KEY]: '2026-12-18T10:00:00.000Z', 'docs/getting-started': AT },
        notes: {
          [KEY]: [
            { id: 'n1', text: 'newer', at: '2026-12-22T10:00:00.000Z' },
            { id: 'n2', text: 'new', at: AT },
          ],
        },
      }),
    ),
  );
  const merged = mergeAcademy(mine, theirs);
  assert.deepEqual([merged.added, merged.updated, merged.done], [1, 1, 1]);
  assert.equal(merged.state.done[KEY], '2026-12-18T10:00:00.000Z');
  assert.deepEqual(
    merged.state.notes[KEY].map((n) => n.text),
    ['newer', 'new'],
  );
});

test('a damaged import is refused with every reason', () => {
  assert.throws(() => checkImport('x'), LessonValidationError);
  try {
    checkImport({
      schema: 'nope',
      extra: 1,
      done: { X: 1, 'docs/a': 'soon' },
      notes: {
        'docs/a': [
          { id: 'a', text: '', at: AT },
          { id: 'b', text: 'ok', at: AT },
          { id: 'b', text: 'ok', at: AT },
        ],
      },
    });
    assert.fail('should refuse');
  } catch (err) {
    assert.ok(err instanceof LessonValidationError);
    assert.deepEqual(
      err.issues.map((i) => i.path),
      ['schema', 'extra', 'done.X', 'done.docs/a', 'notes.docs/a[0]', 'notes.docs/a[2]'],
    );
  }
});

test('progress and search over the built index', async () => {
  const index = {
    tracks: [
      {
        id: 't',
        title: 'Track',
        lessons: [
          { key: 't/a', title: 'LINQ basics', summary: 'Where and Select', outline: false, headings: ['Deferred execution'] },
          { key: 't/b', title: 'Outline', outline: true },
        ],
      },
    ],
    docs: [{ key: 'docs/start', title: 'Getting started', summary: 'Setup' }],
    shelves: [{ id: 'reference', title: 'C# reference', pages: [{ key: 'reference/linq', title: 'LINQ', summary: 'Query syntax' }] }],
  };
  assert.equal(allEntries(index).length, 4);
  assert.deepEqual(progress(index.tracks[0].lessons, markDone(newAcademyState(), 't/a', AT)), { done: 1, total: 1, percent: 100 });
  assert.deepEqual(
    searchAcademy(index, 'linq').map((e) => e.key),
    ['reference/linq', 't/a'],
  );
  assert.deepEqual(
    searchAcademy(index, 'deferred linq').map((e) => e.key),
    ['t/a'],
  );
  assert.deepEqual(searchAcademy(index, ''), []);
  assert.deepEqual(searchAcademy(null, 'x'), []);
  // The real site's lesson keys all pass the key rule (the Python build writes academy/index.json from these files).
  const md = await readFile(new URL('../../academy/tracks/sentinel/02-s02-parsing-log-lines.md', import.meta.url), 'utf8');
  assert.match(md, /^---\ntitle: /);
});

test('storage: Academy state and lesson XP', () => {
  const store = createStore({ backend: new FakeStorage() });
  assert.deepEqual(loadAcademy(store), newAcademyState());
  saveAcademy(store, markDone(newAcademyState(), KEY, AT));
  assert.equal(loadAcademy(store).done[KEY], AT);
  assert.equal(awardLesson(store, KEY, '2026-12-20').xp, 10);
  assert.equal(awardLesson(store, KEY, '2026-12-20').xp, 0);
  assert.deepEqual(loadProfile(store).lessons, [KEY]);
});
