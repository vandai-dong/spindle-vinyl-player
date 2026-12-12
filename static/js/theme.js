(() => {
  const button = document.getElementById('play');
  if (!button) return;
  const tracks = [...document.querySelectorAll('#tracks li')];
  const status = document.getElementById('status');
  const progress = document.getElementById('progress');
  let index = 0, elapsed = 0, started = 0, timer = null;
  function update() {
    const track = tracks[index];
    const duration = Number(track.dataset.duration);
    const now = elapsed + Date.now() - started;
    progress.value = Math.min(100, now / duration * 100);
    if (now >= duration) {
      index++;
      elapsed = 0;
      started = Date.now();
      if (index === tracks.length) {
        clearInterval(timer); timer = null; index = 0;
        button.textContent = 'Replay simulation'; status.textContent = 'Mix finished'; progress.value = 0;
      } else {
        status.textContent = 'Simulating: ' + tracks[index].dataset.title + ' — ' + tracks[index].dataset.artist;
      }
    }
  }
  button.addEventListener('click', () => {
    if (timer) {
      elapsed += Date.now() - started; clearInterval(timer); timer = null;
      button.textContent = 'Resume simulation'; status.textContent = 'Paused';
    } else {
      started = Date.now(); button.textContent = 'Pause simulation';
      status.textContent = 'Simulating: ' + tracks[index].dataset.title + ' — ' + tracks[index].dataset.artist;
      timer = setInterval(update, 500);
    }
  });
})();
