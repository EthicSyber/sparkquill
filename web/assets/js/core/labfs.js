/**
 * The small read-only filesystem behind a Terminal Lab.
 *
 * Mirrors src/sparkquill/labfs.py line by line: the same files give the same
 * answers in the terminal and the browser (tests/fixtures/labs/sim.json is
 * replayed by both suites). See that module for what it is for.
 *
 * Nothing here touches a real disk, and there is no DOM.
 */
import { squash, trim } from './matching.js';
import { isPlainObject, text as checkText, unknownKeys } from './schema.js';

/** The shells that can have `files`. */
export const FS_SHELLS = Object.freeze(['bash', 'zsh', 'cmd', 'powershell']);
export const FILE_KEYS = Object.freeze(['path', 'dir', 'content', 'size', 'modified', 'owner', 'mode', 'hidden']);
export const FS_LIMITS = Object.freeze({ maxFiles: 200, maxPath: 200, maxContent: 20000, maxSize: 10 ** 12, maxPrinted: 20000 });
const DEFAULT_MODIFIED = '2026-12-01 09:00';

const MODIFIED = /^[0-9]{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12][0-9]|3[01]) (?:[01][0-9]|2[0-3]):[0-5][0-9]$/;
const OWNER = /^[a-z_][a-z0-9_-]{0,31}(?::[a-z_][a-z0-9_-]{0,31})?$/;
const MODE = /^[0-7]{3,4}$/;
const POSIX_PATH = /^\/(?:[!-.0-~][ -.0-~]*(?:\/[!-.0-~][ -.0-~]*)*)?$/;
const WINDOWS_PATH = /^[A-Z]:\\(?:[^\\/:*?"<>|\x00-\x1f\x7f-\uffff]+(?:\\[^\\/:*?"<>|\x00-\x1f\x7f-\uffff]+)*)?$/;
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const NUMBER = /^[0-9]{1,6}$/;
const WIDTH = 80;

const isWindowsShell = (shell) => shell === 'cmd' || shell === 'powershell';

function pathOk(path, shell) {
  if (isWindowsShell(shell)) {
    return (
      WINDOWS_PATH.test(path) &&
      !path
        .split('\\')
        .slice(1)
        .some((p) => p.endsWith(' ') || p.endsWith('.'))
    );
  }
  return POSIX_PATH.test(path) && !path.split('/').some((p) => p === '.' || p === '..');
}

/** Validate a lab's `files`. Returns the normalised list; problems go to `add`. */
export function checkFiles(raw, shell, add) {
  const out = [];
  if (!Array.isArray(raw)) {
    add('files', 'must be an array');
    return out;
  }
  if (raw.length > FS_LIMITS.maxFiles) {
    add('files', `at most ${FS_LIMITS.maxFiles} files`);
    return out;
  }
  if (!shell) return out;
  if (!FS_SHELLS.includes(shell)) {
    add('files', `only work in a system shell (${FS_SHELLS.join(', ')})`);
    return out;
  }
  const windows = isWindowsShell(shell);
  const given = (v) => v !== undefined && v !== null;
  const seen = new Map();
  raw.forEach((f, i) => {
    const p = `files[${i}]`;
    if (!isPlainObject(f)) {
      add(p, 'must be an object');
      return;
    }
    unknownKeys(f, FILE_KEYS, p, add);
    const entry = {};
    let path = checkText(f.path, `${p}.path`, FS_LIMITS.maxPath, add, true);
    if (path && !pathOk(path, shell)) {
      add(`${p}.path`, windows ? 'must be a full Windows path such as "C:\\Logs\\app.log"' : 'must be a full path such as "/var/log/auth.log"');
      path = '';
    }
    entry.path = path;
    let isDir = false;
    if (given(f.dir)) {
      if (f.dir !== true) add(`${p}.dir`, 'must be true, or left out for a file');
      isDir = f.dir === true;
    }
    if (path) {
      const key = windows ? path.toLowerCase() : path;
      if (seen.has(key)) add(`${p}.path`, `duplicate path "${path}"`);
      seen.set(key, isDir);
    }
    if (isDir) {
      entry.dir = true;
      for (const k of ['content', 'size']) if (given(f[k])) add(`${p}.${k}`, 'is for files, not folders');
    } else if (given(f.content) && given(f.size)) {
      add(p, 'give content or a size, not both');
    } else if (given(f.size)) {
      if (!Number.isInteger(f.size) || f.size < 0 || f.size > FS_LIMITS.maxSize) {
        add(`${p}.size`, `must be a whole number of bytes from 0 to ${FS_LIMITS.maxSize}`);
      } else entry.size = f.size;
    } else {
      entry.content = checkText(f.content, `${p}.content`, FS_LIMITS.maxContent, add, false, { keepWhitespace: true });
    }
    if (given(f.modified)) {
      if (typeof f.modified !== 'string' || !MODIFIED.test(f.modified)) add(`${p}.modified`, 'must be a date and time such as "2026-12-20 09:14"');
      else entry.modified = f.modified;
    }
    for (const [k, pattern, example] of [
      ['owner', OWNER, '"root" or "root:adm"'],
      ['mode', MODE, '"640" or "4755"'],
    ]) {
      if (!given(f[k])) continue;
      if (windows) add(`${p}.${k}`, 'is only for bash and zsh labs');
      else if (typeof f[k] !== 'string' || !pattern.test(f[k])) add(`${p}.${k}`, `must look like ${example}`);
      else entry[k] = f[k];
    }
    if (given(f.hidden)) {
      if (!windows) add(`${p}.hidden`, 'is only for Windows labs; start the name with a dot instead');
      else if (typeof f.hidden !== 'boolean') add(`${p}.hidden`, 'must be true or false');
      else if (f.hidden) entry.hidden = true;
    }
    out.push(entry);
  });
  const sep = windows ? '\\' : '/';
  out.forEach((entry, i) => {
    let parent = entry.path;
    while (parent.split(sep).length > 2) {
      parent = parent.slice(0, parent.lastIndexOf(sep));
      if (seen.get(windows ? parent.toLowerCase() : parent) === false) {
        add(`files[${i}].path`, `"${parent}" is a file, so nothing can be inside it`);
        break;
      }
    }
  });
  return out;
}

/* ---------------------------------------------------------------- helpers */

/** Thrown inside a command the filesystem can't answer. Never leaves this module. */
class Need extends Error {}

const need = () => {
  throw new Need('not simulated');
};

/** Compare text by code point, like Python. */
function byCode(a, b) {
  if (a === b) return 0;
  const x = [...a];
  const y = [...b];
  for (let i = 0; i < x.length && i < y.length; i += 1) {
    if (x[i] !== y[i]) return x[i].codePointAt(0) - y[i].codePointAt(0);
  }
  return x.length - y.length;
}

const asciiLower = (s) => s.replace(/[A-Z]/g, (c) => c.toLowerCase());
const swapCase = (s) => s.replace(/[A-Za-z]/g, (c) => (c < 'a' ? c.toLowerCase() : c.toUpperCase()));

/** Close to the en_US.UTF-8 order: letters and digits first, then case, then punctuation. */
function collate(a, b) {
  const x = a.replace(/[^A-Za-z0-9]/g, '');
  const y = b.replace(/[^A-Za-z0-9]/g, '');
  return byCode(asciiLower(x), asciiLower(y)) || byCode(swapCase(x), swapCase(y)) || byCode(a, b);
}

const utf8Length = (s) => new TextEncoder().encode(s).length;
const commas = (n) => String(n).replace(/\B(?=(\d{3})+$)/g, ',');
const isDigits = (s) => NUMBER.test(s);

function lines(text) {
  if (text === '') return [];
  return (text.endsWith('\n') ? text.slice(0, -1) : text).split('\n');
}
const joined = (rows) => rows.map((r) => `${r}\n`).join('');

/** How GNU tools show a name the shell would split or expand. */
const quoteName = (name) => (/[ "$&*;<>?|`(){}!\\#~[\]]/.test(name) ? `'${name}'` : name);

function unquote(word) {
  if (word && (word[0] === '"' || word[0] === "'")) {
    const m = /^(["'])(.*)\1$/.exec(word);
    return m ? m[2] : word;
  }
  return word.replace(/"/g, '');
}

function usDate(modified, padded) {
  let hour = Number(modified.slice(11, 13));
  const half = hour >= 12 ? 'PM' : 'AM';
  hour = hour % 12 || 12;
  if (padded) return `${modified.slice(5, 7)}/${modified.slice(8, 10)}/${modified.slice(0, 4)}  ${String(hour).padStart(2, '0')}:${modified.slice(14)} ${half}`;
  const day = `${Number(modified.slice(5, 7))}/${Number(modified.slice(8, 10))}/${modified.slice(0, 4)}`;
  return `${day.padStart(10)} ${`${hour}:${modified.slice(14)} ${half}`.padStart(8)}`;
}

/** Split at the last `sep`: [before, sep or '', after]. */
function rpartition(s, sep) {
  const k = s.lastIndexOf(sep);
  return k < 0 ? ['', '', s] : [s.slice(0, k), sep, s.slice(k + 1)];
}

/** `*`, `?` and `[abc]` against a whole name, without regular expressions. */
export function globMatch(pattern, name) {
  let p = 0;
  let n = 0;
  let star = -1;
  let mark = 0;
  while (n < name.length) {
    if (p < pattern.length && pattern[p] === '*') {
      star = p;
      mark = n;
      p += 1;
      continue;
    }
    if (p < pattern.length) {
      const [size, ok] = globOne(pattern, p, name[n]);
      if (ok) {
        p += size;
        n += 1;
        continue;
      }
    }
    if (star < 0) return false;
    mark += 1;
    p = star + 1;
    n = mark;
  }
  while (p < pattern.length && pattern[p] === '*') p += 1;
  return p === pattern.length;
}

function globOne(pattern, at, ch) {
  if (pattern[at] === '?') return [1, true];
  const end = pattern.indexOf(']', at + 2);
  if (pattern[at] !== '[' || end < 0) return [1, pattern[at] === ch];
  let body = pattern.slice(at + 1, end);
  const negate = body[0] === '!' || body[0] === '^';
  if (negate) body = body.slice(1);
  let hit = false;
  let k = 0;
  while (k < body.length) {
    if (k + 2 < body.length && body[k + 1] === '-') {
      hit = hit || (body[k] <= ch && ch <= body[k + 2]);
      k += 3;
    } else {
      hit = hit || body[k] === ch;
      k += 1;
    }
  }
  return [end - at + 1, hit !== negate];
}

const CLASSES = {
  alnum: 'A-Za-z0-9',
  alpha: 'A-Za-z',
  digit: '0-9',
  lower: 'a-z',
  upper: 'A-Z',
  space: ' \\t',
  blank: ' \\t',
  xdigit: '0-9A-Fa-f',
  punct: '!-\\/:-@\\[-`{-~',
};
const LETTER_CLASSES = { w: '[A-Za-z0-9_]', W: '[^A-Za-z0-9_]', s: '[ \\t]', S: '[^ \\t]' };
const BOUNDARY = '(?:(?<![A-Za-z0-9_])(?=[A-Za-z0-9_])|(?<=[A-Za-z0-9_])(?![A-Za-z0-9_]))';
const escapeChar = (ch) => ('\\^$.*+?()[]{}|/'.includes(ch) ? `\\${ch}` : ch);

/** A sticky match at `i`, or null. */
function matchAt(re, s, i) {
  const sticky = new RegExp(re.source, 'y');
  sticky.lastIndex = i;
  return sticky.exec(s);
}

/**
 * A pattern as typed, rewritten into syntax Python and JavaScript read the same way.
 * kind: fixed, basic (grep), extended (grep -E), findstr or net (PowerShell).
 */
function regexSource(pattern, kind) {
  if (kind === 'fixed') return [...pattern].map(escapeChar).join('');
  const ere = kind === 'extended' || kind === 'net';
  const n = pattern.length;
  let out = '';
  let i = 0;
  let fresh = true;
  let repeated = false;
  while (i < n) {
    const ch = pattern[i];
    i += 1;
    const wasRepeated = repeated;
    repeated = false;
    if (ch === '\\') {
      if (i >= n) need();
      const next = pattern[i];
      i += 1;
      if (kind === 'findstr') {
        if ('\\.*[]^$"'.includes(next)) out += escapeChar(next);
        else if ('<>'.includes(next)) out += BOUNDARY;
        else {
          out += '\\\\';
          i -= 1;
        }
      } else if (Object.hasOwn(LETTER_CLASSES, next)) out += LETTER_CLASSES[next];
      else if (next === 'd' && kind === 'net') out += '[0-9]';
      else if (next === 'D' && kind === 'net') out += '[^0-9]';
      else if (next === 'b' || ('<>'.includes(next) && kind !== 'net')) out += BOUNDARY;
      else if (!ere && '|()'.includes(next)) {
        out += next;
        fresh = next !== ')';
        continue;
      } else if (!ere && '+?'.includes(next) && !fresh && !wasRepeated) {
        out += next;
        repeated = true;
      } else if (!ere && next === '{' && !fresh && !wasRepeated) {
        const m = matchAt(/([0-9]{1,3}(?:,[0-9]{0,3})?)\\\}/, pattern, i);
        if (!m) need();
        out += `{${m[1]}}`;
        i += m[0].length;
        repeated = true;
      } else if (/[A-Za-z0-9]/.test(next)) need();
      else out += escapeChar(next);
      fresh = false;
    } else if (ch === '[') {
      const [body, end] = bracket(pattern, i);
      out += body;
      i = end;
      fresh = false;
    } else if (ch === '.') {
      out += '[^\\n]';
      fresh = false;
    } else if (ch === '^') out += fresh || ere ? '^' : '\\^';
    else if (ch === '$') {
      const after = pattern.slice(i, i + 2);
      out += i === n || ere || (kind === 'basic' && (after === '\\)' || after === '\\|')) ? '$' : '\\$';
      fresh = false;
    } else if (ch === '*' && !(fresh && !ere)) {
      if (fresh || wasRepeated) need();
      out += '*';
      repeated = true;
    } else if (ere && '+?'.includes(ch)) {
      if (fresh || (wasRepeated && !(kind === 'net' && ch === '?'))) need();
      out += ch;
      repeated = true;
    } else if (ere && ch === '{') {
      const m = matchAt(/([0-9]{1,3}(?:,[0-9]{0,3})?)\}/, pattern, i);
      if (!m || fresh || wasRepeated) need();
      out += `{${m[1]}}`;
      i += m[0].length;
      repeated = true;
    } else if (ere && '()|'.includes(ch)) {
      if (ch === '(' && pattern[i] === '?') {
        if (pattern.slice(i, i + 2) !== '?:' || kind !== 'net') need();
        out += '(?:';
        i += 2;
      } else out += ch;
      fresh = ch !== ')';
    } else {
      out += escapeChar(ch);
      fresh = false;
    }
  }
  return out;
}

/** A [...] set starting after its "[". */
function bracket(pattern, start) {
  let i = start;
  let out = '[';
  const n = pattern.length;
  if (pattern[i] === '^') {
    out += '^\\n';
    i += 1;
  }
  let first = true;
  while (i < n && (pattern[i] !== ']' || first)) {
    const m = matchAt(/\[:([a-z]+):\]/, pattern, i);
    if (m) {
      if (!Object.hasOwn(CLASSES, m[1])) need();
      out += CLASSES[m[1]];
      i += m[0].length;
    } else if (pattern[i] === '-') {
      out += !first && i + 1 < n && pattern[i + 1] !== ']' ? '-' : '\\-';
      i += 1;
    } else {
      out += '\\[]^'.includes(pattern[i]) ? `\\${pattern[i]}` : pattern[i];
      i += 1;
    }
    first = false;
  }
  if (i >= n) need();
  return [`${out}]`, i + 1];
}

function compileRegex(source, fold) {
  // A repeated group that itself repeats can take exponential time, so it is not simulated.
  const plain = source.replaceAll('\\)', '').replaceAll('\\*', '').replaceAll('\\+', '');
  if (/(?:[*+]|,\})[^()]*\)(?:[*+]|\{[0-9]+,\})/.test(plain)) need();
  try {
    return new RegExp(source, fold ? 'iu' : 'u');
  } catch {
    return need();
  }
}

const VOLUME = ' Volume in drive C has no label.\n Volume Serial Number is 5C1F-9A07\n';
const FREE = 88214503424;

const sum = (list) => list.reduce((a, b) => a + b, 0);
const range = (from, to, step = 1) => {
  const out = [];
  for (let k = from; k < to; k += step) out.push(k);
  return out;
};
const widest = (list) => list.reduce((a, b) => Math.max(a, b.length), 0);
/** Sort by a comparison without changing the original. */
const sorted = (list, compare) => [...list].sort(compare);

/* --------------------------------------------------------------- the tree */

/** The files of one lab, and the commands that read them. */
export class LabFS {
  constructor(lab, { home, start, user, host }) {
    this.shell = lab.shell;
    this.windows = isWindowsShell(lab.shell);
    this.mac = lab.platform === 'macos';
    this.sep = this.windows ? '\\' : '/';
    this.home = home;
    this.user = user;
    this.host = host;
    this.start = start;
    this.failed = false;
    this.empty = false; // a search in this line had no match
    this.root = false;
    const listed = new Map((lab.files || []).map((f) => [this.key(f.path), f]));
    this.nodes = new Map();
    const folders = [home, start];
    for (const entry of [...lab.objectives, ...(lab.commands || [])]) {
      for (const k of ['in', 'cwd']) if (entry[k]) folders.push(entry[k]);
    }
    const wanted = [...(lab.files || []).map((f) => f.path), ...folders.filter((p) => pathOk(p, this.shell))];
    for (const path of wanted) {
      for (const part of this.lineage(path)) {
        const key = this.key(part);
        if (!this.nodes.has(key)) this.nodes.set(key, this.make(part, listed.get(key)));
      }
    }
    for (const node of this.nodes.values()) {
      const parent = this.parent(node);
      if (parent !== node) parent.children.set(this.key(node.name), node);
    }
    const depth = (n) => n.path.split(this.sep).length;
    for (const node of sorted([...this.nodes.values()], (a, b) => depth(b) - depth(a))) {
      if (node.isDir && !(listed.get(this.key(node.path)) || {}).modified) {
        const times = [...node.children.values()].map((c) => c.modified);
        node.modified = times.length ? times.reduce((a, b) => (a > b ? a : b)) : DEFAULT_MODIFIED;
      }
    }
  }

  /* -- building ---------------------------------------------------------- */
  key(path) {
    return this.windows ? path.toLowerCase() : path;
  }

  /** The path's root, every folder on the way, and the path itself. */
  lineage(path) {
    const root = this.windows ? path.slice(0, 3) : '/';
    const out = [root];
    for (const part of path.slice(root.length).split(this.sep)) {
      if (!part) continue;
      const last = out[out.length - 1];
      out.push(`${last}${last.endsWith(this.sep) ? '' : this.sep}${part}`);
    }
    return out;
  }

  make(path, given) {
    const entry = given || { dir: true };
    const isDir = Boolean(entry.dir);
    const name = path.endsWith(this.sep) ? path : rpartition(path, this.sep)[2];
    const mine = path === this.home || path.startsWith(this.home + this.sep);
    let [owner, group] = (entry.owner || (mine ? this.user : 'root')).split(':');
    if (!group) {
      if (this.mac) group = owner === this.user ? 'staff' : 'wheel';
      else group = owner;
    }
    const content = entry.content ? `${entry.content}\n` : entry.content;
    return {
      path,
      name,
      isDir,
      modified: entry.modified || DEFAULT_MODIFIED,
      owner,
      group,
      mode: parseInt(entry.mode || (isDir ? '755' : '644'), 8),
      hidden: Boolean(entry.hidden) || (!this.windows && name.startsWith('.')),
      content: isDir || content === undefined ? null : content,
      size: entry.size !== undefined ? entry.size : utf8Length(content || ''),
      children: new Map(),
    };
  }

  parent(node) {
    const chain = this.lineage(node.path);
    return this.nodes.get(this.key(chain.length > 1 ? chain[chain.length - 2] : chain[0]));
  }

  /** A folder's entries in the order the shell lists them. */
  listing(node) {
    const kids = [...node.children.values()];
    if (this.windows) return kids.sort((a, b) => byCode(a.name.toLowerCase(), b.name.toLowerCase()) || byCode(a.name, b.name));
    if (this.mac) return kids.sort((a, b) => byCode(a.name, b.name));
    return kids.sort((a, b) => collate(a.name, b.name));
  }

  /* -- paths ------------------------------------------------------------- */
  /** `path` as typed at `cwd`, made full and tidy. It need not exist. */
  absolute(typed, cwd) {
    let path = typed;
    let base = '/';
    let rest;
    if (this.windows) {
      path = path.replaceAll('/', '\\');
      if (this.shell === 'powershell' && (path === '~' || path.startsWith('~\\'))) path = this.home + path.slice(1);
      let drive = cwd.slice(0, 2);
      if (/^[A-Za-z]:/.test(path)) {
        drive = path.slice(0, 2).toUpperCase();
        rest = path.slice(2);
        if (!rest.startsWith('\\')) rest = `\\${drive === cwd.slice(0, 2).toUpperCase() ? cwd.slice(3) : ''}\\${rest}`;
      } else rest = path.startsWith('\\') ? path : `${cwd.slice(2)}\\${path}`;
      base = `${drive}\\`;
    } else {
      if (path === '~' || path.startsWith('~/')) path = this.home + path.slice(1);
      rest = path.startsWith('/') ? path : `${cwd}/${path}`;
    }
    const parts = [];
    for (const part of rest.split(this.sep)) {
      if (part === '..') parts.pop();
      else if (part !== '' && part !== '.') parts.push(part);
    }
    return base + parts.join(this.sep);
  }

  find(path, cwd) {
    return this.nodes.get(this.key(this.absolute(path, cwd))) || null;
  }

  /** Whether the user has permission `bit` (4 read, 1 enter) on `node`. */
  may(node, bit) {
    if (this.windows || this.root || this.user === 'root') return true;
    if (node.owner === this.user) return Boolean((node.mode >> 6) & bit);
    if (node.group === this.user || (this.mac && node.group === 'staff')) return Boolean((node.mode >> 3) & bit);
    return Boolean(node.mode & bit);
  }

  /** [node, ''] or [null, reason] with the reason worded the Unix way. */
  lookup(path, cwd) {
    const chain = this.lineage(this.absolute(path, cwd));
    for (const part of chain.slice(0, -1)) {
      const node = this.nodes.get(this.key(part));
      if (!node) return [null, 'No such file or directory'];
      if (!node.isDir) return [null, 'Not a directory'];
      if (!this.may(node, 1)) return [null, 'Permission denied'];
    }
    const node = this.nodes.get(this.key(chain[chain.length - 1]));
    if (!node) return [null, 'No such file or directory'];
    if (!node.isDir && path.length > 1 && path.endsWith(this.sep)) return [null, 'Not a directory'];
    return [node, ''];
  }

  /** `line` with every argument that names a file here replaced by its full path. */
  canonical(line, cwd) {
    const words = trim(line).match(/(?:[^ \t"']|"[^"]*"|'[^']*'|["'])+/g) || [];
    const out = words.map((raw, i) => {
      const quoted = raw.length > 1 && raw[0] === raw[raw.length - 1] && `"'`.includes(raw[0]);
      const word = quoted ? raw.slice(1, -1) : raw;
      const slash = this.shell === 'cmd' && word.startsWith('/');
      const node = i === 0 || !word || word.startsWith('-') || slash ? null : this.find(word, cwd);
      return node ? `"${node.path}"` : raw;
    });
    return squash(out.join(' '));
  }

  /* -- running a line ---------------------------------------------------- */
  /** [output, folder] for a line this filesystem can answer, else null. */
  run(typed, cwd) {
    this.root = false;
    this.failed = false;
    this.empty = false;
    try {
      if (!this.nodes.has(this.key(cwd))) return null;
      let answer;
      if (this.shell === 'powershell') answer = this.runPowershell(typed, cwd);
      else answer = this.windows ? this.runCmd(typed, cwd) : this.runPosix(typed, cwd);
      if (answer && (this.empty || (!answer[0] && answer[1] === cwd))) this.failed = true;
      return answer;
    } catch (err) {
      if (err instanceof Need) return null;
      throw err;
    } finally {
      this.root = false;
    }
  }

  /** An error message, noted in failed. */
  fail(text) {
    this.failed = true;
    return text;
  }

  show(chunks) {
    let text = chunks.map((c) => c[1]).join('');
    const points = [...text];
    if (points.length > FS_LIMITS.maxPrinted) text = `${points.slice(0, FS_LIMITS.maxPrinted).join('')}\n[sim] The rest is cut off here.`;
    return text.endsWith('\n') ? text.slice(0, -1) : text;
  }

  textOf(node) {
    return node.content === null ? need() : node.content; // a binary file: its bytes are not in the lab
  }

  /* ====================================================== bash and zsh === */
  runPosix(typed, cwd) {
    const [stages, quiet] = this.posixWords(typed);
    let stdin = null;
    const shown = [];
    for (let i = 0; i < stages.length; i += 1) {
      let words = stages[i];
      const last = i === stages.length - 1;
      this.root = false;
      if (words[0][0] === 'sudo' && words.length > 1 && !words[1][0].startsWith('-')) {
        this.root = true;
        words = words.slice(1);
      }
      const name = words[0][0];
      if (name === 'cd') {
        if (stages.length > 1 || this.root) return null;
        return this.posixCd(this.expand(words.slice(1), cwd), cwd);
      }
      if (!Object.hasOwn(POSIX, name)) return null;
      const chunks = POSIX[name](this, this.expand(words.slice(1), cwd), stdin, cwd, last);
      shown.push(...chunks.filter((c) => (last || c[0]) && !(c[0] && quiet)));
      stdin = chunks
        .filter((c) => !c[0])
        .map((c) => c[1])
        .join('');
    }
    this.failed = !shown.some((c) => !c[0] && c[1]);
    return [this.show(shown), cwd];
  }

  /** Split a line into pipeline stages of [word, has a live wildcard]. Refuses what isn't simulated. */
  posixWords(line) {
    let typed = line;
    let quiet = false;
    const m = /[ \t]+2>[ \t]*\/dev\/null$/.exec(typed);
    if (m) {
      quiet = true;
      typed = typed.slice(0, m.index);
    }
    const stages = [[]];
    let word = null;
    let glob = false;
    let i = 0;
    const n = typed.length;
    const variable = (at) => {
      const v = matchAt(/\$(?:([A-Za-z_][A-Za-z0-9_]*)|\{([A-Za-z_][A-Za-z0-9_]*)\})/, typed, at);
      if (!v) {
        if (at + 1 < n && /[({0-9?$!#@*-]/.test(typed[at + 1])) need();
        return ['$', at + 1];
      }
      const name = v[1] || v[2];
      if (name !== 'HOME' && name !== 'USER') need();
      return [name === 'HOME' ? this.home : this.user, at + v[0].length];
    };
    const push = () => {
      if (word !== null) stages[stages.length - 1].push([word, glob]);
      word = null;
      glob = false;
    };
    while (i < n) {
      const ch = typed[i];
      if (ch === ' ' || ch === '\t') {
        push();
        i += 1;
      } else if (ch === '|') {
        push();
        if (!stages[stages.length - 1].length || typed[i + 1] === '|' || typed[i + 1] === '&') need();
        stages.push([]);
        i += 1;
      } else if (ch === "'") {
        const end = typed.indexOf("'", i + 1);
        if (end < 0) need();
        word = (word || '') + typed.slice(i + 1, end);
        i = end + 1;
      } else if (ch === '"') {
        word = word || '';
        i += 1;
        while (i < n && typed[i] !== '"') {
          if (typed[i] === '\\' && i + 1 < n && '"\\$`'.includes(typed[i + 1])) {
            word += typed[i + 1];
            i += 2;
          } else if (typed[i] === '$') {
            const [value, end] = variable(i);
            word += value;
            i = end;
          } else if (typed[i] === '`') need();
          else {
            word += typed[i];
            i += 1;
          }
        }
        if (i >= n) need();
        i += 1;
      } else if (ch === '\\') {
        if (i + 1 >= n) need();
        word = (word || '') + typed[i + 1];
        i += 2;
      } else if (ch === '$') {
        const [value, end] = variable(i);
        word = (word || '') + value;
        i = end;
      } else if (ch === '~' && word === null && (i + 1 === n || ' \t/|'.includes(typed[i + 1]))) {
        word = this.home;
        i += 1;
      } else if (';&<>()`{}!\n'.includes(ch) || (ch === '#' && word === null)) need();
      else {
        glob = glob || '*?['.includes(ch);
        word = (word || '') + ch;
        i += 1;
      }
    }
    push();
    if (stages.some((s) => !s.length)) need();
    return [stages, quiet];
  }

  /** Wildcards in the last part of a path, as the shell expands them. */
  expand(words, cwd) {
    const out = [];
    for (const [word, glob] of words) {
      const [head, slash, tail] = rpartition(word, '/');
      if (glob && /[*?[]/.test(head)) need();
      if (!glob || word.startsWith('-') || !/[*?[]/.test(tail)) {
        out.push(word);
        continue;
      }
      const folder = this.find(slash ? head + slash : '.', cwd);
      const names =
        folder && folder.isDir
          ? this.listing(folder)
              .filter((n) => globMatch(tail, n.name) && (tail.startsWith('.') || !n.hidden))
              .map((n) => n.name)
          : [];
      if (!names.length && this.shell === 'zsh') need();
      if (names.length) out.push(...names.map((name) => head + slash + name));
      else out.push(word);
    }
    return out;
  }

  posixCd(args, cwd) {
    if (args.length > 1 || args[0] === '-') return null;
    const target = args.length ? args[0] : this.home;
    let [node, why] = this.lookup(target, cwd);
    if (node && !node.isDir) [node, why] = [null, 'Not a directory'];
    if (node && !this.may(node, 1)) [node, why] = [null, 'Permission denied'];
    if (node) return ['', node.path];
    if (this.shell === 'zsh') return [this.fail(`cd: ${why.toLowerCase()}: ${target}`), cwd];
    return [this.fail(`bash: cd: ${target}: ${why}`), cwd];
  }

  /** Read -abc, -n 5, -n5 and --long options. An unknown one is not simulated. */
  options(args, flags, values = '', long = {}) {
    const opts = {};
    const order = [];
    const rest = [];
    let i = 0;
    while (i < args.length) {
      const a = args[i];
      i += 1;
      if (a === '--') {
        rest.push(...args.slice(i));
        break;
      }
      if (a.startsWith('--')) {
        const eq = a.indexOf('=');
        const key = eq < 0 ? a.slice(2) : a.slice(2, eq);
        const short = Object.hasOwn(long, key) ? long[key] : null;
        if (short === null || eq >= 0 !== values.includes(short)) need();
        opts[short] = eq >= 0 ? a.slice(eq + 1) : true;
        continue;
      }
      if (a.length < 2 || a[0] !== '-') {
        rest.push(a);
        continue;
      }
      let j = 1;
      while (j < a.length) {
        const ch = a[j];
        j += 1;
        if (flags.includes(ch)) opts[ch] = true;
        else if (values.includes(ch)) {
          let value;
          if (j < a.length) value = a.slice(j);
          else if (i < args.length) {
            value = args[i];
            i += 1;
          } else need();
          order.push([ch, value]);
          opts[ch] = value;
          break;
        } else need();
      }
    }
    return [opts, rest, order];
  }

  /** [label, text or null, problem] for each file argument, or for the piped input. */
  read(files, stdin, cwd) {
    if (!files.length || (files.length === 1 && files[0] === '-')) {
      if (stdin === null) need(); // would wait for the keyboard
      return [['', stdin, '']];
    }
    return files.map((f) => {
      let [node, why] = this.lookup(f, cwd);
      if (node && node.isDir) why = 'Is a directory';
      else if (node && !this.may(node, 4)) why = 'Permission denied';
      return !node || why ? [f, null, why] : [f, this.textOf(node), ''];
    });
  }

  /* -- ls ---------------------------------------------------------------- */
  date(node) {
    const m = node.modified;
    return `${MONTHS[Number(m.slice(5, 7)) - 1]} ${String(Number(m.slice(8, 10))).padStart(2)} ${m.slice(11)}`;
  }

  perms(node) {
    let out = node.isDir ? 'd' : '-';
    for (const [shift, special, letter] of [
      [6, 0o4000, 's'],
      [3, 0o2000, 's'],
      [0, 0o1000, 't'],
    ]) {
      const bits = (node.mode >> shift) & 7;
      let x = bits & 1 ? 'x' : '-';
      if (node.mode & special) x = bits & 1 ? letter : letter.toUpperCase();
      out += (bits & 4 ? 'r' : '-') + (bits & 2 ? 'w' : '-') + x;
    }
    return out;
  }

  sizeOf(node) {
    if (!node.isDir) return node.size;
    return this.mac ? 64 + 32 * node.children.size : 4096;
  }

  human(size) {
    if (size < 1024) return this.mac ? `${size}B` : String(size);
    const units = 'KMGTP';
    let power = 0;
    let scale = 1024;
    while (size >= scale * 1024 && power < 4) {
      scale *= 1024;
      power += 1;
    }
    let tenths;
    let whole;
    if (this.mac) {
      tenths = Math.floor((size * 20 + scale) / (scale * 2));
      whole = Math.floor((size * 2 + scale) / (scale * 2));
    } else {
      tenths = Math.ceil((size * 10) / scale);
      whole = Math.ceil(size / scale);
    }
    if (tenths < 100) return `${Math.floor(tenths / 10)}.${tenths % 10}${units[power]}`;
    if (whole >= 1024 && power < 4) return `1.0${units[power + 1]}`;
    return `${whole}${units[power]}`;
  }

  links(node) {
    if (!node.isDir) return 1;
    return 2 + (this.mac ? node.children.size : [...node.children.values()].filter((c) => c.isDir).length);
  }

  long(rows, human) {
    const cells = rows.map(([, n]) => [String(this.links(n)), n.owner, n.group, human ? this.human(this.sizeOf(n)) : String(this.sizeOf(n))]);
    const wide = [0, 1, 2, 3].map((k) => widest(cells.map((c) => c[k])));
    const gap = this.mac ? '  ' : ' ';
    return rows
      .map(([name, n], k) => {
        const c = cells[k];
        return `${this.perms(n)}${gap}${c[0].padStart(wide[0])} ${c[1].padEnd(wide[1])}${gap}${c[2].padEnd(wide[2])}${gap}${c[3].padStart(wide[3])} ${this.date(n)} ${name}\n`;
      })
      .join('');
  }

  /** Names in columns that fit 80 characters, filled downwards like the real ls. */
  columns(names) {
    if (!names.length) return '';
    const n = names.length;
    const grid = (rows, width) =>
      range(0, rows)
        .map(
          (r) =>
            `${range(r, n, rows)
              .map((k) => (k + rows < n ? names[k].padEnd(width(k)) : names[k]))
              .join('')}\n`,
        )
        .join('');
    if (this.mac) {
      const wide = Math.floor((widest(names) + 8) / 8) * 8;
      return grid(Math.ceil(n / Math.max(1, Math.floor(WIDTH / wide))), () => wide);
    }
    for (let rows = 1; rows <= n; rows += 1) {
      const widths = range(0, n, rows).map((k) => widest(names.slice(k, k + rows)));
      if (sum(widths) + 2 * (widths.length - 1) < WIDTH || rows === n) return grid(rows, (k) => widths[Math.floor(k / rows)] + 2);
    }
    return '';
  }

  ls(args, stdin, cwd, tty) {
    const [opts, paths] = this.options(args, 'alAh1drtSF', '', { all: 'a', 'almost-all': 'A', 'human-readable': 'h', reverse: 'r', directory: 'd' });
    const chunks = [];
    const files = [];
    const folders = [];
    for (const p of paths.length ? paths : ['.']) {
      const [node, why] = this.lookup(p, cwd);
      if (!node) chunks.push([true, this.mac ? `ls: ${p}: ${why}\n` : `ls: cannot access '${p}': ${why}\n`]);
      else if (node.isDir && !opts.d) folders.push([p, node]);
      else files.push([p, node]);
    }
    const order = (list) => {
      const rows = sorted(list, (a, b) => (this.mac ? byCode(a[0], b[0]) : collate(a[0], b[0])));
      if (opts.S) rows.sort((a, b) => this.sizeOf(b[1]) - this.sizeOf(a[1]));
      else if (opts.t) rows.sort((a, b) => byCode(b[1].modified, a[1].modified));
      return opts.r ? rows.reverse() : rows;
    };
    const show = (rows, total) => {
      const quoted = tty && !this.mac && rows.some(([name]) => quoteName(name) !== name);
      const mark = (n) => {
        if (!opts.F) return '';
        if (n.isDir) return '/';
        return n.mode & 0o111 ? '*' : '';
      };
      const named = rows.map(([name, n]) => [(quoted && quoteName(name) === name ? ' ' : '') + (quoted ? quoteName(name) : name) + mark(n), n]);
      if (!opts.l) {
        const names = named.map(([name]) => name);
        return opts['1'] || !tty ? joined(names) : this.columns(names);
      }
      let head = '';
      if (total && this.mac) head = `total ${sum(rows.filter(([, n]) => !n.isDir).map(([, n]) => Math.ceil(n.size / 4096) * 8))}\n`;
      else if (total) {
        const blocks = sum(rows.map(([, n]) => Math.ceil(this.sizeOf(n) / 4096) * 4));
        head = `total ${opts.h ? this.human(blocks * 1024) : blocks}\n`;
      }
      return head + this.long(named, Boolean(opts.h));
    };
    if (files.length) chunks.push([false, show(order(files), false)]);
    (folders.length > 1 ? order(folders) : folders).forEach(([p, node], k) => {
      if (paths.length > 1) chunks.push([false, `${k || files.length ? '\n' : ''}${p}:\n`]);
      if (!this.may(node, 4)) {
        chunks.push([true, this.mac ? `ls: ${node.name}: Permission denied\n` : `ls: cannot open directory '${p}': Permission denied\n`]);
        return;
      }
      const rows = this.listing(node)
        .filter((n) => !n.hidden || opts.a || opts.A)
        .map((n) => [n.name, n]);
      if (opts.a) rows.push(['.', node], ['..', this.parent(node)]);
      chunks.push([false, show(order(rows), true)]);
    });
    return chunks;
  }

  /* -- reading files ----------------------------------------------------- */
  cat(args, stdin, cwd, tty, name = 'cat') {
    const [opts, files] = this.options(args, name === 'cat' ? 'n' : '');
    let number = 0;
    return this.read(files, stdin, cwd).map(([label, text, why]) => {
      if (text === null) return [true, `${name}: ${this.mac ? label : quoteName(label)}: ${why}\n`];
      if (!opts.n) return [false, text];
      return [
        false,
        lines(text)
          .map((line) => {
            number += 1;
            return `${String(number).padStart(6)}\t${line}\n`;
          })
          .join(''),
      ];
    });
  }

  headTail(name, given, stdin, cwd) {
    const short = given.some((a) => /^-[0-9]+$/.test(a));
    const args = given.map((a) => (/^-[0-9]+$/.test(a) ? `-n${a.slice(1)}` : a));
    const [opts, files] = this.options(args, 'q', 'n', { lines: 'n' });
    if (short && name === 'tail' && files.length > 1) need();
    const count = opts.n === undefined ? '10' : opts.n;
    const skip = name === 'tail' && count.startsWith('+');
    const digits = skip ? count.replace(/^\++/, '') : count;
    if (!isDigits(digits)) need();
    const n = Number(digits);
    const chunks = [];
    let shown = 0;
    for (const [label, text, why] of this.read(files, stdin, cwd)) {
      if (text === null && why !== 'Is a directory') {
        chunks.push([true, this.mac ? `${name}: ${label}: ${why}\n` : `${name}: cannot open '${label}' for reading: ${why}\n`]);
        continue;
      }
      if (files.length > 1 && !opts.q) chunks.push([false, `${shown ? '\n' : ''}==> ${label} <==\n`]);
      shown += 1;
      if (text === null) {
        chunks.push([true, `${name}: error reading '${label}': ${why}\n`]);
        continue;
      }
      const all = lines(text);
      let part;
      if (skip) part = all.slice(Math.max(0, n - 1));
      else if (name === 'head') part = all.slice(0, n);
      else part = all.slice(n < all.length ? all.length - n : 0);
      chunks.push([false, joined(part)]);
    }
    return chunks;
  }

  wc(args, stdin, cwd) {
    const [opts, files] = this.options(args, 'lwc', '', { lines: 'l', words: 'w', bytes: 'c' });
    const picked = ['l', 'w', 'c'].filter((k) => opts[k]);
    const want = picked.length ? picked : ['l', 'w', 'c'];
    const rows = this.read(files, stdin, cwd).map(([label, text, why]) => [
      label,
      text === null ? null : { l: lines(text).length, w: (text.match(/[^ \t\n\r\f\v]+/g) || []).length, c: utf8Length(text) },
      why,
    ]);
    const good = rows.map((r) => r[1]).filter(Boolean);
    const total = Object.fromEntries(['l', 'w', 'c'].map((k) => [k, sum(good.map((c) => c[k]))]));
    let wide;
    if (this.mac) wide = 8;
    else if (!files.length) wide = want.length > 1 ? 7 : 1;
    else if (files.length === 1 && want.length === 1) wide = 1;
    else wide = rows.some((r) => r[2] === 'Is a directory') ? 7 : String(total.c).length;
    const row = (counts, label) => `${want.map((k) => String(counts[k]).padStart(wide)).join(this.mac ? '' : ' ')}${label ? ` ${label}` : ''}\n`;
    const chunks = [];
    for (const [label, counts, why] of rows) {
      if (counts) chunks.push([false, row(counts, label)]);
      else {
        chunks.push([true, `wc: ${label}: ${why}\n`]);
        if (why === 'Is a directory' && !this.mac) chunks.push([false, row({ l: 0, w: 0, c: 0 }, label)]);
      }
    }
    if (files.length > 1) chunks.push([false, row(total, 'total')]);
    return chunks;
  }

  /* -- grep -------------------------------------------------------------- */
  walk(node) {
    const out = [node];
    if (node.isDir && this.may(node, 5)) for (const child of this.listing(node)) out.push(...this.walk(child));
    return out;
  }

  grep(given, stdin, cwd, tty, extended = false) {
    const args = given
      .filter((a) => !['--color', '--color=auto', '--color=always', '--colour=auto'].includes(a))
      .map((a) => (/^-[0-9]+$/.test(a) ? `-C${a.slice(1)}` : a));
    const [opts, found, order] = this.options(args, 'ivcnlLowrRHhEFqs', 'eABCm', {
      'ignore-case': 'i',
      'invert-match': 'v',
      count: 'c',
      'line-number': 'n',
      'files-with-matches': 'l',
      'only-matching': 'o',
      'word-regexp': 'w',
      recursive: 'r',
      'extended-regexp': 'E',
      'fixed-strings': 'F',
      'no-filename': 'h',
      'with-filename': 'H',
    });
    let rest = found;
    let patterns = order.filter(([k]) => k === 'e').map(([, v]) => v);
    if (!patterns.length) {
      if (!rest.length) need();
      patterns = [rest[0]];
      rest = rest.slice(1);
    }
    let kind = extended || opts.E ? 'extended' : 'basic';
    if (opts.F) kind = 'fixed';
    let source = patterns.map((p) => `(?:${regexSource(p, kind)})`).join('|');
    if (opts.w) source = `(?<![A-Za-z0-9_])(?:${source})(?![A-Za-z0-9_])`;
    const rx = compileRegex(source, Boolean(opts.i));
    const around = {};
    for (const k of ['A', 'B', 'C', 'm']) {
      if (opts[k] === undefined) continue;
      if (!isDigits(opts[k])) need();
      around[k] = Number(opts[k]);
    }
    const after = around.A ?? around.C ?? 0;
    const before = around.B ?? around.C ?? 0;
    const deep = Boolean(opts.r || opts.R);
    const bare = deep && !rest.length;
    if (bare) rest = ['.'];
    const chunks = [];
    const sources = [];
    if (!rest.length) sources.push(...this.read([], stdin, cwd).map(([label, text]) => [label, text]));
    for (const p of rest) {
      let [node, why] = this.lookup(p, cwd);
      if (node && node.isDir && !deep) why = 'Is a directory';
      else if (node && !this.may(node, 4)) why = 'Permission denied';
      if (!node || why) {
        if (!opts.s) chunks.push([true, `grep: ${p}: ${why}\n`]);
        continue;
      }
      if (!node.isDir) {
        sources.push([p, this.textOf(node)]);
        continue;
      }
      const base = bare ? '' : `${p.replace(/\/+$/, '')}/`;
      for (const item of this.walk(node).slice(1)) {
        const label = base + item.path.slice(node.path.replace(/\/+$/, '').length + 1);
        if (!this.may(item, item.isDir ? 5 : 4)) {
          if (!opts.s) chunks.push([true, `grep: ${label}: Permission denied\n`]);
        } else if (item.content !== null) sources.push([label, item.content]);
      }
    }
    const named = Boolean(opts.H) || (!opts.h && (rest.length > 1 || (deep && rest.some((p) => this.find(p, cwd)?.isDir))));
    this.empty = true;
    for (const [label, text] of sources) {
      const shownName = label || '(standard input)';
      const tag = named ? shownName : '';
      const all = lines(text);
      let hits = range(0, all.length).filter((k) => rx.test(all[k]) !== Boolean(opts.v));
      if (around.m !== undefined) hits = hits.slice(0, around.m);
      if (hits.length) this.empty = false;
      if (opts.q) continue;
      if (opts.l || opts.L) {
        if (hits.length > 0 === Boolean(opts.l)) chunks.push([false, `${shownName}\n`]);
        continue;
      }
      if (opts.c) {
        chunks.push([false, `${tag ? `${tag}:` : ''}${hits.length}\n`]);
        continue;
      }
      const rows = [];
      const chosen = new Set(hits);
      let shown = -1;
      const each = opts.o ? new RegExp(rx.source, `${rx.flags}g`) : null;
      for (const k of hits) {
        if (opts.o) {
          if (!opts.v) for (const m of all[k].matchAll(each)) if (m[0]) rows.push(`${tag ? `${tag}:` : ''}${opts.n ? `${k + 1}:` : ''}${m[0]}\n`);
          continue;
        }
        const start = Math.max(k - before, shown + 1);
        if ((before || after) && shown >= 0 && start > shown + 1) rows.push('--\n');
        const stop = Math.min(k + after, all.length - 1);
        for (let x = start; x <= stop; x += 1) {
          if (x > k && chosen.has(x)) break;
          const mark = chosen.has(x) ? ':' : '-';
          rows.push(`${tag ? tag + mark : ''}${opts.n ? `${x + 1}${mark}` : ''}${all[x]}\n`);
          shown = x;
        }
      }
      chunks.push([false, rows.join('')]);
    }
    return chunks;
  }

  /* -- text filters ------------------------------------------------------ */
  inputLines(name, files, stdin, cwd) {
    const all = [];
    const errors = [];
    for (const [label, text, why] of this.read(files, stdin, cwd)) {
      if (text === null) errors.push([true, `${name}: ${label}: ${why}\n`]);
      else for (const line of lines(text)) all.push(line);
    }
    return [all, errors];
  }

  sort(args, stdin, cwd) {
    const [opts, files] = this.options(args, 'rnu', '', { reverse: 'r', 'numeric-sort': 'n', unique: 'u' });
    const [all, errors] = this.inputLines('sort', files, stdin, cwd);
    if (errors.length) return this.mac ? errors.slice(0, 1) : [[true, errors[0][1].replace('sort: ', 'sort: cannot read: ')]];
    const number = (line) => {
      const m = /^[ \t]*(-?[0-9]*(?:\.[0-9]*)?)/.exec(line);
      return /[0-9]/.test(m[1]) ? Number(m[1]) : 0;
    };
    const compare = (a, b) => {
      if (opts.n) {
        const x = number(a);
        const y = number(b);
        if (x !== y) return x < y ? -1 : 1;
        if (opts.u) return 0;
      }
      return collate(a, b);
    };
    all.sort(opts.r ? (a, b) => compare(b, a) : compare);
    return [[false, joined(opts.u ? all.filter((x, k) => k === 0 || compare(all[k - 1], x) !== 0) : all)]];
  }

  uniq(args, stdin, cwd) {
    const [opts, files] = this.options(args, 'cdu', '', { count: 'c', repeated: 'd', unique: 'u' });
    if (files.length > 1) need();
    const [all, errors] = this.inputLines('uniq', files, stdin, cwd);
    if (errors.length) return errors;
    const groups = [];
    for (const line of all) {
      const last = groups[groups.length - 1];
      if (last && last[0] === line) last[1] += 1;
      else groups.push([line, 1]);
    }
    const wide = this.mac ? 4 : 7;
    return [
      [
        false,
        joined(
          groups.filter(([, n]) => (!opts.d || n > 1) && (!opts.u || n === 1)).map(([line, n]) => (opts.c ? `${String(n).padStart(wide)} ${line}` : line)),
        ),
      ],
    ];
  }

  cut(args, stdin, cwd) {
    const [opts, files] = this.options(args, 's', 'dfc', { delimiter: 'd', fields: 'f', characters: 'c' });
    const sep = opts.d === undefined ? '\t' : opts.d;
    if ((opts.f === undefined) === (opts.c === undefined) || [...sep].length !== 1) need();
    const ranges = (opts.f ?? opts.c).split(',').map((part) => {
      const m = /^([0-9]{1,4})?(-)?([0-9]{1,4})?$/.exec(part);
      if (!m || !part || part === '-') need();
      const low = Number(m[1] || 1);
      if (m[3]) return [low, Number(m[3])];
      return [low, m[2] ? 99999 : low];
    });
    const keep = (_, k) => ranges.some(([a, b]) => a <= k + 1 && k + 1 <= b);
    const [all, errors] = this.inputLines('cut', files, stdin, cwd);
    const out = [];
    for (const line of all) {
      if (opts.c !== undefined) out.push([...line].filter(keep).join(''));
      else if (line.includes(sep)) out.push(line.split(sep).filter(keep).join(sep));
      else if (!opts.s) out.push(line);
    }
    return [...errors, [false, joined(out)]];
  }

  /** Only the everyday form: awk '{print $1, $NF}', with an optional -F. */
  awk(args, stdin, cwd) {
    const [opts, rest] = this.options(args, '', 'F');
    if (!rest.length) need();
    const m = /^[ \t]*\{[ \t]*print[ \t]*((?:\$(?:[0-9]{1,2}|NF)(?:[ \t]*,[ \t]*|[ \t]*))+)\}[ \t]*$/.exec(rest[0].replace(/[ \t]+\}/g, '}'));
    const sep = opts.F;
    if (!m || m[1].trimEnd().endsWith(',') || (sep !== undefined && ([...sep].length !== 1 || ' \\'.includes(sep)))) need();
    const fields = m[1].split(',').map((group) => [...group.matchAll(/\$([0-9]+|NF)/g)].map((x) => x[1]));
    const [all, errors] = this.inputLines('awk', rest.slice(1), stdin, cwd);
    const out = all.map((line) => {
      let cells = sep === undefined ? line.match(/[^ \t]+/g) || [] : line.split(sep);
      if (sep !== undefined && line === '') cells = [];
      const cell = (name) => {
        const k = name === 'NF' ? cells.length : Number(name);
        if (k === 0) return line;
        return k <= cells.length ? cells[k - 1] : '';
      };
      return fields.map((group) => group.map(cell).join('')).join(' ');
    });
    return [...errors, [false, joined(out)]];
  }

  findFiles(given, stdin, cwd) {
    const starts = [];
    let args = given;
    while (args.length && !args[0].startsWith('-')) {
      starts.push(args[0]);
      args = args.slice(1);
    }
    if (!starts.length && this.mac) need();
    const tests = [];
    let depth = 99;
    let i = 0;
    while (i < args.length) {
      const key = args[i];
      if (key === '-print') {
        i += 1;
        continue;
      }
      if (i + 1 >= args.length) need();
      const value = args[i + 1];
      i += 2;
      if (key === '-name') tests.push((n) => globMatch(value, n.name));
      else if (key === '-iname') tests.push((n) => globMatch(value.toLowerCase(), n.name.toLowerCase()));
      else if (key === '-type' && (value === 'f' || value === 'd')) tests.push((n) => n.isDir === (value === 'd'));
      else if (key === '-user') tests.push((n) => n.owner === value);
      else if (key === '-perm' && /^[-/]?[0-7]{3,4}$/.test(value)) {
        const bits = parseInt(value.replace(/^[-/]/, ''), 8);
        tests.push((n) => {
          if (value[0] === '-') return (n.mode & bits) === bits;
          return value[0] === '/' ? Boolean(n.mode & bits) : n.mode === bits;
        });
      } else if (key === '-size' && /^[+-]?[0-9]{1,6}[ckMG]$/.test(value)) {
        const unit = { c: 1, k: 1024, M: 1024 ** 2, G: 1024 ** 3 }[value[value.length - 1]];
        const amount = Number(value.replace(/[^0-9]/g, ''));
        tests.push((n) => {
          const size = Math.ceil(this.sizeOf(n) / unit);
          if (value[0] === '+') return size > amount;
          return value[0] === '-' ? size < amount : size === amount;
        });
      } else if (key === '-maxdepth' && isDigits(value)) depth = Number(value);
      else need();
    }
    const chunks = [];
    const visit = (node, label, level) => {
      if (tests.every((t) => t(node))) chunks.push([false, `${label}\n`]);
      if (!node.isDir || level >= depth) return;
      if (!this.may(node, 4) || !this.may(node, 1)) {
        chunks.push([true, this.mac ? `find: ${label}: Permission denied\n` : `find: \u2018${label}\u2019: Permission denied\n`]);
        return;
      }
      for (const child of this.listing(node)) visit(child, `${label.replace(/\/+$/, '')}/${child.name}`, level + 1);
    };
    for (const p of starts.length ? starts : ['.']) {
      const [node, why] = this.lookup(p, cwd);
      if (node) visit(node, p, 0);
      else chunks.push([true, this.mac ? `find: ${p}: ${why}\n` : `find: \u2018${p}\u2019: ${why}\n`]);
    }
    return chunks;
  }

  file(args, stdin, cwd) {
    if (!args.length || args.some((a) => a.startsWith('-'))) need();
    const shells = { bash: 'Bourne-Again shell script', sh: 'POSIX shell script', python3: 'Python script' };
    const rows = args.map((p) => {
      const [node, why] = this.lookup(p, cwd);
      let kind;
      if (!node) kind = `cannot open \`${p}' (${why})`;
      else if (node.isDir) kind = 'directory';
      else if (!this.may(node, 4)) kind = 'regular file, no read permission';
      else if (node.size === 0) kind = 'empty';
      else if (node.content === null) need();
      else {
        const coding = /^[\t\n\r -~]*$/.test(node.content) ? 'ASCII text' : 'Unicode text, UTF-8 text';
        const m = /^#! ?(?:\/usr\/bin\/env |\/usr\/bin\/|\/bin\/)(bash|sh|python3)\n/.exec(node.content);
        kind = m ? `${shells[m[1]]}, ${coding} executable` : coding;
      }
      return [`${p}:`, kind];
    });
    const wide = widest(rows.map((r) => r[0]));
    return [[false, joined(rows.map(([a, b]) => `${a.padEnd(wide)} ${b}`))]];
  }

  echo(args) {
    if (args.length && /^-[neE]+$/.test(args[0])) need();
    return [[false, `${args.join(' ')}\n`]];
  }

  fact(args, value) {
    return args.length ? need() : [[false, `${value}\n`]];
  }

  /* ==================================================== Command Prompt === */
  /** Pipeline stages of words. Quotes stay on the word so the command can tell. */
  windowsWords(line) {
    let typed = line;
    let refused;
    if (this.shell === 'cmd') {
      const values = { userprofile: this.home, username: this.user, computername: this.host };
      typed = typed.replace(/%([A-Za-z_]+)%/g, (all, name) => (Object.hasOwn(values, name.toLowerCase()) ? values[name.toLowerCase()] : all));
      refused = '&<>^%';
    } else {
      typed = typed.replace(/\$(?:home|env:userprofile)\b/gi, () => this.home);
      refused = '&<>$(){};@`#';
    }
    const stages = [[]];
    let word = '';
    let quote = '';
    for (const ch of typed) {
      if (quote) {
        word += ch;
        if (ch === quote) quote = '';
        else if ((ch === '$' || ch === '`') && quote === '"' && this.shell === 'powershell') need();
      } else if (ch === '"' || (ch === "'" && this.shell === 'powershell')) {
        quote = ch;
        word += ch;
      } else if (ch === ' ' || ch === '\t' || ch === '|') {
        if (word) stages[stages.length - 1].push(word);
        word = '';
        if (ch === '|') stages.push([]);
      } else if (refused.includes(ch)) need();
      else word += ch;
    }
    if (word) stages[stages.length - 1].push(word);
    if (quote || stages.some((s) => !s.length)) need();
    return stages;
  }

  runCmd(line, cwd) {
    const stages = this.windowsWords(line.replace(/^(cd|chdir|dir|type)(?=[\\./])/i, '$1 '));
    let stdin = null;
    for (const words of stages) {
      const name = words[0].toLowerCase();
      const args = words.slice(1);
      if (name === 'cd' || name === 'chdir') return stages.length > 1 ? null : this.cmdCd(args, cwd);
      if (!Object.hasOwn(CMD, name)) return null;
      stdin = CMD[name](this, args, stdin, cwd);
    }
    return [this.show([[false, stdin || '']]), cwd];
  }

  cmdCd(args, cwd) {
    const jump = args.length > 0 && args[0].toLowerCase() === '/d';
    const target = unquote((jump ? args.slice(1) : args).join(' '));
    if (!target) return jump ? null : [cwd, cwd];
    const full = this.absolute(target, cwd);
    if (full.slice(0, 2).toUpperCase() !== cwd.slice(0, 2).toUpperCase() && !jump) return ['', cwd];
    const node = this.nodes.get(this.key(full));
    if (!node) return [this.fail('The system cannot find the path specified.'), cwd];
    return node.isDir ? ['', node.path] : [this.fail('The directory name is invalid.'), cwd];
  }

  /** [folder, files] for a path whose last part may hold * or ?. */
  pick(path, cwd) {
    const [head, slash, last] = rpartition(path.replaceAll('/', '\\'), '\\');
    if (/[*?]/.test(head)) need();
    const above = slash ? head + slash : '.';
    if (!/[*?]/.test(last)) {
      const node = this.find(path, cwd);
      if (!node) return [this.find(above, cwd), []];
      return node.isDir ? [node, this.listing(node)] : [this.parent(node), [node]];
    }
    const folder = this.find(above, cwd);
    if (!folder || !folder.isDir) return [null, []];
    const tail = last === '*.*' && this.shell === 'cmd' ? '*' : last;
    return [folder, this.listing(folder).filter((n) => globMatch(tail.toLowerCase(), n.name.toLowerCase()))];
  }

  dir(args, stdin, cwd) {
    const flags = args.filter((a) => a.startsWith('/')).map((a) => a.toLowerCase());
    const paths = args.filter((a) => !a.startsWith('/')).map(unquote);
    if (paths.length > 1 || flags.some((f) => !['/a', '/b', '/s', '/ah', '/a:h', '/a-d', '/ad', '/a:d', '/a:-d'].includes(f))) need();
    const kind = (flags.find((f) => f.startsWith('/a')) || '').replaceAll(':', '');
    const names = flags.includes('/b');
    const deep = flags.includes('/s');
    const path = paths.length ? paths[0] : '.';
    const wanted = (n) => {
      if (kind === '/ah' ? !n.hidden : n.hidden && !kind) return false;
      if (kind === '/ad') return n.isDir;
      return kind === '/a-d' ? !n.isDir : true;
    };
    const [folder, found] = this.pick(path, cwd);
    const single = !/[*?]/.test(path) && this.find(path, cwd) === folder;
    if (!folder) {
      return this.find(path, cwd) ? this.fail('File Not Found\n') : this.fail(`${names ? '' : `${VOLUME}\n`}The system cannot find the path specified.\n`);
    }
    const pattern = single ? '*' : rpartition(path.replaceAll('/', '\\'), '\\')[2].toLowerCase();
    const places = deep ? this.walk(folder).filter((n) => n.isDir && (n === folder || wanted(n) || Boolean(kind))) : [folder];
    const out = [];
    let files = 0;
    let size = 0;
    let folders = 0;
    for (const place of places) {
      const rows = (place === folder ? found : this.listing(place)).filter((n) => wanted(n) && (place === folder || globMatch(pattern, n.name.toLowerCase())));
      if (names) {
        out.push(...rows.map((n) => `${deep ? n.path : n.name}\n`));
        continue;
      }
      if (!rows.length && !(single && !deep)) continue;
      const dots =
        single && ['', '/a', '/ad'].includes(kind) && place.path.length > 3
          ? [
              ['.', place],
              ['..', this.parent(place)],
            ]
          : [];
      const body = [...dots, ...rows.map((n) => [n.name, n])]
        .map(([name, n]) =>
          n.isDir ? `${usDate(n.modified, true)}    <DIR>          ${name}\n` : `${usDate(n.modified, true)} ${commas(n.size).padStart(17)} ${name}\n`,
        )
        .join('');
      const here = rows.filter((n) => !n.isDir);
      const total = sum(here.map((n) => n.size));
      out.push(`\n Directory of ${place.path}\n\n${body}${commas(here.length).padStart(16)} File(s) ${commas(total).padStart(14)} bytes\n`);
      files += here.length;
      size += total;
      folders += dots.length + rows.length - here.length;
    }
    if (names) return out.join('') || this.fail('File Not Found\n');
    if (!out.length) return this.fail(`${VOLUME}\n Directory of ${folder.path}\n\nFile Not Found\n`);
    if (deep) out.push(`\n     Total Files Listed:\n${commas(files).padStart(16)} File(s) ${commas(size).padStart(14)} bytes\n`);
    return `${VOLUME}${out.join('')}${commas(folders).padStart(16)} Dir(s)  ${commas(FREE).padStart(14)} bytes free\n`;
  }

  /** [[label, text], ...] of each file a path or wildcard names, or an error. */
  cmdText(typed, cwd) {
    const path = unquote(typed);
    const node = this.find(path, cwd);
    if (node && node.isDir) return [[], this.fail('Access is denied.\n')];
    const found = this.pick(path, cwd)[1].filter((n) => (!n.isDir && !n.hidden) || n === node);
    if (!found.length) return [[], this.fail('The system cannot find the file specified.\n')];
    const [head, slash] = rpartition(path.replaceAll('/', '\\'), '\\');
    return [found.map((n) => [n === node ? path : head + slash + n.name, this.textOf(n)]), ''];
  }

  type(args, stdin, cwd) {
    if (!args.length || args.some((a) => a.startsWith('/'))) need();
    return args
      .map((a) => {
        const [files, problem] = this.cmdText(a, cwd);
        const many = args.length > 1 || files.length > 1;
        return problem + files.map(([label, text]) => (many ? `\n${label}\n\n\n` : '') + text).join('');
      })
      .join('');
  }

  more(args, stdin, cwd) {
    if (!args.length && stdin !== null) return stdin;
    if (args.length !== 1) need();
    const [files, problem] = this.cmdText(args[0], cwd);
    if (problem.startsWith('The system')) return this.fail(`Cannot access file ${this.absolute(unquote(args[0]), cwd)}\n`);
    return problem || files.map((f) => f[1]).join('');
  }

  findstr(args, stdin, cwd) {
    const flags = new Set();
    let patterns = [];
    const rest = [];
    let whole = false;
    for (const a of args) {
      const low = a.toLowerCase();
      if (low.startsWith('/c:')) {
        patterns.push(unquote(a.slice(3)));
        whole = true;
      } else if (/^\/[invlrmsbe]+$/.test(low)) for (const f of low.slice(1)) flags.add(f);
      else if (a.startsWith('/')) need();
      else rest.push(a);
    }
    if (!whole) {
      if (!rest.length) need();
      patterns = unquote(rest.shift()).split(' ').filter(Boolean);
    }
    if (!patterns.length || flags.has('s')) need();
    const kind = flags.has('l') || (whole && !flags.has('r')) ? 'fixed' : 'findstr';
    const source = patterns.map((p) => `(?:${regexSource(p, kind)})`).join('|');
    const rx = compileRegex(`${flags.has('b') ? '^' : ''}(?:${source})${flags.has('e') ? '$' : ''}`, flags.has('i'));
    const texts = [];
    const out = [];
    if (!rest.length) texts.push(['', stdin === null ? need() : stdin]);
    for (const p of rest) {
      const [files, problem] = this.cmdText(p, cwd);
      if (problem) out.push(this.fail(`FINDSTR: Cannot open ${unquote(p)}\n`));
      texts.push(...files);
    }
    const named = rest.length > 1 || rest.some((p) => /[*?]/.test(p));
    this.empty = true;
    for (const [label, text] of texts) {
      const hits = lines(text)
        .map((x, k) => [k + 1, x])
        .filter(([, x]) => rx.test(x) !== flags.has('v'));
      if (hits.length) this.empty = false;
      if (flags.has('m')) {
        if (hits.length) out.push(`${label}\n`);
      } else out.push(...hits.map(([k, x]) => `${named ? `${label}:` : ''}${flags.has('n') ? `${k}:` : ''}${x}\n`));
    }
    return out.join('');
  }

  cmdFind(args, stdin, cwd) {
    const flags = args.filter((a) => a.startsWith('/')).map((a) => a.toLowerCase());
    const rest = args.filter((a) => !a.startsWith('/'));
    if (flags.some((f) => !['/i', '/c', '/n', '/v'].includes(f)) || !rest.length) need();
    if (!(rest[0].length > 1 && rest[0][0] === '"' && rest[0].endsWith('"'))) return this.fail('FIND: Parameter format not correct\n');
    const fold = flags.includes('/i');
    const count = flags.includes('/c');
    const needle = fold ? unquote(rest[0]).toLowerCase() : unquote(rest[0]);
    const search = (text) =>
      lines(text)
        .map((x, k) => [flags.includes('/n') ? `[${k + 1}]${x}` : x, x])
        .filter(([, x]) => (needle !== '' && (fold ? x.toLowerCase() : x).includes(needle)) !== flags.includes('/v'))
        .map(([row]) => row);
    if (rest.length === 1) {
      if (stdin === null) need();
      const hits = search(stdin);
      this.empty = !hits.length;
      return count ? `${hits.length}\n` : joined(hits);
    }
    const out = [];
    this.empty = true;
    for (const p of rest.slice(1)) {
      const [files, problem] = this.cmdText(p, cwd);
      if (problem) out.push(this.fail(`File not found - ${unquote(p).toUpperCase()}\n`));
      for (const [label, text] of files) {
        const hits = search(text);
        if (hits.length) this.empty = false;
        out.push(`\n---------- ${label.toUpperCase()}${count ? `: ${hits.length}\n` : `\n${joined(hits)}`}`);
      }
    }
    return out.join('');
  }

  cmdEcho(args) {
    if (!args.length || ['on', 'off'].includes(args[0].toLowerCase())) need();
    return `${args.join(' ')}\n`;
  }

  /* ======================================================== PowerShell === */
  runPowershell(typed, cwd) {
    const stages = this.windowsWords(typed);
    let value = null;
    for (const words of stages) {
      const low = words[0].toLowerCase();
      const name = Object.hasOwn(POWERSHELL_ALIASES, low) ? POWERSHELL_ALIASES[low] : low;
      if (name === 'set-location') return stages.length > 1 ? null : this.setLocation(words.slice(1), cwd);
      if (!Object.hasOwn(POWERSHELL, name)) return null;
      value = POWERSHELL[name](this, words.slice(1), value, cwd);
    }
    return [this.show([[false, this.render(value[0], value[1])]]).replace(/^\n+|\n+$/g, ''), cwd];
  }

  /** Bind PowerShell arguments: -Name value, unique prefixes of a name, and values by position. */
  params(args, switches, values, places) {
    const all = [...switches, ...values];
    const out = {};
    const loose = [];
    let i = 0;
    while (i < args.length) {
      const a = args[i];
      i += 1;
      if (!/^-[A-Za-z]+$/.test(a)) {
        loose.push(a);
        continue;
      }
      const key = a.slice(1).toLowerCase();
      const names = all.includes(key) ? [key] : all.filter((n) => n.startsWith(key));
      if (names.length !== 1) need();
      if (switches.includes(names[0])) out[names[0]] = true;
      else if (i < args.length) {
        out[names[0]] = args[i];
        i += 1;
      } else need();
    }
    for (const name of places) if (loose.length && out[name] === undefined) out[name] = loose.shift();
    if (loose.length || Object.values(out).some((v) => typeof v === 'string' && v.includes(',') && !`"'`.includes(v[0]))) need();
    for (const k of Object.keys(out)) if (typeof out[k] === 'string') out[k] = unquote(out[k]);
    return out;
  }

  missing(cmdlet, path, cwd) {
    return ['error', [this.fail(`${cmdlet}: Cannot find path '${this.absolute(path, cwd)}' because it does not exist.`)]];
  }

  setLocation(args, cwd) {
    const p = this.params(args, [], ['path', 'literalpath'], ['path']);
    const path = p.path ?? p.literalpath;
    if (path === undefined) return ['', this.home];
    if (path === '-' || path === '+' || /[*?]/.test(path)) return null;
    const node = this.find(path, cwd);
    if (node && node.isDir) return ['', node.path];
    return [this.fail(`Set-Location: Cannot find path '${node ? path : this.absolute(path, cwd)}' because it does not exist.`), cwd];
  }

  getLocation(args, value, cwd) {
    return args.length || value ? need() : ['place', [cwd]];
  }

  getChildItem(args, value, cwd) {
    const p = this.params(args, ['force', 'file', 'directory', 'hidden', 'recurse', 'name'], ['path', 'literalpath', 'filter', 'include'], ['path', 'filter']);
    if (value) need();
    const path = p.path ?? p.literalpath ?? '.';
    const [folder, found] = this.pick(path, cwd);
    const live = /[*?]/.test(path);
    const node = live ? null : this.find(path, cwd);
    if (!folder || (!live && !node)) return this.missing('Get-ChildItem', path, cwd);
    const seen = (n) => (p.hidden ? n.hidden : Boolean(p.force) || !n.hidden || n === node);
    const rows = [];
    const add = (items, pattern) => {
      const order = [...items.filter((n) => n.isDir), ...items.filter((n) => !n.isDir)];
      rows.push(...order.filter((n) => seen(n) && globMatch(pattern, n.name.toLowerCase()) && !(p.file && n.isDir) && !(p.directory && !n.isDir)));
    };
    const tail = live ? rpartition(path.replaceAll('/', '\\'), '\\')[2] : '*';
    const narrow = p.filter ?? p.include;
    if (p.include !== undefined && !p.recurse) need();
    if (p.recurse) {
      if (narrow && live) need();
      for (const place of this.walk(folder)) {
        if (place.isDir && (place === folder || p.force || !place.hidden)) add(this.listing(place), (narrow || tail).toLowerCase());
      }
    } else add(found, (narrow || '*').toLowerCase());
    if (p.name) {
      const base = folder.path.replace(/\\+$/, '').length + 1;
      return ['lines', rows.map((n) => n.path.slice(base))];
    }
    return ['items', rows];
  }

  /** The files a -Path names, or null when there is no such path. */
  named(path, cwd) {
    if (/[*?]/.test(path)) return this.pick(path, cwd)[1].filter((n) => !n.isDir && !n.hidden);
    const node = this.find(path, cwd);
    return node ? [node] : null;
  }

  getContent(args, value, cwd) {
    const p = this.params(args, ['raw'], ['path', 'literalpath', 'tail', 'last', 'totalcount', 'head', 'first'], ['path']);
    const path = p.path ?? p.literalpath;
    let nodes;
    if (value && path === undefined && value[0] === 'items') nodes = value[1];
    else if (value || path === undefined) need();
    else {
      nodes = this.named(path, cwd);
      if (!nodes) return this.missing('Get-Content', path, cwd);
    }
    const first = p.totalcount ?? p.head ?? p.first;
    const last = p.tail ?? p.last;
    if ((first && last) || [first, last].some((x) => x !== undefined && !isDigits(x))) need();
    const out = [];
    for (const node of nodes) {
      if (node.isDir)
        return ['error', [this.fail(`Get-Content: Unable to get content because it is a directory: '${node.path}'. Please use 'Get-ChildItem' instead.`)]];
      let here = lines(this.textOf(node));
      if (first !== undefined) here = here.slice(0, Number(first));
      if (last !== undefined) here = here.slice(Math.max(0, here.length - Number(last)));
      for (const line of here) out.push(line);
    }
    return ['lines', out];
  }

  selectString(args, value, cwd) {
    const p = this.params(args, ['casesensitive', 'simplematch', 'notmatch', 'list', 'quiet'], ['pattern', 'path', 'literalpath'], ['pattern', 'path']);
    if (p.quiet || !p.pattern) need();
    const rx = compileRegex(regexSource(p.pattern, p.simplematch ? 'fixed' : 'net'), !p.casesensitive);
    const path = p.path ?? p.literalpath;
    const search = (label, rows) => {
      const hits = rows.map((x, k) => [label, k + 1, x]).filter(([, , x]) => rx.test(x) !== Boolean(p.notmatch));
      return p.list ? hits.slice(0, 1) : hits;
    };
    let nodes;
    if (value && path === undefined && value[0] === 'lines') {
      const hits = search('', value[1]);
      this.empty = !hits.length;
      return ['matches', hits];
    }
    if (value && path === undefined && value[0] === 'items') nodes = value[1];
    else if (value || path === undefined) need();
    else {
      nodes = this.named(path, cwd);
      if (!nodes) return this.missing('Select-String', path, cwd);
    }
    nodes = nodes.filter((n) => !n.isDir);
    const base = `${cwd.replace(/\\+$/, '')}\\`;
    const out = [];
    for (const node of nodes) {
      if (node.content === null) {
        if (nodes.length === 1) need();
        continue;
      }
      const label = node.path.toLowerCase().startsWith(base.toLowerCase()) ? node.path.slice(base.length) : node.path;
      out.push(...search(label, lines(node.content)));
    }
    this.empty = !out.length;
    return ['matches', out];
  }

  piped(value) {
    return !value || !['lines', 'items', 'matches'].includes(value[0]) ? need() : value;
  }

  measureObject(args, value) {
    const p = this.params(args, ['line'], [], []);
    const [kind, data] = this.piped(value);
    if (p.line) {
      if (kind !== 'lines') need();
      return ['text', [`Lines Words Characters Property\n----- ----- ---------- --------\n${String(data.filter((x) => x !== '').length).padStart(5)}`]];
    }
    const names = ['Count', 'Average', 'Sum', 'Maximum', 'Minimum', 'StandardDeviation', 'Property'];
    return ['text', [names.map((k) => `${k.padEnd(17)} :${k === 'Count' ? ` ${data.length}` : ''}`).join('\n')]];
  }

  selectObject(args, value) {
    const p = this.params(args, [], ['first', 'last', 'skip'], []);
    const [kind, all] = this.piped(value);
    const given = Object.values(p);
    if (!given.length || given.some((v) => !isDigits(v)) || (p.first !== undefined && p.last !== undefined)) need();
    const skip = Number(p.skip ?? 0);
    if (p.last !== undefined) {
      const kept = skip ? all.slice(0, Math.max(0, all.length - skip)) : all;
      return [kind, kept.slice(Math.max(0, kept.length - Number(p.last)))];
    }
    const kept = all.slice(skip);
    return [kind, p.first !== undefined ? kept.slice(0, Number(p.first)) : kept];
  }

  sortObject(args, value) {
    const p = this.params(args, ['descending', 'unique'], ['property'], ['property']);
    const [kind, data] = this.piped(value);
    const by = (p.property ?? '').toLowerCase();
    let compare;
    if (kind === 'items' && ['', 'name', 'length', 'lastwritetime'].includes(by) && !p.unique) {
      const size = (n) => (n.isDir ? -1 : n.size);
      if (by === 'length') compare = (a, b) => size(a) - size(b);
      else if (by === 'lastwritetime') compare = (a, b) => byCode(a.modified, b.modified);
      else compare = (a, b) => collate(a.name, b.name);
    } else if (kind === 'lines' && !by) {
      const plain = (x) => asciiLower(x.replace(/[^A-Za-z0-9]/g, ''));
      compare = (a, b) => byCode(plain(a), plain(b)) || byCode(asciiLower(a), asciiLower(b));
    } else need();
    let out = sorted(data, p.descending ? (a, b) => compare(b, a) : compare);
    if (p.unique) out = out.filter((x, i) => i === 0 || asciiLower(out[i - 1]) !== asciiLower(x));
    return [kind, out];
  }

  testPath(args, value, cwd) {
    const p = this.params(args, [], ['path', 'literalpath'], ['path']);
    const path = p.path ?? p.literalpath;
    if (value || !path || /[*?]/.test(path)) need();
    return ['lines', [this.find(path, cwd) ? 'True' : 'False']];
  }

  writeOutput(args, value) {
    if (value || !args.length || args.some((a) => a.startsWith('-'))) need();
    return ['lines', args.map(unquote)];
  }

  render(kind, data) {
    if (kind === 'place') return `Path\n----\n${data[0]}\n`;
    if (kind === 'matches') return data.map(([label, k, x]) => (label ? `${label}:${k}:${x}\n` : `${x}\n`)).join('');
    if (kind !== 'items') return joined(data);
    const out = [];
    let place = null;
    for (const n of data) {
      const folder = this.parent(n);
      if (folder !== place) {
        out.push(
          `\n    Directory: ${folder.path}\n\nMode                 LastWriteTime         Length Name\n----                 -------------         ------ ----\n`,
        );
        place = folder;
      }
      const mode = `${n.isDir ? 'd-' : '-a'}-${n.hidden ? 'h' : '-'}-`;
      out.push(`${mode.padEnd(7)} ${usDate(n.modified, false).padStart(26)} ${(n.isDir ? '' : String(n.size)).padStart(14)} ${n.name}\n`);
    }
    return out.join('');
  }

  /* -- Tab completion ---------------------------------------------------- */
  /** [path as typed, is a folder] for every file whose path starts with `part`. */
  complete(part, cwd, foldersOnly = false) {
    const text = this.windows ? part.replaceAll('/', '\\') : part;
    if (text === '~' && !this.windows) return [['~', true]];
    const [head, slash, tail] = rpartition(text, this.sep);
    const folder = this.find(slash ? head + slash : '.', cwd);
    if (!folder || !folder.isDir || !this.may(folder, 5)) return [];
    const low = this.key(tail);
    return this.listing(folder)
      .filter((n) => this.key(n.name).startsWith(low) && (n.isDir || !foldersOnly) && (!n.hidden || (tail.startsWith('.') && n.name.startsWith('.'))))
      .map((n) => [head + slash + n.name, n.isDir]);
  }
}

/* ------------------------------------------------- commands by shell --- */

const POSIX = Object.freeze({
  ls: (fs, a, i, c, t) => fs.ls(a, i, c, t),
  cat: (fs, a, i, c, t) => fs.cat(a, i, c, t),
  less: (fs, a, i, c, t) => fs.cat(a, i, c, t, 'less'),
  more: (fs, a, i, c, t) => fs.cat(a, i, c, t, 'more'),
  head: (fs, a, i, c) => fs.headTail('head', a, i, c),
  tail: (fs, a, i, c) => fs.headTail('tail', a, i, c),
  wc: (fs, a, i, c) => fs.wc(a, i, c),
  grep: (fs, a, i, c, t) => fs.grep(a, i, c, t),
  egrep: (fs, a, i, c, t) => fs.grep(a, i, c, t, true),
  sort: (fs, a, i, c) => fs.sort(a, i, c),
  uniq: (fs, a, i, c) => fs.uniq(a, i, c),
  cut: (fs, a, i, c) => fs.cut(a, i, c),
  awk: (fs, a, i, c) => fs.awk(a, i, c),
  find: (fs, a, i, c) => fs.findFiles(a, i, c),
  file: (fs, a, i, c) => fs.file(a, i, c),
  echo: (fs, a) => fs.echo(a),
  pwd: (fs, a, i, c) => fs.fact(a, c),
  whoami: (fs, a) => fs.fact(a, fs.root ? 'root' : fs.user),
  hostname: (fs, a) => fs.fact(a, fs.host),
});
/** The bash and zsh commands a lab with files can answer. */
export const POSIX_COMMANDS = Object.freeze(Object.keys(POSIX));
const CMD = Object.freeze({
  dir: (fs, a, i, c) => fs.dir(a, i, c),
  type: (fs, a, i, c) => fs.type(a, i, c),
  more: (fs, a, i, c) => fs.more(a, i, c),
  findstr: (fs, a, i, c) => fs.findstr(a, i, c),
  find: (fs, a, i, c) => fs.cmdFind(a, i, c),
  echo: (fs, a) => fs.cmdEcho(a),
});
const POWERSHELL = Object.freeze({
  'get-location': (fs, a, v, c) => fs.getLocation(a, v, c),
  'get-childitem': (fs, a, v, c) => fs.getChildItem(a, v, c),
  'get-content': (fs, a, v, c) => fs.getContent(a, v, c),
  'select-string': (fs, a, v, c) => fs.selectString(a, v, c),
  'measure-object': (fs, a, v) => fs.measureObject(a, v),
  'select-object': (fs, a, v) => fs.selectObject(a, v),
  'sort-object': (fs, a, v) => fs.sortObject(a, v),
  'test-path': (fs, a, v, c) => fs.testPath(a, v, c),
  'write-output': (fs, a, v) => fs.writeOutput(a, v),
});
const POWERSHELL_ALIASES = Object.freeze({
  ls: 'get-childitem',
  dir: 'get-childitem',
  gci: 'get-childitem',
  cd: 'set-location',
  sl: 'set-location',
  chdir: 'set-location',
  pwd: 'get-location',
  gl: 'get-location',
  cat: 'get-content',
  gc: 'get-content',
  type: 'get-content',
  sls: 'select-string',
  measure: 'measure-object',
  select: 'select-object',
  sort: 'sort-object',
  echo: 'write-output',
  write: 'write-output',
});
