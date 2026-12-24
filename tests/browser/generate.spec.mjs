/** Endless practice: every run has new questions, and a paused or flagged one comes back as it was. */
import { test, expect, open } from './helpers.mjs';

const prompt = (page) => page.locator('#q-prompt').innerText();

test('a generated run can be typed, paused, flagged and played again', async ({ page }) => {
  await open(page, 'quizzes.html');
  await page
    .locator('#endless-cards')
    .getByRole('link', { name: /Endless binary and hex/ })
    .click();
  await expect(page.locator('#deck-meta')).toContainText('New questions every run');
  await page.getByRole('combobox', { name: 'Questions' }).selectOption('10');
  await page.getByRole('combobox', { name: 'Category' }).selectOption('Powers of two');
  await page.getByRole('combobox', { name: 'Answers' }).selectOption('Typed only');
  await page.getByRole('button', { name: 'Start run' }).click();

  const answer = async () => String(2 ** Number(/power of (\d+)/.exec(await prompt(page))[1]));
  await page.getByRole('button', { name: 'Flag' }).click();
  const first = await prompt(page);
  await page.getByLabel('Your answer').fill('1');
  await page.getByRole('button', { name: 'Run' }).click();
  await expect(page.locator('.verdict')).toContainText('ACCESS DENIED');
  await expect(page.locator('.explanation')).toContainText('double');
  await expect(page.locator('.review-note')).toHaveCount(0); // nothing to remember: the numbers won't come back

  await page.reload();
  await page.getByRole('button', { name: 'Resume (1/10 answered)' }).click();
  expect(await prompt(page)).toBe(first);
  await page.getByRole('button', { name: 'Next question' }).click();
  for (let i = 2; i <= 10; i += 1) {
    await page.getByLabel('Your answer').fill(await answer());
    await page.getByRole('button', { name: 'Run' }).click();
    await expect(page.locator('.verdict')).toContainText('ACCESS GRANTED');
    await page.getByRole('button', { name: /^(Next question|View results)$/ }).click();
  }
  await expect(page.locator('.results__score')).toHaveText('90%');
  await page.getByRole('button', { name: 'New questions' }).click();
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.hud')).toContainText('1/20');

  await open(page, 'quizzes.html');
  await expect(page.locator('[data-study="weak"]')).toContainText('Nothing here now');
  await page.locator('[data-study="flagged"]').click();
  await page.getByRole('button', { name: 'Start run' }).click();
  expect(await prompt(page)).toBe(first);
  await open(page, 'stats.html');
  await expect(page.locator('#stage')).toContainText('Endless binary and hex');
});

test('settings with no questions say so, and an exam of new questions works', async ({ page }) => {
  await open(page, 'play.html?deck=generate:subnetting');
  await page.getByRole('combobox', { name: 'Difficulty' }).selectOption('Expert');
  await page.getByRole('combobox', { name: 'Category' }).selectOption('Host ranges');
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.form-error')).toContainText('No questions match those settings');
  await page.getByRole('combobox', { name: 'Difficulty' }).selectOption('Any');
  await page.getByRole('combobox', { name: 'Answers' }).selectOption('Multiple choice only');
  await page.getByRole('radio', { name: /Exam/ }).check();
  await expect(page.getByLabel('Exam minutes')).toHaveValue('24');
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.locator('.choice').first().click();
  await page.getByRole('button', { name: 'Next question' }).click();
  await expect(page.locator('.hud')).toContainText('2/20');
  await expect(page.locator('.verdict')).toHaveCount(0);
});
