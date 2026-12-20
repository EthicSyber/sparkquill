import { test } from 'node:test';
import assert from 'node:assert/strict';
import * as E from '../../web/assets/js/core/errors.js';

test('every subclass is a SparkQuillError with its own name and code', () => {
  const cases = [
    [E.InvalidArgumentError, E.ErrorCode.INVALID_ARGUMENT],
    [E.DeckLoadError, E.ErrorCode.DECK_FETCH_FAILED],
    [E.QuizStateError, E.ErrorCode.QUIZ_STATE],
    [E.StorageError, E.ErrorCode.STORAGE_UNAVAILABLE],
    [E.ImportExportError, E.ErrorCode.IMPORT_FAILED],
    [E.LegacyFormatError, E.ErrorCode.LEGACY_FORMAT],
    [E.RenderError, E.ErrorCode.RENDER_FAILED],
  ];
  for (const [Cls, code] of cases) {
    const err = new Cls('boom');
    assert.ok(err instanceof E.SparkQuillError);
    assert.ok(err instanceof Error);
    assert.equal(err.name, Cls.name);
    assert.equal(err.code, code);
    assert.ok(E.isSparkQuillError(err));
  }
});

test('codes can be overridden and are all unique and SQ_-prefixed', () => {
  assert.equal(new E.DeckLoadError('x', { code: E.ErrorCode.DECK_TIMEOUT }).code, 'SQ_DECK_TIMEOUT');
  const codes = Object.values(E.ErrorCode);
  assert.equal(new Set(codes).size, codes.length);
  assert.ok(codes.every((c) => c.startsWith('SQ_')));
  assert.ok(Object.isFrozen(E.ErrorCode));
});

test('wrapError keeps the cause and passes SparkQuillErrors through', () => {
  const original = new TypeError('bad');
  const wrapped = E.wrapError(original, E.DeckLoadError, 'Could not load');
  assert.ok(wrapped instanceof E.DeckLoadError);
  assert.equal(wrapped.cause, original);
  assert.equal(wrapped.message, 'Could not load');
  const sq = new E.QuizStateError('x');
  assert.equal(E.wrapError(sq, E.DeckLoadError), sq);
  assert.equal(E.wrapError('plain string').message, 'plain string');
});

test('DeckValidationError lists issues in userMessage and toJSON is serialisable', () => {
  const issues = Array.from({ length: 7 }, (_, i) => ({ path: `q[${i}]`, message: 'bad' }));
  const err = new E.DeckValidationError('Deck invalid.', issues, { cause: new Error('root') });
  assert.match(err.userMessage, /q\[0\]: bad/);
  assert.match(err.userMessage, /\+2 more/);
  const json = JSON.parse(JSON.stringify(err));
  assert.equal(json.code, 'SQ_DECK_INVALID');
  assert.equal(json.details.issues.length, 7);
  assert.equal(json.cause.message, 'root');
});

test('ensure throws the requested class only when the condition fails', () => {
  assert.doesNotThrow(() => E.ensure(true, E.InvalidArgumentError, 'nope'));
  assert.throws(() => E.ensure(0, E.InvalidArgumentError, 'nope'), E.InvalidArgumentError);
});

test('attempt returns [error, value] for sync and async work', async () => {
  assert.deepEqual(await E.attempt(() => 42), [null, 42]);
  const [err, value] = await E.attempt(async () => {
    throw new Error('x');
  }, E.ImportExportError);
  assert.ok(err instanceof E.ImportExportError);
  assert.equal(value, undefined);
});
