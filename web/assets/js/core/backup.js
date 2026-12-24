/**
 * One file for everything this browser keeps: the XP profile, the Academy (done
 * marks and notes) and the rest of the study data (core/saved.js). No DOM.
 *
 *   { schema: "sparkquill.backup/1", exportedAt, profile, academy: { done, notes }, saved: { … } }
 *
 * `saved` came in 1.24.11. Older files and the ones `sparkquill profile --export`
 * writes don't have it (nor notes, in the terminal's), and restore all the same.
 * `sparkquill profile --import` reads only the profile. An import never replaces
 * what you have: everything is merged, so loading a backup twice changes nothing.
 */
import { ImportExportError, LessonValidationError } from './errors.js';
import { isPlainObject } from './schema.js';
import { EXPORT_SCHEMA, checkImport, mergeAcademy, normaliseAcademy } from './academy.js';
import { PROFILE_VERSION, mergeProfiles, normaliseProfile } from './gamify.js';
import { checkSaved, mergeSaved, readSaved } from './saved.js';
import { Keys, loadAcademy, loadProfile } from './storage.js';

export const BACKUP_SCHEMA = 'sparkquill.backup/1';

/** A full browser store is about 10 MB, and more once it is laid out as a file. */
export const MAX_BACKUP_BYTES = 40 * 1024 * 1024;

/** The backup file for everything in the store. */
export function exportBackup(store, exportedAt = new Date().toISOString()) {
  const { done, notes } = loadAcademy(store);
  return { schema: BACKUP_SCHEMA, exportedAt, profile: loadProfile(store), academy: { done, notes }, saved: readSaved(store) };
}

/**
 * Check a backup file. Returns { profile, academy, saved, dropped }, or throws ImportExportError
 * listing every problem (an Academy notes file is pointed to the Academy page).
 * Single damaged entries in `saved` don't refuse the file: `dropped` counts them.
 */
export function checkBackup(raw) {
  if (!isPlainObject(raw))
    throw new ImportExportError('This is not a SparkQuill backup.', { details: { issues: [{ path: 'file', message: 'must be a JSON object' }] } });
  if (raw.schema === EXPORT_SCHEMA) {
    throw new ImportExportError('This is an Academy notes file, not a backup.', { hint: 'Import it on the Academy page, under Your notes.' });
  }
  const issues = [];
  if (raw.schema !== BACKUP_SCHEMA) issues.push({ path: 'schema', message: `must be "${BACKUP_SCHEMA}"` });
  for (const k of Object.keys(raw)) {
    if (!['schema', 'exportedAt', 'profile', 'academy', 'saved'].includes(k)) issues.push({ path: k, message: 'is not allowed' });
  }
  if (!isPlainObject(raw.profile) || raw.profile.version !== PROFILE_VERSION)
    issues.push({ path: 'profile', message: `must be a profile object with "version": ${PROFILE_VERSION}` });
  let academy = null;
  if (!isPlainObject(raw.academy)) issues.push({ path: 'academy', message: 'must be an object with done and notes' });
  else {
    try {
      academy = checkImport({ schema: EXPORT_SCHEMA, done: raw.academy.done, notes: raw.academy.notes });
    } catch (err) {
      if (!(err instanceof LessonValidationError)) throw err;
      for (const i of err.issues) issues.push({ path: `academy.${i.path}`, message: i.message });
    }
  }
  const { saved, dropped, issues: savedIssues } = checkSaved(raw.saved);
  issues.push(...savedIssues);
  if (issues.length) {
    const shown = issues
      .slice(0, 5)
      .map((i) => `${i.path}: ${i.message}`)
      .join('; ');
    throw new ImportExportError(`The backup was refused. ${shown}${issues.length > 5 ? ` (+${issues.length - 5} more)` : ''}`, { details: { issues } });
  }
  return { profile: normaliseProfile(raw.profile), academy, saved, dropped };
}

/**
 * Merge a checked backup into the store: all of it, or nothing when the browser is full.
 * Returns { xpGained, notesAdded, notesUpdated, lessonsDone, added, kept }; `added` and `kept`
 * count the entries of each part of `saved` (see mergeSaved).
 */
export function restoreBackup(store, backup) {
  const before = loadProfile(store);
  const profile = mergeProfiles(before, backup.profile);
  const merged = mergeAcademy(loadAcademy(store), backup.academy);
  const { values, added, kept } = mergeSaved(store, backup.saved);
  store.setAll({ [Keys.profile]: profile, [Keys.academy]: normaliseAcademy(merged.state), ...values });
  return { xpGained: profile.xp - before.xp, notesAdded: merged.added, notesUpdated: merged.updated, lessonsDone: merged.done, added, kept };
}
