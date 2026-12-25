/** Browser tests (npm run test:browser). They open the built site in _site/, so run `sparkquill build` first. */
import { defineConfig, devices } from '@playwright/test';

const PORT = 8099;
const CI = Boolean(process.env.CI);

export default defineConfig({
  testDir: 'tests/browser',
  fullyParallel: true,
  forbidOnly: CI,
  // A second try keeps one slow moment on a CI machine from holding back a release. It is reported as flaky.
  retries: CI ? 1 : 0,
  reporter: CI ? [['github'], ['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: `http://127.0.0.1:${PORT}/sparkquill/`,
    trace: 'retain-on-failure',
    // To use a browser that is already installed instead of the one Playwright downloads, name it in BROWSER_PATH.
    launchOptions: process.env.BROWSER_PATH ? { executablePath: process.env.BROWSER_PATH } : {},
  },
  projects: [
    { name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'phone', use: { ...devices['Pixel 7'] }, testMatch: /(pages|progress|quiz|study|labs|builder|share|accessibility)\.spec\.mjs/ },
  ],
  webServer: { command: `node tests/browser/server.mjs ${PORT}`, url: `http://127.0.0.1:${PORT}/sparkquill/`, reuseExistingServer: false },
});
