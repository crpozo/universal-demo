"""Materiales procedurales de la oficina. Uso: import materiales as mt; mt.dar('piso')  (se crean una vez y se reutilizan).

Colores en lineal salvo donde se usa lin('#RRGGBB'). Ningún material lleva texto ni logos."""
import bpy, numpy as np
from estilo import lin
_IMG = {}

class _N:
    """Atajo para armar nodos: n('ShaderNodeX', entrada=valor o salida)."""
    def __init__(s, nombre):
        s.m = bpy.data.materials.new(nombre)
        try: s.m.use_nodes = True
        except Exception: pass
        s.t = s.m.node_tree; s.p = s.t.nodes.get('Principled BSDF'); s.sal = s.t.nodes.get('Material Output')
    def __call__(s, tipo, ops=None, **e):
        k = s.t.nodes.new('ShaderNode' + tipo)
        for a, v in (ops or {}).items(): setattr(k, a, v)
        for a, v in e.items(): s.une(k, a, v)
        return k
    def une(s, k, a, v):
        i = k.inputs[int(a[1:])] if a[0] == 'i' and a[1:].isdigit() else k.inputs[a.replace('_', ' ')]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        elif isinstance(v, bpy.types.Node): s.t.links.new(v.outputs[0], i)
        else: i.default_value = (*v, 1) if isinstance(v, tuple) and len(v) == 3 and i.type == 'RGBA' else v
    def poner(s, **e):
        for a, v in e.items(): s.une(s.p, a, v)
        return s
    def ruido(s, escala, detalle=4, rug=.55, v=None, dist=0): return s('TexNoise', i0=v or s('TexCoord').outputs['Object'], Scale=escala, Detail=detalle, Roughness=rug, Distortion=dist)
    def rampa(s, f, a, b, c=0., d=1.): return s('MapRange', Value=f, From_Min=a, From_Max=b, To_Min=c, To_Max=d)
    def mezcla(s, f, a, b, modo='MIX'):
        k = s('Mix', {'data_type': 'RGBA', 'blend_type': modo}); s.une(k, 'i0', f); s.une(k, 'i6', a); s.une(k, 'i7', b); return k.outputs[2]
    def relieve(s, h, fuerza=.1, dist=.002): s.une(s.p, 'Normal', s('Bump', Strength=fuerza, Distance=dist, Height=h)); return s

def _liso(c, r=.45, metal=0., var=.12, escala=7., rel=0., brillo=None):
    def f(n):
        a = n.ruido(escala, 5); n.poner(Base_Color=n.mezcla(a.outputs[0], tuple(x * (1 - var) for x in c), tuple(min(1, x * (1 + var)) for x in c)), Roughness=n.rampa(a.outputs[0], .3, .7, r * .82, min(1, r * 1.2)), Metallic=metal)
        if rel: n.relieve(n.ruido(escala * 40, 3), rel, .001)
        if brillo: n.poner(Coat_Weight=brillo, Coat_Roughness=.2)
    return f

def _piso(n):
    """Concreto pulido: manchas a varias escalas, brillo desigual y juntas cada 2,6 m."""
    pos = n('NewGeometry').outputs['Position']; g = n.ruido(.35, 6, .6, pos, .6); m = n.ruido(2.3, 8, .65, pos, .3); f = n.ruido(55, 3, .6, pos)
    c = n.mezcla(n.rampa(g.outputs[0], .3, .7), lin('#8f8a83'), lin('#b4afa6')); c = n.mezcla(n.rampa(m.outputs[0], .35, .72, 0, .55), c, lin('#7d7872')); c = n.mezcla(n.rampa(f.outputs[0], .62, .75, 0, .22), c, lin('#5e5a55'))
    s = n('SeparateXYZ', Vector=pos); L = []
    for eje, d in ((0, 1.3), (1, 0.)):
        w = n('Math', {'operation': 'PINGPONG'}, i0=n('Math', {'operation': 'ADD'}, i0=s.outputs[eje], i1=100 + d), i1=1.3); L.append(w)
    j = n('Math', {'operation': 'MINIMUM'}, i0=L[0], i1=L[1]); junta = n.rampa(j, .003, .006, 1, 0)
    c = n.mezcla(junta, c, lin('#4a4642')); rug = n('Math', {'operation': 'ADD'}, i0=n.rampa(m.outputs[0], .3, .75, .17, .34), i1=n.rampa(g.outputs[0], .3, .7, -.03, .10)); rug = n('Math', {'operation': 'MAXIMUM'}, i0=rug, i1=n('Math', {'operation': 'MULTIPLY'}, i0=junta, i1=.8))
    n.poner(Base_Color=c, Roughness=rug, Specular_IOR_Level=.55); h = n('Math', {'operation': 'SUBTRACT'}, i0=n('Math', {'operation': 'MULTIPLY'}, i0=m.outputs[0], i1=.25), i1=junta); n.relieve(h, .18, .002)

def _panel(c1, c2, paso=(1.3, 1.4), r=.75):
    """Muro de paneles de concreto claro con llagas y agujeros de encofrado apenas insinuados."""
    def f(n):
        pos = n('NewGeometry').outputs['Position']; g = n.ruido(.7, 7, .62, pos, .4); m = n.ruido(9, 6, .6, pos)
        c = n.mezcla(n.rampa(g.outputs[0], .3, .7), c1, c2); c = n.mezcla(n.rampa(m.outputs[0], .45, .75, 0, .25), c, tuple(x * .8 for x in c1))
        s = n('SeparateXYZ', Vector=pos); h = n('Math', {'operation': 'ADD'}, i0=s.outputs[0], i1=s.outputs[1])
        L = [n('Math', {'operation': 'PINGPONG'}, i0=n('Math', {'operation': 'ADD'}, i0=v, i1=100.), i1=p / 2) for v, p in ((h, paso[0]), (s.outputs[2], paso[1]))]
        j = n.rampa(n('Math', {'operation': 'MINIMUM'}, i0=L[0], i1=L[1]), .003, .008, 1, 0)
        n.poner(Base_Color=n.mezcla(j, c, tuple(x * .35 for x in c1)), Roughness=n.rampa(m.outputs[0], .3, .7, r - .12, r + .1)); n.relieve(n('Math', {'operation': 'SUBTRACT'}, i0=n('Math', {'operation': 'MULTIPLY'}, i0=m.outputs[0], i1=.3), i1=j), .35, .004)
    return f

def _madera(a, b, r=.42):
    def f(n):
        co = n('Mapping', Vector=n('TexCoord').outputs['Object'], Scale=(6., 6., .55)); g = n.ruido(3.2, 8, .62, co.outputs[0], 1.2); v = n.ruido(22, 4, .7, co.outputs[0])
        c = n.mezcla(n.rampa(g.outputs[0], .3, .7), a, b); c = n.mezcla(n.rampa(v.outputs[0], .5, .8, 0, .4), c, tuple(x * .55 for x in a)); n.poner(Base_Color=c, Roughness=n.rampa(v.outputs[0], .3, .7, r, r + .16)); n.relieve(v.outputs[0], .08, .001)
    return f

def _tela(c, r=.9, trama=900):
    def f(n):
        a = n.ruido(14, 4); n.poner(Base_Color=n.mezcla(a.outputs[0], tuple(x * .8 for x in c), tuple(x * 1.25 for x in c)), Roughness=r, Sheen_Weight=.25, Sheen_Roughness=.4); n.relieve(n.ruido(trama, 2), .25, .001)
    return f

def _malla(n):
    """Respaldo de malla: tela negra que deja pasar una parte de la luz."""
    n.poner(Base_Color=(.018, .019, .021), Roughness=.6); t = n('BsdfTransparent'); k = n('MixShader', Fac=.24); n.t.links.new(n.p.outputs[0], k.inputs[1]); n.t.links.new(t.outputs[0], k.inputs[2]); n.t.links.new(k.outputs[0], n.sal.inputs[0])

def _vidrio(tinte=(.93, .965, .95), extra=0.):
    """Vidrio de arquitectura barato: transparente con reflejo de Fresnel. No refracta ni frena el sol, así que no cuesta cáusticas."""
    def f(n):
        g = n('BsdfGlossy', Color=(1., 1., 1.), Roughness=.015); t = n('BsdfTransparent', Color=tinte); fr = n('Fresnel', IOR=1.5); ca = n('LightPath'); a = n('Math', {'operation': 'ADD'}, i0=fr.outputs[0], i1=extra)
        a = n('Math', {'operation': 'MULTIPLY'}, i0=a, i1=n('Math', {'operation': 'SUBTRACT'}, i0=1., i1=ca.outputs['Is Shadow Ray'])); k = n('MixShader', Fac=a); n.t.links.new(t.outputs[0], k.inputs[1]); n.t.links.new(g.outputs[0], k.inputs[2]); n.t.links.new(k.outputs[0], n.sal.inputs[0]); n.t.nodes.remove(n.p)
    return f

def _papel(n):
    """Hoja con renglones gris muy tenue (sin letras) en la cara, leídos de la UV."""
    uv = n('TexCoord').outputs['UV']; s = n('SeparateXYZ', Vector=uv); y = n('Math', {'operation': 'FRACT'}, i0=n('Math', {'operation': 'MULTIPLY'}, i0=s.outputs[1], i1=26.))
    L = n('Math', {'operation': 'LESS_THAN'}, i0=y, i1=.38); w = n('TexWhiteNoise', {'noise_dimensions': '2D'}, i0=n('CombineXYZ', X=n('Math', {'operation': 'FLOOR'}, i0=n('Math', {'operation': 'MULTIPLY'}, i0=s.outputs[1], i1=26.)), Y=n('ObjectInfo').outputs['Random']))
    a = n('Math', {'operation': 'MULTIPLY'}, i0=L, i1=n('Math', {'operation': 'LESS_THAN'}, i0=s.outputs[0], i1=n.rampa(w.outputs[0], 0, 1, .35, .9))); a = n('Math', {'operation': 'MULTIPLY'}, i0=a, i1=n('Math', {'operation': 'GREATER_THAN'}, i0=s.outputs[0], i1=.1))
    b = n('Math', {'operation': 'MULTIPLY'}, i0=n('Math', {'operation': 'LESS_THAN'}, i0=s.outputs[1], i1=.9), i1=n('Math', {'operation': 'GREATER_THAN'}, i0=s.outputs[1], i1=.12)); a = n('Math', {'operation': 'MULTIPLY'}, i0=a, i1=b); a = n('Math', {'operation': 'MULTIPLY'}, i0=a, i1=.34)
    n.poner(Base_Color=n.mezcla(a, (.80, .79, .755), (.22, .22, .23)), Roughness=.85); tr = n('BsdfTranslucent', Color=(.8, .78, .72)); k = n('MixShader', Fac=.22); n.t.links.new(n.p.outputs[0], k.inputs[1]); n.t.links.new(tr.outputs[0], k.inputs[2]); n.t.links.new(k.outputs[0], n.sal.inputs[0])

def _porobjeto(colores, r=.7, var=.1):
    """Un color de la lista por isla de malla: lomos de carpetas, tapas."""
    def f(n):
        k = n('ValToRGB', Fac=n('NewGeometry').outputs['Random Per Island']); e = k.color_ramp; e.interpolation = 'CONSTANT'
        for i, c in enumerate(colores):
            q = e.elements[i] if i < 2 else e.elements.new(i / len(colores)); q.position = i / len(colores); q.color = (*c, 1)
        a = n.ruido(20, 4); n.poner(Base_Color=n.mezcla(n.rampa(a.outputs[0], .3, .7, 0, .25), k.outputs[0], (.3, .28, .25)), Roughness=r)
    return f

def _carton(n):
    a = n.ruido(5, 6, .6); r = n('NewGeometry').outputs['Random Per Island']; c = n.mezcla(a.outputs[0], lin('#a98558'), lin('#c7a578')); c = n.mezcla(n.rampa(r, 0, 1, 0, .5), c, lin('#d9c19a')); n.poner(Base_Color=c, Roughness=.82); n.relieve(n.ruido(120, 2), .12, .001)

def imagen_pantalla(i, w=512, h=288):
    """Formas abstractas de una interfaz: bloques, curvas y barras suaves. Sin texto."""
    if ('p', i) in _IMG and _IMG['p', i].name in bpy.data.images: return _IMG['p', i]
    g = np.random.default_rng(100 + i); y, x = np.mgrid[0:h, 0:w]; claro = i % 3 != 1
    fondo = np.array([.80, .84, .89]) if claro else np.array([.045, .06, .09]); A = np.ones((h, w, 3)) * fondo; tinta = np.array([.35, .43, .55]) if claro else np.array([.30, .42, .60]); acento = np.array([.16, .38, .92])
    def caja(x0, y0, x1, y1, c, a=1.):
        d = np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1)); m = np.clip(.5 - d, 0, 1)[..., None] * a; A[:] = A * (1 - m) + np.array(c) * m
    # campo de ondas suaves en azul y gris, con dos o tres paneles translúcidos y barras cortas
    f1, f2, f3 = g.uniform(0, 6, 3); u, v = x / w, y / h; A[:] = A * (1 - .10 * v[..., None])
    for k in range(5 if i % 2 else 3):
        b = .30 + .13 * k + .10 * np.sin(u * (3.2 + .5 * k) + f1 + k * .7) + .04 * np.sin(u * 9 + f2 * k); m = (np.clip((v - b) * h, 0, 1) * np.clip(1 - (v - b) * 2.4, 0, 1))[..., None] * .26; c = tinta * (1 - .12 * k) + acento * .10 * k; A[:] = A * (1 - m) + c * m
    caja(0, 0, w, 16, tinta, .28); caja(0, 16, 40, h, tinta, .16)
    tarj = np.array([.95, .96, .97]) if claro else np.array([.09, .115, .16])
    for (x0, y0, x1, y1) in [[(60, 40, 268, 250)], [(300, 40, 488, 176)], [(60, 40, 220, 150), (330, 130, 488, 262)], [(150, 60, 440, 240)]][i % 4]:
        caja(x0, y0, x1, y1, tarj, .82)
        for k in range(int((y1 - y0 - 26) / 17)): caja(x0 + 14, y0 + 15 + k * 17, x0 + 14 + g.uniform(.25, .82) * (x1 - x0 - 28), y0 + 21 + k * 17, acento if k == 2 else tinta, .75 if k == 2 else .42)
    im = bpy.data.images.new(f'pantalla{i}', w, h); p = np.ones((h, w, 4), np.float32); p[..., :3] = np.clip(A[::-1], 0, 1); im.pixels.foreach_set(p.ravel()); im.pack(); _IMG['p', i] = im; return im

def _pantalla(i):
    def f(n):
        t = n('TexImage', {'image': imagen_pantalla(i), 'extension': 'EXTEND'}, Vector=n('TexCoord').outputs['UV']); n.poner(Base_Color=(.01, .01, .012), Roughness=.22, Emission_Color=t.outputs[0], Emission_Strength=1.6)
    return f

def _emite(c, e):
    return lambda n: n.poner(Base_Color=(.8, .8, .8), Emission_Color=c, Emission_Strength=e)

def _hoja(a, b):
    def f(n):
        r = n('NewGeometry').outputs['Random Per Island']; c = n.mezcla(r, a, b); c = n.mezcla(n.rampa(n.ruido(9, 3).outputs[0], .4, .7, 0, .35), c, tuple(x * .55 for x in a)); n.poner(Base_Color=c, Roughness=.38, Specular_IOR_Level=.45)
        tr = n('BsdfTranslucent', Color=n.mezcla(.5, c, (.25, .42, .06))); k = n('MixShader', Fac=.28); n.t.links.new(n.p.outputs[0], k.inputs[1]); n.t.links.new(tr.outputs[0], k.inputs[2]); n.t.links.new(k.outputs[0], n.sal.inputs[0])
    return f

RECETAS = {
    'piso': _piso, 'muro': _panel(lin('#a8a49d'), lin('#c2beb6')), 'muro_liso': _liso(lin('#d8d5cf'), .8, var=.05, escala=1.5, rel=.08), 'nogal': _madera(lin('#5a3f2b'), lin('#7d5a3d')), 'roble': _madera(lin('#a98a63'), lin('#c4a57c')),
    'laminado': _liso(lin('#e4e2dd'), .36, var=.035, escala=3), 'canto': _liso(lin('#bdb9b1'), .5, var=.05), 'frente': _liso(lin('#dad8d3'), .42, var=.04, escala=2), 'gris': _liso(lin('#8e8f90'), .5, var=.06),
    'grafito': _liso(lin('#2b2e33'), .42, .35, .15, 12), 'negro': _liso(lin('#17181a'), .48, var=.2, escala=9), 'negro_brillo': _liso(lin('#101113'), .18, var=.1), 'cromo': _liso((.62, .63, .64), .22, 1., .06, 20), 'alu': _liso((.42, .43, .44), .34, 1., .08, 16),
    'tela_negra': _tela(lin('#26282c')), 'fieltro': _tela(lin('#8b8d8e'), .95, 300), 'malla': _malla, 'teclas': _liso(lin('#2d2f33'), .55, var=.1), 'ceramica': _liso(lin('#eceae5'), .2, var=.03, brillo=.5), 'ceramica_gris': _liso(lin('#6f7175'), .3, var=.05, brillo=.4), 'cafe': _liso(lin('#2a1a10'), .1),
    'vidrio': _vidrio(), 'ventana': _vidrio((.96, .975, .97), .02), 'papel': _papel, 'canto_papel': _liso(lin('#dcd8cd'), .9, var=.08, escala=60), 'carton': _carton,
    'carpetas': _porobjeto([lin(h) for h in ('#d8cfbd', '#c9a86f', '#e6e2d8', '#8a8c8e', '#b98f58', '#efece5', '#4a4d52', '#d2b98c')]), 'tapas': _porobjeto([lin(h) for h in ('#33363b', '#cbb48d', '#e2ded5', '#7c7f83')]),
    'maceta': _liso(lin('#cfcbc3'), .7, var=.08, escala=9, rel=.15), 'maceta_oscura': _liso(lin('#4b4c4e'), .6, var=.1, escala=9, rel=.1), 'tierra': _liso(lin('#33261b'), .95, var=.4, escala=60, rel=.6), 'tronco': _liso(lin('#6d5238'), .85, var=.3, escala=30, rel=.4),
    'hoja': _hoja(lin('#33562a'), lin('#5c8238')), 'hoja_oscura': _hoja(lin('#23452a'), lin('#3f6b3c')), 'led': _emite((1., .86, .68), 5.), 'bombilla': _emite((1., .74, .45), 14.), 'exterior': _liso(lin('#b9b6b0'), .7, var=.1, escala=.2), 'alfombra': _tela(lin('#77787a'), .98, 200),
    **{f'pantalla{i}': _pantalla(i) for i in range(8)}}

def dar(nombre):
    m = bpy.data.materials.get('of_' + nombre)
    if m is None: n = _N('of_' + nombre); RECETAS[nombre](n); m = n.m
    return m
