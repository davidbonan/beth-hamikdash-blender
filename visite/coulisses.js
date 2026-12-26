// À froid, un iPhone met jusqu'à un tiers de seconde à préparer chaque matière, et il y en a cent trente : la visite s'ouvre dès que celles du premier regard
// sont prêtes, les autres attendent en coulisse et entrent à la file, les plus proches de l'œil d'abord.
import * as THREE from "three";

// Un rayon tous les huit pixels d'un téléphone : ce qui passe entre deux entre en scène un instant après.
const RAYONS = { colonnes: 48, lignes: 84 };

function maillagesVus(camera, obstacles) {
  const viseur = new THREE.Raycaster();
  viseur.firstHitOnly = true;
  const point = new THREE.Vector2();
  const vus = new Set();
  camera.updateWorldMatrix(true, false);
  for (let i = 0; i < RAYONS.colonnes; i++) {
    for (let j = 0; j < RAYONS.lignes; j++) {
      viseur.setFromCamera(point.set((2 * i + 1) / RAYONS.colonnes - 1, (2 * j + 1) / RAYONS.lignes - 1), camera);
      const [touche] = viseur.intersectObjects(obstacles, false);
      if (touche) vus.add(touche.object);
    }
  }
  return vus;
}

function parMatiere(maillages) {
  const porteurs = new Map();
  for (const maillage of maillages) {
    if (!porteurs.has(maillage.material)) porteurs.set(maillage.material, []);
    porteurs.get(maillage.material).push(maillage);
  }
  return porteurs;
}

// Une matière est clonée pour chaque concept qui porte ses propres cartes cuites : les clones ont le même programme, et entrent ensemble.
const familleDe = ({ name, side, lightMap, aoMap, envMap, normalMap, userData }) =>
  [name, side, ...[lightMap, aoMap, envMap, normalMap].map(Boolean), ...Object.keys(userData).sort()].join();

// Leurs programmes se compilent en parallèle ; au-delà, l'œil attendrait les plus proches derrière de plus lointaines.
const FAMILLES_A_LA_FOIS = 3;

/** `rendu.preparer(maillages)` compile et trace d'avance ce qu'on lui confie. Les ombres se tracent toujours entières. */
export function coulisses({ renderer, rendu, camera, obstacles }) {
  const matieresVues = () => new Set([...maillagesVus(camera, obstacles)].map(({ material }) => material));
  const vues = matieresVues();
  const enAttente = new Map([...parMatiere(obstacles)].filter(([matiere]) => !vues.has(matiere)));
  const boites = new Map([...enAttente].map(([matiere, porteurs]) => [matiere, porteurs.map((porteur) => new THREE.Box3().setFromObject(porteur))]));
  for (const matiere of enAttente.keys()) matiere.visible = false;

  const tracerLesOmbres = renderer.shadowMap.render;
  renderer.shadowMap.render = (...tracees) => {
    const cachees = [...enAttente.keys()].filter(({ visible }) => !visible);
    for (const matiere of cachees) matiere.visible = true;
    try { tracerLesOmbres.apply(renderer.shadowMap, tracees); } finally { for (const matiere of cachees) matiere.visible = false; }
  };

  async function faireEntrer(matieres) {
    const attendues = matieres.filter((matiere) => enAttente.has(matiere));
    if (!attendues.length) return;
    await rendu.preparer(attendues.flatMap((matiere) => enAttente.get(matiere)));
    for (const matiere of attendues) {
      enAttente.delete(matiere);
      matiere.visible = true;
    }
  }

  const distance = (matiere) => Math.min(...boites.get(matiere).map((boite) => boite.distanceToPoint(camera.position)));
  function famillesLesPlusProches() {
    const familles = new Map();
    for (const matiere of enAttente.keys()) {
      const cle = familleDe(matiere);
      const famille = familles.get(cle) ?? { distance: Infinity, matieres: [] };
      familles.set(cle, famille);
      famille.distance = Math.min(famille.distance, distance(matiere));
      famille.matieres.push(matiere);
    }
    return [...familles.values()].sort((a, b) => a.distance - b.distance).slice(0, FAMILLES_A_LA_FOIS).flatMap(({ matieres }) => matieres);
  }

  return {
    get reste() { return enAttente.size; },
    faireEntrerLesSuivantes: () => faireEntrer(famillesLesPlusProches()),
    // Un saut amène l'œil devant ce qui n'est pas prêt.
    faireEntrerCeQuiSeVoit: () => (enAttente.size ? faireEntrer([...matieresVues()]) : null),
  };
}
