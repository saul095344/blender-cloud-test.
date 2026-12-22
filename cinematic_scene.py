import bpy
import math
import random
import os
from mathutils import Vector

# ============================================================
# CHRONICLEX - CINEMATIC MEDIEVAL STREET TEST
# Blender background / GitHub Actions compatible
# ============================================================

random.seed(27)

OUTPUT_DIR = os.environ.get("GITHUB_WORKSPACE", os.getcwd())
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ---------- RESET ----------

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

for datablocks in (
    bpy.data.meshes,
    bpy.data.curves,
    bpy.data.materials,
    bpy.data.cameras,
    bpy.data.lights,
):
    pass

# ---------- MATERIALS ----------

def make_mat(name, color, roughness=0.8, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat

stone = make_mat("Weathered limestone", (0.34, 0.31, 0.26))
stone_light = make_mat("Pale worn stone", (0.48, 0.43, 0.35))
stone_dark = make_mat("Deep stone shadows", (0.16, 0.15, 0.13))
plaster = make_mat("Warm aged plaster", (0.56, 0.39, 0.25))
plaster_light = make_mat("Sunlit plaster", (0.72, 0.55, 0.37))
wood = make_mat("Old dark timber", (0.12, 0.055, 0.025))
wood_light = make_mat("Worn timber", (0.28, 0.13, 0.055))
roof = make_mat("Terracotta roof", (0.30, 0.075, 0.035))
roof_light = make_mat("Roof tile variation", (0.43, 0.12, 0.055))
metal = make_mat("Aged iron", (0.09, 0.10, 0.095), 0.35, 0.65)
glass = make_mat("Dark window glass", (0.025, 0.045, 0.06), 0.25)
ground = make_mat("Earth between stones", (0.12, 0.105, 0.075))
white = make_mat("Character white", (0.92, 0.92, 0.88), 0.65)
black = make_mat("Character outlines", (0.012, 0.012, 0.015), 0.85)
eye_mat = make_mat("Character eyes", (0.005, 0.005, 0.005))
cloth = make_mat("Character clothing", (0.19, 0.25, 0.30))

# ---------- BASIC OBJECT HELPERS ----------

def cube(name, loc, scale, mat, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(
        location=False, rotation=False, scale=True
    )
    obj.data.materials.append(mat)

    if bevel:
        mod = obj.modifiers.new("Worn rounded edges", "BEVEL")
        mod.width = bevel
        mod.segments = 2

    return obj


def sphere(name, loc, scale, mat, segments=16):
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=12,
        location=loc
    )
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return obj


def cylinder_between(name, start, end, radius, mat, vertices=10):
    start = Vector(start)
    end = Vector(end)
    direction = end - start

    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=direction.length,
        location=(start + end) / 2
    )

    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(mat)
    return obj


def rod(name, start, end, radius, mat):
    return cylinder_between(name, start, end, radius, mat, 8)


# ---------- GROUND AND STREET ----------

cube("Large street foundation", (0, 0, -0.35), (18, 30, 0.6), ground)

# Individual cobblestones
for row in range(37):
    y = -13 + row * 0.72

    for col in range(9):
        x = -3.4 + col * 0.85 + (0.4 if row % 2 else 0)

        obj = cube(
            "Hand placed cobblestone",
            (x, y, -0.015),
            (
                random.uniform(0.65, 0.82),
                random.uniform(0.48, 0.66),
                random.uniform(0.10, 0.17)
            ),
            random.choice([stone, stone, stone_light, stone_dark]),
            0.045
        )
        obj.rotation_euler[2] = random.uniform(-0.07, 0.07)

# Raised street edges
for x in [-4.1, 4.1]:
    cube("Raised stone pavement", (x, 0, 0.08), (0.55, 29, 0.28), stone_light, 0.06)

# ---------- BUILDINGS ----------

def create_window(side, y, z, width=0.9, height=1.25):
    # Side is -1 for left wall and +1 for right wall.
    x = side * 2.48

    cube(
        "Window dark recess",
        (x, y, z),
        (0.10, width, height),
        glass,
        0.025
    )

    for dy in [-width / 2, width / 2]:
        cube(
            "Window timber side frame",
            (x - side * 0.08, y + dy, z),
            (0.13, 0.10, height + 0.18),
            wood,
            0.025
        )

    for dz in [-height / 2, height / 2]:
        cube(
            "Window timber horizontal frame",
            (x - side * 0.08, y, z + dz),
            (0.13, width + 0.12, 0.11),
            wood_light,
            0.02
        )

    cube(
        "Window crossbar",
        (x - side * 0.15, y, z),
        (0.12, 0.07, height),
        wood,
        0.01
    )


def create_building(side, y, height, facade_mat):
    x = side * 4.15

    # Main building mass
    cube(
        "Old medieval building",
        (x, y, height / 2),
        (3.3, 10.0, height),
        facade_mat,
        0.07
    )

    # Inner-facing timber framing
    inner_x = side * 2.48

    for z in [0.4, height * 0.48, height - 0.35]:
        cube(
            "Long timber wall beam",
            (inner_x, y, z),
            (0.18, 10.0, 0.18),
            wood,
            0.025
        )

    for yy in [-4.6, -2.3, 0, 2.3, 4.6]:
        cube(
            "Vertical timber wall beam",
            (inner_x, y + yy, height / 2),
            (0.18, 0.18, height),
            wood,
            0.025
        )

    # Upper windows
    create_window(side, y - 2.5, height * 0.68)
    create_window(side, y + 2.0, height * 0.68)

    # Stone foundation
    cube(
        "Building stone foundation",
        (x, y, 0.32),
        (3.45, 10.15, 0.55),
        stone_dark,
        0.04
    )

    # Roof base and sloping roof panels
    roof_z = height + 0.65
    roof_center_x = side * 4.15

    for roof_side in [-1, 1]:
        panel = cube(
            "Sloped roof surface",
            (
                roof_center_x,
                y + roof_side * 2.25,
                roof_z
            ),
            (4.0, 5.2, 0.22),
            roof,
            0.035
        )
        panel.rotation_euler[0] = math.radians(roof_side * 23)

    # Repeated roof tiles
    for row in range(5):
        for col in range(8):
            tile = cube(
                "Individual roof tile",
                (
                    roof_center_x,
                    y - 4.4 + col * 1.25,
                    height + 0.9 + row * 0.38
                ),
                (3.65, 1.05, 0.09),
                random.choice([roof, roof, roof_light]),
                0.025
            )
            tile.rotation_euler[0] = math.radians(23)

    # Roof ridge
    cylinder_between(
        "Roof ridge beam",
        (roof_center_x, y - 5, height + 1.7),
        (roof_center_x, y + 5, height + 1.7),
        0.14,
        wood,
        8
    )


create_building(-1, 2.0, 6.0, plaster)
create_building(1, 4.0, 5.2, plaster_light)

# ---------- STREET DETAILS ----------

# Barrels
def barrel(x, y):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=12,
        radius=0.38,
        depth=0.95,
        location=(x, y, 0.55)
    )
    obj = bpy.context.object
    obj.name = "Wooden barrel"
    obj.data.materials.append(wood_light)

    for z in [0.15, 0.5, 0.85]:
        bpy.ops.mesh.primitive_torus_add(
            major_radius=0.37,
            minor_radius=0.035,
            major_segments=12,
            minor_segments=6,
            location=(x, y, z)
        )
        bpy.context.object.data.materials.append(metal)


barrel(-3.2, -0.5)
barrel(3.2, 2.0)
barrel(-3.3, 5.0)

# Crates
def crate(x, y, size=0.8):
    cube("Wooden supply crate", (x, y, size / 2), (size, size, size), wood_light, 0.035)

    for z in [0.12, size - 0.12]:
        cube("Crate horizontal slat", (x, y - size / 2 - 0.025, z), (size, 0.08, 0.10), wood)

    for xx in [-size / 2 + 0.08, size / 2 - 0.08]:
        cube("Crate vertical slat", (x + xx, y - size / 2 - 0.03, size / 2), (0.09, 0.08, size), wood)


crate(-3.2, -2.3)
crate(3.25, 4.0, 0.7)

# Lanterns
for x, y, z in [(-2.45, -0.8, 3.3), (2.45, 4.5, 3.0)]:
    cube("Iron lantern frame", (x, y, z), (0.25, 0.25, 0.42), metal, 0.025)
    sphere("Lantern warm glass", (x, y - 0.14, z), (0.09, 0.08, 0.13), plaster_light, 12)

    bpy.ops.object.light_add(type="POINT", location=(x, y - 0.25, z))
    light = bpy.context.object
    light.name = "Lantern light"
    light.data.energy = 22
    light.data.color = (1.0, 0.48, 0.18)
    light.data.shadow_soft_size = 0.5

# ---------- STICKMAN CHARACTERS ----------

def create_character(x, y, scale=1.0, pose="talking"):
    # All coordinates are scaled around the character's feet.
    def P(a, b, c):
        return (x + a * scale, y + b * scale, c * scale)

    # Legs
    hip = P(0, 0, 0.92)

    if pose == "walking":
        left_foot = P(-0.34, -0.10, 0.08)
        right_foot = P(0.36, 0.14, 0.08)
    else:
        left_foot = P(-0.23, 0, 0.08)
        right_foot = P(0.23, 0, 0.08)

    rod("Character left leg", hip, P(-0.23, 0, 0.48), 0.075 * scale, black)
    rod("Character left shin", P(-0.23, 0, 0.48), left_foot, 0.07 * scale, black)

    rod("Character right leg", hip, P(0.23, 0, 0.48), 0.075 * scale, black)
    rod("Character right shin", P(0.23, 0, 0.48), right_foot, 0.07 * scale, black)

    # Shoes
    cube("Character left shoe", P(-0.34, -0.10, 0.07), (0.38 * scale, 0.22 * scale, 0.13 * scale), black, 0.035)
    cube("Character right shoe", P(0.36, 0.14, 0.07), (0.38 * scale, 0.22 * scale, 0.13 * scale), black, 0.035)

    # Torso with dark outline and white interior
    cylinder_between(
        "Character torso outline",
        P(0, 0, 0.88),
        P(0, 0, 1.55),
        0.29 * scale,
        black,
        12
    )

    cylinder_between(
        "Character white torso",
        P(0, -0.025, 0.91),
        P(0, -0.025, 1.53),
        0.245 * scale,
        white,
        12
    )

    # Arms
    shoulder_left = P(-0.24, 0, 1.42)
    shoulder_right = P(0.24, 0, 1.42)

    if pose == "talking":
        hand_left = P(-0.70, -0.10, 1.75)
        hand_right = P(0.72, -0.12, 1.85)
    elif pose == "pointing":
        hand_left = P(-0.65, -0.08, 1.18)
        hand_right = P(0.95, -0.20, 1.90)
    else:
        hand_left = P(-0.65, -0.08, 1.35)
        hand_right = P(0.65, -0.08, 1.35)

    for shoulder, hand, side in [
        (shoulder_left, hand_left, "left"),
        (shoulder_right, hand_right, "right")
    ]:
        elbow = (
            (shoulder[0] + hand[0]) / 2,
            (shoulder[1] + hand[1]) / 2,
            (shoulder[2] + hand[2]) / 2
        )

        rod("Character " + side + " upper arm", shoulder, elbow, 0.065 * scale, black)
        rod("Character " + side + " forearm", elbow, hand, 0.055 * scale, black)
        sphere("Character hand", hand, (0.09 * scale,) * 3, white, 12)

    # Neck and head
    cylinder_between(
        "Character neck",
        P(0, 0, 1.52),
        P(0, 0, 1.70),
        0.075 * scale,
        black,
        10
    )

    head_center = P(0, -0.025, 1.98)

    sphere(
        "Character head black outline",
        head_center,
        (0.38 * scale, 0.32 * scale, 0.40 * scale),
        black
    )

    sphere(
        "Character white head",
        P(0, -0.075, 1.99),
        (0.345 * scale, 0.30 * scale, 0.365 * scale),
        white
    )

    # Face points toward the camera, which is on the negative Y side.
    for eye_x in [-0.12, 0.12]:
        sphere(
            "Character eye",
            P(eye_x, -0.345, 2.05),
            (0.035 * scale, 0.025 * scale, 0.045 * scale),
            eye_mat,
            10
        )

    # Simple mouth
    sphere(
        "Character mouth",
        P(0, -0.365, 1.91),
        (0.075 * scale, 0.018 * scale, 0.018 * scale),
        black,
        10
    )


# Main characters, staged at different depths
create_character(-0.65, -2.5, 1.0, "talking")
create_character(1.05, 1.4, 0.72, "pointing")

# ---------- DISTANT STREET DEPTH ----------

# Distant silhouettes and roofline structures
for side in [-1, 1]:
    for i in range(4):
        y = 8 + i * 2.0
        cube(
            "Distant building silhouette",
            (side * 4.2, y, 3.0),
            (3.5, 3.0, 6.0),
            stone_dark
        )

# ---------- LIGHTING ----------

# Warm key sunlight
bpy.ops.object.light_add(type="AREA", location=(-5, -7, 12))
key = bpy.context.object
key.name = "Large warm cinematic key light"
key.data.energy = 1800
key.data.shape = "DISK"
key.data.size = 8
key.data.color = (1.0, 0.76, 0.53)
key.rotation_euler = (math.radians(25), 0, math.radians(-25))

# Cool fill light
bpy.ops.object.light_add(type="AREA", location=(5, 0, 8))
fill = bpy.context.object
fill.name = "Cool environment fill"
fill.data.energy = 650
fill.data.size = 10
fill.data.color = (0.55, 0.68, 1.0)
fill.rotation_euler = (math.radians(20), 0, math.radians(150))

# Background rim light
bpy.ops.object.light_add(type="AREA", location=(0, 9, 9))
rim = bpy.context.object
rim.name = "Background rim light"
rim.data.energy = 900
rim.data.size = 7
rim.data.color = (1.0, 0.55, 0.28)
rim.rotation_euler = (math.radians(20), 0, math.radians(180))

# World lighting
world = bpy.context.scene.world
world.color = (0.20, 0.20, 0.20)

world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (
    0.22, 0.25, 0.32, 1
)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.35

# ---------- CAMERA ----------

bpy.ops.object.camera_add(location=(7.0, -15.5, 7.0))
camera = bpy.context.object
camera.name = "ChronicleX vertical cinematic camera"

target = Vector((0, 0.2, 2.3))
direction = target - camera.location
camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

camera.data.lens = 48
camera.data.dof.use_dof = True
camera.data.dof.focus_object = None
camera.data.dof.focus_distance = 17
camera.data.dof.aperture_fstop = 8

scene = bpy.context.scene
scene.camera = camera

# ---------- RENDER SETTINGS ----------

scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.cycles.use_denoising = False
scene.render.threads_mode = "FIXED"
scene.render.threads = 4

scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 50

scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.film_transparent = False

scene.view_settings.view_transform = "AgX"

# Output files
blend_path = os.path.join(OUTPUT_DIR, "chroniclex_cinematic_test.blend")
png_path = os.path.join(OUTPUT_DIR, "chroniclex_cinematic_test.png")

scene.render.filepath = png_path

# Save project before rendering
bpy.ops.wm.save_as_mainfile(filepath=blend_path)

print("CHRONICLEX: Starting cinematic render")

bpy.ops.render.render(write_still=True)

if not os.path.exists(png_path):
    raise RuntimeError("Render failed: PNG output was not created.")

if not os.path.exists(blend_path):
    raise RuntimeError("Project save failed: BLEND output was not created.")

print("CHRONICLEX CINEMATIC TEST COMPLETE")
print("PNG:", png_path)
print("BLEND:", blend_path)
