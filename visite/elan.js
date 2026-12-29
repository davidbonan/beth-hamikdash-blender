// Un corps penche avec son élan : vers l'avant quand il part, en arrière quand il freine, vers le dedans quand il tourne.
import * as THREE from "three";

const PESANTEUR = 9.81;
const PENCHE_MAX = 0.15;           // rad
const PART_DU_CORPS = 0.6;         // le reste, les jambes le prennent
const REPONSE = 8;                 // 1/s

const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const borner = (a) => THREE.MathUtils.clamp(a, -PENCHE_MAX, PENCHE_MAX);

/** Rend `pencher(dt, vitesse, cap)` : la rotation, dans le monde, du corps autour de ses pieds. */
export function elanDe() {
  const rotation = new THREE.Quaternion(), lacet = new THREE.Quaternion(), euler = new THREE.Euler(), HAUT = new THREE.Vector3(0, 1, 0);
  let avant = 0, cote = 0, derniereVitesse = 0, dernierCap = null;

  return function pencher(dt, vitesse, cap) {
    if (dt === Infinity || dernierCap === null) avant = cote = 0;
    else if (dt > 0) {
      const part = 1 - Math.exp(-dt * REPONSE);
      avant += (borner(Math.atan((vitesse - derniereVitesse) / dt / PESANTEUR) * PART_DU_CORPS) - avant) * part;
      cote += (borner(Math.atan(vitesse * angle(cap - dernierCap) / dt / PESANTEUR) * PART_DU_CORPS) - cote) * part;
    }
    derniereVitesse = vitesse;
    dernierCap = cap;
    lacet.setFromAxisAngle(HAUT, cap);
    return rotation.setFromEuler(euler.set(avant, 0, -cote)).premultiply(lacet).multiply(lacet.invert());
  };
}
