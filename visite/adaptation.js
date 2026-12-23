// L'œil qui s'habitue : sous un toit il vise la lumière qu'il reçoit vraiment, et d'autant plus que le ciel se ferme autour de lui.
// La fermeture qu'il mesure sert aussi à l'air de ciel.js, qui n'a rien à rendre là où le ciel ne se voit plus.
import * as THREE from "three";

const DIRECTIONS = 48;
const RAYONS_PAR_IMAGE = 3;
const PORTEE = 40;
const OUVERTURE_FERMEE = 0.02;
const OUVERTURE_DEHORS = 0.2;
const ADAPTATION_MAX = 12;
// La luminance moyenne que l'œil cherche à retrouver sous un toit, dans le linéaire de la scène.
const CLE = 0.12;
const CONSTANTE_DE_TEMPS = 1.2;

// La demi-sphère haute, horizon compris : une salle s'éclaire par sa porte autant que par son ciel.
const directions = Array.from({ length: DIRECTIONS }, (_, i) => {
  const hauteur = (i + 0.5) / DIRECTIONS;
  const azimut = i * Math.PI * (3 - Math.sqrt(5));
  const rayon = Math.sqrt(1 - hauteur * hauteur);
  return new THREE.Vector3(Math.cos(azimut) * rayon, hauteur, Math.sin(azimut) * rayon);
});

export function adaptation(obstacles) {
  const rayon = new THREE.Raycaster();
  rayon.far = PORTEE;
  rayon.firstHitOnly = true;
  const ouverts = new Uint8Array(DIRECTIONS).fill(1);
  let suivante = 0;
  let facteur = 1;
  let fermeture = 0;
  // L'œil qui ne bouge pas a déjà sondé toutes ses directions : il n'en tire plus.
  const sondeeDepuis = new THREE.Vector3(NaN, NaN, NaN);
  let sondees = 0;
  let ouverture = 1;

  function ouvertureEn(oeil) {
    if (!oeil.equals(sondeeDepuis)) {
      sondeeDepuis.copy(oeil);
      sondees = 0;
    }
    if (sondees >= DIRECTIONS) return ouverture;
    for (let n = 0; n < RAYONS_PAR_IMAGE; n++, suivante = (suivante + 1) % DIRECTIONS) {
      rayon.set(oeil, directions[suivante]);
      ouverts[suivante] = rayon.intersectObjects(obstacles, false).length === 0 ? 1 : 0;
    }
    sondees += RAYONS_PAR_IMAGE;
    ouverture = ouverts.reduce((somme, ouvert) => somme + ouvert, 0) / DIRECTIONS;
    return ouverture;
  }

  function tendreVers(voulu, dt) {
    facteur += (voulu - facteur) * (1 - Math.exp(-dt / CONSTANTE_DE_TEMPS));
    return facteur;
  }

  return {
    get facteur() { return facteur; },
    // 0 à ciel ouvert, 1 sous un toit : relevée à chaque image, quoi que l'exposition en fasse ensuite.
    get fermeture() { return fermeture; },
    mesurer(oeil) {
      fermeture = 1 - THREE.MathUtils.smoothstep(ouvertureEn(oeil), OUVERTURE_FERMEE, OUVERTURE_DEHORS);
      return fermeture;
    },
    // `retenue` 0 à 1 : la part de l'adaptation que l'œil garde pour un lieu réglé sans elle, dont il approche.
    accorder(dt, luminance, retenue = 0) {
      if (luminance === null) return facteur;
      const voulu = THREE.MathUtils.clamp(CLE / luminance, 1, ADAPTATION_MAX);
      return tendreVers(voulu ** (fermeture * (1 - retenue)), dt);
    },
    relacher: (dt) => tendreVers(1, dt),
  };
}
