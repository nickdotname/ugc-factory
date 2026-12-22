# The plates behind sign_video.py

`<scene>.mp4` holds every frame of the move with the writing surface bare, then the few frames named in REFS once more,
covered in ink (the motel has none: its letters are opaque plastic, they only darken the light box).
`<scene>.json` says where the surface's corners are at seven moments in every frame's shutter.

Made by `plates.py` in Blender (`pip install bpy==5.3.1`, Python 3.13), on GitHub Actions, never at night. To change a
scene: edit it, look at `--scale .3 --spp 24 --frames 0,9`, then render every frame at `--scale .6` (even sizes only: x264) and join them:
`ffmpeg -framerate 30 -i all_%03d.png -c:v libx264 -preset slow -crf 12 -pix_fmt yuv420p <scene>.mp4` (base frames
first, then ink). A new line needs none of this: add it to `studio/notes/signs.json`.
