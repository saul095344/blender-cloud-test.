"""Entry point.  blender --background --python render_scene.py -- --scene antikythera_01 --preview --out out"""
import sys, os, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import argparse
import bpy
from chroniclex import render
from chroniclex.scenes.antikythera import SCENES

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="antikythera_01")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--out", default="out")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--percent", type=int, default=0)
    a = ap.parse_args(argv)
    if a.scene not in SCENES:
        print(f"ERROR: unknown scene {a.scene}; known: {list(SCENES)}"); sys.exit(2)
    t0 = time.time()
    meta = SCENES[a.scene]()
    t_build = time.time() - t0
    p = render.configure("preview" if a.preview else "final", a.threads)
    if a.samples: bpy.context.scene.cycles.samples = a.samples
    if a.percent: bpy.context.scene.render.resolution_percentage = a.percent
    os.makedirs(a.out, exist_ok=True)
    png = os.path.join(a.out, f"{a.scene}.png"); blend = os.path.join(a.out, f"{a.scene}.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    t_render = render.render_still(png)
    sc = bpy.context.scene
    render.write_meta(os.path.join(a.out, f"{a.scene}_meta.json"), preset="preview" if a.preview else "final",
                      resolution=[sc.render.resolution_x * sc.render.resolution_percentage // 100,
                                  sc.render.resolution_y * sc.render.resolution_percentage // 100],
                      samples=sc.cycles.samples, build_seconds=round(t_build, 1), render_seconds=round(t_render, 1), **meta)
    ok = os.path.exists(png) and os.path.getsize(png) > 1000 and os.path.exists(blend)
    print(f"RESULT: {'OK' if ok else 'MISSING OUTPUT'} png={png} bytes={os.path.getsize(png) if os.path.exists(png) else 0} build={t_build:.1f}s render={t_render:.1f}s")
    if not ok: sys.exit(1)

main()
