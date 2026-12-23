"""Run inside Blender:  blender -b --python scripts/check_blender_compat.py -- antikythera_01
Fails (exit 1) with a clear message if this Blender cannot build the scene. Warns on untested versions."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import bpy

MIN = (3, 6, 0)          # ShaderNodeMix, Principled v2 inputs, modern Cycles settings
TESTED = ((4, 0), (5, 3))  # versions this code has been written/tested against (see docs)
problems, warnings = [], []
ver = tuple(bpy.app.version)
print(f"BLENDER_VERSION {bpy.app.version_string} {ver}")
if ver < MIN:
    problems.append(f"Blender {bpy.app.version_string} is older than the minimum {'.'.join(map(str, MIN))}")
if ver[:2] < TESTED[0] or ver[:2] > TESTED[1]:
    warnings.append(f"Blender {ver[0]}.{ver[1]} is outside the range this code was written for "
                    f"({TESTED[0][0]}.{TESTED[0][1]} to {TESTED[1][0]}.{TESTED[1][1]}); proceeding anyway")

# required shader nodes
bpy.ops.wm.read_factory_settings(use_empty=True)
m = bpy.data.materials.new("chk"); m.use_nodes = True
for t in ("ShaderNodeMix", "ShaderNodeTexNoise", "ShaderNodeTexWave", "ShaderNodeTexVoronoi", "ShaderNodeBump",
          "ShaderNodeMapping", "ShaderNodeValToRGB", "ShaderNodeVolumeScatter", "ShaderNodeVolumeAbsorption",
          "ShaderNodeAddShader", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeBsdfPrincipled"):
    try: m.node_tree.nodes.new(t)
    except Exception as e: problems.append(f"node {t} unavailable: {e}")
try:
    n = m.node_tree.nodes.new("ShaderNodeMix"); n.data_type = 'RGBA'
    if len([s for s in n.inputs if s.type == 'RGBA']) != 2: problems.append("Mix node RGBA sockets not as expected")
except Exception as e: problems.append(f"Mix RGBA check failed: {e}")

# Cycles + denoiser
sc = bpy.context.scene
try: sc.render.engine = 'CYCLES'; sc.cycles.use_denoising = True
except Exception as e: problems.append(f"Cycles unavailable: {e}")
try:
    import _cycles
    oidn = bool(getattr(_cycles, 'with_openimagedenoise', False))
    print("OIDN_AVAILABLE", oidn)
    if not oidn:
        warnings.append("OpenImageDenoise is NOT built into this Blender: renders will NOT be denoised (grainy). "
                        "Use the 'pip-bpy' blender_source in the workflow.")
except Exception as e: warnings.append(f"could not query OpenImageDenoise: {e}")
vts = [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items]
print("VIEW_TRANSFORMS", vts)

# can the project import and register the requested scene?
_a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
scene_id = _a[0] if _a else "antikythera_01"
try:
    import chroniclex.render, chroniclex.scenes.antikythera as A
    if scene_id not in A.SCENES: problems.append(f"scene '{scene_id}' not defined; known: {list(A.SCENES)}")
except Exception as e:
    problems.append(f"import of chroniclex package failed: {type(e).__name__}: {e}")

for w in warnings: print(f"::warning::{w}"); print("WARNING:", w)
for p in problems: print(f"::error::{p}"); print("PROBLEM:", p)
if problems: sys.exit(1)
print("COMPAT_OK")
