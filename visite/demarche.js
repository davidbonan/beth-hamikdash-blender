// L'attente, le pas, la course d'un cohen de marcheur.glb : ses jambes suivent la distance parcourue, pas l'horloge, et sa foulée s'allonge avec l'allure.
import * as THREE from "three";

// Chaque clip comme l'écrit modele/figurants/demarche.py : m/s, m par cycle, part du cycle où un pied porte, m devant la hanche où il se pose.
const ALLURES = [
  { nom: "attente", vitesse: 0, foulee: 0, appui: 0.62, pose: 0.1 },
  { nom: "flanerie", vitesse: 0.9, foulee: 1.12, appui: 0.62, pose: 0.355 },
  { nom: "pas", vitesse: 2.0, foulee: 1.65, appui: 0.56, pose: 0.443 },
  { nom: "trot", vitesse: 3.0, foulee: 2.15, appui: 0.36, pose: 0.345 },
  { nom: "course", vitesse: 4.8, foulee: 3.2, appui: 0.265, pose: 0.408 },
];
export const IMMOBILE = 0.12;      // m/s
const CHANGEMENT_D_ALLURE = 11;
export const FOULEE_DES_DEGRES = 0.48;   // m : une demi-ama de giron par pied
const PREMIER_PAS = 0.7;           // m : parti de l'arrêt, il ne piétine pas
const AMPLEUR_DES_DEGRES = 2.2;    // les bras et le buste balancent comme d'un pas plus long que le giron
const DEPART = 0.67;               // du cycle : le pied gauche se lève, le droit porte sous le corps

// L'allure dont la foulée a cette longueur : dans un escalier, c'est le giron qui la donne, et la cadence suit.
function allureDeFoulee(foulee) {
  const k = ALLURES.findIndex((vive) => vive.foulee >= foulee);
  if (k < 1) return Infinity;
  const lente = ALLURES[k - 1], vive = ALLURES[k];
  return THREE.MathUtils.mapLinear(foulee, lente.foulee, vive.foulee, lente.vitesse, vive.vitesse);
}

function melange(vitesse) {
  const k = Math.min(ALLURES.findLastIndex((allure) => allure.vitesse <= vitesse), ALLURES.length - 2), lente = ALLURES[k], vive = ALLURES[k + 1];
  const part = Math.min((vitesse - lente.vitesse) / (vive.vitesse - lente.vitesse), 1);
  return { k, part, mesures: Object.fromEntries(["foulee", "appui", "pose"].map((mesure) => [mesure, THREE.MathUtils.lerp(lente[mesure], vive[mesure], part)])) };
}

/** Un corps qui n'a qu'un clip, écrit à `vitesseDuClip` : `avancer(dt, vitesse)` rend le pas en cours, comme `demarcheDe`. */
export function pasDe(melangeur, clip, vitesseDuClip, avance = 0) {
  const action = melangeur.clipAction(clip).play(), pas = { cycle: avance, immobile: false, ...melange(vitesseDuClip).mesures };
  action.timeScale = 0;
  return function avancer(dt, vitesse) {
    pas.immobile = vitesse < IMMOBILE;
    pas.cycle = (pas.cycle + vitesse * dt / pas.foulee) % 1;
    action.time = pas.cycle * clip.duration;
    melangeur.update(dt);
    return pas;
  };
}

/** `avancer(dt, vitesse, fouleeMax)` rend le pas en cours, que visite/appuis.js pose sur le dallage ; `avance` décale son cycle, pour que deux voisins n'aillent pas du même pied. */
export function demarcheDe(melangeur, animations, avance = 0) {
  const actions = ALLURES.map(({ nom }) => melangeur.clipAction(THREE.AnimationClip.findByName(animations, nom)).play());
  const [attente, ...enMarche] = actions;
  for (const action of enMarche) action.timeScale = 0;
  attente.time = avance * attente.getClip().duration;
  let allure = 0;
  const pas = { cycle: avance, foulee: 0, appui: 0, pose: 0, immobile: true };

  // Deux allures voisines se mêlent, et leurs foulées dans la même proportion : le pied qui porte reste où il est.
  function melerLesAllures() {
    const { k, part, mesures } = melange(allure);
    actions.forEach((action, i) => action.setEffectiveWeight(i === k ? 1 - part : i === k + 1 ? part : 0));
    Object.assign(pas, mesures);
  }

  return function avancer(dt, vitesse, fouleeMax = Infinity) {
    if (pas.immobile && vitesse >= IMMOBILE) pas.cycle = (avance + DEPART) % 1;
    allure += (Math.min(vitesse, allureDeFoulee(fouleeMax * AMPLEUR_DES_DEGRES)) - allure) * (1 - Math.exp(-dt * CHANGEMENT_D_ALLURE));
    pas.immobile = vitesse < IMMOBILE;
    melerLesAllures();
    const court = Math.min(fouleeMax / pas.foulee, 1);
    if (court < 1) Object.assign(pas, { foulee: pas.foulee * court, pose: pas.pose * court });
    pas.cycle = (pas.cycle + vitesse * dt / Math.max(pas.foulee, Math.min(PREMIER_PAS, fouleeMax))) % 1;
    for (const action of enMarche) action.time = pas.cycle * action.getClip().duration;
    melangeur.update(dt);
    return pas;
  };
}
