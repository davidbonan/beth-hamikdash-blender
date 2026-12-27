// À froid, un iPhone met jusqu'à un tiers de seconde à préparer chaque matière, et il y en a cent trente : la visite s'ouvre dès que celles du premier regard
// sont prêtes, les autres attendent en coulisse et entrent à la file, les plus proches de l'œil d'abord.
import * as THREE from "three";

// Un point tous les huit pixels d'un téléphone : ce qui passe entre deux entre en scène un instant après.
const REPERAGE = { colonnes: 48, lignes: 84 };
// Une famille de matières qui couvre moins de points attend l'ouverture : toutes d'avance, un premier passage durait trois secondes de plus.
const POINTS_QUI_COMPTENT = 20;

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

// Leurs programmes se compilent en parallèle ; au-delà, l'œil attendrait les plus proches derrière de plus lointaines.
const FAMILLES_A_LA_FOIS = 3;

/** `rendu.preparer(maillages)` compile et trace d'avance ce qu'on lui confie. Les ombres se tracent toujours entières. */
export function coulisses({ renderer, rendu, camera, tete, obstacles }) {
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

  // Ce que l'ouverture a laissé de côté se voit déjà : il passe avant tout le reste.
  const distance = (matiere) => vues.has(matiere) ? -1 : Math.min(...boites.get(matiere).map((boite) => boite.distanceToPoint(camera.position)));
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
    faireEntrerCeQuiSeVoit: () => (enAttente.size ? faireEntrer([...matieresVues().keys()]) : null),
  };
}
