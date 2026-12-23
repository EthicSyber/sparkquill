/**
 * Tables for the data dashboard: column types, filters, sorting and grouping.
 *
 * Every file reader (see open.js) ends in `makeTable`, which works out what each
 * column holds. A cell is null, a number, a boolean, a string, or, in a `time`
 * column, a number of milliseconds since 1970 in UTC. A time written without a
 * zone is taken as UTC.
 *
 * No DOM here: the page (pages/data.js) and the Node tests share this module.
 */
import { DataFileError } from '../errors.js';

/** Rows read from one table; the rest are left out and the page says so. */
export const MAX_ROWS = 250000;
export const MAX_COLUMNS = 500;
export const MAX_BINS = 400;
export const MAX_SERIES = 5;
export const OTHER = 'Other';
/** What an empty cell is called when rows are grouped. */
export const EMPTY = '(empty)';

const NUMBER_RE = /^[-+]?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][-+]?\d{1,3})?$/;
const MONEY_RE = /^-?[$€£]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$/;
const TIME_RE = /^(\d{4})([-/])(\d\d)\2(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d)(?:[.,](\d{1,9}))?)?\s*(Z|UTC|[-+]\d\d:?\d\d)?)?$/;
const MINUTE = 60000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;
const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
/** Text sorts the same on every computer, with "item 9" before "item 10". */
const collator = new Intl.Collator('en', { numeric: true, sensitivity: 'variant' });

/* ------------------------------------------------------------- reading cells */

/** Milliseconds for an ISO-style date or time (2026-12-01, 2026-12-01T10:20:30Z), or null. */
export function parseTime(text) {
  const m = TIME_RE.exec(text);
  if (!m) return null;
  const [year, month, day] = [Number(m[1]), Number(m[3]), Number(m[4])];
  const [hour, minute, second] = [Number(m[5] || 0), Number(m[6] || 0), Number(m[7] || 0)];
  if (hour > 23 || minute > 59 || second > 59) return null;
  const date = new Date(0);
  date.setUTCFullYear(year, month - 1, day);
  if (date.getUTCMonth() !== month - 1 || date.getUTCDate() !== day) return null;
  let ms = date.getTime() + hour * HOUR + minute * MINUTE + second * 1000;
  if (m[8]) ms += Math.floor(Number(`0.${m[8]}`) * 1000);
  if (m[9] && m[9] !== 'Z' && m[9] !== 'UTC') {
    const digits = m[9].replace(':', '');
    const offset = Number(digits.slice(1, 3)) * HOUR + Number(digits.slice(3, 5)) * MINUTE;
    ms -= digits[0] === '-' ? -offset : offset;
  }
  return ms;
}

const pad = (n, width = 2) => String(n).padStart(width, '0');

/** A time as text: "2026-12-01 10:20:30" (UTC), or the date alone. */
export function formatTime(ms, dateOnly = false) {
  const d = new Date(ms);
  if (Number.isNaN(d.getTime())) return String(ms);
  const date = `${pad(d.getUTCFullYear(), 4)}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
  if (dateOnly) return date;
  const millis = d.getUTCMilliseconds();
  return `${date} ${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())}${millis ? `.${pad(millis, 3)}` : ''}`;
}

/** A number for people: 1,234.5, with at most `digits` decimals. */
export function formatNumber(n, digits = 2) {
  if (!Number.isFinite(n)) return String(n);
  if (n !== 0 && Math.abs(n) < 0.01) return n.toPrecision(3);
  return n.toLocaleString('en-US', { maximumFractionDigits: digits });
}

/** One cell as plain text, as the table and the CSV download show it. */
export function cellText(value, column) {
  if (value === null || value === undefined) return '';
  if (column && column.type === 'time' && typeof value === 'number') return formatTime(value, column.dateOnly);
  return String(value);
}

/** Text that JavaScript can hold as a number without changing it. Ids such as 007 stay text. */
function readNumber(text) {
  if (!NUMBER_RE.test(text)) return null;
  const n = Number(text);
  if (!Number.isFinite(n) || (Number.isInteger(n) && !Number.isSafeInteger(n))) return null;
  return n;
}

function readMoney(text) {
  if (!MONEY_RE.test(text) || /^-?0\d/.test(text)) return null;
  const n = Number(text.replace(/[$€£,]/g, ''));
  return Number.isFinite(n) && Math.abs(n) <= Number.MAX_SAFE_INTEGER ? n : null;
}

const readBoolean = (text) => (/^true$/i.test(text) ? true : /^false$/i.test(text) ? false : null);

/** Convert a whole column with `read`; false (and nothing changed) if any cell doesn't fit. */
function convert(rows, i, read) {
  const out = new Array(rows.length);
  for (let r = 0; r < rows.length; r += 1) {
    const v = rows[r][i];
    if (v === null) out[r] = null;
    else {
      const x = read(typeof v === 'string' ? v.trim() : v);
      if (x === null) return false;
      out[r] = x;
    }
  }
  for (let r = 0; r < rows.length; r += 1) rows[r][i] = out[r];
  return true;
}

function inferColumn(rows, i, name, fromText) {
  const kinds = new Set();
  let dateOnly = true;
  for (const row of rows) {
    const v = row[i];
    if (v === null) continue;
    kinds.add(typeof v);
    if (typeof v === 'string' && dateOnly && v.trim().length > 10) dateOnly = false;
  }
  if (kinds.size === 0) return { name, type: 'text' };
  if (kinds.size === 1) {
    if (kinds.has('number')) return { name, type: 'number' };
    if (kinds.has('boolean')) return { name, type: 'boolean' };
    if (convert(rows, i, parseTime)) return { name, type: 'time', dateOnly };
    if (fromText) {
      if (convert(rows, i, readNumber) || convert(rows, i, readMoney)) return { name, type: 'number' };
      if (convert(rows, i, readBoolean)) return { name, type: 'boolean' };
    }
  }
  for (const row of rows) if (row[i] !== null) row[i] = String(row[i]);
  return { name, type: 'text' };
}

/** Column names people can pick: never empty, never the same twice. */
export function uniqueNames(names) {
  const used = new Set();
  return names.map((raw, i) => {
    const base =
      String(raw ?? '')
        .replace(/\s+/g, ' ')
        .trim() || `column ${i + 1}`;
    let name = base;
    for (let n = 2; used.has(name); n += 1) name = `${base} (${n})`;
    used.add(name);
    return name;
  });
}

/**
 * Build a table from column names and rows. The rows are changed in place.
 *
 * `fromText: true` means the file stores everything as text (CSV, logs, XML), so
 * "42" becomes a number. `types` gives the type of a column the file already
 * declares ({ type: 'time', dateOnly }), so it isn't guessed.
 */
export function makeTable(name, names, rows, { fromText = false, types = [], total = rows.length, notes = [] } = {}) {
  const width = Math.min(names.length, MAX_COLUMNS);
  const kept = rows.length > MAX_ROWS ? rows.slice(0, MAX_ROWS) : rows;
  const allNotes = [...notes];
  if (names.length > width) allNotes.push(`Only the first ${MAX_COLUMNS} of ${names.length} columns are shown.`);
  if (total > kept.length) allNotes.push(`Only the first ${formatNumber(kept.length)} of ${formatNumber(total)} rows are loaded.`);
  for (const row of kept) {
    row.length = width;
    for (let i = 0; i < width; i += 1) if (row[i] === undefined || row[i] === '') row[i] = null;
  }
  const columns = uniqueNames(names.slice(0, width)).map((column, i) => (types[i] ? { name: column, ...types[i] } : inferColumn(kept, i, column, fromText)));
  return { name, columns, rows: kept, total, notes: allNotes };
}

/** Turn a list of plain objects into a table, one column per key in the order first seen. */
export function tableFromRecords(name, records, options) {
  const index = new Map();
  for (const record of records) for (const key of record.keys()) if (!index.has(key)) index.set(key, index.size);
  const rows = records.map((record) => {
    const row = new Array(index.size).fill(null);
    for (const [key, value] of record) row[index.get(key)] = value;
    return row;
  });
  return makeTable(name, [...index.keys()], rows, options);
}

export function columnIndex(table, name) {
  const i = table.columns.findIndex((c) => c.name === name);
  if (i < 0) throw new DataFileError(`There is no column called "${name}" in ${table.name}.`, { hint: 'Pick a column from the list.' });
  return i;
}

/* ----------------------------------------------------------------- filters */

/** Filter choices per column type, as [id, label]. `range` is made by clicking a chart. */
export const FILTER_OPS = Object.freeze({
  text: [
    ['contains', 'contains'],
    ['lacks', 'does not contain'],
    ['is', 'is exactly'],
    ['not', 'is not'],
    ['empty', 'is empty'],
    ['filled', 'is not empty'],
  ],
  number: [
    ['is', '='],
    ['not', '≠'],
    ['gt', '>'],
    ['gte', '≥'],
    ['lt', '<'],
    ['lte', '≤'],
    ['empty', 'is empty'],
    ['filled', 'is not empty'],
  ],
  time: [
    ['gte', 'from'],
    ['lt', 'before'],
    ['is', 'is exactly'],
    ['empty', 'is empty'],
    ['filled', 'is not empty'],
  ],
  boolean: [
    ['is', 'is'],
    ['empty', 'is empty'],
    ['filled', 'is not empty'],
  ],
});
const NO_VALUE = new Set(['empty', 'filled']);
export const needsValue = (op) => !NO_VALUE.has(op);

function filterValue(column, op, raw) {
  const bad = (hint) => new DataFileError(`"${raw}" doesn't fit the column ${column.name}.`, { hint });
  if (op === 'contains' || op === 'lacks') return String(raw).toLowerCase();
  if (column.type === 'number') {
    const n = typeof raw === 'number' ? raw : (readMoney(String(raw).trim()) ?? readNumber(String(raw).trim()));
    if (n === null) throw bad('Type a number, such as 42 or 3.5.');
    return n;
  }
  if (column.type === 'time') {
    const t = typeof raw === 'number' ? raw : parseTime(String(raw).trim());
    if (t === null) throw bad('Type a date or a time, such as 2026-12-01 or 2026-12-01 14:30.');
    return t;
  }
  if (column.type === 'boolean') {
    const b = typeof raw === 'boolean' ? raw : readBoolean(String(raw).trim());
    if (b === null) throw bad('Type true or false.');
    return b;
  }
  return String(raw);
}

/** A function that says whether one row passes a filter `{ column, op, value }`. Throws DataFileError on a bad value. */
export function compileFilter(table, filter) {
  const i = columnIndex(table, filter.column);
  const column = table.columns[i];
  const { op } = filter;
  if (op === 'empty') return (row) => row[i] === null;
  if (op === 'filled') return (row) => row[i] !== null;
  if (op === 'range') {
    const [lo, hi] = filter.value;
    return (row) => row[i] !== null && row[i] >= lo && row[i] < hi;
  }
  if (op === 'hour') return (row) => row[i] !== null && new Date(row[i]).getUTCHours() === filter.value;
  if (op === 'weekday') return (row) => row[i] !== null && weekday(row[i]) === filter.value;
  const value = filterValue(column, op, filter.value);
  switch (op) {
    case 'contains':
      return (row) => row[i] !== null && cellText(row[i], column).toLowerCase().includes(value);
    case 'lacks':
      return (row) => row[i] === null || !cellText(row[i], column).toLowerCase().includes(value);
    case 'is':
      return (row) => row[i] === value;
    case 'not':
      return (row) => row[i] !== value;
    case 'gt':
      return (row) => row[i] !== null && row[i] > value;
    case 'gte':
      return (row) => row[i] !== null && row[i] >= value;
    case 'lt':
      return (row) => row[i] !== null && row[i] < value;
    case 'lte':
      return (row) => row[i] !== null && row[i] <= value;
    default:
      throw new DataFileError(`Unknown filter "${op}".`);
  }
}

/** A filter in words, for its chip. */
export function describeFilter(table, filter) {
  const column = table.columns[columnIndex(table, filter.column)];
  if (filter.op === 'empty') return `${column.name} is empty`;
  if (filter.op === 'filled') return `${column.name} is not empty`;
  if (filter.op === 'hour') return `${column.name} hour is ${pad(filter.value)}:00`;
  if (filter.op === 'weekday') return `${column.name} is a ${WEEKDAYS[filter.value]}`;
  if (filter.op === 'range') {
    const show = (v) => (column.type === 'time' ? formatTime(v, v % DAY === 0) : formatNumber(v, 6));
    return `${column.name} from ${show(filter.value[0])} to before ${show(filter.value[1])}`;
  }
  const label = FILTER_OPS[column.type].find(([id]) => id === filter.op)?.[1] ?? FILTER_OPS.text.find(([id]) => id === filter.op)?.[1] ?? filter.op;
  const value = typeof filter.value === 'number' ? cellText(filter.value, column) : String(filter.value);
  return `${column.name} ${label} ${value}`;
}

/** The numbers of the rows that pass every filter and contain the search text in any column. */
export function filterRows(table, filters = [], search = '') {
  const tests = filters.map((f) => compileFilter(table, f));
  const needle = search.trim().toLowerCase();
  const out = [];
  table.rows.forEach((row, r) => {
    for (const passes of tests) if (!passes(row)) return;
    if (needle && !row.some((v, i) => v !== null && cellText(v, table.columns[i]).toLowerCase().includes(needle))) return;
    out.push(r);
  });
  return out;
}

export function compareValues(a, b) {
  if (typeof a === 'string' && typeof b === 'string') return collator.compare(a, b);
  return a < b ? -1 : a > b ? 1 : 0;
}

/** Sort row numbers by one column. Empty cells always come last; equal rows keep their order. */
export function sortRows(table, indexes, name, descending = false) {
  const i = columnIndex(table, name);
  const sign = descending ? -1 : 1;
  return [...indexes].sort((x, y) => {
    const a = table.rows[x][i];
    const b = table.rows[y][i];
    if (a === null || b === null) return a === b ? x - y : a === null ? 1 : -1;
    return sign * compareValues(a, b) || x - y;
  });
}

/* ---------------------------------------------------------------- measures */

/** What a chart can measure, as [id, label, column types it works on (null: needs no column)]. */
export const MEASURES = Object.freeze([
  ['count', 'Number of rows', null],
  ['distinct', 'Different values of', ['text', 'number', 'time', 'boolean']],
  ['sum', 'Total of', ['number']],
  ['avg', 'Average of', ['number']],
  ['median', 'Median of', ['number']],
  ['min', 'Smallest', ['number']],
  ['max', 'Largest', ['number']],
]);
/** Measures whose parts add up to the whole, so their bars may be stacked. */
export const isAdditive = (op) => op === 'count' || op === 'sum';

export function measureLabel(measure) {
  const label = MEASURES.find(([id]) => id === measure.op)?.[1] ?? measure.op;
  return measure.op === 'count' ? label : `${label} ${measure.column}`;
}

function accumulator(op) {
  let n = 0;
  let total = 0;
  let edge = null;
  const seen = op === 'distinct' ? new Set() : null;
  const values = op === 'median' ? [] : null;
  return {
    add(v) {
      if (op === 'count') {
        n += 1;
        return;
      }
      if (v === null) return;
      n += 1;
      if (op === 'distinct') seen.add(v);
      else if (op === 'median') values.push(v);
      else if (op === 'min') edge = edge === null || v < edge ? v : edge;
      else if (op === 'max') edge = edge === null || v > edge ? v : edge;
      else total += v;
    },
    result() {
      if (op === 'count') return n;
      if (op === 'distinct') return seen.size;
      if (op === 'sum') return tidy(total);
      if (n === 0) return null;
      if (op === 'avg') return total / n;
      if (op === 'median') {
        values.sort((a, b) => a - b);
        const mid = values.length >> 1;
        return values.length % 2 ? values[mid] : (values[mid - 1] + values[mid]) / 2;
      }
      return edge;
    },
  };
}

/** Drop the noise floating point leaves in a long sum (0.1 + 0.2). */
const tidy = (n) => (Number.isInteger(n) ? n : Number(n.toPrecision(14)));

function checkMeasure(table, measure) {
  const known = MEASURES.find(([id]) => id === measure.op);
  if (!known) throw new DataFileError(`Unknown measure "${measure.op}".`);
  if (measure.op === 'count') return -1;
  const i = columnIndex(table, measure.column);
  if (!known[2].includes(table.columns[i].type)) {
    throw new DataFileError(`${known[1]} needs a number column, and ${measure.column} holds ${table.columns[i].type}.`, {
      hint: 'Pick another column or measure.',
    });
  }
  return i;
}

/** One measure over the given rows. */
export function measureRows(table, indexes, measure = { op: 'count' }) {
  const i = checkMeasure(table, measure);
  const acc = accumulator(measure.op);
  for (const r of indexes) acc.add(i < 0 ? null : table.rows[r][i]);
  return acc.result();
}

/* ---------------------------------------------------------------- grouping */

const FIXED_BINS = { minute: MINUTE, '5 minutes': 5 * MINUTE, '15 minutes': 15 * MINUTE, hour: HOUR, '6 hours': 6 * HOUR, day: DAY, week: 7 * DAY };
const BIN_ORDER = ['minute', '5 minutes', '15 minutes', 'hour', '6 hours', 'day', 'week', 'month', 'year'];
export const TIME_BINS = Object.freeze(['auto', ...BIN_ORDER, 'hour of day', 'day of week']);
/** 1970-01-05 was a Monday, so weeks start on Mondays. */
const MONDAY = 4 * DAY;

function weekday(ms) {
  return (new Date(ms).getUTCDay() + 6) % 7;
}

function binStart(ms, bin) {
  if (bin === 'month' || bin === 'year') {
    const d = new Date(ms);
    return Date.UTC(d.getUTCFullYear(), bin === 'year' ? 0 : d.getUTCMonth(), 1);
  }
  const shift = bin === 'week' ? MONDAY : 0;
  return Math.floor((ms - shift) / FIXED_BINS[bin]) * FIXED_BINS[bin] + shift;
}

function nextBin(start, bin) {
  if (bin === 'month' || bin === 'year') {
    const d = new Date(start);
    return bin === 'year' ? Date.UTC(d.getUTCFullYear() + 1, 0, 1) : Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1);
  }
  return start + FIXED_BINS[bin];
}

const approxBins = (span, bin) => span / (FIXED_BINS[bin] ?? (bin === 'month' ? 30 : 365) * DAY);

function binLabel(start, bin) {
  if (bin === 'year') return formatTime(start, true).slice(0, 4);
  if (bin === 'month') return formatTime(start, true).slice(0, 7);
  if (bin === 'day' || bin === 'week') return formatTime(start, true);
  return formatTime(start).slice(0, 16);
}

/** 1, 2 or 5 times a power of ten: at least `raw`. */
export function niceStep(raw) {
  if (!(raw > 0)) return 1;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].find((m) => m * power >= raw * (1 - 1e-9)) * power;
  return Number(step.toPrecision(12));
}

function range(rows, indexes, i) {
  let lo = Infinity;
  let hi = -Infinity;
  for (const r of indexes) {
    const v = rows[r][i];
    if (v === null) continue;
    if (v < lo) lo = v;
    if (v > hi) hi = v;
  }
  return lo <= hi ? [lo, hi] : null;
}

/** How to group a column: `key(value)`, the full list of keys when gaps should show, and each key's label and filter. */
function planGroups(table, indexes, group, bin) {
  const i = columnIndex(table, group);
  const column = table.columns[i];
  const filterFor = (op, value) => ({ column: column.name, op, value });
  if (column.type === 'time' && bin === 'hour of day') {
    return {
      i,
      kind: 'cycle',
      bin,
      key: (v) => new Date(v).getUTCHours(),
      keys: Array.from({ length: 24 }, (_, n) => n),
      label: (k) => `${pad(k)}:00`,
      filter: (k) => filterFor('hour', k),
    };
  }
  if (column.type === 'time' && bin === 'day of week') {
    return {
      i,
      kind: 'cycle',
      bin,
      key: weekday,
      keys: WEEKDAYS.map((_, n) => n),
      label: (k) => WEEKDAYS[k],
      filter: (k) => filterFor('weekday', k),
    };
  }
  const edges = column.type === 'time' || column.type === 'number' ? range(table.rows, indexes, i) : null;
  if (column.type === 'time' && edges) {
    const [lo, hi] = edges;
    const monthly = (v) => v === null || (v % DAY === 0 && new Date(v).getUTCDate() === 1);
    let size =
      bin && bin !== 'auto'
        ? bin
        : hi > lo && indexes.every((r) => monthly(table.rows[r][i]))
          ? 'month'
          : (BIN_ORDER.find((b) => (!column.dateOnly || approxBins(DAY, b) <= 1) && approxBins(hi - lo, b) <= 60) ?? 'year');
    const asked = size;
    while (approxBins(hi - lo, size) > MAX_BINS && size !== 'year') size = BIN_ORDER[BIN_ORDER.indexOf(size) + 1];
    const keys = [];
    for (let k = binStart(lo, size); k <= hi && keys.length < 5000; k = nextBin(k, size)) keys.push(k);
    return {
      i,
      kind: 'time',
      bin: size,
      keys,
      key: (v) => binStart(v, size),
      label: (k) => binLabel(k, size),
      filter: (k) => filterFor('range', [k, nextBin(k, size)]),
      note: size === asked ? '' : `One bar per ${asked} would be more than ${MAX_BINS} bars, so this shows one per ${size}.`,
    };
  }
  if (column.type === 'number' && edges) {
    const distinct = new Set();
    for (const r of indexes) {
      const v = table.rows[r][i];
      if (v !== null) distinct.add(v);
      if (distinct.size > 12) break;
    }
    if (distinct.size > 12) {
      const [lo, hi] = edges;
      let step = niceStep((hi - lo) / 20);
      if (table.rows.every((row) => row[i] === null || Number.isInteger(row[i]))) step = Math.max(1, step);
      const first = Math.floor(lo / step);
      const last = Math.floor(hi / step);
      const at = (k) => Number((k * step).toPrecision(12));
      return {
        i,
        kind: 'histogram',
        bin: step,
        keys: Array.from({ length: last - first + 1 }, (_, n) => first + n),
        key: (v) => Math.floor(v / step),
        label: (k) => `${formatNumber(at(k), 6)} to ${formatNumber(at(k + 1), 6)}`,
        start: at,
        filter: (k) => filterFor('range', [at(k), at(k + 1)]),
      };
    }
    return { i, kind: 'bar', ordered: true, key: (v) => v, label: (k) => formatNumber(k, 6), filter: (k) => filterFor('is', k) };
  }
  return { i, kind: 'bar', key: (v) => v, label: (k) => String(k), filter: (k) => filterFor('is', k) };
}

/**
 * Group rows and measure each group: the numbers behind every chart.
 *
 * `view` is { group, bin, measure: { op, column }, split }. Returns
 *   kind     'bar' (biggest first), 'time', 'cycle' or 'histogram' (in order, gaps kept)
 *   groups   [{ key, label, value, rows, filter, start, parts: Map(series -> value) }]
 *   series   the split's values, biggest first, at most MAX_SERIES plus "Other"
 */
export function groupRows(table, indexes, view) {
  const measure = view.measure || { op: 'count' };
  const m = checkMeasure(table, measure);
  const plan = planGroups(table, indexes, view.group, view.bin);
  const s = view.split ? columnIndex(table, view.split) : -1;
  const seriesOf = (row) => (row[s] === null ? EMPTY : cellText(row[s], table.columns[s]));

  let series = [];
  let keep = null;
  if (s >= 0) {
    const counts = new Map();
    for (const r of indexes) {
      const name = seriesOf(table.rows[r]);
      counts.set(name, (counts.get(name) || 0) + 1);
    }
    const ranked = [...counts].sort((a, b) => b[1] - a[1] || collator.compare(a[0], b[0])).map(([name]) => name);
    // One value too many gets its own colour slot taken by "Other", never a new colour.
    series = ranked.slice(0, MAX_SERIES);
    keep = new Set(series);
    if (ranked.length > MAX_SERIES) series.push(OTHER);
  }

  const found = new Map();
  const bucket = (key) => {
    let g = found.get(key);
    if (!g) {
      g = { acc: accumulator(measure.op), rows: 0, parts: new Map() };
      found.set(key, g);
    }
    return g;
  };
  for (const key of plan.keys || []) bucket(key);
  let missing = 0;
  for (const r of indexes) {
    const row = table.rows[r];
    const raw = row[plan.i];
    if (raw === null && plan.kind !== 'bar') {
      missing += 1;
      continue;
    }
    const g = bucket(raw === null ? null : plan.key(raw));
    const v = m < 0 ? null : row[m];
    g.rows += 1;
    g.acc.add(v);
    if (s >= 0) {
      const name = seriesOf(row);
      const slot = keep.has(name) ? name : OTHER;
      if (!g.parts.has(slot)) g.parts.set(slot, accumulator(measure.op));
      g.parts.get(slot).add(v);
    }
  }
  const zero = isAdditive(measure.op) || measure.op === 'distinct' ? 0 : null;
  const groups = [...found].map(([key, g]) => ({
    key,
    label: key === null ? EMPTY : plan.label(key),
    start: plan.start && key !== null ? plan.start(key) : key,
    value: g.acc.result(),
    rows: g.rows,
    filter: key === null ? { column: view.group, op: 'empty' } : plan.filter(key),
    parts: new Map(series.map((name) => [name, g.parts.has(name) ? g.parts.get(name).result() : zero])),
  }));
  if (plan.kind === 'bar') {
    const by = plan.ordered
      ? (a, b) => compareValues(a.key ?? Infinity, b.key ?? Infinity)
      : (a, b) => (b.value ?? -Infinity) - (a.value ?? -Infinity) || collator.compare(a.label, b.label);
    groups.sort(by);
  }
  return { kind: plan.kind, ordered: Boolean(plan.ordered), bin: plan.bin ?? null, note: plan.note || '', groups, series, measure, missing };
}

/* --------------------------------------------------------------- summaries */

/** What a column holds, over the given rows: how many are empty, how many differ, and the range or the top values. */
export function profileColumn(table, indexes, name) {
  const i = columnIndex(table, name);
  const column = table.columns[i];
  const counts = new Map();
  let empty = 0;
  let total = 0;
  for (const r of indexes) {
    const v = table.rows[r][i];
    if (v === null) empty += 1;
    else {
      counts.set(v, (counts.get(v) || 0) + 1);
      if (typeof v === 'number') total += v;
    }
  }
  const filled = indexes.length - empty;
  const out = { name, type: column.type, dateOnly: Boolean(column.dateOnly), empty, distinct: counts.size };
  if (column.type === 'number' || column.type === 'time') {
    const edges = range(table.rows, indexes, i);
    [out.min, out.max] = edges || [null, null];
    if (column.type === 'number') out.avg = filled ? total / filled : null;
  } else {
    out.top = [...counts]
      .sort((a, b) => b[1] - a[1] || compareValues(a[0], b[0]))
      .slice(0, 3)
      .map(([value, count]) => ({ value: String(value), count }));
  }
  return out;
}

/** A sensible first chart: rows over time if there is a time, else by the most telling category, else a histogram. */
export function suggestView(table) {
  const view = { group: '', bin: 'auto', measure: { op: 'count' }, split: '', search: '', filters: [], sort: null };
  if (!table.columns.length) return view;
  const all = table.rows.map((_, r) => r);
  const profiles = table.columns.map((c) => profileColumn(table, all, c.name));
  const usable = profiles.filter((p) => p.distinct > 1);
  const time = usable.find((p) => p.type === 'time');
  const category = usable.filter((p) => p.type === 'text' || p.type === 'boolean').find((p) => p.distinct <= 30 && p.distinct <= Math.max(2, all.length / 2));
  view.group = (time || category || usable.find((p) => p.type === 'number') || usable[0] || profiles[0]).name;
  return view;
}

/** The given rows as CSV text (RFC 4180), with a header line. */
export function toCsv(table, indexes) {
  const quote = (text) => (/[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text);
  const lines = [table.columns.map((c) => quote(c.name)).join(',')];
  for (const r of indexes) lines.push(table.rows[r].map((v, i) => quote(cellText(v, table.columns[i]))).join(','));
  return `${lines.join('\r\n')}\r\n`;
}
