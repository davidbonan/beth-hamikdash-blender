// Les rayons contre le décor : la marche en tire jusqu'à trente par image, l'œil et le curseur les leurs. Un rayon de three essaie tous les triangles d'un maillage,
// même tiré à 18 cm vers la vigne d'or ; l'arbre de three-mesh-bvh les ramène à quelques dizaines.
import * as THREE from "three";
import { acceleratedRaycast, computeBoundsTree } from "three-mesh-bvh";
import { auFilDesImages } from "./fil.js";

THREE.BufferGeometry.prototype.computeBoundsTree = computeBoundsTree;

// Un arbre coûte à un iPhone trois millisecondes par millier de triangles : d'un bloc, celui des chaînes de l'Oulam figeait l'image 0,7 s.
// Par lots, seuls ceux qu'un rayon croise ont le leur : le premier à passer le construit, en moins de deux millisecondes.
const SOMMETS_PAR_LOT = 500 * 3;

/** Un `temple.glb` que le build n'a pas rangé : direct, l'arbre trie l'index en place, et `detail.js` y découpe ses tuiles. */
export const trierLesTriangles = ({ geometry }) => geometry.computeBoundsTree({ maxLeafTris: 24 });

const piecesConnues = new WeakMap();

// Les triangles sont rangés au build, voisins avec voisins : une tranche de l'index est un morceau d'un seul tenant, et ses moitiés aussi.
function couperEnDeux(debut, nombre) {
  if (nombre <= SOMMETS_PAR_LOT) return { debut, nombre, moities: null, boite: null, maille: null };
  const aGauche = Math.ceil(nombre / SOMMETS_PAR_LOT / 2) * SOMMETS_PAR_LOT;
  return { moities: [couperEnDeux(debut, aGauche), couperEnDeux(debut + aGauche, nombre - aGauche)], boite: null };
}
function pieceDe(geometry) {
  if (!piecesConnues.has(geometry)) piecesConnues.set(geometry, couperEnDeux(0, geometry.index.count));
  return piecesConnues.get(geometry);
}
function* lotsDe(morceau) {
  if (!morceau.moities) return void (yield morceau);
  for (const moitie of morceau.moities) yield* lotsDe(moitie);
}

// Lue dans le tableau brut : par les accesseurs de three, la plus grosse pièce prenait un dixième de seconde à un iPhone.
function mesurer({ index, attributes: { position } }, lot) {
  const { array, stride, offset } = position.isInterleavedBufferAttribute
    ? { array: position.data.array, stride: position.data.stride, offset: position.offset } : { array: position.array, stride: 3, offset: 0 };
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = lot.debut; i < lot.debut + lot.nombre; i++) {
    const sommet = index.array[i] * stride + offset;
    for (let axe = 0; axe < 3; axe++) {
      const valeur = array[sommet + axe];
      if (valeur < min[axe]) min[axe] = valeur;
      if (valeur > max[axe]) max[axe] = valeur;
    }
  }
  const enUnites = (valeur) => (position.normalized ? THREE.MathUtils.denormalize(valeur, array) : valeur);
  return new THREE.Box3(new THREE.Vector3(...min.map(enUnites)), new THREE.Vector3(...max.map(enUnites)));
}
function boiteDe(geometry, morceau) {
  if (morceau.boite) return morceau.boite;
  if (!morceau.moities) return (morceau.boite = mesurer(geometry, morceau));
  const [gauche, droite] = morceau.moities.map((moitie) => boiteDe(geometry, moitie));
  return (morceau.boite = gauche.clone().union(droite));
}
function avecSonArbre(geometry, lot) {
  if (!lot.maille) {
    lot.maille = new THREE.BufferGeometry().setAttribute("position", geometry.attributes.position);
    lot.maille.setIndex(new THREE.BufferAttribute(geometry.index.array.subarray(lot.debut, lot.debut + lot.nombre), 1));
  }
  // Indirect, l'arbre laisse l'index en place : les tuiles de `detail.js` y sont déjà découpées.
  if (!lot.maille.boundsTree) lot.maille.computeBoundsTree({ maxLeafTris: 24, indirect: true, setBoundingBox: false });
  return lot.maille;
}

/** Mesure d'avance, au fil des images, les lots que les premiers rayons trouveraient tous à mesurer. */
export const mesurerLesLots = (maillages) => auFilDesImages((function* () {
  for (const { geometry } of maillages) {
    if (!geometry.index || geometry.boundsTree) continue;
    for (const lot of lotsDe(pieceDe(geometry))) yield boiteDe(geometry, lot);
  }
})());

// Au-delà, plus rien : le pays s'arrête à soixante kilomètres.
const BOUT_DU_MONDE = 1e5;      // m
const inverse = new THREE.Matrix4(), rayon = new THREE.Ray(), bout = new THREE.Vector3(), trajet = new THREE.Box3();
const porteur = new THREE.Mesh();
function croiser(geometry, morceau, raycaster, touches) {
  const boite = boiteDe(geometry, morceau);
  if (!trajet.intersectsBox(boite) || !rayon.intersectsBox(boite)) return;
  if (morceau.moities) {
    for (const moitie of morceau.moities) croiser(geometry, moitie, raycaster, touches);
    return;
  }
  porteur.geometry = avecSonArbre(geometry, morceau);
  acceleratedRaycast.call(porteur, raycaster, touches);
}
function croiserLaPiece(maillage, raycaster) {
  const touches = [], { matrixWorld, material, geometry } = maillage;
  inverse.copy(matrixWorld).invert();
  rayon.copy(raycaster.ray).applyMatrix4(inverse);
  // La marche tire court : la boîte du trajet écarte presque tout en six comparaisons.
  raycaster.ray.at(Math.min(raycaster.far, BOUT_DU_MONDE), bout).applyMatrix4(inverse);
  trajet.makeEmpty().expandByPoint(rayon.origin).expandByPoint(bout);
  Object.assign(porteur, { matrixWorld, material });
  croiser(geometry, pieceDe(geometry), raycaster, touches);
  for (const touche of touches) touche.object = maillage;
  return touches;
}

// L'arbre ne regarde pas la sphère du maillage : chaque rayon inversait la matrice des sept cents obstacles, un tiers de l'image sur un téléphone.
const sphereDuMaillage = new THREE.Sphere(), entreeDansLaSphere = new THREE.Vector3();
function estHorsDePortee({ geometry, matrixWorld }, { ray, far }) {
  if (geometry.boundingSphere === null) geometry.computeBoundingSphere();
  sphereDuMaillage.copy(geometry.boundingSphere).applyMatrix4(matrixWorld);
  if (sphereDuMaillage.containsPoint(ray.origin)) return false;
  return ray.intersectSphere(sphereDuMaillage, entreeDansLaSphere) === null || ray.origin.distanceToSquared(entreeDansLaSphere) > far * far;
}
THREE.Mesh.prototype.raycast = function (raycaster, touches) {
  if (!this.isSkinnedMesh && estHorsDePortee(this, raycaster)) return;
  if (this.isSkinnedMesh || this.geometry.boundsTree || !this.geometry.index) return acceleratedRaycast.call(this, raycaster, touches);
  const siennes = croiserLaPiece(this, raycaster);
  if (!raycaster.firstHitOnly) return void touches.push(...siennes);
  if (siennes.length) touches.push(siennes.reduce((a, b) => (b.distance < a.distance ? b : a)));
};
