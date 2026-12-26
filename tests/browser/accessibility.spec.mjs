/** axe on every kind of page and on the states a visitor moves through. No violations of any severity are allowed. */
import { readFile } from 'node:fs/promises';
import { readdirSync } from 'node:fs';
import AxeBuilder from '@axe-core/playwright';
import { test as base, expect, open, importDeck, answer, ARRANGE, DECK } from './helpers.mjs';

// Things that move or fade in would be measured half way.
const test = base.extend({ contextOptions: { reducedMotion: 'reduce' } });

async function audit(page, state) {
  const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze();
  const found = violations.flatMap((v) => v.nodes.map((n) => `${v.impact} ${v.id}: ${n.target.join(' ')} (${n.failureSummary.split('\n')[1]?.trim()})`));
  expect.soft(found, state).toEqual([]);
}

const site = new URL('../../_site/', import.meta.url);
const pages = readdirSync(site).filter((f) => f.endsWith('.html') && !['runner.html', 'play.html'].includes(f));

for (const file of pages) {
  test(`${file} is accessible`, async ({ page }) => {
    if (file === '404.html') await page.goto(file);
    else await open(page, file);
    await audit(page, file);
  });
}

for (const file of readdirSync(new URL('docs/', site)).filter((f) => f.endsWith('.html'))) {
  test(`docs/${file} is accessible`, async ({ page }) => {
    await open(page, `docs/${file}`);
    await audit(page, file);
  });
}

for (const path of [
  'javascript/',
  'javascript/j02-values-and-types',
  'html-css/h02-text-and-meaning',
  'web-templates/b03-colour-and-a-landing-page',
  'web-templates/b08-find-it-fast-a-documentation-page',
  'algebra/al06-letters-on-both-sides',
  'geometry/ge09-the-angles-of-a-triangle',
  'python-reference/',
  'kql-reference/joins-lookup-and-union',
  'networking-reference/',
  'linux-reference/',
  'linux-reference/how-a-command-line-is-read',
  'networking-reference/spanning-tree',
  'docs/how-to-learn-here',
]) {
  test(`academy/${path} is accessible`, async ({ page }) => {
    await open(page, `academy/${path}`);
    await audit(page, path);
  });
}

/** Play the whole DECK, every other answer wrong. `look` runs on each question before it is answered. */
async function play(page, look = async () => {}) {
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('button', { name: 'Start run' }).click();
  for (let i = 0; i < DECK.questions.length; i += 1) {
    await look(`question ${i + 1}`);
    await answer(page, { wrong: i % 2 === 0 });
  }
  await expect(page.locator('.results__score')).toBeVisible();
}

/** Play it as an exam, with one wrong answer. */
async function playExam(page, look = async () => {}) {
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('radio', { name: /^Exam/ }).check();
  await look('exam setup');
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.getByRole('button', { name: 'Flag' }).click();
  await look('exam question');
  for (let i = 0; i < DECK.questions.length; i += 1) await answer(page, { wrong: i === 0, exam: true });
  await expect(page.locator('.results__score')).toBeVisible();
}

// Three tests, because an audit takes up to two seconds and each test has its own time limit.
test('a quiz is accessible from setup to results', async ({ page }) => {
  await importDeck(page);
  await audit(page, 'builder with a deck');
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await audit(page, 'setup');
  await play(page, (state) => audit(page, state));
  await audit(page, 'results');
});

test('an exam is accessible from setup to results', async ({ page }) => {
  await importDeck(page);
  await play(page);
  await playExam(page, (state) => audit(page, state));
  await audit(page, 'exam results');
});

test('the library, study cards and statistics are accessible after a few runs', async ({ page }) => {
  test.slow(); // the library grows with every deck
  await importDeck(page);
  await play(page);
  await playExam(page);
  await open(page, 'quizzes.html');
  await audit(page, 'study cards with questions');
  await open(page, 'play.html?deck=study:due');
  await audit(page, 'nothing due');
  await open(page, 'stats.html');
  await page.getByText('Show the runs as a table').click();
  await audit(page, 'statistics');
  await open(page, 'quizzes.html');
  await audit(page, 'library with a deck of your own');
});

test('a lab is accessible from briefing to report', async ({ page }) => {
  await open(page, 'terminal.html?lab=bash-basics');
  await audit(page, 'briefing');
  await page.locator('#open-terminal').click();
  for (const line of ['pwd', 'nonsense', 'hint']) {
    await page.locator('#term-input').fill(line);
    await page.locator('#term-input').press('Enter');
  }
  await audit(page, 'terminal');
  await page.getByRole('button', { name: 'End lab' }).click();
  await audit(page, 'report');
});

test('a speed run, an SQL answer and an open data file are accessible', async ({ page }) => {
  await open(page, 'speedrun.html?ladder=git');
  await audit(page, 'speed run briefing');
  await page.getByRole('button', { name: /^Start the clock/ }).click();
  await audit(page, 'speed run');
  await open(page, 'sql.html');
  await page.getByRole('button', { name: 'Run', exact: true }).click();
  await audit(page, 'SQL result');
  await open(page, 'data.html#ssh-attack');
  await expect(page.locator('.dd-chart svg')).toBeVisible();
  await audit(page, 'data file');
});

test('math is accessible: the tools, a graph to move and a typed answer', async ({ page }) => {
  await open(page, 'math.html#solve(x^2 = 2)');
  await page.getByRole('button', { name: 'Draw the graph' }).click();
  await expect(page.locator('.graph__svg')).toBeVisible();
  await audit(page, 'math tools');
  await open(page, 'docs/math.html');
  await expect(page.getByRole('slider').first()).toBeVisible();
  await audit(page, 'math guide');
  await open(page, 'play.html?deck=generate:equations');
  await page.getByLabel('Answers').selectOption('typed');
  await page.getByRole('button', { name: 'Start run' }).click();
  await page.locator('#typed-answer').fill('x = 1/2');
  await audit(page, 'math question');
  await page.keyboard.press('Enter');
  await audit(page, 'math answer');
});

test('an error message is accessible', async ({ page, expectedProblems }) => {
  expectedProblems.push(/404/, /\[SparkQuill\] SQ_/);
  await open(page, 'play.html?deck=no-such-deck');
  await audit(page, 'fault');
});

test('ordering, matching and multi-line questions are accessible', async ({ page }) => {
  await importDeck(page, ARRANGE);
  await audit(page, 'builder');
  await open(page, `play.html?deck=custom:${ARRANGE.id}`);
  await page.getByText('Shuffle questions').click();
  await page.getByRole('button', { name: 'Start run' }).click();
  const next = async (state) => {
    await audit(page, `${state}, answered`);
    await page.getByRole('button', { name: 'Next question' }).click();
  };
  await audit(page, 'ordering');
  await page
    .getByRole('button', { name: /^Move .* down$/ })
    .first()
    .click();
  await page.getByRole('button', { name: 'Lock in' }).click();
  await next('ordering');
  await audit(page, 'matching');
  for (const select of await page.locator('.pair select').all()) await select.selectOption('80');
  await page.getByRole('button', { name: 'Lock in' }).click();
  await next('matching');
  await audit(page, 'several lines');
  await page.locator('textarea').fill('interface g0/1\nshutdown');
  await page.getByRole('button', { name: 'Run' }).click();
  await next('several lines');
});

test('the mock exam setup is accessible', async ({ page }) => {
  await open(page, 'play.html?deck=ceh');
  await page.getByRole('radio', { name: /^Mock exam/ }).check();
  await audit(page, 'mock exam setup');
});

test('a question with a picture is accessible, and the picture loads', async ({ page }) => {
  const { questions } = await (await page.request.get('decks/ccna-switching.json')).json();
  const { id, image } = questions.find((q) => q.image);
  await page.addInitScript((q) => {
    localStorage.setItem('sparkquill:v1:flags', JSON.stringify({ 'ccna-switching': [q] }));
  }, id);
  await open(page, 'play.html?deck=study:flagged');
  await page.getByRole('button', { name: 'Start run' }).click();
  const img = page.getByRole('img', { name: image.alt });
  await expect(img).toBeVisible();
  await expect.poll(() => img.evaluate((el) => el.naturalWidth)).toBeGreaterThan(100);
  await audit(page, 'question with a picture');
});

test('sharing, and opening what was shared, is accessible', async ({ page }) => {
  await importDeck(page);
  await page.getByRole('button', { name: 'Share', exact: true }).click();
  await page.getByText('A short link, with GitHub').click();
  await page.getByLabel('Address on GitHub').fill('https://github.com/ada/quiz/blob/main/dns.json');
  await page.getByRole('button', { name: 'Make the link' }).click();
  await audit(page, 'the Share dialog');
  const [whole, short] = await page.locator('dialog input[readonly]').evaluateAll((all) => all.map((el) => el.value));
  await open(page, whole);
  await page.getByText('See the questions').click();
  await audit(page, 'a shared deck');
  await open(page, short);
  await expect(page.getByRole('button', { name: 'Get it from GitHub' })).toBeVisible();
  await audit(page, 'a deck on GitHub');
  const { goodLabs } = JSON.parse(await readFile(new URL('../fixtures/share.json', import.meta.url), 'utf8'));
  await open(page, `shared.html#${goodLabs.stored.split('#')[1]}`);
  await page.getByText('Read the briefing').click();
  await page.getByText('See the tasks').click();
  await audit(page, 'a shared lab');
});
