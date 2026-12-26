// Ce qui vit dans les rues de la vieille ville : `vie_de_la_ville.json` en donne les places (modele/beit_hamikdash_vie_de_la_ville.py), les formes se maillent ici, une par carreau.
import * as THREE from "three";
import { json } from "./encyclopedie.js";
import { parTranches } from "./fil.js";
import { LANTERNES, matiereDeLaVie } from "./matiere_de_la_ville.js";

const CARREAU = 90, PORTEE = 260, OUBLI = 380;      // m : un carreau se maille à la portée du visiteur et s'oublie au-delà
// Ce que porte le quatrième canal de la teinte, lu par matiereDeLaVie.
const UNI = 0, PIERRE = 0.5, FEU = 1;

const VERS_LE_HAUT = new THREE.Vector3(0, 1, 0);

const teinteDe = (hexa) => new THREE.Color(hexa).toArray();
const BOIS = teinteDe(0x7a5a3a), BOIS_SOMBRE = teinteDe(0x4a3524), FER = teinteDe(0x2a2826), CALCAIRE = teinteDe(0xc2b8a4), TERRE_CUITE = teinteDe(0xa8613c), CORDE = teinteDe(0xb9a98a), FLAMME = teinteDe(0xffd9a0);
const TOILES = [0xd6ccb4, 0xc6b796, 0xddd6c4, 0x9aa8a8, 0xb59c74].map(teinteDe);
const AUVENTS = [[0x50685a, 0xddd5c2], [0x84504a, 0xddd5c2], [0x4c6078, 0xddd5c2], [0xb39a62, 0xddd5c2], [0x6b5540, 0xcdbb98]].map((deux) => deux.map(teinteDe));
const EPICES = [0xb8803c, 0x9a4a34, 0xc79c48, 0x7d6540, 0x85855a, 0x5e4032, 0xcdb87c].map(teinteDe);
const FRUITS = [0xc4803e, 0x9e4236, 0x6f8548, 0xc9aa56, 0x5e3a48, 0xb06a48].map(teinteDe);
const ETOFFES = [0x6e3a3c, 0x3e5068, 0x4c665c, 0xae9058, 0xd9cfba, 0x5a4458, 0x94604a].map(teinteDe);
const LESSIVE = [0xf4f2ec, 0xf4f2ec, 0xe6ecf2, 0xf0e6d6, 0x8fb0cc, 0xd8a8a0, 0xc8d0b0].map(teinteDe);
const FEUILLAGE = [0x3f5a26, 0x55702f, 0x2f4a24].map(teinteDe), FLEURS = [0xc02a34, 0xd65a7a, 0xe8e0d8].map(teinteDe);

// Tirage reproductible : la graine de chaque objet est dans le relevé.
function semer(graine) {
  let etat = (graine + 1) * 2654435761 >>> 0;
  const tirer = () => {
    etat = Math.imul(etat ^ (etat >>> 15), 2246822507) + 0x6d2b79f5 | 0;
    return ((etat ^ (etat >>> 13)) >>> 0) / 4294967296;
  };
  return { tirer, entre: (a, b) => a + (b - a) * tirer(), parmi: (liste) => liste[Math.floor(tirer() * liste.length)] };
}

// Le repère d'un objet : u le long de la façade, v en sort, w monte ; les formes s'y écrivent en mètres.
class Repere {
  constructor(origine, versLaRue) {
    this.origine = origine;
    this.v = versLaRue;
    this.u = new THREE.Vector3(versLaRue.z, 0, -versLaRue.x);
  }

  point([u, v, w]) { return new THREE.Vector3(0, w, 0).add(this.origine).addScaledVector(this.u, u).addScaledVector(this.v, v); }
}

class Maille {
  positions = []; normales = []; teintes = []; index = [];

  sommet(p, n, [r, v, b], genre) {
    this.positions.push(p.x, p.y, p.z);
    this.normales.push(Math.round(n.x * 127), Math.round(n.y * 127), Math.round(n.z * 127), 0);
    this.teintes.push(Math.round(Math.sqrt(r) * 255), Math.round(Math.sqrt(v) * 255), Math.round(Math.sqrt(b) * 255), Math.round(genre * 255));
    return this.positions.length / 3 - 1;
  }

  // Quatre points en tournant, la face du côté d'où ils tournent à gauche.
  face(points, teinte, genre = UNI) {
    const n = points[1].clone().sub(points[0]).cross(points[2].clone().sub(points[0])).normalize();
    const [a, b, c, d] = points.map((p) => this.sommet(p, n, teinte, genre));
    this.index.push(a, b, c);
    if (d !== undefined) this.index.push(a, c, d);
  }

  boite(repere, [u0, v0, w0], [u1, v1, w1], teinte, genre) {
    const p = (u, v, w) => repere.point([u, v, w]);
    this.face([p(u0, v1, w0), p(u0, v1, w1), p(u1, v1, w1), p(u1, v1, w0)].reverse(), teinte, genre);
    this.face([p(u0, v0, w0), p(u0, v0, w1), p(u1, v0, w1), p(u1, v0, w0)], teinte, genre);
    this.face([p(u0, v0, w0), p(u0, v1, w0), p(u0, v1, w1), p(u0, v0, w1)].reverse(), teinte, genre);
    this.face([p(u1, v0, w0), p(u1, v1, w0), p(u1, v1, w1), p(u1, v0, w1)], teinte, genre);
    this.face([p(u0, v0, w1), p(u0, v1, w1), p(u1, v1, w1), p(u1, v0, w1)].reverse(), teinte, genre);
    this.face([p(u0, v0, w0), p(u0, v1, w0), p(u1, v1, w0), p(u1, v0, w0)], teinte, genre);
  }

  // Une nappe souple : `lieu(s, t)` en rend chaque point, `teinte(s, t)` la couleur ; ses normales se lisent sur ses voisins.
  nappe([colonnes, rangs], lieu, teinte) {
    const E = 0.02, debut = this.positions.length / 3;
    for (let j = 0; j <= rangs; j++) for (let i = 0; i <= colonnes; i++) {
      const s = i / colonnes, t = j / rangs, p = lieu(s, t);
      const n = lieu(s + E, t).sub(p).cross(lieu(s, t + E).sub(p));
      // À la pointe d'un tas la nappe se referme : une normale nulle donnerait un pixel invalide, que le halo étale en carrés noirs.
      if (n.lengthSq() < 1e-12) n.copy(VERS_LE_HAUT); else n.normalize();
      this.sommet(p, n, teinte(s, t), UNI);
    }
    for (let j = 0; j < rangs; j++) for (let i = 0; i < colonnes; i++) {
      const a = debut + j * (colonnes + 1) + i, b = a + colonnes + 1;
      this.index.push(a, a + 1, b + 1, a, b + 1, b);
    }
  }

  // Un tas rond, d'épices ou de fruits : bosselé si `grain`.
  tas(repere, [u, v, w], [rayon, hauteur], teinte, grain, { entre }) {
    this.nappe([9, 3], (s, t) => {
      const angle = -s * 2 * Math.PI, r = rayon * (1 - t);
      return repere.point([u + r * Math.cos(angle), v + r * Math.sin(angle), w + hauteur * (1 - Math.abs(1 - t) ** 1.6)]);
    }, () => teinte.map((c) => c * entre(1 - grain, 1 + grain)));
  }

  geometrie() {
    const geometrie = new THREE.BufferGeometry();
    geometrie.setAttribute("position", new THREE.BufferAttribute(new Float32Array(this.positions), 3));
    geometrie.setAttribute("normal", new THREE.BufferAttribute(new Int8Array(this.normales), 4, true));
    geometrie.setAttribute("teinte", new THREE.BufferAttribute(new Uint8Array(this.teintes), 4, true));
    const Rang = this.positions.length / 3 > 65535 ? Uint32Array : Uint16Array;
    geometrie.setIndex(new THREE.BufferAttribute(new Rang(this.index), 1));
    geometrie.computeBoundingSphere();
    return geometrie;
  }
}

// Une nappe de table se salit : bure, jute et indigo passé.
const NAPPES = [0x7c6a50, 0x8e7a58, 0x53585e, 0x6b4c40, 0x94886e].map(teinteDe);

const LONGUEUR_D_UN_ETAL = 2.5, HAUTEUR_DE_TABLE = 0.78;

function auvent(maille, repere, hasard) {
  const rayures = hasard.parmi(AUVENTS), portee = hasard.entre(1.3, 1.7), demi = LONGUEUR_D_UN_ETAL / 2 + 0.15;
  const bas = hasard.entre(2.15, 2.35), haut = bas + 0.55;
  const raie = (s) => rayures[Math.floor(Math.min(s, 0.999) * 10) % 2];
  maille.nappe([20, 3], (s, t) => repere.point([demi - 2 * demi * s, 0.03 + portee * t, haut + (bas - haut) * t - 0.05 * Math.sin(Math.PI * t)]), raie);
  maille.nappe([20, 1], (s, t) => repere.point([demi - 2 * demi * s, 0.03 + portee, bas - t * (0.16 + 0.05 * Math.cos(s * 20 * Math.PI))]), raie);
}

function denrees(maille, repere, hasard) {
  const epices = hasard.tirer() < 0.45, teintes = epices ? EPICES : FRUITS;
  const demi = LONGUEUR_D_UN_ETAL / 2, colonnes = 4, large = LONGUEUR_D_UN_ETAL / colonnes;
  maille.boite(repere, [-demi, 0.12, -0.5], [demi, 0.92, HAUTEUR_DE_TABLE - 0.05], hasard.parmi(NAPPES));
  maille.boite(repere, [-demi - 0.04, 0.08, HAUTEUR_DE_TABLE - 0.05], [demi + 0.04, 0.96, HAUTEUR_DE_TABLE], BOIS);
  for (let c = 0; c < colonnes; c++) for (const [v, w] of [[0.30, 0.24], [0.71, 0.08]]) {
    const u = -demi + large * (c + 0.5), h = HAUTEUR_DE_TABLE + w;
    maille.boite(repere, [u - large * 0.45, v - 0.19, HAUTEUR_DE_TABLE], [u + large * 0.45, v + 0.19, h], epices ? BOIS_SOMBRE : BOIS);
    maille.tas(repere, [u, v, h - 0.01], [0.21, epices ? 0.22 : 0.13], hasard.parmi(teintes), epices ? 0.05 : 0.28, hasard);
  }
}

// Des étoffes pliées sur la table, d'autres pendues à une perche devant le mur.
function tissus(maille, repere, hasard) {
  const demi = LONGUEUR_D_UN_ETAL / 2;
  maille.boite(repere, [-demi, 0.35, -0.5], [demi, 0.95, 0.55], BOIS_SOMBRE);
  for (let c = 0; c < 5; c++) for (let pile = 0; pile < 3; pile++)
    maille.boite(repere, [-demi + 0.06 + c * 0.49, 0.40, 0.55 + pile * 0.07], [-demi + 0.49 + c * 0.49, 0.88, 0.615 + pile * 0.07], hasard.parmi(ETOFFES));
  maille.boite(repere, [-demi, 0.16, 2.02], [demi, 0.19, 2.05], FER);
  for (let c = 0; c < 6; c++) {
    const u = -demi + 0.05 + c * 0.41, longueur = hasard.entre(0.9, 1.35), teinte = hasard.parmi(ETOFFES), bande = hasard.parmi(ETOFFES), phase = hasard.entre(0, 6);
    maille.nappe([5, 5], (s, t) => repere.point([u + 0.36 * s, 0.19 + 0.035 * Math.sin(s * 9 + phase) * (0.4 + t), 2.03 - longueur * t]), (s, t) => (t > 0.75 ? bande : teinte));
  }
}

function etal(maille, repere, hasard) {
  auvent(maille, repere, hasard);
  (hasard.tirer() < 0.6 ? denrees : tissus)(maille, repere, hasard);
}

function lanterne(maille, repere) {
  maille.boite(repere, [-0.05, 0, 3.02], [0.05, 0.03, 3.42], FER);
  maille.boite(repere, [-0.015, 0, 3.36], [0.015, 0.46, 3.39], FER);
  maille.boite(repere, [-0.085, 0.36, 2.98], [0.085, 0.53, 3.22], FLAMME, FEU);
  for (const [u, v] of [[-0.1, 0.345], [0.08, 0.345], [-0.1, 0.525], [0.08, 0.525]]) maille.boite(repere, [u, v, 2.95], [u + 0.02, v + 0.02, 3.25], FER);
  maille.boite(repere, [-0.11, 0.335, 2.93], [0.11, 0.555, 2.96], FER);
  const pointe = repere.point([0, 0.445, 3.38]), toit = [[-0.13, 0.315], [0.13, 0.315], [0.13, 0.575], [-0.13, 0.575]].map(([u, v]) => repere.point([u, v, 3.24]));
  toit.forEach((p, k) => maille.face([toit[(k + 1) % 4], p, pointe], FER));
}

function pot(maille, repere, hasard) {
  const rayon = hasard.entre(0.15, 0.24), haut = rayon * 1.7, fleur = hasard.parmi(FLEURS);
  maille.nappe([9, 2], (s, t) => {
    const angle = s * 2 * Math.PI, r = rayon * (0.72 + 0.28 * Math.min(t * 1.3, 1));
    return repere.point([r * Math.cos(angle), r * Math.sin(angle), -0.1 + (haut + 0.1) * t]);
  }, () => TERRE_CUITE);
  maille.nappe([8, 5], (s, t) => {
    const angle = -s * 2 * Math.PI, monte = Math.PI * t, bosse = 1 + 0.22 * Math.sin(s * 25 + t * 11);
    return repere.point([rayon * 1.35 * bosse * Math.sin(monte) * Math.cos(angle), rayon * 1.35 * bosse * Math.sin(monte) * Math.sin(angle), haut + rayon * (1.1 - 1.2 * Math.cos(monte))]);
  }, () => (hasard.tirer() < 0.2 ? fleur : hasard.parmi(FEUILLAGE)));
}

// D'une façade à l'autre : `a` et `b` à hauteur du sol, `travers` de l'une à l'autre, `long` suit la rue.
function traversee(a, b) {
  const travers = b.clone().sub(a).setY(0), large = travers.length();
  travers.divideScalar(large);
  return { large, travers, long: new THREE.Vector3(-travers.z, 0, travers.x), sol: Math.max(a.y, b.y) };
}

function linge(maille, a, b, hasard) {
  const { large, travers, long, sol } = traversee(a, b), haut = sol + hasard.entre(4.4, 5.8), creux = hasard.entre(0.12, 0.3);
  const corde = (d) => a.clone().addScaledVector(travers, d).setY(haut - creux * Math.sin(Math.PI * d / large));
  maille.nappe([8, 1], (s, t) => corde(s * large).add(new THREE.Vector3(0, 0.014 * t, 0)), () => CORDE);
  let d = hasard.entre(0.35, 0.8);
  while (d < large - 0.8) {
    const drap = hasard.tirer() < 0.3, largeur = Math.min(drap ? hasard.entre(1.1, 1.6) : hasard.entre(0.42, 0.75), large - 0.3 - d);
    const longueur = drap ? hasard.entre(1.1, 1.5) : hasard.entre(0.55, 0.95), teinte = hasard.parmi(LESSIVE), phase = hasard.entre(0, 6), vent = hasard.entre(-0.12, 0.12);
    const depart = d;
    maille.nappe([6, 4], (s, t) => corde(depart + largeur * s).add(new THREE.Vector3(0, -longueur * t, 0))
      .addScaledVector(long, t * (vent + 0.07 * Math.sin(s * 8 + t * 2.5 + phase))), () => teinte);
    d += largeur + hasard.entre(0.08, 0.35);
  }
}

const PANS_D_UN_ARC = 12, EPAISSEUR_A_LA_CLE = 0.55, PRISE_DANS_LE_MUR = 0.2;

function arc(maille, a, b, hasard) {
  const { large, travers, long, sol } = traversee(a, b), demi = large / 2, fleche = Math.min(demi, 1.3);
  const naissance = sol + hasard.entre(2.7, 3.2), dessus = naissance + fleche + EPAISSEUR_A_LA_CLE, epaisseur = hasard.entre(0.35, 0.7);
  const milieu = a.clone().lerp(b, 0.5);
  const en = (d, y, cote) => milieu.clone().addScaledVector(travers, d).addScaledVector(long, cote * epaisseur).setY(y);
  const joue = demi + PRISE_DANS_LE_MUR;
  const voute = Array.from({ length: PANS_D_UN_ARC + 1 }, (_, k) => {
    const angle = Math.PI * k / PANS_D_UN_ARC;
    return [-demi * Math.cos(angle), naissance + fleche * Math.sin(angle)];
  });
  const points = [[-joue, naissance], ...voute, [joue, naissance]];
  for (let k = 1; k < points.length; k++) {
    const [[d0, y0], [d1, y1]] = [points[k - 1], points[k]], clarte = hasard.entre(0.90, 1.08), ton = CALCAIRE.map((c) => c * clarte);
    maille.face([en(d0, y0, 1), en(d1, y1, 1), en(d1, dessus, 1), en(d0, dessus, 1)], ton, PIERRE);
    maille.face([en(d1, y1, -1), en(d0, y0, -1), en(d0, dessus, -1), en(d1, dessus, -1)], ton, PIERRE);
    maille.face([en(d0, y0, -1), en(d1, y1, -1), en(d1, y1, 1), en(d0, y0, 1)], ton, PIERRE);
  }
  maille.face([en(-joue, dessus, 1), en(joue, dessus, 1), en(joue, dessus, -1), en(-joue, dessus, -1)], CALCAIRE, PIERRE);
}

function toile(maille, a, b, hasard) {
  const { large, travers, long, sol } = traversee(a, b), teinte = hasard.parmi(TOILES), demi = hasard.entre(1.7, 2.3);
  const hauts = [sol + hasard.entre(3.3, 4), sol + hasard.entre(3.3, 4)], creux = hasard.entre(0.25, 0.5), phase = hasard.entre(0, 6);
  maille.nappe([10, 6], (s, t) => a.clone().addScaledVector(travers, large * s).addScaledVector(long, demi * (1 - 2 * t))
    .setY(hauts[0] + (hauts[1] - hauts[0]) * s - creux * Math.sin(Math.PI * s) * (0.7 + 0.3 * Math.sin(Math.PI * t)) + 0.04 * Math.sin(t * 14 + phase) * Math.sin(Math.PI * s)), () => teinte);
}

// Au-delà de ce rayon une lanterne n'est plus qu'un point : sa flaque sur le mur ne se voit pas.
const PORTEE_D_UNE_LANTERNE = 60, PAS_DU_VISITEUR = 3;      // m

/** Rend `suivre(oeil)`, qui garde allumées les lanternes les plus proches ; la plus lointaine gardée s'éteint avant d'être remplacée. */
function allumerLesPlusProches(flammes) {
  const places = LANTERNES.value, tenu = new THREE.Vector3(Infinity, 0, 0);
  return (oeil) => {
    if (oeil.distanceTo(tenu) < PAS_DU_VISITEUR) return;
    tenu.copy(oeil);
    const proches = flammes.map((flamme) => ({ flamme, loin: flamme.distanceTo(oeil) })).filter(({ loin }) => loin < PORTEE_D_UNE_LANTERNE).sort((a, b) => a.loin - b.loin);
    const rayon = proches[places.length]?.loin ?? PORTEE_D_UNE_LANTERNE;
    places.forEach((place, k) => {
      const proche = proches[k];
      if (proche) place.set(...proche.flamme.toArray(), 1 - THREE.MathUtils.smoothstep(proche.loin, rayon * 0.6, rayon));
      else place.set(0, -1e4, 0, 0);
    });
  };
}

const CONTRE_UN_MUR = { etals: etal, lanternes: lanterne, pots: pot }, EN_TRAVERS = { linges: linge, arcs: arc, toiles: toile };

/** Les rues habitées, posées dans `groupe` : `solEn(x, z)` rend la cote du sol. Rend `suivre(oeil)` et les `solides` qu'on contourne. */
export async function peuplerLesRues({ groupe, solEn, jeux }) {
  const places = await json("./vie_de_la_ville.json"), carreaux = new Map();
  const auSol = (x, z) => new THREE.Vector3(x / 100, solEn(x / 100, z / 100), z / 100);
  const ranger = (x, z, poser) => {
    const cle = `${Math.floor(x / 100 / CARREAU)}_${Math.floor(z / 100 / CARREAU)}`;
    if (!carreaux.has(cle)) carreaux.set(cle, []);
    carreaux.get(cle).push(poser);
  };
  for (const [genre, former] of Object.entries(CONTRE_UN_MUR)) for (const [x, z, cap, graine] of places[genre]) ranger(x, z, (maille, corps) => {
    const repere = new Repere(auSol(x, z), new THREE.Vector3(Math.sin(cap / 1000), 0, Math.cos(cap / 1000)));
    former(maille, repere, semer(graine));
    if (genre === "etals") corps.boite(repere, [-LONGUEUR_D_UN_ETAL / 2, 0, -0.6], [LONGUEUR_D_UN_ETAL / 2, 0.95, 1.9], FER);
  });
  for (const [genre, former] of Object.entries(EN_TRAVERS)) for (const [xa, za, xb, zb, graine] of places[genre])
    ranger(xa, za, (maille) => former(maille, auSol(xa, za), auSol(xb, zb), semer(graine)));

  const suivreLesLanternes = allumerLesPlusProches(places.lanternes.map(([x, z, cap]) =>
    auSol(x, z).add(new THREE.Vector3(Math.sin(cap / 1000) * 0.6, 3.05, Math.cos(cap / 1000) * 0.6))));
  const matiere = matiereDeLaVie(jeux), solides = [];
  const poser = (nom, geometrie) => {
    const maillage = Object.assign(new THREE.Mesh(geometrie, matiere), { name: nom, matrixAutoUpdate: false });
    groupe.add(maillage);
    return maillage;
  };
  const mailler = ({ cle, poses }) => {
    const maille = new Maille(), corps = new Maille();
    for (const former of poses) former(maille, corps);
    return { cle, maille, corps };
  };
  // On passe sous le linge et les arcs : aucun rayon ne les cherche.
  const habiter = (carreau) => {
    carreau.rue = Object.assign(poser(`Vie_${carreau.cle}`, mailler(carreau).maille.geometrie()), { castShadow: true, receiveShadow: true, raycast() {} });
  };
  const oublier = (carreau) => {
    groupe.remove(carreau.rue);
    carreau.rue.geometry.dispose();
    carreau.rue = null;
  };
  const tous = [...carreaux].map(([cle, poses]) => {
    const [i, j] = cle.split("_").map(Number);
    return { cle, poses, x: (i + 0.5) * CARREAU, z: (j + 0.5) * CARREAU, rue: null };
  });
  // Seuls les étals se heurtent, et leurs boîtes ne pèsent rien : elles se posent toutes.
  await parTranches(tous, (carreau) => {
    const { corps } = mailler(carreau);
    if (corps.index.length) solides.push(Object.assign(poser(`Etals_${carreau.cle}`, corps.geometrie()), { visible: false }));
  });
  // Le premier carreau fait compiler leur matière avec la ville.
  habiter(tous[0]);
  return {
    solides, trajets: places.passants,
    suivre(oeil) {
      suivreLesLanternes(oeil);
      let prochain = null, auPlusPres = PORTEE;
      for (const carreau of tous) {
        const loin = Math.hypot(carreau.x - oeil.x, carreau.z - oeil.z) - CARREAU * Math.SQRT1_2;
        if (carreau.rue) carreau.rue.visible = loin < PORTEE;
        if (carreau.rue && loin > OUBLI) oublier(carreau);
        if (carreau.rue || loin >= auPlusPres) continue;
        prochain = carreau;
        auPlusPres = loin;
      }
      // Un par image, le plus proche d'abord : tous d'un coup, la marche se figeait.
      if (prochain) habiter(prochain);
    },
  };
}
