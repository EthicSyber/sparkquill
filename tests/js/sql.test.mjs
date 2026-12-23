/** The SQL console checker, run against the real vendored SQLite (sql.js) and the shop database. */
import { test, before } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import vm from 'node:vm';
import { checkAnswer, compareResults, describeSchema, freshDatabase, runSql, validateExercises } from '../../web/assets/js/core/sqlcheck.js';
import { SqlConsoleError } from '../../web/assets/js/core/errors.js';

const WEB = new URL('../../web/', import.meta.url).pathname;
const VENDOR = `${WEB}assets/vendor/sql.js/`;
const shopSql = readFileSync(`${WEB}assets/sql/shop.sql`, 'utf8');
const data = JSON.parse(readFileSync(`${WEB}assets/sql/exercises.json`, 'utf8'));
let SQL;

/** sql-wasm.js is a CommonJS/UMD file; the repo's package.json says "type": "module", so wrap it by hand. */
async function loadSqlJs() {
  const file = `${VENDOR}sql-wasm.js`;
  const module = { exports: {} };
  const wrapper = vm.runInThisContext(`(function (module, exports, require, __dirname, __filename) {${readFileSync(file, 'utf8')}\n})`, { filename: file });
  wrapper(module, module.exports, createRequire(file), VENDOR, file);
  return module.exports({ locateFile: (f) => `${VENDOR}${f}` });
}

before(async () => {
  SQL = await loadSqlJs();
});

test('the vendored files match the hashes in VENDOR.txt', () => {
  const notes = readFileSync(`${VENDOR}VENDOR.txt`, 'utf8');
  for (const name of ['sql-wasm.js', 'sql-wasm.wasm']) {
    const digest = createHash('sha256')
      .update(readFileSync(`${VENDOR}${name}`))
      .digest('hex');
    assert.match(notes, new RegExp(`${digest}\\s+${name.replace('.', '\\.')}`), name);
  }
  assert.match(readFileSync(`${VENDOR}LICENSE.txt`, 'utf8'), /MIT license/);
});

test('the shop database loads with the expected rows', () => {
  const db = freshDatabase(SQL, shopSql);
  const counts = Object.fromEntries(describeSchema(db).map((t) => [t.name, t.rows]));
  assert.deepEqual(counts, { customers: 8, order_items: 20, orders: 12, products: 10, staff: 9 });
  db.close();
});

test('the exercise file is valid', () => {
  assert.equal(validateExercises(data), data);
  assert.ok(data.exercises.length >= 10);
  assert.throws(() => validateExercises({ format: 'x', exercises: [] }), SqlConsoleError);
});

test('every model solution passes its own check', () => {
  for (const ex of data.exercises) {
    const verdict = checkAnswer(SQL, shopSql, ex, ex.solution);
    assert.ok(verdict.ok, `${ex.id}: ${verdict.reason}`);
    assert.ok(verdict.expected.values.length > 0, `${ex.id} returns no rows`);
  }
});

test('an empty query and a query that only changes data are wrong', () => {
  const ex = data.exercises[0];
  assert.equal(checkAnswer(SQL, shopSql, ex, '').ok, false);
  const write = checkAnswer(SQL, shopSql, ex, 'UPDATE products SET price = 0 WHERE id = 1;');
  assert.equal(write.ok, false);
  assert.match(write.reason, /returned no table/);
});

test('row order is ignored unless the exercise says it counts', () => {
  const unordered = data.exercises.find((e) => e.id === 'every-product');
  assert.ok(checkAnswer(SQL, shopSql, unordered, 'SELECT name, price FROM products ORDER BY name DESC').ok);
  const ordered = data.exercises.find((e) => e.id === 'priciest-first');
  const wrongOrder = checkAnswer(SQL, shopSql, ordered, 'SELECT name, price FROM products ORDER BY price');
  assert.equal(wrongOrder.ok, false);
  assert.match(wrongOrder.reason, /wrong order/);
});

test('column names do not matter, column count and values do', () => {
  const ex = data.exercises.find((e) => e.id === 'orders-by-status');
  assert.ok(checkAnswer(SQL, shopSql, ex, 'SELECT status AS s, count(id) AS n FROM orders GROUP BY 1').ok);
  assert.match(checkAnswer(SQL, shopSql, ex, 'SELECT status FROM orders GROUP BY status').reason, /Expected 2 columns/);
  assert.match(checkAnswer(SQL, shopSql, ex, "SELECT status, COUNT(*) FROM orders WHERE status <> 'paid' GROUP BY status").reason, /Expected 4 rows/);
});

test('the classic LEFT JOIN mistake is caught', () => {
  const ex = data.exercises.find((e) => e.id === 'orders-per-customer');
  const inner = 'SELECT c.name, COUNT(*) FROM customers c JOIN orders o ON o.customer_id = c.id GROUP BY c.id';
  assert.equal(checkAnswer(SQL, shopSql, ex, inner).ok, false);
  const countStar = 'SELECT c.name, COUNT(*) FROM customers c LEFT JOIN orders o ON o.customer_id = c.id GROUP BY c.id';
  const verdict = checkAnswer(SQL, shopSql, ex, countStar);
  assert.equal(verdict.ok, false);
  assert.match(verdict.reason, /values are different/);
});

test('= NULL returns no rows and is marked wrong', () => {
  const ex = data.exercises.find((e) => e.id === 'no-city');
  const verdict = checkAnswer(SQL, shopSql, ex, 'SELECT name FROM customers WHERE city = NULL');
  assert.equal(verdict.ok, false);
  assert.match(verdict.reason, /Expected 1 row, your query returned 0/);
});

test('SQLite errors come back as feedback, not exceptions', () => {
  const ex = data.exercises[0];
  const verdict = checkAnswer(SQL, shopSql, ex, 'SELEC name FROM products');
  assert.equal(verdict.ok, false);
  assert.equal(verdict.error, true);
  assert.match(verdict.reason, /syntax error/);
});

test('floats compare with a tolerance', () => {
  const expected = { columns: ['x'], values: [[0.3]] };
  assert.ok(compareResults(expected, { columns: ['y'], values: [[0.1 + 0.2]] }).ok);
  assert.equal(compareResults(expected, { columns: ['y'], values: [[0.31]] }).ok, false);
  assert.equal(compareResults(expected, { columns: ['y'], values: [['0.3']] }).ok, false);
});

test('the console database keeps changes until it is replaced', () => {
  const db = freshDatabase(SQL, shopSql);
  const change = runSql(db, 'DELETE FROM order_items WHERE order_id = 1');
  assert.equal(change.error, undefined);
  assert.equal(change.changes, 2);
  assert.equal(runSql(db, 'SELECT COUNT(*) FROM order_items').results[0].values[0][0], 18);
  const fk = runSql(db, 'DELETE FROM customers WHERE id = 1');
  assert.match(fk.error, /FOREIGN KEY constraint failed/);
  db.close();
  const again = freshDatabase(SQL, shopSql);
  assert.equal(runSql(again, 'SELECT COUNT(*) FROM order_items').results[0].values[0][0], 20);
  again.close();
});

test('runSql refuses empty and oversized input politely', () => {
  const db = freshDatabase(SQL, shopSql);
  assert.match(runSql(db, '   ').error, /Type a query/);
  assert.match(runSql(db, `SELECT 1; ${'-- x\n'.repeat(6000)}`).error, /over 20000 characters/);
  db.close();
});

test('a SELECT with no matching rows still returns its columns', () => {
  const db = freshDatabase(SQL, shopSql);
  const run = runSql(db, 'SELECT name, price FROM products WHERE price > 1000; UPDATE products SET stock = stock WHERE 0');
  assert.equal(run.results.length, 1);
  assert.deepEqual(run.results[0], { columns: ['name', 'price'], values: [] });
  assert.match(runSql(db, 'WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT i FROM n').error, /more than 100000 rows/);
  db.close();
});
