/** Form fields shared by the deck builder and the lab builder. */
import { h } from './dom.js';

/** A label around an input, with a hint under it. */
export function field(label, input, hint) {
  return h('label', { class: 'field' }, h('span', { class: 'field__label' }, label), input, hint ? h('span', { class: 'field__hint' }, hint) : null);
}

/** An input or textarea that keeps `obj[key]` up to date and calls `changed` after every edit. */
export function bindText(obj, key, attrs = {}, tag = 'input', changed = () => {}) {
  const el = h(tag, { ...attrs, ...(tag === 'input' ? { type: 'text', value: obj[key] ?? '' } : {}) });
  if (tag === 'textarea') el.value = obj[key] ?? '';
  el.addEventListener('input', () => {
    obj[key] = el.value;
    changed();
  });
  return el;
}

/** A select that keeps `obj[key]` up to date. `options` are [value, label] pairs. */
export function bindSelect(obj, key, options, changed = () => {}) {
  const el = h(
    'select',
    {},
    options.map(([value, label]) => h('option', { value, selected: value === obj[key] }, label)),
  );
  el.addEventListener('change', () => {
    obj[key] = el.value;
    changed();
  });
  return el;
}

/** Validation problems as a list. `strip` is the part of each path the reader already knows. */
export function issueList(issues, strip = '', fallback = '') {
  if (!issues.length) return null;
  const name = (path) => (path.startsWith(strip) ? path.slice(strip.length).replace(/^\./, '') : path) || fallback;
  return h(
    'div',
    { role: 'alert' },
    h(
      'ul',
      { class: 'issues' },
      issues.map((i) => h('li', {}, name(i.path) ? h('code', {}, name(i.path)) : null, ` ${i.message}`)),
    ),
  );
}
