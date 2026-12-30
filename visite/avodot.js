// Les avodot jouées de bout en bout : chaque cohen a son clip, chaque ustensile le sien, et l'heure seule dit où ils en sont.
// Seules sont en mémoire celle qui se joue et la suivante : ensemble, leurs clips prendraient 80 Mo.
import * as THREE from "three";
import { clone } from "three/addons/utils/SkeletonUtils.js";
import { mettreEnMouvement } from "./corps_en_mouvement.js";
import { parTranches } from "./fil.js";
import { jupeDuPassant } from "./jupe.js";
import { lumiereDesPortes } from "./lumiere_des_portes.js";
import { eclairerEnMarche, reglerLaPresence } from "./lumiere_des_figurants.js";
import { lumiereDuSol } from "./lumiere_du_sol.js";
import { appuyerAuSol } from "./ombre_de_contact.js";
import { piecesDuDecor } from "./pieces_du_decor.js";

const VISAGE = /^visage_(\d+)$/;
const PERSONNE = -1;               // le rang de qui tient une chose, quand elle est posée
const ENTREE = 0.8;                // s : il paraît et se retire en fondu
const HAUTEUR_DE_POITRINE = 1.3, CHANGEMENT_DE_LUMIERE = 6;
const DANS_L_OEIL = 0.5, A_CROISER = 0.9;   // m : qui passe sur le visiteur s'efface, sans quoi il en verrait le dedans
const SAUT_DU_CURSEUR = 1;         // s de clip : au-delà, on n'a pas marché, on a changé d'heure
const HEURE_POSEE = 0.4;           // s : le curseur qui traverse la journée ne fait pas descendre tout ce qu'il survole

const MIDI = 12;
// L'après-midi rejoue l'ordre du matin, sans ce qui n'appartient qu'à lui.
const etapeA = ({ etapes }, t, service) => etapes.findLast((etape) => etape.debut <= t && !(etape.du_matin && service.debut >= MIDI)) ?? null;
const maillagesDe = (racine) => {
  const maillages = [];
  racine.traverse((o) => { if (o.isMesh) maillages.push(o); });
  return maillages;
};

/** Un service qui a son avoda dure ce que dure son clip, autant de fois qu'il la reprend : on y voit chaque geste à son allure. */
export const avecLeurAvoda = (services, fiches) => services.map((service) =>
  (service.avoda ? { ...service, secondes: fiches[service.avoda].duree * (service.reprises ?? 1) } : service));

/** Où en est le clip, en secondes, à cette part faite du service. */
export const instantDuClip = ({ reprises = 1 }, part, { duree }) => (part * reprises) % 1 * duree;

/** Ce que le décor n'a plus pendant une avoda : l'ustensile posé là que le cohen prend, la pièce qu'il met en mouvement. */
const manquantsDe = ({ remplace, pieces }) => [...remplace, ...Object.values(pieces)];
// Le bord libre d'un vantail, compté de son gond : de quoi le tracer vu d'en haut, où qu'il en soit de son tour.
function bordDuVantail({ matrix, children }) {
  const bord = new THREE.Vector3(), point = new THREE.Vector3();
  for (const { geometry: { attributes: { position } } } of children) for (let i = 0; i < position.count; i++) {
    point.fromBufferAttribute(position, i).applyMatrix4(matrix).setY(0);
    if (point.lengthSq() > bord.lengthSq()) bord.copy(point);
  }
  return bord;
}
const vantauxDe = (acte) => (acte?.choses ?? []).filter(({ bord }) => bord)
  .map(({ figure: { position, quaternion }, bord }) => ({ gond: position, bord: bord.clone().applyQuaternion(quaternion).add(position) }));
const aDesPortes = ({ pieces }) => Object.values(pieces).some(({ ferme }) => ferme);

/** `suivre(dt, service, part, prochaine)` place chacun et fait descendre l'avoda `prochaine` ; `changerDEtape(etape)` quand un autre geste commence, `changerDeVue(vue, vantaux)` quand celui qui sert s'arrête ailleurs, null quand plus rien ne se joue, `vantaux()` : où en sont les portes qu'il mène, `regarder(pieds, dt)` tant qu'on le voit ; `oeil()` : d'où l'on regarde. */
export function avodotDuJour({ scene, fiches, decor, descendre, preparer, oublier, changerDEtape, changerDeVue, regarder, oeil }) {
  let troupe = null, descente = null, descenteManquee = false, enCours = null, etape = null, vue = null, attendue = null, posee = 0, paru = 0, instant = 0;
  const ici = new THREE.Vector3(), pieces = piecesDuDecor(decor, Object.values(fiches).flatMap(({ remplace }) => remplace));
  const actes = new Map();

  // Une même ossature porte tous les visages : chaque corps en garde un.
  function unCorps(modele, visage) {
    const figure = clone(modele);
    for (const maillage of maillagesDe(figure)) {
      if (Number(maillage.name.match(VISAGE)[1]) !== visage) maillage.removeFromParent();
      else mettreEnMouvement(maillage);
    }
    return { visage, rang: null, figure, recu: eclairerEnMarche(figure), melangeur: new THREE.AnimationMixer(figure), tomber: jupeDuPassant(figure), action: null, eclaire: false };
  }

  function uneChose(figure) {
    maillagesDe(figure).forEach(mettreEnMouvement);
    return { figure, recu: eclairerEnMarche(figure), eclaire: false };
  }

  // Le clip fait bouger un grain : la pièce du Temple prend sa place, et son nom, par lequel le clip la retrouve.
  function unePiece(grain, piece, eclairerLaPorte) {
    const detachee = pieces.detacher(piece);
    if (piece.ferme) eclairerLaPorte(grain.name, detachee, piece.ferme.tour);
    return { figure: new THREE.Group().copy(grain, false).add(detachee), duDecor: true, bord: piece.ferme && bordDuVantail(detachee) };
  }

  // De chaque visage, autant de corps qu'en demande l'avoda qui en montre le plus.
  function visagesDeTous() {
    const combien = [];
    for (const { visages } of Object.values(fiches)) {
      visages.forEach((visage) => { combien[visage] = Math.max(combien[visage] ?? 0, visages.filter((un) => un === visage).length); });
    }
    return combien.flatMap((nombre, visage) => Array(nombre).fill(visage));
  }

  async function habiller() {
    const [{ scene: tout }, lumiereEn] = await Promise.all([descendre("cohen"), lumiereDuSol()]);
    const corps = [];
    await parTranches(visagesDeTous(), (visage) => corps.push(unCorps(tout.getObjectByName("cohen"), visage)));
    const reunis = new THREE.Group().add(...corps.map(({ figure }) => figure));
    for (const { figure } of corps) figure.visible = false;
    scene.add(reunis);
    await parTranches(corps, ({ figure }) => appuyerAuSol(figure, null));
    await preparer(reunis);
    troupe = { corps, lumiereEn };
  }

  async function monter(nom) {
    const fiche = fiches[nom];
    const [{ scene: tout, animations }, eclairerLaPorte] = await Promise.all([descendre(nom), aDesPortes(fiche) && lumiereDesPortes()]);
    const figureDe = (chose) => tout.getObjectByName(chose);
    const choses = fiche.choses.map((chose) => (fiche.pieces[chose] ? unePiece(figureDe(chose), fiche.pieces[chose], eclairerLaPorte) : uneChose(figureDe(chose))));
    const accessoires = Object.assign(new THREE.Group(), { visible: false });
    for (const { figure } of choses) accessoires.add(figure);
    scene.add(accessoires);
    pieces.reperer(manquantsDe(fiche));
    await preparer(accessoires);
    return { accessoires, choses, clips: new Map(animations.map((clip) => [clip.name, clip])), melangeur: new THREE.AnimationMixer(accessoires), action: null };
  }

  function demonter({ accessoires, clips, melangeur }) {
    scene.remove(accessoires);
    melangeur.stopAllAction();
    melangeur.uncacheRoot(accessoires);
    for (const { melangeur: sien } of troupe?.corps ?? []) for (const clip of clips.values()) sien.uncacheClip(clip);
    const maillages = maillagesDe(accessoires);
    oublier(maillages);
    for (const { geometry, material } of maillages) {
      geometry.dispose();
      for (const valeur of Object.values(material)) if (valeur?.isTexture) valeur.dispose();
      material.dispose();
    }
  }

  function garder(...noms) {
    for (const nom of noms) {
      if (!nom || actes.has(nom)) continue;
      const place = { acte: null };
      actes.set(nom, place);
      // Manquée, elle garde sa place sans rien jouer, et se redemande la prochaine fois que son heure revient.
      monter(nom).then((acte) => { if (actes.get(nom) === place) place.acte = acte; else demonter(acte); }, (echec) => console.warn(`avoda ${nom}`, echec));
    }
    for (const [nom, { acte }] of actes) {
      if (noms.includes(nom) || nom === enCours) continue;
      actes.delete(nom);
      if (acte) demonter(acte);
    }
  }

  function jouer(porteur, clip) {
    porteur.action?.stop();
    porteur.action = clip ? porteur.melangeur.clipAction(clip).play() : null;
  }

  /** À chaque joueur un corps qui a son visage : il le garde d'une avoda à l'autre. */
  function distribuer(visages) {
    for (const un of troupe.corps) un.rang = null;
    visages.forEach((visage, rang) => { troupe.corps.find((un) => un.rang === null && un.visage === visage).rang = rang; });
  }

  function changerDAvoda(nom) {
    const quitte = actes.get(enCours)?.acte, acte = actes.get(nom)?.acte;
    if (quitte) {
      jouer(quitte, null);
      quitte.accessoires.visible = false;
      pieces.montrer(manquantsDe(fiches[enCours]), true);
    }
    if (acte) {
      jouer(acte, acte.clips.get(nom));
      acte.accessoires.visible = true;
      for (const chose of acte.choses) chose.eclaire = false;
      pieces.montrer(manquantsDe(fiches[nom]), false);
    }
    distribuer(acte ? fiches[nom].visages : []);
    for (const un of troupe.corps) {
      un.figure.visible = false;
      un.eclaire = false;
      jouer(un, un.rang === null ? null : acte.clips.get(`${nom}/${fiches[nom].joueurs[un.rang]}`));
    }
    enCours = nom;
    paru = 0;
  }

  function arreterA(porteur, t) {
    if (!porteur.action) return;
    porteur.action.time = Math.min(t, porteur.action.getClip().duration - 1e-3);
    porteur.melangeur.update(0);
  }

  // Là où une autre heure vient de le poser, sa robe pend déjà.
  function habillerDeSaRobe({ figure, tomber, eclaire }, dt, aSaute) {
    if (figure.visible) tomber(aSaute || !eclaire ? Infinity : dt, figure.position.distanceTo(oeil()));
  }

  // L'argent ne reflète que ce que son lieu a en face de lui : sous le seul ciel de la nuit, la ma'hta virait au bleu.
  function eclairer(un, dt, hauteur) {
    const faces = troupe.lumiereEn(ici.copy(un.figure.position).setY(un.figure.position.y + hauteur));
    const part = un.eclaire ? 1 - Math.exp(-dt * CHANGEMENT_DE_LUMIERE) : 1;
    faces?.forEach((face, f) => un.recu[f].lerp(face, part));
    un.eclaire = true;
  }

  const ecartDeLOeil = ({ position }) => (ici.copy(position).setY(position.y + HAUTEUR_DE_POITRINE).distanceTo(oeil()) - DANS_L_OEIL) / (A_CROISER - DANS_L_OEIL);

  // Il ne paraît que le temps qu'il sert ; ce qu'il tient entre et sort avec lui.
  function montrerQuiSert({ presences, porteurs, duree }, choses, t) {
    const parts = presences.map(([parait, seRetire]) => Math.min(t - parait, seRetire - t, duree - t, paru) / ENTREE);
    for (const { figure, rang } of troupe.corps) {
      if (rang === null) continue;
      parts[rang] = Math.min(parts[rang], ecartDeLOeil(figure));
      figure.visible = parts[rang] > 0;
      reglerLaPresence(figure, parts[rang]);
    }
    choses.forEach(({ figure, duDecor }, k) => {
      if (duDecor) return;
      const [, rang] = porteurs[k].findLast(([debut]) => debut <= t) ?? porteurs[k][0];
      const part = rang === PERSONNE ? 1 : parts[rang];
      figure.visible = part > 0;
      reglerLaPresence(figure, part);
    });
  }

  function cadrer(etapeJouee, t) {
    const regardee = etapeJouee && (etapeJouee.vues.findLast(({ debut }) => debut <= t) ?? etapeJouee.vues[0]);
    if (regardee !== vue) changerDeVue(vue = regardee, () => vantauxDe(actes.get(enCours)?.acte));
  }

  // Le geste se dit à son heure, que ceux qui le font soient descendus ou non : un réseau lent ne le tait pas.
  function annoncer(service, part) {
    const nom = service?.avoda;
    const connue = nom && (posee >= HEURE_POSEE || actes.get(nom)?.acte);
    const voulue = connue ? etapeA(fiches[nom], instantDuClip(service, part, fiches[nom]), service) : null;
    if (voulue !== etape) changerDEtape(etape = voulue);
  }

  function accompagnerCeluiQuiSert(dt) {
    const servant = vue && troupe.corps.find(({ rang }) => rang === vue.rang);
    if (servant?.figure.visible) regarder(servant.figure.position, dt);
  }

  return function suivre(dt, service, part, prochaine) {
    const voulue = service?.avoda ?? null;
    if (voulue !== attendue && descenteManquee) [descente, descenteManquee] = [null, false];
    posee = voulue === attendue ? posee + dt : 0;
    attendue = voulue;
    if (posee >= HEURE_POSEE && (voulue || prochaine)) {
      descente ??= habiller().catch((echec) => { descenteManquee = true; console.warn("cohanim des avodot", echec); });
      garder(voulue, prochaine);
    }
    annoncer(service, part);
    if (!troupe) return;
    const nom = actes.get(voulue)?.acte ? voulue : null;
    if (nom !== enCours) changerDAvoda(nom);
    if (!nom) return cadrer(null);
    const fiche = fiches[nom], { acte } = actes.get(nom), t = instantDuClip(service, part, fiche);
    paru += dt;
    const aSaute = t < instant || t - instant > SAUT_DU_CURSEUR;
    instant = t;
    arreterA(acte, t);
    montrerQuiSert(fiche, acte.choses, t);
    for (const un of troupe.corps) {
      if (!un.action) continue;
      arreterA(un, t);
      habillerDeSaRobe(un, dt, aSaute);
      eclairer(un, dt, HAUTEUR_DE_POITRINE);
    }
    for (const chose of acte.choses) if (!chose.duDecor) eclairer(chose, dt, 0.1);
    cadrer(etapeA(fiche, t, service), t);
    accompagnerCeluiQuiSert(dt);
  };
}
