// Une matière qui attend en coulisse laisse sa doublure se tracer à sa place : sa teinte, sa lumière, sa gravure et la salle qu'elle reflète, sans son grain. Sans elle, il fallait la préparer en pleine marche ou montrer un décor à trous.
import * as THREE from "three";
import { habiller } from "./matieres.js";

const doublures = new WeakMap();
// L'heure et les sondes les règlent sur la vraie, et une prise de sonde les éteint sur ce qui se trace : les deux n'en font qu'une.
const TENUES_ENSEMBLE = ["lightMapIntensity", "envMap", "envMapIntensity"];
// Son motif est toute la matière : une doublure ne montrerait qu'un drap uni.
export const estLaParokhet = ({ name }) => name === "Parokhet_tissee";

// Ce qu'on voit au travers manque moins qu'une doublure opaque ne se verrait.
const estOpaque = ({ isMeshStandardMaterial, transparent, alphaTest, depthWrite }) => isMeshStandardMaterial && !transparent && !alphaTest && depthWrite;

function doublureDe(vraie, jeux) {
  const { name, color, roughness, metalness, emissive, emissiveIntensity, side, shadowSide, lightMap, aoMap, defines, userData } = vraie;
  const doublure = new THREE.MeshStandardMaterial({ name: name.endsWith("_grave") ? "Doublure_grave" : "Doublure", color, roughness, metalness, emissive, emissiveIntensity, side, shadowSide, lightMap, aoMap });
  if ("CARTE_EN_RACINE" in defines) doublure.defines.CARTE_EN_RACINE = "";
  Object.assign(doublure.userData, { doublure: true, recoitLeFeu: userData.recoitLeFeu, sonde: userData.sonde });
  for (const cle of TENUES_ENSEMBLE) Object.defineProperty(doublure, cle, { get: () => vraie[cle], set: (valeur) => { vraie[cle] = valeur; } });
  habiller(doublure, [], jeux);
  return doublure;
}

export const estUneDoublure = (materiau) => materiau?.userData?.doublure === true;
export const estDoublee = (materiau) => doublures.has(materiau);
/** La matière qui se trace pour celle-ci : sa doublure tant qu'elle attend. */
export const quiParait = (materiau) => doublures.get(materiau) ?? materiau;

// Les seuls attributs que lit une doublure : Metal ne la prépare pas à nouveau pour les autres.
const LUS = ["position", "normal", "uv", "uv1"];
// Elles sont des centaines pour une poignée de programmes : les préparer toutes ne servait qu'à attendre.
function uneParProgramme(paires) {
  const portees = new Map();
  for (const { doublure, maillages } of paires) for (const maillage of maillages) {
    const { side, shadowSide, lightMap, aoMap, defines } = doublure;
    const sommets = LUS.map((nom) => maillage.geometry.attributes[nom]).map((lu) => lu && `${lu.itemSize}${lu.array.constructor.name}${lu.normalized}`);
    const cle = [doublure.customProgramCacheKey(), side, shadowSide, !!lightMap, !!aoMap, ...Object.keys(defines), ...sommets].join();
    if (!portees.has(cle)) portees.set(cle, Object.assign(maillage.clone(false), { material: doublure }));
  }
  return portees.values();
}

/** Une doublure à chacune de ces matières : `portees`, une par programme, à préparer, puis `entrer` les met toutes en scène. */
export function doubler(porteurs, jeux) {
  const paires = [...porteurs].filter(([materiau]) => estOpaque(materiau) && !estLaParokhet(materiau))
    .map(([materiau, maillages]) => ({ materiau, doublure: doublureDe(materiau, jeux), maillages }));
  return {
    doublees: new Set(paires.map(({ materiau }) => materiau)),
    portees: new THREE.Group().add(...uneParProgramme(paires)),
    entrer() { for (const { materiau, doublure } of paires) if (!materiau.visible) doublures.set(materiau, doublure); },
  };
}
export function congedier(materiau) {
  doublures.get(materiau)?.dispose();
  doublures.delete(materiau);
}
