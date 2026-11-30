// The town's pieces, all procedural geometry with an ink outline (inverted hull): people, houses, trees, cars,
// lamps, clouds and furniture. Sizes are in metres-ish; a person is ~2.1 tall with a big chibi head.
import React from 'react';
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import {glowTexture, inkMat, toon, flat, Palette} from './look';

type V3 = [number, number, number];
const geoms = new Map<string, THREE.BufferGeometry>();
const geo = (key: string, make: () => THREE.BufferGeometry) => {
  let g = geoms.get(key);
  if (!g) { g = make(); geoms.set(key, g); }
  return g;
};

export const Ctx = React.createContext<{ink: string; outline: boolean; night: boolean}>({ink: '#2d2340', outline: true, night: false});

type SolidProps = {
  shape: 'box' | 'rbox' | 'ico' | 'cyl' | 'cone' | 'prism' | 'sphere';
  size: V3; // box: w h d; ico/sphere: r; cyl/cone: rTop rBottom h; prism: w h d
  color: string; position?: V3; rotation?: V3; scale?: V3 | number; t?: number; emissive?: number; noInk?: boolean;
};

const make = (shape: SolidProps['shape'], s: V3, grow: number) => {
  const [a, b, c] = s; const k = `${shape}:${a.toFixed(3)},${b.toFixed(3)},${c.toFixed(3)}:${grow.toFixed(3)}`;
  return geo(k, () => {
    switch (shape) {
      case 'box': return new THREE.BoxGeometry(a + 2 * grow, b + 2 * grow, c + 2 * grow);
      case 'rbox': return new RoundedBoxGeometry(a + 2 * grow, b + 2 * grow, c + 2 * grow, 2, Math.min(a, b, c) * 0.22 + grow);
      case 'ico': return new THREE.IcosahedronGeometry(a + grow, 0);
      case 'sphere': return new THREE.IcosahedronGeometry(a + grow, 2);
      case 'cyl': return new THREE.CylinderGeometry(a + grow, b + grow, c + 2 * grow, 10);
      case 'cone': return new THREE.ConeGeometry(a + grow, c + 2 * grow, 6);
      case 'prism': { // a roof: a triangular prism, ridge along x
        const g = new THREE.CylinderGeometry(1, 1, 1, 3); g.rotateZ(Math.PI / 2); g.rotateX(Math.PI / 6 + Math.PI);
        // a unit triangle's height is 1.5 of its radius: scale so the base is c deep and b high
        g.scale(a + 2 * grow, (b + grow) / 1.5, (c + 2 * grow) / Math.sqrt(3)); g.translate(0, (b + grow) / 6, 0);
        return g;
      }
    }
  });
};

/** One piece with its outline. */
export const Solid: React.FC<SolidProps> = ({shape, size, color, position, rotation, scale, t = 0.04, emissive = 0, noInk}) => {
  const {ink, outline} = React.useContext(Ctx);
  const sc = typeof scale === 'number' ? ([scale, scale, scale] as V3) : scale;
  return (
    <group position={position} rotation={rotation} scale={sc}>
      <mesh geometry={make(shape, size, 0)} material={toon(color, emissive)} castShadow receiveShadow />
      {outline && !noInk && t > 0 ? <mesh geometry={make(shape, size, t)} material={inkMat(ink)} /> : null}
    </group>
  );
};

/** A soft additive glow: our bloom. */
export const Glow: React.FC<{position: V3; size: number; color: string; opacity?: number}> = ({position, size, color, opacity = 0.8}) => (
  <sprite position={position} scale={[size, size, size]}>
    <spriteMaterial map={glowTexture()} color={color} transparent opacity={opacity} blending={THREE.AdditiveBlending} depthWrite={false} />
  </sprite>
);

// ---------------------------------------------------------------- people

export type Look = {skin: string; shirt: string; pants: string; hair: string; style: number; old?: boolean};
export const lookOf = (p: Palette, r: {pick: <T,>(xs: readonly T[]) => T; next: () => number}): Look => ({
  skin: r.pick(p.skin), shirt: r.pick(p.shirts), pants: r.pick(p.pants), hair: r.pick(p.hair), style: Math.floor(r.next() * 3),
});

export type Pose = {
  walk?: number;   // walk cycle phase in radians (0 = standing)
  stride?: number; // 0 stand .. 1 walk .. 1.6 run
  squash?: number; // 0..1, the springy beat squash
  mouth?: number;  // 0 closed .. 1 wide open
  blink?: boolean;
  arms?: number;   // 0 down .. 1 up (cheering, panicking)
  lean?: number;   // forward lean in radians
  look?: number;   // head turn in radians
};

/** A chibi person: big rounded head, dot eyes with a highlight, blush, stubby limbs. Feet at the origin, facing +z. */
export const Person: React.FC<{look: Look; pose?: Pose; position?: V3; rotation?: V3; scale?: number}> = ({look, pose = {}, position, rotation, scale = 1}) => {
  const {walk = 0, stride = 0, squash = 0, mouth = 0, blink = false, arms = 0, lean = 0, look: turn = 0} = pose;
  const swing = Math.sin(walk) * 0.7 * stride; const bob = Math.abs(Math.sin(walk)) * 0.09 * stride;
  const sy = 1 - 0.12 * squash, sxz = 1 + 0.08 * squash;
  const hair = look.old ? '#e8e6ef' : look.hair;
  const armUp = arms * 2.6;
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <group scale={[sxz, sy, sxz]} position={[0, bob, 0]} rotation={[lean + (look.old ? 0.25 : 0), 0, 0]}>
        {/* legs */}
        {[-1, 1].map((s) => (
          <group key={s} position={[s * 0.17, 0.5, 0]} rotation={[s * swing, 0, 0]}>
            <Solid shape="rbox" size={[0.24, 0.5, 0.26]} color={look.pants} position={[0, -0.22, 0]} />
            <Solid shape="rbox" size={[0.28, 0.14, 0.36]} color="#fdfbff" position={[0, -0.47, 0.04]} />
          </group>
        ))}
        {/* body */}
        <Solid shape="rbox" size={[0.72, 0.62, 0.5]} color={look.shirt} position={[0, 0.82, 0]} />
        {/* arms */}
        {[-1, 1].map((s) => (
          <group key={s} position={[s * 0.43, 1.06, 0]} rotation={[-s * swing * 0.9, 0, s * (0.12 + armUp)]}>
            <Solid shape="rbox" size={[0.2, 0.46, 0.22]} color={look.shirt} position={[0, -0.2, 0]} />
            <Solid shape="sphere" size={[0.12, 0, 0]} color={look.skin} position={[0, -0.47, 0]} />
          </group>
        ))}
        {/* head */}
        <group position={[0, 1.13, 0]} rotation={[0, turn, 0]}>
          <Solid shape="rbox" size={[0.98, 0.86, 0.86]} color={look.skin} position={[0, 0.43, 0]} t={0.045} />
          {/* hair: a cap, and a fringe in one of three cuts */}
          <Solid shape="rbox" size={[1.04, 0.36, 0.92]} color={hair} position={[0, 0.8, -0.03]} t={0.045} />
          {look.style === 0 ? <Solid shape="rbox" size={[1.02, 0.2, 0.3]} color={hair} position={[0, 0.66, 0.33]} noInk /> : null}
          {look.style === 1 ? <Solid shape="rbox" size={[0.5, 0.24, 0.3]} color={hair} position={[0.24, 0.65, 0.33]} rotation={[0, 0, -0.25]} noInk /> : null}
          {look.style === 2 ? <Solid shape="sphere" size={[0.24, 0, 0]} color={hair} position={[0, 1.0, -0.2]} /> : null}
          {/* eyes with a highlight, or shut */}
          {[-1, 1].map((s) => (
            <group key={s} position={[s * 0.2, 0.44, 0.435]}>
              {blink ? (
                <mesh material={flat('#2a2030')}><boxGeometry args={[0.16, 0.035, 0.02]} /></mesh>
              ) : (
                <>
                  <mesh material={flat('#2a2030')} scale={[1, 1.35, 0.4]}><sphereGeometry args={[0.075, 12, 8]} /></mesh>
                  <mesh material={flat('#ffffff')} position={[0.025, 0.04, 0.03]}><sphereGeometry args={[0.026, 8, 6]} /></mesh>
                </>
              )}
              <mesh material={flat('#ff8fa8', 0.55)} position={[s * 0.1, -0.12, 0.0]} scale={[1.4, 0.8, 0.2]}><sphereGeometry args={[0.06, 10, 6]} /></mesh>
            </group>
          ))}
          {look.old ? (
            [-1, 1].map((s) => (
              <mesh key={s} material={flat('#2a2030')} position={[s * 0.2, 0.44, 0.46]}><torusGeometry args={[0.11, 0.018, 6, 16]} /></mesh>
            ))
          ) : null}
          {/* mouth: a little smile line, or open */}
          <mesh material={flat(mouth > 0.15 ? '#7a2a3a' : '#2a2030')} position={[0, 0.24, 0.44]} scale={[1, 0.25 + mouth * 1.6, 0.3]}>
            <sphereGeometry args={[0.07, 10, 6]} />
          </mesh>
        </group>
      </group>
    </group>
  );
};

// ---------------------------------------------------------------- buildings and street furniture

export type HouseSpec = {w: number; d: number; h: number; wall: string; roof: string; floors: number; chimney: boolean; awning?: string};

export const House: React.FC<{spec: HouseSpec; position?: V3; rotation?: V3; roofLift?: number; roofSpin?: number; scale?: number}> = ({spec, position, rotation, roofLift = 0, roofSpin = 0, scale = 1}) => {
  const {night} = React.useContext(Ctx);
  const {w, d, h, wall, roof, floors, chimney} = spec;
  const winColor = night ? '#ffd37a' : '#bfe6ff';
  const wins: V3[] = [];
  for (let f = 0; f < floors; f++) {
    const y = h * (f + 0.62) / floors;
    for (const x of [-w * 0.28, w * 0.28]) if (!(f === 0 && Math.abs(x) < 0.1)) wins.push([x, y, d / 2 + 0.03]);
  }
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <Solid shape="box" size={[w, h, d]} color={wall} position={[0, h / 2, 0]} t={0.06} />
      <group position={[0, h + roofLift, 0]} rotation={[roofSpin * 0.6, roofSpin, roofSpin * 0.3]}>
        <Solid shape="prism" size={[w * 1.12, Math.min(w, d) * 0.55, d * 1.15]} color={roof} t={0.06} />
        {chimney ? <Solid shape="box" size={[0.4, 0.9, 0.4]} color={roof} position={[w * 0.28, 0.35, -d * 0.12]} t={0.05} /> : null}
      </group>
      {/* the door, with a step */}
      <Solid shape="rbox" size={[0.75, 1.3, 0.12]} color="#8a5a44" position={[0, 0.65, d / 2 + 0.04]} t={0.035} />
      <Solid shape="box" size={[1.1, 0.12, 0.5]} color="#e9e1f0" position={[0, 0.06, d / 2 + 0.25]} t={0.03} />
      {wins.map((p, i) => (
        <group key={i} position={p}>
          <Solid shape="box" size={[0.62, 0.62, 0.06]} color={winColor} emissive={night ? 0.9 : 0} t={0.05} />
          <mesh material={flat('#ffffff', 0.8)} position={[0, 0, 0.04]}><boxGeometry args={[0.62, 0.05, 0.02]} /></mesh>
          {night ? <Glow position={[0, 0, 0.3]} size={1.6} color="#ffbf5a" opacity={0.55} /> : null}
        </group>
      ))}
    </group>
  );
};

export const Tree: React.FC<{leaves: string; trunk: string; position?: V3; scale?: number; kind?: number; sway?: number}> = ({leaves, trunk, position, scale = 1, kind = 0, sway = 0}) => (
  <group position={position} scale={scale} rotation={[0, 0, sway]}>
    <Solid shape="cyl" size={[0.14, 0.2, 1.1]} color={trunk} position={[0, 0.55, 0]} />
    {kind === 0 ? (
      <>
        <Solid shape="ico" size={[0.95, 0, 0]} color={leaves} position={[0, 1.65, 0]} t={0.05} />
        <Solid shape="ico" size={[0.6, 0, 0]} color={leaves} position={[0.35, 2.25, 0.1]} t={0.05} />
      </>
    ) : (
      <>
        <Solid shape="cone" size={[0.95, 0, 1.5]} color={leaves} position={[0, 1.6, 0]} t={0.05} />
        <Solid shape="cone" size={[0.7, 0, 1.2]} color={leaves} position={[0, 2.35, 0]} t={0.05} />
      </>
    )}
  </group>
);

export const Lamp: React.FC<{position?: V3}> = ({position}) => {
  const {night} = React.useContext(Ctx);
  return (
    <group position={position}>
      <Solid shape="cyl" size={[0.06, 0.08, 2.6]} color="#4a4560" position={[0, 1.3, 0]} t={0.03} />
      <Solid shape="sphere" size={[0.2, 0, 0]} color={night ? '#ffe6a0' : '#fff7dd'} emissive={night ? 1 : 0.2} position={[0, 2.7, 0]} t={0.03} />
      {night ? <Glow position={[0, 2.7, 0]} size={2.6} color="#ffd27a" opacity={0.7} /> : null}
    </group>
  );
};

export const Car: React.FC<{color: string; position?: V3; rotation?: V3; wheel?: number; bounce?: number; scale?: number}> = ({color, position, rotation, wheel = 0, bounce = 0, scale = 1}) => {
  const {night} = React.useContext(Ctx);
  return (
    <group position={position} rotation={rotation} scale={scale}>
      <group position={[0, bounce, 0]}>
        <Solid shape="rbox" size={[1.5, 0.6, 2.8]} color={color} position={[0, 0.6, 0]} t={0.05} />
        <Solid shape="rbox" size={[1.25, 0.55, 1.5]} color={color} position={[0, 1.12, -0.15]} t={0.05} />
        <mesh material={flat('#bfe6ff')} position={[0, 1.13, 0.61]}><boxGeometry args={[1.05, 0.38, 0.02]} /></mesh>
        {[-1, 1].map((s) => <mesh key={s} material={flat('#bfe6ff')} position={[s * 0.63, 1.13, -0.15]}><boxGeometry args={[0.02, 0.36, 1.2]} /></mesh>)}
        {[-1, 1].map((s) => (
          <group key={s} position={[s * 0.5, 0.65, 1.41]}>
            <Solid shape="sphere" size={[0.13, 0, 0]} color="#fff8d8" emissive={night ? 1 : 0.3} t={0.03} />
            {night ? <Glow position={[0, 0, 0.3]} size={1.8} color="#fff0b0" opacity={0.7} /> : null}
          </group>
        ))}
      </group>
      {[[-0.75, 0.95], [0.75, 0.95], [-0.75, -0.95], [0.75, -0.95]].map(([x, z], i) => (
        <group key={i} position={[x, 0.3, z]} rotation={[wheel, 0, Math.PI / 2]}>
          <Solid shape="cyl" size={[0.3, 0.3, 0.24]} color="#3a3450" t={0.03} />
          <mesh material={flat('#d8d4e8')} position={[0, x > 0 ? 0.125 : -0.125, 0]}><cylinderGeometry args={[0.13, 0.13, 0.01, 8]} /></mesh>
        </group>
      ))}
    </group>
  );
};

export const Cloud: React.FC<{position?: V3; scale?: number}> = ({position, scale = 1}) => (
  <group position={position} scale={scale}>
    <Solid shape="sphere" size={[1.0, 0, 0]} color="#ffffff" position={[0, 0, 0]} t={0} />
    <Solid shape="sphere" size={[0.75, 0, 0]} color="#ffffff" position={[0.95, -0.15, 0.1]} t={0} />
    <Solid shape="sphere" size={[0.7, 0, 0]} color="#ffffff" position={[-0.9, -0.2, 0]} t={0} />
    <Solid shape="sphere" size={[0.6, 0, 0]} color="#ffffff" position={[0.3, 0.55, -0.1]} t={0} />
  </group>
);

/** Furniture for the three rooms, each a handful of boxes. */
export const Furniture: React.FC<{place: string; p: Palette}> = ({place, p}) => {
  const {night} = React.useContext(Ctx);
  if (place === 'kitchen') return (
    <group>
      <Solid shape="box" size={[5, 1.0, 0.9]} color="#ffffff" position={[0, 0.5, -2.6]} />
      <Solid shape="box" size={[5.1, 0.12, 1.0]} color={p.roofs[1]} position={[0, 1.06, -2.58]} />
      <Solid shape="rbox" size={[1.1, 2.3, 0.9]} color="#e9f4ff" position={[3.3, 1.15, -2.6]} />
      <Solid shape="box" size={[0.06, 0.6, 0.06]} color="#8a8aa0" position={[2.9, 1.5, -2.12]} />
      {[-1.5, 0, 1.5].map((x) => <Solid key={x} shape="box" size={[1.3, 0.9, 0.5]} color={p.roofs[1]} position={[x, 2.7, -2.85]} />)}
      {[-1.5, 0, 1.5].map((x) => <Solid key={'k' + x} shape="sphere" size={[0.06, 0, 0]} color="#ffffff" position={[x + 0.4, 2.5, -2.57]} t={0.02} />)}
      <mesh position={[0, 1.6, -3.08]}><boxGeometry args={[5, 1.0, 0.02]} /><meshToonMaterial color="#ffffff" /></mesh>
      {Array.from({length: 10}, (_, i) => <mesh key={'t' + i} position={[-2.25 + i * 0.5, 1.6, -3.06]} material={flat(p.roofs[1], 0.35)}><boxGeometry args={[0.03, 1.0, 0.01]} /></mesh>)}
      <Solid shape="cyl" size={[0.9, 0.9, 0.12]} color={p.walls[4]} position={[-2.6, 0.9, 0.6]} />
      <Solid shape="cyl" size={[0.12, 0.18, 0.85]} color="#b08a72" position={[-2.6, 0.42, 0.6]} />
      <Solid shape="cyl" size={[0.22, 0.22, 0.1]} color={p.roofs[0]} position={[-2.4, 1.02, 0.5]} />
      <Solid shape="cyl" size={[0.35, 0.3, 0.3]} color="#e8e8f0" position={[-0.8, 1.27, -2.6]} />
    </group>
  );
  if (place === 'bathroom') return (
    <group>
      <Solid shape="rbox" size={[3.0, 0.9, 1.4]} color="#ffffff" position={[-1.2, 0.45, -2.3]} />
      <Solid shape="box" size={[2.6, 0.1, 1.0]} color="#a9e2ff" position={[-1.2, 0.86, -2.3]} t={0} />
      <Solid shape="box" size={[1.0, 0.9, 0.6]} color="#ffffff" position={[2.0, 0.45, -2.7]} />
      <Solid shape="box" size={[0.9, 1.0, 0.06]} color="#cfeeff" position={[2.0, 2.0, -2.97]} />
    </group>
  );
  return ( // bedroom
    <group>
      <Solid shape="rbox" size={[2.4, 0.5, 3.4]} color="#ffffff" position={[-1.4, 0.5, -1.4]} />
      <Solid shape="rbox" size={[2.5, 0.3, 2.2]} color={p.roofs[2]} position={[-1.4, 0.8, -0.8]} />
      <Solid shape="rbox" size={[1.0, 0.3, 0.6]} color="#ffffff" position={[-1.4, 0.95, -2.7]} />
      <Solid shape="box" size={[2.6, 1.2, 0.2]} color={p.walls[2]} position={[-1.4, 1.0, -3.1]} />
      <Solid shape="box" size={[0.7, 0.8, 0.7]} color={p.walls[4]} position={[0.6, 0.4, -2.6]} />
      <Solid shape="cyl" size={[0.1, 0.18, 0.5]} color="#8a8aa0" position={[0.6, 1.05, -2.6]} />
      <Solid shape="cone" size={[0.3, 0, 0.35]} color="#fff4c8" emissive={night ? 0.9 : 0.2} position={[0.6, 1.45, -2.6]} />
      {night ? <Glow position={[0.6, 1.4, -2.5]} size={2.2} color="#ffcf70" opacity={0.6} /> : null}
    </group>
  );
};
