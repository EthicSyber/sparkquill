/** Home page (index.html): stats, the ways in, your progress and recent runs. */
import { boot } from '../ui/shell.js';
import { h, mount, $, download } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { MAX_BACKUP_BYTES, checkBackup, exportBackup, restoreBackup } from '../core/backup.js';
import { ImportExportError, wrapError } from '../core/errors.js';
import { fetchJson, knownDeckIds, loadCatalog } from '../core/decks.js';
import { studyCounts } from '../core/study.js';
import { allEntries } from '../core/academy.js';
import { loadLabCatalog } from '../core/lab.js';
import { Keys, loadProfile } from '../core/storage.js';
import { profileCard } from '../ui/profile.js';
import { clock } from '../ui/labgrid.js';
import { addEmbers } from '../ui/sparks.js';
import { applyTheme } from '../ui/theme.js';

const RECENT = 5;
const RESTORE_TOAST_MS = 12000;

const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** What a restore brought in, in words, for each part of core/saved.js that has something new. */
function restoredParts({ xpGained, notesAdded, notesUpdated, lessonsDone, added }) {
  const n = (...names) => names.reduce((total, name) => total + (added[name] ?? 0), 0);
  return [
    [xpGained, `+${xpGained} XP`],
    [notesAdded, plural(notesAdded, 'new note')],
    [notesUpdated, plural(notesUpdated, 'updated note')],
    [lessonsDone, plural(lessonsDone, 'finished lesson')],
    [n('history'), plural(n('history'), 'quiz run')],
    [n('cards'), plural(n('cards'), 'memory card')],
    [n('flags'), plural(n('flags'), 'flag')],
    [n('quizRuns', 'labRuns'), plural(n('quizRuns', 'labRuns'), 'paused run')],
    [n('labResults'), plural(n('labResults'), 'lab result')],
    [n('decks'), plural(n('decks'), 'deck')],
    [n('labs'), plural(n('labs'), 'lab')],
    [n('speedrun'), plural(n('speedrun'), 'speed run')],
    [n('sql', 'data'), plural(n('sql', 'data'), 'solved exercise')],
    [n('deckDraft', 'labDraft'), plural(n('deckDraft', 'labDraft'), 'draft')],
    [n('settings'), plural(n('settings'), 'setting')],
  ]
    .filter(([count]) => count)
    .map(([, text]) => text);
}

/** What stayed as it was because this browser has its own version, in words. */
function keptParts({ kept }) {
  const runs = (kept.quizRuns ?? 0) + (kept.labRuns ?? 0);
  const drafts = (kept.deckDraft ?? 0) + (kept.labDraft ?? 0);
  return [
    [kept.decks, plural(kept.decks, 'deck')],
    [kept.labs, plural(kept.labs, 'lab')],
    [runs, plural(runs, 'paused run')],
    [drafts, plural(drafts, 'draft')],
    [kept.settings, plural(kept.settings, 'setting')],
  ]
    .filter(([count]) => count)
    .map(([, text]) => text);
}

boot(async ({ store }) => {
  const stats = $('#hero-stats');
  addEmbers($('.hero'));
  /** The published decks and labs, once they have loaded. */
  let decks = null;
  let labTitles = {};

  /** Everything on the page that comes from saved data. */
  function renderSaved() {
    mount($('#progress'), profileCard(loadProfile(store), { level: 3 }));
    renderRecent();
    renderDue();
  }

  // Back up and restore: everything this browser keeps, in one file.
  const exportBtn = $('#backup-export');
  exportBtn.disabled = false;
  exportBtn.addEventListener('click', () => {
    try {
      const file = exportBackup(store);
      download(`sparkquill-backup-${file.exportedAt.slice(0, 10)}.json`, `${JSON.stringify(file, null, 2)}\n`);
    } catch (err) {
      toastError(wrapError(err, ImportExportError, 'Could not make the backup.'));
    }
  });
  const importInput = $('#backup-import');
  importInput.disabled = false;
  importInput.addEventListener('change', async () => {
    const file = importInput.files && importInput.files[0];
    importInput.value = '';
    if (!file) return;
    try {
      if (file.size > MAX_BACKUP_BYTES)
        throw new ImportExportError('That file is too large to be a SparkQuill backup.', {
          hint: `The limit is ${Math.round(MAX_BACKUP_BYTES / 1024 / 1024)} MB.`,
        });
      let raw;
      try {
        raw = JSON.parse(await file.text());
      } catch (err) {
        throw new ImportExportError(`${file.name} is not valid JSON.`, { cause: err });
      }
      const backup = checkBackup(raw);
      const restored = restoreBackup(store, backup);
      renderSaved();
      applyTheme(store);
      const parts = restoredParts(restored);
      const timeout = RESTORE_TOAST_MS;
      toast(parts.length ? `Restored: ${parts.join(', ')}.` : 'Nothing new in this backup: this browser has all of it already.', 'success', { timeout });
      const kept = keptParts(restored);
      if (kept.length) toast(`Already here in another version, so not replaced: ${kept.join(', ')}.`, 'warn', { timeout });
      if (backup.dropped) toast(`${plural(backup.dropped, 'damaged entry', 'damaged entries')} in the file could not be restored.`, 'warn', { timeout });
    } catch (err) {
      toastError(err);
    }
  });

  /** Quiz runs and lab runs, newest first. */
  function renderRecent() {
    const history = Array.isArray(store.get(Keys.history, [])) ? store.get(Keys.history, []) : [];
    const labResults = store.get(Keys.labResults, {});
    const labMap = labResults && typeof labResults === 'object' && !Array.isArray(labResults) ? labResults : {};
    const runs = [
      ...history
        .filter((r) => r && typeof r.deckId === 'string' && typeof r.percent === 'number')
        .map((r) => ({
          when: String(r.finishedAt || ''),
          kind: 'Quiz',
          title: r.deckTitle || r.deckId,
          detail: `${r.percent}%`,
          href: `play.html?deck=${encodeURIComponent(r.deckId)}`,
        })),
      ...Object.entries(labMap)
        .filter(([, r]) => r && typeof r === 'object')
        .map(([id, r]) => ({
          when: String(r.finishedAt || ''),
          kind: 'Lab',
          title: labTitles[id] ?? id,
          detail: `${Number.isInteger(r.lastDone) ? r.lastDone : 0}/${Number.isInteger(r.total) ? r.total : '?'} objectives${Number.isInteger(r.best) ? ` · best ${clock(r.best)}` : ''}`,
          href: `terminal.html?lab=${encodeURIComponent(id)}`,
        })),
    ]
      .sort((a, b) => b.when.localeCompare(a.when))
      .slice(0, RECENT);

    mount(
      $('#recent'),
      runs.length
        ? h(
            'ul',
            { class: 'recent' },
            runs.map((r) =>
              h(
                'li',
                { class: 'recent__item' },
                h('span', { class: ['recent__kind', `recent__kind--${r.kind.toLowerCase()}`] }, r.kind),
                h('a', { class: 'recent__title', href: r.href }, r.title),
                h('span', { class: 'recent__detail' }, r.detail),
              ),
            ),
          )
        : h(
            'p',
            { class: 'empty' },
            'Nothing yet. Start with a ',
            h('a', { href: 'quizzes.html' }, 'quiz'),
            ' or one of the ',
            h('a', { href: 'terminal.html' }, 'labs'),
            '.',
          ),
    );
  }

  function renderDue() {
    if (!decks) return;
    const { due } = studyCounts(store, knownDeckIds(decks, store));
    if (due) mount($('#due-today'), h('a', { href: 'play.html?deck=study:due' }, `${plural(due, 'question is', 'questions are')} due for review today →`));
    $('#due-today').hidden = !due;
  }

  renderSaved();

  // Counts load last: the page is useful without them.
  const [catalog, labs, academy] = await Promise.all([
    loadCatalog().catch(() => null),
    loadLabCatalog().catch(() => null),
    fetchJson('academy/index.json').catch(() => null),
  ]);
  const lessons = academy ? allEntries(academy).filter((e) => !e.outline).length : null;
  decks = catalog;
  const questions = decks ? decks.decks.reduce((n, d) => n + (d.count || 0), 0) : null;
  if (labs) labTitles = Object.fromEntries(labs.labs.map((l) => [l.id, l.title]));
  renderRecent();
  renderDue();
  if (decks) $('#mode-quizzes').textContent = `${plural(decks.decks.length, 'deck')}, ${plural(questions, 'question')} →`;
  if (labs) $('#mode-labs').textContent = `${plural(labs.labs.length, 'lab')} →`;
  if (lessons !== null) $('#mode-academy').textContent = `${plural(academy.tracks.length, 'track')}, ${plural(lessons, 'lesson')} →`;
  mount(
    stats,
    [
      [decks ? decks.decks.length : '–', 'decks'],
      [questions ?? '–', 'questions'],
      [labs ? labs.labs.length : '–', 'terminal labs'],
      [lessons ?? '–', 'lessons'],
      [loadProfile(store).xp, 'your XP'],
    ].map(([n, label]) => h('div', { class: 'stat' }, h('span', { class: 'stat__value' }, String(n)), h('span', { class: 'stat__label' }, label))),
  );
});
