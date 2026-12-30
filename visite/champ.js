// Le champ de la visite : serré à la marche, où le Temple prend sa taille, il s'ouvre dans la course et le vol rapide, où l'image file.
import * as THREE from "three";

const { clamp, damp, degToRad, lerp, radToDeg } = THREE.MathUtils;

// Fixé à l'horizontale : à la verticale, un téléphone debout verrait par une paille ; borné, il ne tourne pas au fisheye.
const A_LA_MARCHE = { horizontal: 84, vertical: [43, 74] };   // 20 mm, et 24 mm debout
const A_LA_COURSE = { horizontal: 94, vertical: [50, 80] };   // 17 mm, et 21 mm debout
const OUVERTURE = 3, RESSERREMENT = 5;   // réponse, par seconde
// La fin de l'approche ne se voit plus, et retarderait l'image posée.
const ARRIVE = 0.002;

const sansElan = matchMedia("(prefers-reduced-motion: reduce)");

function verticalDe({ horizontal, vertical }, aspect) {
  return clamp(radToDeg(2 * Math.atan(Math.tan(degToRad(horizontal) / 2) / aspect)), ...vertical);
}

export function champDe(camera) {
  // `elan` suit `meneur`, qui suit la course : l'ouverture part et arrive sans à-coup.
  let meneur = 0, elan = 0;

  function ouvrir() {
    camera.fov = lerp(verticalDe(A_LA_MARCHE, camera.aspect), verticalDe(A_LA_COURSE, camera.aspect), elan);
    camera.updateProjectionMatrix();
  }

  return {
    cadrer(aspect) {
      camera.aspect = aspect;
      ouvrir();
    },
    /** `course` : 0 au pas, 1 à pleine course. */
    suivre(dt, course) {
      const vise = sansElan.matches ? 0 : course;
      if (elan === vise && meneur === vise) return;
      const reponse = vise > elan ? OUVERTURE : RESSERREMENT;
      meneur = damp(meneur, vise, reponse, dt);
      elan = damp(elan, meneur, reponse, dt);
      if (Math.max(Math.abs(elan - vise), Math.abs(meneur - vise)) < ARRIVE) elan = meneur = vise;
      ouvrir();
    },
    /** L'objectif du visiteur arrêté : une vue se cadre pour lui, même demandée en pleine course. */
    get aLArret() {
      return { fov: verticalDe(A_LA_MARCHE, camera.aspect), aspect: camera.aspect, near: camera.near };
    },
  };
}
