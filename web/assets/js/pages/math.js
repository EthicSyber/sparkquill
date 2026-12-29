/**
 * Math page (math.html, math.html#solve(2x + 3 = 11)).
 *
 * One line goes in, core/math/tools.js works it out: the exact answer, the decimal,
 * the steps, a table and a graph. Everything happens in the browser.
 */
import '../core/math/kit.js';
import { boot } from '../ui/shell.js';
import { $, formula, h, mount } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { nextTask, whenIdle } from '../ui/idle.js';
import { mathPad, showReading } from '../ui/mathpad.js';
import { MathError } from '../core/errors.js';
import { TOOLS } from '../core/math/catalog.js';
import { graphOf } from '../core/math/plot.js';
import { LISTS, NAMES, asSaid, run } from '../core/math/tools.js';

const MAX_RESULTS = 30;
const MAX_LINE = 500;

function table({ head, rows }) {
  return h(
    'div',
    { class: 'table-wrap', tabindex: '0', role: 'group', 'aria-label': 'Table' },
    h(
      'table',
      { class: 'math-table' },
      h('thead', {}, h('tr', {}, head.map((c) => h('th', { scope: 'col' }, c)))), // prettier-ignore
      h('tbody', {}, rows.map((row) => h('tr', {}, row.map((c) => h('td', {}, c))))), // prettier-ignore
    ),
  );
}

function graphButton(text, box) {
  const lines = graphOf(text);
  if (!lines) return null;
  const button = h('button', { type: 'button', class: 'btn btn--ghost btn--small' }, 'Draw the graph');
  button.addEventListener('click', async () => {
    try {
      const { graphView } = await import('../ui/graph.js');
      mount(box, graphView(lines));
      button.remove();
    } catch (err) {
      toastError(err);
    }
  });
  return button;
}

function copyButton(label, text) {
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(text());
      toast('Copied.', 'success', { timeout: 2000 });
    } catch {
      toast('This browser refused to copy.', 'error');
    }
  };
  return h('button', { type: 'button', class: 'btn btn--ghost btn--small', onclick: copy }, label);
}

const address = (text) => `#${encodeURIComponent(text)}`;

/** One answer, with how to get there. */
function resultCard(text, result) {
  const box = h('div', { class: 'graph-box' });
  const steps = result.steps ?? [];
  return h(
    'article',
    { class: 'math-result panel' },
    h('div', { class: 'math-result__typed', tabindex: '0', role: 'group', 'aria-label': 'Question' }, formula(result.typed)),
    h('div', { class: 'math-result__answer', tabindex: '0', role: 'group', 'aria-label': 'Answer' }, formula(result.tex, { isBlock: true })),
    result.decimal ? h('p', { class: 'math-result__decimal' }, '≈ ', result.decimal) : null,
    result.note ? h('p', { class: 'math-result__note' }, result.note) : null,
    steps.length
      ? h(
          'details',
          { class: 'math-result__steps', open: true },
          h('summary', {}, steps.length === 1 ? 'The step' : `The ${steps.length} steps`),
          h('ol', {}, steps.map((s) => h('li', {}, s.say, s.tex ? h('div', { class: 'math-result__step' }, formula(s.tex)) : null))), // prettier-ignore
        )
      : null,
    result.table ? table(result.table) : null,
    box,
    h(
      'div',
      { class: 'actions' },
      graphButton(text, box),
      copyButton('Copy the answer', () => result.text),
      copyButton('Copy a link', () => new URL(address(text), window.location.href).href),
    ),
  );
}

boot(async () => {
  const results = h('div', { class: 'math-results', role: 'log', 'aria-label': 'Answers' });
  const reading = h('p', { class: 'math-read' });
  const problem = h('div', { role: 'alert' });
  const input = h('input', {
    id: 'math-line',
    class: 'math-line',
    type: 'text',
    maxlength: String(MAX_LINE),
    autocomplete: 'off',
    autocapitalize: 'off',
    autocorrect: 'off',
    spellcheck: 'false',
    placeholder: '2x + 3 = 11',
  });

  function work(text) {
    mount(problem);
    if (!text.trim()) return;
    try {
      const card = resultCard(text, run(text));
      results.prepend(card);
      while (results.children.length > MAX_RESULTS) results.lastChild.remove();
      window.history.replaceState(null, '', address(text));
    } catch (err) {
      if (!(err instanceof MathError)) throw err;
      mount(problem, h('p', { class: 'math-note' }, err.message, err.hint ? ` ${err.hint}` : ''));
    }
  }
  const fill = (text) => {
    input.value = text;
    showReading(reading, asSaid(text), NAMES, { lists: LISTS });
  };

  input.addEventListener('input', () => {
    mount(problem);
    showReading(reading, asSaid(input.value), NAMES, { lists: LISTS });
  });
  const form = h(
    'form',
    { class: 'math-form panel', novalidate: true, autocomplete: 'off' },
    h('label', { class: 'field__label', for: 'math-line' }, 'Type an expression, an equation or a tool'),
    h('div', { class: 'math-form__row' }, input, h('button', { class: 'btn btn--primary', type: 'submit' }, 'Work it out')),
    mathPad(input),
    reading,
    problem,
  );
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    work(input.value);
  });

  const toolItem = (t) =>
    h(
      'li',
      {},
      h('p', {}, h('code', {}, t.call), ' ', t.about),
      h(
        'button',
        {
          type: 'button',
          class: 'chip',
          onclick: () => {
            fill(t.example);
            work(t.example);
            form.scrollIntoView({ block: 'start' });
            input.focus({ preventScroll: true });
          },
        },
        t.example,
      ),
    );

  // A folded topic gets its tools when it opens, or in a quiet moment, because the browser's search finds text in it too.
  const later = [];
  function topicBox(topic) {
    const list = h('ul', { class: 'math-topic__list' });
    const show = () => {
      if (!list.childElementCount) mount(list, TOOLS.filter((t) => t.topic === topic).map(toolItem));
    };
    later.push(show);
    return h('details', { class: 'math-topic panel', open: topic === 'Algebra', ontoggle: show }, h('summary', { onclick: show }, topic), list);
  }

  const topics = [...new Set(TOOLS.map((t) => t.topic))];
  const tools = h(
    'section',
    { class: 'math-tools' },
    h('h2', { class: 'section-title' }, `All ${TOOLS.length} tools`),
    h('p', { class: 'muted' }, 'Press an example to try it. Without a tool, an equation is solved and anything else is simplified.'),
    topics.map(topicBox),
  );

  const stage = $('#stage');
  mount(stage, form, results);
  const open = () => {
    let text = window.location.hash.slice(1);
    try {
      text = decodeURIComponent(text);
    } catch {
      // A link that was cut off: use it as it is.
    }
    if (!text || text === 'main') return;
    fill(text.slice(0, MAX_LINE));
    work(input.value);
  };
  window.addEventListener('hashchange', open);
  await nextTask();
  open();
  stage.append(tools); // after the answer, which would push them down
  whenIdle(later);
});
