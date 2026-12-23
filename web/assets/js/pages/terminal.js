/**
 * Terminal Lab page (terminal.html, terminal.html?lab=<id>).
 *
 * Without ?lab it lists the labs by platform. With a lab: briefing → simulated
 * terminal with objectives, hints and an optional countdown → results.
 * Every output is lab text rendered with textContent; nothing is executed.
 */
import { boot } from '../ui/shell.js';
import { h, mount, $, param, richText, DIFFICULTY_LABEL } from '../ui/dom.js';
import { showFault, toastError } from '../ui/fault.js';
import { CODE_SHELLS, LabSession, loadLab, loadLabCatalog } from '../core/lab.js';
import { labGrid, clock, PLATFORM_LABEL, SHELL_LABEL } from '../ui/labgrid.js';
import { Keys, awardLab, loadProfile, recordLabResult } from '../core/storage.js';
import { awardPanel, profileCard } from '../ui/profile.js';
import { MAX_INPUT } from '../core/matching.js';
import { isSparkQuillError } from '../core/errors.js';

const MAX_LINES = 400;

boot(async ({ store }) => {
  const stage = $('#stage');
  const labId = param('lab');

  if (!labId) {
    await renderIndex();
    return;
  }

  mount(stage, h('p', { class: 'loading' }, 'Booting lab…'));
  const lab = await loadLab(labId);
  document.title = `${lab.title} · SparkQuill Terminal Lab`;
  $('#lab-title').textContent = lab.title;
  $('#lab-meta').textContent = `${PLATFORM_LABEL[lab.platform]} · ${SHELL_LABEL[lab.shell]} · ${lab.objectives.length} objectives${lab.timeLimit ? ` · ${clock(lab.timeLimit)} challenge` : ''}`;

  let session = null;
  let ticker = null;
  let elapsedBefore = 0; // seconds used before this page load (resume)
  let startedAt = 0;

  const elapsed = () => elapsedBefore + (startedAt ? (performance.now() - startedAt) / 1000 : 0);
  const stopTicker = () => {
    if (ticker) clearInterval(ticker);
    ticker = null;
  };

  function save() {
    try {
      if (session && !session.isOver) store.set(Keys.lab(lab.id), { session: session.toJSON(), elapsed: elapsed() });
      else store.remove(Keys.lab(lab.id));
    } catch (err) {
      toastError(err);
    }
  }

  /* -------------------------------------------------------------- briefing */
  function renderBriefing() {
    stopTicker();
    const saved = store.get(Keys.lab(lab.id));
    let resumable = null;
    if (saved && typeof saved === 'object') {
      try {
        resumable = LabSession.restore(lab, saved.session);
        if (resumable.isOver) resumable = null;
      } catch {
        store.remove(Keys.lab(lab.id));
      }
    }
    const timedBox = lab.timeLimit ? h('input', { type: 'checkbox', name: 'timed', checked: true }) : null;
    const start = (s, before = 0) => {
      session = s;
      elapsedBefore = before;
      renderTerminal();
    };
    const best = (store.get(Keys.labResults, {}) || {})[lab.id];
    mount(
      stage,
      h(
        'section',
        { class: 'panel lab-brief', 'aria-labelledby': 'brief-title' },
        h('p', { class: 'lesson__eyebrow', id: 'brief-title', tabindex: '-1' }, 'BRIEFING'),
        h(
          'ul',
          { class: 'tags' },
          h('li', { class: 'tag' }, PLATFORM_LABEL[lab.platform]),
          h('li', { class: 'tag' }, SHELL_LABEL[lab.shell]),
          lab.difficulty ? h('li', { class: `tag tag--${lab.difficulty}` }, DIFFICULTY_LABEL[lab.difficulty]) : null,
          lab.timeLimit ? h('li', { class: 'tag tag--warn' }, `${clock(lab.timeLimit)} on the clock`) : null,
        ),
        richText(lab.briefing, 'rich lesson__body'),
        h('h2', { class: 'panel__title' }, 'Objectives'),
        h('ol', { class: 'objectives objectives--preview' }, lab.objectives.map((o) => h('li', {}, o.task))),
        timedBox
          ? h('div', { class: 'toggles' }, h('label', { class: 'toggle' }, timedBox, h('span', {}, `Timed challenge (${clock(lab.timeLimit)}). Untick to practise without the clock.`)))
          : null,
        best?.best !== null && best?.best !== undefined ? h('p', { class: 'muted' }, `Your best time: ${clock(best.best)} · completed ${best.completions} of ${best.attempts} runs`) : null,
        h(
          'div',
          { class: 'actions' },
          h(
            'button',
            {
              class: 'btn btn--primary',
              type: 'button',
              id: 'open-terminal',
              onclick: () => {
                store.remove(Keys.lab(lab.id));
                start(LabSession.create(lab, { timed: timedBox ? timedBox.checked : true }));
              },
            },
            resumable ? 'Start over' : 'Open terminal',
          ),
          resumable
            ? h(
                'button',
                { class: 'btn', type: 'button', onclick: () => start(resumable, Number(saved.elapsed) || 0) },
                `Resume (${resumable.done.length}/${resumable.total} done)`,
              )
            : null,
          h('a', { class: 'btn btn--ghost', href: 'terminal.html' }, 'All labs'),
        ),
      ),
    );
    stage.querySelector('#open-terminal')?.focus({ preventScroll: true });
  }

  /* -------------------------------------------------------------- terminal */
  function renderTerminal() {
    const screen = h('div', { class: 'term__screen', role: 'log', 'aria-label': 'Terminal output', 'aria-live': 'polite' });
    const promptEl = h('span', { class: 'term__prompt' }, session.prompt);
    const input = h('input', {
      class: 'term__input',
      id: 'term-input',
      type: 'text',
      autocomplete: 'off',
      autocapitalize: 'off',
      autocorrect: 'off',
      spellcheck: 'false',
      maxlength: String(MAX_INPUT),
      'aria-label': `Type a ${SHELL_LABEL[lab.shell]} command`,
      'aria-describedby': 'term-keys',
    });
    const term = h(
      'div',
      { class: ['term', `term--${lab.shell}`] },
      h(
        'div',
        { class: 'terminal__bar', 'aria-hidden': 'true' },
        h('span', { class: 'terminal__dots' }),
        h('span', { class: 'terminal__lang' }, `${SHELL_LABEL[lab.shell]} · ${lab.host || 'sparkbox'} · simulated`),
      ),
      screen,
      h('form', { class: 'term__line', autocomplete: 'off' }, h('label', { for: 'term-input', class: 'term__label' }, promptEl), input),
    );
    const timerEl = session.timeLimit ? h('strong', { class: 'lab-timer__value' }, clock(session.timeLimit - elapsedBefore)) : null;
    const timerBox = timerEl ? h('p', { class: 'lab-timer', role: 'timer', 'aria-label': 'Time left' }, h('span', { 'aria-hidden': 'true' }, '⏱ '), timerEl) : null;
    const timeLive = h('p', { class: 'visually-hidden', 'aria-live': 'assertive' });
    const objectiveList = h('ol', { class: 'objectives' });
    const progress = h('p', { class: 'lab-progress' });
    const hintsEl = h('span', {});

    function drawObjectives() {
      mount(
        objectiveList,
        session.objectives().map(({ objective, done }) =>
          h('li', { class: ['objective', done && 'is-done'] }, h('span', { class: 'objective__mark', 'aria-hidden': 'true' }, done ? '✓' : '○'), h('span', {}, objective.task, done ? h('span', { class: 'visually-hidden' }, ' (done)') : null)),
        ),
      );
      progress.textContent = `${session.done.length}/${session.total} objectives`;
      hintsEl.textContent = `Hints used: ${session.state.hints}`;
    }

    function print(node) {
      screen.appendChild(node);
      while (screen.childNodes.length > MAX_LINES) screen.firstChild.remove();
      screen.scrollTop = screen.scrollHeight;
    }
    const out = (text, cls = '') => {
      if (text) print(h('pre', { class: ['term__out', cls] }, text));
    };
    const banner = (text, cls) => print(h('p', { class: ['term__banner', cls] }, text));

    const completes = !CODE_SHELLS.includes(lab.shell);
    let history = [];
    let cursor = 0;
    let leaving = false; // Escape was pressed: the next Tab moves the focus as usual

    /** Tab: finish the word being typed, or list the ways to go on. */
    function completeInput() {
      const { line, choices } = session.complete(input.value);
      input.value = line;
      if (choices.length) {
        print(h('p', { class: 'term__echo' }, h('span', { class: 'term__prompt' }, session.prompt), line));
        out(choices.join('  '), 'is-note');
      }
    }

    function finish(reason) {
      stopTicker();
      const used = elapsed();
      startedAt = 0;
      elapsedBefore = used;
      input.disabled = true;
      store.remove(Keys.lab(lab.id));
      renderResults(reason, used);
    }

    function runLine(line) {
      print(h('p', { class: 'term__echo' }, h('span', { class: 'term__prompt' }, session.prompt), line));
      let reply;
      try {
        reply = session.run(line);
      } catch (err) {
        if (isSparkQuillError(err) && err.code === 'SQ_LAB_STATE') return finish('timeout');
        throw err;
      }
      if (reply.clear) screen.replaceChildren();
      out(reply.output, reply.kind === 'unknown' || reply.kind === 'partial' ? 'is-error' : '');
      for (const id of reply.completed) {
        const obj = lab.objectives.find((o) => o.id === id);
        banner(`✓ OBJECTIVE COMPLETE  ${obj.task}  (${session.done.length}/${session.total})`, 'is-ok');
        if (obj.explanation) out(obj.explanation, 'is-note');
      }
      promptEl.textContent = session.prompt;
      drawObjectives();
      save();
      if (reply.finished) return finish('complete');
      if (reply.kind === 'exit') return finish('exit');
      return undefined;
    }

    term.querySelector('form').addEventListener('submit', (event) => {
      event.preventDefault();
      const line = input.value;
      input.value = '';
      if (line.trim()) {
        history.push(line);
        if (history.length > 100) history = history.slice(-100);
      }
      cursor = history.length;
      try {
        runLine(line);
      } catch (err) {
        showFault(err, { container: stage, retry: () => renderBriefing() });
      }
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
      if (event.key === 'ArrowUp' && history.length) {
        cursor = Math.max(0, cursor - 1);
        input.value = history[cursor];
        event.preventDefault();
      } else if (event.key === 'ArrowDown' && history.length) {
        cursor = Math.min(history.length, cursor + 1);
        input.value = history[cursor] ?? '';
        event.preventDefault();
      } else if (event.key === 'l' && event.ctrlKey) {
        screen.replaceChildren();
        event.preventDefault();
      }
    });
    screen.addEventListener('click', () => {
      if (!window.getSelection()?.toString()) input.focus();
    });

    const hintBtn = h(
      'button',
      {
        class: 'btn btn--small',
        type: 'button',
        onclick: () => {
          out(session.hint(), 'is-note');
          drawObjectives();
          save();
          input.focus();
        },
      },
      'Hint',
    );

    mount(
      stage,
      h(
        'div',
        { class: 'lab' },
        term,
        h(
          'aside',
          { class: 'panel lab-side', 'aria-label': 'Lab status' },
          timerBox,
          timeLive,
          progress,
          objectiveList,
          h('p', { class: 'muted lab-side__meta' }, hintsEl),
          h(
            'div',
            { class: 'actions' },
            hintBtn,
            h('button', { class: 'btn btn--small btn--ghost', type: 'button', onclick: () => { stopTicker(); elapsedBefore = elapsed(); startedAt = 0; save(); renderBriefing(); } }, 'Pause'),
            h('button', { class: 'btn btn--small btn--ghost', type: 'button', onclick: () => finish('exit') }, 'End lab'),
          ),
          h('p', { class: 'kbd-hint', id: 'term-keys' }, completes ? [h('kbd', {}, 'Tab'), ' completes (', h('kbd', {}, 'Esc'), ' then ', h('kbd', {}, 'Tab'), ' leaves) · '] : null, h('kbd', {}, '↑'), h('kbd', {}, '↓'), ' history · ', h('kbd', {}, 'Ctrl'), '+', h('kbd', {}, 'L'), ' clear · type ', h('code', {}, 'help')),
        ),
      ),
    );

    out(`SparkQuill Terminal Lab · ${lab.title}\nEverything below is simulated. Type tasks, hint or help.`, 'is-note');
    drawObjectives();
    startedAt = performance.now();
    if (session.timeLimit) {
      let warned = false;
      const tick = () => {
        const left = session.timeLimit - elapsed();
        timerEl.textContent = clock(left);
        timerBox.classList.toggle('is-low', left <= 60);
        if (!warned && left <= 60) {
          warned = true;
          timeLive.textContent = 'One minute left';
        }
        if (left <= 0) {
          session.expire();
          finish('timeout');
        }
      };
      tick();
      ticker = setInterval(tick, 250);
    }
    input.focus({ preventScroll: true });
    if (stage.getBoundingClientRect().top < 0) stage.scrollIntoView({ block: 'start' });
  }

  /* --------------------------------------------------------------- results */
  function renderResults(reason, seconds) {
    const r = session.results();
    let entry = null;
    let award = null;
    try {
      entry = recordLabResult(store, r, seconds);
      if (r.commands) award = awardLab(store, lab, r, seconds);
    } catch (err) {
      toastError(err);
    }
    const title = r.complete ? 'ROOT ACCESS' : reason === 'timeout' ? 'CONNECTION DROPPED' : 'SESSION CLOSED';
    const line = r.complete
      ? `Every objective done in ${clock(seconds)}.${entry?.best === Math.round(seconds) ? ' New best time.' : ''}`
      : reason === 'timeout'
        ? `Time ran out with ${r.done} of ${r.total} objectives done.`
        : `${r.done} of ${r.total} objectives done.`;
    mount(
      stage,
      h(
        'section',
        { class: 'results panel' },
        h('p', { class: 'results__eyebrow' }, 'LAB REPORT'),
        h('p', { class: ['results__score', r.complete ? 'is-good' : r.done ? 'is-mid' : 'is-bad'], tabindex: '-1' }, title),
        h('p', { class: 'results__line' }, line),
        h('p', { class: 'muted' }, `Hints used: ${r.hints} · wrong commands: ${r.misses} · commands typed: ${r.commands}${entry?.best ? ` · best: ${clock(entry.best)}` : ''}`),
        award ? awardPanel(award) : null,
        h(
          'ol',
          { class: 'objectives objectives--report' },
          session.objectives().map(({ objective, done }) =>
            h(
              'li',
              { class: ['objective', done && 'is-done'] },
              h('span', { class: 'objective__mark', 'aria-hidden': 'true' }, done ? '✓' : '✗'),
              h(
                'span',
                {},
                objective.task,
                done
                  ? null
                  : h('span', { class: 'objective__answer' }, ' One answer: ', h('code', {}, objective.match === 'regex' ? objective.hint || objective.task : objective.accept[0])),
              ),
            ),
          ),
        ),
        h(
          'div',
          { class: 'actions' },
          h('button', { class: 'btn btn--primary', type: 'button', onclick: () => { store.remove(Keys.lab(lab.id)); session = null; renderBriefing(); } }, 'Run it again'),
          h('a', { class: 'btn btn--ghost', href: 'terminal.html' }, 'All labs'),
        ),
      ),
    );
    stage.querySelector('.results__score')?.focus();
  }

  renderBriefing();

  /* ------------------------------------------------------------ lab index */
  async function renderIndex() {
    $('#lab-title').textContent = 'Terminal Lab';
    $('#lab-meta').textContent = 'Simulated shells with a scenario, objectives and real-looking output. Nothing runs on your machine.';
    mount(stage, h('p', { class: 'loading' }, 'Scanning lab network…'));
    let catalog;
    try {
      catalog = await loadLabCatalog();
    } catch (err) {
      showFault(err, { container: stage, title: 'Lab index offline', retry: renderIndex, home: false });
      return;
    }
    const results = store.get(Keys.labResults, {}) || {};
    mount(stage, profileCard(loadProfile(store)), dataCards(), labGrid(catalog.labs, results));
  }

  /** The SQL console and the data dashboard are separate pages (real engines, not a simulated shell). */
  function dataCards() {
    const saved = store.get(Keys.sqlConsole, {}) || {};
    const solved = Array.isArray(saved.solved) ? saved.solved.length : 0;
    const dashboard = store.get(Keys.dataDashboard, {}) || {};
    const answered = Array.isArray(dashboard.solved) ? dashboard.solved.length : 0;
    return h(
      'section',
      { class: 'library lab-group sql-card' },
      h('h2', { class: 'section-title' }, 'Data and databases'),
      h('div', { class: 'deck-grid' }, h(
        'article',
        { class: 'deck-card lab-card panel' },
        h('header', { class: 'deck-card__head' }, h('h3', { class: 'deck-card__title' }, 'SQL console'), h('span', { class: 'deck-card__count' }, 'real SQLite')),
        h('p', { class: 'deck-card__desc' }, 'Run real SQL on a sample shop database in your browser. Exercises from SELECT to window functions check your answers against the actual rows.'),
        h('ul', { class: 'tags' }, h('li', { class: 'tag' }, 'SQL'), h('li', { class: 'tag' }, 'no clock')),
        h('p', { class: 'deck-card__score' }, solved ? `${solved} exercise${solved === 1 ? '' : 's'} solved` : 'Not attempted'),
        h('div', { class: 'actions' }, h('a', { class: 'btn', href: 'sql.html' }, 'Open console')),
      ), h(
        'article',
        { class: 'deck-card lab-card panel' },
        h('header', { class: 'deck-card__head' }, h('h3', { class: 'deck-card__title' }, 'Data dashboard'), h('span', { class: 'deck-card__count' }, 'your files too')),
        h('p', { class: 'deck-card__desc' }, 'Open logs, CSV, JSON, Excel, SQLite, Parquet and XML files, then filter and chart them. Nine practice files hide an attack, a broken checkout and more to find.'),
        h('ul', { class: 'tags' }, h('li', { class: 'tag' }, 'Data files'), h('li', { class: 'tag' }, 'no clock')),
        h('p', { class: 'deck-card__score' }, answered ? `${answered} question${answered === 1 ? '' : 's'} solved` : 'Not attempted'),
        h('div', { class: 'actions' }, h('a', { class: 'btn', href: 'data.html' }, 'Open dashboard')),
      )),
    );
  }
});
