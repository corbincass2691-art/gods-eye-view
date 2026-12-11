"""
God's Eye View - procedural Blender scene: a reconnaissance satellite over Earth.

Everything is built from code (no external textures), so the scene is reproducible.

Run headless (renders a still + saves the .blend):
    blender -b -P blender/spy_satellite_scene.py -- --out blender/out
or, with the `bpy` pip module:
    python blender/spy_satellite_scene.py --out blender/out

Options:
    --out DIR        output directory (default: blender/out)
    --samples N      Cycles samples (default: 64)
    --res WxH        resolution (default: 1920x1080)
    --animate        also set up a 240-frame orbit animation (no render of frames)
    --no-render      only build + save the .blend
"""

import argparse
import math
import os
import sys

import bpy
from mathutils import Vector


# ----------------------------------------------------------------------------- utils

def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "out"))
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--res", default="1920x1080")
    p.add_argument("--animate", action="store_true")
    p.add_argument("--no-render", action="store_true")
    return p.parse_args(argv)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def new_material(name):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    return mat, nt, out


def principled(nt, color, metallic=0.0, roughness=0.5, loc=(300, 0)):
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.location = loc
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    return b


def simple_material(name, color, metallic=0.0, roughness=0.5, emission=None, strength=0.0):
    mat, nt, out = new_material(name)
    b = principled(nt, color, metallic, roughness)
    if emission:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def shade_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


# ----------------------------------------------------------------------------- earth

EARTH_R = 10.0


def build_earth():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=192, ring_count=96, radius=EARTH_R)
    earth = bpy.context.active_object
    earth.name = "Earth"
    shade_smooth(earth)

    mat, nt, out = new_material("Earth")
    N, L = nt.nodes, nt.links

    coord = N.new("ShaderNodeTexCoord"); coord.location = (-1400, 0)

    # Continents: large-scale noise thresholded into land / ocean
    land_noise = N.new("ShaderNodeTexNoise"); land_noise.location = (-1150, 200)
    land_noise.inputs["Scale"].default_value = 0.09
    land_noise.inputs["Detail"].default_value = 12.0
    land_noise.inputs["Roughness"].default_value = 0.62
    L.new(coord.outputs["Object"], land_noise.inputs["Vector"])

    land_mask = N.new("ShaderNodeValToRGB"); land_mask.location = (-900, 200)
    land_mask.color_ramp.elements[0].position = 0.50
    land_mask.color_ramp.elements[1].position = 0.515
    L.new(land_noise.outputs["Fac"], land_mask.inputs["Fac"])

    # Land colour: desert <-> forest variation
    biome = N.new("ShaderNodeTexNoise"); biome.location = (-1150, -150)
    biome.inputs["Scale"].default_value = 0.35
    biome.inputs["Detail"].default_value = 6.0
    L.new(coord.outputs["Object"], biome.inputs["Vector"])
    biome_ramp = N.new("ShaderNodeValToRGB"); biome_ramp.location = (-900, -150)
    e = biome_ramp.color_ramp.elements
    e[0].position, e[0].color = 0.35, (0.05, 0.13, 0.04, 1)
    e[1].position, e[1].color = 0.65, (0.42, 0.33, 0.18, 1)
    L.new(biome.outputs["Fac"], biome_ramp.inputs["Fac"])

    # Polar ice from |z|
    sep = N.new("ShaderNodeSeparateXYZ"); sep.location = (-1150, -400)
    L.new(coord.outputs["Object"], sep.inputs["Vector"])
    absz = N.new("ShaderNodeMath"); absz.operation = "ABSOLUTE"; absz.location = (-950, -400)
    L.new(sep.outputs["Z"], absz.inputs[0])
    ice = N.new("ShaderNodeMapRange"); ice.location = (-750, -400)
    ice.inputs["From Min"].default_value = EARTH_R * 0.86
    ice.inputs["From Max"].default_value = EARTH_R * 0.90
    L.new(absz.outputs["Value"], ice.inputs["Value"])

    ocean = (0.005, 0.03, 0.09)
    mix_land = N.new("ShaderNodeMix"); mix_land.data_type = "RGBA"; mix_land.location = (-600, 100)
    mix_land.inputs["A"].default_value = (*ocean, 1)
    L.new(land_mask.outputs["Color"], mix_land.inputs["Factor"])
    L.new(biome_ramp.outputs["Color"], mix_land.inputs["B"])

    mix_ice = N.new("ShaderNodeMix"); mix_ice.data_type = "RGBA"; mix_ice.location = (-400, 0)
    mix_ice.inputs["B"].default_value = (0.85, 0.9, 0.95, 1)
    L.new(ice.outputs["Result"], mix_ice.inputs["Factor"])
    L.new(mix_land.outputs["Result"], mix_ice.inputs["A"])

    # Oceans glossy, land rough
    rough = N.new("ShaderNodeMapRange"); rough.location = (-400, -250)
    rough.inputs["To Min"].default_value = 0.25
    rough.inputs["To Max"].default_value = 0.9
    L.new(land_mask.outputs["Color"], rough.inputs["Value"])

    # City lights on land (night side shows them; day side washes them out)
    city = N.new("ShaderNodeTexVoronoi"); city.location = (-1150, -650)
    city.inputs["Scale"].default_value = 6.0
    city.feature = "F1"
    L.new(coord.outputs["Object"], city.inputs["Vector"])
    city_ramp = N.new("ShaderNodeValToRGB"); city_ramp.location = (-900, -650)
    city_ramp.color_ramp.elements[0].position = 0.0
    city_ramp.color_ramp.elements[0].color = (1, 0.6, 0.25, 1)
    city_ramp.color_ramp.elements[1].position = 0.06
    city_ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    L.new(city.outputs["Distance"], city_ramp.inputs["Fac"])
    city_mask = N.new("ShaderNodeMix"); city_mask.data_type = "RGBA"; city_mask.blend_type = "MULTIPLY"
    city_mask.location = (-600, -650)
    city_mask.inputs["Factor"].default_value = 1.0
    L.new(city_ramp.outputs["Color"], city_mask.inputs["A"])
    L.new(land_mask.outputs["Color"], city_mask.inputs["B"])

    bsdf = principled(nt, (1, 1, 1), 0.0, 0.5, loc=(100, 0))
    L.new(mix_ice.outputs["Result"], bsdf.inputs["Base Color"])
    L.new(rough.outputs["Result"], bsdf.inputs["Roughness"])
    L.new(city_mask.outputs["Result"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.5

    # Terrain bump on land
    bump = N.new("ShaderNodeBump"); bump.location = (-150, -450)
    bump.inputs["Strength"].default_value = 0.25
    L.new(land_noise.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    assign(earth, mat)
    return earth


def build_clouds():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=EARTH_R * 1.012)
    clouds = bpy.context.active_object
    clouds.name = "Clouds"
    shade_smooth(clouds)

    mat, nt, out = new_material("Clouds")
    N, L = nt.nodes, nt.links
    coord = N.new("ShaderNodeTexCoord"); coord.location = (-900, 0)
    noise = N.new("ShaderNodeTexNoise"); noise.location = (-700, 0)
    noise.inputs["Scale"].default_value = 0.45
    noise.inputs["Detail"].default_value = 14.0
    noise.inputs["Roughness"].default_value = 0.6
    noise.inputs["Distortion"].default_value = 0.6
    L.new(coord.outputs["Object"], noise.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); ramp.location = (-450, 0)
    ramp.color_ramp.elements[0].position = 0.6
    ramp.color_ramp.elements[1].position = 0.78
    L.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    white = N.new("ShaderNodeBsdfDiffuse"); white.location = (-150, -100)
    white.inputs["Color"].default_value = (1, 1, 1, 1)
    clear = N.new("ShaderNodeBsdfTransparent"); clear.location = (-150, 100)
    mix = N.new("ShaderNodeMixShader"); mix.location = (200, 0)
    L.new(ramp.outputs["Color"], mix.inputs["Fac"])
    L.new(clear.outputs["BSDF"], mix.inputs[1])
    L.new(white.outputs["BSDF"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])
    assign(clouds, mat)
    return clouds


def build_atmosphere():
    bpy.ops.mesh.primitive_uv_sphere_add(segments=128, ring_count=64, radius=EARTH_R * 1.045)
    atmo = bpy.context.active_object
    atmo.name = "Atmosphere"
    shade_smooth(atmo)

    mat, nt, out = new_material("Atmosphere")
    N, L = nt.nodes, nt.links
    # Rim glow: emission driven by facing ratio, fully transparent toward the centre
    lw = N.new("ShaderNodeLayerWeight"); lw.location = (-700, 0)
    lw.inputs["Blend"].default_value = 0.35
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.location = (-500, 0)
    pw.inputs[1].default_value = 2.5
    L.new(lw.outputs["Facing"], pw.inputs[0])

    emit = N.new("ShaderNodeEmission"); emit.location = (-250, -120)
    emit.inputs["Color"].default_value = (0.25, 0.6, 1.0, 1)
    emit.inputs["Strength"].default_value = 3.0
    clear = N.new("ShaderNodeBsdfTransparent"); clear.location = (-250, 100)
    mix = N.new("ShaderNodeMixShader"); mix.location = (100, 0)
    L.new(pw.outputs["Value"], mix.inputs["Fac"])
    L.new(clear.outputs["BSDF"], mix.inputs[1])
    L.new(emit.outputs["Emission"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])
    assign(atmo, mat)
    # Don't let the shell shadow the planet
    atmo.visible_shadow = False
    return atmo


# ----------------------------------------------------------------------------- satellite

def add_box(name, size, loc, parent, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.parent = parent
    assign(o, mat)
    return o


def add_cyl(name, r, depth, loc, rot, parent, mat, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.parent = parent
    shade_smooth(o)
    assign(o, mat)
    return o


def solar_panel_material():
    mat, nt, out = new_material("SolarPanel")
    N, L = nt.nodes, nt.links
    coord = N.new("ShaderNodeTexCoord"); coord.location = (-700, 0)
    brick = N.new("ShaderNodeTexBrick"); brick.location = (-450, 0)
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 6.0
    brick.inputs["Mortar Size"].default_value = 0.02
    brick.inputs["Color1"].default_value = (0.01, 0.03, 0.12, 1)
    brick.inputs["Color2"].default_value = (0.02, 0.05, 0.18, 1)
    brick.inputs["Mortar"].default_value = (0.6, 0.6, 0.65, 1)
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5
    L.new(coord.outputs["Generated"], brick.inputs["Vector"])
    b = principled(nt, (0, 0, 0), 0.6, 0.18)
    L.new(brick.outputs["Color"], b.inputs["Base Color"])
    L.new(b.outputs["BSDF"], out.inputs["Surface"])
    return mat


def gold_foil_material():
    mat, nt, out = new_material("GoldFoil")
    N, L = nt.nodes, nt.links
    coord = N.new("ShaderNodeTexCoord"); coord.location = (-700, 0)
    noise = N.new("ShaderNodeTexNoise"); noise.location = (-500, 0)
    noise.inputs["Scale"].default_value = 40.0
    noise.inputs["Detail"].default_value = 4.0
    L.new(coord.outputs["Object"], noise.inputs["Vector"])
    bump = N.new("ShaderNodeBump"); bump.location = (-250, -200)
    bump.inputs["Strength"].default_value = 0.6
    L.new(noise.outputs["Fac"], bump.inputs["Height"])
    b = principled(nt, (1.0, 0.68, 0.22), 1.0, 0.22)
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    L.new(b.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_satellite():
    bpy.ops.object.empty_add(type="PLAIN_AXES", location=(0, 0, 0))
    sat = bpy.context.active_object
    sat.name = "Satellite"

    gold = gold_foil_material()
    panel = solar_panel_material()
    alu = simple_material("Aluminium", (0.8, 0.8, 0.82), 1.0, 0.3)
    white = simple_material("WhitePaint", (0.85, 0.85, 0.85), 0.0, 0.45)
    dark = simple_material("Optics", (0.0, 0.0, 0.0), 0.0, 0.05)
    beacon = simple_material("Beacon", (1, 0.1, 0.05), 0.0, 0.5, emission=(1, 0.1, 0.05), strength=40)

    # Bus (main body) + telescope - the "eye"
    add_box("Bus", (1.0, 1.0, 1.4), (0, 0, 0), sat, gold)
    add_cyl("TelescopeBarrel", 0.42, 1.1, (0, 0, -1.2), (0, 0, 0), sat, white)
    add_cyl("TelescopeBaffle", 0.46, 0.08, (0, 0, -1.78), (0, 0, 0), sat, alu)
    add_cyl("Lens", 0.36, 0.02, (0, 0, -1.76), (0, 0, 0), sat, dark)

    # Solar wings
    for side in (-1, 1):
        add_cyl(f"Boom.{side}", 0.04, 0.9, (side * 0.95, 0, 0.2), (0, math.pi / 2, 0), sat, alu, 12)
        for i in range(3):
            x = side * (1.55 + i * 1.12)
            add_box(f"Panel.{side}.{i}", (1.05, 1.6, 0.03), (x, 0, 0.2), sat, panel)

    # Comms dish on a strut
    add_cyl("DishStrut", 0.05, 0.6, (0, 0.55, 0.95), (math.radians(-45), 0, 0), sat, alu, 12)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.55, location=(0, 0.85, 1.25))
    dish = bpy.context.active_object
    dish.name = "Dish"
    dish.parent = sat
    dish.scale = (1, 1, 0.3)
    dish.rotation_euler = (math.radians(-45), 0, 0)
    shade_smooth(dish)
    assign(dish, white)
    # Cut it into a bowl with a boolean
    bpy.ops.mesh.primitive_cube_add(size=1.2, location=(0, 0.85 - 0.42, 1.25 + 0.42))
    cutter = bpy.context.active_object
    cutter.rotation_euler = (math.radians(-45), 0, 0)
    mod = dish.modifiers.new("Bowl", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    bpy.context.view_layer.objects.active = dish
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # Antennas + beacon
    add_cyl("Whip.A", 0.015, 1.2, (0.35, -0.35, 1.3), (0.2, -0.2, 0), sat, alu, 8)
    add_cyl("Whip.B", 0.015, 1.0, (-0.35, -0.35, 1.25), (0.2, 0.2, 0), sat, alu, 8)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.06, location=(0.47, -0.47, 1.88))
    b = bpy.context.active_object
    b.name = "Beacon"
    b.parent = sat
    assign(b, beacon)

    return sat


# ----------------------------------------------------------------------------- orbit + world

ORBIT_R = EARTH_R * 1.35


def build_orbit_ring():
    bpy.ops.curve.primitive_bezier_circle_add(radius=ORBIT_R)
    ring = bpy.context.active_object
    ring.name = "OrbitPath"
    ring.data.bevel_depth = 0.012
    ring.data.resolution_u = 64
    ring.rotation_euler = (math.radians(62), 0, math.radians(20))
    glow = simple_material("OrbitGlow", (0, 0, 0), emission=(0.31, 0.89, 1.0), strength=6.0)
    ring.data.materials.append(glow)
    ring.visible_shadow = False
    return ring


def place_on_orbit(sat, ring, t):
    """Put the satellite at parameter t (0..1) around the orbit, telescope aimed at Earth."""
    a = t * 2 * math.pi
    local = Vector((ORBIT_R * math.cos(a), ORBIT_R * math.sin(a), 0))
    pos = ring.matrix_world @ local
    sat.location = pos
    down = (-pos).normalized()
    # Satellite's -Z (telescope) points at Earth
    sat.rotation_euler = down.to_track_quat("-Z", "Y").to_euler()


def build_world():
    world = bpy.data.worlds.new("Space")
    bpy.context.scene.world = world
    nt = world.node_tree
    N, L = nt.nodes, nt.links
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputWorld"); out.location = (600, 0)

    coord = N.new("ShaderNodeTexCoord"); coord.location = (-800, 0)
    vor = N.new("ShaderNodeTexVoronoi"); vor.location = (-600, 0)
    vor.inputs["Scale"].default_value = 400.0
    vor.feature = "F1"
    L.new(coord.outputs["Generated"], vor.inputs["Vector"])
    ramp = N.new("ShaderNodeValToRGB"); ramp.location = (-350, 0)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    ramp.color_ramp.elements[1].position = 0.06
    ramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    L.new(vor.outputs["Distance"], ramp.inputs["Fac"])

    bg = N.new("ShaderNodeBackground"); bg.location = (300, 0)
    bg.inputs["Strength"].default_value = 4.0
    L.new(ramp.outputs["Color"], bg.inputs["Color"])

    # Stars visible to camera only; keep lighting from the sun
    lp = N.new("ShaderNodeLightPath"); lp.location = (100, 200)
    dark = N.new("ShaderNodeBackground"); dark.location = (300, -150)
    dark.inputs["Color"].default_value = (0.002, 0.003, 0.006, 1)
    mix = N.new("ShaderNodeMixShader"); mix.location = (450, 0)
    L.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    L.new(dark.outputs["Background"], mix.inputs[1])
    L.new(bg.outputs["Background"], mix.inputs[2])
    L.new(mix.outputs["Shader"], out.inputs["Surface"])


def build_camera_and_sun(sat):
    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 32
    cam_data.clip_end = 1000
    cam = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam

    # Frame: satellite in the foreground, Earth's curved limb filling the lower frame
    up = sat.location.normalized()
    side = up.cross(Vector((0, 0, 1))).normalized()
    fwd = side.cross(up).normalized()
    cam.location = sat.location + up * 3.0 + side * 10.5 + fwd * 3.5
    target = sat.location.lerp(Vector((0, 0, 0)), 0.12)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()

    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = sat
    cam_data.dof.aperture_fstop = 11.0

    # Sun from over the camera's shoulder, raking across the planet so the terminator shows
    sun_data = bpy.data.lights.new("Sun", "SUN")
    sun_data.energy = 5.0
    sun_data.angle = math.radians(0.53)
    sun_data.color = (1.0, 0.96, 0.9)
    sun = bpy.data.objects.new("Sun", sun_data)
    bpy.context.collection.objects.link(sun)
    light_travel = -(side * 1.0 + up * 0.5 - fwd * 0.9).normalized()
    sun.rotation_euler = light_travel.to_track_quat("-Z", "Y").to_euler()
    return cam


def animate(sat, ring, earth, clouds, frames=240):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, frames
    for f in range(1, frames + 1, 4):
        place_on_orbit(sat, ring, 0.10 + 0.25 * (f - 1) / frames)
        sat.keyframe_insert("location", frame=f)
        sat.keyframe_insert("rotation_euler", frame=f)
    earth.rotation_euler = (0, 0, 0)
    earth.keyframe_insert("rotation_euler", frame=1)
    earth.rotation_euler = (0, 0, math.radians(8))
    earth.keyframe_insert("rotation_euler", frame=frames)
    clouds.rotation_euler = (0, 0, 0)
    clouds.keyframe_insert("rotation_euler", frame=1)
    clouds.rotation_euler = (0, 0, math.radians(11))
    clouds.keyframe_insert("rotation_euler", frame=frames)


# ----------------------------------------------------------------------------- main

def main():
    args = parse_args()
    scene = reset_scene()

    earth = build_earth()
    clouds = build_clouds()
    build_atmosphere()
    ring = build_orbit_ring()
    sat = build_satellite()
    place_on_orbit(sat, ring, 0.10)
    build_world()
    build_camera_and_sun(sat)
    if args.animate:
        animate(sat, ring, earth, clouds)

    w, h = (int(v) for v in args.res.lower().split("x"))
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.render.image_settings.file_format = "PNG"

    os.makedirs(args.out, exist_ok=True)
    blend_path = os.path.join(args.out, "spy_satellite.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print("saved", blend_path)

    if not args.no_render:
        scene.render.filepath = os.path.join(args.out, "spy_satellite.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", scene.render.filepath)


if __name__ == "__main__":
    main()
