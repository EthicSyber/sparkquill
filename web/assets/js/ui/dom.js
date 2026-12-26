/**
 * Tiny DOM helpers. SparkQuill never assigns untrusted text to innerHTML:
 * every string goes through textContent, so deck content cannot inject markup.
 */
import { MathError, RenderError } from '../core/errors.js';
import { mathKit } from '../core/mathkit.js';

/**
 * Create an element.
 *   h('button', { class: 'btn', onclick: fn, 'aria-label': 'Go' }, 'Go')
 * Children may be strings, numbers, nodes, arrays, or null/false (skipped).
 */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key === 'class') el.className = Array.isArray(value) ? value.filter(Boolean).join(' ') : value;
    else if (key === 'text') el.textContent = String(value);
    else if (key === 'dataset') Object.assign(el.dataset, value);
    // CSP forbids inline style attributes; set styles through the CSSOM instead.
    else if (key === 'style') {
      if (typeof value !== 'object') throw new RenderError('style must be an object, e.g. { width: "50%" }.');
      for (const [prop, v] of Object.entries(value)) el.style.setProperty(prop, String(v));
    } else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2), value);
    else if (key === 'html') throw new RenderError('Refusing to set raw HTML.');
    else if (value === true) el.setAttribute(key, '');
    else el.setAttribute(key, String(value));
  }
  append(el, children);
  return el;
}

function append(el, children) {
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    if (Array.isArray(child)) append(el, child);
    else if (child instanceof Node) el.appendChild(child);
    else el.appendChild(document.createTextNode(String(child)));
  }
}

/** Replace all children of `el`. */
export function mount(el, ...children) {
  el.replaceChildren();
  append(el, children);
  return el;
}

/** querySelector that throws a RenderError instead of returning null. */
export function $(selector, root = document) {
  const el = root.querySelector(selector);
  if (!el) throw new RenderError(`Page element ${selector} is missing.`);
  return el;
}

const MATHML = 'http://www.w3.org/1998/Math/MathML';

/** A node from core/math/tex.js as an element. */
function mathElement([tag, attrs, inside]) {
  const el = document.createElementNS(MATHML, tag);
  for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, value);
  append(el, typeof inside === 'string' ? [inside] : inside.map(mathElement));
  return el;
}

/** A formula in the LaTeX that core/math/tex.js knows. One that can't be read, or a page without the math core, shows it as code. */
export function formula(tex, { isBlock = false } = {}) {
  try {
    const node = mathKit()?.parseTex(tex);
    if (node) return mathElement(['math', isBlock ? { display: 'block' } : {}, [node]]);
  } catch (err) {
    if (!(err instanceof MathError)) throw err;
  }
  return h('code', {}, tex);
}

/** What someone typed as math, such as `x^2/3`, as a formula. */
export function typedMath(text) {
  try {
    return formula(mathKit().toTex(mathKit().parse(text)));
  } catch (err) {
    if (!(err instanceof MathError)) throw err;
    return h('code', {}, text);
  }
}

const FORMULA = /^\$`([^`]+)`\$$/;

/** One line of text with its $`formulas`$ drawn: strings and elements, for h(). */
export const mathLine = (text) =>
  String(text)
    .split(/(\$`[^`\n]+`\$|`[^`\n]+`)/)
    .map((part) => (FORMULA.test(part) ? formula(FORMULA.exec(part)[1]) : part));

/** The same line for places that hold only text, such as a list to pick from. */
export const mathWords = (text) => mathKit()?.plainText(text) ?? text;

/**
 * Render question text: blank lines become paragraphs, single newlines become
 * line breaks, `backticks` become inline code and $`backticks between dollars`$
 * become math. A formula with a paragraph to itself is larger.
 */
export function richText(text, className = 'rich') {
  const wrap = h('div', { class: className });
  for (const para of String(text ?? '').split(/\n\s*\n/)) {
    const alone = FORMULA.exec(para.trim());
    if (alone) {
      wrap.appendChild(h('p', { class: 'math-block', tabindex: '0', role: 'group', 'aria-label': 'Formula' }, formula(alone[1], { isBlock: true })));
      continue;
    }
    const p = h('p');
    para.split('\n').forEach((line, i) => {
      if (i) p.appendChild(h('br'));
      mathLine(line).forEach((part) => {
        if (part instanceof Node) p.appendChild(part);
        else if (/^`[^`]+`$/.test(part)) p.appendChild(h('code', {}, part.slice(1, -1)));
        else if (part) p.appendChild(document.createTextNode(part));
      });
    });
    wrap.appendChild(p);
  }
  return wrap;
}

/** A labelled monospace exhibit block (device output, tables). */
export function exhibit(code, label = 'EXHIBIT') {
  return h(
    'figure',
    { class: 'exhibit' },
    h('figcaption', { class: 'exhibit__label' }, label),
    h('pre', { tabindex: '0', 'aria-label': `${label.toLowerCase()} output` }, h('code', {}, code)),
  );
}

/** Read a query-string parameter. */
export function param(name) {
  return new URLSearchParams(window.location.search).get(name);
}

/** Download text as a file without a server. */
export function download(filename, text, type = 'application/json') {
  const url = URL.createObjectURL(new Blob([text], { type }));
  const a = h('a', { href: url, download: filename, hidden: true });
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const DIFFICULTY_LABEL = Object.freeze({
  entry: 'Entry',
  intermediate: 'Intermediate',
  advanced: 'Advanced',
  expert: 'Expert',
});
