/**
 * Convert question files from the two projects SparkQuill replaces:
 *
 *  1. "ccna"  – CCNA_STUDY: an object of { "Q1": { type, category, text,
 *                choices: {A: "…"}, answer_key, difficulty, explanation } }
 *  2. "flask" – Quiz (Flask app): an array of { type, difficulty, category,
 *                question, correct_answer, answers: ["…"] }
 *
 * Both formats are also accepted by the deck importer in the builder, so old
 * files can be dropped straight in. Every automatic repair is reported in
 * `fixes` so nothing changes silently.
 */
import { LegacyFormatError } from './errors.js';
import { DECK_SCHEMA, normaliseDifficulty, slugify } from './schema.js';

/** Which legacy format is this? Returns "ccna", "flask", "sparkquill" or null. */
export function detectFormat(raw) {
  if (raw && typeof raw === 'object' && !Array.isArray(raw) && raw.schema === DECK_SCHEMA) return 'sparkquill';
  if (Array.isArray(raw) && raw.length && raw.every((q) => q && 'question' in q && 'answers' in q)) return 'flask';
  if (raw && typeof raw === 'object' && !Array.isArray(raw)) {
    const items = Object.values(raw);
    if (items.length && items.every((q) => q && typeof q === 'object' && 'choices' in q && 'answer_key' in q)) return 'ccna';
  }
  return null;
}

/**
 * Split an exhibit (device output, tables, lists) out of a prompt.
 * CCNA questions embed things like "…forward this traffic?\n\nRouter# show ip route\n…"
 * in one string. Rule: the first paragraph, plus any trailing paragraphs that
 * end in "?", are the prompt; the paragraphs in between are the exhibit.
 */
export function splitPromptAndCode(text) {
  const paragraphs = String(text ?? '')
    .replace(/\r\n/g, '\n')
    .split(/\n[ \t]*\n/)
    .map((p) => p.replace(/\s+$/, ''))
    .filter((p) => p.trim());
  if (paragraphs.length < 2) return { prompt: (paragraphs[0] || '').trim(), code: '' };
  let end = paragraphs.length;
  while (end > 1 && /\?\s*$/.test(paragraphs[end - 1])) end -= 1;
  const middle = paragraphs.slice(1, end);
  const trailing = paragraphs.slice(end);
  if (!middle.length) return { prompt: paragraphs.join('\n\n').trim(), code: '' };
  return {
    prompt: [paragraphs[0], ...trailing].join('\n\n').trim(),
    code: middle.join('\n\n'),
  };
}

/**
 * @param {unknown} raw  Parsed legacy JSON.
 * @param {{id?: string, title: string, description?: string, tags?: string[]}} meta
 * @returns {{ deck: object, fixes: string[] }}  The deck still needs validateDeck.
 */
export function convertLegacy(raw, meta) {
  const format = detectFormat(raw);
  if (format === 'sparkquill') return { deck: raw, fixes: [] };
  if (!format) {
    throw new LegacyFormatError('Unrecognised question file.', {
      hint: 'SparkQuill reads its own decks plus the older CCNA_STUDY and Quiz formats.',
    });
  }
  const title = meta?.title || 'Imported deck';
  const fixes = [];
  const questions = format === 'ccna' ? fromCcna(raw, fixes) : fromFlask(raw, fixes);
  const deck = {
    schema: DECK_SCHEMA,
    id: meta?.id || slugify(title),
    title,
    questions,
  };
  if (meta?.description) deck.description = meta.description;
  if (meta?.tags?.length) deck.tags = meta.tags;
  return { deck, fixes };
}

function fromCcna(raw, fixes) {
  return Object.entries(raw).map(([key, q], i) => {
    const id = slugify(key) || `q${i + 1}`;
    const { prompt, code } = splitPromptAndCode(q.text);
    if (code) fixes.push(`${id}: moved the exhibit into a code block`);
    const choices = Object.entries(q.choices || {}).map(([cid, text]) => ({ id: cid, text: String(text) }));
    const isTf = /true\s*\|?\s*false/i.test(q.type || '');
    const keys = String(q.answer_key || '')
      .split(/[,\s]+/)
      .map((k) => k.trim().toUpperCase())
      .filter(Boolean);
    const multi = keys.length > 1;
    if (multi) fixes.push(`${id}: "${q.answer_key}" became a multi-select question`);
    const out = {
      id,
      type: multi ? 'multi-select' : isTf ? 'true-false' : 'multiple-choice',
      prompt,
      choices,
      answer: multi ? keys : keys[0] || '',
    };
    if (code) out.code = code;
    if (q.category) out.category = String(q.category).trim().replace(/\s*\|\s*/g, ' / ');
    const difficulty = normaliseDifficulty(q.difficulty);
    if (difficulty) out.difficulty = difficulty;
    else if (q.difficulty) fixes.push(`${id}: dropped unknown difficulty "${q.difficulty}"`);
    if (q.explanation) out.explanation = String(q.explanation).trim();
    return out;
  });
}

function fromFlask(raw, fixes) {
  const LETTERS = 'ABCDEFGH';
  return raw.map((q, i) => {
    const id = `q${i + 1}`;
    // De-duplicate answers (case-insensitive), keeping first occurrence.
    const seen = new Set();
    const answers = [];
    for (const a of q.answers || []) {
      const t = String(a).trim();
      if (seen.has(t.toLowerCase())) {
        fixes.push(`${id}: removed duplicate choice "${t}"`);
        continue;
      }
      seen.add(t.toLowerCase());
      answers.push(t);
    }
    let correct = String(q.correct_answer ?? '').trim();
    if (!answers.includes(correct)) {
      const match = closestAnswer(correct, answers);
      if (match) {
        fixes.push(`${id}: correct answer "${correct}" matched to choice "${match}"`);
        correct = match;
      }
    }
    const isTf = answers.length === 2 && answers.every((a) => /^(true|false)$/i.test(a));
    // True/false reads better in a fixed True, False order.
    const ordered = isTf
      ? [answers.find((a) => /^true$/i.test(a)), answers.find((a) => /^false$/i.test(a))]
      : answers;
    const choices = ordered.map((text, n) => ({ id: LETTERS[n], text }));
    const answerChoice = choices.find((c) => c.text === correct);
    const out = {
      id,
      type: isTf ? 'true-false' : 'multiple-choice',
      prompt: String(q.question ?? '').trim(),
      choices,
      answer: answerChoice ? answerChoice.id : '',
    };
    const category = q['sub-category'] || q.category;
    if (category) out.category = prettyCategory(category);
    const difficulty = normaliseDifficulty(q.difficulty);
    if (difficulty) out.difficulty = difficulty;
    return out;
  });
}

/** Match "100" to "100 Continue", or "401 Unathorized" to "401 Unauthorized". */
function closestAnswer(target, answers) {
  const t = target.toLowerCase();
  if (!t) return null;
  const prefix = answers.filter((a) => a.toLowerCase().startsWith(t));
  if (prefix.length === 1) return prefix[0];
  const token = t.split(/\s+/)[0];
  const sameToken = answers.filter((a) => a.toLowerCase().split(/\s+/)[0] === token);
  if (sameToken.length === 1) return sameToken[0];
  return null;
}

function prettyCategory(c) {
  return String(c)
    .replace(/_/g, ' ')
    .trim()
    .replace(/\b\w/g, (m) => m.toUpperCase())
    .replace(/\bHttp\b/g, 'HTTP');
}
