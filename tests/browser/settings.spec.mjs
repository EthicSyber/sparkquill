/** Color themes and keyboard shortcuts, on every page. */
import AxeBuilder from '@axe-core/playwright';
import { THEMES } from '../../web/assets/js/core/settings.js';
import { test, expect, open, importDeck, answer, DECK } from './helpers.mjs';

const dialog = (page, name) => page.getByRole('dialog', { name });
const save = (page, settings) => page.evaluate((s) => localStorage.setItem('sparkquill:v1:settings', JSON.stringify(s)), settings);

test('a theme applies at once, stays, and reaches other tabs and lesson pages', async ({ page, context }) => {
  await open(page, './');
  const other = await context.newPage();
  await open(other, 'quizzes.html');
  await page.getByRole('button', { name: 'Color theme' }).click();
  const themes = dialog(page, 'Color theme');
  await expect(themes.getByRole('radio')).toHaveCount(THEMES.length);
  await expect(themes.getByRole('radio', { name: 'Neon Grid' })).toBeFocused();
  await page.keyboard.press('ArrowDown');
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'synthwave');
  await themes.getByRole('radio', { name: 'Amber Terminal' }).check();
  await expect(page.locator('meta[name="theme-color"]')).toHaveAttribute('content', '#0b0703');
  await page.keyboard.press('Escape');
  await expect(themes).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Color theme' })).toBeFocused();
  await expect(other.locator('html')).toHaveAttribute('data-theme', 'amber');

  await page.goto('academy/javascript/j02-values-and-types', { waitUntil: 'commit' });
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'amber');
  await expect(page.locator('body')).toHaveCSS('color', 'rgb(247, 227, 195)');
});

test('? lists the shortcuts, and the keys of every page work', async ({ page }) => {
  await open(page, 'quizzes.html');
  await page.keyboard.press('?');
  const list = dialog(page, 'Keyboard shortcuts');
  await expect(list).toContainText('Choose a color theme');
  await page.keyboard.press('t'); // the page behind waits
  await expect(page.getByRole('dialog')).toHaveCount(1);
  await list.getByRole('button', { name: 'Close' }).click();
  await page.keyboard.press('/');
  const search = page.getByRole('searchbox');
  await expect(search).toBeFocused();
  await page.keyboard.type('t?gh');
  await expect(search).toHaveValue('t?gh');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await open(page, 'academy/javascript/j02-values-and-types');
  await page.keyboard.press('?');
  await expect(list.getByRole('heading', { level: 3 }).first()).toHaveText('In a lesson (this page)');
  await page.keyboard.press('Escape');
  await page.keyboard.press('g');
  await page.keyboard.press('l');
  await expect(page).toHaveURL(/\/sparkquill\/terminal\.html$/);
});

test('a new theme and the list of shortcuts unlock an achievement each, once', async ({ page }) => {
  const toasts = page.locator('.toast').filter({ hasText: 'ACHIEVEMENT UNLOCKED' });
  await open(page, 'academy/javascript/j02-values-and-types'); // two folders down
  await page.keyboard.press('t');
  await page.keyboard.press('Escape');
  await page.keyboard.press('?');
  await page.keyboard.press('Escape');
  await expect(toasts).toHaveText([/Living off the keyboard/]); // looking at the themes changed nothing
  await page.keyboard.press('t');
  await page.keyboard.press('ArrowDown');
  await page.keyboard.press('Escape');
  await expect(toasts.last()).toContainText('Polymorphic');
  await open(page, 'about.html');
  await page.keyboard.press('?');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(toasts).toHaveCount(0);
  await open(page, 'achievements.html');
  await page.getByRole('combobox', { name: /^Show/ }).selectOption('unlocked');
  await expect(page.locator('.achievement.is-unlocked')).toHaveCount(2);
});

test('a quiz waits behind the list, and single keys can be turned off', async ({ page }) => {
  await importDeck(page);
  await open(page, `play.html?deck=custom:${DECK.id}`);
  await page.getByRole('button', { name: 'Start run' }).click();
  while (!(await page.locator('.choice').count())) await answer(page);
  const picked = page.locator('.choice input:checked');
  await page.keyboard.press('?');
  const list = dialog(page, 'Keyboard shortcuts');
  await list.getByText('Pick an answer').click();
  await page.keyboard.press('1');
  await expect(picked).toHaveCount(0);
  await list.getByRole('checkbox').uncheck();
  await page.keyboard.press('Escape');
  await page.keyboard.press('1');
  await page.keyboard.press('?');
  await expect(picked).toHaveCount(0);
  await expect(list).toHaveCount(0);
  await page.getByRole('button', { name: 'Keyboard shortcuts' }).click();
  await list.getByRole('checkbox').check();
  await page.keyboard.press('Escape');
  await page.locator('#q-prompt').click();
  await page.keyboard.press('1');
  await expect(picked).toHaveCount(1);
});

test.describe('every theme is accessible', () => {
  test.use({ contextOptions: { reducedMotion: 'reduce' } });
  for (const { id } of THEMES) {
    test(id, async ({ page }) => {
      test.slow();
      const audit = async (state) => {
        const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze();
        const found = violations.flatMap((v) => v.nodes.map((n) => `${v.id}: ${n.target.join(' ')} (${n.failureSummary.split('\n')[1]?.trim()})`));
        expect.soft(found, `${id}, ${state}`).toEqual([]);
      };
      await importDeck(page);
      await save(page, { theme: id });
      for (const path of [
        './',
        'quizzes.html',
        'progress.html',
        'achievements.html',
        'terminal.html',
        'sql.html',
        'math.html',
        'data.html',
        'academy/javascript/j02-values-and-types',
      ]) {
        await open(page, path);
        await expect(page.locator('html')).toHaveAttribute('data-theme', id);
        await audit(path);
      }
      await page.keyboard.press('t');
      await audit('themes');
      await page.keyboard.press('Escape');
      await page.keyboard.press('?');
      await audit('shortcuts');
      await open(page, `play.html?deck=custom:${DECK.id}`);
      await page.getByRole('button', { name: 'Start run' }).click();
      for (let i = 0; i < DECK.questions.length; i += 1) {
        await answer(page, { wrong: i % 2 === 0 });
        if (i < DECK.questions.length - 1) await audit(`question ${i + 2}`);
      }
      await audit('results');
      await open(page, 'terminal.html?lab=bash-basics');
      await page.locator('#open-terminal').click();
      for (const line of ['pwd', 'nonsense', 'hint']) {
        await page.locator('#term-input').fill(line);
        await page.locator('#term-input').press('Enter');
      }
      await audit('terminal');
    });
  }
});
