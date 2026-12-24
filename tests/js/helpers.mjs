import { DECK_SCHEMA } from '../../web/assets/js/core/schema.js';

/** A small valid deck for tests. Override fields as needed. */
export function sampleDeck(overrides = {}) {
  return {
    schema: DECK_SCHEMA,
    id: 'sample',
    title: 'Sample deck',
    questions: [
      {
        id: 'q1',
        type: 'multiple-choice',
        prompt: 'Layer 3 of OSI?',
        choices: [
          { id: 'A', text: 'Network' },
          { id: 'B', text: 'Transport' },
          { id: 'C', text: 'Session' },
        ],
        answer: 'A',
        category: 'OSI',
        difficulty: 'entry',
        explanation: 'Routing lives at layer 3.',
      },
      {
        id: 'q2',
        type: 'true-false',
        prompt: 'Switches flood unknown unicast.',
        choices: [
          { id: 'A', text: 'True' },
          { id: 'B', text: 'False' },
        ],
        answer: 'A',
        category: 'Switching',
        difficulty: 'intermediate',
      },
      {
        id: 'q3',
        type: 'multi-select',
        prompt: 'Pick the routing protocols.',
        choices: [
          { id: 'A', text: 'OSPF' },
          { id: 'B', text: 'EIGRP' },
          { id: 'C', text: 'STP' },
        ],
        answer: ['A', 'B'],
        category: 'Routing',
        difficulty: 'expert',
      },
    ],
    ...overrides,
  };
}

/** Minimal in-memory Storage implementation. */
export class FakeStorage {
  constructor() {
    this.map = new Map();
  }
  getItem(k) {
    return this.map.has(k) ? this.map.get(k) : null;
  }
  setItem(k, v) {
    this.map.set(k, String(v));
  }
  removeItem(k) {
    this.map.delete(k);
  }
  get length() {
    return this.map.size;
  }
  key(i) {
    return [...this.map.keys()][i] ?? null;
  }
}
