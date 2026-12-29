// La lumière du lieu partout où le compagnon marche : les sondes de modele/beit_hamikdash_sondes_du_sol.py, une par cellule de visibilite.js.
import * as THREE from "three";
import { json } from "./encyclopedie.js";
import { CELLULE } from "./visibilite.js";

const FACES = 6;
const VOISINES = [[0, 0], [1, 0], [0, 1], [1, 1]];

async function lireLesSondes() {
  const { cote, plafond, cellules, recu } = await json("./lumiere_du_sol.json");
  const rangs = new Map(cellules.split(" ").map((cle, rang) => [cle, rang]));
  const octets = Uint8Array.from(atob(recu), (c) => c.charCodeAt(0));
  const canal = (rang, k) => (octets[rang * FACES * 3 + k] / 255) ** 2 * plafond;

  // Un sol au ras de deux étages de cellules peut n'être connu que de l'un.
  const rangEn = (i, etage, k) => rangs.get(`${i},${etage},${k}`) ?? rangs.get(`${i},${etage - 1},${k}`) ?? rangs.get(`${i},${etage + 1},${k}`);

  const somme = Array.from({ length: FACES }, () => new THREE.Vector3());
  // Les quatre cellules autour de l'œil, chacune selon sa distance ; celles d'un mur n'ont pas de sonde. null : aucune.
  return function lireEn({ x, y, z }) {
    const u = x / cote - 0.5, w = z / cote - 0.5, etage = Math.floor(y / CELLULE.etage);
    const i = Math.floor(u), k = Math.floor(w);
    let total = 0;
    for (const face of somme) face.set(0, 0, 0);
    for (const [di, dk] of VOISINES) {
      const rang = rangEn(i + di, etage, k + dk);
      const part = Math.abs(1 - di - (u - i)) * Math.abs(1 - dk - (w - k));
      if (rang === undefined || part === 0) continue;
      total += part;
      somme.forEach((face, f) => { face.x += part * canal(rang, f * 3); face.y += part * canal(rang, f * 3 + 1); face.z += part * canal(rang, f * 3 + 2); });
    }
    if (total === 0) return null;
    for (const face of somme) face.divideScalar(total);
    return somme;
  };
}

let lues = null;
/** Rend `lireEn(point)` : les six faces de la lumière reçue là, à recopier aussitôt, ou null. */
export const lumiereDuSol = () => (lues ??= lireLesSondes());
