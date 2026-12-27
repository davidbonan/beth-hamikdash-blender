// Le découpage d'un maillage en tuiles : `detail.js` les affiche, `.claude/skills/publier/ranger.mjs` range d'avance leurs triangles dans temple.glb.
// Assez de triangles pour qu'une tuile vaille son appel de dessin, assez de tuiles pour que le lointain s'allège.
const TRIANGLES_MIN = 16384;
const TUILES_MAX = 16;

export function plages(total) {
  const nombre = Math.max(TRIANGLES_MIN, Math.ceil(total / TUILES_MAX));
  return Array.from({ length: Math.ceil(total / nombre) }, (_, i) =>
    ({ debut: i * nombre, nombre: Math.min(nombre, total - i * nombre) }));
}
