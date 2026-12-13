// Playwright configuration for the UbeROS WP-15 acceptance suite.
// The stack must already be running (`docker compose up -d`) before these tests
// execute. Tests target the single proxy ingress at UBEROS_PORT (default 8080).
import { defineConfig, devices } from '@playwright/test';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const PORT = process.env.UBEROS_PORT || '8080';
const BASE_URL = process.env.UBEROS_BASE_URL || `http://localhost:${PORT}`;

// Secure-by-default stacks challenge with 401; authenticate when
// credentials are available (env wins, else installer-generated file).
function loadHttpCredentials() {
  if (process.env.UBEROS_SMOKE_USER && process.env.UBEROS_SMOKE_PASS) {
    return { username: process.env.UBEROS_SMOKE_USER, password: process.env.UBEROS_SMOKE_PASS };
  }
  const credsPath = join(dirname(fileURLToPath(import.meta.url)), '..', 'config', '.initial-credentials');
  if (!existsSync(credsPath)) return undefined;
  const text = readFileSync(credsPath, 'utf8');
  const username = text.match(/^user: (.+)$/m)?.[1];
  const password = text.match(/^password: (.+)$/m)?.[1];
  return username && password ? { username, password } : undefined;
}

export default defineConfig({
  testDir: './acceptance',
  // S4 waits up to 30s for a rendered VNC frame; give each test headroom.
  timeout: 60_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: BASE_URL,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    ignoreHTTPSErrors: true,
    httpCredentials: loadHttpCredentials(),
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
});
