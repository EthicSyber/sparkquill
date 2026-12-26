/**
 * SparkQuill exceptions toolkit.
 *
 * Every error SparkQuill raises on purpose is a SparkQuillError (or a subclass).
 * Each carries a stable machine-readable `code`, an optional `hint` the UI can
 * show to the user, optional structured `details`, and the original `cause`.
 *
 * Rules (see CLAUDE.md):
 *  - Throw a specific subclass, never a bare Error, from SparkQuill code.
 *  - Wrap foreign errors (fetch, JSON.parse, localStorage) with `wrapError`
 *    so the original stays available as `cause`.
 *  - Error codes are part of the public contract: add new ones, never rename.
 *
 * This module has no DOM dependencies so it runs in Node tests too.
 */

/** Stable error codes. Add new codes at the end of their group; never rename. */
export const ErrorCode = Object.freeze({
  UNKNOWN: 'SQ_UNKNOWN',
  INVALID_ARGUMENT: 'SQ_INVALID_ARGUMENT',

  DECK_NOT_FOUND: 'SQ_DECK_NOT_FOUND',
  DECK_FETCH_FAILED: 'SQ_DECK_FETCH_FAILED',
  DECK_TIMEOUT: 'SQ_DECK_TIMEOUT',
  DECK_PARSE_FAILED: 'SQ_DECK_PARSE_FAILED',
  DECK_INVALID: 'SQ_DECK_INVALID',
  CATALOG_INVALID: 'SQ_CATALOG_INVALID',

  QUESTION_INVALID: 'SQ_QUESTION_INVALID',

  QUIZ_STATE: 'SQ_QUIZ_STATE',
  QUIZ_EMPTY: 'SQ_QUIZ_EMPTY',
  QUIZ_ANSWER_INVALID: 'SQ_QUIZ_ANSWER_INVALID',

  STORAGE_UNAVAILABLE: 'SQ_STORAGE_UNAVAILABLE',
  STORAGE_QUOTA: 'SQ_STORAGE_QUOTA',
  STORAGE_CORRUPT: 'SQ_STORAGE_CORRUPT',

  IMPORT_FAILED: 'SQ_IMPORT_FAILED',
  IMPORT_TOO_LARGE: 'SQ_IMPORT_TOO_LARGE',
  EXPORT_FAILED: 'SQ_EXPORT_FAILED',

  LEGACY_FORMAT: 'SQ_LEGACY_FORMAT',

  RENDER_FAILED: 'SQ_RENDER_FAILED',

  // Raised by the Python build (sparkquill build). Listed here so both
  // toolkits share one list of codes.
  BUILD_FAILED: 'SQ_BUILD_FAILED',

  LAB_NOT_FOUND: 'SQ_LAB_NOT_FOUND',
  LAB_INVALID: 'SQ_LAB_INVALID',
  LAB_STATE: 'SQ_LAB_STATE',
  LESSON_INVALID: 'SQ_LESSON_INVALID',
  SQL_CONSOLE: 'SQ_SQL_CONSOLE',
  SPEEDRUN: 'SQ_SPEEDRUN',
  SEARCH_INDEX: 'SQ_SEARCH_INDEX',
  DATA_FILE: 'SQ_DATA_FILE',
  EXAM_TOPICS: 'SQ_EXAM_TOPICS',
  ACHIEVEMENTS: 'SQ_ACHIEVEMENTS',
  OFFLINE: 'SQ_OFFLINE',
  SHARE_LINK: 'SQ_SHARE_LINK',
  SHARE_ADDRESS: 'SQ_SHARE_ADDRESS',
  MATH: 'SQ_MATH',
  MATH_SYNTAX: 'SQ_MATH_SYNTAX',
  MATH_DOMAIN: 'SQ_MATH_DOMAIN',
  MATH_SHAPE: 'SQ_MATH_SHAPE',
  MATH_UNSOLVED: 'SQ_MATH_UNSOLVED',
  MATH_LIMIT: 'SQ_MATH_LIMIT',
  MATH_CONVERGENCE: 'SQ_MATH_CONVERGENCE',
  MATH_GRAPH: 'SQ_MATH_GRAPH',
});

/** Base class for every SparkQuill error. */
export class SparkQuillError extends Error {
  /**
   * @param {string} message  Developer-facing description.
   * @param {object} [options]
   * @param {string} [options.code]     One of ErrorCode.
   * @param {string} [options.hint]     Short, user-facing advice.
   * @param {object} [options.details]  Structured, JSON-safe context.
   * @param {unknown} [options.cause]   The underlying error, if any.
   */
  constructor(message, { code = ErrorCode.UNKNOWN, hint = '', details = {}, cause } = {}) {
    super(message, cause === undefined ? undefined : { cause });
    this.name = new.target.name;
    this.code = code;
    this.hint = hint;
    this.details = details;
    this.timestamp = new Date().toISOString();
  }

  /** Text that is safe and useful to show to a person. */
  get userMessage() {
    return this.hint ? `${this.message} ${this.hint}` : this.message;
  }

  toJSON() {
    return {
      name: this.name,
      code: this.code,
      message: this.message,
      hint: this.hint,
      details: this.details,
      timestamp: this.timestamp,
      cause: describeCause(this.cause),
    };
  }
}

/** Bad input to a SparkQuill function (programming error or bad user input). */
export class InvalidArgumentError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.INVALID_ARGUMENT, ...options });
  }
}

/** A deck could not be found, fetched, or parsed. */
export class DeckLoadError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, {
      code: ErrorCode.DECK_FETCH_FAILED,
      hint: 'Check your connection and try again.',
      ...options,
    });
  }
}

/**
 * A deck (or catalog) does not match the SparkQuill schema.
 * `issues` lists every problem found, not only the first.
 */
export class DeckValidationError extends SparkQuillError {
  /** @param {string} message @param {{path:string,message:string}[]} issues */
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.DECK_INVALID,
      hint: 'Fix the listed problems and load the deck again.',
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }

  get userMessage() {
    const shown = this.issues.slice(0, 5).map((i) => `${i.path}: ${i.message}`);
    const more = this.issues.length > 5 ? ` (+${this.issues.length - 5} more)` : '';
    return `${this.message} ${shown.join('; ')}${more}`.trim();
  }
}

/** A single question is malformed (used by the builder for inline feedback). */
export class QuestionValidationError extends SparkQuillError {
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.QUESTION_INVALID,
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }
}

/** The quiz engine was used out of order (e.g. answering twice). */
export class QuizStateError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.QUIZ_STATE, ...options });
  }
}

/** Browser storage is missing, full, or holds data we cannot read. */
export class StorageError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, {
      code: ErrorCode.STORAGE_UNAVAILABLE,
      hint: 'Progress will not be saved in this browser session.',
      ...options,
    });
  }
}

/** Importing or exporting a deck file failed. */
export class ImportExportError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.IMPORT_FAILED, ...options });
  }
}

/** A file is not in the SparkQuill deck format (legacy or unknown). */
export class LegacyFormatError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.LEGACY_FORMAT, ...options });
  }
}

/** The UI failed to draw something. */
export class RenderError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, {
      code: ErrorCode.RENDER_FAILED,
      hint: 'Reload the page. If it keeps happening, please report it.',
      ...options,
    });
  }
}

/** A Terminal Lab file breaks the lab schema. `issues` lists every problem. */
export class LabValidationError extends SparkQuillError {
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.LAB_INVALID,
      hint: 'Fix the listed problems and load the lab again.',
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }

  get userMessage() {
    const shown = this.issues.slice(0, 5).map((i) => `${i.path}: ${i.message}`);
    const more = this.issues.length > 5 ? ` (+${this.issues.length - 5} more)` : '';
    return `${this.message} ${shown.join('; ')}${more}`.trim();
  }
}

/** A Terminal Lab session was used out of order (e.g. typing after the clock ran out). */
export class LabStateError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.LAB_STATE, ...options });
  }
}

/** Saved Academy progress or notes (or an imported notes file) are damaged. */
export class LessonValidationError extends SparkQuillError {
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.LESSON_INVALID,
      hint: 'Fix the listed problems and try again.',
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }

  get userMessage() {
    const shown = this.issues.slice(0, 5).map((i) => `${i.path}: ${i.message}`);
    const more = this.issues.length > 5 ? ` (+${this.issues.length - 5} more)` : '';
    return `${this.message} ${shown.join('; ')}${more}`.trim();
  }
}

/**
 * The SQL console could not start: the SQLite engine or the sample database did
 * not load, or the exercise file breaks its format. `issues` lists the problems.
 * A learner's own SQL error is not a SparkQuillError: it is shown as SQLite's message.
 */
export class SqlConsoleError extends SparkQuillError {
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.SQL_CONSOLE,
      hint: 'Reload the page. If it keeps happening, please report it.',
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }

  get userMessage() {
    const shown = this.issues.slice(0, 5).map((i) => `${i.path}: ${i.message}`);
    const more = this.issues.length > 5 ? ` (+${this.issues.length - 5} more)` : '';
    return `${this.message} ${shown.join('; ')}${more}`.trim();
  }
}

/** The list of achievements is damaged. */
export class AchievementsError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.ACHIEVEMENTS, hint: 'Reload the page. If it keeps happening, please report it.', ...options });
  }
}

/** The topics of an exam did not load, or their file breaks its format. `issues` lists the problems. */
export class ExamTopicsError extends SparkQuillError {
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.EXAM_TOPICS,
      hint: 'Reload the page. If it keeps happening, please report it.',
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }
}

/** The speed-run ladders did not load, or their file breaks its format. `issues` lists the problems. */
export class SpeedrunError extends SparkQuillError {
  constructor(message, issues = [], options = {}) {
    super(message, {
      code: ErrorCode.SPEEDRUN,
      hint: 'Reload the page. If it keeps happening, please report it.',
      ...options,
      details: { issues, ...(options.details || {}) },
    });
    this.issues = issues;
  }
}

/* ------------------------------------------------------------------------ */
/* Helpers                                                                   */
/* ------------------------------------------------------------------------ */

/** True for any SparkQuillError, including subclasses. */
export function isSparkQuillError(err) {
  return err instanceof SparkQuillError;
}

/**
 * Turn anything thrown into a SparkQuillError, keeping the original as `cause`.
 * SparkQuillErrors pass through unchanged.
 * @template {typeof SparkQuillError} T
 * @param {unknown} err
 * @param {T} [ErrorClass]
 * @param {string} [message]
 * @param {object} [options]
 */
export function wrapError(err, ErrorClass = SparkQuillError, message, options = {}) {
  if (err instanceof SparkQuillError) return err;
  const fallback = err instanceof Error ? err.message : String(err);
  return new ErrorClass(message || fallback || 'Unexpected error.', { ...options, cause: err });
}

/**
 * Throw `new ErrorClass(message, options)` unless `condition` holds.
 * @param {unknown} condition
 */
export function ensure(condition, ErrorClass, message, options) {
  if (!condition) throw new ErrorClass(message, options);
}

/**
 * Run `fn` and return `[error, value]` instead of throwing.
 * Works with sync and async functions. Errors are normalised with wrapError.
 */
export async function attempt(fn, ErrorClass = SparkQuillError, message) {
  try {
    return [null, await fn()];
  } catch (err) {
    return [wrapError(err, ErrorClass, message), undefined];
  }
}

function describeCause(cause, depth = 0) {
  if (cause === undefined || cause === null) return undefined;
  if (depth > 3) return '[cause chain truncated]';
  if (cause instanceof SparkQuillError) return cause.toJSON();
  if (cause instanceof Error) {
    return { name: cause.name, message: cause.message, cause: describeCause(cause.cause, depth + 1) };
  }
  return String(cause);
}

/**
 * The Academy's full-text index (academy/search.json) did not load or is not
 * the expected format. Search falls back to titles and summaries.
 */
export class SearchIndexError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, {
      code: ErrorCode.SEARCH_INDEX,
      hint: 'Titles and summaries can still be searched. Reload the page to try the full text again.',
      ...options,
    });
  }
}

/**
 * The data dashboard could not open a file (damaged, too large, or stored in a
 * way it can't read), or a practice data file or its questions did not load.
 */
export class DataFileError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.DATA_FILE, hint: 'Check that the file opens in the program that made it, then try again.', ...options });
  }
}

/** The offline copy could not be started, saved or removed, or offline.json is damaged. */
export class OfflineError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.OFFLINE, hint: 'The site itself still works. Reload the page and try again.', ...options });
  }
}

/** A link with a deck in it is damaged, cut off or too long, or an address is not one a deck can come from. */
export class ShareError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.SHARE_LINK, ...options });
  }
}

/** Base class of every math error. */
export class MathError extends SparkQuillError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH, ...options });
  }
}

/** Text can't be read as math. `details.position` says where, when that is known. */
export class MathSyntaxError extends MathError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH_SYNTAX, ...options });
  }
}

/** The value does not exist: a division by zero, the logarithm of 0, a real square root of a negative number. */
export class MathDomainError extends MathError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH_DOMAIN, ...options });
  }
}

/** Lists, vectors or matrices don't have the sizes an operation needs. */
export class MathShapeError extends MathError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH_SHAPE, ...options });
  }
}

/** There may be an answer, but SparkQuill has no exact method for it. */
export class MathUnsolvedError extends MathError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH_UNSOLVED, ...options });
  }
}

/** The numbers, powers or lists are too large to work out safely. */
export class MathLimitError extends MathError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH_LIMIT, hint: 'Try smaller numbers.', ...options });
  }
}

/** A numeric method did not settle on a value. */
export class MathConvergenceError extends MathError {
  constructor(message, options = {}) {
    super(message, { code: ErrorCode.MATH_CONVERGENCE, ...options });
  }
}

/** A graph breaks its format. `issues` lists every problem. */
export class GraphError extends MathError {
  constructor(message, issues = [], options = {}) {
    super(message, { code: ErrorCode.MATH_GRAPH, hint: 'Fix the listed lines.', ...options, details: { issues, ...(options.details || {}) } });
    this.issues = issues;
  }

  get userMessage() {
    const shown = this.issues.slice(0, 5).map((i) => `${i.path}: ${i.message}`);
    const more = this.issues.length > 5 ? ` (+${this.issues.length - 5} more)` : '';
    return `${this.message} ${shown.join('; ')}${more}`.trim();
  }
}
