/**
 * Shared page (shared.html): look at a deck or lab someone sent, then save it.
 *   shared.html#deck=<token>     → the deck is in the link
 *   shared.html#lab=<token>      → the lab is in the link
 *   shared.html#from=<address>   → a public file or Gist on GitHub, fetched after a click
 * Nothing is saved or fetched before the visitor presses a button.
 */
import { boot } from '../ui/shell.js';
import { countAction } from '../ui/actions.js';
import '../core/math/kit.js';
import { $, DIFFICULTY_LABEL, h, mount, richText } from '../ui/dom.js';
import { report, showFault, toast, toastError } from '../ui/fault.js';
import { PLATFORM_LABEL, SHELL_LABEL, clock } from '../ui/labgrid.js';
import { tagItems } from '../ui/tags.js';
import { loadCustomDecks, saveCustomDeck } from '../core/decks.js';
import { ShareError } from '../core/errors.js';
import { CUSTOM, loadCustomLabs, saveCustomLab } from '../core/labstore.js';
import { copyItem, fetchShared, readShare, resolveAddress, unpack } from '../core/share.js';
import { Keys } from '../core/storage.js';

const TYPES = {
  'multiple-choice': 'multiple choice',
  'true-false': 'true or false',
  'multi-select': 'select all that apply',
  command: 'typed answer',
  ordering: 'put in order',
  matching: 'match pairs',
};

const FAULT = 'This link did not open';
const count = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

/** What to call each kind, where it is kept, and what to show of it before it is saved. */
const KINDS = {
  deck: {
    key: Keys.customDecks,
    load: loadCustomDecks,
    save: saveCustomDeck,
    play: (id) => `play.html?deck=${encodeURIComponent(`custom:${id}`)}`,
    edit: (id) => `builder.html?deck=${encodeURIComponent(id)}`,
    list: ['quizzes.html#custom-title', 'Your decks'],
    note: 'Whoever made this deck wrote its questions and answers. Nobody checked them, so look something up when it seems wrong.',
    preview(deck) {
      const types = Object.entries(TYPES)
        .map(([type, label]) => [deck.questions.filter((q) => q.type === type).length, label])
        .filter(([n]) => n);
      return [
        h('p', { class: 'muted' }, `${count(deck.questions.length, 'question')}: ${types.map(([n, label]) => `${n} ${label}`).join(', ')}.`),
        details(
          'See the questions (without answers)',
          deck.questions.map((q) => richText(q.prompt)),
        ),
      ];
    },
  },
  lab: {
    key: Keys.customLabs,
    load: loadCustomLabs,
    save: saveCustomLab,
    play: (id) => `terminal.html?lab=${encodeURIComponent(CUSTOM + id)}`,
    edit: (id) => `lab-builder.html?lab=${encodeURIComponent(id)}`,
    list: ['terminal.html#your-labs', 'Your labs'],
    note: 'The terminal in a lab is simulated: its commands run nothing on your computer. Nobody checked this lab, so look a command up before you type it into a real terminal.',
    preview(lab) {
      const facts = [
        PLATFORM_LABEL[lab.platform],
        SHELL_LABEL[lab.shell],
        lab.difficulty ? DIFFICULTY_LABEL[lab.difficulty] : null,
        count(lab.objectives.length, 'task'),
        lab.timeLimit ? `${clock(lab.timeLimit)} on the clock` : 'no clock',
      ];
      return [
        h('p', { class: 'muted' }, `Lab: ${facts.filter(Boolean).join(', ')}.`),
        h('details', {}, h('summary', {}, 'Read the briefing'), richText(lab.briefing, 'rich lesson__body')),
        details(
          'See the tasks (without answers)',
          lab.objectives.map((o) => o.task),
        ),
      ];
    },
  },
};

function details(summary, rows) {
  return h(
    'details',
    {},
    h('summary', {}, summary),
    h(
      'ol',
      { class: 'shared-item__list' },
      rows.map((row) => h('li', {}, row)),
    ),
  );
}

const unpackShared = async ({ kind, token }) => ({ kind, item: await unpack(kind, token) });

boot(async ({ store }) => {
  const box = $('#shared-item');
  const input = $('#shared-input');
  const problem = $('#shared-problem');
  let turn = 0; // a newer request wins over one that is still loading

  function save(kind, item, { play = false } = {}) {
    try {
      KINDS[kind].save(store, item);
    } catch (err) {
      toastError(err);
      return;
    }
    countAction(store, 'deck-received');
    if (play) {
      window.location.href = KINDS[kind].play(item.id);
      return;
    }
    toast(`Saved "${item.title}" to this browser.`, 'success');
    show({ kind, item }, { focus: true });
  }

  /** What can be done with it: it is new here, already saved, or its id belongs to another one. */
  function choices(kind, item) {
    const { key, load, play, edit, list } = KINDS[kind];
    const taken = Object.keys(store.get(key, {}) || {});
    const mine = load(store)[item.id];
    if (mine && JSON.stringify(mine) === JSON.stringify(item)) {
      return [
        h('p', { class: 'ok' }, `✓ This ${kind} is saved in your browser.`),
        h(
          'div',
          { class: 'actions' },
          h('a', { class: 'btn btn--primary', href: play(item.id) }, 'Start'),
          h('a', { class: 'btn', href: edit(item.id) }, 'Edit'),
          h('a', { class: 'btn btn--ghost', href: list[0] }, list[1]),
        ),
      ];
    }
    const button = (label, look, act) => h('button', { type: 'button', class: `btn ${look}`, onclick: act }, label);
    if (!taken.includes(item.id)) {
      return h(
        'div',
        { class: 'actions' },
        button('Save', 'btn--primary', () => save(kind, item)),
        button('Save & start', '', () => save(kind, item, { play: true })),
      );
    }
    const replace = () => {
      // eslint-disable-next-line no-alert
      if (window.confirm(`Replace your ${kind} "${mine?.title ?? item.id}" with this one? Your version is lost.`)) save(kind, item);
    };
    return [
      h('p', {}, `You already have a different ${kind} with the id "${item.id}"${mine ? `: "${mine.title}"` : ''}.`),
      h(
        'div',
        { class: 'actions' },
        button('Save as a copy', 'btn--primary', () => save(kind, copyItem(kind, item, taken))),
        button('Replace mine', 'btn--danger', replace),
      ),
    ];
  }

  function show({ kind, item }, { focus = false } = {}) {
    const title = h('h2', { class: 'section-title', tabindex: '-1' }, item.title);
    mount(
      box,
      h(
        'section',
        { class: 'panel shared-item' },
        title,
        item.description ? h('p', {}, item.description) : null,
        item.tags?.length ? h('ul', { class: 'tags', 'aria-label': 'Tags' }, tagItems(item.tags)) : null,
        KINDS[kind].preview(item),
        h('p', { class: 'muted' }, KINDS[kind].note),
        choices(kind, item),
      ),
    );
    if (focus) title.focus();
  }

  /** Show the deck or lab that `load` brings, or what went wrong. */
  async function open(load) {
    turn += 1;
    const mine = turn;
    mount(box, h('p', { class: 'loading' }, 'Unpacking…'));
    try {
      const shared = await load();
      if (mine === turn) show(shared, { focus: true });
    } catch (err) {
      if (mine === turn) showFault(err, { container: box, title: FAULT, home: false });
    }
  }

  /** A link that points to GitHub: say where it goes, and wait for a click. */
  function ask({ address }) {
    turn += 1;
    let place;
    try {
      place = resolveAddress(address);
    } catch (err) {
      showFault(err, { container: box, title: FAULT, home: false });
      return;
    }
    mount(
      box,
      h(
        'section',
        { class: 'panel shared-item' },
        h('h2', { class: 'section-title' }, 'This one is on GitHub'),
        h('p', {}, h('code', { class: 'shared-item__address' }, place.address)),
        h('p', { class: 'muted' }, 'Your browser gets it straight from GitHub, which sees your IP address as it does when you visit a page there.'),
        h(
          'div',
          { class: 'actions' },
          h('button', { type: 'button', class: 'btn btn--primary', onclick: () => open(() => fetchShared(place.address)) }, 'Get it from GitHub'),
        ),
      ),
    );
  }

  function fromAddressBar() {
    try {
      const share = readShare(window.location.hash);
      if (share?.kind) return open(() => unpackShared(share));
      if (share) ask(share);
    } catch (err) {
      showFault(err, { container: box, title: FAULT, home: false });
    }
    return undefined;
  }

  $('#shared-form').addEventListener('submit', async (event) => {
    event.preventDefault();
    problem.textContent = '';
    try {
      const text = input.value;
      if (!text.trim()) throw new ShareError('Paste a link or an address first.');
      const share = readShare(text) ?? { address: text };
      // Someone who pasted the address and pressed Open has asked for it.
      if (!share.kind) resolveAddress(share.address);
      await open(() => (share.kind ? unpackShared(share) : fetchShared(share.address)));
    } catch (err) {
      problem.textContent = report(err).userMessage;
    }
  });
  window.addEventListener('hashchange', fromAddressBar);
  await fromAddressBar();
});
