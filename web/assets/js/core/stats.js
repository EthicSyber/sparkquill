/**
 * Numbers for the statistics page, worked out from the finished runs (`history`) and the
 * question cards (core/study.js). Pure functions, no DOM. Both inputs come from browser
 * storage, so nothing in them is trusted.
 */
import { BOX_DAYS } from './study.js';
import { isPlainObject } from './schema.js';

/** Runs of a category that count as "lately" when its trend is worked out. */
const LATELY = 3;

const percentOf = (right, total) => (total ? Math.round((right / total) * 100) : null);
const isTally = (v) => Array.isArray(v) && v.length === 2 && v.every((n) => Number.isInteger(n) && n >= 0) && v[0] <= v[1] && v[1] > 0;

/** The finished runs, oldest first, without damaged entries. */
export function readRuns(history) {
  return (Array.isArray(history) ? history : [])
    .filter(
      (r) =>
        isPlainObject(r) &&
        typeof r.deckId === 'string' &&
        [r.score, r.total, r.percent].every((n) => Number.isFinite(n) && n >= 0) &&
        !Number.isNaN(Date.parse(r.finishedAt)),
    )
    .map((r) => ({
      deckId: r.deckId,
      title: typeof r.deckTitle === 'string' && r.deckTitle ? r.deckTitle : r.deckId,
      score: r.score,
      total: r.total,
      percent: r.percent,
      finishedAt: r.finishedAt,
      examMinutes: Number.isInteger(r.examMinutes) ? r.examMinutes : null,
      seconds: Number.isFinite(r.seconds) && Number.isInteger(r.clocked) && r.clocked > 0 ? r.seconds : null,
      clocked: Number.isInteger(r.clocked) ? r.clocked : 0,
      categories: new Map(isPlainObject(r.categories) ? Object.entries(r.categories).filter(([, v]) => isTally(v)) : []),
    }))
    .sort((a, b) => Date.parse(a.finishedAt) - Date.parse(b.finishedAt));
}

/** The score of each run, of one deck or all, and in one category or all: [{ run, right, total, percent }]. */
export function scoreTrend(runs, { deckId = '', category = '' } = {}) {
  return runs
    .filter((run) => (!deckId || run.deckId === deckId) && (!category || run.categories.has(category)))
    .map((run) => {
      const [right, total] = category ? run.categories.get(category) : [run.score, run.total];
      return { run, right, total, percent: category ? percentOf(right, total) : run.percent };
    });
}

/**
 * Each category of a deck, weakest first: { name, right, total, percent, change }. `change` compares
 * the last three runs with the ones before, in percentage points (null when there is nothing before).
 */
export function categoryStats(runs, deckId) {
  const mine = runs.filter((r) => r.deckId === deckId);
  const names = new Set(mine.flatMap((r) => [...r.categories.keys()]));
  const sum = (tallies) => tallies.reduce(([a, b], [right, total]) => [a + right, b + total], [0, 0]);
  return [...names]
    .map((name) => {
      const tallies = mine.filter((r) => r.categories.has(name)).map((r) => r.categories.get(name));
      const [right, total] = sum(tallies);
      const before = percentOf(...sum(tallies.slice(0, -LATELY)));
      return { name, right, total, percent: percentOf(right, total), change: before === null ? null : percentOf(...sum(tallies.slice(-LATELY))) - before };
    })
    .sort((a, b) => a.percent - b.percent || a.name.localeCompare(b.name));
}

/** Totals over a list of cards: { questions, answers, right, percent, seconds (per answer), boxes }. */
export function cardTotals(cards) {
  const out = { questions: cards.length, answers: 0, right: 0, seconds: 0, clocked: 0, boxes: BOX_DAYS.map(() => 0) };
  for (const c of cards) {
    out.answers += c.seen;
    out.right += c.seen - c.missed;
    out.seconds += c.seconds;
    out.clocked += c.clocked;
    out.boxes[c.box - 1] += 1;
  }
  return { ...out, percent: percentOf(out.right, out.answers), seconds: out.clocked ? out.seconds / out.clocked : null };
}

/**
 * One row for each deck with a finished run or an answered question, the most recently played first.
 * Runs made from several decks (study:…) are left out: their answers count under each question's own deck.
 * @param {Map<string, string>} titles  Current deck titles by id. A deck that is gone keeps its last known one.
 */
export function deckStats(runs, cards, titles) {
  const ids = new Set([...runs.map((r) => r.deckId).filter((id) => !id.startsWith('study:')), ...Object.keys(cards)]);
  return [...ids]
    .map((deckId) => {
      const mine = runs.filter((r) => r.deckId === deckId);
      const list = Object.values(cards[deckId] ?? {});
      return {
        deckId,
        title: titles.get(deckId) ?? mine.at(-1)?.title ?? deckId,
        runs: mine.length,
        best: mine.length ? Math.max(...mine.map((r) => r.percent)) : null,
        last: mine.at(-1)?.percent ?? null,
        ...cardTotals(list),
        lastPlayed: [mine.at(-1)?.finishedAt.slice(0, 10) ?? '', ...list.map((c) => c.last)].sort().at(-1),
      };
    })
    .sort((a, b) => b.lastPlayed.localeCompare(a.lastPlayed) || a.title.localeCompare(b.title));
}

/**
 * Rows as CSV (RFC 4180). Text that a spreadsheet would run as a formula gets an apostrophe in front.
 * @param {(string | number | null)[][]} rows  The first one is the header.
 */
export function csv(rows) {
  const cell = (v) => {
    if (v === null || v === undefined) return '';
    const text = typeof v === 'string' && /^[=+\-@\t\r]/.test(v) ? `'${v}` : String(v);
    return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
  };
  return `${rows.map((r) => r.map(cell).join(',')).join('\r\n')}\r\n`;
}

const tenth = (n) => (n === null ? null : Math.round(n * 10) / 10);

/** Every finished run, newest first. */
export function runsCsv(runs) {
  return csv([
    ['finished_at', 'deck_id', 'deck', 'mode', 'exam_minutes', 'correct', 'questions', 'percent', 'seconds_per_question'],
    ...[...runs]
      .reverse()
      .map((r) => [
        r.finishedAt,
        r.deckId,
        r.title,
        r.examMinutes ? 'exam' : r.deckId.startsWith('study:') ? 'study' : 'practice',
        r.examMinutes,
        r.score,
        r.total,
        r.percent,
        r.seconds === null ? null : tenth(r.seconds / r.clocked),
      ]),
  ]);
}

/** Every answered question, by deck. */
export function questionsCsv(cards, titles, isFlagged) {
  return csv([
    ['deck_id', 'deck', 'question_id', 'answered', 'missed', 'percent_correct', 'seconds_per_answer', 'memory_box', 'next_review', 'last_answered', 'flagged'],
    ...Object.entries(cards).flatMap(([deckId, list]) =>
      Object.entries(list).map(([id, c]) => [
        deckId,
        titles.get(deckId) ?? deckId,
        id,
        c.seen,
        c.missed,
        percentOf(c.seen - c.missed, c.seen),
        c.clocked ? tenth(c.seconds / c.clocked) : null,
        c.box,
        c.due,
        c.last,
        isFlagged(deckId, id) ? 'yes' : 'no',
      ]),
    ),
  ]);
}

/** One finished run, a row for each question. `results` comes from QuizSession.results. */
export function answersCsv(results) {
  const texts = (choices) => choices.map((c) => c.text).join(' + ');
  return csv([
    ['number', 'deck', 'question_id', 'category', 'difficulty', 'question', 'your_answer', 'correct_answer', 'result', 'seconds'],
    ...results.answers.map((a, i) => {
      const q = a.question;
      return [
        i + 1,
        q.source?.title ?? results.deckTitle,
        q.source?.id ?? q.id,
        q.category ?? '',
        q.difficulty ?? '',
        q.prompt,
        a.input ?? texts(a.chosen),
        q.type === 'command' ? q.accept.join(' | ') : texts(a.correct),
        a.unanswered ? 'no answer' : a.timedOut ? 'out of time' : a.isCorrect ? 'correct' : 'wrong',
        a.seconds,
      ];
    }),
  ]);
}
