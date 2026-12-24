/** Play page (play.html?deck=<id>): setup → questions → results. */
import { VERSION, boot } from '../ui/shell.js';
import { h, mount, $, param, richText, exhibit, download, DIFFICULTY_LABEL } from '../ui/dom.js';
import { showFault, toastError } from '../ui/fault.js';
import { answersCsv } from '../core/stats.js';
import { STUDY_PREFIX, loadDeck, loadStudyDeck } from '../core/decks.js';
import { GENERATE_PREFIX, generateQuestions, generatedDeck, topicOptions } from '../core/generate.js';
import { MAX_EXAM_MINUTES, QuizSession, deckCategories, deckDifficulties, examPace } from '../core/engine.js';
import { BOX_DAYS, STUDY_KINDS, isFlagged, loadFlags, recordAnswer, setFlag } from '../core/study.js';
import { answerIds } from '../core/schema.js';
import { trim, caseSensitiveFor, MAX_INPUT } from '../core/matching.js';
import { Keys, awardQuiz, recordResult } from '../core/storage.js';
import { awardPanel } from '../ui/profile.js';
import { localDay } from '../core/gamify.js';
import { isSparkQuillError } from '../core/errors.js';
import { reportUrl } from '../core/report.js';

const KEYS = '12345678';
/** Longer than this on one question means the player left it open and walked away. */
const MAX_SECONDS = 600;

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

/** 75 → "1:15", 3700 → "1:01:40". */
function clockText(seconds) {
  const whole = Math.ceil(Math.max(0, seconds));
  const tail = `${String(Math.floor(whole / 60) % 60).padStart(whole >= 3600 ? 2 : 1, '0')}:${String(whole % 60).padStart(2, '0')}`;
  return whole >= 3600 ? `${Math.floor(whole / 3600)}:${tail}` : tail;
}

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
  /** A study run (study:due, study:weak, study:flagged) mixes questions from many decks. */
  const study = deckId?.startsWith(STUDY_PREFIX) ? deckId.slice(STUDY_PREFIX.length) : null;
  /** A generated topic (generate:subnetting): every run gets new questions. */
  const topic = deckId?.startsWith(GENERATE_PREFIX) ? deckId.slice(GENERATE_PREFIX.length) : null;
  const savedOrder = store.get(sessionKey)?.order;
  const savedIds = Array.isArray(savedOrder) ? savedOrder.filter((id) => typeof id === 'string') : [];
  let loaded;
  if (topic !== null) loaded = { deck: generatedDeck(topic, savedIds) };
  else if (study !== null) loaded = await loadStudyDeck(deckId, { store, savedIds });
  else loaded = await loadDeck(deckId, { store });
  let { deck } = loaded;
  /** What a paused run is restored from: a study run may hold questions that are no longer on its list. */
  let resumeDeck = loaded.all ?? deck;
  /** Where a question is remembered: its own deck, also in a study run. */
  const home = (question) => question.source ?? { deckId, id: question.id, title: deck.title };
  document.title = `${deck.title} · SparkQuill`;
  $('#deck-title').textContent = deck.title;
  const size = topic === null ? `${deck.questions.length} question${deck.questions.length === 1 ? '' : 's'}` : 'New questions every run';
  $('#deck-meta').textContent = `${size}${deck.description ? ` · ${deck.description}` : ''}`;

  let session = null;
  /** The settings of the last generated run on this page, for "New questions". */
  let generated = null;
  let keyHandler = null;
  let timer = null;
  /** Lessons already shown on this page, by question id, so Back/redraws don't repeat them. */
  const lessonSeen = new Set();
  const hasLessons = deck.questions.some((q) => q.lesson);
  const hasTimers = deck.questions.some((q) => q.timeLimit);

  /** Published decks only: nobody else can fix a deck that lives in your browser. */
  function reportLink(question) {
    const from = home(question);
    if (from.deckId.startsWith('custom:')) return null;
    return h(
      'p',
      { class: 'report-link' },
      h(
        'a',
        { href: reportUrl({ id: from.deckId, title: from.title }, { ...question, id: from.id }, VERSION), target: '_blank', rel: 'noopener noreferrer' },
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
   * Count down into `el` until `left()` (seconds) reaches zero, then call onTimeout once.
   * `low` is when the clock turns red; `warnings` are the moments a screen reader hears.
   */
  function startTimer(el, { limit, left, low, warnings, onTimeout }) {
    stopTimer();
    const label = el.querySelector('.countdown__value');
    const fill = el.querySelector('.countdown__fill');
    const live = el.querySelector('.countdown__live');
    // A warning whose moment has passed is not given late, on the next question.
    const waiting = warnings.filter(([at]) => left() > at);
    const tick = () => {
      const now = Math.max(0, left());
      label.textContent = clockText(now);
      fill.style.setProperty('width', `${Math.min(100, (now / limit) * 100)}%`);
      el.classList.toggle('is-low', now <= low);
      if (waiting.length && now <= waiting[0][0]) live.textContent = waiting.shift()[1];
      if (now <= 0) {
        stopTimer();
        onTimeout();
      }
    };
    timer = setInterval(tick, 200);
    tick();
  }

  /** Seconds since now, for the time a question takes. */
  function stopwatch() {
    const started = performance.now();
    return () => (performance.now() - started) / 1000;
  }

  /**
   * Start whichever clock the question on screen runs under: its own, the exam's or none.
   * Returns a function giving the seconds spent on the question.
   */
  function runClock(clock, limit, showOutcome) {
    const elapsed = stopwatch();
    if (session.examEndsAt !== null) {
      startTimer(clock, {
        limit: session.examMinutes * 60,
        left: () => (session.examEndsAt - Date.now()) / 1000,
        low: Math.min(300, session.examMinutes * 6),
        warnings: [
          [300, '5 minutes left'],
          [60, '1 minute left'],
        ],
        onTimeout: guard(endExam),
      });
    } else if (limit) {
      startTimer(clock, {
        limit,
        left: () => limit - elapsed(),
        low: Math.min(10, limit / 3),
        warnings: limit > 10 ? [[10, '10 seconds left']] : [],
        onTimeout: guard(() => {
          if (session.isAnswered) return;
          const { question } = session.current();
          const result = session.timeout();
          remember(question, result, limit);
          save();
          showOutcome(result);
        }),
      });
      return elapsed;
    }
    return () => Math.min(MAX_SECONDS, elapsed());
  }

  /** Mark the exam as it stands and show the results. */
  function endExam() {
    if (session.isComplete) return;
    session.finish();
    save();
    renderResults();
  }

  /** Put the answer on the question's card, for the weak spots and the review days. */
  function remember(question, result, seconds) {
    const from = home(question);
    // The numbers of a generated question don't come back, so there is nothing to review.
    if (from.deckId.startsWith(GENERATE_PREFIX)) return;
    try {
      result.card = recordAnswer(store, from.deckId, from.id, result.correct, seconds);
    } catch (err) {
      toastError(err);
    }
  }

  /** When the question comes back, under the feedback. */
  function reviewNote({ card }) {
    if (!card) return null;
    const days = Math.round((Date.parse(card.due) - Date.parse(card.last)) / 86_400_000);
    const when = days === 1 ? 'tomorrow' : `in ${days} days`;
    return h('p', { class: 'review-note' }, `Memory box ${card.box} of ${BOX_DAYS.length} · comes back ${when}`);
  }

  /** Record an answer. In an exam that goes straight on to the next question. */
  function submitAnswer(picked, elapsed, showOutcome) {
    if (session.examEndsAt !== null && Date.now() >= session.examEndsAt) return endExam();
    const { question } = session.current();
    const seconds = elapsed();
    const result = session.answer(picked, { elapsed: seconds });
    remember(question, result, seconds);
    if (session.examMinutes !== null) return goOn();
    save();
    return showOutcome(result);
  }

  function goOn() {
    const more = session.next();
    save();
    if (more) renderQuestion();
    else renderResults();
  }

  /** The HUD countdown for a timed question or an exam. */
  function countdown(limit) {
    return h(
      'div',
      { class: 'countdown', role: 'timer', 'aria-label': limit ? `Time limit ${limit} seconds` : `Exam time, ${session.examMinutes} minutes in all` },
      h('span', { class: 'countdown__icon', 'aria-hidden': 'true' }, '⏱'),
      h('strong', { class: 'countdown__value' }, ''),
      h('span', { class: 'countdown__track', 'aria-hidden': 'true' }, h('span', { class: 'countdown__fill' })),
      h('span', { class: 'visually-hidden countdown__live', 'aria-live': 'assertive' }),
    );
  }

  /** The button that flags a question, here and in the review. */
  function flagButton(question) {
    const button = h('button', { class: 'btn btn--ghost btn--small flag-btn', type: 'button' });
    const draw = (on) => {
      button.setAttribute('aria-pressed', String(on));
      mount(button, h('span', { 'aria-hidden': 'true' }, on ? '⚑ ' : '⚐ '), on ? 'Flagged' : 'Flag');
    };
    const from = home(question);
    draw(isFlagged(loadFlags(store), from.deckId, from.id));
    button.addEventListener('click', () => {
      try {
        draw(setFlag(store, from.deckId, from.id, button.getAttribute('aria-pressed') !== 'true'));
      } catch (err) {
        toastError(err);
      }
    });
    return button;
  }

  /** Pause, or in an exam (whose clock cannot be paused) hand it in. */
  function leaveButton() {
    if (session.examMinutes === null) return h('button', { class: 'btn btn--ghost', type: 'button', onclick: () => renderSetup() }, 'Pause');
    return h(
      'button',
      {
        class: 'btn btn--ghost',
        type: 'button',
        onclick: guard(() => {
          const open = session.total - session.index;
          // eslint-disable-next-line no-alert
          if (window.confirm(`Hand in the exam now? ${open} question${open === 1 ? ' has' : 's have'} no answer and will count as wrong.`)) endExam();
        }),
      },
      'Hand in',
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
        resumable = QuizSession.restore(resumeDeck, saved);
      } catch {
        store.remove(sessionKey);
      }
    }
    if (resumable && resumable.examEndsAt !== null && Date.now() >= resumable.examEndsAt) {
      // The exam ran out while the page was closed: mark what was answered.
      session = resumable;
      endExam();
      return;
    }

    if (topic === null && !deck.questions.length) {
      renderEmptyStudy(resumable);
      return;
    }

    const offered = topic === null ? null : topicOptions(topic);
    const difficulties = offered?.difficulties ?? deckDifficulties(deck);
    /** A study run is narrowed down by deck; its categories come from everywhere. */
    const groupOf = (q) => (study ? q.source.title : q.category);
    const categories = offered?.categories ?? (study ? [...new Set(deck.questions.map(groupOf))].sort((a, b) => a.localeCompare(b)) : deckCategories(deck));
    const counts = offered ? [10, 20, 30, 50, 100] : [10, 20, 30, 50].filter((n) => n < deck.questions.length);
    const isTwenty = study !== null || offered !== null;

    const form = h(
      'form',
      { class: 'setup panel', novalidate: true },
      h('h2', { class: 'panel__title' }, 'Configure run'),
      h(
        'fieldset',
        { class: 'modes-pick' },
        h('legend', { class: 'field__label' }, 'Mode'),
        [
          ['practice', 'Practice', 'See the answer and the explanation after each question.'],
          ['exam', 'Exam', 'One clock for the whole run. Nothing is marked until the end, and there is no going back.'],
        ].map(([value, name, about]) =>
          h(
            'label',
            { class: 'modes-pick__item' },
            h('input', { type: 'radio', name: 'mode', value, checked: value === 'practice' }),
            h('span', {}, h('strong', {}, name), h('span', { class: 'modes-pick__about' }, about)),
          ),
        ),
      ),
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
            counts.map((n) => h('option', { value: String(n), selected: isTwenty && n === 20 }, String(n))),
            offered ? null : h('option', { value: '', selected: !isTwenty || deck.questions.length <= 20 }, `All (${deck.questions.length})`),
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
              h('span', { class: 'field__label' }, study ? 'Deck' : 'Category'),
              h(
                'select',
                { name: 'category' },
                h('option', { value: '' }, 'Any'),
                categories.map((c) => h('option', { value: c, selected: c === presetCategory }, c)),
              ),
            )
          : null,
        offered
          ? h(
              'label',
              { class: 'field' },
              h('span', { class: 'field__label' }, 'Answers'),
              h(
                'select',
                { name: 'style' },
                h('option', { value: 'mixed' }, 'Typed and multiple choice'),
                h('option', { value: 'typed' }, 'Typed only'),
                h('option', { value: 'choice' }, 'Multiple choice only'),
              ),
            )
          : null,
      ),
      h(
        'label',
        { class: 'field exam-minutes', hidden: true },
        h('span', { class: 'field__label' }, 'Exam minutes'),
        h('input', { type: 'number', name: 'minutes', min: '1', max: String(MAX_EXAM_MINUTES), step: '1', inputmode: 'numeric', autocomplete: 'off' }),
        h('span', { class: 'field__hint' }, '72 seconds a question is about the pace of the CCNA exam. The clock keeps running if you close the page.'),
      ),
      h(
        'div',
        { class: 'toggles' },
        offered
          ? null
          : [
              h('label', { class: 'toggle' }, h('input', { type: 'checkbox', name: 'shuffleQuestions', checked: true }), h('span', {}, 'Shuffle questions')),
              h('label', { class: 'toggle' }, h('input', { type: 'checkbox', name: 'shuffleChoices', checked: true }), h('span', {}, 'Shuffle answers')),
            ],
        hasLessons
          ? h(
              'label',
              { class: 'toggle practice-only' },
              h('input', { type: 'checkbox', name: 'lessons', checked: true }),
              h('span', {}, 'Lesson before each question'),
            )
          : null,
        hasTimers
          ? h(
              'label',
              { class: 'toggle practice-only' },
              h('input', { type: 'checkbox', name: 'timed', checked: true }),
              h('span', {}, 'Timed challenge (countdown per question)'),
            )
          : null,
      ),
      h('p', { class: 'form-error', role: 'alert', hidden: true }),
      h('div', { class: 'actions' }, h('button', { class: 'btn btn--primary', type: 'submit' }, 'Start run'), resumable ? resumeButton(resumable) : null),
    );

    /** The questions the chosen settings leave, before the limit. */
    const pool = () => {
      const { difficulty, category } = Object.fromEntries(new FormData(form));
      return deck.questions.filter((q) => (!difficulty || q.difficulty === difficulty) && (!category || groupOf(q) === category));
    };
    const poolSize = () => Math.min(Number(form.elements.limit.value) || Infinity, offered ? Infinity : pool().length);
    const { minutes } = form.elements;
    let ownMinutes = false;
    minutes.addEventListener('input', () => {
      ownMinutes = minutes.value !== '';
    });
    const isExam = () => form.elements.mode.value === 'exam';
    form.addEventListener('change', () => {
      form.querySelector('.exam-minutes').hidden = !isExam();
      for (const el of form.querySelectorAll('.practice-only')) el.hidden = isExam();
      if (!ownMinutes) minutes.value = String(examPace(poolSize()));
    });

    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const data = new FormData(form);
      const limit = data.get('limit') ? Number(data.get('limit')) : undefined;
      const errorBox = form.querySelector('.form-error');
      try {
        lessonSeen.clear();
        if (offered) {
          generated = {
            count: limit,
            difficulty: data.get('difficulty') || '',
            category: data.get('category') || '',
            style: data.get('style'),
            examMinutes: isExam() ? Number(minutes.value) : null,
          };
          startGenerated();
          return;
        }
        session = QuizSession.create(deck, {
          // A study list has its most useful questions first, so the limit takes those before anything is shuffled.
          ...(study
            ? {
                questionIds: pool()
                  .slice(0, limit)
                  .map((q) => q.id),
              }
            : { limit, difficulty: data.get('difficulty') || undefined, category: data.get('category') || undefined }),
          shuffleQuestions: data.get('shuffleQuestions') === 'on',
          shuffleChoices: data.get('shuffleChoices') === 'on',
          lessons: data.get('lessons') === 'on',
          timed: data.get('timed') === 'on',
          examMinutes: isExam() ? Number(minutes.value) : null,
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
    form.querySelector('select')?.focus();
  }

  /** Start a run of new questions with the settings in `generated`. */
  function startGenerated() {
    const { examMinutes, ...options } = generated;
    const fresh = generatedDeck(
      topic,
      generateQuestions(topic, options).map((q) => q.id),
    );
    // The questions come in a random order with shuffled choices already.
    session = QuizSession.create(fresh, { shuffleQuestions: false, shuffleChoices: false, examMinutes });
    deck = fresh;
    resumeDeck = fresh;
    save();
    renderQuestion();
  }

  function resumeButton(resumable) {
    return h(
      'button',
      {
        class: 'btn',
        type: 'button',
        onclick: guard(() => {
          session = resumable;
          renderQuestion();
        }),
      },
      resumable.examEndsAt === null
        ? `Resume (${resumable.index + (resumable.isAnswered ? 1 : 0)}/${resumable.total} answered)`
        : `Resume exam (${resumable.index}/${resumable.total} answered, clock running)`,
    );
  }

  /** A study list with nothing on it, maybe with a paused run. */
  function renderEmptyStudy(resumable) {
    mount(
      stage,
      h(
        'section',
        { class: 'setup panel' },
        h('h2', { class: 'panel__title' }, 'All clear'),
        h('p', {}, STUDY_KINDS[study].empty),
        h('div', { class: 'actions' }, resumable ? resumeButton(resumable) : null, h('a', { class: 'btn', href: 'quizzes.html' }, 'All quizzes')),
      ),
    );
  }

  /* ------------------------------------------------------------- question */
  function renderQuestion() {
    stopTimer();
    const now = session.current();
    if (now.question.lesson && session.lessons && !now.response && !lessonSeen.has(now.question.id)) return renderLesson();
    if (now.question.type === 'command') return renderCommand();
    const { number, total, question, response } = now;
    const limit = response ? null : session.timeLimit(question);
    const clock = limit || session.examMinutes ? countdown(limit) : null;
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

    const submitBtn = h('button', { class: 'btn btn--primary', type: 'submit', disabled: true }, session.examMinutes ? 'Next question' : 'Lock in');
    const feedback = h('div', { class: 'feedback', 'aria-live': 'polite' });
    const form = h(
      'form',
      { class: 'question-form', novalidate: true },
      h('fieldset', { class: 'choices' }, h('legend', { class: 'visually-hidden' }, multi ? 'Choose all that apply' : 'Choose one answer'), choiceEls),
      feedback,
      h('div', { class: 'actions' }, submitBtn, leaveButton()),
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
        reviewNote(result),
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
        if (session.isAnswered) goOn();
        else submitAnswer(multi ? selected() : selected()[0], elapsed, showOutcome);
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
      } else if (event.key.toLowerCase() === 'f') {
        stage.querySelector('.flag-btn').click();
        event.preventDefault();
      } else if (event.key === 'Enter' && !submitBtn.disabled && event.target.tagName !== 'BUTTON') {
        form.requestSubmit(submitBtn);
        event.preventDefault();
      }
    });

    mount(
      stage,
      quizFrame(
        number,
        total,
        question,
        multi ? h('li', { class: 'tag tag--warn' }, `Select ${answerIds(question).length}`) : null,
        form,
        [
          'Keys: ',
          h('kbd', {}, '1'),
          '–',
          h('kbd', {}, String(Math.min(question.choices.length, 8))),
          ' select · ',
          h('kbd', {}, 'F'),
          ' flag · ',
          h('kbd', {}, 'Enter'),
          session.examMinutes ? ' next' : ' lock in / next',
        ],
        clock,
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
      elapsed = runClock(clock, limit, showOutcome);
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
        session.examMinutes
          ? h('span', { class: 'hud__item' }, 'Exam')
          : h('span', { class: 'hud__item' }, 'Score ', h('strong', { id: 'hud-score' }, String(session.score))),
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
        flagButton(question),
      ),
      h(
        'ul',
        { class: 'tags' },
        question.source ? h('li', { class: 'tag' }, question.source.title) : null,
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
    const clock = limit || session.examMinutes ? countdown(limit) : null;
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
    const submitBtn = h('button', { class: 'btn btn--primary', type: 'submit', disabled: true }, session.examMinutes ? 'Next question' : 'Run');
    const feedback = h('div', { class: 'feedback', 'aria-live': 'polite' });
    const form = h(
      'form',
      { class: 'question-form', novalidate: true, autocomplete: 'off' },
      terminal,
      feedback,
      h('div', { class: 'actions' }, submitBtn, leaveButton()),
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
        reviewNote(result),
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
        if (session.isAnswered) goOn();
        else submitAnswer(input.value, elapsed, showOutcome);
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
        [modeHint[mode], ' ', h('kbd', {}, 'Enter'), session.examMinutes ? ' next' : ' run / next'],
        clock,
      ),
    );
    if (answered) showOutcome({ correct: response.correct, input: response.input, explanation: question.explanation, timedOut: response.timedOut });
    else {
      input.focus({ preventScroll: true });
      elapsed = runClock(clock, limit, showOutcome);
    }
    if (stage.getBoundingClientRect().top < 0) stage.scrollIntoView({ block: 'start' });
    return undefined;
  }

  /* -------------------------------------------------------------- results */
  /** One answered question in the review: what you gave, what was right, and why. */
  function reviewItem(a) {
    const { question } = a;
    const note = a.timedOut ? ' (time ran out)' : a.unanswered ? ' (no answer)' : '';
    const typed = question.type === 'command';
    return h(
      'details',
      { class: ['review__item', a.isCorrect && 'is-right'] },
      h('summary', {}, question.prompt.split('\n')[0]),
      richText(question.prompt),
      question.code ? exhibit(question.code) : null,
      h(
        'p',
        { class: a.isCorrect ? 'review__right' : 'review__wrong' },
        typed ? ['You typed: ', h('code', {}, a.input || '—')] : `You: ${a.chosen.map((c) => c.text).join(' + ') || '—'}`,
        note,
      ),
      a.isCorrect
        ? null
        : h(
            'p',
            { class: 'review__right' },
            typed ? ['Accepted: ', h('code', {}, acceptedText(question))] : `Answer: ${a.correct.map((c) => c.text).join(' + ')}`,
          ),
      question.explanation ? richText(question.explanation, 'rich explanation') : null,
      h('div', { class: 'actions review__actions' }, flagButton(question)),
      reportLink(question),
    );
  }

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
    const flags = loadFlags(store);
    const flagged = r.answers.filter((a) => isFlagged(flags, home(a.question).deckId, home(a.question).id));
    /** Practise some of this run's questions again. */
    const retry = (answers, word) =>
      answers.length
        ? h(
            'button',
            {
              class: 'btn',
              type: 'button',
              onclick: guard(() => {
                lessonSeen.clear();
                session = QuizSession.create(session.deck, {
                  questionIds: answers.map((a) => a.question.id),
                  shuffleChoices: settings.shuffleChoices !== false,
                  timed: settings.timed !== false,
                  lessons: settings.lessons !== false,
                });
                save();
                renderQuestion();
              }),
            },
            `Retry ${answers.length} ${word}`,
          )
        : null;
    mount(
      stage,
      h(
        'section',
        { class: 'results panel' },
        h('h2', { class: 'results__eyebrow' }, r.examMinutes ? 'EXAM COMPLETE' : 'RUN COMPLETE'),
        h('p', { class: ['results__score', r.percent >= 75 ? 'is-good' : r.percent >= 50 ? 'is-mid' : 'is-bad'] }, `${r.percent}%`),
        h('p', { class: 'results__line' }, `${r.score} of ${r.total} correct. ${verdict}`),
        r.examMinutes
          ? h(
              'p',
              { class: 'results__line' },
              `Time used: ${clockText((Date.parse(r.finishedAt) - Date.parse(r.startedAt)) / 1000)} of ${clockText(r.examMinutes * 60)}.`,
              r.unanswered ? ` ${r.unanswered} question${r.unanswered === 1 ? '' : 's'} had no answer and count as wrong.` : '',
            )
          : null,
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
          study
            ? h('a', { class: 'btn btn--primary', href: `play.html?deck=${encodeURIComponent(deckId)}` }, 'Go again')
            : h(
                'button',
                {
                  class: 'btn btn--primary',
                  type: 'button',
                  onclick: guard(() => {
                    lessonSeen.clear();
                    if (topic !== null) {
                      if (generated) startGenerated();
                      else renderSetup();
                      return;
                    }
                    session = QuizSession.create(deck, {
                      ...settings,
                      examMinutes: settings.examMinutes || null,
                      limit: settings.limit || undefined,
                      difficulty: settings.difficulty || undefined,
                      category: settings.category || undefined,
                    });
                    save();
                    renderQuestion();
                  }),
                },
                topic === null ? 'Run again' : 'New questions',
              ),
          retry(r.missed, 'missed'),
          retry(flagged, 'flagged'),
          h(
            'button',
            {
              class: 'btn btn--ghost',
              type: 'button',
              onclick: () => download(`sparkquill-${deckId.replace(/[^\w-]+/g, '-')}-${localDay(new Date(r.finishedAt))}.csv`, answersCsv(r), 'text/csv'),
            },
            'Save as CSV',
          ),
          h('a', { class: 'btn btn--ghost', href: 'stats.html' }, 'Statistics'),
          h('a', { class: 'btn btn--ghost', href: 'quizzes.html' }, 'All quizzes'),
        ),
        bars('By category', r.byCategory),
        bars('By difficulty', r.byDifficulty, DIFFICULTY_LABEL),
        flagged.length ? h('section', { class: 'review' }, h('h3', {}, `Flagged (${flagged.length})`), flagged.map(reviewItem)) : null,
        r.missed.length
          ? h('section', { class: 'review' }, h('h3', {}, `Review (${r.missed.length})`), r.missed.map(reviewItem))
          : h('p', { class: 'flawless' }, 'Flawless run. No misses to review.'),
      ),
    );
    stage.querySelector('.results__score')?.setAttribute('tabindex', '-1');
    stage.querySelector('.results__score')?.focus();
  }

  renderSetup();
});
