/** Home page (index.html): stats, the ways in, your progress and recent runs. */
import { boot } from '../ui/shell.js';
import { h, mount, $ } from '../ui/dom.js';
import { fetchJson, loadCatalog } from '../core/decks.js';
import { allEntries } from '../core/academy.js';
import { loadLabCatalog } from '../core/lab.js';
import { Keys, loadProfile } from '../core/storage.js';
import { profileCard } from '../ui/profile.js';
import { clock } from '../ui/labgrid.js';

const RECENT = 5;

boot(async ({ store }) => {
  const stats = $('#hero-stats');
  const profile = loadProfile(store);

  mount($('#progress'), profileCard(profile, { level: 3 }));

  // Quiz runs and lab runs, newest first.
  const history = Array.isArray(store.get(Keys.history, [])) ? store.get(Keys.history, []) : [];
  const labResults = store.get(Keys.labResults, {});
  const labMap = labResults && typeof labResults === 'object' && !Array.isArray(labResults) ? labResults : {};
  const runs = [
    ...history
      .filter((r) => r && typeof r.deckId === 'string' && typeof r.percent === 'number')
      .map((r) => ({ when: String(r.finishedAt || ''), kind: 'Quiz', title: r.deckTitle || r.deckId, detail: `${r.percent}%`, href: `play.html?deck=${encodeURIComponent(r.deckId)}` })),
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
      : h('p', { class: 'empty' }, 'Nothing yet. Start with a ', h('a', { href: 'quizzes.html' }, 'quiz'), ' or the ', h('a', { href: 'terminal.html?lab=bash-basics' }, 'Bash basics lab'), '.'),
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
  if (labs) $('#mode-labs').textContent = `${labs.labs.length} labs →`;
  if (lessons !== null) $('#mode-academy').textContent = `${academy.tracks.length} tracks, ${lessons} lessons →`;
  mount(
    stats,
    [
      [decks ? decks.decks.length : '–', 'decks'],
      [questions ?? '–', 'questions'],
      [labs ? labs.labs.length : '–', 'terminal labs'],
      [lessons ?? '–', 'lessons'],
      [profile.xp, 'your XP'],
    ].map(([n, label]) => h('div', { class: 'stat' }, h('span', { class: 'stat__value' }, String(n)), h('span', { class: 'stat__label' }, label))),
  );
});
