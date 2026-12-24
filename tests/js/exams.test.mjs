/** Exam topics: progress, levels and the decks made from them. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createStore, loadProfile, saveProfile } from '../../web/assets/js/core/storage.js';
import { examDomains, examProgress, loadExam, loadExams, loadTopicDeck, newLevels, saveLevels, topicProgress } from '../../web/assets/js/core/exams.js';
import { recordAnswer } from '../../web/assets/js/core/study.js';
import { DeckLoadError, ExamTopicsError } from '../../web/assets/js/core/errors.js';

const memory = () => createStore({ backend: null });
const topic = (id, questions, labs) => ({ id, title: `Topic ${id}`, questions, ...(labs ? { labs } : {}) });
const EXAM = {
  id: 'ccna',
  name: 'CCNA',
  domains: [
    { id: '1', title: 'First', weight: 75, topics: [topic('1.1', { net: ['q1', 'q2', 'q3', 'q4', 'q5'] }, ['l1'])] },
    { id: '2', title: 'Second', weight: 25, topics: [topic('2.1', { net: ['q6'] })] },
    { id: 'base', title: 'Background', topics: [topic('base-x', { net: ['q7'] })] },
  ],
};
const card = (recent, box = 1) => ({ recent, box });
const all = (value) => ({ net: Object.fromEntries([1, 2, 3, 4, 5].map((n) => [`q${n}`, value])) });
const FIRST = EXAM.domains[0].topics[0];

test('a topic is covered when every question is answered and every lab is cleared', () => {
  assert.equal(topicProgress(FIRST, {}, []).level, 0);
  assert.equal(topicProgress(FIRST, all(card('0')), []).level, 0);
  const now = topicProgress(FIRST, all(card('0')), ['l1']);
  assert.deepEqual([now.covered, now.understood, now.level], [100, 0, 1]);
  // The lab alone counts as one of six things to do.
  assert.equal(topicProgress(FIRST, {}, ['l1', 'other']).covered, 16);
});

test('understanding needs the last answer right, mastering needs later days', () => {
  const four = all(card('01'));
  four.net.q5 = card('10');
  assert.equal(topicProgress(FIRST, four, ['l1']).level, 2);
  four.net.q4 = card('10');
  assert.equal(topicProgress(FIRST, four, ['l1']).level, 1);
  assert.equal(topicProgress(FIRST, all(card('111', 3)), ['l1']).level, 3);
  // Right answers without the lab are not enough.
  assert.equal(topicProgress(FIRST, all(card('111', 5)), []).level, 0);
});

test('names from Object are not mistaken for cards', () => {
  assert.equal(topicProgress(topic('x', { constructor: ['name'] }), {}, []).seen, 0);
});

test('the exam counts domains by weight and leaves the background out', () => {
  const now = examProgress(EXAM, all(card('1')), ['l1']);
  assert.equal(now.bars.covered, 75);
  assert.deepEqual([now.topics, now.reached, now.level], [2, [1, 1, 0], 0]);
  assert.deepEqual(
    now.domains.map((d) => [d.isAsked, d.level]),
    [
      [true, 2],
      [true, 0],
      [false, 0],
    ],
  );
  const flat = { ...EXAM, domains: EXAM.domains.map(({ weight, ...d }) => ({ ...d, was: weight })) };
  assert.equal(examDomains(flat).length, 3);
});

test('levels are saved once and never go down', () => {
  const store = memory();
  saveProfile(store, { ...loadProfile(store), cleared: ['l1'] });
  assert.equal(saveLevels(store, [EXAM]), null);
  for (const id of FIRST.questions.net) recordAnswer(store, 'net', id, true);
  const news = saveLevels(store, [EXAM]);
  assert.deepEqual(
    news.reached.map((t) => [t.key, t.level]),
    [['ccna/1.1', 2]],
  );
  assert.equal(news.award.xp, 75);
  assert.equal(loadProfile(store).topics['ccna/1.1'], 2);
  assert.equal(saveLevels(store, [EXAM]), null);
  assert.deepEqual(newLevels(EXAM, {}, [], { 'ccna/1.1': 2 }), []);
  assert.equal(examProgress(EXAM, {}, [], { 'ccna/1.1': 2 }).domains[0].topics[0].level, 2);
});

/** fetch over the repository's own files. */
const root = new URL('../../', import.meta.url);
const real = JSON.parse(readFileSync(new URL('exams/ccna.json', root), 'utf8'));
const deckIds = [...new Set(real.domains.flatMap((d) => d.topics.flatMap((t) => Object.keys(t.questions))))];
const index = {
  schema: 'sparkquill.exams/1',
  exams: [{ id: 'ccna', file: 'ccna.json', name: 'CCNA', title: 'Cisco CCNA', topics: 1, decks: deckIds, labs: [] }],
};
const catalog = {
  schema: 'sparkquill.catalog/1',
  decks: deckIds.map((id) => {
    const d = JSON.parse(readFileSync(new URL(`decks/${id}.json`, root), 'utf8'));
    return { id, file: `${id}.json`, title: d.title, description: d.description ?? '', tags: d.tags ?? [], count: d.questions.length };
  }),
};
const site = (changes = {}) => {
  const files = { 'exams/index.json': index, 'decks/index.json': catalog, ...changes };
  return async (url) => {
    const path = String(url).split('?')[0].replace(/^\.\//, '');
    const body = Object.hasOwn(files, path) ? JSON.stringify(files[path]) : readFileSync(new URL(path, root), 'utf8');
    return new Response(body, { status: 200, headers: { 'Content-Type': 'application/json' } });
  };
};

test('a topic and the whole exam can be played', async () => {
  const opts = { store: memory(), fetchImpl: site() };
  const one = await loadTopicDeck('topic:ccna/3.4', opts);
  assert.equal(one.title, 'HSRP and VRRP');
  assert.ok(one.questions.every((q) => q.id === `${q.source.deckId}/${q.source.id}`));
  const whole = await loadTopicDeck('exam:ccna', opts);
  assert.equal(whole.exam.minutes, 120);
  assert.deepEqual([...new Set(whole.questions.map((q) => q.category))].sort(), whole.exam.domains.map((d) => d.category).sort());
  await assert.rejects(loadTopicDeck('topic:ccna/nope', opts), DeckLoadError);
  await assert.rejects(loadTopicDeck('topic:nope/1.1', opts), DeckLoadError);
});

test('damaged lists are refused', async () => {
  await assert.rejects(loadExams({ fetchImpl: site({ 'exams/index.json': { exams: 1 } }) }), ExamTopicsError);
  await assert.rejects(loadExam('ccna', { fetchImpl: site({ 'exams/ccna.json': { ...real, domains: [{ topics: [{}] }] } }) }), ExamTopicsError);
});
