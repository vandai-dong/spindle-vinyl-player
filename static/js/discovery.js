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
  let tracks = [], index = 0, failures = 0;

  function select(i) {
    if (i < 0 || i >= tracks.length) { status.textContent = 'End of mix.'; return; }
    index = i;
    const track = tracks[i];
    audio.src = track.stream_url;
    nowPlaying.textContent = `${track.title} — ${track.artist}`;
    listContainer.querySelectorAll('button').forEach((el, n) => el.setAttribute('aria-current', n === i ? 'true' : 'false'));
    audio.play().catch(() => { status.textContent = 'Press play in the player to start listening.'; });
  }
  previous.addEventListener('click', () => { failures = 0; select(index - 1); });
  next.addEventListener('click', () => { failures = 0; select(index + 1); });
  audio.addEventListener('play', () => { record.classList.add('spinning'); failures = 0; });
  audio.addEventListener('pause', () => record.classList.remove('spinning'));
  audio.addEventListener('ended', () => { record.classList.remove('spinning'); select(index + 1); });
  audio.addEventListener('error', () => {
    failures++;
    if (failures < tracks.length && index + 1 < tracks.length) { status.textContent = 'Skipping an unavailable track.'; select(index + 1); }
    else { record.classList.remove('spinning'); status.textContent = 'Playback is unavailable. Try another track.'; }
  });

  form.addEventListener('submit', async event => {
    event.preventDefault();
    const theme = document.getElementById('theme').value.trim();
    const minutes = Number(form.querySelector('[name=minutes]:checked').value);
    if (!theme || theme.length > 200) { status.textContent = 'Enter a theme of up to 200 characters.'; return; }
    button.disabled = true; status.textContent = 'Finding music…';
    try {
      const response = await fetch('/api/discover', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': form.querySelector('[name=csrfmiddlewaretoken]').value}, body: JSON.stringify({theme, minutes})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Discovery failed.');
      audio.pause(); audio.removeAttribute('src'); audio.load(); record.classList.remove('spinning');
      tracks = data.tracks; index = 0; failures = 0;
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
        else { const b = document.createElement('button'); b.type = 'button'; b.textContent = track.title + ' — ' + track.artist; b.addEventListener('click', () => { failures = 0; select(i); }); li.appendChild(b); }
        list.appendChild(li);
      });
      listContainer.appendChild(list);
      status.textContent = data.demo ? 'Demo mix: these sample tracks cannot be played.' : tracks.length ? 'Your mix is ready. Choose a track to listen.' : 'No playable tracks found. Try another theme.';
    } catch (error) { status.textContent = error.message || 'Discovery failed. Please try again.'; }
    finally { button.disabled = false; }
  });
})();
