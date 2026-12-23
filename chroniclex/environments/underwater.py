"""Underwater environment kit: seabed, ancient hull, cargo, marine life. All deterministic (seeded)."""
import math
import bpy
from mathutils import Vector, noise
from ..util import mesh_object, link, rng, collection, set_tint, set_tint_per_vertex
from .. import materials as M
from .. import props as P

HULL_LEN = 15.0
HULL_HALF = HULL_LEN / 2

def beam(x):
    """Half-width of the hull at station x (bow at +x, stern at -x)."""
    u = max(0.0, 1 - (x / (HULL_HALF + 0.4)) ** 2)
    return 0.35 + 2.55 * u ** 0.7

def _n(x, y, z=0.0, s=1.0):
    return noise.noise(Vector((x * s, y * s, z)))

def ground(x, y):
    """Seabed height without ripples. Sand banks pile against the hull; interior silted up."""
    h = 0.45 * _n(x, y, 1.3, 0.12) + 0.10 * _n(x, y, 7.1, 0.6) + 0.04 * _n(x, y, 4.4, 2.5)
    if abs(x) < HULL_HALF + 1:
        d = abs(y) - beam(x)
        h += 0.55 * math.exp(-(d / 1.0) ** 2)
    h += 0.012 * max(0, y) ** 1.2 - 0.02 * max(0, -y)
    return h

def ripple(x, y):
    """Irregular wave-ripples: wandering crests, varying wavelength/amplitude, patchy (no regular stripes)."""
    warp = 2.2 * _n(x, y, 3.0, 0.22) + 0.6 * _n(x, y, 8.0, 0.9)
    ang = 0.9 + 0.8 * _n(x, y, 5.0, 0.07)
    proj = x * math.cos(ang) + y * math.sin(ang)
    k = 2 * math.pi / (0.42 + 0.22 * (0.5 + _n(x, y, 9.0, 0.11)))
    amp = max(0.0, 0.034 * (0.15 + 1.1 * (0.5 + 0.9 * _n(x, y, 11.0, 0.18))))
    return amp * math.sin(k * (proj + warp)) + 0.006 * _n(x, y, 2.0, 6.0)

def seabed(coll, size=90.0, res=200):
    """Coarse full-size seabed + a fine ripple-resolved patch around the camera lane."""
    verts, faces = [], []
    step = size / res
    for j in range(res + 1):
        for i in range(res + 1):
            x = -size / 2 + i * step; y = -size / 2 + j * step
            verts.append((x, y, ground(x, y) - 0.05))
    for j in range(res):
        for i in range(res):
            a = j * (res + 1) + i
            faces.append((a, a + 1, a + res + 2, a + res + 1))
    sand = M.sand()
    mesh_object("SeabedFar", verts, faces, sand, coll)
    # fine patch
    x0, x1, y0, y1, st = -17.0, 8.0, -15.0, 5.0, 0.085
    nx, ny = int((x1 - x0) / st), int((y1 - y0) / st)
    verts, faces = [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + i * st; y = y0 + j * st
            f = min(1.0, min(x - x0, x1 - x, y - y0, y1 - y) / 2.5)          # fade to the coarse mesh at edges
            f = f * f * (3 - 2 * f)
            verts.append((x, y, ground(x, y) + ripple(x, y) * f - 0.05 * (1 - f)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh_object("SeabedNear", verts, faces, sand, coll)

def _hull_point(x, t, cap, inset=0.0):
    w = beam(x) - inset
    a = math.pi * t
    return (x, w * math.cos(a), 0.18 + cap * math.cos(a) ** 2)

def _break_limit(x, side, seed):
    """Jagged, noisy height above which the hull has rotted/snapped away (different per side)."""
    base = 5.2 if side > 0 else 3.3
    return base * (0.72 + 0.45 * (0.5 + 0.9 * _n(x * 1.7, side * 3.1, seed, 0.45))) * (1 - 0.30 * (abs(x) / HULL_HALF) ** 2)

def shipwreck(coll, seed=11):
    r = rng(seed)
    rib_mat = M.wood("HullRib", (0.22, 0.14, 0.08), algae=0.4, grain='z')
    plank_mat = M.wood("HullPlank", (0.26, 0.17, 0.10), algae=0.4, grain='x')
    heavy_mat = M.wood("HullKeel", (0.16, 0.10, 0.06), algae=0.5, grain='x', silt_height=1.6)
    stations = [(-HULL_HALF + 0.3) + i * 0.95 for i in range(int(HULL_LEN / 0.95))]
    # keel: a big squared beam, rising to broken ends
    kp = [(x, 0.0, 0.14) for x in stations]
    P.timber_sweep("Keel", kp, 0.30, 0.30, 0.30, 0.30, heavy_mat, coll, seed=1, tint=(0.9, 0.85, 0.8))
    # ribs: tapering hewn timbers, each broken at its own height, slightly leaning
    for si, x in enumerate(stations):
        if r.random() < 0.10: continue
        cap = 5.2 * (1 - 0.35 * (abs(x) / HULL_HALF) ** 2)
        for side, (t0, t1) in ((-1, (0.0, 0.5)), (1, (0.5, 1.0))):
            lim = _break_limit(x, side, seed) * (0.75 + 0.35 * r.random())
            pts = []; N = 30
            lean = r.uniform(-0.06, 0.06); jx = r.uniform(-0.05, 0.05)
            for k in range(N):
                t = t0 + (t1 - t0) * k / (N - 1)
                if side < 0: t = t1 - (t1 - t0) * k / (N - 1) if False else t
                px, py, pz = _hull_point(x, t, cap, inset=0.16)
                if pz > lim: break
                pts.append((px + jx + lean * pz * 0.2, py, pz))
            if side < 0: pts = sorted(pts, key=lambda p: p[2])      # start at the keel end
            else: pts = sorted(pts, key=lambda p: p[2])
            if len(pts) < 4: continue
            tint = (r.uniform(0.7, 1.2), r.uniform(0.7, 1.1), r.uniform(0.7, 1.05))
            P.timber_sweep(f"Rib{si}{'p' if side < 0 else 's'}", pts, 0.19, 0.10, 0.22, 0.11, rib_mat, coll,
                           seed=si * 2 + (side > 0), break_top=r.uniform(0.0, 0.35), tint=tint)
    # strakes: long boards spanning several stations, uneven ends, varied outward offset, some missing
    verts, faces, cols = [], [], []
    bands = 18
    for side, (ta, tb) in ((-1, (0.0, 0.5)), (1, (0.5, 1.0))):
        for bnd in range(bands):
            t0 = ta + (tb - ta) * bnd / bands + 0.001; t1 = ta + (tb - ta) * (bnd + 1) / bands - 0.001
            s = 0
            while s < len(stations) - 1:
                span = r.randint(2, 4); e = min(len(stations) - 1, s + span)
                tint = (r.uniform(0.65, 1.25), r.uniform(0.65, 1.15), r.uniform(0.6, 1.05))
                off = r.uniform(-0.01, 0.05); lift = r.uniform(0.0, 0.04)
                skip = r.random() < 0.035
                for i in range(s, e):
                    xa, xb = stations[i], stations[i + 1] - 0.03
                    p = [_hull_point(xa, t0, 5.2), _hull_point(xa, t1, 5.2), _hull_point(xb, t1, 5.2), _hull_point(xb, t0, 5.2)]
                    zmax = max(q[2] for q in p)
                    if skip or zmax > _break_limit((xa + xb) / 2, side, seed + 5): continue
                    if r.random() < 0.05 + 0.22 * max(0.0, zmax / 5.2) ** 2: continue      # random rotted gaps, more near the top
                    thick = r.uniform(0.09, 0.13)
                    outer = [(q[0], q[1] * (1 + off * 0.4 * (1 if q[1] > 0 else -1)), q[2] + lift) for q in p]
                    inner = [(q[0], q[1] * 0.965, q[2] + thick) for q in p]
                    base = len(verts); verts.extend(outer + inner); cols.extend([tint] * 8)
                    for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
                        faces.append(tuple(base + q for q in f))
                s = e
    ob = mesh_object("Planking", verts, faces, plank_mat, coll, smooth=False)
    set_tint_per_vertex(ob.data, cols)
    bv = ob.modifiers.new("bevel", 'BEVEL'); bv.width = 0.01; bv.segments = 1
    # stem & stern posts: heavy hewn timbers, snapped
    for name, x0, x1, h in (("Sternpost", -HULL_HALF - 0.2, -HULL_HALF - 0.6, 2.6), ("Stempost", HULL_HALF + 0.1, HULL_HALF + 0.7, 2.0)):
        pts = [(x0 + (x1 - x0) * (i / 7) ** 1.5, 0, 0.2 + h * i / 7) for i in range(8)]
        P.timber_sweep(name, pts, 0.28, 0.20, 0.28, 0.2, heavy_mat, coll, seed=4, break_top=0.3, tint=(0.9, 0.9, 0.85))
    # fallen mast + scattered loose timbers lying on the sand
    mast = P.timber_sweep("FallenMast", [(3.5 - 3.4 + i * 0.85, -4.6 + i * 0.13, ground(3.5, -4.6) + 0.17) for i in range(9)],
                          0.34, 0.26, 0.34, 0.26, heavy_mat, coll, seed=6, break_top=0.5)
    for i in range(9):
        x = r.uniform(-9, 6); y = r.choice((-1, 1)) * r.uniform(beam(x) + 0.4, beam(x) + 3.5)
        a = r.uniform(0, math.pi); L = r.uniform(0.8, 2.6)
        pts = [(x + math.cos(a) * L * k / 4, y + math.sin(a) * L * k / 4, ground(x, y) + 0.08 + 0.02 * k) for k in range(5)]
        # timber_sweep assumes a plane containing X; loose boards are laid flat, so use a boxed mesh instead
        _loose_board(f"LooseBoard{i}", (x, y, ground(x, y) + 0.08), a, L, r.uniform(0.18, 0.32), r.uniform(0.05, 0.10), plank_mat, coll,
                     (r.uniform(0.7, 1.2), r.uniform(0.7, 1.1), r.uniform(0.7, 1.0)), seed=i)

def _loose_board(name, loc, yaw, L, w, t, mat, coll, tint, seed=0):
    r = rng(seed)
    verts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (0, 1):
                j = r.uniform(-0.02, 0.02) if sx > 0 else 0
                verts.append((sx * L / 2 + j, sy * w / 2, sz * t))
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh_object(name, verts, faces, mat, coll, smooth=False)
    ob.location = loc; ob.rotation_euler = (r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08), yaw)
    set_tint(ob, tint)
    return ob

def cargo(coll, seed=5):
    """Amphorae: stacked inside the hull, spilled across the sand towards camera. Individually varied."""
    r = rng(seed)
    clay = [M.terracotta("AmphoraClayA"), M.terracotta("AmphoraClayB", (0.55, 0.26, 0.12)),
            M.terracotta("AmphoraClayC", (0.68, 0.34, 0.16))]
    n = 0
    for i in range(14):
        x = r.uniform(-4.5, 5.0); y = r.uniform(-1.4, 1.4)
        if abs(y) > beam(x) - 0.55: continue
        P.amphora(f"AmphoraIn{n}", (x, y, ground(x, y) - r.uniform(0.25, 0.55)),
                  (r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), r.random() * 6.28),
                  r.uniform(0.62, 0.78), clay[i % 3], coll, seed=n); n += 1
    for i in range(24):
        x = r.uniform(-8.5, 0.5); y = r.uniform(-5.6, -1.8) if i % 3 else r.uniform(1.5, 4.2)
        s = r.uniform(0.6, 0.78)
        lie = r.choice([math.pi / 2, math.pi / 2, -math.pi / 2, 0.15])
        P.amphora(f"AmphoraSpill{n}", (x, y, ground(x, y) + (0.22 * s if abs(lie) > 1 else -0.1)),
                  (lie + r.uniform(-0.3, 0.3), r.uniform(-0.3, 0.3), r.random() * 6.28), s,
                  clay[i % 3], coll, broken=(i % 7 == 3), seed=n); n += 1
    return n

def seafloor_dressing(coll, seed=9):
    r = rng(seed)
    st = M.stone("SeabedStone")
    weed = M.principled("Seagrass", (0.10, 0.20, 0.06), rough=0.55); kelp = M.principled("KelpBrown", (0.24, 0.17, 0.05), rough=0.55)
    for i in range(34):
        x = r.uniform(-18, 22); y = r.uniform(-14, 12)
        if abs(y) < beam(x) + 0.5 and abs(x) < HULL_HALF: continue
        if -12 < x < 1 and -10 < y < -2.5: continue
        P.rock(f"Rock{i}", (x, y, ground(x, y) + 0.05), r.uniform(0.25, 0.85), st, seed=i, coll=coll)
    for i in range(60):
        x = r.uniform(-14, 18); y = r.uniform(-11, 9)
        if -12 < x < 1 and -10 < y < -2.5: continue
        P.seaweed(f"Weed{i}", (x, y, ground(x, y) - 0.05), r.uniform(0.5, 1.5), weed if i % 2 else kelp, seed=i, coll=coll)
    for i in range(14):
        x = r.uniform(-6, 6); side = r.choice((-1, 1))
        y = side * (beam(x) + 0.05)
        P.seaweed(f"HullWeed{i}", (x, y, ground(x, y) + 0.2), r.uniform(1.2, 2.2), kelp, seed=100 + i, coll=coll)
    # pebbles, shell fragments and gravel: breaks up the sand and adds scale cues
    grit = M.principled("Pebble", (0.24, 0.21, 0.17), rough=0.85); shell = M.principled("ShellFrag", (0.48, 0.44, 0.37), rough=0.8)
    pos = []
    for i in range(420):
        x = r.uniform(-16, 7); y = r.uniform(-14, 4)
        pos.append((x, y, ground(x, y) + 0.01, r.uniform(0.02, 0.07)))
    P.pebble_field("Pebble", pos, grit, coll, seed=1)
    pos = []
    for i in range(160):
        x = r.uniform(-14, 6); y = r.uniform(-12, 3)
        pos.append((x, y, ground(x, y) + 0.01, r.uniform(0.02, 0.05)))
    P.pebble_field("Shell", pos, shell, coll, seed=2)

def marine_life(coll, seed=21):
    """Suspended particulate (marine snow). Fish are placed relative to the camera by fish_school()."""
    r = rng(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.012)
    proto = bpy.context.active_object; proto.name = "Particle"
    m = M.principled("Snow", (0.9, 0.95, 0.9), rough=1.0)
    proto.data.materials.append(m)
    for c in proto.users_collection: c.objects.unlink(proto)
    coll.objects.link(proto); proto.location = (0, 0, -50)
    for i in range(420):
        ob = bpy.data.objects.new(f"Snow{i}", proto.data)
        s = r.uniform(0.6, 1.8); ob.scale = (s, s, s)
        ob.location = (r.uniform(-14, 10), r.uniform(-7, 7), r.uniform(0.3, 6)); coll.objects.link(ob)

def build_wreck_site():
    coll = collection("Environment")
    seabed(coll); shipwreck(coll); n = cargo(coll); seafloor_dressing(coll); marine_life(coll)
    return dict(amphorae=n)


def cam_point(cam, x_ndc, y_ndc, depth):
    """World point seen at normalised screen coords (x,y in -1..1, +y up) at `depth` metres along the view axis.
    Uses the camera's real lens/sensor so placement is guaranteed to land where we aim it."""
    import bpy as _b
    sc = _b.context.scene; cd = cam.data
    aspect = sc.render.resolution_x / sc.render.resolution_y
    th = (cd.sensor_height / 2) / cd.lens                 # sensor_fit VERTICAL
    return cam.matrix_world @ Vector((x_ndc * th * aspect * depth, y_ndc * th * depth, -depth))

def fish_school(coll, cam, center=(0.45, 0.25), n=9, seed=33, length=(0.55, 0.75), depth=(5.0, 7.0)):
    """A small school swimming across the middle distance toward the wreck, placed in CAMERA space so it is
    guaranteed to be in front of the hull, inside the title-safe band and large enough to read as fish."""
    import bpy as _b
    r = rng(seed)
    _b.context.view_layer.update()
    body = M.fish_body(); fin = M.fish_fin()
    right = (cam.matrix_world.to_3x3() @ Vector((1, 0, 0))); right.z = 0; right.normalize()
    out = []
    for i in range(n):
        # loose diamond formation: a leader, then staggered followers, varied depth/height
        row = i % 3; col = i // 3
        xn = center[0] + (col - 1) * 0.17 + r.uniform(-0.05, 0.05) + row * 0.03
        yn = center[1] + (row - 1) * 0.085 + r.uniform(-0.03, 0.03)
        d = r.uniform(*depth)
        p = cam_point(cam, xn, yn, d)
        head = (-right + Vector((0, 0, 0))) .normalized()
        yaw_j = r.uniform(-0.18, 0.18)
        c, s_ = math.cos(yaw_j), math.sin(yaw_j)
        head = Vector((head.x * c - head.y * s_, head.x * s_ + head.y * c, 0))
        L = r.uniform(*length) * (d / 8.0) ** 0.35
        f = P.fish_mesh(f"Fish{i}", p, L, body, fin, head, seed=i, coll=coll, pitch=r.uniform(-0.06, 0.06))
        out.append(f)
    return out
