/**
 * Open any data file: work out what it is from its bytes (the name is only a
 * hint) and hand it to the right reader.
 *
 * `openFile` returns { name, format, label, size, tables: [{ name, load() }], notes }.
 * `load()` gives the table (see table.js); a database reads each table only when
 * it is asked for. No DOM here: SQLite is passed in as `loadSqlite`, so the page
 * and the Node tests can each load the engine their own way.
 */
import { DataFileError, isSparkQuillError, wrapError } from '../errors.js';
import { decodeText, inflate, unzip, zipEntries } from './bytes.js';
import { readParquet } from './parquet.js';
import { MAX_ROWS, makeTable } from './table.js';
import { readDelimited, readJson, readJsonLines, readLines, readLog, sniffDelimiter } from './text.js';
import { readXlsx } from './xlsx.js';
import { readXml } from './xml.js';

export const MAX_FILE = 100 * 1024 * 1024;
const HEX_ROWS = 4096;

/** Ways to read a text file by hand, when the guess is wrong. */
export const READ_AS = Object.freeze([
  ['auto', 'Work it out'],
  ['delimited', 'CSV or other separated text'],
  ['json', 'JSON'],
  ['jsonl', 'JSON Lines'],
  ['log', 'Log'],
  ['xml', 'XML'],
  ['lines', 'Plain lines'],
]);

const SIGNATURES = [
  ['%PDF', 'PDF document'],
  ['\x89PNG', 'PNG image'],
  ['\xff\xd8\xff', 'JPEG image'],
  ['GIF8', 'GIF image'],
  ['\x7fELF', 'Linux program (ELF)'],
  ['MZ', 'Windows program'],
  ['\xcf\xfa\xed\xfe', 'macOS program (Mach-O)'],
  ['\xca\xfe\xba\xbe', 'macOS program or Java class'],
  ['\xd4\xc3\xb2\xa1', 'Packet capture (pcap)'],
  ['\x0a\x0d\x0d\x0a', 'Packet capture (pcapng)'],
  ['ElfFile\0', 'Windows event log (evtx)'],
  ['7z\xbc\xaf\x27\x1c', '7-Zip archive'],
  ['Rar!', 'RAR archive'],
  ['BZh', 'bzip2 file'],
  ['\xfd7zXZ', 'xz file'],
  ['\x28\xb5\x2f\xfd', 'Zstandard file'],
  ['\xd0\xcf\x11\xe0', 'Old Office document (.xls, .doc)'],
  ['ORC', 'ORC data'],
  ['Obj\x01', 'Avro data'],
  ['ARROW1', 'Arrow data'],
  ['RIFF', 'RIFF media file'],
];

const ascii = (bytes, n) => String.fromCharCode(...bytes.subarray(0, n));
const ready = (tables) => tables.map((table) => ({ name: table.name, load: () => table }));

function hexTable(bytes, name) {
  const rows = [];
  for (let at = 0; at < bytes.length && rows.length < HEX_ROWS; at += 16) {
    const part = bytes.subarray(at, at + 16);
    rows.push([
      at.toString(16).padStart(8, '0'),
      Array.from(part, (b) => b.toString(16).padStart(2, '0')).join(' '),
      Array.from(part, (b) => (b > 31 && b < 127 ? String.fromCharCode(b) : '.')).join(''),
    ]);
  }
  const text = { type: 'text' };
  return makeTable(name, ['offset', 'bytes', 'text'], rows, { types: [text, text, text], total: Math.ceil(bytes.length / 16) });
}

function openSqlite(bytes, SQL) {
  const copy = bytes.slice();
  const notes = [];
  if (copy[18] === 2) {
    // A database in WAL mode needs a second file next to it. Mark this copy as a normal one so it opens alone.
    copy[18] = 1;
    copy[19] = 1;
    notes.push('This database uses a write-ahead log. Changes still in its -wal file are not shown.');
  }
  let db;
  const quote = (id) => `"${String(id).replace(/"/g, '""')}"`;
  const fail = (err, message) => wrapError(err, DataFileError, message, { hint: String((err && err.message) || err) });
  let names;
  try {
    db = new SQL.Database(copy);
    names = (db.exec("SELECT name FROM sqlite_schema WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name")[0]?.values || []).map(
      ([n]) => n,
    );
  } catch (err) {
    if (db) db.close();
    throw fail(err, 'SQLite could not open this database.');
  }
  const cache = new Map();
  const load = (name) => {
    if (cache.has(name)) return cache.get(name);
    try {
      const total = db.exec(`SELECT COUNT(*) FROM ${quote(name)}`)[0].values[0][0];
      const stmt = db.prepare(`SELECT * FROM ${quote(name)} LIMIT ${MAX_ROWS}`);
      const rows = [];
      let columns;
      try {
        columns = stmt.getColumnNames();
        while (stmt.step()) rows.push(stmt.get().map((v) => (v instanceof Uint8Array ? `(${v.length} bytes of binary data)` : v)));
      } finally {
        stmt.free();
      }
      const table = makeTable(name, columns, rows, { total });
      cache.set(name, table);
      return table;
    } catch (err) {
      throw fail(err, `The table ${name} could not be read.`);
    }
  };
  return { tables: names.map((name) => ({ name, load: () => load(name) })), notes, close: () => db.close() };
}

function openText(text, name, readAs, now) {
  const clean = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  const start = clean.slice(0, 1000).trimStart();
  const extension = (/\.([a-z0-9]+)$/i.exec(name)?.[1] || '').toLowerCase();
  const title = name.replace(/\.[^.]+$/, '') || name;
  const json = (strict) => {
    const t = readJson(clean, title, { strict });
    return t && { format: 'json', label: 'JSON', tables: t };
  };
  const jsonl = (strict) => {
    const t = readJsonLines(clean, title, { strict });
    return t && { format: 'jsonl', label: 'JSON Lines', tables: t };
  };
  const xml = () => ({ format: 'xml', label: 'XML', tables: readXml(clean, title) });
  const log = () => {
    const found = readLog(clean, title, { now });
    return found && { format: 'log', ...found };
  };
  const delimited = (delimiter) => {
    const t = readDelimited(clean, title, delimiter ? { delimiter } : {});
    const kind = { ',': 'CSV', '\t': 'Tab-separated text', ';': 'CSV (semicolons)', '|': 'Text separated by |' }[delimiter || sniffDelimiter(clean) || ','];
    return t && { format: 'delimited', label: kind, tables: t };
  };
  const plain = () => ({ format: 'lines', label: 'Plain text', tables: readLines(clean, title) });
  if (readAs !== 'auto') {
    const found = { delimited, json: () => json(true), jsonl: () => jsonl(true), log, xml, lines: plain }[readAs]?.();
    if (!found)
      throw new DataFileError(`This file doesn't read as ${READ_AS.find(([id]) => id === readAs)?.[1] ?? readAs}.`, { hint: 'Pick another way to read it.' });
    return found;
  }
  if (!start) throw new DataFileError('This file is empty.', { hint: 'Pick a file with some data in it.' });
  if (/^[[{]/.test(start)) {
    const found = (/^(jsonl|ndjson)$/.test(extension) && jsonl(false)) || json(false) || jsonl(false);
    if (found) return found;
    if (extension === 'json') return json(true); // says what is wrong with it
  }
  if (/^<(\?xml|!--|!DOCTYPE|[A-Za-z_])/.test(start) && !/^<!DOCTYPE html|^<html/i.test(start)) {
    try {
      return xml();
    } catch (err) {
      if (extension === 'xml') throw err;
    }
  }
  if (/^(csv|tsv|tab)$/.test(extension)) return delimited(extension === 'csv' ? undefined : '\t') || plain();
  return log() || (sniffDelimiter(clean) && !/^(md|markdown|html?|css|js|py|cs|rs|c|h)$/.test(extension) && delimited()) || plain();
}

/**
 * @param {Uint8Array} bytes
 * @param {string} name  The file's name, with its extension.
 * @param {object} [options]
 * @param {() => Promise<object>} [options.loadSqlite]  Resolves to sql.js's SQL object.
 * @param {string} [options.readAs]  One of READ_AS; only text files use it.
 * @param {number} [options.now]     The time now, for logs that don't write the year.
 */
export async function openFile(bytes, name, { loadSqlite, readAs = 'auto', now } = {}) {
  if (bytes.length > MAX_FILE) {
    throw new DataFileError(`This file is ${Math.round(bytes.length / 1048576)} MB, and the limit is ${MAX_FILE / 1048576} MB.`, {
      hint: 'Open a smaller part of it.',
    });
  }
  if (!bytes.length) throw new DataFileError('This file is empty.', { hint: 'Pick a file with some data in it.' });
  const base = { name, size: bytes.length, notes: [], isText: false };
  try {
    if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
      const inner = await openFile(await inflate(bytes, 'gzip', MAX_FILE), name.replace(/\.gz$/i, ''), { loadSqlite, readAs, now });
      return { ...inner, name, size: bytes.length, label: `${inner.label}, gzip compressed` };
    }
    if (ascii(bytes, 16) === 'SQLite format 3\0') {
      if (!loadSqlite) throw new DataFileError('SQLite is not available here.');
      const found = openSqlite(bytes, await loadSqlite());
      if (!found.tables.length) throw new DataFileError('This SQLite database has no tables.', { hint: 'Pick a database with at least one table.' });
      return { ...base, format: 'sqlite', label: 'SQLite database', ...found };
    }
    if (ascii(bytes, 4) === 'PAR1') {
      const { tables, compression } = await readParquet(bytes, name.replace(/\.[^.]+$/, ''));
      return { ...base, format: 'parquet', label: compression === 'none' ? 'Parquet' : `Parquet, ${compression} compressed`, tables: ready(tables) };
    }
    if (ascii(bytes, 4) === 'PK\x03\x04' || ascii(bytes, 4) === 'PK\x05\x06') {
      const entries = zipEntries(bytes);
      if (entries.some((e) => e.name === 'xl/workbook.xml')) {
        return { ...base, format: 'xlsx', label: 'Excel workbook', tables: ready(await readXlsx(bytes, entries)) };
      }
      const files = entries.filter((e) => !e.name.endsWith('/'));
      if (files.length === 1) {
        const file = files[0].name.split('/').pop();
        if (files[0].size > MAX_FILE) throw new DataFileError(`${file} is too large once unpacked.`, { hint: `The limit is ${MAX_FILE / 1048576} MB.` });
        const inner = await openFile(await unzip(bytes, files[0]), file, { loadSqlite, readAs, now });
        return { ...inner, name: `${name} › ${file}`, size: bytes.length, label: `${inner.label}, zipped` };
      }
      const rows = files.map((e) => [e.name, e.size, e.packed, e.time, e.encrypted]);
      const types = [{ type: 'text' }, { type: 'number' }, { type: 'number' }, { type: 'time', dateOnly: false }, { type: 'boolean' }];
      return {
        ...base,
        format: 'zip',
        label: 'ZIP archive',
        notes: ['This lists the files in the archive. Unpack it to open one of them.'],
        tables: ready([makeTable('files', ['file', 'size', 'packed size', 'changed', 'locked'], rows, { types })]),
      };
    }
    const signature = SIGNATURES.find(([mark]) => ascii(bytes, mark.length) === mark);
    const text = signature && !/^(MZ|ORC|BZh|RIFF|GIF8|Rar!)$/.test(signature[0]) ? null : decodeText(bytes);
    if (text === null) {
      return {
        ...base,
        format: 'binary',
        label: signature ? signature[1] : 'Binary file',
        tables: ready([hexTable(bytes, 'bytes')]),
        notes: ["This page can't read this kind of file as a table, so it shows the raw bytes."],
      };
    }
    const found = openText(text, name, readAs, now);
    return { ...base, format: found.format, label: found.label, tables: ready(found.tables), isText: true };
  } catch (err) {
    if (isSparkQuillError(err)) throw err;
    throw wrapError(err, DataFileError, 'This file could not be read.');
  }
}
