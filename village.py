import math
import os
import random
from pathlib import Path

import bpy
from mathutils import Vector


random.seed(12)


def material(name, color, roughness=0.85):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


grass = material("Meadow | deep green", (0.12, 0.23, 0.10))
road_stone = material("Road | weathered grey", (0.34, 0.34, 0.31))
stone_light = material("Road | pale stone", (0.43, 0.41, 0.36))
foundation = material("House | fieldstone", (0.30, 0.28, 0.24))
wood = material("Timber | dark oak", (0.19, 0.085, 0.035))
door_wood = material("Door | oak", (0.30, 0.14, 0.055))
roof = material("Roof | terracotta", (0.34, 0.095, 0.045))
roof_alt = material("Roof | sun-faded tiles", (0.43, 0.14, 0.065))
plaster = material("Walls | warm lime plaster", (0.67, 0.53, 0.36))
plaster_light = material("Walls | pale ochre", (0.72, 0.61, 0.43))
window_dark = material("Windows | shadow", (0.045, 0.035, 0.025))
glass = material("Windows | amber glass", (0.44, 0.25, 0.09), 0.3)
leaf_dark = material("Foliage | deep green", (0.055, 0.16, 0.055))
leaf_light = material("Foliage | sunlit green", (0.13, 0.25, 0.075))
water = material("Well | dark water", (0.055, 0.13, 0.15), 0.25)


def cube(name, location, dimensions, mat, bevel=0, rotation=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    obj.rotation_euler = rotation
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    if bevel:
        modifier = obj.modifiers.new("Worn softened edges", "BEVEL")
        modifier.width = bevel
        modifier.segments = 2
    return obj


def local_point(origin, yaw, x, y, z):
    return (
        origin[0] + x * math.cos(yaw) - y * math.sin(yaw),
        origin[1] + x * math.sin(yaw) + y * math.cos(yaw),
        z,
    )


def local_cube(name, origin, yaw, x, y, z, dimensions, mat, bevel=0,
               pitch=0):
    return cube(
        name,
        local_point(origin, yaw, x, y, z),
        dimensions,
        mat,
        bevel,
        (pitch, 0, yaw),
    )


def terrain_height(x, y):
    return (
        0.11 * math.sin(x * 0.36) * math.cos(y * 0.29)
        + 0.14 * math.sin(y * 0.24 + x * 0.13)
        + 0.62 * math.exp(-((x - 10) ** 2 + (y - 10) ** 2) / 42)
        + 0.48 * math.exp(-((x + 11) ** 2 + (y - 9) ** 2) / 36)
    )


def create_terrain():
    count = 51
    extent = 18
    vertices = []
    faces = []
    for row in range(count):
        y = -extent + 2 * extent * row / (count - 1)
        for col in range(count):
            x = -extent + 2 * extent * col / (count - 1)
            vertices.append((x, y, terrain_height(x, y)))
    for row in range(count - 1):
        for col in range(count - 1):
            a = row * count + col
            faces.append((a, a + 1, a + count + 1, a + count))
    mesh = bpy.data.meshes.new("Rolling meadow mesh")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(grass)
    ground = bpy.data.objects.new("Gently rolling village meadow", mesh)
    bpy.context.collection.objects.link(ground)
    solidify = ground.modifiers.new("Earth beneath the grass", "SOLIDIFY")
    solidify.thickness = 0.6


def make_house(x, y, scale, yaw, wall_mat, name):
    ground_z = terrain_height(x, y)
    origin = (x, y, ground_z)
    width = 3.0 * scale
    depth = 2.7 * scale
    eaves = 2.25 * scale
    rise = 0.95 * scale
    overhang = 0.22 * scale
    half_w = width / 2
    half_d = depth / 2

    vertices = [
        (-half_w, -half_d, 0), (half_w, -half_d, 0),
        (half_w, half_d, 0), (-half_w, half_d, 0),
        (-half_w, -half_d, eaves), (half_w, -half_d, eaves),
        (half_w, half_d, eaves), (-half_w, half_d, eaves),
        (-half_w, 0, eaves + rise), (half_w, 0, eaves + rise),
    ]
    faces = [
        (0, 1, 5, 4), (1, 2, 6, 5, 9), (2, 3, 7, 6),
        (3, 0, 4, 7, 8), (0, 3, 2, 1),
    ]
    mesh = bpy.data.meshes.new(name + " plaster and gables")
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(wall_mat)
    walls = bpy.data.objects.new(name + " plaster walls", mesh)
    bpy.context.collection.objects.link(walls)
    walls.location = origin
    walls.rotation_euler[2] = yaw

    local_cube(name + " stone plinth", origin, yaw, 0, 0, 0.20 * scale,
               (width + 0.12, depth + 0.12, 0.40 * scale), foundation, 0.04)

    pitch = math.atan2(rise, half_d)
    for side in (-1, 1):
        roof_y = side * (half_d / 2 + overhang / 2)
        roof_z = eaves + rise / 2 + 0.08 * scale
        panel = local_cube(
            name + " sloped roof",
            origin, yaw, 0, roof_y, roof_z,
            (width + 2 * overhang, math.hypot(half_d, rise) + 0.20, 0.13 * scale),
            roof, 0.025, -side * pitch,
        )
        panel.data.materials.append(roof_alt)

        rows = 6
        columns = max(5, int(7 * scale))
        for row in range(rows):
            distance = (row + 0.5) * (half_d / rows)
            tile_y = side * (half_d - distance * math.cos(pitch))
            tile_z = eaves + distance * math.sin(pitch) + 0.13 * scale
            for col in range(columns):
                tile_x = -half_w + (col + 0.5) * width / columns
                tile_x += (row % 2) * width / columns * 0.5
                local_cube(
                    name + " handmade roof tile",
                    origin, yaw, tile_x, tile_y, tile_z,
                    (width / columns * 0.92, half_d / rows * 0.96, 0.045 * scale),
                    roof_alt if random.random() < 0.17 else roof,
                    0.015 * scale, -side * pitch,
                )

    front_y = -half_d - 0.075 * scale
    door_w = 0.67 * scale
    local_cube(name + " oak door", origin, yaw, 0, front_y, 0.88 * scale,
               (door_w, 0.12 * scale, 1.76 * scale), door_wood, 0.035 * scale)
    local_cube(name + " door lintel", origin, yaw, 0, front_y - 0.02,
               1.80 * scale, (0.92 * scale, 0.15 * scale, 0.13 * scale),
               wood, 0.025 * scale)
    for side in (-1, 1):
        local_cube(name + " doorway post", origin, yaw, side * 0.43 * scale,
                   front_y - 0.02, 0.92 * scale,
                   (0.12 * scale, 0.15 * scale, 1.86 * scale), wood,
                   0.025 * scale)

        wx = side * 0.94 * scale
        local_cube(name + " shadowed window", origin, yaw, wx, front_y, 1.48 * scale,
                   (0.49 * scale, 0.10 * scale, 0.57 * scale), window_dark)
        local_cube(name + " amber window", origin, yaw, wx, front_y - 0.06,
                   1.48 * scale, (0.32 * scale, 0.035 * scale, 0.39 * scale), glass)
        for frame_x in (-0.25, 0.25):
            local_cube(name + " window frame", origin, yaw,
                       wx + frame_x * scale, front_y - 0.10, 1.48 * scale,
                       (0.07 * scale, 0.09 * scale, 0.66 * scale), wood)
        local_cube(name + " window crossbar", origin, yaw, wx, front_y - 0.11,
                   1.48 * scale, (0.51 * scale, 0.09 * scale, 0.065 * scale), wood)
        for shutter in (-1, 1):
            local_cube(name + " wooden shutter", origin, yaw,
                       wx + shutter * 0.38 * scale, front_y - 0.06,
                       1.48 * scale, (0.16 * scale, 0.10 * scale, 0.57 * scale),
                       door_wood)

    for beam_x in (-half_w * 0.82, half_w * 0.82):
        local_cube(name + " front timber upright", origin, yaw, beam_x,
                   -half_d - 0.09, eaves / 2,
                   (0.13 * scale, 0.16 * scale, eaves), wood, 0.02 * scale)
    for beam_z in (0.35 * scale, eaves - 0.12 * scale):
        local_cube(name + " front crossbeam", origin, yaw, 0,
                   -half_d - 0.09, beam_z,
                   (width, 0.16 * scale, 0.13 * scale), wood, 0.02 * scale)
    for side in (-1, 1):
        local_cube(name + " gable brace", origin, yaw, side * 0.48 * scale,
                   -half_d - 0.09, eaves + 0.35 * scale,
                   (1.05 * scale, 0.13 * scale, 0.11 * scale), wood,
                   0.015 * scale, side * math.radians(35))

    chimney_x = half_w * 0.55
    chimney_y = side * 0.08
    chimney_height = 1.05 * scale
    local_cube(name + " stone chimney", origin, yaw, chimney_x, chimney_y,
               eaves + rise + chimney_height / 2,
               (0.48 * scale, 0.48 * scale, chimney_height), foundation, 0.03)
    local_cube(name + " chimney cap", origin, yaw, chimney_x, chimney_y,
               eaves + rise + chimney_height,
               (0.60 * scale, 0.60 * scale, 0.14 * scale), road_stone, 0.025)


def road_y(x):
    return -2.0 + 1.15 * math.sin(x * 0.17)


def create_road():
    for step in range(43):
        x = -16 + step * 0.76
        y = road_y(x)
        angle = math.atan2(road_y(x + 0.05) - road_y(x - 0.05), 0.1)
        for lane in (-1, 0, 1):
            offset = lane * 0.58 + random.uniform(-0.09, 0.09)
            stone_x = x - math.sin(angle) * offset
            stone_y = y + math.cos(angle) * offset
            z = terrain_height(stone_x, stone_y) + 0.07
            mat = stone_light if random.random() < 0.16 else road_stone
            block = cube(
                "Hand-set road cobble",
                (stone_x, stone_y, z),
                (random.uniform(0.58, 0.77), random.uniform(0.40, 0.54), 0.14),
                mat, 0.07, (0, 0, angle + random.uniform(-0.12, 0.12)),
            )
            block.rotation_euler[0] = random.uniform(-0.025, 0.025)


def create_tree(x, y, scale):
    z = terrain_height(x, y)
    height = random.uniform(1.7, 2.5) * scale
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=9, radius=0.16 * scale, depth=height,
        location=(x, y, z + height / 2),
    )
    trunk = bpy.context.object
    trunk.name = "Ancient tree | oak trunk"
    trunk.data.materials.append(wood)
    crown_z = z + height + 0.65 * scale
    for _ in range(4):
        offset = (random.uniform(-0.43, 0.43) * scale,
                  random.uniform(-0.38, 0.38) * scale,
                  random.uniform(-0.22, 0.45) * scale)
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=2,
            radius=random.uniform(0.68, 0.95) * scale,
            location=(x + offset[0], y + offset[1], crown_z + offset[2]),
        )
        canopy = bpy.context.object
        canopy.name = "Leafy oak canopy"
        canopy.scale = (1.0, 0.92, 0.86)
        canopy.data.materials.append(leaf_light if random.random() < 0.3 else leaf_dark)


def create_well():
    x, y = 1.0, 1.25
    z = terrain_height(x, y)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=12, radius=0.82, depth=0.72, location=(x, y, z + 0.4)
    )
    well = bpy.context.object
    well.name = "Village well | stone ring"
    well.data.materials.append(foundation)
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=24, radius=0.62, depth=0.05, location=(x, y, z + 0.79)
    )
    bpy.context.object.name = "Still water in the village well"
    bpy.context.object.data.materials.append(water)
    for dx in (-0.65, 0.65):
        cube("Well timber support", (x + dx, y, z + 1.35),
             (0.14, 0.16, 1.75), wood)
    cube("Well crossbeam", (x, y, z + 2.16), (1.55, 0.16, 0.16), wood)
    cube("Well roof", (x, y, z + 2.55), (1.9, 1.45, 0.14), roof, 0.04)


def look_at(obj, point):
    direction = Vector(point) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.cameras, bpy.data.lights):
    for datablock in list(datablocks):
        if datablock.users == 0:
            datablocks.remove(datablock)

create_terrain()
create_road()

house_specs = [
    (-7.0, 4.1, 1.12, -0.10, plaster, "The Miller's Cottage"),
    (-2.8, 6.5, 0.92, 0.06, plaster_light, "The Village Baker"),
    (4.7, 4.0, 1.08, -0.08, plaster, "The Old Alehouse"),
    (-8.0, -5.0, 0.94, 0.12, plaster_light, "The Shepherd's Home"),
    (7.5, -4.7, 1.02, -0.10, plaster, "The Woodcutter's House"),
]
for spec in house_specs:
    make_house(*spec)

create_well()

tree_positions = [
    (-14, -8), (-12, -2), (-13, 5), (-11, 12), (-8, 12),
    (-4, -10), (-1, -8), (3, -10), (10, -9), (12, -5),
    (13, 1), (12, 7), (9, 12), (5, 12), (0, 11),
    (-15, 9), (15, 10), (15, -1), (-10, -10), (10, 10),
]
for tree_x, tree_y in tree_positions:
    create_tree(tree_x, tree_y, random.uniform(0.78, 1.18))

for i in range(32):
    x = random.uniform(-15, 15)
    y = random.uniform(-13, 13)
    if abs(y - road_y(x)) < 2.2 or any(
        (x - hx) ** 2 + (y - hy) ** 2 < 11 for hx, hy, *_ in house_specs
    ):
        continue
    z = terrain_height(x, y)
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=1, radius=random.uniform(0.13, 0.34),
        location=(x, y, z + 0.1),
    )
    bpy.context.object.name = "Meadow fieldstone"
    bpy.context.object.data.materials.append(foundation)

bpy.ops.object.light_add(type="SUN", location=(0, -8, 15))
sun = bpy.context.object
sun.name = "Late afternoon sunlight"
sun.data.energy = 2.0
sun.data.angle = math.radians(18)
sun.rotation_euler = (math.radians(28), math.radians(-24), math.radians(-32))

bpy.ops.object.light_add(type="AREA", location=(-7, -10, 12))
fill = bpy.context.object
fill.name = "Soft warm sky fill"
fill.data.energy = 950
fill.data.shape = "DISK"
fill.data.size = 10
look_at(fill, (0, 0, 1))

scene = bpy.context.scene
if scene.world is None:
    scene.world = bpy.data.worlds.new("Village twilight sky")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes.get("Background")
background.inputs["Color"].default_value = (0.20, 0.28, 0.40, 1)
background.inputs["Strength"].default_value = 0.45

bpy.ops.object.camera_add(location=(20, -27, 19))
camera = bpy.context.object
camera.name = "Cinematic village overlook"
look_at(camera, (0, 0, 1.8))
camera.data.lens = 42
scene.camera = camera

try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 75
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    scene.view_settings.view_transform = "Standard"

output_dir = Path(os.environ.get("GITHUB_WORKSPACE", Path.cwd())).resolve()
project_path = output_dir / "village.blend"
render_path = output_dir / "village.png"
scene.render.filepath = str(render_path)
bpy.ops.wm.save_as_mainfile(filepath=str(project_path))
bpy.ops.render.render(write_still=True)
print("Medieval village render complete:", render_path)
