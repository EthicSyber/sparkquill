/**
 * Draw the app icons (web/assets/icons/) from the site's spark, after a change to web/assets/favicon.svg:
 *   node scripts/make_icons.mjs
 * Needs npm ci and a browser, like the browser tests. A maskable icon and the one for Apple devices have no
 * round corners, because the system cuts its own, and the maskable one keeps the spark inside the safe circle.
 */
import { mkdirSync, readFileSync } from 'node:fs';
import { chromium } from '@playwright/test';

const web = new URL('../web/', import.meta.url);
const icon = readFileSync(new URL('assets/favicon.svg', web), 'utf8');
const square = icon.replace(' rx="10"', '');
const maskable = square.replace('<path ', '<path transform="translate(32 32) scale(.72) translate(-31.8 -32)" ');

const out = new URL('assets/icons/', web);
mkdirSync(out, { recursive: true });
const browser = await chromium.launch(process.env.BROWSER_PATH ? { executablePath: process.env.BROWSER_PATH } : {});
for (const [name, size, svg] of [
  ['app-180', 180, square],
  ['app-192', 192, icon],
  ['app-512', 512, icon],
  ['app-maskable-512', 512, maskable],
]) {
  const page = await browser.newPage({ viewport: { width: size, height: size } });
  await page.setContent(`<style>body{margin:0}svg{display:block;width:100vw;height:100vh}</style>${svg}`);
  await page.screenshot({ path: new URL(`${name}.png`, out).pathname, omitBackground: true });
  await page.close();
}
await browser.close();
