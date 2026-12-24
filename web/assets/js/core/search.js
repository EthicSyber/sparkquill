/**
 * Academy full-text search: pure functions, no DOM.
 *
 * `sparkquill build` writes academy/search.json (schema sparkquill.academy-search/1):
 *
 *   { schema, pages: [[key, [[anchor, heading, prose, codeNames], ...]], ...] }
 *
 * One entry per `##` section of every page. Titles, summaries and links come
 * from academy/index.json and are joined on the page key. The file is loaded
 * only when someone searches, so the Academy home stays light.
 *
 * A query is words and "quoted phrases"; a page matches when every one of them
 * appears somewhere in it (title, summary, headings, prose or code names).
 */
import { isPlainObject } from './schema.js';
import { allEntries } from './academy.js';
import { tagWords } from './tags.js';

export const SEARCH_SCHEMA = 'sparkquill.academy-search/1';
export const MAX_TERMS = 8;
const MAX_QUERY = 200;
const BEFORE = 70;
const AFTER = 170;

/** Split a query into lower-case terms: words, and "quoted phrases" kept whole. */
export function parseQuery(query) {
  const text = String(query ?? '')
    .slice(0, MAX_QUERY)
    .toLowerCase();
  const terms = [];
  for (const m of text.matchAll(/"([^"]*)"|(\S+)/g)) {
    const term = (m[1] ?? m[2]).replace(/\s+/g, ' ').trim();
    if (term && !terms.includes(term)) terms.push(term);
    if (terms.length === MAX_TERMS) break;
  }
  return terms;
}

/**
 * Join search.json to the catalog (academy/index.json). Damaged or unknown
 * entries are skipped, never trusted. Returns the documents fullTextSearch reads.
 */
export function prepareSearch(index, raw) {
  const entries = new Map(allEntries(index).map((e) => [e.key, e]));
  const docs = [];
  const seen = new Set();
  if (!isPlainObject(raw) || raw.schema !== SEARCH_SCHEMA || !Array.isArray(raw.pages)) return docs;
  for (const page of raw.pages) {
    if (!Array.isArray(page) || typeof page[0] !== 'string' || !Array.isArray(page[1])) continue;
    const entry = entries.get(page[0]);
    if (!entry || seen.has(entry.key)) continue;
    seen.add(entry.key);
    const sections = [];
    for (const s of page[1]) {
      if (!Array.isArray(s) || s.length < 4 || !s.every((v) => typeof v === 'string')) continue;
      const [anchor, heading, text, code] = s;
      sections.push({
        anchor,
        heading,
        text,
        lower: text.toLowerCase(),
        headingLower: heading.toLowerCase(),
        code: code.toLowerCase(),
        names: code ? code.split(' ') : [],
      });
    }
    const meta = [entry.summary, entry.group, entry.sectionTitle, tagWords(entry.tags), ...(Array.isArray(entry.headings) ? entry.headings : [])].join(' ');
    docs.push({ entry, sections, title: String(entry.title || '').toLowerCase(), meta: meta.toLowerCase() });
  }
  return docs;
}

function count(haystack, needle, cap) {
  let n = 0;
  for (let at = haystack.indexOf(needle); at !== -1 && n < cap; at = haystack.indexOf(needle, at + needle.length)) n += 1;
  return n;
}

// Code is indexed as a list of names, so a phrase never matches inside it.
const inCode = (s, t) => !t.includes(' ') && s.code.includes(t);

function sectionScore(s, terms) {
  let score = 0;
  for (const t of terms) {
    if (s.headingLower.includes(t)) score += 4;
    score += 2 * count(s.lower, t, 5);
    if (inCode(s, t)) score += 1;
  }
  return score;
}

/**
 * Cut a snippet around the first hit in `text` and mark every hit inside it.
 * Returns segments: [{ text, hit }].
 */
export function snippet(text, terms) {
  const lower = text.toLowerCase();
  let first = -1;
  for (const t of terms) {
    const at = lower.indexOf(t);
    if (at !== -1 && (first === -1 || at < first)) first = at;
  }
  if (first === -1) first = 0;
  let start = Math.max(0, first - BEFORE);
  let end = Math.min(text.length, first + AFTER);
  if (start > 0) {
    const space = text.indexOf(' ', start);
    if (space !== -1 && space < first) start = space + 1;
  }
  if (end < text.length) {
    const space = text.lastIndexOf(' ', end);
    if (space > first) end = space;
  }
  const cut = text.slice(start, end);
  const cutLower = cut.toLowerCase();
  const hits = [];
  for (const t of terms) {
    for (let at = cutLower.indexOf(t); at !== -1; at = cutLower.indexOf(t, at + t.length)) hits.push([at, at + t.length]);
  }
  hits.sort((a, b) => a[0] - b[0] || b[1] - a[1]);
  const segments = [];
  let pos = 0;
  for (const [a, b] of hits) {
    if (a < pos) continue;
    if (a > pos) segments.push({ text: cut.slice(pos, a), hit: false });
    segments.push({ text: cut.slice(a, b), hit: true });
    pos = b;
  }
  if (pos < cut.length) segments.push({ text: cut.slice(pos), hit: false });
  if (start > 0) segments.unshift({ text: '… ', hit: false });
  if (end < text.length) segments.push({ text: ' …', hit: false });
  return segments;
}

/**
 * Search prepared documents. Every term must appear somewhere in a page. Each
 * result links to the page's best section:
 *   { entry, url, heading, snippet: [{ text, hit }], code: [names], score }
 */
export function fullTextSearch(docs, query, limit = 30) {
  const terms = parseQuery(query);
  if (!terms.length || !Array.isArray(docs)) return [];
  const results = [];
  for (const doc of docs) {
    const everywhere = (t) =>
      doc.title.includes(t) || doc.meta.includes(t) || doc.sections.some((s) => s.lower.includes(t) || s.headingLower.includes(t) || inCode(s, t));
    if (!terms.every(everywhere)) continue;
    let best = null;
    let bestScore = 0;
    let total = 0;
    for (const s of doc.sections) {
      const score = sectionScore(s, terms);
      total += score;
      if (score > bestScore) [best, bestScore] = [s, score];
    }
    let score = Math.min(total, 30);
    for (const t of terms) {
      if (doc.title.includes(t)) score += 20;
      else if (doc.meta.includes(t)) score += 6;
    }
    if (doc.entry.outline) score -= 2;
    const textHit = best && terms.some((t) => best.lower.includes(t));
    const codeNames = best && !textHit ? best.names.filter((name) => terms.some((t) => name.toLowerCase().includes(t))).slice(0, 6) : [];
    results.push({
      entry: doc.entry,
      url: best && best.anchor ? `${doc.entry.url}#${best.anchor}` : doc.entry.url,
      heading: best ? best.heading : '',
      snippet: textHit ? snippet(best.text, terms) : [],
      code: codeNames,
      score,
    });
  }
  results.sort((a, b) => b.score - a.score || String(a.entry.title).localeCompare(String(b.entry.title)));
  return results.slice(0, limit);
}
