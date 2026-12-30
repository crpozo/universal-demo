// Dónde está cada visitante: [persona, estación, a la derecha, hacia adentro, gesto].
export const GENTE = [['ana', 0, 1.7, 3.5, 'Idle'], ['kenji', 1, 1.5, 4.4, 'Talk'], ['sofia', 1, 2.75, 4.75, 'Idle'], ['nadia', 3, 1.6, 4.0, 'Talk'], ['tomas', 4, 1.7, 3.7, 'Idle'], ['luis', 5, 1.5, 4.0, 'Talk']];
/** Posición y giro: mira la pieza de su estación, salvo Kenji y Sofía, que conversan. */
export function lugar([n, k, t, s], d) {
  const e = d.estaciones[k], en = (a, b) => [e.muro[0] + e.n[0] * a + e.t[0] * b, e.muro[1] + e.n[1] * a + e.t[1] * b], [x, z] = en(s, t + 3), m = n === 'kenji' ? en(4.75, 5.75) : n === 'sofia' ? en(4.4, 4.5) : e.podio; return [x, z, Math.atan2(m[0] - x, m[1] - z)];
}
