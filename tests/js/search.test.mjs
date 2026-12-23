/** Academy full-text search (core/search.js): queries, joining the index, ranking and snippets. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { MAX_TERMS, SEARCH_SCHEMA, fullTextSearch, parseQuery, prepareSearch, snippet } from '../../web/assets/js/core/search.js';
import { ErrorCode, SearchIndexError } from '../../web/assets/js/core/errors.js';

const index = {
  tracks: [
    {
      id: 't',
      title: 'Sentinel',
      lessons: [
        { key: 't/parse', title: 'S2: Parsing log lines', summary: 'TryParse and out', url: 'academy/t/parse.html', headings: ['Code'] },
        { key: 't/old', title: 'S9: Later', summary: 'Not written yet', url: 'academy/t/old.html', outline: true },
      ],
    },
  ],
  docs: [],
  shelves: [
    {
      id: 'reference',
      title: 'C# reference',
      pages: [{ key: 'reference/null', title: 'Null handling', summary: 'Nullable types', url: 'academy/reference/null.html' }],
    },
  ],
};
const raw = {
  schema: SEARCH_SCHEMA,
  pages: [
    [
      't/parse',
      [
        ['', '', 'Turn raw text into events.', ''],
        ['code', 'Code', 'A bad line returns false and never throws an exception.', 'AuthEvent.TryParse NotNullWhen'],
      ],
    ],
    [
      'reference/null',
      [
        ['', '', 'Null is the absence of a value.', ''],
        ['helping-the-compiler', 'Helping the compiler', 'Mark an out parameter with NotNullWhen(true) when the method returns true.', 'NotNullWhen'],
      ],
    ],
    ['t/old', [['', '', 'An outline about events.', '']]],
    ['nope/missing', [['', '', 'events', '']]],
    'damaged',
    ['t/parse', [['', '', 'a duplicate is ignored', '']]],
  ],
};

test('queries: words and quoted phrases, lower case, capped', () => {
  assert.deepEqual(parseQuery('  TryParse  "out  Parameter" x x '), ['tryparse', 'out parameter', 'x']);
  assert.deepEqual(parseQuery(''), []);
  assert.deepEqual(parseQuery(null), []);
  assert.equal(parseQuery('a b c d e f g h i j').length, MAX_TERMS);
});

test('the index is joined to the catalog, and damage is skipped', () => {
  const docs = prepareSearch(index, raw);
  assert.deepEqual(
    docs.map((d) => d.entry.key),
    ['t/parse', 'reference/null', 't/old'],
  );
  assert.deepEqual(prepareSearch(index, { schema: 'other', pages: [] }), []);
  assert.deepEqual(prepareSearch(index, null), []);
});

test('every term must match, and results link to the best section', () => {
  const docs = prepareSearch(index, raw);
  const [first, ...rest] = fullTextSearch(docs, 'notnullwhen');
  assert.equal(first.entry.key, 'reference/null');
  assert.equal(first.url, 'academy/reference/null.html#helping-the-compiler');
  assert.equal(first.heading, 'Helping the compiler');
  assert.ok(first.snippet.some((s) => s.hit && s.text === 'NotNullWhen'));
  // In S2 the name only appears in code, so the result says so instead of quoting prose.
  assert.equal(rest[0].entry.key, 't/parse');
  assert.deepEqual(rest[0].snippet, []);
  assert.deepEqual(rest[0].code, ['NotNullWhen']);
  assert.deepEqual(
    fullTextSearch(docs, 'tryparse never').map((r) => r.entry.key),
    ['t/parse'],
  );
  assert.deepEqual(fullTextSearch(docs, 'tryparse nullable'), []);
  assert.deepEqual(
    fullTextSearch(docs, '"returns true"').map((r) => r.entry.key),
    ['reference/null'],
  );
  // A title match outranks text, and an outline ranks below a written page.
  assert.deepEqual(
    fullTextSearch(docs, 'events').map((r) => r.entry.key),
    ['t/parse', 't/old'],
  );
  assert.deepEqual(fullTextSearch(docs, ''), []);
  assert.deepEqual(fullTextSearch(null, 'x'), []);
});

test('snippets are cut at word boundaries and mark every hit', () => {
  const text = `${'lead '.repeat(40)}the borrow checker refuses a second borrow here ${'tail '.repeat(60)}`;
  const parts = snippet(text, ['borrow']);
  assert.equal(parts[0].text, '… ');
  assert.equal(parts.at(-1).text, ' …');
  assert.deepEqual(
    parts.filter((p) => p.hit).map((p) => p.text),
    ['borrow', 'borrow'],
  );
  const joined = parts.map((p) => p.text).join('');
  assert.ok(!/\blea$|^ad\b/.test(joined) && joined.includes('the borrow checker'));
  assert.deepEqual(snippet('Short text', ['text']), [
    { text: 'Short ', hit: false },
    { text: 'text', hit: true },
  ]);
});

test('SearchIndexError', () => {
  const err = new SearchIndexError('x');
  assert.equal(err.code, ErrorCode.SEARCH_INDEX);
  assert.equal(err.code, 'SQ_SEARCH_INDEX');
});

test('a phrase never matches across code names', () => {
  const idx = { tracks: [{ id: 't', title: 'T', lessons: [{ key: 't/a', title: 'A', url: 'a.html' }] }] };
  const docs = prepareSearch(idx, { schema: SEARCH_SCHEMA, pages: [['t/a', [['x', 'X', 'nothing here', 'password spray']]]] });
  assert.deepEqual(fullTextSearch(docs, '"password spray"'), []);
  assert.equal(fullTextSearch(docs, 'spray').length, 1);
});
