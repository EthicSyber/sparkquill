/** Sharing decks and labs: the Share dialog, and the page that opens what someone sent. */
import { readFile } from 'node:fs/promises';
import { test as base, expect, open, importDeck, answer, DECK } from './helpers.mjs';

const test = base.extend({ permissions: ['clipboard-read', 'clipboard-write'] });

const card = (page) => page.locator('#custom-grid .deck-card').filter({ hasText: DECK.title });
const saved = (page) => page.evaluate(() => JSON.parse(localStorage.getItem('sparkquill:v1:custom-decks') ?? '{}'));

/** Share the saved DECK from the quizzes page and copy the link. */
async function copyLink(page) {
  await importDeck(page);
  await open(page, 'quizzes.html');
  await card(page).getByRole('button', { name: 'Share' }).click();
  const dialog = page.getByRole('dialog', { name: `Share "${DECK.title}"` });
  await dialog.getByRole('button', { name: 'Copy link' }).click();
  await expect(dialog.getByText('✓ Copied')).toBeVisible();
  const link = await page.evaluate(() => navigator.clipboard.readText());
  expect(await dialog.getByLabel('Link', { exact: true }).inputValue()).toBe(link);
  return link;
}

/** Answer for GitHub. Everything else outside the site fails the test. */
const github = (page, url, body, status = 200) =>
  page.route(url, (route) =>
    route.fulfill({ status, body: typeof body === 'string' ? body : JSON.stringify(body), headers: { 'access-control-allow-origin': '*' } }),
  );

test('a shared link opens in another browser, without telling the server', async ({ page, browser, baseURL }) => {
  const link = await copyLink(page);
  const context = await browser.newContext({ baseURL });
  const friend = await context.newPage();
  const asked = [];
  friend.on('request', (r) => asked.push(r.url()));
  await open(friend, link);
  await expect(friend.getByRole('heading', { name: DECK.title })).toBeFocused();
  await expect(friend.getByText('4 questions: 1 multiple choice, 1 true or false, 1 select all that apply, 1 typed answer.')).toBeVisible();
  await friend.getByText('See the questions').click();
  await expect(friend.locator('.shared-item__list li')).toHaveCount(4);
  await expect(friend.locator('.shared-item')).not.toContainText('192.168.0.0/16');
  expect(await saved(friend)).toEqual({});
  expect(asked.filter((url) => url.includes('deck=') || !url.startsWith(baseURL))).toEqual([]);

  await friend.getByRole('button', { name: 'Save & start' }).click();
  await expect(friend.locator('#deck-title')).toHaveText(DECK.title);
  await friend.getByRole('button', { name: 'Start run' }).click();
  for (let i = 0; i < 4; i += 1) await answer(friend);
  await expect(friend.getByText('100%').first()).toBeVisible();
  await context.close();
});

test('a link to a deck you have, and to a different one with the same id', async ({ page }) => {
  const link = await copyLink(page);
  await open(page, link);
  await expect(page.getByText('✓ This deck is saved in your browser.')).toBeVisible();

  page.once('dialog', (dialog) => dialog.accept()); // overwrite the one with the same id
  await importDeck(page, { ...DECK, title: 'My own version' });
  await open(page, link);
  await expect(page.getByText('You already have a different deck with the id "browser-test": "My own version".')).toBeVisible();
  await page.getByRole('button', { name: 'Save as a copy' }).click();
  await expect(page.getByRole('heading', { name: `${DECK.title} (2)` })).toBeVisible();
  expect(Object.values(await saved(page)).map((d) => [d.id, d.title])).toEqual([
    ['browser-test', 'My own version'],
    ['browser-test-2', `${DECK.title} (2)`],
  ]);

  await page.reload();
  page.once('dialog', (dialog) => dialog.dismiss());
  await page.getByRole('button', { name: 'Replace mine' }).click();
  expect((await saved(page))['browser-test'].title).toBe('My own version');
  page.once('dialog', (dialog) => dialog.accept());
  await page.getByRole('button', { name: 'Replace mine' }).click();
  await expect(page.getByText('✓ This deck is saved in your browser.')).toBeVisible();
  expect((await saved(page))['browser-test'].title).toBe(DECK.title);
});

test('a link that was cut off says so, and a whole one can be pasted', async ({ page, expectedProblems }) => {
  expectedProblems.push(/\[SparkQuill\] SQ_SHARE_/);
  const link = await copyLink(page);
  await open(page, link.slice(0, -20));
  await expect(page.getByRole('alert').filter({ hasText: 'This link is damaged.' })).toBeVisible();
  const input = page.getByLabel('Link or address');
  await input.fill('https://example.org/deck.json');
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await expect(page.locator('#shared-problem')).toContainText("Decks and labs can't be opened from this address.");
  await input.fill(link);
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await expect(page.getByRole('heading', { name: DECK.title })).toBeVisible();
  await expect(page.locator('#shared-problem')).toBeEmpty();
});

test('text in a shared deck is only ever text', async ({ page }) => {
  const evil = '<img src=x onerror="document.title=\'owned\'"><script>document.title="owned"</script>';
  const deck = { ...DECK, title: evil, description: evil, questions: [{ ...DECK.questions[0], prompt: evil }] };
  await open(page, 'shared.html');
  await github(page, 'https://raw.githubusercontent.com/ada/quiz/main/evil.json', deck);
  await page.getByLabel('Link or address').fill('https://github.com/ada/quiz/blob/main/evil.json');
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await page.getByText('See the questions').click();
  await expect(page.locator('.shared-item__list')).toHaveText(evil);
  await expect(page.locator('#shared-item img, #shared-item script')).toHaveCount(0);
  await expect(page).not.toHaveTitle('owned');
});

const GIST = '0123456789abcdef0123456789abcdef';

test('a short link to a Gist waits for a click before it asks GitHub', async ({ page }) => {
  await importDeck(page);
  await page.getByRole('button', { name: 'Share', exact: true }).click();
  await page.getByText('A short link, with GitHub').click();
  const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: 'Download the deck file' }).click()]);
  const file = await readFile(await download.path(), 'utf8');
  await page.getByLabel('Address on GitHub').fill(`https://gist.github.com/ada/${GIST}`);
  await page.getByRole('button', { name: 'Make the link' }).click();
  const link = await page.locator('.share-short input').inputValue();
  expect(link).toMatch(/shared\.html#from=https%3A%2F%2Fgist\.github\.com%2F0123/);

  let asked = 0;
  await page.route(`https://api.github.com/gists/${GIST}`, (route) => {
    asked += 1;
    return route.fulfill({
      json: { files: { 'deck.json': { filename: 'deck.json', content: file, truncated: false } } },
      headers: { 'access-control-allow-origin': '*' },
    });
  });
  await open(page, link);
  await expect(page.getByRole('heading', { name: 'This one is on GitHub' })).toBeVisible();
  expect(asked).toBe(0);
  await page.getByRole('button', { name: 'Get it from GitHub' }).click();
  await expect(page.getByText('✓ This deck is saved in your browser.')).toBeVisible();
  expect(asked).toBe(1);
});

test('a file that is not on GitHub any more', async ({ page, expectedProblems }) => {
  expectedProblems.push(/404/, /SQ_DECK_NOT_FOUND/);
  await github(page, 'https://raw.githubusercontent.com/ada/quiz/main/gone.json', '404', 404);
  await open(page, 'shared.html#from=https%3A%2F%2Fraw.githubusercontent.com%2Fada%2Fquiz%2Fmain%2Fgone.json');
  await page.getByRole('button', { name: 'Get it from GitHub' }).click();
  await expect(page.getByRole('alert').filter({ hasText: 'GitHub has no public file at this address.' })).toBeVisible();
});

test('a deck that is too big for a link offers GitHub instead', async ({ page }) => {
  const words = Array.from({ length: 9000 }, (_, i) => ((i * 2654435761) >>> 0).toString(36));
  const questions = Array.from({ length: 30 }, (_, i) => ({ ...DECK.questions[1], id: `q${i}`, prompt: words.slice(i * 300, (i + 1) * 300).join(' ') }));
  await importDeck(page, { ...DECK, questions });
  await page.getByRole('button', { name: 'Share', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByText('is too big for a link')).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Copy link' })).toHaveCount(0);
  await expect(dialog.getByLabel('Address on GitHub')).toBeVisible();
});

const LAB = JSON.parse(await readFile(new URL('../../labs/bash-basics.json', import.meta.url), 'utf8'));
const savedLabs = (page) => page.evaluate(() => JSON.parse(localStorage.getItem('sparkquill:v1:custom-labs') ?? '{}'));

test('a lab travels in a link, and starts in the other browser', async ({ page, browser, baseURL }) => {
  await open(page, 'lab-builder.html');
  await page
    .locator('#lab-builder input[type=file]')
    .setInputFiles({ name: 'lab.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify({ ...LAB, id: 'my-lab' })) });
  await page.getByRole('button', { name: /^Save/ }).first().click();
  await open(page, 'terminal.html');
  await page.locator('#your-labs').getByRole('button', { name: 'Share' }).click();
  const dialog = page.getByRole('dialog', { name: `Share "${LAB.title}"` });
  await expect(dialog.getByText('Download the lab file')).toBeAttached();
  const link = await dialog.getByLabel('Link', { exact: true }).inputValue();
  expect(link).toContain('shared.html#lab=1.');

  const context = await browser.newContext({ baseURL });
  const friend = await context.newPage();
  await open(friend, link);
  await expect(friend.getByRole('heading', { name: LAB.title })).toBeFocused();
  await expect(friend.getByText(`Lab: Linux, bash, `)).toContainText(`${LAB.objectives.length} tasks`);
  await friend.getByText('See the tasks').click();
  await expect(friend.locator('.shared-item__list li')).toHaveText(LAB.objectives.map((o) => o.task));
  expect(await savedLabs(friend)).toEqual({});
  await friend.getByRole('button', { name: 'Save & start' }).click();
  await expect(friend.locator('#lab-title')).toHaveText(LAB.title);
  await friend.getByRole('button', { name: 'Open terminal' }).click();
  await expect(friend.locator('#term-input')).toBeVisible();

  // The same link again, then after the friend has changed the lab.
  await open(friend, link);
  await expect(friend.getByText('✓ This lab is saved in your browser.')).toBeVisible();
  await friend.evaluate(() => {
    const labs = JSON.parse(localStorage.getItem('sparkquill:v1:custom-labs'));
    labs['my-lab'].title = 'Changed';
    localStorage.setItem('sparkquill:v1:custom-labs', JSON.stringify(labs));
  });
  await friend.reload();
  await expect(friend.getByText('You already have a different lab with the id "my-lab": "Changed".')).toBeVisible();
  await friend.getByRole('button', { name: 'Save as a copy' }).click();
  await expect(friend.getByText('✓ This lab is saved in your browser.')).toBeVisible();
  expect(Object.keys(await savedLabs(friend))).toEqual(['my-lab', 'my-lab-2']);
  await context.close();
});

test('the lab builder shares, and a lab file opens from GitHub', async ({ page }) => {
  await open(page, 'lab-builder.html');
  await page
    .locator('#lab-builder input[type=file]')
    .setInputFiles({ name: 'lab.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(LAB)) });
  await page.getByRole('button', { name: 'Share', exact: true }).click();
  await expect(page.getByRole('dialog', { name: `Share "${LAB.title}"` }).getByLabel('Link', { exact: true })).toHaveValue(/#lab=1\./);
  await open(page, 'shared.html');
  const evil = '<img src=x onerror="document.title=\'owned\'">';
  await github(page, 'https://raw.githubusercontent.com/ada/quiz/main/lab.json', {
    ...LAB,
    title: evil,
    briefing: evil,
    objectives: [{ ...LAB.objectives[0], task: evil }],
  });
  await page.getByLabel('Link or address').fill('https://github.com/ada/quiz/blob/main/lab.json');
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  await page.getByText('Read the briefing').click();
  await page.getByText('See the tasks').click();
  await expect(page.locator('.shared-item__list')).toHaveText(evil);
  await expect(page.locator('#shared-item img')).toHaveCount(0);
  await expect(page).not.toHaveTitle('owned');
});

test('sharing and receiving each unlock an achievement', async ({ page }) => {
  const link = await copyLink(page);
  page.once('dialog', (dialog) => dialog.accept()); // overwrite the one with the same id
  await importDeck(page, { ...DECK, title: 'My own version' });
  await open(page, link);
  await page.getByRole('button', { name: 'Save as a copy' }).click();
  await open(page, 'achievements.html');
  const unlocked = await page.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('sparkquill:v1:profile')).achievements));
  expect(unlocked).toEqual(expect.arrayContaining(['site/dead-drop', 'site/inbound-connection']));
});
