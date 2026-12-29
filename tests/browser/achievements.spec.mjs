/** Achievements: a lesson, a lab and an exercise unlock them, and the page shows what is left. */
import { test, expect, open, siteJson } from './helpers.mjs';

const index = siteJson('achievements/index.json');
const total = index.sets.reduce((n, s) => n + s.achievements.length, 0);

/** Save what a visitor did before the page opens. */
const saveProfile = (page, profile) => page.evaluate((p) => localStorage.setItem('sparkquill:v1:profile', JSON.stringify({ version: 1, ...p })), profile);

test('a lesson unlocks its achievement, and the track and the page show it', async ({ page }) => {
  await open(page, 'academy/kql-hunting/k02-the-stolen-account.html');
  await page.getByRole('button', { name: 'Mark as done' }).click();
  await expect(page.locator('.achievement-award')).toContainText('Impossible travel');
  await page.locator('.achievement-award').getByRole('link', { name: 'All achievements' }).click();
  await expect(page.locator('.achievement-total')).toContainText(`1 of ${total} unlocked`);
  await expect(page.locator('.achievement-award')).toHaveCount(0); // only once
  await page.getByRole('combobox', { name: /^Show/ }).selectOption('unlocked');
  await expect(page.locator('.achievement-set .achievement')).toHaveCount(1);
  await page.locator('.achievement-set').getByRole('link', { name: 'K2: The stolen account' }).click();
  await expect(page).toHaveURL(/k02-the-stolen-account/);
  await open(page, 'academy/kql-hunting/');
  await expect(page.locator('.achievement.is-unlocked')).toContainText('Impossible travel');
  await expect(page.locator('.need', { hasText: 'Finish every lesson' })).toContainText('1/13');
});

test('clearing a lab unlocks its achievement', async ({ page }) => {
  const lab = siteJson('labs/linux-pipes-and-text.json');
  await open(page, `terminal.html?lab=${lab.id}`);
  await page.locator('#open-terminal').click();
  const line = page.locator('#term-input');
  for (const goal of lab.objectives) {
    await line.fill(goal.accept[0]);
    await line.press('Enter');
  }
  await expect(page.locator('.achievement-award')).toContainText('Grep operator');
});

test('work done before counts, and a link opens its set', async ({ page }) => {
  await open(page, 'achievements.html');
  await saveProfile(page, { cleared: ['linux-pipes-and-text', 'bash-basics'] });
  await open(page, 'achievements.html?again#linux-labs');
  await expect(page.locator('.achievement-award')).toContainText('Grep operator');
  await expect(page.locator('#linux-labs')).toHaveAttribute('open', '');
  await expect(page.getByRole('heading', { name: 'Close to unlocking' })).toBeVisible();
  await expect(page.locator('.achievements').first()).toContainText('Initial access');
});

test('a set gets its cards when it opens, and the rest follow in a quiet moment', async ({ page }) => {
  const [first, second] = index.sets;
  const cards = (id) => page.locator(`[id="${id}"] .achievement`);
  await page.addInitScript(() => {
    if (location.search !== '?busy') return;
    window.requestIdleCallback = () => 1; // the quiet moment never comes
    window.cancelIdleCallback = () => {};
  });
  await open(page, 'achievements.html?busy');
  await expect(page.locator('.achievement-set')).toHaveCount(index.sets.length);
  await expect(page.locator('.achievement')).toHaveCount(0);
  await page.locator(`[id="${first.id}"] > summary`).click();
  await expect(cards(first.id)).toHaveCount(first.achievements.length);
  await page.locator(`[id="${second.id}"] > summary`).press('Enter');
  await expect(cards(second.id)).toHaveCount(second.achievements.length);
  await page.locator(`[id="${first.id}"] > summary`).click();
  await page.locator(`[id="${first.id}"] > summary`).click();
  await expect(cards(first.id)).toHaveCount(first.achievements.length); // not twice

  await open(page, 'achievements.html');
  await expect(page.locator('.achievement-set .achievement')).toHaveCount(total);
  await page.getByRole('combobox', { name: /^Show/ }).selectOption('unlocked');
  await page.getByRole('combobox', { name: /^Show/ }).selectOption('locked');
  await expect(page.locator('.achievement-set .achievement')).toHaveCount(total);
});
