"""Antikythera mechanism video: scene definitions. Only scene 1 is built so far."""
import math
import bpy
from mathutils import Vector
from .. import util, lighting, camera, composition
from ..environments import underwater
from ..timing import scene_range

def scene_01_shipwreck():
    """Establishing shot: the ancient wreck on the seabed, shot down the length of the hull from the stern.
    Purpose: place and scale; ribs form a nave of leading lines toward the dim bow; amphorae spill toward camera."""
    util.clear_scene()
    info = underwater.build_wreck_site()
    lighting.underwater_world()
    target = (2.0, 0.0, 1.5)
    lighting.underwater_rig(target)
    lighting.surface_canopy()
    cam = camera.add_camera(loc=(-9.0, -4.6, 1.2), target=(-0.5, 0.6, 2.2), lens=22,
                            focus_target=(-5.0, -1.5, 1.0), fstop=5.6, name="Cam_S01")
    fish = underwater.fish_school(util.collection('Environment'), cam)
    pts = {"hull midship": Vector((0, 0, 1.4)), "tall starboard ribs": Vector((-1, 2.5, 2.4)),
           "amphora cluster (spill)": Vector((-5.5, -3.5, 0.4)), "fish school (centre)": sum((f.location for f in fish), Vector()) / len(fish), "stern post": Vector((-7.7, 0, 1.3))}
    return dict(scene=scene_range("antikythera_01"), counts=info, framing=composition.framing_report(cam, pts),
                camera=dict(loc=list(cam.location), lens=22), fish=dict(count=len(fish), centre_depth_m=round(sum((f.location - cam.location).length for f in fish) / len(fish), 1)))

SCENES = {"antikythera_01": scene_01_shipwreck}
