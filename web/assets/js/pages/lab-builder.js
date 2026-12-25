/**
 * Lab builder page (lab-builder.html): write a Terminal Lab and try it while you write.
 *   lab-builder.html               → resume the draft, or start a new lab
 *   lab-builder.html?lab=<id>      → edit a lab saved in this browser
 *   lab-builder.html?from=<id>     → copy a published lab into a new one
 */
import { boot } from '../ui/shell.js';
import { openShareDialog } from '../ui/share.js';
import { h, mount, $, param, download, DIFFICULTY_LABEL } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { bindSelect, bindText, field, issueList } from '../ui/form.js';
import { PLATFORM_LABEL, SHELL_LABEL } from '../ui/labgrid.js';
import { createTerm, keyHints } from '../ui/term.js';
import { CODE_SHELLS, LAB_LIMITS, LabSession, checkLab, homeDir, loadLab, loadLabCatalog, validateLab } from '../core/lab.js';
import { MAX_CONFIG } from '../core/iosconf.js';
import { FS_LIMITS, FS_SHELLS } from '../core/labfs.js';
import {
  PLACES,
  blankCommand,
  blankFile,
  blankLab,
  blankObjective,
  caseDefault,
  freeId,
  playable,
  removeObjective,
  repairDraft,
  splitAnswers,
  toDraft,
  toLab,
  tryObjectives,
} from '../core/labdraft.js';
import { CUSTOM, labToJson, loadCustomLabs, parseLabText, saveCustomLab } from '../core/labstore.js';
import { MATCH_MODES, isMatch, regexProblem } from '../core/matching.js';
import { DIFFICULTIES, slugify } from '../core/schema.js';
import { Keys } from '../core/storage.js';
import { LabValidationError, isSparkQuillError } from '../core/errors.js';

const MATCH_LABEL = {
  command: 'Command (loose spacing)',
  abbrev: 'Abbreviations (Cisco)',
  code: 'Code (loose spacing)',
  exact: 'Exact text',
  regex: 'Regular expression',
};
const LISTS = {
  files: { title: 'Files', add: '+ File', blank: blankFile, max: FS_LIMITS.maxFiles },
  objectives: { title: 'Objectives', add: '+ Objective', blank: blankObjective, max: LAB_LIMITS.maxObjectives },
  commands: { title: 'Extra commands', add: '+ Command', blank: blankCommand, max: LAB_LIMITS.maxCommands },
};
const MONO = { class: 'mono', spellcheck: 'false', autocapitalize: 'off' };

boot(async ({ store }) => {
  const root = $('#lab-builder');
  const open = new WeakSet(); // the cards that are unfolded
  let draft = null;
  let saveTimer = null;
  let checkTimer = null;
  let cards = []; // { list, item, el, status, live } for each card on the page
  let session = null;
  let term = null;
  let triedJson = '';

  const editId = param('lab');
  const fromId = param('from');
  if (editId) {
    const lab = loadCustomLabs(store)[editId];
    if (!lab) toast(`No saved lab called "${editId}" in this browser. Starting fresh.`, 'warn');
    draft = lab ? toDraft(lab) : blankLab();
  } else if (fromId) {
    await copyPublished(fromId);
  } else {
    const saved = store.get(Keys.labDraft);
    draft = saved && typeof saved === 'object' ? repairDraft(saved) : blankLab();
  }
  if (draft.objectives.length === 1) open.add(draft.objectives[0]);

  async function copyPublished(id) {
    const lab = await loadLab(id);
    draft = toDraft(lab, { asCopy: true });
    toast(`Copied "${lab.title}". Save it to keep your version.`, 'info');
  }

  const shell = () => draft.place.split('/')[1];
  const hasFiles = () => FS_SHELLS.includes(shell());

  function saveDraft() {
    clearTimeout(saveTimer);
    saveTimer = null;
    try {
      store.set(Keys.labDraft, draft);
      $('#draft-status').textContent = `Draft autosaved ${new Date().toLocaleTimeString()}`;
    } catch (err) {
      toastError(err);
    }
  }
  window.addEventListener('pagehide', () => saveTimer && saveDraft());

  /** After every edit: save the draft and check it again, a moment later. */
  function changed() {
    clearTimeout(saveTimer);
    saveTimer = setTimeout(saveDraft, 400);
    clearTimeout(checkTimer);
    checkTimer = setTimeout(check, 250);
  }

  /* ---------------------------------------------------------------- toolbar */
  function replaceDraft(next) {
    draft = next;
    if (draft.objectives.length === 1) open.add(draft.objectives[0]);
    session = null;
    render();
    changed();
  }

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
      const lab = parseLabText(await file.text(), { fileName: file.name });
      replaceDraft({ ...toDraft(lab), originalId: null });
      toast(`Imported "${lab.title}".`, 'success');
    } catch (err) {
      toastError(err);
    }
  });

  // eslint-disable-next-line no-alert
  const sure = (what) => window.confirm(`${what} Changes to this draft that you haven't saved will be lost.`);

  /** "Start from a published lab": filled when the list arrives; without it the builder works all the same. */
  const starter = h('select', { 'aria-label': 'Start from a published lab', disabled: true }, h('option', { value: '' }, 'Start from a lab…'));
  starter.addEventListener('change', async () => {
    const id = starter.value;
    starter.value = '';
    if (!id || !sure('Copy that lab?')) return;
    try {
      await copyPublished(id);
      replaceDraft(draft);
    } catch (err) {
      toastError(err);
    }
  });
  loadLabCatalog()
    .then(({ labs }) => {
      starter.append(...labs.map((l) => h('option', { value: l.id }, `${SHELL_LABEL[l.shell]}: ${l.title}`)));
      starter.disabled = false;
    })
    .catch(toastError);

  function validated() {
    return validateLab(toLab(draft), { source: draft.title || 'This lab' });
  }

  function actionSave({ thenPlay = false } = {}) {
    try {
      const lab = validated();
      const saved = loadCustomLabs(store);
      // eslint-disable-next-line no-alert
      if (saved[lab.id] && lab.id !== draft.originalId && !window.confirm(`A saved lab already uses the id "${lab.id}". Overwrite it?`)) return;
      if (draft.originalId && draft.originalId !== lab.id) {
        const { [draft.originalId]: renamed, ...rest } = store.get(Keys.customLabs, {}) || {};
        if (renamed) store.set(Keys.customLabs, rest);
      }
      saveCustomLab(store, lab);
      draft.originalId = lab.id;
      draft.id = lab.id;
      draft.idTouched = true;
      store.set(Keys.labDraft, draft);
      toast(`Saved "${lab.title}" to this browser.`, 'success');
      if (thenPlay) window.location.href = `terminal.html?lab=${encodeURIComponent(CUSTOM + lab.id)}`;
      else render();
    } catch (err) {
      reportInvalid(err);
    }
  }

  function actionExport() {
    try {
      const lab = validated();
      download(`${lab.id}.json`, labToJson(lab));
    } catch (err) {
      reportInvalid(err);
    }
  }

  function actionShare() {
    try {
      openShareDialog(store, 'lab', validated());
    } catch (err) {
      reportInvalid(err);
    }
  }

  function reportInvalid(err) {
    if (!isSparkQuillError(err)) throw err;
    if (!(err instanceof LabValidationError)) {
      toastError(err);
      return;
    }
    for (const { path } of err.issues) {
      const m = /^(\w+)\[(\d+)\]/.exec(path);
      if (m && draft[m[1]]?.[Number(m[2])]) open.add(draft[m[1]][Number(m[2])]);
    }
    render();
    toast(`Fix ${err.issues.length} problem${err.issues.length === 1 ? '' : 's'} first. They are marked in red.`, 'error', { timeout: 7000 });
    root.querySelector('.is-invalid')?.scrollIntoView({ block: 'center' });
  }

  /* ----------------------------------------------------------------- checks */
  const metaLive = h('div', { class: 'live-issues' });
  const summary = h('div', { class: 'lab-check', role: 'status' });

  function check() {
    const raw = toLab(draft);
    const { lab, issues } = checkLab(raw);
    const tried = lab ? tryObjectives(lab) : [];
    const mine = issues.filter((i) => !/^\w+\[\d+\]/.test(i.path));
    mount(metaLive, issueList(mine));
    metaLive.parentElement?.classList.toggle('is-invalid', mine.length > 0);
    let left = issues.length;
    for (const card of cards) {
      const i = draft[card.list].indexOf(card.item);
      const prefix = `${card.list}[${i}]`;
      const own = issues.filter((x) => x.path === prefix || x.path.startsWith(`${prefix}.`));
      const run = card.list === 'objectives' ? tried[i] : null;
      const wrong = run ? run.problems : [];
      left += wrong.length;
      card.el.classList.toggle('is-invalid', own.length + wrong.length > 0);
      card.status.textContent = own.length + wrong.length ? `${own.length + wrong.length} to fix` : lab ? '✓' : '';
      card.status.className = `lab-card__status ${own.length + wrong.length ? 'is-bad' : 'is-ok'}`;
      mount(
        card.live,
        issueList([...own, ...wrong.map((message) => ({ path: '', message }))], prefix),
        run?.ok && run.line
          ? h(
              'div',
              { class: 'lab-card__tried' },
              h('p', { class: 'field__hint' }, 'A player sees:'),
              h('pre', { class: 'mono' }, `${run.line}\n${run.output || '(nothing)'}`.slice(0, 1500)),
            )
          : null,
      );
    }
    mount(
      summary,
      lab && !left
        ? h(
            'p',
            { class: 'is-ok' },
            `✓ Ready. ${lab.objectives.length === 1 ? 'The objective was' : `All ${lab.objectives.length} objectives were`} solved with every accepted answer.`,
          )
        : h('p', { class: 'is-bad' }, `${left} thing${left === 1 ? '' : 's'} left to fix. Look for the red marks.`),
    );
    refreshTerm(playable(raw));
  }

  /* --------------------------------------------------------------- terminal */
  const termBox = h('div', {});

  /** Keep the terminal on the newest draft. It stays in its folder, and the objectives start over. */
  function refreshTerm(lab) {
    const json = JSON.stringify(lab);
    if (!lab || (json === triedJson && session)) return;
    const look = (l) => `${l.shell} ${l.host || ''} ${l.user || ''} ${l.platform} ${l.cwd || ''} ${l.config || ''}`;
    const same = session && look(session.lab) === look(lab);
    triedJson = json;
    if (same) {
      session = LabSession.restore(lab, { ...session.toJSON(), done: [], finishedAt: null });
      return;
    }
    session = LabSession.create(lab, { timed: false });
    term = createTerm({ session: () => session, onLine: tryLine, id: 'try-input', describedBy: 'try-keys' });
    mount(
      termBox,
      term.el,
      h(
        'div',
        { class: 'actions' },
        h(
          'button',
          {
            class: 'btn btn--small btn--ghost',
            type: 'button',
            onclick: () => {
              session = null;
              refreshTerm(playable(toLab(draft)));
              term.input.focus();
            },
          },
          'Start over',
        ),
      ),
      keyHints('try-keys', term.completes),
    );
    term.out('Your lab, as it is right now. Type commands to try it.', 'is-note');
  }

  function tryLine(line) {
    clearTimeout(checkTimer);
    check(); // the newest edits count
    const reply = session.run(line);
    if (reply.clear) term.clear();
    term.out(reply.output, reply.kind === 'unknown' || reply.kind === 'partial' ? 'is-error' : '');
    for (const id of reply.completed) {
      const obj = session.lab.objectives.find((o) => o.id === id);
      term.banner(`✓ OBJECTIVE COMPLETE  ${obj.task}  (${session.done.length}/${session.total})`, 'is-ok');
      if (obj.explanation) term.out(obj.explanation, 'is-note');
    }
    if (reply.kind === 'exit') term.out('A player would leave the lab here.', 'is-note');
    term.refresh();
  }

  /* ----------------------------------------------------------------- fields */
  const text = (obj, key, attrs, tag) => bindText(obj, key, attrs, tag, changed);
  const select = (obj, key, options, then = changed) => bindSelect(obj, key, options, then);

  function renderMeta() {
    const titleIn = text(draft, 'title', { maxlength: LAB_LIMITS.maxTitle, required: true, placeholder: 'e.g. Find the full disk' });
    const idIn = text(draft, 'id', { maxlength: 64, placeholder: 'auto from title', spellcheck: 'false' });
    titleIn.addEventListener('input', () => {
      if (draft.idTouched) return;
      draft.id = slugify(draft.title);
      idIn.value = draft.id;
    });
    idIn.addEventListener('input', () => {
      draft.idTouched = true;
    });
    const places = PLACES.map((p) => {
      const [platform, name] = p.split('/');
      return [p, ['any', 'cisco'].includes(platform) ? SHELL_LABEL[name] : `${SHELL_LABEL[name]} on ${PLATFORM_LABEL[platform]}`];
    });
    const ios = shell() === 'ios';
    const code = CODE_SHELLS.includes(shell());
    const windows = draft.place.startsWith('windows/');
    return h(
      'section',
      { class: 'panel deck-meta' },
      h('h2', { class: 'panel__title' }, 'Lab'),
      h(
        'div',
        { class: 'field-grid' },
        field('Title', titleIn),
        field(
          'Shell',
          select(draft, 'place', places, () => {
            session = null;
            render();
            changed();
          }),
        ),
        field('Difficulty', select(draft, 'difficulty', [['', 'Unrated'], ...DIFFICULTIES.map((d) => [d, DIFFICULTY_LABEL[d]])])),
        field(
          'Time limit (seconds)',
          text(draft, 'timeLimit', { inputmode: 'numeric', maxlength: '4', placeholder: 'none' }),
          `${LAB_LIMITS.minTimeLimit}-${LAB_LIMITS.maxTimeLimit}. Blank = no clock.`,
        ),
        code ? null : field('Host name', text(draft, 'host', { ...MONO, maxlength: '40', placeholder: ios ? 'Router' : 'sparkbox' })),
        code || ios ? null : field('User', text(draft, 'user', { ...MONO, maxlength: '32', placeholder: 'analyst' })),
        code
          ? null
          : field(
              ios ? 'Starting mode' : 'Starting folder',
              text(draft, 'cwd', { ...MONO, maxlength: LAB_LIMITS.maxCwd, placeholder: ios ? '>' : windows ? 'C:\\Users\\analyst' : 'the home folder' }),
              ios ? '> or #' : 'Blank = the home folder.',
            ),
        field('Lab id', idIn, 'Lowercase letters, digits and dashes. Used in links and the file name.'),
        field('Tags', text(draft, 'tags', { placeholder: 'administration, linux' }), 'Comma separated: the area, the system and the exam.'),
      ),
      field(
        'Description',
        text(draft, 'description', { rows: 2, maxlength: LAB_LIMITS.maxDescription }, 'textarea'),
        'One or two sentences for the card in the list.',
      ),
      field(
        'Briefing',
        text(draft, 'briefing', { rows: 6, maxlength: LAB_LIMITS.maxBriefing, required: true }, 'textarea'),
        'The story and the lesson, shown before the terminal opens. Backticks make `code`.',
      ),
      metaLive,
    );
  }

  /** The configuration a Cisco lab starts from. */
  function renderConfig() {
    return h(
      'section',
      { class: 'panel deck-meta' },
      h('h2', { class: 'panel__title' }, 'Starting configuration'),
      field(
        'Running configuration',
        text(
          draft,
          'config',
          { ...MONO, rows: 12, maxlength: MAX_CONFIG, wrap: 'off', placeholder: 'hostname R1\ninterface GigabitEthernet0/0\n no ip address\n shutdown' },
          'textarea',
        ),
        "What show running-config prints before the player types anything. Every configuration command changes it, so you don't write that output yourself. Leave it blank for a lab without one.",
      ),
    );
  }

  /** The fields objectives and commands share. */
  function lineFields(item, { objective }) {
    const ios = shell() === 'ios';
    const code = CODE_SHELLS.includes(shell());
    const tryIn = h('input', { ...MONO, type: 'text', autocomplete: 'off', placeholder: 'Type an answer to test it', 'aria-label': 'Test an answer' });
    const tryOut = h('span', { class: 'try__out', 'aria-live': 'polite' });
    const caseBox = select(
      item,
      'caseMode',
      [
        ['', caseDefault(item.match)],
        ['yes', 'capitals count'],
        ['no', 'capitals are ignored'],
      ],
      () => {
        changed();
        tryIt();
      },
    );
    function tryIt() {
      const accept = splitAnswers(item.acceptText);
      const bad = item.match === 'regex' ? accept.map(regexProblem).find(Boolean) : null;
      const empty = !tryIn.value.trim() || !accept.length;
      const ok = !empty && !bad && isMatch(tryIn.value, accept, item.match, item.caseMode ? item.caseMode === 'yes' : null);
      tryOut.textContent = empty ? '' : bad ? `Pattern ${bad}` : ok ? '✓ accepted' : '✕ not accepted';
      tryOut.className = `try__out ${empty ? '' : ok ? 'is-ok' : 'is-bad'}`;
    }
    tryIn.addEventListener('input', tryIt);
    const accept = text(
      item,
      'acceptText',
      { ...MONO, rows: 3, placeholder: ios ? 'show ip route' : code ? 'print(len(x))' : 'tail -n 5 auth.log' },
      'textarea',
    );
    accept.addEventListener('input', tryIt);
    const place = ios ? 'mode' : 'folder';
    const example = ios ? '(config-if)#' : draft.place.startsWith('windows/') ? 'C:\\Logs' : '/var/log';
    return [
      field(
        objective ? 'Accepted answers' : 'Commands',
        accept,
        `One per line, up to ${LAB_LIMITS.maxAccept}. The first one is the model answer.${CODE_SHELLS.includes(shell()) || ['bash', 'zsh', 'powershell'].includes(shell()) ? ' Several lines in one answer? Put a line with --- after each answer.' : ''}`,
      ),
      h('div', { class: 'try' }, tryIn, tryOut),
      h(
        'div',
        { class: 'field-grid' },
        field(
          'Matching',
          select(
            item,
            'match',
            MATCH_MODES.map((m) => [m, MATCH_LABEL[m]]),
            () => {
              caseBox.options[0].textContent = caseDefault(item.match);
              changed();
              tryIt();
            },
          ),
        ),
        field('Capitals', caseBox),
        code ? null : field(`Only in this ${place}`, text(item, 'in', { ...MONO, maxlength: LAB_LIMITS.maxCwd, placeholder: example }), 'Blank = anywhere.'),
        code
          ? null
          : field(
              `Moves to this ${place}`,
              text(item, 'cwd', { ...MONO, maxlength: LAB_LIMITS.maxCwd, placeholder: example }),
              ios ? 'For commands that change the mode.' : 'For cd commands.',
            ),
      ),
      field(
        'Output',
        text(item, 'output', { ...MONO, rows: 4, maxlength: LAB_LIMITS.maxOutput, wrap: 'off' }, 'textarea'),
        hasFiles() ? 'Copied from the real tool. Leave it blank when your files answer the command.' : 'Copied from the real tool.',
      ),
    ];
  }

  const EDITORS = {
    objectives: {
      name: (o) => o.task || 'New objective',
      body: (o) => [
        field('Task', text(o, 'task', { maxlength: LAB_LIMITS.maxTask, required: true, placeholder: 'Show the last 5 lines of auth.log.' })),
        lineFields(o, { objective: true }),
        draft.objectives.indexOf(o) > 0
          ? field(
              'Only after',
              select(o, 'after', [
                ['', 'Any time'],
                ...draft.objectives.slice(0, draft.objectives.indexOf(o)).map((x, i) => [x.id, `#${i + 1} ${x.task}`.slice(0, 60)]),
              ]),
              "For checking a fix: the same command before the fix doesn't count.",
            )
          : null,
        shell() === 'ios'
          ? field(
              'Only in this section',
              text(o, 'section', { ...MONO, maxlength: LAB_LIMITS.maxCwd, placeholder: 'interface GigabitEthernet0/1' }),
              'For a lab with a starting configuration: the command counts only on this interface, router or line.',
            )
          : null,
        field('Hint', text(o, 'hint', { maxlength: LAB_LIMITS.maxHint, placeholder: shell() === 'ios' ? 'show ip ...' : 'tail -n NUMBER FILE' })),
        field('Explanation', text(o, 'explanation', { rows: 2, maxlength: LAB_LIMITS.maxExplanation }, 'textarea'), 'Shown when it is solved.'),
      ],
    },
    commands: { name: (c) => c.acceptText.split('\n')[0] || 'New command', body: (c) => lineFields(c, { objective: false }) },
    files: {
      name: (f) => f.path || 'New file',
      body: (f) => {
        const windows = draft.place.startsWith('windows/');
        const home = homeDir({ platform: draft.place.split('/')[0], shell: shell(), user: draft.user.trim() || undefined });
        const hide = h('input', { type: 'checkbox', checked: f.hidden });
        hide.addEventListener('change', () => {
          f.hidden = hide.checked;
          changed();
        });
        return [
          h(
            'div',
            { class: 'field-grid' },
            field(
              'Full path',
              text(f, 'path', { ...MONO, maxlength: FS_LIMITS.maxPath, required: true, placeholder: windows ? `${home}\\notes.txt` : `${home}/notes.txt` }),
              'Folders on the way are made for you.',
            ),
            field(
              'Kind',
              select(
                f,
                'kind',
                [
                  ['text', 'Text file'],
                  ['binary', 'Binary file'],
                  ['folder', 'Folder'],
                ],
                () => {
                  render();
                  changed();
                },
              ),
            ),
            field('Changed on', text(f, 'modified', { ...MONO, maxlength: '16', placeholder: '2026-12-20 09:15' }), 'Blank = 2026-12-01 09:00.'),
            windows
              ? null
              : field('Owner', text(f, 'owner', { ...MONO, maxlength: '65', placeholder: 'root:adm' }), 'Blank = the player at home, root elsewhere.'),
            windows ? null : field('Permissions', text(f, 'mode', { ...MONO, maxlength: '4', placeholder: f.kind === 'folder' ? '755' : '644' })),
            f.kind === 'binary'
              ? field(
                  'Size in bytes',
                  text(f, 'size', { ...MONO, inputmode: 'numeric', maxlength: '13', placeholder: '412672' }),
                  "It is listed, but it can't be read.",
                )
              : null,
          ),
          windows ? h('div', { class: 'toggles' }, h('label', { class: 'toggle' }, hide, h('span', {}, 'Hidden'))) : null,
          f.kind === 'text' ? field('Text', text(f, 'content', { ...MONO, rows: 6, maxlength: FS_LIMITS.maxContent, wrap: 'off' }, 'textarea')) : null,
        ];
      },
    },
  };

  /* ------------------------------------------------------------------ cards */
  function renderCard(list, item, index) {
    const items = draft[list];
    const editor = EDITORS[list];
    const name = h('span', { class: 'lab-card__name' }, editor.name(item));
    const status = h('span', { class: 'lab-card__status' });
    const live = h('div', { class: 'live-issues' });
    const redraw = () => {
      render();
      changed();
    };
    const tool = (label, sign, off, act, danger = false) =>
      h('button', { type: 'button', class: ['icon-btn', danger && 'icon-btn--danger'], 'aria-label': label, title: label, disabled: off, onclick: act }, sign);
    const swap = (other) => {
      [items[index], items[other]] = [items[other], items[index]];
      redraw();
    };
    const el = h(
      'details',
      { class: 'panel q-card lab-card-edit', open: open.has(item) },
      h('summary', { class: 'lab-card__head' }, h('span', { class: 'lab-card__no' }, `#${index + 1}`), name, status),
      h(
        'div',
        { class: 'q-card__tools' },
        tool('Move up', '↑', index === 0, () => swap(index - 1)),
        tool('Move down', '↓', index === items.length - 1, () => swap(index + 1)),
        tool('Duplicate', '⧉', items.length >= LISTS[list].max, () => {
          const copy = { ...item, ...('id' in item ? { id: freeId(draft) } : {}) };
          items.splice(index + 1, 0, copy);
          open.add(copy);
          redraw();
        }),
        tool(
          'Delete',
          '✕',
          list === 'objectives' && items.length === 1,
          () => {
            if (list === 'objectives') removeObjective(draft, item);
            else items.splice(index, 1);
            redraw();
          },
          true,
        ),
      ),
      editor.body(item),
      live,
    );
    el.addEventListener('toggle', () => (el.open ? open.add(item) : open.delete(item)));
    el.addEventListener('input', () => {
      name.textContent = editor.name(item);
    });
    cards.push({ list, item, el, status, live });
    return el;
  }

  function renderList(list, intro) {
    const { title, add, blank, max } = LISTS[list];
    const items = draft[list];
    return h(
      'section',
      { class: 'q-list', 'aria-labelledby': `h-${list}` },
      h('div', {}, h('h2', { class: 'section-title', id: `h-${list}` }, title), h('p', { class: 'muted' }, intro)),
      items.map((item, i) => renderCard(list, item, i)),
      h(
        'div',
        { class: 'actions add-row' },
        h(
          'button',
          {
            type: 'button',
            class: 'btn btn--ghost',
            disabled: items.length >= max,
            onclick: () => {
              const item = blank();
              if (list === 'objectives') item.id = freeId(draft);
              items.push(item);
              open.add(item);
              render();
              changed();
              cards
                .find((c) => c.item === item)
                ?.el.querySelector('input, textarea')
                ?.focus();
            },
          },
          add,
        ),
      ),
    );
  }

  function render() {
    cards = [];
    const top = window.scrollY;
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
        h('button', { type: 'button', class: 'btn btn--ghost', onclick: () => sure('Start a new lab?') && replaceDraft(blankLab()) }, 'New lab'),
        starter,
        h('span', { id: 'draft-status', class: 'muted toolbar__status' }, draft.originalId ? `Editing saved lab "${draft.originalId}"` : 'Unsaved draft'),
      ),
      h(
        'div',
        { class: 'lab-forge' },
        h(
          'div',
          { class: 'lab-forge__form' },
          renderMeta(),
          hasFiles()
            ? renderList('files', "A small read-only disk. ls, cd, cat, grep and friends answer from it, so you don't write their output yourself.")
            : null,
          shell() === 'ios' ? renderConfig() : null,
          renderList('objectives', 'What the player has to do, in any order.'),
          renderList('commands', 'Commands that print something but solve nothing, so there is more to explore.'),
        ),
        h('aside', { class: 'lab-forge__try', 'aria-label': 'Try the lab' }, h('h2', { class: 'section-title' }, 'Try it'), summary, termBox),
      ),
    );
    window.scrollTo(0, top);
    check();
  }

  render();
});
