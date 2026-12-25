/**
 * Shared page boot: global error handlers, storage, theme, shortcuts, footer, and a safety net
 * so a failing page shows a fault panel instead of a blank screen.
 */
import { createStore } from '../core/storage.js';
import { installGlobalHandlers, showFault, toast } from './fault.js';
import { setUpOffline } from './offline.js';
import { setUpShortcuts } from './shortcuts.js';
import { setUpTheme } from './theme.js';

export const VERSION = '1.25.56';

let warnedStorage = false;

/**
 * @param {(ctx: {store: ReturnType<typeof createStore>, main: HTMLElement}) => (void|Promise<void>)} page
 */
export async function boot(page) {
  document.documentElement.dataset.boot = 'started'; // from here on, guard.js leaves errors to the handlers below
  installGlobalHandlers();
  const store = createStore({
    onWarning(err) {
      if (warnedStorage) return;
      warnedStorage = true;
      toast(err.userMessage, 'warn', { timeout: 7000 });
    },
  });
  setUpTheme(store);
  setUpShortcuts(store);
  for (const el of document.querySelectorAll('[data-version]')) el.textContent = `v${VERSION}`;
  setUpNavMenu();
  setUpOffline(VERSION);
  setUpWideTables();
  for (const el of document.querySelectorAll('[data-year]')) el.textContent = String(new Date().getFullYear());
  const main = document.querySelector('main');
  try {
    await page({ store, main });
  } catch (err) {
    showFault(err, { container: main, retry: () => window.location.reload() });
  } finally {
    document.documentElement.classList.add('is-ready');
  }
}

/** A table wider than its box can be reached with Tab and scrolled with the arrow keys. */
export function setUpWideTables(doc = document) {
  const watcher = new ResizeObserver((entries) => {
    for (const { target } of entries) {
      const wide = target.scrollWidth > target.clientWidth;
      for (const [name, value] of [
        ['tabindex', '0'],
        ['role', 'group'],
        ['aria-label', 'Table, scrolls sideways'],
      ]) {
        if (wide) target.setAttribute(name, value);
        else target.removeAttribute(name);
      }
    }
  });
  for (const box of doc.querySelectorAll('.table-wrap')) watcher.observe(box);
}

/**
 * The main menu: on narrow screens the nav collapses behind a Menu button.
 * Without JavaScript the button stays hidden and the links stay visible.
 */
export function setUpNavMenu(doc = document) {
  const header = doc.querySelector('.site-header');
  const button = doc.querySelector('.nav-toggle');
  const nav = doc.getElementById('site-nav');
  if (!header || !button || !nav || header.classList.contains('has-menu')) return;
  header.classList.add('has-menu');
  button.hidden = false;
  const set = (open) => {
    button.setAttribute('aria-expanded', String(open));
    header.classList.toggle('is-open', open);
  };
  button.addEventListener('click', () => set(button.getAttribute('aria-expanded') !== 'true'));
  doc.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && header.classList.contains('is-open')) {
      set(false);
      button.focus();
    }
  });
  nav.addEventListener('click', (e) => {
    if (e.target.closest('a')) set(false);
  });
}
