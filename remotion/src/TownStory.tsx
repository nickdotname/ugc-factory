// TownStory: a "what if" story over an animated low-poly town (@what.if.town), drawn with @remotion/three (React Three
// Fiber). Python (studio/lowpoly_video.py through studio/remotion.py) decides everything: the story's shots and their
// effects, when each caption lands (on the beat, or on the narrator's words), the song's beats and kick envelope, the
// palette and the seed. This file only draws it: one WebGL canvas for the 3D shots, CSS on top for the sky, the
// tilt-shift depth of field, the bloom haze, the vignette and the captions.
import React, {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, staticFile, useCurrentFrame} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import * as THREE from 'three';
import {clamp, hit, PALETTES, pop, rng} from './town/look';
import {lookOf} from './town/parts';
import {Shot, ShotScene, skyOf} from './town/shots';
import {Post} from './town/post';

export type TownProps = {
  n: number; seed: number; palette: string; caption: 'yellow' | 'pop';
  shots: Shot[];
  captions: {at: number; text: string}[];  // every chunk of the story and the frame it lands on
  beats: number[]; downbeats: number[];    // frames
  kick: number[];                          // 0..1 per frame
  credit: string;
  shadows?: boolean;
  res?: number;        // the 3D is drawn at this fraction of 1080x1920 and scaled up (the words stay full size)
  aa?: boolean;        // multisampling
  post?: string;       // 'none' draws the scene straight to the screen (no depth of field or grade): for tests
};

export const TOWN_DEFAULT: TownProps = {
  n: 300, seed: 7, palette: 'peach', caption: 'yellow', credit: '♪ talk — close quarters', shadows: true,
  shots: [
    {start: 0, end: 75, kind: 'walk', effect: [], place: null, setting: 'street', index: 0, role: 'setup'},
    {start: 75, end: 135, kind: 'face', effect: ['grow'], place: null, setting: 'street', index: 1, role: 'escalate'},
    {start: 135, end: 210, kind: 'house', effect: ['grow'], place: null, setting: 'street', index: 2, role: 'escalate'},
    {start: 210, end: 300, kind: 'town', effect: ['grow'], place: null, setting: 'street', index: 3, role: 'payoff'},
  ],
  captions: [
    {at: 0, text: 'what if'}, {at: 15, text: 'you grew'}, {at: 30, text: 'a foot taller'}, {at: 45, text: 'every time'}, {at: 60, text: 'you lied'},
    {at: 75, text: '"i\'m fine"'}, {at: 135, text: '"i\'m almost there"'}, {at: 210, text: '"i\'ll start'}, {at: 240, text: 'monday"'},
  ],
  beats: Array.from({length: 20}, (_, i) => i * 15), downbeats: Array.from({length: 5}, (_, i) => i * 60),
  kick: Array.from({length: 300}, (_, i) => Math.exp(-6 * ((i % 30) / 30))),
};

const FONT = 'Montserrat';
const useFont = () => {
  const [handle] = useState(() => delayRender('font Montserrat'));
  useEffect(() => {
    const face = new FontFace(FONT, `url(${staticFile('Montserrat-ExtraBold.ttf')})`, {weight: '800'});
    face.load().then((f) => { (document.fonts as unknown as {add: (f: FontFace) => void}).add(f); continueRender(handle); })
      .catch(() => continueRender(handle));
  }, [handle]);
};

const SAFE_TOP = 270, CAPTION_Y = 1240, CREDIT_Y = 1470;

/** The first shot's words, whole, at the top: the cover asks the question. Each chunk lights up as it lands. */
const Premise: React.FC<{frame: number; chunks: {at: number; text: string}[]; accent: string; ink: string; end: number}> = ({frame, chunks, accent, ink, end}) => {
  const out = clamp((frame - end + 4) / 4);
  if (out >= 1) return null;
  const cur = chunks.filter((c) => c.at <= frame).length - 1;
  return (
    <div style={{position: 'absolute', top: SAFE_TOP, left: 70, right: 70, display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: 22, rowGap: 4,
      opacity: 1 - out, transform: `translateY(${-40 * out}px)`}}>
      {chunks.map((c, i) => c.text.split(/\s+/).map((w, j) => {
        const s = pop(frame, c.at + j * 2); const lit = i <= cur; const now = i === cur;
        return (
          <span key={`${i}-${j}`} style={{fontFamily: FONT, fontWeight: 800, fontSize: 82, lineHeight: 1.12, letterSpacing: -1, textTransform: 'uppercase',
            color: now ? accent : '#ffffff', WebkitTextStroke: `16px ${ink}`, paintOrder: 'stroke fill',
            display: 'inline-block', transform: `scale(${lit ? 0.86 + 0.14 * s : 0.9})`, textShadow: `0 7px 0 ${ink}`}}>{w}</span>
        );
      }))}
    </div>
  );
};

/** One caption at a time, big, in the middle; its words pop in a frame or two apart on a spring. */
const Caption: React.FC<{frame: number; cap: {at: number; text: string}; fill: string; accent: string; ink: string; last: boolean; style: string}> = ({frame, cap, fill, accent, ink, last, style}) => {
  const words = cap.text.toUpperCase().split(/\s+/).filter(Boolean);
  const longest = Math.max(...words.map((w) => w.length));
  const size = Math.round(Math.min(last ? 150 : 132, 900 / (longest * 0.74)));
  const s0 = pop(frame, cap.at);
  return (
    <div style={{position: 'absolute', top: CAPTION_Y, left: 60, right: 60, transform: `translateY(-50%) rotate(${(1 - s0) * -5}deg)`,
      display: 'flex', flexWrap: 'wrap', justifyContent: 'center', columnGap: size * 0.26, rowGap: 0}}>
      {words.map((w, j) => {
        const s = pop(frame, cap.at + j * 2);
        const color = style === 'pop' ? (j === words.length - 1 && words.length > 1 ? accent : '#ffffff') : last ? accent : fill;
        return (
          <span key={j} style={{fontFamily: FONT, fontWeight: 800, fontSize: size, lineHeight: 1.04, letterSpacing: -2, color,
            WebkitTextStroke: `${Math.round(size * 0.15)}px ${ink}`, paintOrder: 'stroke fill', textShadow: `0 ${Math.round(size * 0.08)}px 0 ${ink}`,
            display: 'inline-block', opacity: s > 0.01 ? 1 : 0, transform: `scale(${0.4 + 0.6 * s}) translateY(${(1 - s) * 40}px)`}}>{w}</span>
        );
      })}
    </div>
  );
};

const Stars: React.FC<{seed: number}> = ({seed}) => {
  const r = rng(seed * 5 + 1);
  return (
    <>
      {Array.from({length: 60}, (_, i) => {
        const x = r.range(0, 1080), y = r.range(0, 1100), s = r.range(2, 6);
        return <div key={i} style={{position: 'absolute', left: x, top: y, width: s, height: s, borderRadius: s, background: '#fff', opacity: r.range(0.4, 1)}} />;
      })}
    </>
  );
};

export const TownStory: React.FC<TownProps> = (props) => {
  useFont();
  const frame = useCurrentFrame();
  const p = PALETTES[props.palette] ?? PALETTES.peach;
  const shot = props.shots.find((s) => frame >= s.start && frame < s.end) ?? props.shots[props.shots.length - 1];
  const night = shot.effect.includes('night');
  const [top, bottom] = skyOf(p, night);
  const ink = p.ink;
  const kick = props.kick[Math.min(frame, props.kick.length - 1)] ?? 0;
  const hero = lookOf(p, rng(props.seed * 977 + 1));
  const storyRoll = shot.index % 2 ? 0.05 : -0.05;
  const first = props.shots[0];
  const premise = props.captions.filter((c) => c.at < first.end);
  const later = props.captions.filter((c) => c.at >= first.end && c.at <= frame && c.at >= shot.start);
  const cap = later[later.length - 1];
  const lastCap = props.captions[props.captions.length - 1];
  const flash = shot.index > 0 ? hit(frame, shot.start, 14) : 0;
  const punch = 1 + 0.018 * kick;
  const res = Math.min(1, Math.max(0.4, props.res ?? 1));
  const tilt = shot.kind === 'town' || shot.kind === 'crowd' ? 4.5 : shot.kind === 'face' ? 2.5 : 3;   // blur radius, px
  return (
    <AbsoluteFill style={{background: `linear-gradient(180deg, ${top} 0%, ${bottom} 62%, ${bottom} 100%)`}}>
      {night ? <Stars seed={props.seed} /> : (
        <div style={{position: 'absolute', left: 620, top: 160, width: 520, height: 520, borderRadius: 520,
          background: `radial-gradient(circle, ${p.sun} 0%, ${p.sun}aa 22%, transparent 62%)`}} />
      )}
      <AbsoluteFill style={{transform: `scale(${punch})`}}>
        <div style={{width: 1080 * res, height: 1920 * res, transform: `scale(${1 / res})`, transformOrigin: '0 0'}}>
          <ThreeCanvas width={Math.round(1080 * res)} height={Math.round(1920 * res)} linear={false} flat={false}
            shadows={props.shadows !== false ? {type: THREE.PCFSoftShadowMap} : false}
            gl={{antialias: props.aa !== false, alpha: true, preserveDrawingBuffer: true}} camera={{fov: 42, position: [0, 3, 10], near: 0.3, far: 400}}>
            <ShotScene shot={shot} frame={frame} env={{p, seed: props.seed, hero, beats: props.beats, downbeats: props.downbeats ?? [], kick, shadows: props.shadows !== false, storyRoll}} />
            {props.post === 'none' ? null : (
              <Post look={{tilt: tilt * res, top: 0.24, bottom: 0.7, sat: 1.25, contrast: 1.1, haze: night ? '#3a3470' : p.sun, hazeAmt: night ? 0.15 : 0.32}} />
            )}
          </ThreeCanvas>
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 48%, transparent 58%, rgba(40,20,60,0.38) 100%)'}} />
      <AbsoluteFill style={{background: '#ffffff', opacity: 0.45 * flash}} />
      <Premise frame={frame} chunks={premise} accent={p.accent === '#ffe14d' ? '#ffe14d' : '#ffe94d'} ink={ink} end={first.end} />
      {cap ? <Caption key={cap.at} frame={frame} cap={cap} fill="#ffe94d" accent={p.accent} ink={ink} last={cap === lastCap} style={props.caption} /> : null}
      <div style={{position: 'absolute', top: CREDIT_Y - 20, left: 0, right: 0, textAlign: 'center', fontFamily: FONT, fontWeight: 800, fontSize: 30,
        color: '#ffffff', opacity: 0.92, textShadow: `0 2px 0 ${ink}, 0 0 10px ${ink}88`, letterSpacing: 0.5}}>{props.credit}</div>
    </AbsoluteFill>
  );
};
