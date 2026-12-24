/** Things that count once for an achievement (ACTIONS in sparkquill.achievements) and can happen on any page. */
import { recordAction } from '../core/storage.js';
import { toastError } from './fault.js';

/** The address of the home page: Academy pages are two folders down. */
export const siteRoot = () => new URL(document.querySelector('.site-header .brand')?.getAttribute('href') ?? './', document.baseURI).href;

/** Remember an action. The first time, say which achievement it unlocked. */
export async function countAction(store, id) {
  try {
    if (!recordAction(store, id)) return;
    const { toastUnlocked } = await import('./achievements.js'); // most visits never need it
    await toastUnlocked(store, { base: siteRoot() });
  } catch (err) {
    toastError(err);
  }
}
