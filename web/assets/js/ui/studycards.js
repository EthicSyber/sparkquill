/** The study runs (due today, weak spots, flagged) as cards with their counts. */
import { h } from './dom.js';
import { STUDY_KINDS } from '../core/study.js';

const ICON = { due: '↻', weak: '◎', flagged: '⚑' };

/** @param {Record<string, number>} counts  From studyCounts. */
export function studyCards(counts) {
  return Object.entries(STUDY_KINDS).map(([kind, { title, about }]) => {
    const n = counts[kind];
    const inside = [
      h('span', { class: 'mode-card__icon', 'aria-hidden': 'true' }, ICON[kind]),
      h('span', { class: 'mode-card__title' }, title),
      h('span', { class: 'mode-card__text' }, about),
      h('span', { class: 'mode-card__meta' }, n ? `${n} question${n === 1 ? '' : 's'} →` : 'Nothing here now'),
    ];
    return n
      ? h('a', { class: 'mode-card study-card panel', href: `play.html?deck=study:${kind}`, dataset: { study: kind } }, inside)
      : h('div', { class: 'mode-card study-card is-empty panel', dataset: { study: kind } }, inside);
  });
}
