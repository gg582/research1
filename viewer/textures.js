// Texture factory: procedural 韓紙 (fibre field + normals), dyed 菱花紋 covers with a 題簽,
// GPU mipmapping, and PDF sheets rasterised with pdf.js.

import { MIP_WGSL } from './shaders.js';

const mulberry = (seed) => () => {
  seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
  let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
};

export function mipCount(w, h) { return Math.floor(Math.log2(Math.max(w, h))) + 1; }

export class TexFactory {
  constructor(device) {
    this.device = device;
    this.mipModule = device.createShaderModule({ code: MIP_WGSL });
    this.mipPipes = new Map();
    this.mipSampler = device.createSampler({ minFilter: 'linear', magFilter: 'linear' });
  }

  _mipPipe(format) {
    if (!this.mipPipes.has(format)) {
      this.mipPipes.set(format, this.device.createRenderPipeline({
        layout: 'auto',
        vertex: { module: this.mipModule, entryPoint: 'vs' },
        fragment: { module: this.mipModule, entryPoint: 'fs', targets: [{ format }] },
        primitive: { topology: 'triangle-list' },
      }));
    }
    return this.mipPipes.get(format);
  }

  generateMips(tex) {
    const d = this.device, pipe = this._mipPipe(tex.format);
    const enc = d.createCommandEncoder();
    for (let l = 1; l < tex.mipLevelCount; l++) {
      const bg = d.createBindGroup({
        layout: pipe.getBindGroupLayout(0),
        entries: [
          { binding: 0, resource: tex.createView({ baseMipLevel: l - 1, mipLevelCount: 1 }) },
          { binding: 1, resource: this.mipSampler },
        ],
      });
      const pass = enc.beginRenderPass({
        colorAttachments: [{ view: tex.createView({ baseMipLevel: l, mipLevelCount: 1 }), loadOp: 'clear', storeOp: 'store', clearValue: [1, 1, 1, 1] }],
      });
      pass.setPipeline(pipe); pass.setBindGroup(0, bg); pass.draw(3); pass.end();
    }
    d.queue.submit([enc.finish()]);
  }

  fromSource(source, w, h, format = 'rgba8unorm-srgb') {
    const tex = this.device.createTexture({
      size: [w, h], format, mipLevelCount: mipCount(w, h),
      usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST | GPUTextureUsage.RENDER_ATTACHMENT,
    });
    try {
      this.device.queue.copyExternalImageToTexture({ source }, { texture: tex }, [w, h]);
    } catch {
      // some implementations refuse canvas sources; go through CPU memory instead
      const data = source.getContext('2d').getImageData(0, 0, w, h).data;
      this.device.queue.writeTexture({ texture: tex }, data, { bytesPerRow: w * 4 }, [w, h]);
    }
    this.generateMips(tex);
    return tex;
  }

  fromData(data, w, h, format) {
    const tex = this.device.createTexture({
      size: [w, h], format, mipLevelCount: mipCount(w, h),
      usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST | GPUTextureUsage.RENDER_ATTACHMENT,
    });
    this.device.queue.writeTexture({ texture: tex }, data, { bytesPerRow: w * 4 }, [w, h]);
    this.generateMips(tex);
    return tex;
  }

  solid(rgba) {
    const tex = this.device.createTexture({ size: [1, 1], format: 'rgba8unorm-srgb', usage: GPUTextureUsage.TEXTURE_BINDING | GPUTextureUsage.COPY_DST });
    this.device.queue.writeTexture({ texture: tex }, new Uint8Array(rgba), { bytesPerRow: 4 }, [1, 1]);
    return tex;
  }

  // ---------------- 韓紙 ----------------
  // Tileable field. r: albedo mottling, g: cloudy formation, ba: fibre normal (xy).
  hanji(size = 1024) {
    const N = size, rnd = mulberry(1907);
    const height = new Float32Array(N * N), alb = new Float32Array(N * N).fill(0.5);
    // cloudy formation (닥 섬유 뭉침): tileable value noise
    const form = new Float32Array(N * N);
    for (const [cells, amp] of [[6, 0.5], [12, 0.28], [24, 0.15], [48, 0.07]]) {
      const g = new Float32Array(cells * cells).map(() => rnd());
      const cs = N / cells;
      for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
        const gx = x / cs, gy = y / cs, ix = Math.floor(gx), iy = Math.floor(gy);
        let fx = gx - ix, fy = gy - iy; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
        const a = g[(iy % cells) * cells + (ix % cells)], b = g[(iy % cells) * cells + ((ix + 1) % cells)];
        const c = g[((iy + 1) % cells) * cells + (ix % cells)], d = g[((iy + 1) % cells) * cells + ((ix + 1) % cells)];
        form[y * N + x] += amp * ((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy);
      }
    }
    const stamp = (x, y, r, dh, da) => {
      const R = Math.ceil(r * 2);
      for (let oy = -R; oy <= R; oy++) for (let ox = -R; ox <= R; ox++) {
        const w = Math.exp(-(ox * ox + oy * oy) / (r * r));
        if (w < 0.02) continue;
        const px = ((Math.round(x) + ox) % N + N) % N, py = ((Math.round(y) + oy) % N + N) % N;
        const q = py * N + px;
        height[q] += dh * w; alb[q] += da * w;
      }
    };
    // long 楮 fibres, partly bundled, gently curving
    const FIB = Math.round(3400 * (N / 1024) ** 2);
    for (let f = 0; f < FIB; f++) {
      let x = rnd() * N, y = rnd() * N, ang = rnd() * Math.PI * 2;
      const len = 18 + Math.pow(rnd(), 2.2) * 190 * (N / 1024);
      const r = 0.55 + rnd() * 0.9, bright = rnd() < 0.82 ? 0.05 + rnd() * 0.05 : -0.05 - rnd() * 0.05;
      const curl = (rnd() - 0.5) * 0.012;
      for (let s = 0; s < len; s += 0.8) {
        stamp(x, y, r, 0.22, bright * 0.5);
        ang += curl + (rnd() - 0.5) * 0.018; x += Math.cos(ang) * 0.8; y += Math.sin(ang) * 0.8;
      }
    }
    // short fines and bark specks (티)
    for (let f = 0; f < 9000 * (N / 1024) ** 2; f++) stamp(rnd() * N, rnd() * N, 0.5 + rnd() * 0.6, 0.08, (rnd() - 0.5) * 0.06);
    for (let f = 0; f < 70 * (N / 1024) ** 2; f++) {
      let x = rnd() * N, y = rnd() * N, a = rnd() * 6.28;
      const l = 2 + rnd() * 7;
      for (let s = 0; s < l; s += 0.6) { stamp(x, y, 0.7, 0.1, -0.35); x += Math.cos(a) * 0.6; y += Math.sin(a) * 0.6; }
    }
    const out = new Uint8Array(N * N * 4);
    let hmax = 0; for (let q = 0; q < N * N; q++) hmax = Math.max(hmax, height[q]);
    const H = (x, y) => height[((y + N) % N) * N + ((x + N) % N)] / hmax;
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const q = y * N + x;
      const nx = (H(x - 1, y) - H(x + 1, y)) * 2.4, ny = (H(x, y - 1) - H(x, y + 1)) * 2.4;
      const fm = form[q];
      out[q * 4] = Math.max(0, Math.min(255, (alb[q] + (fm - 0.5) * 0.35) * 255));
      out[q * 4 + 1] = Math.max(0, Math.min(255, fm * 255));
      out[q * 4 + 2] = Math.max(0, Math.min(255, (nx * 0.5 + 0.5) * 255));
      out[q * 4 + 3] = Math.max(0, Math.min(255, (ny * 0.5 + 0.5) * 255));
    }
    return this.fromData(out, N, N, 'rgba8unorm');
  }

  // ---------------- 表紙 (cover) ----------------
  // rgb: dyed cover colour (sRGB); a: relief height of the 菱花 stamp.
  async coverArt({ title, font = 'Noto Serif TC', holes, W, H, ud, withTitle }) {
    const w = 1024, h = Math.round(w * H / W);
    const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
    const g = cv.getContext('2d', { willReadFrequently: true });
    const hc = document.createElement('canvas'); hc.width = w; hc.height = h;
    const gh = hc.getContext('2d', { willReadFrequently: true });
    const rnd = mulberry(withTitle ? 77 : 78);

    // 菱花紋 relief: diamond lattice with a four-petal flower in each lozenge
    gh.fillStyle = '#000'; gh.fillRect(0, 0, w, h);
    gh.strokeStyle = '#fff'; gh.fillStyle = '#fff'; gh.lineCap = 'round';
    const cell = 44, cw = cell, ch = cell * 1.25;
    gh.lineWidth = 1.8;
    for (let k = -h / cw - 2; k < w / cw + h / cw + 2; k++) {
      gh.beginPath(); gh.moveTo(k * cw, 0); gh.lineTo(k * cw + h * cw / ch, h); gh.stroke();
      gh.beginPath(); gh.moveTo(k * cw, 0); gh.lineTo(k * cw - h * cw / ch, h); gh.stroke();
    }
    for (let yy = 0; yy < h / (ch / 2) + 2; yy++) for (let xx = 0; xx < w / cw + 2; xx++) {
      const cx = xx * cw + ((yy % 2) ? 0 : cw / 2), cy = yy * ch / 2;
      gh.save(); gh.translate(cx, cy);
      for (let p = 0; p < 4; p++) {
        gh.rotate(Math.PI / 2);
        gh.beginPath(); gh.ellipse(0, -5.6, 2.5, 4.9, 0, 0, Math.PI * 2); gh.fill();
      }
      gh.beginPath(); gh.arc(0, 0, 2.4, 0, Math.PI * 2); gh.fill();
      gh.restore();
    }
    // sewing holes area & slip are flat
    const slip = { x: w * 0.075, y: h * 0.055, w: w * 0.165, h: h * 0.55 };
    if (withTitle) { gh.fillStyle = '#000'; gh.fillRect(slip.x - 4, slip.y - 4, slip.w + 8, slip.h + 8); }
    gh.filter = 'blur(1.3px)'; gh.drawImage(hc, 0, 0); gh.filter = 'none';

    // dyed paper: 치자/황벽 yellow-brown, oiled, mottled
    g.fillStyle = '#7d5d33'; g.fillRect(0, 0, w, h);
    const img = g.getImageData(0, 0, w, h), hd = gh.getImageData(0, 0, w, h);
    const px = img.data, hp = hd.data;
    const blot = new Float32Array(64 * 64).map(() => rnd());
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const q = (y * w + x) * 4;
      const bx = (x / w) * 63, by = (y / h) * 63, ix = Math.floor(bx), iy = Math.floor(by), fx = bx - ix, fy = by - iy;
      const b0 = blot[iy * 64 + ix], b1 = blot[iy * 64 + Math.min(63, ix + 1)], b2 = blot[Math.min(63, iy + 1) * 64 + ix], b3 = blot[Math.min(63, iy + 1) * 64 + Math.min(63, ix + 1)];
      const m = (b0 * (1 - fx) + b1 * fx) * (1 - fy) + (b2 * (1 - fx) + b3 * fx) * fy;
      const hh = hp[q] / 255;
      // wear: edges and the spine side are rubbed darker
      const ex = Math.min(x, w - x) / w, ey = Math.min(y, h - y) / h;
      const wear = 1 - 0.22 * Math.exp(-Math.min(ex, ey) * 40) - 0.12 * Math.exp(-(w - x) / w * 18);
      const k = (0.88 + 0.18 * m) * (1 - 0.07 * hh) * wear;
      px[q] = Math.min(255, px[q] * k); px[q + 1] = Math.min(255, px[q + 1] * k * (0.98 + 0.03 * m)); px[q + 2] = Math.min(255, px[q + 2] * k * 0.95);
    }
    g.putImageData(img, 0, 0);

    // sewing holes (spine is on the right edge of this image)
    const hx = w - (ud / W) * w;
    g.fillStyle = 'rgba(30,18,8,0.85)';
    for (const v of holes) { g.beginPath(); g.arc(hx, (1 - v) * h, 4.2, 0, Math.PI * 2); g.fill(); }
    // the strip under the stitching is pressed flat & darker
    const grd = g.createLinearGradient(w - (ud / W) * w * 1.6, 0, w, 0);
    grd.addColorStop(0, 'rgba(60,35,10,0)'); grd.addColorStop(1, 'rgba(60,35,10,0.18)');
    g.fillStyle = grd; g.fillRect(0, 0, w, h);

    if (withTitle) {
      // 題簽: a pasted slip of white paper with a ruled border and the title
      g.save();
      g.shadowColor = 'rgba(0,0,0,0.25)'; g.shadowBlur = 4; g.shadowOffsetX = 1; g.shadowOffsetY = 2;
      g.fillStyle = '#efe6cf'; g.fillRect(slip.x, slip.y, slip.w, slip.h);
      g.restore();
      // faint fibres on the slip
      for (let i = 0; i < 260; i++) {
        g.strokeStyle = `rgba(${rnd() < 0.8 ? '255,255,250' : '150,130,100'},${0.15 + rnd() * 0.2})`;
        g.lineWidth = 0.6;
        const x0 = slip.x + rnd() * slip.w, y0 = slip.y + rnd() * slip.h, a = rnd() * 6.28, l = 6 + rnd() * 26;
        g.beginPath(); g.moveTo(x0, y0); g.quadraticCurveTo(x0 + Math.cos(a) * l * 0.5 + (rnd() - 0.5) * 6, y0 + Math.sin(a) * l * 0.5, x0 + Math.cos(a) * l, y0 + Math.sin(a) * l); g.stroke();
      }
      g.strokeStyle = '#2a1c14'; g.lineWidth = 3.2; g.strokeRect(slip.x + 9, slip.y + 9, slip.w - 18, slip.h - 18);
      g.lineWidth = 1.1; g.strokeRect(slip.x + 15, slip.y + 15, slip.w - 30, slip.h - 30);
      const chars = [...title];
      const fs = Math.min(slip.w * 0.62, (slip.h - 60) / chars.length * 0.86);
      g.fillStyle = '#17110d'; g.textAlign = 'center'; g.textBaseline = 'middle';
      g.font = `600 ${fs}px "${font}", "Noto Serif TC", "Noto Serif SC", "Noto Serif CJK TC", "Noto Serif CJK SC", "Noto Serif CJK KR", serif`;
      const step = (slip.h - 50) / chars.length;
      chars.forEach((c, i) => g.fillText(c, slip.x + slip.w / 2, slip.y + 25 + step * (i + 0.5)));
    }

    const data = g.getImageData(0, 0, w, h).data, hdat = gh.getImageData(0, 0, w, h).data;
    const out = new Uint8Array(w * h * 4);
    for (let q = 0; q < w * h; q++) {
      out[q * 4] = data[q * 4]; out[q * 4 + 1] = data[q * 4 + 1]; out[q * 4 + 2] = data[q * 4 + 2]; out[q * 4 + 3] = hdat[q * 4];
    }
    return this.fromData(out, w, h, 'rgba8unorm-srgb');
  }
}

// ---------------- PDF sheets ----------------
const PDFJS = 'https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38';

export async function openPdf(url) {
  const pdfjs = await import(`${PDFJS}/build/pdf.min.mjs`);
  pdfjs.GlobalWorkerOptions.workerSrc = `${PDFJS}/build/pdf.worker.min.mjs`;
  return pdfjs.getDocument({
    url,
    cMapUrl: `${PDFJS}/cmaps/`, cMapPacked: true,
    standardFontDataUrl: `${PDFJS}/standard_fonts/`,
  }).promise;
}

export async function rasterPage(pdf, pageNo, width) {
  const page = await pdf.getPage(pageNo);
  const vp0 = page.getViewport({ scale: 1 });
  const vp = page.getViewport({ scale: width / vp0.width });
  const cv = document.createElement('canvas');
  cv.width = Math.round(vp.width); cv.height = Math.round(vp.height);
  const ctx = cv.getContext('2d', { alpha: false });
  ctx.fillStyle = '#fff'; ctx.fillRect(0, 0, cv.width, cv.height);
  await page.render({ canvasContext: ctx, viewport: vp, background: '#ffffff' }).promise;
  page.cleanup();
  return cv;
}
