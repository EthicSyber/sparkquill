/**
 * Python/JavaScript parity. The Python validator wrote tests/fixtures/expected.json
 * (scripts/make_fixtures.py); the web validator must agree with it exactly.
 */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir } from 'node:fs/promises';
import { validateDeck, LIMITS, DECK_KEYS, QUESTION_KEYS, CHOICE_KEYS, QUESTION_TYPES, DIFFICULTIES, LANGUAGES } from '../../web/assets/js/core/schema.js';
import { MATCH_MODES, QUESTION_MODES, isMatch } from '../../web/assets/js/core/matching.js';
import { parseDeckText } from '../../web/assets/js/core/decks.js';
import '../../web/assets/js/core/math/kit.js';
import { DeckValidationError, ErrorCode } from '../../web/assets/js/core/errors.js';

const FIX = new URL('../fixtures/', import.meta.url);
const expected = JSON.parse(await readFile(new URL('expected.json', FIX), 'utf8'));
const read = async (rel) => JSON.parse(await readFile(new URL(rel, FIX), 'utf8'));

test('every invalid fixture gives exactly the issues the Python validator gives', async () => {
  const names = (await readdir(new URL('invalid/', FIX))).filter((f) => f.endsWith('.json'));
  assert.ok(names.length >= 20);
  for (const file of names) {
    const key = `invalid/${file.replace(/\.json$/, '')}`;
    try {
      validateDeck(await read(`invalid/${file}`));
      assert.fail(`${key} should be invalid`);
    } catch (err) {
      assert.ok(err instanceof DeckValidationError, key);
      assert.deepEqual(err.issues, expected[key], key);
    }
  }
});

test('every valid fixture normalises to exactly the Python result', async () => {
  for (const file of await readdir(new URL('valid/', FIX))) {
    const key = `valid/${file.replace(/\.json$/, '')}`;
    assert.deepEqual(validateDeck(await read(`valid/${file}`)), expected[key], key);
  }
});

test('uploads in any other format are refused, with a reason', async () => {
  const cases = {
    'legacy-ccna.json': ErrorCode.LEGACY_FORMAT,
    'legacy-quizmodel.json': ErrorCode.LEGACY_FORMAT,
    'random-json.json': ErrorCode.LEGACY_FORMAT,
    'broken.json': ErrorCode.IMPORT_FAILED,
  };
  for (const [file, code] of Object.entries(cases)) {
    const text = await readFile(new URL(`uploads/${file}`, FIX), 'utf8');
    assert.throws(
      () => parseDeckText(text, { fileName: file }),
      (e) => e.code === code && Boolean(e.hint),
      file,
    );
  }
});

test('limits, fields and enums match schema/deck.schema.json', async () => {
  const schema = JSON.parse(await readFile(new URL('../../schema/deck.schema.json', import.meta.url), 'utf8'));
  const q = schema.$defs.question.properties;
  assert.deepEqual(Object.keys(schema.properties), [...DECK_KEYS]);
  assert.deepEqual(Object.keys(q), [...QUESTION_KEYS]);
  assert.deepEqual(Object.keys(schema.$defs.choice.properties), [...CHOICE_KEYS]);
  assert.deepEqual(q.type.enum, [...QUESTION_TYPES]);
  assert.deepEqual(q.difficulty.enum, [...DIFFICULTIES]);
  assert.equal(schema.properties.questions.maxItems, LIMITS.maxQuestions);
  assert.equal(schema.properties.title.maxLength, LIMITS.maxTitle);
  assert.equal(schema.properties.description.maxLength, LIMITS.maxDescription);
  assert.equal(schema.properties.tags.maxItems, LIMITS.maxTags);
  assert.equal(schema.properties.tags.items.maxLength, LIMITS.maxTag);
  assert.equal(q.prompt.maxLength, LIMITS.maxPrompt);
  assert.equal(q.code.maxLength, LIMITS.maxCode);
  assert.equal(q.explanation.maxLength, LIMITS.maxExplanation);
  assert.equal(q.category.maxLength, LIMITS.maxCategory);
  assert.equal(q.choices.minItems, LIMITS.minChoices);
  assert.equal(q.choices.maxItems, LIMITS.maxChoices);
  assert.equal(schema.$defs.choice.properties.text.maxLength, LIMITS.maxChoiceText);
  assert.equal(q.shell.maxLength, LIMITS.maxShell);
  assert.equal(q.accept.maxItems, LIMITS.maxAccept);
  assert.equal(q.accept.items.maxLength, LIMITS.maxAcceptText);
  assert.deepEqual(q.match.enum, [...QUESTION_MODES]);
  assert.deepEqual(q.language.enum, [...LANGUAGES]);
});

test('typed answers are judged exactly as the Python matcher judges them', async () => {
  const cases = await read('matching.json');
  assert.ok(cases.length >= 30);
  assert.deepEqual(new Set(cases.map((c) => c.mode)), new Set(MATCH_MODES));
  for (const c of cases) {
    assert.equal(isMatch(c.input, c.accept, c.mode, c.caseSensitive, c), c.expected, JSON.stringify(c));
  }
});
