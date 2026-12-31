import { existsSync } from 'node:fs';
import { defineConfig } from '@playwright/test';

const port = process.env.PLAYER_TEST_PORT || 8123;
const python = existsSync('.venv/bin/python') ? '.venv/bin/python' : 'python';

export default defineConfig({
  testDir: 'tests/player',
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [['github'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: `http://127.0.0.1:${port}`,
    channel: 'chrome', // The installed Chrome; also preinstalled on GitHub's runners.
    launchOptions: { args: ['--mute-audio'] },
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `${python} manage.py runserver ${port} --noreload --settings config.player_test_settings`,
    url: `http://127.0.0.1:${port}/`,
    reuseExistingServer: false,
  },
});
