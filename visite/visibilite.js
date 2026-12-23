// D'où l'œil marche, les tuiles du Temple qu'aucun regard n'atteint ne se tracent pas : leur liste est précalculée par cellule dans visibilite.json.
import { json } from "./encyclopedie.js";

// En mètres : le côté d'une cellule au sol, et la hauteur de son étage.
export const CELLULE = { cote: 3.84, etage: 2 };
// Ce dont l'œil peut s'écarter des hauteurs d'où sa cellule a été regardée.
const ECART_DE_L_OEIL = 0.3;

export const celluleDe = ({ x, y, z }) => [x / CELLULE.cote, y / CELLULE.etage, z / CELLULE.cote].map(Math.floor).join(",");

const centimetres = (metres) => Math.round(metres * 100);
// Les maillages du .glb n'ont pas de nom unique : une tuile se reconnaît à sa géométrie.
export const empreinte = (tuile) =>
  [tuile.niveaux[0].nombre, ...tuile.centre.toArray().map(centimetres), centimetres(tuile.rayon)].join(":");

// Ce qu'on voit au travers ne cache rien.
export const occulte = ({ source: { material } }) => !material.transparent && !material.alphaTest && material.depthWrite;

// Le mobilier (`mobilier` de concepts.json) se voile, mais n'a rien caché quand la carte s'est cuite.
export const estMobilier = (concepts) => ({ source }) => concepts.get(source.userData.concept)?.mobilier === true;

// Une seule tuile cuite absente, changée ou devenue transparente, et ce qu'elle cachait se verrait : rien ne se voile.
// Un meuble changé n'a pu cacher qu'un autre meuble : le mobilier ne se voile plus, l'architecture toujours.
function tuilesCuites({ tuiles, mobilier = [] }, fixes) {
  const parEmpreinte = new Map(fixes.map((tuile) => [empreinte(tuile), tuile]));
  const architecture = tuiles.map((cle) => parEmpreinte.get(cle));
  if (!architecture.every((tuile) => tuile && occulte(tuile))) return null;
  const meubles = mobilier.map((cle) => parEmpreinte.get(cle));
  return meubles.every(Boolean) ? [...architecture, ...meubles] : architecture;
}

// Entre deux sondes, une ouverture peut découvrir un toit ou une arête.
// Au changement de cellule, conserver aussi ce que voient ses voisines.
export function masquePrudent(cellules, cle) {
  const [x, y, z] = cle.split(",").map(Number);
  const masque = Uint8Array.from(atob(cellules[cle][2]), (c) => c.charCodeAt(0));
  for (const voisin of [[x - 1, y, z], [x + 1, y, z], [x, y, z - 1], [x, y, z + 1], [x, y - 1, z], [x, y + 1, z]]) {
    const cellule = cellules[voisin.join(",")];
    if (!cellule) continue;
    const octets = atob(cellule[2]);
    for (let i = 0; i < masque.length; i++) masque[i] &= octets.charCodeAt(i);
  }
  return masque;
}

export async function voilerLInvisible({ renderer, scene, camera, marche, detail, temple }) {
  const cuite = await json("./visibilite.json", false);
  const tuiles = cuite && tuilesCuites(cuite, detail.fixesSous(temple));
  if (!tuiles) return;

  let occupee = null, cellule = null;
  function celluleDeLOeil() {
    const cle = celluleDe(camera.position);
    if (cle === occupee) return cellule;
    occupee = cle;
    const [bas, haut, bits] = cuite.cellules[cle] ?? [];
    cellule = null;
    if (!bits) return null;
    const masque = masquePrudent(cuite.cellules, cle);
    const cachees = tuiles.filter((_, rang) => masque[rang >> 3] & (1 << (rang & 7)));
    cellule = { bas: bas - ECART_DE_L_OEIL, haut: haut + ECART_DE_L_OEIL, cachees };
    return cellule;
  }

  scene.onBeforeRender = (_renderer, _scene, vue) => {
    if (vue !== camera || marche.vol) return;
    const ici = celluleDeLOeil();
    if (ici && camera.position.y >= ici.bas && camera.position.y <= ici.haut) detail.voiler(ici.cachees);
  };
  const tracerLesOmbres = renderer.shadowMap.render;
  // Three dresse la liste de l'œil avant de tracer les ombres : elles, puis le miroir et les sondes, veulent le décor entier.
  renderer.shadowMap.render = (...tracees) => {
    detail.devoiler();
    tracerLesOmbres.apply(renderer.shadowMap, tracees);
  };
}
