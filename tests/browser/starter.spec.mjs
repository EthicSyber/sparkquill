/** A new site without SparkQuill's content (`sparkquill init --no-data`): every page works with only the examples. */
import { execFileSync, spawn } from 'node:child_process';
import { mkdtempSync, readdirSync, rmSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { expect, open, test as base } from './helpers.mjs';

const freePort = () =>
  new Promise((resolve) => {
    const probe = createServer().listen(0, '127.0.0.1', () => {
      const { port } = probe.address();
      probe.close(() => resolve(port));
    });
  });

const test = base.extend({
  site: [
    async ({}, use) => {
      const folder = mkdtempSync(path.join(tmpdir(), 'sparkquill-starter-'));
      const site = path.join(folder, 'site');
      execFileSync('sparkquill', ['init', site, '--no-data', '--name', 'Kiln School']);
      execFileSync('sparkquill', ['build'], { cwd: site });
      const port = await freePort();
      const url = `http://127.0.0.1:${port}/sparkquill/`;
      const server = spawn(process.execPath, [path.join(import.meta.dirname, 'server.mjs'), String(port), path.join(site, '_site')]);
      await expect
        .poll(() =>
          fetch(url).then(
            (r) => r.status,
            () => 0,
          ),
        )
        .toBe(200);
      await use({
        url,
        pages: readdirSync(path.join(site, 'web')).filter((f) => f.endsWith('.html') && !['404.html', 'runner.html', 'play.html'].includes(f)),
      });
      server.kill();
      rmSync(folder, { recursive: true });
    },
    { scope: 'worker' },
  ],
});
test.describe.configure({ mode: 'serial' });

test('every page opens under the new name', async ({ page, site }) => {
  test.slow();
  for (const name of [...site.pages, 'academy/first-track/index.html', 'academy/first-track/write-a-lesson.html']) {
    await open(page, site.url + name);
    await expect(page).toHaveTitle(/Kiln School/);
    await expect(page.locator('.loading, .fault')).toHaveCount(0);
  }
});

test('the example deck, lab, exercise, file and speed run work', async ({ page, site }) => {
  test.slow();
  await open(page, `${site.url}play.html?deck=first-deck`);
  await page.getByRole('button', { name: /^Start/ }).click();
  await expect(page.locator('#q-prompt')).toBeVisible();
  await expect(page.locator('.report-link')).toHaveCount(0);

  await open(page, `${site.url}terminal.html?lab=first-lab`);
  await expect(page.getByText('Your first lab').first()).toBeVisible();

  await open(page, `${site.url}sql.html`);
  await expect(page.getByText('Every product').first()).toBeVisible();

  await open(page, `${site.url}data.html`);
  await page.getByText('A small tea shop').first().click();
  await expect(page.getByText('Which tea sold the most cups?')).toBeVisible();

  await open(page, `${site.url}speedrun.html`);
  await expect(page.getByText('Your first run').first()).toBeVisible();
});
