/**
 * Says so when a page's own script never starts: a file that didn't arrive, or files from two versions of the
 * site that don't fit together. boot() in shell.js handles every error after that. A classic script with no
 * imports, so it runs even when the modules don't, and before the page is first drawn. That is also why it sets
 * the saved color theme (core/settings.js): a page never flashes in another one.
 */
(function guard() {
  'use strict';
  const root = document.documentElement;
  let shown = false;
  root.classList.add('js'); // styles for a page that is about to fill itself in
  try {
    const { theme } = JSON.parse(localStorage.getItem('sparkquill:v1:settings')) ?? {};
    if (typeof theme === 'string') root.dataset.theme = theme; // one that doesn't exist looks like the default
  } catch {
    // Storage is blocked or damaged: the default theme, and core/storage.js reports it.
  }

  function show() {
    const main = document.querySelector('main');
    if (!main) {
      document.addEventListener('DOMContentLoaded', show, { once: true });
      return;
    }
    if (shown) return;
    shown = true;
    root.classList.remove('js');
    const make = (tag, className, text) => {
      const el = document.createElement(tag);
      el.className = className;
      el.textContent = text;
      return el;
    };
    const panel = make('section', 'fault panel', '');
    panel.setAttribute('role', 'alert');
    const reload = make('button', 'btn', 'Reload');
    reload.type = 'button';
    reload.addEventListener('click', () => window.location.reload());
    const actions = make('div', 'actions', '');
    actions.append(reload);
    panel.append(
      make('h2', 'fault__title', 'This page did not finish loading'),
      make('p', 'fault__message', 'Part of it is missing. This can happen when the connection drops, or while the site is being updated.'),
      make('p', 'fault__hint', '> Reload the page. If that does not help, try again in ten minutes.'),
      actions,
    );
    for (const el of main.querySelectorAll('.loading')) el.remove();
    main.prepend(panel);
  }

  window.addEventListener(
    'error',
    (event) => {
      // Once boot() has run, errors are its job. A picture that didn't load doesn't stop a page.
      if (root.dataset.boot) return;
      if (event.target === window || event.target instanceof HTMLScriptElement) show();
    },
    true,
  );
})();
