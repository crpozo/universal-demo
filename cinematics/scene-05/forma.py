"""Obra 05: la pieza de vidrio. Tres lóbulos que giran juntos y tres hilos de luz que se unen: tres hallazgos en uno."""
import numpy as np
ALTO, GIRO, LOB = .345, 2.35, .19                        # altura (m), giro total (rad) y profundidad de los lóbulos
def radio(u): return .0560 + .0290 * (1 - u) ** 2.2 + .0230 * u ** 2.6 - .007 * np.sin(np.pi * u)
def piel(th, u):
    """Punto de la superficie. th ángulo, u altura 0..1"""
    f = GIRO * (u * u * (3 - 2 * u) * .6 + .4 * u); r = radio(u) * (1 + LOB * np.cos(3 * (th - f)) + .02 * np.cos(6 * (th - f))); return np.stack([r * np.cos(th), r * np.sin(th), u * ALTO], -1)
def hilo(k, u):
    """Hilo de luz k de una trenza de tres: nacen juntos, se abren en el centro y terminan juntos."""
    f = 2 * np.pi * (1.35 * u + k / 3); r = .0185 * np.sin(np.pi * np.clip(u, 0, 1)) ** .7 + .0012; return np.stack([r * np.cos(f), r * np.sin(f), .045 + u * (ALTO - .090)], -1)
