/** Math: the tools page, typed math answers, and graphs that move. */
import { test, expect, open } from './helpers.mjs';

test('a line of math gives the answer, the steps and a graph, and has a link', async ({ page }) => {
  await open(page, 'math.html');
  await page.locator('#math-line').fill('2x + 3 = 11');
  await expect(page.locator('.math-read math')).toBeVisible();
  await page.keyboard.press('Enter');
  const card = page.locator('.math-result').first();
  await expect(card.getByRole('group', { name: 'Answer' })).toContainText('4');
  await expect(card.locator('li')).toHaveCount(2);
  await card.getByRole('button', { name: 'Draw the graph' }).click();
  await expect(card.getByRole('img', { name: /^The graph of y = 2x \+ 3 and y = 11/ })).toBeVisible();

  await page.reload();
  await expect(page.locator('#math-line')).toHaveValue('2x + 3 = 11');
  await expect(page.locator('.math-result')).toHaveCount(1);

  await page.locator('#math-line').fill('1/0');
  await page.keyboard.press('Enter');
  await expect(page.getByRole('alert')).toContainText("can't divide by zero");
});

test('every tool on the page works out its example', async ({ page }) => {
  await open(page, 'math.html');
  await page.locator('.math-topic').evaluateAll((all) => all.forEach((d) => (d.open = true)));
  const [total] = (await page.getByRole('heading', { name: /All \d+ tools/ }).textContent()).match(/\d+/);
  await expect(page.locator('.math-topic .chip')).toHaveCount(Number(total));
  const count = await page.locator('.math-topic .chip').count();
  expect(count).toBeGreaterThan(100);
  await page.locator('.math-topic .chip').evaluateAll((all) =>
    all.forEach((chip) => {
      chip.click();
      if (document.querySelector('.math-note')) throw new Error(chip.textContent);
    }),
  );
  await expect(page.locator('.math-result')).toHaveCount(30); // the newest ones
});

test('a graph follows its sliders and points', async ({ page }) => {
  await open(page, 'docs/math.html');
  const graph = page.locator('.graph').first();
  await expect(graph.locator('.graph__shows')).toHaveText('Slope = 1');
  await graph.getByRole('slider', { name: 'm' }).press('ArrowRight');
  await expect(graph.locator('.graph__shows')).toHaveText('Slope = 1.5');
  await graph.getByRole('button', { name: 'Reset' }).click();
  await expect(graph.locator('.graph__shows')).toHaveText('Slope = 1');
});

test('an inequality is solved in all its parts and drawn on a number line', async ({ page }) => {
  await open(page, 'math.html');
  await page.locator('#math-line').fill('-3 <= 2x + 1 < 7');
  await page.keyboard.press('Enter');
  const card = page.locator('.math-result').first();
  await expect(card.locator('li').first()).toContainText('all three parts');
  await card.getByRole('button', { name: 'Draw the graph' }).click();
  await expect(card.getByRole('img', { name: 'A number line that shows -2 <= x < 3.' })).toBeVisible();
  await expect(card.locator('.graph__end')).toHaveCount(2);
  await expect(card.locator('.graph__end--open')).toHaveCount(1);
});

const GRAPH = 'alt: Two points.\ndrag A = (0, 0) step 1\ndrag B = (3, 0) step 1\nsegment A B\nshow "Length" = dist(A, B)';

test('a math question with a graph is written, checked, saved and played', async ({ page }) => {
  await open(page, 'builder.html');
  await page.getByLabel('Title').fill('Math deck');
  await page.getByRole('button', { name: '+ Typed answer' }).click();
  await page.getByRole('button', { name: 'Delete question' }).first().click();
  await page.getByRole('textbox', { name: /^Question/ }).fill('Simplify $`\\frac{2}{4}`$.');
  await page.getByText('Graph or shape (optional)').click();
  await page.getByRole('textbox', { name: /^Graph/ }).fill('y = q');
  await expect(page.locator('.graph__problem')).toContainText('"q" is not known here');
  await page.getByRole('textbox', { name: /^Graph/ }).fill(GRAPH);
  await expect(page.locator('.graph__svg')).toBeVisible();
  await page.getByLabel('Matching').selectOption('math');
  await page.getByLabel('Written').selectOption('simplest');
  await page.getByLabel(/^Accepted answers/).fill('1/2');
  await page.getByRole('button', { name: 'Save & play' }).click();

  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('.prompt mfrac')).toBeVisible();
  const a = page.getByRole('button', { name: /^Point A/ });
  await a.press('ArrowUp');
  await expect(a).toHaveAccessibleName(/^Point A at \(0, 1\)/);
  await expect(page.locator('.graph__shows')).toHaveText('Length = 3.162');
  const box = await a.boundingBox();
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 100, box.y + box.height / 2, { steps: 3 });
  await page.mouse.up();
  await expect(a).not.toHaveAccessibleName(/^Point A at \(0,/);

  const input = page.locator('#typed-answer');
  for (const [typed, note] of [
    ['1/', 'missing'],
    ['2/4', 'simplest form'],
  ]) {
    await input.fill(typed);
    await input.press('Enter');
    await expect(page.locator('.math-note')).toContainText(note);
  }
  await input.fill('');
  await page.getByRole('button', { name: 'Fraction' }).click();
  await expect(input).toHaveValue('/');
  await input.fill('1/2');
  await input.press('Enter');
  await expect(page.locator('.verdict--ok')).toBeVisible();
});

test('every tool is listed, and a folded topic shows its tools when it opens', async ({ page }) => {
  await page.addInitScript(() => {
    if (location.search !== '?busy') return;
    window.requestIdleCallback = () => 1; // the quiet moment never comes
  });
  await open(page, 'math.html?busy');
  const topic = page.locator('.math-topic', { has: page.getByText('Geometry', { exact: true }) }).first();
  await expect(topic.locator('.chip')).toHaveCount(0);
  await topic.locator('summary').click();
  expect(await topic.locator('.chip').count()).toBeGreaterThan(5);

  await open(page, 'math.html');
  const [, total] = (await page.getByRole('heading', { name: /All \d+ tools/ }).textContent()).match(/(\d+)/);
  await expect(page.locator('.math-topic .chip')).toHaveCount(Number(total));
});
