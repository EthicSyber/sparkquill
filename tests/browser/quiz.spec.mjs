/** Finding a deck, playing it, stopping half way and coming back. */
import { test, expect, open, importDeck, answer, DECK } from './helpers.mjs';

test('the library filters by text and by tag', async ({ page }) => {
  await open(page, 'quizzes.html');
  const cards = page.locator('#deck-grid .deck-card');
  const all = await cards.count();
  await page.getByLabel('Search decks').fill('python');
  await expect.poll(() => cards.count()).toBeLessThan(all);
  await expect(cards.first()).toContainText(/python/i);
  await page.getByLabel('Search decks').fill('no deck has this');
  await expect(page.getByText('No decks match that search.')).toBeVisible();
  await page.getByLabel('Search decks').fill('');
  await expect(cards).toHaveCount(all);
  const tag = page.locator('#tag-bar').getByRole('button', { name: '#ccna', exact: true });
  await tag.click();
  await expect(tag).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => cards.count()).toBeLessThan(all);
  await expect(cards.filter({ hasNotText: '#ccna' })).toHaveCount(0);
});

test('a full run: every kind of question, the score, and another go at the misses', async ({ page }) => {
  await importDeck(page);
  await open(page, 'quizzes.html');
  await page.locator('#custom-grid').getByRole('link', { name: 'Start' }).click();
  await page.getByRole('button', { name: 'Start run' }).click();
  for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong: i === 1 });
  await expect(page.locator('.results__score')).toHaveText('75%');
  await expect(page.locator('.review__item')).toHaveCount(1);
  await expect(page.locator('.award')).toContainText('XP');
  await page.getByRole('button', { name: 'Retry 1 missed' }).click();
  await answer(page);
  await expect(page.locator('.results__score')).toHaveText('100%');
  await expect(page.getByText('Flawless run')).toBeVisible();

  await page.getByRole('link', { name: 'All quizzes', exact: true }).click();
  await expect(page.locator('#custom-grid .deck-card__score')).toHaveText('Best 100% · Last 100% · 2 runs');
  await open(page, './');
  await expect(page.locator('#recent')).toContainText(DECK.title);
});

test('a run is still there after closing the page', async ({ page }) => {
  await importDeck(page);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('button', { name: 'Start run' }).click();
  await answer(page);
  const prompt = await page.locator('#q-prompt').innerText();
  await page.reload();
  await page.getByRole('button', { name: 'Resume (1/4 answered)' }).click();
  await expect(page.locator('.hud')).toContainText('2/4');
  await expect(page.locator('.hud')).toContainText('Score 1');
  await expect(page.locator('#q-prompt')).toHaveText(prompt);
  await open(page, 'quizzes.html');
  await expect(page.locator('#custom-grid').getByRole('link', { name: 'Resume' })).toBeVisible();
});

test('a published deck plays with the keyboard alone', async ({ page }) => {
  await open(page, 'play.html?deck=web-dev');
  await page.getByRole('button', { name: 'Start run' }).press('Enter');
  for (let n = 1; n <= 3; n += 1) {
    await expect(page.locator('.hud')).toContainText(`${n}/`);
    const typed = page.getByLabel('Your answer');
    if (await typed.count()) await typed.fill('x');
    else await page.keyboard.press('1');
    await page.keyboard.press('Enter');
    await expect(page.locator('.verdict')).toBeVisible();
    await page.keyboard.press('Enter');
  }
});

test('a timed question ends when the clock does', async ({ page }) => {
  await page.clock.install();
  await importDeck(page, { ...DECK, questions: [{ ...DECK.questions[3], timeLimit: 10, lesson: 'The `pwd` command prints where you are.' }] });
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.getByRole('button', { name: 'Start the clock (10s)' }).click();
  await page.clock.runFor(11_000);
  await expect(page.locator('.verdict')).toContainText('TIME OUT');
});

test('an unknown deck is explained', async ({ page, expectedProblems }) => {
  expectedProblems.push(/404/, /\[SparkQuill\] SQ_/);
  await open(page, 'play.html?deck=no-such-deck');
  await expect(page.locator('.fault')).toContainText('ERR::SQ_');
  await expect(page.getByRole('link', { name: 'Back to home' })).toBeVisible();
});

test('a published question can be reported, a deck of your own not', async ({ page }) => {
  await open(page, 'play.html?deck=sysrecon-linux');
  await page.getByLabel('Lesson before each question').uncheck();
  await page.getByRole('button', { name: 'Start run' }).click();
  const report = page.getByRole('link', { name: /^Report a problem with this question/ });
  await expect(report).toHaveCount(0);
  const typed = page.getByLabel('Your answer');
  if (await typed.count()) await typed.fill('x');
  else await page.locator('.choice').first().click();
  await page.getByRole('button', { name: /^(Lock in|Run)$/ }).click();
  await expect(report).toHaveAttribute('href', /^https:\/\/github\.com\/EthicSyber\/sparkquill\/issues\/new\?title=.*sysrecon-linux/);

  await importDeck(page);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.locator('.choice, .terminal__input').first().waitFor();
  for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong: true });
  await expect(page.locator('.review__item')).toHaveCount(4);
  await expect(report).toHaveCount(0);
});
