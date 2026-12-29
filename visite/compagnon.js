// Le cohen que le visiteur accompagne : il marche ou court où vont ses pieds, et la caméra se tient droit derrière lui.
import * as THREE from "three";
import { appuisDe } from "./appuis.js";
import { mettreLaFigureEnMouvement } from "./corps_en_mouvement.js";
import { FOULEE_DES_DEGRES, IMMOBILE, demarcheDe } from "./demarche.js";
import { elanDe } from "./elan.js";
import { jupeDe } from "./jupe.js";
import { eclairerEnMarche } from "./lumiere_des_figurants.js";
import { lumiereDuSol } from "./lumiere_du_sol.js";
import { appuyerAuSol } from "./ombre_de_contact.js";
import { regardDe } from "./regard.js";

// Un homme marche moins vite que l'œil seul ne se déplace : au pas de la visite, ses jambes couraient.
export const PAS_DU_COHEN = { pas: 2.0, course: 2.4, marches: { pas: 0.75, course: 1.4 } };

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
const APPROCHE = 10, RECULADE = 3, DEMI_TOUR = 9, PIVOT = 6.5, MARCHE_LISSEE = 12, CHANGEMENT_DE_PLACE = 4, CHANGEMENT_DE_LUMIERE = 6;

const rejoindre = (dt, reponse) => 1 - Math.exp(-dt * reponse);

export function compagnonDeMarche({ camera, tete, marche, murs, scene, descendre, preparer, accompagne }) {
  let corps = null, auLarge = false;
  let distance = 0, piedsY = 0, depuisLeSaut = PREMIERS_PAS;
  const avant = new THREE.Vector3(), recul = new THREE.Vector3(), pas = new THREE.Vector3(), place = PLACES[0].clone();
  let placePrise = PLACES[0];
  const cap = new THREE.Euler(0, 0, 0, "YXZ");
  const versLArriere = new THREE.Raycaster();
  versLArriere.firstHitOnly = true;

  async function construire() {
    const [{ scene: figure, animations }, lumiereEn] = await Promise.all([descendre(), lumiereDuSol()]);
    mettreLaFigureEnMouvement(figure);
    const recu = eclairerEnMarche(figure);
    const melangeur = new THREE.AnimationMixer(figure);
    const avancer = demarcheDe(melangeur, animations), pencher = elanDe(), appuis = appuisDe(figure, marche.solEn), tomber = jupeDe(figure), regarder = regardDe(figure);
    melangeur.update(0);
    figure.visible = false;
    scene.add(figure);
    appuyerAuSol(figure, null);
    await preparer(figure);
    return { figure, avancer, pencher, appuis, tomber, regarder, recu, lumiereEn };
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
    const libre = corps && !marche.vol && depuisLeSaut >= PREMIERS_PAS && accompagne() ? placeLibre(dt) : 0;
    auLarge = libre > (auLarge ? TROP_PRES : AU_LARGE);
    const cible = auLarge ? libre : 0;
    distance += (cible - distance) * rejoindre(dt, cible < distance ? APPROCHE : RECULADE);
    if (auLarge) distance = Math.min(distance, libre);
    if (distance < 0.01) distance = 0;
  }

  function seTourner(dt) {
    const tour = Math.atan2(pas.x, pas.z) - corps.figure.rotation.y, part = Math.atan2(Math.sin(tour), Math.cos(tour)) * rejoindre(dt, DEMI_TOUR);
    corps.figure.rotation.y += THREE.MathUtils.clamp(part, -PIVOT * dt, PIVOT * dt);
  }

  // Il regarde où regarde le visiteur.
  function porterLeRegard(dt) {
    tete.getWorldDirection(avant);
    corps.regarder(dt, Math.atan2(avant.x, avant.z) - corps.figure.rotation.y);
  }

  function animer(dt, vitesse) {
    const { figure, avancer, pencher, appuis, tomber } = corps;
    if (vitesse > IMMOBILE) seTourner(dt);
    appuis.poser(dt, avancer(dt, vitesse, marche.surLesMarches ? FOULEE_DES_DEGRES : Infinity), pencher(dt, vitesse, figure.rotation.y));
    porterLeRegard(dt);
    tomber(dt);
  }

  // Posé là sans y avoir marché : ni élan, ni pieds restés en arrière, ni robe qui vole.
  function seTenirLa() {
    const { figure, avancer, pencher, appuis, tomber } = corps;
    appuis.lacher();
    appuis.poser(0, avancer(0, 0), pencher(Infinity, 0, figure.rotation.y));
    tomber(Infinity);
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
    const etaitCache = !corps.figure.visible;
    corps.figure.visible = distance > DOS_VISIBLE;
    if (!corps.figure.visible) return;
    if (saute || etaitCache) {
      tete.getWorldDirection(avant);
      corps.figure.rotation.y = Math.atan2(avant.x, avant.z);
    }
    corps.figure.position.set(tete.position.x, piedsY, tete.position.z);
    eclairer(saute ? Infinity : dt);
    if (saute || etaitCache) seTenirLa();
    else animer(dt, dt === 0 ? 0 : pas.length() / dt);
  }

  async function appeler() {
    corps = await construire();
    marche.accorderLePas(PAS_DU_COHEN);
  }

  return {
    suivre, appeler,
    rejoindre() { depuisLeSaut = PREMIERS_PAS; },
  };
}
