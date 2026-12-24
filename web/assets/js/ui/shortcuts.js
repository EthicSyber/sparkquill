/**
 * Keyboard shortcuts: the ones that work on every page, and the list of all of them (?).
 * A shortcut added anywhere on the site gets a line in GROUPS.
 */
import { loadSettings, saveSettings } from '../core/settings.js';
import { countAction, siteRoot } from './actions.js';
import { h } from './dom.js';
import { isDialogOpen, openDialog } from './dialog.js';
import { toastError } from './fault.js';
import { openThemes } from './theme.js';

const GO = { h: './', q: 'quizzes.html', l: 'terminal.html', a: 'academy.html' };
const GO_MS = 1500;
const SEARCH = 'main input[type="search"]:not(:disabled)';

/** `on` names the pages of a group: the file name, or `lesson` for the Academy's own pages. Mod is Ctrl, or ⌘ on a Mac. */
const GROUPS = [
  {
    title: 'On every page',
    keys: [
      ['?', 'Show this list'],
      ['T', 'Choose a color theme'],
      ['/', 'Go to the search box, on pages that have one'],
      ['G then H', 'Home'],
      ['G then Q', 'Quizzes'],
      ['G then L', 'Labs'],
      ['G then A', 'Academy'],
      ['Esc', 'Close the menu or a window like this one'],
    ],
  },
  {
    title: 'In a quiz',
    on: ['play.html'],
    keys: [
      ['1 to 8', 'Pick an answer'],
      ['Enter', 'Lock in the answer, or go to the next question'],
      ['Mod + Enter', 'Lock in an answer of several lines'],
      ['F', 'Flag the question, or take the flag off'],
    ],
  },
  {
    title: 'In a terminal lab',
    on: ['terminal.html', 'speedrun.html', 'lab-builder.html'],
    keys: [
      ['Tab', 'Complete a command or file name'],
      ['Esc then Tab', 'Leave the terminal'],
      ['↑ or ↓', 'Earlier and later commands'],
      ['Ctrl + C', 'Drop the line you are typing'],
      ['Ctrl + L', 'Clear the screen'],
    ],
  },
  { title: 'In a lesson', on: ['lesson'], keys: [['Mod + Enter', 'Run the example you are editing']] },
  {
    title: 'In the SQL console',
    on: ['sql.html'],
    keys: [
      ['Mod + Enter', 'Run the query'],
      ['Mod + Shift + Enter', 'Check your answer'],
    ],
  },
  {
    title: 'In the deck builder',
    on: ['builder.html'],
    keys: [
      ['Mod + Z', 'Undo'],
      ['Mod + Shift + Z', 'Redo'],
    ],
  },
  {
    title: 'In a chart',
    on: ['data.html', 'stats.html'],
    keys: [
      ['← or →', 'Go through the values'],
      ['Home or End', 'First and last value'],
      ['Enter', 'Filter by the value, on the data dashboard'],
      ['Esc', 'Let go of the value'],
    ],
  },
];

const JOIN = /( (?:then|to|or|\+) )/;

/** "Mod + Enter" as <kbd> elements with the words between them. */
function keyNames(keys) {
  const mod = /Mac|iPhone|iPad/.test(navigator.platform) ? '⌘' : 'Ctrl';
  return keys.split(JOIN).map((part) => (JOIN.test(part) ? part : h('kbd', {}, part === 'Mod' ? mod : part)));
}

export function openShortcuts(store) {
  const page = document.querySelector('main[data-page]') ? 'lesson' : window.location.pathname.split('/').pop();
  const isHere = (group) => group.on?.includes(page) ?? false;
  const toggle = h('input', {
    type: 'checkbox',
    checked: loadSettings(store).keys,
    onchange: () => {
      try {
        saveSettings(store, { keys: toggle.checked });
      } catch (err) {
        toastError(err);
      }
    },
  });
  const dialog = openDialog(
    'Keyboard shortcuts',
    h(
      'div',
      { class: 'shortcuts' },
      h('p', { class: 'muted' }, 'Letters, digits and signs work when you are not typing in a field.'),
      [...GROUPS]
        .sort((a, b) => isHere(b) - isHere(a))
        .map((group) => [
          h('h3', {}, group.title, isHere(group) ? h('span', { class: 'muted' }, ' (this page)') : null),
          h(
            'dl',
            {},
            group.keys.map(([keys, what]) => h('div', {}, h('dt', {}, keyNames(keys)), h('dd', {}, what))),
          ),
        ]),
      h('label', { class: 'shortcuts__switch' }, toggle, h('span', {}, 'Use single keys as shortcuts (turn this off if you use speech input)')),
    ),
  );
  dialog.addEventListener('close', () => countAction(store, 'shortcuts-opened'));
  dialog.focus();
}

const isTyping = (el) => el instanceof Element && el.closest('input:not([type="radio"], [type="checkbox"]), textarea, select, [contenteditable]') !== null;

/** Whether a page may act on this key press: single characters can be turned off, and a dialog comes first. */
export const allowsKey = (store, event) => !isDialogOpen() && (event.key.length > 1 || loadSettings(store).keys);

/** The keys of every page, and the footer buttons that open the same two dialogs. */
export function setUpShortcuts(store) {
  document
    .querySelector('.footer-nav')
    ?.append(
      h('button', { type: 'button', onclick: () => openThemes(store) }, 'Color theme'),
      h('button', { type: 'button', onclick: () => openShortcuts(store) }, 'Keyboard shortcuts'),
    );
  let goUntil = 0;
  document.addEventListener('keydown', (event) => {
    if (event.defaultPrevented || event.repeat || event.isComposing || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key.length > 1 || isTyping(event.target) || !allowsKey(store, event)) return;
    const key = event.key.toLowerCase();
    const isGoing = event.timeStamp < goUntil;
    goUntil = 0;
    if (isGoing && Object.hasOwn(GO, key)) {
      window.location.assign(new URL(GO[key], siteRoot()));
    } else if (key === '?') openShortcuts(store);
    else if (key === 't') openThemes(store);
    else if (key === 'g') goUntil = event.timeStamp + GO_MS;
    else if (key === '/') {
      const search = [...document.querySelectorAll(SEARCH)].find((el) => el.getClientRects().length);
      if (!search) return;
      search.focus();
    } else return;
    event.preventDefault();
  });
}
