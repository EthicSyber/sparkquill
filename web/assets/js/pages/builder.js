/**
 * Builder page (builder.html): create, edit, import and export decks.
 *   builder.html               → resume the draft, or start a new deck
 *   builder.html?deck=<id>     → edit a saved custom deck
 *   builder.html?from=<id>     → remix a built-in deck into a new custom deck
 */
import { boot } from '../ui/shell.js';
import '../core/math/kit.js';
import { h, mount, $, param, download, typedMath, DIFFICULTY_LABEL } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { bindText as bindField, field } from '../ui/form.js';
import { makeSortable } from '../ui/reorder.js';
import { openShareDialog } from '../ui/share.js';
import { checkQuestion, validateDeck, slugify, DIFFICULTIES, LANGUAGES, LIMITS, DECK_SCHEMA } from '../core/schema.js';
import { FORMS, FORM_NOTES, MATH_MODE, QUESTION_MODES, isMatch, judge, regexProblem } from '../core/matching.js';
import { loadCustomDecks, saveCustomDeck, loadDeck, parseDeckText, deckToJson } from '../core/decks.js';
import { joinAnswers, splitAnswers } from '../core/labdraft.js';
import { createHistory } from '../core/history.js';
import { Keys } from '../core/storage.js';
import { isSparkQuillError, DeckValidationError } from '../core/errors.js';

const LETTERS = 'ABCDEFGH';
const TYPE_LABEL = {
  'multiple-choice': 'Multiple choice',
  'true-false': 'True / false',
  'multi-select': 'Select all that apply',
  command: 'Typed answer',
  ordering: 'Put in order',
  matching: 'Match pairs',
};
const MATCH_LABEL = {
  command: 'Command (loose spacing)',
  abbrev: 'Abbreviations (Cisco)',
  code: 'Code (loose spacing)',
  exact: 'Exact text',
  regex: 'Regular expression',
  math: 'Math (1/2 = 0.5)',
};
const GRAPH_EXAMPLE = `alt: The line y = mx + b, with a slope and a starting height you can change.
x: -5..5
y: -5..5
slider m = 1 (-3..3 step 0.5)
slider b = 0 (-4..4 step 0.5)
y = m*x + b
point (0, b)
show "Slope" = m`;
const FORM_LABEL = {
  any: 'Any way',
  simplest: 'Simplest form',
  expanded: 'Multiplied out',
  factored: 'Factored',
  scientific: 'Scientific notation',
  split: 'Taken apart',
  joined: 'One function',
  general: 'With + C',
  inside: 'With every not in front of a letter',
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
const COMMAND_DEFAULTS = { shell: '', acceptText: '', match: 'command', caseMode: '', language: '', multiline: '', example: '', form: 'any', tolerance: '' };

const CHOICES_LEGEND = {
  'multi-select': 'Choices (tick every correct one)',
  ordering: 'Choices (in the right order; the player sees them mixed up)',
  matching: 'Choices (each with what it goes with)',
};

/** A deck with more questions than this opens with its cards folded. */
const FOLD_OVER = 8;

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
    decoysText: '',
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
  return {
    docId: uid(),
    originalId: null,
    id: '',
    idTouched: false,
    title: '',
    description: '',
    tags: '',
    examQuestions: '',
    examMinutes: '',
    examDomains: '',
    questions: [blankQuestion()],
  };
}

/** The choices as the editor lists them: an ordering question in its right order. */
function draftChoices(q) {
  const ids = q.type === 'ordering' ? q.answer : (q.choices || []).map((c) => c.id);
  return ids.map((id) => ({ ...q.choices.find((c) => c.id === id) }));
}

/** The accepted answers in the text box: one per line, or several lines each and parted by ---. */
const isTall = (q) => Boolean(q.multiline) && q.match !== MATH_MODE;
const acceptedIn = (q) => (isTall(q) ? splitAnswers(`${q.acceptText || ''}\n---`) : (q.acceptText || '').split('\n').filter((line) => line.trim()));

/** Deck → editable draft. */
function toDraft(deck, { asCopy = false } = {}) {
  return {
    docId: uid(),
    originalId: asCopy ? null : deck.id,
    id: asCopy ? `${deck.id}-remix`.slice(0, 64) : deck.id,
    idTouched: true,
    title: asCopy ? `${deck.title} (remix)`.slice(0, LIMITS.maxTitle) : deck.title,
    description: deck.description || '',
    tags: (deck.tags || []).join(', '),
    examQuestions: deck.exam ? String(deck.exam.questions) : '',
    examMinutes: deck.exam?.minutes ? String(deck.exam.minutes) : '',
    examDomains: (deck.exam?.domains || []).map((d) => `${d.category} = ${d.weight}`).join('\n'),
    questions: deck.questions.map((q) => ({
      uid: uid(),
      id: q.id,
      type: q.type,
      prompt: q.prompt,
      code: q.code || '',
      imageFile: q.image?.file || '',
      imageAlt: q.image?.alt || '',
      graph: q.graph || '',
      category: q.category || '',
      difficulty: q.difficulty || '',
      explanation: q.explanation || '',
      lesson: q.lesson || '',
      timeLimit: q.timeLimit ? String(q.timeLimit) : '',
      choices: draftChoices(q),
      decoysText: (q.decoys || []).join('\n'),
      answer: Array.isArray(q.answer) ? [...q.answer] : q.answer || '',
      shell: q.shell || '',
      acceptText: q.multiline ? joinAnswers(q.accept) : (q.accept || []).join('\n'),
      multiline: q.multiline ? 'yes' : '',
      example: q.example || '',
      match: q.match || 'command',
      caseMode: q.caseSensitive === true ? 'yes' : q.caseSensitive === false ? 'no' : '',
      language: q.language || '',
      form: q.form || 'any',
      tolerance: q.tolerance ? String(q.tolerance) : '',
    })),
  };
}

/** Draft question → schema question (empty optional fields dropped). */
function toQuestion(q, fallbackId) {
  const out = { id: q.id || fallbackId, type: q.type, prompt: q.prompt };
  if (q.type === 'command') {
    if ((q.shell || '').trim()) out.shell = q.shell;
    out.accept = acceptedIn(q);
    if (q.match && q.match !== 'command') out.match = q.match;
    if (q.match === MATH_MODE) {
      if (q.form && q.form !== 'any') out.form = q.form;
      const tolerance = String(q.tolerance ?? '').trim();
      if (tolerance) out.tolerance = Number.isFinite(Number(tolerance)) ? Number(tolerance) : tolerance;
    } else {
      if (q.caseMode) out.caseSensitive = q.caseMode === 'yes';
      if (q.language) out.language = q.language;
      if (q.multiline) out.multiline = true;
    }
    if ((q.example || '').trim()) out.example = q.example;
  } else if (q.type === 'matching') {
    out.choices = q.choices.map((c) => ({ id: c.id, text: c.text, pair: c.pair || '' }));
    const decoys = (q.decoysText || '').split('\n').filter((line) => line.trim());
    if (decoys.length) out.decoys = decoys;
  } else if (q.type === 'ordering') {
    out.choices = q.choices.map((c) => ({ id: c.id, text: c.text }));
    out.answer = q.choices.map((c) => c.id);
  } else {
    out.choices = q.choices.map((c) => ({ id: c.id, text: c.text }));
    out.answer = q.answer;
  }
  if (q.code.trim()) out.code = q.code;
  if ((q.imageFile || '').trim() || (q.imageAlt || '').trim()) out.image = { file: q.imageFile.trim(), alt: q.imageAlt };
  if ((q.graph || '').trim()) out.graph = q.graph;
  if (q.category.trim()) out.category = q.category;
  if (q.difficulty) out.difficulty = q.difficulty;
  if (q.explanation.trim()) out.explanation = q.explanation;
  if ((q.lesson || '').trim()) out.lesson = q.lesson;
  const limit = String(q.timeLimit ?? '').trim();
  // Anything that is not a whole number goes through as text, so the validator explains what is wrong.
  if (limit) out.timeLimit = /^\d+$/.test(limit) ? Number(limit) : limit;
  return out;
}

/** Text that should be a whole number. Anything else goes through as it is, so the validator explains what is wrong. */
const numberIn = (value) => (/^\d+$/.test(value.trim()) ? Number(value) : value.trim());

/** The mock exam fields → `exam`, or null when they are all empty. */
function toExam({ examQuestions, examMinutes, examDomains }) {
  if (![examQuestions, examMinutes, examDomains].some((v) => v.trim())) return null;
  const exam = { questions: numberIn(examQuestions) };
  if (examMinutes.trim()) exam.minutes = numberIn(examMinutes);
  exam.domains = examDomains
    .split('\n')
    .filter((line) => line.trim())
    .map((line) => {
      const at = line.lastIndexOf('=');
      return at < 0 ? { category: line, weight: '' } : { category: line.slice(0, at), weight: numberIn(line.slice(at + 1).replace('%', '')) };
    });
  return exam;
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
  const exam = toExam(draft);
  if (exam) deck.exam = exam;
  return deck;
}

/** Re-letter choices A, B, C… after add/remove, keeping the answer pointing at the same choices. */
function relabel(q) {
  const map = {};
  q.choices = q.choices.map((c, i) => {
    map[c.id] = LETTERS[i];
    return { ...c, id: LETTERS[i] };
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
    const d = { ...blankDraft(), ...saved, docId: uid() };
    d.questions = saved.questions.map((q) => ({ ...blankQuestion(q.type), ...q, uid: uid() }));
    if (!d.questions.length) d.questions = [blankQuestion()];
    return d;
  }

  function storeDraft() {
    clearTimeout(saveTimer);
    saveTimer = null;
    try {
      store.set(Keys.builderDraft, draft);
      $('#draft-status').textContent = `Draft autosaved ${new Date().toLocaleTimeString()}`;
    } catch (err) {
      toastError(err);
    }
  }

  function persistDraft() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(storeDraft, 400);
  }

  // Leaving right after a keystroke must not lose it.
  window.addEventListener('pagehide', () => {
    if (saveTimer) storeDraft();
  });

  /* -------------------------------------------------- undo, redo and folding */
  const history = createHistory(draft);
  /** The saved deck each draft belongs to, so an undo past a save still knows it. */
  const savedAs = new Map();
  const undoBtn = h('button', { type: 'button', class: 'btn btn--ghost', title: 'Ctrl+Z or ⌘Z', onclick: () => travel('undo') }, 'Undo');
  const redoBtn = h('button', { type: 'button', class: 'btn btn--ghost', title: 'Ctrl+Shift+Z or ⇧⌘Z', onclick: () => travel('redo') }, 'Redo');
  const folded = new Set();

  function showHistory() {
    undoBtn.disabled = !history.canUndo;
    redoBtn.disabled = !history.canRedo;
  }

  /** Call after every change to the draft. `key` names the text field, so a burst of typing is one step. */
  function changed(key = null) {
    history.record(draft, { key });
    showHistory();
    persistDraft();
  }

  function travel(direction) {
    const state = history[direction]();
    if (!state) return;
    draft = state;
    if (savedAs.has(draft.docId)) draft.originalId = savedAs.get(draft.docId);
    render();
    persistDraft();
  }

  document.addEventListener('keydown', (event) => {
    if (!(event.ctrlKey || event.metaKey) || event.altKey || event.target.closest?.('.try')) return;
    const key = event.key.toLowerCase();
    if (key !== 'z' && !(key === 'y' && event.ctrlKey)) return;
    event.preventDefault();
    travel(key === 'y' || event.shiftKey ? 'redo' : 'undo');
  });

  function foldLongDeck() {
    folded.clear();
    if (draft.questions.length > FOLD_OVER) for (const q of draft.questions) folded.add(q.uid);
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
      foldLongDeck();
      render();
      changed();
      toast(`Imported "${deck.title}" (${deck.questions.length} questions).`, 'success');
    } catch (err) {
      toastError(err);
    }
  });

  function actionNew() {
    // eslint-disable-next-line no-alert
    if (!window.confirm('Start a new deck? Undo brings this draft back until you leave the page.')) return;
    draft = blankDraft();
    render();
    changed();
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
      savedAs.set(draft.docId, deck.id);
      history.amend(draft);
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

  function actionShare() {
    try {
      openShareDialog(store, 'deck', validateAll());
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
  /** A text field of the draft. `sync` runs after each edit, before the edit is remembered. */
  function bindText(obj, key, attrs, tag, sync = () => {}) {
    const field = uid();
    return bindField(obj, key, attrs, tag, () => {
      sync();
      changed(field);
    });
  }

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
    const idIn = bindText(draft, 'id', { maxlength: 64, pattern: '[a-z0-9-]+', placeholder: 'auto from title', spellcheck: 'false' }, 'input', () => {
      draft.idTouched = true;
    });
    const titleIn = bindText(draft, 'title', { maxlength: LIMITS.maxTitle, required: true, placeholder: 'e.g. OSPF deep dive' }, 'input', () => {
      if (draft.idTouched) return;
      draft.id = slugify(draft.title);
      idIn.value = draft.id;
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
        field('Tags', bindText(draft, 'tags', { placeholder: 'routing, cisco-ios, ccna' }), 'Comma separated: the area, the system and the exam.'),
      ),
      field('Description', bindText(draft, 'description', { rows: 2, maxlength: LIMITS.maxDescription }, 'textarea')),
      h(
        'details',
        { class: 'exam-edit', open: Boolean(draft.examQuestions || draft.examDomains) },
        h('summary', {}, 'Mock exam (optional)'),
        h(
          'div',
          { class: 'field-grid' },
          field('Questions in the real exam', bindText(draft, 'examQuestions', { inputmode: 'numeric', maxlength: '4' })),
          field('Minutes', bindText(draft, 'examMinutes', { inputmode: 'numeric', maxlength: '3' }), 'Blank = 72 seconds a question.'),
        ),
        field(
          'Domains',
          bindText(draft, 'examDomains', { rows: 4, placeholder: 'Networking = 60\nSecurity = 40' }, 'textarea'),
          'One per line: a category of your questions, = and its percent of the exam.',
        ),
      ),
      issueList(deckIssues),
    );
  }

  /** The lines of a graph, and the graph they make. */
  function graphEditor(q) {
    const preview = h('div', { class: 'graph-box', 'aria-live': 'polite' });
    const draw = () => {
      if ((q.graph || '').trim()) import('../ui/graph.js').then(({ previewGraph }) => previewGraph(preview, q.graph), toastError);
      else mount(preview);
    };
    const lines = bindText(
      q,
      'graph',
      { rows: 6, maxlength: LIMITS.maxGraph, class: 'mono', spellcheck: 'false', placeholder: GRAPH_EXAMPLE },
      'textarea',
      draw,
    );
    draw();
    const example = h(
      'button',
      {
        type: 'button',
        class: 'btn btn--ghost btn--small',
        onclick: () => {
          lines.value = GRAPH_EXAMPLE;
          lines.dispatchEvent(new Event('input', { bubbles: true }));
        },
      },
      'Start from an example',
    );
    return h(
      'div',
      {},
      field('Graph', lines, 'One thing to draw per line. The line "alt:" says in words what it shows. The Math guide on the Docs page lists every line.'),
      (q.graph || '').trim() ? null : example,
      preview,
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
        if (key === 'match') render(); // the example field comes and goes
        changed();
        tryIt();
      });
      return el;
    };
    const isMath = q.match === MATH_MODE;
    const tall = isTall(q);
    const tryInput = h(tall ? 'textarea' : 'input', {
      ...(tall ? { rows: '3' } : { type: 'text' }),
      class: 'mono',
      spellcheck: 'false',
      autocomplete: 'off',
      placeholder: 'Type an answer to test it',
      'aria-label': 'Test an answer',
    });
    const tryOut = h('span', { class: 'try__out', 'aria-live': 'polite' });
    function tryIt() {
      const accept = acceptedIn(q);
      const bad = q.match === 'regex' ? accept.map(regexProblem).find(Boolean) : null;
      if (!tryInput.value.trim() || !accept.length) {
        tryOut.textContent = '';
        tryOut.className = 'try__out';
      } else if (bad) {
        tryOut.textContent = `Pattern ${bad}`;
        tryOut.className = 'try__out is-bad';
      } else if (isMath) {
        tryMath(accept);
      } else {
        const caseSensitive = q.caseMode ? q.caseMode === 'yes' : null;
        const ok = isMatch(tryInput.value, accept, q.match || 'command', caseSensitive, { multiline: Boolean(q.multiline), language: q.language });
        tryOut.textContent = ok ? '✓ accepted' : '✕ not accepted';
        tryOut.className = `try__out ${ok ? 'is-ok' : 'is-bad'}`;
      }
    }
    function tryMath(accept) {
      const show = (isOk, ...words) => {
        mount(tryOut, words);
        tryOut.className = `try__out ${isOk ? 'is-ok' : 'is-bad'}`;
      };
      try {
        const found = judge(tryInput.value, accept, q.form || 'any', Number(q.tolerance) || 0);
        const read = [' It is read as ', typedMath(tryInput.value), '.'];
        if (found === 'form') show(false, FORM_NOTES[q.form], read);
        else show(found === 'right', found === 'right' ? '✓ accepted.' : '✕ not accepted.', read);
      } catch (err) {
        if (!isSparkQuillError(err)) throw err;
        show(false, err.message);
      }
    }
    tryInput.addEventListener('input', tryIt);
    const acceptIn = bindText(
      q,
      'acceptText',
      {
        rows: tall ? 6 : 3,
        class: 'mono',
        spellcheck: 'false',
        placeholder: tall ? 'interface g0/1\nno shutdown\n---' : isMath ? 'x = 5' : 'show ip route\nsh ip ro',
      },
      'textarea',
    );
    acceptIn.addEventListener('input', tryIt);
    const linesSel = h(
      'select',
      {},
      h('option', { value: '', selected: !q.multiline }, 'One line'),
      h('option', { value: 'yes', selected: Boolean(q.multiline) }, 'Several lines'),
    );
    linesSel.addEventListener('change', () => {
      const accept = acceptedIn(q);
      q.multiline = linesSel.value;
      if (q.multiline) q.acceptText = accept.length ? `${accept.join('\n---\n')}\n---` : '';
      else q.acceptText = accept.join('\n');
      render();
      changed();
    });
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
        field('Matching', select('match', QUESTION_MODES, MATCH_LABEL)),
        isMath
          ? [
              field('Written', select('form', FORMS, FORM_LABEL), 'What the question asks for, such as "simplify" or "factor".'),
              field(
                'May be off by',
                bindText(q, 'tolerance', { inputmode: 'decimal', maxlength: 12, placeholder: '0.01' }),
                'For rounded answers. Blank: exact.',
              ),
            ]
          : [
              field('Language', select('language', LANGUAGES, LANGUAGE_LABEL, 'Not set')),
              field('Lines', linesSel, 'Several lines suit a config block or a short script.'),
              field('Case', select('caseMode', ['yes', 'no'], { yes: 'Must match', no: 'Ignored' }, 'Mode default')),
            ],
      ),
      field(
        'Accepted answers',
        acceptIn,
        tall
          ? `Up to ${LIMITS.maxAccept}. End each one with a line that says ---. Any one counts as correct.`
          : isMath
            ? 'One is enough: anything equal to it counts. Several solutions go on one line, such as 2, -3.'
            : `One per line, up to ${LIMITS.maxAccept}. Any one counts as correct.`,
      ),
      q.match === 'regex' || q.example
        ? field(
            'Example answer',
            bindText(q, 'example', { maxlength: LIMITS.maxAcceptText, class: 'mono', spellcheck: 'false' }),
            'Shown after answering, instead of the pattern.',
          )
        : null,
      h('div', { class: 'try' }, tryInput, tryOut),
    );
  }

  function renderQuestionCard(q, index, issues) {
    const prefix = `questions[${index}]`;
    const myIssues = issuesFor(prefix, issues);
    const multi = q.type === 'multi-select';
    const tf = q.type === 'true-false';
    const isOrdering = q.type === 'ordering';
    const isMatching = q.type === 'matching';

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
      changed();
    });

    const diffSel = h(
      'select',
      {},
      h('option', { value: '' }, 'Unrated'),
      DIFFICULTIES.map((d) => h('option', { value: d, selected: d === q.difficulty }, DIFFICULTY_LABEL[d])),
    );
    diffSel.addEventListener('change', () => {
      q.difficulty = diffSel.value;
      changed();
    });

    const moveChoice = (from, to) => {
      q.choices.splice(to, 0, ...q.choices.splice(from, 1));
      relabel(q);
      render();
      changed();
    };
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
        changed();
      });
      const text = bindText(c, 'text', { maxlength: LIMITS.maxChoiceText, placeholder: `Choice ${c.id}`, readonly: tf, 'aria-label': `Choice ${c.id} text` });
      return h(
        'div',
        { class: ['choice-row', isMatching && 'choice-row--pair'] },
        h('span', { class: 'choice-row__id' }, c.id),
        text,
        isMatching
          ? bindText(c, 'pair', { maxlength: LIMITS.maxChoiceText, placeholder: `Goes with ${c.id}`, 'aria-label': `What choice ${c.id} goes with` })
          : null,
        isOrdering
          ? h(
              'span',
              { class: 'choice-row__mark' },
              [
                [-1, 'up', '↑'],
                [1, 'down', '↓'],
              ].map(([by, word, sign]) =>
                h(
                  'button',
                  {
                    type: 'button',
                    class: 'icon-btn',
                    'aria-label': `Move choice ${c.id} ${word}`,
                    disabled: ci + by < 0 || ci + by >= q.choices.length,
                    onclick: () => moveChoice(ci, ci + by),
                  },
                  sign,
                ),
              ),
            )
          : null,
        isOrdering || isMatching ? null : h('label', { class: 'choice-row__mark' }, marker, h('span', {}, 'correct')),
        !tf
          ? h(
              'button',
              {
                type: 'button',
                class: 'icon-btn',
                'aria-label': `Remove choice ${c.id}`,
                disabled: q.choices.length <= (isOrdering ? LIMITS.minOrdering : LIMITS.minChoices),
                onclick: () => {
                  q.choices.splice(ci, 1);
                  if (multi) q.answer = q.answer.filter((a) => a !== c.id);
                  else if (q.answer === c.id) q.answer = '';
                  relabel(q);
                  render();
                  changed();
                },
              },
              '✕',
            )
          : null,
      );
    });

    const isFolded = folded.has(q.uid);
    const fold = () => {
      if (isFolded) folded.delete(q.uid);
      else folded.add(q.uid);
      const next = renderQuestionCard(q, index, issues);
      card.replaceWith(next);
      next.querySelector('.q-card__fold').focus();
    };

    const left = h('span', { class: 'q-card__left' });
    const live = h('div', { class: 'live-issues' }, issueList(myIssues));
    const recheck = () => {
      const { issues: now } = checkQuestion(toQuestion(q, q.id || 'q0'), 'question');
      mount(live, now.length ? h('p', { class: 'field__hint' }, `${now.length} thing(s) left to fill in.`) : h('p', { class: 'field__hint ok' }, '✓ Ready'));
      left.textContent = now.length ? `${now.length} left` : '✓';
      left.classList.toggle('ok', !now.length);
    };

    const card = h(
      'article',
      { class: ['panel', 'q-card', myIssues.length && 'is-invalid'], dataset: { uid: q.uid } },
      h(
        'header',
        { class: 'q-card__head' },
        h('span', { class: 'drag-handle', 'aria-hidden': 'true', title: 'Drag to reorder' }, '⋮⋮'),
        h(
          'h3',
          {},
          h(
            'button',
            { type: 'button', class: 'q-card__fold', 'aria-expanded': String(!isFolded), onclick: fold },
            h('span', { class: 'q-card__caret', 'aria-hidden': 'true' }, isFolded ? '▸' : '▾'),
            ` #${index + 1}`,
            h('span', { class: 'q-card__about' }, ` ${q.prompt.trim().split('\n')[0] || TYPE_LABEL[q.type]}`),
          ),
        ),
        left,
        h(
          'div',
          { class: 'q-card__tools' },
          h(
            'button',
            { type: 'button', class: 'icon-btn', 'aria-label': 'Move up', disabled: index === 0, onclick: () => moveQuestion(index, index - 1) },
            '↑',
          ),
          h(
            'button',
            {
              type: 'button',
              class: 'icon-btn',
              'aria-label': 'Move down',
              disabled: index === draft.questions.length - 1,
              onclick: () => moveQuestion(index, index + 1),
            },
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
                changed();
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
                changed();
              },
            },
            '✕',
          ),
        ),
      ),
      isFolded
        ? null
        : h(
            'div',
            { class: 'q-card__body' },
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
              bindText(q, 'prompt', { name: 'prompt', rows: 3, maxlength: LIMITS.maxPrompt, required: true }, 'textarea'),
              'Wrap `commands` in backticks for inline code, and math in $`x^2`$.',
            ),
            field(
              'Exhibit (optional)',
              bindText(q, 'code', { rows: 3, maxlength: LIMITS.maxCode, class: 'mono', spellcheck: 'false' }, 'textarea'),
              'Device output or a table, shown in a monospace box.',
            ),
            q.imageFile || q.imageAlt
              ? h(
                  'div',
                  { class: 'field-grid' },
                  field(
                    'Picture',
                    bindText(q, 'imageFile', { maxlength: LIMITS.maxImageName, class: 'mono', spellcheck: 'false' }),
                    'A file in decks/images. Clear both boxes to remove it.',
                  ),
                  field(
                    'Picture in words',
                    bindText(q, 'imageAlt', { rows: 3, maxlength: LIMITS.maxAlt }, 'textarea'),
                    'Everything the question needs from it.',
                  ),
                )
              : null,
            h('details', { class: 'graph-editor', open: Boolean(q.graph) }, h('summary', {}, 'Graph or shape (optional)'), graphEditor(q)),
            q.type === 'command' ? commandEditor(q) : null,
            q.type === 'command'
              ? null
              : h(
                  'fieldset',
                  { class: 'choice-editor' },
                  h('legend', {}, CHOICES_LEGEND[q.type] ?? 'Choices (pick the correct one)'),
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
                            changed();
                          },
                        },
                        '+ Add choice',
                      )
                    : null,
                  isMatching
                    ? field(
                        'Extra options (optional)',
                        bindText(q, 'decoysText', { rows: 2 }, 'textarea'),
                        `One per line, up to ${LIMITS.maxDecoys}. They go with nothing, so the last match can't be guessed.`,
                      )
                    : null,
                ),
            field('Explanation (optional)', bindText(q, 'explanation', { rows: 2, maxlength: LIMITS.maxExplanation }, 'textarea'), 'Shown after answering.'),
            live,
          ),
    );
    card.addEventListener('input', recheck);
    card.addEventListener('change', recheck);
    if (!myIssues.length) recheck();
    else left.textContent = `${myIssues.length} to fix`;
    return card;
  }

  function moveQuestion(from, to) {
    if (to < 0 || to >= draft.questions.length) return;
    draft.questions.splice(to, 0, ...draft.questions.splice(from, 1));
    render();
    changed();
  }

  const CONTROLS = 'button, input, select, textarea';

  /** Where the keyboard focus is, in words that still make sense after everything is drawn again. */
  function focusPlace() {
    const el = document.activeElement;
    if (!root.contains(el)) return null;
    const card = el.closest('[data-uid]');
    return { uid: card?.dataset.uid, index: [...(card || root).querySelectorAll(CONTROLS)].indexOf(el), caret: el.selectionStart ?? null };
  }

  function returnFocus({ uid: cardId, index, caret }) {
    const box = cardId ? root.querySelector(`[data-uid="${CSS.escape(cardId)}"]`) : root;
    if (!box) return;
    const controls = [...box.querySelectorAll(CONTROLS)];
    let el = controls[index];
    // "Move up" on the first card is off: stay next to it.
    if (el?.disabled) el = [controls[index + 1], controls[index - 1]].find((c) => c && !c.disabled);
    el ??= box.querySelector('.q-card__fold');
    if (!el) return;
    el.focus({ preventScroll: true });
    if (caret !== null && /^(text|textarea)$/.test(el.type)) el.setSelectionRange(caret, caret);
    el.scrollIntoView({ block: 'nearest' });
  }

  function foldAll(on) {
    folded.clear();
    if (on) for (const q of draft.questions) folded.add(q.uid);
    render();
  }

  function render(issues = []) {
    const focus = focusPlace();
    draft.questions.forEach((q, i) => {
      if (issuesFor(`questions[${i}]`, issues).length) folded.delete(q.uid);
    });
    showHistory();
    const list = h(
      'div',
      { class: 'q-list' },
      draft.questions.map((q, i) => renderQuestionCard(q, i, issues)),
    );
    makeSortable(list, { item: '.q-card', handle: '.drag-handle', onMove: moveQuestion });
    mount(
      root,
      h(
        'div',
        { class: 'toolbar panel' },
        h('button', { type: 'button', class: 'btn btn--primary', onclick: () => actionSave() }, 'Save'),
        h('button', { type: 'button', class: 'btn', onclick: () => actionSave({ thenPlay: true }) }, 'Save & play'),
        h('button', { type: 'button', class: 'btn', onclick: actionExport }, 'Export JSON'),
        h('button', { type: 'button', class: 'btn', onclick: actionShare }, 'Share'),
        h('button', { type: 'button', class: 'btn', onclick: () => fileInput.click() }, 'Import JSON'),
        fileInput,
        h('button', { type: 'button', class: 'btn btn--ghost', onclick: actionNew }, 'New deck'),
        undoBtn,
        redoBtn,
        h('span', { id: 'draft-status', class: 'muted toolbar__status' }, draft.originalId ? `Editing saved deck "${draft.originalId}"` : 'Unsaved draft'),
      ),
      renderMeta(issues),
      h(
        'div',
        { class: 'q-list__head' },
        h('h2', { class: 'section-title' }, `Questions (${draft.questions.length})`),
        h('button', { type: 'button', class: 'btn btn--ghost btn--small', onclick: () => foldAll(true) }, 'Fold all'),
        h('button', { type: 'button', class: 'btn btn--ghost btn--small', onclick: () => foldAll(false) }, 'Unfold all'),
      ),
      list,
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
                changed();
                root.querySelector('.q-card:last-of-type [name="prompt"]')?.focus();
              },
            },
            `+ ${label}`,
          ),
        ),
      ),
    );
    if (focus) returnFocus(focus);
  }

  foldLongDeck();
  render();
});
