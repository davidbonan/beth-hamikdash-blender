// Les arbres de Jérusalem : de près un tronc et des bouquets de feuilles découpées, de loin une masse. Chacun passe de l'un à l'autre à sa propre distance, dans le nuanceur.
import * as THREE from "three";
import { parTranches } from "./fil.js";
import { matiereDesArbres } from "./matiere_de_la_ville.js";
import { porterSurLaVille } from "./ombre_de_la_ville.js";
import { telecharger } from "./telechargement.js";

const PORTEE_DES_FEUILLES = 110, PAS_DU_VISITEUR = 15, CARREAU_DE_LOIN = 480, PORTEE_DES_MASSES_FINES = 700;       // m
// Houppier : centre et demi-axes en mètres, bouquets et leur taille ; l'olivier, le cyprès, le pin d'Alep.
const ESPECES = [
  { centre: 3.1, large: 2.3, haut: 1.75, bouquets: 58, taille: 1.35, troncs: 3, tronc: 0.20 },
  { centre: 5.6, large: 0.95, haut: 5.3, bouquets: 110, taille: 0.95, troncs: 1, tronc: 0.14 },
  { centre: 7.6, large: 3.1, haut: 1.9, bouquets: 66, taille: 1.6, troncs: 1, tronc: 0.24 },
];

// Tirage reproductible : deux visites plantent les mêmes arbres.
function semer(graine) {
  let etat = graine;
  return () => {
    etat = (etat + 0x6d2b79f5) | 0;
    let t = Math.imul(etat ^ (etat >>> 15), 1 | etat);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Un bouquet de feuilles étroites peint une fois : clair dessus, sombre au cœur.
function peindreUnBouquet() {
  const cote = 256, toile = Object.assign(document.createElement("canvas"), { width: cote, height: cote });
  const pinceau = toile.getContext("2d"), tirer = semer(7);
  pinceau.translate(cote / 2, cote / 2);
  for (let k = 0; k < 230; k++) {
    const angle = tirer() * 2 * Math.PI, distance = Math.sqrt(tirer()) * cote * 0.40;
    const clair = Math.round(110 + 145 * (0.35 * tirer() + 0.65 * k / 230));
    pinceau.save();
    pinceau.translate(Math.cos(angle) * distance, Math.sin(angle) * distance);
    pinceau.rotate(angle + (tirer() - 0.5) * 1.8);
    pinceau.fillStyle = `rgb(${clair},${clair},${clair})`;
    pinceau.beginPath();
    pinceau.ellipse(0, 0, 9 + 9 * tirer(), 2.6 + 2.2 * tirer(), 0, 0, 2 * Math.PI);
    pinceau.fill();
    pinceau.restore();
  }
  const texture = new THREE.CanvasTexture(toile);
  texture.anisotropy = 4;
  return texture;
}

class Plant {
  positions = []; normales = []; uvs = []; ecorces = []; index = [];

  sommet(p, n, u, v, ecorce) {
    this.positions.push(p.x, p.y, p.z);
    this.normales.push(n.x, n.y, n.z);
    this.uvs.push(u, v);
    this.ecorces.push(ecorce);
    return this.positions.length / 3 - 1;
  }

  branche(bas, haut, rayonBas, rayonHaut, cotes) {
    const rangs = [[bas, rayonBas], [haut, rayonHaut]].map(([c, rayon]) => Array.from({ length: cotes }, (_, k) => {
      const n = new THREE.Vector3(Math.cos(2 * Math.PI * k / cotes), 0, Math.sin(2 * Math.PI * k / cotes));
      return this.sommet(c.clone().addScaledVector(n, rayon), n, 0.5, 0.5, 1);
    }));
    for (let k = 0; k < cotes; k++) {
      const [a, b, c, d] = [rangs[0][k], rangs[0][(k + 1) % cotes], rangs[1][(k + 1) % cotes], rangs[1][k]];
      this.index.push(a, c, b, a, d, c);
    }
  }

  bouquet(centre, dehors, taille, tirer) {
    const face = dehors.clone().add(new THREE.Vector3(tirer() - 0.5, tirer() - 0.5, tirer() - 0.5).multiplyScalar(1.5)).normalize();
    const u = new THREE.Vector3(tirer() - 0.5, tirer() - 0.5, tirer() - 0.5).cross(face).normalize(), v = face.clone().cross(u);
    const coins = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => {
      const p = centre.clone().addScaledVector(u, a * taille / 2).addScaledVector(v, b * taille / 2);
      return this.sommet(p, dehors, (a + 1) / 2, (b + 1) / 2, 0);
    });
    this.index.push(coins[0], coins[1], coins[2], coins[0], coins[2], coins[3]);
  }

  // Une boule bosselée ; `poser` place chacun de ses points.
  boule(finesse, poser) {
    const position = new THREE.IcosahedronGeometry(1, finesse).attributes.position;
    for (let i = 0; i < position.count; i++) {
      const n = new THREE.Vector3().fromBufferAttribute(position, i);
      const bosse = 1 + 0.16 * Math.sin(n.x * 5.1 + n.y * 3.3) * Math.cos(n.z * 4.7 - n.y * 2.1);
      this.index.push(this.sommet(poser(n.clone().multiplyScalar(bosse)), n, 0.5, 0.5, 0));
    }
  }

  geometrie() {
    const geometrie = new THREE.BufferGeometry();
    geometrie.setAttribute("position", new THREE.Float32BufferAttribute(this.positions, 3));
    geometrie.setAttribute("normal", new THREE.Float32BufferAttribute(this.normales, 3));
    geometrie.setAttribute("uv", new THREE.Float32BufferAttribute(this.uvs, 2));
    geometrie.setAttribute("ecorce", new THREE.Float32BufferAttribute(this.ecorces, 1));
    geometrie.setIndex(this.index);
    return geometrie;
  }
}

// Le cyprès finit en pointe.
const effilement = (rang, hauteur) => (rang === 1 ? 1 - 0.72 * Math.max(0, hauteur) : 1);

function arbreDePres(espece, rang) {
  const { centre, large, haut, bouquets, taille, troncs, tronc } = espece, tirer = semer(100 + rang), plant = new Plant();
  for (let k = 0; k < troncs; k++) {
    const angle = 2 * Math.PI * (k + tirer()) / troncs, ecart = troncs > 1 ? large * 0.45 : 0.1;
    plant.branche(new THREE.Vector3(0, -0.6, 0), new THREE.Vector3(Math.cos(angle) * ecart, centre - 0.25 * haut, Math.sin(angle) * ecart), tronc, tronc * 0.5, 6);
  }
  // Le cœur du houppier, sombre et plein : sans lui on voyait le jour entre les bouquets.
  plant.boule(1, (p) => new THREE.Vector3(p.x * large * 0.72 * effilement(rang, p.y), centre + p.y * haut * 0.84, p.z * large * 0.72 * effilement(rang, p.y)));
  for (let k = 0; k < bouquets; k++) {
    // Une spirale dorée : les bouquets se répartissent sans trou, plus serrés au bord qu'au cœur.
    const y = 1 - 2 * (k + 0.5) / bouquets, angle = k * 2.39996, cercle = Math.sqrt(1 - y * y), dehors = new THREE.Vector3(cercle * Math.cos(angle), y, cercle * Math.sin(angle));
    const rayon = 0.62 + 0.34 * tirer(), effile = effilement(rang, y);
    const place = new THREE.Vector3(dehors.x * large * rayon * effile, centre + dehors.y * haut * rayon, dehors.z * large * rayon * effile);
    plant.bouquet(place, dehors.clone().add(new THREE.Vector3(0, 0.25, 0)).normalize(), taille * (0.8 + 0.4 * tirer()), tirer);
  }
  return plant.geometrie();
}

// La masse au loin : une boule bosselée d'un mètre de rayon, plus grossière hors de la ville, étirée par sa matrice, sur un fût qui descend jusqu'au sol.
function masse(finesse) {
  const plant = new Plant();
  plant.boule(finesse, (p) => p);
  plant.branche(new THREE.Vector3(0, -4.5, 0), new THREE.Vector3(0, -0.5, 0), 0.07, 0.07, 3);
  return plant.geometrie();
}

function parCarreau(arbres, cote) {
  const carreaux = new Map();
  for (const arbre of arbres) {
    const cle = `${Math.floor(arbre.x / cote)}/${Math.floor(arbre.z / cote)}`;
    if (!carreaux.has(cle)) carreaux.set(cle, []);
    carreaux.get(cle).push(arbre);
  }
  return carreaux;
}

// Les arbres à feuilles se comptent autour de l'œil : trois maillages, un par espèce, regarnis tous les quinze mètres.
const PLACES_PAR_ESPECE = 700;

function planter(geometrie, matiere, arbres, matriceDe) {
  const propre = new THREE.BufferGeometry();
  propre.index = geometrie.index;
  Object.assign(propre.attributes, geometrie.attributes);
  propre.setAttribute("arbre", new THREE.InstancedBufferAttribute(new Float32Array(arbres.flatMap((a) => [a.espece, a.hasard])), 2));
  const maillage = new THREE.InstancedMesh(propre, matiere, arbres.length);
  arbres.forEach((arbre, i) => maillage.setMatrixAt(i, matriceDe(arbre)));
  maillage.computeBoundingSphere();
  maillage.matrixAutoUpdate = false;
  // On passe entre les arbres : aucun rayon ne les cherche.
  maillage.raycast = () => {};
  return maillage;
}

const DEBOUT = new THREE.Vector3(0, 1, 0);
const poseDe = ({ x, y, z, hasard, taille }) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z),
  new THREE.Quaternion().setFromAxisAngle(DEBOUT, hasard * 6.2832), new THREE.Vector3(taille, taille, taille));
const masseDe = ({ x, y, z, hasard, taille, espece }) => {
  const { centre, large, haut } = ESPECES[espece];
  return new THREE.Matrix4().compose(new THREE.Vector3(x, y + centre * taille, z),
    new THREE.Quaternion().setFromAxisAngle(DEBOUT, hasard * 6.2832), new THREE.Vector3(large, haut, large).multiplyScalar(taille));
};

/** Les arbres d'`arbres.bin` posés sur le sol : `poser(est, nord)` rend leur place dans la scène. Rend `suivre(oeil)`. */
export async function planterLesArbres({ groupe, poser, feuilles }) {
  const mots = new Int16Array(await telecharger("./arbres.bin")), tirer = semer(1);
  const arbres = [];
  await parTranches(Array(mots.length / 4).keys(), (i) => {
    const [est, nord, espece, taille] = mots.subarray(4 * i, 4 * i + 4);
    arbres.push({ ...poser(est / 10, nord / 10), espece, taille: taille / 100, hasard: tirer() });
  });
  const bouquet = peindreUnBouquet();
  const loin = matiereDesArbres({ bouquet, depuis: feuilles ? PORTEE_DES_FEUILLES : 0, jusque: 1e5 });
  const voisine = masse(1), lointaine = masse(0), rocher = poser(0, 0);
  await parTranches(parCarreau(arbres, CARREAU_DE_LOIN), ([cle, carreau]) => {
    const proche = carreau.some(({ x, z }) => Math.hypot(x - rocher.x, z - rocher.z) < PORTEE_DES_MASSES_FINES);
    const maillage = planter(proche ? voisine : lointaine, loin, carreau, masseDe);
    maillage.receiveShadow = true;
    maillage.name = `Bois_${cle}`;
    porterSurLaVille(maillage);
    groupe.add(maillage);
  });
  if (!feuilles) return () => {};

  const pres = matiereDesArbres({ bouquet, depuis: 0, jusque: PORTEE_DES_FEUILLES });
  const decoupe = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: bouquet, alphaTest: 0.4, side: THREE.DoubleSide });
  const parterres = [];
  await parTranches(ESPECES.entries(), ([rang, espece]) => {
    const siens = arbres.filter((a) => a.espece === rang);
    const maillage = planter(arbreDePres(espece, rang), pres, siens.slice(0, PLACES_PAR_ESPECE), poseDe);
    Object.assign(maillage, { castShadow: true, receiveShadow: true, customDepthMaterial: decoupe, frustumCulled: false, count: 0 });
    groupe.add(maillage);
    parterres.push({ maillage, siens });
  });
  const garni = new THREE.Vector3(Infinity, 0, 0);
  return (oeil) => {
    if (oeil.distanceTo(garni) < PAS_DU_VISITEUR) return;
    garni.copy(oeil);
    for (const { maillage, siens } of parterres) {
      const voisins = siens.filter(({ x, y, z }) => Math.hypot(x - oeil.x, y - oeil.y, z - oeil.z) < PORTEE_DES_FEUILLES + PAS_DU_VISITEUR).slice(0, maillage.instanceMatrix.count);
      const { arbre } = maillage.geometry.attributes;
      voisins.forEach((voisin, i) => {
        maillage.setMatrixAt(i, poseDe(voisin));
        arbre.setXY(i, voisin.espece, voisin.hasard);
      });
      maillage.count = voisins.length;
      maillage.visible = voisins.length > 0;
      maillage.instanceMatrix.needsUpdate = arbre.needsUpdate = true;
    }
  };
}
