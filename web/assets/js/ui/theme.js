/** The color theme: put it on the page, keep open pages in step, and the dialog to choose one. */
import { THEMES, loadSettings, saveSettings } from '../core/settings.js';
import { Keys, NAMESPACE } from '../core/storage.js';
import { countAction } from './actions.js';
import { h } from './dom.js';
import { openDialog } from './dialog.js';
import { toastError } from './fault.js';

/** Show the saved theme. ui/guard.js has already done it when a page loads; this also colors the browser's own bar. */
export function applyTheme(store) {
  const root = document.documentElement;
  root.dataset.theme = loadSettings(store).theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', getComputedStyle(root).getPropertyValue('--bg').trim());
}

/** Apply the theme now, and again when another tab changes it or the Back button brings this page back. */
export function setUpTheme(store) {
  applyTheme(store);
  window.addEventListener('storage', (event) => {
    if (event.key === null || event.key === NAMESPACE + Keys.settings) applyTheme(store);
  });
  window.addEventListener('pageshow', (event) => {
    if (event.persisted) applyTheme(store);
  });
}

export function openThemes(store) {
  const current = loadSettings(store).theme;
  const choose = (theme) => {
    try {
      saveSettings(store, { theme });
      applyTheme(store);
    } catch (err) {
      toastError(err);
    }
  };
  const dialog = openDialog(
    'Color theme',
    h(
      'fieldset',
      { class: 'themes' },
      h('legend', { class: 'visually-hidden' }, 'Color theme'),
      THEMES.map(({ id, name, text }) =>
        h(
          'label',
          { class: 'theme-card', dataset: { theme: id } },
          h('input', { type: 'radio', name: 'theme', value: id, checked: id === current, 'aria-describedby': `theme-${id}`, onchange: () => choose(id) }),
          h('span', { class: 'theme-card__name' }, name),
          h('span', { class: 'theme-card__text', id: `theme-${id}` }, text),
          h(
            'span',
            { class: 'theme-card__colors', 'aria-hidden': 'true' },
            Array.from({ length: 6 }, () => h('span')),
          ),
        ),
      ),
    ),
  );
  // Not before it closes: a message behind an open dialog can't be read.
  dialog.addEventListener('close', () => {
    if (loadSettings(store).theme !== current) countAction(store, 'theme-changed');
  });
  dialog.querySelector('input:checked').focus();
}
