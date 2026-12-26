/** The Share dialog: a link that holds the whole deck or lab, or a short one to its file on GitHub. */
import { deckToJson } from '../core/decks.js';
import { ShareError } from '../core/errors.js';
import { labToJson } from '../core/labstore.js';
import { LONG_LINK, PAGE, addressLink, shareLink } from '../core/share.js';
import { countAction } from './actions.js';
import { openDialog } from './dialog.js';
import { download, h, mount } from './dom.js';
import { report, toastError } from './fault.js';
import { field } from './form.js';

const TO_JSON = { deck: deckToJson, lab: labToJson };

/** A link to copy, or to hand to the share menu of a phone. */
function linkBox(store, title, link) {
  const input = h('input', { type: 'text', class: 'mono', readonly: true, value: link, spellcheck: 'false', onfocus: () => input.select() });
  const status = h('span', { class: 'muted', role: 'status' });
  const done = () => countAction(store, 'deck-shared');
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(link);
      status.textContent = '✓ Copied';
      await done();
    } catch {
      input.focus();
      input.select();
      status.textContent = 'Press Ctrl+C or ⌘C to copy it.';
    }
  };
  const send = async () => {
    try {
      await navigator.share({ title, url: link });
      await done();
    } catch (err) {
      if (err?.name !== 'AbortError') await copy(); // the menu can refuse a long link
    }
  };
  return [
    field('Link', input),
    h(
      'div',
      { class: 'actions' },
      h('button', { type: 'button', class: 'btn btn--primary', onclick: copy }, 'Copy link'),
      navigator.share ? h('button', { type: 'button', class: 'btn', onclick: send }, 'Send…') : null,
      status,
    ),
  ];
}

/**
 * @param {'deck' | 'lab'} kind
 * @param {object} item  A valid deck or lab.
 */
export async function openShareDialog(store, kind, item) {
  const page = new URL(PAGE, document.baseURI).href;
  let link = null;
  let tooBig = null;
  try {
    link = await shareLink(kind, item, page);
  } catch (err) {
    if (!(err instanceof ShareError)) {
      toastError(err);
      return;
    }
    tooBig = err;
  }

  const address = h('input', {
    type: 'text',
    class: 'mono',
    inputmode: 'url',
    spellcheck: 'false',
    autocomplete: 'off',
    placeholder: 'https://gist.github.com/…',
  });
  const short = h('div', { class: 'share-short', 'aria-live': 'polite' });
  const makeShort = (event) => {
    event.preventDefault();
    try {
      mount(short, linkBox(store, item.title, addressLink(address.value, page)));
    } catch (err) {
      const e = report(err);
      mount(short, h('p', { class: 'field__hint', role: 'alert' }, e.userMessage));
    }
  };

  openDialog(
    `Share "${item.title}"`,
    tooBig
      ? h('p', {}, tooBig.message)
      : [
          h(
            'p',
            {},
            `Whoever opens this link can look at the ${kind} and save a copy. The whole ${kind} is in the link, answers included, so nothing is uploaded.`,
          ),
          linkBox(store, item.title, link),
          h('p', { class: 'muted' }, `Later changes to your ${kind} don't reach a link you already sent.`),
          link.length > LONG_LINK
            ? h(
                'p',
                { class: 'muted' },
                `This link has ${link.length} characters, and some apps cut long ones short. If that happens, use GitHub or send the file.`,
              )
            : null,
        ],
    h(
      'details',
      { class: 'share-github', open: Boolean(tooBig) },
      h('summary', {}, 'A short link, with GitHub'),
      h(
        'ol',
        {},
        h(
          'li',
          {},
          h(
            'button',
            { type: 'button', class: 'btn btn--ghost btn--small', onclick: () => download(`${item.id}.json`, TO_JSON[kind](item)) },
            `Download the ${kind} file`,
          ),
        ),
        h(
          'li',
          {},
          'Put it in a public repository, or make a ',
          h('a', { href: 'https://gist.github.com/', rel: 'noopener', target: '_blank' }, 'Gist'),
          ' of it.',
        ),
        h('li', {}, 'Paste the address of the file or Gist here.'),
      ),
      h('p', {}, h('a', { href: 'docs/sharing.html#a-short-link-with-a-gist' }, 'How to make a Gist, step by step')),
      h('form', { onsubmit: makeShort }, field('Address on GitHub', address), h('button', { type: 'submit', class: 'btn' }, 'Make the link')),
      short,
    ),
  );
}
