/** Back up everything in one browser and restore it in another. */
import { test, expect, open, importDeck, answer, DECK } from './helpers.mjs';

test('study data moves to another browser', async ({ page, browser, baseURL }) => {
  await importDeck(page);
  const play = `play.html?deck=custom:${DECK.id}`;
  await open(page, play);
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.getByRole('button', { name: 'Flag' }).click();
  for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong: i === 0 });
  await expect(page.locator('.results__score')).toHaveText('75%');
  await open(page, play);
  await page.getByRole('button', { name: 'Start run' }).click();
  await answer(page); // and leave this run paused

  await open(page, './');
  const [backup] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Back up' }).click()]);
  const other = await browser.newContext({ baseURL });
  const fresh = await other.newPage();
  await open(fresh, './');
  await expect(fresh.locator('#recent')).toContainText('Nothing yet');
  await fresh.setInputFiles('#backup-import', await backup.path());
  await expect(fresh.locator('.toast--success')).toContainText('1 quiz run, 4 memory cards, 1 flag, 1 paused run, 1 deck');
  await expect(fresh.locator('#recent')).toContainText(DECK.title);
  await fresh.setInputFiles('#backup-import', await backup.path());
  await expect(fresh.locator('.toast--success').last()).toContainText('Nothing new in this backup');

  await open(fresh, 'quizzes.html');
  await expect(fresh.locator('[data-study="flagged"]')).toContainText('1 question');
  await expect(fresh.locator('[data-study="weak"]')).toContainText('1 question');
  await open(fresh, play);
  await fresh.getByRole('button', { name: 'Resume (1/4 answered)' }).click();
  await expect(fresh.locator('#q-prompt')).toBeVisible();
  await other.close();
});
