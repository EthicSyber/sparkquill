/**
 * Showing math on a page: a safe part of LaTeX turned into MathML. Mirrors
 * src/sparkquill/mathkit/tex.py. A node is [tag, attributes, children], where
 * children is a list of nodes, or the text of mi, mn, mo and mtext. The page is
 * built from the nodes by ui/math.js; toMathml is for tests and for files.
 */
import { MathLimitError, MathSyntaxError } from '../errors.js';
import { onlyThese } from './algebra.js';

const MAX_TEX = 2000;
const MAX_NEST = 40;

/** `a 1 b 2` as `{ a: '1', b: '2' }`. */
const pairs = (text) => Object.fromEntries([...text.matchAll(/(\S+)\s+(\S+)/g)].map((m) => [m[1], m[2]]));
const LETTERS = pairs(`
  alpha α beta β gamma γ delta δ epsilon ε varepsilon ε zeta ζ eta η theta θ iota ι kappa κ lambda λ mu μ nu ν xi ξ pi π rho ρ sigma σ tau τ upsilon υ
  phi φ varphi φ chi χ psi ψ omega ω Gamma Γ Delta Δ Theta Θ Lambda Λ Xi Ξ Pi Π Sigma Σ Phi Φ Psi Ψ Omega Ω infty ∞ emptyset ∅ varnothing ∅ partial ∂
  nabla ∇ triangle △ square □ ell ℓ aleph ℵ hbar ℏ Re ℜ Im ℑ`);
const SIGNS = pairs(`
  cdot ⋅ times × div ÷ pm ± mp ∓ ast ∗ circ ∘ bullet ∙ oplus ⊕ otimes ⊗ le ≤ leq ≤ ge ≥ geq ≥ ne ≠ neq ≠ approx ≈ equiv ≡ sim ∼ simeq ≃ cong ≅ propto
  ∝ ll ≪ gg ≫ mid ∣ nmid ∤ parallel ∥ perp ⊥ to → rightarrow → leftarrow ← leftrightarrow ↔ Rightarrow ⇒ implies ⟹ Leftarrow ⇐ Leftrightarrow ⇔ iff ⟺
  mapsto ↦ uparrow ↑ downarrow ↓ in ∈ notin ∉ ni ∋ subset ⊂ subseteq ⊆ supset ⊃ supseteq ⊇ cup ∪ cap ∩ setminus ∖ forall ∀ exists ∃ neg ¬ lnot ¬ land
  ∧ wedge ∧ lor ∨ vee ∨ therefore ∴ because ∵ angle ∠ ldots … dots … cdots ⋯ vdots ⋮ ddots ⋱ colon : prime ′ degree ° % % $ $ # # & & _ _
  checkmark ✓`);
const BIG = { sum: '∑', prod: '∏', bigcup: '⋃', bigcap: '⋂', int: '∫', iint: '∬', iiint: '∭', oint: '∮' };
const SPACES = { ',': '0.1667em', ':': '0.2222em', ';': '0.2778em', '!': '-0.1667em', ' ': '0.25em', quad: '1em', qquad: '2em' };
/** The other script capitals stand in a row in Unicode. */
const SCRIPT = { B: 'ℬ', E: 'ℰ', F: 'ℱ', H: 'ℋ', I: 'ℐ', L: 'ℒ', M: 'ℳ', R: 'ℛ' };
const ACCENTS = { vec: '→', hat: '^', bar: '¯', tilde: '~', dot: '˙', ddot: '¨', overline: '¯', underline: '_', overrightarrow: '→', overleftrightarrow: '↔' };
/** What \not makes of the sign after it. */
const CROSSED = {
  '=': '≠',
  '<': '≮',
  '>': '≯',
  '\\equiv': '≢',
  '\\mid': '∤',
  '\\in': '∉',
  '\\subset': '⊄',
  '\\subseteq': '⊈',
  '\\sim': '≁',
  '\\approx': '≉',
  '\\cong': '≇',
  '\\parallel': '∦',
};
const FENCES = {
  '(': '(',
  ')': ')',
  '[': '[',
  ']': ']',
  '|': '|',
  '.': '',
  '\\{': '{',
  '\\}': '}',
  '\\|': '‖',
  '\\langle': '⟨',
  '\\rangle': '⟩',
  '\\lfloor': '⌊',
  '\\rfloor': '⌋',
  '\\lceil': '⌈',
  '\\rceil': '⌉',
  '/': '/',
  '\\lbrace': '{',
  '\\rbrace': '}',
  '\\vert': '|',
};
const DOUBLE = { R: 'ℝ', N: 'ℕ', Z: 'ℤ', Q: 'ℚ', C: 'ℂ', P: 'ℙ', F: '𝔽', E: '𝔼', H: 'ℍ' };
const TABLES = { matrix: ['', ''], pmatrix: ['(', ')'], bmatrix: ['[', ']'], vmatrix: ['|', '|'], cases: ['{', ''], aligned: ['', ''] };
const NAMED = 'sin cos tan sec csc cot sinh cosh tanh arcsin arccos arctan ln log exp det dim ker gcd deg arg hom Pr lim max min sup inf'.split(' ');
const UNDER = 'lim max min sup inf gcd det Pr'.split(' ');
const TOKEN = /\\[A-Za-z]+|\\.|[0-9]+(?:\.[0-9]+)?|[ \t\r\n]+|./gsu;
const ENDS = ')]}!′%°|…⟩⌋⌉';
const own = (o, k) => (Object.hasOwn(o, k) ? o[k] : undefined);
const len = (s) => [...s].length;

const mo = (sign, attrs = {}) => ['mo', attrs, sign];
const row = (nodes) => (nodes.length === 1 ? nodes[0] : ['mrow', {}, nodes]);
const isMo = (node, signs) => node[0] === 'mo' && node[2] !== '' && len(node[2]) === 1 && signs.includes(node[2]);
const APPLY = '\u2061';

/** Whether a node is the name of a function, such as sin or log with a base. */
function isFunction(node) {
  while (['msub', 'msup', 'msubsup', 'munder'].includes(node[0])) [node] = node[2];
  return node[1].class === 'fn' && (node[0] === 'mo' || (node[0] === 'mi' && len(node[2]) > 1));
}

/** The attributes of a | sign, also one with a power, or null. */
function barOf(node) {
  while (['msub', 'msup', 'msubsup'].includes(node[0])) [node] = node[2];
  return isMo(node, '|') ? node[1] : null;
}

class Tex {
  constructor(text) {
    this.toks = text.match(TOKEN) || [];
    this.at = 0;
    this.depth = 0;
  }

  peek() {
    while (this.at < this.toks.length && /^[ \t\r\n]*$/.test(this.toks[this.at])) this.at += 1;
    return this.toks[this.at] ?? '';
  }

  take() {
    const t = this.peek();
    this.at += 1;
    return t;
  }

  /** Nodes up to one of `ends`, which is left alone. */
  row(...ends) {
    this.depth += 1;
    if (this.depth > MAX_NEST) throw new MathLimitError('That formula has too many parts inside each other.');
    const out = [];
    const bars = []; // places of | signs that wait for their partner
    for (let t = this.peek(); !ends.includes(t); t = this.peek()) {
      if (t === '') throw fail(`${ends.filter(Boolean).join(' or ')} is missing at the end of the formula.`);
      let node = this.scripts();
      const before = out.at(-1);
      const isWord = before?.[0] === 'mtext' && before[2].endsWith('\u00a0');
      const starts = !before || bars.at(-1) === out.length - 1 || before[0] === 'mspace' || isWord || (before[0] === 'mo' && !isMo(before, ENDS));
      if (before && starts && isMo(node, '-−+±∓')) node = mo(node[2], { form: 'prefix' });
      const bar = barOf(node);
      if (bar && (starts || !bars.length)) bars.push(out.length);
      else if (bar) {
        // a pair, as in |x|: no space inside
        barOf(out[bars.pop()]).form = 'prefix';
        bar.form = 'postfix';
      }
      const isInside = before && isMo(before, APPLY) && !isMo(node, '([|') && node[0] !== 'mrow';
      if (isInside || (!starts && isFunction(node))) out.push(['mspace', { width: '0.1667em' }, []]);
      out.push(node);
      if (isFunction(node)) out.push(mo(APPLY));
    }
    this.depth -= 1;
    if (out.length && isMo(out.at(-1), APPLY)) out.pop();
    return out;
  }

  scripts() {
    const base = this.atom();
    let low = null;
    let high = null;
    for (let t = this.peek(); t === '_' || t === '^' || t === "'"; t = this.peek()) {
      if (t === '_') {
        if (low) throw fail('There are two subscripts in a row.');
        this.take();
        low = this.argument();
        continue;
      }
      if (t === '^') {
        if (high) throw fail('There are two powers in a row.', 'Put brackets around the first: {x^2}^3.');
        this.take();
        high = this.argument();
        continue;
      }
      let n = 0;
      for (; this.peek() === "'"; n += 1) this.take();
      if (high) throw fail('There are two powers in a row.');
      high = mo('′'.repeat(n));
    }
    const under = base[0] === 'mo' && base[1].movablelimits === 'true';
    if (low && high) return [under ? 'munderover' : 'msubsup', {}, [base, low, high]];
    if (low) return [under ? 'munder' : 'msub', {}, [base, low]];
    return high ? [under ? 'mover' : 'msup', {}, [base, high]] : base;
  }

  /** What a command or a power applies to: one sign, or a group. */
  argument() {
    const t = this.peek();
    if (t === '') throw fail('Something is missing at the end of the formula.');
    if (t === '{') {
      this.take();
      const out = this.row('}');
      this.take();
      return row(out);
    }
    if (['}', '^', '_', '&'].includes(t)) throw fail(`Something is missing before "${t}".`);
    return this.atom();
  }

  /** The plain text in the braces that follow. */
  words() {
    if (this.peek() !== '{') throw fail('Text goes in braces, such as \\text{if}.');
    this.take();
    let out = '';
    for (; this.at < this.toks.length && this.toks[this.at] !== '}'; this.at += 1) {
      const t = this.toks[this.at];
      if (t === '{') throw fail("Braces can't be used inside text.");
      out += len(t) === 2 && t[0] === '\\' ? t.slice(1) : t;
    }
    if (this.at >= this.toks.length) throw fail('} is missing at the end of the formula.');
    this.at += 1;
    return out.replace(/[ \t\r\n]+/g, ' ');
  }

  atom() {
    const t = this.take();
    if (/^[0-9]/.test(t)) return ['mn', {}, t];
    if (/^[A-Za-z]/.test(t)) return ['mi', {}, t];
    if (t === '{') {
      const out = this.row('}');
      this.take();
      return ['mrow', {}, out];
    }
    if (t[0] === '\\') return this.command(t.slice(1));
    if (['(', '[', ')', ']', '|'].includes(t)) return mo(t, { stretchy: 'false' });
    if (t === '-') return mo('−');
    if (t === '*') return mo('∗');
    if (t === '~') return ['mspace', { width: '0.25em' }, []];
    if (t === "'") return mo('′');
    if ('+=<>/,;:!.?'.includes(t)) return mo(t);
    if (['}', '&', '^', '_'].includes(t)) throw fail(`"${t}" is not expected there.`);
    if (/^[^\0-\x7f]/u.test(t)) {
      if (/^\p{L}/u.test(t)) return ['mi', {}, t];
      if (Object.values(SIGNS).includes(t)) return mo(t);
    }
    throw fail(`"${t}" can't be used in a formula.`, 'Use a command, such as \\cdot or \\text{...}.');
  }

  command(name) {
    const letter = own(LETTERS, name);
    if (letter)
      return ['mi', /^[A-Z]/.test(name) || ['infty', 'emptyset', 'partial', 'nabla', 'triangle'].includes(name) ? { mathvariant: 'normal' } : {}, letter];
    const sign = own(SIGNS, name);
    if (sign) return mo(sign);
    const big = own(BIG, name);
    if (big) return mo(big, name.includes('int') ? {} : { movablelimits: 'true' });
    if (NAMED.includes(name)) return UNDER.includes(name) ? mo(name, { class: 'fn', movablelimits: 'true' }) : ['mi', { class: 'fn' }, name];
    const space = own(SPACES, name);
    if (space) return ['mspace', { width: space }, []];
    if (Object.hasOwn(ACCENTS, name)) {
      const inner = this.argument();
      const accent = mo(ACCENTS[name], { stretchy: String(['overline', 'underline', 'overrightarrow', 'overleftrightarrow'].includes(name)) });
      if (name === 'overline') return ['mover', { accent: 'true', class: 'overline' }, [inner, accent]];
      return name === 'underline' ? ['munder', {}, [inner, accent]] : ['mover', { accent: 'true' }, [inner, accent]];
    }
    switch (name) {
      case 'dfrac': // stays large in a line of text
        return ['mfrac', { displaystyle: 'true' }, [this.argument(), this.argument()]];
      case 'frac':
      case 'tfrac':
        return ['mfrac', {}, [this.argument(), this.argument()]];
      case 'binom':
        return ['mrow', {}, [mo('('), ['mfrac', { linethickness: '0' }, [this.argument(), this.argument()]], mo(')')]];
      case 'sqrt': {
        if (this.peek() !== '[') return ['msqrt', {}, [this.argument()]];
        this.take();
        const index = row(this.row(']'));
        this.take();
        return ['mroot', {}, [this.argument(), index]];
      }
      case 'text':
      case 'mathrm':
      case 'textbf': {
        const words = this.words();
        if (name === 'mathrm' && /^[A-Za-z]+$/.test(words)) return ['mi', { mathvariant: 'normal' }, words];
        return ['mtext', name === 'textbf' ? { class: 'bold' } : {}, words.replaceAll(' ', '\u00a0')]; // MathML drops plain spaces at the ends
      }
      case 'operatorname':
        return ['mi', { class: 'fn' }, this.words()];
      case 'mathbb': {
        const words = this.words();
        const sign1 = own(DOUBLE, words);
        if (!sign1) throw fail(`\\mathbb{${words}} is not known.`, `Use one of ${Object.keys(DOUBLE).sort().join(', ')}.`);
        return ['mi', { mathvariant: 'normal' }, sign1];
      }
      case 'mathcal': {
        const words = this.words();
        if (!/^[A-Z]$/.test(words)) throw fail('\\mathcal takes one capital letter.');
        return ['mi', { mathvariant: 'normal' }, own(SCRIPT, words) || String.fromCodePoint(0x1d49c + words.charCodeAt(0) - 65)];
      }
      case 'mathbin':
      case 'mathrel': {
        const gap = () => ['mspace', { width: name === 'mathbin' ? '0.2222em' : '0.2778em' }, []]; // room on both sides, as around + or =
        return ['mrow', {}, [gap(), this.argument(), gap()]];
      }
      case 'bmod':
        return mo('mod', { lspace: '0.2222em', rspace: '0.2222em' });
      case 'pmod': {
        const [open, shut] = ['(', ')'].map((t) => mo(t, { stretchy: 'false' }));
        const gaps = ['0.5em', '0.25em'].map((width) => ['mspace', { width }, []]);
        return ['mrow', {}, [gaps[0], open, ['mi', { class: 'fn' }, 'mod'], gaps[1], this.argument(), shut]];
      }
      case 'mathbf': {
        const words = this.words();
        if (!/^[A-Za-z]+$/.test(words)) throw fail('\\mathbf takes letters only.');
        const bold = (w) => String.fromCodePoint(w < 'a' ? 0x1d400 + w.charCodeAt(0) - 65 : 0x1d41a + w.charCodeAt(0) - 97);
        return ['mi', {}, [...words].map(bold).join('')];
      }
      case 'left': {
        const opened = this.fence();
        const inner = this.row('\\right');
        this.take();
        const closed = this.fence();
        if (opened) inner.unshift(mo(opened, { stretchy: 'true' }));
        if (closed) inner.push(mo(closed, { stretchy: 'true', form: 'postfix' }));
        return ['mrow', {}, inner];
      }
      case 'not': {
        const sign1 = own(CROSSED, this.take());
        if (!sign1) throw fail('\\not needs a sign after it that can be crossed out.', `Use one of ${Object.keys(CROSSED).join(', ')}.`);
        return mo(sign1);
      }
      case '{':
      case '}':
        return mo(name, { stretchy: 'false' });
      case 'begin':
        return this.table();
      case 'right':
        throw fail('There is a \\right without a \\left.');
      case '\\':
        throw fail('A new line only works between \\begin and \\end.');
      default:
    }
    const fence = own(FENCES, `\\${name}`);
    if (fence) return mo(fence, { stretchy: 'false' });
    throw fail(`\\${name} is not known.`, 'The commands you can use are listed in the math guide.');
  }

  fence() {
    const t = this.take();
    if (!Object.hasOwn(FENCES, t)) throw fail('\\left and \\right need a bracket after them.');
    return FENCES[t];
  }

  table() {
    const kind = this.words();
    if (!Object.hasOwn(TABLES, kind)) throw fail(`\\begin{${kind}} is not known.`, `Use one of ${Object.keys(TABLES).join(', ')}.`);
    const rows = [[]];
    for (;;) {
      rows.at(-1).push(['mtd', {}, this.row('&', '\\\\', '\\end')]);
      const t = this.take();
      if (t === '\\end') break;
      if (t !== '\\\\') continue;
      if (this.peek() === '\\end') {
        this.take();
        break;
      }
      rows.push([]);
    }
    if (this.words() !== kind) throw fail(`\\begin{${kind}} and \\end don't match.`);
    const wide = kind === 'cases' || kind === 'aligned';
    const out = ['mtable', wide ? { class: `math-${kind}`, displaystyle: 'true' } : {}, rows.map((r) => ['mtr', {}, r])];
    const [opened, closed] = TABLES[kind];
    if (!opened) return out;
    return [
      'mrow',
      closed ? { class: `math-${kind}` } : {},
      [mo(opened, { stretchy: 'true' }), out, ...(closed ? [mo(closed, { stretchy: 'true', form: 'postfix' })] : [])],
    ];
  }
}

function fail(message, hint) {
  return new MathSyntaxError(message, hint ? { hint } : undefined);
}

/** The formula as nodes. */
export function parseTex(text) {
  if (typeof text !== 'string' || /^[ \t\r\n]*$/.test(text)) throw new MathSyntaxError('The formula is empty.');
  if (len(text) > MAX_TEX) throw new MathLimitError(`A formula can have at most ${MAX_TEX} characters.`);
  return ['mrow', {}, new Tex(text).row('')];
}

const ESCAPES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;' };
const escape = (s, signs) => s.replace(signs, (c) => ESCAPES[c]);

function write([tag, attrs, inside]) {
  const shown = Object.entries(attrs).map(([k, v]) => ` ${k}="${escape(v, /[&<>"']/g)}"`);
  return `<${tag}${shown.join('')}>${typeof inside === 'string' ? escape(inside, /[&<>]/g) : inside.map(write).join('')}</${tag}>`;
}

/** The formula as the text of a `<math>` element. */
export const toMathml = (text, display = false) => `<math${display ? ' display="block"' : ''}>${write(parseTex(text))}</math>`;

// --- plain text -------------------------------------------------------------

const zip = (a, b) => new Map([...a].map((c, i) => [c, [...b][i]]));
const UP = zip('0123456789+−=()n', '⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ');
const DOWN = zip('0123456789+−=()', '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎');
const SPACED = '=<>≤≥≠≈≡→⇒⇔↔⟹⟺∈∉⊂⊆∪∩∖∧∨×÷±∓+−⋅∣';

function small(s, table, mark) {
  if (s === '∘') return '°';
  const signs = [...s];
  if (signs.length && signs.every((c) => c === '′')) return s;
  if (signs.length && signs.every((c) => table.has(c))) return signs.map((c) => table.get(c)).join('');
  return signs.length === 1 ? mark + s : `${mark}(${s})`;
}

function tight(node) {
  const s = plain(node);
  return /^(?:[\p{L}\p{N}_.√′]+|\((?:[^()]|\([^()]*\))*\)|.)$/u.test(s) ? s : `(${s})`;
}

function plainTable(attrs, rows) {
  const between = attrs.class === 'math-aligned' ? ' ' : ', ';
  const cell = (d) => plain(['mrow', {}, d[2]]);
  return rows.map((r) => r[2].map(cell).filter(Boolean).join(between)).join('; ');
}

function plain([tag, attrs, inside]) {
  switch (tag) {
    case 'mi':
    case 'mn':
      return inside;
    case 'mtext':
      return inside.replaceAll('\u00a0', ' ');
    case 'mo':
      return inside === APPLY ? '' : inside;
    case 'mspace':
      return attrs.width[0] === '-' ? '' : ' ';
    case 'mfrac':
      return attrs.linethickness ? `${plain(inside[0])} over ${plain(inside[1])}` : `${tight(inside[0])}/${tight(inside[1])}`;
    case 'msqrt':
      return `√${tight(inside[0])}`;
    case 'mroot':
      return `${small(plain(inside[1]), UP, '^')}√${tight(inside[0])}`;
    case 'msup':
    case 'mover':
      return plain(inside[0]) + (attrs.accent ? '' : small(plain(inside[1]), UP, '^'));
    case 'msub':
    case 'munder':
    case 'msubsup':
    case 'munderover':
      if (tag === 'munder' && inside[1][0] === 'mo') return plain(inside[0]);
      return plain(inside[0]) + small(plain(inside[1]), DOWN, '_') + (inside[2] ? small(plain(inside[2]), UP, '^') : '');
    case 'mtable':
      return plainTable(attrs, inside);
    default:
  }
  let out = '';
  inside.forEach((k, i) => {
    const s = plain(k);
    if (!i && k[0] === 'mo' && ['=', '<', '>', '≤', '≥'].includes(s)) out = `${s} `;
    else if (i && isMo(k, SPACED) && k[1].form !== 'prefix') out = `${out.replace(/ +$/, '')} ${s} `;
    else if (k[0] === 'mo' && (s === ',' || s === ';')) out += `${s} `;
    else if (k[0] === 'mi' && k[1].class === 'fn' && /[\p{L}\p{N}]$/u.test(out)) out += ` ${s}`;
    else out += s;
  });
  return out.replace(/ +/g, ' ');
}

/** The formula in plain text: `x² + 1/2`. */
export const toPlain = (text) => plain(parseTex(text)).replace(/^ +| +$/g, '');

/** `$`...`$` in a text, or a piece of inline code (which comes first where both could start). */
export const INLINE_MATH = /\$`([^`\n]+)`\$|`[^`\n]+`/g;

/** Every formula in a text. */
export const mathIn = (text) => [...text.matchAll(INLINE_MATH)].flatMap((m) => (m[1] === undefined ? [] : [m[1]]));

/** Why the math in a text can't be shown, or null. The same words in Python and JavaScript. */
export function mathProblem(text) {
  for (const tex of mathIn(text)) {
    try {
      parseTex(tex);
    } catch (err) {
      onlyThese(err, MathSyntaxError, MathLimitError);
      return `has a formula that can't be shown: ${err.message}`;
    }
  }
  return null;
}

/** A text with its formulas in plain characters. */
export const plainText = (text) =>
  text.replace(INLINE_MATH, (all, tex) => {
    if (tex === undefined) return all;
    try {
      return toPlain(tex);
    } catch (err) {
      onlyThese(err, MathSyntaxError, MathLimitError);
      return tex;
    }
  });
