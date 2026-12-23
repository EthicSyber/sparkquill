/**
 * Builder page (builder.html): create, edit, import and export decks.
 *   builder.html               → resume the draft, or start a new deck
 *   builder.html?deck=<id>     → edit a saved custom deck
 *   builder.html?from=<id>     → remix a built-in deck into a new custom deck
 */
import { boot } from '../ui/shell.js';
import { h, mount, $, param, download, DIFFICULTY_LABEL } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { bindText as bindField, field } from '../ui/form.js';
import { checkQuestion, validateDeck, slugify, DIFFICULTIES, LANGUAGES, LIMITS, DECK_SCHEMA } from '../core/schema.js';
import { MATCH_MODES, isMatch, regexProblem } from '../core/matching.js';
import { loadCustomDecks, saveCustomDeck, loadDeck, parseDeckText, deckToJson } from '../core/decks.js';
import { Keys } from '../core/storage.js';
import { isSparkQuillError, DeckValidationError } from '../core/errors.js';

const LETTERS = 'ABCDEFGH';
const TYPE_LABEL = { 'multiple-choice': 'Multiple choice', 'true-false': 'True / false', 'multi-select': 'Select all that apply', command: 'Typed answer' };
const MATCH_LABEL = {
  command: 'Command (loose spacing)',
  abbrev: 'Abbreviations (Cisco)',
  code: 'Code (loose spacing)',
  exact: 'Exact text',
  regex: 'Regular expression',
};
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
  text: 'Plain text',
};
const COMMAND_DEFAULTS = { shell: '', acceptText: '', match: 'command', caseMode: '', language: '' };

let uidCounter = 0;
const uid = () => `u${(uidCounter += 1)}`;

function blankQuestion(type = 'multiple-choice') {
  const q = {
    uid: uid(),
    id: '',
    type,
    lesson: '',
    prompt: '',
    code: '',
    category: '',
    difficulty: '',
    timeLimit: '',
    explanation: '',
    choices: [],
    answer: '',
    ...COMMAND_DEFAULTS,
  };
  if (type === 'command') return q;
  if (type === 'true-false') {
    q.choices = [
      { id: 'A', text: 'True' },
      { id: 'B', text: 'False' },
    ];
    q.answer = 'A';
  } else {
    q.choices = ['', '', '', ''].map((text, i) => ({ id: LETTERS[i], text }));
    q.answer = type === 'multi-select' ? [] : '';
  }
  return q;
}

function blankDraft() {
  return { originalId: null, id: '', idTouched: false, title: '', description: '', tags: '', questions: [blankQuestion()] };
}

/** Deck → editable draft. */
function toDraft(deck, { asCopy = false } = {}) {
  return {
    originalId: asCopy ? null : deck.id,
    id: asCopy ? `${deck.id}-remix`.slice(0, 64) : deck.id,
    idTouched: true,
    title: asCopy ? `${deck.title} (remix)`.slice(0, LIMITS.maxTitle) : deck.title,
    description: deck.description || '',
    tags: (deck.tags || []).join(', '),
    questions: deck.questions.map((q) => ({
      uid: uid(),
      id: q.id,
      type: q.type,
      prompt: q.prompt,
      code: q.code || '',
      category: q.category || '',
      difficulty: q.difficulty || '',
      explanation: q.explanation || '',
      lesson: q.lesson || '',
      timeLimit: q.timeLimit ? String(q.timeLimit) : '',
      choices: (q.choices || []).map((c) => ({ ...c })),
      answer: Array.isArray(q.answer) ? [...q.answer] : q.answer || '',
      shell: q.shell || '',
      acceptText: (q.accept || []).join('\n'),
      match: q.match || 'command',
      caseMode: q.caseSensitive === true ? 'yes' : q.caseSensitive === false ? 'no' : '',
      language: q.language || '',
    })),
  };
}

/** Draft question → schema question (empty optional fields dropped). */
function toQuestion(q, fallbackId) {
  const out = { id: q.id || fallbackId, type: q.type, prompt: q.prompt };
  if (q.type === 'command') {
    if ((q.shell || '').trim()) out.shell = q.shell;
    out.accept = (q.acceptText || '').split('\n').filter((line) => line.trim());
    if (q.match && q.match !== 'command') out.match = q.match;
    if (q.caseMode) out.caseSensitive = q.caseMode === 'yes';
    if (q.language) out.language = q.language;
  } else {
    out.choices = q.choices.map((c) => ({ id: c.id, text: c.text }));
    out.answer = q.answer;
  }
  if (q.code.trim()) out.code = q.code;
  if (q.category.trim()) out.category = q.category;
  if (q.difficulty) out.difficulty = q.difficulty;
  if (q.explanation.trim()) out.explanation = q.explanation;
  if ((q.lesson || '').trim()) out.lesson = q.lesson;
  const limit = String(q.timeLimit ?? '').trim();
  // Anything that is not a whole number goes through as text, so the validator explains what is wrong.
  if (limit) out.timeLimit = /^\d+$/.test(limit) ? Number(limit) : limit;
  return out;
}

/** Draft → raw deck, giving new questions unused ids q1, q2, … */
function toDeck(draft) {
  const used = new Set(draft.questions.map((q) => q.id).filter(Boolean));
  let n = 0;
  const nextId = () => {
    do n += 1;
    while (used.has(`q${n}`));
    used.add(`q${n}`);
    return `q${n}`;
  };
  const deck = {
    schema: DECK_SCHEMA,
    id: draft.id || slugify(draft.title),
    title: draft.title,
    questions: draft.questions.map((q) => toQuestion(q, q.id || nextId())),
  };
  if (draft.description.trim()) deck.description = draft.description;
  const tags = draft.tags
    .split(',')
    .map((t) => t.trim().toLowerCase())
    .filter(Boolean);
  if (tags.length) deck.tags = tags;
  return deck;
}

/** Re-letter choices A, B, C… after add/remove, keeping the answer pointing at the same choices. */
function relabel(q) {
  const map = {};
  q.choices = q.choices.map((c, i) => {
    map[c.id] = LETTERS[i];
    return { id: LETTERS[i], text: c.text };
  });
  if (Array.isArray(q.answer)) q.answer = q.answer.map((a) => map[a]).filter(Boolean);
  else q.answer = map[q.answer] || '';
}

boot(async ({ store }) => {
  const root = $('#builder');
  let draft = null;
  let saveTimer = null;

  const editId = param('deck');
  const fromId = param('from');
  if (editId) {
    const deck = loadCustomDecks(store)[editId];
    if (!deck) toast(`No saved deck called "${editId}" in this browser. Starting fresh.`, 'warn');
    draft = deck ? toDraft(deck) : blankDraft();
  } else if (fromId) {
    const { deck } = await loadDeck(fromId, { store });
    draft = toDraft(deck, { asCopy: true });
    toast(`Remixing "${deck.title}". Save to keep your copy.`, 'info');
  } else {
    const saved = store.get(Keys.builderDraft);
    draft = saved && Array.isArray(saved.questions) ? rehydrate(saved) : blankDraft();
  }

  function rehydrate(saved) {
    const d = { ...blankDraft(), ...saved };
    d.questions = saved.questions.map((q) => ({ ...blankQuestion(q.type), ...q, uid: uid() }));
    if (!d.questions.length) d.questions = [blankQuestion()];
    return d;
  }

  function persistDraft() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(() => {
      try {
        store.set(Keys.builderDraft, draft);
        $('#draft-status').textContent = `Draft autosaved ${new Date().toLocaleTimeString()}`;
      } catch (err) {
        toastError(err);
      }
    }, 400);
  }

  /* --------------------------------------------------------------- toolbar */
  const fileInput = h('input', {
    type: 'file',
    accept: '.json,application/json',
    class: 'visually-hidden',
    id: 'import-file',
    tabindex: '-1',
    'aria-hidden': 'true',
  });
  fileInput.addEventListener('change', async () => {
    const file = fileInput.files?.[0];
    fileInput.value = '';
    if (!file) return;
    try {
      const { deck } = parseDeckText(await file.text(), { fileName: file.name });
      draft = toDraft(deck);
      draft.originalId = null;
      render();
      persistDraft();
      toast(`Imported "${deck.title}" (${deck.questions.length} questions).`, 'success');
    } catch (err) {
      toastError(err);
    }
  });

  function actionNew() {
    // eslint-disable-next-line no-alert
    if (!window.confirm('Start a new deck? Unsaved changes to this draft will be lost.')) return;
    draft = blankDraft();
    render();
    persistDraft();
  }

  function validateAll() {
    const deck = toDeck(draft);
    return validateDeck(deck, { source: draft.title || 'This deck' });
  }

  function actionSave({ thenPlay = false } = {}) {
    try {
      const deck = validateAll();
      const existing = loadCustomDecks(store);
      if (existing[deck.id] && deck.id !== draft.originalId) {
        // eslint-disable-next-line no-alert
        if (!window.confirm(`A saved deck already uses the id "${deck.id}". Overwrite it?`)) return;
      }
      if (draft.originalId && draft.originalId !== deck.id) {
        // Renamed: keep one copy only.
        const saved = store.get(Keys.customDecks, {}) || {};
        delete saved[draft.originalId];
        store.set(Keys.customDecks, saved);
      }
      saveCustomDeck(store, deck);
      draft.originalId = deck.id;
      draft.id = deck.id;
      persistDraft();
      toast(`Saved "${deck.title}" to this browser.`, 'success');
      if (thenPlay) window.location.href = `play.html?deck=${encodeURIComponent(`custom:${deck.id}`)}`;
      render();
    } catch (err) {
      reportInvalid(err);
    }
  }

  function actionExport() {
    try {
      const deck = validateAll();
      download(`${deck.id}.json`, deckToJson(deck));
    } catch (err) {
      reportInvalid(err);
    }
  }

  function reportInvalid(err) {
    if (err instanceof DeckValidationError) {
      render(err.issues);
      toast(`Fix ${err.issues.length} problem(s) first. They are marked in red.`, 'error', { timeout: 7000 });
      root.querySelector('.is-invalid')?.scrollIntoView({ block: 'center' });
    } else if (isSparkQuillError(err)) toastError(err);
    else throw err;
  }

  /* ---------------------------------------------------------------- render */
  const bindText = (obj, key, attrs, tag) => bindField(obj, key, attrs, tag, persistDraft);

  function issuesFor(prefix, issues) {
    return issues.filter((i) => i.path === prefix || i.path.startsWith(`${prefix}.`) || i.path.startsWith(`${prefix}[`));
  }

  function issueList(list) {
    return list.length
      ? h(
          'div',
          { role: 'alert' },
          h(
            'ul',
            { class: 'issues' },
            list.map((i) => h('li', {}, h('code', {}, i.path.replace(/^questions\[\d+\]\.?/, '') || 'question'), ` ${i.message}`)),
          ),
        )
      : null;
  }

  function renderMeta(issues) {
    const titleIn = bindText(draft, 'title', { maxlength: LIMITS.maxTitle, required: true, placeholder: 'e.g. CCNA: OSPF deep dive' });
    const idIn = bindText(draft, 'id', { maxlength: 64, pattern: '[a-z0-9-]+', placeholder: 'auto from title', spellcheck: 'false' });
    titleIn.addEventListener('input', () => {
      if (!draft.idTouched) {
        draft.id = slugify(draft.title);
        idIn.value = draft.id;
      }
    });
    idIn.addEventListener('input', () => {
      draft.idTouched = true;
    });
    const deckIssues = issues.filter((i) => !i.path.startsWith('questions['));
    return h(
      'section',
      { class: ['panel', 'deck-meta', deckIssues.length && 'is-invalid'] },
      h('h2', { class: 'panel__title' }, 'Deck'),
      h(
        'div',
        { class: 'field-grid' },
        field('Title', titleIn),
        field('Deck id', idIn, 'Lowercase letters, digits and dashes. Used in links and the file name.'),
        field('Tags', bindText(draft, 'tags', { placeholder: 'ccna, routing' }), 'Comma separated.'),
      ),
      field('Description', bindText(draft, 'description', { rows: 2, maxlength: LIMITS.maxDescription }, 'textarea')),
      issueList(deckIssues),
    );
  }

  /** Fields for a typed-answer question, with a box to try answers against them. */
  function commandEditor(q) {
    const select = (key, options, labels, blank) => {
      const el = h(
        'select',
        {},
        blank ? h('option', { value: '' }, blank) : null,
        options.map((v) => h('option', { value: v, selected: v === q[key] }, labels[v] || v)),
      );
      el.addEventListener('change', () => {
        q[key] = el.value;
        persistDraft();
        tryIt();
      });
      return el;
    };
    const tryInput = h('input', {
      type: 'text',
      class: 'mono',
      spellcheck: 'false',
      autocomplete: 'off',
      placeholder: 'Type an answer to test it',
      'aria-label': 'Test an answer',
    });
    const tryOut = h('span', { class: 'try__out', 'aria-live': 'polite' });
    function tryIt() {
      const accept = (q.acceptText || '').split('\n').filter((l) => l.trim());
      const bad = q.match === 'regex' ? accept.map(regexProblem).find(Boolean) : null;
      if (!tryInput.value.trim() || !accept.length) {
        tryOut.textContent = '';
        tryOut.className = 'try__out';
      } else if (bad) {
        tryOut.textContent = `Pattern ${bad}`;
        tryOut.className = 'try__out is-bad';
      } else {
        const caseSensitive = q.caseMode ? q.caseMode === 'yes' : null;
        const ok = isMatch(tryInput.value, accept, q.match || 'command', caseSensitive);
        tryOut.textContent = ok ? '✓ accepted' : '✕ not accepted';
        tryOut.className = `try__out ${ok ? 'is-ok' : 'is-bad'}`;
      }
    }
    tryInput.addEventListener('input', tryIt);
    const acceptIn = bindText(q, 'acceptText', { rows: 3, class: 'mono', spellcheck: 'false', placeholder: 'show ip route\nsh ip ro' }, 'textarea');
    acceptIn.addEventListener('input', tryIt);
    return h(
      'fieldset',
      { class: 'command-editor' },
      h('legend', {}, 'Typed answer'),
      h(
        'div',
        { class: 'field-grid' },
        field(
          'Shell prompt',
          bindText(q, 'shell', { maxlength: LIMITS.maxShell, class: 'mono', spellcheck: 'false', placeholder: 'R1#, $, >>>' }),
          'Shown before the input.',
        ),
        field('Language', select('language', LANGUAGES, LANGUAGE_LABEL, 'Not set')),
        field('Matching', select('match', MATCH_MODES, MATCH_LABEL)),
        field('Case', select('caseMode', ['yes', 'no'], { yes: 'Must match', no: 'Ignored' }, 'Mode default')),
      ),
      field('Accepted answers', acceptIn, `One per line, up to ${LIMITS.maxAccept}. Any one counts as correct.`),
      h('div', { class: 'try' }, tryInput, tryOut),
    );
  }

  function renderQuestionCard(q, index, issues) {
    const prefix = `questions[${index}]`;
    const myIssues = issuesFor(prefix, issues);
    const multi = q.type === 'multi-select';
    const tf = q.type === 'true-false';

    const typeSel = h(
      'select',
      {},
      Object.entries(TYPE_LABEL).map(([v, label]) => h('option', { value: v, selected: v === q.type }, label)),
    );
    typeSel.addEventListener('change', () => {
      const fresh = blankQuestion(typeSel.value);
      q.type = typeSel.value;
      if (q.type === 'command') {
        // keep the choices in the draft in case they switch back
      } else if (q.type === 'true-false') {
        q.choices = fresh.choices;
        q.answer = 'A';
      } else {
        if (q.choices.length < 2 || q.choices.every((c) => /^(true|false)$/i.test(c.text))) q.choices = fresh.choices;
        q.answer =
          q.type === 'multi-select' ? (q.answer && !Array.isArray(q.answer) ? [q.answer] : []) : Array.isArray(q.answer) ? q.answer[0] || '' : q.answer;
      }
      render();
      persistDraft();
    });

    const diffSel = h(
      'select',
      {},
      h('option', { value: '' }, 'Unrated'),
      DIFFICULTIES.map((d) => h('option', { value: d, selected: d === q.difficulty }, DIFFICULTY_LABEL[d])),
    );
    diffSel.addEventListener('change', () => {
      q.difficulty = diffSel.value;
      persistDraft();
    });

    const choiceRows = q.choices.map((c, ci) => {
      const isAnswer = multi ? q.answer.includes(c.id) : q.answer === c.id;
      const marker = h('input', {
        type: multi ? 'checkbox' : 'radio',
        name: `answer-${q.uid}`,
        checked: isAnswer,
        'aria-label': `Mark choice ${c.id} as correct`,
      });
      marker.addEventListener('change', () => {
        if (multi) q.answer = q.choices.map((x) => x.id).filter((id) => (id === c.id ? marker.checked : q.answer.includes(id)));
        else q.answer = c.id;
        persistDraft();
      });
      const text = bindText(c, 'text', { maxlength: LIMITS.maxChoiceText, placeholder: `Choice ${c.id}`, readonly: tf, 'aria-label': `Choice ${c.id} text` });
      return h(
        'div',
        { class: 'choice-row' },
        h('span', { class: 'choice-row__id' }, c.id),
        text,
        h('label', { class: 'choice-row__mark' }, marker, h('span', {}, 'correct')),
        !tf
          ? h(
              'button',
              {
                type: 'button',
                class: 'icon-btn',
                'aria-label': `Remove choice ${c.id}`,
                disabled: q.choices.length <= LIMITS.minChoices,
                onclick: () => {
                  q.choices.splice(ci, 1);
                  if (multi) q.answer = q.answer.filter((a) => a !== c.id);
                  else if (q.answer === c.id) q.answer = '';
                  relabel(q);
                  render();
                  persistDraft();
                },
              },
              '✕',
            )
          : null,
      );
    });

    const move = (delta) => {
      const j = index + delta;
      if (j < 0 || j >= draft.questions.length) return;
      [draft.questions[index], draft.questions[j]] = [draft.questions[j], draft.questions[index]];
      render();
      persistDraft();
    };

    const live = h('div', { class: 'live-issues' }, issueList(myIssues));
    const recheck = () => {
      const { issues: now } = checkQuestion(toQuestion(q, q.id || 'q0'), 'question');
      mount(live, now.length ? h('p', { class: 'field__hint' }, `${now.length} thing(s) left to fill in.`) : h('p', { class: 'field__hint ok' }, '✓ Ready'));
    };

    const card = h(
      'article',
      { class: ['panel', 'q-card', myIssues.length && 'is-invalid'], dataset: { uid: q.uid } },
      h(
        'header',
        { class: 'q-card__head' },
        h('h3', {}, `#${index + 1}`, q.id ? h('span', { class: 'muted' }, ` ${q.id}`) : null),
        h(
          'div',
          { class: 'q-card__tools' },
          h('button', { type: 'button', class: 'icon-btn', 'aria-label': 'Move up', disabled: index === 0, onclick: () => move(-1) }, '↑'),
          h(
            'button',
            { type: 'button', class: 'icon-btn', 'aria-label': 'Move down', disabled: index === draft.questions.length - 1, onclick: () => move(1) },
            '↓',
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'icon-btn',
              'aria-label': 'Duplicate',
              onclick: () => {
                const copy = JSON.parse(JSON.stringify(q));
                copy.uid = uid();
                copy.id = '';
                draft.questions.splice(index + 1, 0, copy);
                render();
                persistDraft();
              },
            },
            '⧉',
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'icon-btn icon-btn--danger',
              'aria-label': 'Delete question',
              disabled: draft.questions.length <= 1,
              onclick: () => {
                draft.questions.splice(index, 1);
                render();
                persistDraft();
              },
            },
            '✕',
          ),
        ),
      ),
      h(
        'div',
        { class: 'field-grid' },
        field('Type', typeSel),
        field('Difficulty', diffSel),
        field('Category', bindText(q, 'category', { maxlength: LIMITS.maxCategory })),
        field(
          'Time limit (seconds)',
          bindText(q, 'timeLimit', { inputmode: 'numeric', placeholder: 'none', maxlength: '3' }),
          `${LIMITS.minTimeLimit}-${LIMITS.maxTimeLimit}. Blank = untimed.`,
        ),
      ),
      field(
        'Lesson (optional)',
        bindText(q, 'lesson', { rows: 3, maxlength: LIMITS.maxLesson }, 'textarea'),
        'A short briefing shown before the question, e.g. what a command does. Backticks make `code`.',
      ),
      field(
        'Question',
        bindText(q, 'prompt', { rows: 3, maxlength: LIMITS.maxPrompt, required: true }, 'textarea'),
        'Wrap `commands` in backticks for inline code.',
      ),
      field(
        'Exhibit (optional)',
        bindText(q, 'code', { rows: 3, maxlength: LIMITS.maxCode, class: 'mono', spellcheck: 'false' }, 'textarea'),
        'Device output or a table, shown in a monospace box.',
      ),
      q.type === 'command' ? commandEditor(q) : null,
      q.type === 'command'
        ? null
        : h(
            'fieldset',
            { class: 'choice-editor' },
            h('legend', {}, multi ? 'Choices (tick every correct one)' : 'Choices (pick the correct one)'),
            choiceRows,
            !tf && q.choices.length < LIMITS.maxChoices
              ? h(
                  'button',
                  {
                    type: 'button',
                    class: 'btn btn--ghost btn--small',
                    onclick: () => {
                      q.choices.push({ id: LETTERS[q.choices.length], text: '' });
                      render();
                      persistDraft();
                    },
                  },
                  '+ Add choice',
                )
              : null,
          ),
      field('Explanation (optional)', bindText(q, 'explanation', { rows: 2, maxlength: LIMITS.maxExplanation }, 'textarea'), 'Shown after answering.'),
      live,
    );
    card.addEventListener('input', recheck);
    card.addEventListener('change', recheck);
    if (!myIssues.length) recheck();
    return card;
  }

  function render(issues = []) {
    const focusedUid = document.activeElement?.closest?.('[data-uid]')?.dataset.uid;
    mount(
      root,
      h(
        'div',
        { class: 'toolbar panel' },
        h('button', { type: 'button', class: 'btn btn--primary', onclick: () => actionSave() }, 'Save'),
        h('button', { type: 'button', class: 'btn', onclick: () => actionSave({ thenPlay: true }) }, 'Save & play'),
        h('button', { type: 'button', class: 'btn', onclick: actionExport }, 'Export JSON'),
        h('button', { type: 'button', class: 'btn', onclick: () => fileInput.click() }, 'Import JSON'),
        fileInput,
        h('button', { type: 'button', class: 'btn btn--ghost', onclick: actionNew }, 'New deck'),
        h('span', { id: 'draft-status', class: 'muted toolbar__status' }, draft.originalId ? `Editing saved deck "${draft.originalId}"` : 'Unsaved draft'),
      ),
      renderMeta(issues),
      h(
        'div',
        { class: 'q-list' },
        draft.questions.map((q, i) => renderQuestionCard(q, i, issues)),
      ),
      h(
        'div',
        { class: 'actions add-row' },
        Object.entries(TYPE_LABEL).map(([type, label]) =>
          h(
            'button',
            {
              type: 'button',
              class: 'btn btn--ghost',
              onclick: () => {
                draft.questions.push(blankQuestion(type));
                render();
                persistDraft();
                root.querySelector('.q-card:last-of-type textarea')?.focus();
              },
            },
            `+ ${label}`,
          ),
        ),
      ),
    );
    if (focusedUid) root.querySelector(`[data-uid="${CSS.escape(focusedUid)}"]`)?.scrollIntoView({ block: 'nearest' });
  }

  render();
});
