import bpy
from .util import set_input

def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL' and n.type != 'BSDF_PRINCIPLED':
            nt.nodes.remove(n)
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, bsdf

def principled(name, color, rough=0.7, metal=0.0, spec=0.4):
    m, nt, b = _new(name)
    set_input(b, 'Base Color', (*color, 1))
    set_input(b, 'Roughness', rough)
    set_input(b, 'Metallic', metal)
    set_input(b, ['Specular IOR Level', 'Specular'], spec)
    return m

def mix_rgba(nt, factor=0.5, blend='MIX'):
    """Create an RGBA Mix node and return (node, factor_in, a_in, b_in, result_out), picking sockets by TYPE.
    (Name lookup like inputs['A'] is ambiguous on ShaderNodeMix across Blender versions.)"""
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend
    cols = [s for s in n.inputs if s.type == 'RGBA']
    fac = next(s for s in n.inputs if s.name == 'Factor' and s.type == 'VALUE')
    fac.default_value = factor
    out = next(o for o in n.outputs if o.type == 'RGBA')
    return n, fac, cols[0], cols[1], out

# ---- node helpers -------------------------------------------------------------------------
def _noise(nt, vec_out, scale, detail=8.0, rough=0.55, mapping_scale=None):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    try: n.inputs['Roughness'].default_value = rough
    except Exception: pass
    src = vec_out
    if mapping_scale is not None:
        mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = mapping_scale
        nt.links.new(vec_out, mp.inputs['Vector']); src = mp.outputs['Vector']
    nt.links.new(src, n.inputs['Vector'])
    return n

def _ramp(nt, fac_out, stops):
    r = nt.nodes.new('ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], stops[0][1]
    el[1].position, el[1].color = stops[-1][0], stops[-1][1]
    for pos, col in stops[1:-1]:
        e = el.new(pos); e.color = col
    nt.links.new(fac_out, r.inputs['Fac'])
    return r

def _threshold(nt, fac_out, lo, hi):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi
    nt.links.new(fac_out, r.inputs['Fac'])
    return r

def _bump(nt, height_out, strength, distance, normal_in=None):
    b = nt.nodes.new('ShaderNodeBump')
    b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = distance
    nt.links.new(height_out, b.inputs['Height'])
    if normal_in is not None: nt.links.new(normal_in, b.inputs['Normal'])
    return b

def _mixc(nt, fac_out, a_out_or_col, b_out_or_col, blend='MIX', fac_val=None):
    n, f, a, b, o = mix_rgba(nt, 1.0 if fac_val is None else fac_val, blend)
    if fac_out is not None: nt.links.new(fac_out, f)
    for sock, v in ((a, a_out_or_col), (b, b_out_or_col)):
        if isinstance(v, tuple): sock.default_value = v if len(v) == 4 else (*v, 1)
        else: nt.links.new(v, sock)
    return o

def wood(name="Wood", color=(0.24, 0.15, 0.08), algae=0.35, grain='x', silt_height=1.2, lime=0.5):
    """Weathered waterlogged timber. Grain streaks run along `grain` axis ('x' planks, 'z' ribs);
    per-piece variation comes from the 'tint' vertex colour; silt + olive algae toward the seabed;
    pale calcareous (barnacle/serpulid) crust patches; pitted, cracked surface bump."""
    m, nt, b = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    obj = tc.outputs['Object']
    stretch = {'x': (0.12, 7.0, 7.0), 'z': (7.0, 7.0, 0.12), 'y': (7.0, 0.12, 7.0)}[grain]
    grain_n = _noise(nt, obj, 2.2, 14.0, 0.62, stretch)             # long fibres
    fine_n = _noise(nt, obj, 40.0, 4.0, 0.5, stretch)               # fine fibres
    patch_n = _noise(nt, obj, 0.9, 5.0, 0.55)                       # big weathering patches
    crack_v = nt.nodes.new('ShaderNodeTexVoronoi'); crack_v.feature = 'DISTANCE_TO_EDGE'
    crack_v.inputs['Scale'].default_value = 5.0
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch
    nt.links.new(obj, mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], crack_v.inputs['Vector'])
    base = _ramp(nt, grain_n.outputs['Fac'], [(0.30, (*[c * 0.28 for c in color], 1)),
                                              (0.55, (*[c * 0.85 for c in color], 1)),
                                              (0.75, (0.36, 0.31, 0.25, 1))])    # dark wet wood -> silvered driftwood
    # per-piece tint
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'tint'
    tint = _mixc(nt, None, base.outputs['Color'], vc.outputs['Color'], 'MULTIPLY', 1.0)
    # darken cracks
    crack = _threshold(nt, crack_v.outputs['Distance'], 0.0, 0.06)
    # crack ramp gives 0 inside cracks -> the dark colour is picked there
    colour = _mixc(nt, crack.outputs['Color'], (0.02, 0.015, 0.01, 1), tint, 'MIX')
    # silt + algae toward the seabed (object-space z): strongest below silt_height
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(obj, sep.inputs['Vector'])
    zmap = nt.nodes.new('ShaderNodeMapRange')
    zmap.inputs['From Min'].default_value = 0.0; zmap.inputs['From Max'].default_value = silt_height
    zmap.inputs['To Min'].default_value = 1.0; zmap.inputs['To Max'].default_value = 0.0
    zmap.clamp = True
    nt.links.new(sep.outputs['Z'], zmap.inputs['Value'])
    sw = nt.nodes.new('ShaderNodeMath'); sw.operation = 'MULTIPLY'
    nt.links.new(zmap.outputs['Result'], sw.inputs[0]); nt.links.new(patch_n.outputs['Fac'], sw.inputs[1])
    sw2 = nt.nodes.new('ShaderNodeMath'); sw2.operation = 'MULTIPLY'; sw2.use_clamp = True
    nt.links.new(sw.outputs['Value'], sw2.inputs[0]); sw2.inputs[1].default_value = 2.2
    colour = _mixc(nt, sw2.outputs['Value'], colour, (0.17, 0.16, 0.09, 1), 'MIX')      # silt/algae
    alg = _threshold(nt, patch_n.outputs['Fac'], 0.52, 0.72)
    alg_f = nt.nodes.new('ShaderNodeMath'); alg_f.operation = 'MULTIPLY'; alg_f.inputs[1].default_value = algae
    nt.links.new(alg.outputs['Color'], alg_f.inputs[0])
    colour = _mixc(nt, alg_f.outputs['Value'], colour, (0.10, 0.16, 0.06, 1), 'MIX')    # olive algae
    # pale calcareous crust
    crust_n = _noise(nt, obj, 18.0, 10.0, 0.6)
    crust = _threshold(nt, crust_n.outputs['Fac'], 0.60, 0.68)
    crust_f = nt.nodes.new('ShaderNodeMath'); crust_f.operation = 'MULTIPLY'; crust_f.inputs[1].default_value = lime
    nt.links.new(crust.outputs['Color'], crust_f.inputs[0])
    colour = _mixc(nt, crust_f.outputs['Value'], colour, (0.50, 0.49, 0.43, 1), 'MIX')
    nt.links.new(colour, b.inputs['Base Color'])
    set_input(b, 'Roughness', 0.92); set_input(b, ['Specular IOR Level', 'Specular'], 0.15)
    # bump: fibres + cracks + crust
    h = nt.nodes.new('ShaderNodeMath'); h.operation = 'ADD'
    nt.links.new(grain_n.outputs['Fac'], h.inputs[0]); nt.links.new(fine_n.outputs['Fac'], h.inputs[1])
    h2 = nt.nodes.new('ShaderNodeMath'); h2.operation = 'ADD'
    nt.links.new(h.outputs['Value'], h2.inputs[0]); nt.links.new(crust_n.outputs['Fac'], h2.inputs[1])
    h3 = nt.nodes.new('ShaderNodeMath'); h3.operation = 'MULTIPLY'
    nt.links.new(h2.outputs['Value'], h3.inputs[0]); nt.links.new(crack.outputs['Color'], h3.inputs[1])
    bm = _bump(nt, h3.outputs['Value'], 1.1, 0.03)
    nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def sand(name="Sand", color=(0.36, 0.28, 0.17)):
    """Irregular seabed sand: no stripes. Large-scale tonal drift, silty dark patches, grit speckle,
    shell fragments; fine bump only (ripples are real geometry, see underwater.ripple())."""
    m, nt, b = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); obj = tc.outputs['Object']
    big = _noise(nt, obj, 0.08, 4.0, 0.5)
    mid = _noise(nt, obj, 0.7, 6.0, 0.55)
    grit = _noise(nt, obj, 160.0, 2.0, 0.5)
    base = _ramp(nt, big.outputs['Fac'], [(0.30, (*[c * 0.62 for c in color], 1)), (0.55, (*color, 1)), (0.75, (*[c * 1.22 for c in color], 1))])
    silt = _threshold(nt, mid.outputs['Fac'], 0.50, 0.70)
    silt_f = nt.nodes.new('ShaderNodeMath'); silt_f.operation = 'MULTIPLY'; silt_f.inputs[1].default_value = 0.55
    nt.links.new(silt.outputs['Color'], silt_f.inputs[0])
    col = _mixc(nt, silt_f.outputs['Value'], base.outputs['Color'], (0.17, 0.17, 0.14, 1), 'MIX')   # grey silt
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 260.0
    nt.links.new(obj, vor.inputs['Vector'])
    spk = _threshold(nt, vor.outputs['Distance'], 0.0, 0.10)
    col = _mixc(nt, spk.outputs['Color'], (0.78, 0.74, 0.62, 1), col, 'MIX')                   # pale shell grit
    col = _mixc(nt, grit.outputs['Fac'], col, _mixc(nt, None, col, (0.3, 0.3, 0.3, 1), 'MULTIPLY', 0.35), 'MIX')
    nt.links.new(col, b.inputs['Base Color'])
    set_input(b, 'Roughness', 0.96); set_input(b, ['Specular IOR Level', 'Specular'], 0.2)
    hsum = nt.nodes.new('ShaderNodeMath'); hsum.operation = 'ADD'
    nt.links.new(grit.outputs['Fac'], hsum.inputs[0]); nt.links.new(mid.outputs['Fac'], hsum.inputs[1])
    bm = _bump(nt, hsum.outputs['Value'], 0.6, 0.015)
    nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def terracotta(name="Terracotta", color=(0.62, 0.27, 0.11)):
    """Aged fired clay: tonal clouding, faint throwing-lines (local z), pitted porosity, calcareous crust,
    dark organic stains, silt dusting near the foot (local z)."""
    m, nt, b = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); obj = tc.outputs['Object']
    cloud = _noise(nt, obj, 3.5, 6.0, 0.55)
    pores = nt.nodes.new('ShaderNodeTexVoronoi'); pores.inputs['Scale'].default_value = 90.0
    nt.links.new(obj, pores.inputs['Vector'])
    base = _ramp(nt, cloud.outputs['Fac'], [(0.30, (*[c * 0.50 for c in color], 1)), (0.55, (*color, 1)), (0.75, (color[0] * 1.15, color[1] * 1.1, color[2] * 1.2, 1))])
    wave = nt.nodes.new('ShaderNodeTexWave'); wave.wave_type = 'BANDS'; wave.bands_direction = 'Z'
    wave.inputs['Scale'].default_value = 22.0; wave.inputs['Distortion'].default_value = 1.2; wave.inputs['Detail'].default_value = 1.0
    nt.links.new(obj, wave.inputs['Vector'])
    col = _mixc(nt, wave.outputs['Fac'], base.outputs['Color'], _mixc(nt, None, base.outputs['Color'], (0.78, 0.74, 0.72, 1), 'MULTIPLY', 1.0), 'MIX', 0.0)
    stain_n = _noise(nt, obj, 2.0, 8.0, 0.6)
    stain = _threshold(nt, stain_n.outputs['Fac'], 0.58, 0.74)
    st_f = nt.nodes.new('ShaderNodeMath'); st_f.operation = 'MULTIPLY'; st_f.inputs[1].default_value = 0.65
    nt.links.new(stain.outputs['Color'], st_f.inputs[0])
    col = _mixc(nt, st_f.outputs['Value'], col, (0.09, 0.07, 0.05, 1), 'MIX')
    crust_n = _noise(nt, obj, 11.0, 12.0, 0.62)
    crust = _threshold(nt, crust_n.outputs['Fac'], 0.57, 0.64)
    cr_f = nt.nodes.new('ShaderNodeMath'); cr_f.operation = 'MULTIPLY'; cr_f.inputs[1].default_value = 0.85
    nt.links.new(crust.outputs['Color'], cr_f.inputs[0])
    col = _mixc(nt, cr_f.outputs['Value'], col, (0.66, 0.64, 0.55, 1), 'MIX')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(obj, sep.inputs['Vector'])
    zmap = nt.nodes.new('ShaderNodeMapRange'); zmap.clamp = True
    zmap.inputs['From Min'].default_value = 0.0; zmap.inputs['From Max'].default_value = 0.55
    zmap.inputs['To Min'].default_value = 0.75; zmap.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], zmap.inputs['Value'])
    col = _mixc(nt, zmap.outputs['Result'], col, (0.30, 0.25, 0.17, 1), 'MIX')                  # silt at the foot
    nt.links.new(col, b.inputs['Base Color'])
    set_input(b, 'Roughness', 0.86); set_input(b, ['Specular IOR Level', 'Specular'], 0.25)
    hs = nt.nodes.new('ShaderNodeMath'); hs.operation = 'ADD'
    nt.links.new(cloud.outputs['Fac'], hs.inputs[0]); nt.links.new(pores.outputs['Distance'], hs.inputs[1])
    hs2 = nt.nodes.new('ShaderNodeMath'); hs2.operation = 'ADD'
    nt.links.new(hs.outputs['Value'], hs2.inputs[0]); nt.links.new(crust_n.outputs['Fac'], hs2.inputs[1])
    bm = _bump(nt, hs2.outputs['Value'], 0.7, 0.012)
    nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def bronze(name="Bronze", corroded=0.6):
    m, nt, b = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 7.0; n1.inputs['Detail'].default_value = 14.0
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (0.55, 0.33, 0.12, 1)   # bronze
    ramp.color_ramp.elements[1].color = (0.12, 0.38, 0.30, 1)   # verdigris
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[1].position = 0.55
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    set_input(b, 'Metallic', 0.6)
    set_input(b, 'Roughness', 0.5)
    return m

def stone(name="Stone", color=(0.32, 0.31, 0.28)):
    m, nt, b = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n1 = nt.nodes.new('ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 4.0; n1.inputs['Detail'].default_value = 12.0
    vor = nt.nodes.new('ShaderNodeTexVoronoi'); vor.inputs['Scale'].default_value = 9.0
    nt.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (*[c * 0.5 for c in color], 1)
    ramp.color_ramp.elements[1].color = (0.20, 0.32, 0.18, 1)
    nt.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    set_input(b, 'Roughness', 0.9)
    bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.8
    nt.links.new(vor.outputs['Distance'], bm.inputs['Height'])
    nt.links.new(bm.outputs['Normal'], b.inputs['Normal'])
    return m

def plant(name="Plant", color=(0.10, 0.30, 0.12)):
    m = principled(name, color, rough=0.6)
    return m

def flat(name, color, rough=0.9):
    return principled(name, color, rough=rough, spec=0.1)

def ink(name="Ink"):
    """Pure black matte for character outlines (reads as 2D line art)."""
    m, nt, b = _new(name)
    set_input(b, 'Base Color', (0.01, 0.01, 0.01, 1))
    set_input(b, 'Roughness', 1.0)
    set_input(b, ['Specular IOR Level', 'Specular'], 0.0)
    return m

def card_white(name="CardWhite"):
    m, nt, b = _new(name)
    set_input(b, 'Base Color', (0.92, 0.92, 0.90, 1))
    set_input(b, 'Roughness', 1.0)
    set_input(b, ['Specular IOR Level', 'Specular'], 0.0)
    return m

def fish_skin(name="Fish", color=(0.7, 0.75, 0.8)):
    return principled(name, color, rough=0.35, metal=0.2)


def fish_body(name="FishBody"):
    """Silvery countershaded fish: dark blue-grey back fading to bright silver flank/belly (object-space Z),
    glossy scales, a touch of self-emission so the silhouette stays readable through the water haze."""
    m, nt, b = _new(name)
    tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Object'], sep.inputs['Vector'])
    mp = nt.nodes.new('ShaderNodeMapRange'); mp.clamp = True
    mp.inputs['From Min'].default_value = -0.18; mp.inputs['From Max'].default_value = 0.13
    mp.inputs['To Min'].default_value = 1.0; mp.inputs['To Max'].default_value = 0.0
    nt.links.new(sep.outputs['Z'], mp.inputs['Value'])        # fish are modelled at unit length, so Z is relative to body length
    ramp = _ramp(nt, mp.outputs['Result'], [(0.0, (0.05, 0.09, 0.13, 1)), (0.45, (0.55, 0.62, 0.68, 1)), (1.0, (0.92, 0.94, 0.90, 1))])
    nz = _noise(nt, tc.outputs['Object'], 40.0, 3.0, 0.5)
    col = _mixc(nt, nz.outputs['Fac'], ramp.outputs['Color'], _mixc(nt, None, ramp.outputs['Color'], (0.75, 0.75, 0.75, 1), 'MULTIPLY', 1.0), 'MIX', 0.4)
    nt.links.new(col, b.inputs['Base Color'])
    nt.links.new(col, b.inputs['Emission Color']) if 'Emission Color' in b.inputs else None
    set_input(b, 'Emission Strength', 0.35)
    set_input(b, 'Metallic', 0.35); set_input(b, 'Roughness', 0.28)
    return m

def fish_fin(name="FishFin"):
    m = principled(name, (0.30, 0.22, 0.12), rough=0.6)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    set_input(b, 'Emission Color', (0.30, 0.22, 0.12, 1)) ; set_input(b, 'Emission Strength', 0.25)
    return m
