import { expect } from '@playwright/test';

/** A silent 8-bit mono WAV file. */
function silence(seconds) {
  const rate = 8000, length = rate * seconds, wav = Buffer.alloc(44 + length, 128);
  wav.write('RIFF', 0); wav.writeUInt32LE(36 + length, 4); wav.write('WAVEfmt ', 8);
  wav.writeUInt32LE(16, 16); wav.writeUInt16LE(1, 20); wav.writeUInt16LE(1, 22);
  wav.writeUInt32LE(rate, 24); wav.writeUInt32LE(rate, 28); wav.writeUInt16LE(1, 32); wav.writeUInt16LE(8, 34);
  wav.write('data', 36); wav.writeUInt32LE(length, 40);
  return wav;
}

/** A discovery response with tracks "T1", "T2"...; `seconds` is the length of each audio file. */
export function mix(count, { seconds = 30 } = {}) {
  return {
    title: 'Test mix', description: 'For testing.', total_seconds: count * 180,
    tracks: Array.from({ length: count }, (_, i) => ({
      id: `t${i + 1}`, title: `T${i + 1}`, artist: 'Artist', duration_seconds: 180,
      stream_url: `/test-audio/${seconds}/${i + 1}`,
    })),
  };
}

export class Player {
  constructor(page) {
    this.page = page;
    this.status = page.locator('#discovery-status');
    this.tracks = page.locator('#track-list li');
    this.next = page.getByRole('button', { name: 'Next' });
    this.previous = page.getByRole('button', { name: 'Previous' });
    this.shuffle = page.getByRole('button', { name: 'Shuffle' });
  }

  /** Open the page with playable audio, except for the track numbers in `broken`. */
  async open({ broken = [] } = {}) {
    await this.page.route('**/test-audio/*/*', route => {
      const [seconds, number] = route.request().url().split('/').slice(-2).map(Number);
      return broken.includes(number) ? route.fulfill({ status: 404 })
        : route.fulfill({ contentType: 'audio/wav', body: silence(seconds) });
    });
    await this.page.goto('/');
  }

  /** Replace the discovery API's response. A string body is sent as is; anything else as JSON. */
  async respondWith(body, status = 200) {
    await this.page.unroute('**/api/discover');
    await this.page.route('**/api/discover', route => route.fulfill({
      status, contentType: typeof body === 'string' ? 'text/html' : 'application/json',
      body: typeof body === 'string' ? body : JSON.stringify(body),
    }));
  }

  async search(theme = 'rainy night') {
    await this.page.getByLabel('What are you in the mood for?').fill(theme);
    await this.page.getByRole('button', { name: 'Create my mix' }).click();
  }

  async load(response) {
    await this.respondWith(response);
    await this.search();
    await expect(this.status).toHaveText('Your mix is ready. Choose a track to listen.');
  }

  choose(title) { return this.page.getByRole('button', { name: `${title} — Artist` }).click(); }

  /** Check that this track is selected, highlighted and really playing. */
  async expectPlaying(title) {
    await expect(this.page.locator('#now-playing')).toHaveText(`${title} — Artist`);
    await expect(this.page.locator('#track-list [aria-current=true]')).toHaveText(`${title} — Artist`);
    await expect.poll(() => this.page.locator('#audio').evaluate(a => !a.paused && a.currentTime > 0)).toBe(true);
    await expect(this.page.locator('#record')).toHaveClass(/spinning/);
  }
}
