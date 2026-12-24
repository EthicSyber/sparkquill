/** Runs made from what you answered before: due today, weak spots and flagged questions. */
import { readFileSync } from 'node:fs';
import { test, expect, open, importDeck, answer, DECK } from './helpers.mjs';

const card = (page, kind) => page.locator(`[data-study="${kind}"]`);

test('misses become weak spots and come back the next day', async ({ page }) => {
  await page.clock.install({ time: new Date('2026-03-02T10:00:00') });
  await importDeck(page);
  await open(page, 'quizzes.html');
  for (const kind of ['due', 'weak', 'flagged']) await expect(card(page, kind)).toContainText('Nothing here now');

  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.locator('.choice, .terminal__input').first().waitFor();
  for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong: i < 2 });
  await open(page, 'quizzes.html');
  await expect(card(page, 'weak')).toContainText('2 questions');
  await expect(card(page, 'due')).toContainText('Nothing here now');

  // Three right answers in a row take a question off the list.
  for (let round = 1; round <= 3; round += 1) {
    await open(page, 'play.html?deck=study:weak');
    await page.getByRole('button', { name: 'Start run' }).click();
    await expect(page.locator('#stage .tags')).toContainText(DECK.title);
    await answer(page);
    await answer(page);
    await expect(page.locator('.results__score')).toHaveText('100%');
  }
  await page.getByRole('link', { name: 'Go again' }).click();
  await expect(page.locator('#stage')).toContainText('No weak spots right now');

  await page.clock.setFixedTime(new Date('2026-03-03T10:00:00'));
  await open(page, './');
  await page.getByRole('link', { name: '2 questions are due for review today' }).click();
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.locator('#q-prompt').waitFor();
  await answer(page);
  // A paused run keeps its questions, also the one that is no longer due.
  await open(page, 'play.html?deck=study:due');
  await expect(page.locator('#deck-meta')).toContainText('1 question ·');
  await page.getByRole('button', { name: 'Resume (1/2 answered)' }).click();
  await answer(page);
  await expect(page.locator('.results__score')).toHaveText('100%');
  await open(page, 'quizzes.html');
  await expect(card(page, 'due')).toContainText('Nothing here now');
});

test('flagged questions of different decks make one run', async ({ page }) => {
  await importDeck(page);
  for (const deck of [`custom:${DECK.id}`, 'python']) {
    await open(page, `play.html?deck=${deck}`);
    await page.getByRole('button', { name: 'Start run' }).click();
    await page.getByRole('button', { name: 'Flag' }).click();
  }
  await open(page, 'quizzes.html');
  await card(page, 'flagged').click();
  await expect(page.locator('#deck-title')).toHaveText('Flagged questions');
  await page.getByRole('combobox', { name: 'Deck' }).selectOption(DECK.title);
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.hud')).toContainText('1/1');
  await answer(page);
  await expect(page.getByRole('button', { name: 'Retry 1 flagged' })).toBeVisible();
});

test('statistics follow the runs, and the numbers can be saved', async ({ page }) => {
  const saved = async (name) => {
    const [file] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name }).click()]);
    expect(file.suggestedFilename()).toMatch(/^sparkquill-.*\d{4}-\d{2}-\d{2}\.csv$/);
    return readFileSync(await file.path(), 'utf8')
      .trimEnd()
      .split('\r\n');
  };
  await open(page, 'stats.html');
  await expect(page.locator('#stage')).toContainText('No numbers yet');

  const deck = { ...DECK, questions: DECK.questions.map((q, i) => ({ ...q, category: i < 2 ? 'Ports' : 'Shell' })) };
  await importDeck(page, deck);
  for (const wrong of [true, false]) {
    await open(page, `play.html?deck=custom:${DECK.id}`);
    await page.getByRole('button', { name: 'Start run' }).click();
    await page.locator('#q-prompt').waitFor();
    for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong });
  }
  expect(await saved('Save as CSV')).toHaveLength(5);

  await page.getByRole('link', { name: 'Statistics' }).click();
  await expect(page.locator('.stats')).toContainText('50%');
  await expect(page.locator('.stats')).toContainText(/2\s*runs/i);
  await page.locator('.viz__plot').press('End');
  await expect(page.locator('.viz__tip')).toContainText('100% 4 of 4 right');
  await page.getByRole('combobox', { name: 'Deck' }).selectOption(DECK.title);
  await expect(page.locator('.stats-bar')).toHaveCount(2);
  await page.getByRole('combobox', { name: 'Category' }).selectOption('Ports');
  await page.locator('.viz__plot').press('Home');
  await expect(page.locator('.viz__tip')).toContainText('0% 0 of 2 right');
  await page.getByText('Show the runs as a table').click();
  await expect(page.getByRole('table', { name: 'Runs, newest first' }).getByRole('row')).toHaveCount(3);
  const { wide, screen } = await page.evaluate(() => ({ wide: document.documentElement.scrollWidth, screen: window.innerWidth }));
  expect(wide).toBeLessThanOrEqual(screen);
  expect(await saved('Runs as CSV')).toHaveLength(3);
  expect(await saved('Questions as CSV')).toHaveLength(5);
});
