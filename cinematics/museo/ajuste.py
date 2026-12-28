# Revelado de la sala: intensidad y color de cada luz contra la referencia. Lo lee componer.py; cambiarlo no obliga a hornear.
LUZ = {'cielo': (1.75, 1.36, 1.06), 'foso': (.48, .515, .465), 'anillo': (.12, .12, .12), 'relleno': (4.75, 4.72, 4.62)}
RETOQUE.update(sofito1=(1.70, 1.62, 1.55), sofito2=(1.12, 1.09, 1.04), tiro=(.76, .87, 1.06))
SUELO, DUREZA, ORILLA = (.475, .424, .406), .18, .80
def suelo(S):
    """El piso real se quemaría en el centro: se comprime la caída, como al fundir exposiciones, y se conserva el dibujo de la luz."""
    e = (S['cielo'] + S['foso'] * .5).mean(-1, keepdims=True); n = e.shape[0]; y, x = np.mgrid[0:n, 0:n]; r = np.hypot(x + .5 - n / 2, y + .5 - n / 2)[..., None] * 14.4 / n
    q = np.clip((r - 3.6) / 2.6, 0, 1); q = q * q * (3 - 2 * q); ref = e[(r > 2.3) & (r < 2.7)].mean(); return (np.maximum(e, 1e-4) / ref) ** DUREZA * (1 + ORILLA * q) * np.array(SUELO, np.float32)
PARED, SUAVE = (.520, .464, .438), .55
def pared(S):
    """Muro: luz general comprimida (queda pareja, con su sombra de contacto) más la caída del foso sin tocar."""
    e = sum(S[l].mean(-1, keepdims=True) * LUZ[l][1] for l in ('cielo', 'relleno', 'anillo')); h, w = e.shape[:2]; ref = e[h * 3 // 10:h * 6 // 10, w // 12 - w // 100:w // 12 + w // 100].mean()
    return (np.maximum(e, 1e-4) / ref) ** SUAVE * np.array(PARED, np.float32) + S['foso'] * np.array(LUZ['foso'], np.float32) * np.array(ALB['muro'], np.float32)
