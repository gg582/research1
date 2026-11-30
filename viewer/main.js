import { Book } from './book.js';
import { Renderer } from './renderer.js';
import { TexFactory, openPdf, rasterPage } from './textures.js';
import { LANGS, STRINGS, detectLang, fmt } from './i18n.js';

// 版心 titles, PDF page → label
const TOC_ORIG = [
  [1, '題', '扉頁'], [2, '目錄', '目錄'], [3, '序', '序'],
  [4, '緫一', '緫設名數率法'], [5, '緫二', '緫設田積弧積'], [6, '緫三', '緫設堆垜體積'], [7, '緫四', '緫設等高諸術'],
  [8, '一', '田分'], [9, '二', '積角三'], [10, '三', '立表引繩置凹凸立衡'], [11, '四', '高足杯積'],
  [12, '五', '堆垜梯垜'], [13, '六', '積角八方十二方層積'], [14, '七', '立表引繩繩圍容井'], [15, '八', '商功方錐層積'],
  [16, '九', '火體山圓錐層積'], [17, '十', '火體山等高截積'], [18, '十一', '正負繩圍容井'], [19, '十二', '火體山火口正負'],
  [20, '十三', '火體山正方嵐峯更落一積'], [21, '十四', '立表引繩弧田過不足'], [22, '十五', '土體山圓亭析層'],
  [23, '十六', '立表引繩繩圍弧田'], [24, '十七', '商功方錐析層'], [25, '十八', '火體山過不足析分'],
  [26, '十九', '火體山層扇較差'], [27, '二十', '積角旋花南草驗密'],
];
// generated from TOC_ORIG with tools/make_hans.py's to_hans()
const TOC_HANS = [
  [1, '题', '扉页'], [2, '目录', '目录'], [3, '序', '序'],
  [4, '总一', '总设名数率法'], [5, '总二', '总设田积弧积'], [6, '总三', '总设堆垛体积'], [7, '总四', '总设等高诸术'],
  [8, '一', '田分'], [9, '二', '积角三'], [10, '三', '立表引绳置凹凸立衡'], [11, '四', '高足杯积'],
  [12, '五', '堆垛梯垛'], [13, '六', '积角八方十二方层积'], [14, '七', '立表引绳绳围容井'], [15, '八', '商功方锥层积'],
  [16, '九', '火体山圆锥层积'], [17, '十', '火体山等高截积'], [18, '十一', '正负绳围容井'], [19, '十二', '火体山火口正负'],
  [20, '十三', '火体山正方岚峰更落一积'], [21, '十四', '立表引绳弧田过不足'], [22, '十五', '土体山圆亭析层'],
  [23, '十六', '立表引绳绳围弧田'], [24, '十七', '商功方锥析层'], [25, '十八', '火体山过不足析分'],
  [26, '十九', '火体山层扇较差'], [27, '二十', '积角旋花南草验密'],
];
// the book itself: original text, or the simplified-character edition built from it
const EDITIONS = {
  orig: { pdf: 'quadrature_plates.pdf', title: '堆象圖說', toc: TOC_ORIG, font: 'Noto Serif TC' },
  hans: { pdf: 'quadrature_plates_hans.pdf', title: '堆象图说', toc: TOC_HANS, font: 'Noto Serif SC' },
};

const $ = (s) => document.querySelector(s);
const now = () => performance.now() / 1000;
const params = new URLSearchParams(location.search);
const STILL = params.has('still');
const dlog = STILL ? console.log.bind(console) : () => {};
window.__dbg = +(params.get('dbg') || 0);          // for screenshots: no animation clock drift

// ---------------- language & edition ----------------
let lang = detectLang();
let T = STRINGS[lang];
let edition = (() => {
  const q = params.get('ed'), saved = localStorage.getItem('dxts-ed');
  return EDITIONS[q] ? q : EDITIONS[saved] ? saved : 'orig';
})();
const langHooks = [];                 // things main() re-renders when the language changes

function applyLang() {
  document.documentElement.lang = lang;
  for (const el of document.querySelectorAll('[data-i18n]')) el.textContent = T[el.dataset.i18n];
  for (const el of document.querySelectorAll('[data-i18n-title]')) el.title = T[el.dataset.i18nTitle];
  for (const el of document.querySelectorAll('[data-i18n-aria]')) el.setAttribute('aria-label', T[el.dataset.i18nAria]);
  const dl = $('#help-rows'); dl.textContent = '';
  for (const [k, v] of T.help_rows) {
    const dt = document.createElement('dt'), dd = document.createElement('dd');
    dt.textContent = k; dd.textContent = v; dl.append(dt, dd);
  }
  const hint = $('#hint'); hint.textContent = '';
  const b = document.createElement('b'); b.textContent = T.hint_title; hint.append(b);
  for (const line of T.hint) { const sp = document.createElement('span'); sp.textContent = line; hint.append(sp); }
  const sel = $('#lang');
  if (!sel.options.length) for (const [code, name] of LANGS) sel.add(new Option(name, code));
  sel.value = lang;
  if (loadingKey) $('#loading-msg').textContent = T[loadingKey];
  for (const f of langHooks) f();
}
function setLang(l) {
  if (!STRINGS[l]) return;
  lang = l; T = STRINGS[l]; localStorage.setItem('dxts-lang', l);
  applyLang();
}

let loadingKey = null;
function setLoading(key, frac) {
  loadingKey = key;
  $('#loading-msg').textContent = T[key];
  if (frac !== undefined) $('#loading-bar').style.transform = `scaleX(${frac})`;
}

function fail(kind, err) {
  console.error(err);
  $('#loading').classList.add('hidden');
  const box = $('#fallback');
  box.classList.remove('hidden');
  $('#fallback-msg').textContent = kind === 'gpu' ? T.fb_gpu : T.fb_pdf + (err?.message || err);
}

// ---------------- paper rustle (synthesised) ----------------
class Rustle {
  constructor() { this.on = localStorage.getItem('dxts-sound') !== 'off'; }
  ensure() {
    if (this.ac || !this.on) return;
    try {
      this.ac = new (window.AudioContext || window.webkitAudioContext)();
      const n = this.ac.sampleRate * 1.2, b = this.ac.createBuffer(1, n, this.ac.sampleRate), d = b.getChannelData(0);
      let last = 0;
      for (let i = 0; i < n; i++) { const w = Math.random() * 2 - 1; last = 0.6 * last + 0.4 * w; d[i] = last * (Math.random() < 0.02 ? 3 : 1); }
      this.noise = b;
    } catch { this.ac = null; }
  }
  play(dur = 1, gain = 1) {
    if (!this.on) return;
    this.ensure(); if (!this.ac) return;
    const ac = this.ac, t = ac.currentTime;
    const src = ac.createBufferSource(); src.buffer = this.noise; src.playbackRate.value = 0.8 + Math.random() * 0.4;
    const bp = ac.createBiquadFilter(); bp.type = 'bandpass'; bp.Q.value = 0.7;
    bp.frequency.setValueAtTime(1800, t); bp.frequency.linearRampToValueAtTime(3800, t + dur * 0.45); bp.frequency.linearRampToValueAtTime(1400, t + dur);
    const g = ac.createGain();
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.11 * gain, t + 0.06);
    g.gain.exponentialRampToValueAtTime(0.03 * gain, t + dur * 0.5);
    g.gain.exponentialRampToValueAtTime(0.09 * gain, t + dur * 0.86);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur * 1.05);
    src.connect(bp).connect(g).connect(ac.destination);
    src.start(t); src.stop(t + dur * 1.1);
  }
}

// ---------------- app ----------------
async function main() {
  applyLang();
  $('#lang').addEventListener('change', (e) => setLang(e.target.value));
  const canvas = $('#stage');
  let renderer;
  try { renderer = await Renderer.create(canvas); } catch (e) { fail('gpu', e); return; }
  const device = renderer.device;
  renderer.offscreen = STILL;
  const tf = new TexFactory(device);

  setLoading('ld_paper', 0.05);
  dlog('t gpu', now().toFixed(1));
  const docs = {};                                  // pdf.js documents per edition (opened lazily)
  const openEdition = (ed) => (docs[ed] ||= openPdf(EDITIONS[ed].pdf).catch((e) => { delete docs[ed]; throw e; }));
  const pdfP = openEdition(edition);
  await new Promise((r) => setTimeout(r, 0));
  renderer.setHanji(tf.hanji(1024));

  let pdf;
  try { pdf = await pdfP; } catch (e) { fail('pdf', e); return; }
  const numPages = pdf.numPages;
  const book = new Book(numPages);
  const NL = book.NL;

  if (STILL) { await device.queue.onSubmittedWorkDone(); dlog('gpu idle', now().toFixed(1)); }
  dlog('t pdf', now().toFixed(1));
  setLoading('ld_cover', 0.12);
  const makeCover = async (ed) => {
    const E = EDITIONS[ed];
    try { await document.fonts.load(`600 80px "${E.font}"`, E.title); } catch { /* fallback font */ }
    return tf.coverArt({ title: E.title, font: E.font, holes: book.holes, W: book.W, H: book.H, ud: book.ud, withTitle: true });
  };
  dlog('t fonts', now().toFixed(1));
  let coverFront = await makeCover(edition);
  const coverBack = await tf.coverArt({ title: '', holes: book.holes, W: book.W, H: book.H, ud: book.ud, withTitle: false });
  const white = tf.solid([255, 255, 255, 255]);

  // ---- GPU buffers ----
  const vbuf = device.createBuffer({ size: book.verts.byteLength, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
  const ibuf = device.createBuffer({ size: book.indices.byteLength, usage: GPUBufferUsage.INDEX | GPUBufferUsage.COPY_DST });
  device.queue.writeBuffer(ibuf, 0, book.indices);
  book.update(0);
  const tvbuf = device.createBuffer({ size: book.threadVerts.byteLength, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
  const tibuf = device.createBuffer({ size: book.threadIndices.byteLength, usage: GPUBufferUsage.INDEX | GPUBufferUsage.COPY_DST });
  device.queue.writeBuffer(tibuf, 0, book.threadIndices);

  const S = 90;
  const desk = new Float32Array([
    -S, 0, -S, 0, 1, 0, 1, 0, 0, 0, 0, 0,
    S, 0, -S, 0, 1, 0, 1, 0, 0, 1, 0, 0,
    -S, 0, S, 0, 1, 0, 1, 0, 0, 0, 1, 0,
    S, 0, S, 0, 1, 0, 1, 0, 0, 1, 1, 0]);
  const dvbuf = device.createBuffer({ size: desk.byteLength, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
  device.queue.writeBuffer(dvbuf, 0, desk);
  const dibuf = device.createBuffer({ size: 32, usage: GPUBufferUsage.INDEX | GPUBufferUsage.COPY_DST });
  device.queue.writeBuffer(dibuf, 0, new Uint32Array([0, 2, 1, 1, 2, 3, 0, 0]));
  renderer.makeObject({ kind: 3, page: white, art: white, vbuf: dvbuf, ibuf: dibuf, indexCount: 6, castShadow: false });

  const leaves = [];
  for (let i = 0; i < NL; i++) {
    const kind = i === 0 ? 1 : i === NL - 1 ? 2 : 0;
    const art = i === 0 ? coverFront : i === NL - 1 ? coverBack : white;
    leaves.push(renderer.makeObject({ kind, seed: i * 1.37 + 0.5, page: white, art, vbuf, ibuf, indexCount: book.indices.length, baseVertex: i * book.VPL }));
  }
  renderer.makeObject({ kind: 4, page: white, art: white, vbuf: tvbuf, ibuf: tibuf, indexCount: book.threadIndices.length });

  // ---------------- state ----------------
  let target = 0;               // number of leaves turned to the right (0 … NL)
  let lastStart = -1, lastDir = 0;
  let geomDirty = true, dirty = true;
  const sound = new Rustle();

  const fromHash = () => {
    const m = /p=(\d+)/.exec(location.hash) || /^#(\d+)$/.exec(location.hash);
    if (location.hash === '#back') return NL;
    if (location.hash === '#cover') return 0;
    return m ? Math.max(0, Math.min(NL, parseInt(m[1], 10))) : null;
  };

  function go(n, { instant = false } = {}) {
    n = Math.max(0, Math.min(NL, n | 0));
    if (n === target && !instant) return;
    const t = now();
    if (instant) {
      for (let i = 0; i < NL; i++) { book.p[i] = i < n ? 1 : 0; book.anim[i] = null; }
      target = n; geomDirty = true; dirty = true; ui(); return;
    }
    const dir = n > target ? 1 : -1;
    const list = [];
    if (dir > 0) for (let i = target; i < n; i++) list.push(i);
    else for (let i = target - 1; i >= n; i--) list.push(i);
    const many = list.length > 1;
    const dur = many ? Math.max(0.62, 1.15 - list.length * 0.04) : 1.2;
    const gap = many ? Math.min(0.16, 2.2 / list.length) : 0;
    let start = t;
    if (lastDir === dir && lastStart + 0.16 > start) start = lastStart + 0.16;
    list.forEach((i, k) => {
      const s = start + k * gap;
      if (book.turn(i, dir > 0 ? 1 : 0, s, i === 0 || i === NL - 1 ? dur * 1.1 : dur)) {
        const delay = Math.max(0, (s - t) * 1000);
        if (k < 14) setTimeout(() => sound.play(many ? 0.55 : 0.9, many ? 0.6 : 1), delay);
      }
      lastStart = s;
    });
    lastDir = dir;
    target = n;
    geomDirty = true; dirty = true;
    ui();
  }
  const next = () => go(target + 1);
  const prev = () => go(target - 1);

  // ---------------- texture streaming ----------------
  const lowW = 900;
  const hiW = Math.min(renderer.maxTex, 2800);
  // per sheet: low/high resolution textures, each tagged with the edition generation it was cut from.
  // After an edition switch the old textures stay on screen until the new ones are ready.
  const tex = new Array(NL).fill(null).map(() => ({ low: null, hi: null, lowGen: -1, hiGen: -1 }));
  let gen = 0;
  const hasLow = (i) => tex[i].low && tex[i].lowGen === gen;
  const hasHi = (i) => tex[i].hi && tex[i].hiGen === gen;
  const loadedLowCount = () => { let n = 0; for (let i = 1; i <= numPages; i++) if (hasLow(i)) n++; return n; };
  const assign = (i) => {
    const t = tex[i];
    const page = t.hi && t.hiGen === t.lowGen ? t.hi : t.low || t.hi;
    renderer.setTextures(leaves[i], { page: page || white, ready: page ? 1 : 0 });
    dirty = true;
  };
  const drop = (old) => { if (old && old !== white) setTimeout(() => old.destroy(), 500); };
  function store(i, q, t, g) {
    const e = tex[i];
    if (q === 'low') {
      drop(e.low); e.low = t; e.lowGen = g;
      if (e.hi && e.hiGen !== g) { drop(e.hi); e.hi = null; e.hiGen = -1; }
    } else { drop(e.hi); e.hi = t; e.hiGen = g; }
    assign(i);
  }
  async function cut(i, q) {
    const g = gen, doc = pdf;
    const cv = await rasterPage(doc, i, q === 'hi' ? hiW : lowW);
    const t = tf.fromSource(cv, cv.width, cv.height);
    if (g !== gen) { t.destroy(); return false; }
    store(i, q, t, g);
    return true;
  }
  async function streamLoop() {
    for (;;) {
      if (book.isAnimating()) { await new Promise((r) => setTimeout(r, 120)); continue; }
      const c = target;
      const ok = (i) => i >= 1 && i <= numPages;
      let job = null;
      // the visible spread first (quickly at low resolution), then sharp, then the neighbours, then the rest
      for (const i of [c, c - 1]) if (!job && ok(i) && !hasLow(i)) job = [i, 'low'];
      for (const i of [c, c - 1, c + 1, c - 2, c + 2]) if (!job && ok(i) && !hasHi(i)) job = [i, 'hi'];
      if (!job) {
        let best = Infinity;
        for (let i = 1; i <= numPages; i++) if (!hasLow(i) && Math.abs(i - c) < best) { best = Math.abs(i - c); job = [i, 'low']; }
      }
      if (!job) { await new Promise((r) => setTimeout(r, 250)); continue; }
      const [i, q] = job;
      try {
        if (await cut(i, q) && q === 'low') setProgress();
        // evict far high-res sheets
        for (let k = 1; k <= numPages; k++) if (tex[k].hi && Math.abs(k - target) > 3) {
          drop(tex[k].hi); tex[k].hi = null; tex[k].hiGen = -1; assign(k);
        }
      } catch (e) {
        console.warn('page', i, e);
        if (q === 'low') { tex[i].lowGen = gen; } else { tex[i].hiGen = gen; }   // do not retry forever
      }
      await new Promise((r) => setTimeout(r, 0));
    }
  }
  function setProgress() {
    const el = $('#stream'), n = loadedLowCount();
    el.textContent = n >= numPages ? '' : (switching ? T.ld_edition + ' ' : '') + fmt(T.carving, { a: n, b: numPages });
  }
  let switching = false;
  async function setEdition(ed) {
    if (!EDITIONS[ed] || ed === edition) return;
    edition = ed; localStorage.setItem('dxts-ed', ed);
    const myGen = ++gen;
    switching = true;
    editionUI(); setProgress();
    try {
      const doc = await openEdition(ed);
      if (myGen !== gen) return;
      pdf = doc;
      for (const i of [target, target - 1]) if (i >= 1 && i <= numPages) await cut(i, 'low');
      const art = await makeCover(ed);
      if (myGen !== gen) { art.destroy(); return; }
      const old = coverFront; coverFront = art;
      renderer.setTextures(leaves[0], { art }); drop(old); dirty = true;
    } catch (e) {
      console.error(e);
      $('#stream').textContent = T.fb_pdf + (e?.message || e);
    } finally {
      if (myGen === gen) { switching = false; setProgress(); }
    }
  }

  // ---------------- camera ----------------
  const cam = { yaw: 0, pitch: 1.02, zoom: 1, tx: 0, tz: 0.6, eye: [0, 0, 0], target: [0, 0, 0], fov: 30 * Math.PI / 180 };
  const camDefault = { yaw: 0, pitch: 1.02, zoom: 1, px: 0, pz: 0 };
  cam.px = 0; cam.pz = 0;
  let gestureActive = false;      // direct manipulation: no easing while fingers are down
  const ZMIN = 0.22, ZMAX = 1.8;
  const clampGoal = () => {
    camGoal.zoom = Math.max(ZMIN, Math.min(ZMAX, camGoal.zoom));
    camGoal.pitch = Math.max(0.45, Math.min(1.5, camGoal.pitch));
    camGoal.yaw = Math.max(-1.2, Math.min(1.2, camGoal.yaw));
    camGoal.px = Math.max(-book.W * 1.3, Math.min(book.W * 1.3, camGoal.px));
    camGoal.pz = Math.max(-book.H * 0.75, Math.min(book.H * 0.75, camGoal.pz));
    dirty = true;
  };
  let camGoal = { ...camDefault };
  function updateCamera(dt) {
    const t = now();
    const p0 = book.progressBase(0, t), pl = book.progressBase(NL - 1, t);
    const tx = -book.W / 2 * (1 - p0) + book.W / 2 * pl;
    const k = 1 - Math.exp(-dt * 4.0);
    const before = cam.tx + cam.yaw + cam.pitch + cam.zoom + cam.px + cam.pz;
    cam.tx += (tx - cam.tx) * k;
    const kk = gestureActive ? 1 : Math.min(1, k * 2.5);
    for (const key of ['yaw', 'pitch', 'zoom', 'px', 'pz']) cam[key] += (camGoal[key] - cam[key]) * kk;
    const aspect = canvas.clientWidth / Math.max(1, canvas.clientHeight);
    const open = Math.min(p0, 1 - pl);
    const halfW = 9.5 + 8.5 * open, halfH = 13.2;
    const tv = Math.tan(cam.fov / 2);
    const dist = Math.max(halfW / (tv * aspect), halfH / tv) * cam.zoom;
    cam.dist = dist;
    cam.target = [cam.tx + cam.px, 0.4, cam.tz + cam.pz];
    cam.eye = [cam.target[0] + dist * Math.sin(cam.yaw) * Math.cos(cam.pitch), dist * Math.sin(cam.pitch), cam.target[2] + dist * Math.cos(cam.yaw) * Math.cos(cam.pitch)];
    return Math.abs(before - (cam.tx + cam.yaw + cam.pitch + cam.zoom + cam.px + cam.pz)) > 1e-5;
  }

  // ---------------- frame loop ----------------
  let lastT = now();
  function frame() {
    if (STILL && !window.__f1) { window.__f1 = 1; dlog('frame1', now().toFixed(1)); }
    const t = now(), dt = Math.min(0.05, t - lastT); lastT = t;
    const anim = book.isAnimating();
    if (anim || geomDirty) {
      book.update(t);
      device.queue.writeBuffer(vbuf, 0, book.verts);
      device.queue.writeBuffer(tvbuf, 0, book.threadVerts);
      geomDirty = false; dirty = true;
      const fin = book.step(t);
      if (fin.length) { geomDirty = true; ui(); }
    }
    if (updateCamera(dt)) dirty = true;
    if (dirty && !renderer.lost) {
      const p0 = book.progressBase(0, t), pl = book.progressBase(NL - 1, t);
      renderer.render(cam, { time: t, gutterX: book.gutterX, openness: Math.min(p0, 1 - pl), W: book.W, H: book.H });
      dirty = false;
      if (STILL) { const t0 = now(); device.queue.onSubmittedWorkDone().then(() => dlog('gpu frame', (now() - t0).toFixed(2))); }
    }
    requestAnimationFrame(frame);
  }

  // ---------------- UI ----------------
  const toc = () => EDITIONS[edition].toc;
  const label = (i, side) => {
    if (i === 0) return side === 'front' ? T.coverF : T.coverFin;
    if (i === NL - 1) return side === 'front' ? T.coverBin : T.coverB;
    const r = toc().find((x) => x[0] === i);
    return `${fmt(T.page, { n: i })} ${side === 'front' ? T.front : T.back}${r ? ` · ${r[1]}` : ''}`;
  };
  function ui() {
    const c = target;
    let txt;
    if (c === 0) txt = T.coverF;
    else if (c === NL) txt = T.coverB;
    else txt = `${T.right} ${label(c - 1, 'back')}  ·  ${T.left} ${label(c, 'front')}`;
    $('#status').textContent = txt;
    const page = Math.max(1, Math.min(numPages, c));
    if (document.activeElement !== $('#page-in')) $('#page-in').value = c === 0 ? '' : c === NL ? '' : page;
    $('#page-in').placeholder = c === 0 ? T.phCover : c === NL ? T.phEnd : '';
    $('#slider').value = c;
    $('#btn-next').disabled = c >= NL; $('#btn-prev').disabled = c <= 0;
    const h = c === 0 ? '#cover' : c === NL ? '#back' : `#p=${c}`;
    if (location.hash !== h) history.replaceState(null, '', h);
    document.querySelectorAll('#toc li').forEach((li) => li.classList.toggle('cur', +li.dataset.p === c || +li.dataset.p === c - 1 && c > 0 && c < NL && !toc().some((r) => r[0] === c)));
  }

  $('#slider').max = NL;
  function editionUI() {
    const E = EDITIONS[edition];
    document.body.classList.toggle('ed-hans', edition === 'hans');
    $('#book-name').textContent = E.title; $('#ld-title').textContent = E.title;
    document.title = STILL && document.title === 'READY' ? 'READY' : E.title;
    $('#dl').href = E.pdf;
    document.querySelectorAll('#edition button').forEach((b) => {
      b.classList.toggle('on', b.dataset.ed === edition); b.setAttribute('aria-pressed', b.dataset.ed === edition);
    });
    const tocList = $('#toc ol'); tocList.textContent = '';
    for (const [p, n, name] of E.toc.filter((r) => r[0] <= numPages)) {
      const li = document.createElement('li');
      li.dataset.p = p; li.className = 'bk';
      li.innerHTML = `<span class="tn"></span><span class="tt"></span><span class="tp"></span>`;
      li.querySelector('.tn').textContent = n; li.querySelector('.tt').textContent = name; li.querySelector('.tp').textContent = p;
      li.addEventListener('click', () => { go(p); toggle('#toc', false); });
      tocList.appendChild(li);
    }
    ui();
  }
  langHooks.push(() => { $('#of').textContent = fmt(T.of, { n: numPages }); ui(); setProgress(); });
  $('#of').textContent = fmt(T.of, { n: numPages });
  document.querySelectorAll('#edition button').forEach((b) => (b.onclick = () => setEdition(b.dataset.ed)));

  const toggle = (sel, force) => {
    const el = $(sel), show = force ?? el.classList.contains('hidden');
    el.classList.toggle('hidden', !show);
  };
  const fullscreen = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.());
  const resetView = () => { camGoal = { ...camDefault }; dirty = true; };
  const setSound = (on) => { sound.on = on; localStorage.setItem('dxts-sound', on ? 'on' : 'off'); $('#btn-sound').classList.toggle('off', !on); };
  setSound(sound.on);

  $('#btn-next').onclick = next;
  $('#btn-prev').onclick = prev;
  $('#btn-first').onclick = () => go(0);
  $('#btn-last').onclick = () => go(NL);
  $('#btn-toc').onclick = () => toggle('#toc');
  $('#btn-help').onclick = () => toggle('#help');
  $('#btn-full').onclick = fullscreen;
  $('#btn-view').onclick = resetView;
  $('#btn-sound').onclick = () => setSound(!sound.on);
  $('#slider').addEventListener('change', (e) => go(+e.target.value));
  $('#goto').addEventListener('submit', (e) => {
    e.preventDefault();
    const v = parseInt($('#page-in').value, 10);
    if (Number.isFinite(v)) go(Math.max(1, Math.min(numPages, v)));
    $('#page-in').blur();
  });
  document.querySelectorAll('.panel .close').forEach((b) => (b.onclick = () => b.closest('.panel').classList.add('hidden')));

  window.addEventListener('keydown', (e) => {
    if (e.target.tagName === 'INPUT') { if (e.key === 'Escape') e.target.blur(); return; }
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    const k = e.key;
    sound.ensure();
    if (k === 'ArrowLeft' || k === 'PageDown' || (k === ' ' && !e.shiftKey)) { next(); e.preventDefault(); }
    else if (k === 'ArrowRight' || k === 'PageUp' || (k === ' ' && e.shiftKey)) { prev(); e.preventDefault(); }
    else if (k === 'Home') { go(0); e.preventDefault(); }
    else if (k === 'End') { go(NL); e.preventDefault(); }
    else if (k === 'g' || k === 'G') { $('#page-in').focus(); $('#page-in').select(); e.preventDefault(); }
    else if (k === 't' || k === 'T') toggle('#toc');
    else if (k === 'f' || k === 'F') fullscreen();
    else if (k === 'r' || k === 'R' || k === '0') resetView();
    else if (k === '+' || k === '=') { camGoal.zoom /= 1.15; clampGoal(); }
    else if (k === '-' || k === '_') { camGoal.zoom *= 1.15; clampGoal(); }
    else if (k === 'ArrowUp') { camGoal.pitch += 0.08; clampGoal(); e.preventDefault(); }
    else if (k === 'ArrowDown') { camGoal.pitch -= 0.08; clampGoal(); e.preventDefault(); }
    else if (k === 'q' || k === 'Q') { camGoal.yaw += 0.08; clampGoal(); }
    else if (k === 'e' || k === 'E') { camGoal.yaw -= 0.08; clampGoal(); }
    else if (k === 'm' || k === 'M') setSound(!sound.on);
    else if (k === '?' || k === 'h' || k === 'H') toggle('#help');
    else if (k === 'Escape') { toggle('#help', false); toggle('#toc', false); }
  });

  // ---------------- pointer & touch ----------------
  //  mouse  : click left/right of the spine = next/prev · drag sideways = turn · wheel = zoom
  //           right-drag / shift-drag = orbit · middle-drag / ctrl-drag = pan · double-click = zoom here / back
  //  touch  : tap = turn · swipe = turn (or pan while zoomed in) · pinch = zoom about the fingers
  //           two-finger drag = pan · twist = rotate · three-finger up/down = tilt · double-tap = zoom here / back
  const canvasRect = () => canvas.getBoundingClientRect();
  // world point on the reading plane (y ≈ 0.4) under a screen point
  function pick(clientX, clientY) {
    const r = canvasRect();
    const nx = ((clientX - r.left) / r.width) * 2 - 1, ny = 1 - ((clientY - r.top) / r.height) * 2;
    const e = cam.eye, t = cam.target;
    let f = [t[0] - e[0], t[1] - e[1], t[2] - e[2]]; const fl = Math.hypot(...f); f = f.map((c) => c / fl);
    let rt = [-f[2], 0, f[0]];          // cross(f, worldUp)
    const rl = Math.hypot(...rt) || 1; rt = rt.map((c) => c / rl);
    const up = [rt[1] * f[2] - rt[2] * f[1], rt[2] * f[0] - rt[0] * f[2], rt[0] * f[1] - rt[1] * f[0]];
    const tv = Math.tan(cam.fov / 2), asp = r.width / Math.max(1, r.height);
    const d = [0, 1, 2].map((i) => f[i] + rt[i] * nx * tv * asp + up[i] * ny * tv);
    if (d[1] > -1e-4) return null;
    const s = (0.4 - e[1]) / d[1];
    return [e[0] + d[0] * s, 0.4, e[2] + d[2] * s];
  }
  // pan the goal so that the world point `w` ends up at screen point (cx, cy) — keeps content under the fingers
  function anchor(w, cx, cy) {
    if (!w) return;
    updateCameraFromGoal();
    const now2 = pick(cx, cy);
    if (!now2) return;
    camGoal.px += w[0] - now2[0]; camGoal.pz += w[2] - now2[2];
    clampGoal(); updateCameraFromGoal();
  }
  // apply the goal immediately (used while fingers are down so picks stay consistent)
  function updateCameraFromGoal() {
    for (const key of ['yaw', 'pitch', 'zoom', 'px', 'pz']) cam[key] = camGoal[key];
    const saved = gestureActive; gestureActive = true; updateCamera(0); gestureActive = saved;
  }
  function zoomAt(factor, cx, cy) {
    const w = pick(cx, cy);
    camGoal.zoom *= factor; clampGoal();
    anchor(w, cx, cy);
  }
  function toggleZoomAt(cx, cy) {
    if (camGoal.zoom < 0.75) { resetView(); return; }
    const w = pick(cx, cy);
    camGoal.zoom = 0.42; clampGoal();
    if (w) {   // bring the tapped point to the centre
      camGoal.px += w[0] - cam.target[0]; camGoal.pz += w[2] - cam.target[2]; clampGoal();
    }
  }
  const zoomedIn = () => camGoal.zoom < 0.8;
  function tapTurn(clientX) {
    const r = canvasRect();
    const g = renderer.project([book.gutterX, 0.5, 0]);
    const gx = target === 0 || target === NL || !g ? r.width / 2 : g[0];
    (clientX - r.left < gx ? next : prev)();
  }

  const pts = new Map();          // pointerId → {x, y}
  let gest = null;                // current gesture state
  let lastTap = { t: 0, x: 0, y: 0 }, tapTimer = null;
  const centroid = () => { let x = 0, y = 0; for (const p of pts.values()) { x += p.x; y += p.y; } return [x / pts.size, y / pts.size]; };
  const pair = () => { const [a, b] = [...pts.values()]; return { d: Math.hypot(b.x - a.x, b.y - a.y), ang: Math.atan2(b.y - a.y, b.x - a.x) }; };

  function beginGesture(e) {
    const [cx, cy] = centroid();
    gest = {
      n: pts.size, cx, cy, sx: cx, sy: cy, t0: performance.now(), moved: false, multi: (gest?.multi || false) || pts.size > 1,
      mode: pts.size >= 3 ? 'tilt' : pts.size === 2 ? 'pinch' : (e && (e.button === 2 || e.shiftKey)) ? 'orbit'
        : (e && (e.button === 1 || e.ctrlKey)) ? 'pan' : 'one',
      yaw: camGoal.yaw, pitch: camGoal.pitch,
      world: pick(cx, cy),
      ...(pts.size === 2 ? pair() : {}),
      touch: e?.pointerType === 'touch',
    };
    gestureActive = pts.size > 1 || gest.mode !== 'one';
  }

  canvas.addEventListener('contextmenu', (e) => e.preventDefault());
  canvas.addEventListener('pointerdown', (e) => {
    sound.ensure();
    canvas.setPointerCapture(e.pointerId);
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const wasMulti = gest?.multi;
    beginGesture(e);
    if (wasMulti) gest.multi = true;
  });
  canvas.addEventListener('pointermove', (e) => {
    if (!pts.has(e.pointerId) || !gest) return;
    pts.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const [cx, cy] = centroid();
    if (Math.hypot(cx - gest.sx, cy - gest.sy) > 8) gest.moved = true;
    if (gest.mode === 'pinch' && pts.size === 2) {
      const p = pair();
      if (Math.abs(p.d - gest.d) > 4) gest.moved = true;
      camGoal.zoom *= gest.d / Math.max(10, p.d);
      let da = p.ang - gest.ang; if (da > Math.PI) da -= 2 * Math.PI; if (da < -Math.PI) da += 2 * Math.PI;
      camGoal.yaw += da;
      gest.d = p.d; gest.ang = p.ang;
      clampGoal();
      anchor(gest.world, cx, cy);          // two-finger drag pans, pinch zooms about the fingers
    } else if (gest.mode === 'tilt') {
      camGoal.pitch += (cy - gest.cy) * 0.006; clampGoal();
    } else if (gest.mode === 'orbit') {
      camGoal.yaw = gest.yaw - (cx - gest.sx) * 0.005;
      camGoal.pitch = gest.pitch + (cy - gest.sy) * 0.005; clampGoal();
    } else if (gest.mode === 'pan' || (gest.mode === 'one' && zoomedIn() && gest.moved)) {
      gestureActive = true;
      anchor(gest.world, cx, cy);
    }
    gest.cx = cx; gest.cy = cy;
  });
  const endPointer = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId);
    if (!gest) return;
    if (pts.size > 0) { const multi = gest.multi; beginGesture(null); gest.multi = multi; return; }
    const g = gest; gest = null; gestureActive = false;
    if (e.type === 'pointercancel' || g.multi) return;
    const dx = e.clientX - g.sx, dy = e.clientY - g.sy, dt = performance.now() - g.t0;
    if (g.mode === 'one') {
      if (g.moved) {
        // a quick horizontal flick turns the leaf; when zoomed in a slow drag only pans
        const flick = Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.3 && (!zoomedIn() || (dt < 300 && Math.abs(dx) > 80));
        if (flick) (dx > 0 ? next : prev)();
      } else if (dt < 450) {
        const t = performance.now();
        if (t - lastTap.t < 320 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 40) {
          clearTimeout(tapTimer); tapTimer = null; lastTap.t = 0;
          toggleZoomAt(e.clientX, e.clientY);
        } else {
          lastTap = { t, x: e.clientX, y: e.clientY };
          const x = e.clientX;
          tapTimer = setTimeout(() => { tapTimer = null; tapTurn(x); }, 260);
        }
      }
    }
  };
  canvas.addEventListener('pointerup', endPointer);
  canvas.addEventListener('pointercancel', endPointer);
  canvas.addEventListener('wheel', (e) => {
    e.preventDefault();
    if (e.ctrlKey) zoomAt(Math.exp(e.deltaY * 0.01), e.clientX, e.clientY);          // trackpad pinch
    else if (Math.abs(e.deltaX) > Math.abs(e.deltaY) && e.deltaMode === 0) {          // trackpad two-finger pan
      const w = pick(e.clientX, e.clientY);
      anchor(w, e.clientX - e.deltaX, e.clientY - e.deltaY);
    } else zoomAt(Math.exp(e.deltaY * 0.0012), e.clientX, e.clientY);
  }, { passive: false });
  // Safari: stop the page itself from zooming
  for (const ev of ['gesturestart', 'gesturechange', 'gestureend']) document.addEventListener(ev, (e) => e.preventDefault(), { passive: false });

  window.addEventListener('resize', () => { dirty = true; });
  window.addEventListener('hashchange', () => { const h = fromHash(); if (h !== null && h !== target) go(h); });

  // ---------------- start ----------------
  const initial = fromHash();
  if (STILL) { await device.queue.onSubmittedWorkDone(); dlog('gpu idle', now().toFixed(1)); }
  dlog('t covers', now().toFixed(1));
  setLoading('ld_plates', 0.3);
  // first textures before revealing: the sheets of the initial spread
  const first = initial ?? 0;
  for (const i of [first, first - 1, first + 1]) if (i >= 1 && i <= numPages) await cut(i, 'low');
  editionUI();
  setProgress();
  if (STILL) { await device.queue.onSubmittedWorkDone(); dlog('gpu idle', now().toFixed(1)); }
  dlog('t pages', now().toFixed(1));
  go(first, { instant: true });
  if (params.has('turn')) {         // debug: freeze a leaf mid-turn, e.g. ?turn=3,0.4
    const [i, f] = params.get('turn').split(',').map(Number);
    book.anim[i] = { p0: book.p[i], p1: 1 - book.p[i], start: -f, dur: 1 };
    book.update(0); book.anim[i] = null; book.p[i] = book.p[i];
    device.queue.writeBuffer(vbuf, 0, book.verts); device.queue.writeBuffer(tvbuf, 0, book.threadVerts);
    geomDirty = false;
    window.__frozen = true;
  }
  if (params.has('yaw')) camGoal.yaw = cam.yaw = +params.get('yaw');
  if (params.has('pitch')) camGoal.pitch = cam.pitch = +params.get('pitch');
  if (params.has('zoom')) camGoal.zoom = cam.zoom = +params.get('zoom');
  const p0 = book.p[0], pl = book.p[NL - 1];
  cam.tx = -book.W / 2 * (1 - p0) + book.W / 2 * pl;
  $('#loading').classList.add('hidden');
  document.body.classList.add('ready');
  ui();
  dlog('t start', now().toFixed(1));
  requestAnimationFrame(frame);
  if (!STILL) streamLoop();
  else {
    // screenshots: load the visible sheets at high resolution, then signal
    if (params.has('hi')) for (const i of [first, first - 1]) if (i >= 1 && i <= numPages) await cut(i, 'hi');
    await new Promise((r) => setTimeout(r, 400));
  }
  if (matchMedia('(pointer: coarse)').matches && !localStorage.getItem('dxts-hint')) {
    const h = $('#hint'); h.classList.remove('hidden');
    const close = () => { h.classList.add('hidden'); localStorage.setItem('dxts-hint', '1'); };
    canvas.addEventListener('pointerdown', close, { once: true }); setTimeout(close, 8000);
  }
  window.__book = { go, next, prev, book, setEdition, setLang, camState: () => ({ ...camGoal, target, }), capture: () => { dirty = true; return renderer.capture(); } };
  if (STILL) document.title = 'READY';
}

main();
