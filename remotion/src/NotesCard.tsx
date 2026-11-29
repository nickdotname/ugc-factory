// The text pages (styles notes, notes_her, notes_him, notes_date, notes_college) drawn by Remotion.
//
// Python decides everything (studio/text_video.py: the line, the knobs, where the rows break, the frame the payoff
// lands on, the beat each payoff row lands on, the kick envelope) and writes it as props; this file only draws it.
// So the 'fresh line' rule, the knobs and the learner's record are the same whichever engine drew the video.
//
// Two kinds of page:
//   look 'notes'    a notes-app page: paper, a toolbar drawn here (no platform icons), the time stamp, the handle as
//                   the title, the setup on screen from frame 0 with a caret, and the payoff typed in on the beat.
//   any other look  soft colour blobs drifting on slow circles (the same formula as text_video.gradient), breathing
//                   with the kick, the payoff rows rising in on a spring, one row a beat.
import React, {useEffect, useMemo, useRef, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, spring, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';

type RGB = [number, number, number];
export type Row = {text: string; y: number; part: number; at: number};
export type NotesProps = {
  n: number;                      // frames
  look: string;
  blobs: [number, number, RGB][]; // gradient blobs (x, y in 0..1, colour)
  phase: number;
  tail: number;                   // the last frames ease the gradient back to frame 0's (a seamless loop)
  kick: number[];                 // per frame, 0..1
  bass: number[];
  ink: RGB;
  shadow: boolean;
  font: {file: string; weight: number | null; size: number; family: string};
  align: 'left' | 'center';
  x: number;
  rows: Row[];                    // baseline y; part 0 = setup (frame 0), part 1 = payoff (lands at row.at)
  notes: null | {handle: string; stamp: string; title: number; time: number; paper: RGB; grey: RGB; accent: RGB};
};

export const NOTES_DEFAULT: NotesProps = {
  n: 150, look: 'notes', blobs: [], phase: 0, tail: 9, kick: [], bass: [], ink: [28, 27, 30], shadow: false,
  font: {file: 'Figtree.ttf', weight: 500, size: 72, family: 'Figtree'}, align: 'left', x: 120,
  rows: [{text: 'the setup sits here', y: 660, part: 0, at: 0}, {text: 'and the payoff lands on the beat', y: 755, part: 1, at: 66}],
  notes: {handle: 'moth.ate.my.notes', stamp: 'today 2:14 am', title: 60, time: 38, paper: [250, 247, 240], grey: [138, 136, 130], accent: [214, 158, 30]},
};

const css = (c: RGB, a = 1) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
const TYPE_CPS = 42;   // typing speed, characters a second: a line of 30 lands inside a beat at 120 bpm

// The OFL fonts in the repo's fonts/ (served as the public dir), loaded once before the first frame is drawn.
// Returns true once loaded, so anything measured with the font (the caret) is measured again then.
const useFont = (family: string, file: string) => {
  const [handle] = useState(() => delayRender('font ' + file));
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const face = new FontFace(family, `url(${staticFile(file)})`, {weight: '100 900'});
    face.load()
      .then((f) => { (document.fonts as unknown as {add: (f: FontFace) => void}).add(f); setReady(true); })
      .catch((e) => { console.error(e); setReady(true); });
  }, [family, file]);
  useEffect(() => { if (ready) continueRender(handle); }, [ready, handle]);
  return ready;
};

// text_video.gradient, on a 90x160 canvas the browser scales up (it is all soft).
const Gradient: React.FC<{p: NotesProps; frame: number}> = ({p, frame}) => {
  const ref = useRef<HTMLCanvasElement>(null);
  const field = (t: number) => {
    const gw = 90, gh = 160, out = new Float32Array(gw * gh * 3);
    const at = p.blobs.map(([bx, by], k) => [bx + 0.07 * Math.sin(0.23 * t + p.phase + 1.9 * k), by + 0.05 * Math.cos(0.19 * t + p.phase + 1.3 * k)]);
    for (let j = 0; j < gh; j++) for (let i = 0; i < gw; i++) {
      const u = i / (gw - 1), v = j / (gh - 1);
      let r = 0, g = 0, b = 0, den = 0;
      p.blobs.forEach(([, , c], k) => {
        const d = (u - at[k][0]) ** 2 + ((v - at[k][1]) * 1.3) ** 2 + 0.12, w = 1 / (d * d);
        r += w * c[0]; g += w * c[1]; b += w * c[2]; den += w;
      });
      const o = (j * gw + i) * 3; out[o] = r / den; out[o + 1] = g / den; out[o + 2] = b / den;
    }
    return out;
  };
  useEffect(() => {
    const cv = ref.current; if (!cv) return;
    const ctx = cv.getContext('2d'); if (!ctx) return;
    let f = field(frame / 30);
    if (frame >= p.n - p.tail) {                                  // the loop: ease back to frame 0's gradient
      const f0 = field(0), a = (frame - (p.n - p.tail) + 1) / (p.tail + 1);
      f = f.map((x, k) => x * (1 - a) + f0[k] * a);
    }
    const gain = 1 + 0.035 * (p.kick[frame] ?? 0) + 0.03 * (p.bass[frame] ?? 0);
    const img = ctx.createImageData(90, 160);
    for (let k = 0; k < 90 * 160; k++) {
      img.data[4 * k] = Math.min(255, f[3 * k] * gain); img.data[4 * k + 1] = Math.min(255, f[3 * k + 1] * gain);
      img.data[4 * k + 2] = Math.min(255, f[3 * k + 2] * gain); img.data[4 * k + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  });
  return <canvas ref={ref} width={90} height={160} style={{width: 1080, height: 1920, imageRendering: 'auto'}} />;
};

// The notes page's chrome: a back chevron and a folder name, a share box and a round "more" button, all drawn here.
const Toolbar: React.FC<{c: RGB; family: string}> = ({c, family}) => (
  <svg width={1080} height={140} style={{position: 'absolute', top: 262, left: 0}}>
    <path d="M 132 36 L 104 66 L 132 96" fill="none" stroke={css(c)} strokeWidth={9} strokeLinecap="round" strokeLinejoin="round" />
    <text x={150} y={82} fontFamily={family} fontWeight={500} fontSize={46} fill={css(c)}>notes</text>
    <g fill="none" stroke={css(c)} strokeWidth={6} strokeLinecap="round" strokeLinejoin="round">
      <path d="M 790 58 L 790 98 L 836 98 L 836 58" /><path d="M 813 30 L 813 76" /><path d="M 798 44 L 813 29 L 828 44" />
      <circle cx={898} cy={66} r={30} />
    </g>
    <g fill={css(c)}><circle cx={884} cy={66} r={4.5} /><circle cx={898} cy={66} r={4.5} /><circle cx={912} cy={66} r={4.5} /></g>
  </svg>
);

export const NotesCard: React.FC<NotesProps> = (p) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const ready = useFont(p.font.family, p.font.file);
  const notes = p.notes;
  const weight = p.font.weight ?? 400;

  // the typing: every payoff row starts on its beat and types at TYPE_CPS; frame 0 has the whole setup
  const typed = useMemo(() => p.rows.map((r) => (r.part === 0 ? r.text.length : Math.max(0, Math.min(r.text.length, Math.floor(((frame - r.at) * TYPE_CPS) / fps))))), [p.rows, frame, fps]);
  const caretRow = (() => {                                       // the row the caret sits on: the last one being or done typing
    let k = 0;
    p.rows.forEach((r, i) => { if (r.text && (r.part === 0 || frame >= r.at)) k = i; });
    return k;
  })();
  const blink = Math.floor(frame / (fps / 2)) % 2 === 0 || p.rows.some((r, i) => r.part === 1 && frame >= r.at && typed[i] < r.text.length);

  const anchor = p.align === 'center' ? 'middle' : 'start';
  const filter = p.shadow ? 'url(#soft)' : undefined;
  return (
    <AbsoluteFill style={{backgroundColor: notes ? css(notes.paper) : 'black'}}>
      {notes ? null : <Gradient p={p} frame={frame} />}
      {notes ? (
        <>
          <Toolbar c={notes.accent} family={p.font.family} />
          <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
            <text x={540} y={458} textAnchor="middle" fontFamily={p.font.family} fontWeight={500} fontSize={notes.time} fill={css(notes.grey)}>{notes.stamp}</text>
            <text x={p.x} y={548} fontFamily={p.font.family} fontWeight={750} fontSize={notes.title} fill={css(p.ink)}>{notes.handle}</text>
          </svg>
        </>
      ) : null}
      <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
        <defs>
          <filter id="soft" x="-10%" y="-30%" width="120%" height="160%">
            <feDropShadow dx={0} dy={4} stdDeviation={7} floodColor="black" floodOpacity={0.3} />
          </filter>
        </defs>
        {p.rows.map((r, i) => {
          if (!r.text) return null;
          if (notes) {
            const shown = r.text.slice(0, typed[i]);
            if (r.part === 1 && frame < r.at) return null;
            return <text key={i} x={p.x} y={r.y} fontFamily={p.font.family} fontWeight={weight} fontSize={p.font.size} fill={css(p.ink)} style={{whiteSpace: 'pre'}}>{shown}</text>;
          }
          // a gradient page: the payoff rows rise into place on a spring, each on its own beat
          const s = r.part === 0 ? 1 : spring({frame: frame - r.at, fps, config: {damping: 15, mass: 0.55, stiffness: 140}});
          if (r.part === 1 && frame < r.at) return null;
          return (
            <text key={i} x={p.x} y={r.y + 18 * (1 - s)} opacity={Math.min(1, s * 1.4)} textAnchor={anchor} fontFamily={p.font.family}
              fontWeight={weight} fontSize={p.font.size} fill={css(p.ink)} filter={filter} style={{whiteSpace: 'pre'}}>{r.text}</text>
          );
        })}
        {notes && blink && ready ? (() => {
          const r = p.rows[caretRow];
          const w = measure(r.text.slice(0, typed[caretRow]), p.font.family, weight, p.font.size);
          return <rect x={p.x + w + 6} y={r.y - p.font.size * 0.78} width={5} height={p.font.size * 0.98} rx={2.5} fill={css(notes.accent)} />;
        })() : null}
      </svg>
    </AbsoluteFill>
  );
};

let ctx2d: CanvasRenderingContext2D | null = null;
const measure = (s: string, family: string, weight: number, size: number) => {
  ctx2d = ctx2d ?? document.createElement('canvas').getContext('2d');
  if (!ctx2d) return s.length * size * 0.5;
  ctx2d.font = `${weight} ${size}px ${family}`;
  return ctx2d.measureText(s).width;
};
