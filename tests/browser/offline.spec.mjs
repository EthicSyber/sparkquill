/**
 * The offline copy (sw.js) and offline.html. Each test has its own server and a small copy of the site (one Academy
 * track), so "no connection" is a server that is really gone, and a new version can come out in the middle.
 */
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:net';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { test as base, expect, open } from './helpers.mjs';

const BUILT = path.resolve(import.meta.dirname, '../../_site');
const KEEP = ['javascript', 'index.json', 'search.json'];
const LESSON = 'academy/javascript/j02-values-and-types';

const freePort = () =>
  new Promise((resolve) => {
    const probe = createServer().listen(0, '127.0.0.1', () => {
      const { port } = probe.address();
      probe.close(() => resolve(port));
    });
  });

const test = base.extend({
  site: async ({}, use) => {
    const folder = mkdtempSync(path.join(tmpdir(), 'sparkquill-offline-'));
    const skipped = readdirSync(path.join(BUILT, 'academy')).filter((name) => !KEEP.includes(name));
    cpSync(BUILT, folder, { recursive: true, filter: (from) => !skipped.includes(path.relative(path.join(BUILT, 'academy'), from).split(path.sep)[0]) });
    const file = (name) => path.join(folder, name);
    const read = (name) => readFileSync(file(name), 'utf8');
    const list = JSON.parse(read('offline.json'));
    list.files = Object.fromEntries(Object.entries(list.files).filter(([name]) => !skipped.includes(name.split('/')[1])));
    const saveList = () => writeFileSync(file('offline.json'), JSON.stringify(list));
    saveList();
    const port = await freePort();
    let server;
    const site = {
      url: `http://127.0.0.1:${port}/sparkquill/`,
      list,
      async start() {
        server = spawn(process.execPath, [path.join(import.meta.dirname, 'server.mjs'), String(port), folder]);
        await expect
          .poll(() =>
            fetch(site.url).then(
              (r) => r.status,
              () => 0,
            ),
          )
          .toBe(200);
      },
      async stop() {
        const gone = new Promise((resolve) => server.once('exit', resolve));
        server.kill();
        await gone;
      },
      /** Publish a new version in which the About page says something else. */
      release({ version, heading, listed = true }) {
        const html = read('about.html').replace(/(<h1[^>]*>)[^<]*/, `$1${heading}`);
        writeFileSync(file('about.html'), html);
        const plain = html
          .replace(/(assets\/(?:js|css)\/[^"?#\s]+)\?v=[0-9a-f]{12}"/g, '$1"')
          .replace(/<span data-version>v[^<]*<\/span>/g, '<span data-version></span>');
        if (listed) list.files['about.html'][0] = createHash('sha256').update(plain).digest('hex').slice(0, 16);
        else list.files['about.html'][0] = '0'.repeat(16);
        list.version = version;
        saveList();
      },
    };
    await site.start();
    await use(site);
    server.kill();
    rmSync(folder, { recursive: true });
  },
});
test.beforeEach(({ expectedProblems }) => {
  expectedProblems.push(/ERR_CONNECTION_REFUSED/, /ERR_FAILED/);
});

const state = (page) => page.locator('.offline__state');

async function save(page, site, choice) {
  await open(page, `${site.url}offline.html`);
  await page.getByRole('radio', { name: choice }).check();
  await page.getByRole('button', { name: /^Save/ }).click();
  await expect(state(page)).toContainText(`Ready to use offline: ${choice}`, { timeout: 25_000 });
}

test('nobody gets a service worker without asking', async ({ page, site }) => {
  await open(page, site.url);
  await open(page, `${site.url}offline.html`);
  await expect(state(page)).toHaveText('Nothing is saved yet. SparkQuill needs a connection.');
  expect(await page.evaluate(async () => [(await navigator.serviceWorker.getRegistrations()).length, (await caches.keys()).length])).toEqual([0, 0]);
});

test('quizzes, labs and tools work without a connection', async ({ page, site }) => {
  await save(page, site, 'Quizzes, labs and tools');
  await expect(page.locator('.toast').filter({ hasText: 'Air-gapped' })).toBeVisible();
  await site.stop();

  await open(page, site.url);
  await expect(page.locator('.fault')).toHaveCount(0);
  await open(page, `${site.url}play.html?deck=python`);
  await page.getByRole('button', { name: 'Start run' }).click();
  await expect(page.locator('#q-prompt')).toBeVisible();
  await open(page, `${site.url}terminal?lab=bash-basics`); // GitHub Pages also answers without .html
  await page.locator('#open-terminal').click();
  await expect(page.locator('#term-input')).toBeVisible();
  await open(page, `${site.url}sql.html`);
  await page.getByRole('button', { name: 'Run', exact: true }).click();
  await expect(page.locator('main table').first()).toBeVisible();

  await page.goto(`${site.url}${LESSON}`);
  await expect(page).toHaveURL(/offline\.html\?page=/);
  await expect(page.locator('#not-saved')).toContainText(LESSON);
  await site.start();
  await page.getByRole('link', { name: 'Try the page again' }).click();
  await expect(page.locator('main[data-page="lesson"]')).toBeVisible();
});

test('lessons, their examples and the search work without a connection', async ({ page, site }) => {
  await save(page, site, 'Everything');
  await site.stop();
  await page.goto(`${site.url}academy/javascript`);
  await expect(page).toHaveURL(/academy\/javascript\/$/);
  await expect(page.locator('html')).toHaveClass(/is-ready/);
  await open(page, `${site.url}${LESSON}`);
  const example = page.locator('[data-run="js"]').first();
  await example.getByRole('button', { name: 'Run' }).click();
  await expect(example.locator('.run-output__line').first()).toBeVisible();
  await expect(example.locator('.run-output__line--muted')).toHaveCount(0);
  await open(page, `${site.url}academy.html`);
  await page.getByRole('searchbox').first().fill('closure');
  await expect(page.locator('main a[href*="academy/javascript/"]').first()).toBeVisible();
});

test('an example still runs in a sandbox, and its page opens only through the service worker', async ({ page, site }) => {
  expect((await fetch(`${site.url}offline-runner`)).status).toBe(404);
  await save(page, site, 'Everything');
  await open(page, `${site.url}${LESSON}`);
  await page.locator('[data-run="js"]').first().getByRole('button', { name: 'Run' }).click();
  await expect.poll(() => page.frames().length).toBe(3);
  for (const frame of page.frames().slice(1)) {
    const reach = await frame.evaluate(() => {
      const attempt = (fn) => {
        try {
          return String(fn());
        } catch (err) {
          return err.name;
        }
      };
      return [self.origin, attempt(() => localStorage.length), attempt(() => window.top.document.title)];
    });
    expect(reach).toEqual(['null', 'SecurityError', 'SecurityError']);
  }
});

test('an update replaces the copy, and one that does not fit leaves the old copy alone', async ({ page, site }) => {
  const heading = page.locator('h1');
  await save(page, site, 'Quizzes, labs and tools');
  site.release({ version: '99.0.0', heading: 'Second edition' });
  await page.getByRole('button', { name: 'Check for updates' }).click();
  await expect(state(page)).toContainText('version 99.0.0');

  site.release({ version: '99.0.1', heading: 'Half a release', listed: false });
  await page.getByRole('button', { name: 'Check for updates' }).click();
  await expect(state(page)).toHaveText('The site is being updated right now. Try again in ten minutes.');
  await open(page, `${site.url}about.html`);
  await expect(heading).toHaveText('Half a release'); // with a connection, the site itself
  await site.stop();
  await open(page, `${site.url}about.html?again`); // the browser itself still has the other address for ten minutes
  await expect(heading).toHaveText('Second edition');
});

test('removing the copy keeps progress and what other sites on the address saved', async ({ page, site }) => {
  await save(page, site, 'Quizzes, labs and tools');
  await page.evaluate(() => {
    localStorage.setItem('sparkquill:v1:test', '1');
    return caches.open('another-project');
  });
  await page.getByRole('button', { name: 'Remove the offline copy' }).click();
  await expect(state(page)).toHaveText('Nothing is saved yet. SparkQuill needs a connection.');
  const left = await page.evaluate(async () => {
    const name = (await caches.keys()).find((key) => key.startsWith('sparkquill-offline:'));
    return [await caches.has('another-project'), (await (await caches.open(name)).keys()).length, localStorage.getItem('sparkquill:v1:test')];
  });
  expect(left).toEqual([true, 1, '1']); // the 1: that nothing is wanted
});

test('a page that asks for the state during the removal does not start the download again', async ({ page, site }) => {
  await save(page, site, 'Quizzes, labs and tools');
  // Every open page asks every ten seconds, so a question can come at any moment of the removal.
  const files = await page.evaluate(async () => {
    const { active } = await navigator.serviceWorker.getRegistration();
    const name = (await caches.keys()).find((key) => key.startsWith('sparkquill-offline:'));
    const count = async () => (await (await caches.open(name)).keys()).length;
    const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
    active.postMessage({ type: 'status' });
    active.postMessage({ type: 'remove' });
    for (let i = 0; i < 60; i += 1) {
      active.postMessage({ type: 'status' });
      await wait(5);
    }
    for (let i = 0; i < 40 && (await count()) > 1; i += 1) await wait(100);
    await wait(1000);
    return count();
  });
  expect(files).toBe(1); // that nothing is wanted
  await expect(state(page)).toHaveText('Nothing is saved yet. SparkQuill needs a connection.');
});

test('the installed app saves the small copy by itself, unless it was removed', async ({ page, site }) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'standalone', { value: true }));
  await open(page, site.url);
  await open(page, `${site.url}offline.html`);
  await expect(page.getByText('You are using the installed app.')).toBeVisible();
  await expect(state(page)).toContainText('Ready to use offline: Quizzes, labs and tools', { timeout: 25_000 });
  await page.getByRole('button', { name: 'Remove the offline copy' }).click();
  await expect(state(page)).toContainText('Nothing is saved yet');
  await open(page, site.url);
  await open(page, `${site.url}offline.html`);
  await expect(state(page)).toContainText('Nothing is saved yet');
});
