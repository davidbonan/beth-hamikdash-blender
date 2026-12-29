// Le premier tracé d'une matière retient l'affichage un dixième de seconde, et Safari sert tous ses contextes WebGL d'une seule file : un ouvrier n'y change rien.
// Devant une image qui ne bouge pas, il passe inaperçu.
import { laisserPeindre } from "./fil.js";

const ARRET_MS = 250;
// Par image, en mètres et en cosinus : au-dessous, l'œil finit de se poser et rien ne paraît bouger.
const ECART_VISIBLE = 2e-3;
let dernierGeste = 0;
export const noterUnGeste = () => { dernierGeste = performance.now(); };

/** Rend de quoi relever, à chaque image, si la vue de `camera` a bougé depuis la précédente. */
export function guetterLesGestes(camera) {
  const vue = camera.matrixWorld.clone();
  return () => {
    if (camera.matrixWorld.elements.some((e, i) => Math.abs(e - vue.elements[i]) > ECART_VISIBLE)) noterUnGeste();
    vue.copy(camera.matrixWorld);
  };
}

/** Attend que l'image se pose, `patience` ms au plus : qui ne s'arrête jamais verrait un décor à trous. */
export async function accalmie(patience) {
  const limite = performance.now() + patience;
  while (performance.now() < limite && performance.now() - dernierGeste < ARRET_MS) await laisserPeindre();
}
