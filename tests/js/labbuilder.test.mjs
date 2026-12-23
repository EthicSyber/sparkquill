/** The lab builder's draft (labdraft.js) and the labs saved in the browser (labstore.js), tried with every published lab. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readdir, readFile } from 'node:fs/promises';
import { checkLab, validateLab } from '../../web/assets/js/core/lab.js';
import {
  PLACES,
  blankLab,
  blankObjective,
  freeId,
  playable,
  removeObjective,
  repairDraft,
  splitAnswers,
  toDraft,
  toLab,
  tryObjectives,
} from '../../web/assets/js/core/labdraft.js';
import { deleteCustomLab, findLab, labToJson, loadCustomLabs, parseLabText, saveCustomLab } from '../../web/assets/js/core/labstore.js';
import { Keys, createStore, recordLabResult } from '../../web/assets/js/core/storage.js';
import { ErrorCode } from '../../web/assets/js/core/errors.js';

const LABS = new URL('../../labs/', import.meta.url);
const texts = {};
for (const file of (await readdir(LABS)).filter((f) => f.endsWith('.json'))) texts[file] = await readFile(new URL(file, LABS), 'utf8');
const labs = Object.entries(texts).map(([file, text]) => validateLab(JSON.parse(text), { source: file }));

const memory = () => {
  const map = new Map();
  return createStore({ backend: { getItem: (k) => map.get(k) ?? null, setItem: (k, v) => map.set(k, v), removeItem: (k) => map.delete(k) } });
};
const fresh = () => ({
  ...blankLab(),
  title: 'My lab',
  briefing: 'Look.',
  objectives: [{ ...blankObjective(), id: 'read', task: 'Read it.', acceptText: 'cat notes.txt' }],
  files: [{ path: '/home/analyst/notes.txt', kind: 'text', content: 'hello', size: '', modified: '', owner: '', mode: '', hidden: false }],
});

test('every published lab survives the builder unchanged', () => {
  for (const lab of labs) {
    assert.ok(PLACES.includes(`${lab.platform}/${lab.shell}`), lab.id);
    const draft = repairDraft(JSON.parse(JSON.stringify(toDraft(lab))));
    assert.deepEqual(validateLab(toLab(draft)), lab, lab.id);
  }
});

test('an exported lab has the same text as the Python package writes', () => {
  for (const id of ['bash-basics', 'cmd-basics', 'windows-powershell-triage']) assert.equal(labToJson(labs.find((l) => l.id === id)), texts[`${id}.json`], id);
});

test("every published lab passes the builder's own test run", () => {
  for (const lab of labs) {
    for (const { id, problems } of tryObjectives(lab)) assert.deepEqual(problems, [], `${lab.id}: ${id}`);
  }
});

test('the test run explains what is wrong', () => {
  const lab = (objectives) => validateLab({ ...toLab(fresh()), objectives });
  const problems = (...objectives) => tryObjectives(lab(objectives)).flatMap((o) => o.problems);
  assert.deepEqual(problems({ id: 'a', task: 'Read it.', accept: ['cat notes.txt'] }), []);
  assert.match(problems({ id: 'a', task: 'Find x.', accept: ['grep x notes.txt'] })[0], /finds nothing in the files/);
  assert.match(problems({ id: 'a', task: 'Read it.', accept: ['cat nope'] })[0], /does not solve it\. It prints: cat: nope/);
  assert.match(problems({ id: 'a', task: 'Tidy up.', accept: ['sync'] })[0], /Nothing is printed/);
  assert.equal(problems({ id: 'a', task: 'One.', accept: ['id'], output: 'x' }, { id: 'b', task: 'Two.', accept: ['uptime', 'id'], output: 'y' }).length, 0);
  assert.match(problems({ id: 'a', task: 'Any.', match: 'regex', accept: ['a+'], output: 'x' })[0], /needs a hint/);
});

test('a half-written lab can be tried already', () => {
  const draft = fresh();
  draft.title = '';
  draft.host = 'not a host!';
  draft.objectives.push(blankObjective());
  draft.commands.push({ acceptText: '', match: 'command', caseMode: '', in: '', output: '', cwd: '' });
  assert.ok(checkLab(toLab(draft)).issues.length >= 4);
  const lab = playable(toLab(draft));
  assert.deepEqual(
    lab.objectives.map((o) => o.task),
    ['Read it.'],
  );
  assert.equal(playable(toLab(blankLab())).objectives.length, 1);
});

test('new objectives get ids that are free, and typed numbers are checked', () => {
  const draft = fresh();
  assert.equal(freeId(draft), 't1');
  draft.objectives[0].id = 't1';
  draft.objectives.push({ ...draft.objectives[0], id: freeId(draft), acceptText: 'ls', after: 't1' });
  assert.deepEqual(
    toLab(draft).objectives.map((o) => [o.id, o.after]),
    [
      ['t1', undefined],
      ['t2', 't1'],
    ],
  );
  removeObjective(draft, draft.objectives[0]);
  assert.deepEqual(
    toLab(draft).objectives.map((o) => [o.id, o.after]),
    [['t2', undefined]],
  );
  draft.timeLimit = '1 minute';
  assert.deepEqual(
    checkLab(toLab(draft)).issues.map((i) => i.path),
    ['timeLimit'],
  );
});

test('answers of several lines are parted by ---', () => {
  assert.deepEqual(splitAnswers('ls\n\nls -a'), ['ls', 'ls -a']);
  assert.deepEqual(splitAnswers('def f():\n    return 1\n---\n'), ['def f():\n    return 1']);
  const lab = validateLab({
    ...toLab(fresh()),
    platform: 'any',
    shell: 'python',
    files: undefined,
    objectives: [{ id: 'f', task: 'f', match: 'code', explanation: 'x', accept: ['def f():\n    return 1', 'f = 1'] }],
  });
  assert.deepEqual(validateLab(toLab(toDraft(lab))), lab);
  assert.deepEqual(tryObjectives(lab)[0].problems, []);
});

test('a damaged draft is repaired', () => {
  const draft = repairDraft({ title: 5, briefing: 'ok', objectives: [{ task: 'x', hint: null }, 'junk'], files: 'none', place: 'beos/tcsh' });
  assert.equal(draft.title, '');
  assert.equal(draft.briefing, 'ok');
  assert.equal(draft.objectives.length, 2);
  assert.equal(draft.objectives[0].hint, '');
  assert.deepEqual(draft.files, []);
  assert.equal(draft.place, PLACES[0]);
  assert.equal(repairDraft(null).objectives.length, 1);
});

test('labs are saved, found, played apart from published ones, and deleted', async () => {
  const store = memory();
  saveCustomLab(store, toLab(fresh()));
  assert.deepEqual(Object.keys(loadCustomLabs(store)), ['my-lab']);
  assert.equal((await findLab('custom:my-lab', { store })).title, 'My lab');
  await assert.rejects(findLab('custom:gone', { store }), (e) => e.code === ErrorCode.LAB_NOT_FOUND);
  recordLabResult(store, { labId: 'custom:my-lab', complete: true, done: 1, total: 1 }, 5);
  recordLabResult(store, { labId: 'my-lab', complete: true, done: 1, total: 1 }, 9);
  store.set(Keys.customLabs, { ...store.get(Keys.customLabs), broken: { schema: 'x' } });
  assert.deepEqual(Object.keys(loadCustomLabs(store)), ['my-lab']);
  assert.equal(deleteCustomLab(store, 'my-lab'), true);
  assert.deepEqual(Object.keys(store.get(Keys.labResults)), ['my-lab']);
  assert.deepEqual(loadCustomLabs(store), {});
});

test('only SparkQuill labs are imported', () => {
  assert.equal(parseLabText(labToJson(validateLab(toLab(fresh())))).id, 'my-lab');
  assert.throws(
    () => parseLabText('{nope'),
    (e) => e.code === ErrorCode.IMPORT_INVALID || /not valid JSON/.test(e.message),
  );
  assert.throws(() => parseLabText('{"schema": "sparkquill.deck/1"}'), /not a SparkQuill lab/);
  assert.throws(() => parseLabText('  '), /empty/);
});
