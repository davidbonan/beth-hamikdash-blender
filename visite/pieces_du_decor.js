// Ce que le Temple bâtit et qu'une avoda met en mouvement, un vantail, le Kiyor : ses triangles quittent le décor avec leur matière et leur lumière cuite, et y reviennent après elle.
import * as THREE from "three";
import { rangerSousUnGroupe } from "./fete.js";

const enBoite = ([bas, haut]) => new THREE.Box3(new THREE.Vector3(...bas), new THREE.Vector3(...haut));

/** La même matière, réglages de l'heure compris, lue là où la pièce repose : sans quoi son grain glisserait sur elle. */
function matiereDeLaPiece(vraie) {
  const propre = (value) => ({ value, writable: true, configurable: true });
  return Object.create(vraie, { uuid: propre(THREE.MathUtils.generateUUID()), _listeners: propre({}), visible: propre(true), defines: propre({ ...vraie.defines, PIECE_MOBILE: "" }) });
}

// Le dos d'un vantail du Heikhal a la matière de l'Oulam, contre qui il est rabattu : fermé, c'est lui que la salle voit.
const matiereDuLieu = ({ material }, prises) =>
  prises.map(({ maillage }) => maillage.material).find(({ name, userData }) => name === material.name && !userData.recoitLeFeu) ?? material;

function extraire({ attributes }, triangles) {
  const sommets = [...new Set(triangles)], rangs = new Map(sommets.map((i, rang) => [i, rang]));
  const geometrie = new THREE.BufferGeometry();
  for (const [nom, attribut] of Object.entries(attributes)) {
    const { itemSize, normalized, array } = attribut, [pas, decalage] = attribut.isInterleavedBufferAttribute ? [attribut.data.stride, attribut.offset] : [itemSize, 0];
    const extrait = new array.constructor(sommets.length * itemSize);
    sommets.forEach((i, rang) => { for (let k = 0; k < itemSize; k++) extrait[rang * itemSize + k] = array[i * pas + decalage + k]; });
    geometrie.setAttribute(nom, new THREE.BufferAttribute(extrait, itemSize, normalized));
  }
  return geometrie.setIndex(triangles.map((i) => rangs.get(i)));
}

// Les coins d'un voisin collé à la pièce, que ses boîtes prendraient avec elle.
const AU_MILLIMETRE = 1e-6;       // m²

/** `triangles` : ceux qui tiennent tout entiers dans une des boîtes ; `propres` : les sommets qui ne servent qu'à eux. */
function trianglesDans({ geometry, matrixWorld }, boites, laisse) {
  const { index, attributes: { position } } = geometry, coins = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
  const triangles = [], partages = new Set();
  for (let t = 0; t < index.count; t += 3) {
    const triangle = coins.map((coin, k) => index.getX(t + k));
    coins.forEach((coin, k) => coin.fromBufferAttribute(position, triangle[k]).applyMatrix4(matrixWorld));
    const pris = boites.some((boite) => coins.every((coin) => boite.containsPoint(coin)));
    if (pris && !coins.every((coin) => laisse.some((un) => un.distanceToSquared(coin) < AU_MILLIMETRE))) triangles.push(...triangle);
    else for (const i of triangle) partages.add(i);
  }
  return { triangles, propres: triangles.filter((i) => !partages.has(i)) };
}

/** Des sommets rassemblés en un point : tuiles et niveaux de détail, qui les partagent, ne tracent plus rien d'eux. */
function pliDe(position, sommets) {
  const la = sommets.map((i) => [position.getX(i), position.getY(i), position.getZ(i)]);
  return (present) => {
    sommets.forEach((i, rang) => position.setXYZ(i, ...la[present ? rang : 0]));
    position.needsUpdate = true;
  };
}

/** `detacher(piece)` la rend dans un groupe qui suit son clip ; `montrer(ce qui manque, present)` vide le décor de ce qu'une avoda lui prend. */
export function piecesDuDecor(decor, remplaces) {
  const plis = new Map(), groupes = new Map();
  for (const maillage of decor) {
    const { concept } = maillage.userData;
    if (remplaces.includes(concept)) groupes.set(concept, [...(groupes.get(concept) ?? []), rangerSousUnGroupe(maillage)]);
  }

  // Ce qu'une autre avoda tient plié en ce moment se lit déplié.
  function auRepos(lire) {
    const partis = [...plis.values()].filter(({ present }) => !present);
    for (const { poser } of partis) poser(true);
    const lu = lire();
    for (const { poser } of partis) poser(false);
    return lu;
  }

  const duConcept = (concept) => decor.filter(({ userData }) => userData.concept === concept);
  const prisesDe = ({ boites, laisse }) => Object.entries(boites).flatMap(([concept, siennes]) => {
    const enBoites = siennes.map(enBoite), voisins = (laisse[concept] ?? []).map((coin) => new THREE.Vector3(...coin));
    return duConcept(concept).map((maillage) => ({ maillage, ...trianglesDans(maillage, enBoites, voisins) })).filter(({ triangles }) => triangles.length);
  });

  function plisDeLaPiece(piece) {
    const sommetsDe = new Map();
    for (const { maillage: { geometry: { attributes: { position } } }, propres } of prisesDe(piece)) {
      sommetsDe.set(position, new Set([...(sommetsDe.get(position) ?? []), ...propres]));
    }
    return [...sommetsDe].map(([position, sommets]) => pliDe(position, [...sommets]));
  }

  // `sauf` : ce que la boîte prendrait du voisin ; le point est alors contre lui, où rien ne se voit.
  function plisDeLaBoite({ concept, boite, sauf = [] }) {
    const prise = enBoite(boite), gardees = sauf.map(enBoite), point = new THREE.Vector3();
    return duConcept(concept).flatMap(({ geometry: { attributes: { position } }, matrixWorld }) => {
      const pris = [];
      for (let i = 0; i < position.count; i++) {
        if (!prise.containsPoint(point.fromBufferAttribute(position, i).applyMatrix4(matrixWorld)) || gardees.some((une) => une.containsPoint(point))) continue;
        pris.push({ i, distance: gardees[0]?.distanceToPoint(point) ?? 0 });
      }
      return pris.length ? [pliDe(position, pris.sort((a, b) => a.distance - b.distance).map(({ i }) => i))] : [];
    });
  }

  function pliDeCeQuiManque(manque) {
    const clef = JSON.stringify(manque.boites ?? manque);
    if (!plis.has(clef)) {
      const siens = auRepos(() => (manque.boites ? plisDeLaPiece(manque) : plisDeLaBoite(manque)));
      plis.set(clef, { present: true, poser: (present) => siens.forEach((plier) => plier(present)) });
    }
    return plis.get(clef);
  }

  const seFond = (manque) => typeof manque !== "string" && !manque.reste_en_place;

  return {
    reperer(manquants) { manquants.filter(seFond).forEach(pliDeCeQuiManque); },
    montrer(manquants, present) {
      for (const manque of manquants) {
        if (seFond(manque)) {
          const pli = pliDeCeQuiManque(manque);
          pli.poser(present);
          pli.present = present;
        } else for (const groupe of groupes.get(manque) ?? []) groupe.visible = present;
      }
    },
    detacher(piece) {
      const groupe = Object.assign(new THREE.Group(), { matrixAutoUpdate: false });
      groupe.matrix.fromArray(piece.pose);
      auRepos(() => prisesDe(piece).forEach(({ maillage, triangles }, _, prises) => {
        const morceau = new THREE.Mesh(extraire(maillage.geometry, triangles).applyMatrix4(maillage.matrixWorld), matiereDeLaPiece(matiereDuLieu(maillage, prises)));
        groupe.add(Object.assign(morceau, { castShadow: true, receiveShadow: true, raycast() {} }));
      }));
      return groupe;
    },
  };
}
