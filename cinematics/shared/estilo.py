"""Reglas visuales y técnicas comunes a las seis obras. Dueño: dirección (no editar sin avisar)."""
import json, math, os
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # cinematics/
RENDERS, EXPORTS = os.path.join(RAIZ, 'renders'), os.path.join(RAIZ, 'exports')
ANCHO, ALTO, FPS, DUR = 1920, 1080, 24, 8
N = FPS * DUR                       # 192 cuadros; el cuadro N es igual al 0
PLACA = (2000, 1125)                # las placas llevan 4 % de margen para mover el encuadre sin perder borde
FRANJA = 1920 / 2.2                 # alto útil (873 px) que el museo muestra; la acción vive ahí, centrada

def lin(h):
    """Color sRGB '#RRGGBB' a lineal (lo que esperan Blender y la composición)."""
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v)

PORCELANA, GRAFITO, AZUL, CIAN, AMBAR = (lin(h) for h in ('#F5F5F3', '#20242B', '#2962FF', '#69DCFF', '#FFAA45'))

def fase(i):
    """Cuadro a fase 0..1. Todo movimiento se calcula con esto y ciclos enteros: así el bucle cierra solo."""
    return (i % N) / N

def preparar(sc, muestras=64, escala=1.0, transparente=False, semilla=1):
    """Ajustes de Cycles para CPU. escala=.25 a .5 para pruebas."""
    r, c = sc.render, sc.cycles
    r.engine = 'CYCLES'; c.device = 'CPU'; r.threads_mode = 'AUTO'
    r.resolution_x, r.resolution_y, r.resolution_percentage = round(PLACA[0] * escala), round(PLACA[1] * escala), 100
    c.samples, c.seed, c.use_adaptive_sampling = muestras, semilla, True
    c.adaptive_threshold = .02; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 7, 3, 3, 7
    c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
    r.film_transparent = transparente; r.use_persistent_data = True
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'

def con_margen(cam):
    """Abre la cámara lo justo para que el centro de la placa (1920x1080) conserve el encuadre pedido."""
    cam.data.sensor_width *= PLACA[0] / ANCHO

def guardar_camara(sc, cam, ruta):
    """Cámara a JSON: la composición proyecta con esto partículas y trazos sobre la placa."""
    w, h = sc.render.resolution_x, sc.render.resolution_y
    m = [list(f) for f in cam.matrix_world.inverted()]
    p = [list(f) for f in cam.calc_matrix_camera(__import__('bpy').context.evaluated_depsgraph_get(), x=w, y=h)]
    json.dump({'vista': m, 'proyeccion': p, 'ancho': w, 'alto': h}, open(ruta, 'w'))
