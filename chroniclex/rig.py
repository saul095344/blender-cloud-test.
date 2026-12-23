"""Reusable, keyframeable ChronicleX stick-figure rig for vertical 2.5D shots."""

from __future__ import annotations

import math
import bpy
from mathutils import Vector


def _material(name, color, roughness=0.8, metallic=0.0):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material


INK = _material("ChronicleX | deep ink", (0.012, 0.018, 0.026))
WHITE = _material("ChronicleX | porcelain white", (0.94, 0.96, 0.91))
SKIN = _material("ChronicleX | warm accent", (0.72, 0.47, 0.23))


def refresh_materials():
    global INK, WHITE, SKIN
    INK = _material("ChronicleX | deep ink", (0.012, 0.018, 0.026))
    WHITE = _material("ChronicleX | porcelain white", (0.94, 0.96, 0.91))
    SKIN = _material("ChronicleX | warm accent", (0.72, 0.47, 0.23))


def _parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world
    return obj


def _empty(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if parent is not None:
        _parent_keep_world(obj, parent)
    return obj


def _sphere(name, location, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    if parent is not None:
        _parent_keep_world(obj, parent)
    return obj


def _rod(name, start, end, radius, material, parent=None):
    start, end = Vector(start), Vector(end)
    direction = end - start
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=10, radius=radius, depth=direction.length, location=(start + end) / 2
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = direction.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    if parent is not None:
        _parent_keep_world(obj, parent)
    return obj


class ChronicleCharacter:
    """A white, dark-outlined stick figure with keyframeable joints and expressions."""

    def __init__(self, name, location, outfit=(0.12, 0.25, 0.34), scale=1.0):
        self.name = name
        self.scale = scale
        self.root = _empty(f"{name}_root", location)
        coat = _material(f"{name} | historical tunic", outfit, roughness=0.72)
        x, y, z = location
        self.parts = []

        self.parts.append(_rod(f"{name}_torso_outline", (x, y, z + 0.78 * scale),
                               (x, y, z + 1.62 * scale), 0.24 * scale, INK, self.root))
        self.parts.append(_rod(f"{name}_torso", (x, y - 0.012, z + 0.80 * scale),
                               (x, y - 0.012, z + 1.60 * scale), 0.185 * scale, WHITE, self.root))
        self.parts.append(_sphere(f"{name}_tunic", (x, y - 0.02, z + 1.14 * scale),
                                  (0.235 * scale, 0.13 * scale, 0.35 * scale), coat, self.root))

        self.head_center = Vector((x, y - 0.01 * scale, z + 2.03 * scale))
        self.parts.append(_sphere(f"{name}_head_outline", self.head_center,
                                  (0.36 * scale, 0.26 * scale, 0.38 * scale), INK, self.root))
        self.parts.append(_sphere(f"{name}_head", (x, y - 0.055 * scale, z + 2.04 * scale),
                                  (0.32 * scale, 0.235 * scale, 0.34 * scale), WHITE, self.root))
        self.eyes = []
        self.eye_base_scales = []
        self.pupils = []
        for side in (-1, 1):
            eye = _sphere(f"{name}_eye_{side}", (x + side * 0.105 * scale, y - 0.275 * scale, z + 2.10 * scale),
                          (0.075 * scale, 0.035 * scale, 0.105 * scale), WHITE, self.root)
            pupil = _sphere(f"{name}_pupil_{side}", (x + side * 0.105 * scale, y - 0.309 * scale, z + 2.09 * scale),
                            (0.032 * scale, 0.018 * scale, 0.048 * scale), INK, self.root)
            self.eyes.append(eye)
            self.eye_base_scales.append(eye.scale.copy())
            self.pupils.append(pupil)
        self.mouth = _sphere(f"{name}_mouth", (x, y - 0.296 * scale, z + 1.91 * scale),
                             (0.058 * scale, 0.02 * scale, 0.018 * scale), INK, self.root)
        self.mouth_base_scale = self.mouth.scale.copy()

        self.shoulders = []
        self.elbows = []
        for side in (-1, 1):
            shoulder_location = (x + side * 0.22 * scale, y, z + 1.52 * scale)
            shoulder = _empty(f"{name}_shoulder_{side}", shoulder_location, self.root)
            elbow_location = (x + side * 0.47 * scale, y, z + 1.12 * scale)
            elbow = _empty(f"{name}_elbow_{side}", elbow_location, shoulder)
            self.parts.extend([
                _rod(f"{name}_upper_arm_outline_{side}", shoulder_location, elbow_location,
                     0.085 * scale, INK, shoulder),
                _rod(f"{name}_upper_arm_{side}", (shoulder_location[0], y - 0.014 * scale, shoulder_location[2]),
                     (elbow_location[0], y - 0.014 * scale, elbow_location[2]), 0.052 * scale, WHITE, shoulder),
                _rod(f"{name}_forearm_outline_{side}", elbow_location,
                     (x + side * 0.58 * scale, y, z + 0.72 * scale), 0.072 * scale, INK, elbow),
                _rod(f"{name}_forearm_{side}", (elbow_location[0], y - 0.014 * scale, elbow_location[2]),
                     (x + side * 0.58 * scale, y - 0.014 * scale, z + 0.72 * scale), 0.045 * scale, WHITE, elbow),
                _sphere(f"{name}_hand_{side}", (x + side * 0.58 * scale, y - 0.02 * scale, z + 0.72 * scale),
                        (0.095 * scale, 0.075 * scale, 0.09 * scale), WHITE, elbow),
            ])
            self.shoulders.append(shoulder)
            self.elbows.append(elbow)

        self.hips = []
        self.knees = []
        for side in (-1, 1):
            hip_location = (x + side * 0.12 * scale, y, z + 0.82 * scale)
            knee_location = (x + side * 0.16 * scale, y, z + 0.40 * scale)
            hip = _empty(f"{name}_hip_{side}", hip_location, self.root)
            knee = _empty(f"{name}_knee_{side}", knee_location, hip)
            foot_location = (x + side * 0.19 * scale, y - 0.08 * scale, z + 0.04 * scale)
            self.parts.extend([
                _rod(f"{name}_thigh_outline_{side}", hip_location, knee_location,
                     0.09 * scale, INK, hip),
                _rod(f"{name}_thigh_{side}", (hip_location[0], y - 0.014 * scale, hip_location[2]),
                     (knee_location[0], y - 0.014 * scale, knee_location[2]), 0.055 * scale, WHITE, hip),
                _rod(f"{name}_shin_outline_{side}", knee_location, foot_location,
                     0.08 * scale, INK, knee),
                _rod(f"{name}_shin_{side}", (knee_location[0], y - 0.014 * scale, knee_location[2]),
                     (foot_location[0], y - 0.014 * scale, foot_location[2]), 0.05 * scale, WHITE, knee),
                _sphere(f"{name}_shoe_{side}", (x + side * 0.22 * scale, y - 0.09 * scale, z + 0.04 * scale),
                        (0.20 * scale, 0.11 * scale, 0.075 * scale), INK, knee),
            ])
            self.hips.append(hip)
            self.knees.append(knee)

        self.root.scale = (1.0, 1.0, 1.0)
        self.keyframes = []

    def animate(self, start, end, action, emotion, index=0):
        start, end = int(start), max(int(start) + 1, int(end))
        midpoint = (start + end) // 2
        self.root.location.x += (-0.25 if index == 0 else 0.18)
        self.root.keyframe_insert("location", frame=start)
        if action == "walk":
            self.root.location.x += 0.8 if index == 0 else -0.5
            self.root.keyframe_insert("location", frame=end)
            for step in range(start, end + 1, 8):
                phase = (step - start) * math.pi / 8
                for side, hip in enumerate(self.hips):
                    hip.rotation_euler[1] = math.sin(phase + side * math.pi) * 0.55
                    hip.keyframe_insert("rotation_euler", frame=step)
                    self.knees[side].rotation_euler[1] = max(0.0, math.cos(phase + side * math.pi)) * 0.42
                    self.knees[side].keyframe_insert("rotation_euler", frame=step)
        else:
            self.root.keyframe_insert("location", frame=end)
            for hip in self.hips:
                hip.rotation_euler[1] = 0.0
                hip.keyframe_insert("rotation_euler", frame=start)
                hip.keyframe_insert("rotation_euler", frame=end)

        pointing = action in {"discover", "inspect", "gesture", "reach", "react"}
        arm_angle = -2.05 if pointing and index == 0 else (-1.35 if action == "reach" and index == 1 else 0.25)
        for side, shoulder in enumerate(self.shoulders):
            shoulder.rotation_euler[1] = arm_angle if side == 1 else 0.3
            shoulder.keyframe_insert("rotation_euler", frame=start)
            shoulder.keyframe_insert("rotation_euler", frame=midpoint)
            if action == "reach" and side == 1 and index == 0:
                shoulder.rotation_euler[1] = -2.55
            elif action == "walk":
                shoulder.rotation_euler[1] = 0.35
            shoulder.keyframe_insert("rotation_euler", frame=end)
        for side, elbow in enumerate(self.elbows):
            elbow.rotation_euler[1] = -0.25 if side else 0.12
            elbow.keyframe_insert("rotation_euler", frame=start)
            elbow.rotation_euler[1] = -0.72 if action == "reach" and side == 1 else -0.12
            elbow.keyframe_insert("rotation_euler", frame=end)

        eye_scale = 1.25 if emotion in {"surprise", "awe"} else (0.88 if emotion == "concern" else 1.0)
        for eye, base_scale in zip(self.eyes, self.eye_base_scales):
            eye.scale = (base_scale.x, base_scale.y, base_scale.z * eye_scale)
            eye.keyframe_insert("scale", frame=start)
        mouth_scale = 2.1 if emotion in {"surprise", "awe"} else 1.0
        self.mouth.scale = (
            self.mouth_base_scale.x, self.mouth_base_scale.y,
            self.mouth_base_scale.z * mouth_scale,
        )
        self.mouth.keyframe_insert("scale", frame=start)
        self.root.rotation_euler[2] = 0.08 if index == 0 else -0.22
        self.root.keyframe_insert("rotation_euler", frame=start)
        self.root.rotation_euler[2] = -0.12 if index == 0 else -0.42
        self.root.keyframe_insert("rotation_euler", frame=end)
