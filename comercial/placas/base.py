"""Lo común de las placas del comercial: rutas, materiales de marca y salida. Se usa con `from base import *`."""
import os, sys, math, random
AQ = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(AQ, '..', '..', '..'); sys.path[:0] = [AQ, os.path.join(C, 'shared'), os.path.join(C, 'scene-01'), os.path.join(C, '..', 'promo', 'placas', 'robots')]
from comun import *
import placa, bmesh, oficina as O, materiales as mt
from mathutils import Euler, Matrix as M
from estilo import lin
from brazo import tor, cilindro, loft, LAT
TEAL, AMB = lin('#69c7b9'), lin('#FFAA45'); MARINO = lin('#24344E')
mt.RECETAS.update(marino=mt._liso(MARINO, .38, var=.06, escala=4), marino_mate=mt._tela(MARINO), acero=mt._liso((.50, .51, .52), .32, 1., .10, 14), hierro=mt._liso(lin('#5d646c'), .48, .25, .12, 9, .05), chapa=mt._liso(lin('#dfddd8'), .36, .05, .03, 3), teal_mate=mt._liso(lin('#50978d'), .42, var=.05, escala=4),
    epoxi=mt._liso(lin('#b9b8b4'), .22, var=.06, escala=.9), visor=mt._liso(lin('#0c0d10'), .06), vidrio_pantalla=mt._liso(lin('#050608'), .05, var=0), carton_l=mt._carton, blanco=mt._emite((1., .96, .90), 1.))
def _veta(a, b, r=.36, tabla=.16):
    """Madera para superficies horizontales: la veta corre a lo largo de X, en tablas de ancho `tabla`."""
    def f(n):
        s = n('SeparateXYZ', Vector=n('TexCoord').outputs['Object']); y = n('Math', {'operation': 'DIVIDE'}, i0=s.outputs[1], i1=tabla); k = n('Math', {'operation': 'FLOOR'}, i0=y); z = n('TexWhiteNoise', {'noise_dimensions': '1D'}, W=k); fr = n('Math', {'operation': 'PINGPONG'}, i0=y, i1=.5)
        co = n('CombineXYZ', X=n('Math', {'operation': 'ADD'}, i0=s.outputs[0], i1=n('Math', {'operation': 'MULTIPLY'}, i0=z.outputs[0], i1=9.)), Y=s.outputs[1], Z=z.outputs[0]); e = lambda t: n('Mapping', Vector=co, Scale=t).outputs[0]
        g = n.ruido(2.2, 7, .6, e((1., 11., 1.)), 1.6); v = n.ruido(5., 5, .7, e((1., 60., 1.)), .4); c = n.mezcla(n.rampa(g.outputs[0], .28, .72), a, b); c = n.mezcla(n.rampa(v.outputs[0], .50, .78, 0, .45), c, tuple(x * .52 for x in a)); c = n.mezcla(n.rampa(z.outputs[0], 0, 1, 0, .22), c, tuple(x * .6 for x in b)); c = n.mezcla(n.rampa(fr, .004, .012, .7, 0), c, tuple(x * .25 for x in a))
        n.poner(Base_Color=c, Roughness=n.rampa(v.outputs[0], .3, .75, r - .06, r + .14)); n.relieve(v.outputs[0], .10, .0006)
    return f
sc = bpy.context.scene; col = sc.collection; modo = arg('modo', 'luz'); esc = float(arg('escala', 1 if modo == 'placa' else .3)); m = int(arg('m', 40 if modo == 'placa' else 12)); suf = '' if esc >= 1 else '_p'
def pon(d, p=(0, 0, 0), g=0., s=1., r=(0, 0), grupo=None, c=None):
    o = bpy.data.objects.new(d.name, d); o.location = p; o.rotation_euler = (*r, g); o.scale = (s,) * 3 if isinstance(s, (int, float)) else s; (c or col).objects.link(o)
    if grupo: grupo_luz(o, grupo)
    return o
def luz(*a, **k): o = area(*a, **k); o.visible_camera = False; return o
def aditiva(nombre, color, fuerza, img=None):
    """Emisión que suma sin tapar: dos luces de grupos distintos pueden ocupar el mismo lugar (día y noche, calma y alerta)."""
    m_ = bpy.data.materials.new(nombre); m_.use_nodes = True; N = m_.node_tree; N.nodes.clear(); o = N.nodes.new('ShaderNodeOutputMaterial'); a = N.nodes.new('ShaderNodeAddShader'); t = N.nodes.new('ShaderNodeBsdfTransparent'); e = N.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = fuerza
    if img: i = N.nodes.new('ShaderNodeTexImage'); i.image = img; i.extension = 'EXTEND'; N.links.new(i.outputs[0], e.inputs[0])
    N.links.new(e.outputs[0], a.inputs[0]); N.links.new(t.outputs[0], a.inputs[1]); N.links.new(a.outputs[0], o.inputs[0]); return m_
def con(d, m_): d.materials.clear(); d.materials.append(m_); return d
def encuadra(pos, punto, x, y, lente, foco=None, f=4., nombre=None):
    """Cámara sin inclinación lateral en `pos` que deja `punto` en (x, y) del cuadro final de 1920x1080 (0..1, y hacia abajo)."""
    from scipy.optimize import fsolve
    d = np.array(punto, float) - np.array(pos, float); tx, ty = (x - .5) * 36 / lente, (.5 - y) * 20.25 / lente
    def err(q):
        a, b = q; ade = np.array((math.cos(b) * math.sin(a), math.cos(b) * math.cos(a), math.sin(b))); der = np.array((math.cos(a), -math.sin(a), 0)); arr = np.cross(der, ade); z = d @ ade; return ((d @ der) / z - tx, (d @ arr) / z - ty)
    a, b = fsolve(err, (math.atan2(d[0], d[1]), math.atan2(d[2], math.hypot(d[0], d[1])))); ade = V((math.cos(b) * math.sin(a), math.cos(b) * math.cos(a), math.sin(b)))
    return camara(tuple(pos), tuple(V(pos) + ade), lente, foco or float(np.linalg.norm(d)), f)
DATOS = {}
def datos(nombre, cam):
    """<nombre>_datos.json: puntos y esquinas en metros y, de cortesía, dónde caen en el cuadro final (x, y de 0 a 1)."""
    from bpy_extras.object_utils import world_to_camera_view as w
    def pix(q):
        if isinstance(q[0], (int, float)): c = w(sc, cam, V(q)); k = estilo.PLACA[0] / 1920; return [round((c.x - .5) * k + .5, 4), round((.5 - c.y) * estilo.PLACA[1] / 1080 + .5, 4)]
        return [pix(p) for p in q]
    r = json.loads(json.dumps(DATOS, default=lambda v: [float(t) for t in v])); json.dump({'metros': r, 'cuadro': {k: pix(v) for k, v in r.items() if isinstance(v, list)}}, open(f'{SAL}/{nombre}_datos.json', 'w'), indent=1); print('datos', {k: pix(v) for k, v in r.items() if isinstance(v, list)}, flush=True)
SAL = os.path.normpath(os.path.join(AQ, '..'))
def salir(nombre, cam, **k):
    estilo.preparar(sc, m, esc); sc.cycles.transparent_max_bounces = 24; datos(nombre, cam)
    if modo == 'gris': gris()
    if modo in ('gris', 'luz'): sacar(f'{SAL}/{nombre}_{modo}{arg("sal", "")}.png')
    else: placa.sacar(sc, cam, f'{SAL}/{nombre}{suf}.exr', camara=f'{SAL}/{nombre}_camara{suf}.json', **k)
