/** The speed-run rules, on a small ladder and on the shipped ones. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import {
  BOARD_SIZE,
  LEVEL_SECONDS,
  SpeedRun,
  addToBoard,
  cleanName,
  loadBoards,
  multiplier,
  points,
  validateLadders,
} from '../../web/assets/js/core/speedrun.js';
import { InvalidArgumentError, SpeedrunError } from '../../web/assets/js/core/errors.js';

const shipped = JSON.parse(await readFile(new URL('../../web/assets/speedrun/ladders.json', import.meta.url), 'utf8'));
const rung = (level, n) => ({ level, task: `task ${n}`, accept: [`cmd ${n}`, `other ${n}`], note: 'why' });
const LADDER = {
  id: 'demo',
  title: 'Demo',
  description: 'd',
  shell: 'bash',
  prompt: '$',
  caseSensitive: true,
  rungs: [rung(1, 1), rung(1, 2), rung(2, 3), rung(3, 4), rung(4, 5)],
};

test('every answer on every shipped ladder is right, and a perfect run is clean', () => {
  validateLadders(shipped);
  for (const ladder of shipped.ladders) {
    const run = new SpeedRun(ladder, { seed: 7 });
    while (!run.over) {
      const { rung: now } = run;
      for (const answer of now.accept) assert.equal(new SpeedRun({ ...ladder, rungs: [now] }).answer(answer).result, 'right', `${ladder.id}: ${answer}`);
      assert.equal(run.seconds, LEVEL_SECONDS[now.level - 1]);
      run.answer(now.accept[0], 10);
    }
    const r = run.results();
    assert.ok(r.cleared && r.clean && r.solved === ladder.rungs.length && r.bestCombo === r.solved && r.missed.length === 0);
  }
});

test('Cisco commands can be shortened, and Linux commands care about capitals', () => {
  const find = (id, text) => {
    const ladder = shipped.ladders.find((l) => l.id === id);
    return (typed) => new SpeedRun({ ...ladder, rungs: ladder.rungs.filter((r) => r.accept.includes(text)) }).answer(typed).result;
  };
  const brief = find('cisco-ios', 'show ip interface brief');
  assert.equal(brief('sh ip int br'), 'right');
  assert.equal(brief('sh ip int'), 'wrong');
  assert.equal(find('cisco-ios', 'write memory')('wr'), 'right');
  assert.equal(find('linux-files', 'pwd')('PWD'), 'wrong');
  assert.equal(find('powershell', 'get-service')('Get-Service'), 'right');
});

test('levels go up, and the order inside a level depends on the seed only', () => {
  const order = (seed) => new SpeedRun(shipped.ladders[0], { seed }).rungs.map((r) => r.task);
  assert.deepEqual(order(1), order(1));
  assert.notDeepEqual(order(1), order(2));
  const levels = new SpeedRun(shipped.ladders[0], { seed: 3 }).rungs.map((r) => r.level);
  assert.deepEqual(levels, [...levels].sort());
});

test('points: level, whole seconds left, combo', () => {
  assert.deepEqual([1, 2, 3, 5, 6, 9, 10, 40].map(multiplier), [1, 1, 2, 2, 3, 3, 4, 4]);
  assert.equal(points(1, 9.9, 1), 145);
  assert.equal(points(4, 20, 10), 2000);
  assert.equal(points(2, -3, 1), 200);
  assert.equal(points(2, NaN, 1), 200);
});

test('a wrong answer ends the combo; a miss costs a life and shows the answer', () => {
  const run = new SpeedRun(LADDER, { seed: 1 });
  run.answer(run.rung.accept[0], 0);
  assert.equal(run.combo, 1);
  assert.deepEqual(run.answer('nope', 5), { result: 'wrong' });
  assert.deepEqual([run.combo, run.lives, run.index, run.wrong], [0, 3, 1, 1]);
  const { rung: now } = run;
  assert.deepEqual(run.miss('timeout'), { result: 'timeout', answer: now.accept[0] });
  run.miss('skip');
  assert.equal(run.over, false);
  run.miss('skip');
  assert.ok(run.over && run.rung === null && run.seconds === null);
  const r = run.results();
  assert.ok(!r.cleared && !r.clean && r.lives === 0 && r.missed.length === 3 && r.solved === 1);
  assert.throws(() => run.answer('x'), InvalidArgumentError);
  assert.throws(() => new SpeedRun(LADDER).miss('nap'), InvalidArgumentError);
  assert.throws(() => new SpeedRun({ rungs: [] }), InvalidArgumentError);
});

test('losing the last life on the last rung is not a cleared ladder', () => {
  const run = new SpeedRun(LADDER, { seed: 1 });
  run.miss();
  run.miss();
  run.answer(run.rung.accept[0], 1);
  run.answer(run.rung.accept[0], 1);
  run.miss();
  assert.equal(run.results().cleared, false);
});

test('practice has no clock, no time bonus, no clean run and no leaderboard', () => {
  const run = new SpeedRun(LADDER, { seed: 1, practice: true });
  assert.equal(run.seconds, null);
  assert.equal(run.answer(run.rung.accept[1], 20).points, 100);
  while (!run.over) run.answer(run.rung.accept[0], 20);
  const r = run.results();
  assert.ok(r.cleared && !r.clean);
  assert.equal(addToBoard(loadBoards(null), r, 'ada', '2026-12-23').place, null);
});

test('the leaderboard keeps the best ten, older first on a tie, and survives damage', () => {
  let state = loadBoards(null);
  assert.deepEqual(state, { name: 'player', boards: {} });
  const run = (score) => ({ ladderId: 'demo', practice: false, score, solved: 3, bestCombo: 2 });
  const places = [];
  for (const score of [500, 900, 500, 0, 100, 100, 100, 100, 100, 100, 100, 100, 700]) {
    const out = addToBoard(state, run(score), `  p${score}  x `, '2026-12-23');
    state = out.state;
    places.push(out.place);
  }
  assert.deepEqual(places, [1, 1, 3, null, 4, 5, 6, 7, 8, 9, 10, null, 2]);
  assert.equal(state.boards.demo.length, BOARD_SIZE);
  assert.equal(state.boards.demo[1].name, 'p700 x');
  assert.deepEqual(loadBoards(JSON.parse(JSON.stringify(state))), state);
  assert.deepEqual(
    loadBoards({ name: 4, boards: { a: 'x', b: [null, { score: -1 }, { name: 'n', score: 5, solved: 1, combo: 1, day: '2026-12-23T10' }] } }).boards,
    {
      b: [{ name: 'n', score: 5, solved: 1, combo: 1, day: '2026-12-23' }],
    },
  );
  assert.equal(cleanName('a\nb'.repeat(20)).length, 16);
});

test('a damaged ladder file is refused with every problem', () => {
  assert.throws(() => validateLadders({ format: 'x' }), SpeedrunError);
  assert.throws(
    () => validateLadders({ format: 'sparkquill.speedrun/1', ladders: [{ ...LADDER, title: '', rungs: [{ level: 9, task: 't', accept: [] }] }] }),
    (err) => err.issues.length === 3 && err.code === 'SQ_SPEEDRUN',
  );
});
