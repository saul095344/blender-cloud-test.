import json, os, time, platform
import bpy

PRESETS = {
    "preview": dict(res=(1080, 1920), pct=50, samples=64),
    "final":   dict(res=(1080, 1920), pct=100, samples=128),
}

def oidn_available():
    try:
        import _cycles
        return bool(getattr(_cycles, 'with_openimagedenoise', False))
    except Exception:
        return False

def configure(preset="preview", threads=0):
    sc = bpy.context.scene; p = PRESETS[preset]
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = p["samples"]
    oidn = oidn_available()
    sc.cycles.use_denoising = oidn          # never claim denoising that cannot happen
    if oidn:
        try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        except Exception: pass
    else:
        print("::warning::OpenImageDenoise unavailable in this Blender build - render will be noisy")
        sc.cycles.samples = int(p["samples"] * 1.0)
    for attr, val in (("max_bounces", 6), ("volume_bounces", 2), ("diffuse_bounces", 3), ("glossy_bounces", 3),
                      ("transmission_bounces", 2), ("volume_step_rate", 1.5), ("volume_max_steps", 256)):
        try: setattr(sc.cycles, attr, val)
        except Exception: pass
    sc.render.threads_mode = 'AUTO' if not threads else 'FIXED'
    if threads: sc.render.threads = threads
    sc.render.resolution_x, sc.render.resolution_y = p["res"]
    sc.render.resolution_percentage = p["pct"]
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.film_transparent = False
    for vt in ('AgX', 'Filmic', 'Standard'):
        try: sc.view_settings.view_transform = vt; break
        except Exception: continue
    for look in ('AgX - Punchy', 'Punchy', 'AgX - High Contrast', 'High Contrast', 'Filmic - High Contrast', 'None'):
        try: sc.view_settings.look = look; break
        except Exception: continue
    grade(sc)
    return p

def grade(sc, exposure=-0.45):
    """Cinematic grade via view-transform curves (stable across Blender versions): gentle S-curve,
    cool lifted shadows, slightly warm highlights. Every step is optional (try/except)."""
    vs = sc.view_settings
    try: vs.exposure = exposure
    except Exception: pass
    try:
        vs.use_curve_mapping = True; cm = vs.curve_mapping
        c = cm.curves
        for pts, curve in (([(0.18, 0.14), (0.82, 0.86)], c[3]), ([(0.85, 0.88)], c[0]), ([(0.15, 0.19)], c[2]), ([(0.85, 0.82)], c[2])):
            for x, y in pts: curve.points.new(x, y)
        cm.update()
    except Exception as e:
        print("grade curves unavailable:", e)

def render_still(path, frame=1):
    sc = bpy.context.scene; sc.frame_set(frame)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - t

def write_meta(path, **kw):
    sc = bpy.context.scene
    kw.update(blender=bpy.app.version_string, platform=platform.platform(),
              view_transform=sc.view_settings.view_transform, look=sc.view_settings.look,
              denoiser=str(getattr(sc.cycles, 'denoiser', '?')), use_denoising=bool(sc.cycles.use_denoising), oidn_available=oidn_available(), exposure=sc.view_settings.exposure, cycles_samples=sc.cycles.samples)
    with open(path, "w") as f: json.dump(kw, f, indent=2)
