(() => {
  const panel = document.querySelector('.ome-panel');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const selector = panel.querySelector('.ome-rooms');
  if (selector) {
    const rooms = [
      ['rail', 'Last Train from Blackpine', 59],
      ['summer', 'Summer 1988', 78],
      ['river', 'When the River Goes Quiet', 74],
      ['tide', 'The Captain’s Last Tide', 77],
      ['house', 'The Midnight Portrait', 66],
      ['hotel', 'The Thirteenth Chime', 64]
    ];
    const scene = panel.querySelector('img.ome-scene');
    const film = panel.querySelector('.ome-film');
    const toggle = panel.querySelector('.ome-motion');
    const [previous, next] = selector.querySelectorAll('button');
    const link = selector.querySelector('a');
    let selected = 0;
    let paused = motion.matches || Boolean(navigator.connection?.saveData);
    let inView = !window.IntersectionObserver;

    // One player for all six scenes. Leave the matching still in place until playback starts.
    function updateControl() {
      toggle.classList.toggle('playing', !film.paused);
      toggle.setAttribute('aria-label', film.paused ? 'Play scene' : 'Pause scene');
    }
    function syncFilm() {
      if (paused || !inView || document.hidden) {
        film.pause();
        return;
      }
      if (!film.hasAttribute('src')) {
        film.src = 'one-more-escape/' + rooms[selected][0] + '.mp4';
      }
      film.play().catch(updateControl);
    }
    film.addEventListener('playing', () => {
      film.classList.add('has-frame');
      updateControl();
    });
    film.addEventListener('pause', updateControl);
    film.addEventListener('error', () => {
      film.classList.remove('has-frame');
      toggle.hidden = true;
    });
    toggle.addEventListener('click', () => {
      paused = !film.paused;
      syncFilm();
    });
    motion.addEventListener('change', () => {
      paused = motion.matches || Boolean(navigator.connection?.saveData);
      syncFilm();
    });
    document.addEventListener('visibilitychange', syncFilm);
    if (window.IntersectionObserver) {
      new IntersectionObserver(([entry]) => {
        inView = entry.isIntersecting;
        syncFilm();
      }).observe(film);
    }
    toggle.hidden = false;
    syncFilm();

    function changeRoom(step) {
      selected = (selected + step + rooms.length) % rooms.length;
      const [key, name, focus] = rooms[selected];
      film.pause();
      film.classList.remove('has-frame');
      film.removeAttribute('src');
      film.load();
      toggle.hidden = false;
      scene.src = 'one-more-escape/' + key + '.webp';
      panel.style.setProperty('--focus', focus + '%');
      selector.querySelector('span').textContent = 'Room ' + (selected + 1) + ' of ' + rooms.length;
      link.textContent = name;
      link.hash = 'room-' + key;
      syncFilm();
    }
    previous.addEventListener('click', () => changeRoom(-1));
    next.addEventListener('click', () => changeRoom(1));
    selector.hidden = false;
  }

  // Keep the still logo when animation is unavailable or unwanted.
  if (motion.matches || navigator.connection?.saveData || !window.IntersectionObserver ||
      typeof goldenThreshold !== 'function') return;
  const logo = panel.querySelector('h2');
  const canvas = logo.querySelector('canvas');
  if (!canvas.getContext('2d')) return;
  const closed = logo.querySelector('img');
  function animateOnce() {
    const draw = goldenThreshold(canvas, closed);
    function play(start) {
      function frame(now) {
        const elapsed = (now - start) / 1000;
        if (elapsed >= 6 || motion.matches) {
          canvas.hidden = true;
          logo.classList.remove('is-playing');
          return;
        }
        draw(elapsed);
        canvas.hidden = false;
        logo.classList.add('is-playing');
        requestAnimationFrame(frame);
      }
      frame(start);
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.intersectionRatio < 0.7) return;
      observer.disconnect();
      requestAnimationFrame(play);
    }, {threshold: 0.7});
    observer.observe(logo);
  }
  if (closed.complete && closed.naturalWidth) animateOnce();
  else closed.addEventListener('load', animateOnce, {once: true});
})();
