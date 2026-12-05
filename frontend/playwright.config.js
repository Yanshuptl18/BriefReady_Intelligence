import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  fullyParallel: false,
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: 'list',
  use: {
    baseURL: 'http://127.0.0.1:4174',
    trace: 'retain-on-failure',
    ...devices['Desktop Chrome'],
  },
  webServer: [
    {
      command: 'node e2e/startBackend.mjs',
      url: 'http://127.0.0.1:8001/api/health',
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 4174 --strictPort --bypass-lock',
      url: 'http://127.0.0.1:4174',
      env: { BACKEND_URL: 'http://127.0.0.1:8001', VITE_API_BASE_URL: '' },
      reuseExistingServer: !process.env.CI,
      timeout: 30_000,
    },
  ],
})
