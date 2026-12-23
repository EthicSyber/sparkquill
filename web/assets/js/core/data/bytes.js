/**
 * Byte-level helpers: decompression, text decoding and ZIP archives. No DOM here;
 * DecompressionStream is built into browsers and Node.
 */
import { DataFileError } from '../errors.js';

/** Stop unpacking here, so a small "zip bomb" can't fill the memory. */
export const MAX_UNPACKED = 300 * 1024 * 1024;

/** Unpack with a format DecompressionStream knows: 'gzip', 'deflate-raw', and in newer browsers 'zstd' and 'brotli'. */
export async function inflate(bytes, format, limit = MAX_UNPACKED) {
  let stream;
  try {
    stream = new DecompressionStream(format);
  } catch (err) {
    throw new DataFileError(`This browser can't unpack ${format} data.`, {
      hint: 'Save the file again with gzip or Snappy compression, or without compression.',
      cause: err,
    });
  }
  const chunks = [];
  let size = 0;
  try {
    const writer = stream.writable.getWriter();
    // A write fails when the reading side stops early; the read below reports the reason.
    writer.write(bytes).catch(() => {});
    writer.close().catch(() => {});
    const reader = stream.readable.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.length;
      if (size > limit) {
        reader.cancel().catch(() => {});
        throw new DataFileError(`This file unpacks to more than ${Math.round(limit / 1048576)} MB.`, { hint: 'Split it into smaller files.' });
      }
      chunks.push(value);
    }
  } catch (err) {
    if (err instanceof DataFileError) throw err;
    throw new DataFileError('The compressed data in this file is damaged.', { cause: err });
  }
  const out = new Uint8Array(size);
  let at = 0;
  for (const chunk of chunks) {
    out.set(chunk, at);
    at += chunk.length;
  }
  return out;
}

/** The text in a file (UTF-8, UTF-16 with a byte order mark, or Windows-1252), or null when it isn't text. */
export function decodeText(bytes) {
  if (bytes[0] === 0xff && bytes[1] === 0xfe) return new TextDecoder('utf-16le').decode(bytes);
  if (bytes[0] === 0xfe && bytes[1] === 0xff) return new TextDecoder('utf-16be').decode(bytes);
  const head = bytes.subarray(0, 65536);
  let control = 0;
  for (const b of head) {
    if (b === 0) return null;
    if (b < 9 || (b > 13 && b < 32 && b !== 27)) control += 1;
  }
  if (control > head.length / 100) return null;
  try {
    return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
  } catch {
    let high = 0;
    for (const b of head) if (b > 127) high += 1;
    return high > head.length / 4 ? null : new TextDecoder('windows-1252').decode(bytes);
  }
}

const view = (bytes) => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

/** The files inside a ZIP archive: [{ name, method, packed, size, time, encrypted, offset }]. */
export function zipEntries(bytes) {
  const data = view(bytes);
  let end = bytes.length - 22;
  const stop = Math.max(0, end - 65535);
  while (end >= stop && data.getUint32(end, true) !== 0x06054b50) end -= 1;
  if (end < stop || end < 0) throw new DataFileError('This ZIP archive is damaged: its list of files is missing.');
  const count = data.getUint16(end + 10, true);
  let at = data.getUint32(end + 16, true);
  if (count === 0xffff || at === 0xffffffff)
    throw new DataFileError('This ZIP archive is too large to open here (ZIP64).', { hint: 'Unpack it and open one file.' });
  const entries = [];
  try {
    for (let n = 0; n < count; n += 1) {
      if (data.getUint32(at, true) !== 0x02014b50) throw new DataFileError('This ZIP archive is damaged.');
      const [nameLength, extra, comment] = [28, 30, 32].map((o) => data.getUint16(at + o, true));
      const [clock, date] = [data.getUint16(at + 12, true), data.getUint16(at + 14, true)];
      entries.push({
        name: new TextDecoder().decode(bytes.subarray(at + 46, at + 46 + nameLength)),
        method: data.getUint16(at + 10, true),
        encrypted: (data.getUint16(at + 8, true) & 1) === 1,
        packed: data.getUint32(at + 20, true),
        size: data.getUint32(at + 24, true),
        time: date ? Date.UTC(1980 + (date >> 9), ((date >> 5) & 15) - 1, date & 31, clock >> 11, (clock >> 5) & 63, (clock & 31) * 2) : null,
        offset: data.getUint32(at + 42, true),
      });
      at += 46 + nameLength + extra + comment;
    }
  } catch (err) {
    if (err instanceof DataFileError) throw err;
    throw new DataFileError('This ZIP archive is damaged.', { cause: err });
  }
  return entries;
}

/** The bytes of one file in a ZIP archive. */
export async function unzip(bytes, entry) {
  if (entry.encrypted) throw new DataFileError(`${entry.name} is locked with a password.`, { hint: 'Remove the password and open the file again.' });
  const data = view(bytes);
  if (entry.offset + 30 > bytes.length || data.getUint32(entry.offset, true) !== 0x04034b50) throw new DataFileError('This ZIP archive is damaged.');
  const from = entry.offset + 30 + data.getUint16(entry.offset + 26, true) + data.getUint16(entry.offset + 28, true);
  const packed = bytes.subarray(from, from + entry.packed);
  if (entry.method === 0) return packed;
  if (entry.method === 8) return inflate(packed, 'deflate-raw');
  throw new DataFileError(`${entry.name} uses a kind of ZIP compression this page can't unpack.`, { hint: 'Zip it again with normal (deflate) compression.' });
}
