"""Obra 05: la pieza de vidrio. Tres lóbulos que giran juntos y tres hilos de luz que se unen: tres hallazgos en uno."""
import numpy as np
ALTO, GIRO, LOB = .285, 2.05, .17                        # altura (m), giro total (rad) y profundidad de los lóbulos
def radio(u): return .0455 + .0215 * (1 - u) ** 2.2 + .0225 * u ** 2.6 - .004 * np.sin(np.pi * u)
def piel(th, u):
    """Punto de la superficie. th ángulo, u altura 0..1"""
    f = GIRO * (u * u * (3 - 2 * u) * .6 + .4 * u); r = radio(u) * (1 + LOB * np.cos(3 * (th - f)) + .02 * np.cos(6 * (th - f))); return np.stack([r * np.cos(th), r * np.sin(th), u * ALTO], -1)
def hilo(k, u):
    """Hilo de luz k: nace en su lóbulo y se junta con los otros dos arriba."""
    f = GIRO * (u * u * (3 - 2 * u) * .6 + .4 * u) + k * 2 * np.pi / 3; s = np.clip((u - .10) / .78, 0, 1); r = .031 * (1 - s) ** 1.15 * np.clip(u / .10 + .55, 0, 1) + .0022; f = f + 2.4 * s * s; return np.stack([r * np.cos(f), r * np.sin(f), .018 + u * (ALTO - .050)], -1)
