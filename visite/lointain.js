// Le pays au-delà du relief, jusqu'à soixante kilomètres : désert de Judée, mer Morte, monts de Moab. Une nappe d'anneaux qui s'élargissent, aux couleurs du ciel (modele/beit_hamikdash_satellite.py).
import * as THREE from "three";
import { auFilDesImages } from "./fil.js";
import { matiereDuLointain } from "./matiere_de_la_ville.js";
import { texturer } from "./textures.js";
import { telecharger } from "./telechargement.js";

// Une nappe entière entourait l'œil et se traçait toujours : par secteurs, ce qu'on a dans le dos ne coûte rien.
const SECTEURS = 8, ANNEAU_DU_MILIEU = 20;

async function lire() {
  const octets = await telecharger("./lointain.bin");
  const longueur = new DataView(octets).getUint32(0, true);
  const entete = JSON.parse(new TextDecoder().decode(new Uint8Array(octets, 4, longueur)));
  const mots = new Int16Array(octets, 4 + longueur), altitudes = new Float32Array(mots.length);
  for (let k = 0, valeur = 0; k < mots.length; k++) {
    valeur = k % entete.azimuts ? valeur + mots[k] : mots[k];
    altitudes[k] = valeur * entete.pas;
  }
  return { ...entete, altitudes };
}

// Du carré du relief au cercle de l'horizon, comme dans beit_hamikdash_satellite.py.
function noeud({ azimuts, anneaux, bord, horizon }, a, k) {
  const angle = 2 * Math.PI * a / azimuts, c = Math.cos(angle), s = Math.sin(angle);
  const depart = bord / Math.max(Math.abs(c), Math.abs(s)), rayon = depart * (horizon / depart) ** (k / (anneaux - 1));
  return [rayon * c, rayon * s];
}

// Le premier anneau se pose sur le bord du relief ; ce qui les sépare s'éteint en quelques anneaux.
const RACCORD = 6;

function* nappe(plan, placeDe) {
  const { azimuts, anneaux, altitudes } = plan;
  const positions = new Float32Array(azimuts * anneaux * 3), ecarts = new Float32Array(azimuts);
  const calage = placeDe(plan.bord, plan.bord).y - altitudes[azimuts / 8];
  for (let k = 0; k < anneaux; k++) {
    for (let a = 0; a < azimuts; a++) {
      const rang = k * azimuts + a, { x, y, z } = placeDe(...noeud(plan, a, k)), haut = altitudes[rang] + calage;
      if (k === 0) ecarts[a] = y - haut;
      positions.set([x, haut + ecarts[a] * Math.max(0, 1 - k / RACCORD), z], 3 * rang);
    }
    yield;
  }
  return positions;
}

function* normalesDe({ azimuts, anneaux }, positions) {
  const normales = new Float32Array(positions.length), point = (a, k) => new THREE.Vector3().fromArray(positions, 3 * (k * azimuts + (a + azimuts) % azimuts));
  for (let k = 0; k < anneaux; k++) {
    for (let a = 0; a < azimuts; a++) {
      const autour = point(a + 1, k).sub(point(a - 1, k)), dehors = point(a, Math.min(k + 1, anneaux - 1)).sub(point(a, Math.max(k - 1, 0)));
      dehors.cross(autour).normalize().toArray(normales, 3 * (k * azimuts + a));
    }
    yield;
  }
  return normales;
}

function secteur({ azimuts, anneaux }, { positions, normales }, premier, [bas, haut]) {
  const large = azimuts / SECTEURS + 1, rangees = haut - bas + 1, geometrie = new THREE.BufferGeometry();
  const p = new Float32Array(large * rangees * 3), n = new Float32Array(p.length), uv = new Float32Array(large * rangees * 2), index = [];
  for (let j = 0; j < rangees; j++) for (let i = 0; i < large; i++) {
    const ici = j * large + i, la = 3 * ((bas + j) * azimuts + (premier + i) % azimuts);
    p.set(positions.subarray(la, la + 3), 3 * ici);
    n.set(normales.subarray(la, la + 3), 3 * ici);
    uv.set([(premier + i) / azimuts, 1 - (bas + j) / (anneaux - 1)], 2 * ici);
    if (i + 1 < large && j + 1 < rangees) index.push(ici, ici + large, ici + 1, ici + 1, ici + large, ici + large + 1);
  }
  geometrie.setAttribute("position", new THREE.BufferAttribute(p, 3));
  geometrie.setAttribute("normal", new THREE.BufferAttribute(n, 3));
  geometrie.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  geometrie.setIndex(index);
  geometrie.computeBoundingSphere();
  return geometrie;
}

/** Ajoute l'horizon à `groupe` ; `placeDe(est, nord)` rend un point de la scène, à la cote du bord du relief. */
export async function deroulerLeLointain({ groupe, placeDe }) {
  const [plan, teintes] = await Promise.all([lire(), texturer("./matieres/lointain.webp", { colorSpace: THREE.SRGBColorSpace })]);
  Object.assign(teintes, { wrapS: THREE.RepeatWrapping, anisotropy: 8 });
  const matiere = matiereDuLointain(teintes);
  await auFilDesImages((function* () {
    const positions = yield* nappe(plan, placeDe), forme = { positions, normales: yield* normalesDe(plan, positions) };
    for (let s = 0; s < SECTEURS; s++) for (const tranche of [[0, ANNEAU_DU_MILIEU], [ANNEAU_DU_MILIEU, plan.anneaux - 1]]) {
      const maillage = new THREE.Mesh(secteur(plan, forme, s * plan.azimuts / SECTEURS, tranche), matiere);
      maillage.name = `Lointain_${s}_${tranche[0]}`;
      maillage.receiveShadow = true;
      maillage.matrixAutoUpdate = false;
      maillage.raycast = () => {};
      groupe.add(maillage);
      yield;
    }
  })());
}
