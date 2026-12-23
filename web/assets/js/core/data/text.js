/**
 * Readers for text files: delimited text (CSV, TSV), JSON, JSON Lines, logs, and
 * plain lines. Each returns a list of tables (see table.js), or null when the
 * text is not in that format, so open.js can try the next one.
 *
 * No DOM here.
 */
import { DataFileError } from '../errors.js';
import { MAX_ROWS, makeTable, parseTime, tableFromRecords } from './table.js';

const lines = (text) => text.split(/\r\n|\n|\r/);
const NUMERIC = /^[-+]?[\d.,]+$/;

/* --------------------------------------------------------------- delimited */

/** Split delimited text into rows of fields (RFC 4180: quotes, doubled quotes, line breaks inside quotes). */
export function splitDelimited(text, delimiter, limit = Infinity) {
  const rows = [];
  let row = [];
  let i = 0;
  const end = text.length;
  while (i <= end) {
    let field;
    if (text[i] === '"') {
      field = '';
      i += 1;
      for (;;) {
        const close = text.indexOf('"', i);
        if (close < 0) {
          field += text.slice(i);
          i = end;
          break;
        }
        field += text.slice(i, close);
        i = close + 1;
        if (text[i] !== '"') break;
        field += '"';
        i += 1;
      }
      // Anything between the closing quote and the delimiter belongs to the field.
      while (i < end && text[i] !== delimiter && text[i] !== '\n' && text[i] !== '\r') {
        field += text[i];
        i += 1;
      }
    } else {
      const from = i;
      while (i < end && text[i] !== delimiter && text[i] !== '\n' && text[i] !== '\r') i += 1;
      field = text.slice(from, i);
    }
    row.push(field);
    if (i < end && text[i] === delimiter) {
      i += 1;
      continue;
    }
    if (row.length > 1 || row[0] !== '') rows.push(row);
    row = [];
    if (i >= end || rows.length >= limit) break;
    i += text[i] === '\r' && text[i + 1] === '\n' ? 2 : 1;
  }
  return rows;
}

/** The delimiter that splits the first lines most evenly, or null when none does. */
export function sniffDelimiter(text) {
  let best = null;
  for (const delimiter of [',', '\t', ';', '|']) {
    const rows = splitDelimited(text.slice(0, 200000), delimiter, 50);
    if (text.length > 200000 && rows.length > 1) rows.pop();
    if (!rows.length) continue;
    const width = rows[0].length;
    if (width < 2) continue;
    const even = rows.filter((r) => r.length === width).length / rows.length;
    if (even >= 0.8 && (!best || even > best.even || (even === best.even && width > best.width))) best = { delimiter, even, width };
  }
  return best && best.delimiter;
}

export function readDelimited(text, name, { delimiter = sniffDelimiter(text) } = {}) {
  const sep = delimiter || ',';
  const rows = splitDelimited(text, sep);
  if (!rows.length) return null;
  const first = rows[0].map((x) => x.trim());
  const header = first.every((x) => x && !NUMERIC.test(x) && parseTime(x) === null) && new Set(first).size === first.length;
  let width = 0;
  for (const row of rows) if (row.length > width) width = row.length;
  const names = Array.from({ length: width }, (_, i) => (header ? first[i] : '') || `column ${i + 1}`);
  const body = header ? rows.slice(1) : rows;
  const uneven = body.filter((row) => row.length !== rows[0].length).length;
  const notes = [];
  if (!header) notes.push("The first line doesn't look like column names, so the columns are numbered.");
  if (uneven) notes.push(`${uneven} line${uneven === 1 ? ' has' : 's have'} more or fewer fields than the first line.`);
  return [makeTable(name, names, body, { fromText: true, notes })];
}

/* -------------------------------------------------------------------- JSON */

const MAX_DEPTH = 5;
const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);

/** One JSON value as a flat record: { user: { name: 'Ada' } } becomes user.name. Lists stay together as JSON text. */
function flatten(value, prefix = '', depth = 0, out = new Map()) {
  if (isObject(value) && depth < MAX_DEPTH) {
    for (const [key, v] of Object.entries(value)) flatten(v, prefix ? `${prefix}.${key}` : key, depth + 1, out);
  } else {
    const list = Array.isArray(value) && value.every((v) => v === null || typeof v !== 'object');
    out.set(prefix || 'value', value !== null && typeof value === 'object' ? (list ? value.join(', ') : JSON.stringify(value)) : value);
  }
  return out;
}

function tableFromList(name, list, options) {
  const kept = list.slice(0, MAX_ROWS);
  return tableFromRecords(
    name,
    kept.map((item) => flatten(item)),
    { ...options, total: list.length },
  );
}

/** JSON values as tables: a list is one table; an object gives one table per list of objects inside it. */
export function tablesFromJson(value, name) {
  if (Array.isArray(value)) return [tableFromList(name, value)];
  if (!isObject(value)) return [tableFromList(name, [value])];
  const tables = [];
  const rest = Object.create(null);
  for (const [key, v] of Object.entries(value)) {
    if (Array.isArray(v) && v.length && v.every(isObject)) tables.push(tableFromList(key, v));
    else if (isObject(v) && Object.values(v).length > 1 && Object.values(v).every(isObject)) {
      // { "alice": {…}, "bob": {…} }: the keys are the first column
      tables.push(
        tableFromRecords(
          key,
          Object.entries(v).map(([k, item]) => flatten(item, '', 0, new Map([['key', k]]))),
        ),
      );
    } else rest[key] = v;
  }
  if (!tables.length) {
    const items = Object.values(value);
    if (items.length > 1 && items.every(isObject)) {
      return [
        tableFromRecords(
          name,
          Object.entries(value).map(([k, item]) => flatten(item, '', 0, new Map([['key', k]]))),
        ),
      ];
    }
  }
  if (Object.keys(rest).length) {
    const pairs = [...flatten(rest)].map(([k, v]) => [k, v === null ? null : String(v)]);
    tables.push(makeTable(tables.length ? 'other fields' : name, ['field', 'value'], pairs));
  }
  return tables.length ? tables : [makeTable(name, ['field', 'value'], [])];
}

export function readJson(text, name, { strict = false } = {}) {
  let value;
  try {
    value = JSON.parse(text);
  } catch (err) {
    if (strict) throw new DataFileError('This is not valid JSON.', { hint: String(err && err.message), cause: err });
    return null;
  }
  return tablesFromJson(value, name);
}

/** JSON Lines: one JSON value on each line. */
export function readJsonLines(text, name, { strict = false } = {}) {
  const values = [];
  let bad = 0;
  let total = 0;
  for (const line of lines(text)) {
    if (!line.trim()) continue;
    total += 1;
    if (values.length >= MAX_ROWS) continue;
    try {
      values.push(JSON.parse(line));
    } catch {
      bad += 1;
      if (!strict && bad > 3 && bad > total / 10) return null;
    }
  }
  if (!values.length || (!strict && (bad > total / 10 || !values.some((v) => v !== null && typeof v === 'object')))) {
    if (strict) throw new DataFileError('No line in this file is valid JSON.', { hint: 'JSON Lines has one complete JSON value on each line.' });
    return null;
  }
  const notes = bad ? [`${bad} line${bad === 1 ? ' is' : 's are'} not valid JSON and ${bad === 1 ? 'was' : 'were'} left out.`] : [];
  return [
    tableFromRecords(
      name,
      values.map((v) => flatten(v)),
      { total: total - bad, notes },
    ),
  ];
}

/* -------------------------------------------------------------------- logs */

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const two = (n) => String(n).padStart(2, '0');
const IPV4 = /(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])/;
const LEVEL = '(TRACE|DEBUG|INFO|INFORMATION|NOTICE|WARN|WARNING|ERROR|ERR|CRITICAL|CRIT|FATAL|ALERT|EMERG)';
const STAMP = '(\\d{4}-\\d\\d-\\d\\d[T ]\\d\\d:\\d\\d:\\d\\d(?:[.,]\\d{1,9})?\\s?(?:Z|[-+]\\d\\d:?\\d\\d)?)';

const ACCESS_RE =
  /^(\S+) (\S+) (\S+) \[(\d\d)\/([A-Z][a-z]{2})\/(\d{4}):(\d\d:\d\d:\d\d) ([-+]\d{4})\] "((?:[^"\\]|\\.)*)" (\d{3}) (\d+|-)(?: "((?:[^"\\]|\\.)*)" "((?:[^"\\]|\\.)*)")?/;
const SYSLOG_RE = /^(?:<\d{1,3}>)?([A-Z][a-z]{2}) +(\d{1,2}) (\d\d:\d\d:\d\d) (\S+) ([^\s:[\]]+)(?:\[(\d+)\])?: ?(.*)$/;
const SYSLOG_ISO_RE = /^(?:<(\d{1,3})>1 )?(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[-+]\d\d:\d\d)) (\S+) ([^\s:[\]]+)(?:\[(\d+)\])?: ?(.*)$/;
const LEVEL_RE = new RegExp(`^\\[?${STAMP}\\]?\\s*(?:-\\s*|\\|\\s*)?\\[?${LEVEL}\\]?\\s*[:|-]?\\s*(.*)$`, 'i');
const STAMPED_RE = new RegExp(`^\\[?${STAMP}\\]?\\s*[:|-]?\\s+(.*)$`);
const PAIR = /([A-Za-z_][\w.-]*)=("(?:[^"\\]|\\.)*"|\S*)/g;
const dash = (v) => (v === undefined || v === '-' ? null : v);

const LOG_FORMATS = [
  {
    label: 'Web server access log',
    names: ['time', 'ip', 'user', 'method', 'path', 'status', 'bytes', 'referrer', 'user agent'],
    read(line) {
      const m = ACCESS_RE.exec(line);
      if (!m || !MONTHS.includes(m[5])) return null;
      const request = m[9].split(' ');
      const [method, path] = request.length >= 2 ? [request[0], request[1]] : [null, m[9]];
      return [`${m[6]}-${two(MONTHS.indexOf(m[5]) + 1)}-${m[4]}T${m[7]}${m[8]}`, m[1], dash(m[3]), method, path, m[10], dash(m[11]), dash(m[12]), dash(m[13])];
    },
  },
  {
    label: 'System log (syslog)',
    names: ['time', 'host', 'process', 'pid', 'ip', 'message'],
    yearless: true,
    read(line, year) {
      const m = SYSLOG_RE.exec(line);
      if (!m || !MONTHS.includes(m[1])) return null;
      return [`${year}-${two(MONTHS.indexOf(m[1]) + 1)}-${two(m[2])}T${m[3]}`, m[4], m[5], m[6] ?? null, IPV4.exec(m[7])?.[0] ?? null, m[7]];
    },
  },
  {
    label: 'System log (syslog)',
    names: ['time', 'host', 'process', 'pid', 'ip', 'message'],
    read(line) {
      const m = SYSLOG_ISO_RE.exec(line);
      return m && [m[2], m[3], m[4], m[5] ?? null, IPV4.exec(m[6])?.[0] ?? null, m[6]];
    },
  },
  {
    label: 'Application log',
    names: ['time', 'level', 'ip', 'message'],
    continues: true,
    read(line) {
      const m = LEVEL_RE.exec(line);
      return m && [m[1].replace(',', '.').trim(), m[2].toUpperCase(), IPV4.exec(m[3])?.[0] ?? null, m[3]];
    },
  },
  {
    label: 'Log with times',
    names: ['time', 'ip', 'message'],
    continues: true,
    read(line) {
      const m = STAMPED_RE.exec(line);
      return m && [m[1].replace(',', '.').trim(), IPV4.exec(m[2])?.[0] ?? null, m[2]];
    },
  },
];

/** W3C (IIS) and Zeek logs name their columns in a line that starts with #Fields or #fields. */
function readHeaderLog(all, name) {
  const at = all.slice(0, 50).findIndex((l) => /^#fields[:\t ]/i.test(l));
  if (at < 0) return null;
  const tab = all[at].includes('\t');
  const names = all[at]
    .replace(/^#fields[:\t ]\s*/i, '')
    .split(tab ? '\t' : /\s+/)
    .filter(Boolean);
  const epoch = names.map((n) => tab && n === 'ts');
  const rows = [];
  for (const line of all) {
    if (!line || line.startsWith('#')) continue;
    rows.push(
      line.split(tab ? '\t' : ' ').map((v, i) => {
        if (v === '-' || v === '(empty)') return null;
        return epoch[i] && /^\d+(\.\d+)?$/.test(v) ? new Date(Number(v) * 1000).toISOString() : v;
      }),
    );
  }
  const [d, t] = [names.indexOf('date'), names.indexOf('time')];
  if (d >= 0 && t >= 0) {
    for (const row of rows) {
      row[d] = row[d] && row[t] ? `${row[d]}T${row[t]}Z` : null;
      row.splice(t, 1);
    }
    names[d] = 'time';
    names.splice(t, 1);
  }
  return { label: tab ? 'Zeek log' : 'W3C log', tables: [makeTable(name, names, rows, { fromText: true })] };
}

function readPairs(all, name) {
  const sample = all.filter((l) => l.trim()).slice(0, 100);
  const looksRight = (line) => {
    const found = line.match(PAIR);
    return found && found.length >= 2 && found.join(' ').length >= line.trim().length * 0.7;
  };
  if (!sample.length || sample.filter(looksRight).length < sample.length * 0.8) return null;
  const records = [];
  for (const line of all) {
    if (!line.trim()) continue;
    const record = new Map();
    for (const [, key, raw] of line.matchAll(PAIR)) record.set(key, raw.startsWith('"') ? raw.slice(1, -1).replace(/\\(["\\])/g, '$1') : raw);
    if (!record.size) record.set('message', line);
    records.push(record);
  }
  return { label: 'key=value log', tables: [tableFromRecords(name, records, { fromText: true })] };
}

/**
 * A log file as a table, or null. Lines that don't fit are kept: they join the
 * message above (a stack trace) or become a row with only a message.
 * `now` decides the year of a syslog, which doesn't write one.
 */
export function readLog(text, name, { now = Date.now() } = {}) {
  const all = lines(text);
  const special = readHeaderLog(all, name) || readPairs(all, name);
  if (special) return special;
  const sample = all.filter((l) => l.trim()).slice(0, 200);
  if (!sample.length) return null;
  const year = new Date(now).getUTCFullYear();
  const format = LOG_FORMATS.find((f) => sample.filter((l) => f.read(l, year)).length >= sample.length * (f.continues ? 0.5 : 0.8));
  if (!format) return null;
  const messageAt = format.names.indexOf('message');
  const rows = [];
  const notes = [];
  let odd = 0;
  let total = 0;
  let fromLastYear = false;
  for (const line of all) {
    if (!line.trim()) continue;
    const row = format.read(line, year);
    if (row) {
      total += 1;
      if (rows.length >= MAX_ROWS) continue;
      if (format.yearless && Date.parse(`${row[0]}Z`) > now + 86400000) {
        row[0] = `${year - 1}${row[0].slice(4)}`;
        fromLastYear = true;
      }
      rows.push(row);
    } else if (total > rows.length) {
      // past the row limit: nothing left to attach this line to
    } else if (format.continues && rows.length) rows[rows.length - 1][messageAt] += `\n${line}`;
    else {
      odd += 1;
      total += 1;
      const other = new Array(format.names.length).fill(null);
      other[messageAt >= 0 ? messageAt : format.names.indexOf('path')] = line;
      rows.push(other);
    }
  }
  if (format.yearless) notes.push(`This log doesn't write the year. Dates are read as ${fromLastYear ? `${year - 1} and ${year}` : year}.`);
  if (odd) notes.push(`${odd} line${odd === 1 ? '' : 's'} didn't match the format and ${odd === 1 ? 'is' : 'are'} kept as plain text.`);
  return { label: format.label, tables: [makeTable(name, format.names, rows, { fromText: true, total, notes })] };
}

/** Any other text: one row per line. */
export function readLines(text, name) {
  const all = lines(text);
  if (all.length && all[all.length - 1] === '') all.pop();
  return [
    makeTable(
      name,
      ['line', 'text'],
      all.map((line, i) => [i + 1, line]),
      { types: [{ type: 'number' }, { type: 'text' }] },
    ),
  ];
}
