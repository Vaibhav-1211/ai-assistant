import { defineConfig } from '@playwright/test';

/**
 * playwright.config.ts — Playwright configuration for the Enterprise Assistant
 * frontend test suite.
 *
 * Assumes:
 *   - Frontend dev server is running on http://localhost:5173
 *   - Backend API is running on http://localhost:8000
 *
 * Run with:
 *   npx playwright test --config=tests/frontend/playwright.config.ts
 */

export default defineConfig({
  testDir: '.',
  timeout: 60000,          // 60 s per test (LLM can take up to 8 s per response)
  retries: 1,              // retry once on failure to handle transient LLM latency
  workers: 1,              // run sequentially — tests share the same session store
  use: {
    baseURL: 'http://localhost:5173',
    headless: false,              // set to true for CI environments
    screenshot: 'only-on-failure',
    video: 'retain-on-failure',
    actionTimeout: 10000,         // each locator action times out in 10 s
    navigationTimeout: 15000,
  },
  reporter: [
    ['list'],
    ['html', { outputFolder: 'playwright-report', open: 'never' }],
  ],
});
