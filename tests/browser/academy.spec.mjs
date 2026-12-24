/** Lessons: search, run an example, mark as done, notes, and a backup of it all. */
import { test, expect, open } from './helpers.mjs';

const LESSON = 'academy/javascript/j02-values-and-types.html';

test('search finds a lesson by its text', async ({ page }) => {
  await open(page, 'academy.html');
  await page.getByLabel('Search every lesson and reference page').fill('list comprehension');
  await expect(page.locator('#search-results a').first()).toBeVisible();
  await page.locator('#search-results a').first().click();
  await expect(page).toHaveURL(/\/academy\/[a-z-]+\//);
});

test('an example runs in its sandbox', async ({ page }) => {
  await open(page, LESSON);
  const block = page.locator('[data-run="js"]').first();
  await block.getByRole('button', { name: 'Edit' }).click();
  await block.locator('.code__editor').fill("console.log('sum', 40 + 2); try { localStorage.length } catch { console.log('no storage') }");
  await block.getByRole('button', { name: 'Run' }).click();
  await expect(block.getByRole('log')).toContainText('sum 42');
  await expect(block.getByRole('log')).toContainText('no storage');
});

test('done marks and notes are kept, and a backup restores them', async ({ page, browser, baseURL }) => {
  await open(page, LESSON);
  await page.getByRole('button', { name: 'Mark as done' }).click();
  await expect(page.locator('.toast--success')).toContainText('XP');
  await page.locator('#note-text').fill('Use **const** first.');
  await page.getByRole('button', { name: 'Save note' }).click();
  await page.reload();
  await expect(page.getByRole('button', { name: /^Done/ })).toBeVisible();
  await expect(page.locator('[data-notes] strong').filter({ hasText: 'const' })).toBeVisible();

  await open(page, './');
  const [backup] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Back up' }).click()]);
  const other = await browser.newContext({ baseURL });
  const fresh = await other.newPage();
  await open(fresh, './');
  await fresh.setInputFiles('#backup-import', await backup.path());
  await expect(fresh.locator('.toast--success')).toContainText('1 new note');
  await open(fresh, LESSON);
  await expect(fresh.getByRole('button', { name: /^Done/ })).toBeVisible();
  await other.close();
});

test('a page preview can be as wide as a phone, or fill the screen', async ({ page }) => {
  await open(page, 'academy/web-templates/b00-from-ugly-to-good.html');
  const block = page.locator('[data-run="html"]').last();
  await block.getByRole('button', { name: 'Run' }).click();
  const wrap = block.locator('.run-output__wrap');
  const phone = block.getByRole('button', { name: 'Phone width' });
  const wide = (await wrap.boundingBox()).width;
  await phone.click();
  await expect(phone).toHaveAttribute('aria-pressed', 'true');
  expect((await wrap.boundingBox()).width).toBe(Math.min(390, wide));
  await phone.click();
  expect((await wrap.boundingBox()).width).toBe(wide);

  await block.getByRole('button', { name: 'Full screen' }).click();
  await expect(wrap.locator('iframe')).toHaveJSProperty('clientHeight', page.viewportSize().height);
  await page.evaluate(() => document.exitFullscreen());
  await expect.poll(async () => (await wrap.boundingBox()).width).toBe(wide);
});

test('links in a page preview scroll or say where they go, and the page is in standards mode', async ({ page }) => {
  await open(page, 'academy/web-templates/b11-a-whole-site.html');
  const block = page.locator('[data-run="html"]').last();
  await block.getByRole('button', { name: 'Run' }).click();
  const preview = block.locator('iframe').contentFrame().locator('iframe').contentFrame();
  await preview.getByRole('link', { name: 'Plan a visit' }).click();
  await expect(block).toContainText('This link goes to visit.html');
  await preview.locator('.skip').evaluate((link) => link.click());
  await expect(preview.locator('#content:target')).toHaveCount(1);
  expect(await preview.locator('html').evaluate(() => document.compatMode)).toBe('CSS1Compat');
});
