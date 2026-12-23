// The sign shop: painted sheet metal, bent glass, bulbs, a wet road and the night. Lengths are units; art is written in px (100 px = 1 unit, y down).
THREE.ColorManagement.enabled = false;
const W = 1080, H = 1920, DUR = S.dur, TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, k) => a + (b - a) * k, sm = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const hash = (n) => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };
const spring = (t, k = 9, w = 17) => t <= 0 ? 0 : 1 - Math.exp(-k * t) * Math.cos(w * t);           // 0 -> 1 with overshoot
const thump = (t, k = 8, w = 26) => t <= 0 ? 0 : Math.exp(-k * t) * Math.sin(w * t);
const two = (t) => Math.floor(t * 12 + 1e-4) / 12;                                                  // held on twos
const N = { red: '#ff2f3d', amber: '#ff9320', cyan: '#2fdcff', white: '#ffe2b0', pink: '#ff5f9e', green: '#3dffa0', blue: '#4a74ff', gold: '#ffc62e' };
const E = { cream: '#f4e4c1', teal: '#17777f', deep: '#0f3f52', ox: '#8f1f30', navy: '#1b2458', must: '#d8921f', brown: '#6d3d1c', skin: '#f0b98c', ink: '#1a1024', hair: '#4a2612', green: '#1c6b4a', rose: '#d6566f' };
const rgb = (h) => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };

const renderer = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.outputColorSpace = THREE.LinearSRGBColorSpace; renderer.autoClear = false;
const FOV = 58, camera = new THREE.PerspectiveCamera(FOV, W / H, .15, 260), scene = new THREE.Scene(), world = new THREE.Group(); scene.add(world);
const U = { time: { value: 0 }, amb: { value: .5 }, fog: { value: new THREE.Color('#1a1038') }, ref: { value: 0 }, sky: { value: 0 } };

// ------------------------------------------------------------------ paths: M L Q C Z, E cx cy rx ry a0 a1 (an arc), W cx cy r turns a0 (a curl)
function path(str, s = 1) {
  const tk = str.match(/[MLQCZEW]|-?\d*\.?\d+(?:e-?\d+)?/g), out = []; let i = 0, cur = null, x = 0, y = 0, cmd = ''; const n = () => parseFloat(tk[i++]);
  const add = (a, b) => { cur.push([a, b]); x = a; y = b; }, bez = (f) => { for (let k = 1; k <= 14; k++) { const p = f(k / 14); cur.push(p); } };
  while (i < tk.length) {
    if (/[A-Z]/.test(tk[i])) cmd = tk[i++];
    if (cmd === 'M') { cur = []; out.push(cur); add(n(), n()); cmd = 'L'; }
    else if (cmd === 'L') add(n(), n());
    else if (cmd === 'Q') { const a = [x, y], b = [n(), n()], c = [n(), n()]; bez((t) => [0, 1].map((j) => (1 - t) ** 2 * a[j] + 2 * t * (1 - t) * b[j] + t * t * c[j])); [x, y] = c; }
    else if (cmd === 'C') { const a = [x, y], b = [n(), n()], c = [n(), n()], d = [n(), n()]; bez((t) => [0, 1].map((j) => (1 - t) ** 3 * a[j] + 3 * t * (1 - t) ** 2 * b[j] + 3 * t * t * (1 - t) * c[j] + t ** 3 * d[j])); [x, y] = d; }
    else if (cmd === 'Z') { cur.push(cur[0].slice()); cur.closed = true; cmd = ''; }
    else if (cmd === 'E') { const cx = n(), cy = n(), rx = n(), ry = n(), a0 = n() / 360 * TAU, a1 = n() / 360 * TAU; cur = []; out.push(cur); const m = Math.max(10, Math.ceil(Math.abs(a1 - a0) * 7)); for (let k = 0; k <= m; k++) { const a = lerp(a0, a1, k / m); cur.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]); } [x, y] = cur[m]; if (Math.abs(a1 - a0) > 6.28) cur.closed = true; }
    else if (cmd === 'W') { const cx = n(), cy = n(), r = n(), q = n(), a0 = n() / 360 * TAU; cur = []; out.push(cur); const m = Math.ceil(q * 26); for (let k = 0; k <= m; k++) { const a = a0 + k / m * q * TAU, rr = r * (1 - .72 * k / m); cur.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); } }
  }
  for (const p of out) for (const q of p) { q[0] *= s; q[1] *= s; }
  return out;
}
function resample(p, step) {                                 // even steps: glass bends softly
  const o = [p[0]]; let acc = 0; for (let i = 1; i < p.length; i++) { const a = p[i - 1], b = p[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]); let q = step - acc; while (q <= d && d > 0) { o.push([lerp(a[0], b[0], q / d), lerp(a[1], b[1], q / d)]); q += step; } acc = d - (q - step); }
  const e = p[p.length - 1], l = o[o.length - 1]; if (Math.hypot(e[0] - l[0], e[1] - l[1]) > step * .3 || o.length < 2) o.push([e[0] + 1e-4, e[1]]); else o[o.length - 1] = e; o.closed = p.closed; return o;
}
const soft = (p) => { if (p.length < 3) return p; const o = p.map((q, i) => i === 0 || i === p.length - 1 ? q : [(p[i - 1][0] + 2 * q[0] + p[i + 1][0]) / 4, (p[i - 1][1] + 2 * q[1] + p[i + 1][1]) / 4]); o.closed = p.closed; return o; };

// ------------------------------------------------------------------ materials
const FOG = 'float fogk(float d){ return 1. - exp(-max(d - 26., 0.) * .013); }';
const glassMat = () => new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { on: { value: [1, 1] }, cut: { value: 999 }, fogc: U.fog, ref: U.ref },
  vertexShader: `attribute vec3 col; attribute vec2 gl; varying vec3 vN, vV, vC; varying vec2 vG; varying float vY; void main(){ vC = col; vG = gl; vec4 w = modelMatrix * vec4(position, 1.); vY = w.y; vec4 m = viewMatrix * w; vV = -m.xyz; vN = normalMatrix * normal; gl_Position = projectionMatrix * m; }`,
  fragmentShader: `uniform float on[2]; uniform float cut, ref; uniform vec3 fogc; varying vec3 vN, vV, vC; varying vec2 vG; varying float vY; ${FOG}
  void main(){ if (ref > .5 && vY > 0.) discard; float d = length(vV), f = abs(dot(normalize(vN), vV / d)); float o = vG.x < .5 ? on[0] : on[1]; o *= step(vG.y, cut);
    vec3 un = (vec3(.13,.13,.2) + vC * .13) * (.45 + 1.1 * pow(1. - f, 2.)) + vec3(.5) * smoothstep(.965, .985, dot(normalize(vN), normalize(vec3(-.35,.6,.7))));
    vec3 li = mix(vC * 1.1, mix(vC, vec3(1., .96, .88), .5) * 2.1, smoothstep(.5, .98, f)); vec3 c = mix(un, li, clamp(o, 0., 1.5)); gl_FragColor = vec4(mix(c, fogc, fogk(d) * mix(1., .45, min(o, 1.))), 1.); }` });
const metalMat = (tex, glow) => new THREE.ShaderMaterial({ side: THREE.DoubleSide, alphaToCoverage: true, uniforms: { tex: { value: tex }, g0: { value: glow[0] }, g1: { value: glow[1] || null }, on: { value: [1, 1] }, amb: U.amb, fogc: U.fog, ref: U.ref, dim: { value: 1 } },
  vertexShader: `attribute float lay; varying vec2 vU; varying float vL, vD, vY; varying vec3 vN; void main(){ vU = uv; vL = lay; vec4 w = modelMatrix * vec4(position, 1.); vY = w.y; vec4 m = viewMatrix * w; vD = length(m.xyz); vN = normalMatrix * vec3(0., 0., 1.); gl_Position = projectionMatrix * m; }`,
  fragmentShader: `uniform sampler2D tex, g0, g1; uniform float on[2]; uniform float amb, ref, dim; uniform vec3 fogc; varying vec2 vU; varying float vL, vD, vY; varying vec3 vN; ${FOG}
  void main(){ if (ref > .5 && vY > 0.) discard; vec4 p = texture2D(tex, vU); float a = clamp((p.a - .5) / max(fwidth(p.a), .001) + .5, 0., 1.); if (a < .05) discard; vec3 g = texture2D(g0, vU).rgb * on[0]${glow[1] ? ' + texture2D(g1, vU).rgb * on[1]' : ''}; p.rgb /= max(p.a, .01); vec3 c;
    if (vL < .5) c = p.rgb * (vec3(.98,.92,1.04) * amb * dim + g * .78) + g * .06; else c = mix(vec3(.10,.08,.16), vec3(.36,.3,.42), 1. - vL * .16) * (.5 + .5 * amb) + g * .22 * (1. - vL * .12);
    gl_FragColor = vec4(mix(c, fogc, fogk(vD)), a); }` });

function geo(o) { const g = new THREE.BufferGeometry(); for (const k in o) if (k !== 'index') g.setAttribute(k, new THREE.Float32BufferAttribute(o[k][0], o[k][1])); g.setIndex(o.index); return g; }
function tubes(list) {                                       // [{p: [[x, y, z?]...] (y up), r, c, g}] -> one mesh
  const P = [], M = [], C = [], G = [], I = []; const K = 7;
  for (const t of list) { const p = t.p, n = p.length, c = rgb(t.c), cl = p.closed; let L = 0; const b0 = P.length / 3;
    const rings = []; for (let i = 0; i < n; i++) { const a = p[cl && i === 0 ? n - 2 : Math.max(0, i - 1)], b = p[cl && i === n - 1 ? 1 : Math.min(n - 1, i + 1)]; let tx = b[0] - a[0], ty = b[1] - a[1], tz = (b[2] || 0) - (a[2] || 0); const l = Math.hypot(tx, ty, tz) || 1; rings.push([p[i], [tx / l, ty / l, tz / l], t.r]); }
    if (!cl) { const a = rings[0], b = rings[n - 1], e = (r, s, q) => [[r[0][0] + r[1][0] * s, r[0][1] + r[1][1] * s, (r[0][2] || 0) + r[1][2] * s], r[1], q]; rings.unshift(e(a, -t.r * .7, t.r * .7), ); rings.unshift(e(a, -t.r, .001)); rings.push(e(b, t.r * .7, t.r * .7), e(b, t.r, .001)); }
    rings.forEach(([q, T, r], i) => { if (i) L += Math.hypot(q[0] - rings[i - 1][0][0], q[1] - rings[i - 1][0][1]);
      let nx = -T[1], ny = T[0], l = Math.hypot(nx, ny); if (l < .01) { nx = 1; ny = 0; l = 1; } nx /= l; ny /= l; const bx = -T[2] * ny, by = T[2] * nx, bz = T[0] * ny - T[1] * nx;
      for (let k = 0; k < K; k++) { const a = k / K * TAU, u = Math.cos(a), v = Math.sin(a), X = nx * u + bx * v, Y = ny * u + by * v, Z = bz * v; P.push(q[0] + X * r, q[1] + Y * r, (q[2] || 0) + Z * r); M.push(X, Y, Z); C.push(...c); G.push(t.g || 0, L); } });
    for (let i = 0; i < rings.length - 1; i++) for (let k = 0; k < K; k++) { const a = b0 + i * K + k, b = b0 + i * K + (k + 1) % K; I.push(a, b, a + K, b, b + K, a + K); } }
  return new THREE.Mesh(geo({ position: [P, 3], normal: [M, 3], col: [C, 3], gl: [G, 2], index: I }), glassMat());
}

// ------------------------------------------------------------------ a cut-out of painted metal with its glass. ops: {f: path, c} fill, {s: path, c, w} stroke, {t: path, c, g} tube; px, y down
const speck = (() => { const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'); for (let i = 0; i < 1500; i++) { g.fillStyle = hash(i) < .55 ? `rgba(20,8,10,${.05 + .13 * hash(i + 7e3)})` : `rgba(255,240,210,${.04 + .1 * hash(i + 9e3)})`; g.beginPath(); g.arc(hash(i + 100) * 512, hash(i + 5000) * 512, .5 + 2.2 * hash(i + 300) ** 3, 0, 7); g.fill(); } return c; })();
const trace = (g, ps) => { g.beginPath(); for (const p of ps) { p.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); if (p.closed) g.closePath(); } };
const texCache = {};
function cut(ops, o = {}) {
  const s = .01 * (o.s || 1), pad = .22, res = o.res || 130, r = o.r || .05, z0 = o.lift || .11, L = o.lay || 5, paint = o.paint !== false, tw = o.tw ?? .1; const B = [1e9, 1e9, -1e9, -1e9];
  for (const q of ops) { q.p = path(q.f || q.s || q.t, s); const m = (q.s ? q.w * s / 2 : 0); for (const p of q.p) for (const [x, y] of p) { B[0] = Math.min(B[0], x - m); B[1] = Math.min(B[1], y - m); B[2] = Math.max(B[2], x + m); B[3] = Math.max(B[3], y + m); } }
  B[0] -= pad; B[1] -= pad; B[2] += pad; B[3] += pad; const w = B[2] - B[0], h = B[3] - B[1], g = new THREE.Group(), out = { g, on: [1, 1], ops, box: B };
  const tl = []; for (const q of ops) if (q.t) for (const p of q.p) { const rp = soft(resample(p, Math.max(.05, r * 1.1))); const u = rp.map(([x, y]) => [x, -y, z0]); u.closed = p.closed; tl.push({ p: u, r: q.r || r, c: q.c, g: q.g || 0 }); }
  if (paint) {
    const key = o.key; let T = key && texCache[key];
    if (!T) { const mk = (k) => { const c = document.createElement('canvas'); c.width = Math.max(8, Math.ceil(w * k)); c.height = Math.max(8, Math.ceil(h * k)); const x = c.getContext('2d'); x.scale(k, k); x.translate(-B[0], -B[1]); x.lineJoin = x.lineCap = 'round'; return [c, x]; };
      const tx = (c) => { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.NoColorSpace; t.anisotropy = 4; t.premultiplyAlpha = true; return t; };
      const [c, x] = mk(res); if (tw) for (const q of ops) if (!q.t && !q.in) { trace(x, q.p); x.strokeStyle = o.trim || E.cream; x.lineWidth = (q.s ? q.w * s : 0) + tw * 2; x.stroke(); }
      for (const q of ops) { if (q.t) continue; trace(x, q.p); if (q.f) { x.fillStyle = q.c; x.fill(); if (q.o !== 0) { x.strokeStyle = q.o || 'rgba(18,8,24,.72)'; x.lineWidth = .035; x.stroke(); } } else { if (q.o !== 0) { x.strokeStyle = 'rgba(18,8,24,.72)'; x.lineWidth = q.w * s + .05; x.stroke(); } x.strokeStyle = q.c; x.lineWidth = q.w * s; x.stroke(); } }
      x.globalCompositeOperation = 'source-atop'; for (let i = 0; i < w; i += 3.4) for (let j = 0; j < h; j += 3.4) x.drawImage(speck, B[0] + i, B[1] + j, 3.4, 3.4);
      x.strokeStyle = 'rgba(12,4,20,.34)'; x.lineWidth = r * 2.6; for (const q of ops) if (q.t) { x.save(); x.translate(.03, .08); trace(x, q.p); x.stroke(); x.restore(); }
      const gl = [0, 1].map((k) => { if (!ops.some((q) => q.t && (q.g || 0) === k)) return k ? null : tx(mk(4)[0]); const [d, y] = mk(34); y.globalCompositeOperation = 'lighter'; for (const [bl, lw, al] of [[13, 7, .5], [5, 4.4, .55], [1.6, 2.6, .5]]) { y.filter = `blur(${bl}px)`; y.globalAlpha = al * .8; for (const q of ops) if (q.t && (q.g || 0) === k) { trace(y, q.p); y.strokeStyle = q.c; y.lineWidth = r * lw; y.stroke(); } } return tx(d); });
      T = [tx(c), gl]; if (key) texCache[key] = T; }
    const P = [], Q = [], A = [], I = []; for (let k = 0; k <= L; k++) { const b = P.length / 3, z = -k * .065; P.push(B[0], -B[3], z, B[2], -B[3], z, B[2], -B[1], z, B[0], -B[1], z); Q.push(0, 0, 1, 0, 1, 1, 0, 1); A.push(k, k, k, k); I.push(b, b + 1, b + 2, b, b + 2, b + 3); }
    out.metal = new THREE.Mesh(geo({ position: [P, 3], uv: [Q, 2], lay: [A, 1], index: I }), metalMat(T[0], T[1].filter(Boolean))); out.metal.material.uniforms.on.value = out.on; g.add(out.metal);
  }
  if (tl.length) { out.tube = tubes(tl); out.tube.material.uniforms.on.value = out.on; g.add(out.tube); }
  return out;
}

// ------------------------------------------------------------------ our own one-stroke alphabet: the tube is the stroke, the can is the stroke made fat
const A = { A: [.68, 'M0 1 L.34 0 L.68 1 M.12 .68 L.56 .68'], B: [.6, 'M0 0 L0 1 L.3 1 C.7 1 .7 .46 .28 .46 L0 .46 M0 0 L.26 0 C.58 0 .58 .46 .26 .46'], C: [.62, 'M.62 .17 C.4 -.12 0 .02 0 .5 C0 .98 .4 1.12 .62 .83'], D: [.64, 'M0 0 L0 1 L.18 1 C.8 1 .8 0 .18 0 Z'], E: [.52, 'M.52 0 L0 0 L0 1 L.52 1 M0 .48 L.42 .48'], F: [.5, 'M.52 0 L0 0 L0 1 M0 .5 L.42 .5'], G: [.66, 'M.62 .16 C.4 -.1 0 .02 0 .5 C0 .98 .42 1.1 .66 .86 L.66 .56 L.38 .56'], H: [.58, 'M0 0 L0 1 M.58 0 L.58 1 M0 .5 L.58 .5'], I: [.02, 'M.01 0 L.01 1'], J: [.42, 'M.42 0 L.42 .7 C.42 1.1 .02 1.08 0 .74'], K: [.58, 'M0 0 L0 1 M.56 0 L.03 .58 M.2 .4 L.58 1'], L: [.48, 'M0 0 L0 1 L.48 1'], M: [.8, 'M0 1 L.05 0 L.4 .66 L.75 0 L.8 1'], N: [.6, 'M0 1 L0 0 L.6 1 L.6 0'], O: [.74, 'E.37 .5 .37 .5 -90 270'], P: [.56, 'M0 1 L0 0 L.26 0 C.68 0 .68 .58 .26 .58 L0 .58'], R: [.6, 'M0 1 L0 0 L.26 0 C.66 0 .66 .54 .26 .54 L0 .54 M.28 .54 L.6 1'], S: [.56, 'M.54 .15 C.38 -.07 .02 -.04 .04 .26 C.06 .52 .56 .46 .56 .74 C.56 1.07 .14 1.06 0 .84'], T: [.64, 'M0 0 L.64 0 M.32 0 L.32 1'], U: [.6, 'M0 0 L0 .62 C0 1.13 .6 1.13 .6 .62 L.6 0'], W: [.92, 'M0 0 L.2 1 L.46 .3 L.72 1 L.92 0'], X: [.58, 'M0 0 L.58 1 M.58 0 L0 1'], Y: [.64, 'M0 0 L.32 .5 L.64 0 M.32 .5 L.32 1'], "'": [.06, 'M.06 0 L0 .22'], ' ': [.3, ''],
  8: [.6, 'E.3 .25 .23 .25 90 450 E.3 .74 .3 .26 -90 270'] };
const px = (x, y) => [(x - 540) / 100, 5 - (y - 960) / 100];
// a word of channel letters: h = cap height in px, fit = the most it may be wide. Each letter is a cut of its own so it can move by itself.
function word(txt, x, y, h, o = {}) {
  const gap = o.gap ?? .36; const adv = [...txt].map((c) => A[c][0]), tot = adv.reduce((a, b) => a + b, 0) + gap * (txt.length - 1); if (o.fit && tot * h > o.fit) h = o.fit / tot; const fat = (o.fat || .27) * h, g = new THREE.Group(), L = []; let q = -tot / 2; const [X, Y] = px(x, y); g.position.set(X, Y, o.z || 0);
  [...txt].forEach((c, i) => { if (A[c][1]) { const [w, d] = A[c], str = d.replace(/-?\d*\.?\d+/g, (v) => (parseFloat(v) * h).toFixed(1)), ops = [];
      let dd = d; let k = 0; const nums = []; dd = dd.replace(/([MLCZE])([^MLCZE]*)/g, (_m, cm, rest) => { const v = (rest.match(/-?\d*\.?\d+/g) || []).map(Number); if (cm === 'E') return `E${(v[0] - w / 2) * h} ${(v[1] - .5) * h} ${v[2] * h} ${v[3] * h} ${v[4]} ${v[5]} `; return cm + v.map((n, j) => ((n - (j % 2 ? .5 : w / 2)) * h).toFixed(2)).join(' ') + ' '; });
      ops.push({ s: dd, c: o.can || E.cream, w: fat, o: 0 }); if (o.edge) ops.unshift({ s: dd, c: o.edge, w: fat + h * .1, o: 0 }); ops.push({ t: dd, c: o.c || N.red });
      const l = cut(ops, { trim: o.trim || E.ink, tw: (o.tw ?? .06) * h * .01, r: Math.max(.022, h * .01 * (o.r || .058)), lift: .09, lay: o.lay ?? 5, res: 120, key: [c, h.toFixed(1), o.can, o.c, o.trim, o.edge, o.fat].join() });
      l.x = (q + w / 2) * h * .01; l.y = o.arc ? -o.arc * (2 * (q + w / 2) / tot) ** 2 : 0; l.i = i; l.g.position.set(l.x, l.y, 0); if (o.arc) l.rz = -o.arc * 4 * (q + w / 2) / tot / (tot * h * .01) * 2; L.push(l); g.add(l.g); }
    q += adv[i] + gap; });
  const me = { g, L, h: h * .01, w: tot * h * .01, x: X, y: Y, z: o.z || 0, t0: o.t0 ?? 0, lit: o.lit };
  // light at t0 with one small dip, letters stepping forward with overshoot; k: how far they come
  me.play = (t, k = .7) => { for (const l of L) { const a = t - me.t0 - l.i * .012, sp = spring(a, 10, 19); l.on[0] = a < 0 ? 0 : a < .034 ? .9 : a < .067 ? .55 : 1; l.g.position.set(l.x, l.y + .035 * Math.sin(t * 5 + l.i * 1.3), (sp - 1) * k); l.g.rotation.set((1 - sp) * -.5, .1 * Math.sin(t * 3.1 + l.i * .7), (l.rz || 0) + .02 * Math.sin(t * 6 + l.i * 2)); const q2 = 1 + .1 * thump(a, 9, 20); l.g.scale.set(q2, q2, 1); } };
  me.off = (dx, dy, dz) => g.position.set(X + dx, Y + dy, (o.z || 0) + dz); return me;
}
// bulbs along paths; they chase in threes at 6 steps a second, so a third of them is always lit
function bulbs(d, o = {}) {
  const P = [], F = []; let n = 0; for (const p of typeof d === 'string' ? path(d, .01) : d) { const q = resample(p, o.step || .34); for (const [x, y, z] of (q.closed ? q.slice(0, -1) : q)) { P.push(x, -y, z || .12); F.push(n++); } }
  const m = new THREE.ShaderMaterial({ transparent: false, uniforms: { time: U.time, on: { value: 1 }, c: { value: new THREE.Color(o.c || N.gold) }, sz: { value: o.size || .2 }, dir: { value: o.dir || 1 }, fogc: U.fog, ref: U.ref },
    vertexShader: `attribute float ph; uniform float time, sz, dir, on; varying float vO, vD, vY; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vY = w.y; vec4 m = viewMatrix * w; float k = mod(ph - dir * floor(time * 6. + 1e-3) + 300., 3.); vO = on * (k < .5 ? 1. : .28); vD = -m.z; gl_Position = projectionMatrix * m; gl_PointSize = min(sz * ${(H * (S.scale || .88) / 2 / Math.tan(FOV / 360 * Math.PI)).toFixed(1)} / max(vD, .2), 180.) * RS; }`.replace('RS', '1.'),
    fragmentShader: `uniform vec3 c, fogc; uniform float ref; varying float vO, vD, vY; ${FOG} void main(){ if (ref > .5 && vY > 0.) discard; vec2 p = gl_PointCoord * 2. - 1.; float r = dot(p, p); if (r > 1.) discard; float z = sqrt(1. - r); vec3 un = c * .22 * (.5 + z) + vec3(.7) * smoothstep(.12, .0, length(p - vec2(-.35, -.4))); vec3 li = mix(c * 1.2, vec3(2.4, 2.1, 1.6), z * z); if (r > .72) { un *= .4; li *= .7; } gl_FragColor = vec4(mix(mix(un, li, vO), fogc, fogk(vD) * (1. - .5 * vO)), 1.); }` });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('ph', new THREE.Float32BufferAttribute(F, 1)); const q = new THREE.Points(g, m); q.frustumCulled = false; q.u = m.uniforms; return q;
}
const rr = (x, y, w, h, r) => `M${x + r} ${y} L${x + w - r} ${y} Q${x + w} ${y} ${x + w} ${y + r} L${x + w} ${y + h - r} Q${x + w} ${y + h} ${x + w - r} ${y + h} L${x + r} ${y + h} Q${x} ${y + h} ${x} ${y + h - r} L${x} ${y + r} Q${x} ${y} ${x + r} ${y} Z `;
// a small word on its own enamel plate: kind pill | arrow | star | box
function plate(txt, x, y, h, o = {}) {
  const tot = [...txt].reduce((a, c) => a + A[c][0], 0) + .36 * (txt.length - 1), w = tot * h + h * 1.1, H2 = h * 1.85, k = o.kind || 'pill', g = new THREE.Group(); let d, din; const f = (e) => { const a = w / 2 - e, b = H2 / 2 - e;
    if (k === 'arrow') { const s = o.flip ? -1 : 1; return `M${-a * s} ${-b} L${a * s} ${-b} L${a * s} ${-b * 1.5} L${(a + b * 1.4) * s} 0 L${a * s} ${b * 1.5} L${a * s} ${b} L${-a * s} ${b} Z `; }
    if (k === 'star') { let p = ''; const m = 14; for (let i = 0; i < m * 2; i++) { const q = i / m / 2 * TAU + .1, r = i % 2 ? .82 : 1.12; p += (i ? 'L' : 'M') + (Math.cos(q) * (a + 14) * r).toFixed(1) + ' ' + (Math.sin(q) * (b + 22) * r).toFixed(1) + ' '; } return p + 'Z '; }
    if (k === 'box') return rr(-a, -b, 2 * a, 2 * b, 10); return rr(-a, -b, 2 * a, 2 * b, b * .96); };
  const p = cut([{ f: f(0), c: o.paint || E.teal }, { t: f(h * .2), c: o.rim || N.cyan }], { r: .032, lay: 4 }); g.add(p.g); const wd = word(txt, 540, 960, h, { can: o.can || E.ink, c: o.c || N.white, tw: .05, lay: 2 }); wd.g.position.set(0, 0, .2); g.add(wd.g); const [X, Y] = px(x, y); g.position.set(X, Y, o.z || 0); wd.t0 = o.t0 ?? 0;
  return { g, p, wd, x: X, y: Y, z: o.z || 0, t0: wd.t0, play(t) { const a = t - wd.t0, sp = spring(a, 9, 18); wd.play(t, .25); p.on[0] = a < 0 ? .0 : 1; g.scale.setScalar(.8 + .2 * sp + .04 * thump(a)); g.rotation.set(0, .12 * Math.sin(t * 2.3 + x) + (1 - sp) * .9 * (o.flip ? -1 : 1), (o.rot || 0) + .035 * Math.sin(t * 3.7 + y)); } };
}

// ------------------------------------------------------------------ the night: sky, road, post
const quad = new THREE.PlaneGeometry(2, 2), qcam = new THREE.Camera(), qs = new THREE.Scene(), qm = new THREE.Mesh(quad); qm.frustumCulled = false; qs.add(qm);
const VQ = 'varying vec2 vU; void main(){ vU = uv; gl_Position = vec4(position.xy, .99999, 1.); }';
const NOI = 'float h2(vec2 p){ p = fract(p * vec2(123.34, 345.45)); p += dot(p, p + 34.345); return fract(p.x * p.y); } float ns(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1,0)), f.x), mix(h2(i + vec2(0,1)), h2(i + vec2(1,1)), f.x), f.y); }';
const skyM = new THREE.ShaderMaterial({ depthWrite: false, depthTest: false, uniforms: { inv: { value: new THREE.Matrix4() }, ref: U.ref, time: U.time, dawn: { value: 0 }, bolt: { value: 0 }, alt: { value: 0 } }, vertexShader: VQ,
  fragmentShader: `uniform mat4 inv; uniform float ref, time, dawn, bolt, alt; varying vec2 vU; ${NOI}
  void main(){ vec4 q = inv * vec4(vU * 2. - 1., 1., 1.); vec3 d = normalize(q.xyz / q.w); if (ref > .5) d.y = -d.y; float y = d.y + alt, az = atan(d.x, -d.z); vec3 c = mix(vec3(.50,.13,.42), vec3(.17,.09,.36), smoothstep(-.02, .2, y)); c = mix(c, vec3(.045,.045,.17), smoothstep(.12, .62, y)); c += vec3(.75,.33,.08) * dawn * exp(-max(y, 0.) * 5.); c += vec3(.16,.2,.4) * bolt;
    c += vec3(.10,.03,.09) * (ns(vec2(az * 9. + time * .05, y * 34.)) - .4) * smoothstep(.5, .0, y);
    vec2 g = vec2(az * 60., y * 60.), i = floor(g); float s = h2(i); vec2 o = vec2(h2(i + 3.1), h2(i + 7.7)) * .7 + .15; float r = length(fract(g) - o); c += vec3(.9,.92,1.) * step(.86, s) * smoothstep(.09 * (s - .5) * 2., .0, r) * smoothstep(.06, .3, y) * (.6 + .4 * sin(time * 3. + s * 90.));
    float m = .035 + .05 * smoothstep(.45, .55, ns(vec2(az * 7. + 3., 1.))) + .012 * ns(vec2(az * 60., 2.)); c = mix(c, vec3(.11,.05,.19), smoothstep(.002, -.002, y - m)); float m2 = .012 + .035 * smoothstep(.5, .54, ns(vec2(az * 11. + 9., 4.))) + .008 * ns(vec2(az * 90., 6.)); c = mix(c, vec3(.06,.03,.12), smoothstep(.002, -.002, y - m2)); gl_FragColor = vec4(c, 1.); }` });
const refRT = new THREE.WebGLRenderTarget(405, 720, { type: THREE.HalfFloatType });
const roadM = new THREE.ShaderMaterial({ uniforms: { tr: { value: refRT.texture }, res: { value: new THREE.Vector2(W, H) }, off: { value: 0 }, L: { value: 1 }, fogc: U.fog }, vertexShader: 'varying vec3 vW; varying float vD; void main(){ vec4 w = modelMatrix * vec4(position, 1.); vW = w.xyz; vec4 m = viewMatrix * w; vD = length(m.xyz); gl_Position = projectionMatrix * m; }',
  fragmentShader: `uniform sampler2D tr; uniform vec2 res; uniform float off, L; uniform vec3 fogc; varying vec3 vW; varying float vD; ${NOI} ${FOG}
  void main(){ vec2 p = vec2(vW.x, mod(-vW.z, L)); float n = ns(p * vec2(1.4, .5)), f = ns(p * 9.), pud = smoothstep(.42, .62, ns(p * vec2(.35, .16) + 4.)); vec2 u = gl_FragCoord.xy / res; float w = 14. / max(vD, 3.); vec2 j = vec2((f - .5) * .012 * w * (1. - .75 * pud), 0.); vec3 r = vec3(0.); float sp = mix(.035, .012, pud) * min(w, 2.5); for (int i = 0; i < 5; i++) { float k = float(i) - 2.; r += min(texture2D(tr, clamp(u + j + vec2(0., k * sp * .5 + (n - .5) * .008), .001, .999)).rgb, 2.); } r /= 5.;
    vec3 c = vec3(.055,.045,.085) * (.6 + .8 * f); float x = abs(vW.x), da = step(fract(p.y / 5.3), .55); float ln = smoothstep(.15, .11, abs(x - 2.5)) * da + smoothstep(.10, .07, abs(x - 7.4)) + smoothstep(.07, .04, abs(x - 7.05)); c += vec3(.55,.36,.1) * ln * (.5 + .5 * f) * 1.7; c = mix(c, vec3(.10,.05,.10) * (.6 + .6 * f), smoothstep(7.8, 8.2, x)); c += r * mix(.5, 1.05, pud) * (x > 8. ? .35 : 1.); gl_FragColor = vec4(mix(c, fogc, fogk(vD)), 1.); }` });
const road = new THREE.Mesh(new THREE.PlaneGeometry(240, 330), roadM); road.rotation.x = -Math.PI / 2; road.frustumCulled = false; scene.add(road);
const RW = Math.round(W * (S.scale || .88)), RH = Math.round(H * (S.scale || .88)); roadM.uniforms.res.value.set(RW, RH);
const mainRT = new THREE.WebGLRenderTarget(RW, RH, { type: THREE.HalfFloatType, samples: 4 }), bA = new THREE.WebGLRenderTarget(270, 480, { type: THREE.HalfFloatType }), bB = bA.clone(), cA = new THREE.WebGLRenderTarget(90, 160, { type: THREE.HalfFloatType }), cB = cA.clone();
const pm = (f, u) => new THREE.ShaderMaterial({ depthTest: false, depthWrite: false, vertexShader: VQ, uniforms: u, fragmentShader: 'varying vec2 vU; ' + f });
const downM = pm('uniform sampler2D t; uniform vec2 px; uniform float th; void main(){ vec3 c = vec3(0.); for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) c += min(texture2D(t, vU + (vec2(float(i), float(j)) - 1.5) * px).rgb, 3.); c /= 16.; float l = max(c.r, max(c.g, c.b)); gl_FragColor = vec4(c * smoothstep(th, th + .7, l), 1.); }', { t: { value: null }, px: { value: new THREE.Vector2(1 / W, 1 / H) }, th: { value: .75 } });
const blurM = pm('uniform sampler2D t; uniform vec2 d; void main(){ vec3 c = vec3(0.); float s = 0.; for (int i = -6; i <= 6; i++) { float w = exp(-float(i * i) / 14.); c += texture2D(t, vU + d * float(i)).rgb * w; s += w; } gl_FragColor = vec4(c / s, 1.); }', { t: { value: null }, d: { value: new THREE.Vector2() } });
const postM = pm(`uniform sampler2D t, b, c; uniform float zoom, seed, red; uniform vec2 ctr; ${NOI} void main(){ vec3 q = vec3(0.); vec2 v = vU - ctr; if (zoom < .004) q = texture2D(t, vU).rgb; else { float j = h2(gl_FragCoord.xy + seed) - .5; for (int i = 0; i < 9; i++) q += min(texture2D(t, ctr + v * (1. - zoom * (float(i) + j) / 9.)).rgb, 2.6); q /= 9.; }
  q += texture2D(b, vU).rgb * .5 + texture2D(c, vU).rgb * .55; q = mix(q, q * vec3(1.5,.45,.5), red); q = 1. - exp(-q * 1.28); q = mix(vec3(dot(q, vec3(.3,.59,.11))), q, 1.12); q += (h2(gl_FragCoord.xy * .7 + seed) - .5) * .035; vec2 w = vU - .5; q *= 1. - .55 * dot(w, w); gl_FragColor = vec4(q, 1.); }`, { t: { value: mainRT.texture }, b: { value: bA.texture }, c: { value: cA.texture }, zoom: { value: 0 }, seed: { value: 0 }, red: { value: 0 }, ctr: { value: new THREE.Vector2(.5, .5) } });
const pass = (m, rt) => { qm.material = m; renderer.setRenderTarget(rt); renderer.render(qs, qcam); };
function shoot(o) {
  camera.updateMatrixWorld(); skyM.uniforms.inv.value.copy(new THREE.Matrix4().extractRotation(camera.matrixWorld)).multiply(camera.projectionMatrixInverse);
  U.ref.value = 1; road.visible = false; world.scale.y = -1; pass(skyM, refRT); renderer.clearDepth(); renderer.render(scene, camera);
  U.ref.value = 0; road.visible = true; world.scale.y = 1; road.position.z = camera.position.z - 120; pass(skyM, mainRT); renderer.clearDepth(); renderer.render(scene, camera);
  downM.uniforms.t.value = mainRT.texture; downM.uniforms.px.value.set(1 / W, 1 / H); downM.uniforms.th.value = .75; pass(downM, bA); const bl = (a, b, w, h) => { blurM.uniforms.t.value = a.texture; blurM.uniforms.d.value.set(1 / w, 0); pass(blurM, b); blurM.uniforms.t.value = b.texture; blurM.uniforms.d.value.set(0, 1 / h); pass(blurM, a); };
  bl(bA, bB, 270, 480); downM.uniforms.t.value = bA.texture; downM.uniforms.px.value.set(1 / 360, 1 / 640); downM.uniforms.th.value = -1; pass(downM, cA); bl(cA, cB, 90, 160);
  postM.uniforms.zoom.value = o.zoom || 0; postM.uniforms.red.value = o.red || 0; postM.uniforms.seed.value = o.seed || 0; pass(postM, null);
}
