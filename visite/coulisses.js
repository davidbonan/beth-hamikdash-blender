// À froid, un iPhone met jusqu'à un tiers de seconde à préparer chaque matière, et il y en a cent trente : la visite s'ouvre dès que celles du premier regard
// sont prêtes, les autres attendent en coulisse et entrent à la file, les plus proches de l'œil d'abord.
import * as THREE from "three";
import { enGroupe } from "./chaine.js";
import { congedier, doubler, estDoublee, estLaParokhet } from "./doublures.js";
import { grefferSurLesOmbres } from "./passe_des_ombres.js";

// Un point tous les huit pixels d'un téléphone : ce qui passe entre deux entre en scène un instant après.
const REPERAGE = { colonnes: 48, lignes: 84 };
// Une famille de matières qui couvre moins de points, un quarantième de l'image, attend l'ouverture derrière sa doublure : toutes d'avance, un premier passage durait trois secondes de plus.
const POINTS_QUI_COMPTENT = 100;

// Chaque maillage se trace dans la couleur de son rang, et l'image se relit : quatre mille rayons prenaient des secondes à un iPhone sans JIT, et tous les arbres de collision d'abord.
function reperage(renderer, camera) {
  const cible = new THREE.WebGLRenderTarget(REPERAGE.colonnes, REPERAGE.lignes, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  const pixels = new Uint8Array(REPERAGE.colonnes * REPERAGE.lignes * 4);
  const copies = new Map();

  function copier(maillage) {
    const matiere = new THREE.ShaderMaterial({
      side: maillage.material.side,
      uniforms: { uRang: { value: new THREE.Vector3() } },
      vertexShader: "void main(){ gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
      fragmentShader: "uniform vec3 uRang; void main(){ gl_FragColor = vec4(uRang, 1.0); }",
    });
    const copie = Object.assign(new THREE.Mesh(maillage.geometry, matiere), { matrixAutoUpdate: false });
    copie.matrix.copy(maillage.matrixWorld);
    return copie;
  }

  return (maillages) => {
    const scene = new THREE.Scene();
    maillages.forEach((maillage, i) => {
      if (!copies.has(maillage)) copies.set(maillage, copier(maillage));
      const copie = copies.get(maillage), rang = i + 1;
      copie.material.uniforms.uRang.value.set(rang & 255, rang >> 8 & 255, rang >> 16).divideScalar(255);
      scene.add(copie);
    });
    const [avant, fond, opacite] = [renderer.getRenderTarget(), renderer.getClearColor(new THREE.Color()), renderer.getClearAlpha()];
    camera.updateWorldMatrix(true, false);
    renderer.setClearColor(0x000000, 0);
    renderer.setRenderTarget(cible);
    renderer.render(scene, camera);
    renderer.readRenderTargetPixels(cible, 0, 0, REPERAGE.colonnes, REPERAGE.lignes, pixels);
    renderer.setRenderTarget(avant);
    renderer.setClearColor(fond, opacite);
    const points = new Map();
    for (let i = 0; i < pixels.length; i += 4) {
      const matiere = maillages[(pixels[i] | pixels[i + 1] << 8 | pixels[i + 2] << 16) - 1]?.material;
      if (matiere) points.set(matiere, (points.get(matiere) ?? 0) + 1);
    }
    return points;
  };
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

// Leurs programmes se lient en parallèle, hors du fil de la page ; au-delà, l'œil attendrait les plus proches derrière de plus lointaines.
const FAMILLES_LIEES_ENSEMBLE = 6;
// Entre deux matières, la fumée, les flammes et les figurants reprennent leur mouvement.
const ENTRE_DEUX_MATIERES_MS = 120;
const PAS_DU_VISITEUR = 2;      // m
// Une matière entre quand l'image se pose, sinon passé un délai : court pour ce qui manque sous les yeux ; ailleurs, assez long pour que ses tracés ne prennent
// à la marche qu'un vingtième du temps devant une doublure, un cinquantième hors de vue. Huit secondes pour tous, le Heikhal restait sans grain à qui y entrait.
const PATIENCE_SOUS_LES_YEUX_MS = 900, PART_DEVANT_UNE_DOUBLURE = 1 / 20, PART_HORS_DE_VUE = 1 / 50;
// Un onglet quitté pendant un tracé le ferait durer des minutes.
const RETENUE_MAX_MS = 400;

/** `rendu.lier` puis `rendu.amorcerSansBouger` préparent ce qu'on leur confie. Les ombres se tracent toujours entières. */
export function coulisses({ renderer, rendu, camera, tete, obstacles, jeux }) {
  const pointsDe = reperage(renderer, camera);
  // Chaque matière qui se voit, et combien de points elle couvre.
  function matieresVues() {
    // La caméra ne rejoint la tête qu'à l'image suivante : sans cela, on préparait ce qui se voyait avant le saut, et l'ouverture montrait un décor à trous.
    camera.position.copy(tete.position);
    camera.quaternion.copy(tete.quaternion);
    return pointsDe(obstacles);
  }
  const vues = matieresVues();
  const famillesDOuverture = new Set([...vues].filter(([, points]) => points >= POINTS_QUI_COMPTENT).map(([matiere]) => familleDe(matiere)));
  const ouvreLaVisite = (matiere) => vues.has(matiere) && famillesDOuverture.has(familleDe(matiere));
  const enAttente = new Map([...parMatiere(obstacles)].filter(([matiere]) => !ouvreLaVisite(matiere)));
  const boites = new Map([...enAttente].map(([matiere, porteurs]) => [matiere, porteurs.map((porteur) => new THREE.Box3().setFromObject(porteur))]));
  const doublures = doubler(enAttente, jeux);
  for (const matiere of enAttente.keys()) matiere.visible = false;

  // Les autres portent leur ombre par leur doublure.
  const sansDoublure = [...enAttente.keys()].filter((matiere) => !doublures.doublees.has(matiere));
  grefferSurLesOmbres(renderer, (tracer, ...tracees) => {
    const cachees = sansDoublure.filter(({ visible }) => !visible);
    for (const matiere of cachees) matiere.visible = true;
    try { tracer(...tracees); } finally { for (const matiere of cachees) matiere.visible = false; }
  });

  const porteursDe = (matieres) => enGroupe(matieres.flatMap((matiere) => enAttente.get(matiere)));
  const liees = new Set();
  async function lier(matieres) {
    const nouvelles = matieres.filter((matiere) => enAttente.has(matiere) && !liees.has(matiere));
    if (!nouvelles.length) return;
    await rendu.lier(porteursDe(nouvelles));
    for (const matiere of nouvelles) liees.add(matiere);
  }
  // Rend ce que chaque tracé a retenu l'image, en ms : rien quand le programme sert déjà ailleurs.
  async function faireEntrer(matieres, patience) {
    await lier(matieres);
    // Le temps de les lier, un fondu a pu en faire entrer.
    const attendues = matieres.filter((matiere) => enAttente.has(matiere));
    if (!attendues.length) return 0;
    const retenue = await rendu.amorcerSansBouger(porteursDe(attendues), { patience });
    for (const matiere of attendues) {
      enAttente.delete(matiere);
      congedier(matiere);
      matiere.visible = true;
    }
    return retenue;
  }

  // Ce qui manque sous les yeux d'abord, à commencer par ce qui tient le plus de place ; quand rien n'y manque, le plus proche.
  function famillesAFaireEntrer() {
    const sousLesYeux = pointsDe(obstacles), familles = new Map();
    for (const matiere of enAttente.keys()) {
      const cle = familleDe(matiere);
      const famille = familles.get(cle) ?? { points: 0, distance: Infinity, matieres: [] };
      familles.set(cle, famille);
      famille.points += sousLesYeux.get(matiere) ?? 0;
      famille.distance = Math.min(famille.distance, ...boites.get(matiere).map((boite) => boite.distanceToPoint(camera.position)));
      famille.matieres.push(matiere);
    }
    const toutes = [...familles.values()].sort((a, b) => b.points - a.points || a.distance - b.distance), vues = toutes.filter(({ points }) => points);
    return (vues.length ? vues : toutes).slice(0, FAMILLES_LIEES_ENSEMBLE);
  }

  let derniereRetenue = RETENUE_MAX_MS;
  const noterLaRetenue = (retenue) => { if (retenue) derniereRetenue = Math.min(retenue, RETENUE_MAX_MS); };
  function patienceDe({ points, matieres }) {
    if (!points) return derniereRetenue / PART_HORS_DE_VUE;
    return matieres.every(estDoublee) ? derniereRetenue / PART_DEVANT_UNE_DOUBLURE : PATIENCE_SOUS_LES_YEUX_MS;
  }

  // Sous le voile : visite ouverte, un iPhone sans JIT mettait vingt-six secondes à boucher les trous, et le cohen y arrivait d'abord.
  const parokhot = [...enAttente.keys()].filter(estLaParokhet);
  const lierLesDoublures = () => Promise.all([rendu.lier(doublures.portees), lier(parokhot)]);
  async function mettreLesDoublures() {
    noterLaRetenue(await rendu.amorcer(doublures.portees));
    doublures.entrer();
    await faireEntrer(parokhot, PATIENCE_SOUS_LES_YEUX_MS);
  }

  async function faireEntrerLesSuivantes() {
    const familles = famillesAFaireEntrer(), depuis = camera.position.clone();
    await lier(familles.flatMap(({ matieres }) => matieres));
    for (const famille of familles) {
      const retenue = await faireEntrer(famille.matieres, patienceDe(famille));
      noterLaRetenue(retenue);
      if (retenue) await new Promise((suite) => setTimeout(suite, ENTRE_DEUX_MATIERES_MS));
      // Le visiteur a marché : il a peut-être autre chose sous les yeux.
      if (camera.position.distanceTo(depuis) > PAS_DU_VISITEUR) return;
    }
  }

  return {
    get reste() { return enAttente.size; },
    lierLesDoublures, mettreLesDoublures, faireEntrerLesSuivantes,
    // Un saut amène l'œil devant ce qui n'est pas prêt.
    faireEntrerCeQuiSeVoit: () => (enAttente.size ? faireEntrer([...matieresVues().keys()], 0) : null),
  };
}
