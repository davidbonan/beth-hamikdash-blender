// L'œil qui s'habitue, à la clarté et à la couleur : sous un toit il vise la lumière qu'il reçoit vraiment, et d'autant plus que le ciel se ferme autour de lui ; dehors, l'ombre d'une cour l'ouvre à peine.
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
// Dehors, une cour mi-ombre mi-soleil rend 0,28 : au-dessous l'œil s'ouvre, d'un demi-diaphragme au plus — la nuit doit rester la nuit.
const CLE_DEHORS = 0.28;
const PART_DEHORS = 0.7;
const ADAPTATION_DEHORS_MAX = 1.45;
const CONSTANTE_DE_TEMPS = 1.2;
// Le meleke au soleil du matin, rapports en linéaire : la couleur que l'œil cherche à rendre à la pierre d'une salle, à demi seulement — une lampe reste chaude.
const PIERRE_AU_JOUR = { rougeSurVert: 1.24, bleuSurVert: 0.73 };
const PART_DE_LA_COULEUR = 0.55;
const GAIN_MAX = 1.8;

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
  const blanc = new THREE.Vector3(1, 1, 1), blancVoulu = new THREE.Vector3();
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

  // Le vert ne bouge pas, puis l'ensemble se remet à la clarté mesurée : la couleur change, pas l'exposition.
  function blancSous({ rougeSurVert, bleuSurVert }, part) {
    const gain = (voulu, mesure) => THREE.MathUtils.clamp((voulu / mesure) ** part, 1 / GAIN_MAX, GAIN_MAX);
    const rouge = gain(PIERRE_AU_JOUR.rougeSurVert, rougeSurVert), bleu = gain(PIERRE_AU_JOUR.bleuSurVert, bleuSurVert);
    const clarte = (r, b) => 0.2126 * r + 0.7152 + 0.0722 * b;
    return blancVoulu.set(rouge, 1, bleu).multiplyScalar(clarte(rougeSurVert, bleuSurVert) / clarte(rougeSurVert * rouge, bleuSurVert * bleu));
  }

  const seFaireAuBlanc = (voulu, dt) => blanc.lerp(voulu, 1 - Math.exp(-dt / CONSTANTE_DE_TEMPS));

  return {
    blanc,
    get facteur() { return facteur; },
    // 0 à ciel ouvert, 1 sous un toit : relevée à chaque image, quoi que l'exposition en fasse ensuite.
    get fermeture() { return fermeture; },
    mesurer(oeil) {
      fermeture = 1 - THREE.MathUtils.smoothstep(ouvertureEn(oeil), OUVERTURE_FERMEE, OUVERTURE_DEHORS);
      return fermeture;
    },
    // `retenue` 0 à 1 : la part de l'adaptation que l'œil garde pour un lieu réglé sans elle, dont il approche.
    accorder(dt, mesure, retenue = 0) {
      if (!mesure) return facteur;
      const sousUnToit = THREE.MathUtils.clamp(CLE / mesure.luminance, 1, ADAPTATION_MAX);
      const dehors = THREE.MathUtils.clamp((CLE_DEHORS / mesure.luminance) ** PART_DEHORS, 1, ADAPTATION_DEHORS_MAX);
      seFaireAuBlanc(blancSous(mesure, PART_DE_LA_COULEUR * fermeture * (1 - retenue)), dt);
      return tendreVers((sousUnToit ** fermeture * dehors ** (1 - fermeture)) ** (1 - retenue), dt);
    },
    relacher(dt) {
      seFaireAuBlanc(blancVoulu.set(1, 1, 1), dt);
      return tendreVers(1, dt);
    },
  };
}
