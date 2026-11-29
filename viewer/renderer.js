// WebGPU renderer: shadow pass from a warm reading lamp, then a 4× MSAA scene pass.

import { SCENE_WGSL } from './shaders.js';

const v3 = {
  sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  norm: (a) => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
};
const m4 = {
  perspective(fovy, aspect, n, f) {
    const t = 1 / Math.tan(fovy / 2), nf = 1 / (n - f);
    return new Float32Array([t / aspect, 0, 0, 0, 0, t, 0, 0, 0, 0, f * nf, -1, 0, 0, f * n * nf, 0]);
  },
  ortho(l, r, b, t, n, f) {
    return new Float32Array([2 / (r - l), 0, 0, 0, 0, 2 / (t - b), 0, 0, 0, 0, 1 / (n - f), 0, (l + r) / (l - r), (t + b) / (b - t), n / (n - f), 1]);
  },
  lookAt(eye, target, up) {
    const z = v3.norm(v3.sub(eye, target)), x = v3.norm(v3.cross(up, z)), y = v3.cross(z, x);
    return new Float32Array([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -v3.dot(x, eye), -v3.dot(y, eye), -v3.dot(z, eye), 1]);
  },
  mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) {
      let s = 0; for (let k = 0; k < 4; k++) s += a[k * 4 + r] * b[c * 4 + k]; o[c * 4 + r] = s;
    }
    return o;
  },
};
export { m4, v3 };

const SHADOW = 2048;
const MSAA = 4;

export class Renderer {
  static async create(canvas) {
    if (!navigator.gpu) throw new Error('no-webgpu');
    const adapter = await navigator.gpu.requestAdapter({ powerPreference: 'high-performance' });
    if (!adapter) throw new Error('no-adapter');
    const want = {};
    const lim = adapter.limits.maxTextureDimension2D;
    if (lim) want.maxTextureDimension2D = lim;
    const device = await adapter.requestDevice({ requiredLimits: want });
    return new Renderer(canvas, device);
  }

  constructor(canvas, device) {
    this.canvas = canvas;
    this.device = device;
    this.maxTex = device.limits.maxTextureDimension2D;
    this.ctx = canvas.getContext('webgpu');
    this.format = navigator.gpu.getPreferredCanvasFormat();
    this.ctx.configure({ device, format: this.format, alphaMode: 'opaque', usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });
    device.lost.then((info) => { this.lost = info; });
    device.addEventListener?.('uncapturederror', (e) => console.error('WebGPU:', e.error?.message || e.error));

    const module = device.createShaderModule({ code: SCENE_WGSL });
    this.module = module;
    const vbuf = [{
      arrayStride: 48,
      attributes: [
        { shaderLocation: 0, offset: 0, format: 'float32x3' },
        { shaderLocation: 1, offset: 12, format: 'float32x3' },
        { shaderLocation: 2, offset: 24, format: 'float32x3' },
        { shaderLocation: 3, offset: 36, format: 'float32x2' },
        { shaderLocation: 4, offset: 44, format: 'float32' },
      ],
    }];
    this.bgl0 = device.createBindGroupLayout({
      entries: [
        { binding: 0, visibility: GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT, buffer: {} },
        { binding: 1, visibility: GPUShaderStage.FRAGMENT, texture: { sampleType: 'depth' } },
        { binding: 2, visibility: GPUShaderStage.FRAGMENT, sampler: { type: 'comparison' } },
        { binding: 3, visibility: GPUShaderStage.FRAGMENT, texture: {} },
        { binding: 4, visibility: GPUShaderStage.FRAGMENT, sampler: {} },
        { binding: 5, visibility: GPUShaderStage.FRAGMENT, sampler: {} },
      ],
    });
    this.bgl1 = device.createBindGroupLayout({
      entries: [
        { binding: 0, visibility: GPUShaderStage.FRAGMENT, buffer: {} },
        { binding: 1, visibility: GPUShaderStage.FRAGMENT, texture: {} },
        { binding: 2, visibility: GPUShaderStage.FRAGMENT, texture: {} },
      ],
    });
    this.pipeline = device.createRenderPipeline({
      layout: device.createPipelineLayout({ bindGroupLayouts: [this.bgl0, this.bgl1] }),
      vertex: { module, entryPoint: 'vs', buffers: vbuf },
      fragment: { module, entryPoint: 'fs', targets: [{ format: this.format }] },
      primitive: { topology: 'triangle-list', cullMode: 'none' },
      depthStencil: { format: 'depth32float', depthWriteEnabled: true, depthCompare: 'less' },
      multisample: { count: MSAA },
    });
    this.bglShadow = device.createBindGroupLayout({ entries: [{ binding: 0, visibility: GPUShaderStage.VERTEX, buffer: {} }] });
    this.shadowPipe = device.createRenderPipeline({
      layout: device.createPipelineLayout({ bindGroupLayouts: [this.bglShadow] }),
      vertex: { module, entryPoint: 'vsShadow', buffers: vbuf },
      primitive: { topology: 'triangle-list', cullMode: 'none' },
      depthStencil: { format: 'depth32float', depthWriteEnabled: true, depthCompare: 'less', depthBias: 2, depthBiasSlopeScale: 2.0 },
    });

    this.frameBuf = device.createBuffer({ size: 256, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    this.shadowTex = device.createTexture({ size: [SHADOW, SHADOW], format: 'depth32float', usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING });
    this.shadowView = this.shadowTex.createView();
    this.samplers = {
      cmp: device.createSampler({ compare: 'less', minFilter: 'linear', magFilter: 'linear' }),
      rep: device.createSampler({ addressModeU: 'repeat', addressModeV: 'repeat', minFilter: 'linear', magFilter: 'linear', mipmapFilter: 'linear', maxAnisotropy: 8 }),
      clamp: device.createSampler({ minFilter: 'linear', magFilter: 'linear', mipmapFilter: 'linear', maxAnisotropy: 16 }),
    };
    this.shadowBG = device.createBindGroup({ layout: this.bglShadow, entries: [{ binding: 0, resource: { buffer: this.frameBuf } }] });
    this.objects = [];
  }

  setHanji(tex) {
    this.bg0 = this.device.createBindGroup({
      layout: this.bgl0,
      entries: [
        { binding: 0, resource: { buffer: this.frameBuf } },
        { binding: 1, resource: this.shadowView },
        { binding: 2, resource: this.samplers.cmp },
        { binding: 3, resource: tex.createView() },
        { binding: 4, resource: this.samplers.rep },
        { binding: 5, resource: this.samplers.clamp },
      ],
    });
  }

  // a drawable: shares a vertex/index buffer range; owns its uniform + textures
  makeObject({ kind, seed = 0, page, art, vbuf, ibuf, indexCount, baseVertex = 0, castShadow = true }) {
    const ubuf = this.device.createBuffer({ size: 32, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
    const o = { kind, seed, page, art, ready: 0, ubuf, vbuf, ibuf, indexCount, baseVertex, castShadow, visible: true };
    this._rebind(o);
    this.objects.push(o);
    return o;
  }

  setTextures(o, { page, art, ready }) {
    if (page) o.page = page;
    if (art) o.art = art;
    if (ready !== undefined) o.ready = ready;
    this._rebind(o);
  }

  _rebind(o) {
    this.device.queue.writeBuffer(o.ubuf, 0, new Float32Array([o.kind, o.seed, o.ready, 0, 1, 1, 1, 1]));
    o.bg = this.device.createBindGroup({
      layout: this.bgl1,
      entries: [
        { binding: 0, resource: { buffer: o.ubuf } },
        { binding: 1, resource: o.page.createView() },
        { binding: 2, resource: o.art.createView() },
      ],
    });
  }

  // the swap-chain texture, or (debug capture mode) an offscreen texture of the same format
  _outTex(w, h) {
    if (!this.offscreen) return this.ctx.getCurrentTexture();
    if (!this._off || this._off.width !== w || this._off.height !== h) {
      this._off?.destroy();
      this._off = this.device.createTexture({ size: [w, h], format: this.format, usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });
    }
    return this._off;
  }

  _targets() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, Math.round(this.canvas.clientWidth * dpr)), h = Math.max(1, Math.round(this.canvas.clientHeight * dpr));
    if (this.canvas.width !== w || this.canvas.height !== h || !this.msaaTex) {
      this.canvas.width = w; this.canvas.height = h;
      this.msaaTex?.destroy(); this.depthTex?.destroy();
      this.msaaTex = this.device.createTexture({ size: [w, h], format: this.format, sampleCount: MSAA, usage: GPUTextureUsage.RENDER_ATTACHMENT });
      this.depthTex = this.device.createTexture({ size: [w, h], format: 'depth32float', sampleCount: MSAA, usage: GPUTextureUsage.RENDER_ATTACHMENT });
    }
    return [w, h];
  }

  render(cam, scene) {
    const d = this.device;
    const [w, h] = this._targets();
    const aspect = w / h;
    const view = m4.lookAt(cam.eye, cam.target, [0, 1, 0]);
    const proj = m4.perspective(cam.fov, aspect, 2, 400);
    const vp = m4.mul(proj, view);
    const L = v3.norm([-0.62, 0.82, 0.30]);
    const lc = [cam.target[0], 0, cam.target[2]];
    const lview = m4.lookAt([lc[0] + L[0] * 60, L[1] * 60, lc[2] + L[2] * 60], lc, [0, 0, -1]);
    const R = 30;
    const lvp = m4.mul(m4.ortho(-R, R, -R, R, 1, 140), lview);
    const fb = new Float32Array(64);
    fb.set(vp, 0); fb.set(lvp, 16);
    fb.set([...cam.eye, 0], 32);
    fb.set([...L, 0], 36);
    fb.set([scene.time, scene.gutterX, scene.openness, 1 / SHADOW], 40);
    fb.set([scene.W, scene.H, 1 / w, 1 / h], 44);
    d.queue.writeBuffer(this.frameBuf, 0, fb);

    const enc = d.createCommandEncoder();
    const sp = enc.beginRenderPass({
      colorAttachments: [],
      depthStencilAttachment: { view: this.shadowView, depthClearValue: 1, depthLoadOp: 'clear', depthStoreOp: 'store' },
    });
    sp.setPipeline(this.shadowPipe); sp.setBindGroup(0, this.shadowBG);
    for (const o of (window.__dbg & 1 ? [] : this.objects)) {
      if (!o.visible || !o.castShadow) continue;
      sp.setVertexBuffer(0, o.vbuf); sp.setIndexBuffer(o.ibuf, 'uint32');
      sp.drawIndexed(o.indexCount, 1, 0, o.baseVertex);
    }
    sp.end();

    const pass = enc.beginRenderPass({
      colorAttachments: [{ view: this.msaaTex.createView(), resolveTarget: this._outTex(w, h).createView(), loadOp: 'clear', storeOp: 'discard', clearValue: [0.02, 0.014, 0.01, 1] }],
      depthStencilAttachment: { view: this.depthTex.createView(), depthClearValue: 1, depthLoadOp: 'clear', depthStoreOp: 'discard' },
    });
    pass.setPipeline(this.pipeline); pass.setBindGroup(0, this.bg0);
    for (const o of this.objects) {
      if (!o.visible) continue;
      if ((window.__dbg & 2) && o.kind === 3) continue;
      if ((window.__dbg & 4) && o.kind !== 3) continue;
      pass.setBindGroup(1, o.bg);
      pass.setVertexBuffer(0, o.vbuf); pass.setIndexBuffer(o.ibuf, 'uint32');
      pass.drawIndexed(o.indexCount, 1, 0, o.baseVertex);
    }
    pass.end();
    if (this._wantCapture) {
      const tex = this._outTex(w, h), bpr = Math.ceil(w * 4 / 256) * 256;
      const buf = d.createBuffer({ size: bpr * h, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
      enc.copyTextureToBuffer({ texture: tex }, { buffer: buf, bytesPerRow: bpr }, [w, h]);
      const resolve = this._wantCapture; this._wantCapture = null;
      d.queue.submit([enc.finish()]);
      buf.mapAsync(GPUMapMode.READ).then(() => {
        const src = new Uint8Array(buf.getMappedRange()), img = new ImageData(w, h), bgra = this.format.startsWith('bgra');
        for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
          const i = y * bpr + x * 4, o = (y * w + x) * 4;
          img.data[o] = src[i + (bgra ? 2 : 0)]; img.data[o + 1] = src[i + 1]; img.data[o + 2] = src[i + (bgra ? 0 : 2)]; img.data[o + 3] = 255;
        }
        buf.unmap();
        const cv = document.createElement('canvas'); cv.width = w; cv.height = h; cv.getContext('2d').putImageData(img, 0, 0);
        resolve(cv.toDataURL('image/png'));
      });
    } else d.queue.submit([enc.finish()]);
    this.lastVP = vp; this.lastSize = [w, h];
  }

  // debug: PNG data URL of the next rendered frame
  capture() { return new Promise((r) => { this._wantCapture = r; }); }

  // world → CSS pixel (for hit testing)
  project(p) {
    const m = this.lastVP; if (!m) return null;
    const x = m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12];
    const y = m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13];
    const wq = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15];
    return [(x / wq * 0.5 + 0.5) * this.canvas.clientWidth, (0.5 - y / wq * 0.5) * this.canvas.clientHeight];
  }
}
