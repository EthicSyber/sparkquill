/** XP, rank and badge panels for the Terminal Lab and quiz results. */
import { h } from './dom.js';
import { sparkBurst } from './sparks.js';
import { BADGES, badgeInfo, rank, streakDays } from '../core/gamify.js';

function meter(r, label) {
  return h(
    'div',
    { class: 'xp-meter', role: 'progressbar', 'aria-label': label, 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(r.progress) },
    h('span', { class: 'xp-meter__fill', style: { width: `${r.progress}%` } }),
  );
}

/** The player's rank, XP bar, streak and every badge (earned or locked). */
export function profileCard(profile, { level = 2 } = {}) {
  const r = rank(profile.xp);
  const days = streakDays(profile);
  const toNext = r.next === null ? 'Top rank reached' : `${r.next - profile.xp} XP to the next rank`;
  return h(
    'section',
    { class: 'profile panel', 'aria-label': 'Operator profile' },
    h(
      'div',
      { class: 'profile__head' },
      h('p', { class: 'profile__eyebrow' }, 'OPERATOR PROFILE'),
      h(`h${level}`, { class: 'profile__rank' }, `Level ${r.level}: ${r.name}`),
      h('p', { class: 'profile__xp' }, `${profile.xp} XP · ${toNext}`),
      meter(r, 'Progress to the next rank'),
      h(
        'p',
        { class: 'muted' },
        `Labs cleared: ${profile.cleared.length} · quizzes finished: ${profile.quizzes} · lessons done: ${profile.lessons.length} · streak: ${days} day${days === 1 ? '' : 's'} (best ${profile.streak.best})`,
      ),
    ),
    h(
      'ul',
      { class: 'badges', 'aria-label': 'Badges' },
      BADGES.map(([id, name, how]) => {
        const earned = profile.badges.includes(id);
        return h(
          'li',
          { class: ['badge', earned && 'is-earned'], title: how },
          h('span', { class: 'badge__icon', 'aria-hidden': 'true' }, earned ? '★' : '☆'),
          h('span', { class: 'badge__name' }, name),
          h('span', { class: 'visually-hidden' }, earned ? ' (earned)' : ' (locked)'),
          h('span', { class: 'badge__how' }, how),
        );
      }),
    ),
  );
}

/** Rank, XP bar and streak in one line, for the quizzes page. */
export function profileStrip(profile) {
  const r = rank(profile.xp);
  const days = streakDays(profile);
  const { best } = profile.streak;
  return h(
    'section',
    { class: 'profile-strip panel', 'aria-label': 'Your progress' },
    h('p', { class: 'profile-strip__rank' }, h('span', { class: 'muted' }, `Level ${r.level} `), r.name),
    h(
      'div',
      { class: 'profile-strip__xp' },
      h('span', {}, r.next === null ? `${profile.xp} XP · top rank` : `${profile.xp} XP · ${r.next - profile.xp} to the next rank`),
      meter(r, 'Progress to the next rank'),
    ),
    h('p', { class: 'profile-strip__streak' }, `🔥 ${days} day${days === 1 ? '' : 's'}`, h('span', { class: 'muted' }, ` streak · best ${best}`)),
    h('a', { class: 'profile-strip__more', href: 'terminal.html' }, 'Badges'),
  );
}

/** What one run earned: XP and its parts, rank up, new badges, streak. */
export function awardPanel(award) {
  // One burst for each run at most: on the rank up, or else on the first new badge.
  const burst = award.rankUp || award.badges.length ? sparkBurst() : null;
  return h(
    'section',
    { class: 'award', 'aria-label': 'XP earned' },
    h('p', { class: 'award__xp' }, `+${award.xp} XP`, award.replay ? h('span', { class: 'muted' }, ' (replay: 25%)') : null),
    award.parts.length
      ? h(
          'ul',
          { class: 'award__parts' },
          award.parts.map((p) => h('li', {}, h('span', {}, p.label), h('span', {}, `+${p.xp}`))),
        )
      : null,
    award.rankUp ? h('p', { class: 'award__rankup', role: 'status' }, burst, `RANK UP: level ${award.rank.level}, ${award.rank.name}`) : null,
    h('p', { class: 'muted' }, `${award.rank.name}: ${award.rank.progress}% to the next rank${award.streak > 1 ? ` · streak: ${award.streak} days` : ''}`),
    meter(award.rank, 'Progress to the next rank'),
    award.badges.length
      ? h(
          'ul',
          { class: 'award__badges' },
          award.badges.map((id, i) => {
            const b = badgeInfo(id);
            return h(
              'li',
              { class: 'badge is-earned is-new' },
              h('span', { class: 'badge__icon', 'aria-hidden': 'true' }, '★', i === 0 && !award.rankUp ? burst : null),
              h('span', { class: 'badge__name' }, `Badge unlocked: ${b.name}`),
              h('span', { class: 'badge__how' }, b.description),
            );
          }),
        )
      : null,
  );
}
