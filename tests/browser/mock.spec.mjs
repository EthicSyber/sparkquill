/** Mock exams in the player, and their fields in the builder. */
import { test, expect, open } from './helpers.mjs';

test('a mock exam says what it asks, runs on the clock and reports by domain', async ({ page }) => {
  await open(page, 'play.html?deck=security-plus');
  await expect(page.locator('.mock-plan')).toBeHidden();
  await page.getByRole('radio', { name: /^Mock exam/ }).check();
  await expect(page.getByLabel('Difficulty')).toBeHidden();
  await expect(page.locator('.mock-plan li').first()).toContainText('General Security Concepts 16%');
  const counts = (await page.locator('.mock-plan strong').allInnerTexts()).map(Number);
  const total = counts.reduce((a, b) => a + b, 0);
  await expect(page.getByLabel('Exam minutes')).toHaveValue(String(total)); // 90 questions in 90 minutes
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.hud')).toContainText(`1/${total}`);
  page.on('dialog', (d) => d.accept());
  await page.getByRole('button', { name: /hand in/i }).click();
  await expect(page.locator('.results__eyebrow')).toHaveText('MOCK EXAM COMPLETE');
  await expect(page.locator('.results')).toContainText('General Security Concepts');
  await page.getByRole('button', { name: 'Run again' }).click();
  await expect(page.locator('.hud')).toContainText(`1/${total}`);
});

test('switching back from the mock exam brings the other settings back', async ({ page }) => {
  await open(page, 'play.html?deck=ejpt');
  await page.getByRole('radio', { name: /^Mock exam/ }).check();
  await page.getByRole('radio', { name: /^Exam/ }).check();
  await expect(page.getByLabel('Difficulty')).toBeVisible();
  await expect(page.locator('.mock-plan')).toBeHidden();
  await open(page, 'play.html?deck=python');
  await expect(page.getByRole('radio', { name: /^Mock exam/ })).toHaveCount(0);
});

test('the builder keeps and checks the exam of a deck', async ({ page }) => {
  await open(page, 'builder.html?from=ejpt');
  const domains = page.getByLabel('Domains');
  await expect(domains).toHaveValue(/Assessment Methodologies = 25/);
  await domains.fill('Assessment Methodologies = 60\nNowhere = 40');
  const save = page.getByRole('button', { name: 'Save', exact: true });
  await save.click();
  await expect(page.locator('.deck-meta')).toContainText('no question has the category "Nowhere"');
  await domains.fill('Assessment Methodologies = 60%\nHost & Network Auditing = 40');
  await save.click();
  await expect(page.getByText(/^Saved "/)).toBeVisible();
  const saved = await page.evaluate(() => Object.values(JSON.parse(localStorage.getItem('sparkquill:v1:custom-decks')))[0].exam);
  expect(saved.domains[0]).toEqual({ category: 'Assessment Methodologies', weight: 60 });
});
