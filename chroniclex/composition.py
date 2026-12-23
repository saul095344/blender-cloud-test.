"""Framing checks for 9:16 Shorts: key action should sit inside y 230-1450 of 1920 (UI covers top/bottom)."""
import bpy
from bpy_extras.object_utils import world_to_camera_view

SAFE_TOP_PX, SAFE_BOTTOM_PX, H_PX = 230, 1450, 1920

def screen_pos(cam, point):
    """Return (x_frac_from_left, y_px_from_top_in_1920) for a world point; None if behind camera."""
    sc = bpy.context.scene
    c = world_to_camera_view(sc, cam, point)
    if c.z <= 0: return None
    return c.x, (1 - c.y) * H_PX

def framing_report(cam, named_points):
    bpy.context.view_layer.update()
    r = bpy.context.scene.render
    if r.resolution_y <= r.resolution_x:
        print("::warning::framing_report: scene is not portrait (%dx%d); x positions are not valid" % (r.resolution_x, r.resolution_y))
    rows = []
    for name, pt in named_points.items():
        p = screen_pos(cam, pt)
        if p is None:
            rows.append(dict(name=name, status="behind camera")); continue
        x, y = p
        ok = (SAFE_TOP_PX <= y <= SAFE_BOTTOM_PX) and (0.03 <= x <= 0.97)
        rows.append(dict(name=name, x=round(x, 3), y_px=round(y), in_safe_band=ok))
    return rows
