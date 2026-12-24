/**
 * The running configuration of a Cisco IOS lab: configuration commands change it, and
 * `show running-config` prints it. Mirrors src/sparkquill/iosconf.py, which explains how a
 * grammar line reads. The grammar itself is iosgrammar.js, written by scripts/make_fixtures.py.
 * tests/fixtures/labs/iosconf.json keeps the two identical. No DOM.
 */
import { DEFAULTS, GRAMMAR, INSTEAD, INTERFACES, LOGICAL } from './iosgrammar.js';

export const MAX_CONFIG = 20000;

const OCTET = '(?:25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])';
const IP = new RegExp(`^(?:${OCTET}\\.){3}${OCTET}$`);
const V6 = /^(?=[0-9A-Fa-f:]*:[0-9A-Fa-f:]*:)[0-9A-Fa-f:]{2,39}(?:\/[0-9]{1,3})?$/;
const MAC = /^[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}\.[0-9A-Fa-f]{4}$/;
const NUM = /^[0-9]{1,10}$/;
const IF_NAME = /^([A-Za-z-]+)([0-9]+(?:\/[0-9]+)*(?:\.[0-9]+)?)$/;
const IF_NUMBER = /^[0-9]+(?:\/[0-9]+)*(?:\.[0-9]+)?$/;
const VLANS = /^[0-9]+(?:-[0-9]+)?(?:,[0-9]+(?:-[0-9]+)?)*$/;
const REFUSED = /% (?:Invalid|Incomplete|Ambiguous|Bad)|rejected|overlaps/i;

const split = (text) => text.split(/\s+/).filter(Boolean);

/** The full name of an interface: 'g' and '0/1' give 'GigabitEthernet0/1'. */
export function interfaceName(name, number) {
  const low = name.toLowerCase();
  if (!low || ['l', 'p', 'v', 'n', 'e'].includes(low)) return null;
  const full = INTERFACES.find((i) => i.toLowerCase().startsWith(low));
  return full ? `${full}${number}` : null;
}

function wordOk(typed, word) {
  return word.toLowerCase().startsWith(typed.toLowerCase()) && typed.length >= Math.min(2, word.length);
}

function readInterface(tokens, i) {
  const m = IF_NAME.exec(tokens[i]);
  if (m) {
    const name = interfaceName(m[1], m[2]);
    return name ? [name, i + 1] : null;
  }
  if (i + 1 < tokens.length && /^[A-Za-z]+$/.test(tokens[i].replaceAll('-', '')) && IF_NUMBER.test(tokens[i + 1])) {
    const name = interfaceName(tokens[i], tokens[i + 1]);
    return name ? [name, i + 2] : null;
  }
  if ('null'.startsWith(tokens[i].toLowerCase()) && tokens[i].length >= 2) return ['Null0', i + 1];
  return null;
}

/** 'f0/1 - 3 , g0/1' as 'FastEthernet0/1,FastEthernet0/2,…'. */
function readRange(text) {
  const out = [];
  for (const part of text.replace(/[ \t]*([,-])[ \t]*/g, '$1').split(',')) {
    const m = /^([A-Za-z]+(?:-channel)?)[ \t]*((?:[0-9]+\/)*)([0-9]+)(?:-([0-9]+))?$/.exec(part);
    const name = m ? interfaceName(m[1], '') : null;
    if (!m || !name) return null;
    const first = Number(m[3]);
    const last = Number(m[4] || m[3]);
    if (last < first || last - first > 63) return null;
    for (let n = first; n <= last; n += 1) out.push(`${name}${m[2]}${n}`);
  }
  return out.length <= 64 ? out.join(',') : null;
}

const CHECKS = {
  word: () => true,
  num: (t) => NUM.test(t),
  ip: (t) => IP.test(t),
  area: (t) => NUM.test(t) || IP.test(t),
  v6: (t) => V6.test(t),
  mac: (t) => MAC.test(t),
  vlans: (t) => VLANS.test(t),
};

/** Read one value at tokens[i]: [as IOS stores it, next position], or null. */
function readValue(kind, tokens, i) {
  const end = tokens.length;
  if (kind === 'rest') return [tokens.slice(i).join(' '), end];
  if (i >= end) return null;
  const t = tokens[i];
  if (kind === 'line') return [tokens.slice(i).join(' '), end];
  if (kind === 'if') return readInterface(tokens, i);
  if (kind === 'ifs') {
    const found = readRange(tokens.slice(i).join(' '));
    return found ? [found, end] : null;
  }
  if (kind === 'secret') return ['9 <removed>', ['0', '5', '8', '9'].includes(t) && i + 1 < end ? i + 2 : i + 1];
  if (kind === 'banner') {
    const text = tokens.slice(i).join(' ');
    if (text.length < 3 || text.at(-1) !== text[0]) return null;
    return [`^C${text.slice(1, -1)}^C`, end];
  }
  if (!CHECKS[kind](t)) return null;
  return [kind === 'v6' ? t.toUpperCase() : kind === 'mac' ? t.toLowerCase() : t, i + 1];
}

function compile(rows) {
  return rows.map((full, order) => {
    const [rest, alias = ''] = full.split(' = ');
    const [row, opens = ''] = rest.split(' > ');
    const words = [];
    const marks = [];
    for (const word of split(row.replace(/\|(?![^(]*\))/g, ' | '))) {
      if (word === '|') marks.push(words.length);
      else words.push(word);
    }
    return { order, words, marks, opens, alias: split(alias) };
  });
}

const TEMPLATES = Object.fromEntries(Object.entries(GRAMMAR).map(([kind, rows]) => [kind, compile(rows)]));

/** The full words of `tokens` under a template and how many were typed in full: { words, exact }, or null. */
function fit(template, tokens, whole = true) {
  const words = [];
  let exact = 0;
  let i = 0;
  for (const word of template.words) {
    if (i >= tokens.length && word !== '<rest>') return !whole && words.length ? { words, exact } : null;
    if (word[0] === '<') {
      const found = readValue(word.slice(1, -1), tokens, i);
      if (!found) return null;
      words.push(found[0]);
      [, i] = found;
      continue;
    }
    const choices = word[0] === '(' ? word.slice(1, -1).split('|') : [word];
    const typed = tokens[i];
    let hit = choices.find((c) => c.toLowerCase() === typed.toLowerCase());
    if (hit) exact += 1;
    else hit = choices.find((c) => wordOk(typed, c));
    if (!hit) return null;
    words.push(hit);
    i += 1;
  }
  return i >= tokens.length ? { words, exact } : null;
}

function keyOf(template, words) {
  const { marks } = template;
  if (marks.length) return [...words.slice(0, marks[0]), ...(marks.length > 1 ? words.slice(marks[1]) : [])].join(' ');
  return (words[0] === 'no' ? words.slice(1) : words).join(' ');
}

function bestFit(kind, tokens, whole) {
  let best = null;
  for (const template of TEMPLATES[kind]) {
    if (!whole && template.alias.length) continue;
    const found = fit(template, tokens, whole);
    if (found && (!best || found.exact > best.exact)) best = { ...found, template };
  }
  return best;
}

/**
 * Read a configuration line in a section of `kind` ('global' outside of one):
 * { text, key, order, opens }, or null when IOS would refuse it.
 */
export function understand(kind, line) {
  const tokens = split(line);
  if (!tokens.length || !TEMPLATES[kind]) return null;
  const best = bestFit(kind, tokens, true);
  if (!best) return null;
  const { template, words } = best;
  const isValue = (t) => t[0] === '<' || t[0] === '(';
  if (template.alias.length) {
    const values = words.filter((_, i) => isValue(template.words[i]));
    return understand(kind, template.alias.map((t) => (isValue(t) ? values.shift() : t)).join(' '));
  }
  return { text: words.filter(Boolean).join(' '), key: keyOf(template, words), order: template.order, opens: template.opens };
}

/** Compare two lists the way Python compares tuples. */
function compare(a, b) {
  for (let i = 0; i < Math.min(a.length, b.length); i += 1) {
    const d = Array.isArray(a[i]) ? compare(a[i], b[i]) : a[i] - b[i];
    if (d) return d;
  }
  return a.length - b.length;
}

/** A configuration that commands can change. */
export class IosConfig {
  constructor(text = '') {
    this.lines = [];
    this.sections = [];
    /** Lines that are not in the grammar: [line number, line]. */
    this.unknown = [];
    let current = null;
    text.split('\n').forEach((raw, index) => {
      const line = raw.trim();
      if (!line || line === '!' || line === 'end') return;
      if (raw[0] === ' ') {
        const found = current ? understand(current.kind, line) : null;
        if (found && !found.opens) {
          this.#put(current.lines, found);
          return;
        }
      } else {
        current = null;
        const found = understand('global', line);
        if (found?.opens) {
          [current] = IosConfig.heads(found, this.sections).map((head) => this.#section(head));
          return;
        }
        if (found) {
          this.#put(this.lines, found);
          return;
        }
      }
      this.unknown.push([index + 1, line]);
    });
  }

  /**
   * Type one configuration command in the sections `heads` (none: global configuration).
   * Returns { opened, heads, isGlobal }, or null when IOS would refuse the line.
   */
  apply(typed, heads) {
    const here = this.sections.filter((s) => heads.includes(s.head.text));
    if (
      here.length &&
      this.#change(
        here[0].kind,
        typed,
        here.map((s) => s.lines),
      )
    ) {
      this.#follow(here, typed);
      return { opened: false, heads, isGlobal: false };
    }
    const found = understand('global', typed);
    if (found?.opens) {
      const names = IosConfig.heads(found, this.sections);
      if (names.some((n) => this.#isMissingHardware(n))) return null;
      return { opened: true, heads: names.map((n) => this.#section(n, true).head.text), isGlobal: true };
    }
    return this.#change('global', typed, null) ? { opened: false, heads: [], isGlobal: true } : null;
  }

  /** `places` are the line lists to change; null means the global lines. */
  #change(kind, typed, places) {
    const targets = places ?? [this.lines];
    const drop = (lines, test) => lines.splice(0, lines.length, ...lines.filter((s) => !test(s)));
    const found = understand(kind, typed);
    const words = split(typed);
    if (found && !found.opens) {
      for (const lines of targets) this.#set(kind, lines, found);
      return true;
    }
    if (words[0].toLowerCase() !== 'no' || words.length < 2) {
      const opposite = understand(kind, `no ${typed}`); // "ip domain lookup" takes "no ip domain lookup" away
      if (!opposite?.text.startsWith('no ')) return false;
      for (const lines of targets) drop(lines, (s) => s.text === opposite.text);
      return true;
    }
    const rest = words.slice(1);
    const whole = understand(kind, rest.join(' '));
    const gone = whole ? whole.text : bestFit(kind, rest, false)?.words.join(' ');
    if (gone === undefined) return false;
    for (const lines of targets) {
      const hadAddress = lines.some((s) => s.key === 'ip address');
      drop(lines, (s) => s.text === gone || (whole ? whole.text === whole.key && s.key === whole.key : s.text.startsWith(`${gone} `)));
      if (kind === 'interface' && hadAddress && !lines.some((s) => s.key === 'ip address')) this.#put(lines, understand('interface', 'no ip address'));
    }
    if (kind === 'global') this.sections = this.sections.filter((s) => s.head.text !== gone || IosConfig.#isHardware(s.head.text));
    return true;
  }

  #set(kind, lines, setting) {
    let next = setting;
    const drop = (text) => lines.splice(0, lines.length, ...lines.filter((s) => s.text !== text));
    if (next.text.startsWith('no passive-interface ')) {
      const plain = next.text.slice(3);
      if (lines.some((s) => s.text === plain) || !lines.some((s) => s.text === 'passive-interface default')) {
        drop(plain);
        return;
      }
    }
    if (kind === 'global' && next.text.startsWith('ip prefix-list ') && !next.text.includes(' seq ')) {
      const words = next.text.split(' ');
      const used = lines.filter((s) => s.text.startsWith(`ip prefix-list ${words[2]} seq `)).map((s) => Number(s.text.split(' ')[4]));
      const number = (Math.floor(Math.max(0, ...used) / 5) + 1) * 5;
      next = understand(kind, [...words.slice(0, 3), 'seq', number, ...words.slice(3)].join(' ')) ?? next;
    }
    if (INSTEAD[next.text]) drop(INSTEAD[next.text]);
    this.#put(lines, next);
  }

  #put(lines, setting) {
    const at = lines.findIndex((s) => s.key === setting.key);
    const isDefault = DEFAULTS.includes(setting.text);
    if (at >= 0) lines.splice(at, 1, ...(isDefault ? [] : [setting]));
    else if (!isDefault) lines.push(setting);
  }

  /** What IOS does by itself: a channel group makes its port channel, whose switchport lines go to the members. */
  #follow(here, typed) {
    const words = split(typed);
    for (const section of here) {
      const group = section.lines.find((s) => s.key === 'channel-group')?.text.split(' ')[1];
      if (group && words[0].toLowerCase().startsWith('ch')) this.#section(understand('global', `interface Port-channel${group}`));
      const m = /^interface Port-channel([0-9]+)$/.exec(section.head.text);
      if (m && wordOk(words[typed.toLowerCase().startsWith('no ') ? 1 : 0], 'switchport')) {
        const members = this.sections.filter((s) => s.lines.some((x) => x.text.startsWith(`channel-group ${m[1]} `))).map((s) => s.lines);
        this.#change('interface', typed, members);
      }
    }
  }

  /** The sections a line opens: one, or several for a range of interfaces, VLANs or terminal lines. */
  static heads(found, sections = []) {
    const { text } = found;
    if (text.startsWith('interface range '))
      return text
        .slice(16)
        .split(',')
        .map((name) => understand('global', `interface ${name}`));
    if (text.startsWith('vlan ')) {
      const numbers = [];
      for (const part of text.slice(5).split(',')) {
        const [first, last = first] = part.split('-').map(Number);
        for (let n = first; n <= Math.min(last, first + 63); n += 1) numbers.push(n);
      }
      return numbers.map((n) => understand('global', `vlan ${n}`));
    }
    const m = /^line vty ([0-9]+)(?: ([0-9]+))?$/.exec(text);
    if (!m) return [found];
    const first = Number(m[1]);
    const last = Number(m[2] ?? m[1]);
    const out = [];
    let top = first;
    for (const s of sections) {
      const v = /^line vty ([0-9]+) ([0-9]+)$/.exec(s.head.text);
      if (v && Number(v[1]) <= last && Number(v[2]) >= first) {
        out.push(s.head);
        top = Math.max(top, Number(v[2]) + 1);
      }
    }
    if (!out.length) return [found];
    if (top <= last) out.push(understand('global', `line vty ${top} ${last}`));
    return out;
  }

  #section(head, fresh = false) {
    const old = this.sections.find((s) => s.head.text === head.text);
    if (old) return old;
    const section = { head, kind: head.opens, lines: [] };
    if (fresh && head.opens === 'interface') section.lines.push(understand('interface', 'no ip address'));
    if (fresh && head.opens === 'bgp') section.lines.push(understand('bgp', 'bgp log-neighbor-changes'));
    this.sections.push(section);
    return section;
  }

  static #isHardware(head) {
    return head.startsWith('interface ') && !head.includes('.') && !LOGICAL.some((x) => head.slice(10).startsWith(x));
  }

  #isMissingHardware(head) {
    const [name] = head.text.split('.');
    return IosConfig.#isHardware(name) && !this.sections.some((s) => s.head.text === name);
  }

  /**
   * The configuration as IOS prints it, from the first ! to end. `everything` also lists the
   * VLANs a VTP server keeps to itself, for saving a session.
   */
  text({ everything = false } = {}) {
    const blocks = this.lines.map((s, n) => ({ at: [s.order, 0, [], n], lines: [s.text] }));
    const hidden = !everything && !this.lines.some((s) => s.text === 'vtp mode transparent' || s.text === 'vtp mode off');
    this.sections.forEach((sec, n) => {
      if (sec.kind === 'vlan' && hidden) return; // a VTP server keeps its VLANs in vlan.dat
      let { order } = sec.head;
      let rank = 0;
      let numbers = (sec.head.text.match(/[0-9]+/g) ?? []).map(Number);
      if (sec.kind === 'interface') rank = INTERFACES.findIndex((x) => sec.head.text.slice(10).startsWith(x));
      else if (sec.kind === 'line') {
        order = TEMPLATES.global.find((t) => t.opens === 'line').order; // con, aux, vty, without a ! in between
        rank = ['con', 'aux', 'vty'].indexOf(sec.head.text.split(' ')[1]);
      } else if (sec.kind !== 'vlan') numbers = [];
      blocks.push({ at: [order, rank, numbers, n], lines: [sec.head.text, ...IosConfig.#ordered(sec).map((t) => ` ${t}`)] });
    });
    blocks.sort((a, b) => compare(a.at, b.at));
    const out = ['!'];
    let last = '';
    for (const { lines } of blocks) {
      const words = lines[0].split(' ');
      const group = words[0] === 'ip' || words[0] === 'ipv6' ? words.slice(0, 2).join(' ') : words[0];
      const isSection = group !== 'line' && this.sections.some((s) => s.head.text === lines[0]);
      if (out.at(-1) !== '!' && (isSection || group !== last)) out.push('!');
      out.push(...lines);
      if (isSection) out.push('!');
      last = group;
    }
    if (out.at(-1) !== '!') out.push('!');
    return [...out, 'end'].join('\n');
  }

  /**
   * A section's lines in IOS's order. BGP keeps the lines of one neighbor together. Access lists keep
   * your order, or go by number when every line has one.
   */
  static #ordered(section) {
    if (section.kind === 'acl') {
      const texts = section.lines.map((s) => s.text);
      const number = (t) => Number(t.split(' ')[0]);
      return texts.every((t) => /^[0-9]{1,10} /.test(t)) ? texts.sort((a, b) => number(a) - number(b)) : texts;
    }
    const peers = [];
    return section.lines
      .map((s, n) => {
        let { order } = s;
        let peer = 0;
        if (s.text.startsWith('neighbor ')) {
          const name = s.text.split(' ')[1];
          if (!peers.includes(name)) peers.push(name);
          peer = peers.indexOf(name) + 1;
          order = TEMPLATES[section.kind].find((t) => t.words[0] === 'neighbor').order;
        }
        return { at: [order, peer, s.order, n], text: s.text };
      })
      .sort((a, b) => compare(a.at, b.at))
      .map((x) => x.text);
  }

  /** The output of `show running-config` and its forms (`| section`, `interface g0/1`), else null. */
  show(typed) {
    const bar = typed.indexOf('|');
    const words = split(bar < 0 ? typed : typed.slice(0, bar));
    if (words.length < 2 || !wordOk(words[0], 'show') || !wordOk(words[1], 'running-config')) return null;
    let body = this.text();
    if (words.length > 2) {
      if (!wordOk(words[2], 'interface')) return null;
      const found = understand('global', words.slice(2).join(' '));
      const section = this.sections.find((s) => s.head.text === found?.text);
      if (section?.kind !== 'interface') return null;
      body = ['!', section.head.text, ...IosConfig.#ordered(section).map((t) => ` ${t}`), 'end'].join('\n');
    }
    if (bar >= 0) return filtered(body, typed.slice(bar + 1));
    return `Building configuration...\n\nCurrent configuration : ${Array.from(body).length + 1} bytes\n${body}`;
  }
}

/** `show ... | section WORD` and include, exclude, begin. WORD is text, with ^, $ and |. */
export function filtered(body, tail) {
  const m = /^\s*(\S+)\s+(\S.*?)\s*$/.exec(tail);
  const mode = m && ['section', 'include', 'exclude', 'begin'].find((x) => x.startsWith(m[1].toLowerCase()));
  if (!mode) return null;
  const wanted = m[2].split('|').map((part) => {
    const start = part.startsWith('^');
    const end = part.endsWith('$');
    const text = part.slice(start ? 1 : 0, part.length - (end ? 1 : 0));
    if (start && end) return (s) => s === text;
    if (start) return (s) => s.startsWith(text);
    return end ? (s) => s.endsWith(text) : (s) => s.includes(text);
  });
  const lines = body.split('\n');
  const hits = lines.map((line) => wanted.some((w) => w(line)));
  if (mode === 'begin') return hits.includes(true) ? lines.slice(hits.indexOf(true)).join('\n') : '';
  if (mode === 'section') {
    let inside = false;
    lines.forEach((line, i) => {
      if (hits[i]) inside = line[0] !== ' ';
      else if (inside && line[0] === ' ') hits[i] = true;
      else inside = false;
    });
  }
  return lines.filter((_, i) => hits[i] !== (mode === 'exclude')).join('\n');
}

/** Whether a lab's own reply to a configuration command is an error, so the command changes nothing. */
export function refused(output) {
  return REFUSED.test(output);
}

/** The sections a line such as `interface range f0/1 - 4` opens, in full. Empty when it opens none. */
export function sectionHeads(text) {
  const found = understand('global', text);
  return found?.opens ? IosConfig.heads(found).map((h) => h.text) : [];
}

/** The output of `copy running-config startup-config` or `write memory`, else null. */
export function savedReply(typed) {
  const words = split(typed);
  const are = (...full) => words.every((w, i) => wordOk(w, full[i]));
  if (words.length === 3 && are('copy', 'running-config', 'startup-config')) return 'Destination filename [startup-config]? \nBuilding configuration...\n[OK]';
  if (words.length && words.length <= 2 && are('write', 'memory')) return 'Building configuration...\n[OK]';
  return null;
}

export function isShowStartup(typed) {
  const words = split(typed);
  return words.length === 2 && wordOk(words[0], 'show') && wordOk(words[1], 'startup-config');
}

/** Validate a lab's `config`; problems go to add(path, message). Returns the text as IOS would print it. */
export function checkConfig(raw, add) {
  if (typeof raw !== 'string' || !raw.trim()) {
    add('config', 'must be a non-empty string');
    return '';
  }
  if (Array.from(raw).length > MAX_CONFIG) {
    add('config', `at most ${MAX_CONFIG} characters`);
    return '';
  }
  const config = new IosConfig(raw);
  for (const [number, line] of config.unknown.slice(0, 10)) add('config', `line ${number} is not an IOS command this simulator knows: "${line}"`);
  return config.text({ everything: true });
}
