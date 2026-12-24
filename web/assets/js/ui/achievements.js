/** Achievements on the page: the emblem, the card, and the panel that shows what a run unlocked. */
import { h, mount } from './dom.js';
import { toast, toastError } from './fault.js';
import { newBadges, rankUpLine } from './profile.js';
import { sparkBurst } from './sparks.js';
import { checkAchievements } from '../core/achievements.js';

const TIER_NAMES = { foothold: 'Foothold', escalation: 'Escalation', root: 'Root', 'zero-day': 'Zero-day' };
/** How many a panel lists before it only counts the rest. */
const SHOWN = 6;

/** The hexagon with the mark of its set, in the color of the tier. */
export function emblem(achievement, isUnlocked) {
  return h(
    'span',
    { class: ['emblem', `emblem--${achievement.tier}`, !isUnlocked && 'is-locked'], 'aria-hidden': 'true' },
    h('span', { class: 'emblem__mark' }, achievement.set.mark),
  );
}

export const tierLine = (a) => h('span', { class: ['tier', `tier--${a.tier}`] }, `${TIER_NAMES[a.tier] ?? a.tier} · ${a.xp} XP`);

const checkItem = (check, base) =>
  h(
    'li',
    { class: ['need', check.isMet && 'is-met'] },
    h('span', { class: 'need__mark', 'aria-hidden': 'true' }, check.isMet ? '✓' : '·'),
    h('a', { href: base + check.url }, check.text),
    check.isMet ? h('span', { class: 'visually-hidden' }, ' (done)') : check.of > 1 ? h('span', { class: 'muted' }, ` ${check.done}/${check.of}`) : null,
  );

/** One achievement with what it takes. `a` comes from achievementProgress. */
export function achievementCard(a, { base = '', level = 3 } = {}) {
  return h(
    'li',
    { class: ['achievement', a.day && 'is-unlocked'] },
    emblem(a, a.day),
    h(
      'div',
      { class: 'achievement__text' },
      h(`h${level}`, { class: 'achievement__name' }, a.name),
      h('p', { class: 'achievement__tier' }, tierLine(a), h('span', { class: 'muted' }, a.day ? ` · unlocked ${a.day}` : ' · locked')),
      h('p', { class: 'achievement__about' }, a.about),
      h(
        'ul',
        { class: 'needs', 'aria-label': `What ${a.name} takes` },
        a.checks.map((c) => checkItem(c, base)),
      ),
    ),
  );
}

/** What a run unlocked: { earned, award } from checkAchievements. */
export function achievementPanel({ earned, award }, { base = '', link = true } = {}) {
  const rest = earned.length - SHOWN;
  // One burst for each run at most: the XP panel above may have had it.
  const burst = document.querySelector('.burst') ? null : sparkBurst();
  return h(
    'section',
    { class: 'award achievement-award', 'aria-label': 'Achievements unlocked' },
    h(
      'p',
      { class: 'award__xp' },
      earned.length === 1 ? 'ACHIEVEMENT UNLOCKED' : `${earned.length} ACHIEVEMENTS UNLOCKED`,
      h('span', { class: 'muted' }, ` +${award.xp} XP`),
    ),
    h(
      'ul',
      { class: 'achievement-award__list' },
      earned
        .slice(0, SHOWN)
        .map((a, i) =>
          h(
            'li',
            {},
            h('span', { class: 'achievement-award__emblem' }, emblem(a, true), i === 0 ? burst : null),
            h('span', {}, h('strong', {}, a.name), ' ', tierLine(a), h('span', { class: 'achievement__about' }, a.about)),
          ),
        ),
    ),
    rest > 0 ? h('p', { class: 'muted' }, `And ${rest} more.`) : null,
    rankUpLine(award),
    newBadges(award.badges, null),
    link && h('p', {}, h('a', { href: `${base}achievements.html` }, 'All achievements')),
  );
}

/** Unlock what the last run reached and show it in `slot` (a live region). */
export async function showUnlocked(slot, store, { base = '' } = {}) {
  try {
    const news = await checkAchievements(store, { base });
    if (news) mount(slot, achievementPanel(news, { base }));
  } catch (err) {
    toastError(err);
  }
}

/** The same as a short message, for pages where the work goes on. */
export async function toastUnlocked(store, { base = '' } = {}) {
  try {
    const news = await checkAchievements(store, { base });
    if (news) toast(`ACHIEVEMENT UNLOCKED: ${news.earned.map((a) => a.name).join(', ')} (+${news.award.xp} XP)`, 'success');
  } catch (err) {
    toastError(err);
  }
}
