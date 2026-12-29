// Les cohanim qui vont d'un service à l'autre : l'inspection aux torches, la file vers la Lishkat HaGazit, les deux qui montent au Heikhal.
// Leur place ne dépend que de l'heure : le curseur la déplace, l'heure arrêtée les laisse debout.
import * as THREE from "three";
import { clone } from "three/addons/utils/SkeletonUtils.js";
import { appuisDe } from "./appuis.js";
import { mettreLaFigureEnMouvement } from "./corps_en_mouvement.js";
import { FOULEE_DES_DEGRES, demarcheDe } from "./demarche.js";
import { elanDe } from "./elan.js";
import { auFilDesImages, parTranches } from "./fil.js";
import { flamme } from "./flamme.js";
import { jupeDuPassant } from "./jupe.js";
import { eclairerEnMarche, reglerLaPresence } from "./lumiere_des_figurants.js";
import { lumiereDuSol } from "./lumiere_du_sol.js";
import { CUITE_DU_MOMENT } from "./matieres.js";
import { appuyerAuSol } from "./ombre_de_contact.js";
import { regardDe } from "./regard.js";
import { pointEnM, polyligne } from "./trajet.js";

const ECART = 1.9;                 // m entre deux qui se suivent
const DEPORT = 0.28;               // m : ils ne marchent pas dans les pas l'un de l'autre
const PAS_DU_RELIEF = 0.12;        // m : la moitié d'une contremarche, comme SOUS_PAS de trajet.js
const SEUIL = 1.2;                 // m : au bout de son chemin il entre ou il sort, en fondu
const SAUT = 2;                    // m en une image : l'heure a sauté, il n'a pas marché
const DEVANT = 0.55, RAIDE = 0.36; // m : au-delà, ce qu'il a devant lui se gravit degré par degré
const DEMI_TOUR = 5, CHANGEMENT_DE_LUMIERE = 6;
const MAIN = /^hand_r(_\d+)?$/;
const FLAMME = new THREE.Vector3(1, 0.62, 0.30), ECLAT_DE_LA_TORCHE = 0.55, HAUTEUR_DE_LA_FLAMME = 0.3;

const rejoindre = (dt, reponse) => 1 - Math.exp(-dt * reponse);

function torche(rang) {
  const manche = new THREE.Mesh(new THREE.CylinderGeometry(0.017, 0.014, 0.62, 8), new THREE.MeshStandardMaterial({ color: 0x4a3320, roughness: 0.9 }));
  const tete = new THREE.Mesh(new THREE.SphereGeometry(0.036, 10, 8), new THREE.MeshStandardMaterial({ color: 0x1a120c, emissive: 0xff7a22, emissiveIntensity: 1.6, roughness: 1 }));
  tete.position.y = 0.31;
  const meche = flamme(rang * 1.93, HAUTEUR_DE_LA_FLAMME);
  meche.position.y = 0.32;
  return new THREE.Group().add(manche, tete, meche);
}

// Relevé au fil des images : d'un bloc, les milliers de sondes d'un chemin figeaient la marche.
function* releverLeSol(chemin, longueur, solEn, depart) {
  const releve = [depart];
  for (let s = PAS_DU_RELIEF; s <= longueur + PAS_DU_RELIEF; s += PAS_DU_RELIEF) {
    const { x, z } = chemin(Math.min(s / longueur, 1));
    releve.push(solEn(x, z, releve.at(-1)) ?? releve.at(-1));
    yield;
  }
  return releve;
}

async function tracerLaRoute({ chemin: points, sol, ...marche }, ama, solEn) {
  const etapes = points.map((point) => pointEnM(ama, point));
  const longueur = etapes.reduce((d, p, i) => d + (i ? p.distanceTo(etapes[i - 1]) : 0), 0);
  const chemin = polyligne(etapes);
  return { ...marche, longueur, chemin, releve: await auFilDesImages(releverLeSol(chemin, longueur, solEn, sol * ama)) };
}

/** `corps` : combien paraissent à la fois au plus. Rend `suivre(dt, service, part)` ; rien ne descend avant le premier service où l'on marche. */
export function cohanimEnMarche({ scene, marches, ama, solEn, oeil, corps: nombre, descendre, preparer }) {
  let troupe = null, descente = null;
  const devant = new THREE.Vector3();

  async function habiller() {
    const [{ scene: modele, animations }, lumiereEn] = await Promise.all([descendre(), lumiereDuSol()]);
    const corps = [];
    await parTranches(Array(nombre).keys(), (k) => {
      const figure = clone(modele);
      mettreLaFigureEnMouvement(figure);
      const recu = eclairerEnMarche(figure);
      const avancer = demarcheDe(new THREE.AnimationMixer(figure), animations, (k * 0.37) % 1);
      figure.scale.setScalar(0.96 + 0.08 * ((k * 0.61) % 1));
      let main = null;
      figure.traverse((o) => { if (MAIN.test(o.name)) main = o; });
      const feu = Object.assign(torche(k), { visible: false });
      corps.push({ figure, avancer, pencher: elanDe(), appuis: appuisDe(figure, solEn), tomber: jupeDuPassant(figure), regarder: regardDe(figure), cap: 0, recu, main, feu, s: 0, cote: k % 2 ? 1 : -1 });
    });
    const reunis = new THREE.Group().add(...corps.map(({ figure }) => figure));
    scene.add(reunis);
    await parTranches(corps, ({ figure }) => appuyerAuSol(figure, null));
    await preparer(reunis);
    for (const { figure, feu } of corps) {
      figure.visible = false;
      scene.add(feu);
    }
    const routes = {};
    for (const [nom, marche] of Object.entries(marches)) routes[nom] = await tracerLaRoute(marche, ama, solEn);
    troupe = { corps, routes, lumiereEn };
  }

  function cacher(un) {
    un.figure.visible = un.feu.visible = false;
  }

  function solA({ releve }, s) {
    const i = Math.min(s / PAS_DU_RELIEF, releve.length - 1.001), k = Math.floor(i);
    return releve[k] + (releve[k + 1] - releve[k]) * (i - k);
  }

  function eclairer(un, dt, porteLeFeu) {
    const lieu = troupe.lumiereEn(devant.copy(un.figure.position).setY(un.figure.position.y + 1.6));
    const feu = porteLeFeu ? ECLAT_DE_LA_TORCHE / Math.max(CUITE_DU_MOMENT.value, 1e-3) : 0;
    lieu?.forEach((face, f) => un.recu[f].lerp(devant.copy(face).addScaledVector(FLAMME, feu * (f === 3 ? 0.3 : 1)), rejoindre(dt, CHANGEMENT_DE_LUMIERE)));
  }

  function tenirLaTorche({ feu, main }) {
    feu.visible = true;
    main.getWorldPosition(feu.position);
    feu.position.y += 0.14;
  }

  function animer(un, route, dt, vitesse) {
    const { figure, avancer, pencher, appuis, tomber, regarder, cap } = un, taille = figure.scale.x;
    const degres = Math.abs(solA(route, un.s + DEVANT) - solA(route, un.s)) > RAIDE;
    appuis.poser(dt, avancer(dt, vitesse / taille, degres ? FOULEE_DES_DEGRES / taille : Infinity), pencher(dt, vitesse, figure.rotation.y));
    regarder(dt, cap - figure.rotation.y);
    tomber(dt, figure.position.distanceTo(oeil()));
  }

  function seTenirLa({ figure, avancer, pencher, appuis, tomber }) {
    appuis.lacher();
    appuis.poser(0, avancer(0, 0), pencher(Infinity, 0, figure.rotation.y));
    tomber(Infinity, figure.position.distanceTo(oeil()));
  }

  function placer(un, route, s, dt, porteLeFeu) {
    if (s <= 0 || s >= route.longueur) return cacher(un);
    const { figure } = un;
    const parait = !figure.visible, saute = parait || Math.abs(s - un.s) > SAUT;
    const vitesse = saute || dt === 0 ? 0 : Math.abs(s - un.s) / dt;
    un.s = s;
    figure.visible = true;
    reglerLaPresence(figure, Math.min(s, route.longueur - s) / SEUIL);
    const ici = route.chemin(s / route.longueur);
    devant.copy(route.chemin(Math.min((s + 0.6) / route.longueur, 1))).sub(ici);
    const cap = devant.lengthSq() > 1e-6 ? Math.atan2(devant.x, devant.z) : figure.rotation.y;
    const tour = cap - figure.rotation.y;
    un.cap = cap;
    figure.rotation.y += Math.atan2(Math.sin(tour), Math.cos(tour)) * (saute ? 1 : rejoindre(dt, DEMI_TOUR));
    figure.position.set(ici.x + Math.cos(cap) * DEPORT * un.cote, solA(route, s), ici.z - Math.sin(cap) * DEPORT * un.cote);
    eclairer(un, saute ? Infinity : dt, porteLeFeu);
    if (saute) seTenirLa(un); else animer(un, route, dt, vitesse);
    if (porteLeFeu) tenirLaTorche(un); else un.feu.visible = false;
  }

  function suivreLaRoute(route, part, libres, dt) {
    const fait = THREE.MathUtils.clamp((part - route.de) / (route.a - route.de), 0, 1);
    const avance = fait * (route.longueur + (route.marcheurs - 1) * ECART);
    for (let k = 0; k < route.marcheurs && libres.length; k++) placer(libres.shift(), route, avance - k * ECART, dt, k < route.torches);
  }

  return function suivre(dt, service, part) {
    const noms = service?.marches ?? [];
    if (!troupe) return void (noms.length && (descente ??= habiller()));
    const libres = [...troupe.corps];
    for (const nom of noms) suivreLaRoute(troupe.routes[nom], part, libres, dt);
    for (const un of libres) if (un.figure.visible) cacher(un);
  };
}
