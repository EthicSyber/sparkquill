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

const prompts = (page) =>
  page
    .locator('.q-card__about')
    .allTextContents()
    .then((all) => all.map((t) => t.trim()));
const ORDER = DECK.questions.map((q) => q.prompt);

test('undo and redo, with the buttons and the keyboard', async ({ page }) => {
  await importDeck(page);
  const undo = page.getByRole('button', { name: 'Undo' });
  const redo = page.getByRole('button', { name: 'Redo' });
  await expect(redo).toBeDisabled();
  const title = page.getByLabel('Title');
  await title.press('End');
  await title.pressSequentially(' two');
  await page.getByRole('button', { name: 'Delete question' }).nth(1).click();
  await expect(page.locator('.q-card')).toHaveCount(3);
  await undo.click();
  await expect(page.locator('.q-card')).toHaveCount(4);
  await title.focus();
  await page.keyboard.press('ControlOrMeta+z');
  await expect(title).toHaveValue(DECK.title);
  await expect(title).toBeFocused();
  await page.keyboard.press('ControlOrMeta+Shift+z');
  await expect(title).toHaveValue(`${DECK.title} two`);
  await redo.click();
  await expect(page.locator('.q-card')).toHaveCount(3);

  // Undo past a save, then save again: still the same deck, so nothing asks to overwrite it.
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await undo.click();
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByText(/^Saved "/)).toHaveCount(3);
});

test('questions move by dragging and with the buttons', async ({ page }) => {
  await importDeck(page);
  expect(await prompts(page)).toEqual(ORDER);
  const handles = page.locator('.drag-handle');
  await handles.first().scrollIntoViewIfNeeded();
  const from = await handles.first().boundingBox();
  await page.mouse.move(from.x + 5, from.y + 10);
  await page.mouse.down();
  const last = await page.locator('.q-card').nth(2).boundingBox();
  await page.mouse.move(from.x + 5, last.y + last.height - 4, { steps: 5 });
  await expect(page.locator('.drop-line')).toBeVisible();
  await page.mouse.up();
  await expect.poll(() => prompts(page)).toEqual([ORDER[1], ORDER[2], ORDER[0], ORDER[3]]);
  await expect(page.locator('.drop-line, .is-sorting')).toHaveCount(0);

  // The button keeps the focus while the question travels, and hands it on at the end of the list.
  const up = page.locator('.q-card').nth(2).getByRole('button', { name: 'Move up' });
  await up.focus();
  await page.keyboard.press('Enter');
  await page.keyboard.press('Enter');
  await expect.poll(() => prompts(page)).toEqual(ORDER);
  await expect(page.locator('.q-card').first().getByRole('button', { name: 'Move down' })).toBeFocused();

  // Escape drops a drag.
  await page.mouse.move(from.x + 5, from.y + 10);
  await handles.first().hover();
  await page.mouse.down();
  await page.mouse.move(from.x + 5, from.y + 400, { steps: 3 });
  await page.keyboard.press('Escape');
  await page.mouse.up();
  expect(await prompts(page)).toEqual(ORDER);
});

test('cards fold, a long deck opens folded, and a problem unfolds its card', async ({ page }) => {
  await open(page, 'builder.html?from=python');
  const bodies = page.locator('.q-card__body');
  await expect(bodies).toHaveCount(0);
  const card = page.locator('.q-card').nth(1);
  await card.locator('.q-card__fold').click();
  await expect(bodies).toHaveCount(1);
  await expect(card.locator('.q-card__fold')).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth), 'the cards fit the screen').toBeLessThanOrEqual(0);
  await page.getByRole('textbox', { name: /^Question/ }).fill('');
  await expect(card.locator('.q-card__left')).toHaveText('1 left');
  await page.getByRole('button', { name: 'Fold all', exact: true }).click();
  await expect(bodies).toHaveCount(0);
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(bodies).toHaveCount(1);
  await expect(card).toHaveClass(/is-invalid/);
});

test('the last keystroke is kept when you leave at once', async ({ page }) => {
  await open(page, 'builder.html');
  await page.getByLabel('Title').fill('Typed and gone');
  await page.goto('about.html');
  await open(page, 'builder.html');
  await expect(page.getByLabel('Title')).toHaveValue('Typed and gone');
});
