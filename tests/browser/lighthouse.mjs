/**
 * The Lighthouse budget (npm run test:lighthouse): one page of each kind must score at least BUDGET
 * for performance, accessibility and best practices, as a mid-range phone on a slow connection sees it.
 * Run `sparkquill build` first. LIGHTHOUSE_CPU=8 slows the processor down twice as much as usual (4), to see how
 * much room a page has: GitHub's machines are slower than most. If you set BROWSER_PATH, name a full Chromium:
 * the small headless shell skips layout work that Lighthouse causes in a real browser, and hides slow pages.
 */
import { spawn } from 'node:child_process';
import { chromium } from '@playwright/test';
import { launch } from 'chrome-launcher';
import lighthouse, { defaultConfig } from 'lighthouse';

const BUDGET = 95;
const TRIES = 3; // performance depends on how busy the machine is, so a page gets its best of three
const CATEGORIES = ['performance', 'accessibility', 'best-practices'];
const PAGES = [
  '',
  'quizzes.html',
  'shared.html',
  'play.html?deck=python',
  'stats.html',
  'progress.html',
  'achievements.html',
  'terminal.html',
  'terminal.html?lab=bash-basics',
  'academy.html',
  'academy/javascript/j02-values-and-types.html',
  'academy/algebra/al06-letters-on-both-sides.html',
  'api.html',
  'docs.html',
  'docs/build-a-deck.html',
  'data.html',
  'math.html#x^2 = 2',
];
const CPU = Number(process.env.LIGHTHOUSE_CPU || 4);
const SETTINGS = { throttling: { ...defaultConfig.settings.throttling, cpuSlowdownMultiplier: CPU } };
const PORT = 8098;
const BASE = `http://127.0.0.1:${PORT}/sparkquill/`;

const server = spawn(process.execPath, ['tests/browser/server.mjs', String(PORT)], { stdio: 'inherit' });
const chrome = await launch({ chromePath: process.env.BROWSER_PATH || chromium.executablePath(), chromeFlags: ['--headless', '--no-sandbox'] });
let failed = 0;
try {
  for (const page of PAGES) {
    const best = {};
    let blocked = Infinity;
    let notes = [];
    for (let i = 0; i < TRIES && !CATEGORIES.every((c) => best[c] >= BUDGET); i += 1) {
      const { lhr } = await lighthouse(BASE + page, { port: chrome.port, onlyCategories: CATEGORIES, logLevel: 'error', ...SETTINGS });
      if (lhr.runtimeError) throw new Error(`${page || 'home'}: ${lhr.runtimeError.message}`);
      for (const c of CATEGORIES) best[c] = Math.max(best[c] ?? 0, Math.round(lhr.categories[c].score * 100));
      blocked = Math.min(blocked, Math.round(lhr.audits['total-blocking-time'].numericValue));
      notes = CATEGORIES.filter((c) => best[c] < BUDGET).flatMap((c) =>
        lhr.categories[c].auditRefs
          .filter((ref) => ref.weight && lhr.audits[ref.id].score !== null && lhr.audits[ref.id].score < 0.9)
          .map((ref) => `    ${c}: ${lhr.audits[ref.id].title} ${lhr.audits[ref.id].displayValue ?? ''}`),
      );
    }
    const ok = CATEGORIES.every((c) => best[c] >= BUDGET);
    if (!ok) failed += 1;
    console.log(`${ok ? '✓' : '✗'} ${page || 'home'}  ${CATEGORIES.map((c) => `${c} ${best[c]}`).join(' · ')} · blocked ${blocked} ms`);
    if (!ok) console.log(notes.join('\n'));
  }
} finally {
  await chrome.kill();
  server.kill();
}
if (failed) {
  console.error(`${failed} page(s) under the budget of ${BUDGET}.`);
  process.exitCode = 1;
}
