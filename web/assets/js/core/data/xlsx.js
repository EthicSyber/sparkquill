/**
 * Excel workbooks (.xlsx): a ZIP archive of XML files. Reads the values the
 * workbook has saved; it never runs a formula or a macro. No DOM here.
 */
import { DataFileError } from '../errors.js';
import { unzip } from './bytes.js';
import { MAX_ROWS, makeTable } from './table.js';
import { parseXml } from './xml.js';

const DAY = 86400000;
const local = (name) => name.slice(name.indexOf(':') + 1);
const childrenOf = (node, name) => node.children.filter((c) => local(c.name) === name);
const childOf = (node, name) => node.children.find((c) => local(c.name) === name);

/** All the text of a shared or inline string (rich text has several runs). */
function stringText(node) {
  if (!node) return '';
  return node.children
    .map((c) => {
      const kind = local(c.name);
      if (kind === 't') return c.text;
      return kind === 'r' ? stringText(c) : '';
    })
    .join('');
}

/** Whether a number format shows a date: 'date', 'time' (with hours) or null. */
function dateKind(id, code) {
  if ((id >= 14 && id <= 17) || (id >= 27 && id <= 36) || (id >= 50 && id <= 58)) return 'date';
  if (id === 22) return 'time';
  if (!code) return null;
  const plain = code.replace(/"[^"]*"|\\.|\[[^\]]*\]/g, '').toLowerCase();
  if (!/y|d/.test(plain) || /general|0|#/.test(plain.replace(/ss\.0+/, 'ss'))) return null;
  return /h|s/.test(plain) ? 'time' : 'date';
}

function columnNumber(ref) {
  let n = 0;
  for (const ch of ref) {
    const code = ch.charCodeAt(0) - 64;
    if (code < 1 || code > 26) break;
    n = n * 26 + code;
  }
  return n - 1;
}

function resolvePath(base, target) {
  if (target.startsWith('/')) return target.slice(1);
  const parts = base.split('/').slice(0, -1);
  for (const part of target.split('/')) {
    if (part === '..') parts.pop();
    else if (part !== '.') parts.push(part);
  }
  return parts.join('/');
}

function sheetTable(sheet, name, strings, dateStyles, epoch) {
  const data = childOf(sheet, 'sheetData');
  const grid = [];
  const dates = new Map(); // column -> Set of what its numbers are
  let width = 0;
  for (const row of data ? childrenOf(data, 'row') : []) {
    const cells = [];
    let next = 0;
    for (const c of childrenOf(row, 'c')) {
      const at = c.attrs.has('r') ? columnNumber(c.attrs.get('r')) : next;
      if (at < 0 || at > 16383) continue;
      next = at + 1;
      const kind = c.attrs.get('t') || 'n';
      const raw = childOf(c, 'v')?.text;
      let value;
      if (kind === 'inlineStr') value = stringText(childOf(c, 'is'));
      else if (raw === undefined || raw === '') value = null;
      else if (kind === 's') value = strings[Number(raw)] ?? null;
      else if (kind === 'b') value = raw === '1';
      else if (kind === 'n') {
        value = Number(raw);
        const style = dateStyles[Number(c.attrs.get('s') || 0)];
        if (style) value = { style, ms: Math.round((value * DAY) / 1000) * 1000 + epoch };
      } else value = raw; // 'str' (a formula's text), 'd' (ISO date) or 'e' (an error such as #N/A)
      cells[at] = value;
    }
    if (cells.some((v) => v !== null && v !== undefined && v !== '')) {
      grid.push(Array.from(cells, (v) => v ?? null));
      width = Math.max(width, cells.length);
    }
  }
  if (!grid.length) return null;
  // Titles above the table have fewer cells: the header is the first row at least half as wide as the widest.
  const filled = (row) => row.filter((v) => v !== null).length;
  const widest = Math.max(...grid.slice(0, 50).map(filled));
  let top = grid.findIndex((row) => filled(row) >= Math.max(1, widest / 2));
  const notes = top > 0 ? [`${top} row${top === 1 ? '' : 's'} above the table ${top === 1 ? 'is' : 'are'} left out.`] : [];
  const isHeader = grid[top].every((v) => v === null || typeof v === 'string');
  const names = Array.from({ length: width }, (_, i) => (isHeader ? grid[top][i] : null) || `column ${i + 1}`);
  if (isHeader) top += 1;
  const rows = grid.slice(top);
  for (const row of rows.slice(0, MAX_ROWS)) {
    row.forEach((v, i) => {
      if (v === null) return;
      if (!dates.has(i)) dates.set(i, new Set());
      dates.get(i).add(typeof v === 'object' ? v.style : 'other');
    });
  }
  const types = [];
  for (const [i, kinds] of dates) if (!kinds.has('other')) types[i] = { type: 'time', dateOnly: !kinds.has('time') };
  for (const row of rows) {
    row.forEach((v, i) => {
      if (v === null || typeof v !== 'object') return;
      row[i] = types[i]
        ? v.ms
        : new Date(v.ms)
            .toISOString()
            .slice(0, v.style === 'date' ? 10 : 19)
            .replace('T', ' ');
    });
  }
  return makeTable(name, names, rows, { types, notes });
}

/** Every sheet with data in a workbook, as tables. */
export async function readXlsx(bytes, entries) {
  const byName = new Map(entries.map((e) => [e.name, e]));
  const load = async (path) => (byName.has(path) ? parseXml(new TextDecoder().decode(await unzip(bytes, byName.get(path)))) : null);
  const workbook = await load('xl/workbook.xml');
  const links = await load('xl/_rels/workbook.xml.rels');
  if (!workbook || !links) throw new DataFileError('This Excel file is damaged: its list of sheets is missing.');
  const targets = new Map(links.children.map((l) => [l.attrs.get('Id'), resolvePath('xl/workbook.xml', l.attrs.get('Target') || '')]));
  const shared = await load([...targets.values()].find((t) => /sharedstrings\.xml$/i.test(t)) || 'xl/sharedStrings.xml');
  const strings = shared ? childrenOf(shared, 'si').map(stringText) : [];
  const styles = await load([...targets.values()].find((t) => /styles\.xml$/i.test(t)) || 'xl/styles.xml');
  const codes = new Map();
  let dateStyles = [];
  if (styles) {
    const formats = childOf(styles, 'numFmts');
    for (const f of formats ? formats.children : []) codes.set(Number(f.attrs.get('numFmtId')), f.attrs.get('formatCode') || '');
    const cells = childOf(styles, 'cellXfs');
    dateStyles = (cells ? cells.children : []).map((x) => {
      const id = Number(x.attrs.get('numFmtId') || 0);
      return dateKind(id, codes.get(id));
    });
  }
  const settings = childOf(workbook, 'workbookPr');
  const from1904 = settings && /^(1|true)$/.test(settings.attrs.get('date1904') || '');
  const epoch = from1904 ? Date.UTC(1904, 0, 1) : Date.UTC(1899, 11, 30);
  const tables = [];
  for (const sheet of childOf(workbook, 'sheets')?.children || []) {
    const id = [...sheet.attrs].find(([k]) => k === 'r:id' || k.endsWith(':id'))?.[1];
    const xml = await load(targets.get(id));
    const table = xml && sheetTable(xml, sheet.attrs.get('name') || 'Sheet', strings, dateStyles, epoch);
    if (table) tables.push(table);
  }
  if (!tables.length) throw new DataFileError('This workbook has no sheet with data in it.', { hint: 'Add some rows, save it and open it again.' });
  return tables;
}
