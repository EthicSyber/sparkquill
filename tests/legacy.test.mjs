import { test } from 'node:test';
import assert from 'node:assert/strict';
import { convertLegacy, detectFormat, splitPromptAndCode } from '../site/assets/js/core/legacy.js';
import { validateDeck } from '../site/assets/js/core/schema.js';
import { LegacyFormatError } from '../site/assets/js/core/errors.js';

const ccna = {
  Q1: { type: 'Multiple Choice', category: 'Routing Table', text: 'Which route wins?\n\nR1# show ip route\nO  10.0.0.0/8', choices: { A: 'O', B: 'S' }, answer_key: 'A', difficulty: 'Expert', explanation: 'Longest match.' },
  Q2: { type: 'True | False', category: 'Routing', text: 'Routers drop unknown packets.', choices: { A: 'True', B: 'False' }, answer_key: 'A', difficulty: 'Entry', explanation: '' },
  Q3: { type: 'Multiple Choice', category: 'OSPF', text: 'Pick two.', choices: { A: 'a', B: 'b', C: 'c' }, answer_key: 'B, C', difficulty: 'Intermediate', explanation: '' },
};
const flask = [
  { type: 'multiple choice', difficulty: 'easy', category: 'http_response_codes', 'sub-category': 'Informational', question: 'Continue?', correct_answer: '100', answers: ['200 OK', '100 Continue'] },
  { type: 'multiple choice', difficulty: 'easy', category: 'x', question: 'Auth?', correct_answer: '401 Unathorized', answers: ['400 Bad Request', '401 Unauthorized', '400 Bad Request'] },
  { type: 'boolean', difficulty: 'easy', category: 'x', question: 'RAM is memory.', correct_answer: 'True', answers: ['False', 'True'] },
];

test('detects formats', () => {
  assert.equal(detectFormat(ccna), 'ccna');
  assert.equal(detectFormat(flask), 'flask');
  assert.equal(detectFormat({ schema: 'sparkquill.deck/1' }), 'sparkquill');
  assert.equal(detectFormat({ hello: 1 }), null);
  assert.throws(() => convertLegacy({ hello: 1 }, { title: 'x' }), LegacyFormatError);
});

test('converts CCNA_STUDY files, including exhibits and "choose two"', () => {
  const { deck, fixes } = convertLegacy(ccna, { title: 'CCNA test' });
  const v = validateDeck(deck);
  assert.equal(v.id, 'ccna-test');
  assert.equal(v.questions[0].code, 'R1# show ip route\nO  10.0.0.0/8');
  assert.equal(v.questions[0].prompt, 'Which route wins?');
  assert.equal(v.questions[0].difficulty, 'expert');
  assert.equal(v.questions[1].type, 'true-false');
  assert.equal(v.questions[2].type, 'multi-select');
  assert.deepEqual(v.questions[2].answer, ['B', 'C']);
  assert.ok(fixes.length >= 2);
});

test('converts the Flask Quiz format and repairs known data bugs', () => {
  const { deck, fixes } = convertLegacy(flask, { title: 'HTTP' });
  const v = validateDeck(deck);
  const text = (q) => q.choices.find((c) => c.id === q.answer).text;
  assert.equal(text(v.questions[0]), '100 Continue');
  assert.equal(text(v.questions[1]), '401 Unauthorized');
  assert.equal(v.questions[1].choices.length, 2);
  assert.equal(v.questions[2].type, 'true-false');
  assert.deepEqual(v.questions[2].choices.map((c) => c.text), ['True', 'False']);
  assert.equal(v.questions[0].category, 'Informational');
  assert.equal(fixes.length, 3);
});

test('exhibit splitting keeps trailing question paragraphs in the prompt', () => {
  const r = splitPromptAndCode('Design this:\n\n- VLAN 10: 60 hosts\n- WAN: 2 hosts\n\nWhich rule applies?');
  assert.equal(r.prompt, 'Design this:\n\nWhich rule applies?');
  assert.equal(r.code, '- VLAN 10: 60 hosts\n- WAN: 2 hosts');
  assert.deepEqual(splitPromptAndCode('Just a question?'), { prompt: 'Just a question?', code: '' });
  assert.equal(splitPromptAndCode('Intro\n\nWhich one?').code, '');
});
