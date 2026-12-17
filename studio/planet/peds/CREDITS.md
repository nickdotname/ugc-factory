# Pedestrians for `nycfeel`

The people in `*.npz` / `*.png` are baked by `studio/planet/peds_bake.py` from the MakeHuman project's data
(github.com/makehumancommunity/makehuman, `makehuman/data`):

- the base mesh `3dobjs/base.obj`, with its hair, skirt and eye helper geometry
- the macro targets in `targets/macrodetails/` (ethnicity, gender, age, weight and muscle)
- the default skeleton `rigs/default.mhskel` and its weights `rigs/default_weights.mhw`

All of these are released under CC0 1.0 (MakeHuman's `LICENSE.ASSETS.md`; the skeleton and the weights carry
"license": "CC0", (c) Data Collection AB, Joel Palmius, Jonas Hauquier). No credit is required; we give it anyway.

The bake shapes each person and decimates them to about 2,300 triangles. It folds the skeleton onto a 19-bone rig and
paints the clothes, faces and hair into the mesh's own UV layout. The textures are our own drawings. No MakeHuman
skins, clothes or hair assets are used.

To rebake, check out `makehuman/data` (base.obj, the rigs and the macrodetails targets listed in `peds_bake.py`) and
run `python studio/planet/peds_bake.py PATH/TO/makehuman/data`.
