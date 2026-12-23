import math
import bpy
from mathutils import Vector
from .util import look_at, set_input

def underwater_world(depth_color=(0.02, 0.12, 0.16), fog_color=(0.05, 0.30, 0.40), density=0.14, strength=0.10):
    w = bpy.data.worlds.new("Underwater")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD': nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD')
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (*fog_color, 1); bg.inputs['Strength'].default_value = strength
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    underwater_volume(fog_color, density)
    return w

def key_sun(direction_deg=(18, 0, -30), strength=12.0, color=(1.0, 0.93, 0.78), angle_deg=1.5):
    ld = bpy.data.lights.new("Key_Sunlight", 'SUN')
    ld.energy = strength; ld.color = color; ld.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new("Key_Sunlight", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = tuple(math.radians(a) for a in direction_deg)
    return ob

def area(name, loc, target, size, energy, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy; ld.color = color; ld.size = size
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc; look_at(ob, target)
    # fill/rim light the objects but do not scatter in the water: keeps the haze driven by the sun beams only
    try: ob.visible_volume_scatter = False
    except Exception: pass
    return ob

def underwater_rig(target=(0, 0, 1.5)):
    """Directional key through the surface, cool fill, warm rim/kicker for separation."""
    key = key_sun()
    fill = area("Fill_Blue", (-8, -10, 7), target, 12, 5200, (0.40, 0.72, 0.90))
    rim = area("Rim_Warm", (10, 7, 4), target, 6, 1500, (1.0, 0.80, 0.55))
    rake = area("Rake_Low", (-13, 7, 1.2), (-5, -4, 0.2), 4, 900, (1.0, 0.85, 0.65))   # low raking light: reveals ripples on the sand
    return key, fill, rim, rake


def surface_canopy(z=16.0, size=120.0):
    """Invisible-to-camera plane high above, with noise-driven holes: casts broken shadows so the
    sun's volumetric shafts read as distinct beams. Camera never sees it."""
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, z))
    ob = bpy.context.active_object; ob.name = "SurfaceCanopy"
    m = bpy.data.materials.new("CanopyMask"); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = nt.nodes[0]
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.6, 1.0)
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 0.17
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35
    mixv = nt.nodes.new('ShaderNodeMath'); mixv.operation = 'ADD'
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.36; ramp.color_ramp.elements[1].position = 0.43
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], vor.inputs['Vector']); nt.links.new(mp.outputs['Vector'], nz.inputs['Vector'])
    nt.links.new(vor.outputs['Distance'], mixv.inputs[0]); mixv.inputs[1].default_value = 0.0
    nt.links.new(mixv.outputs['Value'], ramp.inputs['Fac'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); bl = nt.nodes.new('ShaderNodeBsdfDiffuse')
    bl.inputs['Color'].default_value = (0, 0, 0, 1)
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(ramp.outputs['Color'], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(bl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    ob.data.materials.append(m)
    for attr in ('visible_camera', 'visible_glossy', 'visible_diffuse', 'visible_transmission'):
        try: setattr(ob, attr, False)
        except Exception: pass
    return ob


def underwater_volume(fog_color, density, half=90.0, top=17.0):
    """Bounded water volume (a box). A world-level volume is infinite, so the sun's rays are fully
    absorbed before reaching the scene; a bounded box lets light in while still giving depth fog + shafts."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, (top - 3.0) / 2))
    ob = bpy.context.active_object; ob.name = "WaterVolume"
    ob.scale = (half * 2, half * 2, top + 3.0)
    m = bpy.data.materials.new("WaterVol"); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    out = nt.nodes[0]
    sc = nt.nodes.new('ShaderNodeVolumeScatter')
    sc.inputs['Color'].default_value = (*fog_color, 1); sc.inputs['Density'].default_value = density
    sc.inputs['Anisotropy'].default_value = 0.35
    ab = nt.nodes.new('ShaderNodeVolumeAbsorption')
    ab.inputs['Color'].default_value = (0.30, 0.78, 0.92, 1); ab.inputs['Density'].default_value = density * 0.9
    add = nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(sc.outputs['Volume'], add.inputs[0]); nt.links.new(ab.outputs['Volume'], add.inputs[1])
    nt.links.new(add.outputs['Shader'], out.inputs['Volume'])
    ob.data.materials.append(m)
    ob.display_type = 'WIRE'
    try: ob.visible_shadow = False
    except Exception: pass
    return ob
