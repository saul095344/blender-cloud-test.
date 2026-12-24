"""Reusable ink-outlined ChronicleX character rigs and acting beats."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from .expressions import EXPRESSIONS


def refresh_materials():
    """Recreate shared base materials after Blender's factory-scene reset."""
    return {
        "ink": _material("ChronicleX | deep ink", (0.018, 0.025, 0.035), roughness=0.72),
        "white": _material("ChronicleX | porcelain white", (0.97, 0.975, 0.96), roughness=0.48),
        "face": _material("ChronicleX | face warm bounce", (0.97, 0.96, 0.90), roughness=0.68),
    }


def _material(name, color, roughness=0.8, metallic=0.0):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    return material


def _empty(name, location, parent=None):
    obj = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = location
    if parent is not None:
        _parent_keep_world(obj, parent)
    return obj


def _parent_keep_world(obj, parent):
    world = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_world = world
    return obj


def _ellipse(name, location, scale, material, parent=None, segments=32):
    """Create a camera-facing, flat X/Z character shape with no volumetric body mesh."""
    bpy.ops.mesh.primitive_circle_add(
        vertices=segments, radius=1.0, fill_type="NGON", location=location,
    )
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler.x = math.pi / 2
    obj.scale = scale
    obj.data.materials.append(material)
    if parent is not None:
        _parent_keep_world(obj, parent)
    return obj


def _rod(name, start, end, radius, material, parent=None, vertices=10):
    return _line(name, [start, end], radius, material, parent)


def _line(name, points, radius, material, parent=None):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 1
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    curve.use_fill_caps = True
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for point, position in zip(spline.points, points):
        point.co = (*position, 1)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    curve.materials.append(material)
    if parent is not None:
        _parent_keep_world(obj, parent)
    return obj


class ChronicleCharacter:
    """Large-headed, bright-costumed ChronicleX character with animated face and joints."""

    def __init__(
        self,
        name,
        location,
        outfit=(0.12, 0.25, 0.34),
        scale=1.0,
        accessory="explorer",
    ):
        self.name = name
        self.scale = float(scale)
        self.origin = Vector(location)
        s = self.scale
        x, y, z = location

        self.ink = _material("ChronicleX | deep ink", (0.018, 0.025, 0.035), roughness=0.72)
        self.white = _material("ChronicleX | porcelain white", (0.97, 0.975, 0.96), roughness=0.48)
        self.skin_light = _material("ChronicleX | face warm bounce", (0.97, 0.96, 0.90), roughness=0.68)
        self.coat = _material(f"{name} | signature costume", outfit, roughness=0.62)
        self.coat_light = _material(
            f"{name} | costume highlight",
            tuple(min(1.0, c * 1.22 + 0.035) for c in outfit),
            roughness=0.58,
        )
        self.leather = _material(f"{name} | leather detail", (0.16, 0.075, 0.035), roughness=0.74)
        self.accent = _material(f"{name} | brass accent", (0.62, 0.39, 0.12), roughness=0.36, metallic=0.55)
        self.root = _empty(f"{name}_root", location)
        self.parts = []

        self._build_body(x, y, z, s, accessory)
        self._build_face(x, y, z, s, accessory)
        self._build_limbs(x, y, z, s)
        self.keyframes = []

    def _build_body(self, x, y, z, s, accessory):
        # A soft, tailored tunic sits over a white, ink-edged torso.
        self.parts.extend([
            _ellipse(f"{self.name}_torso_ink", (x, y, z + 1.38 * s),
                     (0.47 * s, 0.75 * s, 1), self.ink, self.root),
            _ellipse(f"{self.name}_white_body", (x, y - 0.012 * s, z + 1.39 * s),
                     (0.405 * s, 0.70 * s, 1), self.white, self.root),
            _ellipse(f"{self.name}_coat_body", (x, y - 0.035 * s, z + 1.43 * s),
                     (0.19 * s, 0.47 * s, 1), self.coat, self.root),
            _ellipse(f"{self.name}_coat_highlight", (x - 0.035 * s, y - 0.042 * s, z + 1.44 * s),
                     (0.045 * s, 0.35 * s, 1), self.coat_light, self.root, segments=16),
        ])
        self.parts.append(_line(
            f"{self.name}_collar",
            [(x - 0.18 * s, y - 0.386 * s, z + 1.92 * s),
             (x, y - 0.405 * s, z + 1.68 * s),
             (x + 0.18 * s, y - 0.386 * s, z + 1.92 * s)],
            0.038 * s, self.ink, self.root,
        ))
        self.parts.append(_line(
            f"{self.name}_sash",
            [(x - 0.26 * s, y - 0.373 * s, z + 1.84 * s),
             (x + 0.18 * s, y - 0.382 * s, z + 0.98 * s)],
            0.052 * s, self.leather, self.root,
        ))
        self.parts.append(_ellipse(
            f"{self.name}_brass_brooch", (x - 0.23 * s, y - 0.405 * s, z + 1.78 * s),
            (0.07 * s, 0.07 * s, 1), self.accent, self.root, segments=16,
        ))
        self.parts.append(_ellipse(
            f"{self.name}_belt", (x, y - 0.035 * s, z + 0.82 * s),
            (0.34 * s, 0.085 * s, 1), self.leather, self.root, segments=20,
        ))
        self.parts.append(_ellipse(
            f"{self.name}_belt_buckle", (x, y - 0.275 * s, z + 0.83 * s),
            (0.08 * s, 0.08 * s, 1), self.accent, self.root, segments=16,
        ))
        if accessory == "diver":
            self.parts.append(_ellipse(
                f"{self.name}_diver_tank", (x, y + 0.25 * s, z + 1.43 * s),
                (0.19 * s, 0.55 * s, 1), self.accent, self.root, segments=20,
            ))
            for dz in (1.02, 1.72):
                self.parts.append(_rod(
                    f"{self.name}_tank_band", (x - 0.13 * s, y + 0.04 * s, z + dz * s),
                    (x + 0.13 * s, y + 0.04 * s, z + dz * s),
                    0.035 * s, self.ink, self.root,
                ))

    def _build_face(self, x, y, z, s, accessory):
        # Head is deliberately oversized and circular like the channel's graphic identity.
        self.head_pivot = _empty(
            f"{self.name}_head_pivot", (x, y, z + 2.43 * s), self.root
        )
        self.head = _ellipse(
            f"{self.name}_head_outline", (x, y, z + 2.43 * s),
            (0.62 * s, 0.65 * s, 1), self.ink, self.head_pivot,
        )
        self.parts.append(self.head)
        self.parts.append(_ellipse(
            f"{self.name}_white_head", (x, y - 0.045 * s, z + 2.44 * s),
            (0.565 * s, 0.60 * s, 1), self.white, self.head_pivot,
        ))
        self.parts.append(_ellipse(
            f"{self.name}_face_light", (x - 0.16 * s, y - 0.337 * s, z + 2.47 * s),
            (0.22 * s, 0.37 * s, 1), self.skin_light, self.head_pivot, segments=20,
        ))
        # A small, distinct hair/cap silhouette gives the cast readable identities.
        hair_color = (0.14, 0.07, 0.045) if accessory != "diver" else (0.035, 0.12, 0.15)
        hair = _material(f"{self.name} | hair and headwear", hair_color, roughness=0.82)
        self.parts.append(_ellipse(
            f"{self.name}_hair_cap", (x, y - 0.015 * s, z + 2.82 * s),
            (0.56 * s, 0.28 * s, 1), hair, self.head_pivot,
        ))
        if accessory == "explorer":
            self.parts.append(_ellipse(
                f"{self.name}_cap_brim", (x + 0.05 * s, y - 0.32 * s, z + 2.77 * s),
                (0.48 * s, 0.09 * s, 1), self.leather, self.head_pivot, segments=20,
            ))
            self.parts.append(_ellipse(
                f"{self.name}_cap_button", (x + 0.16 * s, y - 0.24 * s, z + 3.02 * s),
                (0.065 * s, 0.065 * s, 1), self.accent, self.head_pivot, segments=12,
            ))
        if accessory == "diver":
            self.parts.append(_ellipse(
                f"{self.name}_goggle_strap", (x, y - 0.305 * s, z + 2.72 * s),
                (0.49 * s, 0.035 * s, 1), self.accent, self.head_pivot, segments=20,
            ))

        self.eyes = []
        self.eye_sclera = []
        self.pupils = []
        self.irises = []
        self.brows = []
        for side in (-1, 1):
            eye_x = x + side * 0.205 * s
            eye_z = z + 2.50 * s
            socket = _ellipse(
                f"{self.name}_eye_socket_{side}", (eye_x, y - 0.328 * s, eye_z),
                (0.145 * s, 0.185 * s, 1), self.ink, self.head_pivot, segments=20,
            )
            sclera = _ellipse(
                f"{self.name}_eye_white_{side}", (eye_x, y - 0.378 * s, eye_z),
                (0.115 * s, 0.15 * s, 1), self.white, self.head_pivot, segments=20,
            )
            iris = _ellipse(
                f"{self.name}_iris_{side}", (eye_x + 0.015 * s, y - 0.419 * s, eye_z - 0.012 * s),
                (0.066 * s, 0.09 * s, 1), self.leather, self.head_pivot, segments=16,
            )
            pupil = _ellipse(
                f"{self.name}_pupil_{side}", (eye_x + 0.018 * s, y - 0.444 * s, eye_z - 0.01 * s),
                (0.035 * s, 0.057 * s, 1), self.ink, self.head_pivot, segments=14,
            )
            _ellipse(
                f"{self.name}_eye_glint_{side}", (eye_x + 0.032 * s, y - 0.462 * s, eye_z + 0.02 * s),
                (0.016 * s, 0.021 * s, 1), self.white, self.head_pivot, segments=10,
            )
            brow = _line(
                f"{self.name}_eyebrow_{side}",
                [(eye_x - 0.12 * s, y - 0.405 * s, eye_z + 0.20 * s),
                 (eye_x, y - 0.42 * s, eye_z + 0.24 * s),
                 (eye_x + 0.12 * s, y - 0.405 * s, eye_z + 0.20 * s)],
                0.037 * s, self.ink, self.head_pivot,
            )
            self.eyes.append(socket)
            self.eye_sclera.append(sclera)
            self.irises.append(iris)
            self.pupils.append(pupil)
            self.brows.append(brow)
        self.brow_base_locations = [brow.location.z for brow in self.brows]

        self.lids = []
        for side in (-1, 1):
            eye_x = x + side * 0.205 * s
            lid = _ellipse(
                f"{self.name}_blink_lid_{side}", (eye_x, y - 0.49 * s, z + 2.50 * s),
                (0.11 * s, 0.002 * s, 1), self.coat, self.head_pivot, segments=14,
            )
            self.lids.append(lid)

        self.mouth_shapes = {}
        mouth_specs = {
            "smile": ([(x - 0.12 * s, z + 2.21 * s), (x, z + 2.15 * s), (x + 0.14 * s, z + 2.22 * s)], False),
            "grin": ([(x - 0.19 * s, z + 2.22 * s), (x - 0.11 * s, z + 2.15 * s),
                      (x + 0.11 * s, z + 2.15 * s), (x + 0.19 * s, z + 2.22 * s)], False),
            "frown": ([(x - 0.14 * s, z + 2.15 * s), (x, z + 2.22 * s), (x + 0.14 * s, z + 2.15 * s)], False),
            "flat": ([(x - 0.12 * s, z + 2.18 * s), (x + 0.12 * s, z + 2.18 * s)], False),
            "worry": ([(x - 0.13 * s, z + 2.15 * s), (x, z + 2.20 * s),
                       (x + 0.12 * s, z + 2.14 * s)], False),
        }
        for shape, (points, _open) in mouth_specs.items():
            curve = _line(
                f"{self.name}_mouth_{shape}",
                [(px, y - 0.435 * s, pz) for px, pz in points],
                0.027 * s, self.ink, self.head_pivot,
            )
            self.mouth_shapes[shape] = curve
        for shape, width in (("surprise", 0.075), ("fear", 0.09), ("shock", 0.115), ("talk", 0.065)):
            outer = _ellipse(
                f"{self.name}_mouth_{shape}_ink", (x, y - 0.43 * s, z + 2.17 * s),
                (width * s, 0.09 * s if shape != "talk" else 0.06 * s, 1),
                self.ink, self.head_pivot, segments=16,
            )
            if shape == "talk":
                inner = _ellipse(
                    f"{self.name}_mouth_{shape}_inner", (x, y - 0.458 * s, z + 2.17 * s),
                    (width * 0.55 * s, 0.035 * s, 1), self.skin_light,
                    self.head_pivot, segments=12,
                )
                inner.parent = outer
            self.mouth_shapes[shape] = outer

        for obj in [*self.mouth_shapes.values(), *self.lids]:
            obj.hide_render = True
        self.current_expression = "neutral"
        self._set_expression_state("neutral")

    def _build_limbs(self, x, y, z, s):
        self.shoulders = []
        self.elbows = []
        self.hips = []
        self.knees = []
        self.feet = []
        self.hands = []

        for side in (-1, 1):
            shoulder_location = (x + side * 0.36 * s, y, z + 1.86 * s)
            elbow_location = (x + side * 0.53 * s, y, z + 1.36 * s)
            wrist_location = (x + side * 0.60 * s, y - 0.04 * s, z + 1.02 * s)
            shoulder = _empty(f"{self.name}_shoulder_{side}", shoulder_location, self.root)
            elbow = _empty(f"{self.name}_elbow_{side}", elbow_location, shoulder)
            _rod(f"{self.name}_arm_outline_{side}", shoulder_location, elbow_location,
                 0.115 * s, self.ink, shoulder)
            _rod(f"{self.name}_arm_white_{side}",
                 (shoulder_location[0], y - 0.026 * s, shoulder_location[2]),
                 (elbow_location[0], y - 0.026 * s, elbow_location[2]),
                 0.075 * s, self.white, shoulder)
            _rod(f"{self.name}_forearm_outline_{side}", elbow_location, wrist_location,
                 0.095 * s, self.ink, elbow)
            _rod(f"{self.name}_forearm_white_{side}",
                 (elbow_location[0], y - 0.026 * s, elbow_location[2]),
                 (wrist_location[0], y - 0.026 * s, wrist_location[2]),
                 0.061 * s, self.white, elbow)
            hand = _ellipse(
                f"{self.name}_hand_{side}", wrist_location,
                (0.14 * s, 0.13 * s, 1), self.white, elbow, segments=18,
            )
            thumb = _ellipse(
                f"{self.name}_thumb_{side}",
                (wrist_location[0] + side * 0.075 * s, wrist_location[1] - 0.035 * s,
                 wrist_location[2] - 0.045 * s),
                (0.07 * s, 0.09 * s, 1), self.white, elbow, segments=14,
            )
            self.shoulders.append(shoulder)
            self.elbows.append(elbow)
            self.hands.append(hand)
            self.parts.append(thumb)

        for side in (-1, 1):
            hip_location = (x + side * 0.19 * s, y, z + 0.78 * s)
            knee_location = (x + side * 0.22 * s, y, z + 0.38 * s)
            foot_location = (x + side * 0.26 * s, y - 0.11 * s, z + 0.06 * s)
            hip = _empty(f"{self.name}_hip_{side}", hip_location, self.root)
            knee = _empty(f"{self.name}_knee_{side}", knee_location, hip)
            _rod(f"{self.name}_thigh_outline_{side}", hip_location, knee_location,
                 0.105 * s, self.ink, hip)
            _rod(f"{self.name}_thigh_white_{side}",
                 (hip_location[0], y - 0.026 * s, hip_location[2]),
                 (knee_location[0], y - 0.026 * s, knee_location[2]),
                 0.066 * s, self.white, hip)
            _rod(f"{self.name}_shin_outline_{side}", knee_location, foot_location,
                 0.09 * s, self.ink, knee)
            _rod(f"{self.name}_shin_white_{side}",
                 (knee_location[0], y - 0.026 * s, knee_location[2]),
                 (foot_location[0], y - 0.026 * s, foot_location[2]),
                 0.055 * s, self.white, knee)
            shoe = _ellipse(
                f"{self.name}_shoe_{side}", (x + side * 0.30 * s, y - 0.14 * s, z + 0.06 * s),
                (0.22 * s, 0.095 * s, 1), self.ink, knee, segments=18,
            )
            self.hips.append(hip)
            self.knees.append(knee)
            self.feet.append(shoe)

    def _set_expression_state(self, emotion):
        preset = EXPRESSIONS.get(emotion, EXPRESSIONS["curiosity"])
        self.current_expression = emotion
        for side, sign in enumerate((-1, 1)):
            eye_scale = preset["eye_open"]
            sclera = self.eye_sclera[side]
            iris = self.irises[side]
            pupil = self.pupils[side]
            sclera.scale.y = 0.15 * self.scale * eye_scale
            iris.scale.y = 0.09 * self.scale * min(1.0, eye_scale + 0.12)
            pupil.scale.y = 0.057 * self.scale * min(1.0, eye_scale + 0.16)
            look = preset["gaze"][0] * self.scale
            iris.location.x = sign * 0.205 * self.scale + look
            pupil.location.x = sign * 0.205 * self.scale + look
            self.brows[side].location.z = (
                self.brow_base_locations[side] + preset["brow_raise"] * self.scale
            )
            self.brows[side].rotation_euler.y = sign * preset["brow_tilt"]
            self.lids[side].hide_render = eye_scale > 0.62
            self.lids[side].scale.y = 0.002 * self.scale if eye_scale > 0.62 else 0.13 * self.scale
        mouth = preset["mouth"]
        for shape, obj in self.mouth_shapes.items():
            obj.hide_render = shape != mouth
            obj.hide_viewport = shape != mouth

    def set_expression(self, emotion, frame=None):
        if emotion not in EXPRESSIONS:
            emotion = "curiosity"
        self._set_expression_state(emotion)
        if frame is not None:
            for obj in [*self.eye_sclera, *self.irises, *self.pupils]:
                obj.keyframe_insert("scale", frame=frame)
                obj.keyframe_insert("location", frame=frame)
            for brow in self.brows:
                brow.keyframe_insert("location", frame=frame)
                brow.keyframe_insert("rotation_euler", frame=frame)
            for shape, obj in self.mouth_shapes.items():
                obj.keyframe_insert("hide_render", frame=frame)
                obj.keyframe_insert("hide_viewport", frame=frame)
            for lid in self.lids:
                lid.keyframe_insert("scale", frame=frame)
                lid.keyframe_insert("hide_render", frame=frame)
        return self

    def _pose_arms(self, frame, angles, elbow_angles):
        for side, shoulder in enumerate(self.shoulders):
            shoulder.rotation_euler[1] = angles[side]
            shoulder.keyframe_insert("rotation_euler", frame=frame)
        for side, elbow in enumerate(self.elbows):
            elbow.rotation_euler[1] = elbow_angles[side]
            elbow.keyframe_insert("rotation_euler", frame=frame)

    def animate(self, start, end, action, emotion, index=0, fps=30, partner=None):
        """Act through an anticipation, readable action pose, and settle/reaction."""
        start = int(start)
        end = max(start + 2, int(end))
        span = end - start
        anticipation = start + max(1, round(span * 0.14))
        contact = start + max(2, round(span * 0.60))
        follow = start + max(3, round(span * 0.82))
        self.root.keyframe_insert("location", frame=start)

        if action in {"walk", "run"}:
            distance = (1.05 if action == "walk" else 1.65) * (1 if index == 0 else -1)
            self.root.location.x = self.origin.x + distance
            self.root.keyframe_insert("location", frame=end)
            cycle_frames = max(3, round(fps * (0.56 if action == "run" else 0.92)))
            for frame in range(start, end + 1, cycle_frames):
                phase = (frame - start) * 2 * math.pi / cycle_frames
                for side, hip in enumerate(self.hips):
                    hip.rotation_euler.y = math.sin(phase + side * math.pi) * (0.68 if action == "run" else 0.46)
                    hip.keyframe_insert("rotation_euler", frame=frame)
                    self.knees[side].rotation_euler.y = max(0.0, math.cos(phase + side * math.pi)) * 0.65
                    self.knees[side].keyframe_insert("rotation_euler", frame=frame)
                self.root.location.z = self.origin.z + abs(math.sin(phase * 2)) * (0.055 if action == "run" else 0.025)
                self.root.keyframe_insert("location", index=2, frame=frame)
            self.root.location.z = self.origin.z
            self.root.keyframe_insert("location", frame=end)
            for side, shoulder in enumerate(self.shoulders):
                shoulder.rotation_euler.y = math.sin((end - start) * 2 * math.pi / cycle_frames + side * math.pi) * 0.45
                shoulder.keyframe_insert("rotation_euler", frame=end)
        else:
            self.root.keyframe_insert("location", frame=end)
            for hip in self.hips:
                hip.rotation_euler.y = 0
                hip.keyframe_insert("rotation_euler", frame=start)
                hip.keyframe_insert("rotation_euler", frame=end)

        self._pose_arms(start, (0.20, -0.15), (0.12, -0.12))
        arm_poses = {
            "point": ((0.15, -1.48), (0.12, -0.62)),
            "discover": ((0.10, -1.38), (0.08, -0.68)),
            "reach": ((0.12, -1.72), (0.02, -0.88)),
            "grab": ((0.10, -1.60), (0.02, -0.95)),
            "lift": ((-0.12, -1.98), (-0.12, -0.82)),
            "carry": ((-0.22, -1.05), (-0.25, -0.75)),
            "gesture": ((-0.55, -0.86), (-0.48, -0.26)),
            "speak": ((-0.48, -0.70), (-0.44, -0.22)),
            "react": ((-0.30, -0.55), (-0.55, -0.32)),
            "turn": ((-0.22, -0.18), (0.10, 0.10)),
            "look": ((0.05, 0.0), (0.05, 0.0)),
            "walk": ((0.4, -0.4), (0.0, 0.0)),
            "run": ((0.68, -0.68), (-0.05, -0.05)),
        }
        angles, elbows = arm_poses.get(action, arm_poses["gesture"])
        self._pose_arms(anticipation, (angles[0] * 0.55, angles[1] * 0.55),
                        (elbows[0] * 0.5, elbows[1] * 0.5))
        self._pose_arms(contact, angles, elbows)
        self._pose_arms(follow, (angles[0] * 0.84, angles[1] * 0.84),
                        (elbows[0] * 0.9, elbows[1] * 0.9))
        self._pose_arms(end, (angles[0] * 0.5, angles[1] * 0.5),
                        (elbows[0] * 0.5, elbows[1] * 0.5))

        self.head_pivot.rotation_euler.y = 0
        self.head_pivot.keyframe_insert("rotation_euler", frame=start)
        self.head_pivot.rotation_euler.y = -0.12 if index == 0 else 0.17
        self.head_pivot.keyframe_insert("rotation_euler", frame=contact)
        self.head_pivot.rotation_euler.z = 0.05 if index == 0 else -0.045
        self.head_pivot.keyframe_insert("rotation_euler", frame=end)

        anticipation_emotion = "curiosity" if action in {"discover", "reach", "grab", "lift"} else "determination"
        self.set_expression(anticipation_emotion, start)
        self.set_expression(emotion, contact)
        settle_emotion = "excitement" if action in {"discover", "lift", "carry"} else emotion
        self.set_expression(settle_emotion, follow)
        self.set_expression(emotion, end)

        if action in {"grab", "lift", "carry"}:
            self.hands[1].rotation_euler.y = -0.5
            self.hands[1].keyframe_insert("rotation_euler", frame=contact)
            self.hands[1].rotation_euler.y = -0.9
            self.hands[1].keyframe_insert("rotation_euler", frame=follow)

        if partner is not None:
            self.look_at_partner(partner, anticipation, contact, end)
        self.keyframes.extend((start, anticipation, contact, follow, end))

    def look_at_partner(self, partner, start, focus, end):
        direction = 1 if partner.origin.x > self.origin.x else -1
        self.head_pivot.rotation_euler.y = -direction * 0.18
        self.head_pivot.keyframe_insert("rotation_euler", frame=start)
        self.head_pivot.rotation_euler.y = direction * 0.18
        self.head_pivot.keyframe_insert("rotation_euler", frame=focus)
        self.head_pivot.rotation_euler.y = direction * 0.10
        self.head_pivot.keyframe_insert("rotation_euler", frame=end)
