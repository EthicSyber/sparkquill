/**
 * The offline copy, as the page sees it: the choices, what offline.json says about their size, and the words for
 * each state. No DOM. The copy itself is made by sw.js.
 */
import { OfflineError } from './errors.js';
import { isPlainObject } from './schema.js';
import { SITE_NAME } from './site.js';

export const OFFLINE_FORMAT = 'sparkquill.offline/1';

export const CHOICES = Object.freeze([
  { id: 'core', name: 'Quizzes, labs and tools', text: 'Every deck, lab and speed run, the SQL console, the data dashboard and the builders.' },
  { id: 'all', name: 'Everything', text: 'All of that and the whole Academy: every lesson, reference page and study guide, with search.' },
]);

/** What went wrong with the last download, by the code sw.js gives it. */
const PROBLEMS = {
  network: 'The connection dropped or the site did not answer. What was downloaded is kept, so the next try goes on from there.',
  changed: 'The site is being updated right now. Try again in ten minutes.',
  full: 'There is not enough free space for this browser. Free some, or choose the smaller download.',
  storage: 'This browser refused to save the files. A private window can cause that.',
};

export const problemText = (code) => (Object.hasOwn(PROBLEMS, code) ? PROBLEMS[code] : PROBLEMS.storage);

/** "850 KB", "2.1 MB", "62 MB" */
export function sizeText(bytes) {
  if (bytes < 1e6) return `${Math.max(1, Math.round(bytes / 1000))} KB`;
  const mb = bytes / 1e6;
  return `${mb < 10 ? mb.toFixed(1) : Math.round(mb)} MB`;
}

/** The sizes in offline.json: { core: { bytes, download }, all: { … } }. */
export function readSizes(list) {
  const isSize = (n) => Number.isFinite(n) && n >= 0;
  const isFine =
    isPlainObject(list) && list.format === OFFLINE_FORMAT && CHOICES.every(({ id }) => isSize(list.sizes?.[id]?.bytes) && isSize(list.sizes[id].download));
  if (!isFine) throw new OfflineError('The list of files for offline use is damaged.');
  return list.sizes;
}

/** One line about the state sw.js reports. */
export function stateText({ want, saved, progress, problem }) {
  const name = (id) => CHOICES.find((c) => c.id === id)?.name ?? id;
  if (progress) return saved ? 'Updating the offline copy…' : 'Saving…';
  if (problem) return problemText(problem);
  if (saved) return `Ready to use offline: ${name(saved.choice)}, version ${saved.version}, ${sizeText(saved.bytes)} on this device.`;
  return want ? 'Starting…' : `Nothing is saved yet. ${SITE_NAME} needs a connection.`;
}

/** Percent downloaded, 0 to 100. */
export const percentOf = ({ done, total }) => (total > 0 ? Math.min(100, Math.floor((done / total) * 100)) : 0);
