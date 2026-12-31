import { expect, test } from '@playwright/test';
import { mix, Player } from './helpers.js';

const FAILED = 'Discovery failed. Please try again.';

let player;
test.beforeEach(async ({ page }) => { player = new Player(page); });

test('the real endpoint returns a mix the page can show', async () => {
  await player.open();
  await player.search('rainy night');
  await expect(player.status).toHaveText('Demo mix: these sample tracks cannot be played.');
  await expect(player.page.getByRole('heading', { name: 'rainy night' })).toBeVisible();
  await expect(player.tracks).toHaveCount(7);
  await expect(player.next).toBeHidden();
});

test('a real expired CSRF token asks the visitor to reload', async ({ context }) => {
  await player.open();
  await context.clearCookies();
  await player.search();
  await expect(player.status).toHaveText('Your page has expired. Reload it and try again.');
});

test('a mix without tracks suggests another theme and hides the player', async () => {
  await player.open();
  await player.respondWith(mix(0));
  await player.search();
  await expect(player.status).toHaveText('No playable tracks found. Try another theme.');
  await expect(player.next).toBeHidden();
});

for (const { name, body, status, message } of [
  { name: 'JSON without tracks', body: {}, status: 200, message: FAILED },
  { name: 'JSON with invalid tracks', body: { tracks: 'none' }, status: 200, message: FAILED },
  { name: 'an HTML page with status 200', body: '<p>Hello</p>', status: 200, message: FAILED },
  { name: 'an HTML server error', body: '<h1>Server Error</h1>', status: 500, message: FAILED },
  { name: 'a JSON error', body: { error: 'Too many requests.' }, status: 429, message: 'Too many requests.' },
]) {
  test(`${name} shows a clear message and keeps the current mix playing`, async () => {
    await player.open();
    await player.load(mix(2));
    await player.choose('T1');
    await player.expectPlaying('T1');
    await player.respondWith(body, status);
    await player.search();
    await expect(player.status).toHaveText(message);
    await player.expectPlaying('T1');
    await player.next.click();
    await player.expectPlaying('T2');
  });
}

test('losing the connection shows a clear message', async () => {
  await player.open();
  await player.page.route('**/api/discover', route => route.abort());
  await player.search();
  await expect(player.status).toHaveText('Could not reach Spindle. Check your connection and try again.');
});

test('the search message stays while a track starts, and the button is disabled', async () => {
  await player.open();
  await player.load(mix(2));
  let finish;
  await player.page.unroute('**/api/discover');
  await player.page.route('**/api/discover', async route => {
    await new Promise(resolve => { finish = resolve; });
    await route.fulfill({ json: mix(3) });
  });
  await player.search();
  await player.choose('T2');
  await player.expectPlaying('T2');
  await expect(player.status).toHaveText('Finding music…');
  await expect(player.page.getByRole('button', { name: 'Create my mix' })).toBeDisabled();
  finish();
  await expect(player.tracks).toHaveCount(3);
  await expect(player.page.getByRole('button', { name: 'Create my mix' })).toBeEnabled();
});
