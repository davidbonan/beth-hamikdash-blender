// Le marcheur : ses pieds sur le dallage, ses collisions, son vol libre, et la tête qu'il tourne.
import * as THREE from "three";
import { AMA } from "./partage.js";
import { PAS, SOUS_PAS } from "./trajet.js";

export { AMA };
export const OEIL = 1.55;        // yeux d'un homme de l'époque (1,65 m), sous les 1,75 m des silhouettes
export const HAUTEUR_LIBRE = OEIL + 0.25;   // m : sous moins, la tête touche
// Les degrés du 'Heil, de Nikanor et de l'Oulam font tous 1/2 ama — 0,24 m de haut
// comme de giron. La garde se place juste au-dessus de MONTEE et ne porte qu'à une
// peau : la première contremarche qu'elle voit est deux girons plus loin, jamais
// celle qu'on s'apprête à gravir.
// MONTEE suit la plus haute marche du parcours : celle d'une ama qui porte le Doukhan
// (Middot 2:6, selon R. Eliézer ben Yaakov), sur toute la largeur de la cour. À 0,28 m, l'Azara restait hors d'atteinte.
const MONTEE = AMA + 0.02;
const CHUTE = 0.60;        // au-delà, il n'y a pas de sol : le pas est refusé
const FENTE = 0.25;        // un pied : le vide plus étroit que lui s'enjambe sans y penser
// Ce qu'un repère d'entrée peut manquer son sol, en plus ou en moins. Il donne sa
// hauteur à la main, et la fenêtre de la marche est celle d'un pas : trois des neuf
// étaient 2,5 amot au-dessus de leur dallage, et on s'y posait en l'air.
const APLOMB = 1.5;
const COURSE = 2.4;       // multiplicateur
const GARDE = 0.06;       // peau du rayon de garde, devant le marcheur
const GLISSE_MIN = 0.25;  // part du pas qui longe le mur : en deçà, on le prend de face et l'on s'arrête
// Dans une vis, le regard tourne avec le pas : à 3,4 m/s autour d'un noyau, il faisait 400°/s.
const VIS_PAS = 1.2;      // m/s
const VIS_MARGE = 0.2;    // m : l'épaule ne frotte ni le noyau ni la paroi
const VOL = 9.0;          // m/s en vol, une fois haut
// Près du sol, l'air se traverse au pas : on ne file qu'en prenant de la hauteur.
const CROISIERE = 6;      // m au-dessus du sol
// À moins d'un empan d'un sol libre, on s'y pose ; plus haut, relâché, on reste suspendu.
const PRISE = 0.5;        // m
const DESCENTE = 0.1;     // m/s : en deçà, on vole à niveau
// Le pas ne s'établit ni ne s'éteint d'un coup : une vitesse qui bascule de 0 à 3,4
// m/s à l'image près se lit en saccade, et c'est elle qu'on prend pour un manque de
// framerate. 0,09 s, c'est trente centimètres de glissé à l'arrêt — le pied qui se pose.
const REPONSE = 0.09;
// m/s² : la réponse seule lançait un homme à la course en un dixième de seconde.
const DEPART = 7, FREINAGE = 9;
// Des degrés s'annoncent un grand pas devant ; le dernier quitté, l'allure se reprend sur le palier.
const DEVANT = [0.95, 0.5], RAIDE = 0.36, RESTE = 0.75, SONDE = 0.12;   // m
const LISSAGE_REGARD = 0.045;
const REGARD_QUI_ACCOMPAGNE = 0.7;   // s
const HAUT_DU_MONDE = 400;   // m : au-dessus du plus haut toit
const BAS_DU_MONDE = -200;   // m : sous le fond de la ville basse

const SOLS_GARDES = 4;

export function marcheur(camera, murs, vis) {
  const BAS = new THREE.Vector3(0, -1, 0);
  const versLeBas = new THREE.Raycaster();
  const versLAvant = new THREE.Raycaster();
  versLAvant.firstHitOnly = true;
  const versLaVerticale = new THREE.Raycaster();

  const sonde = new THREE.Vector3();
  const normale = new THREE.Vector3(), glisse = new THREE.Vector3(), ecart = new THREE.Vector3();

  // Immobile ou en vol stationnaire, le même rayon se tirait à chaque image : ses derniers sols se gardent, tant que les murs ne changent pas.
  const solsTires = [];
  let mursConnus = murs.length;
  function solSous(origine, portee) {
    if (murs.length !== mursConnus) {
      solsTires.length = 0;
      mursConnus = murs.length;
    }
    const tire = solsTires.find((t) => t.portee === portee && t.origine.equals(origine));
    if (tire) return tire.sol;
    const sol = premierSol(origine, portee);
    solsTires.unshift({ origine: origine.clone(), portee, sol });
    solsTires.length = Math.min(solsTires.length, SOLS_GARDES);
    return sol;
  }

  // Une face tournée vers le bas — le dessous d'un mur posé sur la dalle — n'est pas
  // un sol : sans ce filtre on marche à l'intérieur des murs.
  function premierSol(origine, portee) {
    versLeBas.set(origine, BAS);
    versLeBas.far = portee;
    for (const t of versLeBas.intersectObjects(murs, false)) {
      if (!t.face || t.face.normal.y > 0.25) return t.point.y;
    }
    return null;
  }

  // Volumes fermés : un dessus franchi en descendant y fait entrer, un dessous en fait sortir ; un sol enfoui n'en est pas un.
  function solsLibres(x, z) {
    const dessus = traversees(sonde.set(x, HAUT_DU_MONDE, z), BAS, 1);
    const dessous = traversees(sonde.set(x, BAS_DU_MONDE, z), HAUT, -1);
    const faces = [...dessus, ...dessous].sort((a, b) => b.y - a.y);
    const sols = [];
    let profondeur = 0, plafond = Infinity;
    for (const { y, sens } of faces) {
      if (sens < 0) {
        profondeur = Math.max(0, profondeur - 1);
        if (profondeur === 0) plafond = y;
        continue;
      }
      if (profondeur === 0) sols.push({ y, libre: plafond - y });
      profondeur++;
    }
    return sols;
  }

  // `sens` 1 : les faces tournées vers le haut, rencontrées en descendant ; -1 : vers le bas, en montant.
  function traversees(origine, direction, sens) {
    versLaVerticale.set(origine, direction);
    versLaVerticale.far = Infinity;
    return versLaVerticale.intersectObjects(murs, false)
      .filter((t) => t.face && normale.copy(t.face.normal).transformDirection(t.object.matrixWorld).y * sens > 0.25)
      .map((t) => ({ y: t.point.y, sens }));
  }

  function solEn(x, z, piedsY) {
    return solSous(sonde.set(x, piedsY + MONTEE, z), MONTEE + CHUTE);
  }

  // Le pas qui arrive sur du vide regarde un pied plus loin dans le même sens : une fente
  // plus étroite qu'un pied ne fait tomber personne. Un quart d'ama d'air sépare la tête
  // du kevesh de l'autel (Zeva'him 62b), un cheveu le petit kevesh du sovev — et le rayon
  // de sol, tiré en un point, y tombait à chaque fois : l'autel ne se montait pas.
  function solEnjambe(x, z, piedsY, direction) {
    return solEn(x, z, piedsY) ?? solEn(x + direction.x * FENTE, z + direction.z * FENTE, piedsY);
  }

  // Le rayon de garde part AU-DESSUS de ce qui est franchissable. Plus bas, il heurtait
  // la deuxième marche avant qu'on ait gravi la première : les degrés du 'Heil et de
  // Nikanor font 1/2 ama — 0,24 m — et un corps de 0,38 m de rayon en couvre deux. Tout
  // ce qui est sous MONTEE se monte ; la garde ne juge donc que ce qui est au-dessus,
  // et sa portée se limite à une peau, pas au rayon du corps.
  function murDevant(depuis, piedsY, direction, distance) {
    versLAvant.far = distance + GARDE;
    for (const hauteur of [MONTEE + 0.02, 1.55]) {
      versLAvant.set(new THREE.Vector3(depuis.x, piedsY + hauteur, depuis.z), direction);
      const [touche] = versLAvant.intersectObjects(murs, false);
      if (touche) return touche;
    }
    return null;
  }

  let piedsY = 0;
  const avant = new THREE.Vector3(), droite = new THREE.Vector3();
  const HAUT = new THREE.Vector3(0, 1, 0), pas = new THREE.Vector3();
  // Le clavier et le pouce aboutissent tous deux à `voulu` : la marche n'en connaît
  // qu'un, et ses collisions valent donc pour les deux.
  const voulu = new THREE.Vector3(), lisse = new THREE.Vector3();

  // Le Temple ne se laisse pas traverser n'importe où : on monte à l'Ezrat Nashim par
  // les douze degrés du 'Heil, à l'Azara par les quinze marches, et l'autel se contourne.
  // C'est l'architecture, pas un défaut — mais un modèle se regarde aussi d'ailleurs que
  // d'où l'on a le droit de se tenir : quitter le sol, c'est traverser murs et dalles.
  let vol = false;
  // La dalle que C vient de traverser exprès : on n'y retombe pas.
  let solTraverse = null;
  // Posé en tenant C : il faut le relâcher avant de passer sous ce sol.
  let attendreLeRelache = false;

  function tenirLeVol(enVol) {
    vol = enVol;
  }

  const ALLURE = { pas: PAS, course: COURSE };
  let allure = ALLURE, partDeCourse = 0;
  // `marches` : m qui restent à faire du pas des degrés ; `depuis` : m faits depuis la dernière sonde.
  const escalier = { marches: 0, depuis: Infinity };

  function guetterLesMarches(direction, distance) {
    escalier.marches -= distance;
    escalier.depuis += distance;
    if (escalier.depuis < SONDE) return;
    escalier.depuis = 0;
    const { x, z } = camera.position, sols = DEVANT.map((loin) => solEn(x + direction.x * loin, z + direction.z * loin, piedsY));
    if (sols.some((sol) => sol !== null && Math.abs(sol - piedsY) > RAIDE)) escalier.marches = RESTE;
  }

  const allureAuSol = () => (escalier.marches > 0 ? allure.marches : null) ?? allure;

  function elancer(dt) {
    ecart.subVectors(voulu, lisse).multiplyScalar(1 - Math.exp(-dt / REPONSE));
    if (!vol) ecart.clampLength(0, (voulu.lengthSq() > lisse.lengthSq() ? DEPART : FREINAGE) * dt);
    lisse.add(ecart);
  }

  function vitesseVoulue(manette, vert) {
    const { pas: auPas, course } = vol ? { ...ALLURE, pas: vitesseEnVol() } : allureAuSol();
    const vitesse = auPas * (manette.course ? course : 1);
    camera.getWorldDirection(avant);
    if (!vol) avant.y = 0;
    avant.normalize();
    droite.crossVectors(avant, HAUT).normalize();
    voulu.set(0, 0, 0).addScaledVector(avant, manette.long).addScaledVector(droite, manette.lat);
    if (vol) voulu.addScaledVector(HAUT, vert);
    // La diagonale ne va pas plus vite que le droit devant, mais un pouce à mi-course
    // marche à mi-vitesse : c'est la longueur qui est bridée, pas normalisée.
    const force = Math.min(voulu.length(), 1);
    return force < 1e-3 ? voulu.set(0, 0, 0) : voulu.normalize().multiplyScalar(vitesse * force);
  }

  function vitesseEnVol() {
    const sol = solSous(sonde.copy(camera.position), OEIL + CROISIERE);
    const hauteur = sol === null ? CROISIERE : piedsY - sol;
    return THREE.MathUtils.lerp(PAS, VOL, THREE.MathUtils.smoothstep(hauteur, 0, CROISIERE));
  }

  // Le sol doit être libre : sous un mur aussi il y a du dallage, et l'on y marcherait dedans.
  function sePoserSiProche() {
    const { x, z } = camera.position;
    const sol = solSous(sonde.set(x, piedsY + MONTEE, z), MONTEE + PRISE);
    if (sol === null || (solTraverse !== null && sol > solTraverse - 0.01)) return false;
    if (!solsLibres(x, z).some(({ y, libre }) => Math.abs(y - sol) < 0.01 && libre >= HAUTEUR_LIBRE)) return false;
    piedsY = sol;
    camera.position.y = sol + OEIL;
    vol = false;
    solTraverse = null;
    return true;
  }

  function quitterLeSol(vert) {
    vol = true;
    solTraverse = vert < 0 ? piedsY : null;
  }

  function poserLePas(direction, distance) {
    const x = camera.position.x + direction.x * distance, z = camera.position.z + direction.z * distance;
    const sol = solEnjambe(x, z, piedsY, direction);
    if (sol === null) return false;
    piedsY = sol;
    camera.position.set(x, sol + OEIL, z);
    return true;
  }

  function pasLibre(direction, distance) {
    return !murDevant(camera.position, piedsY, direction, distance) && poserLePas(direction, distance);
  }

  // Un mur pris de biais se longe : seule la part du pas qui pousse dedans est perdue.
  function avancerOuGlisser(direction, distance) {
    const mur = murDevant(camera.position, piedsY, direction, distance);
    if (!mur) return poserLePas(direction, distance) || longerLeBord(direction, distance);
    if (!mur.face) return false;
    normale.copy(mur.face.normal).transformDirection(mur.object.matrixWorld).setY(0);
    if (normale.lengthSq() < 1e-4) return false;
    normale.normalize();
    glisse.copy(direction).addScaledVector(normale, -direction.dot(normale));
    const part = glisse.length();
    if (part < GLISSE_MIN) return false;
    glisse.divideScalar(part);
    return pasLibre(glisse, distance * part);
  }

  // Le bord d'un vide n'a pas de face à longer, mais ceux du Temple suivent ses axes : le
  // pas garde celle de ses deux composantes qui reste sur le sol.
  function longerLeBord(direction, distance) {
    const composantes = [[direction.x, 0], [0, direction.z]]
      .sort(([ax, az], [bx, bz]) => Math.abs(bx + bz) - Math.abs(ax + az));
    for (const [x, z] of composantes) {
      const part = Math.abs(x + z);
      if (part < GLISSE_MIN) continue;
      glisse.set(Math.sign(x), 0, Math.sign(z));
      if (pasLibre(glisse, distance * part)) return true;
    }
    return false;
  }

  const rayonDans = (v) => Math.hypot(camera.position.x - v.centre[0], camera.position.z - v.centre[1]);
  const angleDans = (v) => Math.atan2(camera.position.z - v.centre[1], camera.position.x - v.centre[0]);

  // Sur un degré de vis, le sol d'en bas comme le palier d'en haut exclus.
  function visSous() {
    return vis.find((v) => rayonDans(v) < v.rayon && piedsY > v.bas + 0.05 && piedsY < v.haut - 0.05);
  }

  // Au palier d'en haut, la fente laisse le pied au-dessus du puits, face au trou : un pas
  // bloqué l'en écarte vers le dallage plein.
  function sortirDuPuits(distance) {
    const v = vis.find((w) => Math.abs(piedsY - w.haut) < 0.05 && rayonDans(w) < w.rayon + FENTE);
    return v !== undefined && allerEn(v, angleDans(v), rayonDans(v) + distance);
  }

  function allerEn(v, angle, rayon) {
    ecart.set(v.centre[0] + Math.cos(angle) * rayon - camera.position.x, 0,
      v.centre[1] + Math.sin(angle) * rayon - camera.position.z);
    const distance = ecart.length();
    if (distance < 1e-6) return true;
    return pasLibre(ecart.divideScalar(distance), distance);
  }

  // Ce qu'on pousse le long du degré fait le tour du noyau, ce qu'on pousse vers la paroi
  // ou le noyau s'en rapproche, et le regard tourne d'autant : ce qui était devant le reste.
  function tournerDansLaVis(v, distance) {
    const r = rayonDans(v), angle = angleDans(v);
    const tour = (pas.z * Math.cos(angle) - pas.x * Math.sin(angle)) * distance / r;
    const voulu = r + (pas.x * Math.cos(angle) + pas.z * Math.sin(angle)) * distance;
    const exterieur = v.rayon - VIS_MARGE;
    // Vers la paroi, le pas est d'abord tenté tel quel : au dernier degré, il sort sur le dallage.
    const rayons = voulu > exterieur ? [voulu, exterieur] : [Math.max(voulu, v.noyau + VIS_MARGE)];
    // Passé le dernier degré, il n'y a plus de degré où tourner : le pas sort droit vers le palier.
    if (!rayons.some((rayon) => allerEn(v, angle + tour, rayon))) return allerEn(v, angle, r + distance);
    regard.y -= tour;
    capVise.lacet -= tour;
    lisse.applyAxisAngle(HAUT, -tour);
    pas.applyAxisAngle(HAUT, -tour);
    return true;
  }

  // 0 au pas ou moins, 1 à pleine course, à pied comme en vol ; des degrés gravis en courant vont moins vite que le pas.
  function mesurerLaCourse() {
    const auPas = vol ? vitesseEnVol() : allure.pas;
    return THREE.MathUtils.clamp((lisse.length() / auPas - 1) / (allure.course - 1), 0, 1);
  }

  function marcher(dt) {
    pas.set(lisse.x, 0, lisse.z);
    const vitesse = pas.length();
    if (vitesse < 0.02) return;
    pas.divideScalar(vitesse);
    if (allure.marches) guetterLesMarches(pas, vitesse * dt);
    // Le pas se découpe : à bas framerate un seul bond franchirait la garde.
    let reste = Math.min((visSous() ? Math.min(vitesse, VIS_PAS) : vitesse) * dt, 1.2);
    while (reste > 1e-4) {
      const distance = Math.min(reste, SOUS_PAS);
      reste -= distance;
      const dansLaVis = visSous();
      const avance = dansLaVis ? tournerDansLaVis(dansLaVis, distance)
        : avancerOuGlisser(pas, distance) || sortirDuPuits(distance);
      if (!avance) {
        lisse.set(0, 0, 0);                          // un mur de face, ou le vide : le pas est refusé,
        return;                                      // et l'élan avec, sinon il pousse contre
      }
    }
  }

  // Monter ou descendre, c'est quitter le pas. Descendre s'arrête au premier sol libre :
  // pour passer dessous, on relâche C et on le reprend.
  function avancer(dt, manette) {
    if (manette.vert >= 0) attendreLeRelache = false;
    const vert = attendreLeRelache ? 0 : manette.vert;
    if (vert > 0) solTraverse = null;
    if (vert !== 0 && !vol) quitterLeSol(vert);
    vitesseVoulue(manette, vert);
    elancer(dt);
    if (lisse.lengthSq() < 4e-4) lisse.set(0, 0, 0);
    partDeCourse = mesurerLaCourse();
    if (!vol) return marcher(dt);
    camera.position.addScaledVector(lisse, dt);
    piedsY = camera.position.y - OEIL;
    // À niveau, on traverse ce qu'on rase ; on se pose en lâchant tout, ou en descendant.
    const relache = vert === 0 && manette.long === 0 && manette.lat === 0;
    if (vert <= 0 && (relache || lisse.y < -DESCENTE) && sePoserSiProche()) attendreLeRelache = vert < 0;
  }

  function poser([x, y, z]) {
    const sol = vol ? null : solSous(sonde.set(x, y + APLOMB, z), APLOMB * 2);
    piedsY = sol === null ? y : sol;
    camera.position.set(x, piedsY + OEIL, z);
    lisse.set(0, 0, 0);
    solTraverse = null;
  }

  // Cap en degrés dans le repère de la fiche : 0 = est, 180 = ouest, l'axe du parcours du
  // Cohen Gadol. Le nord de Blender devient -Z une fois passé en Y-haut.
  function orienterCap({ cap, tangage = 0 }) {
    const a = THREE.MathUtils.degToRad(cap);
    const t = THREE.MathUtils.degToRad(tangage);
    const { x, y, z } = camera.position;
    camera.lookAt(x + Math.cos(a) * 10, y + Math.tan(t) * 10, z - Math.sin(a) * 10);
    accorderRegard();
  }

  function orienterVers(point) {
    camera.lookAt(point);
    accorderRegard();
  }

  // Le regard suit le glissé, pas le curseur : bouton relâché, la souris redevient
  // libre pour la barre du haut et la fiche. Il rejoint sa consigne au lieu d'y sauter :
  // à 45 ms le retard ne se sent pas, et le tremblement du doigt ne passe plus.
  const TANGAGE_MAX = Math.PI / 2 - 0.02;
  const regard = new THREE.Euler(0, 0, 0, "YXZ");
  const capVise = { lacet: 0, tangage: 0 };
  let aTourneLaTete = false;

  function tourner(dLacet, dTangage) {
    aTourneLaTete = true;
    capVise.lacet -= dLacet;
    capVise.tangage = THREE.MathUtils.clamp(capVise.tangage - dTangage, -TANGAGE_MAX, TANGAGE_MAX);
  }

  // Après un `lookAt`, la consigne est ce que la caméra montre : sans ça le lissage
  // ramènerait aussitôt le regard là où il était avant le déplacement.
  function accorderRegard() {
    aTourneLaTete = false;
    regard.setFromQuaternion(camera.quaternion);
    regard.z = 0;
    capVise.lacet = regard.y;
    capVise.tangage = regard.x;
  }

  /** Le regard accompagne `point`, sans hâte, jusqu'à ce que le visiteur tourne la tête lui-même. */
  function suivreDuRegard({ x, y, z }, dt) {
    if (aTourneLaTete) return;
    const dx = x - camera.position.x, dz = z - camera.position.z, part = 1 - Math.exp(-dt / REGARD_QUI_ACCOMPAGNE);
    const ecart = Math.atan2(-dx, -dz) - capVise.lacet;
    capVise.lacet += Math.atan2(Math.sin(ecart), Math.cos(ecart)) * part;
    capVise.tangage += (Math.atan2(y - camera.position.y, Math.hypot(dx, dz)) - capVise.tangage) * part;
  }

  function lisserRegard(dt) {
    const k = 1 - Math.exp(-dt / LISSAGE_REGARD);
    regard.y += (capVise.lacet - regard.y) * k;
    regard.x += (capVise.tangage - regard.x) * k;
    regard.z = 0;
    camera.quaternion.setFromEuler(regard);
  }

  return {
    solSous, solEn, solsLibres, avancer, poser, orienterCap, orienterVers, tourner, suivreDuRegard, accorderRegard, lisserRegard,
    tenirLeVol,
    accorderLePas(voulue) { allure = voulue; },
    suivreLaCamera() { piedsY = camera.position.y - OEIL; },
    get piedsY() { return piedsY; },
    get vol() { return vol; },
    get surLesMarches() { return escalier.marches > 0; },
    get elan() { return lisse.lengthSq(); },
    get partDeCourse() { return partDeCourse; },
  };
}
