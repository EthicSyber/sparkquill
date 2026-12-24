/** Statistics page (stats.html): score trends, categories, decks, memory boxes and the CSV files. */
import { boot, setUpWideTables } from '../ui/shell.js';
import { h, mount, $, download } from '../ui/dom.js';
import { chart } from '../ui/chart.js';
import { loadCatalog, loadCustomDecks } from '../core/decks.js';
import { GENERATE_PREFIX, TOPICS } from '../core/generate.js';
import { localDay, streakDays } from '../core/gamify.js';
import { Keys, loadProfile } from '../core/storage.js';
import { cardTotals, categoryStats, deckStats, questionsCsv, readRuns, runsCsv, scoreTrend } from '../core/stats.js';
import { BOX_DAYS, isFlagged, loadCards, loadFlags } from '../core/study.js';

const DAY = new Intl.DateTimeFormat('en', { month: 'short', day: 'numeric' });
const FULL = new Intl.DateTimeFormat('en', { dateStyle: 'medium', timeStyle: 'short' });
/** Points the chart shows, and rows in the table under it. */
const SHOWN = 60;

const percent = (n) => (n === null ? '–' : `${n}%`);
const seconds = (n) => (n === null ? '–' : `${n < 10 ? n.toFixed(1) : Math.round(n)} s`);
const plural = (n, word) => `${n.toLocaleString('en-US')} ${word}${n === 1 ? '' : 's'}`;

boot(async ({ store }) => {
  const stage = $('#stage');
  const runs = readRuns(store.get(Keys.history, []));
  const cards = loadCards(store);
  if (!runs.length && !Object.keys(cards).length) {
    mount(stage, h('p', { class: 'empty' }, 'No numbers yet. Finish a ', h('a', { href: 'quizzes.html' }, 'quiz'), ' and your scores start showing up here.'));
    return;
  }

  // Without the catalog the page still works: decks go by the title they had when you played them.
  const catalog = await loadCatalog().catch(() => null);
  const titles = new Map([
    ...(catalog?.decks ?? []).map((d) => [d.id, d.title]),
    ...Object.values(loadCustomDecks(store)).map((d) => [`custom:${d.id}`, d.title]),
    ...TOPICS.map((t) => [`${GENERATE_PREFIX}${t.id}`, t.title]),
  ]);
  const decks = deckStats(runs, cards, titles);
  const totals = cardTotals(Object.values(cards).flatMap((list) => Object.values(list)));
  const profile = loadProfile(store);

  const tile = (value, label) => h('div', { class: 'stat' }, h('span', { class: 'stat__value' }, value), h('span', { class: 'stat__label' }, label));
  const section = (title, ...body) => h('section', { class: 'stats-section panel' }, h('h2', { class: 'panel__title' }, title), body);
  const table = (caption, head, rows) =>
    h(
      'div',
      { class: 'table-wrap' },
      h(
        'table',
        { class: 'stats-table' },
        h('caption', { class: 'visually-hidden' }, caption),
        h(
          'thead',
          {},
          h(
            'tr',
            {},
            head.map((t) => h('th', { scope: 'col' }, t)),
          ),
        ),
        h(
          'tbody',
          {},
          rows.map(([first, ...rest]) =>
            h(
              'tr',
              {},
              h('th', { scope: 'row' }, first),
              rest.map((v) => h('td', {}, v)),
            ),
          ),
        ),
      ),
    );

  /* -------------------------------------------------------------- trends */
  const trendBox = h('div');
  const categoryBox = h('div');
  const played = decks.filter((d) => d.runs);
  const deckPick = h(
    'select',
    { name: 'deck' },
    h('option', { value: '' }, 'All decks'),
    played.map((d) => h('option', { value: d.deckId }, d.title)),
  );
  const categoryPick = h('select', { name: 'category' });
  const categoryField = h('label', { class: 'field' }, h('span', { class: 'field__label' }, 'Category'), categoryPick);

  function drawTrend() {
    const deckId = deckPick.value;
    const category = categoryPick.value;
    const points = scoreTrend(runs, { deckId, category });
    const shown = points.slice(-SHOWN);
    const name = category || (deckId ? titles.get(deckId) : '') || 'All decks';
    const detail = (p) => `${p.right} of ${p.total} right${p.run.examMinutes ? ' · exam' : ''}`;
    mount(
      trendBox,
      chart(
        {
          kind: 'time',
          series: [],
          measure: { op: 'avg' },
          groups: shown.map((p) => ({ label: DAY.format(new Date(p.run.finishedAt)), value: p.percent, rows: p.total, parts: null, point: p })),
        },
        {
          slotOf: () => 0,
          title: `score in percent, ${name}`,
          range: [0, 100],
          describe: ({ point }) => [h('p', {}, h('strong', {}, `${point.percent}%`), ` ${detail(point)}`), h('p', { class: 'viz__tip-more' }, point.run.title)],
        },
      ),
      h(
        'p',
        { class: 'muted stats-note' },
        points.length > SHOWN
          ? `Score in percent, the last ${SHOWN} of ${plural(points.length, 'run')}.`
          : `Score in percent, ${plural(points.length, 'run')}.`,
      ),
      h(
        'details',
        { class: 'dd-numbers' },
        h('summary', {}, 'Show the runs as a table'),
        table(
          'Runs, newest first',
          ['Finished', 'Deck', 'Score', 'Right', 'Per question'],
          [...shown]
            .reverse()
            .map((p) => [
              FULL.format(new Date(p.run.finishedAt)),
              p.run.title,
              `${p.percent}%`,
              detail(p),
              seconds(p.run.seconds === null ? null : p.run.seconds / p.run.clocked),
            ]),
        ),
      ),
    );
    setUpWideTables(trendBox);
  }

  function drawDeck() {
    const deckId = deckPick.value;
    const categories = deckId ? categoryStats(runs, deckId) : [];
    categoryField.hidden = categories.length < 2;
    mount(
      categoryPick,
      h('option', { value: '' }, 'All categories'),
      categories.map((c) => h('option', { value: c.name }, c.name)),
    );
    mount(
      categoryBox,
      categories.length < 2
        ? h('p', { class: 'muted stats-note' }, deckId ? 'This deck has no categories to compare in your runs yet.' : 'Pick a deck to see its categories.')
        : [
            h('h3', { class: 'stats-sub' }, 'Categories, weakest first'),
            categories.map((c) =>
              h(
                'div',
                { class: 'bar stats-bar' },
                h('span', { class: 'bar__label' }, c.name),
                h('span', { class: 'bar__track' }, h('span', { class: 'bar__fill', style: { width: `${c.percent}%` } })),
                h('span', { class: 'bar__value' }, `${c.percent}% · ${c.right}/${c.total}`),
                h(
                  'span',
                  { class: ['stats-change', c.change > 0 && 'is-up', c.change < 0 && 'is-down'] },
                  c.change === null ? '' : c.change === 0 ? 'steady' : `${c.change > 0 ? '▲ up' : '▼ down'} ${Math.abs(c.change)}`,
                ),
              ),
            ),
            categories.some((c) => c.change !== null)
              ? h('p', { class: 'muted stats-note' }, 'Up and down compare your last three runs with the ones before, in percentage points.')
              : null,
          ],
    );
    drawTrend();
  }
  deckPick.addEventListener('change', drawDeck);
  categoryPick.addEventListener('change', drawTrend);

  /* ---------------------------------------------------------------- page */
  const most = Math.max(...totals.boxes, 1);
  const today = localDay();
  mount(
    stage,
    h(
      'div',
      { class: 'stats' },
      tile(totals.answers.toLocaleString('en-US'), 'deck answers'),
      tile(percent(totals.percent), 'right'),
      tile(seconds(totals.seconds), 'per question'),
      tile(String(runs.length), runs.length === 1 ? 'run' : 'runs'),
      tile(String(streakDays(profile, today)), 'day streak'),
      tile(String(profile.streak.best), 'best streak'),
    ),
    runs.length
      ? section(
          'Score trend',
          h('div', { class: 'field-grid' }, h('label', { class: 'field' }, h('span', { class: 'field__label' }, 'Deck'), deckPick), categoryField),
          trendBox,
          categoryBox,
        )
      : null,
    totals.questions
      ? section(
          'Memory boxes',
          h(
            'p',
            { class: 'muted stats-note' },
            `${plural(totals.questions, 'question')} answered so far. The higher the box, the longer until you see it again.`,
          ),
          totals.boxes.map((n, i) =>
            h(
              'div',
              { class: 'bar stats-box' },
              h('span', { class: 'bar__label' }, `Box ${i + 1} · ${plural(BOX_DAYS[i], 'day')}`),
              h('span', { class: 'bar__track' }, h('span', { class: 'bar__fill', style: { width: `${(n / most) * 100}%` } })),
              h('span', { class: 'bar__value' }, String(n)),
            ),
          ),
        )
      : null,
    section(
      'Decks',
      table(
        'Your decks, last played first',
        ['Deck', 'Runs', 'Best', 'Last', 'Answers', 'Right', 'Per question'],
        decks.map((d) => [
          titles.has(d.deckId) ? h('a', { href: `play.html?deck=${encodeURIComponent(d.deckId)}` }, d.title) : d.title,
          String(d.runs),
          percent(d.best),
          percent(d.last),
          String(d.answers),
          percent(d.percent),
          seconds(d.seconds),
        ]),
      ),
      h('p', { class: 'muted stats-note' }, 'Answers, right and time count every answer since v1.23.1, also from study runs and runs you did not finish.'),
    ),
    section(
      'Export',
      h('p', {}, 'Save your numbers as CSV files, for a spreadsheet or the ', h('a', { href: 'data.html' }, 'data dashboard'), '.'),
      h(
        'div',
        { class: 'actions' },
        h(
          'button',
          { class: 'btn', type: 'button', disabled: !runs.length, onclick: () => download(`sparkquill-runs-${today}.csv`, runsCsv(runs), 'text/csv') },
          'Runs as CSV',
        ),
        h(
          'button',
          {
            class: 'btn',
            type: 'button',
            disabled: !totals.questions,
            onclick: () => {
              const flags = loadFlags(store);
              download(
                `sparkquill-questions-${today}.csv`,
                questionsCsv(cards, titles, (deckId, id) => isFlagged(flags, deckId, id)),
                'text/csv',
              );
            },
          },
          'Questions as CSV',
        ),
      ),
    ),
  );
  setUpWideTables(stage);
  if (runs.length) drawDeck();
});
