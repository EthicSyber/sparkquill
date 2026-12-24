/** Shared by the browser tests: `test` fails when a page logs an error, throws, or misses a file. */
import { test as base, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';

export { expect };

const site = new URL('../../_site/', import.meta.url);
/** A JSON file of the built site, e.g. siteJson('decks/index.json'). */
export const siteJson = (path) => JSON.parse(readFileSync(new URL(path, site), 'utf8'));

export const test = base.extend({
  /** Add a pattern for a problem the test causes on purpose. */
  expectedProblems: async ({}, use) => {
    await use([]);
  },
  page: async ({ page, expectedProblems }, use) => {
    const problems = [];
    page.on('pageerror', (err) => problems.push(`error: ${err.message}`));
    page.on('console', (msg) => {
      if (msg.type() === 'error') problems.push(`console: ${msg.text()}`);
    });
    page.on('response', (res) => {
      if (res.status() >= 400) problems.push(`${res.status()}: ${res.url()}`);
    });
    page.on('requestfailed', (req) => {
      // Leaving a page cancels what it was still loading.
      if (req.failure()?.errorText !== 'net::ERR_ABORTED') problems.push(`${req.failure()?.errorText}: ${req.url()}`);
    });
    await use(page);
    expect(
      problems.filter((p) => !expectedProblems.some((known) => known.test(p))),
      'problems the browser reported',
    ).toEqual([]);
  },
});

/** Open a page and wait until its script has finished setting it up. */
export async function open(page, path) {
  await page.goto(path);
  await expect(page.locator('html')).toHaveClass(/is-ready/);
}

/** A small deck with one question of each kind. */
export const DECK = {
  schema: 'sparkquill.deck/1',
  id: 'browser-test',
  title: 'Browser test deck',
  questions: [
    {
      id: 'q1',
      type: 'multiple-choice',
      prompt: 'Which port does HTTPS use?',
      choices: [
        { id: 'A', text: '443' },
        { id: 'B', text: '80' },
      ],
      answer: 'A',
    },
    {
      id: 'q2',
      type: 'true-false',
      prompt: 'SSH encrypts its traffic.',
      choices: [
        { id: 'A', text: 'True' },
        { id: 'B', text: 'False' },
      ],
      answer: 'A',
    },
    {
      id: 'q3',
      type: 'multi-select',
      prompt: 'Which two are private ranges?',
      choices: [
        { id: 'A', text: '10.0.0.0/8' },
        { id: 'B', text: '192.168.0.0/16' },
        { id: 'C', text: '8.8.8.0/24' },
      ],
      answer: ['A', 'B'],
    },
    { id: 'q4', type: 'command', prompt: 'Print the working folder.', accept: ['pwd'], shell: '$' },
  ],
};

/** What to pick or type for each question of DECK, right and wrong. */
const RIGHT = { q1: ['443'], q2: ['True'], q3: ['10.0.0.0/8', '192.168.0.0/16'], q4: 'pwd' };
const WRONG = { q1: ['80'], q2: ['False'], q3: ['8.8.8.0/24'], q4: 'ls' };

/** Answer the DECK question on screen and go on to the next. Returns its id. */
export async function answer(page, { wrong = false, exam = false } = {}) {
  const prompt = (await page.locator('#q-prompt').innerText()).trim();
  const { id } = DECK.questions.find((q) => q.prompt === prompt);
  const reply = (wrong ? WRONG : RIGHT)[id];
  if (typeof reply === 'string') await page.getByLabel('Your answer').fill(reply);
  else for (const text of reply) await page.locator('.choice').filter({ hasText: text }).click();
  if (exam) {
    await page.getByRole('button', { name: 'Next question' }).click();
    await expect(page.locator('.verdict')).toHaveCount(0);
    return id;
  }
  await page.getByRole('button', { name: /^(Lock in|Run)$/ }).click();
  await expect(page.locator('.verdict')).toContainText(wrong ? 'ACCESS DENIED' : 'ACCESS GRANTED');
  await page.getByRole('button', { name: /^(Next question|View results)$/ }).click();
  return id;
}

/** Bring DECK (or another deck) in through the builder and save it to this browser. */
export async function importDeck(page, deck = DECK) {
  await open(page, 'builder.html');
  await page.setInputFiles('#import-file', { name: `${deck.id}.json`, mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(deck)) });
  await expect(page.getByText(`Imported "${deck.title}"`)).toBeVisible();
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByText(`Saved "${deck.title}"`)).toBeVisible();
}

/** Every kind of question the player arranges, plus several lines and an example. */
export const ARRANGE = {
  schema: 'sparkquill.deck/1',
  id: 'arrange-test',
  title: 'Arrange test deck',
  questions: [
    {
      id: 'order',
      type: 'ordering',
      prompt: 'Sort them.',
      choices: ['One', 'Two', 'Three', 'Four'].map((text, i) => ({ id: 'ABCD'[i], text })),
      answer: ['A', 'B', 'C', 'D'],
    },
    {
      id: 'match',
      type: 'matching',
      prompt: 'Match the ports.',
      choices: [
        { id: 'A', text: 'SSH', pair: '22' },
        { id: 'B', text: 'DNS', pair: '53' },
      ],
      decoys: ['80'],
    },
    {
      id: 'block',
      type: 'command',
      prompt: 'Turn the port on.',
      accept: ['interface g0/1\nno shutdown'],
      match: 'abbrev',
      language: 'cisco-ios',
      multiline: true,
    },
    { id: 'scan', type: 'command', prompt: 'Scan it.', accept: ['nmap +(-p-|-p1-65535)'], match: 'regex', example: 'nmap -p-' },
  ],
};
