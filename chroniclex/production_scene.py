"""Build animated ChronicleX historical shots in a single resumable Blender scene."""

from __future__ import annotations

import math
import random

import bpy
from mathutils import Vector

from . import props
from . import rig
from .rig import ChronicleCharacter, _material


PALETTE = {
    "underwater": (0.035, 0.24, 0.28),
    "desert": (0.48, 0.28, 0.12),
    "workshop": (0.18, 0.14, 0.11),
    "battlefield": (0.23, 0.20, 0.17),
    "city": (0.30, 0.25, 0.19),
    "temple": (0.40, 0.31, 0.20),
    "historical_site": (0.30, 0.29, 0.26),
}


def _cube(name, location, dimensions, material, bevel=0.0, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        modifier = obj.modifiers.new("Soft worn edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
    return obj


def _sphere(name, location, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    return obj


def _rod(name, start, end, radius, material):
    a, b = Vector(start), Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=10, radius=radius, depth=(b - a).length, location=(a + b) / 2,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    return obj


def _stage_ground(cx, setting, stone, sand, water):
    if setting == "underwater":
        _cube("Silted seabed", (cx, 1.0, -0.25), (16, 18, 0.5), sand, 0.12)
        floor = _material("Deep water floor", (0.015, 0.11, 0.14), roughness=0.5)
        _cube("Water depth backdrop", (cx, 6, 4), (16, 0.5, 10), floor)
    else:
        _cube(f"{setting} | stone ground", (cx, 0, -0.22), (16, 16, 0.45), stone, 0.12)
        for index in range(24):
            x = cx + ((index * 37) % 121) / 16 - 3.8
            y = ((index * 23) % 67) / 10 - 3.2
            _cube(f"{setting} paving stone {index}", (x, y, 0.025),
                  (0.65, 0.42, 0.08), sand if index % 4 == 0 else stone, 0.025,
                  rotation=(0, 0, (index % 5 - 2) * 0.035))


def _build_underwater(cx, stone, bronze, clay, frame_start, frame_end):
    timber = _material("Wreck | waterlogged oak", (0.17, 0.095, 0.045))
    algae = _material("Wreck | algae", (0.06, 0.22, 0.15), roughness=0.55)
    _rod("Broken keel", (cx - 6, 1.8, 0.35), (cx + 6, 1.8, 0.45), 0.23, timber)
    for index in range(11):
        x = cx - 5.7 + index * 1.13
        height = 2.1 + 0.35 * math.sin(index * 2.0)
        _rod(f"Ancient hull rib {index}", (x, 1.8, 0.3), (x + 0.05, 0.1, height), 0.14, timber)
        _rod(f"Broken hull plank {index}", (x, 0.05, height - 0.34),
             (x + 0.8, 0.05, height - 0.37), 0.075, algae if index % 3 == 0 else timber)
    for index in range(5):
        props.amphora(
            f"Shipwreck amphora {index}", (cx - 3.6 + index * 1.25, -0.3 + index % 2 * 0.4, 0.05),
            (0.1 + index * 0.08, 0.0, index * 0.8), 0.75 + index % 2 * 0.12,
            clay, seed=40 + index,
        )
    fish_mat = _material("Silver fish scales", (0.24, 0.55, 0.62), metallic=0.3)
    fin_mat = _material("Silver fish fins", (0.12, 0.34, 0.42))
    for index in range(3):
        fish = props.fish_mesh(
            f"Swimming fish {index}", (cx - 3 + index * 2.0, 2.2, 3.2 + 0.45 * index),
            0.8, fish_mat, fin_mat, Vector((1, 0, 0)), seed=index,
        )
        for frame, shift in ((frame_start, -0.8), (frame_end, 0.8)):
            fish.location.x = cx - 3 + index * 2.0 + shift
            fish.keyframe_insert("location", frame=frame)
    for index in range(20):
        x = cx + ((index * 29) % 91) / 10 - 4.5
        y = 2.7 + ((index * 17) % 18) / 10
        z = 0.4 + (index % 6) * 0.55
        bubble = _sphere(f"Rising air bubble {index}", (x, y, z), (0.045, 0.045, 0.06), WHITE_MIST)
        bubble.keyframe_insert("location", frame=frame_start)
        bubble.location.z += 0.9 + (index % 4) * 0.12
        bubble.keyframe_insert("location", frame=frame_end)


def _build_desert(cx, sandstone, bronze):
    for side in (-1, 1):
        for row in range(3):
            x = cx + side * (4.8 + row * 0.2)
            _cube(f"Sunken sandstone wall {side} {row}", (x, 1.5 + row * 0.15, 2.1),
                  (1.0, 3.3, 4.2), sandstone, 0.08)
        for index in range(4):
            x = cx + side * (2.9 + index * 0.18)
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.42, depth=2.7, location=(x, 0.2, 1.35))
            bpy.context.object.name = "Carved temple column"
            bpy.context.object.data.materials.append(sandstone)
            _cube("Column capital", (x, 0.2, 2.74), (1.1, 1.1, 0.24), bronze if index == 0 else sandstone, 0.05)


def _build_workshop(cx, stone, wood, bronze):
    _cube("Mechanic's heavy oak workbench", (cx, 0.5, 0.9), (5.0, 1.4, 0.22), wood, 0.08)
    for xoff in (-2.15, 2.15):
        for yoff in (-0.4, 0.4):
            _cube("Workbench leg", (cx + xoff, 0.5 + yoff, 0.42), (0.18, 0.18, 0.9), wood, 0.03)
    for index, (xoff, radius, teeth) in enumerate(((-1.35, 0.7, 18), (0.0, 0.95, 24), (1.35, 0.55, 14))):
        gear = props.gear(f"Bronze gear {index}", (cx + xoff, -0.48, 1.06), teeth, radius, 0.10, bronze)
        gear.rotation_euler[0] = math.pi / 2
        gear.rotation_euler[1] = 0


def _build_city(cx, stone, wood):
    for side in (-1, 1):
        _cube("Historic street facade", (cx + side * 5.1, 1.9, 2.7), (3.4, 2.0, 5.4), stone, 0.07)
        for level in range(2):
            for bay in range(2):
                _cube("Shadowed timber window", (cx + side * 5.1, 0.84, 1.6 + level * 1.8 + bay * 0.12),
                      (0.72, 0.1, 0.95), wood, 0.03)


def _build_temple(cx, sandstone, bronze):
    _build_desert(cx, sandstone, bronze)
    _cube("Ancient altar", (cx, 1.0, 0.65), (2.3, 1.3, 1.25), sandstone, 0.07)
    for index in range(8):
        _cube("Carved altar relief", (cx - 0.75 + index * 0.21, 0.31, 0.8),
              (0.08, 0.06, 0.45), bronze, 0.015)


WHITE_MIST = _material("Airborne salt and dust", (0.72, 0.83, 0.81), roughness=0.95)


def _look_at(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def build_production(plan):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rig.refresh_materials()
    global WHITE_MIST
    WHITE_MIST = _material("Airborne salt and dust", (0.72, 0.83, 0.81), roughness=0.95)
    scene = bpy.context.scene
    scene.render.resolution_x = int(plan["width"])
    scene.render.resolution_y = int(plan["height"])
    scene.render.resolution_percentage = 100
    scene.render.fps = int(plan["fps"])
    scene.frame_start = 1
    scene.frame_end = int(plan["frame_count"])
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.quality = 90
    scene.render.film_transparent = False

    world = bpy.data.worlds.new("ChronicleX | historical atmosphere")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.025, 0.045, 0.07, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32

    stone = _material("Weathered limestone", (0.34, 0.32, 0.28))
    sand = _material("Seafloor silt and sand", (0.27, 0.23, 0.17))
    sandstone = _material("Sun-worn sandstone", (0.56, 0.37, 0.20))
    wood = _material("Dark historic timber", (0.14, 0.075, 0.035))
    bronze = _material("Aged bronze mechanism", (0.42, 0.23, 0.075), roughness=0.34, metallic=0.72)
    clay = _material("Terracotta amphora", (0.47, 0.20, 0.11), roughness=0.83)
    water = _material("Underwater backdrop", (0.025, 0.13, 0.17))
    _ = water
    rng = random.Random(72)

    bpy.ops.object.light_add(type="SUN", location=(0, -7, 14))
    sun = bpy.context.object
    sun.name = "Warm cinematic key"
    sun.data.energy = 1.4
    sun.data.angle = math.radians(14)
    sun.rotation_euler = (math.radians(27), math.radians(-20), math.radians(-32))

    bpy.ops.object.light_add(type="AREA", location=(0, -5, 8))
    fill = bpy.context.object
    fill.name = "Cool underwater fill"
    fill.data.energy = 1500
    fill.data.shape = "DISK"
    fill.data.size = 9

    camera_data = bpy.data.cameras.new("ChronicleX vertical tracking camera")
    camera_data.lens = 48
    camera_data.sensor_fit = "VERTICAL"
    camera_data.sensor_height = 36
    camera = bpy.data.objects.new("ChronicleX vertical tracking camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.dof.use_dof = False

    for index, shot in enumerate(plan["scenes"]):
        cx = float(index * 20)
        setting = shot.get("setting", "historical_site")
        start = int(shot["start_frame"])
        end = max(start + 1, int(shot["end_frame"]))
        _stage_ground(cx, setting, stone, sand, water)
        if setting == "underwater":
            _build_underwater(cx, stone, bronze, clay, start, end)
        elif setting == "desert":
            _build_desert(cx, sandstone, bronze)
        elif setting == "workshop":
            _build_workshop(cx, stone, wood, bronze)
        elif setting == "city":
            _build_city(cx, stone, wood)
        elif setting == "temple":
            _build_temple(cx, sandstone, bronze)
        elif setting == "battlefield":
            for side in (-1, 1):
                _cube("Broken defensive wall", (cx + side * 4.6, 1.5, 1.0), (1.1, 3.5, 2.0), stone, 0.06)
                _rod("Dropped spear", (cx + side * 2.0, -1.0, 0.05), (cx + side * 2.9, -0.5, 1.7), 0.045, wood)
        else:
            _build_temple(cx, sandstone, bronze)

        bpy.ops.object.light_add(type="AREA", location=(cx - 3.2, -5.0, 7.5))
        stage_key = bpy.context.object
        stage_key.name = f"Shot {index + 1} | warm softbox"
        stage_key.data.energy = 1250
        stage_key.data.shape = "DISK"
        stage_key.data.size = 6.0
        _look_at(stage_key, (cx, 0.0, 1.4))

        artifact = props.gear(
            f"Featured historical artifact {index}", (cx + 0.2, -0.2, 1.05), 20, 0.75, 0.12, bronze,
        )
        artifact.rotation_euler[0] = math.pi / 2
        artifact.rotation_euler[2] = rng.uniform(-0.2, 0.2)
        artifact.keyframe_insert("rotation_euler", frame=start)
        artifact.rotation_euler[1] = math.pi * 2
        artifact.keyframe_insert("rotation_euler", frame=end)
        interactive = shot.get("action") in {"reach", "discover", "inspect"}
        artifact.location.z = 0.7 if interactive else 1.05
        artifact.keyframe_insert("location", frame=start)
        artifact.location.z = 1.55 if interactive else 1.05
        artifact.keyframe_insert("location", frame=end)

        hero = ChronicleCharacter(
            f"ChronicleX explorer {index}", (cx - 1.3, -1.9, 0),
            outfit=(0.10, 0.25, 0.35), scale=1.18,
        )
        partner = ChronicleCharacter(
            f"ChronicleX companion {index}", (cx + 1.35, -1.75, 0),
            outfit=(0.37, 0.18, 0.08), scale=1.05,
        )
        action = shot.get("action", "gesture")
        emotion = shot.get("emotion", "curious")
        hero.animate(start, end, action, emotion, index=0)
        partner.animate(start, end, "react" if action in {"discover", "reach"} else "gesture",
                        "awe" if action in {"discover", "reach"} else "curious", index=1)

        for frame, dolly, height in (
            (start, -1.2, 4.2),
            (end, 0.25, 3.65),
        ):
            camera.location = (cx + dolly, -13.6, height)
            _look_at(camera, (cx + dolly * 0.25, -0.1, 1.75))
            camera.keyframe_insert("location", frame=frame)
            camera.keyframe_insert("rotation_euler", frame=frame)
        camera.data.lens = 43 if action in {"discover", "reach", "inspect"} else 48
        camera.data.keyframe_insert("lens", frame=start)
        camera.data.lens = 52
        camera.data.keyframe_insert("lens", frame=end)

    if plan.get("render_engine", "BLENDER_EEVEE_NEXT") == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = int(plan.get("samples", 24))
        try:
            import _cycles
            oidn_available = bool(getattr(_cycles, "with_openimagedenoise", False))
        except Exception:
            oidn_available = False
        scene.cycles.use_denoising = oidn_available
        if oidn_available:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        else:
            print("::warning::OpenImageDenoise is unavailable; Cycles output will not be denoised.")
    else:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.filepath = "//frames/frame_"
    scene.render.use_file_extension = True
    scene.render.threads_mode = "AUTO"
    try:
        scene.eevee.taa_render_samples = int(plan.get("samples", 32))
        scene.eevee.use_gtao = True
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    scene.world.color = (0.035, 0.05, 0.07)
    return scene
