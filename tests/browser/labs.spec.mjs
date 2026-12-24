/** The labs and the two consoles that run on real data. */
import { test, expect, open, siteJson } from './helpers.mjs';

test('a lab from the first command to the report', async ({ page }) => {
  const lab = siteJson('labs/bash-basics.json');
  await open(page, 'terminal.html?lab=bash-basics');
  await page.locator('#open-terminal').click();
  const input = page.locator('#term-input');
  await input.fill('cat no');
  await input.press('Tab');
  await expect(input).toHaveValue('cat notes.txt ');
  await input.fill('nonsense');
  await input.press('Enter');
  await expect(page.locator('.term__screen')).toContainText('command not found');
  await input.fill(lab.objectives[0].accept[0]);
  await input.press('Enter');
  await expect(page.locator('.lab-progress')).toHaveText(`1/${lab.objectives.length} objectives`);

  await page.reload();
  await page.getByRole('button', { name: `Resume (1/${lab.objectives.length} done)` }).click();
  for (const objective of lab.objectives.slice(1)) {
    await input.fill(objective.accept[0]);
    await input.press('Enter');
  }
  await expect(page.locator('.results__score')).toHaveText('ROOT ACCESS');
  await expect(page.locator('.award')).toContainText('XP');
});

test('labs filter by area, system and exam', async ({ page }) => {
  const { labs } = siteJson('labs/index.json');
  await open(page, 'terminal.html?exam=ccnp');
  const cards = page.locator('#lab-list .lab-card');
  await expect(cards).toHaveCount(labs.filter((l) => l.tags.includes('ccnp')).length);
  await page.getByRole('combobox', { name: 'Exam' }).selectOption('');
  await page.getByRole('combobox', { name: 'System' }).selectOption('windows');
  await expect(cards).toHaveCount(labs.filter((l) => l.platform === 'windows').length);
  await expect(page.locator('#lab-list .section-title')).toHaveText(['Windows']);
});

test('the SQL console runs a query and checks an answer', async ({ page }) => {
  const [exercise] = siteJson('assets/sql/exercises.json').exercises;
  await open(page, `sql.html#${exercise.id}`);
  const sql = page.getByRole('textbox', { name: 'SQL' });
  await sql.fill('SELECT name FROM nowhere');
  await page.getByRole('button', { name: 'Run', exact: true }).click();
  await expect(page.locator('.sqlc__error')).toContainText('nowhere');
  await sql.fill(exercise.solution);
  await page.getByRole('button', { name: 'Check answer' }).click();
  await expect(page.locator('.verdict')).toContainText('ACCESS GRANTED');
});

test('a speed run starts, and a skip costs a life', async ({ page }) => {
  await open(page, 'speedrun.html');
  await page.locator('.lab-card a').first().click();
  await page.getByRole('button', { name: /^Start the clock/ }).click();
  await expect(page.locator('.run-task')).not.toBeEmpty();
  await page.getByRole('button', { name: /^Skip/ }).click();
  await expect(page.locator('.run-reply')).toContainText('One answer');
  await expect(page.locator('.run-hud')).toContainText('♥♥♡');
});

for (const sample of siteJson('assets/data/catalog.json').samples) {
  test(`the data dashboard opens ${sample.file}`, async ({ page }) => {
    await open(page, `data.html#${sample.id}`);
    await expect(page.locator('#file-title')).toHaveText(sample.title);
    await expect(page.locator('.dd-chart svg')).toBeVisible();
    await expect(page.locator('.dd-rows tbody tr').first()).toBeVisible();
  });
}
