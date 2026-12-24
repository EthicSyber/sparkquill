/** Terminal Lab cards, shared by the library and the Terminal Lab index. */
import { h, DIFFICULTY_LABEL } from './dom.js';
import { PLATFORMS } from '../core/lab.js';
import { tagItems } from './tags.js';

export const PLATFORM_LABEL = Object.freeze({ linux: 'Linux', macos: 'macOS', windows: 'Windows', cisco: 'Cisco networking', any: 'Code consoles' });
export const SHELL_LABEL = Object.freeze({
  bash: 'bash',
  zsh: 'zsh',
  cmd: 'Command Prompt',
  powershell: 'PowerShell',
  ios: 'Cisco IOS',
  python: 'Python',
  csharp: 'C#',
  rust: 'Rust',
  javascript: 'JavaScript',
  go: 'Go',
});

/** Seconds as mm:ss. */
export function clock(seconds) {
  const s = Math.max(0, Math.ceil(seconds));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

/** One lab card. `r` is its saved result, `id` how the lab is opened, `actions` more buttons. */
export function labCard(l, r, { level = 2, id = l.id, actions = null } = {}) {
  return h(
    'article',
    { class: 'deck-card lab-card panel' },
    h(
      'header',
      { class: 'deck-card__head' },
      h(`h${level + 1}`, { class: 'deck-card__title' }, l.title),
      h('span', { class: 'deck-card__count', title: 'Objectives' }, `${l.objectives} task${l.objectives === 1 ? '' : 's'}`),
    ),
    l.description ? h('p', { class: 'deck-card__desc' }, l.description) : null,
    h(
      'ul',
      { class: 'tags', 'aria-label': 'Tags' },
      tagItems(l.tags),
      l.shell === 'ios' ? null : h('li', { class: 'tag' }, SHELL_LABEL[l.shell]),
      l.difficulty ? h('li', { class: `tag tag--${l.difficulty}` }, DIFFICULTY_LABEL[l.difficulty]) : null,
      l.timeLimit ? h('li', { class: 'tag tag--warn' }, `⏱ ${clock(l.timeLimit)}`) : h('li', { class: 'tag' }, 'no clock'),
    ),
    h(
      'p',
      { class: 'deck-card__score' },
      r ? `${r.best !== null && r.best !== undefined ? `Best ${clock(r.best)} · ` : ''}${r.completions}/${r.attempts} completed` : 'Not attempted',
    ),
    h('div', { class: 'actions' }, h('a', { class: 'btn', href: `terminal.html?lab=${encodeURIComponent(id)}` }, 'Enter lab'), actions),
  );
}

/** Lab cards grouped by platform. `results` is the saved lab-results map. */
export function labGrid(labs, results = {}, { level = 2 } = {}) {
  const card = (l) => labCard(l, results[l.id], { level });
  return PLATFORMS.filter((p) => labs.some((l) => l.platform === p)).map((p) =>
    h(
      'section',
      { class: 'library lab-group' },
      h(`h${level}`, { class: 'section-title' }, PLATFORM_LABEL[p]),
      h('div', { class: 'deck-grid' }, labs.filter((l) => l.platform === p).map(card)),
    ),
  );
}
