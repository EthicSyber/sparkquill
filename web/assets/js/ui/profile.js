/** XP, rank and badge panels for the Terminal Lab and quiz results. */
import { h } from './dom.js';
import { sparkBurst } from './sparks.js';
import { BADGES, TOPIC_LEVELS, badgeInfo, rank, streakDays } from '../core/gamify.js';

function meter(r, label) {
  return h(
    'div',
    { class: 'xp-meter', role: 'progressbar', 'aria-label': label, 'aria-valuemin': '0', 'aria-valuemax': '100', 'aria-valuenow': String(r.progress) },
    h('span', { class: 'xp-meter__fill', style: { width: `${r.progress}%` } }),
  );
}

/** How many achievements are unlocked, with the way to the page that shows them all. */
function achievementLine(profile) {
  const count = Object.keys(profile.achievements).length;
  return h('p', { class: 'muted' }, `Achievements: ${count || 'none'} unlocked · `, h('a', { href: 'achievements.html' }, 'All achievements'));
}

/** How many exam topics are covered, understood and mastered, with the way to the page that shows them. */
function topicLine(profile) {
  const levels = Object.values(profile.topics);
  const counts = TOPIC_LEVELS.map(([name], i) => `${levels.filter((n) => n > i).length} ${name.toLowerCase()}`).join(' · ');
  return h('p', { class: 'muted' }, `Exam topics: ${levels.length ? counts : 'none covered yet'} · `, h('a', { href: 'progress.html' }, 'Topic progress'));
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
      achievementLine(profile),
      topicLine(profile),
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
    h('a', { class: 'profile-strip__more', href: 'achievements.html' }, 'Achievements'),
  );
}

export const newBadges = (ids, burst) =>
  ids.length
    ? h(
        'ul',
        { class: 'award__badges' },
        ids.map((id, i) => {
          const b = badgeInfo(id);
          return h(
            'li',
            { class: 'badge is-earned is-new' },
            h('span', { class: 'badge__icon', 'aria-hidden': 'true' }, '★', i === 0 ? burst : null),
            h('span', { class: 'badge__name' }, `Badge unlocked: ${b.name}`),
            h('span', { class: 'badge__how' }, b.description),
          );
        }),
      )
    : null;

/** The line that says a new rank was reached, or null. */
export const rankUpLine = (award) => (award.rankUp ? h('p', { class: 'award__rankup' }, `RANK UP: level ${award.rank.level}, ${award.rank.name}`) : null);

/** The exam topics a run brought to a new level: { reached, award } from checkTopics. `link` leads to the progress page. */
export function topicPanel({ reached, award }, { link = true } = {}) {
  const exams = [...new Set(reached.map((t) => t.key.split('/')[0]))];
  return h(
    'section',
    { class: 'award topic-award', 'aria-label': 'Exam topics' },
    h('p', { class: 'award__xp' }, `+${award.xp} XP`, h('span', { class: 'muted' }, ` ${reached.length === 1 ? 'exam topic' : 'exam topics'}`)),
    h(
      'ul',
      { class: 'topic-award__list' },
      reached.map((t) => h('li', {}, medal(t.level), h('span', {}, t.title), h('span', { class: 'muted' }, t.exam))),
    ),
    rankUpLine(award),
    newBadges(award.badges, null),
    link && h('p', {}, h('a', { href: `progress.html${exams.length === 1 ? `?exam=${encodeURIComponent(exams[0])}` : ''}` }, 'See your topic progress')),
  );
}

/** The level of a topic, a domain or an exam: three marks and the name of the level. */
export function medal(level) {
  return h(
    'span',
    { class: ['medal', `medal--${level}`] },
    h('span', { class: 'medal__marks', 'aria-hidden': 'true' }, '◆'.repeat(level) + '◇'.repeat(TOPIC_LEVELS.length - level)),
    level ? TOPIC_LEVELS[level - 1][0] : 'Not covered',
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
    newBadges(award.badges, award.rankUp ? null : burst),
  );
}
