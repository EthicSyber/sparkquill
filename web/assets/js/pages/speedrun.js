/**
 * Speed run page: speedrun.html lists the ladders, speedrun.html?ladder=<id>
 * plays one (briefing with the leaderboard → run → results).
 * The rules are in core/speedrun.js; this page owns the clock.
 */
import { boot } from '../ui/shell.js';
import { h, mount, $, param } from '../ui/dom.js';
import { showFault, toastError } from '../ui/fault.js';
import { awardPanel } from '../ui/profile.js';
import { showUnlocked } from '../ui/achievements.js';
import { fetchJson } from '../core/decks.js';
import { localDay } from '../core/gamify.js';
import { SITE_NAME } from '../core/site.js';
import { Keys, awardSpeedrun } from '../core/storage.js';
import { COMBOS, LEVEL_NAMES, LEVEL_SECONDS, LIVES, MAX_NAME, SpeedRun, addToBoard, loadBoards, multiplier, validateLadders } from '../core/speedrun.js';

const URL_LADDERS = 'assets/speedrun/ladders.json';
const LOW_SECONDS = 5;
const number = (n) => n.toLocaleString('en-US');

function boardTable(runs, place = null) {
  if (!runs?.length) return h('p', { class: 'muted' }, 'No runs yet. The first one takes the top spot.');
  return h(
    'div',
    { class: 'table-wrap' },
    h(
      'table',
      { class: 'board' },
      h(
        'thead',
        {},
        h(
          'tr',
          {},
          ['#', 'Name', 'Score', 'Solved', 'Combo', 'Day'].map((t) => h('th', { scope: 'col' }, t)),
        ),
      ),
      h(
        'tbody',
        {},
        runs.map((r, i) =>
          h(
            'tr',
            { class: i + 1 === place ? 'is-new' : null },
            [String(i + 1), r.name, number(r.score), String(r.solved), String(r.combo), r.day].map((t) => h('td', {}, t)),
          ),
        ),
      ),
    ),
  );
}

boot(async ({ store }) => {
  const stage = $('#stage');
  let ladders;
  try {
    ({ ladders } = validateLadders(await fetchJson(URL_LADDERS)));
  } catch (err) {
    showFault(err, { container: stage, title: 'Speed run offline', retry: () => window.location.reload(), home: false });
    return;
  }
  const wanted = param('ladder');
  const ladder = ladders.find((l) => l.id === wanted);
  if (ladder) briefing(ladder);
  else index();

  function boards() {
    return loadBoards(store.get(Keys.speedrun, null));
  }

  /* ------------------------------------------------------------- ladders */
  function index() {
    const saved = boards().boards;
    mount(
      stage,
      wanted ? h('p', { class: 'form-error', role: 'alert' }, `There is no ladder called "${wanted}". Pick one of these.`) : null,
      h(
        'div',
        { class: 'deck-grid' },
        ladders.map((l) =>
          h(
            'article',
            { class: 'deck-card lab-card panel' },
            h(
              'header',
              { class: 'deck-card__head' },
              h('h2', { class: 'deck-card__title' }, l.title),
              h('span', { class: 'deck-card__count' }, `${l.rungs.length} commands`),
            ),
            h('p', { class: 'deck-card__desc' }, l.description),
            h(
              'p',
              { class: 'deck-card__score' },
              saved[l.id]?.length ? `Best score ${number(saved[l.id][0].score)} by ${saved[l.id][0].name}` : 'Not attempted',
            ),
            h('div', { class: 'actions' }, h('a', { class: 'btn', href: `speedrun.html?ladder=${encodeURIComponent(l.id)}` }, 'Climb')),
          ),
        ),
      ),
    );
  }

  /* ------------------------------------------------------------ briefing */
  function briefing(l) {
    document.title = `${SITE_NAME} · Speed run · ${l.title}`;
    $('#run-title').textContent = l.title;
    $('#run-lead').textContent = l.description;
    const { name, boards: saved } = boards();
    const nameInput = h('input', { type: 'text', name: 'player', maxlength: String(MAX_NAME), value: name, autocomplete: 'nickname', spellcheck: 'false' });
    const practice = h('input', { type: 'checkbox', name: 'practice' });
    const rule = (...parts) => h('li', {}, ...parts);
    mount(
      stage,
      h(
        'form',
        {
          class: 'panel run-brief',
          onsubmit: (e) => {
            e.preventDefault();
            play(l, nameInput.value, practice.checked);
          },
        },
        h('h2', { class: 'section-title' }, 'How it works'),
        h(
          'ul',
          { class: 'run-rules' },
          rule(
            `Read the task, type one command, press Enter. ${l.rungs.length} commands on 4 levels, with ${LEVEL_SECONDS.join(', ')} seconds for each command.`,
          ),
          rule(
            `A right answer scores 100 × its level, plus 5 for every second left. ${[...COMBOS]
              .reverse()
              .map(([need, times]) => `${need} in a row ×${times}`)
              .join(', ')}.`,
          ),
          rule('A wrong answer ends the combo, but you can try again while the clock runs.'),
          rule(`Running out of time or skipping costs one of your ${LIVES} lives, and shows the answer.`),
        ),
        h('label', { class: 'field' }, h('span', { class: 'field__label' }, 'Name for the leaderboard'), nameInput),
        h('label', { class: 'toggle' }, practice, h('span', {}, 'Practice: no clock, no leaderboard')),
        h(
          'div',
          { class: 'actions' },
          h('button', { class: 'btn btn--primary', type: 'submit' }, 'Start the clock'),
          h('a', { class: 'btn btn--ghost', href: 'speedrun.html' }, 'All ladders'),
        ),
      ),
      h(
        'section',
        { class: 'library' },
        h('h2', { class: 'section-title' }, 'Leaderboard'),
        h('p', { class: 'muted' }, 'Saved in this browser only.'),
        boardTable(saved[l.id]),
      ),
    );
  }

  /* ----------------------------------------------------------------- run */
  function play(l, name, practice) {
    const run = new SpeedRun(l, { practice });
    let deadline = 0;
    let ticker = null;
    let paused = false; // showing a missed answer

    const stat = (label) => {
      const value = h('strong', { class: 'run-stat__value' });
      return { value, el: h('p', { class: 'run-stat' }, h('span', { class: 'run-stat__label' }, label), value) };
    };
    const score = stat('Score');
    const combo = stat('Combo');
    const lives = stat('Lives');
    const rungNo = stat('Command');
    const clockValue = h('span', { class: 'countdown__value' });
    const clockFill = h('span', { class: 'countdown__fill' });
    const clock = h(
      'div',
      { class: 'countdown run-clock', role: 'timer', 'aria-label': 'Seconds left' },
      clockValue,
      h('span', { class: 'countdown__track', 'aria-hidden': 'true' }, clockFill),
    );
    const level = h('p', { class: 'eyebrow' });
    const task = h('h2', { class: 'run-task', id: 'run-task' });
    const reply = h('p', { class: 'run-reply', role: 'status' });
    const input = h('input', {
      class: 'term__input',
      id: 'run-input',
      type: 'text',
      autocomplete: 'off',
      autocapitalize: 'off',
      autocorrect: 'off',
      spellcheck: 'false',
      enterkeyhint: 'send',
      maxlength: '400',
      'aria-labelledby': 'run-task',
    });
    const promptEl = h('span', { class: 'term__prompt' });
    const line = h(
      'form',
      { class: ['term', `term--${l.shell}`, 'run-term'], onsubmit: submit },
      h('div', { class: 'term__line' }, h('label', { class: 'term__label', for: 'run-input' }, promptEl), input),
    );
    const skip = h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => miss('skip') }, 'Skip (costs a life)');
    const next = h('button', { class: 'btn btn--primary', type: 'button', hidden: true, onclick: proceed }, 'Next command');
    const stop = h('button', { class: 'btn btn--ghost', type: 'button', onclick: finish }, 'Stop');
    const log = h('ol', { class: 'run-log', 'aria-label': 'Commands so far' });

    mount(
      stage,
      h('div', { class: 'run-hud panel' }, score.el, combo.el, lives.el, rungNo.el),
      h(
        'section',
        { class: 'panel run-card' },
        h('div', { class: 'run-card__top' }, level, practice ? null : clock),
        task,
        line,
        reply,
        h('div', { class: 'actions' }, next, skip, stop),
      ),
      log,
    );
    window.addEventListener('pagehide', stopClock, { once: true });
    proceed();

    function stopClock() {
      clearInterval(ticker);
      ticker = null;
    }

    function secondsLeft() {
      return Math.max(0, (deadline - performance.now()) / 1000);
    }

    function hud() {
      const times = multiplier(run.combo);
      score.value.textContent = number(run.score);
      combo.value.textContent = times > 1 ? `${run.combo} ×${times}` : String(run.combo);
      combo.el.classList.toggle('is-hot', times > 1);
      lives.value.textContent = '♥'.repeat(run.lives) + '♡'.repeat(LIVES - run.lives);
      lives.value.setAttribute('aria-label', `${run.lives} of ${LIVES}`);
      lives.value.setAttribute('role', 'img');
      rungNo.value.textContent = `${Math.min(run.index + 1, run.rungs.length)}/${run.rungs.length}`;
    }

    /** Show the next command and start its clock, or end the run. */
    function proceed() {
      if (run.over) {
        finish();
        return;
      }
      paused = false;
      hud();
      const { rung } = run;
      level.textContent = `// level ${rung.level} · ${LEVEL_NAMES[rung.level - 1]}`;
      task.textContent = rung.task;
      promptEl.textContent = `${rung.prompt || l.prompt} `;
      input.value = '';
      input.readOnly = false;
      next.hidden = true;
      skip.hidden = false;
      input.focus({ preventScroll: true });
      if (stage.getBoundingClientRect().top < 0) stage.scrollIntoView({ block: 'start' });
      if (practice) return;
      deadline = performance.now() + run.seconds * 1000;
      const total = run.seconds;
      const tick = () => {
        const left = secondsLeft();
        clockValue.textContent = `${Math.ceil(left)}s`;
        clockFill.style.width = `${(left / total) * 100}%`;
        clock.classList.toggle('is-low', left <= LOW_SECONDS);
        if (left <= 0) miss('timeout');
      };
      stopClock();
      ticker = setInterval(tick, 100);
      tick();
    }

    function say(kind, ...parts) {
      reply.className = `run-reply is-${kind}`;
      mount(reply, ...parts);
    }

    function submit(event) {
      event.preventDefault();
      if (paused) {
        proceed();
        return;
      }
      if (run.over || !input.value.trim()) return;
      const { rung } = run;
      const typed = input.value.trim();
      const out = run.answer(typed, practice ? 0 : secondsLeft());
      if (out.result === 'wrong') {
        say('wrong', h('code', {}, typed), ' is not it. Try again.');
        input.select();
        hud();
        return;
      }
      stopClock();
      say('right', `+${number(out.points)}${out.multiplier > 1 ? ` (×${out.multiplier})` : ''} · `, rung.note);
      addToLog(rung, true, typed);
      proceed();
    }

    /** Time ran out, or the player skipped: show the answer and wait for Enter. */
    function miss(result) {
      if (paused || run.over) return;
      stopClock();
      const { rung } = run;
      const { answer } = run.miss(result);
      paused = true;
      addToLog(rung, false, answer);
      hud();
      say('miss', result === 'timeout' ? 'Out of time. ' : 'Skipped. ', 'One answer: ', h('code', {}, answer), ` · ${rung.note}`);
      input.readOnly = true;
      skip.hidden = true;
      next.hidden = false;
      next.textContent = run.over ? 'See the results' : 'Next command';
      next.focus({ preventScroll: true });
    }

    function addToLog(rung, right, command) {
      log.prepend(
        h(
          'li',
          { class: right ? 'is-right' : 'is-miss' },
          h('span', { 'aria-hidden': 'true' }, right ? '✓ ' : '✗ '),
          h('span', { class: 'visually-hidden' }, right ? 'Right: ' : 'Missed: '),
          h('code', {}, command),
          h('span', { class: 'muted' }, ` ${rung.task}`),
        ),
      );
    }

    function finish() {
      stopClock();
      paused = true;
      results(l, run, name);
    }
  }

  /* ------------------------------------------------------------- results */
  function results(l, run, name) {
    const r = run.results();
    let place = null;
    let award = null;
    let state = boards();
    try {
      ({ state, place } = addToBoard(state, r, name, localDay()));
      store.set(Keys.speedrun, state);
      if (r.solved) award = awardSpeedrun(store, r);
    } catch (err) {
      toastError(err);
    }
    const achievementSlot = h('div', { 'aria-live': 'polite' });
    if (award) showUnlocked(achievementSlot, store);
    const title = r.clean ? 'FLAWLESS CLIMB' : r.cleared ? 'TOP OF THE LADDER' : r.lives === 0 ? 'OUT OF LIVES' : 'RUN STOPPED';
    const heading = h('p', { class: ['results__score', r.cleared ? 'is-good' : 'is-mid'], tabindex: '-1' }, number(r.score));
    mount(
      stage,
      h(
        'section',
        { class: 'panel results' },
        h('h2', { class: 'results__eyebrow' }, title),
        heading,
        h(
          'p',
          { class: 'results__line' },
          `${r.solved} of ${r.total} commands · best combo ${r.bestCombo} · ${r.wrong} wrong ${r.wrong === 1 ? 'try' : 'tries'}`,
        ),
        place ? h('p', { class: 'run-place' }, place === 1 ? 'New top score on your leaderboard.' : `Number ${place} on your leaderboard.`) : null,
        r.practice ? h('p', { class: 'muted' }, 'A practice run does not go on the leaderboard.') : null,
        award ? awardPanel(award) : null,
        achievementSlot,
        r.missed.length
          ? h(
              'div',
              { class: 'review' },
              h('h3', {}, 'Learn these for the next run'),
              h(
                'ul',
                { class: 'run-log' },
                r.missed.map((m) => h('li', { class: 'is-miss' }, h('code', {}, m.accept[0]), h('span', { class: 'muted' }, ` ${m.task}`))),
              ),
            )
          : null,
        h(
          'div',
          { class: 'actions' },
          h('button', { class: 'btn btn--primary', type: 'button', onclick: () => play(l, name, run.practice) }, 'Run it again'),
          h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => briefing(l) }, 'Change the settings'),
          h('a', { class: 'btn btn--ghost', href: 'speedrun.html' }, 'All ladders'),
        ),
      ),
      h('section', { class: 'library' }, h('h2', { class: 'section-title' }, 'Leaderboard'), boardTable(state.boards[l.id], place)),
    );
    heading.focus({ preventScroll: true });
    stage.scrollIntoView({ block: 'start' });
  }
});
