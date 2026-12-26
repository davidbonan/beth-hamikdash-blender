// Quelques passants dans les rues de la vieille ville. La place de chacun ne dépend que de l'heure qu'il est : seuls les plus proches du visiteur prennent corps.
import * as THREE from "three";
import { clone } from "three/addons/utils/SkeletonUtils.js";
import { eclairerEnMarche } from "./lumiere_des_figurants.js";
import { FENETRES_ALLUMEES, LANTERNES } from "./matiere_de_la_ville.js";
import { CUITE_DU_MOMENT } from "./matieres.js";

const PORTEE = 70, PORTEE_DU_CHARGEMENT = 130;      // m
const UN_PASSANT_TOUS_LES = 22;                     // m de rue
const VITESSE_DU_PAS = 1.25;                        // m/s, comme dans compagnon.js : à une autre cadence le pied glisserait
const DEMI_TOUR = 5, DEPORT = 0.35, TROP_PRES = 0.9;
const RELEVE = 0.5;                                 // s entre deux choix de ceux qui prennent corps
// Ce qu'une rue étroite laisse du ciel à qui y marche : +x -x +y -y +z -z.
const LUMIERE_DE_LA_RUE = [[0.62, 0.58, 0.52], [0.62, 0.58, 0.52], [1.15, 1.12, 1.08], [0.34, 0.31, 0.27], [0.62, 0.58, 0.52], [0.62, 0.58, 0.52]];

const part = (n) => { const s = Math.sin(n * 127.1) * 43758.5453; return s - Math.floor(s); };

function rueDe(trajet) {
  const points = [], abscisses = [0];
  for (let i = 0; i < trajet.length; i += 2) points.push(new THREE.Vector2(trajet[i] / 100, trajet[i + 1] / 100));
  for (let i = 1; i < points.length; i++) abscisses.push(abscisses[i - 1] + points[i].distanceTo(points[i - 1]));
  return { points, abscisses, longueur: abscisses.at(-1) };
}

// Va et vient : `s` dans l'aller puis dans le retour, `sens` 1 ou -1.
function placeSur({ points, abscisses, longueur }, chemin, place) {
  const tour = chemin % (2 * longueur), sens = tour < longueur ? 1 : -1, s = sens > 0 ? tour : 2 * longueur - tour;
  let i = 1;
  while (i < abscisses.length - 1 && abscisses[i] < s) i++;
  const a = points[i - 1], b = points[i], t = (s - abscisses[i - 1]) / (abscisses[i] - abscisses[i - 1]);
  const dx = (b.x - a.x) * sens, dz = (b.y - a.y) * sens, d = Math.hypot(dx, dz);
  // Chacun tient sa droite : deux qui se croisent ne se traversent pas.
  place.x = a.x + (b.x - a.x) * t - dz / d * DEPORT;
  place.z = a.y + (b.y - a.y) * t + dx / d * DEPORT;
  place.cap = Math.atan2(dx, dz);
}

const FACES = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]].map((axe) => new THREE.Vector3(...axe));
const FLAMME = new THREE.Vector3(1, 0.62, 0.30), vers = new THREE.Vector3();
const FORCE_D_UNE_LANTERNE = 1.6 * Math.PI, POITRINE = 1.2;

// La rue, et la nuit ses lanternes : la même décroissance que `lueurDesLanternes`, ramenée à ce que le nuanceur multiplie par la lumière du moment.
function eclairer(recu, pieds) {
  recu.forEach((face, f) => face.set(...LUMIERE_DE_LA_RUE[f]));
  const nuit = FENETRES_ALLUMEES.value;
  if (nuit <= 0) return;
  for (const lanterne of LANTERNES.value) {
    if (lanterne.w <= 0) continue;
    vers.set(lanterne.x - pieds.x, lanterne.y - pieds.y - POITRINE, lanterne.z - pieds.z);
    const d2 = vers.lengthSq(), eclat = nuit * lanterne.w * FORCE_D_UNE_LANTERNE / (0.6 + d2) * Math.exp(-d2 * 0.012) / Math.max(CUITE_DU_MOMENT.value, 1e-3);
    vers.normalize();
    recu.forEach((face, f) => face.addScaledVector(FLAMME, eclat * (0.25 + 0.75 * Math.max(FACES[f].dot(vers), 0))));
  }
}

/** `corps` : combien prennent corps à la fois. Rend `suivre(dt, oeil)`, et ne télécharge les passants qu'à l'approche de la ville. */
export function passantsDeLaVille({ groupe, trajets, solEn, corps: nombre, descendre, preparer }) {
  const rues = trajets.map(rueDe);
  const passants = rues.flatMap((rue, r) => {
    const nombreux = Math.ceil(rue.longueur / UN_PASSANT_TOUS_LES);
    return Array.from({ length: nombreux }, (_, k) => {
      const graine = r * 31 + k;
      return { rue, depart: (k + 0.6 * part(graine)) / nombreux * 2 * rue.longueur, taille: 0.95 + 0.1 * part(graine + 0.5), sorte: graine, x: 0, z: 0, cap: 0, loin: 0, corps: null };
    });
  });
  let troupe = null, descente = null, heure = 0, depuisLaReleve = Infinity;

  async function habiller() {
    const { scene: modeles, animations } = await descendre();
    const sortes = modeles.children.filter(({ name }) => /^passant_\d/.test(name));
    const tous = Array.from({ length: nombre }, (_, k) => {
      const modele = sortes[k % sortes.length], figure = clone(modele), melangeur = new THREE.AnimationMixer(figure);
      melangeur.clipAction(animations.find(({ name }) => name === modele.name.match(/^passant_\d+/)[0])).play().time = part(k);
      // Chacun a sa lumière, donc sa matière ; les textures restent partagées.
      figure.traverse((o) => { if (o.isMesh) Object.assign(o, { material: o.material.clone(), frustumCulled: false, castShadow: true, receiveShadow: true, raycast() {} }); });
      return { figure: new THREE.Group().add(figure), melangeur, recu: eclairerEnMarche(figure), sorte: k % sortes.length, libre: true };
    });
    const reunis = new THREE.Group().add(...tous.map(({ figure }) => figure));
    await preparer(reunis);
    for (const { figure } of tous) figure.visible = false;
    groupe.add(reunis);
    troupe = { tous, sortes: sortes.length };
  }

  function relever(oeil) {
    for (const passant of passants) {
      placeSur(passant.rue, passant.depart + heure * VITESSE_DU_PAS, passant);
      passant.loin = Math.hypot(passant.x - oeil.x, passant.z - oeil.z);
    }
    if (!troupe) return void (passants.some(({ loin }) => loin < PORTEE_DU_CHARGEMENT) && (descente ??= habiller()));
    const proches = passants.filter(({ loin }) => loin < PORTEE).sort((a, b) => a.loin - b.loin).slice(0, troupe.tous.length);
    for (const passant of passants) if (passant.corps && !proches.includes(passant)) rendre(passant);
    for (const passant of proches) {
      if (passant.corps) continue;
      const libre = troupe.tous.find((c) => c.libre && c.sorte === passant.sorte % troupe.sortes) ?? troupe.tous.find((c) => c.libre);
      if (!libre) break;
      Object.assign(libre, { libre: false });
      libre.figure.visible = true;
      libre.figure.scale.setScalar(passant.taille);
      libre.figure.rotation.y = passant.cap;
      passant.corps = libre;
    }
  }

  function rendre(passant) {
    passant.corps.figure.visible = false;
    passant.corps.libre = true;
    passant.corps = null;
  }

  function marcher(passant, dt, oeil) {
    const { figure, melangeur, recu } = passant.corps;
    placeSur(passant.rue, passant.depart + heure * VITESSE_DU_PAS, passant);
    const dx = passant.x - oeil.x, dz = passant.z - oeil.z, d = Math.hypot(dx, dz);
    // Il contourne le visiteur au lieu de le traverser.
    const ecart = d < TROP_PRES && d > 0.01 ? TROP_PRES / d : 1, x = oeil.x + dx * ecart, z = oeil.z + dz * ecart;
    figure.position.set(x, solEn(x, z), z);
    const tour = passant.cap - figure.rotation.y;
    figure.rotation.y += Math.atan2(Math.sin(tour), Math.cos(tour)) * (1 - Math.exp(-dt * DEMI_TOUR));
    melangeur.update(dt);
    eclairer(recu, figure.position);
  }

  return function suivre(dt, oeil) {
    heure += dt;
    depuisLaReleve += dt;
    if (depuisLaReleve > RELEVE) {
      depuisLaReleve = 0;
      relever(oeil);
    }
    if (troupe) for (const passant of passants) if (passant.corps) marcher(passant, dt, oeil);
  };
}
