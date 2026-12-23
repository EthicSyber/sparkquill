/**
 * The practice files (assets/data/catalog.json) and their questions.
 *
 * A question carries the `view` that answers it (table, filters, grouping,
 * measure), so "Show me how" can set the dashboard up, and the tests can check
 * that every answer is what the real data says. `from` names where the answer is
 * read: 'top' (the label of the biggest group), 'rows' (how many rows are left),
 * 'measure' (the measure over those rows) or 'text' (words in the rows left).
 *
 * No DOM here.
 */
import { DataFileError } from '../errors.js';
import { filterRows, groupRows, measureRows } from './table.js';

export const SAMPLES_FORMAT = 'sparkquill.data-samples/1';
const ID_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;
const FROM = new Set(['top', 'rows', 'measure', 'text']);

/** Check the parsed catalog.json; throws DataFileError on the first problem (the Python build lists them all). */
export function validateSamples(data) {
  const need = (ok, message) => {
    if (!ok)
      throw new DataFileError(`The list of practice files is damaged: ${message}.`, { hint: 'Reload the page. If it keeps happening, please report it.' });
  };
  need(data && data.format === SAMPLES_FORMAT, 'unknown format');
  need(Array.isArray(data.samples) && data.samples.length, 'it is empty');
  for (const s of data.samples) {
    need(s && ID_RE.test(s.id) && typeof s.file === 'string' && typeof s.title === 'string', 'a file has no id, name or title');
    need(
      Array.isArray(s.questions) && s.questions.every((q) => ID_RE.test(q.id) && typeof q.prompt === 'string' && FROM.has(q.from) && q.view),
      `the questions of ${s.id}`,
    );
  }
  return data.samples;
}

/** Work a question's answer out from the data. For 'text' this is whether the expected answer is in the rows. */
export function solve(table, question) {
  const { view } = question;
  const rows = filterRows(table, view.filters || [], view.search || '');
  if (question.from === 'rows') return rows.length;
  if (question.from === 'measure') return measureRows(table, rows, view.measure);
  if (question.from === 'text') {
    return rows.length > 0 && rows.every((r) => table.rows[r].some((v) => typeof v === 'string' && v.split(/\s+/).includes(question.answer)))
      ? question.answer
      : null;
  }
  const { groups } = groupRows(table, rows, view);
  return groups.reduce((best, g) => (g.value !== null && (!best || g.value > best.value) ? g : best), null)?.label ?? null;
}

const plain = (text) =>
  text
    .trim()
    .replace(/^["'`]+|["'`.]+$/g, '')
    .replace(/\s+/g, ' ')
    .toLowerCase();

/** Is what the learner typed right? Case, quotes, currency signs and thousands separators don't matter. */
export function checkAnswer(question, typed) {
  if (typeof question.answer === 'number') {
    const n = Number(plain(typed).replace(/[$€£,\s]/g, '') || NaN);
    return Math.abs(n - question.answer) < 0.005;
  }
  return plain(typed) === plain(question.answer);
}
