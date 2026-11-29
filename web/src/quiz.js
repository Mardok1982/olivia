'use strict';
/* Quiz a tempo: sessioni da 4 domande, 15 secondi l'una; con 3 risposte giuste parte il video. */

const PER_SESSION = 4, SECONDS = 15, TO_WIN = 3;
let questionBank = null;

async function bank() {
  if (!questionBank) {
    const txt = await loadText('domande.txt');
    questionBank = txt.split('\n').map(l => l.trim())
      .filter(l => l && !l.startsWith('#')).map(l => l.split('|')).filter(p => p.length === 5);
  }
  return questionBank;
}

/* le 4 domande della sessione: stesso ordine del gioco Android (ciclo dopo ciclo), risposte mescolate */
function sessionQuestions(raw) {
  const won = store.get('won', 0);
  const per = Math.floor(raw.length / PER_SESSION);
  const cycle = Math.floor(won / per), pos = won % per;
  const order = shuffle(raw.map((_, i) => i), seeded(1000 + cycle));
  const out = [];
  for (let k = 0; k < PER_SESSION; k++) {
    const p = raw[order[pos * PER_SESSION + k]];
    const idx = shuffle([1, 2, 3, 4]);
    out.push({ text: p[0], answers: idx.map(i => p[i]), correct: idx.indexOf(1) });
  }
  return out;
}

async function showQuiz() {
  const raw = await bank();
  let session, index, score, locked, timerId, started;

  const label = el('div.label.display');
  const dots = el('div.dots', { 'aria-label': 'Risposte' }, [0, 1, 2, 3].map(() => el('span')));
  const bar = el('div.bar'), secs = el('div.secs');
  const counter = el('div.counter');
  const qcard = el('div.paper.qcard', { style: { '--fill': C.cream } });
  const answers = [0, 1, 2, 3].map(i => button('', C.paper, () => choose(i)));
  const back = button('', C.paper, showMenu, { class: 'paper back', 'aria-label': 'Torna al menu' });
  back.append(icon('back'));
  const content = el('div.quiz', null,
    el('div.head', null, back, label, dots),
    el('div.timer', null, el('div.track', null, bar), secs),
    counter, qcard, el('div.answers', null, answers));
  const screen = show(content, 'bg-cielo');
  onLeave(() => clearInterval(timerId));

  function start() {
    session = sessionQuestions(raw);
    index = 0; score = 0;
    label.textContent = 'SESSIONE ' + (store.get('won', 0) + 1);
    [...dots.children].forEach(d => d.className = '');
    if (screen.firstChild !== content) screen.replaceChildren(content);
    showQuestion();
  }

  function showQuestion() {
    const q = session[index];
    counter.textContent = `DOMANDA ${index + 1} DI ${PER_SESSION}`;
    qcard.textContent = q.text;
    stagger([qcard], 0);
    answers.forEach((a, i) => {
      a.textContent = q.answers[i];
      a.classList.remove('ok', 'ko');
      a.disabled = false;
      a.classList.remove('fade'); void a.offsetWidth;
    });
    stagger(answers, 70, 80);
    locked = false;
    started = performance.now();
    clearInterval(timerId);
    timerId = setInterval(tick, 50);
    tick();
  }

  function tick() {
    const left = Math.max(0, SECONDS - (performance.now() - started) / 1000);
    const f = left / SECONDS;
    bar.style.width = (f * 100) + '%';
    bar.style.background = f > 0.33 ? C.pink : C.red;
    secs.textContent = Math.ceil(left);
    if (left <= 0) choose(-1);
  }

  function choose(k) {
    if (locked) return;
    locked = true;
    clearInterval(timerId);
    const q = session[index];
    const ok = k === q.correct;
    if (ok) score++;
    answers[q.correct].classList.add('ok');
    if (k >= 0 && !ok) answers[k].classList.add('ko');
    if (k < 0) { bar.style.width = '0'; secs.textContent = '0'; }
    answers.forEach(a => a.disabled = true);
    dots.children[index].className = ok ? 'ok' : 'ko';
    setTimeout(() => {
      index++;
      if (index < session.length) showQuestion(); else end();
    }, 1300);
  }

  function end() {
    if (score >= TO_WIN) {
      const n = store.get('won', 0) + 1;
      store.set('won', n);
      showWin(score, n, showQuiz);
      return;
    }
    const card = el('div.paper.display.big', { style: { '--fill': C.cream } }, el('span', null, 'PECCATO!'), el('span', null, score + ' SU 4'));
    const retry = button('Riprova la sessione', C.pink, start, { class: 'paper btn' });
    const menu = button('Torna al menu', C.paper, showMenu, { class: 'paper btn' });
    stagger([card, retry, menu], 120);
    screen.replaceChildren(el('div.panel', null, card,
      el('p', null, `Per vincere il video servono almeno ${TO_WIN} risposte giuste.`), retry, menu));
  }

  start();
}

/* ---------------------------------------------------------------- video di vittoria */
const SONGS = ['drivers license', 'good 4 u', 'deja vu', 'traitor', 'brutal', 'happier',
  'vampire', 'bad idea right?', 'get him back!', 'obsessed', "can't catch me now",
  'drop dead', 'the cure', 'begged', 'ballad of a homeschooled girl', 'favorite crime'];
const STICKERS = ['margherita', 'rosa', 'tulipani', 'farfalla', 'fiocco', 'occhiali', 'stella', 'cuore',
  'scarpe', 'stivali', 'sneakers', 'chitarra', 'cassetta', 'cuffie', 'ciliegie', 'luna'];
const slug = t => t.toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '_').replace(/^_+|_+$/g, '');

async function showWin(score, sessionNo, playAgain) {
  const DURATION = 10, BEAT = 60 / 132;
  const song = SONGS[Math.floor(Math.random() * SONGS.length)];
  const scoreLine = `Sessione ${sessionNo}  ·  ${score} su 4`;
  const picks = shuffle(STICKERS.slice()).slice(0, 8);
  const [bg, vinyl, grain, ...stickers] = await Promise.all([
    loadImage('img/bg_rosa.webp'), loadImage('img/st_vinile.webp'), loadImage('img/grana.png'),
    ...picks.map(n => loadImage('img/st_' + n + '.webp'))]);
  await document.fonts.load('40px Anton');
  const slots = [
    [0.14, 0.30, -14, 0.26, 0], [0.86, 0.28, 12, 0.25, 1], [0.12, 0.50, 8, 0.24, 0],
    [0.88, 0.50, -10, 0.24, 1], [0.20, 0.06, 10, 0.22, 2], [0.82, 0.07, -8, 0.22, 2],
    [0.16, 0.72, -6, 0.26, 3], [0.84, 0.74, 9, 0.26, 3]];
  const petals = Array.from({ length: 22 }, () => [Math.random(), Math.random(), 0.05 + Math.random() * 0.08, Math.random() * 360]);

  const cv = el('canvas');
  const g = cv.getContext('2d');
  const box = el('div.box', null, cv);
  const listen = el('a.paper', { href: 'https://open.spotify.com/search/' + encodeURIComponent('Olivia Rodrigo ' + song), target: '_blank', rel: 'noopener', style: { '--fill': C.yellow } }, icon('note'), `Ascolta "${song}" su Spotify`);
  listen.addEventListener('click', click);
  const replay = button('', C.paper, play); replay.append(icon('replay'), 'Rivedi');
  const next = button('', C.pink, playAgain); next.append('Prossima', icon('next'));
  const menu = button('Menu', C.cream, showMenu);
  const btns = el('div.btns', { style: { display: 'none' } }, listen, el('div.row', null, replay, next), menu);
  // se il browser blocca la musica partita da sola, basta un clic per farla sentire
  const unmute = button('', C.yellow, () => { unmute.style.display = 'none'; if (audio) audio.play().catch(() => {}); },
    { class: 'paper', style: 'position:absolute;top:14px;right:14px;height:48px;font-size:15px;display:none' });
  unmute.append(icon('note'), 'Attiva la musica');
  const needTap = () => { unmute.style.display = ''; };
  box.append(btns, unmute);
  show(el('div.win', null, box));

  const dpr = window.devicePixelRatio || 1;
  function layout() {
    const h = Math.min(innerHeight - 30, (innerWidth - 30) * 19.5 / 9);
    const w = h * 9 / 19.5;
    box.style.width = w + 'px'; box.style.height = h + 'px';
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
  }
  layout();
  addEventListener('resize', layout);

  let audio = null, t0 = 0, raf = 0, stopT = 0, finished = false;
  const grainPat = g.createPattern(grain, 'repeat');
  onLeave(() => { cancelAnimationFrame(raf); clearTimeout(stopT); if (audio) audio.pause(); removeEventListener('resize', layout); });

  function play() {
    btns.style.display = 'none';
    finished = false;
    if (audio) audio.pause();
    audio = new Audio('audio/' + slug(song) + '.mp3');
    audio.onerror = () => { audio = new Audio('audio/jingle.mp3'); audio.play().catch(needTap); };
    unmute.style.display = 'none';
    audio.play().catch(needTap);
    clearTimeout(stopT);
    stopT = setTimeout(() => audio && audio.pause(), 10000);
    t0 = performance.now();
    cancelAnimationFrame(raf);
    raf = requestAnimationFrame(draw);
  }

  const clamp = v => Math.max(0, Math.min(1, v));
  const easeOutBack = x => { const c1 = 1.70158, c3 = c1 + 1, y = x - 1; return 1 + c3 * y * y * y + c1 * y * y; };
  const easeOut = x => 1 - (1 - x) ** 3;
  const rad = d => d * Math.PI / 180;

  function drawImg(img, cx, cy, size, rot) {
    const sc = size / Math.max(img.naturalWidth, img.naturalHeight);
    g.save(); g.translate(cx, cy); g.rotate(rad(rot)); g.scale(sc, sc);
    g.drawImage(img, -img.naturalWidth / 2, -img.naturalHeight / 2);
    g.restore();
  }
  function rr(x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
  function card(cw, ch, color) {
    const off = 6 * dpr, r = 14 * dpr;
    g.fillStyle = C.ink; rr(-cw / 2 + off, -ch / 2 + off, cw, ch, r); g.fill();
    g.fillStyle = color; rr(-cw / 2, -ch / 2, cw, ch, r); g.fill();
    g.lineWidth = 2.5 * dpr; g.strokeStyle = C.ink; g.stroke();
    const tw = cw * 0.16, th = ch * 0.16;
    g.fillStyle = 'rgba(245,212,90,0.7)';
    for (const [x, a] of [[-cw / 2 + tw * 0.4, -35], [cw / 2 - tw * 0.4, 35]]) {
      g.save(); g.translate(x, -ch / 2); g.rotate(rad(a)); g.fillRect(-tw / 2, -th / 2, tw, th); g.restore();
    }
  }
  function noteIcon(cx, cy, size) {
    const h = size / 2;
    g.save();
    g.strokeStyle = g.fillStyle = C.ink; g.lineWidth = size * 0.13; g.lineCap = g.lineJoin = 'round';
    g.save(); g.translate(cx - h * 0.4, cy + h * 0.57); g.rotate(rad(-20));
    g.beginPath(); g.ellipse(0, 0, h * 0.38, h * 0.29, 0, 0, Math.PI * 2); g.fill(); g.restore();
    const sx = cx - h * 0.08;
    g.beginPath(); g.moveTo(sx, cy + h * 0.5); g.lineTo(sx, cy - h * 0.86);
    g.bezierCurveTo(sx + h * 0.3, cy - h * 0.5, sx + h * 0.85, cy - h * 0.45, sx + h * 0.6, cy + h * 0.05);
    g.stroke(); g.restore();
  }

  function draw(now) {
    const w = cv.width, h = cv.height;
    const t = Math.min(DURATION, (now - t0) / 1000);
    const beat = Math.pow(1 - ((t % BEAT) / BEAT), 3);
    const s = Math.max(w / bg.naturalWidth, h / bg.naturalHeight);
    g.drawImage(bg, (w - bg.naturalWidth * s) / 2, (h - bg.naturalHeight * s) / 2, bg.naturalWidth * s, bg.naturalHeight * s);
    // petali che cadono
    g.lineWidth = 2.5 * dpr; g.strokeStyle = C.ink; g.fillStyle = C.paper;
    for (const p of petals) {
      const y = ((p[1] + t * p[2]) % 1.1) * h - h * 0.05;
      const x = p[0] * w + Math.sin(t * 1.5 + p[3]) * w * 0.03;
      g.save(); g.translate(x, y); g.rotate(rad(p[3] + t * 60));
      g.beginPath(); g.ellipse(0, 0, w * 0.012, w * 0.02, 0, 0, Math.PI * 2); g.fill(); g.stroke();
      g.restore();
    }
    // vinile che gira
    const vt = clamp((t - 1.0) / 0.8);
    if (vt > 0) drawImg(vinyl, w * 0.5, h * 0.37, w * 0.5 * easeOutBack(vt) * (1 + 0.025 * beat), t * 140);
    // adesivi che entrano a tempo
    slots.forEach((sl, i) => {
      const st = clamp((t - 0.3 - i * BEAT * 0.5) / 0.7);
      if (st <= 0) return;
      const e = easeOutBack(st), tx = sl[0] * w, ty = sl[1] * h;
      let fx = tx, fy = ty;
      if (sl[4] === 0) fx = -w * 0.3; else if (sl[4] === 1) fx = w * 1.3; else if (sl[4] === 2) fy = -h * 0.2; else fy = h * 1.2;
      drawImg(stickers[i], fx + (tx - fx) * e, fy + (ty - fy) * e, w * sl[3] * (1 + 0.06 * beat), sl[2] + Math.sin(t * 2.2 + i) * 5);
    });
    // "Hai vinto!"
    const ht = clamp(t / 0.7);
    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    if (ht > 0) {
      g.save(); g.translate(w * 0.5, h * 0.15); g.rotate(rad(-4));
      const sc = easeOutBack(ht); g.scale(sc, sc);
      const cw = w * 0.66, ch = w * 0.27;
      card(cw, ch, C.cream);
      g.fillStyle = C.ink;
      g.font = `${w * 0.13}px Anton`; g.fillText('HAI VINTO!', 0, ch * 0.08);
      g.font = `600 ${w * 0.036}px Oswald`; g.fillText(scoreLine.toUpperCase(), 0, ch * 0.34);
      g.restore();
    }
    // la canzone, battuta a macchina
    const ct = clamp((t - 2.4) / 0.6);
    if (ct > 0) {
      g.save(); g.translate(w * 0.5, h * 0.6 + (1 - easeOut(ct)) * h * 0.3); g.rotate(rad(2.5));
      const cw = w * 0.84, ch = w * 0.3;
      card(cw, ch, C.paper);
      g.fillStyle = C.ink;
      g.font = `600 ${w * 0.034}px Oswald`; g.fillText('LA TUA CANZONE DI OLIVIA', 0, -ch * 0.18);
      let size = w * 0.1;
      g.font = `${size}px Anton`;
      const tw = g.measureText(song).width + size * 1.17;
      if (tw > cw * 0.88) size *= cw * 0.88 / tw;
      g.font = `${size}px Anton`;
      const n = Math.floor(Math.min(song.length, Math.max(0, (t - 2.9) / 0.07)));
      let shown = song.slice(0, n);
      if (n < song.length && Math.floor(t * 4) % 2 === 0) shown += '|';
      const icon = size * 0.95, gap = size * 0.22;
      const startX = -(icon + gap + g.measureText(song).width) / 2, base = ch * 0.24;
      noteIcon(startX + icon / 2, base - size * 0.36, icon);
      g.fillStyle = C.ink; g.textAlign = 'left';
      g.fillText(shown, startX + icon + gap, base);
      g.restore();
    }
    // grana di carta e barra di avanzamento
    g.save(); g.scale(dpr, dpr); g.fillStyle = grainPat; g.fillRect(0, 0, w / dpr, h / dpr); g.restore();
    const bh = 5 * dpr;
    g.fillStyle = C.paper; g.fillRect(0, h - bh, w, bh);
    g.fillStyle = C.ink; g.fillRect(0, h - bh, w * (t / DURATION), bh);
    if (t >= DURATION) {
      if (!finished) {
        finished = true;
        btns.style.display = '';
        stagger([...btns.children], 120);
      }
    } else raf = requestAnimationFrame(draw);
  }

  play();
}
