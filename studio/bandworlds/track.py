#!/usr/bin/env python3
"""Where the two of them are in every cut-out frame: the body's joints and the face's lines, found once and kept in git.

    PYTHONPATH=<ai-edge-litert> python studio/bandworlds/track.py MODELS_DIR [CLIP_ID ...]

MODELS_DIR holds pose_landmark_full.tflite and face_landmark.tflite (both inside the mediapipe wheel,
Apache 2.0; nothing to download at night). One studio/bandworlds/track/<clip>.npz per clip of studio/lofi/index.json:
pose (frames x 33 x 3: x, y, sure), face (frames x 468 x 2) and seen (how sure the face is), in the cut-out's own
540 x 960 pixels. The materials are pinned to these: a stitch or a brush stroke keeps its place on a sleeve."""
import glob, os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))


def run(models, ids):
    from ai_edge_litert.interpreter import Interpreter
    import lofi_lib as L
    find = lambda n: glob.glob(os.path.join(models, '**', n), recursive=True)[0]
    pose = Interpreter(find('pose_landmark_full.tflite'), num_threads=2); face = Interpreter(find('face_landmark.tflite'), num_threads=2)
    for it in (pose, face): it.allocate_tensors()
    def call(it, x):
        it.set_tensor(it.get_input_details()[0]['index'], x[None].astype(np.float32)); it.invoke(); return [it.get_tensor(o['index']) for o in it.get_output_details()]
    def crop(im, c, size, ang, n):
        k = n / size; a, b = np.cos(ang) * k, np.sin(ang) * k; M = np.array([[a, b, 0], [-b, a, 0]]); M[:, 2] = n / 2 - M[:, :2] @ c
        return cv2.warpAffine(im, M, (n, n), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_LINEAR, borderValue=(.55, .55, .55)), cv2.invertAffineTransform(M)
    for c in L.index()['clips']:
        if ids and c['id'] not in ids: continue
        P, F, S = [], [], []; roi = None; froi = None
        for k in range(1, c['frames'] + 1):
            f = L.frame(c['id'], k)
            if f is None: P.append(np.zeros((33, 3))); F.append(np.zeros((468, 2))); S.append(0.); roi = froi = None; continue
            a = np.asarray(f, np.float32) / 255; im = a[..., :3] * a[..., 3:] + .55 * (1 - a[..., 3:])
            if roi is None:
                ys, xs = np.nonzero(a[..., 3] > .5); roi = (np.array([np.median(xs), ys.min() + (ys.max() - ys.min()) * .62]), 1.35 * (ys.max() - ys.min())); go = 4
            else: go = 1
            for _ in range(go):
                x, inv = crop(im, *roi, 0., 256); o = call(pose, x); lm = o[0].reshape(39, 5); xy = lm[:, :2] @ inv[:, :2].T + inv[:, 2]
                r = np.linalg.norm(xy[34] - xy[33]) * 2 * 1.25
                if 200 < r < 2600: roi = (xy[33], r)
            v = 1 / (1 + np.exp(-lm[:33, 3])); P.append(np.concatenate([xy[:33], v[:, None]], 1))
            e0, e1, ear = xy[2], xy[5], np.linalg.norm(xy[7] - xy[8])
            if froi is None: froi = ((xy[0] + (e0 + e1) / 2) / 2, max(ear, 60) * 2.0, 0.); go = 3
            else: go = 2
            for _ in range(go):
                x, inv = crop(im, *froi, 192); o = call(face, x); by = {d['name']: v for d, v in zip(face.get_output_details(), o)}
                m = by['conv2d_21'].reshape(468, 3)[:, :2] @ inv[:, :2].T + inv[:, 2]; ok = 1 / (1 + np.exp(-float(by['conv2d_31'].ravel()[0]))) if abs(float(by['conv2d_31'].ravel()[0])) > 1 else float(by['conv2d_31'].ravel()[0])
                w = m.max(0) - m.min(0); d = m[263] - m[33]; froi = ((m.max(0) + m.min(0)) / 2, float(max(w)) * 1.5, float(np.arctan2(d[1], d[0])))
            F.append(m); S.append(ok)
            if ok < .5 or np.linalg.norm(m.mean(0) - xy[:11].mean(0)) > 90: froi = None; S[-1] = min(ok, .4)
        os.makedirs(os.path.join(HERE, 'track'), exist_ok=True)
        np.savez_compressed(os.path.join(HERE, 'track', c['id'] + '.npz'), pose=np.round(np.array(P) * [8, 8, 100]).astype(np.int16), face=np.round(np.array(F) * 8).astype(np.int16), seen=np.round(np.array(S) * 100).astype(np.uint8))
        print(c['id'], len(P), 'face seen in %d%%' % (100 * np.mean(np.array(S) > .5)), flush=True)


if __name__ == '__main__': run(sys.argv[1], sys.argv[2:])
