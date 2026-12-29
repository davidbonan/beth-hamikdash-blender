// Les figurants, en troupes : celle de la visite libre et celle de chaque parcours, chacune à l'heure de son service.
import * as THREE from "three";
import { enBoite } from "./cadrage.js";
import { animerLesDoubles, poserLesDoubles } from "./doubles.js";
import { auFilDesImages, laisserPeindre } from "./fil.js";
import { flamme } from "./flamme.js";
import { imagesAPart } from "./images_a_part.js";
import { jupeDuPassant } from "./jupe.js";
import { eclairerParSonLieu, reglerLaPresence } from "./lumiere_des_figurants.js";
import { lumiereDuSol } from "./lumiere_du_sol.js";
import { ETOFFES } from "./matieres.js";
import { appuyerAuSol, quitterLeSol } from "./ombre_de_contact.js";
import { AMA } from "./partage.js";
import { PROFIL } from "./qualite.js";
import { plafondDuDecodage, reduire } from "./textures.js";

// Une troupe pour la visite libre, une par parcours : chacune descend la première fois qu'on la demande.
// Chemins écrits en entier : empreintes.py ne signe que ceux qu'il lit.
export const TROUPES = {
  figures: { glb: "./figures.glb", json: "./figures.json" },
  figures_tamid: { glb: "./figures_tamid.glb", json: "./figures_tamid.json" },
  figures_kippour: { glb: "./figures_kippour.glb", json: "./figures_kippour.json" },
  figures_shoeva: { glb: "./figures_shoeva.glb", json: "./figures_shoeva.json" },
  figures_pessah: { glb: "./figures_pessah.glb", json: "./figures_pessah.json" },
  figures_bikkourim: { glb: "./figures_bikkourim.glb", json: "./figures_bikkourim.json" },
  figures_souccot: { glb: "./figures_souccot.glb", json: "./figures_souccot.json" },
  figures_hakhel: { glb: "./figures_hakhel.glb", json: "./figures_hakhel.json" },
  figures_nazir: { glb: "./figures_nazir.glb", json: "./figures_nazir.json" },
};
export const TROUPE_LIBRE = "figures";

// Le générateur rend un relief presque plat, moins d'un degré de pente médiane : en 1024, normales et rugosité pesaient les deux tiers d'un figurant.
// La lumière cuite, une carte par place, n'a pas plus de finesse.
const COTE_D_UNE_CARTE_DOUCE = Math.min(PROFIL.textures.figurants / 2, 512);
const estGenere = ({ name }) => name.startsWith("Figure_Genere_");
// Pris en pose, il garde son relief entier : c'est le grain de sa peau. Peau, lin et métal se distinguent bien plus grossièrement.
const estPrisEnPose = ({ name }) => name.startsWith("Figure_Pose_");
const MARGE_GESTE = 0.35;
const MARGE_OBJET = 0.12;
const HAUTEUR_FLAMME_TORCHE = 0.3;
const HAUTEUR_DE_POITRINE = 1.3;
// Un service succède à l'autre sous les yeux : la relève attend qu'on les détourne, puis se fait en fondu.
const SURSIS = 3, DUREE_DE_LA_RELEVE = 1.4;

// Os par os, toute la peau d'une troupe figeait l'image près d'une seconde à son arrivée. Ceux-ci rendent sa boîte à cinq centimètres près, et un petit objet se lit en entier.
const SOMMETS_LUS = 600;
function boiteEnPose(maillage) {
  const boite = new THREE.Box3(), sommet = new THREE.Vector3(), { count } = maillage.geometry.attributes.position;
  const pas = Math.max(1, Math.floor(count / SOMMETS_LUS));
  for (let i = 0; i < count; i += pas) boite.expandByPoint(maillage.getVertexPosition(i, sommet));
  return boite;
}

function texturesDe(racine) {
  const textures = new Set();
  racine.traverse((o) => {
    if (o.isMesh) for (const valeur of Object.values(o.material)) if (valeur?.isTexture) textures.add(valeur);
  });
  return [...textures];
}

function cartesDouces(racine) {
  const cartes = new Set();
  racine.traverse((o) => {
    if (!o.isMesh) return;
    cartes.add(o.material.lumiereCuite);
    if (estGenere(o.material)) cartes.add(o.material.normalMap);
    if (estGenere(o.material) || estPrisEnPose(o.material)) cartes.add(o.material.roughnessMap).add(o.material.metalnessMap);
  });
  return cartes;
}

/** À donner au lecteur des figurants : leurs images se décodent une à une, déjà ramenées à la mesure du profil. */
export const imagesDesFigurants = imagesAPart(plafondDuDecodage(PROFIL.textures.figurants));

// Un figurant se lit sur quelques centaines de pixels au plus : le profil léger ramène ses textures à cette mesure.
export async function plafonnerLesFigurants(racine) {
  const textures = texturesDe(racine), douces = cartesDouces(racine);
  await Promise.all(textures.map((t) => reduire(t, { cote: douces.has(t) ? COTE_D_UNE_CARTE_DOUCE : PROFIL.textures.figurants })));
  return textures;
}

export function troupesDeFigurants({ scene, camera, renderer, chargeur, rendu, accueillir, quitter, obstacles,
  distributions, conceptDe }) {
  const troupes = {};
  const chargements = {};
  const EMPRISES_FIGURANTS = Object.fromEntries(Object.entries(distributions).map(([nom, { emprises }]) =>
    [nom, Object.values(emprises).map(enBoite)]));
  // La voulue change à la demande, la présente sous le voile du fondu qui suit.
  let troupeVoulue = TROUPE_LIBRE, troupePresente = TROUPE_LIBRE;
  // Les figurants que l'étape d'un parcours appelle, par nom ou par concept ; null : toute la troupe.
  let appeles = null;
  const PRISE = new THREE.MeshBasicMaterial();

  // Le clic vise une boîte portée par le figurant : un rayon sur un corps animé transforme chaque sommet en JavaScript.
  function* prendreEnMain(figurant) {
    const emprise = new THREE.Box3(), maillages = [];
    figurant.traverse((o) => { if (o.isMesh) maillages.push(o); });
    for (const maillage of maillages) {
      const { material: matiere } = maillage;
      matiere.side = ETOFFES.has(matiere.name) ? THREE.DoubleSide : THREE.FrontSide;
      maillage.castShadow = PROFIL.figurants.ombre;
      maillage.receiveShadow = true;
      if (!maillage.isSkinnedMesh) continue;
      maillage.boundingBox = boiteEnPose(maillage);
      maillage.boundingSphere = maillage.boundingBox.getBoundingSphere(new THREE.Sphere());
      maillage.boundingSphere.radius += MARGE_GESTE;
      emprise.union(maillage.boundingBox.clone().applyMatrix4(maillage.matrix));
      yield;
    }
    // Un objet posé sans personne pour le tenir n'a pas de corps : sa forme est sa prise.
    if (emprise.isEmpty() && figurant.isMesh) {
      figurant.geometry.computeBoundingBox();
      emprise.copy(figurant.geometry.boundingBox).expandByScalar(MARGE_OBJET);
    }
    const prise = new THREE.Mesh(new THREE.BoxGeometry(...emprise.getSize(new THREE.Vector3()).toArray()), PRISE);
    emprise.getCenter(prise.position);
    prise.visible = false;
    prise.userData.concept = conceptDe(figurant);
    figurant.add(prise);
    return prise;
  }

  // Où le figurant peut paraître : sa prise, et tout le trajet de son concept s'il marche ou danse.
  function etendueDe(figurant, prise, emprises, animations) {
    const etendue = new THREE.Box3().setFromObject(prise);
    const bouge = animations.some((clip) => clip.tracks.some((piste) => piste.name === `${figurant.name}.position`));
    const trajet = bouge && emprises[conceptDe(figurant)];
    return trajet ? etendue.union(enBoite(trajet)) : etendue;
  }

  // La tête d'étoupe est au bout du manche, sur l'axe y du maillage : la flamme s'y pose, droite, quoi que fasse la torche.
  function allumerTorches(figurant, rang) {
    const torches = [];
    figurant.traverse((o) => { if (o.isMesh && /_avouka(_\d+)?$/.test(o.name)) torches.push(o); });
    return torches.map((torche, i) => {
      torche.geometry.computeBoundingBox();
      const meche = flamme((rang + i) * 1.93, HAUTEUR_FLAMME_TORCHE);
      scene.add(meche);
      return { torche, meche, bout: new THREE.Vector3(0, torche.geometry.boundingBox.max.y - 0.06, 0) };
    });
  }

  function suivreTorches(troupe) {
    if (!troupe.torches.length) return;
    troupe.scene.updateMatrixWorld();
    for (const { torche, meche, bout } of troupe.torches) meche.position.copy(bout).applyMatrix4(torche.matrixWorld);
  }

  const estAppele = (figurant) => appeles === null || appeles.has(figurant.name) || appeles.has(conceptDe(figurant));

  // Caché, un figurant sort de ce que le doigt vise, et ses torches s'éteignent.
  function montrerFigurant(membre, visible) {
    const { figurant, prise, torches } = membre;
    membre.presence = visible ? 1 : 0;
    reglerLaPresence(figurant, 1);
    figurant.visible = visible;
    for (const { meche } of torches) meche.visible = visible;
    const rang = obstacles.indexOf(prise);
    if (visible && rang < 0) obstacles.push(prise);
    if (!visible && rang >= 0) obstacles.splice(rang, 1);
  }

  // Les autres troupes se cachent ; de la présente, les figurants que l'étape appelle.
  function montrerTroupes() {
    for (const [nom, troupe] of Object.entries(troupes)) {
      const presente = nom === troupePresente;
      troupe.scene.visible = presente;
      for (const membre of troupe.membres) montrerFigurant(membre, presente && estAppele(membre.figurant));
    }
  }

  const cadre = new THREE.Frustum(), projection = new THREE.Matrix4();
  const cadrer = () => cadre.setFromProjectionMatrix(projection.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));

  function tisser(membre, presence) {
    if (presence === 0 || presence === 1) return montrerFigurant(membre, presence === 1);
    if (!membre.figurant.visible) montrerFigurant(membre, true);
    membre.presence = presence;
    reglerLaPresence(membre.figurant, presence);
  }

  function releverLeService(dt) {
    const troupe = troupes[troupePresente];
    if (!troupe) return;
    cadrer();
    for (const membre of troupe.membres) {
      const voulue = estAppele(membre.figurant) ? 1 : 0;
      if (membre.presence === voulue) { membre.sursis = SURSIS; continue; }
      membre.sursis -= dt;
      if (!cadre.intersectsBox(membre.etendue)) tisser(membre, voulue);
      else if (membre.sursis <= 0) tisser(membre, THREE.MathUtils.clamp(membre.presence + (voulue ? dt : -dt) / DUREE_DE_LA_RELEVE, 0, 1));
    }
  }

  // Le tamid s'égorge au couchant le matin, au levant l'après-midi (Tamid 4:1) : les mêmes cohanim, `ailleurs` en amot par concept.
  function deplacer(ailleurs = {}) {
    for (const { membres } of Object.values(troupes)) for (const membre of membres) {
      const [x, z] = ailleurs[conceptDe(membre.figurant)] ?? [0, 0];
      const pas = membre.place.clone().add(new THREE.Vector3(x * AMA, 0, z * AMA)).sub(membre.figurant.position);
      if (pas.lengthSq() === 0) continue;
      membre.figurant.position.add(pas);
      membre.etendue.translate(pas);
      membre.figurant.updateMatrixWorld(true);
    }
  }

  // En marche, un figurant ne paraît ni ne disparaît sous les yeux : il attend d'être hors du cadre.
  function relayerHorsDuCadre() {
    const troupe = troupes[troupePresente];
    if (!troupe) return;
    cadrer();
    for (const membre of troupe.membres) {
      const voulu = estAppele(membre.figurant);
      if (membre.figurant.visible !== voulu && !cadre.intersectsBox(membre.etendue)) montrerFigurant(membre, voulu);
    }
  }

  // Envoyées d'un bloc à la première image de la troupe, ses textures figeaient la marche : une par image, avant qu'elle n'entre.
  async function envoyerTextures(textures) {
    for (const texture of textures) {
      renderer.initTexture(texture);
      await laisserPeindre();
    }
  }

  function rendreLaMemoire(maillages) {
    const materiaux = new Set(maillages.map((m) => m.material));
    for (const maillage of maillages) {
      maillage.geometry.dispose();
      maillage.skeleton?.dispose();
    }
    for (const materiau of materiaux) {
      for (const valeur of Object.values(materiau)) if (valeur?.isTexture) valeur.dispose();
      materiau.dispose();
    }
  }

  // Compilés avant d'entrer en scène : sinon la première image qui les voit fige la marche le temps de leurs nuanceurs.
  async function poserFigurants({ scene: troupe, animations }, { emprises, lumiere = {}, cartes = {}, doubles = {} }) {
    poserLesDoubles(troupe, doubles);
    const lumiereEn = await lumiereDuSol();
    const facesDe = ({ name, position: { x, y, z } }) => lumiere[name] ?? lumiereEn({ x, y: y + HAUTEUR_DE_POITRINE, z })?.map((face) => face.toArray());
    await Promise.all(troupe.children.map((figurant) => {
      const faces = facesDe(figurant);
      const cuite = cartes[figurant.name];
      return faces && eclairerParSonLieu(figurant, faces, cuite && { ...cuite, plafond: plafondDuDecodage(COTE_D_UNE_CARTE_DOUCE) });
    }));
    const textures = await plafonnerLesFigurants(troupe);
    const melangeur = new THREE.AnimationMixer(troupe), membres = [], torches = [];
    await auFilDesImages((function* () {
      for (const clip of animations) {
        melangeur.clipAction(clip).play();
        yield;
      }
      animerLesDoubles(melangeur, animations, doubles);
      yield melangeur.update(0);
      troupe.updateMatrixWorld(true);
      for (const figurant of [...troupe.children]) {
        const prise = yield* prendreEnMain(figurant);
        appuyerAuSol(figurant, lumiere[figurant.name]);
        prise.updateMatrixWorld();
        const siennes = allumerTorches(figurant, torches.length);
        torches.push(...siennes);
        membres.push({ figurant, prise, torches: siennes, tomber: jupeDuPassant(figurant), etendue: etendueDe(figurant, prise, emprises, animations), place: figurant.position.clone(), presence: 1, sursis: SURSIS });
        yield;
      }
    })());
    await envoyerTextures(textures);
    await rendu.preparer(troupe);
    return { scene: troupe, melangeur, membres, torches };
  }

  // Une troupe renvoyée pendant sa descente est libérée à l'arrivée, sans entrer en scène.
  function chargerTroupe(nom) {
    if (!PROFIL.figurants.presents) return Promise.resolve();
    if (chargements[nom]) return chargements[nom];
    const chargement = chargeur.loadAsync(TROUPES[nom].glb).then((glb) => poserFigurants(glb, distributions[nom])).then((troupe) => {
      if (chargements[nom] !== chargement) return libererTroupe(troupe);
      scene.add(troupe.scene);
      troupe.scene.updateMatrixWorld(true);
      troupes[nom] = troupe;
      accueillir(troupe.scene);
      suivreTorches(troupe);
      montrerTroupes();
      allegerLaTroupeLibre();
    });
    chargements[nom] = chargement;
    return chargement;
  }
  // Chaque troupe de parcours pèse des dizaines de textures : gardées toutes, les trois parcours menaient la mémoire GPU de 0,7 à 1,2 Go.
  function libererTroupe({ scene: troupe, melangeur, membres, torches }) {
    scene.remove(troupe);
    for (const { meche } of torches) {
      scene.remove(meche);
      meche.material.dispose();
    }
    for (const { figurant, prise } of membres) {
      quitterLeSol(figurant);
      const rang = obstacles.indexOf(prise);
      if (rang >= 0) obstacles.splice(rang, 1);
      prise.geometry.dispose();
    }
    melangeur.stopAllAction();
    melangeur.uncacheRoot(troupe);
    const maillages = [];
    troupe.traverse((o) => { if (o.isMesh && o.material !== PRISE) maillages.push(o); });
    quitter(maillages);
    rendreLaMemoire(maillages);
  }

  function renvoyerTroupe(nom) {
    const troupe = troupes[nom];
    delete chargements[nom];
    delete troupes[nom];
    if (troupe) libererTroupe(troupe);
  }

  // Gardée prête derrière un parcours, elle ne paraît pas : ses textures n'ont rien à faire sur le GPU, three les y renvoie au retour.
  function allegerLaTroupeLibre() {
    const libre = troupes[TROUPE_LIBRE];
    if (libre && troupePresente !== TROUPE_LIBRE) for (const texture of texturesDe(libre.scene)) texture.dispose();
  }

  async function presenterTroupe(voulue) {
    troupePresente = voulue;
    if (voulue === TROUPE_LIBRE && troupes[voulue]) await envoyerTextures(texturesDe(troupes[voulue].scene));
    montrerTroupes();
    // Une autre a pu être demandée pendant l'envoi : elle reste.
    const gardees = new Set([TROUPE_LIBRE, troupePresente, troupeVoulue]);
    for (const nom of Object.keys(chargements)) if (!gardees.has(nom)) renvoyerTroupe(nom);
    allegerLaTroupeLibre();
  }

  // La troupe du jour prend la suite de celle de l'ouverture sans voile : qui n'y était pas entre en fondu.
  async function prendreLaSuite(voulue) {
    const deja = new Set(figurantsVus());
    await presenterTroupe(voulue);
    for (const membre of troupes[voulue].membres) if (!deja.has(membre.figurant.name)) montrerFigurant(membre, false);
  }

  const figurantsVus = () => troupes[troupePresente]?.membres.filter((m) => m.figurant.visible).map((m) => m.figurant.name) ?? [];

  // Une carte d'ombre figée garderait l'ombre des figurants à leur pose de départ.
  const ombresPres = (point) => PROFIL.figurants.ombre && troupePresente in troupes
    && EMPRISES_FIGURANTS[troupePresente].some((b) => b.distanceToPoint(point) < PROFIL.ombres.portee);

  function animer(dt) {
    const troupe = troupes[troupePresente];
    if (!troupe) return;
    troupe.melangeur.update(dt);
    for (const { figurant, tomber } of troupe.membres) if (figurant.visible) tomber(dt, figurant.position.distanceTo(camera.position));
    suivreTorches(troupe);
  }

  // La voulue descend aussitôt ; elle n'entre en scène qu'à `presenter`, sous le voile.
  function demander(voulue) {
    if (voulue === troupeVoulue) return false;
    troupeVoulue = voulue;
    chargerTroupe(voulue);
    return true;
  }

  return {
    charger: chargerTroupe, demander, presenter: presenterTroupe, montrer: montrerTroupes, relayerHorsDuCadre, releverLeService, deplacer, animer, ombresPres,
    appeler(noms) { appeles = noms ? new Set(noms) : null; },
    chargements: () => Promise.all(Object.values(chargements)),
    figurantsVus, prendreLaSuite,
    get presente() { return troupePresente; },
    reglerLeTemps(t) {
      const troupe = troupes[troupePresente];
      if (!troupe) return;
      troupe.melangeur.setTime(t);
      for (const { tomber } of troupe.membres) tomber(Infinity, 0);
    },
  };
}
