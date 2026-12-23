/** Play page (play.html?deck=<id>): setup → questions → results. */
import { VERSION, boot } from '../ui/shell.js';
import { h, mount, $, param, richText, exhibit, DIFFICULTY_LABEL } from '../ui/dom.js';
import { showFault, toastError } from '../ui/fault.js';
import { loadDeck } from '../core/decks.js';
import { QuizSession, deckCategories, deckDifficulties } from '../core/engine.js';
import { answerIds } from '../core/schema.js';
import { trim, caseSensitiveFor, MAX_INPUT } from '../core/matching.js';
import { Keys, awardQuiz, recordResult } from '../core/storage.js';
import { awardPanel } from '../ui/profile.js';
import { isSparkQuillError } from '../core/errors.js';
import { reportUrl } from '../core/report.js';

const KEYS = '12345678';

const LANGUAGE_LABEL = {
  'cisco-ios': 'Cisco IOS',
  bash: 'Bash',
  powershell: 'PowerShell',
  python: 'Python',
  csharp: 'C#',
  javascript: 'JavaScript',
  html: 'HTML',
  css: 'CSS',
  sql: 'SQL',
  kql: 'KQL',
  text: 'Text',
};
const DEFAULT_SHELL = { 'cisco-ios': 'Router#', bash: '$', powershell: 'PS>', python: '>>>', csharp: '>', javascript: '>', sql: 'SQL>', kql: 'KQL>' };

/** How the right answer reads for a typed question (regex patterns are labelled as such). */
function acceptedText(question) {
  return question.match === 'regex' ? `pattern ${question.accept.join('  |  ')}` : question.accept.join('  |  ');
}

boot(async ({ store }) => {
  const stage = $('#stage');
  const deckId = param('deck');
  /** play.html?deck=…&category=… (a lesson's "Quiz on this lesson" link) preselects that category. */
  const presetCategory = param('category') || '';
  const sessionKey = Keys.session(deckId || '');

  mount(stage, h('p', { class: 'loading' }, 'Loading deck…'));
  const { deck } = await loadDeck(deckId, { store });
  document.title = `${deck.title} · SparkQuill`;
  $('#deck-title').textContent = deck.title;
  $('#deck-meta').textContent = `${deck.questions.length} questions${deck.description ? ` · ${deck.description}` : ''}`;

  let session = null;
  let keyHandler = null;
  let timer = null;
  /** Lessons already shown on this page, by question id, so Back/redraws don't repeat them. */
  const lessonSeen = new Set();
  const hasLessons = deck.questions.some((q) => q.lesson);
  const hasTimers = deck.questions.some((q) => q.timeLimit);

  /** Published decks only: nobody else can fix a deck that lives in your browser. */
  function reportLink(question) {
    if (deckId.startsWith('custom:')) return null;
    return h(
      'p',
      { class: 'report-link' },
      h(
        'a',
        { href: reportUrl(deck, question, VERSION), target: '_blank', rel: 'noopener noreferrer' },
        'Report a problem with this question',
        h('span', { class: 'visually-hidden' }, ' (opens GitHub in a new tab)'),
      ),
    );
  }

  function stopTimer() {
    if (timer) clearInterval(timer);
    timer = null;
  }

  /**
   * Count down `limit` seconds into `el`. Calls onTimeout once at zero.
   * Returns a function giving the seconds used so far.
   */
  function startTimer(limit, el, onTimeout) {
    stopTimer();
    const started = performance.now();
    const elapsed = () => (performance.now() - started) / 1000;
    const label = el.querySelector('.countdown__value');
    const fill = el.querySelector('.countdown__fill');
    const live = el.querySelector('.countdown__live');
    let announced = false;
    const tick = () => {
      const left = Math.max(0, limit - elapsed());
      const whole = Math.ceil(left);
      label.textContent = `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, '0')}`;
      fill.style.setProperty('width', `${(left / limit) * 100}%`);
      el.classList.toggle('is-low', left <= Math.min(10, limit / 3));
      if (!announced && left <= 10 && limit > 10) {
        announced = true;
        live.textContent = '10 seconds left';
      }
      if (left <= 0) {
        stopTimer();
        onTimeout();
      }
    };
    tick();
    timer = setInterval(tick, 200);
    return elapsed;
  }

  /** The HUD countdown for a timed question. */
  function countdown(limit) {
    return h(
      'div',
      { class: 'countdown', role: 'timer', 'aria-label': `Time limit ${limit} seconds` },
      h('span', { class: 'countdown__icon', 'aria-hidden': 'true' }, '⏱'),
      h('strong', { class: 'countdown__value' }, ''),
      h('span', { class: 'countdown__track', 'aria-hidden': 'true' }, h('span', { class: 'countdown__fill' })),
      h('span', { class: 'visually-hidden countdown__live', 'aria-live': 'assertive' }),
    );
  }

  function timeOutVerdict(text) {
    return h('div', { class: 'verdict verdict--fail' }, h('strong', {}, 'TIME OUT'), h('span', {}, ` ${text}`));
  }

  function setKeys(fn) {
    if (keyHandler) document.removeEventListener('keydown', keyHandler);
    keyHandler = fn;
    if (fn) document.addEventListener('keydown', fn);
  }

  function save() {
    try {
      if (session && !session.isComplete) store.set(sessionKey, session.toJSON());
      else store.remove(sessionKey);
    } catch (err) {
      toastError(err);
    }
  }

  function guard(fn) {
    return (...args) => {
      try {
        return fn(...args);
      } catch (err) {
        if (isSparkQuillError(err) && err.code === 'SQ_QUIZ_ANSWER_INVALID') return toastError(err);
        showFault(err, { container: stage, retry: () => renderSetup() });
        return undefined;
      }
    };
  }

  /* ---------------------------------------------------------------- setup */
  function renderSetup() {
    setKeys(null);
    stopTimer();
    const saved = store.get(sessionKey);
    let resumable = null;
    if (saved) {
      try {
        resumable = QuizSession.restore(deck, saved);
      } catch {
        store.remove(sessionKey);
      }
    }

    const difficulties = deckDifficulties(deck);
    const categories = deckCategories(deck);
    const counts = [10, 20, 30, 50].filter((n) => n < deck.questions.length);

    const form = h(
      'form',
      { class: 'setup panel', novalidate: true },
      h('h2', { class: 'panel__title' }, 'Configure run'),
      h(
        'div',
        { class: 'field-grid' },
        h(
          'label',
          { class: 'field' },
          h('span', { class: 'field__label' }, 'Questions'),
          h(
            'select',
            { name: 'limit' },
            counts.map((n) => h('option', { value: String(n) }, String(n))),
            h('option', { value: '', selected: true }, `All (${deck.questions.length})`),
          ),
        ),
        difficulties.length > 1
          ? h(
              'label',
              { class: 'field' },
              h('span', { class: 'field__label' }, 'Difficulty'),
              h(
                'select',
                { name: 'difficulty' },
                h('option', { value: '' }, 'Any'),
                difficulties.map((d) => h('option', { value: d }, DIFFICULTY_LABEL[d])),
              ),
            )
          : null,
        categories.length > 1
          ? h(
              'label',
              { class: 'field' },
              h('span', { class: 'field__label' }, 'Category'),
              h(
                'select',
                { name: 'category' },
                h('option', { value: '' }, 'Any'),
                categories.map((c) => h('option', { value: c, selected: c === presetCategory }, c)),
              ),
            )
          : null,
      ),
      h(
        'div',
        { class: 'toggles' },
        h('label', { class: 'toggle' }, h('input', { type: 'checkbox', name: 'shuffleQuestions', checked: true }), h('span', {}, 'Shuffle questions')),
        h('label', { class: 'toggle' }, h('input', { type: 'checkbox', name: 'shuffleChoices', checked: true }), h('span', {}, 'Shuffle answers')),
        hasLessons
          ? h('label', { class: 'toggle' }, h('input', { type: 'checkbox', name: 'lessons', checked: true }), h('span', {}, 'Lesson before each question'))
          : null,
        hasTimers
          ? h(
              'label',
              { class: 'toggle' },
              h('input', { type: 'checkbox', name: 'timed', checked: true }),
              h('span', {}, 'Timed challenge (countdown per question)'),
            )
          : null,
      ),
      h('p', { class: 'form-error', role: 'alert', hidden: true }),
      h(
        'div',
        { class: 'actions' },
        h('button', { class: 'btn btn--primary', type: 'submit' }, 'Start run'),
        resumable
          ? h(
              'button',
              {
                class: 'btn',
                type: 'button',
                onclick: guard(() => {
                  session = resumable;
                  renderQuestion();
                }),
              },
              `Resume (${resumable.index + (resumable.isAnswered ? 1 : 0)}/${resumable.total} answered)`,
            )
          : null,
      ),
    );

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const data = new FormData(form);
      const limit = data.get('limit') ? Number(data.get('limit')) : undefined;
      const errorBox = form.querySelector('.form-error');
      try {
        lessonSeen.clear();
        session = QuizSession.create(deck, {
          limit,
          difficulty: data.get('difficulty') || undefined,
          category: data.get('category') || undefined,
          shuffleQuestions: data.get('shuffleQuestions') === 'on',
          shuffleChoices: data.get('shuffleChoices') === 'on',
          lessons: data.get('lessons') === 'on',
          timed: data.get('timed') === 'on',
        });
      } catch (err) {
        if (!isSparkQuillError(err)) throw err;
        errorBox.textContent = err.userMessage;
        errorBox.hidden = false;
        return;
      }
      save();
      renderQuestion();
    });

    mount(stage, form);
    form.querySelector('select, button')?.focus();
  }

  /* ------------------------------------------------------------- question */
  function renderQuestion() {
    stopTimer();
    const now = session.current();
    if (now.question.lesson && session.lessons && !now.response && !lessonSeen.has(now.question.id)) return renderLesson();
    if (now.question.type === 'command') return renderCommand();
    const { number, total, question, response } = now;
    const limit = response ? null : session.timeLimit(question);
    const clock = limit ? countdown(limit) : null;
    let elapsed = () => 0;
    const multi = question.type === 'multi-select';
    const inputType = multi ? 'checkbox' : 'radio';
    const answered = Boolean(response);

    const choiceEls = question.choices.map((choice, i) =>
      h(
        'label',
        { class: 'choice', dataset: { choice: choice.id } },
        h('input', { type: inputType, name: 'choice', value: choice.id, disabled: answered }),
        h('span', { class: 'choice__key', 'aria-hidden': 'true' }, KEYS[i] || ''),
        h('span', { class: 'choice__text' }, choice.text),
      ),
    );

    const submitBtn = h('button', { class: 'btn btn--primary', type: 'submit', disabled: true }, 'Lock in');
    const feedback = h('div', { class: 'feedback', 'aria-live': 'polite' });
    const form = h(
      'form',
      { class: 'question-form', novalidate: true },
      h('fieldset', { class: 'choices' }, h('legend', { class: 'visually-hidden' }, multi ? 'Choose all that apply' : 'Choose one answer'), choiceEls),
      feedback,
      h('div', { class: 'actions' }, submitBtn, h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => renderSetup() }, 'Pause')),
    );

    const selected = () => [...form.querySelectorAll('input[name="choice"]:checked')].map((i) => i.value);
    form.addEventListener('change', () => {
      if (!answered) submitBtn.disabled = selected().length === 0;
    });

    function showOutcome(result) {
      stopTimer();
      clock?.remove();
      const correctIds = result.answer;
      for (const el of choiceEls) {
        const id = el.dataset.choice;
        const input = el.querySelector('input');
        input.disabled = true;
        input.checked = result.choiceIds.includes(id);
        if (correctIds.includes(id)) el.classList.add(result.choiceIds.includes(id) ? 'is-correct' : 'is-missed');
        else if (result.choiceIds.includes(id)) el.classList.add('is-wrong');
      }
      const rightText = correctIds.map((id) => question.choices.find((c) => c.id === id)?.text).join(' + ');
      mount(
        feedback,
        result.timedOut
          ? timeOutVerdict(`The clock ran out. Correct answer: ${rightText}`)
          : h(
              'div',
              { class: ['verdict', result.correct ? 'verdict--ok' : 'verdict--fail'] },
              h('strong', {}, result.correct ? 'ACCESS GRANTED' : 'ACCESS DENIED'),
              h('span', {}, result.correct ? ' Correct.' : ` Correct answer: ${rightText}`),
            ),
        result.explanation ? richText(result.explanation, 'rich explanation') : null,
        reportLink(question),
      );
      const last = session.index + 1 >= session.total;
      submitBtn.textContent = last ? 'View results' : 'Next question';
      submitBtn.disabled = false;
      submitBtn.focus();
      $('#hud-score').textContent = String(session.score);
    }

    form.addEventListener(
      'submit',
      guard((event) => {
        event.preventDefault();
        if (!session.isAnswered) {
          const result = session.answer(multi ? selected() : selected()[0], { elapsed: elapsed() });
          save();
          showOutcome(result);
        } else {
          const more = session.next();
          save();
          if (more) renderQuestion();
          else renderResults();
        }
      }),
    );

    setKeys((event) => {
      if (event.target.closest('select, textarea, input[type="text"]') || event.metaKey || event.ctrlKey || event.altKey) return;
      const n = KEYS.indexOf(event.key);
      if (n >= 0 && choiceEls[n] && !session.isAnswered) {
        const input = choiceEls[n].querySelector('input');
        input.checked = multi ? !input.checked : true;
        input.dispatchEvent(new Event('change', { bubbles: true }));
        event.preventDefault();
      } else if (event.key === 'Enter' && !submitBtn.disabled && event.target.tagName !== 'BUTTON') {
        form.requestSubmit(submitBtn);
        event.preventDefault();
      }
    });

    const pct = Math.round(((number - 1) / total) * 100);
    mount(
      stage,
      h(
        'section',
        { class: 'quiz panel', 'aria-labelledby': 'q-prompt' },
        h(
          'div',
          { class: 'hud' },
          h('span', { class: 'hud__item' }, 'Q ', h('strong', {}, `${number}/${total}`)),
          h('span', { class: 'hud__item' }, 'Score ', h('strong', { id: 'hud-score' }, String(session.score))),
          h(
            'div',
            {
              class: 'meter',
              role: 'progressbar',
              'aria-valuemin': '0',
              'aria-valuemax': String(total),
              'aria-valuenow': String(number - 1),
              'aria-label': 'Progress',
            },
            h('span', { class: 'meter__fill', style: { width: `${pct}%` } }),
          ),
          clock,
        ),
        h(
          'ul',
          { class: 'tags' },
          question.category ? h('li', { class: 'tag' }, question.category) : null,
          question.difficulty ? h('li', { class: `tag tag--${question.difficulty}` }, DIFFICULTY_LABEL[question.difficulty]) : null,
          multi ? h('li', { class: 'tag tag--warn' }, `Select ${answerIds(question).length}`) : null,
        ),
        h('div', { id: 'q-prompt', class: 'prompt', tabindex: '-1' }, richText(question.prompt)),
        question.code ? exhibit(question.code) : null,
        form,
        h(
          'p',
          { class: 'kbd-hint' },
          'Keys: ',
          h('kbd', {}, '1'),
          '–',
          h('kbd', {}, String(Math.min(question.choices.length, 8))),
          ' select · ',
          h('kbd', {}, 'Enter'),
          ' lock in / next',
        ),
      ),
    );
    if (answered) {
      showOutcome({
        correct: response.correct,
        choiceIds: response.choiceIds,
        answer: answerIds(question),
        explanation: question.explanation,
        timedOut: response.timedOut,
      });
    } else {
      document.getElementById('q-prompt')?.focus({ preventScroll: true });
      if (clock) {
        elapsed = startTimer(
          limit,
          clock,
          guard(() => {
            if (session.isAnswered) return;
            const result = session.timeout();
            save();
            showOutcome(result);
          }),
        );
      }
    }
    if (stage.getBoundingClientRect().top < 0) stage.scrollIntoView({ block: 'start' });
  }

  /* ---------------------------------------------------------------- lesson */
  function renderLesson() {
    setKeys(null);
    const { number, total, question } = session.current();
    const limit = session.timeLimit(question);
    const go = guard(() => {
      lessonSeen.add(question.id);
      renderQuestion();
    });
    const button = h('button', { class: 'btn btn--primary', type: 'button', onclick: go }, limit ? `Start the clock (${limit}s)` : 'Show the question');
    mount(
      stage,
      h(
        'section',
        { class: 'quiz panel lesson', 'aria-labelledby': 'lesson-title' },
        h(
          'div',
          { class: 'hud' },
          h('span', { class: 'hud__item' }, 'Q ', h('strong', {}, `${number}/${total}`)),
          h('span', { class: 'hud__item' }, 'Score ', h('strong', {}, String(session.score))),
        ),
        h('p', { class: 'lesson__eyebrow', id: 'lesson-title', tabindex: '-1' }, 'BRIEFING'),
        h(
          'ul',
          { class: 'tags' },
          question.category ? h('li', { class: 'tag' }, question.category) : null,
          limit ? h('li', { class: 'tag tag--warn' }, `Timed: ${limit}s`) : null,
        ),
        richText(question.lesson, 'rich lesson__body'),
        limit ? h('p', { class: 'lesson__note' }, `Read it, then start. The question comes next and you get ${limit} seconds.`) : null,
        h('div', { class: 'actions' }, button, h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => renderSetup() }, 'Pause')),
        h('p', { class: 'kbd-hint' }, h('kbd', {}, 'Enter'), ' continue'),
      ),
    );
    button.focus({ preventScroll: true });
    if (stage.getBoundingClientRect().top < 0) stage.scrollIntoView({ block: 'start' });
    return undefined;
  }

  /* ------------------------------------------------- typed answer question */
  function quizFrame(number, total, question, tags, body, hint, clock = null) {
    const pct = Math.round(((number - 1) / total) * 100);
    return h(
      'section',
      { class: 'quiz panel', 'aria-labelledby': 'q-prompt' },
      h(
        'div',
        { class: 'hud' },
        h('span', { class: 'hud__item' }, 'Q ', h('strong', {}, `${number}/${total}`)),
        h('span', { class: 'hud__item' }, 'Score ', h('strong', { id: 'hud-score' }, String(session.score))),
        h(
          'div',
          {
            class: 'meter',
            role: 'progressbar',
            'aria-valuemin': '0',
            'aria-valuemax': String(total),
            'aria-valuenow': String(number - 1),
            'aria-label': 'Progress',
          },
          h('span', { class: 'meter__fill', style: { width: `${pct}%` } }),
        ),
        clock,
      ),
      h(
        'ul',
        { class: 'tags' },
        question.category ? h('li', { class: 'tag' }, question.category) : null,
        question.difficulty ? h('li', { class: `tag tag--${question.difficulty}` }, DIFFICULTY_LABEL[question.difficulty]) : null,
        tags,
      ),
      h('div', { id: 'q-prompt', class: 'prompt', tabindex: '-1' }, richText(question.prompt)),
      question.code ? exhibit(question.code) : null,
      body,
      h('p', { class: 'kbd-hint' }, hint),
    );
  }

  function renderCommand() {
    setKeys(null);
    const { number, total, question, response } = session.current();
    const answered = Boolean(response);
    const shell = question.shell || DEFAULT_SHELL[question.language] || '>';
    const limit = answered ? null : session.timeLimit(question);
    const clock = limit ? countdown(limit) : null;
    let elapsed = () => 0;

    const input = h('input', {
      class: 'terminal__input',
      type: 'text',
      name: 'typed',
      id: 'typed-answer',
      autocomplete: 'off',
      autocapitalize: 'off',
      autocorrect: 'off',
      spellcheck: 'false',
      maxlength: String(MAX_INPUT),
      'aria-label': 'Your answer',
      disabled: answered,
    });
    const terminal = h(
      'div',
      { class: 'terminal' },
      h(
        'div',
        { class: 'terminal__bar', 'aria-hidden': 'true' },
        h('span', { class: 'terminal__dots' }),
        h('span', { class: 'terminal__lang' }, LANGUAGE_LABEL[question.language] || 'Terminal'),
      ),
      h('label', { class: 'terminal__line', for: 'typed-answer' }, h('span', { class: 'terminal__shell' }, shell), input),
    );
    const submitBtn = h('button', { class: 'btn btn--primary', type: 'submit', disabled: true }, 'Run');
    const feedback = h('div', { class: 'feedback', 'aria-live': 'polite' });
    const form = h(
      'form',
      { class: 'question-form', novalidate: true, autocomplete: 'off' },
      terminal,
      feedback,
      h('div', { class: 'actions' }, submitBtn, h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => renderSetup() }, 'Pause')),
    );

    input.addEventListener('input', () => {
      if (!session.isAnswered) submitBtn.disabled = !trim(input.value);
    });

    function showOutcome(result) {
      stopTimer();
      clock?.remove();
      input.value = result.input || input.value;
      input.disabled = true;
      terminal.classList.add(result.correct ? 'is-correct' : 'is-wrong');
      const late = result.timedOut && result.input;
      mount(
        feedback,
        result.timedOut
          ? timeOutVerdict(late ? 'That took longer than the limit, so it does not count.' : 'The clock ran out before you ran a command.')
          : h(
              'div',
              { class: ['verdict', result.correct ? 'verdict--ok' : 'verdict--fail'] },
              h('strong', {}, result.correct ? 'ACCESS GRANTED' : 'ACCESS DENIED'),
              h('span', {}, result.correct ? ' Correct.' : ' Not accepted.'),
            ),
        h(
          'p',
          { class: 'accepted' },
          h(
            'span',
            { class: 'accepted__label' },
            question.match === 'regex' ? 'Accepted pattern (regex): ' : question.accept.length > 1 ? 'Accepted answers: ' : 'Accepted answer: ',
          ),
          question.accept.map((a) => h('code', { class: 'accepted__item' }, a)),
        ),
        result.explanation ? richText(result.explanation, 'rich explanation') : null,
        reportLink(question),
      );
      const last = session.index + 1 >= session.total;
      submitBtn.textContent = last ? 'View results' : 'Next question';
      submitBtn.disabled = false;
      submitBtn.focus();
      $('#hud-score').textContent = String(session.score);
    }

    form.addEventListener(
      'submit',
      guard((event) => {
        event.preventDefault();
        if (!session.isAnswered) {
          const result = session.answer(input.value, { elapsed: elapsed() });
          save();
          showOutcome(result);
        } else {
          const more = session.next();
          save();
          if (more) renderQuestion();
          else renderResults();
        }
      }),
    );

    const mode = question.match || 'command';
    const caseNote = caseSensitiveFor(mode, question.caseSensitive) ? 'Case matters.' : 'Case is ignored.';
    const modeHint = {
      command: `Extra spaces are ignored. ${caseNote}`,
      abbrev: `Abbreviations like "sh ip int br" work. ${caseNote}`,
      code: `Spaces around symbols are ignored. ${caseNote}`,
      exact: `Must match exactly, apart from outer spaces. ${caseNote}`,
      regex: `Several forms are accepted. ${caseNote}`,
    };
    mount(
      stage,
      quizFrame(
        number,
        total,
        question,
        h('li', { class: 'tag tag--warn' }, 'Type the answer'),
        form,
        [modeHint[mode], ' ', h('kbd', {}, 'Enter'), ' run / next'],
        clock,
      ),
    );
    if (answered) showOutcome({ correct: response.correct, input: response.input, explanation: question.explanation, timedOut: response.timedOut });
    else {
      input.focus({ preventScroll: true });
      if (clock) {
        elapsed = startTimer(
          limit,
          clock,
          guard(() => {
            if (session.isAnswered) return;
            const result = session.timeout();
            save();
            showOutcome(result);
          }),
        );
      }
    }
    if (stage.getBoundingClientRect().top < 0) stage.scrollIntoView({ block: 'start' });
    return undefined;
  }

  /* -------------------------------------------------------------- results */
  function renderResults() {
    setKeys(null);
    stopTimer();
    const r = session.results();
    let award = null;
    try {
      recordResult(store, { ...r, deckId: deckId });
      award = awardQuiz(store, r.score, r.total);
    } catch (err) {
      toastError(err);
    }
    const verdict =
      r.percent >= 90
        ? 'Root access achieved.'
        : r.percent >= 75
          ? 'Firewall breached.'
          : r.percent >= 50
            ? 'Partial intrusion.'
            : 'Connection refused. Reboot and retry.';

    const bars = (title, bucket, labels = {}) =>
      Object.keys(bucket).length > 1
        ? h(
            'section',
            { class: 'breakdown' },
            h('h3', {}, title),
            Object.entries(bucket)
              .sort((a, b) => a[1].correct / a[1].total - b[1].correct / b[1].total)
              .map(([key, v]) => {
                const pct = Math.round((v.correct / v.total) * 100);
                return h(
                  'div',
                  { class: 'bar' },
                  h('span', { class: 'bar__label' }, labels[key] || key),
                  h('span', { class: 'bar__track' }, h('span', { class: 'bar__fill', style: { width: `${pct}%` } })),
                  h('span', { class: 'bar__value' }, `${v.correct}/${v.total}`),
                );
              }),
          )
        : null;

    const settings = r.settings || {};
    mount(
      stage,
      h(
        'section',
        { class: 'results panel' },
        h('h2', { class: 'results__eyebrow' }, 'RUN COMPLETE'),
        h('p', { class: ['results__score', r.percent >= 75 ? 'is-good' : r.percent >= 50 ? 'is-mid' : 'is-bad'] }, `${r.percent}%`),
        h('p', { class: 'results__line' }, `${r.score} of ${r.total} correct. ${verdict}`),
        r.timedOut
          ? h(
              'p',
              { class: 'results__line results__timeouts' },
              `${r.timedOut} ran out of time. Turn timers off in the run settings to practise without the clock.`,
            )
          : null,
        award ? awardPanel(award) : null,
        h(
          'div',
          { class: 'actions' },
          h(
            'button',
            {
              class: 'btn btn--primary',
              type: 'button',
              onclick: guard(() => {
                lessonSeen.clear();
                session = QuizSession.create(deck, {
                  ...settings,
                  limit: settings.limit || undefined,
                  difficulty: settings.difficulty || undefined,
                  category: settings.category || undefined,
                });
                save();
                renderQuestion();
              }),
            },
            'Run again',
          ),
          r.missed.length
            ? h(
                'button',
                {
                  class: 'btn',
                  type: 'button',
                  onclick: guard(() => {
                    lessonSeen.clear();
                    session = QuizSession.create(deck, {
                      questionIds: r.missed.map((m) => m.question.id),
                      shuffleChoices: settings.shuffleChoices !== false,
                      timed: settings.timed !== false,
                      lessons: settings.lessons !== false,
                    });
                    save();
                    renderQuestion();
                  }),
                },
                `Retry ${r.missed.length} missed`,
              )
            : null,
          h('a', { class: 'btn btn--ghost', href: 'quizzes.html' }, 'All quizzes'),
        ),
        bars('By category', r.byCategory),
        bars('By difficulty', r.byDifficulty, DIFFICULTY_LABEL),
        r.missed.length
          ? h(
              'section',
              { class: 'review' },
              h('h3', {}, `Review (${r.missed.length})`),
              r.missed.map((m) =>
                h(
                  'details',
                  { class: 'review__item' },
                  h('summary', {}, m.question.prompt.split('\n')[0]),
                  richText(m.question.prompt),
                  m.question.code ? exhibit(m.question.code) : null,
                  m.question.type === 'command'
                    ? [
                        h('p', { class: 'review__wrong' }, 'You typed: ', h('code', {}, m.input || '—'), m.timedOut ? ' (time ran out)' : ''),
                        h('p', { class: 'review__right' }, 'Accepted: ', h('code', {}, acceptedText(m.question))),
                      ]
                    : [
                        h('p', { class: 'review__wrong' }, 'You: ', m.chosen.map((c) => c.text).join(' + ') || '—', m.timedOut ? ' (time ran out)' : ''),
                        h('p', { class: 'review__right' }, 'Answer: ', m.correct.map((c) => c.text).join(' + ')),
                      ],
                  m.question.explanation ? richText(m.question.explanation, 'rich explanation') : null,
                  reportLink(m.question),
                ),
              ),
            )
          : h('p', { class: 'flawless' }, 'Flawless run. No misses to review.'),
      ),
    );
    stage.querySelector('.results__score')?.setAttribute('tabindex', '-1');
    stage.querySelector('.results__score')?.focus();
  }

  renderSetup();
});
