/** Sharing decks and labs: links (mirrored in Python, tests/test_share.py) and addresses on GitHub. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { deflateSync } from 'node:zlib';
import { validateDeck, LIMITS } from '../../web/assets/js/core/schema.js';
import { ErrorCode } from '../../web/assets/js/core/errors.js';
import { MAX_LINK, addressLink, copyItem, fetchShared, pack, readShare, resolveAddress, shareLink, unpack } from '../../web/assets/js/core/share.js';
import { validateLab } from '../../web/assets/js/core/lab.js';
import { sampleDeck } from './helpers.mjs';

const FIX = new URL('../fixtures/', import.meta.url);
const cases = JSON.parse(await readFile(new URL('share.json', FIX), 'utf8'));
const PAGE = 'https://example.org/quiz/shared.html';
const openLink = (link) => {
  const { kind, token } = readShare(link);
  return unpack(kind, token);
};
const readJson = async (path) => JSON.parse(await readFile(new URL(path, import.meta.url), 'utf8'));

for (const [name, link] of Object.entries(cases.good)) {
  test(`a good link opens: ${name}`, async () => assert.deepEqual(await openLink(link), cases.deck));
}

for (const [name, link] of Object.entries(cases.goodLabs)) {
  test(`a good link to a lab opens: ${name}`, async () => assert.deepEqual(await openLink(link), cases.lab));
}

for (const [name, { link, code }] of Object.entries(cases.bad)) {
  test(`a bad link says what is wrong: ${name}`, () => assert.rejects(openLink(link), (e) => e.code === code && Boolean(e.hint)));
}

test('every kind of question survives', async () => {
  for (const file of await readdir(new URL('valid/', FIX))) {
    const deck = validateDeck(JSON.parse(await readFile(new URL(`valid/${file}`, FIX), 'utf8')));
    assert.deepEqual(await unpack('deck', await pack('deck', deck)), deck, file);
  }
});

test('every published lab survives and fits in a link', async () => {
  const files = (await readdir(new URL('../../labs/', import.meta.url))).filter((name) => name.endsWith('.json') && name !== 'index.json');
  assert.ok(files.length > 50);
  for (const id of files) {
    const lab = validateLab(await readJson(`../../labs/${id}`));
    assert.deepEqual(await openLink(await shareLink('lab', lab, PAGE)), lab, id);
  }
});

test('a small link cannot unpack to something huge', async () => {
  const bomb = `1.${deflateSync(Buffer.alloc(15 * 1024 * 1024, 32), { level: 9 }).toString('base64url')}`;
  assert.ok(bomb.length < MAX_LINK);
  await assert.rejects(unpack('deck', bomb), /too large/);
});

test('a deck that is too big for a link is refused', async () => {
  const deck = JSON.parse(await readFile(new URL('../../decks/ccna-routing.json', import.meta.url), 'utf8'));
  await assert.rejects(shareLink('deck', deck, PAGE), (e) => e.code === ErrorCode.SHARE_LINK && /too big/.test(e.message));
  assert.match(await shareLink('deck', sampleDeck(), PAGE), /^https:\/\/example\.org\/quiz\/shared\.html#deck=1\.[\w-]+$/);
});

const GIST = '0123456789abcdef0123456789abcdef';

test('addresses on GitHub', () => {
  const url = (text) => resolveAddress(text).url;
  const raw = 'https://raw.githubusercontent.com/ada/quiz/main/decks/dns.json';
  assert.equal(url('https://github.com/ada/quiz/blob/main/decks/dns.json'), raw);
  assert.equal(url('github.com/ada/quiz/raw/main/decks/dns.json?plain=1#L3'), raw);
  assert.equal(url(` ${raw}?token=SECRET `), raw);
  const gist = `https://api.github.com/gists/${GIST}`;
  assert.equal(url(`https://gist.github.com/ada/${GIST}`), gist);
  assert.deepEqual(resolveAddress(`https://gist.github.com/${GIST}#file-dns-json`), {
    kind: 'gist',
    url: gist,
    address: `https://gist.github.com/${GIST}#file-dns-json`,
    file: 'file-dns-json',
  });
  assert.equal(url(`https://gist.githubusercontent.com/ada/${GIST}/raw/dns.json`), `https://gist.githubusercontent.com/ada/${GIST}/raw/dns.json`);
  const link = addressLink(`https://github.com/ada/quiz/blob/main/my deck.json?token=SECRET`, PAGE);
  assert.ok(!link.includes('SECRET'));
  assert.equal(readShare(link).address, 'https://raw.githubusercontent.com/ada/quiz/main/my%20deck.json');
});

test('any other address is refused', () => {
  for (const text of [
    '',
    'hello there',
    'http://github.com/ada/quiz/blob/main/dns.json',
    'https://example.org/dns.json',
    'https://github.com.example.org/ada/quiz/blob/main/dns.json',
    'https://raw.githubusercontent.com@example.org/a/b/c/d.json',
    'https://ada:pw@github.com/ada/quiz/blob/main/dns.json',
    'https://github.com:8443/ada/quiz/blob/main/dns.json',
    'https://github.com/ada/quiz',
    'https://gist.github.com/ada',
    'https://api.github.com/user',
    'javascript:alert(1)',
    'data:application/json,{}',
  ]) {
    assert.throws(
      () => resolveAddress(text),
      (e) => e.code === ErrorCode.SHARE_ADDRESS && Boolean(e.hint),
      text,
    );
  }
});

test('text that asks for nothing', () => {
  assert.equal(readShare(''), null);
  assert.equal(readShare('#offline'), null);
  assert.equal(readShare('https://github.com/ada/quiz/blob/main/dns.json'), null);
  assert.throws(
    () => readShare('#from=%E0%A4%A'),
    (e) => e.code === ErrorCode.SHARE_LINK,
  );
});

/** A fetch that answers from a list and remembers what was asked. */
function github(answers) {
  const asked = [];
  const fetchImpl = async (url, options) => {
    asked.push({ url, options });
    const answer = answers[url];
    if (answer instanceof Error) throw answer;
    if (typeof answer === 'number') return new Response('', { status: answer });
    return answer === undefined ? new Response('', { status: 404 }) : new Response(typeof answer === 'string' ? answer : JSON.stringify(answer));
  };
  return { asked, options: { fetchImpl } };
}
const RAW = 'https://raw.githubusercontent.com/ada/quiz/main/sample.json';
const API = `https://api.github.com/gists/${GIST}`;
const file = (filename, content, more = {}) => [filename, { filename, content, truncated: false, ...more }];
const gistOf = (...files) => ({ files: Object.fromEntries(files) });
const deck = sampleDeck();
const text = JSON.stringify(deck);

test('a deck file is read without cookies or a referrer', async () => {
  const { asked, options } = github({ [RAW]: text });
  assert.equal((await fetchShared(RAW, options)).item.id, 'sample');
  assert.equal(asked[0].options.credentials, 'omit');
  assert.equal(asked[0].options.referrerPolicy, 'no-referrer');
});

test('a lab file is recognised by what it says it is', async () => {
  const lab = await readJson('../../labs/bash-basics.json');
  const read = (answer) => fetchShared(RAW, github({ [RAW]: answer }).options);
  assert.deepEqual(await read(lab), { kind: 'lab', item: validateLab(lab) });
  await assert.rejects(read({ ...lab, extra: 1 }), (e) => e.code === ErrorCode.LAB_INVALID);
  await assert.rejects(read({ hello: 1 }), /not a SparkQuill deck or lab/);
  await assert.rejects(read(''), /is empty/);
});

test('what can go wrong with a deck file', async () => {
  const code = (answer, more = {}) =>
    fetchShared(RAW, { ...github({ [RAW]: answer }).options, ...more }).then(
      () => null,
      (e) => e.code,
    );
  assert.equal(await code(undefined), ErrorCode.DECK_NOT_FOUND);
  assert.equal(await code(429), ErrorCode.DECK_FETCH_FAILED);
  assert.equal(await code(500), ErrorCode.DECK_FETCH_FAILED);
  assert.equal(await code(new TypeError('Failed to fetch')), ErrorCode.DECK_FETCH_FAILED);
  assert.equal(await code('x'.repeat(2 * 1024 * 1024 + 1)), ErrorCode.IMPORT_TOO_LARGE);
  assert.equal(await code('<html>'), ErrorCode.IMPORT_FAILED);
  assert.equal(await code('{"hello": 1}'), ErrorCode.LEGACY_FORMAT);
  assert.equal(await code({ ...deck, extra: 1 }), ErrorCode.DECK_INVALID);
  const hang = (_, { signal }) => new Promise((_resolve, reject) => signal.addEventListener('abort', () => reject(signal.reason)));
  assert.equal(await code(text, { fetchImpl: hang, timeoutMs: 20 }), ErrorCode.DECK_TIMEOUT);
});

test('the deck or lab in a Gist', async () => {
  const read = async (gist, anchor = '') => (await fetchShared(`https://gist.github.com/ada/${GIST}${anchor}`, github({ [API]: gist }).options)).item;
  const lab = await readJson('../../labs/bash-basics.json');
  assert.equal((await read(gistOf(file('notes.md', '# Hi'), file('lab.json', JSON.stringify(lab))))).id, 'bash-basics');
  await assert.rejects(read(gistOf(file('lab.json', JSON.stringify(lab)), file('deck.json', text))), /2 decks or labs/);

  assert.equal((await read(gistOf(file('notes.md', '# Hi'), file('package.json', '{}'), file('deck.json', text)))).id, 'sample');
  assert.equal((await read(gistOf(file('deck.txt', text)))).id, 'sample');

  const two = gistOf(file('one.json', text), file('My Deck.json', JSON.stringify({ ...deck, id: 'two' })));
  await assert.rejects(read(two), (e) => /2 decks/.test(e.message) && e.hint.includes('#file-my-deck-json'));
  assert.equal((await read(two, '#file-my-deck-json')).id, 'two');

  await assert.rejects(read(gistOf(file('a.md', 'x'), file('b.md', 'y'))), /no SparkQuill deck/);
  await assert.rejects(read({}), /no SparkQuill deck/);
  await assert.rejects(read(gistOf(file('old.json', '[]'))), (e) => e.code === ErrorCode.LEGACY_FORMAT);
  await assert.rejects(read('<html>'), (e) => e.code === ErrorCode.DECK_PARSE_FAILED);
});

test('a big file in a Gist is read in full, and only from GitHub', async () => {
  const rawUrl = `https://gist.githubusercontent.com/ada/${GIST}/raw/abc/deck.json`;
  const cut = (raw_url) => gistOf(file('deck.json', text.slice(0, 50), { truncated: true, raw_url }));
  const read = async (gist) => (await fetchShared(`https://gist.github.com/${GIST}`, github({ [API]: gist, [rawUrl]: text }).options)).item;
  assert.equal((await read(cut(rawUrl))).id, 'sample');
  await assert.rejects(read(cut('https://example.org/deck.json')), (e) => e.code === ErrorCode.SHARE_ADDRESS);
});

test('a copy gets a free id and stays valid', async () => {
  const copyDeck = (item, taken) => copyItem('deck', item, taken);
  const lab = validateLab(await readJson('../../labs/bash-basics.json'));
  const second = copyItem('lab', lab, ['bash-basics']);
  assert.deepEqual([second.id, second.title, second.objectives], ['bash-basics-2', `${lab.title} (2)`, lab.objectives]);
  assert.deepEqual([copyDeck(deck, ['sample']).id, copyDeck(deck, ['sample', 'sample-2']).id], ['sample-2', 'sample-3']);
  assert.equal(copyDeck(deck, []).title, 'Sample deck (2)');
  const long = copyDeck({ ...deck, id: `a${'-b'.repeat(31)}c`, title: 'T'.repeat(LIMITS.maxTitle) }, []);
  assert.ok(long.id.length <= 64 && long.title.length <= LIMITS.maxTitle);
});
