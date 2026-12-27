// Le cimetière juif du mont des Oliviers : de loin ses dalles se peignent sur le sol (`TOMBES` dans matiere_de_la_ville.js), de près chacune prend son volume, à la même place.
import * as THREE from "three";
import { matiereDesTombes } from "./matiere_de_la_ville.js";
import { json } from "./encyclopedie.js";
import { TOMBES } from "./mesures_des_tombes.js";

const PAS_DU_VISITEUR = 8, ENFOUIE = 0.8, BUDGET_MS = 4;

// Le `hasard` du nuanceur, bit pour bit : une dalle peinte et son volume tombent au même endroit.
function hasard(...p) {
  const v = p.map((c) => (Math.imul((Math.floor(c) + 32768) >>> 0, 1664525) + 1013904223) >>> 0);
  const tour = () => {
    v[0] = (v[0] + Math.imul(v[1], v[2])) >>> 0;
    v[1] = (v[1] + Math.imul(v[2], v[0])) >>> 0;
    v[2] = (v[2] + Math.imul(v[0], v[1])) >>> 0;
  };
  tour();
  for (let k = 0; k < 3; k++) v[k] = (v[k] ^ (v[k] >>> 16)) >>> 0;
  tour();
  return v.map((c) => c / 4294967295);
}

function dansUnContour(x, y, contour) {
  let dedans = false;
  for (let i = 0, j = contour.length - 1; i < contour.length; j = i++) {
    const [xi, yi] = contour[i], [xj, yj] = contour[j];
    if ((yi > y) !== (yj > y) && x < xi + (y - yi) * (xj - xi) / (yj - yi)) dedans = !dedans;
  }
  return dedans;
}

function* tombesDUneParcelle(cx, cz) {
  const { parcelle, pas, marge, vides, biais } = TOMBES;
  const tirage = hasard(cx, cz, 21), angle = (tirage[0] - 0.5) * biais, c = Math.cos(angle), s = Math.sin(angle);
  const portee = Math.hypot(...parcelle) / 2, [nx, nz] = pas.map((p) => Math.ceil(portee / p));
  for (let i = -nx; i <= nx; i++) for (let j = -nz; j <= nz; j++) {
    const r = hasard(i + cx * 64, j + cz * 64, 22);
    if (r[0] < vides) continue;
    const u = (i + 0.5) * pas[0], v = (j + 0.5) * pas[1], x = u * c - v * s, z = u * s + v * c;
    if (Math.abs(x) > parcelle[0] / 2 - marge[0] || Math.abs(z) > parcelle[1] / 2 - marge[1]) continue;
    yield { x: (cx + 0.5) * parcelle[0] + x, z: (cz + 0.5) * parcelle[1] + z, angle, r };
  }
}

// Une dalle sur son socle, et la matzéva couchée à sa tête, vers l'est : les pieds sont tournés vers le Temple.
function uneTombe() {
  const [large, etroit] = TOMBES.demi, positions = [], normales = [];
  const boite = (cx, demiX, demiZ, bas, haut) => {
    const boite = new THREE.BoxGeometry(2 * demiX, haut - bas, 2 * demiZ).translate(cx, (haut + bas) / 2, 0).toNonIndexed();
    const { position, normal } = boite.attributes;
    for (let i = 0; i < position.count; i++) {
      if (normal.getY(i) < -0.5) continue;
      positions.push(position.getX(i), position.getY(i), position.getZ(i));
      normales.push(normal.getX(i), normal.getY(i), normal.getZ(i));
    }
  };
  boite(0, large, etroit, -ENFOUIE, 1);
  boite(large * 0.72, large * 0.2, etroit * 0.86, 1, 1.55);
  const geometrie = new THREE.BufferGeometry();
  geometrie.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  geometrie.setAttribute("normal", new THREE.Float32BufferAttribute(normales, 3));
  return geometrie;
}

/** Rend `suivre(oeil)`, qui relève les tombes à moins de `portee` mètres. `placeDe` et `solEn` : ceux de ville.js. */
export async function dresserLesTombes({ groupe, placeDe, solEn, portee, jeux }) {
  const contours = (await json("./cimetiere.json", false)).map((contour) => contour.map((p) => { const { x, z } = placeDe(...p); return [x, z]; }));
  const boite = new THREE.Box2().setFromPoints(contours.flat().map((p) => new THREE.Vector2(...p)));
  const [px, pz] = TOMBES.parcelle, places = Math.ceil(Math.PI * (portee + PAS_DU_VISITEUR) ** 2 / (TOMBES.pas[0] * TOMBES.pas[1]));
  const maillage = new THREE.InstancedMesh(uneTombe(), matiereDesTombes(jeux), places);
  Object.assign(maillage, { name: "Tombes", castShadow: true, receiveShadow: true, frustumCulled: false, count: 1, matrixAutoUpdate: false, raycast: () => {} });
  // Une tombe enfouie, le temps que la chaîne prépare leur matière : sans elle, la première approche figeait l'image.
  maillage.setMatrixAt(0, new THREE.Matrix4().setPosition(boite.min.x, -900, boite.min.y));
  groupe.add(maillage);
  const garni = new THREE.Vector3(Infinity, 0, 0), pose = new THREE.Matrix4(), place = new THREE.Vector3(), tour = new THREE.Quaternion(), taille = new THREE.Vector3(), debout = new THREE.Vector3(0, 1, 0);

  // Chaque parcelle ne se relève qu'une fois, quelques-unes par image : toutes d'un coup, un iPhone figeait une demi-seconde tous les huit mètres.
  const parcelles = new Map();
  function parcelle(cx, cz) {
    const cle = `${cx} ${cz}`;
    if (!parcelles.has(cle)) parcelles.set(cle, [...tombesDUneParcelle(cx, cz)]
      .filter(({ x, z }) => contours.some((contour) => dansUnContour(x, z, contour)))
      .map((tombe) => ({ ...tombe, y: solEn(tombe.x, tombe.z) })));
    return parcelles.get(cle);
  }

  function* relever(oeil) {
    const large = portee + PAS_DU_VISITEUR, relevees = [];
    for (let cx = Math.floor((oeil.x - large) / px); cx <= Math.floor((oeil.x + large) / px); cx++) {
      for (let cz = Math.floor((oeil.z - large) / pz); cz <= Math.floor((oeil.z + large) / pz); cz++) {
        relevees.push(parcelle(cx, cz));
        yield;
      }
    }
    const proches = relevees.flat().filter(({ x, z }) => Math.hypot(x - oeil.x, z - oeil.z) <= large).slice(0, places);
    proches.forEach(({ x, y, z, angle, r }, n) => maillage.setMatrixAt(n, pose.compose(place.set(x, y, z), tour.setFromAxisAngle(debout, -angle), taille.set(1, 0.3 + 0.4 * r[1], 1))));
    maillage.count = proches.length;
    maillage.visible = proches.length > 0;
    maillage.instanceMatrix.needsUpdate = true;
  }

  let releve = null;
  function avancerLeReleve() {
    const debut = performance.now();
    while (releve && performance.now() - debut < BUDGET_MS) if (releve.next().done) releve = null;
  }

  return (oeil) => {
    if (releve) return avancerLeReleve();
    if (oeil.distanceTo(garni) < PAS_DU_VISITEUR) return;
    garni.copy(oeil);
    const auBord = Math.max(boite.min.x - oeil.x, oeil.x - boite.max.x, boite.min.y - oeil.z, oeil.z - boite.max.y);
    if (auBord < portee && oeil.y - solEn(oeil.x, oeil.z) < portee) releve = relever(garni);
    else maillage.visible = false;
  };
}
