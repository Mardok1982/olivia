'use strict';
/* Collage: gli oggetti si trascinano dal vassoio alla scena. Quelli "dietro" stanno dietro la ragazza,
   quelli "davanti" sopra. Finiti gli oggetti si scrive il nome e si scarica l'immagine. */

async function showCollage(image) {
  const dir = 'collage/' + image + '/';
  const txt = await loadText(dir + 'oggetti.txt');
  const kinds = [];
  for (const ln of txt.split('\n')) {
    if (!ln.trim() || ln.startsWith('#')) continue;
    const p = ln.trim().split('|');
    kinds.push({ name: p[0], front: p[3] === '1', placed: p[4] === '1', x: +p[1], y: +p[2] });
  }
  const [sky, girl] = await Promise.all([loadImage(dir + 'sfondo.webp'), loadImage(dir + 'figura.webp')]);
  for (const k of kinds) { k.img = await loadImage(dir + k.name + '.webp'); k.px = pixels(k.img); }
  await document.fonts.load('80px Firma');
  const girlPx = pixels(girl);
  const W = sky.naturalWidth, H = sky.naturalHeight;

  let items = [], selected = null, name = '';
  const touchScreen = matchMedia('(pointer: coarse)').matches;
  const view = el('canvas', { width: W, height: H, role: 'img', 'aria-label': 'Scena del collage', style: { touchAction: 'none', cursor: 'default' } });
  const g = view.getContext('2d');
  const trash = el('div.trash', { 'aria-hidden': 'true' }, icon('trash'));
  const frame = el('div.frame', null, view);
  const frameBox = el('div.frame-box', null, frame, trash);
  const hint = el('div.paper.note');

  // vassoio
  const tray = el('div.paper.tray');
  const thumbs = kinds.map(k => {
    const t = el('div.item', { title: k.name }, el('img', { src: k.img.src, alt: k.name }));
    t.addEventListener('pointerdown', e => trayDrag(e, k, t));
    tray.append(t);
    return t;
  });

  // strumenti per l'oggetto selezionato
  const tool = (ic, label, fn) => { const b = button('', C.paper, fn, { class: 'paper', 'aria-label': label, title: label }); b.append(icon(ic)); return b; };
  const tools = el('div.tools', null,
    tool('rotL', 'Ruota a sinistra', () => change(0, -15)),
    tool('rotR', 'Ruota a destra', () => change(0, 15)),
    tool('minus', 'Rimpicciolisci', () => change(1 / 1.15, 0)),
    tool('plus', 'Ingrandisci', () => change(1.15, 0)),
    tool('trash', "Togli l'oggetto", () => { if (selected) remove(selected); }));
  const toolsBox = el('div', null, el('div.keys', { style: { marginBottom: '8px' } }, "Oggetto selezionato: rotellina per ingrandire, Maiusc + rotellina per ruotare, Canc per toglierlo."), tools);

  // fine: nome e download
  const input = el('input', { type: 'text', placeholder: 'Scrivi il tuo nome', maxlength: '28', 'aria-label': 'Il tuo nome' });
  input.addEventListener('input', () => { name = input.value.trim(); paint(); });
  const download = button('', C.pink, save); download.append(icon('download'), "Scarica l'immagine");
  const finish = el('div.name-box', null, input, download);

  const restart = button('Ricomincia', C.paper, () => { input.value = ''; name = ''; reset(); }, { class: 'paper', style: 'height:52px;font-size:17px' });
  const side = el('div.side', null, hint, tray, finish, touchScreen ? null : toolsBox);
  show(el('div.game', null,
    topbar('COLLAGE', () => showPicker('COLLAGE', 'Scegli la scena da decorare', showCollage), restart),
    el('div.body', null, el('div.stage', null, frameBox), side)
  ), 'bg-crema');

  function fit() {
    const r = frameBox.getBoundingClientRect();
    const s = Math.min((r.width - 14) / W, (r.height - 14) / H);
    frame.style.width = W * s + 'px'; frame.style.height = H * s + 'px';
  }
  const ro = new ResizeObserver(fit); ro.observe(frameBox);
  const onKey = e => {
    if (!selected || e.target === input) return;
    if (e.key === 'Delete' || e.key === 'Backspace') { e.preventDefault(); remove(selected); }
  };
  addEventListener('keydown', onKey);
  onLeave(() => { ro.disconnect(); removeEventListener('keydown', onKey); });

  // ---------------------------------------------------------------- scena
  function drawItem(c, it) {
    const im = it.kind.img;
    c.save(); c.translate(it.x, it.y); c.rotate(it.rot * Math.PI / 180); c.scale(it.scale, it.scale);
    c.drawImage(im, -im.naturalWidth / 2, -im.naturalHeight / 2);
    c.restore();
  }
  function drawScene(c) {
    c.clearRect(0, 0, W, H);
    c.drawImage(sky, 0, 0);
    for (const it of items) if (!it.kind.front) drawItem(c, it);
    c.drawImage(girl, 0, 0);
    for (const it of items) if (it.kind.front) drawItem(c, it);
    if (name) {
      let size = H * 0.1;
      c.font = `${size}px Firma`;
      const tw = c.measureText(name).width;
      if (tw > W * 0.8) size *= W * 0.8 / tw;
      c.font = `${size}px Firma`; c.textAlign = 'center';
      const y = H * 0.115;
      c.fillStyle = C.paper; c.fillText(name, W / 2 + size * 0.03, y + size * 0.04);
      c.fillStyle = C.ink; c.fillText(name, W / 2, y);
    }
  }
  function paint() {
    drawScene(g);
    if (selected && items.includes(selected)) {
      const im = selected.kind.img;
      g.save(); g.translate(selected.x, selected.y); g.rotate(selected.rot * Math.PI / 180);
      const w = im.naturalWidth * selected.scale + 16, h = im.naturalHeight * selected.scale + 16;
      g.setLineDash([14, 10]); g.lineWidth = 4; g.strokeStyle = C.ink;
      g.strokeRect(-w / 2, -h / 2, w, h);
      g.restore();
    }
    [...tools.children].forEach(b => b.disabled = !selected);
  }

  function refresh() {
    let left = 0;
    kinds.forEach((k, i) => {
      const placed = items.some(it => it.kind === k);
      thumbs[i].classList.toggle('used', placed);
      if (!placed) left++;
    });
    const doneAll = left === 0;
    tray.style.display = doneAll ? 'none' : '';
    finish.style.display = doneAll ? '' : 'none';
    hint.textContent = doneAll
      ? "Scrivi il tuo nome e scarica il collage. Puoi ancora spostare gli oggetti."
      : touchScreen
        ? 'Trascina gli oggetti sulla scena. Con due dita li ruoti e ingrandisci; per toglierli, portali nel cestino.'
        : 'Trascina gli oggetti sulla scena. Cliccane uno per ruotarlo, ingrandirlo o toglierlo.';
  }
  function reset() {
    items = kinds.filter(k => k.placed).map(k => ({ kind: k, x: k.x, y: k.y, scale: 1, rot: 0 }));
    selected = null; refresh(); paint();
  }
  function remove(it) {
    items = items.filter(x => x !== it);
    if (selected === it) selected = null;
    refresh(); paint();
  }
  function change(mul, rot) {
    if (!selected) return;
    if (mul) selected.scale = Math.max(0.15, Math.min(5, selected.scale * mul));
    selected.rot += rot;
    paint();
  }

  // ---------------------------------------------------------------- tocco e mouse
  function toImage(cx, cy) {
    const r = view.getBoundingClientRect();
    return [(cx - r.left) / r.width * W, (cy - r.top) / r.height * H];
  }
  function hitItem(it, x, y) {
    const im = it.kind.img, a = -it.rot * Math.PI / 180;
    const dx = (x - it.x) / it.scale, dy = (y - it.y) / it.scale;
    const qx = dx * Math.cos(a) - dy * Math.sin(a) + im.naturalWidth / 2;
    const qy = dx * Math.sin(a) + dy * Math.cos(a) + im.naturalHeight / 2;
    if (qx < 0 || qy < 0 || qx >= im.naturalWidth || qy >= im.naturalHeight) return false;
    return it.kind.px.data[(Math.floor(qy) * im.naturalWidth + Math.floor(qx)) * 4 + 3] > 30;
  }
  function hit(x, y) {
    for (let i = items.length - 1; i >= 0; i--) if (items[i].kind.front && hitItem(items[i], x, y)) return items[i];
    const gx = Math.floor(x), gy = Math.floor(y);
    if (gx >= 0 && gy >= 0 && gx < W && gy < H && girlPx.data[(gy * W + gx) * 4 + 3] > 128) return null;
    for (let i = items.length - 1; i >= 0; i--) if (!items[i].kind.front && hitItem(items[i], x, y)) return items[i];
    return null;
  }
  function overTrash(cx, cy) {
    const r = trash.getBoundingClientRect();
    return Math.hypot(cx - (r.left + r.width / 2), cy - (r.top + r.height / 2)) < r.width * 0.75;
  }

  /* un dito (o il mouse) sposta l'oggetto; con due dita lo si ruota e ingrandisce */
  const touches = new Map();
  let drag = null;   // { it, lx, ly } con un dito, { it, d0, a0, s0, r0, mx, my } con due
  const pinchInfo = () => {
    const [p, q] = [...touches.values()];
    const [px, py] = toImage(p.x, p.y), [qx, qy] = toImage(q.x, q.y);
    return { d: Math.hypot(qx - px, qy - py), a: Math.atan2(qy - py, qx - px) * 180 / Math.PI, mx: (px + qx) / 2, my: (py + qy) / 2 };
  };
  function startPinch() {
    const it = drag && drag.it;
    if (!it) return;
    const p = pinchInfo();
    drag = { it, d0: Math.max(1, p.d), a0: p.a, s0: it.scale, r0: it.rot, mx: p.mx, my: p.my, pinch: true };
    trash.classList.remove('show', 'over');
  }
  view.addEventListener('pointerdown', e => {
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    view.setPointerCapture(e.pointerId);
    e.preventDefault();
    if (touches.size === 2) { startPinch(); return; }
    if (touches.size > 2) return;
    const [x, y] = toImage(e.clientX, e.clientY);
    const it = hit(x, y);
    selected = it;
    drag = it ? { it, lx: x, ly: y } : null;
    if (it) {
      items = items.filter(o => o !== it); items.push(it);
      trash.classList.add('show');
      view.style.cursor = 'grabbing';
    }
    paint();
  });
  view.addEventListener('pointermove', e => {
    if (!touches.has(e.pointerId)) return;
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (!drag) return;
    const it = drag.it;
    if (drag.pinch) {
      if (touches.size < 2) return;
      const p = pinchInfo();
      it.scale = Math.max(0.15, Math.min(5, drag.s0 * p.d / drag.d0));
      it.rot = drag.r0 + (p.a - drag.a0);
      it.x += p.mx - drag.mx; it.y += p.my - drag.my; drag.mx = p.mx; drag.my = p.my;
    } else {
      const [mx, my] = toImage(e.clientX, e.clientY);
      it.x += mx - drag.lx; it.y += my - drag.ly; drag.lx = mx; drag.ly = my;
      trash.classList.toggle('over', overTrash(e.clientX, e.clientY));
    }
    paint();
  });
  const lift = e => {
    if (!touches.delete(e.pointerId)) return;
    if (drag && drag.pinch) {
      // tolto un dito: si continua a trascinare con quello rimasto
      if (touches.size === 1) {
        const [p] = [...touches.values()];
        const [x, y] = toImage(p.x, p.y);
        drag = { it: drag.it, lx: x, ly: y };
      } else drag = null;
      return;
    }
    if (touches.size) return;
    view.style.cursor = 'default';
    const del = trash.classList.contains('over');
    trash.classList.remove('show', 'over');
    if (del && drag) remove(drag.it);
    drag = null;
  };
  view.addEventListener('pointerup', lift);
  view.addEventListener('pointercancel', lift);
  view.addEventListener('pointermove', e => {
    if (e.buttons || e.pointerType !== 'mouse') return;
    const [x, y] = toImage(e.clientX, e.clientY);
    view.style.cursor = hit(x, y) ? 'grab' : 'default';
  });
  view.addEventListener('wheel', e => {
    if (!selected) return;
    e.preventDefault();
    if (e.shiftKey) change(0, (e.deltaY || e.deltaX) > 0 ? 8 : -8);
    else change(e.deltaY > 0 ? 1 / 1.08 : 1.08, 0);
  }, { passive: false });

  /* dal vassoio: l'oggetto si stacca appena il mouse si muove e segue il puntatore fino al rilascio */
  function trayDrag(e, kind, thumb) {
    e.preventDefault();
    const sx = e.clientX, sy = e.clientY;
    let ghost = null;
    const move = ev => {
      if (!ghost && Math.hypot(ev.clientX - sx, ev.clientY - sy) > 6) {
        const s = view.getBoundingClientRect().width / W;
        ghost = el('img.ghost', { src: kind.img.src, alt: '', style: { width: Math.max(40, kind.img.naturalWidth * s) + 'px', opacity: '0.85' } });
        document.body.append(ghost);
        thumb.style.opacity = '0.3';
      }
      if (ghost) {
        ghost.style.left = ev.clientX - ghost.offsetWidth / 2 + 'px';
        ghost.style.top = ev.clientY - ghost.offsetHeight / 2 + 'px';
      }
    };
    const up = ev => {
      removeEventListener('pointermove', move); removeEventListener('pointerup', up); removeEventListener('pointercancel', up);
      thumb.style.opacity = '';
      if (ev.type !== 'pointerup') { if (ghost) ghost.remove(); return; }
      const r = view.getBoundingClientRect();
      let x, y;
      if (ghost) {
        ghost.remove();
        if (ev.clientX < r.left || ev.clientY < r.top || ev.clientX > r.right || ev.clientY > r.bottom) return;
        [x, y] = toImage(ev.clientX, ev.clientY);
      } else { x = W / 2; y = H / 2; }   // clic semplice: l'oggetto va in mezzo alla scena
      click();
      const it = { kind, x: Math.max(0, Math.min(W, x)), y: Math.max(0, Math.min(H, y)), scale: 1, rot: 0 };
      items.push(it); selected = it;
      refresh(); paint();
    };
    addEventListener('pointermove', move); addEventListener('pointerup', up); addEventListener('pointercancel', up);
  }

  async function save() {
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    drawScene(c.getContext('2d'));
    const blob = await new Promise(ok => c.toBlob(ok, 'image/png'));
    const filename = 'collage_olivia_' + Date.now() + '.png';
    const dl = window.claude && window.claude.use ? await window.claude.use('downloads') : null;
    if (dl) {
      try { await dl.save({ filename, data: blob }); }
      catch (e) { if (e && e.code !== 'declined') hint.textContent = "Non sono riuscito a scaricare l'immagine da qui."; }
      return;
    }
    const file = new File([blob], filename, { type: 'image/png' });
    if (touchScreen && navigator.canShare && navigator.canShare({ files: [file] })) {
      try { await navigator.share({ files: [file], title: 'Il mio collage' }); return; }
      catch (e) { if (e && e.name === 'AbortError') return; }
    }
    if (touchScreen) { showSaved(blob); return; }
    const a = el('a', { href: URL.createObjectURL(blob), download: filename });
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
  }

  /* ultima risorsa sul telefono: l'immagine a schermo intero, da tenere premuta e salvare */
  function showSaved(blob) {
    const url = URL.createObjectURL(blob);
    const close = button('Chiudi', C.paper, () => { box.remove(); URL.revokeObjectURL(url); });
    const box = el('div.saved', null,
      el('div.chip', null, "Tieni premuto sull'immagine e scegli \u201cSalva in Foto\u201d"),
      el('img', { src: url, alt: 'Il tuo collage' }), close);
    document.body.append(box);
  }

  reset();
}
