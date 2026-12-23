"""Reusable props and historical objects."""
import math
import bpy
from mathutils import Vector, Matrix
from .util import mesh_object, link, rng, set_tint

def _catmull(pts, n):
    """Smooth a list of (r,h) control points into n samples (centripetal-free Catmull-Rom)."""
    P_ = [pts[0]] + list(pts) + [pts[-1]]; out = []
    per = max(1, n // (len(pts) - 1))
    for i in range(1, len(P_) - 2):
        p0, p1, p2, p3 = P_[i - 1], P_[i], P_[i + 1], P_[i + 2]
        for k in range(per):
            t = k / per; t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[a]) + (-p0[a] + p2[a]) * t + (2 * p0[a] - 5 * p1[a] + 4 * p2[a] - p3[a]) * t2 +
                                    (-p0[a] + 3 * p1[a] - 3 * p2[a] + p3[a]) * t3) for a in (0, 1)))
    out.append(pts[-1]); return out

def _lathe(name, profile, mat, coll=None, seg=40, cap_top=True, jag=0.0, seed=0, groove=0.0):
    """Surface of revolution from (radius, height) samples. `jag` roughens the top rim (broken pottery)."""
    r_ = rng(seed); verts, faces = [], []
    for ri, (r, h) in enumerate(profile):
        rr = r * (1 + groove * math.sin(h * 55.0))
        for i in range(seg):
            a = 2 * math.pi * i / seg
            hh = h + (jag * (r_.random() - 0.3) * (1 if ri == len(profile) - 1 else 0))
            if ri == len(profile) - 1 and jag:
                hh -= jag * 1.5 * max(0.0, math.sin(a * 2.0 + seed))
            verts.append((rr * math.cos(a), rr * math.sin(a), hh))
    rings = len(profile)
    for k in range(rings - 1):
        for i in range(seg):
            a, b = k * seg + i, k * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    bot = len(verts); verts.append((0, 0, profile[0][1]))
    for i in range(seg):
        faces.append((bot, (i + 1) % seg, i))
    if cap_top:
        top = len(verts); verts.append((0, 0, profile[-1][1]))
        for i in range(seg):
            faces.append(((rings - 1) * seg + i, (rings - 1) * seg + (i + 1) % seg, top))
    return mesh_object(name, verts, faces, mat, coll)

# control profile: toe knob, narrow base, wide shoulder, neck, thick rolled rim
AMPHORA_PROFILE = [(0.02, 0.0), (0.06, 0.05), (0.14, 0.20), (0.25, 0.46), (0.31, 0.72),
                   (0.28, 0.98), (0.19, 1.20), (0.115, 1.34), (0.105, 1.48), (0.13, 1.55), (0.155, 1.60), (0.15, 1.66), (0.105, 1.67)]

def amphora(name, loc, rot, scale, mat, coll=None, broken=False, handle_mat=None, seed=0):
    """Each amphora is individual: random belly width, height, neck, grooves; broken ones have a jagged,
    hollow, thickened rim."""
    r = rng(seed * 7 + 13)
    wf, hf = r.uniform(0.92, 1.10), r.uniform(0.94, 1.08)
    ctrl = [(rr * wf if 0.1 < h < 1.4 else rr, h * hf) for rr, h in AMPHORA_PROFILE]
    if broken:
        cut = r.randint(6, 8); ctrl = ctrl[:cut]
    prof = _catmull(ctrl, 60 if not broken else 40)
    ob = _lathe(name, prof, mat, coll, cap_top=not broken, jag=0.05 if broken else 0.0, seed=seed, groove=0.012)
    if broken:
        so = ob.modifiers.new("wall", 'SOLIDIFY'); so.thickness = 0.03; so.offset = -1
    else:
        top = ctrl[-4][1]
        for sgn in (-1, 1):
            cu = bpy.data.curves.new(name + "_h", 'CURVE'); cu.dimensions = '3D'
            cu.bevel_depth = 0.04; cu.bevel_resolution = 3
            sp = cu.splines.new('BEZIER'); sp.bezier_points.add(2)
            hr = ctrl[-4][0]
            pts = [(sgn * (hr * 0.95), 0, top * 0.97), (sgn * (hr + 0.20), 0, top * 0.93), (sgn * 0.28 * wf, 0, ctrl[5][1] * 1.02)]
            for bp, p in zip(sp.bezier_points, pts):
                bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
            h = bpy.data.objects.new(name + "_handle", cu)
            link(h, coll); h.parent = ob
            cu.materials.append(handle_mat or mat)
    ob.location = loc; ob.rotation_euler = rot; ob.scale = (scale,) * 3
    return ob

def rock(name, loc, size, mat, seed=0, coll=None):
    r = rng(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=loc)
    ob = bpy.context.active_object; ob.name = name
    for v in ob.data.vertices:
        d = 0.75 + 0.5 * r.random()
        v.co *= d
    ob.scale = (size * (0.8 + 0.5 * r.random()), size * (0.8 + 0.5 * r.random()), size * 0.55)
    ob.rotation_euler = (r.random() * 0.4, r.random() * 0.4, r.random() * 6.28)
    for p in ob.data.polygons: p.use_smooth = True
    ob.data.materials.append(mat)
    if coll:
        for c in ob.users_collection: c.objects.unlink(ob)
        coll.objects.link(ob)
    return ob

def seaweed(name, base, height, mat, seed=0, coll=None, sway=0.5):
    r = rng(seed)
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'
    cu.bevel_depth = 0.0; cu.extrude = 0.045; cu.twist_mode = 'MINIMUM'
    sp = cu.splines.new('POLY'); n = 9; sp.points.add(n - 1)
    ph = r.random() * 6.28; dirx = r.uniform(-1, 1); diry = r.uniform(-1, 1)
    for i in range(n):
        t = i / (n - 1)
        sp.points[i].co = (base[0] + dirx * sway * t * t + 0.12 * math.sin(ph + 5 * t),
                           base[1] + diry * sway * t * t + 0.12 * math.cos(ph + 4 * t),
                           base[2] + height * t, 1)
    cu.bevel_factor_start = 0.0
    # taper
    cu.taper_object = None
    ob = bpy.data.objects.new(name, cu); link(ob, coll); cu.materials.append(mat)
    return ob

def fish(name, loc, length, mat, yaw=0.0, coll=None):
    # body = squashed sphere, tail = flat cone
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.5, location=loc)
    body = bpy.context.active_object; body.name = name
    body.scale = (length * 0.5, length * 0.13, length * 0.2)
    bpy.ops.mesh.primitive_cone_add(vertices=3, radius1=length * 0.2, depth=length * 0.0 + 0.001,
                                    location=(loc[0] - length * 0.55, loc[1], loc[2]))
    tail = bpy.context.active_object; tail.name = name + "_tail"
    tail.rotation_euler = (0, math.pi / 2, 0); tail.scale = (1, 0.12, 1.4)
    for o in (body, tail):
        o.data.materials.append(mat)
        for p in o.data.polygons: p.use_smooth = True
    tail.parent = body; tail.matrix_parent_inverse = body.matrix_world.inverted()
    body.rotation_euler = (0, 0, yaw)
    return body

def bronze_lump(name, loc, size, mat, coll=None, seed=3):
    r = rng(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1.0, location=loc)
    ob = bpy.context.active_object; ob.name = name
    for v in ob.data.vertices:
        v.co *= 0.8 + 0.4 * r.random()
    ob.scale = (size, size * 0.35, size * 0.8)
    ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def gear(name, loc, teeth, radius, thickness, mat, coll=None, rot=(0, 0, 0)):
    """Simple triangular-tooth gear (used from scene 4 on)."""
    verts, faces = [], []
    n = teeth * 2
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = radius if i % 2 == 0 else radius * 0.86
        for z in (0, thickness):
            verts.append((rr * math.cos(a), rr * math.sin(a), z))
    for i in range(n):
        a, b = 2 * i, 2 * ((i + 1) % n)
        faces.append((a, b, b + 1, a + 1))
    faces.append(tuple(2 * i for i in range(n)))
    faces.append(tuple(2 * i + 1 for i in reversed(range(n))))
    ob = mesh_object(name, verts, faces, mat, coll, smooth=False)
    ob.location = loc; ob.rotation_euler = rot
    return ob


def timber_sweep(name, pts, w0, w1, d0, d1, mat, coll=None, seed=0, break_top=0.0, tint=(1, 1, 1)):
    """Hewn timber of rectangular section swept along a polyline lying in a plane containing X.
    Width (w, along X) and depth (d, in-plane normal) taper from base to top. `break_top` > 0 slants/rough-cuts
    the top end like a snapped rib. Slightly irregular so no two pieces match."""
    r = rng(seed); n = len(pts); verts, faces = [], []
    X = Vector((1, 0, 0))
    for i, p in enumerate(pts):
        a = Vector(pts[max(0, i - 1)]); b = Vector(pts[min(n - 1, i + 1)])
        T = (b - a).normalized(); N = T.cross(X).normalized()
        t = i / max(1, n - 1)
        w = (w0 + (w1 - w0) * t) * (1 + 0.08 * (r.random() - 0.5)); d = (d0 + (d1 - d0) * t) * (1 + 0.08 * (r.random() - 0.5))
        c = Vector(p) + N * 0.012 * math.sin(i * 1.7 + seed)
        for sx, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v = c + X * (sx * w / 2) + N * (sn * d / 2)
            if i == n - 1 and break_top:
                v = v + T * break_top * (0.4 + 1.2 * r.random()) * (1 if sx > 0 else 0.25)
            verts.append(tuple(v))
    for i in range(n - 1):
        for k in range(4):
            a, b = i * 4 + k, i * 4 + (k + 1) % 4
            faces.append((a, b, b + 4, a + 4))
    faces.append((0, 1, 2, 3)); faces.append(tuple((n - 1) * 4 + k for k in (3, 2, 1, 0)))
    ob = mesh_object(name, verts, faces, mat, coll, smooth=False)
    bv = ob.modifiers.new("bevel", 'BEVEL'); bv.width = 0.012; bv.segments = 1
    set_tint(ob, tint)
    return ob

def pebble_field(name, positions, mat, coll, seed=0):
    """Many pebbles/shell fragments sharing one mesh (cheap). positions: list of (x,y,z,size)."""
    r = rng(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
    proto = bpy.context.active_object; proto.name = name + "_proto"
    for pl in proto.data.polygons: pl.use_smooth = True
    for v in proto.data.vertices: v.co *= 0.75 + 0.5 * r.random()
    proto.data.materials.append(mat)
    for c in proto.users_collection: c.objects.unlink(proto)
    coll.objects.link(proto); proto.location = (0, 0, -60)
    for i, (x, y, z, sz) in enumerate(positions):
        ob = bpy.data.objects.new(f"{name}{i}", proto.data); coll.objects.link(ob)
        ob.location = (x, y, z); s = sz
        ob.scale = (s * (0.8 + 0.6 * r.random()), s * (0.8 + 0.6 * r.random()), s * 0.45)
        ob.rotation_euler = (0, 0, r.random() * 6.28)


def fish_mesh(name, loc, length, mat, fin_mat, heading, seed=0, coll=None, pitch=0.0):
    """A recognisable side-on fish built from real geometry: tapered body loft (deep belly, slim tail stalk),
    forked tail fin, dorsal / anal / pectoral fins, dark eye. Local axes: +X nose, Y lateral, Z up.
    `heading` is the world-space swim direction (unit Vector, horizontal)."""
    r = rng(seed); L = 1.0                      # built at unit length; object scale = real length (keeps shader coords constant)
    rings, seg = 22, 14
    verts, faces = [], []
    for i in range(rings):
        u = i / (rings - 1)
        x = L * (0.5 - u)                       # nose at +x/2 ... tail stalk at -x/2
        # half height: rounded snout, deep mid-body, narrow caudal peduncle
        a = L * 0.19 * (math.sin(math.pi * min(1.0, u * 1.02) ** 0.7) ** 0.75) * (1.0 - 0.52 * u ** 1.6) + L * 0.012
        b = a * 0.34
        zoff = -a * 0.06 * (1 - u)             # belly slightly deeper than back
        for k in range(seg):
            th = 2 * math.pi * k / seg
            verts.append((x, b * math.cos(th), zoff + a * math.sin(th)))
    for i in range(rings - 1):
        for k in range(seg):
            a_, b_ = i * seg + k, i * seg + (k + 1) % seg
            faces.append((a_, b_, b_ + seg, a_ + seg))
    nose = len(verts); verts.append((L * 0.5 + L * 0.01, 0, 0))
    for k in range(seg): faces.append((nose, (k + 1) % seg, k))
    tail_c = len(verts); verts.append((-L * 0.5 - 0.003, 0, 0))
    for k in range(seg): faces.append(((rings - 1) * seg + k, (rings - 1) * seg + (k + 1) % seg, tail_c))
    body = mesh_object(name, verts, faces, mat, coll)
    # fins: thin flat shapes (single mesh, double-sided by thickness)
    fv, ff = [], []
    def tri(p0, p1, p2, t=0.004):
        base = len(fv)
        for q in (p0, p1, p2): fv.append((q[0], q[1] + t, q[2]))
        for q in (p0, p1, p2): fv.append((q[0], q[1] - t, q[2]))
        ff.extend([(base, base + 1, base + 2), (base + 5, base + 4, base + 3)])
    tx = -L * 0.5
    tri((tx + 0.01 * L, 0, 0.012 * L), (tx - 0.26 * L, 0, 0.22 * L), (tx - 0.13 * L, 0, 0.0))           # upper lobe
    tri((tx + 0.01 * L, 0, -0.012 * L), (tx - 0.13 * L, 0, 0.0), (tx - 0.26 * L, 0, -0.22 * L))          # lower lobe
    tri((L * 0.14, 0, L * 0.18), (-L * 0.20, 0, L * 0.17), (-L * 0.28, 0, L * 0.05))                      # dorsal
    tri((-L * 0.10, 0, L * 0.19), (-L * 0.18, 0, L * 0.30), (-L * 0.28, 0, L * 0.06))
    tri((-L * 0.18, 0, -L * 0.12), (-L * 0.34, 0, -L * 0.17), (-L * 0.30, 0, -L * 0.04))                  # anal
    tri((L * 0.18, L * 0.05, -L * 0.04), (L * 0.05, L * 0.12, -L * 0.14), (L * 0.06, L * 0.05, -L * 0.02))  # pectoral
    tri((L * 0.18, -L * 0.05, -L * 0.04), (L * 0.05, -L * 0.12, -L * 0.14), (L * 0.06, -L * 0.05, -L * 0.02))
    fins = mesh_object(name + "_fins", fv, ff, fin_mat, coll, smooth=False)
    fins.parent = body
    for sgn in (-1, 1):                          # eyes
        bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=L * 0.022,
                                             location=(L * 0.33, sgn * L * 0.062, L * 0.025))
        e = bpy.context.active_object; e.name = f"{name}_eye{sgn}"; e.data.materials.append(bpy.data.materials.get("FishEye") or _eye_mat())
        for c in e.users_collection: c.objects.unlink(e)
        link(e, coll); e.parent = body
    body.location = loc; body.scale = (length,) * 3
    yaw = math.atan2(heading[1], heading[0])
    body.rotation_euler = (r.uniform(-0.12, 0.12), pitch, yaw)
    return body

def _eye_mat():
    m = bpy.data.materials.new("FishEye"); m.use_nodes = True
    from .util import set_input
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    set_input(b, 'Base Color', (0.01, 0.01, 0.01, 1)); set_input(b, 'Roughness', 0.2)
    return m
