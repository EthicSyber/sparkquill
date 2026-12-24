/**
 * The page's side of the offline copy (sw.js). The service worker is registered only when someone asks for the
 * copy, or opens the installed app for the first time.
 *
 * Messages to it: { type: 'save', choice }, { type: 'remove' }, { type: 'status' }, { type: 'check', version }.
 * It answers every open page with { type: 'offline-status', want, saved, progress, problem, checked }.
 */
import { OfflineError, wrapError } from '../core/errors.js';
import { siteRoot } from './actions.js';

/** Service workers are missing in old browsers, some private windows, and on http addresses other than localhost. */
export const canSaveOffline = () => 'serviceWorker' in navigator && 'caches' in window;

export const isInstalledApp = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;

const cacheName = () => `sparkquill-offline:${new URL(siteRoot()).pathname}`; // as in sw.js

async function send(message) {
  const registration = await navigator.serviceWorker.getRegistration(siteRoot());
  registration?.active?.postMessage(message);
  return Boolean(registration?.active);
}

/** Ask for the state. False when there is no offline copy, so no answer will come. */
export const askStatus = () => send({ type: 'status' });

/** Download the copy, or bring it up to date. */
export async function saveOffline(choice) {
  try {
    const root = siteRoot();
    await navigator.serviceWorker.register(`${root}sw.js`, { scope: root, updateViaCache: 'none' });
    await navigator.serviceWorker.ready;
    await send({ type: 'save', choice });
  } catch (err) {
    throw wrapError(err, OfflineError, 'This browser did not allow the offline copy.');
  }
  navigator.storage?.persist?.().catch(() => {}); // asks the browser not to clear the copy when space runs low; it may say no
}

export const removeOffline = () => send({ type: 'remove' });

/** Call `listener` with every state the service worker reports. */
export function onOfflineStatus(listener) {
  navigator.serviceWorker.addEventListener('message', ({ data }) => {
    if (data?.type === 'offline-status') listener(data);
  });
  navigator.serviceWorker.startMessages();
}

/** The app that was just installed gets the small copy, unless something was chosen before (also when that was "remove"). */
async function saveForApp() {
  if (!(await caches.has(cacheName()))) await saveOffline('core');
}

/** On every page: keep the copy up to date, and make the first one for the installed app. */
export async function setUpOffline(version) {
  if (!canSaveOffline()) return;
  try {
    window.addEventListener('appinstalled', () => saveForApp().catch(() => {}));
    if (navigator.serviceWorker.controller) navigator.serviceWorker.controller.postMessage({ type: 'check', version });
    else if (isInstalledApp()) await saveForApp();
  } catch {
    // The page works without it, and offline.html says what is wrong.
  }
}

/**
 * The attributes of the frame that runs lesson examples. A frame with a sandbox attribute never asks the service
 * worker, so with an offline copy it opens the address only sw.js answers, which sandboxes the page by itself.
 */
export const runnerFrame = (root) =>
  canSaveOffline() && navigator.serviceWorker.controller
    ? { src: `${root}offline-runner` }
    : { src: `${root}runner.html`, sandbox: 'allow-scripts allow-modals allow-forms' };
