// The finish, in WebGL rather than CSS (CSS backdrop-filter blur cost ~0.4 s a frame in headless Chrome's software
// compositor; this costs a few tens of ms): the scene is drawn into a multisampled target, blurred across and then
// down with the blur growing towards the top and bottom of the frame (tilt-shift: the toy-town depth of field), and
// graded on the way out (saturation, contrast, a warm haze from the sun's corner).
import React, {useEffect, useMemo} from 'react';
import * as THREE from 'three';
import {useFrame, useThree} from '@react-three/fiber';

const VERT = `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

const BLUR = `
uniform sampler2D tSrc; uniform vec2 dir; uniform vec2 px; uniform float amount; uniform float top; uniform float bottom;
varying vec2 vUv;
float tilt(float y) { float yt = 1.0 - y; return max(smoothstep(top, 0.0, yt), smoothstep(bottom, 1.0, yt)); }
void main() {
  float r = amount * tilt(vUv.y);
  vec4 c = texture2D(tSrc, vUv) * 0.2270270270;
  if (r > 0.05) {
    vec2 o1 = dir * px * r * 1.3846153846, o2 = dir * px * r * 3.2307692308;
    c += (texture2D(tSrc, vUv + o1) + texture2D(tSrc, vUv - o1)) * 0.3162162162;
    c += (texture2D(tSrc, vUv + o2) + texture2D(tSrc, vUv - o2)) * 0.0702702703;
  } else { c = texture2D(tSrc, vUv); }
  gl_FragColor = c;
}`;

const GRADE = `
uniform sampler2D tSrc; uniform vec2 dir; uniform vec2 px; uniform float amount; uniform float top; uniform float bottom;
uniform float sat; uniform float contrast; uniform vec3 haze; uniform float hazeAmt;
varying vec2 vUv;
float tilt(float y) { float yt = 1.0 - y; return max(smoothstep(top, 0.0, yt), smoothstep(bottom, 1.0, yt)); }
void main() {
  float r = amount * tilt(vUv.y);
  vec4 c = texture2D(tSrc, vUv) * 0.2270270270;
  if (r > 0.05) {
    vec2 o1 = dir * px * r * 1.3846153846, o2 = dir * px * r * 3.2307692308;
    c += (texture2D(tSrc, vUv + o1) + texture2D(tSrc, vUv - o1)) * 0.3162162162;
    c += (texture2D(tSrc, vUv + o2) + texture2D(tSrc, vUv - o2)) * 0.0702702703;
  } else { c = texture2D(tSrc, vUv); }
  if (c.a < 0.002) { gl_FragColor = vec4(0.0); return; }
  vec3 rgb = c.rgb / c.a;                                   // premultiplied -> straight, graded, back
  float l = dot(rgb, vec3(0.2126, 0.7152, 0.0722));
  rgb = mix(vec3(l), rgb, sat);
  rgb = (rgb - 0.18) * contrast + 0.18;
  float h = hazeAmt * smoothstep(0.75, 0.0, distance(vUv, vec2(0.8, 0.9)));
  rgb = 1.0 - (1.0 - rgb) * (1.0 - haze * h);              // screen
  gl_FragColor = vec4(max(rgb, 0.0), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
  gl_FragColor = vec4(gl_FragColor.rgb * c.a, c.a);
}`;

export type PostLook = {tilt: number; top: number; bottom: number; sat: number; contrast: number; haze: string; hazeAmt: number};

/** Takes over drawing (useFrame priority 1): scene -> target A -> blur across -> B -> blur down and grade -> screen. */
export const Post: React.FC<{look: PostLook}> = ({look}) => {
  const {gl, scene, camera, size} = useThree();
  const w = Math.round(size.width * gl.getPixelRatio()), h = Math.round(size.height * gl.getPixelRatio());
  const [a, b] = useMemo(() => [
    new THREE.WebGLRenderTarget(w, h, {samples: 4, type: THREE.HalfFloatType}),
    new THREE.WebGLRenderTarget(w, h, {type: THREE.HalfFloatType}),
  ], [w, h]);
  useEffect(() => () => { a.dispose(); b.dispose(); }, [a, b]);
  const [quad, cam, blurMat, gradeMat] = useMemo(() => {
    const u = () => ({tSrc: {value: null}, dir: {value: new THREE.Vector2()}, px: {value: new THREE.Vector2()}, amount: {value: 0}, top: {value: 0.24}, bottom: {value: 0.7}});
    const bm = new THREE.ShaderMaterial({vertexShader: VERT, fragmentShader: BLUR, uniforms: u(), depthTest: false, depthWrite: false, toneMapped: false});
    const gm = new THREE.ShaderMaterial({vertexShader: VERT, fragmentShader: GRADE, depthTest: false, depthWrite: false, transparent: false,
      uniforms: {...u(), sat: {value: 1}, contrast: {value: 1}, haze: {value: new THREE.Color()}, hazeAmt: {value: 0}}});
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), bm); m.frustumCulled = false;
    const s = new THREE.Scene(); s.add(m);
    return [m, new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), bm, gm] as const;
  }, []);
  const scn = quad.parent as THREE.Scene;
  useFrame(() => {
    gl.setRenderTarget(a); gl.clear(); gl.render(scene, camera);
    for (const m of [blurMat, gradeMat]) {
      m.uniforms.px.value.set(1 / w, 1 / h); m.uniforms.amount.value = look.tilt; m.uniforms.top.value = look.top; m.uniforms.bottom.value = look.bottom;
    }
    blurMat.uniforms.tSrc.value = a.texture; blurMat.uniforms.dir.value.set(1, 0); quad.material = blurMat;
    gl.setRenderTarget(b); gl.clear(); gl.render(scn, cam);
    gradeMat.uniforms.tSrc.value = b.texture; gradeMat.uniforms.dir.value.set(0, 1);
    gradeMat.uniforms.sat.value = look.sat; gradeMat.uniforms.contrast.value = look.contrast;
    (gradeMat.uniforms.haze.value as THREE.Color).set(look.haze); gradeMat.uniforms.hazeAmt.value = look.hazeAmt;
    quad.material = gradeMat;
    gl.setRenderTarget(null); gl.clear(); gl.render(scn, cam);
  }, 1);
  return null;
};
