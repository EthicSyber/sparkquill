/** Achievements (achievements.html): what is unlocked, what is close, and what every one takes. */
import { boot } from '../ui/shell.js';
import { h, mount, $ } from '../ui/dom.js';
import { whenIdle } from '../ui/idle.js';
import { achievementCard, achievementPanel, tierLine } from '../ui/achievements.js';
import { achievementProgress, achievementState, loadAchievements, nextUp, unlockReached } from '../core/achievements.js';
import { loadProfile } from '../core/storage.js';

const SHOW = [
  ['all', 'All'],
  ['unlocked', 'Unlocked'],
  ['locked', 'Still locked'],
];

boot(async ({ store }) => {
  const stage = $('#stage');
  const index = await loadAchievements();
  // Work done before an achievement existed counts, so look for new ones here too.
  const news = unlockReached(store, index);
  const list = achievementProgress(index, achievementState(store), loadProfile(store).achievements);
  if (!list.length) {
    mount(stage, h('p', { class: 'empty' }, 'There are no achievements yet.'));
    return;
  }
  const unlocked = list.filter((a) => a.day);
  const percent = Math.floor((unlocked.length * 100) / list.length);
  const close = nextUp(list, 4);

  const show = h(
    'select',
    { name: 'show' },
    SHOW.map(([id, label]) => h('option', { value: id }, label)),
  );
  const sets = h('div');
  const ofSet = new Map(index.sets.map((set) => [set, []]));
  for (const a of list) ofSet.get(a.set).push(a);
  let stopFilling = () => {};

  /**
   * One set, folded. There are far too many cards to make them all before the page can be used, so a set gets
   * its cards when it opens, or in a quiet moment, because the browser's search finds text in folded sets too.
   */
  function setBox(set, all, isShown, isOpen, later) {
    const cards = h('ul', { class: 'achievements' });
    const fill = () => {
      if (!cards.childElementCount)
        mount(
          cards,
          all.filter(isShown).map((a) => achievementCard(a)),
        );
    };
    if (isOpen) fill();
    else later.push(fill);
    return h(
      'details',
      { class: 'achievement-set', id: set.id, open: isOpen, ontoggle: fill },
      h(
        'summary',
        { onclick: fill },
        h('span', { class: 'achievement-set__title' }, set.title),
        h('span', { class: 'muted' }, `${all.filter((a) => a.day).length} of ${all.length} unlocked`),
      ),
      cards,
    );
  }

  function draw() {
    stopFilling();
    const later = [];
    const isShown = (a) => show.value === 'all' || (show.value === 'unlocked') === Boolean(a.day);
    const wanted = location.hash.slice(1);
    const groups = index.groups.map((group) => {
      const inGroup = index.sets
        .filter((set) => set.group === group.id)
        .map((set) => ({ set, all: ofSet.get(set) }))
        .filter(({ all }) => all.some(isShown));
      return inGroup.length
        ? h(
            'section',
            { class: 'achievement-group' },
            h('h2', { class: 'section-title' }, group.title),
            inGroup.map(({ set, all }) => setBox(set, all, isShown, set.id === wanted || show.value === 'unlocked', later)),
          )
        : null;
    });
    mount(sets, groups.some(Boolean) ? groups : h('p', { class: 'empty' }, 'Nothing here yet. Finish a lesson or clear a lab to unlock your first one.'));
    stopFilling = whenIdle(later);
  }

  show.addEventListener('change', draw);
  mount(
    stage,
    h('div', { 'aria-live': 'polite' }, news ? achievementPanel(news, { link: false }) : null),
    h(
      'section',
      { class: 'panel achievement-total' },
      h('h2', { class: 'panel__title' }, `${unlocked.length} of ${list.length} unlocked`),
      h(
        'div',
        {
          class: 'xp-meter',
          role: 'progressbar',
          'aria-label': 'Achievements unlocked',
          'aria-valuemin': '0',
          'aria-valuemax': '100',
          'aria-valuenow': String(percent),
        },
        h('span', { class: 'xp-meter__fill', style: { width: `${percent}%` } }),
      ),
      h(
        'ul',
        { class: 'tiers' },
        index.tiers.map((tier) => {
          const all = list.filter((a) => a.tier === tier.id);
          return h('li', {}, tierLine({ tier: tier.id, xp: tier.xp }), h('span', { class: 'muted' }, ` ${all.filter((a) => a.day).length} of ${all.length}`));
        }),
      ),
    ),
    close.length
      ? h(
          'section',
          { class: 'achievement-group' },
          h('h2', { class: 'section-title' }, 'Close to unlocking'),
          h(
            'ul',
            { class: 'achievements' },
            close.map((a) => achievementCard(a)),
          ),
        )
      : null,
    h('label', { class: 'field achievement-filter' }, h('span', { class: 'field__label' }, 'Show'), show),
    sets,
  );
  draw();
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
});
