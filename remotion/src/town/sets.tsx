// The places a shot can stand in: a street, the town from above, a house front, a room. Each is laid out once per
// seed (useMemo), so every shot of one video is the same town.
import React, {useMemo} from 'react';
import {Palette, rng, Rng, flat} from './look';
import {Car, Cloud, Furniture, House, HouseSpec, Lamp, Solid, Tree} from './parts';

export const houseSpec = (r: Rng, p: Palette, big = false): HouseSpec => ({
  w: r.range(3.4, 4.6) * (big ? 1.2 : 1), d: r.range(3.2, 4.2), h: r.range(2.6, 3.4) * (big ? 1.3 : 1),
  wall: r.pick(p.walls), roof: r.pick(p.roofs), floors: big ? 2 : r.next() < 0.35 ? 2 : 1, chimney: r.next() < 0.5,
});

export type StreetLayout = {
  houses: {spec: HouseSpec; x: number; z: number; rot: number}[];
  trees: {x: number; z: number; kind: number; s: number; c: string}[];
  lamps: {x: number; z: number}[];
  cars: {x: number; z: number; c: string; rot: number}[];
  clouds: {x: number; y: number; z: number; s: number}[];
};

export const PERIOD = 62; // the street repeats every 62 m, so a moving shot can shift it by whole periods unseen
/** A straight street along z (the road at x = 0), houses facing it on both sides; one period of ten plots, repeated. */
export const useStreet = (seed: number, p: Palette): StreetLayout => useMemo(() => {
  const r = rng(seed * 31 + 7); const one: StreetLayout = {houses: [], trees: [], lamps: [], cars: [], clouds: []};
  for (let j = 0; j < 10; j++) {
    const z = -j * 6.2;
    for (const s of [-1, 1]) {
      one.houses.push({spec: houseSpec(r, p), x: s * (8.6 + r.range(-0.3, 0.6)), z: z + r.range(-0.6, 0.6), rot: -s * Math.PI / 2});
      if (r.next() < 0.7) one.trees.push({x: s * 5.4, z: z + 3.1, kind: r.int(0, 1), s: r.range(0.85, 1.2), c: r.pick(p.leaves)});
    }
    if (j % 2 === 0) one.lamps.push({x: (j % 4 ? 1 : -1) * 4.4, z: z + 1});
    if (r.next() < 0.22) one.cars.push({x: r.next() < 0.5 ? -3.4 : 3.4, z: z + 1.5, c: r.pick(p.cars), rot: 0});
  }
  const out: StreetLayout = {houses: [], trees: [], lamps: [], cars: [], clouds: []};
  for (const o of [PERIOD, 0, -PERIOD, -2 * PERIOD]) {
    out.houses.push(...one.houses.map((h) => ({...h, z: h.z + o}))); out.trees.push(...one.trees.map((h) => ({...h, z: h.z + o})));
    out.lamps.push(...one.lamps.map((h) => ({...h, z: h.z + o}))); out.cars.push(...one.cars.map((h) => ({...h, z: h.z + o})));
  }
  for (let k = 0; k < 7; k++) out.clouds.push({x: r.range(-30, 30), y: r.range(14, 22), z: r.range(-90, -20), s: r.range(1.8, 3.4)});
  return out;
}, [seed, p]);

export const Ground: React.FC<{p: Palette; size?: number}> = ({p, size = 400}) => (
  <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]} receiveShadow>
    <planeGeometry args={[size, size]} />
    <meshToonMaterial color={p.ground} />
  </mesh>
);

export const Street: React.FC<{p: Palette; L: StreetLayout; hideCars?: boolean; roofLift?: (i: number) => number; roofSpin?: (i: number) => number; follow?: number}> = ({p, L, hideCars, roofLift, roofSpin, follow = 0}) => (
  <group position={[0, 0, PERIOD * Math.ceil(follow / PERIOD)]}>
    <Ground p={p} />
    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.0, -62]} receiveShadow><planeGeometry args={[6, 260]} /><meshToonMaterial color={p.road} /></mesh>
    {[-1, 1].map((s) => (
      <mesh key={s} position={[s * 4.2, 0.07, -62]} receiveShadow><boxGeometry args={[2.4, 0.14, 260]} /><meshToonMaterial color={p.walk} /></mesh>
    ))}
    {Array.from({length: 80}, (_, i) => (
      <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 62 - i * 3.1]} material={flat(p.line)}><planeGeometry args={[0.18, 1.8]} /></mesh>
    ))}
    {L.houses.map((h, i) => <House key={i} spec={h.spec} position={[h.x, 0, h.z]} rotation={[0, h.rot, 0]} roofLift={roofLift?.(i) ?? 0} roofSpin={roofSpin?.(i) ?? 0} />)}
    {L.trees.map((t, i) => <Tree key={i} leaves={t.c} trunk={p.trunk} position={[t.x, 0.14, t.z]} scale={t.s} kind={t.kind} />)}
    {L.lamps.map((l, i) => <Lamp key={i} position={[l.x, 0.14, l.z]} />)}
    {hideCars ? null : L.cars.map((c, i) => <Car key={i} color={c.c} position={[c.x * 0.75, 0, c.z]} rotation={[0, c.x > 0 ? Math.PI : 0, 0]} />)}
    {L.clouds.map((c, i) => <Cloud key={i} position={[c.x, c.y, c.z]} scale={c.s} />)}
  </group>
);

export type TownLayout = {
  houses: {spec: HouseSpec; x: number; z: number; rot: number}[];
  trees: {x: number; z: number; kind: number; s: number; c: string}[];
  cars: {x: number; z: number; c: string; rot: number}[];
  clouds: {x: number; y: number; z: number; s: number}[];
};

const BLOCK = 15; // road every 15 m both ways; the hero stands at the crossing at the origin
/** The town from above: a grid of blocks with roads between, houses around each block's edge, trees in the middle. */
export const useTown = (seed: number, p: Palette): TownLayout => useMemo(() => {
  const r = rng(seed * 17 + 3); const out: TownLayout = {houses: [], trees: [], cars: [], clouds: []};
  for (let bx = -3; bx <= 2; bx++) for (let bz = -3; bz <= 2; bz++) {
    const cx = (bx + 0.5) * BLOCK, cz = (bz + 0.5) * BLOCK;
    if (Math.hypot(cx, cz) > 44) continue;
    const park = r.next() < 0.14;
    if (park) {
      for (let k = 0; k < 6; k++) out.trees.push({x: cx + r.range(-5, 5), z: cz + r.range(-5, 5), kind: r.int(0, 1), s: r.range(1, 1.5), c: r.pick(p.leaves)});
      continue;
    }
    for (const [ox, oz, rot] of [[-2.5, -2.4, Math.PI], [2.5, -2.4, Math.PI], [-2.5, 2.4, 0], [2.5, 2.4, 0]] as const) {
      if (r.next() < 0.12) continue;
      const spec = houseSpec(r, p, r.next() < 0.2); spec.w = Math.min(spec.w, 4.4); spec.d = Math.min(spec.d, 3.8);
      out.houses.push({spec, x: cx + ox, z: cz + oz, rot});
    }
    if (r.next() < 0.5) out.trees.push({x: cx + r.range(-0.4, 0.4), z: cz + r.range(-0.3, 0.3), kind: r.int(0, 1), s: r.range(0.9, 1.3), c: r.pick(p.leaves)});
  }
  for (let k = 0; k < 10; k++) {
    const along = r.next() < 0.5; const lane = r.int(-2, 2) * BLOCK; const t = r.range(-40, 40);
    out.cars.push({x: along ? lane + 1.4 : t, z: along ? t : lane + 1.4, c: r.pick(p.cars), rot: along ? 0 : Math.PI / 2});
  }
  for (let k = 0; k < 9; k++) out.clouds.push({x: r.range(-70, 20), y: r.range(42, 52), z: r.range(-80, -30), s: r.range(3, 5)});
  return out;
}, [seed, p]);

export const Town: React.FC<{p: Palette; L: TownLayout; roofLift?: (i: number) => number; roofSpin?: (i: number) => number; lift?: (i: number) => number; carsAt?: number}> = ({p, L, roofLift, roofSpin, lift, carsAt = 0}) => (
  <group>
    <Ground p={p} />
    {[-3, -2, -1, 0, 1, 2, 3].map((k) => (
      <group key={k}>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[k * BLOCK, 0.0, 0]} receiveShadow><planeGeometry args={[5, 120]} /><meshToonMaterial color={p.road} /></mesh>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, k * BLOCK]} receiveShadow><planeGeometry args={[120, 5]} /><meshToonMaterial color={p.road} /></mesh>
      </group>
    ))}
    {L.houses.map((h, i) => <House key={i} spec={h.spec} position={[h.x, lift?.(i) ?? 0, h.z]} rotation={[0, h.rot, 0]} roofLift={roofLift?.(i) ?? 0} roofSpin={roofSpin?.(i) ?? 0} />)}
    {L.trees.map((t, i) => <Tree key={i} leaves={t.c} trunk={p.trunk} position={[t.x, (lift?.(i + 3) ?? 0) * 0.8, t.z]} scale={t.s} kind={t.kind} />)}
    {L.cars.map((c, i) => {
      const drive = ((carsAt * 6 + i * 13) % 80) - 40; // they drive along their road and wrap round
      return <Car key={i} color={c.c} position={c.rot ? [drive, 0, c.z] : [c.x, 0, drive]} rotation={[0, c.rot, 0]} />;
    })}
    {L.clouds.map((c, i) => <Cloud key={i} position={[c.x, c.y, c.z]} scale={c.s} />)}
  </group>
);

/** A corner of a room: floor, two walls, a window with the sky in it, the place's furniture. */
export const Room: React.FC<{p: Palette; place: string; night: boolean}> = ({p, place, night}) => {
  const wall = place === 'bathroom' ? '#d9f1ff' : place === 'kitchen' ? p.walls[4] : p.walls[5 % p.walls.length];
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0, 4]} receiveShadow><planeGeometry args={[14, 22]} /><meshToonMaterial color={place === 'bathroom' ? '#ffffff' : '#e8c9a8'} /></mesh>
      {place !== 'bathroom' ? Array.from({length: 9}, (_, i) => (
        <mesh key={i} rotation={[-Math.PI / 2, 0, 0]} position={[-6 + i * 1.5, 0.005, 4]} material={flat('#d9b896')}><planeGeometry args={[0.04, 22]} /></mesh>
      )) : null}
      <mesh position={[0, 4, -3.2]} receiveShadow><boxGeometry args={[14, 8, 0.2]} /><meshToonMaterial color={wall} /></mesh>
      <mesh position={[-5.5, 4, 3]} receiveShadow><boxGeometry args={[0.2, 8, 18]} /><meshToonMaterial color={wall} /></mesh>
      <mesh position={[0, 0.15, -3.05]}><boxGeometry args={[14, 0.3, 0.1]} /><meshToonMaterial color="#ffffff" /></mesh>
      {/* window */}
      <group position={[-5.38, 2.4, -0.6]} rotation={[0, Math.PI / 2, 0]}>
        <Solid shape="box" size={[2.2, 1.7, 0.08]} color={night ? '#2a2668' : '#a8dcff'} emissive={night ? 0.2 : 0.4} t={0.07} />
        <mesh material={flat('#ffffff')} position={[0, 0, 0.05]}><boxGeometry args={[0.08, 1.7, 0.02]} /></mesh>
        <mesh material={flat('#ffffff')} position={[0, 0, 0.05]}><boxGeometry args={[2.2, 0.08, 0.02]} /></mesh>
        {night ? <mesh material={flat('#fff6c8')} position={[0.6, 0.45, 0.06]}><circleGeometry args={[0.18, 16]} /></mesh> : null}
      </group>
      {/* a framed picture and a plant: it is somebody's home */}
      <Solid shape="box" size={[1.1, 0.8, 0.06]} color={p.roofs[3 % p.roofs.length]} position={[2.6, 3.2, -3.08]} t={0.06} />
      <Solid shape="cyl" size={[0.3, 0.24, 0.5]} color={p.roofs[0]} position={[4.6, 0.25, -2.4]} />
      <Solid shape="ico" size={[0.55, 0, 0]} color={p.leaves[0]} position={[4.6, 0.95, -2.4]} />
      <Furniture place={place} p={p} />
    </group>
  );
};
