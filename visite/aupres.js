// D'où regarder quelqu'un servir : à quelques pas, de biais, les pieds à sa hauteur et rien entre l'œil et ses mains ;
// et l'y suivre d'un geste à l'autre, tant que le visiteur reste où on l'a mis.
import * as THREE from "three";

const RECULS = [3.4, 2.4, 1.7];                                  // m
const BIAIS = [0.8, -0.8, 1.3, -1.3, 0.35, -0.35, 1.8, -1.8, 2.5, -2.5];   // rad autour de sa face
const POITRINE = 1.1, DENIVELE_ADMIS = 0.9, MARGE = 0.3;         // m
const BRAS = [-0.5, 0.5], BRAS_CACHE = 0.6;                      // m de part et d'autre de la poitrine, là où il travaille ; ce que coûte d'en perdre un de vue
const ALENTOURS = [-1.6, 1.6], ALENTOUR_CACHE = 0.45;            // m : ce qui l'entoure, qu'une embrasure cacherait
const COUDEES = 1.2, SOUS_LE_NEZ = 2, CARRURE = 0.35, DE_DOS = 0.7;   // m d'un voisin à l'œil, et du regard qui passe ; ce que coûte chacun
const AU_LARGE = 0.5, A_L_ETROIT = 3;                            // m ; ce que coûte un mur plus proche, que le cadre traverserait
const AUTOUR = Array.from({ length: 8 }, (_, k) => new THREE.Vector3(Math.cos(k * Math.PI / 4), 0, Math.sin(k * Math.PI / 4)));

const IMMOBILE = 0.5, PORTEE = 30, DEVANT_LUI = 3;               // m
const PATIENCE = 2;                                              // s : ce qu'un mur peut le cacher

const estAGauche = (de, vers, point) => (vers.x - de.x) * (point.z - de.z) > (vers.z - de.z) * (point.x - de.x);
const passeParLeVantail = (de, vers) => ({ gond, bord }) =>
  estAGauche(de, vers, gond) !== estAGauche(de, vers, bord) && estAGauche(gond, bord, de) !== estAGauche(gond, bord, vers);

/** `vue` : { place, cap, voisins }, en mètres et en radians ; `vantaux` : { gond, bord } de chaque porte qui tourne. Rend { pieds, cible }, ou null si aucun côté ne le montre. */
function placeAupresDe({ place: [x, y, z], cap, voisins = [] }, { solEn, murs, oeil, vantaux }) {
  const cible = new THREE.Vector3(x, y + POITRINE, z), regard = new THREE.Raycaster(), depuis = new THREE.Vector3();
  regard.firstHitOnly = true;

  function estLibre(de, vers) {
    if (vantaux.some(passeParLeVantail(de, vers))) return false;
    regard.set(de, vers.clone().sub(de).normalize());
    regard.far = de.distanceTo(vers) - MARGE;
    return !regard.intersectObjects(murs, false).length;
  }
  // Une pierre n'arrête que ce qui vient du dehors : l'aller et le retour, sans quoi on se tiendrait dans son corps.
  const estVu = (point) => estLibre(depuis, point) && estLibre(point, depuis);
  const horsDeSonTour = ({ gond, bord }) => Math.hypot(depuis.x - gond.x, depuis.z - gond.z) > gond.distanceTo(bord) + MARGE;
  const estAuLarge = () => vantaux.every(horsDeSonTour) && AUTOUR.every((cote) => estLibre(depuis, depuis.clone().addScaledVector(cote, AU_LARGE + MARGE)));

  function geneDesVoisins() {
    const regardVers = new THREE.Line3(depuis, cible), auPlusPres = new THREE.Vector3();
    return voisins.reduce((gene, [vx, vz]) => {
      const voisin = new THREE.Vector3(vx, cible.y, vz);
      if (Math.hypot(vx - depuis.x, vz - depuis.z) < COUDEES) return gene + SOUS_LE_NEZ;
      return gene + (regardVers.closestPointToPoint(voisin, true, auPlusPres).distanceTo(voisin) < CARRURE ? DE_DOS : 0);
    }, 0);
  }

  let meilleure = null;
  function essayer(recul, biais) {
    const px = x + Math.sin(cap + biais) * recul, pz = z + Math.cos(cap + biais) * recul;
    const sol = solEn(px, pz, y);
    if (sol === null || Math.abs(sol - y) > DENIVELE_ADMIS) return;
    depuis.set(px, sol + oeil, pz);
    const auMieux = Math.abs(biais) * 0.3 + Math.abs(sol - y) * 2 + geneDesVoisins();
    if (meilleure && auMieux >= meilleure.cout) return;
    if (!estVu(cible)) return;
    const enTravers = new THREE.Vector3(Math.cos(cap + biais), 0, -Math.sin(cap + biais));
    const combienCaches = (ecarts) => ecarts.filter((ecart) => !estVu(cible.clone().addScaledVector(enTravers, ecart))).length;
    const cout = auMieux + combienCaches(BRAS) * BRAS_CACHE + combienCaches(ALENTOURS) * ALENTOUR_CACHE + (estAuLarge() ? 0 : A_L_ETROIT);
    if (!meilleure || cout < meilleure.cout) meilleure = { pieds: [px, sol, pz], cible, cout };
  }

  // Du plus loin au plus près : à vue égale, le premier l'emporte.
  for (const recul of RECULS) for (const biais of BIAIS) essayer(recul, biais);
  return meilleure;
}

/** `seTenir(pieds, cible)` y mène le visiteur, `place()` dit où il est, `suivreDuRegard(point, dt)` tourne sa tête. `suivre(vue, vantaux)` à chaque arrêt de celui qui sert, `regarder(pieds, dt)` tant qu'il est là ; `rejoindre()` rend faux quand rien ne le montre, `attendre()` l'attend là où l'on est ; `estAMoinsDe(portee)`, nul quand personne ne sert. */
export function aupresDeCeluiQuiSert({ seTenir, place, suivreDuRegard, ...lieux }) {
  let tenue = null, vue = null, vantaux = () => [], perduDepuis = 0;
  const poitrine = new THREE.Vector3(), avant = new THREE.Vector3(), regard = Object.assign(new THREE.Raycaster(), { firstHitOnly: true });
  const estResteLa = () => tenue !== null && tenue.distanceTo(place()) < IMMOBILE;
  async function allerA(voulue) {
    if (!voulue) return false;
    [tenue, perduDepuis] = [null, 0];
    await seTenir(voulue.pieds, voulue.cible);
    tenue = place().clone();
    return true;
  }
  const placePour = (voulue) => placeAupresDe(voulue, { ...lieux, vantaux: vantaux() });
  const rejoindre = () => allerA(vue && placePour(vue));
  function estPerduDeVue() {
    const oeil = place(), loin = oeil.distanceTo(poitrine);
    regard.set(oeil, poitrine.clone().sub(oeil).normalize());
    regard.far = loin - MARGE;
    return loin > PORTEE || vantaux().some(passeParLeVantail(oeil, poitrine)) || regard.intersectObjects(lieux.murs, false).length > 0;
  }
  // Il marche, un mur les sépare : on le retrouve là où il va.
  function retrouver(pieds, pas) {
    perduDepuis = 0;
    const cap = Math.atan2(pas.x, pas.z), devant = pieds.clone().addScaledVector(pas.normalize(), DEVANT_LUI);
    const enVue = (ou) => placePour({ place: ou.toArray(), cap });
    allerA(enVue(devant) ?? enVue(pieds));
  }
  return {
    rejoindre,
    estAMoinsDe: (portee) => (vue ? new THREE.Vector3(...vue.place).distanceTo(place()) < portee : null),
    // On est venu voir quelqu'un qui n'est pas encore là : on le rejoint à son premier arrêt.
    attendre() { tenue = place().clone(); },
    suivre(nouvelle, lesVantaux = () => []) {
      [vue, vantaux] = [nouvelle, lesVantaux];
      if (vue && estResteLa()) rejoindre();
    },
    regarder(pieds, dt) {
      const pas = pieds.clone().sub(avant);
      avant.copy(pieds);
      if (!estResteLa()) return;
      suivreDuRegard(poitrine.copy(pieds).setY(pieds.y + POITRINE), dt);
      perduDepuis = estPerduDeVue() ? perduDepuis + dt : 0;
      if (perduDepuis > PATIENCE) retrouver(pieds, pas);
    },
  };
}
