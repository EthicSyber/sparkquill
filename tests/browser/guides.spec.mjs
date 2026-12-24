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

test('a lab and an exam topic link their study guide', async ({ page }) => {
  await open(page, 'terminal.html?lab=cisco-nat-pat');
  await expect(page.locator('.guides').getByRole('link', { name: /^NAT and PAT/ })).toHaveAttribute('href', 'academy/networking-reference/nat-and-pat.html');
  await open(page, 'progress.html?exam=ccna');
  await page.locator('[id="topic-4.3"]').getByRole('link', { name: 'Guide: NAT and PAT' }).click();
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('NAT and PAT');
});

test('a deck without guides has no guide list', async ({ page }) => {
  await open(page, 'play.html?deck=osi-model');
  await expect(page.getByRole('button', { name: 'Start run' })).toBeVisible();
  await expect(page.locator('.guides')).toHaveCount(0);
});
