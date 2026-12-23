// node bake.mjs SET.js SPEC.json OUTDIR: the set's triangles, colours and lamps as raw arrays for studio/spots/rays.py
import fs from 'fs'; import { Set3 } from './geo.js';
const [, , set, spec, out] = process.argv; const { build } = await import(set); const s = new Set3(); build(s, JSON.parse(fs.readFileSync(spec)));
const g = s.weld(); const w = (n, a) => fs.writeFileSync(out + '/' + n, Buffer.from(a.buffer, a.byteOffset, a.byteLength));
w('I', g.I); w('P', g.P); w('N', g.N); w('C', g.C); w('K', g.K); w('E', new Float32Array(s.lamps.flat())); console.log(g.P.length / 3, 'vertices', g.I.length / 3, 'triangles', s.lamps.length, 'lamps');
