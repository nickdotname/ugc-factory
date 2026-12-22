# The plates behind sign_video.py

`deck.mp4`, `chalk.mp4`, `aisle.mp4` hold the move twice: every frame with the writing surface bare, then every frame
with it covered in ink. `motel.mp4` holds it once (its letters are opaque plastic: they only darken the light box).
`<scene>.json` says where the surface's corners are at seven moments in every frame's shutter.

Made by `plates.py` in Blender (`pip install bpy==5.3.1`, Python 3.13), on GitHub Actions, never at night. To change a
scene: edit it, look at `--scale .3 --spp 24 --frames 0,9`, then render every frame at full size and join them:
`ffmpeg -framerate 30 -i all_%03d.png -c:v libx264 -preset slow -crf 15 -pix_fmt yuv420p <scene>.mp4` (base frames
first, then ink). A new line needs none of this: add it to `studio/notes/signs.json`.
