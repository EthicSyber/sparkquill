/**
 * Shared deck page (shared.html): look at a deck someone sent, then save it.
 *   shared.html#deck=<token>     → the deck is in the link
 *   shared.html#from=<address>   → the deck is a public file or Gist on GitHub, fetched after a click
 * Nothing is saved or fetched before the visitor presses a button.
 */
import { boot } from '../ui/shell.js';
import { countAction } from '../ui/actions.js';
import { $, h, mount, richText } from '../ui/dom.js';
import { report, showFault, toast, toastError } from '../ui/fault.js';
import { tagItems } from '../ui/tags.js';
import { loadCustomDecks, saveCustomDeck } from '../core/decks.js';
import { ShareError } from '../core/errors.js';
import { copyDeck, fetchDeck, readShare, resolveAddress, unpackDeck } from '../core/share.js';
import { Keys } from '../core/storage.js';

const TYPES = {
  'multiple-choice': 'multiple choice',
  'true-false': 'true or false',
  'multi-select': 'select all that apply',
  command: 'typed answer',
  ordering: 'put in order',
  matching: 'match pairs',
};

const playUrl = (id) => `play.html?deck=${encodeURIComponent(`custom:${id}`)}`;

boot(async ({ store }) => {
  const box = $('#shared-deck');
  const input = $('#shared-input');
  const problem = $('#shared-problem');
  let turn = 0; // a newer request wins over one that is still loading

  function save(deck, { play = false } = {}) {
    try {
      saveCustomDeck(store, deck);
    } catch (err) {
      toastError(err);
      return;
    }
    countAction(store, 'deck-received');
    if (play) {
      window.location.href = playUrl(deck.id);
      return;
    }
    toast(`Saved "${deck.title}" to this browser.`, 'success');
    show(deck, { focus: true });
  }

  /** What can be done with the deck: it is new here, already saved, or its id belongs to another deck. */
  function choices(deck) {
    const taken = Object.keys(store.get(Keys.customDecks, {}) || {});
    const mine = loadCustomDecks(store)[deck.id];
    if (mine && JSON.stringify(mine) === JSON.stringify(deck)) {
      return [
        h('p', { class: 'ok' }, '✓ This deck is saved in your browser.'),
        h(
          'div',
          { class: 'actions' },
          h('a', { class: 'btn btn--primary', href: playUrl(deck.id) }, 'Start'),
          h('a', { class: 'btn', href: `builder.html?deck=${encodeURIComponent(deck.id)}` }, 'Edit'),
          h('a', { class: 'btn btn--ghost', href: 'quizzes.html#custom-title' }, 'Your decks'),
        ),
      ];
    }
    const button = (label, kind, act) => h('button', { type: 'button', class: `btn ${kind}`, onclick: act }, label);
    if (!taken.includes(deck.id)) {
      return h(
        'div',
        { class: 'actions' },
        button('Save', 'btn--primary', () => save(deck)),
        button('Save & start', '', () => save(deck, { play: true })),
      );
    }
    const replace = () => {
      // eslint-disable-next-line no-alert
      if (window.confirm(`Replace your deck "${mine?.title ?? deck.id}" with this one? Your version is lost.`)) save(deck);
    };
    return [
      h('p', {}, `You already have a different deck with the id "${deck.id}"${mine ? `: "${mine.title}"` : ''}.`),
      h(
        'div',
        { class: 'actions' },
        button('Save as a copy', 'btn--primary', () => save(copyDeck(deck, taken))),
        h('button', { type: 'button', class: 'btn btn--danger', onclick: replace }, 'Replace mine'),
      ),
    ];
  }

  function show(deck, { focus = false } = {}) {
    const kinds = Object.entries(TYPES)
      .map(([type, label]) => [deck.questions.filter((q) => q.type === type).length, label])
      .filter(([n]) => n);
    const title = h('h2', { class: 'section-title', tabindex: '-1' }, deck.title);
    mount(
      box,
      h(
        'section',
        { class: 'panel shared-deck' },
        title,
        deck.description ? h('p', {}, deck.description) : null,
        deck.tags?.length ? h('ul', { class: 'tags', 'aria-label': 'Tags' }, tagItems(deck.tags)) : null,
        h(
          'p',
          { class: 'muted' },
          `${deck.questions.length} question${deck.questions.length === 1 ? '' : 's'}: ${kinds.map(([n, label]) => `${n} ${label}`).join(', ')}.`,
        ),
        h(
          'details',
          {},
          h('summary', {}, 'See the questions (without answers)'),
          h(
            'ol',
            { class: 'shared-deck__questions' },
            deck.questions.map((q) => h('li', {}, richText(q.prompt))),
          ),
        ),
        h('p', { class: 'muted' }, 'Whoever made this deck wrote its questions and answers. Nobody checked them, so look something up when it seems wrong.'),
        choices(deck),
      ),
    );
    if (focus) title.focus();
  }

  /** Show the deck that `load` brings, or what went wrong. */
  async function open(load) {
    turn += 1;
    const mine = turn;
    mount(box, h('p', { class: 'loading' }, 'Unpacking the deck…'));
    try {
      const deck = await load();
      if (mine === turn) show(deck, { focus: true });
    } catch (err) {
      if (mine === turn) showFault(err, { container: box, title: 'This deck did not open', home: false });
    }
  }

  /** A link that points to GitHub: say where it goes, and wait for a click. */
  function ask({ address }) {
    turn += 1;
    let place;
    try {
      place = resolveAddress(address);
    } catch (err) {
      showFault(err, { container: box, title: 'This deck did not open', home: false });
      return;
    }
    mount(
      box,
      h(
        'section',
        { class: 'panel shared-deck' },
        h('h2', { class: 'section-title' }, 'This deck is on GitHub'),
        h('p', {}, h('code', { class: 'shared-deck__address' }, place.address)),
        h('p', { class: 'muted' }, 'Your browser gets it straight from GitHub, which sees your IP address as it does when you visit a page there.'),
        h(
          'div',
          { class: 'actions' },
          h('button', { type: 'button', class: 'btn btn--primary', onclick: () => open(() => fetchDeck(place.address)) }, 'Get the deck'),
        ),
      ),
    );
  }

  function fromAddressBar() {
    try {
      const share = readShare(window.location.hash);
      if (share?.token !== undefined) return open(() => unpackDeck(share.token));
      if (share) ask(share);
    } catch (err) {
      showFault(err, { container: box, title: 'This deck did not open', home: false });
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
      if (share.token === undefined) resolveAddress(share.address);
      await open(() => (share.token === undefined ? fetchDeck(share.address) : unpackDeck(share.token)));
    } catch (err) {
      problem.textContent = report(err).userMessage;
    }
  });
  window.addEventListener('hashchange', fromAddressBar);
  await fromAddressBar();
});
