// The sets of sonic.dancer's `spots`: how geometry is put together. Used twice: by bake.mjs in Node (the set's triangles go to the
// C tracer, which works out the light) and by spots.html in the browser (what moves: people, doors, tubes).
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
export { THREE, mergeGeometries, RoundedBoxGeometry };
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const lin = (h) => { const c = new THREE.Color(h); return [c.r, c.g, c.b]; };            // hex -> linear
export function rng(s) { let a = (s * 2654435761 + 1013904223) >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// surfaces: what the fragment shader draws on them
export const M = { plain: 0, tile: 1, boards: 2, paper: 3, brick: 4, velvet: 5, gold: 6, concrete: 7, carpet: 8, checker: 9, grille: 10, gloss: 11, stripes: 12, kitchen: 13, slab: 14, lamp: 16 };   // lamp + g: gives off group g's light

export class Set3 {
  constructor() { this.P = []; this.N = []; this.C = []; this.K = []; this.R = []; this.lamps = []; this.count = 0; }
  // any geometry, one colour and surface; res = the longest edge the light is worked out on (m)
  add(g, { c = '#ffffff', m = 0, res = .5, pos, rot, scale, mat } = {}) {
    g = g.index ? g.toNonIndexed() : g.clone(); const M4 = mat || new THREE.Matrix4().compose(pos ? V(...pos) : V(0, 0, 0), new THREE.Quaternion().setFromEuler(new THREE.Euler(...(rot || [0, 0, 0]))), scale ? V(...scale) : V(1, 1, 1)); g.applyMatrix4(M4);
    const p = g.attributes.position.array, n = g.attributes.normal.array, col = lin(c); let T = [];
    for (let i = 0; i < p.length; i += 9) T.push([...p.slice(i, i + 9), ...n.slice(i, i + 9)]);
    const r2 = res * res, out = [];
    while (T.length) { const t = T.pop(); let best = -1, bl = r2; for (let e = 0; e < 3; e++) { const a = e * 3, b = (e + 1) % 3 * 3, l = (t[a] - t[b]) ** 2 + (t[a + 1] - t[b + 1]) ** 2 + (t[a + 2] - t[b + 2]) ** 2; if (l > bl * 1.0001) { bl = l; best = e; } }
      if (best < 0) { out.push(t); continue; } const a = best, b = (best + 1) % 3, c_ = (best + 2) % 3, md = [0, 1, 2].map((k) => (t[a * 3 + k] + t[b * 3 + k]) / 2), mn = [0, 1, 2].map((k) => (t[9 + a * 3 + k] + t[9 + b * 3 + k]) / 2); const l = Math.hypot(...mn) || 1; const v = (i) => [t.slice(i * 3, i * 3 + 3), t.slice(9 + i * 3, 12 + i * 3)]; const mk = (x, y, z) => [...x[0], ...y[0], ...z[0], ...x[1], ...y[1], ...z[1]]; const mm = [md, mn.map((q) => q / l)];
      T.push(mk(v(a), mm, v(c_)), mk(mm, v(b), v(c_))); }
    for (const t of out) for (let i = 0; i < 3; i++) { this.P.push(t[i * 3], t[i * 3 + 1], t[i * 3 + 2]); this.N.push(t[9 + i * 3], t[10 + i * 3], t[11 + i * 3]); this.C.push(...col); this.K.push(m); this.count++; }
    return this; }
  box(x0, y0, z0, x1, y1, z1, o = {}) { const w = x1 - x0, h = y1 - y0, d = z1 - z0; const g = o.round ? new RoundedBoxGeometry(w, h, d, 2, Math.min(o.round, w / 2.01, h / 2.01, d / 2.01)) : new THREE.BoxGeometry(w, h, d); g.translate((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2); return this.add(g, o); }
  // one flat rectangle: corner, two edges (normal = u x v)
  quad(o, u, v, opt) { const a = V(...o), U = V(...u), W = V(...v), n = U.clone().cross(W).normalize(); const p = [a, a.clone().add(U), a.clone().add(U).add(W), a, a.clone().add(U).add(W), a.clone().add(W)]; const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p.flatMap((q) => [q.x, q.y, q.z]), 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(Array(6).fill([n.x, n.y, n.z]).flat(), 3)); return this.add(g, opt); }
  cyl(x, y0, z, r, h, o = {}) { const g = new THREE.CylinderGeometry(o.r2 ?? r, r, h, o.seg || 16, 1, !!o.open); g.translate(0, h / 2, 0); return this.add(g, { pos: [x, y0, z], ...o }); }
  ball(x, y, z, r, o = {}) { return this.add(new THREE.SphereGeometry(r, o.seg || 14, o.seg2 || 10), { pos: [x, y, z], ...o }); }
  tube(pts, r, o = {}) { return this.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map((p) => V(...p)), !!o.closed, 'catmullrom', o.tension ?? .5), o.n || pts.length * 6, r, o.seg || 8, !!o.closed), o); }
  lathe(pts, o = {}) { return this.add(new THREE.LatheGeometry(pts.map((p) => new THREE.Vector2(p[0], p[1])), o.seg || 24), o); }
  // a shape in x/y pushed along z
  slab(shape, depth, o = {}) { return this.add(new THREE.ExtrudeGeometry(shape, { depth, steps: o.steps || 1, bevelEnabled: !!o.bevel, bevelSize: o.bevel || 0, bevelThickness: o.bevel || 0, bevelSegments: 2, curveSegments: o.curve || 16 }), o); }
  // what gives off light (group, linear colour x power); drawn separately with M.lamp + g
  rect(g, c, u, v, rgb, two = false) { this.lamps.push([g, two ? 1 : 0, ...c, ...u, ...v, ...rgb]); return this; }
  bulb(g, c, r, rgb) { this.lamps.push([g, 2, ...c, r, 0, 0, 0, 0, 0, ...rgb]); return this; }
  // vertices shared again where place, normal, colour and surface agree
  weld() { const q = new Map(), I = new Int32Array(this.count), P = [], N = [], C = [], K = []; const r = (x) => Math.round(x * 2000), rn = (x) => Math.round(x * 60);
    for (let i = 0; i < this.count; i++) { const j = i * 3; const k = r(this.P[j]) + ',' + r(this.P[j + 1]) + ',' + r(this.P[j + 2]) + ',' + rn(this.N[j]) + ',' + rn(this.N[j + 1]) + ',' + rn(this.N[j + 2]) + ',' + this.K[i] + ',' + rn(this.C[j]) + ',' + rn(this.C[j + 1]) + ',' + rn(this.C[j + 2]); let v = q.get(k); if (v === undefined) { v = P.length / 3; q.set(k, v); P.push(this.P[j], this.P[j + 1], this.P[j + 2]); N.push(this.N[j], this.N[j + 1], this.N[j + 2]); C.push(this.C[j], this.C[j + 1], this.C[j + 2]); K.push(this.K[i]); } I[i] = v; }
    return { I, P: new Float32Array(P), N: new Float32Array(N), C: new Float32Array(C), K: new Float32Array(K) }; }
}
