/**
 * SQL console page (sql.html, sql.html#<exercise id>).
 *
 * Runs real SQLite (sql.js, vendored in assets/vendor/sql.js/ and loaded by a
 * classic <script> before this module) on the shop sample database. The console
 * keeps one database for the session, so CREATE, INSERT and UPDATE stick until
 * "Reset database". Checking an answer uses fresh copies (see core/sqlcheck.js).
 * Every value is shown with textContent; nothing from a query becomes markup.
 */
import { boot } from '../ui/shell.js';
import { h, mount, $ } from '../ui/dom.js';
import { showFault, toast, toastError } from '../ui/fault.js';
import { toastUnlocked } from '../ui/achievements.js';
import { fetchJson } from '../core/decks.js';
import { SqlConsoleError, wrapError } from '../core/errors.js';
import { Keys } from '../core/storage.js';
import { MAX_SQL, checkAnswer, describeSchema, freshDatabase, runSql, validateExercises } from '../core/sqlcheck.js';

const BASE = 'assets/sql/';
const ENGINE = 'assets/vendor/sql.js/';
const MAX_ROWS = 200;
const FREE = 'free';
const STARTER = '-- Write SQL here. Ctrl+Enter (Cmd+Enter on a Mac) runs it.\nSELECT name, price FROM products ORDER BY price DESC LIMIT 5;\n';

async function fetchText(url) {
  let response;
  try {
    response = await fetch(url, { cache: 'no-cache' });
  } catch (err) {
    throw wrapError(err, SqlConsoleError, `Could not reach ${url}.`);
  }
  if (!response.ok) throw new SqlConsoleError(`Server answered ${response.status} for ${url}.`);
  return response.text();
}

async function startEngine() {
  const init = globalThis.initSqlJs;
  if (typeof init !== 'function') {
    throw new SqlConsoleError('The SQLite engine did not load.', [], {
      hint: 'Reload the page. An ad or script blocker may have stopped assets/vendor/sql.js/sql-wasm.js.',
    });
  }
  try {
    return await init({ locateFile: (file) => `${ENGINE}${file}` });
  } catch (err) {
    throw wrapError(err, SqlConsoleError, 'SQLite could not start. This browser may not support WebAssembly.');
  }
}

function loadState(store) {
  const raw = store.get(Keys.sqlConsole, {});
  const solved = Array.isArray(raw && raw.solved) ? raw.solved.filter((x) => typeof x === 'string') : [];
  const drafts = raw && typeof raw.drafts === 'object' && raw.drafts && !Array.isArray(raw.drafts) ? raw.drafts : {};
  return { solved: new Set(solved), drafts };
}

/** One result set as a table (at most MAX_ROWS rows). */
function resultTable({ columns, values }) {
  const shown = values.slice(0, MAX_ROWS);
  const cell = (v) => {
    if (v === null) return h('td', { class: 'sqlc__null' }, 'NULL');
    if (v instanceof Uint8Array) return h('td', { class: 'sqlc__null' }, `<blob ${v.length} bytes>`);
    return h('td', { class: typeof v === 'number' ? 'sqlc__num' : null }, String(v));
  };
  return h(
    'div',
    { class: 'sqlc__result' },
    h(
      'div',
      { class: 'table-wrap' },
      h(
        'table',
        { class: 'sqlc__table' },
        h(
          'thead',
          {},
          h(
            'tr',
            {},
            columns.map((c) => h('th', { scope: 'col' }, c)),
          ),
        ),
        h(
          'tbody',
          {},
          shown.map((row) => h('tr', {}, row.map(cell))),
        ),
      ),
    ),
    h(
      'p',
      { class: 'sqlc__count muted' },
      `(${values.length} row${values.length === 1 ? '' : 's'})${values.length > MAX_ROWS ? `, showing the first ${MAX_ROWS}` : ''}`,
    ),
  );
}

boot(async ({ store }) => {
  const stage = $('#stage');
  let SQL;
  let shopSql;
  let data;
  try {
    [SQL, shopSql, data] = await Promise.all([startEngine(), fetchText(`${BASE}shop.sql`), fetchJson(`${BASE}exercises.json`).then(validateExercises)]);
  } catch (err) {
    showFault(err, { container: stage, title: 'SQL console offline', retry: () => window.location.reload(), home: false });
    return;
  }
  const exercises = data.exercises;
  const byId = new Map(exercises.map((e) => [e.id, e]));
  const state = loadState(store);
  let db = freshDatabase(SQL, shopSql);
  let current = byId.has(location.hash.slice(1)) ? location.hash.slice(1) : FREE;

  const save = () => {
    try {
      store.set(Keys.sqlConsole, { solved: [...state.solved], drafts: state.drafts });
    } catch (err) {
      toastError(err);
    }
  };

  /* ------------------------------------------------------------ elements */
  const editor = h('textarea', {
    class: 'code__editor sqlc__editor',
    id: 'sql-input',
    spellcheck: 'false',
    autocomplete: 'off',
    autocapitalize: 'off',
    'aria-label': 'SQL',
    maxlength: String(MAX_SQL),
    rows: '8',
  });
  const output = h('div', { class: 'sqlc__out', 'aria-live': 'polite' });
  const exercisePanel = h('section', { class: 'panel sqlc__task', 'aria-labelledby': 'task-title' });
  const list = h('ol', { class: 'sqlc__list' });
  const progress = h('p', { class: 'muted sqlc__progress' });
  const schemaBody = h('div', { class: 'sqlc__schema' });
  const checkBtn = h('button', { class: 'btn btn--primary', type: 'button', onclick: check }, 'Check answer');

  function storeDraft() {
    if (current === FREE) return;
    const text = editor.value;
    if (text.trim()) state.drafts[current] = text.slice(0, MAX_SQL);
    else delete state.drafts[current];
  }

  function renderList() {
    progress.textContent = `${state.solved.size} of ${exercises.length} solved`;
    const item = (id, title, topic) =>
      h(
        'li',
        { class: ['sqlc__item', id === current && 'is-current', state.solved.has(id) && 'is-solved'] },
        h(
          'a',
          {
            href: id === FREE ? '#' : `#${id}`,
            'aria-current': id === current ? 'true' : null,
            onclick: (e) => {
              e.preventDefault();
              select(id);
            },
          },
          h('span', { class: 'sqlc__mark', 'aria-hidden': 'true' }, id === FREE ? '›' : state.solved.has(id) ? '✓' : '○'),
          h('span', { class: 'sqlc__name' }, title),
          topic ? h('span', { class: 'sqlc__topic' }, topic) : null,
          state.solved.has(id) ? h('span', { class: 'visually-hidden' }, ' (solved)') : null,
        ),
      );
    mount(
      list,
      item(FREE, 'Free play', ''),
      exercises.map((e) => item(e.id, e.title, e.topic)),
    );
  }

  function renderTask() {
    if (current === FREE) {
      mount(
        exercisePanel,
        h('p', { class: 'lesson__eyebrow' }, 'FREE PLAY'),
        h('h2', { id: 'task-title', class: 'panel__title' }, 'Explore the shop database'),
        h(
          'p',
          {},
          'Run any SQL you like: SELECT, CREATE TABLE, INSERT, UPDATE, DELETE. Your changes stay until you reset the database or leave the page. Nothing is sent anywhere.',
        ),
        h('p', { class: 'muted' }, 'Pick an exercise on the left to have your answer checked.'),
      );
      checkBtn.hidden = true;
      return;
    }
    const ex = byId.get(current);
    const index = exercises.indexOf(ex);
    mount(
      exercisePanel,
      h('p', { class: 'lesson__eyebrow' }, `EXERCISE ${index + 1} OF ${exercises.length} · ${ex.topic.toUpperCase()}`),
      h('h2', { id: 'task-title', class: 'panel__title' }, ex.title, state.solved.has(ex.id) ? h('span', { class: 'tag sqlc__solved' }, 'solved') : null),
      h('p', { class: 'sqlc__prompt' }, ex.prompt),
      h('p', { class: 'muted' }, ex.ordered ? 'Row order counts for this one.' : "Any row order is fine. Column names don't matter, only the values."),
      h('details', { class: 'reveal' }, h('summary', {}, 'Hint'), h('div', { class: 'reveal__body' }, h('p', {}, ex.hint))),
      h(
        'details',
        { class: 'reveal reveal--solution' },
        h('summary', {}, 'Show a solution'),
        h(
          'div',
          { class: 'reveal__body' },
          h('pre', { class: 'sqlc__solution' }, h('code', {}, ex.solution)),
          h('p', { class: 'muted' }, 'Other queries that return the same rows are just as right.'),
        ),
      ),
      ex.reference ? h('p', {}, h('a', { href: `academy/sql-reference/${ex.reference}.html` }, 'Read about this in the SQL reference →')) : null,
    );
    checkBtn.hidden = false;
  }

  function select(id) {
    storeDraft();
    save();
    current = id;
    history.replaceState(null, '', id === FREE ? location.pathname + location.search : `#${id}`);
    editor.value = id === FREE ? state.drafts[FREE] || STARTER : state.drafts[id] || '';
    editor.placeholder = id === FREE ? '' : 'SELECT …';
    mount(output);
    renderList();
    renderTask();
  }

  function showRun(run) {
    if (run.error) {
      mount(output, h('div', { class: 'sqlc__error', role: 'alert' }, h('strong', {}, 'Error: '), run.error));
      return;
    }
    const tables = run.results.map(resultTable);
    const note = run.results.length === 0 ? h('p', { class: 'muted' }, `Done. ${run.changes} row${run.changes === 1 ? '' : 's'} changed.`) : null;
    mount(output, tables, note, h('p', { class: 'sqlc__time muted' }, `${run.ms} ms`));
  }

  function run() {
    storeDraft();
    save();
    showRun(runSql(db, editor.value));
    renderSchema();
  }

  function check() {
    if (current === FREE) return;
    storeDraft();
    const ex = byId.get(current);
    let verdict;
    try {
      verdict = checkAnswer(SQL, shopSql, ex, editor.value);
    } catch (err) {
      toastError(err);
      return;
    }
    const wasSolved = state.solved.has(ex.id);
    if (verdict.ok) state.solved.add(ex.id);
    save();
    const parts = [
      h(
        'p',
        { class: `verdict ${verdict.ok ? 'verdict--ok' : 'verdict--fail'}` },
        h('strong', {}, verdict.ok ? 'ACCESS GRANTED' : 'NOT YET'),
        ' ',
        verdict.ok ? 'Your query returns exactly the right rows.' : verdict.reason,
      ),
    ];
    if (verdict.actual) parts.push(h('p', { class: 'sqlc__label muted' }, 'Your result'), resultTable(verdict.actual));
    if (!verdict.ok && !verdict.error) {
      parts.push(
        h(
          'details',
          { class: 'reveal reveal--answer' },
          h('summary', {}, 'Show the expected rows'),
          h('div', { class: 'reveal__body' }, resultTable(verdict.expected)),
        ),
      );
    }
    const next = exercises[exercises.indexOf(ex) + 1];
    if (verdict.ok && next) parts.push(h('p', {}, h('button', { class: 'btn', type: 'button', onclick: () => select(next.id) }, `Next: ${next.title} →`)));
    mount(output, parts);
    if (verdict.ok && !wasSolved) {
      toastUnlocked(store);
      toast(state.solved.size === exercises.length ? 'Every SQL exercise solved. Nice work.' : `Solved: ${ex.title}`, 'success');
    }
    renderList();
    renderTask();
  }

  function reset() {
    db.close();
    db = freshDatabase(SQL, shopSql);
    mount(output, h('p', { class: 'muted' }, 'The database is back to the original shop data.'));
    renderSchema();
  }

  function renderSchema() {
    const tables = describeSchema(db);
    mount(
      schemaBody,
      tables.map((t) =>
        h(
          'div',
          { class: 'sqlc__tablecard' },
          h(
            'p',
            { class: 'sqlc__tablename' },
            h(
              'button',
              {
                class: 'linkish',
                type: 'button',
                title: `Put SELECT * FROM ${t.name} in the editor`,
                onclick: () => {
                  editor.value = `SELECT * FROM ${t.name};`;
                  editor.focus();
                },
              },
              t.name,
            ),
            h('span', { class: 'muted' }, ` ${t.type === 'view' ? 'view' : 'table'} · ${t.rows} rows`),
          ),
          h(
            'ul',
            { class: 'sqlc__cols' },
            t.columns.map((c) =>
              h(
                'li',
                {},
                h('span', { class: 'sqlc__col' }, c.name),
                ' ',
                h('span', { class: 'muted' }, [c.type || 'ANY', c.pk ? 'PK' : '', c.notnull ? 'NOT NULL' : ''].filter(Boolean).join(' ')),
              ),
            ),
          ),
        ),
      ),
    );
  }

  editor.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      e.preventDefault();
      if (e.shiftKey && current !== FREE) check();
      else run();
    }
  });
  editor.addEventListener('change', () => {
    storeDraft();
    save();
  });
  window.addEventListener('hashchange', () => {
    const id = location.hash.slice(1);
    if (id !== current && (byId.has(id) || id === '')) select(byId.has(id) ? id : FREE);
  });
  window.addEventListener('pagehide', () => {
    storeDraft();
    save();
  });

  mount(
    stage,
    h(
      'div',
      { class: 'sqlc' },
      h('nav', { class: 'panel sqlc__side', 'aria-label': 'SQL exercises' }, h('p', { class: 'lesson__eyebrow' }, 'EXERCISES'), progress, list),
      h(
        'div',
        { class: 'sqlc__work' },
        exercisePanel,
        h(
          'section',
          { class: 'panel sqlc__console', 'aria-label': 'SQL editor' },
          h('div', { class: 'terminal__bar sqlc__bar' }, h('span', { class: 'terminal__shell' }, 'sqlite> shop.db')),
          editor,
          h(
            'div',
            { class: 'actions sqlc__actions' },
            h('button', { class: 'btn', type: 'button', onclick: run }, 'Run'),
            checkBtn,
            h('button', { class: 'btn btn--ghost', type: 'button', onclick: reset }, 'Reset database'),
            h('span', { class: 'kbd-hint muted' }, 'Ctrl+Enter runs · Ctrl+Shift+Enter checks'),
          ),
          output,
        ),
        h(
          'details',
          { class: 'panel sqlc__schemabox', open: true },
          h('summary', {}, 'Tables in the database'),
          h(
            'p',
            { class: 'muted' },
            'Click a table name to look inside it. ',
            h('a', { href: 'academy/sql-reference/sample-database.html' }, 'About the sample database'),
          ),
          schemaBody,
        ),
      ),
    ),
  );
  select(current);
  renderSchema();
});
