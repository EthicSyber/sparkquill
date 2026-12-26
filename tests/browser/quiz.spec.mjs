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
  await expect(page.getByText('No decks match.')).toBeVisible();
  await page.getByLabel('Search decks').fill('');
  await expect(cards).toHaveCount(all);
  await page.getByRole('combobox', { name: 'Exam' }).selectOption('ccna');
  await expect.poll(() => cards.count()).toBeLessThan(all);
  await expect(cards.filter({ hasNot: page.locator('.tag--exam', { hasText: 'CCNA' }) })).toHaveCount(0);
  await page.getByRole('combobox', { name: 'Area' }).selectOption('switching');
  await expect(cards).toHaveCount(1);
  await expect(page).toHaveURL(/exam=ccna&area=switching/);
  await page.reload();
  await expect(cards).toHaveCount(1);
  await expect(cards).toContainText('Switching, VLANs and Spanning Tree');
  await page.getByRole('button', { name: 'Clear filters' }).click();
  await expect(cards).toHaveCount(all);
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
    const lockIn = page.getByRole('button', { name: 'Lock in' });
    if (await typed.count()) {
      await typed.fill('x');
      await page.keyboard.press('Enter');
    } else if (await page.locator('.order-item').count()) {
      await page.locator('.order-item').getByRole('button', { name: /down$/ }).first().press('Enter');
      await lockIn.press('Enter');
    } else if (await page.locator('.pair').count()) {
      for (const select of await page.locator('.pair select').all()) await select.press('ArrowDown');
      await lockIn.press('Enter');
    } else {
      await page.keyboard.press('1');
      await page.keyboard.press('Enter');
    }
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

test('an exam marks nothing until the end, and flagged questions can be reviewed', async ({ page }) => {
  await importDeck(page);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByLabel('Shuffle questions').uncheck();
  await expect(page.getByLabel('Exam minutes')).toBeHidden();
  await page.getByRole('radio', { name: /^Exam/ }).check();
  await expect(page.getByLabel('Exam minutes')).toHaveValue('5');
  await page.getByLabel('Exam minutes').fill('0');
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.form-error')).toContainText('from 1 to 600');
  await page.getByLabel('Exam minutes').fill('7');
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.hud')).toContainText(/Exam.*(7:00|6:5\d)/is);
  await expect(page.locator('.hud')).not.toContainText('Score');
  await page.keyboard.press('f');
  await expect(page.getByRole('button', { name: 'Flagged' })).toHaveAttribute('aria-pressed', 'true');
  for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong: i === 1, exam: true });

  await expect(page.locator('.results')).toContainText('EXAM COMPLETE');
  await expect(page.locator('.results')).toContainText('of 7:00');
  await expect(page.locator('.results__score')).toHaveText('75%');
  await expect(page.locator('.review').first()).toContainText('Flagged (1)');
  await page.getByRole('button', { name: 'Retry 1 flagged' }).click();
  await expect(page.locator('.hud')).toContainText('Score');
  await expect(page.getByRole('button', { name: 'Flagged' })).toBeVisible();
  await answer(page);
  await expect(page.locator('.results__score')).toHaveText('100%');
});

test('the exam clock runs on while the page is closed, and ends the exam', async ({ page }) => {
  await page.clock.install();
  await importDeck(page);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('radio', { name: /^Exam/ }).check();
  await page.getByRole('button', { name: 'Start run' }).click();
  await answer(page, { exam: true });
  await page.clock.fastForward(60_000);
  await page.reload();
  await page.getByRole('button', { name: /^Resume exam \(1\/4 answered/ }).click();
  await expect(page.locator('.hud')).toContainText(/3:5\d|4:00/);
  await page.clock.runFor(241_000);
  await expect(page.locator('.results')).toContainText('3 questions had no answer');
  await expect(page.locator('.results__score')).toHaveText('25%');

  await page.getByRole('button', { name: 'Run again' }).click();
  await page.locator('#q-prompt').waitFor();
  await open(page, 'quizzes.html');
  await page.clock.fastForward(600_000);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await expect(page.locator('.results__score')).toHaveText('0%');
});

test('an exam can be handed in early', async ({ page }) => {
  await importDeck(page);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('radio', { name: /^Exam/ }).check();
  await page.getByRole('button', { name: 'Start run' }).click();
  await answer(page, { exam: true });
  page.once('dialog', (dialog) => dialog.dismiss());
  await page.getByRole('button', { name: 'Hand in' }).click();
  await expect(page.locator('.hud')).toContainText('2/4');
  page.once('dialog', (dialog) => dialog.accept());
  await page.getByRole('button', { name: 'Hand in' }).click();
  await expect(page.locator('.results__score')).toHaveText('25%');
});

test('a quiz loads the math core and the question generator only when it needs them', async ({ page }) => {
  const loaded = () =>
    page.evaluate(() =>
      performance
        .getEntriesByType('resource')
        .map((e) => /core\/(math\/kit|generate)\.js/.exec(e.name)?.[1])
        .filter(Boolean)
        .sort(),
    );
  for (const [deck, parts] of [
    ['python', []],
    ['algebra-quiz', ['math/kit']],
    ['generate:subnetting', ['generate', 'math/kit']],
  ]) {
    await open(page, `play.html?deck=${deck}`);
    await expect(page.getByRole('button', { name: 'Start run' })).toBeVisible();
    expect(await loaded(), deck).toEqual(parts);
  }
});
