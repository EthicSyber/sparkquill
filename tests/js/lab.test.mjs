/**
 * Terminal Lab: validation and the simulated shell must agree with Python
 * (tests/fixtures/labs/, written by scripts/make_fixtures.py), and every
 * published lab in labs/ must be finishable.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import {
  validateLab,
  checkLab,
  LabSession,
  COMMON_COMMANDS,
  LAB_KEYS,
  OBJECTIVE_KEYS,
  COMMAND_KEYS,
  PLATFORMS,
  SHELLS,
  LAB_LIMITS,
  validateLabCatalog,
  prompt,
  notFound,
  IOS_SUBMODES,
} from '../../web/assets/js/core/lab.js';
import { IosConfig, sectionHeads, understand } from '../../web/assets/js/core/iosconf.js';
import { indentProblem, needsMore, sameBlock } from '../../web/assets/js/core/labcode.js';
import { FILE_KEYS, FS_LIMITS } from '../../web/assets/js/core/labfs.js';
import { LabValidationError, LabStateError, ErrorCode } from '../../web/assets/js/core/errors.js';

const FIX = new URL('../fixtures/labs/', import.meta.url);
const LABS = new URL('../../labs/', import.meta.url);
const read = async (url) => JSON.parse(await readFile(url, 'utf8'));
const expected = await read(new URL('expected.json', FIX));
const sim = await read(new URL('sim.json', FIX));

test('every invalid lab fixture gives exactly the Python issues', async () => {
  const names = (await readdir(new URL('invalid/', FIX))).filter((f) => f.endsWith('.json'));
  assert.ok(names.length >= 15);
  for (const file of names) {
    const key = `invalid/${file.replace(/\.json$/, '')}`;
    const raw = await read(new URL(`invalid/${file}`, FIX));
    const { lab, issues } = checkLab(raw);
    assert.equal(lab, null, key);
    assert.deepEqual(issues, expected[key], key);
    assert.throws(
      () => validateLab(raw),
      (e) => e instanceof LabValidationError && e.code === ErrorCode.LAB_INVALID,
      key,
    );
  }
});

test('every valid lab fixture normalises to exactly the Python result', async () => {
  for (const file of await readdir(new URL('valid/', FIX))) {
    const key = `valid/${file.replace(/\.json$/, '')}`;
    assert.deepEqual(validateLab(await read(new URL(`valid/${file}`, FIX))), expected[key], key);
  }
});

test('the simulated shell answers every line exactly like Python', async () => {
  for (const [shell, words] of Object.entries(sim.commonCommands)) {
    assert.deepEqual([...COMMON_COMMANDS[shell]].sort(), words, shell);
  }
  assert.deepEqual(
    IOS_SUBMODES.map((m) => [...m]),
    sim.iosSubmodes,
  );
  assert.ok(sim.runs.length >= 4);
  for (const run of sim.runs) {
    const session = LabSession.create(expected[run.lab]);
    assert.equal(session.prompt, run.steps[0].prompt, run.lab);
    for (const step of run.steps.slice(1)) {
      const reply = session.run(step.input);
      assert.deepEqual(reply, step.reply, `${run.lab}: ${step.input}`);
      assert.equal(session.prompt, step.prompt, `${run.lab}: prompt after ${step.input}`);
      assert.deepEqual(session.done, step.done, `${run.lab}: done after ${step.input}`);
      assert.equal(session.state.hints, step.hints, `${run.lab}: hints after ${step.input}`);
      assert.equal(session.state.misses, step.misses, `${run.lab}: misses after ${step.input}`);
    }
  }
});

test('Tab completes exactly like Python', () => {
  assert.ok(sim.tabs.length > 40);
  for (const tab of sim.tabs) {
    const session = LabSession.create(expected[tab.lab]);
    for (const line of tab.before) session.run(line);
    assert.deepEqual(session.complete(tab.line), { line: tab.result, choices: tab.choices }, `${tab.lab}: ${tab.line}`);
  }
});

test('lab keys and enums match schema/lab.schema.json', async () => {
  const schema = await read(new URL('../../schema/lab.schema.json', import.meta.url));
  assert.deepEqual(Object.keys(schema.properties), [...LAB_KEYS]);
  assert.deepEqual(Object.keys(schema.$defs.objective.properties), [...OBJECTIVE_KEYS]);
  assert.deepEqual(Object.keys(schema.$defs.command.properties), [...COMMAND_KEYS]);
  assert.deepEqual(Object.keys(schema.$defs.file.properties), [...FILE_KEYS]);
  assert.equal(schema.properties.files.maxItems, FS_LIMITS.maxFiles);
  assert.equal(schema.$defs.file.properties.content.maxLength, FS_LIMITS.maxContent);
  assert.equal(schema.$defs.file.properties.size.maximum, FS_LIMITS.maxSize);
  assert.deepEqual(schema.properties.platform.enum, [...PLATFORMS]);
  assert.deepEqual(schema.properties.shell.enum, [...SHELLS]);
  assert.equal(schema.properties.timeLimit.minimum, LAB_LIMITS.minTimeLimit);
  assert.equal(schema.properties.timeLimit.maximum, LAB_LIMITS.maxTimeLimit);
  assert.equal(schema.properties.objectives.maxItems, LAB_LIMITS.maxObjectives);
  assert.equal(schema.properties.commands.maxItems, LAB_LIMITS.maxCommands);
});

test('a session times out, refuses input, and restores', () => {
  const session = LabSession.create(expected['valid/bash']);
  assert.equal(session.timeLimit, 120);
  assert.equal(LabSession.create(expected['valid/bash'], { timed: false }).timeLimit, null);
  session.run('ps aux');
  const again = LabSession.restore(expected['valid/bash'], session.toJSON());
  assert.deepEqual(again.done, ['procs']);
  session.expire();
  assert.ok(session.isOver && session.results().timedOut);
  assert.throws(() => session.run('ls'), LabStateError);
  assert.throws(() => LabSession.restore(expected['valid/zsh'], again.toJSON()), LabStateError);
  assert.throws(() => LabSession.restore(expected['valid/bash'], { ...again.toJSON(), done: ['nope'] }), LabStateError);
});

test('prompts and not-found errors look like each real shell', () => {
  const lab = { shell: 'bash', platform: 'linux', user: 'root' };
  assert.equal(prompt(lab, '/root'), 'root@sparkbox:/root# ');
  assert.equal(notFound('cmd', 'x'), "'x' is not recognized as an internal or external command,\noperable program or batch file.");
});

/** Type the IOS commands a learner would use to reach an EXEC or global config mode. */
function walkTo(session, mode) {
  const steps = { 'config>#': 'end', 'config>>': 'end', '#>>': 'disable', '>>#': 'enable', '>>(config)#': 'enable', '#>(config)#': 'configure terminal' };
  for (let i = 0; i < 3; i += 1) {
    const here = session.state.cwd;
    if (here === mode || !['>', '#', '(config)#'].includes(mode)) return;
    const config = !['>', '#'].includes(here);
    if (mode === '(config)#' && config) return;
    session.run(steps[`${config ? 'config' : here}>${mode}`]);
  }
}

test('published labs are valid, named by id, listed by platform and finishable', async () => {
  const files = (await readdir(LABS)).filter((f) => f.endsWith('.json'));
  assert.ok(files.length >= 7);
  const shells = new Set();
  for (const file of files) {
    const lab = validateLab(await read(new URL(file, LABS)), { source: file });
    assert.equal(file, `${lab.id}.json`);
    shells.add(lab.shell);
    const session = LabSession.create(lab);
    for (const obj of lab.objectives) {
      if (obj.match === 'regex') continue;
      if (lab.shell === 'ios' && obj.in !== undefined) walkTo(session, obj.in);
      const reply = session.run(obj.accept[0]);
      assert.deepEqual(reply.completed, [obj.id], `${file}: ${obj.accept[0]}`);
      assert.ok(reply.output || obj.cwd || obj.explanation, `${file}: objective ${obj.id} prints, moves or explains`);
    }
    for (const obj of lab.objectives.filter((o) => o.match === 'regex')) {
      assert.ok(
        obj.hint && (obj.output || obj.explanation || lab.files),
        `${file}: regex objective ${obj.id} needs a hint, and an output, an explanation or files`,
      );
    }
  }
  assert.deepEqual([...shells].sort(), [...SHELLS].sort());
});

test('the lab catalog is validated', () => {
  assert.throws(
    () => validateLabCatalog({ schema: 'x', labs: [] }),
    (e) => e.code === ErrorCode.CATALOG_INVALID,
  );
  const ok = validateLabCatalog({ schema: 'sparkquill.labs/1', labs: [{ id: 'a', file: 'a.json', title: 'A', platform: 'linux', shell: 'bash' }] });
  assert.equal(ok.labs[0].objectives, 0);
  assert.deepEqual(ok.labs[0].guides, []);
  const withGuide = (url) =>
    validateLabCatalog({
      schema: 'sparkquill.labs/1',
      labs: [{ id: 'a', file: 'a.json', title: 'A', platform: 'linux', shell: 'bash', guides: [{ title: 'NAT', url }] }],
    });
  assert.equal(withGuide('academy/networking-reference/nat-and-pat.html').labs[0].guides[0].title, 'NAT');
  assert.throws(
    () => withGuide('https://example.org/x.html'),
    (e) => e.code === ErrorCode.CATALOG_INVALID,
  );
});

test('IOS configurations change and print exactly like in Python', async () => {
  const f = await read(new URL('iosconf.json', FIX));
  for (const c of f.read) assert.deepEqual(understand(c.kind, c.line), c.result, `${c.kind}: ${c.line}`);
  const config = new IosConfig(f.start);
  assert.deepEqual(config.unknown, []);
  let heads = [];
  for (const step of f.steps) {
    const done = config.apply(step.typed, heads);
    assert.deepEqual(done, step.result, step.typed);
    heads = done ? done.heads : heads;
    assert.equal(config.text({ everything: true }), step.text, step.typed);
  }
  assert.equal(config.text(), f.plain);
  for (const c of f.shows) assert.equal(config.show(c.typed), c.output, c.typed);
  for (const c of f.heads) assert.deepEqual(sectionHeads(c.line), c.heads, c.line);
});

test('unfinished code and Python blocks are read exactly like Python does', async () => {
  const { more, blocks } = await read(new URL('code.json', FIX));
  for (const c of more) assert.equal(needsMore(c.shell, c.text), c.more, `${c.shell}: ${JSON.stringify(c.text)}`);
  for (const c of blocks) {
    assert.equal(sameBlock(c.typed, c.accepted, c.case), c.same, JSON.stringify(c.typed));
    assert.equal(indentProblem(c.typed), c.problem, JSON.stringify(c.typed));
  }
});
