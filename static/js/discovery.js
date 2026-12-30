(() => {
  const form = document.getElementById('discovery-form');
  const button = document.getElementById('discover');
  const status = document.getElementById('discovery-status');
  const results = document.getElementById('discovery-results');
  const listContainer = document.getElementById('track-list');
  const mixResults = document.getElementById('mix-results');
  const player = document.getElementById('player-container');
  const audio = document.getElementById('audio');
  const record = document.getElementById('record');
  const nowPlaying = document.getElementById('now-playing');
  const previous = document.getElementById('previous-track');
  const next = document.getElementById('next-track');
  const shuffle = document.getElementById('shuffle-tracks');
  let tracks = [], order = [], position = 0, failures = 0, started = false;

  function trackIndex() { return order[position]; }

  function updateShuffleControl(enabled) {
    shuffle.setAttribute('aria-pressed', String(enabled));
    shuffle.classList.toggle('is-active', enabled);
    shuffle.textContent = enabled ? 'Shuffle on' : 'Shuffle';
  }

  function shuffledUpcoming(current) {
    const upcoming = tracks.map((_, i) => i).filter(i => i !== current);
    for (let i = upcoming.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [upcoming[i], upcoming[j]] = [upcoming[j], upcoming[i]];
    }
    return [current, ...upcoming];
  }

  function select(i) {
    if (i < 0 || i >= order.length) { status.textContent = i < 0 ? 'Start of mix.' : 'End of mix.'; return; }
    position = i;
    started = true;
    const track = tracks[trackIndex()];
    audio.src = track.stream_url;
    nowPlaying.textContent = `${track.title} — ${track.artist}`;
    listContainer.querySelectorAll('button').forEach((el, n) => el.setAttribute('aria-current', n === trackIndex() ? 'true' : 'false'));
    audio.play().catch(() => { status.textContent = 'Press play in the player to start listening.'; });
  }
  function selectTrack(i) { select(order.indexOf(i)); }

  previous.addEventListener('click', () => { failures = 0; select(position - 1); });
  next.addEventListener('click', () => { failures = 0; select(started ? position + 1 : position); });
  shuffle.addEventListener('click', () => {
    const enabled = shuffle.getAttribute('aria-pressed') !== 'true';
    const current = trackIndex();
    order = enabled ? shuffledUpcoming(current) : tracks.map((_, i) => i);
    position = order.indexOf(current);
    updateShuffleControl(enabled);
    status.textContent = enabled ? 'Shuffle is on.' : 'Shuffle is off.';
  });
  audio.addEventListener('play', () => { record.classList.add('spinning'); failures = 0; });
  audio.addEventListener('pause', () => record.classList.remove('spinning'));
  // 'playing' fires once a track really starts, unlike 'play'. Keep 'Finding music…' during a search.
  audio.addEventListener('playing', () => { if (!button.disabled) status.textContent = ''; });
  audio.addEventListener('ended', () => { record.classList.remove('spinning'); select(position + 1); });
  audio.addEventListener('error', () => {
    failures++;
    if (failures < tracks.length && position + 1 < order.length) { status.textContent = 'Skipping an unavailable track.'; select(position + 1); }
    else { record.classList.remove('spinning'); status.textContent = 'Playback is unavailable. Try another track.'; }
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const theme = document.getElementById('theme').value.trim();
    const minutes = Number(form.querySelector('[name=minutes]:checked').value);
    if (!theme || theme.length > 200) { status.textContent = 'Enter a theme of up to 200 characters.'; return; }
    button.disabled = true; status.textContent = 'Finding music…';
    try {
      const response = await fetch('/api/discover', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': form.querySelector('[name=csrfmiddlewaretoken]').value}, body: JSON.stringify({theme, minutes})})
        .catch(() => { throw new Error('Could not reach Spindle. Check your connection and try again.'); });
      // Error pages (expired CSRF token, server crash) are HTML, not JSON. Validate before resetting the current mix.
      const data = await response.json().catch(() => null);
      if (!response.ok || !Array.isArray(data?.tracks)) throw new Error(data?.error || (response.status === 403 ? 'Your page has expired. Reload it and try again.' : 'Discovery failed. Please try again.'));
      audio.pause(); audio.removeAttribute('src'); audio.load(); record.classList.remove('spinning');
      tracks = data.tracks; order = tracks.map((_, i) => i); position = 0; failures = 0; started = false;
      updateShuffleControl(false);
      results.replaceChildren(); listContainer.replaceChildren(); mixResults.hidden = false;
      player.hidden = Boolean(data.demo) || !tracks.length;
      nowPlaying.textContent = 'Choose a track to listen';
      const heading = document.createElement('h2'); heading.textContent = data.title; results.appendChild(heading);
      const description = document.createElement('p'); description.textContent = data.description; results.appendChild(description);
      const length = document.createElement('p'); length.textContent = `Approximate length: ${Math.floor((data.total_seconds || 0) / 60)} minutes of ${minutes} requested.`; results.appendChild(length);
      const list = document.createElement('ol');
      tracks.forEach((track, i) => {
        const li = document.createElement('li');
        if (data.demo) li.textContent = track.title + ' — ' + track.channel;
        else { const b = document.createElement('button'); b.type = 'button'; b.textContent = track.title + ' — ' + track.artist; b.addEventListener('click', () => { failures = 0; selectTrack(i); }); li.appendChild(b); }
        list.appendChild(li);
      });
      listContainer.appendChild(list);
      status.textContent = data.demo ? 'Demo mix: these sample tracks cannot be played.' : tracks.length ? 'Your mix is ready. Choose a track to listen.' : 'No playable tracks found. Try another theme.';
    } catch (error) { status.textContent = error.message || 'Discovery failed. Please try again.'; }
    finally { button.disabled = false; }
  });
})();
