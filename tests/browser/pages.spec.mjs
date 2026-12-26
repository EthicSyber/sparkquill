/** Every page opens: its script runs to the end, nothing is missing, and it fits the screen. */
import { readdirSync } from 'node:fs';
import { test, expect, open, siteJson } from './helpers.mjs';

const site = new URL('../../_site/', import.meta.url);
const APART = ['404.html', 'runner.html']; // self-contained, tested on their own
const pages = readdirSync(site).filter((f) => f.endsWith('.html') && !APART.includes(f));
const academy = readdirSync(new URL('academy/', site), { withFileTypes: true })
  .filter((d) => d.isDirectory())
  .map((d) => d.name);

async function check(page, path) {
  await open(page, path);
  await expect(page.locator('h1')).toBeVisible();
  await expect(page.locator('.fault, .loading')).toHaveCount(0);
  await expect(page.locator('main')).not.toBeEmpty();
  // An address without the stamp can be answered from the cache of an older version (see build.stamp_assets).
  const scripts = await page.evaluate(() =>
    performance
      .getEntriesByType('resource')
      .filter((e) => ['script', 'link'].includes(e.initiatorType) && /\.(js|css)\b/.test(e.name))
      .map((e) => e.name),
  );
  expect(scripts.length).toBeGreaterThan(2);
  expect(scripts.filter((url) => !url.includes('/vendor/') && !/\?v=[0-9a-f]{12}$/.test(url))).toEqual([]);
  const { wide, screen } = await page.evaluate(() => ({ wide: document.documentElement.scrollWidth, screen: window.innerWidth }));
  expect(wide, 'the page scrolls sideways').toBeLessThanOrEqual(screen);
}

for (const file of pages) {
  test(`${file} opens`, async ({ page }) => {
    await check(page, file === 'play.html' ? 'play.html?deck=python' : file);
  });
}

for (const file of readdirSync(new URL('docs/', site)).filter((f) => f.endsWith('.html'))) {
  test(`docs/${file} opens`, async ({ page }) => {
    await check(page, `docs/${file}`);
    for (const picture of await page.locator('.doc-picture img').all()) {
      await picture.scrollIntoViewIfNeeded();
      await expect.poll(() => picture.evaluate((img) => img.naturalWidth)).toBeGreaterThan(0);
    }
  });
}

test('every doc is two clicks from the home page', async ({ page }) => {
  await open(page, './');
  await page.locator('main').getByRole('link', { name: /^Docs/ }).click();
  await expect(page).toHaveURL(/docs\.html$/);
  for (const [name, heading] of [
    ['Build your first deck', 'Build your first deck'],
    ['Share a deck or lab', 'Share a deck or lab'],
    ['Python API', 'Python API'],
  ]) {
    await page.locator('main').getByRole('link', { name }).click();
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(heading);
    await page.goBack();
  }
});

// Every lesson and reference page, on a phone: long code and wide tables are what breaks them.
for (const section of academy) {
  test(`every page of academy/${section} opens`, async ({ page, isMobile }) => {
    test.setTimeout(120_000);
    const files = readdirSync(new URL(`academy/${section}/`, site));
    for (const file of isMobile ? files : files.slice(0, 2)) {
      await test.step(file, () => check(page, `academy/${section}/${file}`));
    }
  });
}

test('the menu opens and closes', async ({ page, isMobile }) => {
  await open(page, './');
  const button = page.getByRole('button', { name: 'Menu' });
  const labs = page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Labs' });
  if (isMobile) {
    await expect(labs).toBeHidden();
    await button.click();
    await page.keyboard.press('Escape');
    await expect(labs).toBeHidden();
    await button.click();
  } else await expect(button).toBeHidden();
  await page.getByRole('button', { name: 'Color theme' }).click();
  await expect(page.getByRole('dialog', { name: 'Color theme' })).toBeVisible();
  await page.keyboard.press('Escape');
  await labs.click();
  await expect(page).toHaveURL(/terminal\.html$/);
});

// These two open one page for each lab or deck, so their time limit grows with the site.
const limitFor = (count) => 30_000 + count * 1_000;

test('every lab is listed and opens', async ({ page }) => {
  const { labs } = siteJson('labs/index.json');
  test.setTimeout(limitFor(labs.length));
  await open(page, 'terminal.html');
  await expect(page.locator('a[href*="terminal.html?lab="]')).toHaveCount(labs.length);
  for (const lab of labs) {
    await open(page, `terminal.html?lab=${lab.id}`);
    await expect(page.locator('#lab-title')).toHaveText(lab.title);
    await expect(page.locator('#open-terminal')).toBeVisible();
  }
});

test('every deck is listed and opens', async ({ page }) => {
  const { decks } = siteJson('decks/index.json');
  test.setTimeout(limitFor(decks.length));
  await open(page, 'quizzes.html');
  await expect(page.locator('#deck-grid .deck-card')).toHaveCount(decks.length);
  for (const deck of decks) {
    await open(page, `play.html?deck=${deck.id}`);
    await expect(page.locator('#deck-title')).toHaveText(deck.title);
    await expect(page.getByRole('button', { name: 'Start run' })).toBeVisible();
  }
});

test('a missing page shows the 404 page with a way home', async ({ page, baseURL, expectedProblems }) => {
  expectedProblems.push(/404/);
  // The 404 page works out the way home from a github.io address, so give it one.
  await page.route('https://ethicsyber.github.io/sparkquill/**', async (route) => {
    const response = await route.fetch({ url: route.request().url().replace('https://ethicsyber.github.io/sparkquill/', baseURL) });
    await route.fulfill({ response });
  });
  const response = await page.goto('https://ethicsyber.github.io/sparkquill/no/such/page');
  expect(response.status()).toBe(404);
  await expect(page.getByRole('heading', { name: 'Signal lost' })).toBeVisible();
  await page.getByRole('link', { name: 'Back to home' }).click();
  await expect(page).toHaveURL('https://ethicsyber.github.io/sparkquill/');
  await expect(page.locator('html')).toHaveClass(/is-ready/);
});

test.describe('a page whose script cannot start says so', () => {
  const notice = (page) => page.getByRole('alert').filter({ hasText: 'This page did not finish loading' });

  test('when a file does not arrive', async ({ page, expectedProblems }) => {
    expectedProblems.push(/ERR_FAILED/);
    let broken = true;
    await page.route('**/core/lab.js*', (route) => (broken ? route.abort() : route.continue()));
    await page.goto('terminal.html');
    await expect(notice(page)).toHaveCount(1);
    broken = false;
    await notice(page).getByRole('button', { name: 'Reload' }).click();
    await expect(page.locator('html')).toHaveClass(/is-ready/);
    await expect(notice(page)).toHaveCount(0);
  });

  test('when two versions are mixed', async ({ page, expectedProblems }) => {
    expectedProblems.push(/does not provide an export/);
    await page.route('**/core/lab.js*', async (route) => {
      const response = await route.fetch();
      await route.fulfill({ response, body: (await response.text()).replaceAll('export ', '') });
    });
    await page.goto('terminal.html');
    await expect(notice(page)).toHaveCount(1);
  });
});
