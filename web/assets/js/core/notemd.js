/**
 * Markdown for Academy notes: pure functions, no DOM.
 *
 * Notes are the learner's own text, kept in browser storage and in imported
 * files, so they are untrusted. parseNote never produces HTML: it returns a
 * small tree that ui/notes.js turns into DOM nodes with text content only.
 * Links keep only http, https and mailto addresses; anything else stays text.
 *
 * Supported, a deliberately small subset:
 *   paragraphs (a single newline is a line break), # to ### headings,
 *   - or * bullet lists, 1. numbered lists, > quotes, ``` fenced code,
 *   `code`, **bold**, *italic* or _italic_, [text](https://…), and bare
 *   https:// links.
 *
 * Blocks: { type: 'p' | 'h' | 'quote', level?, inline }
 *         { type: 'ul' | 'ol', start?, items: [inline] }
 *         { type: 'code', lang, text }
 * Inline: [{ t: 'text' | 'code' | 'br', text? } | { t: 'strong' | 'em', children } | { t: 'link', href, children }]
 */

const FENCE = /^ {0,3}(```+|~~~+)\s*([\w#+.-]*)\s*$/;
const HEADING = /^ {0,3}(#{1,3})\s+(.*?)\s*#*\s*$/;
const BULLET = /^ {0,3}[-*+]\s+(.*)$/;
const NUMBER = /^ {0,3}(\d{1,9})[.)]\s+(.*)$/;
const QUOTE = /^ {0,3}>\s?(.*)$/;
const SAFE_HREF = /^(https?:\/\/[^\s<>"']+|mailto:[^\s<>"']+)$/i;
const BARE_URL = /https?:\/\/[^\s<>"'`)\]]+[^\s<>"'`)\].,;:!?]/g;

/** Is `href` a link a note may hold? */
export function safeHref(href) {
  return typeof href === 'string' && href.length <= 2000 && SAFE_HREF.test(href.trim());
}

function linkify(text, out) {
  let pos = 0;
  for (const m of text.matchAll(BARE_URL)) {
    if (m.index > pos) out.push({ t: 'text', text: text.slice(pos, m.index) });
    out.push({ t: 'link', href: m[0], children: [{ t: 'text', text: m[0] }] });
    pos = m.index + m[0].length;
  }
  if (pos < text.length) out.push({ t: 'text', text: text.slice(pos) });
}

/** Parse inline Markdown into tokens. `nested` turns off links inside links. */
export function parseInline(text, nested = false) {
  const out = [];
  const src = String(text ?? '');
  let plain = '';
  const flush = () => {
    if (!plain) return;
    if (nested) out.push({ t: 'text', text: plain });
    else linkify(plain, out);
    plain = '';
  };
  let i = 0;
  while (i < src.length) {
    const ch = src[i];
    if (ch === '\\' && i + 1 < src.length && /[\\`*_[\]()#>+.!-]/.test(src[i + 1])) {
      plain += src[i + 1];
      i += 2;
      continue;
    }
    if (ch === '`') {
      const end = src.indexOf('`', i + 1);
      if (end > i + 1) {
        flush();
        out.push({ t: 'code', text: src.slice(i + 1, end) });
        i = end + 1;
        continue;
      }
    }
    if ((ch === '*' || ch === '_') && src[i + 1] === ch) {
      const end = src.indexOf(ch + ch, i + 2);
      if (end > i + 2 && src[i + 2] !== ' ') {
        flush();
        out.push({ t: 'strong', children: parseInline(src.slice(i + 2, end), nested) });
        i = end + 2;
        continue;
      }
    }
    if (ch === '*' || (ch === '_' && !/\w/.test(src[i - 1] || ''))) {
      const end = src.indexOf(ch, i + 1);
      const after = src[end + 1] || '';
      if (end > i + 1 && src[i + 1] !== ' ' && src[end - 1] !== ' ' && (ch === '*' || !/\w/.test(after))) {
        flush();
        out.push({ t: 'em', children: parseInline(src.slice(i + 1, end), nested) });
        i = end + 1;
        continue;
      }
    }
    if (ch === '[' && !nested) {
      const m = /^\[([^\]\n]+)\]\(([^)\s]+)\)/.exec(src.slice(i));
      if (m) {
        flush();
        if (safeHref(m[2])) out.push({ t: 'link', href: m[2].trim(), children: parseInline(m[1], true) });
        else out.push(...parseInline(m[1], true));
        i += m[0].length;
        continue;
      }
    }
    plain += ch;
    i += 1;
  }
  flush();
  return out;
}

function lines(inline) {
  const out = [];
  inline.forEach((line, n) => {
    if (n) out.push({ t: 'br' });
    out.push(...parseInline(line));
  });
  return out;
}

/** Parse a note into blocks (see the module comment). */
export function parseNote(text) {
  const src = String(text ?? '')
    .replace(/\r\n?/g, '\n')
    .split('\n');
  const blocks = [];
  let i = 0;
  while (i < src.length) {
    const line = src[i];
    if (!line.trim()) {
      i += 1;
      continue;
    }
    const fence = FENCE.exec(line);
    if (fence) {
      const body = [];
      i += 1;
      while (i < src.length && !src[i].trimStart().startsWith(fence[1])) body.push(src[i++]);
      i += 1;
      blocks.push({ type: 'code', lang: fence[2].toLowerCase(), text: body.join('\n') });
      continue;
    }
    const heading = HEADING.exec(line);
    if (heading) {
      blocks.push({ type: 'h', level: heading[1].length, inline: parseInline(heading[2]) });
      i += 1;
      continue;
    }
    if (QUOTE.test(line)) {
      const body = [];
      while (i < src.length && QUOTE.test(src[i])) body.push(QUOTE.exec(src[i++])[1]);
      blocks.push({ type: 'quote', inline: lines(body) });
      continue;
    }
    const listKind = BULLET.test(line) ? 'ul' : NUMBER.test(line) ? 'ol' : null;
    if (listKind) {
      const re = listKind === 'ul' ? BULLET : NUMBER;
      const items = [];
      const start = listKind === 'ol' ? Number(NUMBER.exec(line)[1]) : 1;
      while (i < src.length && src[i].trim()) {
        const m = re.exec(src[i]);
        if (m) items.push([listKind === 'ul' ? m[1] : m[2]]);
        else if (/^\s+\S/.test(src[i]) && items.length) items[items.length - 1].push(src[i].trim());
        else break;
        i += 1;
      }
      const block = { type: listKind, items: items.map(lines) };
      if (listKind === 'ol' && start !== 1) block.start = start;
      blocks.push(block);
      continue;
    }
    const para = [];
    while (
      i < src.length &&
      src[i].trim() &&
      !FENCE.test(src[i]) &&
      !HEADING.test(src[i]) &&
      !QUOTE.test(src[i]) &&
      !BULLET.test(src[i]) &&
      !NUMBER.test(src[i])
    ) {
      para.push(src[i].trim());
      i += 1;
    }
    if (!para.length) {
      // A line that only looked like a block start (for example "1." with no text) is plain text.
      para.push(src[i].trim());
      i += 1;
    }
    blocks.push({ type: 'p', inline: lines(para) });
  }
  return blocks;
}

/** The plain text of inline tokens: what a screen reader or a search would read. */
export function inlineText(inline) {
  return inline.map((tok) => (tok.t === 'br' ? '\n' : tok.children ? inlineText(tok.children) : tok.text)).join('');
}
