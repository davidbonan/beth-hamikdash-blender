// Les pieds d'un cohen en marche : celui qui porte reste où il s'est posé, sur sa marche à lui, et qui s'arrête ramène l'autre d'un petit pas.
import * as THREE from "three";
import { lisse } from "./trajet.js";

const PAS_DE_COTE = 0.34;          // s : le petit pas qui range un pied
const LEVEE = 0.05;                // m
// Ce qu'un pied supporte d'écart avant de se déplacer : à l'arrêt on se range, en marche on pivote dessus, et le corps rejoint celui qui est devant.
const RANGE = { ecart: 0.07, tour: 0.22, devant: 0 }, TOLERE = { ecart: 0.24, tour: 0.7, devant: 0.5 };
const PORTEE = 0.995;              // de la jambe : au-delà le genou claque
const DEVANT = 0.3;
const TALON_LEVE = 0.75;           // rad : la jambe trop courte monte sur l'avant du pied avant que le corps ne descende
const DESCENTE = 14, REPONSE_DU_CORPS = 14, REPONSE_DE_LA_GARDE = 30;
const ORTEILS = 0.09;              // m devant la balle du pied : ils ne rentrent pas dans la contremarche
const CONTREMARCHE = 0.06;         // m : sous elle, le talon est sur une pente, non sur la marche d'avant
const UN_DEGRE = 0.26, RECUL_MAX = 0.42, RECUL = 0.06;   // m : un pied ne prend qu'un degré d'avance sur le corps, quitte à raccourcir son pas
const FLECHI = 0.08;               // m : ce qu'un corps s'abaisse en descendant des degrés, les genoux souples
// Le corps suit la moyenne du dallage sur deux girons d'une demi-ama : un escalier lui est une pente.
const CASE = 0.12, CASES = 5;     // m
const CASES_AUTOUR = [-1.5, -0.5, 0.5, 1.5].map((k) => k * CASE);
const DECIDE = 0.6;                // du vol : la marche visée ne change plus
const REPONSE_DU_VOL = 30;         // 1/s : une marche revue en vol dévie le pied sans le faire sauter
const CHUTE_MAX = 0.9;             // m/s : un corps qui descend une marche se retient
const TALON = 0.15;                // m derrière la balle du pied
const FOUILLE = 0.03;              // m
const COTES = ["l", "r"], DEMI_CYCLE = { l: 0, r: 0.5 };

const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));

function jambeDe(figure, cote) {
  // Plusieurs corps d'un même fichier : le chargeur numérote les os des suivants.
  const nom = (os) => { const motif = new RegExp(`^${os}_${cote}(_\\d+)?$`); let trouve = null; figure.traverse((o) => { if (o.isBone && motif.test(o.name)) trouve ??= o; }); return trouve; };
  return {
    cote, cuisse: nom("thigh"), mollet: nom("calf"), pied: nom("foot"), balle: nom("ball"),
    pose: null, vol: null,
    ici: new THREE.Vector3(), ecart: new THREE.Vector3(), tour: 0, sol: 0, levee: 0, pente: 0, talon: 0, assise: new THREE.Quaternion(),
    // Relevés une fois par image, le corps à la hauteur que l'animation lui donne.
    hanche: new THREE.Vector3(), genou: new THREE.Vector3(), cheville: new THREE.Vector3(), cible: new THREE.Vector3(), portee: 0,
  };
}

/** `solEn(x, z, y)` : le dallage près de cette hauteur, ou null. `poser(dt, pas, penchant)` après la démarche, `penchant` étant la rotation du corps que rend visite/elan.js ; rien à faire quand `figure` vient d'être déplacée sans marcher : `lacher()`. */
export function appuisDe(figure, solEn) {
  const jambes = COTES.map((cote) => jambeDe(figure, cote));
  const u = new THREE.Vector3(), v = new THREE.Vector3(), pli = new THREE.Vector3(), HAUT = new THREE.Vector3(0, 1, 0);
  const bassin = new THREE.Quaternion(), cuisse = new THREE.Quaternion(), mollet = new THREE.Quaternion(), pied = new THREE.Quaternion(), tourne = new THREE.Quaternion(), droit = new THREE.Quaternion(), rien = new THREE.Vector3();
  const taille = jambes[0].cuisse.parent;
  let pieds = null, abaisse = 0, relief = null, dansLaCase = 0;
  const ici = new THREE.Vector3();

  const solSous = (x, z, defaut) => solEn(x, z, figure.position.y) ?? defaut;

  // Où l'animation, seule, met cette jambe.
  function relever(jambe) {
    jambe.balle.updateWorldMatrix(true, false);
    jambe.hanche.setFromMatrixPosition(jambe.cuisse.matrixWorld);
    jambe.genou.setFromMatrixPosition(jambe.mollet.matrixWorld);
    jambe.cheville.setFromMatrixPosition(jambe.pied.matrixWorld);
    jambe.ici.setFromMatrixPosition(jambe.balle.matrixWorld);
    jambe.portee = (jambe.genou.distanceTo(jambe.hanche) + jambe.cheville.distanceTo(jambe.genou)) * PORTEE;
  }

  // L'angle dont la semelle se couche sur la rampe, montante devant soi.
  function penteSous(x, z, sol) {
    const cap = figure.rotation.y, monte = sol - solSous(x - Math.sin(cap) * TALON, z - Math.cos(cap) * TALON, sol);
    return Math.abs(monte) < CONTREMARCHE ? Math.atan2(monte, TALON) : 0;
  }

  function planter(jambe) {
    const x = jambe.ici.x + jambe.ecart.x, z = jambe.ici.z + jambe.ecart.z;
    jambe.pose = { x, z, y: jambe.vol?.cible ? jambe.vol.arrivee : solSous(x, z, jambe.sol), cap: figure.rotation.y + jambe.tour, raccourci: jambe.vol?.cible ? jambe.ecart.length() : 0 };
    jambe.pente = penteSous(x, z, jambe.pose.y);
    jambe.vol = null;
  }

  function lever(jambe, duree = 0) {
    jambe.vol = { de: jambe.ecart.clone(), tour: jambe.tour, depart: jambe.sol, arrivee: null, cible: null, dou: jambe.ici.clone().add(jambe.ecart), vers: new THREE.Vector3(), sur: 0, garde: jambe.sol, pente: jambe.pente, duree, fait: 0, phase: 0, part: 0 };
    jambe.pose = null;
  }

  function reculDuPas(x, z, sousLeCorps) {
    const dx = Math.sin(figure.rotation.y), dz = Math.cos(figure.rotation.y);
    for (let recul = 0; recul <= RECUL_MAX; recul += RECUL) {
      const sol = solEn(x - dx * recul, z - dz * recul, figure.position.y);
      if (sol !== null && Math.abs(sol - sousLeCorps) <= UN_DEGRE) return recul;
    }
    return 0;
  }

  // À quelle distance le dallage change de niveau, devant (sens 1) ou derrière (-1).
  function areteVers(sens, x, z, sol) {
    const dx = Math.sin(figure.rotation.y) * sens, dz = Math.cos(figure.rotation.y) * sens;
    for (let loin = FOUILLE; loin <= TALON + FOUILLE; loin += FOUILLE) if (Math.abs(solSous(x + dx * loin, z + dz * loin, sol) - sol) > CONTREMARCHE) return loin;
    return Infinity;
  }

  // Le talon contre la marche de derrière, les orteils avant le bord de devant.
  const calerSurLaMarche = (x, z, sol) => Math.min(Math.max(TALON - areteVers(-1, x, z, sol), 0), areteVers(1, x, z, sol) - ORTEILS);

  // Le pied qui revient vise déjà sa marche.
  function viser(jambe, pas, part) {
    const { vol } = jambe;
    if (vol.arrivee !== null && (part < vol.revue || part > DECIDE)) return;
    const cap = figure.rotation.y, dx = Math.sin(cap), dz = Math.cos(cap);
    const s = jambe.cote === "l" ? 1 : -1;
    const taille = figure.scale.x, trajet = vol.duree ? 0 : (1 - part) * (1 - pas.appui) * pas.foulee * taille, devant = vol.duree ? 0 : trajet + pas.pose * taille;
    let x = (vol.duree ? jambe.ici.x : figure.position.x + dx * devant + dz * s * 0.05);
    let z = (vol.duree ? jambe.ici.z : figure.position.z + dz * devant - dx * s * 0.05);
    const sousLeCorps = CASES_AUTOUR.reduce((somme, d) => somme + solSous(figure.position.x + dx * (trajet + d), figure.position.z + dz * (trajet + d), jambe.sol), 0) / CASES_AUTOUR.length;
    const recul = reculDuPas(x, z, sousLeCorps);
    x -= dx * recul;
    z -= dz * recul;
    vol.arrivee = solSous(x, z, jambe.sol);
    const assis = calerSurLaMarche(x, z, vol.arrivee);
    x += dx * assis;
    z += dz * assis;
    // À plat, l'animation sait où ce pied se pose ; dans un escalier, c'est la marche qui le dit.
    const degres = recul > 0 || assis !== 0 || Math.max(Math.abs(vol.arrivee - vol.depart), Math.abs(vol.arrivee - sousLeCorps)) > CONTREMARCHE;
    vol.cible = degres && !vol.duree ? { x, z } : null;
    vol.penteVisee = penteSous(x, z, vol.arrivee);
    vol.revue = part + 0.3;
  }

  // Ce que les orteils ont devant eux : un pied levé trop tard passerait à travers la contremarche.
  function garder({ cote, vol, ici: { x, z }, ecart, sol }, dt) {
    const autre = jambes[cote === "l" ? 1 : 0].sol, plafond = Math.max(vol.arrivee, vol.depart, autre);
    if (plafond === Math.min(vol.arrivee, vol.depart, autre)) return -Infinity;
    const cap = figure.rotation.y, devant = solSous(x + ecart.x + Math.sin(cap) * 2 * ORTEILS, z + ecart.z + Math.cos(cap) * 2 * ORTEILS, sol);
    vol.garde += (devant - vol.garde) * (1 - Math.exp(-dt * REPONSE_DE_LA_GARDE));
    return Math.min(vol.garde, plafond);
  }

  // Vers une marche, le pied va de l'une à l'autre : l'animation, qui le porte loin devant pour revenir, traverserait la suivante.
  function allerDroit({ vol, ici: anime, ecart }, dt, reste) {
    const suit = 1 - Math.exp(-dt * REPONSE_DU_VOL);
    if (vol.sur === 0) vol.vers.set(vol.cible.x, 0, vol.cible.z);
    vol.vers.lerp(v.set(vol.cible.x, 0, vol.cible.z), suit);
    vol.sur += (1 - vol.sur) * suit;
    ecart.lerp(v.lerpVectors(vol.vers, vol.dou, reste).sub(anime).setY(0), vol.sur);
  }

  function voler(jambe, dt, pas, part) {
    const { vol } = jambe;
    if (vol.duree) part = vol.fait = Math.min(vol.fait + dt / vol.duree, 1);
    viser(jambe, pas, part);
    const reste = 1 - lisse(part), monte = vol.arrivee > vol.depart;
    // Il s'élève avant d'atteindre l'arête, et ne descend qu'une fois passée.
    const hauteur = lisse(monte ? Math.min(part * 1.7, 1) : Math.max((part - 0.4) / 0.6, 0));
    jambe.ecart.copy(vol.de).multiplyScalar(reste);
    if (vol.cible) allerDroit(jambe, dt, reste);
    jambe.tour = vol.tour * reste;
    jambe.pente = vol.penteVisee + (vol.pente - vol.penteVisee) * reste;
    jambe.sol = Math.max(vol.depart + (vol.arrivee - vol.depart) * hauteur, garder(jambe, dt));
    jambe.levee = vol.duree ? Math.min(LEVEE, 0.35 * vol.de.length()) * Math.sin(Math.PI * part) : 0;
    return part;
  }

  function tenir(jambe, tolere, lautrePorte) {
    const { pose, ici } = jambe;
    jambe.ecart.set(pose.x - ici.x, 0, pose.z - ici.z);
    jambe.tour = angle(pose.cap - figure.rotation.y);
    jambe.sol = pose.y;
    jambe.levee = 0;
    const avance = v.set(Math.sin(figure.rotation.y), 0, Math.cos(figure.rotation.y));
    avance.multiplyScalar(THREE.MathUtils.clamp(avance.dot(jambe.ecart), 0, tolere.devant));
    const loin = u.subVectors(jambe.ecart, avance).length() / (tolere.ecart + pose.raccourci), tordu = Math.abs(jambe.tour) / tolere.tour;
    if (Math.max(loin, tordu) <= 1) return;
    if (lautrePorte) return lever(jambe, PAS_DE_COTE);
    // L'autre est en l'air : celui-ci glisse plutôt que d'arracher la jambe.
    if (loin > 1) jambe.ecart.copy(u).divideScalar(loin).add(avance);
    if (tordu > 1) jambe.tour /= tordu;
    Object.assign(pose, { x: ici.x + jambe.ecart.x, z: ici.z + jambe.ecart.z, cap: figure.rotation.y + jambe.tour });
  }

  function suivre(jambe, autre, dt, pas) {
    const phase = (pas.cycle + DEMI_CYCLE[jambe.cote]) % 1;
    if (jambe.vol) {
      // L'appui s'allonge quand il freine : un pied déjà levé finit quand même son pas.
      const { vol } = jambe;
      if (pas.immobile) vol.part = Math.min(vol.part + dt / PAS_DE_COTE, 1);
      else vol.part = phase < vol.phase ? 1 : Math.max(vol.part, (phase - pas.appui) / (1 - pas.appui));
      vol.phase = phase;
      if (voler(jambe, dt, pas, vol.part) >= 1) planter(jambe);
      return;
    }
    if (!jambe.pose) planter(jambe);
    if (!pas.immobile && phase >= pas.appui) {
      tenir(jambe, TOLERE, false);
      lever(jambe);
    } else {
      if (pas.immobile) jambe.pose.raccourci = 0;
      tenir(jambe, pas.immobile ? RANGE : TOLERE, autre.pose !== null);
    }
  }

  // Le pied pivote autour de sa balle, puis se déplace tout entier.
  function viserLaCheville({ cheville, ici, cible, tour, ecart, sol, levee, pente, assise }) {
    const cap = figure.rotation.y + tour;
    assise.setFromAxisAngle(v.set(Math.cos(cap), 0, -Math.sin(cap)), -pente).multiply(tourne.setFromAxisAngle(HAUT, tour));
    cible.subVectors(cheville, ici).applyQuaternion(assise).add(ici).add(ecart);
    cible.y += sol + levee - figure.position.y;
  }

  const manqueDePortee = ({ hanche, cible, portee }, monte) => {
    const plat = Math.hypot(cible.x - hanche.x, cible.z - hanche.z);
    return Math.max(hanche.y + monte - cible.y - Math.sqrt(Math.max(portee * portee - plat * plat, 0)), 0);
  };

  // Rend ce qui manque encore, le talon levé.
  function leverLeTalon(jambe, monte) {
    const manque = manqueDePortee(jambe, monte);
    jambe.talon = 0;
    if (manque === 0) return 0;
    const { cible, ici: balle, ecart, assise, tour } = jambe, cap = figure.rotation.y + tour;
    u.copy(cible).sub(balle).sub(ecart).setY(cible.y - (balle.y + jambe.sol + jambe.levee - figure.position.y));
    const longueur = u.length(), couche = Math.asin(THREE.MathUtils.clamp(u.y / longueur, -1, 1));
    jambe.talon = Math.min(Math.asin(Math.min((u.y + manque) / longueur, 1)) - couche, TALON_LEVE);
    tourne.setFromAxisAngle(v.set(Math.cos(cap), 0, -Math.sin(cap)), jambe.talon);
    assise.premultiply(tourne);
    cible.sub(u).add(u.applyQuaternion(tourne));
    return manqueDePortee(jambe, monte);
  }

  function solMoyen() {
    const { x, z } = figure.position, dx = Math.sin(figure.rotation.y), dz = Math.cos(figure.rotation.y);
    const sonder = (devant) => solSous(x + dx * devant, z + dz * devant, relief?.at(-1) ?? figure.position.y);
    relief ??= Array.from({ length: CASES }, (_, k) => sonder((k - (CASES - 1) / 2) * CASE));
    for (dansLaCase += Math.hypot(x - ici.x, z - ici.z); dansLaCase >= CASE; dansLaCase -= CASE) {
      relief.shift();
      relief.push(sonder(CASES / 2 * CASE + CASE - dansLaCase));
    }
    ici.copy(figure.position);
    const part = dansLaCase / CASE;
    return relief.reduce((somme, sol, k) => somme + sol * (k === 0 ? 1 - part : k === CASES - 1 ? part : 1), 0) / (CASES - 1);
  }

  function porterLeCorps(dt, immobile) {
    const moyen = solMoyen(), raideur = Math.min((relief.at(-1) - relief[0]) / (CASE * (CASES - 1)), 0);
    const voulu = immobile ? (jambes[0].sol + jambes[1].sol) / 2 : moyen + raideur * FLECHI;
    pieds = pieds === null ? voulu : pieds + (voulu - pieds) * (1 - Math.exp(-dt * REPONSE_DU_CORPS));
    // Un pied en l'air ne tire le corps vers le bas qu'à l'approche de sa marche.
    const manque = Math.max(...jambes.map((jambe) => leverLeTalon(jambe, pieds - figure.position.y) * (jambe.vol ? lisse(Math.max(jambe.vol.part - 0.3, 0) / 0.7) : 1)));
    abaisse += Math.min((manque - abaisse) * (1 - Math.exp(-dt * DESCENTE * (manque > abaisse ? 1.5 : 1))), CHUTE_MAX * dt);
    return pieds - abaisse - figure.position.y;
  }

  // Tout le corps tourne autour de ses pieds, qui eux restent où ils visent.
  function pencher(penchant) {
    droit.copy(penchant).invert();
    const autour = (point) => point.sub(figure.position).applyQuaternion(penchant).add(figure.position);
    for (const { hanche, genou, cheville } of jambes) [hanche, genou, cheville].forEach(autour);
    autour(u.setFromMatrixPosition(taille.matrixWorld));
    taille.parent.worldToLocal(u);
    taille.position.copy(u);
    taille.parent.matrixWorld.decompose(rien, bassin, rien);
    taille.quaternion.premultiply(tourne.copy(bassin).invert().multiply(penchant).multiply(bassin));
    taille.updateWorldMatrix(false, false);
  }

  function plier({ hanche, genou, cheville, cible, portee, assise, talon, tour, ...os }) {
    const haut = genou.distanceTo(hanche), bas = cheville.distanceTo(genou);
    u.subVectors(cible, hanche);
    const distance = Math.min(u.length(), portee);
    u.normalize();
    // Jambe tendue, l'animation ne dit plus de quel côté : un genou plie devant.
    pli.subVectors(genou, hanche).add(v.set(Math.sin(figure.rotation.y), 0.4, Math.cos(figure.rotation.y)).multiplyScalar(haut * DEVANT));
    pli.addScaledVector(u, -pli.dot(u)).normalize();
    const long = (haut * haut + distance * distance - bas * bas) / (2 * distance);
    pli.multiplyScalar(Math.sqrt(Math.max(haut * haut - long * long, 0))).addScaledVector(u, long);
    u.multiplyScalar(distance).sub(pli).normalize();

    os.cuisse.parent.matrixWorld.decompose(rien, bassin, rien);
    cuisse.multiplyQuaternions(bassin, os.cuisse.quaternion);
    mollet.multiplyQuaternions(cuisse, os.mollet.quaternion);
    pied.multiplyQuaternions(mollet, os.pied.quaternion).premultiply(droit).premultiply(assise);
    tourne.setFromUnitVectors(v.subVectors(genou, hanche).normalize(), pli.normalize());
    cuisse.premultiply(tourne);
    mollet.premultiply(tourne);
    v.subVectors(cheville, genou).normalize().applyQuaternion(tourne);
    mollet.premultiply(tourne.setFromUnitVectors(v, u));

    os.cuisse.quaternion.multiplyQuaternions(bassin.invert(), cuisse);
    os.mollet.quaternion.multiplyQuaternions(cuisse.invert(), mollet);
    os.pied.quaternion.multiplyQuaternions(mollet.invert(), pied);
    if (talon === 0) return;
    const cap = figure.rotation.y + tour;
    // Les orteils restent à plat sous le talon levé.
    tourne.setFromAxisAngle(v.set(Math.cos(cap), 0, -Math.sin(cap)), -talon);
    os.balle.quaternion.premultiply(mollet.copy(pied).invert().multiply(tourne).multiply(pied));
  }

  function lacher() {
    pieds = null;
    relief = null;
    abaisse = dansLaCase = 0;
    ici.copy(figure.position);
    for (const jambe of jambes) Object.assign(jambe, { pose: null, vol: null, tour: 0, levee: 0, pente: 0, sol: figure.position.y, ecart: jambe.ecart.set(0, 0, 0) });
  }
  lacher();

  return {
    lacher,
    /** `pas` : ce que rend la démarche. */
    poser(dt, pas, penchant) {
      jambes.forEach(relever);
      if (pieds === null) for (const jambe of jambes) jambe.sol = solSous(jambe.ici.x, jambe.ici.z, figure.position.y);
      suivre(jambes[0], jambes[1], dt, pas);
      suivre(jambes[1], jambes[0], dt, pas);
      jambes.forEach(viserLaCheville);
      pencher(penchant);
      const monte = porterLeCorps(dt, pas.immobile);
      figure.position.y += monte;
      for (const jambe of jambes) {
        jambe.cible.y -= monte;
        plier(jambe);
      }
    },
  };
}
