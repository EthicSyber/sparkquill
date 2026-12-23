/** The deck builder: write, check, save, export, import. */
import { readFile } from 'node:fs/promises';
import { test, expect, open, importDeck, DECK } from './helpers.mjs';

test('a new deck is checked, saved and playable', async ({ page }) => {
  await open(page, 'builder.html');
  await page.getByLabel('Title').fill('My first deck');
  await expect(page.getByLabel('Deck id')).toHaveValue('my-first-deck');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.locator('.q-card')).toHaveClass(/is-invalid/);

  await page.getByRole('textbox', { name: /^Question/ }).fill('What does DNS turn a name into?');
  for (const [i, text] of ['An IP address', 'A MAC address', 'A port', 'A route'].entries()) await page.getByLabel(`Choice ${'ABCD'[i]} text`).fill(text);
  await page.getByLabel('Mark choice A as correct').check();
  await page.getByRole('button', { name: 'Save & play' }).click();
  await expect(page).toHaveURL(/play\.html\?deck=custom/);
  await expect(page.locator('#deck-title')).toHaveText('My first deck');
});

test('an unfinished draft survives a reload', async ({ page }) => {
  await open(page, 'builder.html');
  await page.getByLabel('Title').fill('Half done');
  await page.getByRole('button', { name: '+ Typed answer' }).click();
  await expect(page.locator('#draft-status')).toContainText('Draft autosaved');
  await page.reload();
  await expect(page.getByLabel('Title')).toHaveValue('Half done');
  await expect(page.locator('.q-card')).toHaveCount(2);
});

test('an exported deck imports as the same deck', async ({ page }) => {
  await importDeck(page);
  const [file] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Export JSON' }).click()]);
  expect(file.suggestedFilename()).toBe('browser-test.json');
  const exported = JSON.parse(await readFile(await file.path(), 'utf8'));
  delete exported.$schema;
  expect(exported).toEqual(DECK);
});

test('a file that is not a deck is refused, and the draft stays', async ({ page, expectedProblems }) => {
  expectedProblems.push(/\[SparkQuill\] SQ_/);
  await open(page, 'builder.html');
  await page.getByLabel('Title').fill('Keep me');
  for (const text of ['not json', '{"questions": []}', JSON.stringify({ ...DECK, extra: 1 })]) {
    await page.setInputFiles('#import-file', { name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from(text) });
    await expect(page.locator('.toast--error').last()).toBeVisible();
  }
  await expect(page.locator('.toast--error')).toHaveCount(3);
  await expect(page.getByLabel('Title')).toHaveValue('Keep me');
});

test('a published deck can be remixed, and a saved one deleted', async ({ page }) => {
  await open(page, 'builder.html?from=python');
  await expect(page.getByLabel('Deck id')).toHaveValue('python-remix');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByText(/^Saved "/)).toBeVisible();
  await open(page, 'quizzes.html');
  page.once('dialog', (dialog) => dialog.accept());
  await page.locator('#custom-grid').getByRole('button', { name: 'Delete' }).click();
  await expect(page.getByText('Nothing here yet.')).toBeVisible();
});
