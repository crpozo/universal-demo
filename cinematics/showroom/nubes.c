// Mar de nubes visto desde la isla del showroom: panorama equirectangular trazado por volumen.
//   cc -O3 -march=native -ffast-math -fopenmp nubes.c -lm -o nubes && ./nubes dia|noche ancho salida.ppm
//   ./nubes portada ancho salida.ppm       el mismo cielo en perspectiva, 2:1, para el fondo de la portada
// Y arriba. El techo de las nubes queda bajo la isla; hay torres sueltas a lo lejos. El sol y la luna usan la dirección de isla.py.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
typedef struct { float x, y, z; } V;
static inline V v(float x, float y, float z) { return (V){x, y, z}; }
static inline V mas(V a, V b, float k) { return v(a.x + b.x * k, a.y + b.y * k, a.z + b.z * k); }
static inline float pt(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ss(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline V norma(V a) { float l = 1 / sqrtf(pt(a, a)); return v(a.x * l, a.y * l, a.z * l); }
#define N 128
static float R[N * N * N];
static inline float rr(int x, int y, int z) { return R[(x & 127) + ((y & 127) << 7) + ((z & 127) << 14)]; }
static float ruido(float x, float y, float z) {
  float fx = floorf(x), fy = floorf(y), fz = floorf(z); int i = (int)fx, j = (int)fy, k = (int)fz; x -= fx; y -= fy; z -= fz; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z);
  #define L(a, b, t) ((a) + ((b) - (a)) * (t))
  return L(L(L(rr(i, j, k), rr(i + 1, j, k), x), L(rr(i, j + 1, k), rr(i + 1, j + 1, k), x), y), L(L(rr(i, j, k + 1), rr(i + 1, j, k + 1), x), L(rr(i, j + 1, k + 1), rr(i + 1, j + 1, k + 1), x), y), z);
}
// ruido celular invertido: bultos redondos, como la coliflor de un cúmulo
static float bultos(float x, float y, float z) {
  int i = (int)floorf(x), j = (int)floorf(y), k = (int)floorf(z); float m = 9; x -= i; y -= j; z -= k;
  for (int c = -1; c < 2; c++) for (int b = -1; b < 2; b++) for (int a = -1; a < 2; a++) { int X = i + a, Y = j + b, Z = k + c; float dx = a + rr(X, Y, Z) - x, dy = b + rr(X + 37, Y + 17, Z + 59) - y, dz = c + rr(X + 83, Y + 71, Z + 11) - z, d = dx * dx + dy * dy + dz * dz; if (d < m) m = d; }
  return 1 - fminf(sqrtf(m), 1);
}
static float densidad(V p, int oct) {                                    // metros
  float d2 = sqrtf(p.x * p.x + p.z * p.z);
  float g = ruido(p.x / 520 + 9.3f, 3.1f, p.z / 520 + 4.7f), g2 = ruido(p.x / 210 + 31, 7.7f, p.z / 210 + 13), torre = ss(.60f, .86f, g) * ss(500, 1300, d2);
  float techo = -46 + (g - .5f) * 40 + (g2 - .5f) * 44 + torre * (150 + 130 * g2) , base = -190;
  float h = (techo - p.y) / (30 + 60 * torre); if (h < -1.05f || p.y < base) return 0;
  float w1 = ruido(p.x / 64, p.y / 64, p.z / 64), x = p.x + 26 * w1, y = p.y, z = p.z + 26 * (1 - w1), f = .60f * bultos(x / 92, y / 82, z / 92); if (oct > 2) f += .26f * bultos(x / 37 + 5, y / 34, z / 37); if (oct > 3) f += .13f * bultos(x / 15.5f + 9, y / 15, z / 15.5f); if (oct > 4) f += .07f * bultos(x / 6.4f, y / 6.4f, z / 6.4f + 3);
  f /= oct > 4 ? 1.06f : oct > 3 ? .99f : oct > 2 ? .86f : .60f; return cl((h + (f - .52f) * 3.1f) * 1.5f, 0, 1);
}
int main(int c, char **a) {
  int noche = c > 1 && !strcmp(a[1], "noche"), plana = c > 1 && !strcmp(a[1], "portada"), W = c > 2 ? atoi(a[2]) : 1024, Hh = W / 2; unsigned s = 77; for (int i = 0; i < N * N * N; i++) { s = s * 1664525u + 1013904223u; R[i] = (s >> 8) / 16777216.f; }
  V sol = norma(noche ? v(-.52f, .46f, -.72f) : v(.62f, .60f, .50f));
  float *im = malloc(sizeof(float) * 3 * W * Hh);
  V kz = noche ? v(.012f, .026f, .075f) : v(.075f, .24f, .64f), kh = noche ? v(.075f, .125f, .24f) : v(.62f, .78f, .97f), ks = noche ? v(.42f, .54f, .80f) : v(1.42f, 1.27f, 1.08f), ka = noche ? v(.022f, .040f, .092f) : v(.235f, .335f, .52f);
  #pragma omp parallel for schedule(dynamic, 4)
  for (int j = 0; j < Hh; j++) for (int i = 0; i < W; i++) {
    float th = ((i + .5f) / W) * 6.2831853f, ph = (.5f - (j + .5f) / Hh) * 3.14159265f; V d = v(sinf(th) * cosf(ph), sinf(ph), -cosf(th) * cosf(ph)), o = v(0, 6, 0);
    if (plana) { float x = ((i + .5f) / W * 2 - 1) * .92f, y = (1 - (j + .5f) / Hh * 2) * .46f, g = -.62f, e = .055f; V q = norma(v(x, y, -1)); d = norma(v(q.x * cosf(g) - q.z * sinf(g), q.y + e, q.x * sinf(g) + q.z * cosf(g))); }
    float alto = cl(d.y, 0, 1), t0 = powf(1 - alto, 3.6f), mu = pt(d, sol); V C = v(kz.x + (kh.x - kz.x) * t0, kz.y + (kh.y - kz.y) * t0, kz.z + (kh.z - kz.z) * t0);
    float halo = noche ? .30f * powf(cl(mu, 0, 1), 60) + .06f * powf(cl(mu, 0, 1), 8) : .42f * powf(cl(mu, 0, 1), 90) + .16f * powf(cl(mu, 0, 1), 7); C = mas(C, ks, halo);
    float disco = noche ? ss(.99925f, .99950f, mu) : ss(.99965f, .9999f, mu); C = mas(C, noche ? v(.92f, .95f, 1) : v(6, 5.6f, 5), disco * (noche ? .85f + .15f * ruido(d.x * 160, d.y * 160, d.z * 160) : 1));
    if (noche && d.y > 0) { V q = v(d.x * 190, d.y * 190, d.z * 190); float n = rr((int)floorf(q.x) + 500, (int)floorf(q.y) + 500, (int)floorf(q.z) + 500); if (n > .9955f) { float fx = q.x - floorf(q.x) - .5f, fy = q.y - floorf(q.y) - .5f, fz = q.z - floorf(q.z) - .5f; float b = expf(-(fx * fx + fy * fy + fz * fz) * 26) * (n - .9955f) * 220 * ss(.02f, .25f, d.y); C = mas(C, v(.8f, .9f, 1), b); } }
    // cirros muy tenues en lo alto
    if (d.y > .03f) { float k = 900 / d.y, x = d.x * k, z = d.z * k, f = 0, am = .5f, e = 1 / 760.f; for (int q = 0; q < 6; q++) { f += am * ruido(x * e + z * e * .25f + 3, q * 9.f, z * e * 2.6f); am *= .5f; e *= 2.1f; } float m = ss(.50f, .86f, f) * ss(.05f, .35f, d.y) * (noche ? .10f : .50f); C = v(C.x + (ks.x * .74f - C.x) * m, C.y + (ks.y * .78f - C.y) * m, C.z + (ks.z * .84f - C.z) * m); }
    // volumen: de y=250 a y=-190
    float ta = 0, tb = 9000; if (d.y > 1e-4f) tb = (250 - o.y) / d.y; else if (d.y < -1e-4f) { ta = 0; tb = (-190 - o.y) / d.y; } tb = fminf(tb, 9000); ta = 20;
    float T = 1; V S = v(0, 0, 0); float fase = .74f + .62f * powf(cl(mu * .5f + .5f, 0, 1), 6), az = rr(i * 7 + j * 3, j * 5, i ^ j), t = ta + 6 * az;
    while (t < tb && T > .012f) {
      float dt = cl(t * .010f, 2.6f, 34); V p = mas(o, d, t); float q = densidad(p, t < 700 ? 5 : t < 2200 ? 4 : 3);
      if (q > .004f) {
        float k = q * .085f, od = 0; for (int m = 0; m < 5; m++) { float l = 5 * powf(2.0f, m); od += densidad(mas(p, sol, l), 3) * l * .8f; }
        float b = .72f * expf(-od * .085f) + .28f * expf(-od * .016f), polvo = 1 - .55f * expf(-q * 5.5f), alta = ss(-120, 60, p.y);
        V L = v(ks.x * b * polvo * fase + ka.x * (.42f + .74f * alta), ks.y * b * polvo * fase + ka.y * (.42f + .74f * alta), ks.z * b * polvo * fase + ka.z * (.42f + .74f * alta));
        float ab = 1 - expf(-k * dt), lejos = 1 - expf(-t / 3600); L = v(L.x + (kh.x * 1.02f - L.x) * lejos, L.y + (kh.y * 1.02f - L.y) * lejos, L.z + (kh.z * 1.02f - L.z) * lejos);
        S = mas(S, L, T * ab); T *= 1 - ab;
      } else dt *= 1.25f;
      t += dt * (.92f + .16f * az);
    }
    C = v(S.x + C.x * T, S.y + C.y * T, S.z + C.z * T); if (d.y < 0 && T > .01f) { float l = T * .9f; C = v(C.x * (1 - l) + kh.x * l * .9f, C.y * (1 - l) + kh.y * l * .9f, C.z * (1 - l) + kh.z * l * .9f); }
    float *q = im + 3 * (j * W + i); q[0] = C.x; q[1] = C.y; q[2] = C.z;
  }
  FILE *f = fopen(a[3], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, Hh);
  for (int i = 0; i < W * Hh * 3; i++) { float x = im[i]; x = x > .72f ? .72f + .28f * (1 - expf(-(x - .72f) / .40f)) : x; x = x <= .0031308f ? 12.92f * x : 1.055f * powf(x, 1 / 2.4f) - .055f; int r = rand() & 255; fputc((int)cl(x * 255 + r / 256.f, 0, 255), f); }
  fclose(f); return 0;
}
