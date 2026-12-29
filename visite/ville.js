// Jérusalem autour du Temple : `ville.bin` ne porte que le relief et les volumes des maisons (modele/blockout/pays/releve_de_la_ville.py), maillés ici.
import * as THREE from "three";
import { auFilDesImages, parTranches } from "./fil.js";
import { telecharger } from "./telechargement.js";
import { planterLesArbres } from "./arbres.js";
import { deroulerLeLointain } from "./lointain.js";
import { dresserLesTombes } from "./tombes.js";
import { peuplerLesRues } from "./vie_de_la_ville.js";
import { FENETRES_ALLUMEES, SOL_DE_LA_VILLE, matiereDeLaVille, matiereDuSol } from "./matiere_de_la_ville.js";
import { texturer } from "./textures.js";
import { ombreDeLaVille, porterSurLaVille } from "./ombre_de_la_ville.js";

const [ENCEINTE, DALLE, COURONNE, PAN, COUPOLE, FUT] = [0, 1, 2, 3, 4, 5];
const COTES_D_UNE_COUPOLE = 12, RANGS_D_UNE_COUPOLE = 4, COTES_D_UN_FUT = 8;
// Un nœud du relief sur un, deux ou quatre, selon la distance du bloc au rocher ; la jupe cache la couture d'un pas à l'autre.
const BLOC = 58, JUPE = 6;
const PAS_DU_RELIEF = [[1150, 1], [2000, 2], [Infinity, 4]];
// Cuves et panneaux ne se lisent plus au-delà, et les merlons y sont plus minces qu'un pixel.
const PORTEE_DES_ACCESSOIRES = 420;
// L'intensité de l'astre sous laquelle les fenêtres s'allument toutes, et celle où il n'en reste aucune.
const CREPUSCULE = [0.6, 1.6];

async function lire(adresse) {
  const octets = await telecharger(adresse);
  const longueur = new DataView(octets).getUint32(0, true);
  const entete = JSON.parse(new TextDecoder().decode(new Uint8Array(octets, 4, longueur)));
  return { entete, mots: new Int16Array(octets, 4 + longueur) };
}

class Maille {
  positions = []; normales = []; murs = []; reperes = []; index = [];

  sommet(x, nord, haut, n, mur, pente, code) {
    this.positions.push(x, haut, -nord);
    this.normales.push(Math.round(n[0] * 127), Math.round(n[2] * 127), Math.round(-n[1] * 127), 0);
    this.murs.push(...mur);
    this.reperes.push(pente, code);
    return this.positions.length / 3 - 1;
  }

  quad(a, b, c, d) { this.index.push(a, b, c, a, c, d); }

  geometrie() {
    const geometrie = new THREE.BufferGeometry();
    geometrie.setAttribute("position", new THREE.BufferAttribute(new Float32Array(this.positions), 3));
    geometrie.setAttribute("normal", new THREE.BufferAttribute(new Int8Array(this.normales), 4, true));
    geometrie.setAttribute("mur", new THREE.BufferAttribute(new Int16Array(this.murs), 4));
    geometrie.setAttribute("repere", new THREE.BufferAttribute(new Uint16Array(this.reperes), 2));
    geometrie.setIndex(new THREE.BufferAttribute(new Uint32Array(this.index), 1));
    geometrie.computeBoundingSphere();
    return geometrie;
  }
}

const SANS_MUR = [0, 0, 0, 0], SANS_PENTE = 32768, VERS_LE_HAUT = [0, 0, 1];

// Lit les mots d'une tuile et maille chaque volume ; tout y est en pas de 1/finesse de mètre.
class Lecteur {
  constructor(mots, debut, { finesse, z, tuile }, i, j) {
    this.mots = mots; this.k = debut; this.finesse = finesse;
    this.x0 = i * tuile; this.y0 = j * tuile; this.z0 = z;
  }

  mot() { return this.mots[this.k++]; }
  plan(x, y) { return [this.x0 + x / this.finesse, this.y0 + y / this.finesse]; }
  cote(z) { return this.z0 + z / this.finesse; }

  points(n, taille) {
    const dernier = Array(taille).fill(0);
    return Array.from({ length: n }, () => dernier.map((_, c) => (dernier[c] += this.mot())));
  }

  volume(maille) {
    const forme = this.mot(), code = this.mot() & 0xffff;
    if (forme === ENCEINTE) this.enceinte(maille, code);
    else if (forme === DALLE) this.dalle(maille, code);
    else if (forme === COURONNE) this.couronne(maille, code);
    else if (forme === PAN) this.pan(maille, code);
    else if (forme === COUPOLE) this.coupole(maille, code);
    else if (forme === FUT) this.fut(maille, code);
    else throw new Error(`ville.bin : forme ${forme} inconnue`);
  }

  enceinte(maille, code) {
    const n = this.mot(), bas = this.mot(), haut = this.mot(), points = this.points(n, 3);
    points.forEach(([x, y, sol], i) => {
      const [x1, y1, sol1] = points[(i + 1) % n];
      const longueur = Math.hypot(x1 - x, y1 - y);
      if (longueur < 2) return;
      const normale = [(y1 - y) / longueur, (x - x1) / longueur, 0];
      const pente = Math.min(65535, Math.max(0, Math.round((sol - sol1) / longueur * 256) + SANS_PENTE));
      const pose = (px, py, z, le_long, sous) => maille.sommet(...this.plan(px, py), this.cote(z), normale,
        [le_long, haut - z, Math.min(longueur, 32767), haut - sous], pente, code);
      maille.quad(pose(x, y, bas, 0, sol), pose(x1, y1, bas, longueur, sol1), pose(x1, y1, haut, longueur, sol1), pose(x, y, haut, 0, sol));
    });
  }

  dalle(maille, code) {
    const z = this.cote(this.mot());
    const [contour, ...trous] = Array.from({ length: this.mot() }, () =>
      this.points(this.mot(), 2).map(([x, y]) => new THREE.Vector2(...this.plan(x, y))));
    const poses = [contour, ...trous].flat().map((p) => maille.sommet(p.x, p.y, z, VERS_LE_HAUT, SANS_MUR, SANS_PENTE, code));
    for (const [a, b, c] of THREE.ShapeUtils.triangulateShape(contour, trous)) maille.index.push(poses[a], poses[b], poses[c]);
  }

  couronne(maille, code) {
    const z = this.cote(this.mot()), n = this.mot();
    const [dehors, dedans] = [0, 1].map(() => this.points(n, 2).map(([x, y]) =>
      maille.sommet(...this.plan(x, y), z, VERS_LE_HAUT, SANS_MUR, SANS_PENTE, code)));
    dehors.forEach((p, i) => maille.quad(p, dehors[(i + 1) % n], dedans[(i + 1) % n], dedans[i]));
  }

  pan(maille, code) {
    const points = this.points(this.mot(), 3).map(([x, y, z]) => [...this.plan(x, y), this.cote(z)]);
    const [u, v] = [1, 2].map((k) => points[k].map((c, axe) => c - points[0][axe]));
    const normale = new THREE.Vector3(...u).cross(new THREE.Vector3(...v)).normalize().toArray();
    const poses = points.map((p) => maille.sommet(...p, normale, SANS_MUR, SANS_PENTE, code));
    for (let i = 2; i < poses.length; i++) maille.index.push(poses[0], poses[i - 1], poses[i]);
  }

  rang(maille, code, [cx, cy], rayon, z, cotes, normaleDe) {
    return Array.from({ length: cotes }, (_, k) => {
      const angle = 2 * Math.PI * k / cotes, c = Math.cos(angle), s = Math.sin(angle);
      return maille.sommet(cx + rayon * c, cy + rayon * s, z, normaleDe(c, s), SANS_MUR, SANS_PENTE, code);
    });
  }

  ceinturer(maille, bas, haut) {
    bas.forEach((p, k) => maille.quad(p, bas[(k + 1) % bas.length], haut[(k + 1) % haut.length], haut[k]));
  }

  coupole(maille, code) {
    const centre = this.plan(this.mot(), this.mot()), base = this.cote(this.mot());
    const rayon = this.mot() / this.finesse, fleche = this.mot() / this.finesse;
    let bas = null;
    for (let r = 0; r <= RANGS_D_UNE_COUPOLE; r++) {
      const angle = Math.PI / 2 * r / RANGS_D_UNE_COUPOLE;
      // Une demi-ellipse : sa normale penche d'autant moins qu'elle est plate.
      const plan = Math.cos(angle) / rayon, haut = Math.sin(angle) / fleche, norme = Math.hypot(plan, haut);
      const rang = this.rang(maille, code, centre, rayon * Math.cos(angle), base + fleche * Math.sin(angle), COTES_D_UNE_COUPOLE,
        (c, s) => [c * plan / norme, s * plan / norme, haut / norme]);
      if (bas) this.ceinturer(maille, bas, rang);
      bas = rang;
    }
  }

  fut(maille, code) {
    const centre = this.plan(this.mot(), this.mot()), bas = this.cote(this.mot());
    const rayon = this.mot() / this.finesse, haut = bas + this.mot() / this.finesse;
    const [pied, col] = [bas, haut].map((z) => this.rang(maille, code, centre, rayon, z, COTES_D_UN_FUT, (c, s) => [c, s, 0]));
    this.ceinturer(maille, pied, col);
    const dessus = this.rang(maille, code, centre, rayon, haut, COTES_D_UN_FUT, () => VERS_LE_HAUT);
    for (let k = 2; k < COTES_D_UN_FUT; k++) maille.index.push(dessus[0], dessus[k - 1], dessus[k]);
  }
}

function* cotesDuRelief(mots, { finesse, z, relief: { n } }) {
  const cotes = new Float32Array(n * n);
  let debutDeLigne = 0;
  for (let ligne = 0; ligne < n * n; ligne += n) {
    let rang = debutDeLigne += mots[ligne];
    cotes[ligne] = z + rang / finesse;
    for (let k = ligne + 1; k < ligne + n; k++) cotes[k] = z + (rang += mots[k]) / finesse;
    yield;
  }
  return cotes;
}

// Un bloc du relief, au pas que sa distance au rocher permet, bordé d'une jupe.
function geometrieDuBloc(cotes, { n, origine, est, nord }, bi, bj, pas) {
  const maille = Math.hypot(...est);
  const noeud = (i, j) => [origine[0] + i * est[0] + j * nord[0], origine[1] + i * est[1] + j * nord[1]];
  const cote = (i, j) => cotes[Math.min(Math.max(j, 0), n - 1) * n + Math.min(Math.max(i, 0), n - 1)];
  const cases = Math.ceil(BLOC / pas), positions = [], normales = [], index = [];
  const cotesDuBloc = cases + 3;           // la jupe ajoute un rang de chaque côté
  for (let b = -1; b <= cases + 1; b++) for (let a = -1; a <= cases + 1; a++) {
    const jupe = a < 0 || b < 0 || a > cases || b > cases;
    const i = bi + Math.min(Math.max(a, 0) * pas, BLOC), j = bj + Math.min(Math.max(b, 0) * pas, BLOC);
    const [x, y] = noeud(i, j);
    positions.push(x, cote(i, j) - (jupe ? JUPE : 0), -y);
    const versEst = (cote(i - pas, j) - cote(i + pas, j)) / (2 * pas * maille), versNord = (cote(i, j - pas) - cote(i, j + pas)) / (2 * pas * maille);
    const nx = (versEst * est[0] + versNord * nord[0]) / maille, ny = (versEst * est[1] + versNord * nord[1]) / maille, norme = Math.hypot(nx, ny, 1);
    normales.push(Math.round(nx / norme * 127), Math.round(127 / norme), Math.round(-ny / norme * 127), 0);
  }
  for (let b = 0; b < cotesDuBloc - 1; b++) for (let a = 0; a < cotesDuBloc - 1; a++) {
    const p = b * cotesDuBloc + a;
    index.push(p, p + 1, p + cotesDuBloc + 1, p, p + cotesDuBloc + 1, p + cotesDuBloc);
  }
  const geometrie = new THREE.BufferGeometry();
  geometrie.setAttribute("position", new THREE.BufferAttribute(new Float32Array(positions), 3));
  geometrie.setAttribute("normal", new THREE.BufferAttribute(new Int8Array(normales), 4, true));
  geometrie.setIndex(new THREE.BufferAttribute(new Uint16Array(index), 1));
  geometrie.computeBoundingSphere();
  return geometrie;
}

function poser(groupe, nom, geometrie, matiere, ombre) {
  const maillage = new THREE.Mesh(geometrie, matiere);
  maillage.name = nom;
  maillage.castShadow = ombre;
  maillage.receiveShadow = true;
  maillage.matrixAutoUpdate = false;
  groupe.add(maillage);
  return maillage;
}

// Du plan de la scène à la carte du sol, qui couvre le relief, et des mètres autour du rocher à la scène.
function reperesDuRelief({ n, origine: [ox, oy], est, nord }) {
  const versLaScene = new THREE.Matrix3().set(est[0], nord[0], ox, est[1], nord[1], oy, 0, 0, 1);
  const versLesNoeuds = versLaScene.clone().invert();
  const maille = Math.hypot(...est), milieu = (n - 1) / 2;
  return {
    versLaCarte: new THREE.Matrix3().makeScale(1 / (n - 1), 1 / (n - 1)).multiply(versLesNoeuds),
    duRocher: (e, no) => new THREE.Vector3(milieu + e / maille, milieu + no / maille, 1),
    versLaScene, versLesNoeuds,
  };
}

// Les deux triangles qu'affiche `geometrieDuBloc` : un carré courbe s'en écartait de douze centimètres, et les passants flottaient.
const coteEn = (cotes, n, i, j) => {
  const a = Math.min(Math.max(Math.floor(i), 0), n - 2), b = Math.min(Math.max(Math.floor(j), 0), n - 2), u = i - a, v = j - b;
  const c = (p, q) => cotes[(b + q) * n + a + p];
  const coin = u > v ? c(1, 0) : c(0, 1);
  return c(0, 0) * (1 - Math.max(u, v)) + coin * Math.abs(u - v) + c(1, 1) * Math.min(u, v);
};

async function chargerLaCarteDuSol(versLaCarte, cote) {
  const [carte, teintes] = await Promise.all([
    texturer("./matieres/sol_de_la_ville.webp", { cote, sorte: "couleur" }),
    texturer("./matieres/teintes_du_sol.webp", { colorSpace: THREE.SRGBColorSpace }),
  ]);
  carte.anisotropy = 8;
  Object.assign(SOL_DE_LA_VILLE.uCarteDuSol, { value: carte });
  Object.assign(SOL_DE_LA_VILLE.uTeintesDuSol, { value: teintes });
  SOL_DE_LA_VILLE.uVersLaCarte.value.copy(versLaCarte);
}

/** La ville et son relief : `groupe` à poser dans la scène, `solides` ce qu'on heurte, `suivre(oeil, astre)` à appeler avant chaque image. */
export async function batirLaVille({ accessoires: avecAccessoires, feuilles, ombre, sol: coteDuSol, tombes, jeux, renderer, scene }) {
  const { entete, mots } = await lire("./ville.bin");
  const groupe = new THREE.Group();
  groupe.name = "pays";
  const matiere = matiereDeLaVille(jeux), sol = matiereDuSol(jeux);
  const solides = [], accessoires = [];

  const { relief } = entete, cotes = await auFilDesImages(cotesDuRelief(mots, entete)), blocs = [];
  const { versLaCarte, versLaScene, versLesNoeuds, duRocher } = reperesDuRelief(relief);
  const carteChargee = chargerLaCarteDuSol(versLaCarte, coteDuSol);
  const placeDe = (e, n) => {
    const noeud = duRocher(e, n), y = coteEn(cotes, relief.n, noeud.x, noeud.y), { x, y: nord } = noeud.applyMatrix3(versLaScene);
    return { x, y, z: -nord };
  };
  const noeudSous = new THREE.Vector3();
  const solEn = (x, z) => {
    noeudSous.set(x, -z, 1).applyMatrix3(versLesNoeuds);
    return coteEn(cotes, relief.n, noeudSous.x, noeudSous.y);
  };
  const rocher = placeDe(0, 0);
  for (let j = 0; j < relief.n - 1; j += BLOC) for (let i = 0; i < relief.n - 1; i += BLOC) blocs.push([i, j]);
  await parTranches(blocs, ([i, j]) => {
    const milieu = new THREE.Vector3(i + BLOC / 2, j + BLOC / 2, 1).applyMatrix3(versLaScene);
    const distance = Math.hypot(milieu.x - rocher.x, milieu.y + rocher.z);
    const [, pas] = PAS_DU_RELIEF.find(([portee]) => distance < portee);
    solides.push(poser(groupe, `Relief_${i}_${j}`, geometrieDuBloc(cotes, relief, i, j, pas), sol, false));
  });

  await parTranches(entete.tuiles, ([i, j, debut, nombre, principaux]) => {
    const lecteur = new Lecteur(mots, debut, entete, i, j);
    const maisons = new Maille();
    for (let v = 0; v < principaux; v++) lecteur.volume(maisons);
    if (maisons.index.length) solides.push(poser(groupe, `Ville_${i}_${j}`, maisons.geometrie(), matiere, true));
    if (!avecAccessoires || lecteur.k >= debut + nombre) return;
    const menus = new Maille();
    while (lecteur.k < debut + nombre) lecteur.volume(menus);
    accessoires.push(poser(groupe, `Ville_accessoires_${i}_${j}`, menus.geometrie(), matiere, true));
  });
  solides.forEach(porterSurLaVille);

  const [suivreLesArbres, rues, suivreLesTombes] = await Promise.all([planterLesArbres({ groupe, poser: placeDe, feuilles }),
    avecAccessoires ? peuplerLesRues({ groupe, solEn, jeux }) : null,
    tombes ? dresserLesTombes({ groupe, placeDe, solEn, portee: tombes, jeux }) : () => {},
    deroulerLeLointain({ groupe, placeDe }), carteChargee]);
  if (rues) solides.push(...rues.solides);
  const ombrer = ombre ? ombreDeLaVille(renderer, scene, { cote: ombre, centre: new THREE.Vector3(rocher.x - 250, rocher.y, rocher.z) }) : () => {};

  const versLAstre = new THREE.Vector3();
  function suivre(oeil, astre) {
    ombrer(versLAstre.copy(astre.position).sub(astre.target.position).normalize());
    FENETRES_ALLUMEES.value = 1 - THREE.MathUtils.smoothstep(astre.intensity, ...CREPUSCULE);
    suivreLesArbres(oeil);
    suivreLesTombes(oeil);
    rues?.suivre(oeil);
    for (const m of accessoires) {
      const { center, radius } = m.geometry.boundingSphere;
      m.visible = oeil.distanceTo(center) - radius < PORTEE_DES_ACCESSOIRES;
    }
  }
  return { groupe, solides, suivre, solEn, trajets: rues?.trajets ?? [] };
}
