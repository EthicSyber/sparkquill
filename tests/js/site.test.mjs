/** Static checks on the published site folder. */
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, readdir, access } from 'node:fs/promises';
import path from 'node:path';

const SITE = new URL('../../web/', import.meta.url).pathname;

async function walk(dir) {
  const out = [];
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    out.push(...(e.isDirectory() ? await walk(p) : [p]));
  }
  return out;
}

test('every page has a CSP, a lang, a title and a viewport', async () => {
  const pages = (await readdir(SITE)).filter((f) => f.endsWith('.html'));
  assert.ok(pages.length >= 5);
  for (const page of pages) {
    const html = await readFile(path.join(SITE, page), 'utf8');
    assert.match(html, /http-equiv="Content-Security-Policy"/, page);
    assert.match(html, /<html lang="en">/, page);
    assert.match(html, /<title>[^<]+<\/title>/, page);
    assert.match(html, /name="viewport"/, page);
    // runner.html is the one exception: the sandboxed lesson-code runner (pinned by sparkquill.build.RUNNER_CSP).
    if (page === 'runner.html') assert.match(html, /default-src 'none';.*connect-src 'none'/, page);
    // sql.html and data.html run SQLite as WebAssembly: 'wasm-unsafe-eval' allows compiling WebAssembly, never JavaScript eval
    // (pinned by sparkquill.build.SQL_CONSOLE_CSP).
    else if (page === 'sql.html' || page === 'data.html') assert.doesNotMatch(html.replace("'wasm-unsafe-eval'", ''), /unsafe-inline|unsafe-eval/, page);
    else assert.doesNotMatch(html, /unsafe-inline|unsafe-eval/, page);
    assert.doesNotMatch(html, /\sstyle="/, page);
  }
});

test('local links and assets referenced by pages exist', async () => {
  const pages = (await readdir(SITE)).filter((f) => f.endsWith('.html') && f !== '404.html');
  for (const page of pages) {
    const html = await readFile(path.join(SITE, page), 'utf8');
    for (const [, ref] of html.matchAll(/(?:href|src)="([^"#?]+)/g)) {
      if (/^(https?:|mailto:|\.\/$)/.test(ref) || /^(decks|docs|academy)\//.test(ref)) continue; // written by the build, which checks these links
      await access(path.join(SITE, ref)).catch(() => assert.fail(`${page} links to missing ${ref}`));
    }
  }
});

test('all module imports resolve', async () => {
  const files = (await walk(path.join(SITE, 'assets/js'))).filter((f) => f.endsWith('.js'));
  for (const file of files) {
    const src = await readFile(file, 'utf8');
    for (const [, spec] of src.matchAll(/from '(\.[^']+)'/g)) {
      await access(path.resolve(path.dirname(file), spec)).catch(() => assert.fail(`${file} imports missing ${spec}`));
    }
  }
});

test('no raw HTML injection sinks in site code', async () => {
  const files = (await walk(path.join(SITE, 'assets/js'))).filter((f) => f.endsWith('.js'));
  for (const file of files) {
    const src = await readFile(file, 'utf8');
    assert.doesNotMatch(src, /\.innerHTML\s*=|\.outerHTML\s*=|insertAdjacentHTML|document\.write|\beval\(|new Function\(/, file);
  }
});

test('site code throws SparkQuill errors, not bare Errors', async () => {
  const files = (await walk(path.join(SITE, 'assets/js'))).filter((f) => f.endsWith('.js') && !f.endsWith('errors.js'));
  for (const file of files) {
    const src = await readFile(file, 'utf8');
    assert.doesNotMatch(src, /throw new (Error|TypeError|RangeError)\(/, file);
  }
});

test('the code runner is a classic script that only talks to its parent and its own frame', async () => {
  const src = await readFile(path.join(SITE, 'assets/js/runner/runner.js'), 'utf8');
  assert.match(src, /e\.source === window\.parent && data\.sq === 'run'/);
  assert.match(src, /e\.source === inner\.contentWindow/);
  assert.match(src, /setAttribute\('sandbox', 'allow-scripts allow-modals allow-forms'\)/);
  assert.doesNotMatch(src, /allow-same-origin|^import |^export /m);
  const lesson = await readFile(path.join(SITE, 'assets/js/pages/lesson.js'), 'utf8');
  assert.match(lesson, /\.\.\.runnerFrame\(ROOT\)/);
  assert.doesNotMatch(lesson, /allow-same-origin/);
  const frame = await readFile(path.join(SITE, 'assets/js/ui/offline.js'), 'utf8');
  assert.match(frame, /runner\.html`, sandbox: 'allow-scripts allow-modals allow-forms'/);
  const worker = await readFile(path.join(SITE, 'sw.js'), 'utf8');
  assert.match(worker, /const SANDBOX = 'sandbox allow-scripts allow-modals allow-forms';/);
  assert.match(worker, /'content-security-policy': SANDBOX/);
  assert.doesNotMatch(frame + worker, /allow-same-origin/);
  assert.match(lesson, /e\.source !== frame\.contentWindow/);
});

test('drifting embers stay on the home page, away from anything you study', async () => {
  const users = [];
  for (const file of await readdir(path.join(SITE, 'assets/js/pages'))) {
    if (/\baddEmbers\b/.test(await readFile(path.join(SITE, 'assets/js/pages', file), 'utf8'))) users.push(file);
  }
  assert.deepEqual(users, ['home.js']);
});
