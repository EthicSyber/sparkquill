/**
 * A small XML reader (elements, attributes, text, CDATA), and the XML file reader.
 *
 * It never fetches anything and never expands declared entities, so a hostile
 * file can't make it read other files or grow without end. No DOM here.
 */
import { DataFileError } from '../errors.js';
import { MAX_ROWS, tableFromRecords } from './table.js';

const ENTITIES = { amp: '&', lt: '<', gt: '>', quot: '"', apos: "'" };
const MAX_DEPTH = 200;
const MAX_TABLES = 20;

function decode(text) {
  if (!text.includes('&')) return text;
  return text.replace(/&(?:#x([0-9a-f]{1,6})|#(\d{1,7})|(\w+));/gi, (whole, hex, dec, name) => {
    if (name) return ENTITIES[name] ?? whole;
    const code = hex ? parseInt(hex, 16) : Number(dec);
    return code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : whole;
  });
}

/** Parse XML into { name, attrs: Map, children: [], text }. Throws DataFileError when it is not well formed. */
export function parseXml(source) {
  const bad = (message, at) => new DataFileError(`This XML is damaged: ${message} (line ${source.slice(0, at).split('\n').length}).`);
  const root = { name: '', attrs: new Map(), children: [], text: '' };
  const stack = [root];
  let i = 0;
  const skipTo = (end, from) => {
    const at = source.indexOf(end, from);
    if (at < 0) throw bad(`"${end}" is missing`, from);
    return at + end.length;
  };
  while (i < source.length) {
    const open = source.indexOf('<', i);
    const top = stack[stack.length - 1];
    if (open < 0) {
      top.text += source.slice(i);
      break;
    }
    if (open > i) top.text += decode(source.slice(i, open));
    if (source.startsWith('<!--', open)) i = skipTo('-->', open + 4);
    else if (source.startsWith('<![CDATA[', open)) {
      i = skipTo(']]>', open);
      top.text += source.slice(open + 9, i - 3);
    } else if (source.startsWith('<?', open)) i = skipTo('?>', open);
    else if (source.startsWith('<!', open)) {
      // A DOCTYPE, perhaps with declarations in [ ]: skipped, never used.
      const bracket = source.indexOf('[', open);
      const close = source.indexOf('>', open);
      i = bracket >= 0 && bracket < close ? skipTo('>', skipTo(']', bracket)) : skipTo('>', open);
    } else if (source[open + 1] === '/') {
      i = skipTo('>', open);
      const name = source.slice(open + 2, i - 1).trim();
      if (stack.length < 2 || top.name !== name) throw bad(`</${name}> closes nothing`, open);
      stack.pop();
    } else {
      const tag = /[^\s/>=<"']+/y;
      tag.lastIndex = open + 1;
      const m = tag.exec(source);
      if (!m) throw bad('a tag has no name', open);
      const node = { name: m[0], attrs: new Map(), children: [], text: '' };
      const attr = /\s+([^\s=/>"'<]+)\s*=\s*(?:"([^"<]*)"|'([^'<]*)')/y;
      attr.lastIndex = tag.lastIndex;
      let at = tag.lastIndex;
      for (let a = attr.exec(source); a; a = attr.exec(source)) {
        node.attrs.set(a[1], decode(a[2] ?? a[3]));
        at = attr.lastIndex;
      }
      while (/\s/.test(source[at] || '')) at += 1;
      const closed = source[at] === '/';
      if (source[closed ? at + 1 : at] !== '>') throw bad(`<${node.name}> is not closed properly`, open);
      i = at + (closed ? 2 : 1);
      top.children.push(node);
      if (!closed) {
        if (stack.length > MAX_DEPTH) throw bad('it is nested too deeply', open);
        stack.push(node);
      }
    }
  }
  if (stack.length > 1) throw bad(`<${stack[stack.length - 1].name}> is never closed`, source.length);
  if (!root.children.length) throw new DataFileError('This XML has no elements.');
  return root.children[0];
}

/**
 * An element as a flat record: its attributes, its text, and its children that appear once.
 * Children in `listed` have a table of their own, so they are only counted.
 */
function record(node, listed, prefix = '', out = new Map(), depth = 0) {
  const at = (name) => (prefix ? `${prefix}.${name}` : name);
  for (const [k, v] of node.attrs) out.set(at(k), v);
  const text = node.text.trim();
  if (text) out.set(prefix || 'text', text);
  const counts = new Map();
  for (const child of node.children) counts.set(child.name, (counts.get(child.name) || 0) + 1);
  for (const [name, count] of counts) {
    const same = node.children.filter((c) => c.name === name);
    if (same.every((c) => !c.children.length && !c.attrs.size)) out.set(at(name), same.map((c) => c.text.trim()).join(', '));
    else if (count === 1 && depth < 4 && !listed.has(same[0])) record(same[0], listed, at(name), out, depth + 1);
    else out.set(`${at(name)} count`, String(count));
  }
  return out;
}

/**
 * XML as tables: one table for each kind of element that repeats. Rows of an
 * element inside another repeating one start with that parent's own values, so
 * a <port> row still says which <host> it belongs to.
 */
export function readXml(text, name) {
  const root = parseXml(text);
  const kinds = new Map();
  const visit = (node, path, parent) => {
    const counts = new Map();
    for (const c of node.children) counts.set(c.name, (counts.get(c.name) || 0) + 1);
    for (const child of node.children) {
      const key = `${path}/${child.name}`;
      if (!kinds.has(key)) kinds.set(key, { name: child.name, nodes: [], repeats: false });
      const kind = kinds.get(key);
      kind.nodes.push([child, parent]);
      if (counts.get(child.name) > 1) kind.repeats = true;
      visit(child, key, counts.get(child.name) > 1 ? { node: child, name: child.name, up: parent } : parent);
    }
  };
  visit(root, root.name, null);
  const repeated = [...kinds.values()].filter((k) => k.repeats).slice(0, MAX_TABLES);
  if (!repeated.length) return [tableFromRecords(name, [record(root, new Set())], { fromText: true })];
  const listed = new Set(repeated.flatMap((k) => k.nodes.map(([node]) => node)));
  const parents = new Map();
  const parentValues = (parent) => {
    if (!parents.has(parent.node)) {
      const own = new Map(parent.up ? parentValues(parent.up) : []);
      for (const [k, v] of record(parent.node, listed)) if (!k.endsWith(' count')) own.set(`${parent.name}.${k}`, v);
      parents.set(parent.node, own);
    }
    return parents.get(parent.node);
  };
  return repeated.map((kind) =>
    tableFromRecords(
      kind.name,
      kind.nodes.slice(0, MAX_ROWS).map(([node, parent]) => new Map([...(parent ? parentValues(parent) : []), ...record(node, listed)])),
      { fromText: true, total: kind.nodes.length },
    ),
  );
}
