/** Exam topics: the page, a topic played to the end, and a lab that completes one. */
import { test, expect, open, siteJson } from './helpers.mjs';

const exam = siteJson('exams/ccna.json');
const topics = exam.domains.flatMap((d) => d.topics);

/** Give every question of a topic a right answer. */
async function answered(page, topic) {
  await page.evaluate(async (questions) => {
    const { recordAnswer } = await import('./assets/js/core/study.js');
    const { createStore } = await import('./assets/js/core/storage.js');
    const store = createStore();
    for (const [deck, ids] of Object.entries(questions)) for (const id of ids) recordAnswer(store, deck, id, true);
  }, topic.questions);
}

test('the page lists every topic with its questions and labs', async ({ page }) => {
  await open(page, 'quizzes.html');
  await page.locator('a[href^="progress.html"]').first().click();
  await expect(page.locator('html')).toHaveClass(/is-ready/);
  await expect(page.locator('.topic')).toHaveCount(topics.length);
  await expect(page.locator('.topic-total')).toContainText('0 covered');
  const { labs } = siteJson('labs/index.json');
  const relay = labs.find((l) => l.id === 'cisco-dhcp-relay');
  await page.getByRole('link', { name: `Lab: ${relay.title}` }).click();
  await expect(page.locator('html')).toHaveClass(/is-ready/);
  await expect(page.locator('body')).toContainText(relay.title);
});

test('answering the last question of a topic earns its levels', async ({ page }) => {
  const topic = topics.find((t) => t.id === '1.2');
  await open(page, 'progress.html');
  await answered(page, topic);
  await open(page, 'progress.html?exam=ccna');
  await expect(page.locator('.topic-award')).toContainText('+75 XP');
  await expect(page.locator('.topic-award')).toContainText(topic.title);
  await expect(page.locator('[id="topic-1.2"]')).toContainText('Understood');
  // Only once.
  await open(page, 'progress.html');
  await expect(page.locator('.topic-award')).toHaveCount(0);
  await expect(page.locator('.topic-total')).toContainText('1 covered · 1 understood · 0 mastered');
});

test('a topic can be practised, and the exam has a mock', async ({ page }) => {
  await open(page, 'progress.html');
  await page.locator('[id="topic-3.4"]').getByRole('link', { name: 'Start HSRP and VRRP' }).click();
  await expect(page.locator('#deck-title')).toHaveText('HSRP and VRRP');
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('#q-prompt')).toBeVisible();
  await open(page, 'play.html?deck=exam:ccna');
  await page.getByRole('radio', { name: /^Mock/ }).check();
  await expect(page.locator('#stage')).toContainText('100 questions in 120 minutes');
});

test('clearing the lab of a topic completes it', async ({ page }) => {
  const topic = topics.find((t) => t.id === '2.3');
  await open(page, 'progress.html');
  await answered(page, topic);
  const lab = siteJson(`labs/${topic.labs[0]}.json`);
  await open(page, `terminal.html?lab=${topic.labs[0]}`);
  await page.locator('#open-terminal').click();
  const line = page.locator('#term-input');
  for (const goal of lab.objectives) {
    await line.fill(goal.accept[0]);
    await line.press('Enter');
  }
  await expect(page.locator('.topic-award')).toContainText(topic.title);
});
