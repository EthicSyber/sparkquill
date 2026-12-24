/** Study guides on the decks they teach. */
import { test, expect, open } from './helpers.mjs';

test('a networking deck links its study guides, and a guide links back', async ({ page }) => {
  await open(page, 'play.html?deck=ccna-subnetting');
  const link = page.getByRole('link', { name: /^Subnetting/ });
  await expect(link).toHaveAttribute('href', 'academy/networking-reference/subnetting.html');
  await open(page, 'academy/networking-reference/subnetting.html');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Subnetting');
  await expect(page.getByRole('link', { name: /Subnetting and IP Addressing/ })).toHaveAttribute('href', '../../play.html?deck=ccna-subnetting');
});

test('a deck without guides has no guide list', async ({ page }) => {
  await open(page, 'play.html?deck=osi-model');
  await expect(page.getByRole('button', { name: 'Start run' })).toBeVisible();
  await expect(page.locator('.guides')).toHaveCount(0);
});
