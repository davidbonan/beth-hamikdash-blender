// Le décor se rend par tuiles, chacune au niveau le plus léger dont l'écart tient sous celui du profil, un pixel ou deux : un téléphone ne peut pas trier dix millions de triangles par image.
import * as THREE from "three";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { PROFIL } from "./qualite.js";

// `?archiver` : tout se recalcule, et chaque résultat se garde pour niveaux.mjs.
const ARCHIVER = new URLSearchParams(location.search).has("archiver");

// Sous un pixel et demi de rayon, une silhouette lointaine ne se lit plus : elle ne vaut pas son appel de dessin.
const RAYON_VISIBLE = 1.5;
// Assez de triangles pour qu'une tuile vaille son appel de dessin, assez de tuiles pour que le lointain s'allège.
const TRIANGLES_MIN = 16384;
const TUILES_MAX = 16;
const UVS = ["uv", "uv1", "uv2", "uv3"];
// Deux calculs de front : le téléphone a des cœurs de reste, pas le fil de la page.
const OUVRIERS = 2;

function copie(attribut) {
  const entrelace = attribut.isInterleavedBufferAttribute;
  return {
    tableau: (entrelace ? attribut.data.array : attribut.array).slice(),
    nombre: attribut.count,
    taille: attribut.itemSize,
    pas: entrelace ? attribut.data.stride : attribut.itemSize,
    decalage: entrelace ? attribut.offset : 0,
    normalise: attribut.normalized,
  };
}

// L'arbre de collision a trié l'index par voisinage : une tranche contiguë de triangles est un morceau d'un seul tenant.
function plages(geometrie) {
  const total = geometrie.index.count / 3;
  const nombre = Math.max(TRIANGLES_MIN, Math.ceil(total / TUILES_MAX));
  return Array.from({ length: Math.ceil(total / nombre) }, (_, i) =>
    ({ debut: i * nombre, nombre: Math.min(nombre, total - i * nombre) }));
}

function demande(maillage) {
  const { attributes, index } = maillage.geometry;
  return {
    positions: copie(attributes.position),
    normales: attributes.normal && copie(attributes.normal),
    uvs: [...new Set(UVS.map((nom) => attributes[nom]))].filter(Boolean).map(copie),
    index: index.array.slice(),
    tuiles: plages(maillage.geometry),
    metre: 1 / maillage.matrixWorld.getMaxScaleOnAxis(),
  };
}

function partage(source, index, sphere) {
  const geometrie = new THREE.BufferGeometry();
  for (const [nom, attribut] of Object.entries(source.attributes)) geometrie.setAttribute(nom, attribut);
  geometrie.setIndex(index);
  geometrie.boundingSphere = sphere;
  return geometrie;
}

// Une troupe d'un autre moment est cachée par son groupe, que la tuile, rangée ailleurs, ne voit pas.
function present(maillage) {
  for (let o = maillage.parent; o; o = o.parent) if (!o.visible) return false;
  return true;
}

// Ce que l'ouvrier lit d'un maillage, résumé : l'index trié par l'arbre de collision et quelques sommets. Un maillage retouché change de clé et se recalcule.
const SONDES_DE_CLE = 64;
export function cleDe(maillage) {
  const { attributes: { position }, index } = maillage.geometry;
  const pas = Math.max(1, Math.floor(index.count / SONDES_DE_CLE));
  let somme = 0;
  for (let i = 0; i < index.count; i += pas) {
    const s = index.array[i];
    somme = (Math.imul(somme, 31) + s + Math.round(position.getX(s) * 1000) * 7 + Math.round(position.getY(s) * 1000) * 13 + Math.round(position.getZ(s) * 1000)) | 0;
  }
  return [maillage.name, position.count, index.count, somme >>> 0, Math.round(maillage.matrixWorld.getMaxScaleOnAxis() * 1e6)].join(":");
}

// Les niveaux que `.claude/skills/publier/niveaux.mjs` a calculés au build : sur un iPhone, les calculer à l'ouverture prenait plus de trois minutes.
async function niveauxPrecalcules() {
  const calcules = new Map();
  if (ARCHIVER) return calcules;
  const reponse = await fetch("./niveaux.bin").catch(() => null);
  if (!reponse?.ok) return calcules;
  const octets = new Uint8Array(await new Response(reponse.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer());
  const longueur = new DataView(octets.buffer).getUint32(0, true);
  const { maillages } = JSON.parse(new TextDecoder().decode(octets.subarray(4, 4 + longueur)));
  const debut = (4 + longueur + 3) & ~3;
  await MeshoptDecoder.ready;
  for (const { cle, taille, nombre, octets: [depuis, combien], tuiles } of maillages) {
    const allege = new Uint8Array(nombre * taille);
    MeshoptDecoder.decodeGltfBuffer(allege, nombre, taille, octets.subarray(debut + depuis, debut + depuis + combien), "TRIANGLES");
    calcules.set(cle, { allege: taille === 2 ? new Uint16Array(allege.buffer) : new Uint32Array(allege.buffer), tuiles });
  }
  return calcules;
}

export function niveauxDeDetail(scene, camera) {
  const groupe = new THREE.Group();
  groupe.name = "niveaux_de_detail";
  // Les tuiles ne bougent pas : leur matrice est posée une fois, et three ne la recalcule plus à chaque image.
  groupe.updateMatrixWorld = () => {};
  scene.add(groupe);
  let tuiles = [];
  const file = [];
  const oublies = new WeakSet();
  const mobiles = new WeakSet();
  let ouvriers = null;
  let attente = null;
  const precalcules = niveauxPrecalcules();
  let confiesEnLecture = 0;
  const archive = ARCHIVER ? [] : null;

  // La tuile lit sur son maillage ce que la visite y règle : sa matière, et ses ombres la nuit.
  function tuileDe(maillage, geometrie) {
    const tuile = maillage.isSkinnedMesh
      ? new THREE.SkinnedMesh(geometrie, maillage.material)
      : new THREE.Mesh(geometrie, maillage.material);
    if (maillage.isSkinnedMesh) {
      tuile.bind(maillage.skeleton, maillage.bindMatrix);
      tuile.bindMatrixInverse = maillage.bindMatrixInverse;
      tuile.boundingSphere = maillage.boundingSphere;
    }
    // Partagée et non copiée : un figurant qui marche emporte sa matrice, et une copie figée le laissait écarter du cadre.
    if (mobiles.has(maillage)) tuile.matrixWorld = maillage.matrixWorld;
    else tuile.matrixWorld.copy(maillage.matrixWorld);
    for (const cle of ["material", "castShadow", "receiveShadow"]) Object.defineProperty(tuile, cle, { get: () => maillage[cle] });
    tuile.layers.mask = maillage.layers.mask;
    groupe.add(tuile);
    return tuile;
  }

  function installer(maillage, { allege, tuiles: calculees }) {
    if (oublies.has(maillage)) return;
    const source = maillage.geometry;
    const index = new THREE.BufferAttribute(allege, 1);
    const echelle = maillage.matrixWorld.getMaxScaleOnAxis();
    // Un corps animé se dessine par ses os, pas par sa matrice : sa distance se prend sur la sphère de sa pose.
    const pose = maillage.isSkinnedMesh ? maillage.boundingSphere : null;
    for (const { centre, rayon, debut, nombre, niveaux } of calculees) {
      const sphere = new THREE.Sphere(new THREE.Vector3(...centre), rayon);
      const pleine = partage(source, source.index, sphere);
      pleine.setDrawRange(debut * 3, nombre * 3);
      const suivie = mobiles.has(maillage) ? pose ?? sphere : null;
      const place = suivie ?? sphere;
      tuiles.push({
        source: maillage, maille: tuileDe(maillage, pleine), pleine, allegee: partage(source, index, sphere), suivie,
        centre: place.center.clone().applyMatrix4(maillage.matrixWorld), rayon: place.radius * echelle,
        niveaux: [{ ecart: 0, nombre: nombre * 3 }, ...niveaux],
      });
    }
    maillage.visible = false;
  }

  // Le tas WebAssembly d'un ouvrier ne rend jamais ce qu'il a pris : ouvriers gardés, la page pesait 400 Mo de plus dans Safari d'iPhone.
  const enCalcul = () => confiesEnLecture + file.length + (ouvriers?.filter((o) => o.maillage).length ?? 0);

  function rendreCompte() {
    if (!attente) return;
    const restants = enCalcul();
    attente.avancer(1 - restants / attente.total);
    if (restants > 0) return;
    attente.finir();
    attente = null;
  }

  function envoyer() {
    rendreCompte();
    if (file.length === 0) {
      if (ouvriers?.every((o) => !o.maillage)) congedier();
      return;
    }
    ouvriers ??= Array.from({ length: OUVRIERS }, demarrer);
    for (const ouvrier of ouvriers) {
      if (ouvrier.maillage || file.length === 0) continue;
      ouvrier.maillage = file.shift();
      const message = demande(ouvrier.maillage);
      // Transférés et non recopiés : la copie de chaque maillage lourd ajoutait 140 Mo au pic du chargement.
      const tableaux = [message.positions, message.normales, ...message.uvs].filter(Boolean).map((a) => a.tableau.buffer);
      ouvrier.calcul.postMessage(message, [...tableaux, message.index.buffer]);
    }
  }

  function congedier() {
    for (const ouvrier of ouvriers) ouvrier.calcul.terminate();
    ouvriers = null;
  }

  // Un ouvrier tombé — son simplificateur n'est pas descendu — ne rend jamais son maillage : la file attendait pour toujours.
  // Ce qu'elle tenait reste au plein détail, et le prochain maillage confié rappelle des ouvriers neufs.
  function abandonner() {
    file.length = 0;
    if (ouvriers) congedier();
    rendreCompte();
  }

  function demarrer() {
    const ouvrier = { calcul: new Worker(new URL("./simplification.js", import.meta.url), { type: "module" }), maillage: null };
    ouvrier.calcul.onmessage = ({ data }) => {
      archive?.push({ cle: cleDe(ouvrier.maillage), ...data });
      installer(ouvrier.maillage, data);
      ouvrier.maillage = null;
      envoyer();
    };
    ouvrier.calcul.onerror = abandonner;
    return ouvrier;
  }

  // Les plus lourds d'abord : ce sont eux qui font ramer.
  async function confier(maillages) {
    const retenus = maillages.filter((m) => m.visible && m.geometry.index);
    confiesEnLecture += retenus.length;
    const calcules = await precalcules;
    confiesEnLecture -= retenus.length;
    const aCalculer = retenus.filter((m) => {
      const calcule = calcules.get(cleDe(m));
      if (calcule) installer(m, calcule);
      return !calcule;
    });
    file.push(...aCalculer);
    file.sort((a, b) => b.geometry.index.count - a.geometry.index.count);
    envoyer();
  }

  // Le niveau le plus léger dont l'écart tient sous `admis` mètres.
  function poser(t, admis, lisible) {
    let n = 0;
    while (n + 1 < t.niveaux.length && t.niveaux[n + 1].ecart <= admis) n++;
    const niveau = t.niveaux[n];
    t.maille.visible = niveau.nombre > 0 && lisible && present(t.source);
    t.maille.geometry = n === 0 ? t.pleine : t.allegee;
    if (n > 0) t.allegee.setDrawRange(niveau.debut, niveau.nombre);
  }

  const oeil = new THREE.Vector3();
  let voilees = [];
  return {
    confier,
    archive: () => archive,
    // Tenue quand plus rien de ce qui a été confié n'est en calcul : jusque-là le décor se trace entier.
    acheve(avancer) {
      return new Promise((finir) => {
        attente = { total: Math.max(enCalcul(), 1), avancer, finir };
        rendreCompte();
      });
    },
    // Une troupe joue : ses tuiles suivent leur maillage, qu'il se meuve par ses os ou par sa matrice.
    confierMobiles(maillages) {
      for (const m of maillages) mobiles.add(m);
      confier(maillages);
    },
    // Les tuiles d'un maillage qui quitte la scène la quittent avec lui ; celui encore en calcul ne sera pas installé.
    oublier(maillages) {
      const partants = new Set(maillages);
      for (const m of maillages) oublies.add(m);
      file.splice(0, file.length, ...file.filter((m) => !partants.has(m)));
      for (const t of tuiles.filter((t) => partants.has(t.source))) {
        groupe.remove(t.maille);
        t.pleine.dispose();
        t.allegee.dispose();
      }
      tuiles = tuiles.filter((t) => !partants.has(t.source));
    },
    choisir(hauteurImage) {
      const focale = hauteurImage / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
      camera.getWorldPosition(oeil);
      for (const t of tuiles) {
        if (t.suivie) t.centre.copy(t.suivie.center).applyMatrix4(t.source.matrixWorld);
        const distance = Math.max(oeil.distanceTo(t.centre) - t.rayon, 1e-3);
        poser(t, PROFIL.ecartDetail * distance / focale, distance <= PROFIL.porteeDetail && t.rayon * focale / distance >= RAYON_VISIBLE);
      }
    },
    // Pour une carte tracée d'ailleurs que de l'œil : tout le décor au même écart, jusqu'au prochain `choisir`.
    niveler(admis) {
      for (const t of tuiles) poser(t, admis, true);
    },
    tuilesMobiles: () => tuiles.filter(({ suivie }) => suivie).map(({ maille }) => maille),
    // Les tuiles qui ne bougent pas, sous cette racine : celles qu'une visibilité précalculée peut désigner.
    fixesSous(racine) {
      const dessous = new Set();
      racine.traverse((o) => dessous.add(o));
      return tuiles.filter((t) => dessous.has(t.source) && !mobiles.has(t.source));
    },
    voiler(cachees) {
      voilees = cachees.filter((t) => t.maille.visible);
      for (const t of voilees) t.maille.visible = false;
    },
    devoiler() {
      for (const t of voilees) t.maille.visible = true;
      voilees = [];
    },
  };
}
