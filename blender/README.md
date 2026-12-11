# Blender: spy satellite over Earth

A procedural Blender scene in the God's Eye View style: a reconnaissance satellite with a gold-foil body, a downward telescope, solar wings and a comms dish, on a glowing orbit path over a procedural Earth (continents, ice caps, city lights, clouds and an atmosphere rim) against a starfield.

The scene is built entirely from code: `spy_satellite_scene.py` uses no external textures or assets.

![render](out/spy_satellite.png)

## Run

With Blender installed:

```bash
blender -b -P blender/spy_satellite_scene.py -- --out blender/out
```

Or without the Blender app, using the `bpy` module from PyPI (needs Python 3.13 for bpy 5.x):

```bash
pip install bpy
python blender/spy_satellite_scene.py --out blender/out
```

| Flag | Default | Meaning |
| --- | --- | --- |
| `--out DIR` | `blender/out` | where the `.blend` and `.png` are written |
| `--samples N` | `64` | Cycles samples |
| `--res WxH` | `1920x1080` | render size |
| `--animate` | off | keyframes a 240-frame orbit pass, with Earth and clouds rotating |
| `--no-render` | off | build and save the `.blend` only |

Open `out/spy_satellite.blend` in Blender to explore or edit the scene. Every material is a node tree you can tweak in the Shading tab.
