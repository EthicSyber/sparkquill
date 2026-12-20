/**
 * Shared page boot: global error handlers, storage, footer, and a safety net
 * so a failing page shows a fault panel instead of a blank screen.
 */
import { createStore } from '../core/storage.js';
import { installGlobalHandlers, showFault, toast } from './fault.js';

export const VERSION = '1.2.1';

let warnedStorage = false;

/**
 * @param {(ctx: {store: ReturnType<typeof createStore>, main: HTMLElement}) => (void|Promise<void>)} page
 */
export async function boot(page) {
  installGlobalHandlers();
  const store = createStore({
    onWarning(err) {
      if (warnedStorage) return;
      warnedStorage = true;
      toast(err.userMessage, 'warn', { timeout: 7000 });
    },
  });
  for (const el of document.querySelectorAll('[data-version]')) el.textContent = `v${VERSION}`;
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
