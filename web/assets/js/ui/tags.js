/** Tags on a card, and the area, system, exam and topic filters above a list. */
import { h, mount } from './dom.js';
import { GROUPS, TAGS, describeTag, fits, options, sortTags } from '../core/tags.js';

const GROUP_LABEL = Object.freeze({ area: 'Area', system: 'System', exam: 'Exam', topic: 'Topic' });

/** The tags as list items: what it covers, what it is aimed at, and the exam, each in its own color. */
export const tagItems = (tags) =>
  sortTags(tags).map((tag) => {
    const { group, label, full } = describeTag(tag);
    const name = group === 'topic' ? null : h('span', { class: 'visually-hidden' }, `${GROUP_LABEL[group]}: `);
    return h('li', { class: `tag tag--${group}`, title: full ?? null }, name, label);
  });

/**
 * One menu per group. A choice narrows what the other menus offer, and stays in the address, so
 * quizzes.html?exam=ccna&area=routing can be shared. `lists()` gives the tags of every item and
 * `onChange` runs after a choice. Returns `{el, matches(tags), refresh()}`.
 */
export function tagFilters({ lists, onChange }) {
  const params = new URLSearchParams(window.location.search);
  const picked = Object.fromEntries(GROUPS.map((g) => [g, (params.get(g) || '').slice(0, 60).toLowerCase()]));
  const selects = Object.fromEntries(
    GROUPS.map((g) => [
      g,
      h('select', {
        name: g,
        onchange: (event) => {
          picked[g] = event.target.value;
          changed();
        },
      }),
    ]),
  );
  const clear = h(
    'button',
    {
      class: 'btn btn--ghost btn--small',
      type: 'button',
      onclick: () => {
        for (const g of GROUPS) picked[g] = '';
        changed();
        selects.area.focus();
      },
    },
    'Clear filters',
  );

  function refresh() {
    const all = lists();
    for (const g of GROUPS) {
      const found = options(all, g, picked);
      const option = (o) => h('option', { value: o.tag, disabled: !o.count && o.tag !== picked[g] }, `${o.label} (${o.count})`);
      const families = [...new Set(found.map((o) => o.family))];
      // An address can name a tag that nothing has: keep it on show, so an empty list explains itself.
      const unknown = picked[g] && !found.some((o) => o.tag === picked[g]);
      mount(
        selects[g],
        h('option', { value: '' }, 'Any'),
        unknown ? option({ tag: picked[g], label: describeTag(picked[g]).label, count: 0 }) : null,
        g === 'area'
          ? families.map((f) =>
              h(
                'optgroup',
                { label: TAGS[f].label },
                found.filter((o) => o.family === f).map((o) => option(o.tag === f ? { ...o, label: `All ${o.label.toLowerCase()}` } : o)),
              ),
            )
          : found.map(option),
      );
      selects[g].value = picked[g];
    }
    clear.hidden = !GROUPS.some((g) => picked[g]);
  }

  function changed() {
    const url = new URL(window.location.href);
    for (const g of GROUPS) {
      if (picked[g]) url.searchParams.set(g, picked[g]);
      else url.searchParams.delete(g);
    }
    window.history.replaceState(null, '', url);
    refresh();
    onChange();
  }

  const el = h(
    'div',
    { class: 'tag-filters', role: 'group', 'aria-label': 'Filters' },
    GROUPS.map((g) => h('label', { class: 'field' }, h('span', { class: 'field__label' }, GROUP_LABEL[g]), selects[g])),
    clear,
  );
  return { el, refresh, matches: (tags) => fits(tags, picked) };
}
