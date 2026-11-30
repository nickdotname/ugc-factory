// One shot of a story: where it stands, what the hero does, and the camera. Every move is keyed to the song's beats
// inside the shot (steps() counts them in on springs), so the push-ins, crane moves, squashes and pops land on the beat.
import React, {useMemo} from 'react';
import * as THREE from 'three';
import {useThree} from '@react-three/fiber';
import {clamp, ease, easeOut, FPS, lastHit, lerp, NIGHT, Palette, pop, rng, steps} from './look';
import {Car, Ctx, Glow, House, HouseSpec, Look, Person, Solid} from './parts';
import {Room, Street, Town, useStreet, useTown} from './sets';

export type Shot = {
  start: number; end: number; kind: string; effect: string[]; place: string | null; setting: string;
  index: number; role: 'setup' | 'escalate' | 'payoff';
};

type V3 = [number, number, number];
type Rig = {pos: V3; look: V3; fov: number; roll?: number};

const Cam: React.FC<Rig> = ({pos, look, fov, roll = 0}) => {
  const camera = useThree((s) => s.camera) as THREE.PerspectiveCamera;
  const size = useThree((s) => s.size);
  camera.position.set(...pos); camera.up.set(0, 1, 0); camera.lookAt(...look);
  if (roll) camera.rotateZ(roll);
  // the point looked at sits 12 % above the middle of the frame: faces and action above, the caption below them
  if (camera.fov !== fov || camera.near !== 0.3 || !camera.view || camera.view.fullWidth !== size.width) {
    camera.fov = fov; camera.near = 0.3; camera.far = 400;
    camera.setViewOffset(size.width, size.height, 0, 0.12 * size.height, size.width, size.height); camera.updateProjectionMatrix();
  }
  return null;
};

/** Light: a hemisphere fill in the palette's colours and a warm sun with soft shadows around the action. */
const Lights: React.FC<{p: Palette; night: boolean; at: V3; span: number; shadows: boolean}> = ({p, night, at, span, shadows}) => {
  const target = useMemo(() => new THREE.Object3D(), []);
  target.position.set(...at);
  return (
    <>
      <hemisphereLight args={[night ? NIGHT.hemiSky : p.hemiSky, night ? NIGHT.hemiGround : p.hemiGround, night ? 0.6 : 1.55]} />
      <ambientLight intensity={night ? 0.1 : 0.35} />
      <primitive object={target} />
      <directionalLight
        position={[at[0] + span * 0.55, at[1] + span * 1.1, at[2] + span * 0.75]} target={target}
        intensity={night ? 0.4 : 1.9} color={night ? NIGHT.sunLight : p.sunLight}
        castShadow={shadows} shadow-mapSize-width={1024} shadow-mapSize-height={1024} shadow-bias={-0.0006} shadow-normalBias={0.02}
        shadow-camera-left={-span} shadow-camera-right={span} shadow-camera-top={span} shadow-camera-bottom={-span}
        shadow-camera-near={0.5} shadow-camera-far={span * 4}
      />
    </>
  );
};

/** Things flung out of a blast: bits of roof and wall on ballistic arcs, and a ring of air. */
const Blast: React.FC<{at: number; lf: number; origin: V3; p: Palette; seed: number; scale: number}> = ({at, lf, origin, p, seed, scale}) => {
  const bits = useMemo(() => {
    const r = rng(seed * 101 + 9);
    return Array.from({length: 26}, () => {
      const a = r.range(0, Math.PI * 2), up = r.range(6, 13), out = r.range(4, 11);
      return {v: [Math.cos(a) * out, up, Math.sin(a) * out] as V3, c: r.pick([...p.roofs, ...p.walls]), s: r.range(0.25, 0.7), spin: r.range(-8, 8)};
    });
  }, [seed, p]);
  if (lf < at) return null;
  const t = (lf - at) / FPS; const ring = easeOut(t / 0.6);
  return (
    <group position={origin} scale={scale}>
      {bits.map((b, i) => {
        const y = b.v[1] * t - 9.8 * t * t;
        if (y < -1) return null;
        return <Solid key={i} shape="box" size={[b.s, b.s, b.s]} color={b.c} position={[b.v[0] * t, 1 + y, b.v[2] * t]} rotation={[b.spin * t, b.spin * t * 0.7, 0]} />;
      })}
      {t < 0.7 ? (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.3, 0]} scale={[1 + ring * 14, 1 + ring * 14, 1]}>
          <ringGeometry args={[0.85, 1, 48]} />
          <meshBasicMaterial color="#ffffff" transparent opacity={0.85 * (1 - t / 0.7)} side={THREE.DoubleSide} depthWrite={false} />
        </mesh>
      ) : null}
      {t < 0.35 ? <Glow position={[0, 1.5, 0]} size={10 * easeOut(t / 0.35)} color="#fff6d0" opacity={1 - t / 0.35} /> : null}
    </group>
  );
};

/** Copies of the hero popping in, a few per beat, wherever there is room in this place. */
const Copies: React.FC<{lf: number; beats: number[]; hero: Look; seed: number; area: [number, number, number, number]; per: number; scale?: number; walk?: boolean}> = ({lf, beats, hero, seed, area, per, scale = 1, walk}) => {
  const spots = useMemo(() => {
    const r = rng(seed * 53 + 1); const [x0, x1, z0, z1] = area;
    return Array.from({length: Math.max(1, beats.length) * per}, () => ({x: r.range(x0, x1), z: r.range(z0, z1), rot: r.range(-0.6, 0.6), ph: r.range(0, 6)}));
  }, [seed, beats.length, per, area[0], area[1], area[2], area[3]]);
  return (
    <>
      {spots.map((s, i) => {
        const at = beats[Math.floor(i / per)] + (i % per) * 2;
        const k = pop(lf, at);
        if (k <= 0.001) return null;
        const ph = lf / FPS * 2 * Math.PI * 1.6 + s.ph;
        return <Person key={i} look={hero} position={[s.x, 0, s.z]} rotation={[0, s.rot, 0]} scale={scale * k}
          pose={{walk: walk ? ph : 0, stride: walk ? 1 : 0, squash: lastHit(lf, beats, 9), arms: walk ? 0 : 0.3 + 0.3 * Math.sin(ph)}} />;
      })}
    </>
  );
};

/** Everyone else on the street: they amble both ways along the pavements. */
const Crowd: React.FC<{lf: number; p: Palette; seed: number; count: number; hideFrom?: number; float?: number; pavement?: boolean}> = ({lf, p, seed, count, hideFrom = 1e9, float = 0, pavement}) => {
  const ppl = useMemo(() => {
    const r = rng(seed * 7 + 5);
    return Array.from({length: count}, () => {
      const dir = r.next() < 0.5 ? 1 : -1;
      return {x: r.pick(pavement ? [-4.4, -3.6, 3.6, 4.4] : [-4.4, -3.6, 3.6, 4.4, -1.6, 1.6]) + r.range(-0.3, 0.3), z: r.range(-26, 6), dir, sp: r.range(0.9, 1.5), ph: r.range(0, 6),
        look: {skin: r.pick(p.skin), shirt: r.pick(p.shirts), pants: r.pick(p.pants), hair: r.pick(p.hair), style: r.int(0, 2)} as Look};
    });
  }, [seed, count, p, pavement]);
  const t = lf / FPS;
  return (
    <>
      {ppl.map((q, i) => i >= hideFrom ? null : (
        <Person key={i} look={q.look} position={[q.x, float * (0.6 + (i % 5) * 0.5) + (float ? Math.sin(t * 2 + i) * 0.2 : 0), q.z + q.dir * q.sp * t]} rotation={[0, q.dir > 0 ? 0 : Math.PI, 0]}
          pose={{walk: t * 2 * Math.PI * 1.5 * q.sp + q.ph, stride: float ? 0 : 1, arms: float ? 0.8 : 0}} />
      ))}
    </>
  );
};

/** Lines of air rushing past: speed you can see. */
const SpeedLines: React.FC<{lf: number; z: number; amount: number; seed: number; x0?: number; x1?: number}> = ({lf, z, amount, seed, x0 = -3, x1 = 3}) => {
  const ls = useMemo(() => { const r = rng(seed * 3 + 2); return Array.from({length: 24}, () => ({x: r.range(x0, x1), y: r.range(0.2, 1.8), o: r.range(0, 30)})); }, [seed, x0, x1]);
  if (amount <= 0.02) return null;
  return (
    <>
      {ls.map((l, i) => (
        <mesh key={i} position={[l.x, l.y, z - 12 + ((l.o + lf * (1.2 + amount)) % 30)]}>
          <boxGeometry args={[0.04, 0.04, 2.5 * amount]} />
          <meshBasicMaterial color="#ffffff" transparent opacity={0.7} />
        </mesh>
      ))}
    </>
  );
};

const storyAngle = (seed: number) => rng(seed * 3 + 11).next();

export type ShotEnv = {p: Palette; seed: number; hero: Look; beats: number[]; downbeats: number[]; kick: number; shadows: boolean; storyRoll: number};

export const ShotScene: React.FC<{shot: Shot; frame: number; env: ShotEnv}> = ({shot, frame, env}) => {
  const {p, seed, kick, shadows} = env;
  const lf = frame - shot.start; const dur = Math.max(1, shot.end - shot.start); const u = lf / dur; const t = lf / FPS;
  const fx = new Set(shot.effect);
  const night = fx.has('night');
  const power = shot.role === 'payoff' ? 1.3 : shot.role === 'escalate' ? 1.12 : 1;
  // the beats of this shot, counted from its first frame; the cut itself is the first one
  const bts = env.beats.filter((b) => b > shot.start + 2 && b < shot.end).map((b) => b - shot.start);
  const B = Math.max(1, bts.length);
  const k = steps(lf, bts); const prog = clamp(k / B);
  const thump = lastHit(lf, bts, 9);       // 1 on each beat, decaying: squashes, mouths, wobbles
  const settle = 1 - pop(lf, 0);           // 1 at the cut, springing to 0: every shot lands with a little camera move
  const hero: Look = fx.has('old') ? {...env.hero, old: true} : env.hero;
  const sGrow = fx.has('grow') ? Math.min(9, Math.pow(1 + 0.42 * power, k)) : fx.has('shrink') ? Math.max(0.14, Math.pow(0.7, k * power)) : 1;
  const lift = fx.has('float') ? k * 0.9 * power + Math.sin(t * 2.4) * 0.2 : 0;
  const shake = fx.has('shake') ? thump * power : 0;
  // a blast goes off a third of the way in; in the story's payoff it goes off again on every later downbeat
  const first = fx.has('blast') ? (bts[Math.min(bts.length - 1, Math.floor(B / 3))] ?? 6) : 1e9;
  const dbs = env.downbeats.filter((b) => b > shot.start + 2 && b < shot.end).map((b) => b - shot.start);
  const blasts = fx.has('blast') ? [first, ...(shot.role === 'payoff' ? dbs.filter((d) => d > first + 20).slice(0, 4) : [])] : [];
  const blastAt = blasts.filter((b) => b <= lf).pop() ?? first;
  const blasted = lf >= blastAt;
  const sh: V3 = [Math.sin(lf * 1.9) * 0.45 * shake, Math.cos(lf * 2.6) * 0.3 * shake, 0];
  const roll = Math.sin(lf * 1.3) * 0.06 * shake + env.storyRoll * settle;
  const blink = (lf + seed) % 83 < 4;
  const fovKick = -2.2 * kick;
  const many = fx.has('many');
  const spin = fx.has('spin');
  const flung = (i: number, base = 0) => (blasted ? Math.max(0, (lf - blastAt) / FPS) : 0) * (0 + base + (i % 3) * 0.5);

  const street = useStreet(seed, p); const town = useTown(seed, p);

  let rig: Rig; let scene: React.ReactNode; let focus: V3 = [0, 0, 0]; let span = 18;
  const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];

  switch (shot.kind) {
    case 'walk': {
      const z = -2 + 1.3 * t; const s = sGrow;
      const dist = lerp(8.4, 6.6, prog) * Math.sqrt(s) + (shot.index ? 2.5 * settle : 0);   // the cover (frame 0) is already close
      const camY = lerp(3.6, 1.9, ease(prog)) * Math.sqrt(s) + lift;
      rig = {pos: add([0.9 - 0.6 * u, camY, z + dist], sh), look: [0, (1.6 * s) + lift, z - 0.5], fov: 42 + fovKick, roll};
      focus = [0, 0, z]; span = 14;
      scene = (
        <>
          <Street p={p} L={street} />
          <Person look={hero} position={[0, lift, z]} scale={s} pose={{walk: t * 2 * Math.PI * 1.7, stride: lift ? 0.2 : 1, squash: thump, blink, arms: lift ? 0.7 : 0}} />
          <Crowd lf={lf} p={p} seed={seed + 1} count={6} pavement />
          {many ? <Copies lf={lf} beats={bts} hero={hero} seed={seed + 3} area={[-4.5, 4.5, z - 14, z - 3]} per={3} walk /> : null}
          {fx.has('blast') ? <Blast key={blastAt} at={blastAt} lf={lf} origin={[0, 0, z]} p={p} seed={seed + blastAt} scale={1} /> : null}
        </>
      );
      break;
    }
    case 'run': {
      const speed = 4.2 + 1.2 * k; const z = -(4.2 * t + 0.6 * k * t); const s = sGrow;
      rig = {pos: add([1.4, 2.7 + lift * 0.6, z + 6.5 - 1.6 * prog + 2.5 * settle], sh), look: [0, 1.1 * s + lift, z - 3], fov: 46 + fovKick + 3 * prog, roll: roll - 0.04};
      focus = [0, 0, z]; span = 14;
      scene = (
        <>
          <Street p={p} L={street} follow={z} />
          <Person look={hero} position={[0, lift, z]} rotation={[0, Math.PI, 0]} scale={s} pose={{walk: t * 2 * Math.PI * (1.4 + speed * 0.12), stride: 1.6, lean: 0.25, squash: thump * 0.6}} />
          <SpeedLines lf={lf} z={z} amount={0.4 + 0.3 * k} seed={seed} />
          <Crowd lf={lf} p={p} seed={seed + 2} count={5} pavement />
        </>
      );
      break;
    }
    case 'face': {
      const s = sGrow; const head = 1.62 * s + lift;
      const dist = lerp(4.2, 2.9, prog) * Math.max(0.55, Math.pow(s, 0.92)) + 1.6 * settle;
      rig = {pos: add([0.35, head + 0.1 * s, dist], sh), look: [0, head - 0.1 * s, 0], fov: 36 + fovKick, roll};
      focus = [0, 0, 0]; span = 10;
      scene = (
        <>
          <Street p={p} L={street} />
          <Person look={hero} position={[0, lift, 0]} scale={s}
            pose={{squash: thump * 0.8, mouth: Math.max(fx.has('shake') ? thump : 0, lastHit(lf, bts, 12) * 0.7), blink, arms: lift ? 0.8 : fx.has('shake') ? 0.5 * thump : 0, look: Math.sin(t * 1.4) * 0.12}} />
          {fx.has('blast') ? <Blast key={blastAt} at={blastAt} lf={lf} origin={[0, 0, -2]} p={p} seed={seed + blastAt} scale={0.6} /> : null}
        </>
      );
      break;
    }
    case 'house': {
      const s = sGrow; const wob = shake * 0.08;
      const z = lerp(17, 10.5, prog) + 3 * settle; const y = lerp(4.2, 2.6, prog);
      focus = [6, 0, 0]; span = 16;
      scene = (
        <>
          <Street p={p} L={{...street, houses: street.houses.filter((h) => Math.abs(h.z) > 6 || h.x < 0), cars: []}} roofLift={(i) => flung(i, 3) * 3} />
          <group position={[9.2, 0, -1]} rotation={[0, -Math.PI / 2, 0]} scale={[1 + wob * Math.sin(lf), 1 - wob, 1 + wob]}>
            <HouseHero p={p} seed={seed} roofLift={blasted ? flung(0, 4) * 4 : 0} />
          </group>
          <Person look={hero} position={[3.3, lift, 0.9]} rotation={[0, -0.9, 0]} scale={s} pose={{squash: thump, blink, arms: lift ? 0.8 : 0.15 * thump, mouth: shake ? thump : 0}} />
          {many ? <Copies lf={lf} beats={bts} hero={hero} seed={seed + 4} area={[-3, 3.5, -6, 4]} per={4} /> : null}
          {fx.has('blast') ? <Blast key={blastAt} at={blastAt} lf={lf} origin={[9.2, 0, -1]} p={p} seed={seed + blastAt} scale={1.2} /> : null}
        </>
      );
      // look across the street at the hero house
      rig = {pos: add([-3.2 + 0.8 * u - 1.6 * (s - 1), y + 1.2 * (s - 1), z * 0.55 + 1.4 * (s - 1)], sh), look: [5, 2.4 + 0.9 * (s - 1), -0.5], fov: 46 + fovKick, roll};
      break;
    }
    case 'town': {
      const big = fx.has('grow');
      const s = big ? 2.0 * Math.min(5, sGrow) : fx.has('shrink') ? Math.max(0.3, 1.6 * sGrow) : 1.6;
      // a crane: in close over the hero's crossing, rising and pulling out a step on every beat
      const r = big ? lerp(30, 44, prog) + 10 * settle + s * 2.6 : lerp(12, 28, prog) + 6 * settle;
      const h = big ? lerp(17, 30, ease(prog)) + 6 * settle + s * 1.4 : lerp(5.5, 19, ease(prog)) + 4 * settle;
      const a0 = big ? 0.7 : (storyAngle(seed) - 0.5) * 0.1;
      const a = spin ? a0 + Math.PI * 1.25 * ease(u) : a0 + 0.3 * u;
      const fl = fx.has('float') ? k * power : 0;
      rig = {pos: add([Math.sin(a) * r, h + fl * 0.8, Math.cos(a) * r], sh), look: [0, 1 + s * 0.9 + fl * 1.2, 0], fov: 40 + fovKick, roll};
      focus = [0, 0, 0]; span = big ? 46 : 30;
      // the blast's wave reaches each house a moment later; its roof pops off, turns once in the air and lands again
      const roof = (i: number) => {
        if (!blasted) return [0, 0];
        const hh = town.houses[i]; const d = Math.hypot(hh.x, hh.z);
        const nearCam = Math.hypot(hh.x - rig.pos[0], hh.z - rig.pos[2]) < 14 ? 0.35 : 1;   // nothing flies into the lens
        const v = 7 * power * clamp(1.15 - d / 36) * nearCam;
        const tt = (lf - blastAt) / FPS - d / 45; const T = (2 * v) / 9.8;
        if (tt <= 0 || tt >= T) return [0, 0];
        return [v * tt - 4.9 * tt * tt, ((i % 2) * 2 - 1) * 2 * Math.PI * (tt / T)];
      };
      scene = (
        <>
          <Town p={p} L={town} carsAt={t} roofLift={(i) => roof(i)[0]} roofSpin={(i) => roof(i)[1]} lift={(i) => (fl ? fl * (0.9 + (i % 4) * 0.7) + Math.sin(t * 2 + i) * 0.25 * Math.min(1, fl) : 0)} />
          <Person look={hero} position={[0, fl * 2.5, 0]} scale={s} pose={{squash: thump, arms: fl ? 1 : many ? 0.5 : 0.25 * thump, mouth: thump * 0.6, blink}} />
          {many ? <Copies lf={lf} beats={bts} hero={hero} seed={seed + 5} area={[-24, 24, -24, 24]} per={10} scale={1.6} /> : null}
          {fx.has('blast') ? <Blast key={blastAt} at={blastAt} lf={lf} origin={[0, 0, 0]} p={p} seed={seed + blastAt} scale={big ? 2.4 : 0.9} /> : null}
        </>
      );
      break;
    }
    case 'crowd': {
      const s = sGrow; const y = lerp(2.0, 9.5, ease(prog)) + 2 * settle; const z = lerp(8, 13, prog);
      rig = {pos: add([1.2, y + lift * 0.5, z], sh), look: [0, 1.0 + lift * 0.8, -3], fov: 44 + fovKick, roll};
      focus = [0, 0, -3]; span = 16;
      const fl = fx.has('float') ? k * 0.9 : 0;
      const hide = many ? Math.max(0, 22 - Math.round(k * 6)) : 1e9;
      scene = (
        <>
          <Street p={p} L={street} />
          <Crowd lf={lf} p={p} seed={seed + 8} count={22} hideFrom={hide} float={fl} />
          <Person look={hero} position={[0, lift, 0]} scale={s} pose={{walk: fl ? 0 : t * 2 * Math.PI * 1.4, stride: fl ? 0 : 0.8, squash: thump, blink, arms: fl || shake ? 0.6 + 0.4 * thump : 0}} />
          {many ? <Copies lf={lf} beats={bts} hero={hero} seed={seed + 9} area={[-4.8, 4.8, -20, 4]} per={6} walk /> : null}
        </>
      );
      break;
    }
    case 'car': {
      const speed = 9 + 5 * k * power; const z = -(9 * t + 2.5 * k * t);
      const dist = lerp(9, 5.5, prog) + 3 * settle;
      rig = {pos: add([2.6, 1.6, z - dist], sh), look: [-1.1, 0.9, z - 0.3], fov: 44 + fovKick + 2 * prog, roll};
      focus = [0, 0, z]; span = 14;
      scene = (
        <>
          <Street p={p} L={street} hideCars follow={z} />
          <Car color={p.accent} position={[-1.4, 0, z]} rotation={[0, Math.PI, 0]} wheel={-t * speed * 3} bounce={0.12 * thump + 0.05 * shake * Math.sin(lf * 3)} />
          {/* the driver, head and arms out of the sunroof */}
          <Person look={hero} position={[-1.4, 0.75 + 0.12 * thump, z + 0.15]} rotation={[0, Math.PI, 0]} scale={0.62}
            pose={{squash: thump, arms: 0.55 + 0.45 * thump, mouth: 0.3 + 0.7 * thump, blink, lean: -0.1}} />
          <SpeedLines lf={lf} z={z} amount={0.3 + 0.35 * k} seed={seed} x0={-3.2} x1={0.6} />
          {fx.has('blast') ? <Blast key={blastAt} at={blastAt} lf={lf} origin={[-1.4, 0, z]} p={p} seed={seed + blastAt} scale={1} /> : null}
        </>
      );
      break;
    }
    case 'room':
    default: {
      const s = sGrow; const place = shot.place || 'bedroom';
      const z = lerp(9.5, 6.8, prog) + 2 * settle; const x = lerp(-1.4, 1.0, ease(u));
      rig = {pos: add([x, 2.2 + 0.5 * (s - 1), z + 1.2 * (s - 1)], sh), look: [0.2, 1.5 + 0.6 * (s - 1) + lift * 0.6, -0.8], fov: 44 + fovKick, roll};
      focus = [0, 0, 0]; span = 10;
      scene = (
        <>
          <Room p={p} place={place} night={night} />
          <Person look={hero} position={[0.6, lift, 0.6]} rotation={[0, -0.2, 0]} scale={s}
            pose={{squash: thump, blink, mouth: shake ? thump : lastHit(lf, bts, 12) * 0.4, arms: lift ? 0.8 : shake ? 0.6 * thump : 0, look: Math.sin(t * 1.1) * 0.2}} />
          {many ? <Copies lf={lf} beats={bts} hero={hero} seed={seed + 10} area={[-4, 4.5, -2, 2.5]} per={4} scale={0.45} /> : null}
          {fx.has('blast') ? <Blast key={blastAt} at={blastAt} lf={lf} origin={[0.6, 0, 0.6]} p={p} seed={seed + blastAt} scale={0.5} /> : null}
        </>
      );
    }
  }
  const fog = night ? NIGHT.fog : p.fog;
  const far = shot.kind === 'town' ? 140 : shot.kind === 'room' ? 60 : 70;
  return (
    <Ctx.Provider value={{ink: p.ink, outline: true, night}}>
      <fog attach="fog" args={[fog, far * 0.45, far * 1.5]} />
      <Cam {...rig} />
      <Lights p={p} night={night} at={focus} span={span} shadows={shadows} />
      {night ? <pointLight position={[focus[0] + 1.5, 5, focus[2] + 4]} color="#ffd9a0" intensity={90} distance={26} decay={1.6} /> : null}
      {scene}
    </Ctx.Provider>
  );
};

/** The house a "house" shot is about: bigger than its neighbours, with a fence and a path. */
const HouseHero: React.FC<{p: Palette; seed: number; roofLift: number}> = ({p, seed, roofLift}) => {
  const spec = useMemo(() => {
    const r = rng(seed * 13 + 2);
    return {w: 5.2, d: 4.4, h: 4.4, wall: r.pick(p.walls), roof: r.pick(p.roofs), floors: 2, chimney: true};
  }, [seed, p]);
  return (
    <group>
      <HouseInner spec={spec} roofLift={roofLift} />
      {Array.from({length: 9}, (_, i) => i === 4 ? null : (
        <Solid key={i} shape="box" size={[0.16, 0.8, 0.16]} color="#ffffff" position={[-3.2 + i * 0.8, 0.4, 3.9]} t={0.03} />
      ))}
      <Solid shape="box" size={[6.6, 0.12, 0.1]} color="#ffffff" position={[0, 0.6, 3.9]} t={0.03} />
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 3.2]}><planeGeometry args={[1.1, 2.4]} /><meshToonMaterial color="#efe4d6" /></mesh>
    </group>
  );
};
const HouseInner: React.FC<{spec: HouseSpec; roofLift: number}> = ({spec, roofLift}) => <House spec={spec} roofLift={roofLift} roofSpin={roofLift * 0.05} />;

export const skyOf = (p: Palette, night: boolean) => (night ? [NIGHT.skyTop, NIGHT.skyBottom] : [p.skyTop, p.skyBottom]);
