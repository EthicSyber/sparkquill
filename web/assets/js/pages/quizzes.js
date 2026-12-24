/** Quizzes page (quizzes.html): browse built-in and custom decks. */
import { boot } from '../ui/shell.js';
import { h, mount, $ } from '../ui/dom.js';
import { showFault, toast, toastError } from '../ui/fault.js';
import { loadCatalog, loadCustomDecks, deleteCustomDeck, knownDeckIds } from '../core/decks.js';
import { GENERATE_PREFIX, TOPICS } from '../core/generate.js';
import { Keys, loadProfile, summariseHistory } from '../core/storage.js';
import { studyCounts } from '../core/study.js';
import { studyCards } from '../ui/studycards.js';
import { profileStrip } from '../ui/profile.js';

boot(async ({ store }) => {
  const grid = $('#deck-grid');
  const customGrid = $('#custom-grid');
  const search = $('#deck-search');
  const tagBar = $('#tag-bar');

  let catalog = { decks: [] };

  mount($('#profile-strip'), profileStrip(loadProfile(store)));
  let activeTag = '';

  const history = () => summariseHistory(store.get(Keys.history, []));
  const hasSession = (id) => Boolean(store.get(Keys.session(id)));

  function matches(d) {
    const q = search.value.trim().toLowerCase();
    const inText = !q || `${d.title} ${d.description || ''} ${(d.tags || []).join(' ')}`.toLowerCase().includes(q);
    const inTag = !activeTag || (d.tags || []).includes(activeTag);
    return inText && inTag;
  }

  function card(d, { custom = false } = {}) {
    const playId = custom ? `custom:${d.id}` : d.id;
    const score = history()[playId];
    const resumable = hasSession(playId);
    return h(
      'article',
      { class: 'deck-card panel' },
      h(
        'header',
        { class: 'deck-card__head' },
        h('h3', { class: 'deck-card__title' }, d.title),
        h('span', { class: 'deck-card__count', title: 'Questions' }, `${d.count} Q`),
      ),
      d.description ? h('p', { class: 'deck-card__desc' }, d.description) : null,
      h(
        'ul',
        { class: 'tags', 'aria-label': 'Tags' },
        (d.tags || []).map((t) => h('li', { class: 'tag' }, `#${t}`)),
      ),
      h(
        'p',
        { class: 'deck-card__score' },
        score ? `Best ${score.best}% · Last ${score.last}% · ${score.attempts} run${score.attempts === 1 ? '' : 's'}` : 'No runs yet',
      ),
      h(
        'div',
        { class: 'actions' },
        h('a', { class: 'btn', href: `play.html?deck=${encodeURIComponent(playId)}` }, resumable ? 'Resume' : 'Start'),
        custom
          ? [
              h('a', { class: 'btn btn--ghost', href: `builder.html?deck=${encodeURIComponent(d.id)}` }, 'Edit'),
              h(
                'button',
                {
                  class: 'btn btn--danger',
                  type: 'button',
                  onclick: () => {
                    // eslint-disable-next-line no-alert
                    if (!window.confirm(`Delete "${d.title}" from this browser? Export it first if you want to keep it.`)) return;
                    try {
                      deleteCustomDeck(store, d.id);
                      toast(`Deleted "${d.title}".`, 'success');
                      renderCustom();
                      renderStudy();
                    } catch (err) {
                      toastError(err);
                    }
                  },
                },
                'Delete',
              ),
            ]
          : h('a', { class: 'btn btn--ghost', href: `builder.html?from=${encodeURIComponent(d.id)}` }, 'Remix'),
      ),
    );
  }

  function renderBuiltin() {
    const shown = catalog.decks.filter(matches);
    mount(
      grid,
      shown.length ? shown.map((d) => card(d)) : h('p', { class: 'empty' }, catalog.decks.length ? 'No decks match that search.' : 'No decks published yet.'),
    );
  }

  function renderCustom() {
    const custom = Object.values(loadCustomDecks(store)).map((d) => ({
      id: d.id,
      title: d.title,
      description: d.description,
      tags: d.tags,
      count: d.questions.length,
    }));
    const shown = custom.filter(matches);
    mount(
      customGrid,
      shown.length
        ? shown.map((d) => card(d, { custom: true }))
        : h(
            'p',
            { class: 'empty' },
            custom.length ? 'No custom decks match that search.' : 'Nothing here yet. ',
            custom.length ? null : h('a', { href: 'builder.html' }, 'Build your first deck →'),
          ),
    );
  }

  function renderEndless() {
    const scores = history();
    mount(
      $('#endless-cards'),
      TOPICS.map(({ id, title, about }) => {
        const playId = `${GENERATE_PREFIX}${id}`;
        const score = scores[playId];
        const meta = score ? `Best ${score.best}% · Last ${score.last}%` : 'No runs yet';
        return h(
          'a',
          { class: 'mode-card study-card panel', href: `play.html?deck=${playId}` },
          h('span', { class: 'mode-card__title' }, title),
          h('span', { class: 'mode-card__text' }, about),
          h('span', { class: 'mode-card__meta' }, `${hasSession(playId) ? 'Resume' : meta} →`),
        );
      }),
    );
  }

  function renderStudy() {
    mount($('#study-cards'), studyCards(studyCounts(store, knownDeckIds(catalog, store))));
  }

  function renderTags() {
    const tags = [...new Set(catalog.decks.flatMap((d) => d.tags || []))].sort();
    const chip = (tag, label) =>
      h(
        'button',
        {
          type: 'button',
          class: ['chip', activeTag === tag && 'is-active'],
          'aria-pressed': String(activeTag === tag),
          onclick: () => {
            activeTag = tag;
            renderTags();
            renderBuiltin();
            renderCustom();
          },
        },
        label,
      );
    mount(
      tagBar,
      chip('', 'all'),
      tags.map((t) => chip(t, `#${t}`)),
    );
  }

  search.addEventListener('input', () => {
    renderBuiltin();
    renderCustom();
  });

  renderEndless();
  renderCustom();

  async function loadBuiltin() {
    mount(grid, h('p', { class: 'loading' }, 'Decrypting deck index…'));
    try {
      catalog = await loadCatalog();
      renderTags();
      renderBuiltin();
      renderStudy();
    } catch (err) {
      showFault(err, { container: grid, title: 'Deck index offline', retry: loadBuiltin, home: false });
    }
  }
  await loadBuiltin();
});
