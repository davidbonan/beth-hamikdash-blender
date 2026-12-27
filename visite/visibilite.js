// D'où l'œil marche, les tuiles du Temple et de la ville qu'aucun regard n'atteint ne se tracent pas : leur liste est précalculée par cellule dans visibilite.json et visibilite_ville.json.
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

// `objets` au rang où la carte les a cuits ; rend, d'un œil, ceux qu'il ne peut pas voir.
function cachesDepuis({ cellules }, objets) {
  let occupee = null, cellule = null;
  function celluleDeLOeil(oeil) {
    const cle = celluleDe(oeil);
    if (cle === occupee) return cellule;
    occupee = cle;
    const [bas, haut, bits] = cellules[cle] ?? [];
    cellule = null;
    if (!bits) return null;
    const masque = masquePrudent(cellules, cle);
    const cachees = objets.filter((_, rang) => masque[rang >> 3] & (1 << (rang & 7)));
    cellule = { bas: bas - ECART_DE_L_OEIL, haut: haut + ECART_DE_L_OEIL, cachees };
    return cellule;
  }
  return (oeil) => {
    const ici = celluleDeLOeil(oeil);
    return ici && oeil.y >= ici.bas && oeil.y <= ici.haut ? ici.cachees : [];
  };
}

// Les morceaux de ville que la carte connaît : ses terrains, ses maisons, ses bois, les menus objets de ses toits, et l'horizon.
export const morceauxDeVille = (groupe) => groupe.children.filter(({ name }) => /^(Relief|Ville|Bois|Lointain)_/.test(name));

async function voilerLaVille(groupe) {
  const cuite = await json("./visibilite_ville.json", false);
  const parNom = new Map(morceauxDeVille(groupe).map((morceau) => [morceau.name, morceau]));
  // Un profil sans menus objets n'en a pas à voiler ; un morceau que la carte ne connaît pas se trace toujours.
  return cuite ? cachesDepuis(cuite, cuite.morceaux.map((nom) => parNom.get(nom))) : () => [];
}

/** Rend `accueillirLaVille(groupe)`, à appeler quand elle entre en scène. */
export async function voilerLInvisible({ renderer, scene, camera, marche, detail, temple }) {
  const cuite = await json("./visibilite.json", false);
  const tuiles = cuite && tuilesCuites(cuite, detail.fixesSous(temple));
  const tuilesCachees = tuiles ? cachesDepuis(cuite, tuiles) : () => [];
  let morceauxCaches = () => [], voiles = [];

  scene.onBeforeRender = (_renderer, _scene, vue) => {
    if (vue !== camera || marche.vol) return;
    detail.voiler(tuilesCachees(camera.position));
    voiles = morceauxCaches(camera.position).filter((morceau) => morceau?.visible);
    for (const morceau of voiles) morceau.visible = false;
  };
  const tracerLesOmbres = renderer.shadowMap.render;
  // Three dresse la liste de l'œil avant de tracer les ombres : elles, puis le miroir et les sondes, veulent le décor entier.
  renderer.shadowMap.render = (...tracees) => {
    detail.devoiler();
    for (const morceau of voiles) morceau.visible = true;
    voiles = [];
    tracerLesOmbres.apply(renderer.shadowMap, tracees);
  };
  return async (groupe) => { morceauxCaches = await voilerLaVille(groupe); };
}
