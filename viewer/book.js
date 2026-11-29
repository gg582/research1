// 線裝本 geometry: a stitched block on the right edge, folded leaves (each PDF sheet folded
// along its 版心), two stiff covers and red five-hole (五針眼) thread binding.
//
// World space (cm): x to the right, y up off the table, z toward the reader.
// Each leaf is a strip parameterised by arc length σ ∈ [0, W] from the spine edge
// (σ = 0) to the folded fore-edge (σ = W), and by v ∈ [0, 1] from tail to head.
// Unread leaves rest on the LEFT; turning a leaf (next) carries it to the RIGHT,
// exactly as with a right-bound East Asian book.

const PI = Math.PI;

export const PAPER = { W: 14.85, H: 21.0 };

const smooth = (x) => x * x * (3 - 2 * x);
const clamp01 = (x) => (x < 0 ? 0 : x > 1 ? 1 : x);
const easeIO = (t) => 0.5 - 0.5 * Math.cos(PI * clamp01(t));

export class Book {
  constructor(numPages) {
    this.W = PAPER.W;
    this.H = PAPER.H;
    this.ub = 0.34;          // tightly stitched spine strip (rigid)
    this.ud = 0.78;          // distance of the sewing holes from the spine
    this.holes = [0.075, 0.285, 0.5, 0.715, 0.925];
    this.threadR = 0.042;
    this.NL = numPages + 2;  // front cover + leaves + back cover
    const NL = this.NL;

    this.t = new Float64Array(NL);
    for (let i = 0; i < NL; i++) this.t[i] = i === 0 || i === NL - 1 ? 0.085 : 0.036;
    this.T = this.t.reduce((a, b) => a + b, 0);
    // s: position of a leaf inside the block, measured from the back cover side
    this.s = new Float64Array(NL);
    let acc = 0;
    for (let i = NL - 1; i >= 0; i--) { this.s[i] = acc + this.t[i] / 2; acc += this.t[i]; }

    // columns (arc length samples): spine, mid-margin, exit, then free part dense near gutter
    const NUF = 58;
    const Lf = this.W - this.ub;
    const sig = [0, this.ub * 0.5, this.ub];
    for (let k = 1; k <= NUF; k++) sig.push(this.ub + Lf * Math.pow(k / NUF, 1.55));
    this.sig = Float64Array.from(sig);
    this.NU = this.sig.length;
    this.NV = 22;
    this.Lf = Lf;

    this.p = new Float64Array(NL);       // 0 = resting left (unread), 1 = resting right (read)
    this.anim = new Array(NL).fill(null);

    this.VPL = 2 * this.NU * this.NV + 4 * this.NV + 4 * this.NU; // vertices per leaf
    this.STRIDE = 12;                                              // floats per vertex
    this.verts = new Float32Array(NL * this.VPL * this.STRIDE);
    this.indices = this._buildIndices();

    // scratch
    this._px = new Float64Array(this.NV * this.NU);
    this._py = new Float64Array(this.NV * this.NU);
    this._pz = new Float64Array(this.NV * this.NU);
    this._aL = new Float64Array(this.NU);
    this._aR = new Float64Array(this.NU);
    this.cover = [null, null]; // rigid frames of the covers for the thread
    this.threadVerts = null;
  }

  // ---------- animation state ----------
  isAnimating() { return this.anim.some((a) => a); }

  progressBase(i, now) {
    const a = this.anim[i];
    if (!a) return this.p[i];
    const tau = clamp01((now - a.start) / a.dur);
    return a.p0 + (a.p1 - a.p0) * easeIO(tau);
  }

  // number of leaves (continuous) turned to the right; weighted by thickness
  turnedFraction(now) {
    let w = 0;
    for (let i = 0; i < this.NL; i++) w += this.t[i] * this.progressBase(i, now);
    return w / this.T;
  }

  step(now) {
    let finished = [];
    for (let i = 0; i < this.NL; i++) {
      const a = this.anim[i];
      if (a && now >= a.start + a.dur) { this.p[i] = a.p1; this.anim[i] = null; finished.push(i); }
    }
    return finished;
  }

  // ---------- rest profiles ----------
  // A resting leaf leaves the stitched strip at angle ae and height ey, then
  //   arc (radius R1, the hinge at the stitching) → straight slope → arc (radius R2) → flat at height h.
  // Written for a target heading of 0 (right); the left case is mirrored (α → π − α).
  // Fills out[k] with the midpoint angle of interval k → k+1.
  _profile(out, ey, ae, aT, h, stiff) {
    const sig = this.sig, NU = this.NU, ub = this.ub;
    const mir = aT !== 0;
    const a0 = mir ? PI - ae : ae;            // start angle in the right-heading frame
    const R1 = stiff ? 0.32 : 0.24, R2 = stiff ? 1.5 : 0.95;
    const dh = h - ey;
    const g = (a1) => (a1 >= 0 ? 1 : -1) * (1 - Math.cos(a1));
    const dyArcs = (a1) => (a1 <= a0 ? R1 * (Math.cos(a1) - Math.cos(a0)) : R1 * (Math.cos(a0) - Math.cos(a1))) + R2 * g(a1);
    const lo0 = -1.15, hi0 = Math.min(Math.max(a0, 0), PI / 2);
    let a1, Ls = 0;
    if (dh <= dyArcs(lo0)) { a1 = lo0; Ls = (dh - dyArcs(a1)) / Math.sin(a1); }
    else if (dh >= dyArcs(hi0)) {
      if (dh - dyArcs(hi0) < 0.03) a1 = hi0;
      else { a1 = Math.max(hi0, 0.3); Ls = Math.max(0, (dh - dyArcs(a1)) / Math.sin(a1)); }
    }
    else {
      let lo = lo0, hi = hi0;
      for (let it = 0; it < 30; it++) { const m = 0.5 * (lo + hi); if (dyArcs(m) < dh) lo = m; else hi = m; }
      a1 = 0.5 * (lo + hi);
    }
    const L1 = R1 * Math.abs(a0 - a1), L3 = R2 * Math.abs(a1);
    const angAt = (sf) => {
      let a;
      if (sf < L1) a = a0 + (a1 - a0) * (sf / L1);
      else if (sf < L1 + Ls) a = a1;
      else if (sf < L1 + Ls + L3) a = a1 * (1 - (sf - L1 - Ls) / L3);
      else a = 0;
      return mir ? PI - a : a;
    };
    for (let k = 0; k < NU - 1; k++) out[k] = k < 2 ? ae : angAt(0.5 * (sig[k] + sig[k + 1]) - ub);
    out[NU - 1] = aT;
  }

  // ---------- full geometry rebuild ----------
  update(now) {
    const NL = this.NL, NU = this.NU, NV = this.NV, W = this.W, H = this.H, ub = this.ub, T = this.T;
    const C = this.turnedFraction(now);
    const phi = PI / 2 - PI * C;
    const dx = Math.cos(phi), dy = Math.sin(phi);      // across the block thickness
    const ex = -Math.sin(phi), ey = Math.cos(phi);     // along the leaves, out of the block
    const ae = phi + PI / 2;                            // exit angle
    const Mx = 0, My = T / 2 - (ub + 0.22) * Math.cos(phi); // spine sinks when open → gutter valley      // spine-edge midpoint
    this.phi = phi;
    this.blockE = [ex, ey];
    this.gutterX = -ub * Math.sin(phi);
    // block x-extent (to keep landings clear of it)
    let bxMin = Infinity, bxMax = -Infinity;
    for (const a of [-T / 2, T / 2]) for (const b of [0, ub]) {
      const x = Mx + a * dx + b * ex; bxMin = Math.min(bxMin, x); bxMax = Math.max(bxMax, x);
    }

    const aL = this._aL, aR = this._aR;
    const px = this._px, py = this._py, pz = this._pz, sig = this.sig;

    for (let i = 0; i < NL; i++) {
      const Sx = Mx + (this.s[i] - T / 2) * dx;
      const Sy = My + (this.s[i] - T / 2) * dy;
      const Ex = Sx + ub * ex, Ey = Sy + ub * ey;
      const hL = this.s[i], hR = T - this.s[i];
      const isCover = i === 0 || i === NL - 1;
      this._profile(aL, Ey, ae, PI, hL, isCover);
      this._profile(aR, Ey, ae, 0, hR, isCover);

      const a = this.anim[i];
      const stiff = i === 0 || i === NL - 1 ? 0.35 : 1.0;
      let rows = NV, uniformRows = !a;
      let pStatic = this.p[i];
      let tau = 0, p0 = 0, p1 = 0;
      if (a) { tau = clamp01((now - a.start) / a.dur); p0 = a.p0; p1 = a.p1; }
      const K = Math.sin(PI * tau) * (0.42 - 0.70 * tau) * stiff;
      const eb = easeIO(tau);

      const nRows = uniformRows ? 1 : rows;
      for (let j = 0; j < nRows; j++) {
        const v = uniformRows ? 0 : j / (NV - 1);
        const corner = 1 + 0.85 * (1 - v) * (1 - v);
        const o = j * NU;
        px[o] = Sx; py[o] = Sy;
        px[o + 1] = Sx + 0.5 * ub * ex; py[o + 1] = Sy + 0.5 * ub * ey;
        px[o + 2] = Ex; py[o + 2] = Ey;
        for (let k = 2; k < NU - 1; k++) {
          let P;
          if (uniformRows) P = pStatic;
          else {
            const x = Math.max(0, (0.5 * (sig[k] + sig[k + 1]) - ub) / this.Lf);
            const q = clamp01(eb + K * Math.pow(x, 1.35) * corner);
            P = p0 + (p1 - p0) * q;
          }
          const ang = aL[k] + (aR[k] - aL[k]) * P;
          const ds = sig[k + 1] - sig[k];
          px[o + k + 1] = px[o + k] + ds * Math.cos(ang);
          py[o + k + 1] = py[o + k] + ds * Math.sin(ang);
        }
      }
      // keep the freshly turned leaf from dipping under the table
      for (let j = 0; j < nRows; j++) for (let k = 3; k < NU; k++) {
        const q = j * NU + k; if (py[q] < this.t[i] * 0.5) py[q] = this.t[i] * 0.5;
      }

      this._emitLeaf(i, nRows);
      if (i === 0 || i === NL - 1) this.cover[i === 0 ? 0 : 1] = { Sx, Sy, h: this.t[i] * 0.44 };
    }
    this._buildThread();
    this.C = C;
  }

  _emitLeaf(i, nRows) {
    const NU = this.NU, NV = this.NV, W = this.W, H = this.H, ST = this.STRIDE;
    const px = this._px, py = this._py;
    const h = this.t[i] * 0.44;
    const out = this.verts;
    let w = i * this.VPL * ST;
    const rowOf = (j) => (nRows === 1 ? 0 : j) * NU;
    const zOf = (j) => (0.5 - j / (NV - 1)) * H;

    // normals & tangents per grid point
    const N = this._N || (this._N = new Float64Array(NV * NU * 3));
    const Tg = this._Tg || (this._Tg = new Float64Array(NV * NU * 3));
    const nN = nRows === 1 ? 1 : NV;
    for (let j = 0; j < nN; j++) {
      const r = rowOf(j);
      for (let k = 0; k < NU; k++) {
        const k0 = Math.max(0, k - 1), k1 = Math.min(NU - 1, k + 1);
        let tx = px[r + k1] - px[r + k0], ty = py[r + k1] - py[r + k0], tz = 0;
        let vx = 0, vy = 0, vz = -1;
        if (nRows > 1) {
          const j0 = Math.max(0, j - 1), j1 = Math.min(NV - 1, j + 1);
          const ra = rowOf(j0), rb = rowOf(j1);
          vx = px[rb + k] - px[ra + k]; vy = py[rb + k] - py[ra + k]; vz = zOf(j1) - zOf(j0);
        }
        // n = cross(Pv, Pu)
        let nx = vy * tz - vz * ty, ny = vz * tx - vx * tz, nz = vx * ty - vy * tx;
        const nl = Math.hypot(nx, ny, nz) || 1, tl = Math.hypot(tx, ty, tz) || 1;
        const q = (j * NU + k) * 3;
        N[q] = nx / nl; N[q + 1] = ny / nl; N[q + 2] = nz / nl;
        Tg[q] = tx / tl; Tg[q + 1] = ty / tl; Tg[q + 2] = tz / tl;
      }
    }
    const put = (x, y, z, nx, ny, nz, tx, ty, tz, u, v, f) => {
      out[w++] = x; out[w++] = y; out[w++] = z;
      out[w++] = nx; out[w++] = ny; out[w++] = nz;
      out[w++] = tx; out[w++] = ty; out[w++] = tz;
      out[w++] = u; out[w++] = v; out[w++] = f;
    };
    const P = (j, k) => [px[rowOf(j) + k], py[rowOf(j) + k], zOf(j)];
    for (const side of [1, -1]) {
      for (let j = 0; j < NV; j++) for (let k = 0; k < NU; k++) {
        const [x, y, z] = P(j, k), q = ((nRows === 1 ? 0 : j) * NU + k) * 3;
        put(x + N[q] * h * side, y + N[q + 1] * h * side, z + N[q + 2] * h * side,
          N[q] * side, N[q + 1] * side, N[q + 2] * side, Tg[q], Tg[q + 1], Tg[q + 2],
          this.sig[k] / W, j / (NV - 1), side > 0 ? 0 : 1);
      }
    }
    // edges: fore (k = NU-1), spine (k = 0): along v
    for (const [k, sgn] of [[NU - 1, 1], [0, -1]]) {
      for (let j = 0; j < NV; j++) {
        const [x, y, z] = P(j, k), q = ((nRows === 1 ? 0 : j) * NU + k) * 3;
        for (const side of [1, -1])
          put(x + N[q] * h * side, y + N[q + 1] * h * side, z + N[q + 2] * h * side,
            Tg[q] * sgn, Tg[q + 1] * sgn, Tg[q + 2] * sgn, 0, 0, 1, k === 0 ? 0 : 1, j / (NV - 1), 2);
      }
    }
    // edges: head (j = NV-1), tail (j = 0): along u
    for (const [j, sgn] of [[NV - 1, -1], [0, 1]]) {
      for (let k = 0; k < NU; k++) {
        const [x, y, z] = P(j, k), q = ((nRows === 1 ? 0 : j) * NU + k) * 3;
        const nx = N[q + 1] * Tg[q + 2] - N[q + 2] * Tg[q + 1];
        const ny = N[q + 2] * Tg[q] - N[q] * Tg[q + 2];
        const nz = N[q] * Tg[q + 1] - N[q + 1] * Tg[q];
        // binormal points toward -z (head); flip for tail
        const s2 = nz < 0 ? -sgn : sgn;
        for (const side of [1, -1])
          put(x + N[q] * h * side, y + N[q + 1] * h * side, z + N[q + 2] * h * side,
            nx * s2, ny * s2, nz * s2, Tg[q], Tg[q + 1], Tg[q + 2], this.sig[k] / W, j === 0 ? 0 : 1, 2);
      }
    }
  }

  _buildIndices() {
    const NU = this.NU, NV = this.NV;
    const idx = [];
    for (let s = 0; s < 2; s++) {
      const base = s * NU * NV;
      for (let j = 0; j < NV - 1; j++) for (let k = 0; k < NU - 1; k++) {
        const a = base + j * NU + k, b = a + 1, c = a + NU, d = c + 1;
        idx.push(a, b, d, a, d, c);
      }
    }
    let base = 2 * NU * NV;
    for (let e = 0; e < 2; e++) {           // fore + spine strips (2 verts per row)
      for (let j = 0; j < NV - 1; j++) { const a = base + j * 2; idx.push(a, a + 1, a + 3, a, a + 3, a + 2); }
      base += 2 * NV;
    }
    for (let e = 0; e < 2; e++) {           // head + tail strips
      for (let k = 0; k < NU - 1; k++) { const a = base + k * 2; idx.push(a, a + 1, a + 3, a, a + 3, a + 2); }
      base += 2 * NU;
    }
    return Uint32Array.from(idx);
  }

  // ---------- thread (紅絲 five-hole stitching) ----------
  // point on a cover's surface at arc length σ and height v (bilinear on the emitted mesh)
  _surf(i, side, sigma, v, off) {
    const NU = this.NU, NV = this.NV, ST = this.STRIDE, sig = this.sig;
    let k = 0; while (k < NU - 2 && sig[k + 1] < sigma) k++;
    const fu = Math.min(1, Math.max(0, (sigma - sig[k]) / (sig[k + 1] - sig[k])));
    const fj = Math.min(NV - 1.0001, Math.max(0, v * (NV - 1)));
    const j = Math.floor(fj), fv = fj - j;
    const base = (i * this.VPL + (side > 0 ? 0 : NU * NV)) * ST;
    const res = [0, 0, 0];
    for (const [jj, kk, w] of [[j, k, (1 - fu) * (1 - fv)], [j, k + 1, fu * (1 - fv)], [j + 1, k, (1 - fu) * fv], [j + 1, k + 1, fu * fv]]) {
      const o = base + (jj * NU + kk) * ST, vv = this.verts;
      for (let c = 0; c < 3; c++) res[c] += w * (vv[o + c] + vv[o + 3 + c] * off);
    }
    return res;
  }

  _buildThread() {
    const r = this.threadR, H = this.H, ud = this.ud, NL = this.NL;
    const front = (u, v) => this._surf(0, 1, u, v, r);
    const back = (u, v) => this._surf(NL - 1, -1, u, v, r);
    const spine = (i, side, v) => {   // round the spine edge
      const p = this._surf(i, side, 0, v, r), q = this._surf(i, side, 0.05, v, r);
      const d = [p[0] - q[0], p[1] - q[1], p[2] - q[2]], l = Math.hypot(...d) || 1;
      return [p[0] + d[0] / l * r, p[1] + d[1] / l * r, p[2]];
    };
    const hv = this.holes, segs = [];
    for (const v of hv) {
      const a = front(ud, v), b = spine(0, 1, v), c = spine(NL - 1, -1, v), d = back(ud, v);
      segs.push([a, b], [b, c], [c, d]);
    }
    for (let k = 0; k < hv.length - 1; k++) {
      segs.push([front(ud, hv[k]), front(ud, hv[k + 1])]);
      segs.push([back(ud, hv[k]), back(ud, hv[k + 1])]);
    }
    const dz = r * 0.9;
    for (const [v0, vEdge, sgn] of [[hv[hv.length - 1], 1, -1], [hv[0], 0, 1]]) {
      const a = front(ud, v0), b = front(ud, vEdge), c = back(ud, vEdge), d = back(ud, v0);
      b[2] += sgn * dz; c[2] += sgn * dz;
      segs.push([a, b], [b, c], [c, d]);
    }
    const SIDES = 8, ST = this.STRIDE;
    const out = this.threadVerts || (this.threadVerts = new Float32Array(segs.length * 2 * (SIDES + 1) * ST));
    let w = 0;
    for (const [a, b] of segs) {
      let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      const len = Math.hypot(...d) || 1e-6; d = d.map((c) => c / len);
      const ref = Math.abs(d[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0];
      let p = [d[1] * ref[2] - d[2] * ref[1], d[2] * ref[0] - d[0] * ref[2], d[0] * ref[1] - d[1] * ref[0]];
      const pl = Math.hypot(...p); p = p.map((c) => c / pl);
      const q = [d[1] * p[2] - d[2] * p[1], d[2] * p[0] - d[0] * p[2], d[0] * p[1] - d[1] * p[0]];
      const ext = r * 0.85;
      for (const [end, t] of [[a, -ext], [b, len + ext]]) {
        for (let s = 0; s <= SIDES; s++) {
          const th = (s / SIDES) * 2 * PI, c = Math.cos(th), sn = Math.sin(th);
          const n = [p[0] * c + q[0] * sn, p[1] * c + q[1] * sn, p[2] * c + q[2] * sn];
          const base = end === a ? -ext : ext;
          out[w++] = end[0] + d[0] * base + n[0] * r; out[w++] = end[1] + d[1] * base + n[1] * r; out[w++] = end[2] + d[2] * base + n[2] * r;
          out[w++] = n[0]; out[w++] = n[1]; out[w++] = n[2];
          out[w++] = d[0]; out[w++] = d[1]; out[w++] = d[2];
          out[w++] = t; out[w++] = s / SIDES; out[w++] = 3;
        }
      }
    }
    if (!this.threadIndices) {
      const idx = [];
      for (let g = 0; g < segs.length; g++) {
        const o = g * 2 * (SIDES + 1);
        for (let s = 0; s < SIDES; s++) {
          const a = o + s, b = a + 1, c = o + SIDES + 1 + s, d2 = c + 1;
          idx.push(a, b, d2, a, d2, c);
        }
      }
      this.threadIndices = Uint32Array.from(idx);
    }
  }

  // ---------- turning control ----------
  // start turning leaf i toward target (0 or 1) at time `start`
  turn(i, target, start, dur) {
    const a = this.anim[i];
    if (a) {
      if (a.p1 === target) return false;
      // reverse a leaf in flight
      const cur = this.progressBase(i, start);
      this.anim[i] = { p0: cur, p1: target, start, dur: dur * Math.max(0.35, Math.abs(target - cur)) };
      return true;
    }
    if (this.p[i] === target) return false;
    this.anim[i] = { p0: this.p[i], p1: target, start, dur };
    return true;
  }
}
