# hdt: "if X eats Y" and "you build an animal", Blender films for @how.does.that

Back to [[README]]. Three samples (2026-12-28), booked nowhere: `hen`, `ear`, `giraffe`. After reference reels Dylan sent (ideas only). A straight, dry sentence, a silly turn, and the song's drop at full level with the sung words as big 3D letters. Before the drop only the voice and drawn noises; from the drop the master alone.

- **Files** (`studio/hdt/`): `kit.py` (sculpting with distance fields and marching cubes, own skinning written to a PC2 cache so that motion blur is real, easing, `CUTS`), `cast.py` + `hen_set.py` + `hen.py`, `ear_cast.py` + `ear.py`, `giraffe_cast.py` + `giraffe.py`, `screen.py` (labels with arrows, sung words), `score.py` (voice, noises, song, captions, join), `<film>_foley.py`, `<film>.json` (all times), `voice/` (the takes used), `read.py` + `lines.json` (the free voice).
- **Look:** `python studio/hdt/hen.py --frames 0,60,220 --scale 40 --spp 10 --out /tmp/x` (bpy 5.3 on Python 3.13, scikit-image).
- **Render:** push to `hdt-try` with `read PACK`, `stills FILM 0,40 40 16` or `film FILM 75 8 [a-b]`; results on `hdt-out`. Then `python studio/hdt/score.py FILM PIECES out.mp4`.
- **Cost** on a runner, a frame: hen about a minute or more at 100 % (thousands of grass clumps), the others less at 75 %.
- **Traps:** Blender's mesh cache counts frames as `frame * frame_scale - frame_start` (so `frame_start` = first frame x samples a frame); marching cubes leaves vertices without a normal (average the neighbours); a label near the lens is blurred by depth of field (stop down); `mat(emitcol=...)` must not be linked to the base colour.
- Lyrics: only `lyrics_confirmed.json`; a swear is printed f***.
