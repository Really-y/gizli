// Krallıq səhnəsi – piksel-art atmosfer demosu (orijinal, prosedural)
'use strict';
const W = 480, H = 270, GROUND = 200, WATER = 214;
const cv = document.getElementById('c');
const ctx = cv.getContext('2d');
const world = document.createElement('canvas'); world.width = W; world.height = H;
const wctx = world.getContext('2d');
const light = document.createElement('canvas'); light.width = W; light.height = H;
const lctx = light.getContext('2d');
[ctx, wctx, lctx].forEach(c => c.imageSmoothingEnabled = false);
const buf = wctx.createImageData(W, H);
const px = buf.data;

// ---------- köməkçilər ----------
const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const rgb = c => `rgb(${c[0] | 0},${c[1] | 0},${c[2] | 0})`;
const clamp = (v, a, b) => v < a ? a : v > b ? b : v;
function hash(n) { n = (n | 0) * 374761393; n = (n ^ (n >>> 13)) * 1274126177; return ((n ^ (n >>> 16)) >>> 0) / 4294967296; }
function noise(x) { const i = Math.floor(x), f = x - i, s = f * f * (3 - 2 * f); return hash(i) * (1 - s) + hash(i + 1) * s; }
function fbm(x, oct) { let v = 0, a = .5, f = 1; for (let o = 0; o < oct; o++) { v += noise(x * f + o * 57) * a; a *= .5; f *= 2; } return v; }
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const BAYER = [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5].map(v => (v + .5) / 16);
const dith = (x, y) => BAYER[(y & 3) * 4 + (x & 3)];
function put(x, y, c) { const i = (y * W + x) * 4; px[i] = c[0]; px[i + 1] = c[1]; px[i + 2] = c[2]; px[i + 3] = 255; }

// ---------- günün palitraları ----------
const K = {
  night: { top: '#070a1c', bot: '#1a2246', far: '#1f2848', mid: '#161d3a', forest: '#0e1328', fog: '#2a3460', dark: .66, grass: '#1d3a2c' },
  dawn:  { top: '#2d2f6e', bot: '#f4a070', far: '#9a7096', mid: '#634a76', forest: '#2c2646', fog: '#e8a8a0', dark: .2,  grass: '#4a6a3a' },
  day:   { top: '#3f86d6', bot: '#cdeaf2', far: '#a2c4d6', mid: '#73a0b0', forest: '#3a6a5a', fog: '#e4f2f4', dark: 0,   grass: '#5e9a44' },
  dusk:  { top: '#26245a', bot: '#ff8458', far: '#b05e78', mid: '#6e3a60', forest: '#2a1a38', fog: '#ff9e80', dark: .3,  grass: '#4a5a34' },
};
for (const k in K) for (const p in K[k]) if (typeof K[k][p] === 'string') K[k][p] = hex(K[k][p]);
const KEYS = [[0, 'night'], [.2, 'night'], [.27, 'dawn'], [.36, 'day'], [.64, 'day'], [.73, 'dusk'], [.8, 'night'], [1, 'night']];
function palette(t) {
  for (let i = 0; i < KEYS.length - 1; i++) {
    const [t0, a] = KEYS[i], [t1, b] = KEYS[i + 1];
    if (t >= t0 && t <= t1) {
      const f = (t - t0) / (t1 - t0 || 1), A = K[a], B = K[b], o = {};
      for (const p in A) o[p] = typeof A[p] === 'number' ? A[p] + (B[p] - A[p]) * f : mix(A[p], B[p], f);
      return o;
    }
  }
}

// ---------- sprite generatorları ----------
function sprite(w, h, draw) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); draw(g, (x, y, col) => { g.fillStyle = col; g.fillRect(x, y, 1, 1); }); return c; }

function pine(seed, h) {
  const r = rng(seed), w = Math.round(h * .62) | 1;
  const dark = ['#0f2a24', '#163a2e', '#1f4c38', '#2e6444', '#4a8250'];
  return sprite(w, h, (g, p) => {
    const cx = w >> 1;
    for (let y = 0; y < h - 4; y++) {
      const tier = (y % 7) / 7, base = (y / (h - 4)) * (w / 2);
      const half = Math.max(0, Math.round(base * (.55 + tier * .5) + (r() - .5)));
      for (let x = -half; x <= half; x++) {
        const side = (x + half) / (2 * half + 1);              // işıq sağdan
        let s = Math.floor(side * 3.2 + tier * 1.1 + (r() - .5) * .8);
        if (x === -half || x === half) s = 0;
        p(cx + x, y, dark[clamp(s, 0, 4)]);
      }
    }
    for (let y = h - 5; y < h; y++) { p(cx, y, '#3a2618'); p(cx + 1, y, '#5a3c24'); }
  });
}

function oak(seed, h) {
  const r = rng(seed), w = Math.round(h * .9);
  const cols = ['#1a3326', '#244a30', '#336338', '#4c8040', '#6e9c4a'];
  return sprite(w, h, (g, p) => {
    const blobs = [];
    for (let i = 0; i < 7; i++) blobs.push([w * (.25 + r() * .5), h * (.2 + r() * .35), h * (.16 + r() * .1)]);
    for (let y = 0; y < h * .75; y++) for (let x = 0; x < w; x++) {
      let best = -1, lit = 0;
      for (const [bx, by, br] of blobs) { const d = Math.hypot(x - bx, y - by) / br; if (d < 1 && 1 - d > best) { best = 1 - d; lit = ((x - bx) * .7 - (y - by)) / br; } }
      if (best < 0) continue;
      const v = clamp(Math.floor(lit * 1.6 + 2 + (dith(x, y) - .5) * 1.2), 0, 4);
      p(x, y, best < .12 ? cols[0] : cols[v]);
    }
    const tx = w >> 1;
    for (let y = Math.floor(h * .55); y < h; y++) { p(tx - 1, y, '#2e1e14'); p(tx, y, '#4a3020'); p(tx + 1, y, '#6a4628'); }
    p(tx - 2, h - 1, '#2e1e14'); p(tx + 2, h - 1, '#4a3020');
  });
}

function palisade(n) {
  return sprite(n * 4 + 1, 46, (g, p) => {
    for (let i = 0; i < n; i++) {
      const x0 = i * 4, top = 3 + (i % 2);
      for (let y = top; y < 46; y++) { p(x0, y, '#3a2418'); p(x0 + 1, y, '#7a5232'); p(x0 + 2, y, '#5e3e46'); p(x0 + 3, y, '#3a2418'); }
      p(x0 + 1, top - 1, '#7a5232'); p(x0 + 2, top - 1, '#5e3e46'); p(x0 + 1, top - 2, '#9a6a40');
      for (let y = top + 4; y < 46; y += 9) p(x0 + 1, y, '#9a6a40');
    }
    for (const y of [16, 33]) for (let x = 0; x < n * 4; x++) { p(x, y, '#2a1a12'); p(x, y + 1, '#6a4a2e'); }
  });
}

function rock(seed) {
  const r = rng(seed), w = 7 + (r() * 6 | 0), h = 4 + (r() * 3 | 0);
  return sprite(w, h, (g, p) => {
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const d = Math.hypot((x - w / 2 + .5) / (w / 2), (y - h + .5) / h);
      if (d > 1) continue;
      p(x, y, d > .8 ? '#3a3a4a' : (x - y > w / 3 ? '#8a8a96' : '#5e5e6e'));
    }
  });
}

function banner() {
  return sprite(10, 34, (g, p) => {
    for (let y = 0; y < 34; y++) { p(1, y, '#4a3020'); p(2, y, '#7a5232'); }
    p(1, 0, '#f2c040'); p(2, 0, '#ffe080');
    for (let y = 2; y < 15; y++) for (let x = 3; x < 10; x++) {
      if (y > 11 && x > 5 + (13 - y)) continue;
      p(x, y, x === 3 ? '#7a1a2e' : (y < 4 ? '#e85050' : '#b8283a'));
    }
    p(6, 6, '#f2c040'); p(5, 7, '#f2c040'); p(6, 7, '#ffe080'); p(7, 7, '#f2c040'); p(6, 8, '#f2c040');
  });
}

// ---------- dünya obyektləri ----------
const R = rng(7);
const props = [];
for (let x = -900; x < 900; x += 18 + R() * 34) {
  if (Math.abs(x) < 170) continue;
  const big = R() < .6;
  props.push({ x: x | 0, img: big ? pine(x * 13 | 0, 48 + (R() * 34 | 0)) : oak(x * 7 | 0, 38 + (R() * 18 | 0)), back: R() < .5 });
}
for (let i = 0; i < 14; i++) props.push({ x: (R() * 1200 - 600) | 0, img: rock(i + 3), back: false });
props.push({ x: -160, img: palisade(8), back: false });
props.push({ x: 128, img: palisade(8), back: false });
props.push({ x: 40, img: banner(), back: false });
props.sort((a, b) => (b.back - a.back));

const stars = []; { const r = rng(99); for (let i = 0; i < 160; i++) stars.push([r() * W | 0, r() * 150 | 0, r()]); }
const flies = []; { const r = rng(5); for (let i = 0; i < 26; i++) flies.push({ x: r() * 1000 - 500, y: 140 + r() * 50, p: r() * 9 }); }
const sparks = [];

// hökmdar: LuizMelo "Medieval King Pack" (CC0) – Idle 6 kadr, Run 8 kadr, 155x155, ayaq y=116
const KDIR = '../assets/third_party/luizmelo-medieval-king/';
const kingIdle = new Image(); kingIdle.src = KDIR + 'Idle.png';
const kingRun = new Image(); kingRun.src = KDIR + 'Run.png';

// ---------- vəziyyət ----------
const keys = {};
addEventListener('keydown', e => { keys[e.key] = true; });
addEventListener('keyup', e => { keys[e.key] = false; });
const params = new URLSearchParams(location.search);
let tod = params.has('t') ? +params.get('t') : .3;   // günün vaxtı 0..1
const auto = params.has('auto');
let px_ = params.has('x') ? +params.get('x') : 0, cam = px_ - W / 2, face = 1, dist = 0, time = 0;

// ---------- fon (ImageData) ----------
function drawBackground(P) {
  // səma – dithered zolaqlar
  const steps = 9;
  for (let y = 0; y < GROUND; y++) {
    const f = clamp(y / 178, 0, 1) * steps, i = Math.floor(f), fr = f - i;
    const c0 = mix(P.top, P.bot, i / steps), c1 = mix(P.top, P.bot, Math.min(i + 1, steps) / steps);
    for (let x = 0; x < W; x++) put(x, y, dith(x, y) < fr ? c1 : c0);
  }
  // ulduzlar
  const night = clamp((P.dark - .25) / .4, 0, 1);
  if (night > 0) for (const [sx, sy, sp] of stars) {
    const tw = .5 + .5 * Math.sin(time * 3 + sp * 40);
    if (tw * night > .35) put(((sx - cam * .02) % W + W) % W | 0, sy, mix(P.top, [255, 250, 220], night * (.4 + .6 * tw)));
  }
  // günəş / ay
  const sunP = (tod - .22) / .56, moonP = ((tod + .5) % 1 - .22) / .56;
  const disc = (p, rad, col, glow) => {
    if (p < 0 || p > 1) return;
    const cx = 45 + p * (W - 90), cy = 168 - Math.sin(Math.PI * p) * 126;
    for (let y = -rad * 3; y <= rad * 3; y++) for (let x = -rad * 3; x <= rad * 3; x++) {
      const X = cx + x | 0, Y = cy + y | 0; if (X < 0 || X >= W || Y < 0 || Y >= GROUND) continue;
      const d = Math.hypot(x, y);
      const i = (Y * W + X) * 4, under = [px[i], px[i + 1], px[i + 2]];
      if (d <= rad) put(X, Y, d > rad - 1.2 ? mix(col, under, .3) : col);
      else if (d < rad * 2.6 && dith(X, Y) < glow * (1 - (d - rad) / (rad * 1.6))) put(X, Y, mix(under, col, .35));
    }
  };
  disc(sunP, 10, [255, 236, 170], .8);
  disc(moonP, 7, [226, 230, 255], .5);

  // dağ qatları
  const layer = (par, base, amp, freq, col, rim, oct) => {
    for (let x = 0; x < W; x++) {
      const wx = x + cam * par;
      const h = Math.round(base - fbm(wx * freq, oct) * amp);
      const hl = Math.round(base - fbm((wx - 1) * freq, oct) * amp);
      for (let y = Math.max(0, h); y < GROUND; y++) put(x, y, (y === h && hl > h) ? rim : col);
    }
  };
  const sunCol = mix(P.bot, [255, 255, 255], .2);
  layer(.08, 144, 90, .008, P.far, mix(P.far, sunCol, .35), 4);
  // duman zolağı
  for (let y = 144; y < GROUND; y++) for (let x = 0; x < W; x++) {
    const a = clamp((y - 144) / 54, 0, 1) * .3; if (dith(x + (time * 4 | 0), y) < a) put(x, y, mix(P.far, P.fog, .5));
  }
  layer(.22, 168, 60, .013, P.mid, mix(P.mid, sunCol, .3), 3);
  // uzaq meşə siluetləri (şam zirvələri)
  for (let x = 0; x < W; x++) {
    const wx = x + cam * .45, cell = Math.floor(wx / 9), cx = cell * 9 + 4;
    const th = 18 + hash(cell) * 21, dx = Math.abs(wx - cx);
    const h = Math.round(GROUND - 9 - fbm(wx * .01, 2) * 15 - Math.max(0, th - dx * 3.2));
    for (let y = Math.max(0, h); y < GROUND; y++) put(x, y, P.forest);
  }
  for (let y = GROUND - 21; y < GROUND; y++) for (let x = 0; x < W; x++) {
    if (dith(x - (time * 6 | 0), y) < (y - (GROUND - 21)) / 21 * .25) put(x, y, mix(P.forest, P.fog, .35));
  }
  // torpaq
  for (let x = 0; x < W; x++) {
    const wx = x + cam | 0;
    const tuft = hash(wx * 3) < .3 ? 1 : 0;
    for (let y = GROUND - tuft; y < WATER; y++) {
      const d = y - GROUND;
      let c = d <= 0 ? mix(P.grass, [180, 220, 120], .25) : d < 3 ? P.grass : mix([70, 48, 34], P.grass, .12);
      if (d >= 3 && hash(wx * 31 + y * 7) < .08) c = [104, 76, 54];
      if (d === WATER - GROUND - 1) c = [46, 32, 26];
      put(x, y, c);
    }
  }
}

// ---------- tonqal ----------
const FIRE_X = 0;
function fire(dt) {
  for (let i = 0; i < 7; i++) sparks.push({ x: FIRE_X + (Math.random() - .5) * 12, y: GROUND - 3, vx: (Math.random() - .5) * 8, vy: -20 - Math.random() * 34, l: 1 });
  for (const s of sparks) { s.x += s.vx * dt; s.y += s.vy * dt; s.l -= dt * (1.6 + Math.random()); s.vx += Math.sin(time * 5 + s.y) * dt * 8; }
  while (sparks.length && sparks[0].l <= 0) sparks.shift();
}
function drawFire(g) {
  const sx = FIRE_X - cam | 0;
  // odun
  g.fillStyle = '#2a1810'; g.fillRect(sx - 11, GROUND - 3, 22, 3);
  g.fillStyle = '#6a4228'; g.fillRect(sx - 10, GROUND - 4, 9, 2); g.fillRect(sx + 2, GROUND - 4, 9, 2);
  g.fillStyle = '#8a5a34'; g.fillRect(sx - 9, GROUND - 4, 7, 1); g.fillRect(sx + 3, GROUND - 4, 7, 1);
  g.fillStyle = '#5e5e6e'; for (const o of [-15, -13, 12, 14]) g.fillRect(sx + o, GROUND - 2, 2, 2);
  g.fillStyle = '#8a8a96'; for (const o of [-14, 13]) g.fillRect(sx + o, GROUND - 2, 1, 1);
  for (const s of sparks) {
    const c = s.l > .75 ? '#fff4b0' : s.l > .5 ? '#ffc040' : s.l > .3 ? '#f06a28' : s.l > .12 ? '#a02a2a' : '#4a3a44';
    g.fillStyle = c; const sz = s.l > .55 ? 2 : 1; g.fillRect(s.x - cam | 0, s.y | 0, sz, sz);
  }
}

// ---------- işıqlandırma ----------
function drawLight(P) {
  if (P.dark <= .01) return;
  lctx.globalCompositeOperation = 'source-over';
  lctx.clearRect(0, 0, W, H);
  lctx.fillStyle = `rgba(6,8,26,${P.dark})`; lctx.fillRect(0, 0, W, H);
  lctx.globalCompositeOperation = 'destination-out';
  const fx = FIRE_X - cam, fy = GROUND - 6, flick = Math.sin(time * 13) * 1.5 + Math.sin(time * 7.3) * 1.2;
  for (let i = 0; i < 6; i++) {            // pilləli işıq halqaları – piksel görünüşü üçün
    lctx.fillStyle = `rgba(0,0,0,${.22})`;
    pixelCircle(lctx, fx, fy, 90 - i * 13 + flick);
  }
  for (const f of flies) { const fxx = f.x - cam; if (fxx > -10 && fxx < W + 10) { lctx.fillStyle = 'rgba(0,0,0,.35)'; pixelCircle(lctx, fxx, f.y + Math.sin(time + f.p) * 3, 3); } }
  wctx.drawImage(light, 0, 0);
  // isti parıltı
  wctx.globalCompositeOperation = 'lighter';
  for (let i = 0; i < 4; i++) { wctx.fillStyle = `rgba(90,40,8,${.06 * P.dark * 1.5})`; pixelCircle(wctx, fx, fy, 68 - i * 15 + flick); }
  wctx.globalCompositeOperation = 'source-over';
}
function pixelCircle(g, cx, cy, r) {
  r = Math.max(1, r | 0); cx |= 0; cy |= 0;
  for (let y = -r; y <= r; y++) { const w = Math.round(Math.sqrt(r * r - y * y)); g.fillRect(cx - w, cy + y, w * 2 + 1, 1); }
}

// ---------- əsas dövr ----------
let last = performance.now();
function frame(now) {
  const dt = Math.min(.05, (now - last) / 1000); last = now; time += dt;
  tod = (tod + dt / (keys.t || keys.T ? 4 : 90)) % 1;

  let mv = (keys.ArrowRight || keys.d ? 1 : 0) - (keys.ArrowLeft || keys.a ? 1 : 0);
  if (auto) mv = 1;
  if (mv) { face = mv; px_ += mv * 34 * dt; dist += 34 * dt; }
  cam += ((px_ - W / 2) - cam) * Math.min(1, dt * 3);
  const P = palette(tod);
  fire(dt);
  render(P, mv);
  requestAnimationFrame(frame);
}

function render(P, moving) {
  drawBackground(P);
  wctx.putImageData(buf, 0, 0);
  const camI = Math.round(cam);
  // arxa obyektlər tündləşdirilir
  for (const o of props) {
    const sx = o.x - camI, w = o.img.width;
    if (sx < -w || sx > W) continue;
    wctx.filter = o.back ? 'brightness(0.62) saturate(0.8)' : 'none';
    wctx.drawImage(o.img, sx, GROUND - o.img.height + (o.back ? -1 : 1));
    wctx.filter = 'none';
  }
  drawFire(wctx);
  // hökmdar
  {
    const img = moving ? kingRun : kingIdle, n = moving ? 8 : 6, FW = 155, FOOT = 116;
    if (img.complete && img.naturalWidth) {
      const f = moving ? Math.floor(dist / 7) % n : Math.floor(time * 7) % n;
      const sx = Math.round(px_ - camI) - 77, sy = GROUND - FOOT + 1;
      wctx.save();
      if (face < 0) { wctx.translate(sx + FW, 0); wctx.scale(-1, 1); wctx.drawImage(img, f * FW, 0, FW, FW, 0, sy, FW, FW); }
      else wctx.drawImage(img, f * FW, 0, FW, FW, sx, sy, FW, FW);
      wctx.restore();
    }
  }
  drawLight(P);
  // atəşböcəkləri
  if (P.dark > .3) for (const f of flies) {
    const sx = f.x - camI + Math.sin(time * .7 + f.p) * 6 | 0, sy = f.y + Math.sin(time + f.p) * 3 | 0;
    if (Math.sin(time * 2 + f.p * 3) > -.2) { wctx.fillStyle = '#e8ff90'; wctx.fillRect(sx, sy, 1, 1); }
  }
  // ekrana: dünya + suda əks
  ctx.drawImage(world, 0, 0, W, WATER, 0, 0, W, WATER);
  const wcol = mix(P.top, [20, 40, 70], .5);
  for (let i = 0; i < H - WATER; i++) {
    const src = WATER - 1 - Math.floor(i * 1.15) - 1;
    const off = Math.round(Math.sin(time * 2.2 + i * .55) * (1 + i * .06));
    ctx.drawImage(world, 0, Math.max(0, src), W, 1, off, WATER + i, W, 1);
  }
  ctx.fillStyle = `rgba(${wcol.map(v => v | 0).join(',')},.38)`; ctx.fillRect(0, WATER, W, H - WATER);
  // su parıltıları
  ctx.fillStyle = `rgba(255,255,255,${.25 + (1 - P.dark) * .2})`;
  for (let i = 0; i < 40; i++) {
    const y = WATER + 2 + (hash(i * 5) * (H - WATER - 3) | 0);
    const x = ((hash(i * 11) * 400 - cam * 1.1 + Math.sin(time + i) * 4) % W + W) % W | 0;
    if (Math.sin(time * 1.7 + i * 2) > .3) ctx.fillRect(x, y, 2 + (i % 3), 1);
  }
  ctx.fillStyle = 'rgba(0,0,0,.25)'; ctx.fillRect(0, WATER, W, 1);
}

function fit() {
  const s = Math.max(1, Math.floor(Math.min(innerWidth / W, innerHeight / H)));
  cv.style.width = W * s + 'px'; cv.style.height = H * s + 'px';
}
addEventListener('resize', fit); fit();
requestAnimationFrame(frame);
