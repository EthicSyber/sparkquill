/**
 * Speed runs: a ladder of commands against the clock. No DOM and no timer here:
 * the page (pages/speedrun.js) owns the clock and says how many seconds are left.
 *
 * Rules
 * - Rungs go up through four levels; inside a level the order is shuffled.
 * - A right answer scores 100 × level, plus 5 for each whole second left, times
 *   the combo multiplier (see COMBOS).
 * - A wrong answer ends the combo, and the clock keeps running.
 * - Running out of time or skipping costs a life and shows the answer. Three lives.
 * - Practice runs have no clock, so no time bonus, and stay off the leaderboard.
 *
 * The ladders are in assets/speedrun/ladders.json; src/sparkquill/speedrun.py
 * checks them in full at build time.
 */
import { InvalidArgumentError, SpeedrunError } from './errors.js';
import { isMatch } from './matching.js';
import { createRng, newSeed, shuffled } from './random.js';

export const LADDER_FORMAT = 'sparkquill.speedrun/1';
export const LIVES = 3;
/** Seconds for one command, by level. */
export const LEVEL_SECONDS = Object.freeze([20, 25, 35, 45]);
export const LEVEL_NAMES = Object.freeze(['warm-up', 'daily work', 'on call', 'boss level']);
export const LEVEL_POINTS = 100;
export const SECOND_POINTS = 5;
/** [right answers in a row, multiplier], best first. */
export const COMBOS = Object.freeze([
  [10, 4],
  [6, 3],
  [3, 2],
]);
export const BOARD_SIZE = 10;
export const MAX_NAME = 16;
const DEFAULT_NAME = 'player';

/** Check the parsed ladders.json enough to play it; throws SpeedrunError listing the problems. */
export function validateLadders(data) {
  const issues = [];
  const bad = (path, message) => issues.push({ path, message });
  const isText = (v) => typeof v === 'string' && v.trim() !== '';
  if (!data || data.format !== LADDER_FORMAT) bad('format', `must be "${LADDER_FORMAT}"`);
  else if (!Array.isArray(data.ladders) || data.ladders.length === 0) bad('ladders', 'must be a non-empty list');
  else {
    data.ladders.forEach((ladder, i) => {
      const where = `ladders[${i}]`;
      for (const key of ['id', 'title', 'description', 'shell', 'prompt']) if (!isText(ladder?.[key])) bad(`${where}.${key}`, 'must be a non-empty string');
      if (!Array.isArray(ladder?.rungs) || ladder.rungs.length === 0) {
        bad(`${where}.rungs`, 'must be a non-empty list');
        return;
      }
      ladder.rungs.forEach((rung, n) => {
        const at = `${where}.rungs[${n}]`;
        if (!isText(rung?.task)) bad(`${at}.task`, 'must be a non-empty string');
        if (!LEVEL_SECONDS[rung?.level - 1]) bad(`${at}.level`, 'must be 1, 2, 3 or 4');
        if (!Array.isArray(rung?.accept) || !rung.accept.length || !rung.accept.every(isText)) bad(`${at}.accept`, 'must list at least one command');
      });
    });
  }
  if (issues.length) throw new SpeedrunError('The speed-run ladders are damaged.', issues);
  return data;
}

/** The multiplier for this many right answers in a row. */
export function multiplier(combo) {
  return COMBOS.find(([need]) => combo >= need)?.[1] ?? 1;
}

/** Points for a right answer; `combo` counts it. */
export function points(level, secondsLeft, combo) {
  const left = Number.isFinite(secondsLeft) ? Math.max(0, Math.floor(secondsLeft)) : 0;
  return (level * LEVEL_POINTS + left * SECOND_POINTS) * multiplier(combo);
}

/** One run up a ladder. */
export class SpeedRun {
  constructor(ladder, { seed = newSeed(), practice = false } = {}) {
    if (!ladder || !Array.isArray(ladder.rungs) || !ladder.rungs.length) throw new InvalidArgumentError('SpeedRun needs a ladder with rungs.');
    const rng = createRng(seed);
    this.ladder = ladder;
    this.practice = Boolean(practice);
    this.rungs = LEVEL_SECONDS.flatMap((_, i) =>
      shuffled(
        ladder.rungs.filter((r) => r.level === i + 1),
        rng,
      ),
    );
    this.index = 0;
    this.lives = LIVES;
    this.score = 0;
    this.combo = 0;
    this.bestCombo = 0;
    this.solved = 0;
    this.wrong = 0;
    /** What happened on each finished rung: { rung, result: 'right' | 'timeout' | 'skip', points }. */
    this.log = [];
  }

  get over() {
    return this.lives === 0 || this.index >= this.rungs.length;
  }

  /** The command to type now, or null when the run is over. */
  get rung() {
    return this.over ? null : this.rungs[this.index];
  }

  /** Seconds for this rung, or null without a clock. */
  get seconds() {
    return this.practice || this.over ? null : LEVEL_SECONDS[this.rung.level - 1];
  }

  /** Check a typed command: { result: 'right', points, multiplier } moves on, { result: 'wrong' } does not. */
  answer(text, secondsLeft = 0) {
    const rung = this.#current();
    if (!isMatch(text, rung.accept, rung.match, this.ladder.caseSensitive ?? null)) {
      this.combo = 0;
      this.wrong += 1;
      return { result: 'wrong' };
    }
    this.combo += 1;
    this.bestCombo = Math.max(this.bestCombo, this.combo);
    const earned = points(rung.level, this.practice ? 0 : secondsLeft, this.combo);
    this.score += earned;
    this.solved += 1;
    this.#next(rung, 'right', earned);
    return { result: 'right', points: earned, multiplier: multiplier(this.combo) };
  }

  /** The clock ran out ('timeout') or the player gave up on this one ('skip'). */
  miss(result = 'timeout') {
    if (result !== 'timeout' && result !== 'skip') throw new InvalidArgumentError(`Unknown way to miss a rung: ${JSON.stringify(result)}.`);
    const rung = this.#current();
    this.combo = 0;
    this.lives -= 1;
    this.#next(rung, result, 0);
    return { result, answer: rung.accept[0] };
  }

  results() {
    const cleared = this.index >= this.rungs.length && this.lives > 0;
    return {
      ladderId: this.ladder.id,
      practice: this.practice,
      score: this.score,
      solved: this.solved,
      total: this.rungs.length,
      wrong: this.wrong,
      lives: this.lives,
      bestCombo: this.bestCombo,
      cleared,
      /** The whole ladder on the clock with every life left. */
      clean: cleared && !this.practice && this.lives === LIVES,
      missed: this.log.filter((x) => x.result !== 'right').map((x) => x.rung),
    };
  }

  #current() {
    if (this.over) throw new InvalidArgumentError('This speed run is over.', { hint: 'Start a new run.' });
    return this.rung;
  }

  #next(rung, result, earned) {
    this.log.push({ rung, result, points: earned });
    this.index += 1;
  }
}

/* ------------------------------------------------------------- leaderboard */

/** A player name: one line, trimmed, at most MAX_NAME characters. */
export function cleanName(name) {
  const text = typeof name === 'string' ? name.replace(/\s+/g, ' ').trim() : '';
  return Array.from(text).slice(0, MAX_NAME).join('').trim() || DEFAULT_NAME;
}

/** The saved leaderboards, with anything damaged left out: { name, boards: { ladderId: [run] } }. */
export function loadBoards(raw) {
  const out = { name: cleanName(raw?.name), boards: {} };
  const whole = (n) => Number.isInteger(n) && n >= 0;
  for (const [id, runs] of Object.entries(raw?.boards && typeof raw.boards === 'object' ? raw.boards : {})) {
    if (!Array.isArray(runs)) continue;
    out.boards[id] = runs
      .filter((r) => r && whole(r.score) && whole(r.solved) && whole(r.combo) && typeof r.day === 'string')
      .map((r) => ({ name: cleanName(r.name), score: r.score, solved: r.solved, combo: r.combo, day: r.day.slice(0, 10) }))
      .sort((a, b) => b.score - a.score)
      .slice(0, BOARD_SIZE);
  }
  return out;
}

/**
 * Put a run on its ladder's leaderboard. Returns { state, place }: `place` counts
 * from 1, or is null when the run did not make the list. On a tie the older run
 * stays ahead.
 */
export function addToBoard(state, results, name, day) {
  const next = { name: cleanName(name), boards: { ...state.boards } };
  if (results.practice || !results.score) return { state: next, place: null };
  const runs = [...(next.boards[results.ladderId] ?? [])];
  const at = runs.filter((r) => r.score >= results.score).length;
  runs.splice(at, 0, { name: next.name, score: results.score, solved: results.solved, combo: results.bestCombo, day });
  next.boards[results.ladderId] = runs.slice(0, BOARD_SIZE);
  return { state: next, place: at < BOARD_SIZE ? at + 1 : null };
}
