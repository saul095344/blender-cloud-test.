"""White 2D stickman cards in a 3D scene: flat camera-facing planes with a black ink outline
(outline = slightly larger black disc/limb behind the white one). Not a 3D mannequin."""
import math
import bpy
from mathutils import Vector
from .util import link
from . import materials as M
from .expressions import EXPRESSIONS

class StickCharacter:
    def __init__(self, name, loc, scale=1.0, coll=None, outfit=None):
        self.name = name; self.scale = scale; self.coll = coll
        self.root = bpy.data.objects.new(name + "_root", None); link(self.root, coll)
        self.root.location = loc
        self.white, self.ink = M.card_white(), M.ink()
        self.outfit = outfit or {}
        self.parts = {}
        self._build()

    def _disc(self, nm, r, loc, mat, z):
        bpy.ops.mesh.primitive_circle_add(vertices=40, radius=r, fill_type='NGON', location=(0, 0, 0))
        ob = bpy.context.active_object; ob.name = f"{self.name}_{nm}"
        for c in ob.users_collection: c.objects.unlink(ob)
        link(ob, self.coll); ob.parent = self.root
        ob.rotation_euler = (math.pi / 2, 0, 0)       # face -Y (camera looks along +Y/ +X; root is rotated by caller)
        ob.location = (loc[0], z, loc[1]); ob.data.materials.append(mat)
        return ob

    def _limb(self, nm, pts, width, mat, y):
        cu = bpy.data.curves.new(f"{self.name}_{nm}", 'CURVE'); cu.dimensions = '3D'
        cu.bevel_depth = width; cu.bevel_resolution = 3; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        for p, (x, z) in zip(sp.points, pts): p.co = (x, y, z, 1)
        ob = bpy.data.objects.new(f"{self.name}_{nm}", cu); link(ob, self.coll); ob.parent = self.root
        cu.materials.append(mat); return ob

    def _build(self, pose=None):
        s = self.scale
        # skeleton in card space (x right, z up), proportions fixed for consistency between scenes
        head_r, torso = 0.30 * s, 0.75 * s
        neck = (0, 1.30 * s); hip = (0, 0.62 * s)
        pose = pose or dict(arm_l=[(0, 1.2 * s), (-0.35 * s, 0.95 * s), (-0.50 * s, 0.70 * s)],
                            arm_r=[(0, 1.2 * s), (0.35 * s, 0.95 * s), (0.50 * s, 0.70 * s)],
                            leg_l=[hip, (-0.12 * s, 0.32 * s), (-0.14 * s, 0.0)],
                            leg_r=[hip, (0.12 * s, 0.32 * s), (0.14 * s, 0.0)])
        self.pose = pose
        # outlines first (thicker, black, slightly behind), then white cores on top
        self.parts["torso_o"] = self._limb("torso_o", [neck, hip], 0.052 * s, self.ink, 0.002)
        self.parts["torso"] = self._limb("torso", [neck, hip], 0.034 * s, self.white, -0.002)
        for k in ("arm_l", "arm_r", "leg_l", "leg_r"):
            self.parts[k + "_o"] = self._limb(k + "_o", pose[k], 0.046 * s, self.ink, 0.002)
            self.parts[k] = self._limb(k, pose[k], 0.028 * s, self.white, -0.002)
        self.parts["head_o"] = self._disc("head_o", head_r * 1.09, (0, 1.30 * s + head_r), self.ink, 0.004)
        self.parts["head"] = self._disc("head", head_r, (0, 1.30 * s + head_r), self.white, 0.0)
        self.head_c = (0, 1.30 * s + head_r); self.head_r = head_r
        self.set_expression("neutral")

    def set_expression(self, name):
        e = EXPRESSIONS[name]; s = self.scale; hr = self.head_r; cx, cz = self.head_c
        for k in [k for k in self.parts if k.startswith(("eye", "brow", "mouth", "pupil"))]:
            bpy.data.objects.remove(self.parts.pop(k), do_unlink=True)
        for side, sgn, brow in (("l", -1, e["brow_l"]), ("r", 1, e["brow_r"])):
            ex = cx + sgn * hr * 0.42; ez = cz + hr * 0.12
            eo = self._disc(f"eye_{side}", hr * 0.22 * 1.0, (ex, ez), self.white, -0.006)
            eo.scale = (1, 1, e["eye_open"]); self.parts[f"eye_{side}"] = eo
            ro = self._disc(f"eyeo_{side}", hr * 0.25, (ex, ez), self.ink, -0.004)
            ro.scale = (1, 1, e["eye_open"]); self.parts[f"eyeo_{side}"] = ro
            pu = self._disc(f"pupil_{side}", hr * 0.09, (ex + e["pupil"][0] * hr * 0.1, ez + e["pupil"][1] * hr * 0.1), self.ink, -0.008)
            self.parts[f"pupil_{side}"] = pu
            bz = ez + hr * (0.30 + 0.25 * brow[0]); tilt = brow[1] * sgn * -1
            self.parts[f"brow_{side}"] = self._limb(f"brow_{side}", [(ex - hr * 0.2, bz - tilt * hr * 0.12), (ex + hr * 0.2, bz + tilt * hr * 0.12)], 0.012 * s, self.ink, -0.01)
        w, curve, op = e["mouth"]
        mz = cz - hr * 0.45
        pts = [(cx + (i / 6 - 0.5) * 2 * hr * w * 0.7, mz - curve * hr * 0.25 * (1 - ((i / 3) - 1) ** 2)) for i in range(7)]
        self.parts["mouth"] = self._limb("mouth", pts, 0.012 * s, self.ink, -0.01)
        if op > 0.05:
            m = self._disc("mouth_open", hr * 0.2 * op + hr * 0.05, (cx, mz - hr * 0.08), self.ink, -0.009)
            self.parts["mouth_open"] = m
