/**
 * Terminal Lab page (terminal.html, terminal.html?lab=<id>).
 *
 * Without ?lab it lists the labs by platform. With a lab: briefing → simulated
 * terminal with objectives, hints and an optional countdown → results.
 * Every output is lab text rendered with textContent; nothing is executed.
 */
import { boot } from '../ui/shell.js';
import { h, mount, $, param, richText, DIFFICULTY_LABEL } from '../ui/dom.js';
import { showFault, toast, toastError } from '../ui/fault.js';
import { LabSession, loadLabCatalog } from '../core/lab.js';
import { CUSTOM, deleteCustomLab, findLab, loadCustomLabs } from '../core/labstore.js';
import { labCard, labGrid, clock, PLATFORM_LABEL, SHELL_LABEL } from '../ui/labgrid.js';
import { Keys, awardLab, loadProfile, recordLabResult } from '../core/storage.js';
import { SITE_NAME } from '../core/site.js';
import { loadBoards } from '../core/speedrun.js';
import { awardPanel, profileCard, topicPanel } from '../ui/profile.js';
import { showUnlocked } from '../ui/achievements.js';
import { checkTopics } from '../core/exams.js';
import { guideLinks } from '../ui/guides.js';
import { tagFilters, tagItems } from '../ui/tags.js';
import { createTerm, keyHints } from '../ui/term.js';
import { isSparkQuillError } from '../core/errors.js';

boot(async ({ store }) => {
  const stage = $('#stage');
  const labId = param('lab');

  if (!labId) {
    await renderIndex();
    return;
  }

  mount(stage, h('p', { class: 'loading' }, 'Booting lab…'));
  const own = labId.startsWith(CUSTOM);
  const catalog = own ? null : await loadLabCatalog();
  const lab = await findLab(labId, { store, catalog });
  const guides = catalog?.labs.find((l) => l.id === lab.id)?.guides;
  const saveId = own ? labId : lab.id; // a lab of your own never touches the results of a published one
  document.title = `${lab.title} · ${SITE_NAME} Terminal Lab`;
  $('#lab-title').textContent = lab.title;
  $('#lab-meta').textContent =
    `${PLATFORM_LABEL[lab.platform]} · ${SHELL_LABEL[lab.shell]} · ${lab.objectives.length} objective${lab.objectives.length === 1 ? '' : 's'}${lab.timeLimit ? ` · ${clock(lab.timeLimit)} challenge` : ''}`;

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
      if (session && !session.isOver) store.set(Keys.lab(saveId), { session: session.toJSON(), elapsed: elapsed() });
      else store.remove(Keys.lab(saveId));
    } catch (err) {
      toastError(err);
    }
  }

  /* -------------------------------------------------------------- briefing */
  function renderBriefing() {
    stopTicker();
    const saved = store.get(Keys.lab(saveId));
    let resumable = null;
    if (saved && typeof saved === 'object') {
      try {
        resumable = LabSession.restore(lab, saved.session);
        if (resumable.isOver) resumable = null;
      } catch {
        store.remove(Keys.lab(saveId));
      }
    }
    const timedBox = lab.timeLimit ? h('input', { type: 'checkbox', name: 'timed', checked: true }) : null;
    const start = (s, before = 0) => {
      session = s;
      elapsedBefore = before;
      renderTerminal();
    };
    const best = (store.get(Keys.labResults, {}) || {})[saveId];
    mount(
      stage,
      h(
        'section',
        { class: 'panel lab-brief', 'aria-labelledby': 'brief-title' },
        h('p', { class: 'lesson__eyebrow', id: 'brief-title', tabindex: '-1' }, 'BRIEFING'),
        h(
          'ul',
          { class: 'tags', 'aria-label': 'Tags' },
          tagItems(lab.tags),
          lab.difficulty ? h('li', { class: `tag tag--${lab.difficulty}` }, DIFFICULTY_LABEL[lab.difficulty]) : null,
          lab.timeLimit ? h('li', { class: 'tag tag--warn' }, `${clock(lab.timeLimit)} on the clock`) : null,
        ),
        richText(lab.briefing, 'rich lesson__body'),
        guideLinks(guides),
        h('h2', { class: 'panel__title' }, 'Objectives'),
        h(
          'ol',
          { class: 'objectives objectives--preview' },
          lab.objectives.map((o) => h('li', {}, o.task)),
        ),
        timedBox
          ? h(
              'div',
              { class: 'toggles' },
              h('label', { class: 'toggle' }, timedBox, h('span', {}, `Timed challenge (${clock(lab.timeLimit)}). Untick to practise without the clock.`)),
            )
          : null,
        best?.best !== null && best?.best !== undefined
          ? h('p', { class: 'muted' }, `Your best time: ${clock(best.best)} · completed ${best.completions} of ${best.attempts} runs`)
          : null,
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
                store.remove(Keys.lab(saveId));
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
          own ? h('a', { class: 'btn btn--ghost', href: `lab-builder.html?lab=${encodeURIComponent(lab.id)}` }, 'Edit') : null,
          h('a', { class: 'btn btn--ghost', href: 'terminal.html' }, 'All labs'),
        ),
        own ? h('p', { class: 'muted' }, 'A lab of your own. It keeps your best time but earns no XP.') : null,
      ),
    );
    stage.querySelector('#open-terminal')?.focus({ preventScroll: true });
  }

  /* -------------------------------------------------------------- terminal */
  function renderTerminal() {
    const term = createTerm({
      session: () => session,
      id: 'term-input',
      describedBy: 'term-keys',
      onLine: (line) => {
        try {
          runLine(line);
        } catch (err) {
          showFault(err, { container: stage, retry: () => renderBriefing() });
        }
      },
    });
    const { input, out, banner } = term;
    const timerEl = session.timeLimit ? h('strong', { class: 'lab-timer__value' }, clock(session.timeLimit - elapsedBefore)) : null;
    const timerBox = timerEl
      ? h('p', { class: 'lab-timer', role: 'timer', 'aria-label': 'Time left' }, h('span', { 'aria-hidden': 'true' }, '⏱ '), timerEl)
      : null;
    const timeLive = h('p', { class: 'visually-hidden', 'aria-live': 'assertive' });
    const objectiveList = h('ol', { class: 'objectives' });
    const progress = h('p', { class: 'lab-progress' });
    const hintsEl = h('span', {});

    function drawObjectives() {
      mount(
        objectiveList,
        session
          .objectives()
          .map(({ objective, done }) =>
            h(
              'li',
              { class: ['objective', done && 'is-done'] },
              h('span', { class: 'objective__mark', 'aria-hidden': 'true' }, done ? '✓' : '○'),
              h('span', {}, objective.task, done ? h('span', { class: 'visually-hidden' }, ' (done)') : null),
            ),
          ),
      );
      progress.textContent = `${session.done.length}/${session.total} objectives`;
      hintsEl.textContent = `Hints used: ${session.state.hints}`;
    }

    function finish(reason) {
      stopTicker();
      const used = elapsed();
      startedAt = 0;
      elapsedBefore = used;
      input.disabled = true;
      store.remove(Keys.lab(saveId));
      renderResults(reason, used);
    }

    function runLine(line) {
      let reply;
      try {
        reply = session.run(line);
      } catch (err) {
        if (isSparkQuillError(err) && err.code === 'SQ_LAB_STATE') return finish('timeout');
        throw err;
      }
      if (reply.clear) term.clear();
      out(reply.output, reply.kind === 'unknown' || reply.kind === 'partial' ? 'is-error' : '');
      for (const id of reply.completed) {
        const obj = lab.objectives.find((o) => o.id === id);
        banner(`✓ OBJECTIVE COMPLETE  ${obj.task}  (${session.done.length}/${session.total})`, 'is-ok');
        if (obj.explanation) out(obj.explanation, 'is-note');
      }
      term.refresh();
      drawObjectives();
      save();
      if (reply.finished) return finish('complete');
      if (reply.kind === 'exit') return finish('exit');
      return undefined;
    }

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
        term.el,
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
            h(
              'button',
              {
                class: 'btn btn--small btn--ghost',
                type: 'button',
                onclick: () => {
                  stopTicker();
                  elapsedBefore = elapsed();
                  startedAt = 0;
                  save();
                  renderBriefing();
                },
              },
              'Pause',
            ),
            h('button', { class: 'btn btn--small btn--ghost', type: 'button', onclick: () => finish('exit') }, 'End lab'),
          ),
          keyHints('term-keys', term.completes),
        ),
      ),
    );

    out(`${SITE_NAME} Terminal Lab · ${lab.title}\nEverything below is simulated. Type tasks, hint or help.`, 'is-note');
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
      entry = recordLabResult(store, { ...r, labId: saveId }, seconds);
      if (r.commands && !own) award = awardLab(store, lab, r, seconds);
    } catch (err) {
      toastError(err);
    }
    // Exam topics this lab brought to a new level.
    const topicSlot = h('div', { 'aria-live': 'polite' });
    const achievementSlot = h('div', { 'aria-live': 'polite' });
    if (r.complete && !own) {
      checkTopics(store, { labIds: [lab.id] })
        .then((news) => news && mount(topicSlot, topicPanel(news)))
        .catch(toastError)
        .then(() => showUnlocked(achievementSlot, store)); // after the topics: some achievements need them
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
        h('h2', { class: 'results__eyebrow' }, 'LAB REPORT'),
        h('p', { class: ['results__score', r.complete ? 'is-good' : r.done ? 'is-mid' : 'is-bad'], tabindex: '-1' }, title),
        h('p', { class: 'results__line' }, line),
        h(
          'p',
          { class: 'muted' },
          `Hints used: ${r.hints} · wrong commands: ${r.misses} · commands typed: ${r.commands}${entry?.best ? ` · best: ${clock(entry.best)}` : ''}`,
        ),
        award ? awardPanel(award) : null,
        topicSlot,
        achievementSlot,
        h(
          'ol',
          { class: 'objectives objectives--report' },
          session
            .objectives()
            .map(({ objective, done }) =>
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
                    : h(
                        'span',
                        { class: 'objective__answer' },
                        ' One answer: ',
                        h('code', {}, objective.match === 'regex' ? objective.hint || objective.task : objective.accept[0]),
                      ),
                ),
              ),
            ),
        ),
        h(
          'div',
          { class: 'actions' },
          h(
            'button',
            {
              class: 'btn btn--primary',
              type: 'button',
              onclick: () => {
                store.remove(Keys.lab(saveId));
                session = null;
                renderBriefing();
              },
            },
            'Run it again',
          ),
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
    const grid = h('div', { id: 'lab-list' });
    const renderPublished = () => {
      const shown = catalog.labs.filter((l) => filters.matches(l.tags));
      mount(grid, shown.length ? labGrid(shown, results) : h('p', { class: 'empty' }, 'No labs match.'));
    };
    const filters = tagFilters({
      lists: () => [...catalog.labs, ...Object.values(loadCustomLabs(store))].map((l) => l.tags),
      onChange: () => {
        renderPublished();
        renderOwn(filters);
      },
    });
    mount(
      stage,
      profileCard(loadProfile(store)),
      speedrunCard(),
      dataCards(),
      h('section', { class: 'library lab-group' }, h('h2', { class: 'section-title' }, 'Find a lab'), filters.el),
      grid,
      h('section', { class: 'library lab-group', id: 'your-labs' }),
    );
    filters.refresh();
    renderPublished();
    renderOwn(filters);
  }

  /** Labs made in the lab builder. */
  function renderOwn(filters) {
    const mine = Object.values(loadCustomLabs(store)).map((l) => ({ ...l, objectives: l.objectives.length }));
    const labs = mine.filter((l) => filters.matches(l.tags));
    const results = store.get(Keys.labResults, {}) || {};
    const remove = (l) =>
      h(
        'button',
        {
          class: 'btn btn--danger',
          type: 'button',
          onclick: () => {
            // eslint-disable-next-line no-alert
            if (!window.confirm(`Delete "${l.title}" from this browser? Export it first if you want to keep it.`)) return;
            try {
              deleteCustomLab(store, l.id);
              toast(`Deleted "${l.title}".`, 'success');
              filters.refresh();
              renderOwn(filters);
            } catch (err) {
              toastError(err);
            }
          },
        },
        'Delete',
      );
    const edit = (l) => h('a', { class: 'btn btn--ghost', href: `lab-builder.html?lab=${encodeURIComponent(l.id)}` }, 'Edit');
    // The dialog and what packs a link load with the first press.
    const openShare = (l) =>
      import('../ui/share.js').then(({ openShareDialog }) => openShareDialog(store, 'lab', loadCustomLabs(store)[l.id])).catch(toastError);
    const share = (l) => h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => openShare(l) }, 'Share');
    mount(
      $('#your-labs'),
      h('h2', { class: 'section-title' }, 'Your labs'),
      labs.length
        ? h(
            'div',
            { class: 'deck-grid' },
            labs.map((l) => labCard(l, results[CUSTOM + l.id], { id: CUSTOM + l.id, actions: [edit(l), share(l), remove(l)] })),
          )
        : h(
            'p',
            { class: 'muted' },
            mine.length ? 'None of your labs match.' : 'Write a lab of your own: a scenario, objectives, and files or outputs for the shell. Nothing here yet.',
          ),
      h(
        'p',
        { class: 'actions' },
        h('a', { class: 'btn', href: 'lab-builder.html' }, 'Build a lab'),
        h('a', { class: 'btn btn--ghost', href: 'shared.html' }, 'Open a shared lab'),
      ),
    );
  }

  /** Speed runs have their own page (speedrun.html). */
  function speedrunCard() {
    const { boards } = loadBoards(store.get(Keys.speedrun, null));
    const best = Math.max(
      0,
      ...Object.values(boards)
        .flat()
        .map((r) => r.score),
    );
    return h(
      'section',
      { class: 'library lab-group' },
      h('h2', { class: 'section-title' }, 'Against the clock'),
      h(
        'div',
        { class: 'deck-grid' },
        h(
          'article',
          { class: 'deck-card lab-card panel' },
          h('header', { class: 'deck-card__head' }, h('h3', { class: 'deck-card__title' }, 'Speed run'), h('span', { class: 'deck-card__count' }, '3 lives')),
          h(
            'p',
            { class: 'deck-card__desc' },
            'One task, one command, a few seconds. Climb from pwd to the hard ones, keep the combo going, and beat your own leaderboard.',
          ),
          h(
            'ul',
            { class: 'tags', 'aria-label': 'Tags' },
            ['Linux', 'Windows', 'PowerShell', 'Cisco IOS', 'Git'].map((t) => h('li', { class: 'tag' }, t)),
          ),
          h('p', { class: 'deck-card__score' }, best ? `Best score ${best.toLocaleString('en-US')}` : 'Not attempted'),
          h('div', { class: 'actions' }, h('a', { class: 'btn', href: 'speedrun.html' }, 'Start a run')),
        ),
      ),
    );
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
      h('h2', { class: 'section-title' }, 'Data and math'),
      h(
        'div',
        { class: 'deck-grid' },
        h(
          'article',
          { class: 'deck-card lab-card panel' },
          h(
            'header',
            { class: 'deck-card__head' },
            h('h3', { class: 'deck-card__title' }, 'SQL console'),
            h('span', { class: 'deck-card__count' }, 'real SQLite'),
          ),
          h(
            'p',
            { class: 'deck-card__desc' },
            'Run real SQL on a sample shop database in your browser. Exercises from SELECT to window functions check your answers against the actual rows.',
          ),
          h('ul', { class: 'tags' }, h('li', { class: 'tag' }, 'SQL'), h('li', { class: 'tag' }, 'no clock')),
          h('p', { class: 'deck-card__score' }, solved ? `${solved} exercise${solved === 1 ? '' : 's'} solved` : 'Not attempted'),
          h('div', { class: 'actions' }, h('a', { class: 'btn', href: 'sql.html' }, 'Open console')),
        ),
        h(
          'article',
          { class: 'deck-card lab-card panel' },
          h(
            'header',
            { class: 'deck-card__head' },
            h('h3', { class: 'deck-card__title' }, 'Data dashboard'),
            h('span', { class: 'deck-card__count' }, 'your files too'),
          ),
          h(
            'p',
            { class: 'deck-card__desc' },
            'Open logs, CSV, JSON, Excel, SQLite, Parquet and XML files, then filter and chart them. Nine practice files hide an attack, a broken checkout and more to find.',
          ),
          h('ul', { class: 'tags' }, h('li', { class: 'tag' }, 'Data files'), h('li', { class: 'tag' }, 'no clock')),
          h('p', { class: 'deck-card__score' }, answered ? `${answered} question${answered === 1 ? '' : 's'} solved` : 'Not attempted'),
          h('div', { class: 'actions' }, h('a', { class: 'btn', href: 'data.html' }, 'Open dashboard')),
        ),
        h(
          'article',
          { class: 'deck-card lab-card panel' },
          h(
            'header',
            { class: 'deck-card__head' },
            h('h3', { class: 'deck-card__title' }, 'Math tools'),
            h('span', { class: 'deck-card__count' }, 'exact answers'),
          ),
          h(
            'p',
            { class: 'deck-card__desc' },
            'Type a line of math and see the answer, the steps and the graph: equations, factoring, calculus, matrices, statistics and number theory.',
          ),
          h('ul', { class: 'tags' }, h('li', { class: 'tag' }, 'Math'), h('li', { class: 'tag' }, 'no clock')),
          h('div', { class: 'actions' }, h('a', { class: 'btn', href: 'math.html' }, 'Open the tools')),
        ),
      ),
    );
  }
});
