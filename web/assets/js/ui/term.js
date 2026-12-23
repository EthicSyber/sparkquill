/**
 * The simulated terminal: a screen and an input line that drive a LabSession.
 * The Terminal Lab page and the lab builder share it. Text only ever goes in through textContent.
 */
import { h } from './dom.js';
import { SHELL_LABEL } from './labgrid.js';
import { CODE_SHELLS } from '../core/lab.js';
import { MAX_INPUT } from '../core/matching.js';

const MAX_LINES = 400;
const MAX_TYPED = 100;

/**
 * @param {object} options
 * @param {() => import('../core/lab.js').LabSession} options.session  The session in use (it may be replaced).
 * @param {(line: string) => void} options.onLine  Runs a finished line (or block, with line breaks). It is already on the screen; print the answer with `out`.
 * @param {string} options.id  Id of the input.
 * @param {string} [options.describedBy]  Id of the element that explains the keys.
 */
export function createTerm({ session, onLine, id, describedBy }) {
  const { lab } = session();
  const completes = !CODE_SHELLS.includes(lab.shell);
  const screen = h('div', { class: 'term__screen', role: 'log', 'aria-label': 'Terminal output', 'aria-live': 'polite' });
  const promptEl = h('span', { class: 'term__prompt' }, session().prompt);
  const input = h('input', {
    class: 'term__input',
    id,
    type: 'text',
    autocomplete: 'off',
    autocapitalize: 'off',
    autocorrect: 'off',
    spellcheck: 'false',
    maxlength: String(MAX_INPUT),
    'aria-label': `Type a ${SHELL_LABEL[lab.shell]} command`,
    'aria-describedby': describedBy,
  });
  const el = h(
    'div',
    { class: ['term', `term--${lab.shell}`] },
    h(
      'div',
      { class: 'terminal__bar', 'aria-hidden': 'true' },
      h('span', { class: 'terminal__dots' }),
      h('span', { class: 'terminal__lang' }, `${SHELL_LABEL[lab.shell]} · ${lab.host || 'sparkbox'} · simulated`),
    ),
    screen,
    h('form', { class: 'term__line', autocomplete: 'off' }, h('label', { for: id, class: 'term__label' }, promptEl), input),
  );

  function print(node) {
    screen.appendChild(node);
    while (screen.childNodes.length > MAX_LINES) screen.firstChild.remove();
    screen.scrollTop = screen.scrollHeight;
  }
  const out = (text, cls = '') => {
    if (text) print(h('pre', { class: ['term__out', cls] }, text));
  };
  const banner = (text, cls) => print(h('p', { class: ['term__banner', cls] }, text));
  const echo = (line) => print(h('p', { class: 'term__echo' }, h('span', { class: 'term__prompt' }, session().prompt), line));
  const clear = () => screen.replaceChildren();
  const refresh = () => {
    promptEl.textContent = session().prompt;
  };

  let waiting = []; // lines of an unfinished block: the shell asked for more
  const stopWaiting = () => {
    waiting = [];
    input.value = '';
    refresh();
  };

  /** One line was entered. Runs it, or shows the continuation prompt when the code isn't finished. */
  function enter(line) {
    print(h('p', { class: 'term__echo' }, h('span', { class: 'term__prompt' }, promptEl.textContent), line));
    waiting.push(line);
    const text = waiting.join('\n');
    if (session().needsMore(text)) {
      promptEl.textContent = session().continuation;
      const indent = /^[ \t]*/.exec(line)[0];
      if (!completes) input.value = /[:{([][ \t]*$/.test(line) ? `${indent}    ` : indent;
      return;
    }
    waiting = [];
    onLine(text);
  }

  let typed = [];
  let cursor = 0;
  let leaving = false; // Escape was pressed: the next Tab moves the focus as usual

  /** Tab: finish the word being typed, or list the ways to go on. */
  function completeInput() {
    const { line, choices } = session().complete(input.value);
    input.value = line;
    if (choices.length) {
      echo(line);
      out(choices.join('  '), 'is-note');
    }
  }

  el.querySelector('form').addEventListener('submit', (event) => {
    event.preventDefault();
    const line = input.value;
    input.value = '';
    if (line.trim()) typed = [...typed, line].slice(-MAX_TYPED);
    cursor = typed.length;
    enter(line);
  });
  input.addEventListener('paste', (event) => {
    const text = event.clipboardData?.getData('text/plain').replace(/\r\n?/g, '\n') || '';
    if (!text.trim().includes('\n')) return;
    event.preventDefault(); // an input would join the lines
    const lines = (input.value.slice(0, input.selectionStart) + text + input.value.slice(input.selectionEnd)).split('\n');
    input.value = '';
    for (const line of lines.slice(0, -1)) {
      input.value = '';
      enter(line);
    }
    input.value = lines[lines.length - 1];
  });
  input.addEventListener('keydown', (event) => {
    if (event.key === 'Tab') {
      const plain = !event.shiftKey && !event.ctrlKey && !event.altKey && !event.metaKey;
      if (plain && !leaving && completes && input.value) {
        completeInput();
        event.preventDefault();
      }
    }
    leaving = event.key === 'Escape';
    if (event.key === 'c' && event.ctrlKey && !event.shiftKey && !event.altKey && input.selectionStart === input.selectionEnd) {
      print(h('p', { class: 'term__echo' }, h('span', { class: 'term__prompt' }, promptEl.textContent), `${input.value}^C`));
      stopWaiting();
      event.preventDefault();
    }
    if (
      event.key === 'Backspace' &&
      waiting.length &&
      !completes &&
      /^ +$/.test(input.value.slice(0, input.selectionStart)) &&
      input.selectionStart === input.selectionEnd
    ) {
      const at = input.selectionStart; // one step to the left, not one space
      const back = at % 4 || 4;
      input.setRangeText('', at - back, at, 'end');
      event.preventDefault();
    } else if (event.key === 'ArrowUp' && typed.length) {
      cursor = Math.max(0, cursor - 1);
      input.value = typed[cursor];
      event.preventDefault();
    } else if (event.key === 'ArrowDown' && typed.length) {
      cursor = Math.min(typed.length, cursor + 1);
      input.value = typed[cursor] ?? '';
      event.preventDefault();
    } else if (event.key === 'l' && event.ctrlKey) {
      clear();
      event.preventDefault();
    }
  });
  screen.addEventListener('click', () => {
    if (!window.getSelection()?.toString()) input.focus();
  });

  return { el, input, screen, out, banner, clear, refresh, completes };
}

/** The line under a terminal that says which keys do what. */
export function keyHints(id, completes) {
  const kbd = (key) => h('kbd', {}, key);
  return h(
    'p',
    { class: 'kbd-hint', id },
    completes ? [kbd('Tab'), ' completes (', kbd('Esc'), ' then ', kbd('Tab'), ' leaves) · '] : null,
    kbd('↑'),
    kbd('↓'),
    ' history · ',
    kbd('Ctrl'),
    '+',
    kbd('L'),
    ' clear · ',
    kbd('Ctrl'),
    '+',
    kbd('C'),
    ' cancel · type ',
    h('code', {}, 'help'),
  );
}
