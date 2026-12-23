/**
 * One file for everything you have earned and written: the XP profile and the
 * Academy (done marks and notes). Pure functions, no DOM.
 *
 *   { schema: "sparkquill.backup/1", exportedAt, profile, academy: { done, notes } }
 *
 * `sparkquill profile --export` writes the same format from the terminal
 * (with an empty Academy, which only the browser keeps), and
 * `sparkquill profile --import` reads its profile. An import never replaces
 * what you have: profiles are merged (mergeProfiles) and so are notes
 * (mergeAcademy), so loading a backup twice changes nothing.
 */
import { ImportExportError, LessonValidationError } from './errors.js';
import { isPlainObject } from './schema.js';
import { EXPORT_SCHEMA, checkImport, mergeAcademy, normaliseAcademy } from './academy.js';
import { PROFILE_VERSION, mergeProfiles, normaliseProfile } from './gamify.js';

export const BACKUP_SCHEMA = 'sparkquill.backup/1';

/** The backup file for a profile and an Academy state. */
export function exportBackup(profile, academy, exportedAt = new Date().toISOString()) {
  const a = normaliseAcademy(academy);
  return { schema: BACKUP_SCHEMA, exportedAt, profile: normaliseProfile(profile), academy: { done: a.done, notes: a.notes } };
}

/**
 * Check a backup file. Returns { profile, academy }, or throws ImportExportError
 * listing every problem (an Academy notes file is pointed to the Academy page).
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
    if (!['schema', 'exportedAt', 'profile', 'academy'].includes(k)) issues.push({ path: k, message: 'is not allowed' });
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
  if (issues.length) {
    const shown = issues
      .slice(0, 5)
      .map((i) => `${i.path}: ${i.message}`)
      .join('; ');
    throw new ImportExportError(`The backup was refused. ${shown}${issues.length > 5 ? ` (+${issues.length - 5} more)` : ''}`, { details: { issues } });
  }
  return { profile: normaliseProfile(raw.profile), academy };
}

/**
 * Merge a checked backup into what is stored now. Returns
 * { profile, academy, xpGained, notesAdded, notesUpdated, lessonsDone }.
 */
export function mergeBackup(currentProfile, currentAcademy, backup) {
  const before = normaliseProfile(currentProfile);
  const profile = mergeProfiles(before, backup.profile);
  const merged = mergeAcademy(normaliseAcademy(currentAcademy), backup.academy);
  return { profile, academy: merged.state, xpGained: profile.xp - before.xp, notesAdded: merged.added, notesUpdated: merged.updated, lessonsDone: merged.done };
}
