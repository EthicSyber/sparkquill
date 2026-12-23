/** The data dashboard: every file reader, the tables they make, and the practice questions' answers. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFileSync, readdirSync } from 'node:fs';
import { deflateRawSync, gzipSync } from 'node:zlib';
import vm from 'node:vm';
import { DataFileError, ErrorCode } from '../../web/assets/js/core/errors.js';
import { inflate, zipEntries } from '../../web/assets/js/core/data/bytes.js';
import { openFile } from '../../web/assets/js/core/data/open.js';
import { unlz4, unsnappy } from '../../web/assets/js/core/data/parquet.js';
import { checkAnswer, solve, validateSamples } from '../../web/assets/js/core/data/samples.js';
import {
  compileFilter,
  describeFilter,
  filterRows,
  formatTime,
  groupRows,
  makeTable,
  MAX_BINS,
  measureRows,
  niceStep,
  parseTime,
  profileColumn,
  sortRows,
  suggestView,
  toCsv,
} from '../../web/assets/js/core/data/table.js';
import { parseXml } from '../../web/assets/js/core/data/xml.js';

const ROOT = new URL('../../', import.meta.url).pathname;
const DATA = `${ROOT}web/assets/data/`;
const FIXTURES = `${ROOT}tests/fixtures/data/`;
const VENDOR = `${ROOT}web/assets/vendor/sql.js/`;
const NOW = Date.UTC(2026, 11, 22);
const bytesOf = (path) => new Uint8Array(readFileSync(path));
const text = (s) => new TextEncoder().encode(s);

let engine;
/** sql-wasm.js is a CommonJS file inside a "type": "module" package, so wrap it by hand (as sql.test.mjs does). */
function loadSqlite() {
  engine ??= (async () => {
    const file = `${VENDOR}sql-wasm.js`;
    const module = { exports: {} };
    vm.runInThisContext(`(function (module, exports, require, __dirname, __filename) {${readFileSync(file, 'utf8')}\n})`, { filename: file })(
      module,
      module.exports,
      createRequire(file),
      VENDOR,
      file,
    );
    return module.exports({ locateFile: (f) => `${VENDOR}${f}` });
  })();
  return engine;
}

const open = (content, name, options = {}) => openFile(typeof content === 'string' ? text(content) : content, name, { loadSqlite, now: NOW, ...options });
async function first(content, name, options) {
  const file = await open(content, name, options);
  return { ...file, table: await file.tables[0].load() };
}
const types = (table) => Object.fromEntries(table.columns.map((c) => [c.name, c.type]));
const all = (table) => table.rows.map((_, i) => i);
const refused = (pattern) => (err) => err instanceof DataFileError && err.code === ErrorCode.DATA_FILE && pattern.test(err.userMessage);

/* ---------------------------------------------------------- practice files */

const samples = validateSamples(JSON.parse(readFileSync(`${DATA}catalog.json`, 'utf8')));

for (const sample of samples) {
  test(`practice file ${sample.id}: every answer is what the data says`, async () => {
    const file = await open(bytesOf(`${DATA}${sample.file}`), sample.file);
    for (const q of sample.questions) {
      const entry = q.view.table ? file.tables.find((t) => t.name === q.view.table) : file.tables[0];
      assert.ok(entry, `${q.id}: no table ${q.view.table}`);
      const answer = solve(entry.load(), q);
      assert.ok(checkAnswer(q, String(answer)), `${q.id}: the data says ${answer}, the catalog says ${q.answer}`);
      assert.doesNotMatch(
        q.hint,
        new RegExp(`(^|\\W)${String(q.answer).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(\\W|$)`),
        `${q.id}: the hint gives the answer away`,
      );
      if (q.from === 'top') {
        const { groups } = groupRows(entry.load(), filterRows(entry.load(), q.view.filters), q.view);
        const values = groups.map((g) => g.value).sort((a, b) => b - a);
        assert.notEqual(values[0], values[1], `${q.id}: two groups tie for first`);
      }
    }
    file.close?.();
  });
}

test('answers are checked kindly, but not too kindly', () => {
  const word = { answer: 'Circuit Saints' };
  for (const ok of ['circuit saints', ' Circuit  Saints ', '"Circuit Saints"', 'Circuit Saints.']) assert.ok(checkAnswer(word, ok), ok);
  assert.ok(!checkAnswer(word, 'Circuit'));
  const number = { answer: 2034 };
  for (const ok of ['2034', '2,034', '$2,034.00']) assert.ok(checkAnswer(number, ok), ok);
  for (const no of ['', ' ', '203', 'two', '2034x']) assert.ok(!checkAnswer(number, no), no);
});

test('a damaged list of practice files is refused', () => {
  assert.throws(() => validateSamples({ format: 'x' }), refused(/unknown format/));
  assert.throws(() => validateSamples({ format: 'sparkquill.data-samples/1', samples: [{ id: 'a', file: 'a', title: 'a', questions: [{}] }] }), DataFileError);
});

/* ----------------------------------------------------------------- Parquet */

const expected = JSON.parse(readFileSync(`${FIXTURES}expected.json`, 'utf8'));
for (const name of readdirSync(FIXTURES).filter((f) => f.endsWith('.parquet'))) {
  test(`${name} holds the same rows PyArrow wrote`, async () => {
    const { table, format } = await first(bytesOf(FIXTURES + name), name);
    assert.equal(format, 'parquet');
    const order = expected.columns.map((c) => table.columns.findIndex((x) => x.name === c));
    assert.deepEqual(
      table.rows.map((row) => order.map((i) => row[i])),
      expected.rows,
    );
    assert.deepEqual([types(table).day, types(table).at, types(table).price, types(table).ok], ['time', 'time', 'number', 'boolean']);
  });
}

test('damaged Parquet files give a clear error, never a crash or a hang', async () => {
  const good = bytesOf(`${FIXTURES}snappy.parquet`);
  await assert.rejects(open(good.subarray(0, good.length - 9), 'cut.parquet'), refused(/its end is missing/));
  for (let at = 4; at < good.length - 8; at += 37) {
    const bad = good.slice();
    bad[at] ^= 0x55;
    try {
      await open(bad, 'bad.parquet');
    } catch (err) {
      assert.ok(err instanceof DataFileError, `byte ${at}: ${err}`);
    }
  }
});

test('Snappy and LZ4 refuse data that points outside itself', () => {
  assert.equal(String.fromCharCode(...unsnappy(new Uint8Array([6, 4, 97, 98, 1, 2]))), 'ababab');
  assert.throws(() => unsnappy(new Uint8Array([4, 1, 9])), DataFileError);
  assert.throws(() => unsnappy(new Uint8Array([200, 1, 0, 97])), DataFileError);
  assert.throws(() => unlz4(new Uint8Array([0x10, 97, 9, 0]), 8), DataFileError);
});

/* ------------------------------------------------------------- spreadsheets */

test('Excel: dates, booleans, text codes, gaps and empty sheets', async () => {
  const file = await open(bytesOf(`${FIXTURES}mixed.xlsx`), 'mixed.xlsx');
  assert.deepEqual(
    file.tables.map((t) => t.name),
    ['Mixed', 'Grid'],
  );
  const table = file.tables[0].load();
  assert.deepEqual(types(table), { name: 'text', 'column 2': 'text', when: 'time', date: 'time', 'yes?': 'boolean', code: 'text', share: 'number' });
  assert.deepEqual(table.rows[0], ['Ada & <b>', 'x', Date.UTC(2026, 2, 1, 14, 30), Date.UTC(2026, 2, 1), true, '007', 0.25]);
  assert.equal(table.rows.length, 3);
  assert.equal(table.columns[3].dateOnly, true);
  assert.deepEqual(
    file.tables[1].load().columns.map((c) => c.name),
    ['column 1', 'column 2', 'column 3'],
  );
});

/* --------------------------------------------------------------- CSV and co */

test('CSV: quotes, line breaks in quotes, uneven lines, and ids that must stay text', async () => {
  const { table, label } = await first('id,note,amount,zip\r\n1,"said ""hi"", twice","1,204.50",01234\r\n2,"two\nlines",$3,98101\r\n3,short\r\n', 'a.csv');
  assert.equal(label, 'CSV');
  assert.deepEqual(table.rows, [
    [1, 'said "hi", twice', 1204.5, '01234'],
    [2, 'two\nlines', 3, '98101'],
    [3, 'short', null, null],
  ]);
  assert.match(table.notes.join(), /1 line has more or fewer fields/);
});

test('CSV: other separators, no header, byte order marks and old encodings', async () => {
  assert.deepEqual((await first('a;b\n1;2\n3;4\n', 'x.txt')).table.rows, [
    [1, 2],
    [3, 4],
  ]);
  assert.deepEqual((await first('a\tb\n1\t2\n', 'x.tsv')).label, 'Tab-separated text');
  const numbers = await first('1,2\n3,4\n', 'x.csv');
  assert.deepEqual(
    numbers.table.columns.map((c) => c.name),
    ['column 1', 'column 2'],
  );
  assert.equal(numbers.table.rows.length, 2);
  assert.equal((await first('\ufeffname,n\nx,1\n', 'x.csv')).table.columns[0].name, 'name');
  const utf16 = new Uint8Array([0xff, 0xfe, ...[...'a,b\n1,é\n'].flatMap((c) => [c.charCodeAt(0) & 255, c.charCodeAt(0) >> 8])]);
  assert.deepEqual((await first(utf16, 'x.csv')).table.rows, [[1, 'é']]);
  assert.deepEqual((await first(new Uint8Array([...text('a,b\n1,caf'), 0xe9, 10]), 'x.csv')).table.rows, [[1, 'café']]);
});

test('JSON: lists, nested objects, lists inside objects and keyed objects', async () => {
  const { table } = await first('[{"a":1,"b":{"c":"x","d":[1,2]}},{"a":2,"e":true}]', 'x.json');
  assert.deepEqual(
    table.columns.map((c) => c.name),
    ['a', 'b.c', 'b.d', 'e'],
  );
  assert.deepEqual(table.rows, [
    [1, 'x', '1, 2', null],
    [2, null, null, true],
  ]);
  const file = await open('{"total":2,"Records":[{"t":"2026-01-02T03:04:05Z"},{"t":"2026-01-03T00:00:00+02:00"}]}', 'x.json');
  assert.deepEqual(
    file.tables.map((t) => t.name),
    ['Records', 'other fields'],
  );
  assert.deepEqual(file.tables[0].load().rows, [[Date.UTC(2026, 0, 2, 3, 4, 5)], [Date.UTC(2026, 0, 2, 22)]]);
  assert.deepEqual((await first('{"ada":{"n":1},"bob":{"n":2}}', 'x.json')).table.rows, [
    ['ada', 1],
    ['bob', 2],
  ]);
  await assert.rejects(open('{"a": [1,', 'x.json'), refused(/not valid JSON/));
  assert.equal((await first('{"__proto__":{"x":1},"constructor":2}', 'x.json')).table.rows.length, 2);
});

test('JSON Lines: a few broken lines are counted, not hidden', async () => {
  const good = Array.from({ length: 30 }, (_, i) => `{"n":${i}}`);
  const { table, format } = await first([...good, '{"n":'].join('\n'), 'x.jsonl');
  assert.equal(format, 'jsonl');
  assert.equal(table.rows.length, 30);
  assert.match(table.notes.join(), /1 line is not valid JSON/);
});

test('XML: repeated elements become tables, and children keep their parent', async () => {
  const file = await open(
    '<!DOCTYPE x [<!ENTITY boom "boom">]><shop><order id="7"><item sku="a">Tea &amp; &#x43;ake</item><item sku="b"><![CDATA[<b>]]></item></order><order id="8"><item sku="c">&boom;</item></order></shop>',
    'x.xml',
  );
  assert.deepEqual(
    file.tables.map((t) => t.name),
    ['order', 'item'],
  );
  const items = file.tables[1].load();
  assert.deepEqual(
    items.columns.map((c) => c.name),
    ['order.id', 'sku', 'text'],
  );
  assert.deepEqual(items.rows, [
    [7, 'a', 'Tea & Cake'],
    [7, 'b', '<b>'],
    [8, 'c', '&boom;'],
  ]);
  for (const bad of ['<a><b></a>', '<a', '<a>', '<a b=1></a>']) assert.throws(() => parseXml(bad), DataFileError, bad);
  assert.throws(() => parseXml('<a>'.repeat(5000)), refused(/nested too deeply/));
});

/* -------------------------------------------------------------------- logs */

test('logs: application, syslog, key=value, IIS and Zeek', async () => {
  const app = await first('2026-12-01 10:00:00,123 ERROR [db] failed for 10.0.0.5\n  at line 3\n2026-12-01 10:00:01,000 INFO ok\n', 'app.log');
  assert.equal(app.label, 'Application log');
  assert.deepEqual(app.table.rows[0], [Date.UTC(2026, 11, 1, 10, 0, 0, 123), 'ERROR', '10.0.0.5', '[db] failed for 10.0.0.5\n  at line 3']);
  const sys = await first('Dec 21 23:00:00 h sshd[1]: hi from 192.0.2.4 port 2\nDec 30 01:00:00 h kernel: x\n', 'sys.log');
  assert.deepEqual(
    sys.table.rows.map((r) => formatTime(r[0])),
    ['2026-12-21 23:00:00', '2025-12-30 01:00:00'],
  );
  assert.equal(sys.table.rows[0][4], '192.0.2.4');
  assert.match(sys.table.notes.join(), /read as 2025 and 2026/);
  const pairs = await first('time=2026-01-01T00:00:00Z level=info msg="a \\"b\\"" ms=12\ntime=2026-01-01T00:00:01Z level=warn msg=x ms=3\n', 'x.log');
  assert.deepEqual(pairs.table.rows[0], [Date.UTC(2026, 0, 1), 'info', 'a "b"', 12]);
  const iis = await first('#Software: IIS\n#Fields: date time cs-method sc-status\n2026-01-01 10:20:30 GET 200\n2026-01-01 10:20:31 GET 404\n', 'iis.log');
  assert.deepEqual(iis.table.rows[0], [Date.UTC(2026, 0, 1, 10, 20, 30), 'GET', 200]);
  const zeek = await first('#separator \\x09\n#fields\tts\tid.orig_h\tservice\n#types\ttime\taddr\tstring\n1767225600.500000\t10.0.0.1\t-\n', 'conn.log');
  assert.deepEqual(zeek.table.rows[0], [Date.UTC(2026, 0, 1, 0, 0, 0, 500), '10.0.0.1', null]);
});

test('web logs: broken requests are kept', async () => {
  const good = '192.0.2.1 - bob [01/Dec/2026:10:00:00 +0100] "GET /a?b=1 HTTP/1.1" 200 12 "-" "UA \\"x\\""\n';
  const { table, label } = await first(good.repeat(9) + '192.0.2.2 - - [01/Dec/2026:10:00:01 +0100] "\\x16\\x03" 400 -\nnonsense\n', 'access.log');
  assert.equal(label, 'Web server access log');
  assert.deepEqual(table.rows[0].slice(0, 7), [Date.UTC(2026, 11, 1, 9), '192.0.2.1', 'bob', 'GET', '/a?b=1', 200, 12]);
  assert.equal(table.rows.length, 11);
  assert.match(table.notes.join(), /1 line didn't match/);
});

/* --------------------------------------------------- wrappers and odd files */

function zip(files) {
  const parts = [];
  const list = [];
  let offset = 0;
  for (const [name, body] of files) {
    const packed = deflateRawSync(Buffer.from(body));
    const head = Buffer.alloc(30);
    head.writeUInt32LE(0x04034b50, 0);
    head.writeUInt16LE(8, 8);
    head.writeUInt16LE(name.length, 26);
    parts.push(head, Buffer.from(name), packed);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);
    entry.writeUInt16LE(8, 10);
    entry.writeUInt16LE((46 << 9) | (12 << 5) | 1, 14);
    entry.writeUInt32LE(packed.length, 20);
    entry.writeUInt32LE(body.length, 24);
    entry.writeUInt16LE(name.length, 28);
    entry.writeUInt32LE(offset, 42);
    list.push(entry, Buffer.from(name));
    offset += 30 + name.length + packed.length;
  }
  const directory = Buffer.concat(list);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(files.length, 10);
  end.writeUInt32LE(directory.length, 12);
  end.writeUInt32LE(offset, 16);
  return new Uint8Array(Buffer.concat([...parts, directory, end]));
}

test('gzip and ZIP files open straight through, and archives are listed', async () => {
  const csv = 'a,b\n1,2\n';
  assert.deepEqual((await first(new Uint8Array(gzipSync(csv)), 'x.csv.gz')).table.rows, [[1, 2]]);
  const one = await first(zip([['in/x.csv', csv]]), 'x.zip');
  assert.deepEqual([one.label, one.name, one.table.rows], ['CSV, zipped', 'x.zip › x.csv', [[1, 2]]]);
  const two = await first(
    zip([
      ['a.csv', csv],
      ['b.csv', csv],
    ]),
    'x.zip',
  );
  assert.equal(two.format, 'zip');
  assert.deepEqual(two.table.rows[0].slice(0, 2), ['a.csv', 8]);
  assert.equal(formatTime(two.table.rows[0][3], true), '2026-12-01');
  assert.throws(() => zipEntries(text('PK\x03\x04 nothing here to see')), refused(/damaged/));
  await assert.rejects(inflate(new Uint8Array(gzipSync('x'.repeat(5000))), 'gzip', 1000), refused(/unpacks to more than/));
  await assert.rejects(open(new Uint8Array([0x1f, 0x8b, 8, 0, 1, 2]), 'x.gz'), refused(/damaged/));
});

test('SQLite: a write-ahead log database opens alone, and a broken one says so', async () => {
  const wal = bytesOf(`${DATA}guild.db`);
  [wal[18], wal[19]] = [2, 2];
  const file = await open(wal, 'guild.db');
  assert.deepEqual(
    file.tables.map((t) => t.name),
    ['matches', 'players', 'scores'],
  );
  assert.match(file.notes.join(), /write-ahead log/);
  file.close();
  await assert.rejects(open(new Uint8Array([...text('SQLite format 3\0'), ...new Uint8Array(200)]), 'x.db'), DataFileError);
});

test('anything else still opens: plain lines, raw bytes, and empty files say so', async () => {
  const plain = await first('dear diary\nnothing happened\n', 'notes.txt');
  assert.deepEqual(
    [plain.format, plain.table.rows],
    [
      'lines',
      [
        [1, 'dear diary'],
        [2, 'nothing happened'],
      ],
    ],
  );
  const png = await first(new Uint8Array([0x89, 0x50, 0x4e, 0x47, 13, 10, 26, 10, 0, 0]), 'x.png');
  assert.deepEqual([png.label, png.table.rows[0][1]], ['PNG image', '89 50 4e 47 0d 0a 1a 0a 00 00']);
  await assert.rejects(open('', 'x.csv'), refused(/empty/));
  await assert.rejects(open(' \n ', 'x.csv'), refused(/empty/));
  assert.equal((await first('a,b\n1,2\n', 'x.csv', { readAs: 'lines' })).table.rows.length, 2);
  await assert.rejects(open('a,b\n', 'x.csv', { readAs: 'json' }), refused(/not valid JSON/));
  await assert.rejects(open('hello', 'x.txt', { readAs: 'log' }), refused(/doesn't read as Log/));
});

/* ------------------------------------------------------------------ tables */

test('times: real dates only, with zones turned into UTC', () => {
  assert.equal(parseTime('2026-12-01'), Date.UTC(2026, 11, 1));
  assert.equal(parseTime('2026/12/01 10:20'), Date.UTC(2026, 11, 1, 10, 20));
  assert.equal(parseTime('2026-12-01T10:20:30.5-05:30'), Date.UTC(2026, 11, 1, 15, 50, 30, 500));
  assert.equal(parseTime('1969-12-31T23:59:59Z'), -1000);
  for (const bad of ['2026-02-30', '2026-13-01', '2026-12-01T25:00', '12/01/2026', '2026', '']) assert.equal(parseTime(bad), null, bad);
});

const T = () =>
  makeTable(
    't',
    ['when', 'who', 'n'],
    [
      ['2026-01-01T00:10:00Z', 'a', '5'],
      ['2026-01-01T02:00:00Z', 'b', '1'],
      ['2026-01-01T02:30:00Z', 'a', ''],
      ['', 'a', '-3'],
      ['2026-01-01T03:00:00Z', '', '10'],
    ],
    { fromText: true },
  );

test('filters by type, in words, and with a clear error for a bad value', () => {
  const table = T();
  const count = (...f) => filterRows(table, f).length;
  assert.equal(count({ column: 'who', op: 'is', value: 'a' }), 3);
  assert.equal(count({ column: 'who', op: 'not', value: 'a' }), 2);
  assert.equal(count({ column: 'who', op: 'empty' }), 1);
  assert.equal(count({ column: 'n', op: 'gte', value: '1' }, { column: 'n', op: 'lt', value: 10 }), 2);
  assert.equal(count({ column: 'when', op: 'gte', value: '2026-01-01 02:00' }), 3);
  assert.equal(count({ column: 'when', op: 'hour', value: 2 }), 2);
  assert.deepEqual(filterRows(table, [], '02:30'), [2]);
  assert.throws(() => compileFilter(table, { column: 'n', op: 'gt', value: 'lots' }), refused(/Type a number/));
  assert.throws(() => compileFilter(table, { column: 'nope', op: 'is', value: 'x' }), refused(/no column called/));
  assert.equal(describeFilter(table, { column: 'n', op: 'gte', value: 1 }), 'n ≥ 1');
});

test('grouping: gaps are zero, empty cells are counted, and each group filters to its own rows', () => {
  const table = T();
  const hours = groupRows(table, all(table), { group: 'when', bin: 'hour' });
  assert.deepEqual(
    hours.groups.map((g) => [g.label, g.value]),
    [
      ['2026-01-01 00:00', 1],
      ['2026-01-01 01:00', 0],
      ['2026-01-01 02:00', 2],
      ['2026-01-01 03:00', 1],
    ],
  );
  assert.equal(hours.missing, 1);
  const people = groupRows(table, all(table), { group: 'who', measure: { op: 'sum', column: 'n' } });
  assert.deepEqual(
    people.groups.map((g) => [g.label, g.value]),
    [
      ['(empty)', 10],
      ['a', 2],
      ['b', 1],
    ],
  );
  for (const view of [
    { group: 'when', bin: 'hour' },
    { group: 'when', bin: 'hour of day' },
    { group: 'when', bin: 'day of week' },
    { group: 'who' },
    { group: 'n' },
  ]) {
    for (const g of groupRows(table, all(table), view).groups) assert.equal(filterRows(table, [g.filter]).length, g.rows, `${view.group} ${g.label}`);
  }
  assert.equal(groupRows(table, all(table), { group: 'when', bin: 'day of week' }).groups.find((g) => g.value).label, 'Thursday');
});

test('histograms cover every value, also with decimals and negatives', () => {
  const values = Array.from({ length: 500 }, (_, i) => [Math.sin(i) * 0.7]);
  const table = makeTable('t', ['v'], values);
  const { kind, groups } = groupRows(table, all(table), { group: 'v' });
  assert.equal(kind, 'histogram');
  assert.equal(
    groups.reduce((n, g) => n + g.rows, 0),
    500,
  );
  for (const g of groups) assert.equal(filterRows(table, [g.filter]).length, g.rows, g.label);
});

test('too many bars, and too many series, are folded', () => {
  const table = makeTable(
    't',
    ['when', 'kind'],
    Array.from({ length: 900 }, (_, i) => [Date.UTC(2020 + (i % 6), i % 12, 1), `k${i % 9}`]),
    { types: [{ type: 'time' }, { type: 'text' }] },
  );
  const result = groupRows(table, all(table), { group: 'when', bin: 'minute', split: 'kind' });
  assert.ok(result.groups.length <= MAX_BINS + 1);
  assert.match(result.note, /more than 400 bars/);
  assert.equal(result.series.length, 6);
  assert.equal(result.series[5], 'Other');
  for (const g of result.groups)
    assert.equal(
      [...g.parts.values()].reduce((a, b) => a + b, 0),
      g.value,
    );
});

test('measures, sorting, summaries and the suggested chart', () => {
  const table = T();
  const m = (op, column = 'n') => measureRows(table, all(table), { op, column });
  assert.deepEqual([m('sum'), m('avg'), m('median'), m('min'), m('max'), m('distinct', 'who')], [13, 3.25, 3, -3, 10, 2]);
  assert.equal(measureRows(table, [2], { op: 'avg', column: 'n' }), null);
  assert.throws(() => m('sum', 'who'), refused(/needs a number column/));
  assert.deepEqual(sortRows(table, all(table), 'n', true), [4, 0, 1, 3, 2]);
  assert.deepEqual(sortRows(table, all(table), 'n'), [3, 1, 0, 4, 2]);
  assert.deepEqual(profileColumn(table, all(table), 'who').top, [
    { value: 'a', count: 3 },
    { value: 'b', count: 1 },
  ]);
  assert.equal(suggestView(table).group, 'when');
  assert.deepEqual([0.03, 7, 10, 1200].map(niceStep), [0.05, 10, 10, 2000]);
});

test('saved CSV opens again as the same table', async () => {
  const table = makeTable(
    't',
    ['a,b', 'c'],
    [
      ['x "y"', '1'],
      ['two\nlines', '2'],
      ['', '3'],
    ],
    { fromText: true },
  );
  const again = await first(toCsv(table, all(table)), 'x.csv');
  assert.deepEqual(again.table.rows, table.rows);
  assert.deepEqual(again.table.columns, table.columns);
});
