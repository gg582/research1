// WGSL for the book scene: hanji leaves with ink, 菱花 covers, red silk thread, a walnut desk.

export const SCENE_WGSL = /* wgsl */ `
struct Frame {
  viewProj : mat4x4f,
  lightVP  : mat4x4f,
  cam      : vec4f,   // xyz camera position
  light    : vec4f,   // xyz direction toward the light
  misc     : vec4f,   // x time, y gutter x, z openness, w shadow texel
  misc2    : vec4f,   // x leaf width, y leaf height, zw 1/viewport
};
@group(0) @binding(0) var<uniform> F : Frame;
@group(0) @binding(1) var shadowMap : texture_depth_2d;
@group(0) @binding(2) var shadowSmp : sampler_comparison;
@group(0) @binding(3) var hanji : texture_2d<f32>;
@group(0) @binding(4) var smpRep : sampler;
@group(0) @binding(5) var smpClamp : sampler;

struct Obj { info : vec4f, tint : vec4f };
// info.x kind: 0 leaf, 1 front cover, 2 back cover, 3 desk, 4 thread; info.y seed; info.z texture ready
@group(1) @binding(0) var<uniform> O : Obj;
@group(1) @binding(1) var pageTex : texture_2d<f32>;
@group(1) @binding(2) var artTex : texture_2d<f32>;

struct VIn {
  @location(0) pos : vec3f,
  @location(1) nrm : vec3f,
  @location(2) tan : vec3f,
  @location(3) uv : vec2f,
  @location(4) face : f32,
};
struct VOut {
  @builtin(position) clip : vec4f,
  @location(0) wp : vec3f,
  @location(1) n : vec3f,
  @location(2) t : vec3f,
  @location(3) uv : vec2f,
  @location(4) @interpolate(flat) face : f32,
};

@vertex fn vs(in : VIn) -> VOut {
  var o : VOut;
  o.clip = F.viewProj * vec4f(in.pos, 1.0);
  o.wp = in.pos; o.n = in.nrm; o.t = in.tan; o.uv = in.uv; o.face = in.face;
  return o;
}

@vertex fn vsShadow(in : VIn) -> @builtin(position) vec4f {
  return F.lightVP * vec4f(in.pos, 1.0);
}

// ---------- noise ----------
fn hash2(p : vec2f) -> f32 {
  var q = fract(p * vec2f(123.34, 456.21));
  q += dot(q, q + 45.32);
  return fract(q.x * q.y);
}
fn vnoise(p : vec2f) -> f32 {
  let i = floor(p); let f = fract(p);
  let u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash2(i), hash2(i + vec2f(1, 0)), u.x), mix(hash2(i + vec2f(0, 1)), hash2(i + vec2f(1, 1)), u.x), u.y);
}
fn fbm(p0 : vec2f) -> f32 {
  var p = p0; var a = 0.5; var s = 0.0;
  for (var i = 0; i < 5; i++) { s += a * vnoise(p); p = p * 2.03 + vec2f(1.7, 9.2); a *= 0.5; }
  return s;
}

const POISSON = array<vec2f, 12>(
  vec2f(-0.326, -0.406), vec2f(-0.840, -0.074), vec2f(-0.696, 0.457), vec2f(-0.203, 0.621),
  vec2f(0.962, -0.195), vec2f(0.473, -0.480), vec2f(0.519, 0.767), vec2f(0.185, -0.893),
  vec2f(0.507, 0.064), vec2f(0.896, 0.412), vec2f(-0.322, -0.933), vec2f(-0.792, -0.598));

fn shadowAt(wp : vec3f, n : vec3f) -> f32 {
  let p = F.lightVP * vec4f(wp + n * 0.025, 1.0);
  let uv = p.xy * vec2f(0.5, -0.5) + 0.5;
  if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0) { return 1.0; }
  let d = p.z - 0.0012;
  let rot = fract(52.9829189 * fract(dot(floor(wp.xz * 60.0), vec2f(0.06711056, 0.00583715)))) * 6.2831;
  let cs = vec2f(cos(rot), sin(rot));
  let dim = vec2f(textureDimensions(shadowMap));
  // blocker search (PCSS): the farther the occluder, the softer the edge
  var bsum = 0.0; var bn = 0.0;
  for (var i = 0; i < 12; i++) {
    let o = POISSON[i];
    let r = vec2f(o.x * cs.x - o.y * cs.y, o.x * cs.y + o.y * cs.x);
    let tc = vec2i(clamp((uv + r * F.misc.w * 18.0) * dim, vec2f(0.0), dim - 1.0));
    let z = textureLoad(shadowMap, tc, 0);
    if (z < d) { bsum += z; bn += 1.0; }
  }
  if (bn < 0.5) { return 1.0; }
  let pen = clamp((d - bsum / bn) * 420.0, 1.5, 26.0);
  var s = 0.0;
  let cs2 = vec2f(cs.x * 0.866 - cs.y * 0.5, cs.x * 0.5 + cs.y * 0.866);
  for (var i = 0; i < 12; i++) {
    let o = POISSON[i];
    let r = vec2f(o.x * cs.x - o.y * cs.y, o.x * cs.y + o.y * cs.x);
    let r2 = vec2f(o.x * cs2.x - o.y * cs2.y, o.x * cs2.y + o.y * cs2.x) * 0.55;
    s += textureSampleCompareLevel(shadowMap, shadowSmp, uv + r * F.misc.w * pen, d);
    s += textureSampleCompareLevel(shadowMap, shadowSmp, uv + r2 * F.misc.w * pen, d);
  }
  return s / 24.0;
}

fn aces(x : vec3f) -> vec3f {
  let a = 2.51; let b = 0.03; let c = 2.43; let d = 0.59; let e = 0.14;
  return clamp((x * (a * x + b)) / (x * (c * x + d) + e), vec3f(0.0), vec3f(1.0));
}

fn finish(c : vec3f, frag : vec4f) -> vec4f {
  let sp = frag.xy * F.misc2.zw - 0.5;
  let vig = 1.0 - 0.42 * smoothstep(0.25, 0.85, length(sp * vec2f(1.0, 1.15)));
  var col = aces(c * 1.05 * vig);
  col = pow(col, vec3f(1.0 / 2.2));
  // dither
  col += (hash2(frag.xy) - 0.5) / 255.0;
  return vec4f(col, 1.0);
}

const LIGHT_COL = vec3f(1.0, 0.88, 0.72) * 2.05;
const SKY = vec3f(0.30, 0.32, 0.38) * 0.5;
const GROUND = vec3f(0.20, 0.13, 0.08) * 0.55;

@fragment fn fs(in : VOut) -> @location(0) vec4f {
  let kind = i32(O.info.x + 0.5);
  let seed = O.info.y;
  let face = in.face;
  let u = in.uv.x; let v = in.uv.y;

  // ---- all texture fetches up front (uniform control flow) ----
  let sx = select(0.5 * u, 1.0 - 0.5 * u, face < 0.5);
  let pg = textureSample(pageTex, smpClamp, vec2f(sx, 1.0 - v));
  let artUV = vec2f(1.0 - u, 1.0 - v);
  let art = textureSample(artTex, smpClamp, artUV);
  let ats = 1.5 / vec2f(textureDimensions(artTex));
  let ah1 = textureSample(artTex, smpClamp, artUV + vec2f(ats.x, 0.0)).a;
  let ah2 = textureSample(artTex, smpClamp, artUV + vec2f(0.0, ats.y)).a;
  let pc = vec2f(u * F.misc2.x, v * F.misc2.y) / 9.0 + vec2f(seed * 0.1373 + face * 0.53, seed * 0.2917 + face * 0.31);
  let hj = textureSample(hanji, smpRep, pc);
  let hjCoarse = textureSample(hanji, smpRep, pc * 0.23 + vec2f(0.37, 0.11));
  let deskUV = in.wp.xz / 18.0;
  let hjDesk = textureSample(hanji, smpRep, deskUV);

  let V = normalize(F.cam.xyz - in.wp);
  let L = F.light.xyz;
  let N0 = normalize(in.n);
  let sh = shadowAt(in.wp, N0);

  // ---------------- desk ----------------
  if (kind == 3) {
    let p = in.wp.xz;
    let warp = fbm(p * vec2f(0.02, 0.16)) * 2.2 + fbm(p * vec2f(0.05, 0.5)) * 0.6;
    let ring = fract(p.y * 0.55 + warp * 2.0);
    let grain = smoothstep(0.0, 0.55, ring) * smoothstep(1.0, 0.62, ring);
    let fine = vnoise(vec2f(p.x * 0.25, p.y * 22.0)) * 0.6 + vnoise(vec2f(p.x * 0.8, p.y * 70.0)) * 0.4;
    var alb = mix(vec3f(0.018, 0.009, 0.005), vec3f(0.060, 0.030, 0.015), grain * 0.55 + fine * 0.45);
    alb *= 0.9 + 0.2 * hjDesk.r;
    let nb = normalize(vec3f((fine - 0.5) * 0.06, 1.0, (grain - 0.5) * 0.05));
    let H = normalize(L + V);
    let ndl = max(dot(nb, L), 0.0);
    let fres = 0.04 + 0.96 * pow(1.0 - max(dot(nb, V), 0.0), 5.0);
    var col = alb * (LIGHT_COL * ndl * sh + mix(GROUND, SKY, 0.8) * 0.9);
    col += LIGHT_COL * pow(max(dot(nb, H), 0.0), 90.0) * 0.32 * sh;
    col += SKY * fres * 0.35;
    // lamp pool falloff
    col *= 1.0 - smoothstep(18.0, 62.0, length(p - vec2f(-4.0, -2.0)));
    return finish(col, in.clip);
  }

  // ---------------- thread ----------------
  if (kind == 4) {
    let tw = 0.5 + 0.5 * sin(u * 52.0 + v * 6.2831 * 3.0);
    let alb = vec3f(0.36, 0.022, 0.02) * (0.55 + 0.45 * tw);
    let T = normalize(in.t);
    let H = normalize(L + V);
    // anisotropic silk highlight
    let th = dot(T, H);
    let aniso = pow(sqrt(max(1.0 - th * th, 0.0)), 40.0);
    let ndl = max(dot(N0, L), 0.0);
    var col = alb * (LIGHT_COL * (ndl * 0.85 + 0.15) * sh + mix(GROUND, SKY, N0.y * 0.5 + 0.5));
    col += LIGHT_COL * vec3f(1.0, 0.55, 0.45) * aniso * 0.22 * sh * tw;
    return finish(col, in.clip);
  }

  // ---------------- paper / covers ----------------
  let T = normalize(in.t - N0 * dot(in.t, N0));
  let B = cross(N0, T);
  let fib = hj.ba * 2.0 - 1.0;
  let tone = mix(0.95, 1.04, hjCoarse.g) * (1.0 + (fract(seed * 0.618) - 0.5) * 0.025);
  // 楮紙: warm ivory, fibre-mottled
  var paper = vec3f(0.76, 0.68, 0.52) * tone * mix(0.86, 1.08, hj.r);
  // age towards the edges of the sheet
  let edgeD = min(min(u, 1.0 - u) * F.misc2.x, min(v, 1.0 - v) * F.misc2.y);
  paper *= mix(vec3f(0.86, 0.80, 0.70), vec3f(1.0), smoothstep(0.0, 1.6, edgeD));

  var alb = paper;
  var N = normalize(N0 + (T * fib.x + B * fib.y) * 0.55);
  var specK = 0.03; var specP = 18.0;
  var trans = 0.32;
  let isOuter = (kind == 1 && face < 0.5) || (kind == 2 && face > 0.5 && face < 1.5);

  if (face > 1.5) {
    // cut / folded edge of the sheet: layered, slightly darker
    let stri = 0.85 + 0.15 * vnoise(vec2f(v * 300.0, seed * 7.0));
    alb = paper * 0.78 * stri;
    if (kind == 1 || kind == 2) { alb = art.rgb * 0.7; }
    N = N0; trans = 0.0;
  } else if (isOuter) {
    // stiff dyed cover with 菱花 relief
    let dh = vec2f(ah1 - art.a, ah2 - art.a) * 3.0;
    let sgn = -1.0;
    N = normalize(N0 - T * dh.x * sgn + B * dh.y * 1.0 + (T * fib.x + B * fib.y) * 0.18);
    alb = art.rgb * mix(0.93, 1.05, hj.r);
    specK = 0.07; specP = 28.0; trans = 0.0;
  } else if (kind == 0) {
    // printed sheet: ink sinks into the fibres
    let ready = O.info.z;
    let ink = pow(vec3f(1.0) - pg.rgb, vec3f(0.8)) * ready;
    let inkAmt = max(ink.r, max(ink.g, ink.b));
    let dens = 0.965 * (0.94 + 0.12 * hj.r);
    alb = paper * (vec3f(1.0) - ink * dens);
    // ink lies a little flatter and has a faint sheen (膠 in 松煙墨)
    N = normalize(mix(N, N0, inkAmt * 0.5));
    specK = 0.03 + inkAmt * 0.07; specP = mix(18.0, 40.0, inkAmt);
  } else {
    // cover lining: plain thicker paper
    alb = paper * vec3f(0.97, 0.95, 0.92);
    trans = 0.08;
  }

  let H = normalize(L + V);
  let ndl = dot(N, L);
  let wrap = max((ndl + 0.28) / 1.28, 0.0);
  // gutter occlusion when the book is open
  let gx = abs(in.wp.x - F.misc.y);
  let gutter = 1.0 - 0.55 * F.misc.z * (1.0 - smoothstep(0.0, 2.6, gx)) * (1.0 - smoothstep(0.6, 3.5, in.wp.y));
  let ao = gutter;
  let amb = mix(GROUND, SKY, N.y * 0.5 + 0.5);
  var col = alb * (LIGHT_COL * wrap * sh * mix(1.0, ao, 0.5) + amb * ao);
  // light passing through thin hanji when lit from behind
  col += alb * paper * LIGHT_COL * max(-dot(N0, L), 0.0) * trans;
  col += LIGHT_COL * pow(max(dot(N, H), 0.0), specP) * specK * sh;
  return finish(col, in.clip);
}
`;

export const MIP_WGSL = /* wgsl */ `
struct VO { @builtin(position) p : vec4f, @location(0) uv : vec2f };
@vertex fn vs(@builtin(vertex_index) i : u32) -> VO {
  var o : VO;
  let x = f32((i << 1u) & 2u); let y = f32(i & 2u);
  o.p = vec4f(x * 2.0 - 1.0, 1.0 - y * 2.0, 0.0, 1.0);
  o.uv = vec2f(x, y);
  return o;
}
@group(0) @binding(0) var src : texture_2d<f32>;
@group(0) @binding(1) var smp : sampler;
@fragment fn fs(in : VO) -> @location(0) vec4f { return textureSample(src, smp, in.uv); }
`;
