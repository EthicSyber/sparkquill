/**
 * Academy progress and notes: pure functions, no DOM.
 *
 * Saved state (browser storage key `academy`) is untrusted, like every profile:
 * always go through normaliseAcademy. An imported notes file goes through
 * checkImport, which refuses a damaged file with the reason instead of
 * guessing.
 *
 *   { version: 1,
 *     done:  { "<section>/<slug>": "2026-12-20T…Z" },
 *     notes: { "<section>/<slug>": [{ id, text, at }] } }
 */
import { LessonValidationError } from './errors.js';
import { LESSON_KEY } from './gamify.js';
import { isPlainObject } from './schema.js';
import { SITE_NAME } from './site.js';
import { tagWords } from './tags.js';

export const ACADEMY_VERSION = 1;
export const EXPORT_SCHEMA = 'sparkquill.academy-notes/1';
export const MAX_NOTE = 5000;
export const MAX_NOTES_PER_PAGE = 100;
export const MAX_KEY = 64;
const NOTE_ID = /^[A-Za-z0-9_-]{1,40}$/;
const ISO = /^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9:.]+Z$/;

/** An empty Academy state. */
export function newAcademyState() {
  return { version: ACADEMY_VERSION, done: {}, notes: {} };
}

export function isLessonKey(key) {
  return typeof key === 'string' && key.length <= MAX_KEY && LESSON_KEY.test(key);
}

function when(value) {
  return typeof value === 'string' && ISO.test(value) && !Number.isNaN(Date.parse(value)) ? value : null;
}

function cleanNote(raw) {
  if (!isPlainObject(raw) || typeof raw.id !== 'string' || !NOTE_ID.test(raw.id)) return null;
  if (typeof raw.text !== 'string' || !raw.text.trim() || raw.text.length > MAX_NOTE) return null;
  const at = when(raw.at);
  return at ? { id: raw.id, text: raw.text, at } : null;
}

/** Clean saved state: anything damaged is dropped, everything valid is kept. */
export function normaliseAcademy(raw) {
  const state = newAcademyState();
  if (!isPlainObject(raw) || raw.version !== ACADEMY_VERSION) return state;
  if (isPlainObject(raw.done)) {
    for (const [key, at] of Object.entries(raw.done)) {
      if (isLessonKey(key) && when(at)) state.done[key] = at;
    }
  }
  if (isPlainObject(raw.notes)) {
    for (const [key, list] of Object.entries(raw.notes)) {
      if (!isLessonKey(key) || !Array.isArray(list)) continue;
      const seen = new Set();
      const notes = [];
      for (const n of list) {
        const note = cleanNote(n);
        if (note && !seen.has(note.id) && notes.length < MAX_NOTES_PER_PAGE) {
          seen.add(note.id);
          notes.push(note);
        }
      }
      if (notes.length) state.notes[key] = notes;
    }
  }
  return state;
}

function copy(state) {
  const s = normaliseAcademy(state);
  return { version: s.version, done: { ...s.done }, notes: Object.fromEntries(Object.entries(s.notes).map(([k, v]) => [k, v.map((n) => ({ ...n }))])) };
}

function needKey(key) {
  if (!isLessonKey(key)) throw new LessonValidationError('Not a lesson key.', [{ path: 'key', message: `${JSON.stringify(key)} is not <section>/<slug>` }]);
}

/** Mark a lesson done (keeps the first date). Returns a new state. */
export function markDone(state, key, at = new Date().toISOString()) {
  needKey(key);
  const s = copy(state);
  if (!s.done[key]) s.done[key] = when(at) || new Date().toISOString();
  return s;
}

/** Undo a done mark. Returns a new state. */
export function unmarkDone(state, key) {
  needKey(key);
  const s = copy(state);
  delete s.done[key];
  return s;
}

/** A short random id for a note. */
export function noteId(random = Math.random) {
  return `n${Date.now().toString(36)}${Math.floor(random() * 1e8).toString(36)}`.slice(0, 40);
}

/** Add or replace a note on a lesson. Returns a new state; throws LessonValidationError on bad input. */
export function saveNote(state, key, text, { id = noteId(), at = new Date().toISOString() } = {}) {
  needKey(key);
  const issues = [];
  if (typeof text !== 'string' || !text.trim()) issues.push({ path: 'text', message: 'is empty' });
  else if (text.length > MAX_NOTE) issues.push({ path: 'text', message: `is longer than ${MAX_NOTE} characters` });
  if (!NOTE_ID.test(String(id))) issues.push({ path: 'id', message: 'is not a valid note id' });
  const s = copy(state);
  const list = s.notes[key] || [];
  const i = list.findIndex((n) => n.id === id);
  if (i < 0 && list.length >= MAX_NOTES_PER_PAGE) issues.push({ path: 'notes', message: `a page holds at most ${MAX_NOTES_PER_PAGE} notes` });
  if (issues.length) throw new LessonValidationError('The note was not saved.', issues);
  const note = { id, text, at: when(at) || new Date().toISOString() };
  if (i < 0) list.push(note);
  else list[i] = note;
  s.notes[key] = list;
  return s;
}

/** Delete a note. Returns a new state. */
export function deleteNote(state, key, id) {
  needKey(key);
  const s = copy(state);
  const list = (s.notes[key] || []).filter((n) => n.id !== id);
  if (list.length) s.notes[key] = list;
  else delete s.notes[key];
  return s;
}

/** The export file: done marks and notes. */
export function exportAcademy(state, exportedAt = new Date().toISOString()) {
  const s = copy(state);
  return { schema: EXPORT_SCHEMA, exportedAt, done: s.done, notes: s.notes };
}

/**
 * Check an imported notes file. Returns the state it holds, or throws
 * LessonValidationError listing every problem. Nothing is dropped silently.
 */
export function checkImport(raw) {
  const issues = [];
  if (!isPlainObject(raw)) throw new LessonValidationError('This is not an Academy notes file.', [{ path: 'file', message: 'must be a JSON object' }]);
  if (raw.schema !== EXPORT_SCHEMA) issues.push({ path: 'schema', message: `must be "${EXPORT_SCHEMA}"` });
  for (const k of Object.keys(raw)) {
    if (!['schema', 'exportedAt', 'done', 'notes'].includes(k)) issues.push({ path: k, message: 'is not allowed' });
  }
  if (!isPlainObject(raw.done)) issues.push({ path: 'done', message: 'must be an object' });
  else {
    for (const [key, at] of Object.entries(raw.done)) {
      if (!isLessonKey(key)) issues.push({ path: `done.${key}`, message: 'is not a lesson key' });
      else if (!when(at)) issues.push({ path: `done.${key}`, message: 'must be an ISO date like 2026-12-20T10:00:00.000Z' });
    }
  }
  if (!isPlainObject(raw.notes)) issues.push({ path: 'notes', message: 'must be an object' });
  else {
    for (const [key, list] of Object.entries(raw.notes)) {
      if (!isLessonKey(key)) issues.push({ path: `notes.${key}`, message: 'is not a lesson key' });
      else if (!Array.isArray(list)) issues.push({ path: `notes.${key}`, message: 'must be a list' });
      else {
        if (list.length > MAX_NOTES_PER_PAGE) issues.push({ path: `notes.${key}`, message: `holds more than ${MAX_NOTES_PER_PAGE} notes` });
        const ids = new Set();
        list.forEach((n, i) => {
          const note = cleanNote(n);
          if (!note) issues.push({ path: `notes.${key}[${i}]`, message: `needs an id, text (1 to ${MAX_NOTE} characters) and an ISO date "at"` });
          else if (ids.has(note.id)) issues.push({ path: `notes.${key}[${i}]`, message: 'reuses a note id' });
          else ids.add(note.id);
        });
      }
    }
  }
  if (issues.length) throw new LessonValidationError('The notes file was refused.', issues);
  return normaliseAcademy({ version: ACADEMY_VERSION, done: raw.done, notes: raw.notes });
}

/**
 * Merge an import into the current state: done marks keep the earliest date,
 * notes are matched by id and the newer one wins. Returns { state, added, updated, done }.
 */
export function mergeAcademy(current, incoming) {
  const s = copy(current);
  const inc = normaliseAcademy(incoming);
  let added = 0;
  let updated = 0;
  let done = 0;
  for (const [key, at] of Object.entries(inc.done)) {
    if (!s.done[key]) done += 1;
    if (!s.done[key] || at < s.done[key]) s.done[key] = at;
  }
  for (const [key, list] of Object.entries(inc.notes)) {
    const mine = s.notes[key] || [];
    for (const note of list) {
      const i = mine.findIndex((n) => n.id === note.id);
      if (i < 0 && mine.length < MAX_NOTES_PER_PAGE) {
        mine.push(note);
        added += 1;
      } else if (i >= 0 && note.at > mine[i].at) {
        mine[i] = note;
        updated += 1;
      }
    }
    if (mine.length) s.notes[key] = mine;
  }
  return { state: s, added, updated, done };
}

/**
 * Every note as one Markdown document, lesson by lesson in Academy order
 * (pages that no longer exist come last, under their key). `entries` comes from
 * allEntries; `base` is the site's address, so lesson links work outside it.
 */
export function notesMarkdown(state, entries, base = '', exportedAt = new Date().toISOString()) {
  const s = normaliseAcademy(state);
  const order = new Map(entries.map((e, i) => [e.key, i]));
  const byKey = new Map(entries.map((e) => [e.key, e]));
  const keys = Object.keys(s.notes).sort((a, b) => (order.get(a) ?? Infinity) - (order.get(b) ?? Infinity) || a.localeCompare(b));
  const count = keys.reduce((n, k) => n + s.notes[k].length, 0);
  const out = [
    `# ${SITE_NAME} Academy notes`,
    '',
    `${count} note${count === 1 ? '' : 's'} on ${keys.length} page${keys.length === 1 ? '' : 's'}, exported ${exportedAt.slice(0, 10)}.`,
  ];
  for (const key of keys) {
    const e = byKey.get(key);
    out.push('', `## ${e ? e.title : key}`, '');
    out.push(e ? `${e.sectionTitle} · [open the lesson](${base}${e.url})` : `\`${key}\` (this page is no longer in the Academy)`);
    for (const note of s.notes[key].slice().sort((a, b) => a.at.localeCompare(b.at))) {
      out.push('', `### ${note.at.slice(0, 16).replace('T', ' ')} UTC`, '', note.text.trim());
    }
  }
  return `${out.join('\n')}\n`;
}

/** Progress through a list of index entries: only written lessons count. */
export function progress(entries, state) {
  const written = entries.filter((e) => !e.outline);
  const done = written.filter((e) => state.done[e.key]).length;
  return { done, total: written.length, percent: written.length ? Math.floor((done * 100) / written.length) : 0 };
}

/** Every page in the Academy index, with where it belongs: [{ ...entry, section, sectionTitle }]. */
export function allEntries(index) {
  const tagsOf = (section, e) => [section, e].flatMap((x) => (Array.isArray(x.tags) ? x.tags.filter((t) => typeof t === 'string') : []));
  const out = [];
  if (!isPlainObject(index)) return out;
  for (const e of Array.isArray(index.docs) ? index.docs : []) out.push({ ...e, sectionTitle: 'Docs' });
  for (const t of Array.isArray(index.tracks) ? index.tracks : []) {
    for (const e of Array.isArray(t.lessons) ? t.lessons : []) out.push({ ...e, tags: tagsOf(t, e), sectionTitle: t.title });
  }
  for (const s of Array.isArray(index.shelves) ? index.shelves : []) {
    for (const e of isPlainObject(s) && Array.isArray(s.pages) ? s.pages : [])
      out.push({ ...e, tags: tagsOf(s, e), sectionTitle: String(s.title || 'Reference') });
  }
  return out;
}

/** Search titles, summaries, groups and headings. Every word must match. Best matches first. */
export function searchAcademy(index, query, limit = 30) {
  const words = String(query || '')
    .toLowerCase()
    .split(/\s+/)
    .filter(Boolean);
  if (!words.length) return [];
  const scored = [];
  for (const e of allEntries(index)) {
    const title = String(e.title || '').toLowerCase();
    const rest = [e.summary, e.group, e.sectionTitle, tagWords(e.tags), ...(Array.isArray(e.headings) ? e.headings : [])].join(' ').toLowerCase();
    let score = 0;
    let all = true;
    for (const w of words) {
      if (title.includes(w)) score += 3;
      else if (rest.includes(w)) score += 1;
      else all = false;
    }
    if (all) scored.push({ entry: e, score: score - (e.outline ? 1 : 0) });
  }
  scored.sort((a, b) => b.score - a.score || String(a.entry.title).localeCompare(String(b.entry.title)));
  return scored.slice(0, limit).map((s) => s.entry);
}
