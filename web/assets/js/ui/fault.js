/**
 * The UI side of the SparkQuill exceptions toolkit: fault panels, toasts and
 * global handlers so no error ever fails silently or leaves a blank page.
 */
import { SparkQuillError, isSparkQuillError, wrapError } from '../core/errors.js';
import { h, mount } from './dom.js';

const log = [];
export const FAULT_LOG_LIMIT = 20;

/** Keep a short in-memory log (shown in the fault panel's details). */
export function report(err) {
  const e = wrapError(err);
  log.unshift(e.toJSON());
  log.length = Math.min(log.length, FAULT_LOG_LIMIT);
  // eslint-disable-next-line no-console
  console.error(`[SparkQuill] ${e.code}: ${e.message}`, err);
  return e;
}

export function faultLog() {
  return [...log];
}

/**
 * Replace `container`'s content with a fault panel.
 * @param {unknown} err
 * @param {{container: Element, title?: string, retry?: () => void, home?: boolean}} options
 */
export function showFault(err, { container, title = 'System fault', retry, home = true } = {}) {
  const e = report(err);
  const target = container || document.querySelector('main') || document.body;
  const issues = Array.isArray(e.issues) ? e.issues.slice(0, 12) : [];
  // The page keeps one main heading, also when the panel replaces the one it had.
  const heading = [...document.querySelectorAll('h1')].some((el) => !target.contains(el)) ? 'h2' : 'h1';
  const panel = h(
    'section',
    { class: 'fault panel', role: 'alert', 'aria-live': 'assertive' },
    h('p', { class: 'fault__code' }, `ERR::${e.code}`),
    h(heading, { class: 'fault__title glitch', 'data-text': title }, title),
    h('p', { class: 'fault__message' }, e.message),
    e.hint ? h('p', { class: 'fault__hint' }, `> ${e.hint}`) : null,
    issues.length
      ? h(
          'ul',
          { class: 'fault__issues' },
          issues.map((i) => h('li', {}, h('code', {}, i.path), ` ${i.message}`)),
          e.issues.length > issues.length ? h('li', {}, `…and ${e.issues.length - issues.length} more`) : null,
        )
      : null,
    h(
      'div',
      { class: 'actions' },
      retry ? h('button', { class: 'btn', type: 'button', onclick: retry }, 'Retry') : null,
      home ? h('a', { class: 'btn btn--ghost', href: './' }, 'Back to home') : null,
    ),
    h(
      'details',
      { class: 'fault__details' },
      h('summary', {}, 'Technical details'),
      h('pre', {}, h('code', {}, JSON.stringify(e.toJSON(), null, 2))),
    ),
  );
  mount(target, panel);
  const titleEl = panel.querySelector('.fault__title');
  titleEl.setAttribute('tabindex', '-1');
  titleEl.focus();
  return e;
}

/** Short, non-blocking notice. kind: info | success | warn | error */
export function toast(message, kind = 'info', { timeout = 5000 } = {}) {
  let region = document.getElementById('toasts');
  if (!region) {
    region = h('div', { id: 'toasts', class: 'toasts', role: 'status', 'aria-live': 'polite' });
    document.body.appendChild(region);
  }
  const item = h('div', { class: `toast toast--${kind}` }, message);
  region.appendChild(item);
  setTimeout(() => {
    item.classList.add('toast--leaving');
    setTimeout(() => item.remove(), 300);
  }, timeout);
  return item;
}

/** Show an error as a toast (for recoverable problems). */
export function toastError(err) {
  const e = report(err);
  return toast(isSparkQuillError(e) ? e.userMessage : String(e), 'error', { timeout: 8000 });
}

let installed = false;
/** Catch anything that escapes page code so it is reported, not lost. */
export function installGlobalHandlers() {
  if (installed) return;
  installed = true;
  window.addEventListener('error', (event) => {
    toastError(event.error || new SparkQuillError(event.message || 'Script error.'));
  });
  window.addEventListener('unhandledrejection', (event) => {
    event.preventDefault();
    toastError(event.reason);
  });
}
