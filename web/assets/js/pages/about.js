/** About page: static text plus a small live system status. */
import { boot, VERSION } from '../ui/shell.js';
import { h, mount, $ } from '../ui/dom.js';
import { loadCatalog, loadCustomDecks } from '../core/decks.js';
import { Keys } from '../core/storage.js';

boot(async ({ store }) => {
  const list = $('#status');
  const rows = [
    ['version', `v${VERSION}`, 'ok'],
    ['storage', store.persistent ? 'local storage online' : 'memory only (nothing will be saved)', store.persistent ? 'ok' : 'warn'],
    ['custom decks', String(Object.keys(loadCustomDecks(store)).length), 'ok'],
    ['runs logged', String((store.get(Keys.history, []) || []).length), 'ok'],
  ];
  const draw = () =>
    mount(
      list,
      rows.map(([k, v, s]) => [h('dt', {}, k), h('dd', { class: `status-${s}` }, v)]),
    );
  draw();
  try {
    const catalog = await loadCatalog();
    rows.push(['deck index', `${catalog.decks.length} decks online`, 'ok']);
  } catch (err) {
    rows.push(['deck index', `offline (${err.code || 'error'})`, 'warn']);
  }
  draw();
});
