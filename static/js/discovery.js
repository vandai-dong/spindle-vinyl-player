(() => {
  const button = document.getElementById('discover');
  const status = document.getElementById('discovery-status');
  const results = document.getElementById('discovery-results');
  const listContainer = document.getElementById('track-list');
  const mixResults = document.getElementById('mix-results');
  const playerContainer = document.getElementById('player-container');
  const previous = document.getElementById('previous-track');
  const next = document.getElementById('next-track');
  let tracks = [], index = 0, player, ready = false, failures = 0;
  const script = document.createElement('script');
  script.src = 'https://www.youtube.com/iframe_api';
  document.head.appendChild(script);
  window.onYouTubeIframeAPIReady = () => {
    player = new YT.Player('youtube-player', {height: '240', width: '100%', events: {
      onReady: () => { ready = true; },
      onStateChange: event => { if (event.data === YT.PlayerState.ENDED) step(1); if (event.data === YT.PlayerState.PLAYING) failures = 0; },
      onError: () => { failures++; if (failures < tracks.length && index + 1 < tracks.length) step(1); else status.textContent = 'Playback is unavailable. Choose another track or try again.'; }
    }});
  };
  function play(i) {
    if (!ready) { status.textContent = 'The YouTube player is still loading. Please try again.'; return; }
    index = i;
    status.textContent = 'Playing: ' + tracks[i].title + '. Use the player to start playback if autoplay is blocked.';
    player.loadVideoById(tracks[i].video_id);
    listContainer.querySelectorAll('button').forEach((el, n) => el.setAttribute('aria-current', n === i ? 'true' : 'false'));
  }
  function step(delta) { const i = index + delta; if (i >= 0 && i < tracks.length) play(i); else status.textContent = 'End of playlist.'; }
  previous.addEventListener('click', () => step(-1));
  next.addEventListener('click', () => step(1));
  document.getElementById('discovery-form').addEventListener('submit', async event => {
    event.preventDefault();
    const theme = document.getElementById('theme').value.trim();
    const minutes = Number(document.querySelector('[name=minutes]:checked').value);
    if (!theme || theme.length > 200) { status.textContent = 'Enter a theme of up to 200 characters.'; return; }
    button.disabled = true; status.textContent = 'Finding music…';
    try {
      const response = await fetch('/api/discover', {method: 'POST', headers: {'Content-Type': 'application/json', 'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value}, body: JSON.stringify({theme, minutes})});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Discovery failed.');
      tracks = data.tracks; index = 0; failures = 0; results.replaceChildren(); listContainer.replaceChildren(); mixResults.hidden = false;
      if (player && ready) player.stopVideo();
      playerContainer.hidden = Boolean(data.demo);
      const heading = document.createElement('h2'); heading.textContent = data.title; results.appendChild(heading);
      const description = document.createElement('p'); description.textContent = data.description; results.appendChild(description);
      const length = document.createElement('p'); length.textContent = `Approximate length: ${Math.floor((data.total_seconds || 0) / 60)} minutes of ${minutes} requested.`; results.appendChild(length);
      const list = document.createElement('ol');
      tracks.forEach((track, i) => { const li = document.createElement('li'); if (data.demo) { li.textContent = track.title + ' — ' + track.channel; } else { const b = document.createElement('button'); b.type = 'button'; b.textContent = track.title + ' — ' + track.channel; b.addEventListener('click', () => { failures = 0; play(i); }); li.appendChild(b); } list.appendChild(li); });
      listContainer.appendChild(list); previous.hidden = next.hidden = !tracks.length;
      status.textContent = data.demo ? 'Demo mix: these sample tracks cannot be played.' : tracks.length ? 'Your mix is ready. Choose a track to start listening.' : 'No playable tracks found. Try another theme.';
    } catch (error) { status.textContent = error.message || 'Discovery failed. Please try again.'; }
    finally { button.disabled = false; }
  });
})();
