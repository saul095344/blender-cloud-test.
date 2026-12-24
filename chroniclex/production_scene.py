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


def _rod(name, start, end, radius, material, vertices=10):
    a, b = Vector(start), Vector(end)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=(b - a).length, location=(a + b) / 2,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    return obj


def _stage_ground(cx, setting, stone, sand, water, wood, sandstone):
    if setting == "underwater":
        _cube("Silted seabed", (cx, 1.0, -0.25), (16, 18, 0.5), sand, 0.12)
        _cube("Blue-green water depth backdrop", (cx, 6.5, 4), (16, 0.4, 12), water)
    else:
        ground = sand if setting == "desert" else stone
        _cube(f"{setting} | dressed stone floor", (cx, 0.0, -0.22), (16, 18, 0.45), ground, 0.12)
        for index in range(18):
            x = cx + ((index * 37) % 121) / 16 - 3.8
            y = ((index * 23) % 67) / 10 - 3.2
            _cube(f"{setting} | hand-set floor stone {index}", (x, y, 0.025),
                  (0.65, 0.42, 0.08), sandstone if index % 4 == 0 else ground, 0.025,
                  rotation=(0, 0, (index % 5 - 2) * 0.035))
        wall_material = sandstone if setting in {"desert", "temple"} else wood
        _cube(f"{setting} | deep background wall", (cx, 4.0, 3.8), (14, 0.5, 8), wall_material, 0.08)
        for index in range(7):
            x = cx - 5.4 + index * 1.8
            _cube(f"{setting} | background pilaster {index}", (x, 3.68, 3.8),
                  (0.13, 0.16, 7.0), stone if setting not in {"desert", "temple"} else sandstone, 0.025)
        for index in range(4):
            _cube(f"{setting} | wall cross-beam {index}",
                  (cx, 3.65, 1.6 + index * 1.35), (13.5, 0.18, 0.13), wood, 0.025)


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
    kelp = _material("Underwater | kelp green", (0.08, 0.31, 0.20), roughness=0.55)
    for index in range(7):
        x = cx - 5.6 + index * 1.75
        height = 0.9 + (index % 3) * 0.38
        seaweed = _rod(
            f"Underwater | swaying kelp {index}",
            (x, 0.7, 0.0),
            (x + 0.18, 0.65, height),
            0.055,
            kelp,
            vertices=8,
        )
        seaweed.rotation_euler.y = -0.18
        seaweed.keyframe_insert("rotation_euler", frame=frame_start)
        seaweed.rotation_euler.y = 0.22
        seaweed.keyframe_insert("rotation_euler", frame=frame_start + max(2, (frame_end - frame_start) // 2))
        seaweed.rotation_euler.y = -0.12
        seaweed.keyframe_insert("rotation_euler", frame=frame_end)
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
    for index in range(12):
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
    _cube("Mechanic's carved oak workbench", (cx, 0.55, 0.83), (5.0, 1.45, 0.24), wood, 0.08)
    for xoff in (-2.15, 2.15):
        for yoff in (-0.4, 0.4):
            _cube("Workbench leg", (cx + xoff, 0.5 + yoff, 0.42), (0.18, 0.18, 0.9), wood, 0.03)
    for xoff in (-1.65, -0.82, 0.82, 1.65):
        _cube("Workbench brass inlay", (cx + xoff, -0.205, 0.96), (0.045, 0.025, 0.06), bronze, 0.012)
    _cube("Workshop wall-mounted oak shelf", (cx, 2.65, 2.35), (6.2, 0.42, 0.16), wood, 0.04)
    for index in range(6):
        x = cx - 2.45 + index * 0.98
        _cube(f"Workshop tool rack | peg {index}", (x, 2.38, 2.95), (0.08, 0.08, 0.95), bronze, 0.02)
        tool = _material(f"Workshop tool handle {index}", (0.25, 0.11, 0.045))
        _rod(f"Workshop tool | wooden handle {index}", (x, 2.31, 2.8), (x, 2.31, 3.25), 0.055, tool, vertices=8)
    for side in (-1, 1):
        _cube("Workshop masonry pier", (cx + side * 4.8, 3.5, 3.0), (0.75, 0.62, 6.2), stone, 0.06)
    for index, (xoff, radius, teeth) in enumerate(((-1.35, 0.7, 18), (0.0, 0.95, 24), (1.35, 0.55, 14))):
        gear = props.gear(f"Bronze gear {index}", (cx + xoff, -0.48, 1.06), teeth, radius, 0.10, bronze)
        gear.rotation_euler[0] = math.pi / 2
        gear.rotation_euler[1] = 0
        gear.rotation_euler[2] = 0.04 if index % 2 else -0.035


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
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.035, 0.07, 0.09, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.32

    stone = _material("Weathered limestone", (0.34, 0.32, 0.28))
    sand = _material("Seafloor silt and sand", (0.27, 0.23, 0.17))
    sandstone = _material("Sun-worn sandstone", (0.56, 0.37, 0.20))
    wood = _material("Dark historic timber", (0.14, 0.075, 0.035))
    bronze = _material("Aged bronze mechanism", (0.42, 0.23, 0.075), roughness=0.34, metallic=0.72)
    clay = _material("Terracotta amphora", (0.47, 0.20, 0.11), roughness=0.83)
    water = _material("Underwater backdrop", (0.025, 0.13, 0.17), roughness=0.58)
    rng = random.Random(72)

    camera_data = bpy.data.cameras.new("ChronicleX vertical tracking camera")
    camera_data.lens = 45
    camera_data.sensor_fit = "VERTICAL"
    camera_data.sensor_height = 36
    camera = bpy.data.objects.new("ChronicleX vertical tracking camera", camera_data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.dof.use_dof = False

    render_start = int(plan.get("render_start_frame", 1))
    render_end = int(plan.get("render_end_frame", plan["frame_count"]))
    active_shots = [
        (index, shot) for index, shot in enumerate(plan["scenes"])
        if int(shot["end_frame"]) >= render_start and int(shot["start_frame"]) <= render_end
    ]
    for index, shot in active_shots:
        cx = float(index * 20)
        setting = shot.get("setting", "historical_site")
        start = int(shot["start_frame"])
        end = max(start + 1, int(shot["end_frame"]))
        _stage_ground(cx, setting, stone, sand, water, wood, sandstone)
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

        underwater = setting == "underwater"
        key_color = (0.50, 0.78, 1.0) if underwater else (1.0, 0.68, 0.38)
        fill_color = (0.18, 0.56, 0.76) if underwater else (0.52, 0.70, 1.0)
        for name, location, energy, size, color, target in (
            ("warm key", (cx - 3.4, -4.8, 7.1), 1050, 5.2, key_color, (cx, 0.1, 1.55)),
            ("soft fill", (cx + 3.1, -3.0, 4.3), 520, 4.2, fill_color, (cx, 0.0, 1.7)),
            ("silhouette rim", (cx + 0.4, 2.4, 5.6), 850, 3.2, (0.80, 0.72, 0.48), (cx, -0.3, 1.7)),
        ):
            bpy.ops.object.light_add(type="AREA", location=location)
            light = bpy.context.object
            light.name = f"Shot {index + 1} | {name}"
            light.data.energy = energy
            light.data.shape = "DISK"
            light.data.size = size
            light.data.color = color
            _look_at(light, target)

        artifact = props.gear(
            f"Featured historical artifact {index}", (cx - 0.05, -1.05, 0.97), 20, 0.72, 0.12, bronze,
        )
        artifact.rotation_euler[0] = math.pi / 2
        artifact.rotation_euler[2] = rng.uniform(-0.2, 0.2)
        artifact.keyframe_insert("rotation_euler", frame=start)
        artifact.rotation_euler[1] = math.pi * 2
        artifact.keyframe_insert("rotation_euler", frame=end)
        interactive = shot.get("action") in {"reach", "discover", "inspect", "grab", "lift", "carry"}
        artifact.location.z = 0.90 if interactive else 1.05
        artifact.keyframe_insert("location", frame=start)
        if interactive:
            contact_frame = start + max(2, round((end - start) * 0.60))
            artifact.location.z = 1.0
            artifact.keyframe_insert("location", frame=contact_frame)
        artifact.location.z = 1.45 if interactive else 1.05
        artifact.keyframe_insert("location", frame=end)

        hero_accessory = "diver" if setting == "underwater" else "explorer"
        hero = ChronicleCharacter(
            f"ChronicleX explorer {index}", (cx - 0.95, -2.0, 0),
            outfit=(0.075, 0.30, 0.40) if underwater else (0.46, 0.19, 0.075),
            scale=1.0, accessory=hero_accessory,
        )
        partner = ChronicleCharacter(
            f"ChronicleX companion {index}", (cx + 1.0, -1.95, 0),
            outfit=(0.77, 0.38, 0.08), scale=0.92,
            accessory="diver" if underwater else "explorer",
        )
        action = shot.get("action", "gesture")
        emotion = shot.get("emotion", "curious")
        hero.animate(start, end, action, emotion, index=0, fps=int(plan["fps"]), partner=partner)
        partner.animate(start, end, "react" if action in {"discover", "reach"} else "gesture",
                        "shock" if action in {"discover", "reach"} else "curiosity",
                        index=1, fps=int(plan["fps"]), partner=hero)

        for frame, dolly, distance, height in (
            (start, -0.42, 9.0, 3.45),
            (end, 0.12, 7.8, 3.0),
        ):
            camera.location = (cx + dolly, -distance, height)
            _look_at(camera, (cx + dolly * 0.25, -0.2, 1.78))
            camera.keyframe_insert("location", frame=frame)
            camera.keyframe_insert("rotation_euler", frame=frame)
        camera.data.lens = 46 if action in {"discover", "reach", "inspect"} else 43
        camera.data.keyframe_insert("lens", frame=start)
        camera.data.lens = 54
        camera.data.keyframe_insert("lens", frame=end)

    if plan.get("render_engine", "BLENDER_EEVEE_NEXT") == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = int(plan.get("samples", 24))
        scene.cycles.max_bounces = 3
        scene.cycles.diffuse_bounces = 1
        scene.cycles.glossy_bounces = 1
        scene.cycles.transmission_bounces = 0
        scene.cycles.transparent_max_bounces = 0
        try:
            scene.cycles.use_adaptive_sampling = True
            scene.cycles.adaptive_threshold = 0.03
        except Exception:
            pass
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
