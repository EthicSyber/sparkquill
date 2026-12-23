/** Home page (index.html): stats, the ways in, your progress and recent runs. */
import { boot } from '../ui/shell.js';
import { h, mount, $, download } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { checkBackup, exportBackup, mergeBackup } from '../core/backup.js';
import { ImportExportError, wrapError } from '../core/errors.js';
import { MAX_IMPORT_BYTES, fetchJson, loadCatalog, loadCustomDecks } from '../core/decks.js';
import { studyCounts } from '../core/study.js';
import { allEntries } from '../core/academy.js';
import { loadLabCatalog } from '../core/lab.js';
import { Keys, loadAcademy, loadProfile, saveAcademy, saveProfile } from '../core/storage.js';
import { profileCard } from '../ui/profile.js';
import { clock } from '../ui/labgrid.js';
import { addEmbers } from '../ui/sparks.js';

const RECENT = 5;

boot(async ({ store }) => {
  const stats = $('#hero-stats');
  addEmbers($('.hero'));
  mount($('#progress'), profileCard(loadProfile(store), { level: 3 }));

  // Back up and restore: the profile plus Academy notes, in one file.
  const exportBtn = $('#backup-export');
  exportBtn.disabled = false;
  exportBtn.addEventListener('click', () => {
    try {
      const file = exportBackup(loadProfile(store), loadAcademy(store));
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
      if (file.size > MAX_IMPORT_BYTES)
        throw new ImportExportError('That file is too large to be a SparkQuill backup.', {
          hint: `The limit is ${Math.round(MAX_IMPORT_BYTES / 1024 / 1024)} MB.`,
        });
      let raw;
      try {
        raw = JSON.parse(await file.text());
      } catch (err) {
        throw new ImportExportError(`${file.name} is not valid JSON.`, { cause: err });
      }
      const merged = mergeBackup(loadProfile(store), loadAcademy(store), checkBackup(raw));
      saveProfile(store, merged.profile);
      saveAcademy(store, merged.academy);
      mount($('#progress'), profileCard(merged.profile, { level: 3 }));
      const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;
      toast(
        `Restored: +${merged.xpGained} XP, ${plural(merged.notesAdded, 'new note')}, ${merged.notesUpdated} updated, ${plural(merged.lessonsDone, 'lesson')} marked done.`,
        'success',
      );
    } catch (err) {
      toastError(err);
    }
  });

  // Quiz runs and lab runs, newest first.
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
        title: id,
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
          ' or the ',
          h('a', { href: 'terminal.html?lab=bash-basics' }, 'Bash basics lab'),
          '.',
        ),
  );

  // Counts load last: the page is useful without them.
  const [decks, labs, academy] = await Promise.all([
    loadCatalog().catch(() => null),
    loadLabCatalog().catch(() => null),
    fetchJson('academy/index.json').catch(() => null),
  ]);
  const lessons = academy ? allEntries(academy).filter((e) => !e.outline).length : null;
  const questions = decks ? decks.decks.reduce((n, d) => n + (d.count || 0), 0) : null;
  const titles = labs ? Object.fromEntries(labs.labs.map((l) => [l.id, l.title])) : {};
  for (const a of document.querySelectorAll('#recent .recent__title')) {
    const id = new URL(a.href).searchParams.get('lab');
    if (id && titles[id]) a.textContent = titles[id];
  }
  if (decks) $('#mode-quizzes').textContent = `${decks.decks.length} decks, ${questions} questions →`;
  if (decks) {
    const { due } = studyCounts(store, [...decks.decks.map((d) => d.id), ...Object.keys(loadCustomDecks(store)).map((id) => `custom:${id}`)]);
    if (due) {
      mount($('#due-today'), h('a', { href: 'play.html?deck=study:due' }, `${due} question${due === 1 ? ' is' : 's are'} due for review today →`));
      $('#due-today').hidden = false;
    }
  }
  if (labs) $('#mode-labs').textContent = `${labs.labs.length} labs →`;
  if (lessons !== null) $('#mode-academy').textContent = `${academy.tracks.length} tracks, ${lessons} lessons →`;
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
