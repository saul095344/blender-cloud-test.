import math
import bpy
from mathutils import Vector
from .util import look_at

def add_camera(loc, target, lens=28, focus_target=None, fstop=None, name="Cam"):
    cd = bpy.data.cameras.new(name); cd.lens = lens
    cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    cd.clip_start = 0.05; cd.clip_end = 300
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc; look_at(ob, target)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.focus_distance = (Vector(focus_target or target) - Vector(loc)).length
        cd.dof.aperture_fstop = fstop
    bpy.context.scene.camera = ob
    return ob

def keyframe_dolly(cam, f0, f1, loc0, loc1, target0, target1):
    """Optional animation helper for later (moves camera between two poses)."""
    s = bpy.context.scene
    for f, l, t in ((f0, loc0, target0), (f1, loc1, target1)):
        s.frame_set(f); cam.location = l; look_at(cam, t)
        cam.keyframe_insert('location'); cam.keyframe_insert('rotation_euler')
