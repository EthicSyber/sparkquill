/** Typing math: a row of buttons for signs that keyboards hide, and a line that shows how the text is read. */
import { MathError } from '../core/errors.js';
import { mathKit } from '../core/mathkit.js';
import { formula, h, mount } from './dom.js';

/** What a button says, what a screen reader says, what it types, and how far back the cursor goes. */
const SIGNS = [
  ['^', 'Power', '^', 0],
  ['√', 'Square root', 'sqrt()', 1],
  ['( )', 'Parentheses', '()', 1],
  ['⁄', 'Fraction', '/', 0],
  ['π', 'Pi', 'pi', 0],
  ['°', 'Degrees', '°', 0],
  ['≤', 'Less than or equal to', '<=', 0],
  ['≥', 'Greater than or equal to', '>=', 0],
  ['or', 'Or', ' or ', 0],
];

/** Buttons that type into `input`. */
export function mathPad(input) {
  return h(
    'div',
    { class: 'mathpad', role: 'group', 'aria-label': 'Math signs' },
    SIGNS.map(([face, label, text, back]) =>
      h(
        'button',
        {
          type: 'button',
          class: 'mathpad__key',
          'aria-label': label,
          title: label,
          onclick: () => {
            if (input.disabled) return;
            input.focus();
            input.setRangeText(text, input.selectionStart, input.selectionEnd, 'end');
            const at = input.selectionEnd - back;
            input.setSelectionRange(at, at);
            input.dispatchEvent(new Event('input', { bubbles: true }));
          },
        },
        face,
      ),
    ),
  );
}

/** Show in `box` how `text` is read. Half-typed math says nothing. `names` are tools it may use, `options` go to `parse`. */
export function showReading(box, text, names, options) {
  try {
    if (text.trim()) return mount(box, h('span', { class: 'math-read__label' }, 'Read as '), formula(mathKit().toTex(mathKit().parse(text, names, options))));
  } catch (err) {
    if (!(err instanceof MathError)) throw err;
  }
  return mount(box);
}
