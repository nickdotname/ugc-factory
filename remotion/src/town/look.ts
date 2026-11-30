// The town's art direction: seeded randomness, the pastel palettes, toon materials (three tones, flat shading) and the
// beat helpers every shot uses. Nothing here reads the clock: a frame is a pure function of (frame, props).
import * as THREE from 'three';
import {spring} from 'remotion';

export const FPS = 30;

/** mulberry32: a small seeded generator, so the same seed draws the same town in every render and still. */
export const rng = (seed: number) => {
  let a = (seed >>> 0) || 1;
  const next = () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return {
    next,
    range: (lo: number, hi: number) => lo + (hi - lo) * next(),
    int: (lo: number, hi: number) => Math.floor(lo + (hi - lo + 1) * next()),
    pick: <T,>(xs: readonly T[]): T => xs[Math.floor(next() * xs.length) % xs.length],
  };
};
export type Rng = ReturnType<typeof rng>;

export type Palette = {
  name: string;
  skyTop: string; skyBottom: string; sun: string; fog: string;
  ground: string; road: string; walk: string; line: string;
  walls: string[]; roofs: string[]; leaves: string[]; trunk: string;
  shirts: string[]; pants: string[]; hair: string[]; skin: string[]; cars: string[];
  ink: string; // outlines
  hemiSky: string; hemiGround: string; sunLight: string;
  accent: string; // the payoff word
};

const COMMON = {
  skin: ['#ffd9bf', '#f2c09b', '#d39a72', '#a7714e', '#7a4f35'],
  hair: ['#4a3426', '#2b211c', '#d9a85b', '#a14f2c', '#6b4a8f'],
  trunk: '#9a6b54',
  line: '#fff3c4',
};

export const PALETTES: Record<string, Palette> = {
  // mint lawns, peach and butter walls, coral roofs: the default sunny town
  peach: {
    ...COMMON, name: 'peach',
    skyTop: '#7cc4f2', skyBottom: '#ffe1c7', sun: '#fff4d6', fog: '#ffe6d2',
    ground: '#9fdc9a', road: '#8d8fa8', walk: '#f4e9dd',
    walls: ['#fff1d6', '#ffd3c4', '#d7ecff', '#e4f5d0', '#fde59a', '#f1dcff'],
    roofs: ['#ff7f6e', '#6c8cff', '#ff9fc0', '#58c0a8', '#9b7bf2'],
    leaves: ['#6fcf7f', '#8adf86', '#4fbf86', '#a5e07a'],
    shirts: ['#ff6f7d', '#5aa8ff', '#ffc94a', '#7bd88f', '#b18cff', '#ff9e5e'],
    pants: ['#3e4a7a', '#6b5aa8', '#4d6b8a', '#5b4636'],
    cars: ['#ff6f7d', '#5aa8ff', '#ffc94a', '#7bd88f', '#ffffff'],
    ink: '#2d2340', hemiSky: '#cfe8ff', hemiGround: '#ffd8b8', sunLight: '#fff1dc', accent: '#ff5fa2',
  },
  // lilac evening light, coral and teal: warmer, more cinematic
  dusk: {
    ...COMMON, name: 'dusk',
    skyTop: '#8f86e8', skyBottom: '#ffb7a8', sun: '#ffd9a8', fog: '#f7b9b6',
    ground: '#8fd1a5', road: '#7d7a9c', walk: '#f1dfe0',
    walls: ['#ffe3d1', '#ffc7c7', '#cfe0ff', '#fff0b8', '#e6d4ff'],
    roofs: ['#ff6b6b', '#4f6ee8', '#2bb3a3', '#ff9f43', '#c06ce8'],
    leaves: ['#5cc28a', '#78d29a', '#3fae8a', '#9ad27a'],
    shirts: ['#ff5f8f', '#4fa3ff', '#ffd25a', '#5fd3a0', '#a98bff'],
    pants: ['#3a3f6e', '#5c4a90', '#2f5370'],
    cars: ['#ff5f8f', '#4fa3ff', '#ffd25a', '#5fd3a0', '#f4f1ff'],
    ink: '#2a1f3d', hemiSky: '#d6c8ff', hemiGround: '#ffc2a8', sunLight: '#ffd7b0', accent: '#ffe14d',
  },
  // candy: pink and sky blue, the most "toy"
  candy: {
    ...COMMON, name: 'candy',
    skyTop: '#6fd0ff', skyBottom: '#ffd6f0', sun: '#ffffff', fog: '#ffe0f2',
    ground: '#b4e88f', road: '#9a96b8', walk: '#fff0f5',
    walls: ['#ffffff', '#ffe0ec', '#dff3ff', '#fff6c9', '#e8ffe0'],
    roofs: ['#ff7aa8', '#47b8ff', '#ffb84d', '#8a7dff', '#3fd1b0'],
    leaves: ['#7ad67a', '#97e37a', '#5cc98e', '#bde66b'],
    shirts: ['#ff7aa8', '#47b8ff', '#ffd84d', '#6be08f', '#a58bff'],
    pants: ['#46508a', '#7a5ab8', '#3a6f99'],
    cars: ['#ff7aa8', '#47b8ff', '#ffd84d', '#6be08f', '#ffffff'],
    ink: '#33264a', hemiSky: '#dff2ff', hemiGround: '#ffd6ea', sunLight: '#fffaf0', accent: '#ff3d8b',
  },
};

export const NIGHT = {
  skyTop: '#141238', skyBottom: '#4a3a86', fog: '#2c2560', hemiSky: '#5a5ab8', hemiGround: '#2a2450', sunLight: '#9fb0ff',
  window: '#ffd37a', lamp: '#ffe6a0',
};

// Three tones of light: the cel look. One gradient texture shared by every material.
let toonRamp: THREE.DataTexture | null = null;
const ramp = () => {
  if (toonRamp) return toonRamp;
  const d = new Uint8Array([120, 120, 120, 255, 200, 200, 200, 255, 255, 255, 255, 255]);
  toonRamp = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat);
  toonRamp.minFilter = THREE.NearestFilter; toonRamp.magFilter = THREE.NearestFilter; toonRamp.needsUpdate = true;
  return toonRamp;
};

const mats = new Map<string, THREE.Material>();
/** A toon material of this colour (cached; emissive for lit windows and lamps). */
export const toon = (color: string, emissive = 0): THREE.Material => {
  const key = `t${color}${emissive}`;
  let m = mats.get(key);
  if (!m) {
    m = new THREE.MeshToonMaterial({color, gradientMap: ramp(), emissive: emissive ? color : '#000000', emissiveIntensity: emissive});
    mats.set(key, m);
  }
  return m;
};
/** The outline: the back faces of a slightly larger copy, in flat ink. */
export const inkMat = (color: string): THREE.Material => {
  const key = `i${color}`;
  let m = mats.get(key);
  if (!m) { m = new THREE.MeshBasicMaterial({color, side: THREE.BackSide}); mats.set(key, m); }
  return m;
};
export const flat = (color: string, opacity = 1): THREE.Material => {
  const key = `f${color}${opacity}`;
  let m = mats.get(key);
  if (!m) { m = new THREE.MeshBasicMaterial({color, transparent: opacity < 1, opacity, depthWrite: opacity >= 1}); mats.set(key, m); }
  return m;
};

let glowTex: THREE.Texture | null = null;
/** A soft round glow (additive sprite): the bloom around lamps, windows and the sun at night. */
export const glowTexture = () => {
  if (glowTex) return glowTex;
  const size = 64; const data = new Uint8Array(size * size * 4);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    const dx = (x + 0.5) / size * 2 - 1, dy = (y + 0.5) / size * 2 - 1;
    const a = Math.max(0, 1 - Math.sqrt(dx * dx + dy * dy)); const v = Math.pow(a, 2.2);
    const i = (y * size + x) * 4; data[i] = 255; data[i + 1] = 255; data[i + 2] = 255; data[i + 3] = Math.round(v * 255);
  }
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.needsUpdate = true;
  glowTex = t; return t;
};

// ---- the beat: everything that moves, moves on these ----

const SPRING = {damping: 11, stiffness: 160, mass: 0.6};
const SNAP = {damping: 14, stiffness: 220, mass: 0.5};

/** 0 before the frame, then a springy rise to 1 (with a little overshoot). */
export const pop = (frame: number, at: number, cfg = SPRING) => (frame < at ? 0 : spring({frame: frame - at, fps: FPS, config: cfg}));
/** 0 before, then a firm rise to 1 (camera moves: purposeful, barely overshooting). */
export const snap = (frame: number, at: number) => pop(frame, at, SNAP);
/** How many of these beats have landed, each one arriving on a spring: 0, 1, 2 ... with soft steps between. */
export const steps = (frame: number, beats: number[], cfg = SPRING) => beats.reduce((s, b) => s + pop(frame, b, cfg), 0);
/** 1 on the hit, decaying (an impulse for shakes and squashes). */
export const hit = (frame: number, at: number, decay = 7) => (frame < at ? 0 : Math.exp(-decay * (frame - at) / FPS));
export const lastHit = (frame: number, beats: number[], decay = 7) => beats.reduce((m, b) => Math.max(m, hit(frame, b, decay)), 0);
export const clamp = (x: number, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, x));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const ease = (t: number) => { t = clamp(t); return t * t * (3 - 2 * t); };
export const easeOut = (t: number) => 1 - Math.pow(1 - clamp(t), 3);
