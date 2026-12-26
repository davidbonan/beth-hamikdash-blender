// Le cohen que le visiteur accompagne : il marche ou court où vont ses pieds, et la caméra se tient droit derrière lui.
import * as THREE from "three";
import { eclairerEnMarche } from "./lumiere_des_figurants.js";
import { lumiereDuSol } from "./lumiere_du_sol.js";
import { appuyerAuSol } from "./ombre_de_contact.js";

// Un homme marche moins vite que l'œil seul ne se déplace : au pas de la visite, ses jambes couraient.
export const PAS_DU_COHEN = { pas: 2.0, course: 1.5 };
// m par cycle : FOULEE et FOULEE_DE_COURSE de modele/beit_hamikdash_marcheur.py ; à une autre cadence, le pied glisserait.
const FOULEES = { pas: 1.5, course: 2.4 };
const IMMOBILE = 0.12;             // m/s
const IL_COURT = 2.5;              // m/s : entre son pas et sa course

// Droit derrière lui, sinon d'un peu plus haut : sans écart de côté, il reste au milieu de l'image.
const PLACES = [[0, 0.35, 3.0], [0, 0.9, 2.5]].map((place) => new THREE.Vector3(...place));
const PREFERENCE = 0.5;            // m de recul qu'une autre place doit gagner pour qu'on la prenne
const PEAU = 0.25;                 // m : ce que la caméra garde entre elle et un mur
// Plus près, son dos remplit l'image : la vue rentre dans ses yeux, et n'en ressort qu'une fois au large.
const TROP_PRES = 1.1, AU_LARGE = 1.6;
const DOS_VISIBLE = 0.6;
// Levée plus haut, la caméra passerait sous la dalle ; baissée plus bas, au-dessus de sa tête.
const PLONGEE = 0.9, CONTRE_PLONGEE = 0.12;
const SAUT = 1.5;                  // m en une image : on l'a posé ailleurs, il n'y a pas marché
const PREMIERS_PAS = 0.4;          // m : posé devant une vue, il reste dans ses yeux tant qu'il n'a pas marché
const APPROCHE = 10, RECULADE = 3, DEMI_TOUR = 9, MARCHE_LISSEE = 12, FONDU_DU_PAS = 8, CHANGEMENT_DE_PLACE = 4, CHANGEMENT_DE_LUMIERE = 6;

const rejoindre = (dt, reponse) => 1 - Math.exp(-dt * reponse);

export function compagnonDeMarche({ camera, tete, marche, murs, scene, descendre, preparer, accompagne }) {
  let corps = null, descente = null, voulu = false, auLarge = false;
  let distance = 0, piedsY = 0, poids = 0, course = 0, cycle = 0, depuisLeSaut = PREMIERS_PAS;
  const avant = new THREE.Vector3(), recul = new THREE.Vector3(), pas = new THREE.Vector3(), place = PLACES[0].clone();
  let placePrise = PLACES[0];
  const cap = new THREE.Euler(0, 0, 0, "YXZ");
  const versLArriere = new THREE.Raycaster();
  versLArriere.firstHitOnly = true;

  async function construire() {
    const [{ scene: figure, animations }, lumiereEn] = await Promise.all([descendre(), lumiereDuSol()]);
    const recu = eclairerEnMarche(figure);
    const melangeur = new THREE.AnimationMixer(figure);
    const [marcher, courir, attendre] = ["pas", "course", "attente"].map((nom) => melangeur.clipAction(THREE.AnimationClip.findByName(animations, nom)));
    for (const action of [marcher, courir, attendre]) action.play();
    // Leur temps suit la distance parcourue, pas l'horloge.
    marcher.timeScale = courir.timeScale = 0;
    melangeur.update(0);
    figure.traverse((o) => { if (o.isMesh) Object.assign(o, { frustumCulled: false, castShadow: true, receiveShadow: true }); });
    figure.visible = false;
    scene.add(figure);
    appuyerAuSol(figure, null);
    await preparer(figure);
    return { figure, melangeur, marcher, courir, attendre, recu, lumiereEn };
  }

  function reculVers(voulue) {
    recul.copy(voulue).applyEuler(cap);
    const portee = recul.length();
    versLArriere.set(tete.position, recul.divideScalar(portee));
    versLArriere.far = portee + PEAU;
    const [mur] = versLArriere.intersectObjects(murs, false);
    return mur ? Math.max(mur.distance - PEAU, 0) : portee;
  }

  function placeLibre(dt) {
    cap.setFromQuaternion(tete.quaternion);
    cap.x = THREE.MathUtils.clamp(cap.x, -PLONGEE, CONTRE_PLONGEE);
    const degagee = reculVers(placePrise) >= placePrise.length();
    if (!degagee || placePrise !== PLACES[0]) {
      const libres = PLACES.map((une) => reculVers(une) + (une === placePrise ? PREFERENCE : 0));
      placePrise = PLACES[libres.indexOf(Math.max(...libres))];
    }
    place.lerp(placePrise, rejoindre(dt, CHANGEMENT_DE_PLACE));
    return reculVers(place);
  }

  function reculer(dt) {
    const libre = voulu && corps && !marche.vol && depuisLeSaut >= PREMIERS_PAS && accompagne() ? placeLibre(dt) : 0;
    auLarge = libre > (auLarge ? TROP_PRES : AU_LARGE);
    const cible = auLarge ? libre : 0;
    distance += (cible - distance) * rejoindre(dt, cible < distance ? APPROCHE : RECULADE);
    if (auLarge) distance = Math.min(distance, libre);
    if (distance < 0.01) distance = 0;
  }

  // Le pas et la course partagent leur cycle : de l'un à l'autre, le même pied reste devant.
  function avancerLeCycle(dt, vitesse) {
    cycle = (cycle + vitesse * dt / THREE.MathUtils.lerp(FOULEES.pas, FOULEES.course, course)) % 1;
    for (const action of [corps.marcher, corps.courir]) action.time = cycle * action.getClip().duration;
  }

  function animer(dt, vitesse) {
    const fondu = rejoindre(dt, FONDU_DU_PAS);
    poids += ((vitesse > IMMOBILE ? 1 : 0) - poids) * fondu;
    course += ((vitesse > IL_COURT ? 1 : 0) - course) * fondu;
    corps.marcher.setEffectiveWeight(poids * (1 - course));
    corps.courir.setEffectiveWeight(poids * course);
    corps.attendre.setEffectiveWeight(1 - poids);
    avancerLeCycle(dt, vitesse);
    if (vitesse > IMMOBILE) {
      const tour = Math.atan2(pas.x, pas.z) - corps.figure.rotation.y;
      corps.figure.rotation.y += Math.atan2(Math.sin(tour), Math.cos(tour)) * rejoindre(dt, DEMI_TOUR);
    }
    corps.melangeur.update(dt);
  }

  function eclairer(dt) {
    corps.lumiereEn(tete.position)?.forEach((face, f) => corps.recu[f].lerp(face, rejoindre(dt, CHANGEMENT_DE_LUMIERE)));
  }

  const dernier = new THREE.Vector3();
  function suivre(dt) {
    pas.subVectors(tete.position, dernier).setY(0);
    dernier.copy(tete.position);
    const saute = pas.length() > SAUT;
    depuisLeSaut = saute ? 0 : depuisLeSaut + pas.length();
    reculer(saute ? Infinity : dt);
    piedsY += (marche.piedsY - piedsY) * (saute || distance === 0 ? 1 : rejoindre(dt, MARCHE_LISSEE));
    camera.quaternion.copy(tete.quaternion);
    camera.position.copy(tete.position);
    if (distance > 0) {
      camera.position.y += piedsY - marche.piedsY;
      camera.position.addScaledVector(recul, distance);
    }
    if (!corps) return;
    corps.figure.visible = distance > DOS_VISIBLE;
    if (!corps.figure.visible) return;
    if (saute) {
      tete.getWorldDirection(avant);
      corps.figure.rotation.y = Math.atan2(avant.x, avant.z);
    }
    corps.figure.position.set(tete.position.x, piedsY, tete.position.z);
    eclairer(saute ? Infinity : dt);
    animer(dt, saute || dt === 0 ? 0 : pas.length() / dt);
  }

  // Il descend la première fois qu'on l'appelle : qui visite seul ne le télécharge pas.
  async function appeler(present) {
    voulu = present;
    if (!present) return marche.accorderLePas(null);
    descente ??= construire();
    try {
      corps = await descente;
    } catch (echec) {
      voulu = false;
      descente = null;
      throw echec;
    }
    if (voulu) marche.accorderLePas(PAS_DU_COHEN);
  }

  return {
    suivre, appeler,
    rejoindre() { depuisLeSaut = PREMIERS_PAS; },
    get voulu() { return voulu; },
    get visible() { return corps?.figure.visible ?? false; },
    get figure() { return corps?.figure ?? null; },
  };
}
