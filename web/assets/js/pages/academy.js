/**
 * Academy home (academy.html): track cards with progress, full-text search, and every note
 * with export and import. The track cards are written by `sparkquill build`; this
 * module reads academy/index.json and adds the rest.
 */
import { boot } from '../ui/shell.js';
import { h, mount, $, download } from '../ui/dom.js';
import { noteView } from '../ui/notes.js';
import { toast, toastError } from '../ui/fault.js';
import { fetchJson, MAX_IMPORT_BYTES } from '../core/decks.js';
import { ImportExportError, SearchIndexError, wrapError } from '../core/errors.js';
import { loadAcademy, loadProfile, saveAcademy } from '../core/storage.js';
import { allEntries, checkImport, exportAcademy, mergeAcademy, notesMarkdown, progress, searchAcademy } from '../core/academy.js';
import { fullTextSearch, prepareSearch } from '../core/search.js';

boot(async ({ store }) => {
  let state = loadAcademy(store);
  const index = await fetchJson('academy/index.json');
  const entries = allEntries(index);
  const byKey = new Map(entries.map((e) => [e.key, e]));

  // Progress on every card.
  const sections = [
    ...(Array.isArray(index.tracks) ? index.tracks.map((t) => [t.id, t.lessons]) : []),
    ['docs', index.docs || []],
    ...(Array.isArray(index.shelves) ? index.shelves.map((s) => [s.id, s.pages]) : []),
  ];
  for (const [id, lessons] of sections) {
    const card = document.querySelector(`.track-card[data-section="${CSS.escape(id)}"]`);
    if (!card || !Array.isArray(lessons)) continue;
    const p = progress(lessons, state);
    if (!p.done) continue;
    const meter = card.querySelector('[data-meter]');
    meter.querySelector('.meter__fill').style.setProperty('width', `${p.percent}%`);
    meter.querySelector('.track-card__done').textContent = `${p.done}/${p.total} done`;
    meter.hidden = false;
  }

  const renderStats = () => {
    const written = entries.filter((e) => !e.outline).length;
    const done = entries.filter((e) => !e.outline && state.done[e.key]).length;
    const notes = Object.values(state.notes).reduce((n, list) => n + list.length, 0);
    mount(
      $('#academy-stats'),
      [
        [Array.isArray(index.tracks) ? index.tracks.length : 0, 'tracks'],
        [written, 'lessons written'],
        [done, 'you finished'],
        [notes, 'your notes'],
        [loadProfile(store).xp, 'your XP'],
      ].map(([n, label]) => h('div', { class: 'stat' }, h('span', { class: 'stat__value' }, String(n)), h('span', { class: 'stat__label' }, label))),
    );
  };

  // Search: titles and summaries at once, then the full text (academy/search.json)
  // once it has loaded. It is only fetched when someone starts searching.
  const search = $('#lesson-search');
  const results = $('#search-results');
  const status = $('#search-status');
  let docs = null;
  let loading = null;
  const loadFullText = () => {
    loading ??= fetchJson('academy/search.json')
      .then((raw) => {
        docs = prepareSearch(index, raw);
        if (!docs.length) throw new SearchIndexError('The full-text search index is empty or damaged.');
        renderSearch();
      })
      .catch((err) => {
        status.textContent = 'Full-text search could not load, so only titles and summaries are searched.';
        toastError(wrapError(err, SearchIndexError, 'Could not load the full-text search index.'));
      });
    return loading;
  };
  const where = (e, heading) => (heading ? `${e.sectionTitle} · ${heading}` : e.sectionTitle);
  const item = (e, { url = e.url, heading = '', body = null } = {}) =>
    h(
      'li',
      { class: ['search-results__item', state.done[e.key] && 'is-done'] },
      h('a', { href: url }, e.title),
      e.outline ? h('span', { class: 'tag tag--outline' }, 'outline') : null,
      state.done[e.key] ? h('span', { class: 'lesson-list__done' }, '✓ done') : null,
      h('span', { class: 'search-results__where muted' }, where(e, heading)),
      body,
    );
  const renderSearch = () => {
    const q = search.value.trim();
    const url = new URL(window.location.href);
    if (q) url.searchParams.set('q', q);
    else url.searchParams.delete('q');
    window.history.replaceState(null, '', url);
    if (!q) {
      status.textContent = '';
      mount(results);
      return;
    }
    let list;
    if (docs) {
      const found = fullTextSearch(docs, q);
      status.textContent = found.length ? `${found.length === 30 ? 'Top 30' : found.length} page${found.length === 1 ? '' : 's'} match.` : '';
      list = found.map((r) =>
        item(r.entry, {
          url: r.url,
          heading: r.heading,
          body: r.snippet.length
            ? h(
                'span',
                { class: 'search-results__summary' },
                r.snippet.map((s) => (s.hit ? h('mark', {}, s.text) : s.text)),
              )
            : r.code.length
              ? h(
                  'span',
                  { class: 'search-results__summary' },
                  'In code: ',
                  r.code.map((name, i) => [i ? ', ' : '', h('code', {}, name)]),
                )
              : r.entry.summary
                ? h('span', { class: 'search-results__summary' }, r.entry.summary)
                : null,
        }),
      );
    } else {
      status.textContent = 'Searching titles and summaries; the full text is loading…';
      list = searchAcademy(index, q).map((e) => item(e, { body: e.summary ? h('span', { class: 'search-results__summary' }, e.summary) : null }));
    }
    mount(results, list.length ? h('ol', { class: 'search-results' }, list) : h('p', { class: 'empty' }, `Nothing matches "${q}".`));
  };
  search.disabled = false;
  search.addEventListener('focus', loadFullText, { once: true });
  search.addEventListener('input', () => {
    loadFullText();
    renderSearch();
  });
  const preset = new URLSearchParams(window.location.search).get('q');
  if (preset) {
    search.value = preset.slice(0, 200);
    loadFullText();
    renderSearch();
  }

  // Notes.
  const renderNotes = () => {
    const groups = Object.entries(state.notes)
      .map(([key, list]) => ({ key, list, entry: byKey.get(key), latest: list.reduce((m, n) => (n.at > m ? n.at : m), '') }))
      .sort((a, b) => b.latest.localeCompare(a.latest));
    mount(
      $('#notes-list'),
      groups.length
        ? h(
            'ul',
            { class: 'notes__list notes__list--all' },
            groups.map(({ key, list, entry }) =>
              h(
                'li',
                { class: 'notes__group' },
                h(
                  'p',
                  { class: 'notes__where' },
                  entry ? h('a', { href: entry.url }, entry.title) : h('span', {}, key),
                  entry ? h('span', { class: 'muted' }, ` · ${entry.sectionTitle}`) : h('span', { class: 'muted' }, ' · page not found'),
                ),
                list.map((n) =>
                  h('div', { class: 'notes__item' }, noteView(n.text), h('time', { class: 'muted', datetime: n.at }, new Date(n.at).toLocaleString())),
                ),
              ),
            ),
          )
        : h('p', { class: 'empty' }, 'No notes yet. Every lesson has a notes box at the bottom.'),
    );
  };

  const exportBtn = $('#notes-export');
  exportBtn.disabled = false;
  exportBtn.addEventListener('click', () => {
    try {
      download(`sparkquill-academy-notes-${new Date().toISOString().slice(0, 10)}.json`, `${JSON.stringify(exportAcademy(state), null, 2)}\n`);
    } catch (err) {
      toastError(wrapError(err, ImportExportError, 'Could not export your notes.'));
    }
  });
  const markdownBtn = $('#notes-markdown');
  markdownBtn.disabled = false;
  markdownBtn.addEventListener('click', () => {
    try {
      const base = new URL('.', window.location.href).href;
      download(`sparkquill-academy-notes-${new Date().toISOString().slice(0, 10)}.md`, notesMarkdown(state, entries, base), 'text/markdown');
    } catch (err) {
      toastError(wrapError(err, ImportExportError, 'Could not export your notes as Markdown.'));
    }
  });
  const importInput = $('#notes-import');
  importInput.disabled = false;
  importInput.addEventListener('change', async () => {
    const file = importInput.files && importInput.files[0];
    importInput.value = '';
    if (!file) return;
    try {
      if (file.size > MAX_IMPORT_BYTES)
        throw new ImportExportError('That file is too large to be a notes export.', { hint: `The limit is ${Math.round(MAX_IMPORT_BYTES / 1024 / 1024)} MB.` });
      let raw;
      try {
        raw = JSON.parse(await file.text());
      } catch (err) {
        throw new ImportExportError(`${file.name} is not valid JSON.`, { cause: err });
      }
      const merged = mergeAcademy(state, checkImport(raw));
      saveAcademy(store, merged.state);
      state = merged.state;
      toast(
        `Imported: ${merged.added} new note${merged.added === 1 ? '' : 's'}, ${merged.updated} updated, ${merged.done} lesson${merged.done === 1 ? '' : 's'} marked done.`,
        'success',
      );
      renderNotes();
      renderStats();
      renderSearch();
    } catch (err) {
      toastError(err);
    }
  });

  renderStats();
  renderNotes();
});
