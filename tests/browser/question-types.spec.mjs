/** Ordering, matching and multi-line questions, in the player and in the deck builder. */
import { test, expect, open, importDeck, ARRANGE as DECK } from './helpers.mjs';

const items = (page) => page.locator('.order-item .choice__text');
const next = (page) => page.getByRole('button', { name: /^(Next question|View results)$/ }).click();

async function start(page) {
  await importDeck(page, DECK);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByText('Shuffle questions').click();
  await page.getByRole('button', { name: 'Start run' }).click();
}

test('answer every kind right, with the keyboard', async ({ page }) => {
  await start(page);
  const lockIn = page.getByRole('button', { name: 'Lock in' });
  await expect(lockIn).toBeDisabled();
  const right = ['One', 'Two', 'Three', 'Four'];
  for (const [to, text] of right.entries()) {
    for (let at = (await items(page).allInnerTexts()).indexOf(text); at > to; at -= 1) {
      await page.getByRole('button', { name: `Move ${text} up` }).press('Enter');
    }
  }
  await expect(items(page)).toHaveText(right);
  await lockIn.click();
  await expect(page.locator('.verdict')).toContainText('ACCESS GRANTED');
  await next(page);

  await page.getByLabel('Match for SSH').selectOption('22');
  await expect(lockIn).toBeDisabled();
  await page.getByLabel('Match for DNS').selectOption('53');
  await lockIn.click();
  await expect(page.locator('.verdict')).toContainText('ACCESS GRANTED');
  await next(page);

  const box = page.getByLabel('Your answer');
  await box.pressSequentially('int g0/1\n  no shut');
  await box.press('Enter');
  await expect(box).toHaveValue('int g0/1\n  no shut\n  ');
  await box.press('Control+Enter');
  await expect(page.locator('.verdict')).toContainText('ACCESS GRANTED');
  await next(page);

  await page.getByLabel('Your answer').fill('nmap');
  await page.getByRole('button', { name: 'Run' }).click();
  await expect(page.locator('.accepted')).toHaveText(/Example answer:\s*nmap -p-/);
  await next(page);
  await expect(page.locator('.results__score')).toHaveText('75%');
});

test('wrong answers show what was right, also after a reload and in the review', async ({ page }) => {
  await start(page);
  // Drag the first item to the end: with a random start this is right one time in many, so check either way.
  const before = await items(page).allInnerTexts();
  const grip = await page.locator('.order-item .drag-handle').first().boundingBox();
  const last = await page.locator('.order-item').last().boundingBox();
  await page.mouse.move(grip.x + 5, grip.y + 5);
  await page.mouse.down();
  await page.mouse.move(last.x + 20, last.y + last.height + 5, { steps: 5 });
  await page.mouse.up();
  await expect(items(page)).toHaveText([...before.slice(1), before[0]]);
  if ((await items(page).allInnerTexts())[0] === 'One') await page.getByRole('button', { name: 'Move One down' }).click();
  await page.getByRole('button', { name: 'Lock in' }).click();
  await expect(page.locator('.verdict')).toContainText('Correct order: One → Two → Three → Four');
  const given = await items(page).allInnerTexts();
  await page.reload();
  await page.getByRole('button', { name: /Resume/ }).click();
  await expect(items(page)).toHaveText(given);
  await expect(page.locator('.verdict')).toContainText('ACCESS DENIED');
  await next(page);

  await page.getByLabel('Match for SSH').selectOption('80');
  await page.getByLabel('Match for DNS').selectOption('53');
  await page.getByRole('button', { name: 'Lock in' }).click();
  await expect(page.locator('.pair.is-wrong .pair__right')).toContainText('22');
  await next(page);
  for (let i = 0; i < 2; i += 1) {
    await page.getByLabel('Your answer').fill('nope');
    await page.getByRole('button', { name: 'Run' }).click();
    await next(page);
  }
  const review = page.locator('.review');
  await review.getByText('Match the ports.').first().click();
  await expect(review).toContainText('SSH → 80; DNS → 53');
  await expect(review).toContainText('SSH → 22; DNS → 53');
});

test('the builder writes all of them', async ({ page }) => {
  await open(page, 'builder.html');
  await page.getByLabel('Title').fill('Made here');
  const card = page.locator('.q-card');
  const type = card.getByRole('combobox', { name: 'Type' });
  await card.locator('[name="prompt"]').fill('Sort them.');
  await type.selectOption('Put in order');
  for (const [i, text] of ['b', 'a', 'c'].entries()) await card.getByLabel(`Choice ${'ABC'[i]} text`).fill(text);
  await card.getByRole('button', { name: 'Remove choice D' }).click();
  await card.getByRole('button', { name: 'Move choice A down' }).click();
  await expect(card.getByLabel('Choice A text')).toHaveValue('a');
  await expect(card.locator('.live-issues')).toContainText('Ready');

  await type.selectOption('Match pairs');
  for (const [i, pair] of ['1', '2', '1'].entries()) await card.getByLabel(`What choice ${'ABC'[i]} goes with`).fill(pair);
  await card.getByLabel('Extra options').fill('3\n4');
  await expect(card.locator('.live-issues')).toContainText('Ready');

  await type.selectOption('Typed answer');
  await card.getByLabel('Accepted answers').fill('cd /tmp');
  await card.getByRole('combobox', { name: 'Lines' }).selectOption('Several lines');
  await card.getByLabel('Accepted answers').fill('cd /tmp\nls\n---\ncd /tmp\nls -a\n---');
  await card.getByLabel('Test an answer').fill('cd /tmp\n\nls  -a');
  await expect(card.locator('.try__out')).toHaveText('✓ accepted');
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByText('Saved "Made here"')).toBeVisible();
  const saved = await page.evaluate(() => JSON.parse(localStorage.getItem('sparkquill:v1:custom-decks') ?? '{}'));
  expect(JSON.stringify(saved)).toContain('cd /tmp\\nls -a');
});
