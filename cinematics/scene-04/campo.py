"""Obra 04: movimiento y render del campo de varillas.
Cycles tarda más de 20 s por cuadro con 15.000 varillas que se mueven; aquí se aprovecha que son cilindros verticales en malla
regular para trazar rayos exactos fila por fila: sombras de luz de área, luz indirecta de un rebote, profundidad de campo y
desenfoque de movimiento. El auricular y la esfera vienen de Cycles y tapan y dan sombra con figuras simples."""
import numpy as np, numba as nb
PASO, RADIO, ALTO0 = .0175, .0060, .046                 # malla hexagonal, radio de varilla y altura en reposo (m)
FY = PASO * np.sqrt(3) / 2
A_, B_ = np.array((-.235, .02)), np.array((.262, .060)); RA, RB = .112, .082      # auricular y esfera: centro y claro
VEL = .47                                               # velocidad de la onda (m/s)
J0, NJ, I0, NI = -50, 175, -100, 200
_i, _j = np.meshgrid(np.arange(NI) + I0, np.arange(NJ) + J0); CX, CY = ((_i + .5 * (_j & 1)) * PASO), _j * FY
DA, DB = np.hypot(CX - A_[0], CY - A_[1]), np.hypot(CX - B_[0], CY - B_[1]); HAY = (DA > RA) & (DB > RB)
_s = np.sin(CX * 127.1 + CY * 311.7) * 43758.5453; AZAR = _s - np.floor(_s)
_g = lambda x, m, s: np.exp(-((x - m) / s) ** 2)
def voz_ambar(u):
    """La persona: sílabas irregulares. u = segundos desde que empezó a hablar."""
    e = .60 * _g(u, .28, .15) + 1.0 * _g(u, .72, .17) + .62 * _g(u, 1.10, .13) + .95 * _g(u, 1.55, .20) + .5 * _g(u, 1.98, .15); return e, e * (.60 + .40 * np.sin(2 * np.pi * 2.3 * u + .8 * np.sin(5.1 * u)))
def _s3(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def voz_azul(u):
    """La respuesta: ondas limpias y parejas que crecen y se apagan."""
    e = _s3(u / .55) * _s3((2.75 - u) / .9); return e, e * (.54 + .46 * np.cos(2 * np.pi * 1.55 * (u - 1.3)))
T_A, T_B = .10, 3.45                                    # segundo en que habla cada una
BLANCO = np.array((.012, .06, .104))
def camara_en(t, vista):
    """La cámara orbita muy poco alrededor del centro: paralaje real entre varillas, auricular y esfera."""
    a, b = .016 * np.sin(2 * np.pi * t / 8), .006 * np.sin(2 * np.pi * t / 8 + 1.3); f = vista[2, :3]; d = np.array((f[0], f[1], 0)); d /= np.linalg.norm(d); e = np.array((-d[1], d[0], 0)); K = np.array(((0, -e[2], e[1]), (e[2], 0, -e[0]), (-e[1], e[0], 0)))
    R = np.array(((np.cos(a), -np.sin(a), 0), (np.sin(a), np.cos(a), 0), (0, 0, 1))) @ (np.eye(3) + np.sin(b) * K + (1 - np.cos(b)) * K @ K); M = np.eye(4); M[:3, :3] = R; M[:3, 3] = BLANCO - R @ BLANCO; return vista @ M
def luz_en(t):
    """Fundido entre las dos ventanas (0..1) e intensidad: una nube que pasa."""
    return .5 - .5 * np.cos(2 * np.pi * t / 8), 1 + .09 * np.sin(4 * np.pi * t / 8 + 1)
def planos(W, H, vista, proy, t):
    """Homografías que llevan la placa fija del auricular y de la esfera a la cámara del segundo t."""
    import cv2; n = camara_en(t, vista); P = proy; o = []
    for c in (np.array((*A_, .13)), np.array((*B_, .084))):
        d = -(vista @ np.r_[c, 1])[2]; q = np.array(((0, 0), (W, 0), (W, H), (0, H)), float); v = np.stack([(q[:, 0] / W * 2 - 1 + P[0, 2]) * d / P[0, 0], (1 - q[:, 1] / H * 2 + P[1, 2]) * d / P[1, 1], np.full(4, -d), np.ones(4)]); u = n @ np.linalg.inv(vista) @ v
        o.append(cv2.getPerspectiveTransform(q.astype(np.float32), np.stack([((u[0] * P[0, 0] + u[2] * P[0, 2]) / -u[2] * .5 + .5) * W, (.5 - (u[1] * P[1, 1] + u[2] * P[1, 2]) / -u[2] * .5) * H], 1).astype(np.float32)))
    return o
def mover(img, hs, inter, borde=0.):
    """Aplica las homografías: mitad izquierda con la del auricular, derecha con la de la esfera."""
    import cv2; h, w = img.shape[:2]; m = int(w * .56); a, b = (cv2.warpPerspective(img, q, (w, h), flags=inter, borderMode=cv2.BORDER_CONSTANT, borderValue=(borde,) * 4) for q in hs); a[:, m:] = b[:, m:]; return a

def nucleo(t):
    """Brillo de la esfera: escucha (tenue, con el ámbar que le llega) y habla (azul)."""
    _, wa = zip(*[voz_ambar(t + k - T_A - (np.hypot(*(A_ - B_)) - RA - RB) / VEL) for k in (-8, 0, 8)]); eb, wb = zip(*[voz_azul(t + k - T_B + .12) for k in (-8, 0, 8)]); return float(sum(wa)), float(.35 * sum(eb) + .65 * sum(wb))
def llega(t):
    """Energía azul que alcanza al auricular y ámbar que sale de él."""
    d = (np.hypot(*(A_ - B_)) - RA - RB) / VEL; return float(sum(voz_ambar(t + k - T_A)[1] for k in (-8, 0, 8))), float(sum(voz_azul(t + k - T_B - d)[1] for k in (-8, 0, 8)))
def estado(t):
    """Alturas y energía de cada voz por varilla en el segundo t (bucle de 8 s)."""
    h = np.zeros_like(CX); ea = np.zeros_like(CX); eb = np.zeros_like(CX); a, b = np.maximum(DA - RA, 0), np.maximum(DB - RB, 0); ga, gb = np.exp(-a / .70), .08 + .92 * np.exp(-b / .55); la, lb = .80 * np.exp(-a / .11) + .42 * np.exp(-(a / .30) ** 2), .80 * np.exp(-b / .12) + .42 * np.exp(-(b / .34) ** 2)     # la onda llega lejos; la luz solo cerca de quien habla
    for k in (-8, 0, 8):
        e, w = voz_ambar(t + k - T_A - a / VEL); h += .062 * w * ga; ea += (.12 * e + .95 * w ** 1.5) * la
        e, w = voz_azul(t + k - T_B - b / VEL); h += .056 * w * gb; eb += (.12 * e + .95 * w ** 1.5) * lb
    z = ALTO0 + h + .0022 * (AZAR - .5) + .0035 * np.sin(2 * np.pi * t / 8 + 5 * CX + 3 * CY); return np.where(HAY, z, -1.), ea, eb

_J = dict(cache=True, fastmath=True, nogil=True)
@nb.njit(inline='always', **_J)
def _varilla(ox, oy, oz, dx, dy, dz, cx, cy, h, tmin):
    X, Y = ox - cx, oy - cy; a = dx * dx + dy * dy; b = X * dx + Y * dy; c = X * X + Y * Y - RADIO * RADIO; q = b * b - a * c
    if q <= 0: return -1.
    t = (-b - np.sqrt(q)) / a; z = oz + t * dz; zc = h - RADIO
    if t > tmin and 0 <= z <= zc: return t
    if z < 0 and dz <= 0: return -1.
    Z = oz - zc; A = a + dz * dz; B = b + Z * dz; q = B * B - A * (c + Z * Z)
    if q <= 0: return -1.
    t = (-B - np.sqrt(q)) / A
    return t if t > tmin and oz + t * dz >= zc else -1.
@nb.njit(**_J)
def traza(H, zm, ox, oy, oz, dx, dy, dz, tmin, tmax, algo):
    """Primera varilla que toca el rayo: (t, fila, columna). algo=True termina en el primer choque."""
    t0, t1 = tmin, tmax
    if dz < -1e-9: t0 = max(t0, (zm - oz) / dz); t1 = min(t1, -oz / dz)
    elif dz > 1e-9:
        t1 = min(t1, (zm - oz) / dz)
    if oz > zm and dz >= 0: return -1., 0, 0
    if t1 <= t0: return -1., 0, 0
    if abs(dy) < 1e-7: dy = 1e-7
    s = 1 if dy > 0 else -1; j = int(np.floor((oy + dy * t0 - s * RADIO) / FY)) if s > 0 else int(np.ceil((oy + dy * t0 + RADIO) / FY)); fin = (oy + dy * t1 + s * RADIO) / FY; n = 0
    while (j - fin) * s <= 0 and n < 400:
        n += 1; J = j - J0
        if 0 <= J < NJ:
            y = j * FY; ta = max(t0, (y - s * RADIO - oy) / dy); tb = min(t1, (y + s * RADIO - oy) / dy)
            if tb > ta - 1e-9:
                xa, xb = ox + dx * ta, ox + dx * tb; off = .5 * (j & 1); ia = int(np.ceil((min(xa, xb) - RADIO) / PASO - off)); ib = int(np.floor((max(xa, xb) + RADIO) / PASO - off)); m = 1e9; mi = 0
                for i in range(max(ia, I0), min(ib, I0 + NI - 1) + 1):
                    h = H[J, i - I0]
                    if h < 0: continue
                    t = _varilla(ox, oy, oz, dx, dy, dz, (i + off) * PASO, y, h, tmin)
                    if t > 0 and t < m and t < tmax:
                        m = t; mi = i - I0
                        if algo: return m, J, mi
                if m < 1e8: return m, J, mi
        j += s
    return -1., 0, 0
@nb.njit(**_J)
def _capsulas(K, ox, oy, oz, dx, dy, dz):
    """Choque aproximado con las figuras simples del auricular y la esfera."""
    for k in range(len(K)):
        ax, ay, az = ox - K[k, 0], oy - K[k, 1], oz - K[k, 2]; bx, by, bz = K[k, 3] - K[k, 0], K[k, 4] - K[k, 1], K[k, 5] - K[k, 2]; r = K[k, 6]
        A = 1.; B = dx * bx + dy * by + dz * bz; C = bx * bx + by * by + bz * bz + 1e-9; D = dx * ax + dy * ay + dz * az; E = bx * ax + by * ay + bz * az; q = A * C - B * B
        t = (B * E - C * D) / q if q > 1e-9 else 0.
        if t < 0: t = 0.
        u = min(1., max(0., (E + t * B) / C)); t = max(0., u * B - D); px, py, pz = ax + t * dx - u * bx, ay + t * dy - u * by, az + t * dz - u * bz
        if t > 1e-3 and px * px + py * py + pz * pz < r * r: return k
    return -1
@nb.njit(**_J)
def _brillo(h, z, ea, eb, az, col, o):
    """Luz que sube desde la base, entre las varillas: baña el tallo y se pierde antes de la punta. La porcelana no cambia de color:
    solo se ve teñida donde la onda levanta varillas y deja el tallo a la vista."""
    f = np.exp(-max(0., z - .032) / .0175) * (.35 + .65 * min(1., max(0., (h - z) / .012)))
    for c in range(3): o[c] = f * (ea * col[0, c] + eb * col[1, c])

@nb.njit(parallel=True, **_J)
def arranque(W, Hh, vi, P, HS, G):
    """Distancia mínima por bloque de G píxeles: los rayos finos empiezan cerca de la superficie y ahorran filas."""
    w, h = W // G + 2, Hh // G + 2; T = np.full((h, w), 1e3, np.float32); O = np.zeros((h, w), np.float32); zm = HS.max() + 1e-4; H = HS[len(HS) // 2]
    for y in nb.prange(h):
        for x in range(w):
            vx, vy = ((x * G) / W * 2 - 1 + P[0, 2]) / P[0, 0], (1 - (y * G) / Hh * 2 + P[1, 2]) / P[1, 1]; n = np.sqrt(vx * vx + vy * vy + 1); dx, dy, dz = (vi[0, 0] * vx + vi[0, 1] * vy - vi[0, 2]) / n, (vi[1, 0] * vx + vi[1, 1] * vy - vi[1, 2]) / n, (vi[2, 0] * vx + vi[2, 1] * vy - vi[2, 2]) / n
            t = traza(H, zm, vi[0, 3], vi[1, 3], vi[2, 3], dx, dy, dz, 0., 1e3, False)[0]; T[y, x] = t if t > 0 else (0. if dz < 0 else 1e3)
    for y in range(h):
        for x in range(w):
            m = 1e3
            for j in range(max(0, y - 1), min(h, y + 2)):
                for i in range(max(0, x - 1), min(w, x + 2)): m = min(m, T[j, i])
            O[y, x] = max(0., m - .055) if m < 1e2 else 0.
    return O

@nb.njit(parallel=True, **_J)
def dibuja(W, Hh, vi, P, foco, ap, HS, EA, EB, K, orb, col, luz, S, semilla, T0, G, ZO):
    """Devuelve color, albedo, normal, cobertura y parte que queda delante de los objetos (ZO: su profundidad). HS, EA, EB: un estado por muestra (desenfoque de movimiento)."""
    R = np.zeros((Hh, W, 3), np.float32); AL = np.zeros((Hh, W, 3), np.float32); NO = np.zeros((Hh, W, 3), np.float32); CO = np.zeros((Hh, W), np.float32); FR = np.zeros((Hh, W), np.float32); zms = np.array([HS[s].max() for s in range(S)]) + 1e-4
    for y in nb.prange(Hh):
        g = np.zeros(3); col_ = np.zeros(3)
        for x in range(W):
            # semilla fija por píxel: el poco ruido que quede no hierve de un cuadro a otro
            u = np.uint32((x * 73856093) ^ (y * 19349663) ^ semilla); b0, b1, b2, b3, b4, b5 = 0., 0., 0., 0., 0., 0.
            for q in range(6):
                u ^= np.uint32(u << np.uint32(13)); u ^= u >> np.uint32(17); u ^= np.uint32(u << np.uint32(5)); v = u / 4294967296.
                if q == 0: b0 = v
                elif q == 1: b1 = v
                elif q == 2: b2 = v
                elif q == 3: b3 = v
                elif q == 4: b4 = v
                else: b5 = v
            for s in range(S):
                a1 = (b0 + s * .7548776662) % 1; a2 = (b1 + s * .5698402909) % 1; l1 = (b2 + s * .7548776662) % 1; l2 = (b3 + s * .5698402909) % 1; c1 = (b4 + s * .7548776662) % 1; c2 = (b5 + s * .5698402909) % 1
                nx, ny = (x + .5 + (a1 - .5) * 1.15) / W * 2 - 1, 1 - (y + .5 + (a2 - .5) * 1.15) / Hh * 2; vx, vy = (nx + P[0, 2]) / P[0, 0], (ny + P[1, 2]) / P[1, 1]; rr = ap * np.sqrt((s + b1) / S); th = 6.2831853 * ((s * .381966 + b0) % 1); lx, ly = rr * np.cos(th), rr * np.sin(th)
                qx, qy, qz = vx * foco - lx, vy * foco - ly, -foco; n = np.sqrt(qx * qx + qy * qy + qz * qz); qx /= n; qy /= n; qz /= n; zv = -qz
                ox, oy, oz = vi[0, 0] * lx + vi[0, 1] * ly + vi[0, 3], vi[1, 0] * lx + vi[1, 1] * ly + vi[1, 3], vi[2, 0] * lx + vi[2, 1] * ly + vi[2, 3]
                dx, dy, dz = vi[0, 0] * qx + vi[0, 1] * qy + vi[0, 2] * qz, vi[1, 0] * qx + vi[1, 1] * qy + vi[1, 2] * qz, vi[2, 0] * qx + vi[2, 1] * qy + vi[2, 2] * qz
                H = HS[s]; zm = zms[s]; t, J, I = traza(H, zm, ox, oy, oz, dx, dy, dz, T0[(y + G // 2) // G, (x + G // 2) // G], 1e3, False)
                if t > 0:
                    px, py, pz = ox + t * dx, oy + t * dy, oz + t * dz; cx, cy = (I + I0 + .5 * ((J + J0) & 1)) * PASO, (J + J0) * FY; h = H[J, I]; zc = h - RADIO; N0, N1, N2 = (px - cx) / RADIO, (py - cy) / RADIO, max(0., (pz - zc) / RADIO); alb = .72 + .05 * AZAR[J, I]; _brillo(h, pz, EA[s, J, I], EB[s, J, I], AZAR[J, I], col, g); piso = False
                elif dz < 0 and oy - oz / dz * dy < 1.35:
                    t = -oz / dz; px, py, pz = ox + t * dx, oy + t * dy, 0.; N0, N1, N2 = 0., 0., 1.; alb = .20; g[:] = 0; piso = True
                    if (px - A_[0]) ** 2 + (py - A_[1]) ** 2 < (RA - .006) ** 2 or (px - B_[0]) ** 2 + (py - B_[1]) ** 2 < (RB - .006) ** 2: continue
                else: continue
                e = 2e-5; X, Y, Z = px + N0 * e, py + N1 * e, pz + N2 * e; r0, r1, r2 = g[0], g[1], g[2]
                for l in range(len(luz)):               # luces de área: centro, ejes, potencia
                    if luz.shape[0] > 1 and l == 1 and s % 2: continue
                    k = 1. if l == 0 else 2.; qx, qy, qz = luz[l, 0, 0] + (l1 - .5) * luz[l, 1, 0] + (l2 - .5) * luz[l, 2, 0] - X, luz[l, 0, 1] + (l1 - .5) * luz[l, 1, 1] + (l2 - .5) * luz[l, 2, 1] - Y, luz[l, 0, 2] + (l1 - .5) * luz[l, 1, 2] + (l2 - .5) * luz[l, 2, 2] - Z
                    d2 = qx * qx + qy * qy + qz * qz; d = np.sqrt(d2); qx /= d; qy /= d; qz /= d; nl = N0 * qx + N1 * qy + N2 * qz
                    if nl <= 0: continue
                    if traza(H, zm, X, Y, Z, qx, qy, qz, 1e-5, d, True)[0] > 0 or _capsulas(K, X, Y, Z, qx, qy, qz) >= 0: continue
                    hx, hy, hz = qx - dx, qy - dy, qz - dz; hn = np.sqrt(hx * hx + hy * hy + hz * hz); nh = max(0., (N0 * hx + N1 * hy + N2 * hz) / hn); a2_ = .24 ** 4; D = a2_ / (3.14159 * (nh * nh * (a2_ - 1) + 1) ** 2); vh = max(0., -(dx * hx + dy * hy + dz * hz) / hn); F = .055 + .945 * (1 - vh) ** 5
                    w = nl * k / d2 * (alb / 3.14159 + (0. if piso else min(2.5, D * F * .25 / max(.15, nl))))
                    r0 += w * luz[l, 3, 0]; r1 += w * luz[l, 3, 1]; r2 += w * luz[l, 3, 2]
                # un rebote: cielo suave, varillas vecinas encendidas o la esfera
                ph = 6.2831853 * c1; st = np.sqrt(c2); ct = np.sqrt(1 - c2); sg = 1. if N2 >= 0 else -1.; aa = -1 / (sg + N2); bb = N0 * N1 * aa; ux, uy = np.cos(ph) * st, np.sin(ph) * st
                qx, qy, qz = ux * (1 + sg * N0 * N0 * aa) + uy * bb + ct * N0, ux * sg * bb + uy * (sg + N1 * N1 * aa) + ct * N1, -ux * sg * N0 - uy * N1 + ct * N2
                k = _capsulas(K, X, Y, Z, qx, qy, qz) if len(K) else -1
                if k == len(K) - 1 and k >= 0: q0, q1, q2 = orb[s, 0], orb[s, 1], orb[s, 2]
                elif k >= 0: q0 = q1 = q2 = .015
                else:
                    t2, J2, I2 = traza(H, zm, X, Y, Z, qx, qy, qz, 1e-5, .5, False)
                    if t2 > 0:
                        h2 = H[J2, I2]; z2 = Z + t2 * qz; _brillo(h2, z2, EA[s, J2, I2], EB[s, J2, I2], AZAR[J2, I2], col, col_); am = .060 * np.exp(-max(0., h2 - z2) / .018); q0, q1, q2 = col_[0] * 1.25 + am, col_[1] * 1.25 + am * .98, col_[2] * 1.25 + am * .96
                    elif qz <= 0: q0 = q1 = q2 = .012
                    else: k_ = .05 + .12 * qz; q0, q1, q2 = k_ * 1.02, k_ * .99, k_ * .95
                r0 += alb * q0; r1 += alb * q1; r2 += alb * q2
                fo = py - .25; fo = 1. if fo < 0 else max(0., 1 - fo / .95) ** 2; r0 = r0 * fo + .046 * (1 - fo); r1 = r1 * fo + .0385 * (1 - fo); r2 = r2 * fo + .031 * (1 - fo)
                R[y, x, 0] += min(r0, 12.); R[y, x, 1] += min(r1, 12.); R[y, x, 2] += min(r2, 12.); AL[y, x, :] += alb; NO[y, x, 0] += N0; NO[y, x, 1] += N1; NO[y, x, 2] += N2; CO[y, x] += 1; FR[y, x] += 1. if t * zv < ZO[y, x] - .004 else 0.
            for c in range(3): R[y, x, c] /= S; AL[y, x, c] /= S; NO[y, x, c] /= S
            CO[y, x] /= S; FR[y, x] /= S
    return R, AL, NO, CO, FR
