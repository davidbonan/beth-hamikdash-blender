// La tête mène : elle se tourne vers où l'on va avant que les épaules ne suivent.
import * as THREE from "three";

const COU = /^neck_01(_\d+)?$/, TETE = /^head(_\d+)?$/;
const PART_DU_COU = 0.4;
const TOUR_MAX = 0.95;             // rad : au-delà, il faudrait les épaules
const DANS_LE_DOS = 2.3;           // rad : ce qui est derrière lui ne se regarde pas
const REPONSE = 7;                 // 1/s

/** Rend `regarder(dt, ecart)`, à appeler après la démarche ; `ecart` : le tour, en radians, de son cap à ce qu'il regarde. */
export function regardDe(figure) {
  const os = { cou: null, tete: null }, HAUT = new THREE.Vector3(0, 1, 0);
  figure.traverse((o) => { if (COU.test(o.name)) os.cou ??= o; else if (TETE.test(o.name)) os.tete ??= o; });
  const parent = new THREE.Quaternion(), tour = new THREE.Quaternion();
  let angle = 0;

  function tourner(un, part) {
    un.parent.getWorldQuaternion(parent);
    un.quaternion.premultiply(parent).premultiply(tour.setFromAxisAngle(HAUT, angle * part)).premultiply(parent.invert());
  }

  return function regarder(dt, ecart) {
    const vers = Math.atan2(Math.sin(ecart), Math.cos(ecart));
    const voulu = Math.abs(vers) > DANS_LE_DOS ? 0 : THREE.MathUtils.clamp(vers, -TOUR_MAX, TOUR_MAX);
    angle += (voulu - angle) * (1 - Math.exp(-dt * REPONSE));
    tourner(os.cou, PART_DU_COU);
    tourner(os.tete, 1 - PART_DU_COU);
  };
}
