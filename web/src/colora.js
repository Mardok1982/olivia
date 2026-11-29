'use strict';
/* Colora le parti: si trascina un secchiello sopra un pezzo bianco; se il colore è giusto
   il pezzo si riempie con i colori originali, partendo dal punto in cui lo si lascia. */

function bucketSVG(color) {
  return `<svg viewBox="-34 -54 68 90" aria-hidden="true">
    <path d="M-26 -24 A26 26 0 0 1 26 -24" fill="none" stroke="${C.ink}" stroke-width="2.6" stroke-linecap="round"/>
    <clipPath id="b${color.slice(1)}"><path d="M-30 -22 L30 -22 L23 32 L-23 32 Z"/></clipPath>
    <path d="M-30 -22 L30 -22 L23 32 L-23 32 Z" fill="${C.paper}"/>
    <g clip-path="url(#b${color.slice(1)})" fill="${color}">
      <rect x="-32" y="-24" width="64" height="16"/><circle cx="-12" cy="-6" r="7"/><circle cx="10" cy="-4" r="9"/>
    </g>
    <path d="M-30 -22 L30 -22 L23 32 L-23 32 Z" fill="none" stroke="${C.ink}" stroke-width="2.6" stroke-linejoin="round"/>
    <ellipse cx="0" cy="-22" rx="30" ry="6" fill="${color}" stroke="${C.ink}" stroke-width="2.6"/>
  </svg>`;
}

async function showColor(image) {
  const dir = 'colora/' + image + '/';
  const [txt, full, base, labelImg] = await Promise.all([
    loadText(dir + 'pezzi.txt'), loadImage(dir + 'full.webp'), loadImage(dir + 'base.webp'), loadImage(dir + 'label.png')]);
  const colors = [], names = [], pieceBucket = [0];
  for (const ln of txt.split('\n')) {
    const p = ln.trim().split('|');
    if (p[0] === 'C') { colors.push(p[1]); names.push(p[2]); }
    else if (p[0] === 'P') pieceBucket[+p[1]] = +p[2];
  }
  const total = pieceBucket.length - 1;
  const W = full.naturalWidth, H = full.naturalHeight;

  // mappa dei pezzi e riquadri
  const lab = pixels(labelImg).data, labels = new Uint8Array(W * H);
  const box = Array.from({ length: total + 1 }, () => [W, H, -1, -1]);
  for (let i = 0, y = 0; y < H; y++) for (let x = 0; x < W; x++, i++) {
    let id = lab[i * 4];
    if (id > total) id = 0;
    labels[i] = id;
    if (id) { const b = box[id]; if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (x > b[2]) b[2] = x; if (y > b[3]) b[3] = y; }
  }
  const fullPx = pixels(full);

  // disegno corrente (pezzi già colorati) + tela mostrata
  const cur = document.createElement('canvas'); cur.width = W; cur.height = H;
  const cg = cur.getContext('2d');
  const view = el('canvas', { width: W, height: H, role: 'img', 'aria-label': 'Disegno da colorare' });
  const vg = view.getContext('2d');
  let filled, done, anim = null, raf = 0;

  const frame = el('div.frame', null, view);
  const frameBox = el('div.frame-box', null, frame);
  const msg = el('div.chip', { 'aria-live': 'polite' });
  const badge = el('div.paper.badge');
  const endRow = el('div.row', { style: { display: 'none' } },
    button('Ricomincia', C.paper, reset),
    (() => { const b = button('', C.pink, () => showPicker('COLORA LE PARTI', 'Scegli il disegno da colorare', showColor)); b.append('Altro disegno', icon('next')); return b; })());
  const buckets = el('div.buckets');
  colors.forEach((c, i) => {
    const b = el('div.bucket', { title: names[i] });
    b.innerHTML = bucketSVG(c);
    b.append(el('span', null, names[i]));
    b.addEventListener('pointerdown', e => startDrag(e, i, b));
    buckets.append(b);
  });
  const side = el('div.side', null,
    el('div.paper.note', null, 'Trascina un secchiello sul pezzo bianco del disegno. Se il colore è quello giusto, il pezzo si colora.'),
    buckets, endRow);

  show(el('div.game', null,
    topbar('COLORA LE PARTI', () => showPicker('COLORA LE PARTI', 'Scegli il disegno da colorare', showColor), badge),
    el('div.body', null, el('div.stage', null, frameBox, msg), side)
  ), 'bg-crema');

  function fit() {
    const r = frameBox.getBoundingClientRect();
    const s = Math.min((r.width - 14) / W, (r.height - 14) / H);
    frame.style.width = W * s + 'px'; frame.style.height = H * s + 'px';
  }
  const ro = new ResizeObserver(fit); ro.observe(frameBox);
  onLeave(() => { ro.disconnect(); cancelAnimationFrame(raf); });

  function say(m) { msg.textContent = m; }
  function progress() { badge.textContent = done + '/' + total; }
  function reset() {
    cg.clearRect(0, 0, W, H); cg.drawImage(base, 0, 0);
    filled = new Array(total + 1).fill(false); done = 0; anim = null;
    endRow.style.display = 'none'; stopConfetti();
    say('Trascina un secchiello sul pezzo da colorare'); progress(); paint();
  }

  // ---------------------------------------------------------------- disegno e riempimento
  function pieceLayer(id) {
    const [x0, y0, x1, y1] = box[id], w = x1 - x0 + 1, h = y1 - y0 + 1;
    const out = new ImageData(w, h), d = out.data, s = fullPx.data;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const gi = (y0 + y) * W + x0 + x;
      if (labels[gi] !== id) continue;
      const o = (y * w + x) * 4, si = gi * 4;
      d[o] = s[si]; d[o + 1] = s[si + 1]; d[o + 2] = s[si + 2]; d[o + 3] = 255;
    }
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    c.getContext('2d').putImageData(out, 0, 0);
    return c;
  }
  function commit() {
    if (!anim) return;
    cg.drawImage(anim.layer, box[anim.id][0], box[anim.id][1]);
    anim = null;
  }
  function paint() {
    vg.clearRect(0, 0, W, H);
    vg.drawImage(cur, 0, 0);
    if (anim) {
      const p = Math.min(1, (performance.now() - anim.t0) / 450);
      const [x0, y0, x1, y1] = box[anim.id];
      const maxR = Math.hypot(Math.max(anim.x - x0, x1 - anim.x), Math.max(anim.y - y0, y1 - anim.y));
      vg.save(); vg.beginPath(); vg.arc(anim.x, anim.y, Math.max(1, maxR * p), 0, Math.PI * 2); vg.clip();
      vg.drawImage(anim.layer, x0, y0); vg.restore();
      if (p >= 1) { commit(); paint(); return; }
      raf = requestAnimationFrame(paint);
    }
  }

  /* pezzo sotto il punto; se si cade su una linea nera cerca il più vicino entro pochi pixel */
  function pieceAt(x, y) {
    const rad = Math.max(3, Math.round(W * 0.012));
    let best = 0, bestD = Infinity;
    for (let dy = -rad; dy <= rad; dy++) for (let dx = -rad; dx <= rad; dx++) {
      const xx = x + dx, yy = y + dy;
      if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
      const id = labels[yy * W + xx], d = dx * dx + dy * dy;
      if (id && d < bestD) { bestD = d; best = id; }
    }
    return best;
  }

  function drop(bucket, cx, cy) {
    const r = view.getBoundingClientRect();
    if (cx < r.left || cy < r.top || cx > r.right || cy > r.bottom) return;
    const x = Math.round((cx - r.left) / r.width * W), y = Math.round((cy - r.top) / r.height * H);
    const id = pieceAt(x, y);
    if (!id) return say('Lascia il colore su un pezzo del disegno');
    if (filled[id]) return say('Questo pezzo è già colorato');
    if (pieceBucket[id] !== bucket) {
      frame.classList.remove('shake'); void frame.offsetWidth; frame.classList.add('shake');
      return say('Mmh, qui ci vuole un altro colore!');
    }
    filled[id] = true; done++;
    commit();
    anim = { id, x, y, t0: performance.now(), layer: pieceLayer(id) };
    cancelAnimationFrame(raf); paint();
    progress();
    say(done === total ? 'Capolavoro! Il disegno è completo' : `Perfetto! Pezzi colorati: ${done} su ${total}`);
    if (done === total) {
      setTimeout(() => confetti(colors), 300);
      endRow.style.display = ''; stagger([endRow], 0, 600);
    }
  }

  // ---------------------------------------------------------------- trascinamento del secchiello
  function startDrag(e, i, node) {
    e.preventDefault();
    click();
    const ghost = el('div.ghost', null, el('div.dot', { style: { background: colors[i] } }));
    ghost.insertAdjacentHTML('beforeend', bucketSVG(colors[i]));
    document.body.append(ghost);
    node.classList.add('lifted');
    const move = ev => { ghost.style.left = ev.clientX + 'px'; ghost.style.top = ev.clientY + 'px'; };
    move(e);
    const up = ev => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up);
      ghost.remove(); node.classList.remove('lifted');
      if (ev.type === 'pointerup') drop(i, ev.clientX, ev.clientY);
    };
    addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('pointercancel', up);
  }

  reset();
}
