/**
 * What the tags of decks, labs and Academy pages mean: the area, the system and the exam.
 *
 * Written by scripts/make_fixtures.py from src/sparkquill/tags.py and
 * scripts/tags.template.js. Do not edit the built file: change those two.
 */

/** The order the groups are shown in. A tag that isn't in TAGS is a "topic". */
export const GROUPS = Object.freeze(/*GROUPS*/);

/** Every known tag. An area has a `family`, whose own id is a tag too; an exam has its `full` name. */
export const TAGS = Object.freeze(/*TAGS*/);

const ORDER = new Map(Object.keys(TAGS).map((t, i) => [t, i]));
const known = (tag) => (Object.hasOwn(TAGS, tag) ? TAGS[tag] : null);
const isFamily = (tag) => known(tag)?.family === tag;

/** The group and label of a tag. An unknown tag is a topic labelled `#tag`. */
export const describeTag = (tag) => known(tag) ?? { group: 'topic', label: `#${tag}` };

/** Areas, systems, exams, then topics as they came. A family is left out next to a more exact area of it. */
export function sortTags(tags) {
  const all = [...new Set(tags || [])];
  const exact = new Set(all.filter((t) => known(t)?.family && !isFamily(t)).map((t) => TAGS[t].family));
  return [...all.filter((t) => known(t) && !exact.has(t)).sort((a, b) => ORDER.get(a) - ORDER.get(b)), ...all.filter((t) => !known(t))];
}

/** Whether something tagged `tags` belongs under `wanted`. A family takes in all its areas. */
export const hasTag = (tags, wanted) => (tags || []).some((t) => t === wanted || (isFamily(wanted) && known(t)?.family === wanted));

/** The full names of the exams in `tags`. */
export const examNames = (tags) =>
  sortTags(tags)
    .filter((t) => describeTag(t).group === 'exam')
    .map((t) => TAGS[t].full);

/** Whether `tags` fits every group picked in `picked`, such as `{area: 'routing', exam: 'ccna'}`. */
export const fits = (tags, picked) => GROUPS.every((g) => !picked[g] || hasTag(tags, picked[g]));

/** Text to search a deck or lab by: its tags, and their labels ("cisco-ios", "Cisco IOS"). */
export const tagWords = (tags) => (tags || []).map((t) => `${t} ${describeTag(t).label} ${describeTag(t).full ?? ''}`).join(' ');

/**
 * What can be picked in one group, given what is picked in the others:
 * `[{tag, label, family, count}]`, in table order, topics by name. `lists` is the tags of each item.
 */
export function options(lists, group, picked = {}) {
  const others = { ...picked, [group]: '' };
  const used = new Set(lists.flatMap((tags) => tags || []).filter((t) => describeTag(t).group === group));
  for (const t of [...used]) if (known(t)?.family) used.add(TAGS[t].family);
  const order = (a, b) => (group === 'topic' ? a.localeCompare(b) : ORDER.get(a) - ORDER.get(b));
  return [...used].sort(order).map((tag) => ({
    tag,
    label: describeTag(tag).full ?? describeTag(tag).label,
    family: known(tag)?.family ?? '',
    count: lists.filter((tags) => fits(tags, others) && hasTag(tags, tag)).length,
  }));
}
