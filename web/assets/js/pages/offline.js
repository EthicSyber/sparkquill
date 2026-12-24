/** Install and offline (offline.html): save the site in this browser, see what is saved, and install it as an app. */
import { fetchJson } from '../core/decks.js';
import { SITE_NAME } from '../core/site.js';
import { CHOICES, percentOf, readSizes, sizeText, stateText } from '../core/offline.js';
import { countAction, siteRoot } from '../ui/actions.js';
import { $, h, mount, param } from '../ui/dom.js';
import { toast, toastError } from '../ui/fault.js';
import { askStatus, canSaveOffline, isInstalledApp, onOfflineStatus, removeOffline, saveOffline } from '../ui/offline.js';
import { boot } from '../ui/shell.js';

const ASK_MS = 10_000;
const NOTHING = { want: null, saved: null, progress: null, problem: null };

// Chrome and Edge offer the install button to the page. It can come before the page is ready.
let installPrompt = null;
let showInstall = () => {};
window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  installPrompt = event;
  showInstall();
});

/** sw.js sends people here when a page isn't in the copy and there is no connection. */
function explainMissing() {
  const address = param('page');
  if (address === null) return;
  const url = new URL(address, siteRoot());
  if (!url.href.startsWith(siteRoot())) return;
  mount(
    $('#not-saved'),
    h(
      'div',
      { class: 'callout callout--warning' },
      h('p', { class: 'callout__title' }, 'That page is not saved'),
      h(
        'p',
        {},
        'There is no connection right now, and ',
        h('code', {}, address || 'the home page'),
        ' is not in your offline copy. Choose Everything below when you are online again.',
      ),
      h('p', {}, h('a', { href: url.href }, 'Try the page again')),
    ),
  );
}

function setUpInstall() {
  const box = $('#install-now');
  showInstall = () => {
    if (isInstalledApp()) mount(box, h('p', { class: 'status-ok' }, 'You are using the installed app.'));
    else if (installPrompt) {
      const install = async () => {
        const event = installPrompt;
        installPrompt = null; // it works once
        mount(box);
        try {
          await event.prompt();
        } catch (err) {
          toastError(err);
        }
      };
      mount(box, h('p', {}, h('button', { class: 'btn btn--primary', type: 'button', onclick: install }, `Install ${SITE_NAME}`)));
    } else mount(box);
  };
  window.addEventListener('appinstalled', () => {
    installPrompt = null;
    mount(box, h('p', { class: 'status-ok' }, `Installed. Look for ${SITE_NAME} with your other apps.`));
  });
  showInstall();
}

function setUpCopy(store, sizes) {
  let now = NOTHING;
  let picked = null;
  const radios = CHOICES.map(({ id }) =>
    h('input', { type: 'radio', name: 'choice', value: id, 'aria-describedby': `choice-${id}`, onchange: () => pick(id) }),
  );
  const state = h('p', { class: 'offline__state', role: 'status' });
  const fill = h('span', { class: 'xp-meter__fill' });
  const bar = h('div', { class: 'xp-meter', role: 'progressbar', 'aria-label': 'Download', 'aria-valuemin': '0', 'aria-valuemax': '100' }, fill);
  const percent = h('p', { class: 'muted' });
  const save = h('button', { class: 'btn btn--primary', type: 'button', onclick: start });
  const remove = h('button', { class: 'btn btn--danger', type: 'button', onclick: drop });

  const choice = () => picked ?? now.want ?? 'core';

  function show() {
    const { want, saved, progress, problem } = now;
    const text = stateText(now);
    if (state.textContent !== text) state.textContent = text; // it is read out when it changes
    state.className = `offline__state ${problem ? 'status-warn' : saved && !progress ? 'status-ok' : ''}`;
    for (const radio of radios) radio.checked = radio.value === choice();
    bar.hidden = percent.hidden = !progress;
    if (progress) {
      const n = percentOf(progress);
      fill.style.setProperty('width', `${n}%`);
      bar.setAttribute('aria-valuenow', String(n));
      percent.textContent = `${n}% of ${sizeText(progress.total)}`;
    }
    save.disabled = Boolean(progress) && choice() === want;
    save.textContent = progress
      ? 'Saving…'
      : problem
        ? 'Try again'
        : saved
          ? choice() === saved.choice
            ? 'Check for updates'
            : 'Save this choice'
          : 'Save for offline';
    remove.hidden = !want && !saved;
    remove.textContent = saved ? 'Remove the offline copy' : 'Stop and remove';
  }

  function pick(id) {
    picked = id;
    show();
  }

  async function start() {
    save.disabled = true;
    try {
      await saveOffline(choice());
    } catch (err) {
      toastError(err);
      show();
    }
  }

  async function drop() {
    try {
      picked = null;
      await removeOffline();
      toast('Offline copy removed. Your progress is still here.', 'info');
    } catch (err) {
      toastError(err);
    }
  }

  onOfflineStatus((next) => {
    now = next;
    if (now.saved && !now.progress && !now.problem) countAction(store, 'offline-saved');
    show();
  });

  mount(
    $('#offline-copy'),
    h(
      'fieldset',
      { class: 'offline__choices' },
      h('legend', {}, 'What to save'),
      CHOICES.map(({ id, name, text }, i) =>
        h(
          'label',
          { class: 'offline__choice' },
          radios[i],
          h('strong', {}, name),
          h(
            'span',
            { class: 'muted', id: `choice-${id}` },
            text,
            sizes ? ` About ${sizeText(sizes[id].download)} to download, ${sizeText(sizes[id].bytes)} on your device.` : null,
          ),
        ),
      ),
    ),
    state,
    bar,
    percent,
    h('div', { class: 'actions' }, save, remove),
  );
  show();
}

boot(async ({ store }) => {
  explainMissing();
  setUpInstall();
  if (!canSaveOffline()) {
    mount(
      $('#offline-copy'),
      h('p', { class: 'status-warn' }, 'This browser can’t save the site for offline use. A private window or an old browser can cause that.'),
    );
    return;
  }
  let sizes = null;
  try {
    sizes = readSizes(await fetchJson('offline.json'));
  } catch (err) {
    // Without a connection this page comes from the copy, and there is nothing to download anyway.
    if (!navigator.serviceWorker.controller) toastError(err);
  }
  setUpCopy(store, sizes);
  await askStatus();
  // Also starts a download again that the browser stopped because it took long.
  setInterval(() => askStatus().catch(() => {}), ASK_MS);
});
