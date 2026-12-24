/** Links to the study guides of a deck or a lab. */
import { h } from './dom.js';

/** The Academy pages that teach what a deck or lab asks. They open in a new tab, so a run isn't lost. */
export function guideLinks(guides) {
  if (!guides?.length) return null;
  return h(
    'details',
    { class: 'guides', open: guides.length <= 4 },
    h('summary', {}, guides.length === 1 ? 'Study guide' : `Study guides (${guides.length})`),
    h(
      'ul',
      {},
      guides.map((g) =>
        h('li', {}, h('a', { href: g.url, target: '_blank', rel: 'noopener' }, g.title, h('span', { class: 'visually-hidden' }, ' (opens in a new tab)'))),
      ),
    ),
  );
}
