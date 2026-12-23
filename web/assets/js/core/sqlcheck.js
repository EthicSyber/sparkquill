/**
 * SQL console checking: run a learner's query and an exercise's model solution
 * on fresh copies of the shop database, and compare the rows they return.
 *
 * An answer is right when it returns the same number of columns and the same
 * rows as the solution. Column names don't matter (an alias is a matter of
 * taste), and row order only matters when the exercise says `ordered: true`.
 * Numbers that differ by less than 1e-6 count as equal, so 0.1 + 0.2 is 0.3.
 *
 * No DOM here: the page (pages/sql.js) and the Node tests share this module.
 * `SQL` is the object `initSqlJs()` resolves to.
 */
import { SqlConsoleError } from './errors.js';

export const EXERCISE_FORMAT = 'sparkquill.sql-exercises/1';
export const MAX_SQL = 20000;
/** Stop collecting rows after this many, so a runaway cross join can't freeze the tab. */
export const MAX_RESULT_ROWS = 100000;
const TOLERANCE = 1e-6;
const ID_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

/** Validate the parsed exercises.json; throws SqlConsoleError listing every problem. */
export function validateExercises(data) {
  const issues = [];
  const bad = (path, message) => issues.push({ path, message });
  if (!data || typeof data !== 'object' || Array.isArray(data)) bad('$', 'must be an object');
  else {
    if (data.format !== EXERCISE_FORMAT) bad('format', `must be "${EXERCISE_FORMAT}"`);
    if (!Array.isArray(data.exercises) || data.exercises.length === 0) bad('exercises', 'must be a non-empty list');
    else {
      const seen = new Set();
      data.exercises.forEach((ex, i) => {
        const where = `exercises[${i}]`;
        if (!ex || typeof ex !== 'object') return bad(where, 'must be an object');
        if (typeof ex.id !== 'string' || !ID_RE.test(ex.id)) bad(`${where}.id`, 'must be a lowercase slug');
        else if (seen.has(ex.id)) bad(`${where}.id`, `duplicate id "${ex.id}"`);
        else seen.add(ex.id);
        for (const key of ['title', 'topic', 'prompt', 'hint', 'solution']) {
          if (typeof ex[key] !== 'string' || !ex[key].trim()) bad(`${where}.${key}`, 'must be a non-empty string');
        }
        if (typeof ex.ordered !== 'boolean') bad(`${where}.ordered`, 'must be true or false');
        return undefined;
      });
    }
  }
  if (issues.length) throw new SqlConsoleError('The SQL exercises file is damaged.', issues);
  return data;
}

/** A fresh in-memory shop database. The caller must close() it. */
export function freshDatabase(SQL, shopSql) {
  const db = new SQL.Database();
  try {
    db.exec(shopSql);
  } catch (err) {
    db.close();
    throw new SqlConsoleError('The sample database did not load.', [{ path: 'shop.sql', message: String(err && err.message) }], { cause: err });
  }
  return db;
}

/**
 * Run every statement in `sql` and collect the result sets: one per statement
 * that returns columns, even when it returns no rows (sql.js's own db.exec
 * leaves empty results out, which would make "no rows" look like "no table").
 */
export function execAll(db, sql) {
  const results = [];
  let total = 0;
  for (const stmt of db.iterateStatements(sql)) {
    try {
      const columns = stmt.getColumnNames();
      const values = [];
      while (stmt.step()) {
        total += 1;
        if (total > MAX_RESULT_ROWS) throw new SqlConsoleError(`That returned more than ${MAX_RESULT_ROWS} rows. Add a WHERE or a LIMIT.`);
        values.push(stmt.get());
      }
      if (columns.length) results.push({ columns, values });
    } finally {
      stmt.free();
    }
  }
  return results;
}

/**
 * Run SQL (one or more statements) and return every result set plus how long it took.
 * A SQLite error comes back as `{ error }` rather than being thrown: it is the
 * learner's feedback, not a fault in SparkQuill.
 */
export function runSql(db, sql) {
  if (typeof sql !== 'string' || !sql.trim()) return { results: [], error: 'Type a query first.' };
  if (sql.length > MAX_SQL) return { results: [], error: `That's over ${MAX_SQL} characters. Try a shorter query.` };
  const started = Date.now();
  try {
    const results = execAll(db, sql);
    return { results, changes: db.getRowsModified(), ms: Date.now() - started };
  } catch (err) {
    return { results: [], error: String((err && err.message) || err) };
  }
}

function sameValue(a, b) {
  if (typeof a === 'number' && typeof b === 'number') return Math.abs(a - b) <= TOLERANCE * Math.max(1, Math.abs(a), Math.abs(b));
  if (a instanceof Uint8Array && b instanceof Uint8Array) return a.length === b.length && a.every((x, i) => x === b[i]);
  return a === b;
}

function sameRow(a, b) {
  return a.length === b.length && a.every((v, i) => sameValue(v, b[i]));
}

/** A sort key that puts equal rows next to each other (numbers rounded so tiny float noise sorts together). */
function rowKey(row) {
  return JSON.stringify(
    row.map((v) => {
      if (typeof v === 'number') return ['n', Math.round(v * 1e6) / 1e6];
      if (v === null) return ['z'];
      if (v instanceof Uint8Array) return ['b', Array.from(v)];
      return ['s', String(v)];
    }),
  );
}

/**
 * Compare two result sets ({columns, values}). Returns { ok, reason }.
 * `reason` is a short, friendly explanation when the answer is wrong.
 */
export function compareResults(expected, actual, { ordered = false } = {}) {
  if (!actual) return { ok: false, reason: 'Your SQL ran but returned no table. The last statement should be a SELECT.' };
  const want = expected.values;
  const got = actual.values;
  if (actual.columns.length !== expected.columns.length) {
    return {
      ok: false,
      reason: `Expected ${expected.columns.length} column${expected.columns.length === 1 ? '' : 's'}, your query returned ${actual.columns.length}.`,
    };
  }
  if (got.length !== want.length) {
    return { ok: false, reason: `Expected ${want.length} row${want.length === 1 ? '' : 's'}, your query returned ${got.length}.` };
  }
  if (ordered) {
    const i = want.findIndex((row, n) => !sameRow(row, got[n]));
    if (i === -1) return { ok: true, reason: '' };
    const sortedMatch = compareResults(expected, actual, { ordered: false }).ok;
    return { ok: false, reason: sortedMatch ? 'The rows are right but in the wrong order.' : `Row ${i + 1} is not what was expected.` };
  }
  const a = [...want].sort((x, y) => (rowKey(x) < rowKey(y) ? -1 : rowKey(x) > rowKey(y) ? 1 : 0));
  const b = [...got].sort((x, y) => (rowKey(x) < rowKey(y) ? -1 : rowKey(x) > rowKey(y) ? 1 : 0));
  const i = a.findIndex((row, n) => !sameRow(row, b[n]));
  if (i === -1) return { ok: true, reason: '' };
  return { ok: false, reason: 'Same number of rows, but some values are different. Check your filters and the columns you picked.' };
}

/** The last result set of a run, or null when the SQL returned none. */
export function lastResult(results) {
  return results.length ? results[results.length - 1] : null;
}

/**
 * Check a learner's SQL against an exercise. Both run on fresh databases, so
 * whatever the learner changed in the console doesn't affect the check.
 * Returns { ok, reason, error, expected, actual }.
 */
export function checkAnswer(SQL, shopSql, exercise, sql) {
  const solutionDb = freshDatabase(SQL, shopSql);
  let expected;
  try {
    expected = lastResult(execAll(solutionDb, exercise.solution));
  } catch (err) {
    throw new SqlConsoleError(`The model solution for "${exercise.id}" does not run.`, [], { cause: err });
  } finally {
    solutionDb.close();
  }
  if (!expected) throw new SqlConsoleError(`The model solution for "${exercise.id}" returns no table.`);
  const db = freshDatabase(SQL, shopSql);
  try {
    const run = runSql(db, sql);
    if (run.error) return { ok: false, reason: run.error, error: true, expected, actual: null };
    const actual = lastResult(run.results);
    return { ...compareResults(expected, actual, { ordered: exercise.ordered }), error: false, expected, actual };
  } finally {
    db.close();
  }
}

/** The tables and views in a database, with their columns, for the schema panel. */
export function describeSchema(db) {
  const tables = db.exec("SELECT name, type FROM sqlite_schema WHERE type IN ('table', 'view') AND name NOT LIKE 'sqlite_%' ORDER BY type, name");
  if (!tables.length) return [];
  return tables[0].values.map(([name, type]) => {
    const info = db.exec(`SELECT name, type, "notnull", pk FROM pragma_table_info('${String(name).replace(/'/g, "''")}')`);
    const columns = info.length ? info[0].values.map(([col, colType, notnull, pk]) => ({ name: col, type: colType, notnull: !!notnull, pk: !!pk })) : [];
    const count = db.exec(`SELECT COUNT(*) FROM "${String(name).replace(/"/g, '""')}"`);
    return { name, type, columns, rows: count.length ? count[0].values[0][0] : 0 };
  });
}
