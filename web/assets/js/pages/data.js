/**
 * Data dashboard page (data.html, data.html#<practice file id>).
 *
 * Opens a data file from the visitor's computer or one of the practice files,
 * then filters, charts and lists its rows. The file is read in the page and never
 * sent anywhere. SQLite (sql.js) loads only when a database is opened.
 * Every value is shown with textContent; nothing from a file becomes markup.
 */
import { boot } from '../ui/shell.js';
import { h, mount, $, download } from '../ui/dom.js';
import { showFault, toast, toastError } from '../ui/fault.js';
import { toastUnlocked } from '../ui/achievements.js';
import { chart, MAX_BARS, slotKeeper } from '../ui/chart.js';
import { fetchJson } from '../core/decks.js';
import { DataFileError, wrapError } from '../core/errors.js';
import { Keys } from '../core/storage.js';
import { MAX_FILE, openFile, READ_AS } from '../core/data/open.js';
import { checkAnswer, validateSamples } from '../core/data/samples.js';
import {
  cellText,
  compileFilter,
  describeFilter,
  FILTER_OPS,
  filterRows,
  formatNumber,
  formatTime,
  groupRows,
  isAdditive,
  measureLabel,
  measureRows,
  MEASURES,
  needsValue,
  profileColumn,
  sortRows,
  suggestView,
  TIME_BINS,
  toCsv,
} from '../core/data/table.js';

const BASE = 'assets/data/';
const ENGINE = 'assets/vendor/sql.js/';
const PAGE = 50;
const CHART_ROWS = 200;
const LONG_CELL = 160;

let engine = null;
/** Load sql.js the first time a database is opened. */
function loadSqlite() {
  engine ??= new Promise((resolve, reject) => {
    const offline = (cause) =>
      reject(new DataFileError('The SQLite engine did not load.', { hint: 'Check your connection, reload the page and try again.', cause }));
    const script = h('script', { src: `${ENGINE}sql-wasm.js` });
    script.addEventListener('error', () => offline());
    script.addEventListener('load', () => globalThis.initSqlJs({ locateFile: (file) => `${ENGINE}${file}` }).then(resolve, offline));
    document.head.append(script);
  }).catch((err) => {
    engine = null;
    throw err;
  });
  return engine;
}

const plural = (n, word) => `${formatNumber(n)} ${word}${n === 1 ? '' : 's'}`;

function fileSize(bytes) {
  if (bytes < 1024) return `${bytes} bytes`;
  return bytes < 1048576 ? `${formatNumber(bytes / 1024, 0)} KB` : `${formatNumber(bytes / 1048576, 1)} MB`;
}

const option = (value, label, selected) => h('option', { value, selected: value === selected }, label);

boot(async ({ store }) => {
  const stage = $('#stage');
  const samplesBox = $('#samples');
  const input = $('#data-file');
  const drop = $('#drop');
  let samples = [];
  let source = null; // { bytes, name, sample } so "Read as" can open the same bytes again
  let file = null;
  let table = null;
  let view = null;
  let rows = [];
  let page = 0;
  let readAs = 'auto';
  let slots = slotKeeper();
  let opening = 0;

  const saved = store.get(Keys.dataDashboard, {});
  const solved = new Set(Array.isArray(saved && saved.solved) ? saved.solved.filter((x) => typeof x === 'string') : []);
  const keyOf = (sample, question) => `${sample.id}/${question.id}`;

  /* ----------------------------------------------------------- practice files */
  function renderSamples() {
    mount(
      samplesBox,
      samples.map((sample) => {
        const done = sample.questions.filter((q) => solved.has(keyOf(sample, q))).length;
        const current = source && source.sample === sample;
        return h(
          'li',
          {},
          h(
            'a',
            { class: ['dd-sample', current && 'is-current'], href: `#${sample.id}`, 'aria-current': current ? 'true' : null },
            h('span', { class: 'dd-sample__kind' }, sample.kind),
            h('span', { class: 'dd-sample__title' }, sample.title),
            h('span', { class: 'dd-sample__text' }, sample.description),
            h('span', { class: ['dd-sample__score', done === sample.questions.length && 'is-done'] }, `${done} of ${sample.questions.length} solved`),
          ),
        );
      }),
    );
  }

  /* ----------------------------------------------------------------- opening */
  async function open(next, { quiet = false } = {}) {
    const turn = (opening += 1);
    if (!quiet) mount(stage, h('p', { class: 'loading', role: 'status' }, `Opening ${next.name}…`));
    // Let the message paint before a large file keeps the page busy.
    await new Promise((resolve) => {
      setTimeout(resolve, 20);
    });
    try {
      const bytes = next.bytes ?? new Uint8Array(await next.blob.arrayBuffer());
      const opened = await openFile(bytes, next.name, { loadSqlite, readAs });
      if (turn !== opening) {
        opened.close?.();
        return;
      }
      const first = await opened.tables[0].load();
      file?.close?.();
      source = { ...next, bytes };
      file = opened;
      useTable(first, 0);
      renderSamples();
      renderFile();
      if (!quiet) $('#file-title').focus();
    } catch (err) {
      if (turn !== opening) return;
      if (quiet && file) {
        toastError(err);
        readAs = 'auto';
        renderFile();
        return;
      }
      closeFile();
      showFault(err, { container: stage, title: 'File not opened', home: false });
    }
  }

  function closeFile() {
    file?.close?.();
    [file, table, view, source] = [null, null, null, null];
    renderSamples();
  }

  async function openSample(sample) {
    readAs = 'auto';
    mount(stage, h('p', { class: 'loading', role: 'status' }, `Opening ${sample.file}…`));
    let blob;
    try {
      const response = await fetch(`${BASE}${sample.file}`, { cache: 'no-cache' });
      if (!response.ok) throw new DataFileError(`The server answered ${response.status} for ${sample.file}.`, { hint: 'Reload the page and try again.' });
      blob = await response.blob();
    } catch (err) {
      showFault(wrapError(err, DataFileError, `Could not load ${sample.file}.`, { hint: 'Check your connection and try again.' }), {
        container: stage,
        title: 'File not opened',
        home: false,
        retry: () => openSample(sample),
      });
      return;
    }
    await open({ blob, name: sample.file, sample });
  }

  function openOwn(blob) {
    if (!blob) return;
    if (blob.size > MAX_FILE) {
      toastError(new DataFileError(`${blob.name} is ${fileSize(blob.size)}, and the limit is ${fileSize(MAX_FILE)}.`, { hint: 'Open a smaller part of it.' }));
      return;
    }
    readAs = 'auto';
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
    open({ blob, name: blob.name, sample: null });
  }

  function useTable(next, index) {
    table = next;
    table.index = index;
    view = suggestView(table);
    slots = slotKeeper();
    page = 0;
  }

  /* ------------------------------------------------------------ the open file */
  const filterBox = h('div', { class: 'dd-filters', tabindex: '-1' });
  const statBox = h('dl', { class: 'dd-stats', 'aria-live': 'polite' });
  const chartControls = h('div', { class: 'dd-controls' });
  const chartBox = h('div', { class: 'dd-chart' });
  const columnBox = h('div', { class: 'dd-columns' });
  const rowBox = h('div', { class: 'dd-rows' });
  const questionBox = h('div', {});

  function renderFile() {
    const notes = [...file.notes, ...table.notes];
    const hasTimes = table.columns.some((c) => c.type === 'time');
    mount(
      stage,
      h(
        'section',
        { class: 'panel dd-head', 'aria-labelledby': 'file-title' },
        h('p', { class: 'lesson__eyebrow' }, source.sample ? `PRACTICE FILE · ${source.name}` : 'YOUR FILE'),
        h('h2', { id: 'file-title', class: 'panel__title dd-head__title', tabindex: '-1' }, source.sample ? source.sample.title : file.name),
        source.sample ? h('p', {}, source.sample.description) : null,
        h(
          'p',
          { class: 'muted dd-head__meta' },
          `${file.label} · ${fileSize(file.size)} · ${plural(table.rows.length, 'row')} · ${plural(table.columns.length, 'column')}${hasTimes ? ' · times are in UTC' : ''}`,
        ),
        notes.length
          ? h(
              'ul',
              { class: 'dd-notes' },
              notes.map((n) => h('li', {}, n)),
            )
          : null,
        h(
          'div',
          { class: 'dd-head__pick' },
          file.tables.length > 1
            ? pick(
                'Table',
                file.tables.map((t, i) => [String(i), t.name]),
                String(table.index),
                changeTable,
              )
            : null,
          file.isText
            ? pick('Read as', READ_AS, readAs, (value) => {
                readAs = value;
                open(source, { quiet: true });
              })
            : null,
        ),
      ),
      source.sample ? h('section', { class: 'panel dd-questions', 'aria-label': 'Questions about this file' }, questionBox) : null,
      h('section', { class: 'panel', 'aria-label': 'Filters' }, filterBox, statBox),
      h('section', { class: 'panel dd-chartpanel', 'aria-label': 'Chart' }, chartControls, chartBox),
      h('section', { class: 'panel', 'aria-label': 'Rows' }, rowBox),
      h('details', { class: 'panel dd-columnpanel' }, h('summary', {}, 'What each column holds'), columnBox),
    );
    renderQuestions();
    renderFilters();
    refresh();
  }

  function pick(label, choices, value, onchange, { hidden = false } = {}) {
    return h(
      'label',
      { class: 'dd-pick', hidden },
      h('span', { class: 'field__label' }, label),
      h(
        'select',
        { onchange: (e) => onchange(e.target.value) },
        choices.map(([id, text]) => option(id, text, value)),
      ),
    );
  }

  function changeTable(index) {
    try {
      useTable(file.tables[Number(index)].load(), Number(index));
    } catch (err) {
      toastError(err);
    }
    renderFile();
  }

  /** Work everything out again after a filter, search or chart change. */
  function refresh() {
    page = 0;
    rows = filterRows(table, view.filters, view.search);
    renderStats();
    renderChart();
    renderColumns();
    renderRows();
  }

  /* ----------------------------------------------------------------- filters */
  function addFilter(filter) {
    try {
      compileFilter(table, filter);
    } catch (err) {
      toastError(err);
      return false;
    }
    if (!view.filters.some((f) => describeFilter(table, f) === describeFilter(table, filter))) view.filters.push(filter);
    renderFilters();
    refresh();
    return true;
  }

  function renderFilters() {
    const names = table.columns.map((c) => [c.name, c.name]);
    const columnSelect = h(
      'select',
      { 'aria-label': 'Column to filter' },
      names.map(([id, text]) => option(id, text, view.filterColumn ?? view.group)),
    );
    const opSelect = h('select', { 'aria-label': 'Comparison' });
    const list = h('datalist', { id: 'filter-values' });
    const value = h('input', {
      type: 'text',
      'aria-label': 'Value',
      placeholder: 'value',
      list: 'filter-values',
      autocomplete: 'off',
      autocapitalize: 'off',
      spellcheck: 'false',
    });
    const chosen = () => table.columns.find((c) => c.name === columnSelect.value);
    const syncOps = () => {
      mount(
        opSelect,
        FILTER_OPS[chosen().type].map(([id, label]) => option(id, label)),
      );
      sync();
    };
    const sync = () => {
      value.hidden = !needsValue(opSelect.value);
      const { type, dateOnly } = chosen();
      value.placeholder = type === 'time' ? (dateOnly ? '2026-12-01' : '2026-12-01 14:30') : type === 'number' ? '42' : type === 'boolean' ? 'true' : 'value';
      const i = table.columns.indexOf(chosen());
      const seen = new Set();
      if (type === 'text' || type === 'boolean')
        for (const row of table.rows) {
          if (row[i] !== null) seen.add(row[i]);
          if (seen.size > 60) break;
        }
      mount(list, seen.size <= 60 ? [...seen].sort().map((v) => h('option', { value: String(v) })) : []);
    };
    columnSelect.addEventListener('change', () => {
      view.filterColumn = columnSelect.value;
      syncOps();
    });
    opSelect.addEventListener('change', sync);
    syncOps();
    let timer = 0;
    const search = h('input', {
      type: 'search',
      'aria-label': 'Search every column',
      placeholder: 'Search every column',
      value: view.search,
      oninput: () => {
        clearTimeout(timer);
        timer = setTimeout(() => {
          view.search = search.value;
          refresh();
        }, 200);
      },
    });
    mount(
      filterBox,
      h(
        'div',
        { class: 'dd-filters__row' },
        search,
        h(
          'form',
          {
            class: 'dd-filters__add',
            onsubmit: (e) => {
              e.preventDefault();
              const op = opSelect.value;
              if (needsValue(op) && !value.value.trim()) {
                value.focus();
                return;
              }
              if (addFilter({ column: columnSelect.value, op, ...(needsValue(op) ? { value: value.value } : {}) }))
                filterBox.querySelector('form select').focus();
            },
          },
          columnSelect,
          opSelect,
          value,
          list,
          h('button', { class: 'btn btn--small', type: 'submit' }, 'Add filter'),
        ),
      ),
      view.filters.length
        ? h(
            'ul',
            { class: 'dd-chips', 'aria-label': 'Filters in use' },
            view.filters.map((f, i) =>
              h(
                'li',
                {},
                h(
                  'button',
                  {
                    class: 'chip',
                    type: 'button',
                    'aria-label': `Remove filter: ${describeFilter(table, f)}`,
                    onclick: () => {
                      view.filters.splice(i, 1);
                      renderFilters();
                      refresh();
                      filterBox.querySelector('.chip, input').focus();
                    },
                  },
                  describeFilter(table, f),
                  h('span', { 'aria-hidden': 'true' }, ' ×'),
                ),
              ),
            ),
            h(
              'li',
              {},
              h(
                'button',
                {
                  class: 'linkish',
                  type: 'button',
                  onclick: () => {
                    view.filters = [];
                    view.search = '';
                    renderFilters();
                    refresh();
                    filterBox.querySelector('input').focus();
                  },
                },
                'Clear all',
              ),
            ),
          )
        : null,
    );
  }

  function renderStats() {
    const stat = (label, value, more) =>
      h('div', { class: 'dd-stat' }, h('dt', {}, label), h('dd', {}, value, more ? h('span', { class: 'dd-stat__more' }, more) : null));
    const time = table.columns.find((c) => c.type === 'time');
    const span = time ? profileColumn(table, rows, time.name) : null;
    const share = table.rows.length ? (rows.length / table.rows.length) * 100 : 0;
    const measured = view.measure.op === 'count' ? null : measureRows(table, rows, view.measure);
    mount(
      statBox,
      stat(
        'Rows',
        formatNumber(rows.length),
        rows.length === table.rows.length
          ? 'all of them'
          : `of ${formatNumber(table.rows.length)} (${share < 1 && rows.length ? 'under 1' : formatNumber(share, 0)}%)`,
      ),
      view.measure.op === 'count' ? null : stat(measureLabel(view.measure), measured === null ? 'no value' : formatNumber(measured)),
      span && span.min !== null ? stat(`First ${time.name}`, formatTime(span.min, time.dateOnly)) : null,
      span && span.min !== null ? stat(`Last ${time.name}`, formatTime(span.max, time.dateOnly)) : null,
    );
  }

  /* ------------------------------------------------------------------- chart */
  function renderChart() {
    const column = table.columns.find((c) => c.name === view.group);
    if (!column) {
      mount(chartControls);
      mount(chartBox, h('p', { class: 'muted' }, 'This table has no columns to chart.'));
      return;
    }
    const [, , types] = MEASURES.find(([id]) => id === view.measure.op);
    const measurable = types ? table.columns.filter((c) => types.includes(c.type)) : [];
    const numbers = table.columns.some((c) => c.type === 'number');
    const change = (edit) => (value) => {
      // The controls are drawn again, so put the keyboard back on the one just used.
      const label = document.activeElement?.closest('.dd-pick')?.firstChild.textContent;
      edit(value);
      renderStats();
      renderChart();
      if (label) [...chartControls.children].find((el) => el.firstChild.textContent === label)?.lastChild.focus();
    };
    const canSplit = isAdditive(view.measure.op) || column.type === 'time';
    mount(
      chartControls,
      pick(
        'Group by',
        table.columns.map((c) => [c.name, c.name]),
        view.group,
        change((v) => {
          view.group = v;
          view.bin = 'auto';
          if (view.split === v) view.split = '';
        }),
      ),
      column.type === 'time'
        ? pick(
            'Time step',
            TIME_BINS.map((b) => [b, b === 'auto' ? 'automatic' : b]),
            view.bin,
            change((v) => {
              view.bin = v;
            }),
          )
        : null,
      pick(
        'Measure',
        MEASURES.filter(([, , t]) => !t || t.includes('text') || numbers).map(([id, label]) => [id, label]),
        view.measure.op,
        change((op) => {
          const allowed = MEASURES.find(([id]) => id === op)[2];
          if (!allowed) view.measure = { op };
          else {
            const kept = table.columns.find((c) => c.name === view.measure.column && allowed.includes(c.type));
            const fresh = table.columns.filter((c) => allowed.includes(c.type));
            view.measure = { op, column: (kept || fresh.find((c) => c.name !== view.group) || fresh[0]).name };
          }
        }),
      ),
      types
        ? pick(
            'Of',
            measurable.map((c) => [c.name, c.name]),
            view.measure.column,
            change((v) => {
              view.measure = { ...view.measure, column: v };
            }),
          )
        : null,
      canSplit
        ? pick(
            'Split by',
            [['', 'nothing'], ...table.columns.filter((c) => c.name !== view.group).map((c) => [c.name, c.name])],
            view.split,
            change((v) => {
              view.split = v;
              slots = slotKeeper();
            }),
          )
        : null,
    );

    if (!rows.length) {
      mount(chartBox, h('p', { class: 'dd-empty' }, 'No rows match. Remove a filter to see some.'));
      return;
    }
    let result;
    try {
      result = groupRows(table, rows, { ...view, split: canSplit ? view.split : '' });
    } catch (err) {
      mount(chartBox, h('p', { class: 'form-error', role: 'alert' }, err.userMessage ?? String(err)));
      return;
    }
    const by = result.kind === 'time' || result.kind === 'cycle' ? `${result.kind === 'time' ? 'per' : 'by'} ${result.bin}` : `by ${view.group}`;
    const title = `${measureLabel(view.measure)} ${by}${result.series.length ? `, split by ${view.split}` : ''}`;
    const notes = [
      result.note,
      result.kind === 'bar' && result.groups.length > MAX_BARS
        ? `${result.ordered ? 'The first' : 'The biggest'} ${MAX_BARS} of ${formatNumber(result.groups.length)} values are shown.`
        : '',
      result.missing ? `${plural(result.missing, 'row')} with no ${view.group} ${result.missing === 1 ? 'is' : 'are'} left out.` : '',
    ].filter(Boolean);
    const { groups, series } = result;
    const show = (v) => (v === null ? '' : formatNumber(v));
    mount(
      chartBox,
      h('h3', { class: 'dd-chart__title' }, title),
      result.groups.length
        ? chart(result, {
            slotOf: slots(series),
            title,
            onPick: (g) => {
              addFilter(g.filter);
              chartBox.querySelector('.viz__plot')?.focus({ preventScroll: true });
            },
          })
        : h('p', { class: 'dd-empty' }, `Every row left has an empty ${view.group}.`),
      h('p', { class: 'muted dd-chart__note' }, [...notes, 'Click a bar or a point to filter by it.'].join(' ')),
      h(
        'details',
        { class: 'dd-numbers' },
        h('summary', {}, 'Show the numbers'),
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
                h('th', { scope: 'col' }, result.kind === 'cycle' || result.kind === 'time' ? `${view.group} (${result.bin})` : view.group),
                series.map((n) => h('th', { scope: 'col' }, n)),
                h('th', { scope: 'col' }, series.length ? 'All' : measureLabel(view.measure)),
                view.measure.op === 'count' ? null : h('th', { scope: 'col' }, 'Rows'),
              ),
            ),
            h(
              'tbody',
              {},
              groups.slice(0, CHART_ROWS).map((g) =>
                h(
                  'tr',
                  {},
                  h('th', { scope: 'row' }, g.label),
                  series.map((n) => h('td', { class: 'sqlc__num' }, show(g.parts.get(n)))),
                  h('td', { class: 'sqlc__num' }, show(g.value)),
                  view.measure.op === 'count' ? null : h('td', { class: 'sqlc__num' }, formatNumber(g.rows)),
                ),
              ),
            ),
          ),
        ),
        groups.length > CHART_ROWS ? h('p', { class: 'muted' }, `The first ${CHART_ROWS} of ${formatNumber(groups.length)} groups.`) : null,
      ),
    );
  }

  /* ----------------------------------------------------------------- columns */
  function renderColumns() {
    const panel = columnBox.parentElement;
    const fill = () =>
      mount(
        columnBox,
        table.columns.map((c) => {
          const p = profileColumn(table, rows, c.name);
          const facts = [];
          if (p.min !== undefined && p.min !== null) {
            const show = (v) => (c.type === 'time' ? formatTime(v, c.dateOnly) : formatNumber(v));
            facts.push(`${show(p.min)} to ${show(p.max)}`);
            if (p.avg !== undefined) facts.push(`average ${formatNumber(p.avg)}`);
          }
          if (p.top) for (const t of p.top) facts.push(`${t.value.length > 40 ? `${t.value.slice(0, 39)}…` : t.value} (${formatNumber(t.count)})`);
          return h(
            'div',
            { class: 'dd-column' },
            h(
              'p',
              { class: 'dd-column__name' },
              h(
                'button',
                {
                  class: 'linkish',
                  type: 'button',
                  title: `Chart ${c.name}`,
                  onclick: () => {
                    view.group = c.name;
                    view.bin = 'auto';
                    if (view.split === c.name) view.split = '';
                    renderChart();
                    chartControls.scrollIntoView({ block: 'nearest' });
                  },
                },
                c.name,
              ),
              h('span', { class: 'muted' }, ` ${c.type === 'time' && c.dateOnly ? 'date' : c.type}`),
            ),
            h('p', { class: 'muted dd-column__facts' }, `${formatNumber(p.distinct)} different, ${formatNumber(p.empty)} empty`),
            h(
              'ul',
              {},
              facts.map((f) => h('li', {}, f)),
            ),
          );
        }),
      );
    if (!panel) return;
    // Working this out for a wide file takes a moment, so wait until someone looks.
    if (panel.open) fill();
    else {
      mount(columnBox);
      panel.ontoggle = () => {
        if (panel.open && !columnBox.childElementCount) fill();
      };
    }
  }

  /* -------------------------------------------------------------------- rows */
  function renderRows() {
    const order = view.sort ? sortRows(table, rows, view.sort.column, view.sort.descending) : rows;
    const pages = Math.max(1, Math.ceil(order.length / PAGE));
    page = Math.min(page, pages - 1);
    const shown = order.slice(page * PAGE, (page + 1) * PAGE);
    const sortBy = (name) => {
      const same = view.sort && view.sort.column === name;
      view.sort = same && view.sort.descending ? null : { column: name, descending: Boolean(same) };
      page = 0;
      renderRows();
      rowBox.querySelectorAll('th button')[table.columns.findIndex((c) => c.name === name)]?.focus();
    };
    const go = (to) => {
      page = to;
      renderRows();
      rowBox.scrollIntoView({ block: 'start' });
    };
    const cell = (value, column) => {
      if (value === null) return h('td', { class: 'sqlc__null' }, 'empty');
      const text = cellText(value, column);
      return h(
        'td',
        { class: column.type === 'number' ? 'sqlc__num' : null, title: text.length > LONG_CELL ? text : null },
        text.length > LONG_CELL ? `${text.slice(0, LONG_CELL)}…` : text,
      );
    };
    mount(
      rowBox,
      h(
        'div',
        { class: 'dd-rows__bar' },
        h('h3', { class: 'dd-chart__title' }, 'Rows'),
        h(
          'button',
          {
            class: 'btn btn--ghost btn--small',
            type: 'button',
            disabled: !rows.length,
            onclick: () => download(`${table.name.replace(/[^\w.-]+/g, '-') || 'data'}-filtered.csv`, toCsv(table, order), 'text/csv'),
          },
          'Save these rows as CSV',
        ),
      ),
      order.length
        ? h(
            'div',
            { class: 'table-wrap dd-rows__table', tabindex: '0', role: 'region', 'aria-label': 'Rows of the file' },
            h(
              'table',
              { class: 'sqlc__table' },
              h(
                'thead',
                {},
                h(
                  'tr',
                  {},
                  table.columns.map((c) => {
                    const dir = view.sort && view.sort.column === c.name ? (view.sort.descending ? 'descending' : 'ascending') : null;
                    return h(
                      'th',
                      { scope: 'col', 'aria-sort': dir },
                      h(
                        'button',
                        { type: 'button', class: 'dd-sort', title: `Sort by ${c.name}`, onclick: () => sortBy(c.name) },
                        c.name,
                        h('span', { 'aria-hidden': 'true' }, dir === 'ascending' ? ' ▲' : dir ? ' ▼' : ''),
                      ),
                    );
                  }),
                ),
              ),
              h(
                'tbody',
                {},
                shown.map((r) =>
                  h(
                    'tr',
                    {},
                    table.rows[r].map((v, i) => cell(v, table.columns[i])),
                  ),
                ),
              ),
            ),
          )
        : h('p', { class: 'dd-empty' }, 'No rows match. Remove a filter to see some.'),
      order.length > PAGE
        ? h(
            'div',
            { class: 'dd-pager' },
            h('button', { class: 'btn btn--ghost btn--small', type: 'button', disabled: page === 0, onclick: () => go(page - 1) }, 'Previous'),
            h(
              'span',
              { class: 'muted' },
              `${formatNumber(page * PAGE + 1)} to ${formatNumber(Math.min(order.length, (page + 1) * PAGE))} of ${formatNumber(order.length)}`,
            ),
            h('button', { class: 'btn btn--ghost btn--small', type: 'button', disabled: page >= pages - 1, onclick: () => go(page + 1) }, 'Next'),
          )
        : null,
    );
  }

  /* --------------------------------------------------------------- questions */
  function showView(question) {
    const wanted = question.view.table;
    if (wanted && table.name !== wanted)
      useTable(
        file.tables.find((t) => t.name === wanted).load(),
        file.tables.findIndex((t) => t.name === wanted),
      );
    view = {
      ...suggestView(table),
      bin: 'auto',
      split: '',
      search: '',
      ...question.view,
      measure: { ...(question.view.measure || { op: 'count' }) },
      filters: (question.view.filters || []).map((f) => ({ ...f })),
      sort: null,
    };
    slots = slotKeeper();
    renderFile();
    filterBox.focus({ preventScroll: true });
    filterBox.scrollIntoView({ block: 'center' });
  }

  function renderQuestions() {
    if (!source.sample) return;
    const { sample } = source;
    mount(
      questionBox,
      h('h3', { class: 'dd-chart__title' }, 'Find out'),
      h(
        'ol',
        { class: 'dd-question-list' },
        sample.questions.map((q) => {
          const key = keyOf(sample, q);
          const verdict = h('div', { 'aria-live': 'polite' });
          const reveal = (first) =>
            mount(verdict, h('p', { class: 'verdict verdict--ok' }, h('strong', {}, first ? 'ACCESS GRANTED' : 'SOLVED'), ` ${q.answer}. ${q.explain}`));
          const answer = h('input', {
            type: 'text',
            'aria-label': 'Your answer',
            placeholder: 'your answer',
            autocomplete: 'off',
            autocapitalize: 'off',
            spellcheck: 'false',
            maxlength: '200',
          });
          if (solved.has(key)) reveal(false);
          return h(
            'li',
            { class: ['dd-question', solved.has(key) && 'is-solved'] },
            h('p', { class: 'dd-question__prompt' }, q.prompt),
            solved.has(key)
              ? null
              : h(
                  'form',
                  {
                    class: 'dd-question__form',
                    onsubmit: (e) => {
                      e.preventDefault();
                      if (!answer.value.trim()) {
                        answer.focus();
                        return;
                      }
                      if (!checkAnswer(q, answer.value)) {
                        mount(
                          verdict,
                          h(
                            'p',
                            { class: 'verdict verdict--fail' },
                            h('strong', {}, 'NOT YET'),
                            " That isn't what the data says. The hint shows where to look.",
                          ),
                        );
                        return;
                      }
                      solved.add(key);
                      try {
                        store.set(Keys.dataDashboard, { solved: [...solved] });
                      } catch (err) {
                        toastError(err);
                      }
                      e.target.closest('li').classList.add('is-solved');
                      e.target.remove();
                      reveal(true);
                      renderSamples();
                      if (sample.questions.every((x) => solved.has(keyOf(sample, x)))) toast(`Every question about ${sample.title} solved.`, 'success');
                      toastUnlocked(store);
                    },
                  },
                  answer,
                  h('button', { class: 'btn btn--small', type: 'submit' }, 'Check'),
                ),
            verdict,
            h(
              'details',
              { class: 'reveal' },
              h('summary', {}, 'Hint'),
              h(
                'div',
                { class: 'reveal__body' },
                h('p', {}, q.hint),
                h('button', { class: 'btn btn--ghost btn--small', type: 'button', onclick: () => showView(q) }, 'Show me how'),
              ),
            ),
          );
        }),
      ),
    );
  }

  /* ------------------------------------------------------------------ set up */
  input.addEventListener('change', () => {
    openOwn(input.files[0]);
    input.value = '';
  });
  let depth = 0;
  const hasFiles = (e) => [...(e.dataTransfer?.types || [])].includes('Files');
  window.addEventListener('dragenter', (e) => {
    if (hasFiles(e)) {
      depth += 1;
      drop.classList.add('is-over');
    }
  });
  window.addEventListener('dragleave', (e) => {
    if (hasFiles(e)) {
      depth -= 1;
      if (depth <= 0) {
        depth = 0;
        drop.classList.remove('is-over');
      }
    }
  });
  window.addEventListener('dragover', (e) => {
    if (hasFiles(e)) e.preventDefault();
  });
  window.addEventListener('drop', (e) => {
    if (!hasFiles(e)) return;
    e.preventDefault();
    depth = 0;
    drop.classList.remove('is-over');
    openOwn(e.dataTransfer.files[0]);
  });

  try {
    samples = validateSamples(await fetchJson(`${BASE}catalog.json`));
  } catch (err) {
    // Opening your own file still works without the practice files.
    mount(samplesBox, h('li', { class: 'muted' }, 'The practice files did not load. You can still open your own.'));
    toastError(wrapError(err, DataFileError, 'The practice files did not load.', { hint: 'Reload the page to try again.' }));
    return;
  }
  const fromHash = () => samples.find((x) => x.id === location.hash.slice(1));
  window.addEventListener('hashchange', () => {
    const sample = fromHash();
    if (sample) openSample(sample);
  });
  samplesBox.addEventListener('click', (e) => {
    const link = e.target.closest('a');
    // The hash doesn't change when the file in the address is picked again.
    if (link && link.getAttribute('href') === location.hash) {
      e.preventDefault();
      openSample(fromHash());
    }
  });
  renderSamples();
  if (fromHash()) await openSample(fromHash());
});
