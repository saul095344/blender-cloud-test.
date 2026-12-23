import math, random
import bpy
from mathutils import Vector

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # Shorts are vertical. Set the aspect FIRST: anything placed or measured through the camera (fish school,
    # framing report) depends on it, and the factory default is 16:9 landscape.
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, 100
    for blk in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for b in list(blk):
            blk.remove(b)

def rng(seed):
    return random.Random(seed)

def collection(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c

def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj

def mesh_object(name, verts, faces, mat=None, coll=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    link(ob, coll)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob

def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def set_input(node, names, value):
    """Set a node input by trying several names (Blender 3.x/4.x/5.x differences)."""
    for n in ([names] if isinstance(names, str) else names):
        if n in node.inputs:
            node.inputs[n].default_value = value
            return True
    return False


def set_tint(ob, rgb, layer="tint"):
    """Per-object/per-piece colour multiplier read by the wood shader (vertex colour layer 'tint')."""
    me = ob.data
    attr = me.color_attributes.get(layer) or me.color_attributes.new(layer, 'FLOAT_COLOR', 'POINT')
    for d in attr.data:
        d.color = (*rgb, 1.0)

def set_tint_per_vertex(me, colors, layer="tint"):
    attr = me.color_attributes.get(layer) or me.color_attributes.new(layer, 'FLOAT_COLOR', 'POINT')
    for d, c in zip(attr.data, colors):
        d.color = (*c, 1.0)
