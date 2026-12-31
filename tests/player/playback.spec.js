import { expect, test } from '@playwright/test';
import { mix, Player } from './helpers.js';

let player;
test.beforeEach(async ({ page }) => { player = new Player(page); });

test('Next on a new mix starts with the first track', async () => {
  await player.open();
  await player.load(mix(3));
  await player.next.click();
  await player.expectPlaying('T1');
  await player.next.click();
  await player.expectPlaying('T2');
});

test('a new mix starts again from its first track', async () => {
  await player.open();
  await player.load(mix(3));
  await player.choose('T3');
  await player.expectPlaying('T3');
  await player.load(mix(2));
  await expect(player.tracks).toHaveCount(2);
  await player.next.click();
  await player.expectPlaying('T1');
});

test('Next continues from a manually chosen track', async () => {
  await player.open();
  await player.load(mix(3));
  await player.choose('T2');
  await player.expectPlaying('T2');
  await player.next.click();
  await player.expectPlaying('T3');
});

test('Previous on the first track reports the start of the mix until another track plays', async () => {
  await player.open();
  await player.load(mix(2));
  await player.choose('T1');
  await player.expectPlaying('T1');
  await player.previous.click();
  await expect(player.status).toHaveText('Start of mix.');
  await player.next.click();
  await player.expectPlaying('T2');
  await expect(player.status).toBeEmpty();
});

test('Next on the last track reports the end of the mix until another track plays', async () => {
  await player.open();
  await player.load(mix(2));
  await player.choose('T2');
  await player.expectPlaying('T2');
  await player.next.click();
  await expect(player.status).toHaveText('End of mix.');
  await player.previous.click();
  await player.expectPlaying('T1');
  await expect(player.status).toBeEmpty();
});

test('the next track starts when one finishes', async () => {
  await player.open();
  await player.load(mix(2, { seconds: 1 }));
  await player.choose('T1');
  await expect(player.page.locator('#now-playing')).toHaveText('T2 — Artist');
  await expect(player.status).toHaveText('End of mix.');
  await expect(player.page.locator('#record')).not.toHaveClass(/spinning/);
});

test('a track that fails to load is skipped', async () => {
  await player.open({ broken: [2] });
  await player.load(mix(3));
  await player.choose('T1');
  await player.expectPlaying('T1');
  await player.next.click();
  await player.expectPlaying('T3');
});

test('shuffle keeps the current track and plays every other track once', async () => {
  await player.open();
  await player.load(mix(5));
  await player.choose('T3');
  await player.expectPlaying('T3');
  await player.shuffle.click();
  await expect(player.shuffle).toHaveAttribute('aria-pressed', 'true');
  const heard = ['T3 — Artist'];
  for (let i = 0; i < 4; i++) {
    await player.next.click();
    heard.push(await player.page.locator('#now-playing').textContent());
  }
  expect(heard.toSorted()).toEqual([1, 2, 3, 4, 5].map(n => `T${n} — Artist`));
  await player.next.click();
  await expect(player.status).toHaveText('End of mix.');
});

test('turning shuffle off returns to the original order', async () => {
  await player.open();
  await player.load(mix(4));
  await player.choose('T2');
  await player.shuffle.click();
  await player.shuffle.click();
  await expect(player.shuffle).toHaveAttribute('aria-pressed', 'false');
  await player.next.click();
  await player.expectPlaying('T3');
});
