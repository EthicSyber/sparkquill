/**
 * Parquet files, read from the format's own specification
 * (https://parquet.apache.org/docs/file-format/), with no library.
 *
 * Handles every standard encoding; Snappy, LZ4 and gzip compression (Zstandard
 * and Brotli where the browser has them); optional values, nested groups and
 * simple lists. Encrypted files are refused. No DOM here.
 */
import { DataFileError } from '../errors.js';
import { inflate, MAX_UNPACKED } from './bytes.js';
import { MAX_ROWS, makeTable } from './table.js';

const damaged = (detail) => new DataFileError(`This Parquet file is damaged: ${detail}.`);
const PHYSICAL = ['BOOLEAN', 'INT32', 'INT64', 'INT96', 'FLOAT', 'DOUBLE', 'BYTE_ARRAY', 'FIXED_LEN_BYTE_ARRAY'];
const CODECS = ['none', 'Snappy', 'gzip', 'LZO', 'Brotli', 'LZ4', 'Zstandard', 'LZ4'];
const DAY = 86400000;

/* ----------------------------------------------- Thrift (compact protocol) */

/** Reads the metadata. A struct becomes { fieldId: value }. */
class Thrift {
  constructor(bytes, at = 0) {
    this.bytes = bytes;
    this.at = at;
  }

  byte() {
    if (this.at >= this.bytes.length) throw damaged('its metadata is cut short');
    return this.bytes[this.at++];
  }

  varint() {
    let out = 0n;
    for (let shift = 0n; shift < 70n; shift += 7n) {
      const b = this.byte();
      out |= BigInt(b & 127) << shift;
      if (b < 128) return out;
    }
    throw damaged('a number in its metadata is too long');
  }

  int() {
    const n = this.varint();
    return Number((n >> 1n) ^ -(n & 1n));
  }

  binary() {
    const size = Number(this.varint());
    if (this.at + size > this.bytes.length) throw damaged('its metadata is cut short');
    this.at += size;
    return this.bytes.subarray(this.at - size, this.at);
  }

  value(type, depth) {
    if (depth > 40) throw damaged('its metadata is nested too deeply');
    switch (type) {
      case 1:
        return true;
      case 2:
        return false;
      case 3:
        return (this.byte() << 24) >> 24;
      case 4:
      case 5:
      case 6:
        return this.int();
      case 7:
        this.at += 8;
        return null;
      case 8:
        return this.binary();
      case 9:
      case 10: {
        const head = this.byte();
        const size = head >> 4 === 15 ? Number(this.varint()) : head >> 4;
        const kind = head & 15;
        if (size > this.bytes.length) throw damaged('its metadata is cut short');
        const out = [];
        for (let i = 0; i < size; i += 1) out.push(kind <= 2 ? this.byte() === 1 : this.value(kind, depth + 1));
        return out;
      }
      case 11: {
        const size = Number(this.varint());
        if (size === 0) return null;
        const kinds = this.byte();
        for (let i = 0; i < size; i += 1) {
          this.value(kinds >> 4, depth + 1);
          this.value(kinds & 15, depth + 1);
        }
        return null;
      }
      case 12:
        return this.struct(depth + 1);
      default:
        throw damaged('its metadata has an unknown type');
    }
  }

  struct(depth = 0) {
    const out = {};
    let id = 0;
    for (;;) {
      const head = this.byte();
      if (head === 0) return out;
      id = head >> 4 ? id + (head >> 4) : this.int();
      out[id] = this.value(head & 15, depth);
    }
  }
}

/* ------------------------------------------------------------- compression */

function varintAt(bytes, state) {
  let out = 0;
  let scale = 1;
  for (let n = 0; n < 8; n += 1) {
    if (state.at >= bytes.length) throw damaged('a page is cut short');
    const b = bytes[state.at++];
    out += (b & 127) * scale;
    if (b < 128) return out;
    scale *= 128;
  }
  throw damaged('a length is too long');
}

/** Copy `length` bytes from `distance` back, one at a time because the two may overlap. */
function copyBack(out, at, distance, length) {
  if (distance <= 0 || distance > at || at + length > out.length) throw damaged('its compressed data makes no sense');
  for (let i = 0; i < length; i += 1) out[at + i] = out[at + i - distance];
  return at + length;
}

export function unsnappy(bytes) {
  const state = { at: 0 };
  const size = varintAt(bytes, state);
  if (size > MAX_UNPACKED) throw damaged('a page is too large');
  const out = new Uint8Array(size);
  let at = 0;
  let i = state.at;
  while (i < bytes.length) {
    const tag = bytes[i++];
    if ((tag & 3) === 0) {
      let length = tag >> 2;
      if (length >= 60) {
        const extra = length - 59;
        length = 0;
        for (let n = 0; n < extra; n += 1) length += bytes[i + n] * 256 ** n;
        i += extra;
      }
      length += 1;
      if (i + length > bytes.length || at + length > size) throw damaged('its compressed data is cut short');
      out.set(bytes.subarray(i, i + length), at);
      i += length;
      at += length;
    } else if ((tag & 3) === 1) {
      at = copyBack(out, at, ((tag >> 5) << 8) | bytes[i], ((tag >> 2) & 7) + 4);
      i += 1;
    } else {
      const wide = (tag & 3) === 3;
      const distance = bytes[i] + bytes[i + 1] * 256 + (wide ? bytes[i + 2] * 65536 + bytes[i + 3] * 16777216 : 0);
      at = copyBack(out, at, distance, (tag >> 2) + 1);
      i += wide ? 4 : 2;
    }
  }
  if (at !== size) throw damaged('its compressed data is cut short');
  return out;
}

export function unlz4(bytes, size) {
  const out = new Uint8Array(size);
  let at = 0;
  let i = 0;
  const more = (n) => {
    let length = n;
    if (n === 15)
      for (let b = 255; b === 255;) {
        b = bytes[i++];
        if (b === undefined) throw damaged('its compressed data is cut short');
        length += b;
      }
    return length;
  };
  while (i < bytes.length) {
    const token = bytes[i++];
    const literals = more(token >> 4);
    if (i + literals > bytes.length || at + literals > size) throw damaged('its compressed data is cut short');
    out.set(bytes.subarray(i, i + literals), at);
    i += literals;
    at += literals;
    if (i >= bytes.length) break;
    const distance = bytes[i] | (bytes[i + 1] << 8);
    i += 2;
    at = copyBack(out, at, distance, more(token & 15) + 4);
  }
  if (at !== size) throw damaged('its compressed data is cut short');
  return out;
}

async function unpack(bytes, codec, size) {
  switch (codec) {
    case 0:
      return bytes;
    case 1:
      return unsnappy(bytes);
    case 2:
      return inflate(bytes, 'gzip');
    case 4:
      return inflate(bytes, 'brotli');
    case 6:
      return inflate(bytes, 'zstd');
    case 7:
      return unlz4(bytes, size);
    default:
      throw new DataFileError(`This Parquet file uses ${CODECS[codec] || 'an unknown'} compression in an old layout, which this page can't read.`, {
        hint: 'Save it again with Snappy or gzip compression.',
      });
  }
}

/* --------------------------------------------------------------- encodings */

/** `count` numbers of `width` bits, in runs or packed in groups of eight (the RLE / bit-packing hybrid). */
function readRuns(bytes, from, to, width, count) {
  const out = new Array(count).fill(0);
  if (width === 0) return out;
  const state = { at: from };
  const wide = Math.ceil(width / 8);
  let n = 0;
  while (n < count) {
    if (state.at >= to) throw damaged('a page is cut short');
    const head = varintAt(bytes, state);
    if (head % 2 === 0) {
      let value = 0;
      for (let b = 0; b < wide; b += 1) value += bytes[state.at + b] * 256 ** b;
      state.at += wide;
      const stop = Math.min(count, n + head / 2);
      if (stop === n) throw damaged('a run is empty');
      while (n < stop) out[n++] = value;
    } else {
      const total = ((head - 1) / 2) * 8;
      const values = unpackBits(bytes, state.at, width, Math.min(total, count - n));
      for (const v of values) out[n++] = v;
      state.at += (total / 8) * width;
      if (!values.length) throw damaged('a run is empty');
    }
  }
  return out;
}

function unpackBits(bytes, from, width, count) {
  const out = new Array(count);
  let bit = from * 8;
  for (let n = 0; n < count; n += 1) {
    let value = 0;
    for (let got = 0; got < width;) {
      const offset = bit % 8;
      const take = Math.min(8 - offset, width - got);
      value += ((bytes[Math.floor(bit / 8)] >> offset) & ((1 << take) - 1)) * 2 ** got;
      got += take;
      bit += take;
    }
    out[n] = value;
  }
  return out;
}

/** DELTA_BINARY_PACKED. Returns BigInts, and leaves state.at after the data. */
function readDeltas(bytes, state) {
  const zigzag = () => {
    const reader = new Thrift(bytes, state.at);
    const n = reader.varint();
    state.at = reader.at;
    return BigInt.asIntN(64, (n >> 1n) ^ -(n & 1n));
  };
  const block = varintAt(bytes, state);
  const minis = varintAt(bytes, state);
  const count = varintAt(bytes, state);
  if (!minis || !block || count > 1e8) throw damaged('a page header makes no sense');
  const per = block / minis;
  let last = zigzag();
  const out = count ? [last] : [];
  while (out.length < count) {
    const least = zigzag();
    const widths = bytes.subarray(state.at, state.at + minis);
    if (widths.length < minis) throw damaged('a page is cut short');
    state.at += minis;
    for (const width of widths) {
      if (out.length >= count) break;
      let bit = 0;
      for (let n = 0; n < per && out.length < count; n += 1) {
        let value = 0n;
        for (let got = 0; got < width;) {
          const pos = bit;
          const offset = pos % 8;
          const take = Math.min(8 - offset, width - got);
          value |= BigInt((bytes[state.at + (pos >> 3)] >> offset) & ((1 << take) - 1)) << BigInt(got);
          got += take;
          bit += take;
        }
        last = BigInt.asIntN(64, last + least + value);
        out.push(last);
      }
      state.at += (per * width) / 8;
    }
  }
  return out;
}

function readPlain(bytes, from, column, count) {
  const data = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const out = new Array(count);
  let at = from;
  try {
    for (let n = 0; n < count; n += 1) {
      switch (column.physical) {
        case 'BOOLEAN':
          out[n] = ((data.getUint8(from + (n >> 3)) >> (n % 8)) & 1) === 1;
          break;
        case 'INT32':
          out[n] = data.getInt32(at, true);
          at += 4;
          break;
        case 'INT64':
          out[n] = data.getBigInt64(at, true);
          at += 8;
          break;
        case 'FLOAT':
          out[n] = data.getFloat32(at, true);
          at += 4;
          break;
        case 'DOUBLE':
          out[n] = data.getFloat64(at, true);
          at += 8;
          break;
        case 'INT96':
          out[n] = [data.getBigInt64(at, true), data.getInt32(at + 8, true)];
          at += 12;
          break;
        default: {
          let size = column.width;
          if (column.physical === 'BYTE_ARRAY') {
            size = data.getUint32(at, true);
            at += 4;
          }
          if (at + size > bytes.length) throw damaged('a page is cut short');
          out[n] = bytes.subarray(at, at + size);
          at += size;
        }
      }
    }
  } catch (err) {
    if (err instanceof DataFileError) throw err;
    throw new DataFileError('This Parquet file is damaged: a page is cut short.', { cause: err });
  }
  return out;
}

function readValues(bytes, encoding, column, count, dictionary) {
  const state = { at: 0 };
  switch (encoding) {
    case 0:
      return readPlain(bytes, 0, column, count);
    case 2:
    case 8: {
      if (!dictionary) throw damaged('a dictionary is missing');
      if (!count) return [];
      return readRuns(bytes, 1, bytes.length, bytes[0], count).map((i) => dictionary[i]);
    }
    case 3:
      return readRuns(bytes, 4, bytes.length, 1, count).map((v) => v === 1);
    case 5: {
      const values = readDeltas(bytes, state);
      return column.physical === 'INT64' ? values : values.map((v) => Number(BigInt.asIntN(32, v)));
    }
    case 6:
    case 7: {
      const prefixes = encoding === 7 ? readDeltas(bytes, state).map(Number) : null;
      const sizes = readDeltas(bytes, state).map(Number);
      let last = new Uint8Array(0);
      return sizes.map((size, n) => {
        const tail = bytes.subarray(state.at, state.at + size);
        state.at += size;
        if (!prefixes) return tail;
        const value = new Uint8Array(prefixes[n] + size);
        value.set(last.subarray(0, prefixes[n]));
        value.set(tail, prefixes[n]);
        last = value;
        return value;
      });
    }
    case 9: {
      const width = { INT32: 4, FLOAT: 4, INT64: 8, DOUBLE: 8 }[column.physical] ?? column.width;
      const total = bytes.length / width;
      const plain = new Uint8Array(bytes.length);
      for (let b = 0; b < width; b += 1) for (let n = 0; n < total; n += 1) plain[n * width + b] = bytes[b * total + n];
      return readPlain(plain, 0, column, count);
    }
    default:
      throw new DataFileError(`This Parquet file uses an encoding this page doesn't know (number ${encoding}).`);
  }
}

/* ------------------------------------------------------------------ schema */

/** The leaf columns: their path, type, and how many optional and repeated levels they sit under. */
function readColumns(elements) {
  const columns = [];
  let at = 0;
  const walk = (path, optional, repeated, repeatedAt) => {
    const e = elements[at++];
    if (!e) throw damaged('its schema is cut short');
    const top = path === null;
    const repetition = top ? 0 : e[3] || 0;
    const def = optional + (repetition ? 1 : 0);
    const rep = repeated + (repetition === 2 ? 1 : 0);
    const listAt = repetition === 2 ? def : repeatedAt;
    const next = top ? [] : [...path, new TextDecoder().decode(e[4])];
    if (e[5]) {
      for (let n = 0; n < e[5]; n += 1) walk(next, def, rep, listAt);
      return;
    }
    columns.push({
      path: next,
      physical: PHYSICAL[e[1]],
      width: e[2] || 0,
      converted: e[6],
      scale: e[7] || 0,
      logical: e[10] || {},
      maxDef: def,
      maxRep: rep,
      listAt,
    });
  };
  walk(null, 0, 0, 0);
  return columns;
}

/** Lists are stored as name.list.element: the middle and last names only describe the layout. */
function columnName(path) {
  if (path.length >= 3 && /^(list|bag|array)$/.test(path[path.length - 2])) return path.slice(0, -2).join('.');
  return path.join('.');
}

const whole = (big) => (big >= -9007199254740991n && big <= 9007199254740991n ? Number(big) : String(big));
const hex = (bytes) => Array.from(bytes.subarray(0, 64), (b) => b.toString(16).padStart(2, '0')).join('') + (bytes.length > 64 ? '…' : '');

function bigEndian(bytes) {
  let n = 0n;
  for (const b of bytes) n = (n << 8n) | BigInt(b);
  return BigInt.asIntN(Math.max(8, bytes.length * 8), n);
}

/** How to turn a stored value into a cell, and the column's type when the file declares one. */
function converter(column) {
  const { physical, converted, logical, width } = column;
  if (logical[5] || converted === 5) {
    const scale = logical[5] ? logical[5][1] || 0 : column.scale;
    return { type: { type: 'number' }, read: (v) => Number(v instanceof Uint8Array ? bigEndian(v) : v) / 10 ** scale };
  }
  if (logical[6] || converted === 6) return { type: { type: 'time', dateOnly: true }, read: (v) => v * DAY };
  if (logical[8] || converted === 9 || converted === 10) {
    const unit = logical[8] ? Object.keys(logical[8][2] || { 1: true })[0] : converted === 9 ? '1' : '2';
    const per = { 1: 1n, 2: 1000n, 3: 1000000n }[unit] || 1n;
    return { type: { type: 'time', dateOnly: false }, read: (v) => Math.floor(Number(BigInt(v) / per)) };
  }
  if (logical[7] || converted === 7 || converted === 8) {
    const unit = logical[7] ? Object.keys(logical[7][2] || { 1: true })[0] : converted === 7 ? '1' : '2';
    const per = { 1: 1, 2: 1000, 3: 1000000 }[unit] || 1;
    return {
      type: { type: 'text' },
      read: (v) =>
        new Date(Number(v) / per)
          .toISOString()
          .slice(11, 23)
          .replace(/\.000$/, ''),
    };
  }
  if (physical === 'INT96') {
    return { type: { type: 'time', dateOnly: false }, read: ([nanos, julian]) => (julian - 2440588) * DAY + Number(nanos / 1000000n) };
  }
  if (physical === 'INT32' && (converted === 13 || (logical[10] && logical[10][1] === 32 && logical[10][2] === false)))
    return { type: { type: 'number' }, read: (v) => v >>> 0 };
  if (physical === 'INT64') {
    const unsigned = converted === 14 || (logical[10] && logical[10][2] === false);
    return { read: (v) => whole(unsigned ? BigInt.asUintN(64, v) : v) };
  }
  if (logical[14]) return { type: { type: 'text' }, read: (v) => hex(v).replace(/^(.{8})(.{4})(.{4})(.{4})/, '$1-$2-$3-$4-') };
  if (physical === 'BYTE_ARRAY' || physical === 'FIXED_LEN_BYTE_ARRAY') {
    const strict = new TextDecoder('utf-8', { fatal: true });
    const declared = logical[1] || logical[4] || logical[12] || [0, 4, 19].includes(converted);
    return {
      type: { type: 'text' },
      read: (v) => {
        if (!declared && width) return hex(v);
        try {
          return strict.decode(v);
        } catch {
          return hex(v);
        }
      },
    };
  }
  if (physical === 'FLOAT') return { type: { type: 'number' }, read: (v) => (Number.isFinite(v) ? Number(v.toPrecision(7)) : null) };
  if (physical === 'DOUBLE') return { type: { type: 'number' }, read: (v) => (Number.isFinite(v) ? v : null) };
  return { type: { type: physical === 'BOOLEAN' ? 'boolean' : 'number' }, read: (v) => v };
}

/* ------------------------------------------------------------------- pages */

const bitsFor = (max) => (max ? 32 - Math.clz32(max) : 0);

/** Read one column of one row group and hand every row's value to `emit`. */
async function readChunk(bytes, meta, column, emit) {
  const { read } = column.converter;
  const codec = meta[4] || 0;
  const start = meta[11] > 0 ? Math.min(meta[11], meta[9]) : meta[9];
  let at = start;
  let dictionary = null;
  let left = meta[5];
  let list = null; // the list being collected, for a repeated column
  const flush = () => {
    if (list) emit(list.length ? list.join(', ') : null);
  };
  while (left > 0) {
    const reader = new Thrift(bytes, at);
    const head = reader.struct();
    const body = bytes.subarray(reader.at, reader.at + head[3]);
    if (body.length !== head[3]) throw damaged('a page is cut short');
    at = reader.at + head[3];
    if (head[2] > MAX_UNPACKED) throw damaged('a page is too large');
    if (head[1] === 2) {
      dictionary = readPlain(await unpack(body, codec, head[2]), 0, column, head[7][1]).map(read);
      continue;
    }
    if (head[1] !== 0 && head[1] !== 3) continue;
    const v2 = head[1] === 3;
    const info = v2 ? head[8] : head[5];
    const count = info[1];
    if (!(count > 0) && left > 0 && count !== 0) throw damaged('a page header makes no sense');
    let reps = null;
    let defs = null;
    let values;
    let encoding;
    if (v2) {
      const [defSize, repSize] = [info[5], info[6]];
      if (column.maxRep) reps = readRuns(body, 0, repSize, bitsFor(column.maxRep), count);
      if (column.maxDef) defs = readRuns(body, repSize, repSize + defSize, bitsFor(column.maxDef), count);
      const packed = body.subarray(repSize + defSize);
      values = info[7] === false || !packed.length ? packed : await unpack(packed, codec, head[2] - repSize - defSize);
      encoding = info[4];
    } else {
      const page = await unpack(body, codec, head[2]);
      let pos = 0;
      const levels = (max) => {
        const size = new DataView(page.buffer, page.byteOffset).getUint32(pos, true);
        const out = readRuns(page, pos + 4, pos + 4 + size, bitsFor(max), count);
        pos += 4 + size;
        return out;
      };
      if (column.maxRep) reps = levels(column.maxRep);
      if (column.maxDef) defs = levels(column.maxDef);
      values = page.subarray(pos);
      encoding = info[2];
    }
    let present = count;
    if (defs) {
      present = 0;
      for (const d of defs) if (d === column.maxDef) present += 1;
    }
    const fromDictionary = encoding === 2 || encoding === 8;
    const cells = present ? readValues(values, encoding, column, present, dictionary) : [];
    let next = 0;
    for (let n = 0; n < count; n += 1) {
      const def = defs ? defs[n] : column.maxDef;
      let cell = null;
      if (def === column.maxDef) {
        cell = fromDictionary ? cells[next] : read(cells[next]);
        next += 1;
      }
      if (!reps) emit(cell);
      else {
        if (reps[n] === 0) {
          flush();
          list = [];
        }
        if (def >= column.listAt) list.push(cell === null ? 'null' : column.converter.type?.type === 'time' ? new Date(cell).toISOString() : cell);
      }
    }
    left -= count;
    if (count === 0) throw damaged('a page is empty');
  }
  flush();
}

/** A Parquet file as one table. */
export async function readParquet(bytes, name) {
  const size = bytes.length;
  const tail = new TextDecoder('latin1').decode(bytes.subarray(size - 4));
  if (tail === 'PARE') throw new DataFileError('This Parquet file is encrypted.', { hint: 'Save a copy without encryption.' });
  if (size < 12 || tail !== 'PAR1') throw damaged('its end is missing');
  const length = new DataView(bytes.buffer, bytes.byteOffset).getUint32(size - 8, true);
  if (length > size - 12) throw damaged('its end is missing');
  const meta = new Thrift(bytes.subarray(size - 8 - length, size - 8)).struct();
  const all = readColumns(meta[2] || []);
  const notes = [];
  const usable = all.map((column, position) => ({ ...column, position })).filter((c) => c.maxRep <= 1);
  const skipped = all.filter((c) => c.maxRep > 1).map((c) => columnName(c.path));
  if (skipped.length) notes.push(`Lists inside lists aren't shown: ${skipped.join(', ')}.`);
  const total = meta[3] || 0;
  const groups = [];
  let planned = 0;
  for (const group of meta[4] || []) {
    if (planned >= MAX_ROWS) break;
    groups.push(group);
    planned += group[3];
  }
  const rows = Array.from({ length: Math.min(planned, MAX_ROWS) }, () => new Array(usable.length).fill(null));
  for (const [i, column] of usable.entries()) {
    column.converter = converter(column);
    let first = 0;
    for (const group of groups) {
      const chunk = group[1][column.position];
      if (!chunk || !chunk[3]) throw damaged(`the column ${column.path.join('.')} is missing`);
      let r = first;
      await readChunk(bytes, chunk[3], column, (value) => {
        if (r < rows.length) rows[r][i] = value;
        r += 1;
      });
      if (r !== first + group[3]) throw damaged(`the column ${column.path.join('.')} has the wrong number of values`);
      first = r;
    }
  }
  const types = usable.map((c) => (c.maxRep ? { type: 'text' } : c.converter.type));
  for (const [i, column] of usable.entries()) {
    if (column.maxRep) for (const row of rows) if (row[i] !== null) row[i] = String(row[i]);
  }
  const compression = CODECS[meta[4]?.[0]?.[1]?.[0]?.[3]?.[4] || 0];
  return {
    tables: [
      makeTable(
        name,
        usable.map((c) => columnName(c.path)),
        rows,
        { types, total, notes },
      ),
    ],
    compression,
  };
}
