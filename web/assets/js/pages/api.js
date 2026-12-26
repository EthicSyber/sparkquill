/**
 * Python API page and the pages in docs/. The text itself is plain HTML written by `sparkquill build`
 * from docs/*.md; this script only adds a contents filter and copy buttons.
 */
import { boot } from '../ui/shell.js';
import { h, $ } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';

/** Hide contents entries that don't contain the filter text (a section stays when a child matches). */
export function filterContents(nav, query) {
  const q = query.trim().toLowerCase();
  let shown = 0;
  for (const li of [...nav.querySelectorAll('li')].reverse()) {
    const own = (li.querySelector(':scope > a')?.textContent || '').toLowerCase();
    const childShown = [...li.querySelectorAll(':scope > ul > li')].some((c) => !c.hidden);
    li.hidden = Boolean(q) && !own.includes(q) && !childShown;
    if (!li.hidden) shown += 1;
  }
  return shown;
}

function addCopyButtons(doc) {
  if (!navigator.clipboard) return;
  for (const pre of doc.querySelectorAll('pre')) {
    const code = pre.querySelector('code');
    if (!code) continue;
    const button = h(
      'button',
      {
        class: 'btn btn--ghost copy-btn',
        type: 'button',
        'aria-label': 'Copy this code',
        onclick: async () => {
          try {
            await navigator.clipboard.writeText(code.textContent);
            button.textContent = 'Copied';
            setTimeout(() => {
              button.textContent = 'Copy';
            }, 1500);
          } catch {
            toast('Copying was blocked by the browser. Select the text instead.', 'warn');
          }
        },
      },
      'Copy',
    );
    pre.classList.add('has-copy');
    pre.append(button);
  }
}

boot(async () => {
  const doc = $('#api-doc');
  const nav = $('#api-toc');
  const input = document.getElementById('api-filter');
  addCopyButtons(document);
  if (document.querySelector('[data-graph]')) import('../ui/graph.js').then(({ drawGraphs }) => drawGraphs(document), toastError);
  if (!input) return; // a short page has no filter
  const empty = h('p', { class: 'muted api-toc__empty', hidden: true }, 'No sections match.');
  nav.append(empty);
  input.addEventListener('input', () => {
    empty.hidden = filterContents(nav, input.value) > 0;
  });
  input.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter') return;
    const q = input.value.trim().toLowerCase();
    const links = [...nav.querySelectorAll('a')].filter((a) => !a.closest('li')?.hidden);
    const first = links.find((a) => a.textContent.toLowerCase().includes(q)) || links[0];
    if (first) first.click();
  });
  if (!doc.querySelector('h2')) input.closest('label').hidden = true;
});
