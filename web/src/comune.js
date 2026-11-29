'use strict';
/* Parti condivise: colori, icone, suoni, immagini, cartoncini. */

const C = {
  pink: '#EE7F95', sky: '#5BB8DE', brown: '#4A3A2E', peach: '#F4B489', cream: '#F6EDD3',
  paper: '#FFFDF5', ink: '#1D1A17', yellow: '#F5D45A', lilac: '#B79CF0', mint: '#9FDCA8', red: '#F26B6B'
};

const app = document.getElementById('app');

/* crea un elemento: el('button.paper', {onclick}, 'testo', figlio...) */
function el(spec, attrs, ...kids) {
  const [tag, ...cls] = spec.split('.');
  const e = document.createElement(tag || 'div');
  if (cls.length) e.className = cls.join(' ');
  if (attrs) for (const [k, v] of Object.entries(attrs)) {
    if (v == null) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v);
    else if (k === 'style' && typeof v === 'object') {
      for (const [sk, sv] of Object.entries(v)) {
        if (sk.startsWith('--')) e.style.setProperty(sk, sv); else e.style[sk] = sv;
      }
    }
    else if (k === 'html') e.innerHTML = v;
    else e.setAttribute(k, v);
  }
  for (const k of kids.flat()) if (k != null) e.append(k.nodeType ? k : document.createTextNode(k));
  return e;
}

/* ---------------------------------------------------------------- suono dei tasti */
let audioCtx = null, clickBuf = null;
function initAudio() {
  if (audioCtx) return;
  try {
    audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    fetch('audio/click.mp3').then(r => r.arrayBuffer()).then(b => audioCtx.decodeAudioData(b)).then(buf => { clickBuf = buf; });
  } catch (e) { audioCtx = null; }
}
function click() {
  if (!audioCtx || !clickBuf) return;
  if (audioCtx.state === 'suspended') audioCtx.resume();
  const s = audioCtx.createBufferSource(), g = audioCtx.createGain();
  g.gain.value = 0.6;
  s.buffer = clickBuf; s.connect(g).connect(audioCtx.destination); s.start();
}
document.addEventListener('pointerdown', initAudio, { once: true, capture: true });

/* cartoncino-pulsante con suono */
function button(text, fill, onclick, extra) {
  const b = el('button.paper', extra, text);
  if (fill) b.style.setProperty('--fill', fill);
  b.addEventListener('click', e => { click(); onclick && onclick(e); });
  return b;
}

/* ---------------------------------------------------------------- icone */
const ICONS = {
  back: '<path d="M18 12H6M11.5 6.4 6 12l5.5 5.6"/>',
  next: '<path d="M6 12h12M12.5 6.4 18 12l-5.5 5.6"/>',
  note: '<ellipse cx="8.4" cy="17.1" rx="3.3" ry="2.4" transform="rotate(-20 8.4 17.1)" fill="currentColor" stroke="none"/><path d="M11 17V3.5c1.4 1.6 4.6 2.4 3.6 7"/>',
  replay: '<path d="M16.3 6.2A6.6 6.6 0 1 0 18.6 12"/><path d="M11.5 4.9l4.8 1.3-1.2 4.8"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  minus: '<path d="M5 12h14"/>',
  rotL: '<path d="M7.7 6.2A6.6 6.6 0 1 1 5.4 12"/><path d="M12.5 4.9 7.7 6.2l1.2 4.8"/>',
  rotR: '<path d="M16.3 6.2A6.6 6.6 0 1 0 18.6 12"/><path d="M11.5 4.9l4.8 1.3-1.2 4.8"/>',
  trash: '<path d="M5 7h14M10 4h4M7 7l1 13h8l1-13"/>',
  download: '<path d="M12 4v11M7 10.5l5 5 5-5M5 20h14"/>'
};
function icon(name) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('class', 'icon');
  s.setAttribute('aria-hidden', 'true');
  s.setAttribute('fill', 'none');
  s.setAttribute('stroke', 'currentColor');
  s.setAttribute('stroke-width', '2.6');
  s.setAttribute('stroke-linecap', 'round');
  s.setAttribute('stroke-linejoin', 'round');
  s.innerHTML = ICONS[name];
  return s;
}

/* ---------------------------------------------------------------- caricamento */
const imgCache = {};
function loadImage(src) {
  if (!imgCache[src]) imgCache[src] = new Promise((ok, ko) => {
    const i = new Image();
    i.onload = () => ok(i);
    i.onerror = () => ko(new Error('immagine mancante: ' + src));
    i.src = src;
  });
  return imgCache[src];
}
const loadText = src => fetch(src).then(r => { if (!r.ok) throw new Error(src); return r.text(); });

/* pixel di un'immagine (per trasparenze e mappe dei pezzi) */
function pixels(img) {
  const c = document.createElement('canvas');
  c.width = img.naturalWidth; c.height = img.naturalHeight;
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(img, 0, 0);
  return g.getImageData(0, 0, c.width, c.height);
}

/* generatore casuale con seme (per l'ordine delle domande) */
function seeded(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function shuffle(arr, rnd = Math.random) {
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

/* salvataggio locale, che può mancare */
const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* niente */ } }
};

/* ---------------------------------------------------------------- schermate */
let cleanup = null;
function show(screen, bg) {
  if (cleanup) { cleanup(); cleanup = null; }
  stopConfetti();
  app.replaceChildren();
  const s = el('div.screen' + (bg ? '.' + bg : ''));
  s.append(screen);
  app.append(s);
  return s;
}
function onLeave(fn) { cleanup = fn; }

function topbar(title, onBack, ...right) {
  const back = button('', C.paper, onBack, { 'aria-label': 'Indietro', class: 'paper back' });
  back.append(icon('back'));
  return el('div.topbar', null, back, el('h1.display', null, title), ...right);
}

function stagger(nodes, step = 110, start = 0) {
  nodes.forEach((n, i) => { n.classList.add('fade'); n.style.animationDelay = (start + i * step) + 'ms'; });
}

/* ---------------------------------------------------------------- coriandoli */
let confettiRun = 0;
function confetti(colors) {
  const cv = document.getElementById('confetti');
  const g = cv.getContext('2d');
  const run = ++confettiRun;
  const dpr = window.devicePixelRatio || 1;
  cv.width = innerWidth * dpr; cv.height = innerHeight * dpr;
  const parts = Array.from({ length: 70 }, () => ({
    x: Math.random(), y: -Math.random() * 0.6, v: 0.25 + Math.random() * 0.35,
    r: Math.random() * 360, c: colors[Math.floor(Math.random() * colors.length)]
  }));
  const t0 = performance.now();
  (function frame(now) {
    if (run !== confettiRun) return;
    const t = (now - t0) / 1000, W = cv.width, H = cv.height, a = 8 * dpr;
    g.clearRect(0, 0, W, H);
    let alive = false;
    g.lineWidth = 2.2 * dpr; g.strokeStyle = C.ink;
    for (const p of parts) {
      const y = (p.y + t * p.v) * H;
      if (y > H + 40) continue;
      alive = true;
      g.save();
      g.translate(p.x * W + Math.sin(t * 3 + p.r) * 14 * dpr, y);
      g.rotate((p.r + t * 200) * Math.PI / 180);
      g.beginPath(); g.ellipse(0, 0, a, a * 1.6, 0, 0, Math.PI * 2);
      g.fillStyle = p.c; g.fill(); g.stroke();
      g.restore();
    }
    if (alive) requestAnimationFrame(frame); else g.clearRect(0, 0, W, H);
  })(t0);
}
function stopConfetti() {
  confettiRun++;
  const cv = document.getElementById('confetti');
  cv.getContext('2d').clearRect(0, 0, cv.width, cv.height);
}

/* ---------------------------------------------------------------- scelta del disegno */
const IMAGES = 5;
function showPicker(title, subtitle, onPick) {
  const grid = el('div.thumbs');
  for (let n = 1; n <= IMAGES; n++) {
    const b = button('', C.paper, () => onPick(n), { class: 'paper thumb', 'aria-label': 'Disegno ' + n });
    b.append(el('img', { src: 'miniature/' + n + '.webp', alt: '' }));
    grid.append(b);
  }
  stagger([...grid.children], 70);
  show(el('div', null,
    topbar(title, showMenu),
    el('div.picker', null, el('span.paper.sub', null, subtitle), grid)
  ), 'bg-crema');
}

/* ---------------------------------------------------------------- menu */
function showMenu() {
  const won = store.get('won', 0);
  const items = [
    ['QUIZ A TEMPO', "4 domande, 15 secondi l'una", C.pink, '1.5deg', showQuiz],
    ['COLORA LE PARTI', 'trascina i secchielli', C.paper, '-1.2deg', () => showPicker('COLORA LE PARTI', 'Scegli il disegno da colorare', showColor)],
    ['COLLAGE', 'luna, nuvole e accessori', C.yellow, '1deg', () => showPicker('COLLAGE', 'Scegli la scena da decorare', showCollage)]
  ];
  const btns = items.map(([t, s, c, r, fn]) => {
    const b = button('', c, fn, { class: 'paper menu-btn' });
    b.append(el('span', null, t), el('small', null, s));
    b.style.rotate = r;
    return b;
  });
  btns[0].style.marginTop = '34px';
  stagger(btns, 120, 150);
  const col = el('div.menu-col', null,
    el('div.paper.display.title-card', { style: { '--fill': C.cream } }, 'OLIVIA'),
    el('div.sub', null, 'FAN GAME  ·  QUIZ  ·  COLORI  ·  COLLAGE'),
    btns,
    el('div.progress', null, won === 0 ? 'Vinci una sessione per sbloccare il primo video!' : 'Sessioni vinte: ' + won),
    el('div.note', null, 'Gioco fatto da un fan, non ufficiale'),
    installButton()
  );
  const deco = [
    ['st_margherita', '3%', '4%', -12, 130], ['st_farfalla', '78%', '5%', 14, 124], ['st_vinile', '80%', '72%', 0, 150],
    ['st_fiocco', '5%', '74%', 10, 118], ['st_stella', '86%', '34%', 18, 76], ['st_cuore', '10%', '40%', -8, 90]
  ].map(([n, x, y, r, s]) => el('img.deco', {
    src: 'img/' + n + '.webp', alt: '',
    style: { left: x, top: y, width: s + 'px', rotate: r + 'deg' }
  }));
  show(el('div.menu', null, deco, col), 'bg-cielo');
}

/* ---------------------------------------------------------------- installazione sul telefono */
let installEvent = null;   // Android/Chrome: la richiesta di installazione, da usare al clic
addEventListener('beforeinstallprompt', e => { e.preventDefault(); installEvent = e; });
const isStandalone = () => matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
const isIOS = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const isPhone = () => matchMedia('(pointer: coarse)').matches;

function installButton() {
  if (isStandalone() || !isPhone() || window.top !== window) return null;
  const b = button('', C.mint, showInstall, { class: 'paper install-btn' });
  b.append(icon('download'), 'Metti il gioco sul telefono');
  return b;
}

async function showInstall() {
  if (installEvent) {                       // Android: finestra di installazione del sistema
    installEvent.prompt();
    try { await installEvent.userChoice; } catch (e) { /* niente */ }
    installEvent = null;
    return;
  }
  const close = button('Chiudi', C.paper, () => box.remove());
  const shareIcon = '<svg viewBox="0 0 24 24" class="icon" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 15V3M8 7l4-4 4 4"/><path d="M7 10H5v11h14V10h-2"/></svg>';
  const steps = isIOS()
    ? [el('li', { html: 'Tocca <b>Condividi</b> ' + shareIcon + ' nella barra di Safari' }),
       el('li', { html: 'Scorri e scegli <b>Aggiungi alla schermata Home</b>' }),
       el('li', { html: 'Tocca <b>Aggiungi</b>: l\u2019icona compare tra le tue app' })]
    : [el('li', { html: 'Apri il menu del browser (i tre puntini)' }),
       el('li', { html: 'Scegli <b>Installa app</b> o <b>Aggiungi a schermata Home</b>' })];
  const profile = isIOS()
    ? el('div.alt', null,
        el('p', null, 'Oppure installa l\u2019icona con un profilo:'),
        el('a.paper', { href: 'olivia.mobileconfig', style: { '--fill': C.yellow } }, icon('download'), 'Scarica il profilo'),
        el('p.small', null, 'Poi apri Impostazioni \u2192 Profilo scaricato \u2192 Installa.'))
    : null;
  const box = el('div.saved.install', null,
    el('div.paper.install-card', { style: { '--fill': C.cream } },
      el('h2.display', null, 'METTI OLIVIA SUL TELEFONO'),
      el('ol', null, steps), profile),
    close);
  document.body.append(box);
}
