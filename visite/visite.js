import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { calerLesAssises, deplierLesFibres, habiller, orienterLeTissage, refleteSaCour, ETOFFES, HAUTEUR_IMAGE, BLANC, EXPOSITION, EXPOSITION_DEHORS, PART_DU_CALCAIRE, TEINTE_CUITE } from "./matieres.js";
import { nappes } from "./nappes.js";
import { cartesLumiere, cartesOcclusion, rechargerCartes } from "./occlusion.js";
import { adaptation } from "./adaptation.js";
import { DANS_HEIKHAL, boiteDeLOulam, boiteDuHeikhal, boitesDesSondes, courDe, fenetresDuHeikhal, separerDuHeikhal, separerLesPortes, sonderHeikhal, sonderLaCour } from "./sonde.js";
import { chaine } from "./chaine.js";
import { refleterLesDallages } from "./reflet_du_dallage.js";
import { niveauxDeDetail } from "./detail.js";
import { brumer, cielDu, cuireLesNuages, domeVu, heureDu } from "./ciel.js";
import { aupresDeCeluiQuiSert } from "./aupres.js";
import { avecLeurAvoda, avodotDuJour } from "./avodot.js";
import { nerotDuJour } from "./nerot.js";
import { cohanimEnMarche } from "./cohanim_en_marche.js";
import { coursDuJour } from "./cours_du_jour.js";
import { curseurDeLHeure } from "./heure.js";
import { avecLeurStation, journeeDuTemple, joue } from "./journee.js";
import { serviceDuMoment } from "./service_du_moment.js";
import { voixDuJour } from "./voix_du_jour.js";
import { boutonDuSon } from "./bouton_du_son.js";
import { cibleEnM } from "./trajet.js";
import { epargner as epargnerOmbres, porterAuLoin, regler as reglerOmbres } from "./ombres.js";
import { CADENCE, ECHELLE_A_L_AISE, NIVEAU, PROFIL, marquerChargementAcheve, seRelever, seReplierSurLaLenteur } from "./qualite.js";
import { brancherJauge, signalerSaccade } from "./jauge.js";
import { regulerEchelle } from "./echelle.js";
import { gestesDuJour } from "./gestes_du_jour.js";
import { guetterLeRepos } from "./repos.js";
import { commandes } from "./pilotage.js";
import { panneau } from "./fiche.js";
import { initiation } from "./initiation.js";
import { enBoite, unirEmprises } from "./cadrage.js";
import { lieuxSouterrains, plan } from "./plan.js";
import { cinema } from "./cinema.js";
import { parcours } from "./parcours.js";
import { recherche } from "./recherche.js";
import { AMA, OEIL, marcheur } from "./marche.js";
import { ombresMobiles } from "./ombres_mobiles.js";
import { regrefferLesOmbres } from "./passe_des_ombres.js";
import { mesurerLesLots, trierLesTriangles } from "./collisions.js";
import { champDe } from "./champ.js";
import { compagnonDeMarche } from "./compagnon.js";
import { passantsDeLaVille } from "./passants.js";
import { installerLangue, langue, langueChoisie, suivreLangue, texte } from "./langue.js";
import { veillerAuxPannes } from "./pannes.js";
import { confier, lireConfie, oublierConfie } from "./memoire.js";
import { guetterLesGestes, noterUnGeste } from "./accalmie.js";
import { laisserPeindre, parTranches, partagerChaqueImage } from "./fil.js";
import { enPrechauffant } from "./compression.js";
import { ecranDeChargement } from "./chargement.js";
import { TROUPES, TROUPE_LIBRE, imagesDesFigurants, plafonnerLesFigurants, troupesDeFigurants } from "./figurants.js";
import { eclairerLeTemple } from "./eclairage.js";
import { fetesDuTemple } from "./fete.js";
import { designation } from "./designation.js";
import { annonce } from "./annonce.js";
import { coulisses } from "./coulisses.js";
import { vuesDuTemple } from "./vues.js";
import { voilerLInvisible } from "./visibilite.js";
import { batirLaVille } from "./ville.js";
import { telecharger } from "./telechargement.js";
import { conceptsEn, contenusSources, json } from "./encyclopedie.js";

// Une étoffe ne barre pas le passage. La parokhet en particulier : le Cohen Gadol la
// franchit, et une visite qui s'arrête devant elle n'atteint jamais le Kodesh
// HaKodashim. Elles restent visibles et interrogeables, seulement traversables.
// Le Soreg y figure pour une autre raison : le blockout le pose continu sur tout le
// pourtour, sans les ouvertures qu'il avait (Middot 2:3). S'y cogner, ce serait buter
// sur un manque du modèle, pas sur l'architecture.
const TRAVERSABLES = new Set(["parokhet", "chaines_devir", "soreg"]);

// ---------------------------------------------------------------------------
// données
// ---------------------------------------------------------------------------
const $ = (s) => document.querySelector(s);
const chargement = ecranDeChargement($("#chargement"));
const pannes = veillerAuxPannes({ etat: $("#etat"), chargement: $("#chargement") });

// Jusqu'au dernier chargement : rouvert à chacun, le compresseur reliait ses quatre encodeurs sous les yeux du visiteur.
let toutEstCharge = () => {};
if (PROFIL.textures.compressees) enPrechauffant(new Promise((charge) => { toutEstCharge = charge; }));

const [textes, fiche, ...contenus] = await Promise.all([
  json("./textes.json"),
  json("./concepts.json"),
  ...contenusSources(),
]);
installerLangue(textes);
// Encadrée par l'accueil, la scène marche seule et se tait : ni barre, ni fiche, ni initiation.
const CINEMA = new URLSearchParams(location.search).has("cinema");
document.documentElement.classList.toggle("cinema", CINEMA);
const [reperes, DESSIN_DU_PLAN, PLAN_DE_LA_VILLE, haltesCinema, { parcours: PARCOURS }, { marches: MARCHES, ...horaire }, AVODOT, VOIX, ...distributions] =
  await Promise.all([json("./reperes.json"), json("./plan.json"), json("./plan_de_la_ville.json"), CINEMA ? json("./cinema.json") : null,
    json("./parcours.json"), json("./journee.json"), json("./avodot.json"), json("./voix.json"), ...Object.values(TROUPES).map((t) => json(t.json))]);
const figurants = Object.fromEntries(Object.keys(TROUPES).map((nom, i) => [nom, distributions[i]]));
// Ce que la scène du Temple cadre d'elle-même, avant que les troupes n'y ajoutent leurs figurants.
const REPERES_DU_TEMPLE = new Set([...Object.keys(reperes.emprises), ...reperes.entrees.map((e) => e.id), ...reperes.vues.map((v) => v.id)]);
// Un concept joué par plusieurs troupes — les Léviim, douze au tamid, deux en visite libre — prend la boîte de toutes.
const unirBoites = (a, b) => (a ? {
  min: a.min.map((v, k) => Math.min(v, b.min[k])),
  max: a.max.map((v, k) => Math.max(v, b.max[k])),
} : b);
for (const { emprises, vues } of distributions) {
  for (const [id, boite] of Object.entries(emprises)) reperes.emprises[id] = unirBoites(reperes.emprises[id], boite);
  reperes.vues.push(...vues.filter((vue) => !reperes.vues.some((v) => v.id === vue.id)));
}
const EMPRISES = new Map(Object.entries(reperes.emprises).map(([id, b]) => [id, enBoite(b)]));
chargement.tracerLePlan(DESSIN_DU_PLAN, EMPRISES.get("mur_har_habayit"));

const CONCEPTS = await conceptsEn(langue(), fiche, contenus);

// ---------------------------------------------------------------------------
// scène
// ---------------------------------------------------------------------------
// Pas de profondeur logarithmique : écrite depuis le nuanceur, elle éteint le test de
// profondeur anticipé, et tout ce que les murs cachent passait par la matière — le
// Heikhal ombrait la cour entière derrière lui. Le tampon linéaire départage encore les
// 4,8 cm du placage d'or à trois cents mètres.
const renderer = new THREE.WebGLRenderer({ powerPreference: "high-performance" });
renderer.toneMappingExposure = EXPOSITION_DEHORS;
renderer.shadowMap.enabled = true;
// Le profil lourd ne s'en sert pas : `ombres.js` y remplace la lecture de la carte
// par une pénombre variable. Il reste le réglage du profil léger, qui garde celle-ci.
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.body.appendChild(renderer.domElement);
pannes.surveiller(renderer, () => reprendre());

const scene = new THREE.Scene();
const brume = brumer(scene);
const AIR_DEHORS = brume.density;

// L'ambiance ne doit PAS peser autant que le soleil. À 0,75 contre 1,9, chaque face
// recevait presque autant de lumière sans direction que de lumière du matin : le
// calcaire y perdait sa teinte et le modelé avec, et les murs rendaient un aplat gris.
// Le rapport compte plus que les niveaux — même arbitrage que le ciel du blockout.
// Elle descend une seconde fois, avec `ambiance` dans ciel.js : ce que ce réglage-ci
// corrigeait pour les parements, il restait à le corriger pour tout ce qui est à plat.
const cielAmbiant = new THREE.HemisphereLight(0xd5dbe0, 0x9c8b6c, cielDu("jour").lumieres.ciel);
scene.add(cielAmbiant);
// Matin, à l'est : l'axe de l'avoda, et la lumière qui rase la façade. Plus bas sur
// l'horizon, le soleil traverse plus d'atmosphère : il perd de la force et gagne de
// l'ambre, et c'est ce qui empêche un rasant de rendre le calcaire crayeux.
const soleil = new THREE.DirectionalLight(cielDu("jour").lumieres.astre.couleur, cielDu("jour").lumieres.astre.intensite);
reglerOmbres(soleil);
epargnerOmbres();
scene.add(soleil, soleil.target);
const appoint = new THREE.DirectionalLight(0xb9c6d4, cielDu("jour").lumieres.appoint);  // rebond du ciel à l'ouest
appoint.position.set(-140, 70, -40);
scene.add(appoint);

const HORIZON = 90000;         // m : les monts de Moab ferment la vue à soixante kilomètres, le ciel est derrière eux
const ciel = domeVu(renderer, HORIZON * 0.9);
scene.add(ciel);

const camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.12, HORIZON);
const champ = champDe(camera);
// La lampe de tête, là seulement où la lumière cuite laisse noir ; l'emprise du Heikhal couvre aussi ses cellules.
const LAMPE_TETE = 6;
// L'étage fait vingt amot sur soixante et une, haut de quarante, sans un jour : une lampe de tête n'en éclairait que le pied des murs.
const LAMPE_ALIYAH = 70;
// HaGola et les chambres sous l'Ezrat Israël ne voient le jour que par leur porte, HaKelim, fermée, par la baie du don, et la fosse des Shitin par sa trappe d'une ama.
const LAMPE_PAR_LIEU = { heikhal: 0.6, kodesh_hakodashim: 0.08, taim: LAMPE_TETE, aliyah: LAMPE_ALIYAH, shit: LAMPE_TETE, lishkat_hagola: LAMPE_TETE,
  lishkat_hakelim: LAMPE_TETE, lishkot_haleviim: LAMPE_TETE, lishkat_chashaim: LAMPE_TETE, beit_hamoked: LAMPE_TETE,
  ...Object.fromEntries([...lieuxSouterrains(DESSIN_DU_PLAN)].map((lieu) => [lieu, LAMPE_TETE])) };
const LAMPE_MAX = Math.max(...Object.values(LAMPE_PAR_LIEU));
const LAMPE_ETEINTE = 1e-3;
const lampe = new THREE.PointLight(0xffe9c4, 0, 26, 1.7);
// La tête du visiteur : la caméra est dans ses yeux, ou derrière l'épaule du cohen qui l'accompagne.
const tete = CINEMA ? camera : new THREE.PerspectiveCamera();
camera.add(lampe);
scene.add(camera);

const rendu = chaine(renderer, scene, camera);
const SALLES_DE_L_AZARA = ["heikhal", "oulam", "kodesh_hakodashim"];
// Le Heikhal et le Kodesh HaKodashim en deçà du mur de façade, dont la cour voit les portes par l'Oulam.
const sanctuaireClos = unirEmprises(EMPRISES, ["heikhal", "kodesh_hakodashim"]);
sanctuaireClos.max.x -= AMA;
const lishkot = [...EMPRISES].filter(([id]) => id.startsWith("lishkat_")).map(([, boite]) => boite);
// L'Ezrat Nashim est dix amot sous l'Azara (Middot 2:5-6), le Heikhal six au-dessus (Middot 3:6), sous un placage d'un centimètre.
const PLACAGE = 0.01;
// Le Heikhal a vingt amot de large (Middot 4:7) ; son emprise prend aussi les cellules qui le flanquent.
const salleDuHeikhal = EMPRISES.get("heikhal").clone();
salleDuHeikhal.min.z = -10 * AMA;
salleDuHeikhal.max.z = 10 * AMA;
// `lobe` : l'étalement du reflet ; `force` : sa part dans ce que le sol renvoie. L'or poli du Heikhal reflète net ; la pierre des cours, sèche, n'en garde qu'une lueur,
// assez floue pour que ce qui s'y reflète se trace d'une seule matière (`uni`) ; le dallage du Har HaBayit, poli, montre les portiques et les murs qui le bordent.
const REFLET_DE_LA_PIERRE = { lobe: 0.6, force: 0.3, uni: true }, REFLET_DE_LA_PIERRE_POLIE = { lobe: 0.3, force: 0.6, uni: true },
  REFLET_DE_L_OR = { lobe: 0.15, force: 0.6 };
const DALLAGES_REFLETES = { azara: "Sol", ezrat_nashim: "Sol", sol_har_habayit: "Sol", heikhal: "Or_plaque" };
const SOLS_DES_COURS = { azara: 0, ezrat_nashim: -10 * AMA, har_habayit: -16 * AMA };
const dallage = refleterLesDallages(renderer, scene, camera, {
  dallages: [
    { cote: SOLS_DES_COURS.azara, ...REFLET_DE_LA_PIERRE, cour: EMPRISES.get("azara"), salles: [...SALLES_DE_L_AZARA.map((id) => EMPRISES.get(id)), ...lishkot], clos: sanctuaireClos },
    { cote: SOLS_DES_COURS.ezrat_nashim, ...REFLET_DE_LA_PIERRE, cour: EMPRISES.get("ezrat_nashim"), salles: [EMPRISES.get("azara"), ...lishkot], clos: sanctuaireClos },
    { cote: 6 * AMA + PLACAGE, ...REFLET_DE_L_OR, cour: salleDuHeikhal },
    { cote: SOLS_DES_COURS.har_habayit, ...REFLET_DE_LA_PIERRE_POLIE, cour: EMPRISES.get("sol_har_habayit"), salles: [EMPRISES.get("azara"), EMPRISES.get("ezrat_nashim"), ...lishkot], clos: sanctuaireClos },
  ],
  caches: [ciel],
});
const detail = niveauxDeDetail(scene, camera);
const ombresQuiBougent = ombresMobiles({ renderer, scene, soleil, tuilesMobiles: detail.tuilesMobiles, troupePres: (point) => troupes.ombresPres(point) });
// Le film veut chaque image au plein détail, sans qu'un allègement arrivé en cours de prise ne la change.
function maillagesDe(racine) {
  const maillages = [];
  racine.traverse((o) => { if (o.isMesh) maillages.push(o); });
  return maillages;
}

function alleger(racine) {
  if (!CINEMA) detail.confier(maillagesDe(racine));
}

// Une torche tenue bouge par sa matrice : figée à sa première image, sa tuile restait en arrière de la main et de sa flamme.
function accueillirTroupe(troupe) {
  const maillages = maillagesDe(troupe);
  dallage.confierMobiles(maillages);
  ombresQuiBougent.confier(maillages);
  if (!CINEMA) detail.confierMobiles(maillages);
}
function quitterLaTroupe(maillages) {
  dallage.oublier(maillages);
  detail.oublier(maillages);
  ombresQuiBougent.oublier(maillages);
}

// La résolution suit ce que la machine tient. Baisser la définition d'un tiers coûte
// une image plus douce ; la garder coûte le mouvement, qui est ce qu'on est venu voir.
const DPR = Math.min(devicePixelRatio, PROFIL.dprMax);
let echelle = PROFIL.echelleDepart;
const guetteur = PROFIL.repos ? guetterLeRepos(camera) : null;
let toileAuRepos = false;
// Un écran d'un pixel par point gagne encore à une image tracée plus fine que lui.
const DEFINITION_UTILE = Math.max(devicePixelRatio, 1.5);
const definitionsAuRepos = [...new Set(PROFIL.repos?.definitions.map((definition) => Math.min(DEFINITION_UTILE, definition)))];
let definitionAuRepos = definitionsAuRepos[0];
// La toile garde la définition du repos : la retailler à chaque arrêt vidait l'image et la refaisait paraître d'un coup.
const DEFINITION_DE_LA_TOILE = PROFIL.repos?.vivant ? definitionsAuRepos[0] : null;
const taille = new THREE.Vector2();

function taillerLaToile(definition) {
  if (renderer.getPixelRatio() === definition && renderer.getSize(taille).equals(new THREE.Vector2(innerWidth, innerHeight))) return;
  // Taille d'abord : sans largeur CSS, la toile vaut 300 px × DPR et élargit la page sur mobile.
  renderer.setSize(innerWidth, innerHeight);
  renderer.setPixelRatio(definition);
}

function dimensionner() {
  champ.cadrer(innerWidth / innerHeight);
  toileAuRepos = guetteur?.repos ?? false;
  const definition = toileAuRepos ? definitionAuRepos : Math.min(DPR, PROFIL.definitionMax) * echelle;
  taillerLaToile(DEFINITION_DE_LA_TOILE ?? (toileAuRepos ? definition : DPR * Math.min(echelle, 1)));
  HAUTEUR_IMAGE.value = Math.round(innerHeight * definition);
  rendu.redimensionner({ largeur: innerWidth, hauteur: innerHeight, definition, prises: toileAuRepos ? PROFIL.repos.antiCrenelage : PROFIL.antiCrenelage, auRepos: toileAuRepos });
  if (PROFIL.repos?.reflets) dallage.allumer(toileAuRepos);
  dallage.redimensionner(innerWidth * definition, innerHeight * definition);
}
dimensionner();
function redimensionner() {
  guetteur?.reprendre();
  dimensionner();
}
addEventListener("resize", redimensionner);
// Safari peut vider la toile d'un onglet caché : au retour elle se retrace.
if (guetteur) document.addEventListener("visibilitychange", guetteur.reprendre);

// ---------------------------------------------------------------------------
// modèle
// ---------------------------------------------------------------------------
const obstacles = [];


// Les nappes descendent PENDANT le .glb : elles pèsent la moitié de son poids, et les
// attendre ensuite doublerait l'attente d'un visiteur en 4G.
const chargeur = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const chargeurDeFigurants = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).register(imagesDesFigurants);
const [gltf, jeux, occlusions, lumieres] = await Promise.all([
  telecharger("./temple.glb", chargement.telecharger).then((octets) => chargeur.parseAsync(octets, "./")),
  nappes(),
  cartesOcclusion(reperes.occlusion),
  cartesLumiere(reperes.lumiere),
]);
performance.mark("ouverture:fichiers");
await chargement.preparer();
scene.add(gltf.scene);
// Une pièce recoupée à l'ouverture perd l'ordre du build : la carte de ce qui se cache n'y reconnaîtrait plus ses tuiles.
const rangeesAuBuild = new Set(gltf.asset.extras?.range ? maillagesDe(gltf.scene).map(({ geometry }) => geometry) : []);
// Three ne calcule les matrices monde qu'au premier rendu, et un rayon ne les calcule
// pas : sans ça le tout premier `poser` sonde une scène encore à l'origine, ne trouve
// aucun sol, et la visite s'ouvrait un mètre au-dessus du dallage.
gltf.scene.updateMatrixWorld(true);

const murs = [];                        // collision : les étoffes en sont exclues
const marche = marcheur(tete, murs, reperes.vis);
const horloges = [];                    // uniformes de temps à faire avancer
const brut = new URLSearchParams(location.search).has("brut");
const IDS = new Set(CONCEPTS.keys());
const habillees = new Set();
const pierresDesCours = new Set(fiche.concepts
  .filter(({ zone }) => zone === "azara" || zone === "ezrat_nashim")
  .map(({ id }) => id));
const marchesNikanor = EMPRISES.get("quinze_marches");
// L'emprise du demi-disque commence sur son diamètre, au pied du porche.
const origineNikanor = new THREE.Vector3(marchesNikanor.min.x, marchesNikanor.min.y,
  (marchesNikanor.min.z + marchesNikanor.max.z) / 2);
const materiauxHeikhal = [];
// Le mur oriental du Heikhal a six amot, et derrière lui l'Oulam onze sur soixante-dix (Middot 4:6-7). Le Heikhal plafonne à 40 amot, l'Oulam à 85 :
// l'emprise du Heikhal monte au toit, par-dessus la salle d'en haut, et finit à la face de l'Oulam.
const MUR_DU_HEIKHAL = 6 * AMA;
const sousLePlafond = salleDuHeikhal.clone();
sousLePlafond.max.y = (6 + 40) * AMA;
sousLePlafond.max.x -= MUR_DU_HEIKHAL;
const oulam = new THREE.Box3(new THREE.Vector3(salleDuHeikhal.max.x, 6 * AMA, -35 * AMA), new THREE.Vector3(salleDuHeikhal.max.x + 11 * AMA, (6 + 85) * AMA, 35 * AMA));
// L'Oulam d'abord : l'emprise de l'Azara le contient.
const sondes = new Map([["oulam", boiteDeLOulam(oulam)], ...boitesDesSondes(EMPRISES, SOLS_DES_COURS)]);
const materiauxDesCours = new Map([...sondes.keys()].map((cour) => [cour, []]));
const sondeDuHeikhal = boiteDuHeikhal(sousLePlafond, unirEmprises(EMPRISES, ["menora", "shulchan", "mizbeach_hazahav"]), EMPRISES.get("menora"));
// L'or garde le poli de la feuille battue, dans la salle comme aux cours. Pas un dallage, qui poli se lit mouillé.
// L'or massif (0,3 dans Blender) y tombe à 0,25 ; les plaques des parois (0,4) gardent leur écart, et la Menora s'en détache.
const POLI_DE_L_OR = 0.25 / 0.3;
const estDeLOr = (materiau) => /^Or(_|$)/.test(materiau.name);

function conceptDe(objet) {
  for (let n = objet; n; n = n.parent) {
    const nom = n.name.replace(/_\d+$/, "");
    if (IDS.has(nom)) return nom;
  }
  return undefined;
}

// Le groupe que l'export a cuit (ses extras) : un concept, ou `_non_classe`, dont les podiums plafonnent les salles sous l'Ezrat Israël.
function groupeCuitDe(objet) {
  for (let n = objet; n; n = n.parent) if (n.userData.concept) return n.userData.concept;
  return undefined;
}

const maillages = [];
gltf.scene.traverse((o) => {
  if (!o.isMesh) return;
  o.userData.groupeCuit = groupeCuitDe(o);
  o.userData.concept = conceptDe(o);
  maillages.push(o);
});
const portesSurLOulam = new Set(brut ? [] : separerLesPortes(maillages.filter((o) => o.userData.concept === "portes_heikhal"), sousLePlafond.max.x));
const sousSonde = new Set(brut ? [] : separerDuHeikhal(
  maillages.filter((o) => DANS_HEIKHAL.has(o.userData.concept)), EMPRISES.get("heikhal")));
// Une carte lue en `uv` ici et en `uv1` là compilait deux fois la même matière : toutes se lisent en `uv1`, au besoin le même tampon sous deux noms.
function lireLaCarteEnUv1(geometrie, { texture, direction, canal }) {
  if (canal === 0) geometrie.setAttribute("uv1", geometrie.attributes.uv);
  for (const carte of [texture, direction]) if (carte) carte.channel = 1;
}

gltf.scene.traverse((o) => {
  if (!o.isMesh) return;
  // Le .glb dit déjà ses bornes : les relire sur cinq millions de sommets prenait des secondes à un iPhone sans JIT.
  if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
  if (!o.geometry.boundingSphere) o.geometry.computeBoundingSphere();
  // Tout volume du blockout est une boîte fermée aux normales sortantes : ses faces
  // arrière ne sont jamais celles qu'on voit. Les afficher doublait le travail de
  // fragment, et faisait battre la face arrière du placage d'or contre la face avant
  // de la pierre qu'il couvre, qui sont exactement coplanaires. Seules les étoffes,
  // qu'on traverse, se regardent des deux côtés.
  o.material.side = ETOFFES.has(o.material.name) ? THREE.DoubleSide : THREE.FrontSide;
  // Le feu brûle au-dessus de l'autel : c'est son dessus qui porte l'ombre, ses flancs vus de dos laissaient un filet de lumière à leur pied.
  if (o.material.name.startsWith("Chaux")) o.material.shadowSide = THREE.DoubleSide;
  o.castShadow = true;
  o.receiveShadow = true;
  porterAuLoin(o);
  if (!brut) calerLesAssises(o);
  deplierLesFibres(o);
  orienterLeTissage(o);
  if (!brut) {
    const groupe = o.userData.groupeCuit;
    const pierreDeCour = !PROFIL.habillageEssentiel && pierresDesCours.has(groupe) && ["Pierre_claire", "Sol", "Pierre_colonne", "Sol_pose", "Pierre_posee"].includes(o.material.name);
    const occlusion = occlusions.get(groupe);
    const lumiere = lumieres.get(o.userData.groupeCuit);
    // Une matière est partagée entre concepts ; ses cartes cuites et son reflet ne le sont pas.
    const refletDuDallage = PROFIL.reflets && (DALLAGES_REFLETES[groupe] === o.material.name || o.material.name === "Sol_pose");
    const dansLeHeikhal = PROFIL.sondes && sousSonde.has(o);
    const cour = !PROFIL.sondes ? null : portesSurLOulam.has(o) ? "oulam" : !sousSonde.has(o) && refleteSaCour(o.material) ? courDe(o, sondes) : null;
    if (occlusion || lumiere || dansLeHeikhal || refletDuDallage || cour || pierreDeCour) o.material = o.material.clone();
    if (pierreDeCour) o.material.userData.pierreDeCour = true;
    // De nuit, le miroir du sol et les ombres occupent déjà les 16 unités de texture WebGL.
    if (pierreDeCour && !refletDuDallage && lumiere?.direction) o.material.userData.directionCuite = lumiere.direction;
    if (groupe === "quinze_marches" && pierreDeCour) o.material.userData.origineNikanor = origineNikanor;
    if (refletDuDallage) o.material.userData.refletDuDallage = true;
    if (occlusion) o.material.aoMap = occlusion;
    if (lumiere) {
      Object.assign(o.material, { lightMap: lumiere.texture, lightMapIntensity: lumiere.echelle });
      if (lumiere.racine) o.material.defines = { ...o.material.defines, CARTE_EN_RACINE: "" };
      lireLaCarteEnUv1(o.geometry, lumiere);
    }
    // Le sanctuaire garde sa lumière cuite entière la nuit : le retour du feu, rapporté à celle des cours, l'y brûlerait.
    o.material.userData.recoitLeFeu = !lumiere || !sousSonde.has(o);
    if (dansLeHeikhal) {
      materiauxHeikhal.push(o.material);
      o.material.userData.sonde = sondeDuHeikhal;
    }
    if (cour) {
      materiauxDesCours.get(cour).push(o.material);
      o.material.userData.sonde = sondes.get(cour);
    }
    if ((dansLeHeikhal || cour) && !refletDuDallage && estDeLOr(o.material)) o.material.roughness *= POLI_DE_L_OR;
  }
  if (!brut && !habillees.has(o.material.uuid)) {
    habillees.add(o.material.uuid);
    habiller(o.material, horloges, jeux);
  }
  obstacles.push(o);
  if (!TRAVERSABLES.has(o.userData.concept)) murs.push(o);
});
// Après les matières : le verre des projecteurs, qu'elle allume, est celui que la visite a cloné.
const eclairage = eclairerLeTemple({ scene, renderer, rendu, detail, astres: { soleil, appoint, cielAmbiant }, ciel, brume, temple: gltf.scene, sousSonde,
  emprises: EMPRISES, reperes });
const oeilAdapte = adaptation(obstacles);

// Le premier rendu envoyait toutes les cartes au GPU d'un seul bloc, page figée : elles partent avant lui, par tranches.
async function envoyerLesTextures() {
  const portees = [...obstacles.map((o) => o.material), ...jeux.values()].flatMap(Object.values);
  const textures = new Set(portees.filter((valeur) => valeur?.isTexture));
  await parTranches(textures, chargement.enJaugeant("textures", textures.size, (texture) => renderer.initTexture(texture)));
}

// Dès ses arbres construits, pendant que les nuanceurs se compilent : confié après la première image, le décor se traçait entier vingt secondes, à une image toutes les deux secondes sur un vieil iPad.
const allegerLeTemple = () => alleger(gltf.scene);
dallage.confier(maillagesDe(gltf.scene));

// Avant la compilation : la sonde du Heikhal montre ces fenêtres, et compilait leur nuanceur en pleine prise.
const fenetresDuJour = fenetresDuHeikhal(reperes.fenetres);
scene.add(fenetresDuJour);

const vues = vuesDuTemple({ camera, champ, marche, emprises: EMPRISES, reperes, obstacles, tenirLeVol: marche.tenirLeVol });
const depart = reperes.vues.find((v) => v.id === "depart") || reperes.entrees[0];
performance.mark("ouverture:matieres");
const sansOrdre = obstacles.filter(({ geometry }) => !rangeesAuBuild.has(geometry));
const trianglesTries = parTranches(sansOrdre, chargement.enJaugeant("arbres", sansOrdre.length, trierLesTriangles)).then(() => chargement.avancer("arbres"));
let enCoulisse = null;
if (PROFIL.coulisses && !brut) {
  await trianglesTries;
  vues.prendreVue(depart);
  enCoulisse = coulisses({ renderer, rendu, camera, tete, obstacles, jeux });
}
// Les nuanceurs se compilent hors du fil de la page pendant que les arbres s'y construisent.
await Promise.all([
  chargement.compiler((suivre) => rendu.compiler(scene, suivre)),
  enCoulisse?.lierLesDoublures(),
  trianglesTries.then(allegerLeTemple).then(envoyerLesTextures),
]);
// Après les nuanceurs et les arbres : ce qu'une fête montre doit être compilé et arpentable le jour où il paraît.
const fetes = fetesDuTemple({ maillages, concepts: CONCEPTS, foyers: reperes.foyers ?? [], rendu, obstacles, murs });
fetes.celebrer();
const refleterLeHeikhal = () => sonderHeikhal(renderer, scene, {
  boite: sondeDuHeikhal,
  materiaux: materiauxHeikhal,
  lumieres: [soleil, appoint, lampe, cielAmbiant],
  fenetres: fenetresDuJour,
  jour: eclairage.lumieres.cuite,
});
function* refleterLesCours() {
  for (const [cour, materiaux] of materiauxDesCours) yield* sonderLaCour(renderer, scene, { cour, boite: sondes.get(cour), materiaux });
}
function* refleterLesSondes() {
  if (brut) return;
  yield* refleterLeHeikhal();
  yield* refleterLesCours();
}
let releve = null;
const releverLesSondes = () => {
  releve?.return();
  releve = refleterLesSondes();
};
const avancerLeReleve = () => {
  if (releve?.next().done) releve = null;
};
// Les ombres d'abord : vides à l'ouverture et après une perte de contexte, elles mettaient les cours à l'ombre, et leur or restait terne.
function refleterDUnCoup() {
  eclairage.suivreSoleil(camera.position);
  releverLesSondes();
  while (releve) avancerLeReleve();
}
await rendu.amorcer(scene, { suivre: (part) => chargement.avancer("amorce", part) });
if (enCoulisse) {
  await enCoulisse.mettreLesDoublures();
  chargement.avancer("reflet");
} else if (!brut) {
  await chargement.glisserPendantLeGel("reflet");
  refleterDUnCoup();
  await rendu.compiler();                 // le reflet de la salle change les nuanceurs de son or
  chargement.avancer("reflet");
}

// Les figurants descendent après le Temple : la visite s'ouvre sans les attendre, et on les traverse.
const troupes = troupesDeFigurants({ scene, camera, renderer, chargeur: chargeurDeFigurants, rendu, accueillir: accueillirTroupe, quitter: quitterLaTroupe, obstacles,
  distributions: figurants, conceptDe });
const journee = journeeDuTemple({ ...horaire, services: avecLeurAvoda(avecLeurStation(horaire.services, PARCOURS.find(({ id }) => id === "tamid").stations), AVODOT) });
if (!CINEMA) troupes.appeler(journee.serviceA(heureDu(eclairage.moment))?.figurants ?? []);
troupes.charger(TROUPE_LIBRE);

// Ses habits ne sortent pas du Mikdash, et l'on n'entre dans le Heikhal que pour servir (Yoma 69a ; Rambam, Biat Mikdash 2:2-4) :
// passé l'Oulam, dont l'emprise tient tout le bâtiment, le visiteur continue par ses propres yeux.
const SANS_COMPAGNON = EMPRISES.get("oulam");
async function preparerUnMarcheur(figure) {
  await plafonnerLesFigurants(figure);
  const maillages = maillagesDe(figure);
  dallage.confierMobiles(maillages);
  ombresQuiBougent.confier(maillages);
  await rendu.preparer(figure);
}
const compagnon = CINEMA ? null : compagnonDeMarche({
  camera, tete, marche, murs, scene,
  descendre: () => chargeurDeFigurants.loadAsync("./marcheur.glb"),
  preparer: preparerUnMarcheur,
  // À une station, il se tiendrait devant ce qu'elle montre.
  accompagne: () => film === null && !(guides.ouvert() && guides.trajet() === null) && !SANS_COMPAGNON.containsPoint(tete.position) && EMPRISES.get("mur_har_habayit").containsPoint(tete.position),
});

// Jérusalem autour du Temple descend en dernier : on s'y pose aussi, et on s'y cogne.
let ville = null, passants = null, accueillirLaVille = null;
async function poserLaVille(batie) {
  await rendu.preparer(batie.groupe);
  obstacles.push(...batie.solides);
  murs.push(...batie.solides);
  mesurerLesLots(batie.solides);
  scene.add(batie.groupe);
  ville = batie;
  accueillirLaVille?.(batie.groupe);
  if (PROFIL.ville.passants) passants = passantsDeLaVille({ ...batie, corps: PROFIL.ville.passants, preparer: preparerUnMarcheur, descendre: () => chargeurDeFigurants.loadAsync("./passants.glb") });
}
const faireVenirLaVille = () => batirLaVille({ ...PROFIL.ville, jeux, renderer, scene }).then(poserLaVille);
if (PROFIL.ville && !PROFIL.ville.attend) faireVenirLaVille();

// ---------------------------------------------------------------------------
// interrogation
// ---------------------------------------------------------------------------
const survol = $("#survol");
const { montrer, fermer, rafraichir, ouverte: ficheOuverte } = panneau(CONCEPTS);
const designe = designation({ camera, obstacles, concepts: CONCEPTS });
let survole = null;
const annonces = matchMedia("(hover: none) and (pointer: coarse)").matches
  ? annonce({ objetsRegardes: designe.objetsRegardes, placeALEcran: designe.placeALEcran,
              nomDe: (id) => CONCEPTS.get(id).nom })
  : null;

function interroger(clientX, clientY) {
  const id = designe.conceptTouche(clientX, clientY);
  if (!id) {
    fermer();
    return;
  }
  montrer(id);
  annonces?.tenirPourConnu(id);
  noterInterrogation();
}

// ---------------------------------------------------------------------------
// commandes
// ---------------------------------------------------------------------------
function noterChangementDeMode() {
  if (marche.vol) noterEnvol(); else noterAtterrissage();
}

const { lancerInitiation, initiationSuivie, initiationEnCours, noterRegard, noterDeplacement, noterInterrogation,
        noterEnvol, noterAtterrissage, noterAltitude } = initiation({
  elementAMontrer: designe.elementAMontrer, estEnVol: () => marche.vol,
  suivreVisiteGuidee: () => suivreParcours(PARCOURS_DE_DECOUVERTE),
});

const manette = commandes(renderer.domElement, {
  regarder(dLacet, dTangage) {
    marche.tourner(dLacet, dTangage);
    noterRegard(Math.abs(dLacet) + Math.abs(dTangage));
  },
  interroger,
});

// ---------------------------------------------------------------------------
// barre
// ---------------------------------------------------------------------------
const voile = $("#voile");
// Une téléportation qui coupe net laisse le visiteur sans savoir d'où il vient. Le
// délai est celui de la transition du voile, à l'aller seulement : on repart de noir.
// Deux fondus qui se chevauchent — une station et le moment de son parcours — ne lèvent le voile qu'au dernier.
let fondus = 0;
const FONDU_MS = 170;
async function fondu(action) {
  fondus++;
  voile.classList.add("noir");
  try {
    await new Promise((noir) => setTimeout(noir, FONDU_MS));
    await action();
    await enCoulisse?.faireEntrerCeQuiSeVoit();
  } finally {
    if (--fondus === 0) voile.classList.remove("noir");
  }
}

let dernierMouvement = 0;

// Les sondes se prennent sur les doublures, sans quoi l'or du Heikhal restait un aplat jusqu'à la dernière matière ; puis une fois encore, quand toutes y sont.
async function faireEntrerLesCoulisses() {
  releverLesSondes();
  while (enCoulisse.reste > 0) await enCoulisse.faireEntrerLesSuivantes();
  await dallage.preparer(rendu);
  await eclairage.rejoindre(eclairage.moment);
  releverLesSondes();
}

// Le curseur glisse plus vite que ne se refont les ombres et le reflet du ciel : la lumière suit le doigt, et de ce qu'il demande entre-temps,
// elles ne refont que la dernière heure. Les sondes, une passe de scène par face, se relèvent quand on le lâche.
let heureDemandee = null;
let reglage = null;
function demanderLHeure(heure) {
  noterUnGeste();
  eclairage.approcher(heure);
  heureDemandee = heure;
  reglage ??= suivreLeCurseur().finally(() => { reglage = null; });
  return reglage;
}
async function suivreLeCurseur() {
  while (heureDemandee !== null) {
    const heure = heureDemandee;
    heureDemandee = null;
    await eclairage.rejoindre(heure);
  }
}
let ouverte = false, decorComplet = false;
const curseurDuTemps = curseurDeLHeure({
  glisser: (heure) => {
    cours.mettreA(heure);
    return demanderLHeure(heure);
  },
  lacher: async (heure) => {
    cours.mettreA(heure);
    await demanderLHeure(heure);
    releverLesSondes();
  },
  laisserPasser: PROFIL.journee && ((voulu) => cours.laisserPasser(voulu)),
  journee,
});

// Un parcours, un voile ou un doigt sur le curseur tiennent l'heure.
let heureFigee = false;
const heureRetenue = () => !PROFIL.journee || !ouverte || heureFigee || guides.ouvert() || fondus > 0 || curseurDuTemps.tenu || reglage !== null;

// Entre deux tracés de l'ombre, le soleil n'avance que d'une fraction de degré ; ce que les salles reflètent, lui, suit de loin.
const HEURES_ENTRE_DEUX_SONDES = 0.5;
let depuisLOmbre = 0, heureSondee = heureDu(eclairage.moment);
function laisserPasserLHeure(heure) {
  eclairage.teinter(heure);
  curseurDuTemps.montrer(heure);
  const { pose, marche: enMarchant } = PROFIL.journee.ombres;
  if (depuisLOmbre < (enMarche() ? enMarchant : pose)) return;
  depuisLOmbre = 0;
  const rejointe = eclairage.rejoindre(heure);
  if (!decorComplet || enMarche() || Math.abs(heure - heureSondee) < HEURES_ENTRE_DEUX_SONDES) return;
  heureSondee = heure;
  rejointe.then(releverLesSondes);
}

const cours = coursDuJour({
  journee, depart: heureDu(eclairage.moment), retenue: heureRetenue, passerA: laisserPasserLHeure,
  changerDeService: (service) => {
    if (!guides.ouvert()) servir(service);
  },
  sauter: () => {
    voix.couper();
    gestes.sauter();
  },
});
function poserDevant(pieds, cible) {
  marche.tenirLeVol(false);
  marche.poser(pieds);
  marche.orienterVers(cible);
}
const seTenir = (pieds, cible) => fondu(() => poserDevant(pieds, cible));
// D'où un service se regarde : les pieds, puis ce qu'on vise.
const placeDuService = ({ point: [x, z], sol, cible }) => [[x * AMA, sol * AMA, z * AMA], cibleEnM(AMA, cible)];
const aupres = aupresDeCeluiQuiSert({ seTenir, place: () => tete.position, suivreDuRegard: marche.suivreDuRegard, solEn: marche.solEn, murs, oeil: OEIL });
const voix = voixDuJour({ enregistrements: VOIX, fiches: AVODOT });
const SUR_PLACE = 8;               // m
const serviceMontre = serviceDuMoment({
  voix,
  rejoindre: async (service) => {
    curseurDuTemps.fermer();
    if (!await aupres.rejoindre()) await seTenir(...placeDuService(service));
  },
  estSurPlace: (service) => aupres.estAMoinsDe(SUR_PLACE) ?? new THREE.Vector3(...placeDuService(service)[0]).distanceTo(tete.position) < SUR_PLACE,
});
const son = boutonDuSon({ voix, quandAllume: serviceMontre.rouvrir });
// Une avoda jouée de bout en bout n'a plus besoin de celui qui en tenait la pose.
function servir(service) {
  troupes.appeler((avodot && service?.avoda ? service.autour : service?.figurants) ?? []);
  troupes.deplacer(service?.ailleurs);
  serviceMontre.montrer(service);
  if (service) proposerLeRecit();
}
function proposerLeRecit() {
  if (initiationSuivie() && !initiationEnCours()) son.inviter();
}
const gestes = gestesDuJour({
  fiches: AVODOT,
  changerDeGeste: (geste) => {
    serviceMontre.montrerLeGeste(geste);
    proposerLeRecit();
  },
});
curseurDuTemps.montrer(cours.heure);
curseurDuTemps.montrerLeCours(cours.passe);

const cohanim = !CINEMA && PROFIL.journee?.marcheurs ? cohanimEnMarche({
  scene, marches: MARCHES, ama: AMA, solEn: marche.solEn, oeil: () => tete.position, corps: PROFIL.journee.marcheurs, preparer: preparerUnMarcheur,
  descendre: () => chargeurDeFigurants.loadAsync("./marcheur.glb"),
}) : null;
const avodot = !CINEMA && PROFIL.journee?.marcheurs ? avodotDuJour({
  scene, fiches: AVODOT, decor: maillagesDe(gltf.scene), preparer: preparerUnMarcheur, oublier: quitterLaTroupe,
  descendre: (nom) => chargeurDeFigurants.loadAsync(`./avodot/${nom}.glb`),
  changerDeVue: aupres.suivre,
  regarder: aupres.regarder,
  oeil: () => tete.position,
}) : null;
const suivreLesNerot = CINEMA ? null : nerotDuJour({ journee, fiches: AVODOT, allumer: eclairage.allumerLesNerot });

// Celle de l'ouverture tient la scène tant que celle du jour descend.
async function faireVenirLaTroupeDuJour() {
  const voulue = PROFIL.journee?.troupe ?? TROUPE_LIBRE;
  troupes.demander(voulue);
  await troupes.charger(voulue);
  if (guides.ouvert() || troupes.presente === voulue) return;
  await troupes.prendreLaSuite(voulue);
  troupes.deplacer(cours.service?.ailleurs);
}

// Un figurant ne se montre qu'à l'heure de son service : qui le cherche y est mené.
const serviceDe = (id) => [cours.service, ...journee.services].find((service) => service && joue(service, id));
function passerAuService(service) {
  if (service === cours.service) return;
  cours.mettreA(service.debut);
  eclairage.passerAu(service.debut);
  curseurDuTemps.montrer(service.debut);
  troupes.montrer();
}
function allerAuService(service) {
  const enCours = service === cours.service;
  passerAuService(service);
  poserDevant(...placeDuService(service));
  if (enCours) return aupres.rejoindre();
  aupres.attendre();
}
// Où l'avoda se joue de bout en bout, la pose que l'élément désigne n'est pas là : on se tient devant ceux qui servent.
function allerVoir(id) {
  const service = serviceDe(id);
  if (avodot && service?.avoda && !service.autour?.includes(id)) return allerAuService(service);
  if (service) passerAuService(service);
  const seVoitTousLesJours = !CONCEPTS.get(id)?.fete;
  if (seVoitTousLesJours && vues.allerElement(id)) return;
  const trouvee = stationQuiMontre(id);
  if (trouvee) suivreParcours(trouvee.parcours, trouvee.rang);
}

async function passerAuMoment(voulu) {
  if (voulu === eclairage.moment) return;
  await fondu(() => {
    eclairage.passerAu(voulu);
    refleterDUnCoup();
  });
  curseurDuTemps.montrer(heureDu(voulu));
}

const position = $("#position");

const choixParcours = $("#parcours-choix");
function remplirParcours() {
  choixParcours.replaceChildren(choixParcours.options[0]);
  for (const p of PARCOURS) choixParcours.append(new Option(p.titre[langue()] ?? p.titre.fr, p.id));
}

const elements = recherche({
  concepts: CONCEPTS,
  choisir: (id) => {
    montrer(id);
    fondu(() => allerVoir(id));
  },
});

// ---------------------------------------------------------------------------
// lieux et plan
// ---------------------------------------------------------------------------
const volume = (b) => {
  const t = b.getSize(new THREE.Vector3());
  return t.x * t.y * t.z;
};
// Du plus petit au plus grand : le premier qui contient le visiteur est celui où il se tient.
const LIEUX = fiche.concepts.filter((c) => c.lieu && EMPRISES.has(c.id)).map((c) => c.id)
  .sort((a, b) => volume(EMPRISES.get(a)) - volume(EMPRISES.get(b)));
const lieuEn = (point) => LIEUX.find((id) => EMPRISES.get(id).containsPoint(point)) ?? null;

// Partir du plan quitte la visite guidée : on ne la suit plus d'où elle nous a laissés.
function partir(action) {
  if (guides.ouvert()) guides.fermer();
  return fondu(action);
}

const planMiddot = plan({
  dessin: DESSIN_DU_PLAN, ville: PLAN_DE_LA_VILLE, emprises: EMPRISES, lieux: LIEUX, concepts: CONCEPTS, ama: AMA,
  entrees: reperes.entrees.map((e) => ({ ...e, position: vues.piedsDe(e) })),
  piedsAuPoint: vues.piedsAuPoint, piedsDeLElement: vues.piedsDeLElement, capDuTrajet: vues.capDuTrajet,
  allerAuPoint: (pieds) => partir(() => vues.allerAuPoint(pieds)),
  allerVers: (id) => partir(() => vues.allerVers(id)),
  allerElement: (id) => partir(() => vues.allerElement(id)),
});

async function accorderLangue(code) {
  const traduits = await conceptsEn(code, fiche, contenus);
  if (code !== langue()) return;                // un choix plus récent est passé pendant le chargement
  for (const [id, concept] of traduits) CONCEPTS.set(id, concept);
  elements.rafraichir();
  remplirParcours();
  rafraichir();
  planMiddot.rafraichir();
}
suivreLangue(accorderLangue);
// Le choix du premier passage tombe le plus souvent pendant le chargement du modèle.
await accorderLangue(langue());

// ---------------------------------------------------------------------------
// boucle
// ---------------------------------------------------------------------------
vues.prendreVue(depart);

const horloge = new THREE.Clock();
let image = 0;
let dessins = 0;

function dessiner(dt) {
  dessins++;
  for (const u of horloges) u.value += dt;
  eclairage.vaciller(dt);
  troupes.animer(dt);
  eclairage.suivreSoleil(camera.position);
  ombresQuiBougent.demander(camera.position);
  ciel.position.copy(camera.position);
  detail.choisir(HAUTEUR_IMAGE.value);
  ville?.suivre(camera.position, soleil);
  dallage.rendre();
  rendu.rendre(dt);
}

const aide = $("#aide");
let entame = false;
// Mesuré autour de la marche seule : un saut du menu n'est pas un pas.
const avantLePas = new THREE.Vector3();
// À mi-corps : un lieu se juge sur celui qui s'y tient, pas sur la dalle qu'il foule.
const corps = new THREE.Vector3(), direction = new THREE.Vector3();

// Seule la définition cède : le miroir du dallage n'est pas un palier, lâché il manquait à l'œil sans que l'image y gagne assez.
const regulateur = regulerEchelle({ paliers: PROFIL.echelles, depart: PROFIL.echelleDepart, aise: ECHELLE_A_L_AISE, cadence: CADENCE }, { quandABout: () => { seReplierSurLaLenteur(); signalerSaccade(); }, quandALAise: seRelever });
function ajusterEchelle(dt) {
  const voulue = regulateur.suivre(dt, performance.now() / 1000);
  if (voulue === null) return;
  echelle = voulue;
  dimensionner();
}

// Trop fine, la première définition du repos se voit en une demi-seconde : elle ne retient pas longtemps le doigt qui repart.
const IMAGES_DU_PREMIER_REPOS = 30;
const regulateurAuRepos = PROFIL.repos?.vivant
  ? regulerEchelle({ paliers: definitionsAuRepos, depart: definitionAuRepos, cadence: CADENCE, imagesDuDepart: IMAGES_DU_PREMIER_REPOS }, { quandABout() {}, quandALAise() {} })
  : null;
function ajusterLeRepos(dt) {
  const voulue = regulateurAuRepos.suivre(dt, performance.now() / 1000);
  if (voulue === null) return;
  definitionAuRepos = voulue;
  rendu.quitterLImage();
  dimensionner();
}

// L'emprise du Heikhal prend aussi les cellules qui le flanquent : l'œil s'y croyait devant la Menora, et n'y voyait rien.
function lieuOccupe() {
  const lieu = lieuEn(corps.set(tete.position.x, marche.piedsY + 1, tete.position.z));
  if (lieu === "heikhal" && !salleDuHeikhal.containsPoint(corps)) return "taim";
  // Sous le dallage de l'Azara, hors des chambres qui ont leur emprise, il n'y a que la fosse des Shitin.
  return lieu === "azara" && corps.y < 0 ? "shit" : lieu;
}
let lieuPresent = null;
// Le lieu se relève toutes les quatre images ; la lampe et l'air le rejoignent au temps écoulé, pas à l'image.
const IMAGES_ENTRE_RELEVES = 4;
const REPONSE_LIEU = 0.23;
let depuisLeReleve = 0;
// La lampe garde l'éclat qu'on lui voyait avant que l'œil ne s'adapte.
function accorderLampe(lieu, part) {
  lampe.intensity += ((LAMPE_PAR_LIEU[lieu] ?? 0) / oeilAdapte.facteur - lampe.intensity) * part;
  // Nulle, chaque pixel la saute ; elle n'y arrivait jamais tout à fait.
  if (lampe.intensity < LAMPE_ETEINTE) lampe.intensity = 0;
}
// Le Heikhal et le Kodesh HaKodashim s'éclairent à leurs lampes, réglées sans adaptation, chacun derrière son seuil.
// À l'approche du seuil l'œil cesse déjà de s'ouvrir : il s'ouvrait dans le passage de l'Oulam puis se refermait dans le Heikhal.
const SANS_ADAPTATION = new Map([["heikhal", "portes_heikhal"], ["kodesh_hakodashim", "parokhet"]]);
const APPROCHE_DU_SEUIL = 4;
const distanceAuSol = (boite, p) => Math.hypot(Math.max(boite.min.x - p.x, 0, p.x - boite.max.x), Math.max(boite.min.z - p.z, 0, p.z - boite.max.z));
const SEUILS = [...SANS_ADAPTATION.values()].map((seuil) => EMPRISES.get(seuil));
function retenueDevantLeSeuil(oeil) {
  let proche = Infinity;
  for (const seuil of SEUILS) proche = Math.min(proche, distanceAuSol(seuil, oeil));
  return 1 - THREE.MathUtils.smoothstep(proche, 0, APPROCHE_DU_SEUIL);
}
function accorderLOeil(dt) {
  oeilAdapte.mesurer(tete.position);
  const facteur = SANS_ADAPTATION.has(lieuPresent) ? oeilAdapte.relacher(dt)
    : oeilAdapte.accorder(dt, rendu.mesure, retenueDevantLeSeuil(tete.position));
  renderer.toneMappingExposure = EXPOSITION.value = EXPOSITION_DEHORS * facteur;
  BLANC.value.copy(oeilAdapte.blanc);
}
// L'air ne rend que le ciel : sous un toit il n'a rien à rendre, et son voile couvrait le cèdre des lishkot.
// Les faisceaux des fenêtres, flous à la taille de la carte d'ombre, voilaient d'une fumée les salles qui vivent à leurs lampes.
let faisceaux = 1, cielOuvert = 1, devantLArche = 0;
function accorderAir(part) {
  brume.density += (AIR_DEHORS * (1 - oeilAdapte.fermeture) - brume.density) * part;
  faisceaux += ((SANS_ADAPTATION.has(lieuPresent) ? 0 : 1) - faisceaux) * part;
  cielOuvert += (1 - oeilAdapte.fermeture - cielOuvert) * part;
  rendu.ouvrirLAir(faisceaux);
  devantLArche += ((lieuPresent === "kodesh_hakodashim" ? 1 : 0) - devantLArche) * part;
  rendu.lueurs.regler({ dedans: 1 - faisceaux, arche: devantLArche, cielOuvert });
}

function releverLeLieu() {
  const part = 1 - Math.exp(-depuisLeReleve / REPONSE_LIEU);
  depuisLeReleve = 0;
  lieuPresent = lieuOccupe();
  accorderLampe(lieuPresent, part);
  accorderAir(part);
}

// Le cinéma comme le parcours prennent la caméra le temps d'un trajet : la boucle la leur prête.
let film = null;

function preterLaCamera(trajet) {
  film = trajet;
  if (trajet) return;
  marche.suivreLaCamera();
  marche.accorderRegard();
}

const guides = parcours({
  parcours: PARCOURS, camera: tete, sol: marche.solEn, oeil: OEIL, ama: AMA,
  marcher: preterLaCamera,
  // Qui n'a pas quitté le cadre de toute la marche change à l'arrivée.
  arriver: () => {
    preterLaCamera(null);
    troupes.montrer();
  },
  poserA: seTenir,
  changerDeMoment: passerAuMoment,
  // Un parcours sans troupe garde celle qui est là : ses stations n'en montrent personne.
  changerDeTroupe: (voulue = troupes.presente) => {
    troupes.demander(voulue);
    if (troupes.presente !== voulue) fondu(() => troupes.presenter(voulue));
    troupes.deplacer();
    serviceMontre.taire();
  },
  changerDeFete: (fete) => fondu(() => fetes.celebrer(fete)),
  appelerFigurants: (noms) => fondu(() => {
    troupes.appeler(noms);
    troupes.montrer();
  }),
  relayerFigurants: troupes.appeler,
  sortir: () => fondu(async () => {
    fetes.celebrer();
    servir(cours.service);
    if (troupes.presente !== (PROFIL.journee?.troupe ?? TROUPE_LIBRE)) await troupes.presenter(TROUPE_LIBRE);
    troupes.montrer();
    await passerAuMoment(cours.heure);
    faireVenirLaTroupeDuJour();
  }),
  ouvrirFiche: montrer,
  fermerFiche: fermer,
});
// Du dehors vers le dedans, sans figurants à charger : le parcours que les premiers pas proposent.
const PARCOURS_DE_DECOUVERTE = "esser_kedushot";
// La carte du parcours prend la place du rappel des commandes, comme l'initiation.
function suivreParcours(id, rang) {
  aide.classList.add("parti");
  guides.ouvrir(id, rang);
}
choixParcours.onchange = () => {
  const id = choixParcours.value;
  choixParcours.value = "";
  choixParcours.blur();
  if (id) suivreParcours(id);
};

// Un figurant n'est dans la scène qu'avec sa troupe, à l'heure de son service : on le montre à la station qui l'appelle.
function stationQuiMontre(id) {
  const stations = PARCOURS.flatMap((p) => p.stations.map((station, rang) => ({ parcours: p.id, rang, station })));
  return stations.find(({ station }) => station.concept === id || station.montre?.includes(id))
    ?? stations.find(({ station }) => station.figurants?.some((nom) => nom.replace(/_\d+$/, "") === id));
}

function montrerDemande(id) {
  if (REPERES_DU_TEMPLE.has(id) && !CONCEPTS.get(id)?.fete) return vues.allerVers(id);
  const trouvee = stationQuiMontre(id);
  if (!trouvee) return allerVoir(id);
  suivreParcours(trouvee.parcours, trouvee.rang);
}
// Changer de qualité recharge la visite : le visiteur y retrouve sa place et son heure.
const REPRISE = "visite-reprise";
const reprise = JSON.parse(lireConfie(REPRISE) ?? "null");
const adresse = new URLSearchParams(location.search), demande = adresse.get("vue");
const serviceDemande = journee.services.find(({ id }) => id === adresse.get("service"));
// Un parcours fait venir sa propre troupe ; un lieu se montre sans personne.
const estVenuVoirQuiSert = () => !reprise && !guides.ouvert() && Boolean(serviceDemande || (demande && !REPERES_DU_TEMPLE.has(demande)));
if (reprise) {
  oublierConfie(REPRISE);
  poserLOeil(new THREE.Vector3().fromArray(reprise.position), new THREE.Vector3().fromArray(reprise.regard));
} else if (serviceDemande) allerAuService(serviceDemande);
else if (demande) montrerDemande(demande);
if (reprise || serviceDemande || demande) await enCoulisse?.faireEntrerCeQuiSeVoit();

// Le survol n'a pas besoin de 60 Hz.
function afficherSurvol() {
  const p = manette.pointeur;
  survole = p.survole && !manette.tourne ? designe.conceptSous(p.x, p.y) : null;
  const c = survole && CONCEPTS.get(survole);
  survol.classList.toggle("vu", !!c);
  if (!c) return;
  survol.textContent = c.nom;
  survol.style.left = `${p.clientX}px`;
  survol.style.top = `${p.clientY + 20}px`;
}

const enMarche = () => marche.elan > 0.01;

function guetterLeRegard() {
  if (!annonces) return;
  if (ficheOuverte() || initiationEnCours() || guides.ouvert()) annonces.taire();
  else if (enMarche()) annonces.patienter();
  else annonces.guetter();
}

function afficherPosition() {
  position.textContent = brut
    ? `${(tete.position.x / AMA).toFixed(0)} · ` +
      `${(-tete.position.z / AMA).toFixed(0)} · ${(marche.piedsY / AMA).toFixed(0)} ${texte("amot")}`
    : (lieuPresent ? CONCEPTS.get(lieuPresent).nom : planMiddot.rueEn(tete.position.x, tete.position.z) ?? texte("plan_court"));
  planMiddot.suivre(tete.position, tete.getWorldDirection(direction), lieuPresent);
}

function suivreLeFilm(dt) {
  film.avancer(dt);
  marche.suivreLaCamera();
}

function conduire(dt) {
  marche.lisserRegard(dt);
  avantLePas.copy(tete.position);
  const enVol = marche.vol;
  marche.avancer(dt, manette);
  champ.suivre(dt, marche.partDeCourse);
  if (marche.vol !== enVol) noterChangementDeMode();
  noterDeplacement(tete.position.distanceTo(avantLePas));
  if (marche.vol) noterAltitude(tete.position.y - avantLePas.y);
  if (enMarche() || commande()) dernierMouvement = performance.now();
  if (entame || !enMarche()) return;
  entame = true;                                  // le rappel a servi, il s'efface
  aide.classList.add("parti");
}

await detail.acheve((part) => chargement.avancer("detail", part));
await rendu.amorcer(scene, { suivre: (part) => chargement.avancer("amorceDuDecor", part) });
voilerLInvisible({ renderer, scene, camera, marche, detail, temple: gltf.scene }).then((accueillir) => {
  accueillirLaVille = accueillir;
  if (ville) accueillir(ville.groupe);
});
await chargement.glisserPendantLeGel("image");
function avancer(dt) {
  const filme = film !== null;
  if (filme) suivreLeFilm(dt); else conduire(dt);
  compagnon?.suivre(dt);
  passants?.(dt, tete.position);
  depuisLOmbre += dt;
  cours.suivre(dt);
  gestes.suivre(dt, guides.ouvert() ? null : cours.service, cours.part);
  cohanim?.(dt, guides.ouvert() ? null : cours.service, cours.part);
  avodot?.(dt, guides.ouvert() ? null : cours.service, cours.part, guides.ouvert() ? null : journee.prochaineAvoda(cours.heure));
  suivreLesNerot?.(guides.ouvert() ? null : cours.heure);
  if (!filme && !guides.ouvert() && !CINEMA) troupes.releverLeService(dt);
  depuisLeReleve += dt;
  if (++image % IMAGES_ENTRE_RELEVES === 0) {
    releverLeLieu();
    if (filme) troupes.relayerHorsDuCadre();
    else {
      afficherSurvol();
      afficherPosition();
      guetterLeRegard();
    }
  }
  annonces?.suivre();
}
const releverLesGestes = guetterLesGestes(camera);
function tracer(dt) {
  releverLesGestes();
  accorderLOeil(dt);
  avancerLeReleve();
  dessiner(dt);
}
function uneImage(dt) {
  avancer(dt);
  tracer(dt);
}

const commande = () => manette.tourne || manette.long !== 0 || manette.lat !== 0 || manette.vert !== 0;
let reposPermis = true;
function suivreLeRepos(dt) {
  if (!guetteur) return;
  // Une image unique ne se redessine pas : les ombres qu'une heure demande n'y viendraient jamais.
  const aRefaire = eclairage.tourne && !PROFIL.repos.vivant;
  if (film || fondus > 0 || !reposPermis || aRefaire) guetteur.reprendre();
  // La boucle qui continue montre la lumière s'adapter : seule l'image unique attend qu'elle ait fini.
  const lumiere = PROFIL.repos.vivant ? [] : [Math.log(oeilAdapte.facteur), lampe.intensity / LAMPE_MAX, brume.density / AIR_DEHORS];
  if (guetteur.suivre(dt, { occupe: commande(), lumiere }) === toileAuRepos) return;
  if (DEFINITION_DE_LA_TOILE && !toileAuRepos) rendu.quitterLImage();
  else rendu.laisserLImage();
  dimensionner();
  if (toileAuRepos && !PROFIL.repos.vivant) dessiner(0);
}
renderer.setAnimationLoop(pannes.malgreUnePerte(() => {
  // Le plan couvre la scène : elle ne se dessine pas dessous, et ne rattrape pas le temps passé à le lire.
  if (planMiddot.ouvert()) {
    horloge.getDelta();
    return;
  }
  const dt = Math.min(horloge.getDelta(), 0.1);
  avancer(dt);
  suivreLeRepos(dt);
  if (toileAuRepos && !PROFIL.repos.vivant) return;
  // Avant le tracé : retailler la toile efface l'image qu'elle porte.
  if (toileAuRepos) ajusterLeRepos(dt);
  else ajusterEchelle(dt);
  tracer(dt);
}));
function figer() {
  heureFigee = true;
  renderer.setAnimationLoop(null);
}

// La première image fige Safari plusieurs secondes : le voile ne part qu'une fois qu'elle est rendue.
async function ouvrir() {
  await laisserPeindre();
  chargement.lever();
  partagerChaqueImage();
  mesurerLesLots(obstacles);
  // Dès le voile levé : retenue jusqu'au dernier chargement, l'heure laissait deux minutes les cohanim figés en plein geste sur un iPhone.
  ouverte = true;
  if (!CINEMA) cours.mettreA(cours.heure);
  // Le profil sobre se passe de figurants : un corps de plus y coûterait le contexte d'un vieil iPad.
  if (compagnon && PROFIL.figurants.presents) compagnon.appeler().catch((echec) => console.warn("compagnon", echec));
  // Ouverte sur une vue, la visite la montre d'abord : il paraît aux premiers pas.
  if (!demande) compagnon?.rejoindre();
  // Venu voir ceux qui servent, on n'attend pas le reste du décor : au téléphone, il les retenait trente secondes.
  const troupeDuJour = estVenuVoirQuiSert() ? faireVenirLaTroupeDuJour() : null;
  try {
    await Promise.allSettled([troupeDuJour]);
    await eclairage.tracerLesOmbresDeNuit(() => new Promise(requestAnimationFrame));
    if (enCoulisse) await faireEntrerLesCoulisses();
    window.__complet = decorComplet = true;
    if (PROFIL.ville?.attend) {
      await troupes.chargements();
      await faireVenirLaVille();
    }
  } finally {
    marquerChargementAcheve();
    if (!CINEMA) (troupeDuJour ?? faireVenirLaTroupeDuJour()).finally(toutEstCharge);
  }
}
ouvrir();
pannes.lancer();
if (reprise?.moment === "nuit" || typeof reprise?.moment === "number") {
  cours.mettreA(heureDu(reprise.moment));
  passerAuMoment(reprise.moment);
}

// Three renvoie seul géométries et images ; les cartes relâchées, les environnements, les ombres figées et le reflet du Heikhal sont à refaire.
async function reprendre() {
  regrefferLesOmbres(renderer);
  cuireLesNuages(renderer);
  eclairage.refaireLesReflets();
  scene.traverse((o) => { if (o.isLight && o.shadow) o.shadow.needsUpdate = true; });
  eclairage.retracerLesOmbres();
  await rechargerCartes();
  refleterDUnCoup();
}

// Au premier passage l'initiation remplace le rappel des commandes ; « Aide » la rejoue.
function commencerInitiation() {
  aide.classList.add("parti");
  lancerInitiation();
}
$("#rejouer").onclick = (e) => { e.currentTarget.blur(); commencerInitiation(); };

const reglages = $("#reglages"), boutonReglages = $("#reglages-ouvrir");
function montrerReglages(ouverts) {
  reglages.classList.toggle("ouverts", ouverts);
  boutonReglages.setAttribute("aria-expanded", String(ouverts));
}
boutonReglages.onclick = (e) => { e.currentTarget.blur(); montrerReglages(!reglages.classList.contains("ouverts")); };
// La langue déplie sa liste dans le menu : seul un réglage fait le referme.
reglages.addEventListener("click", (e) => { if (!e.target.closest("#langue-courante")) montrerReglages(false); });
addEventListener("pointerdown", (e) => { if (!e.target.closest?.("#reglages, #reglages-ouvrir")) montrerReglages(false); });
addEventListener("keydown", (e) => { if (e.key === "Escape") montrerReglages(false); });
brancherJauge({ recharger: () => {
  const regard = tete.getWorldDirection(new THREE.Vector3()).add(tete.position);
  confier(REPRISE, JSON.stringify({ position: tete.position.toArray(), regard: regard.toArray(), moment: eclairage.moment }));
  const url = new URL(location);
  url.searchParams.delete("qualite");
  location.replace(url);
} });
if (CINEMA) {
  film = cinema({ parcours: haltesCinema, camera, sol: marche.solEn, oeil: OEIL, ama: AMA, voile,
    signaler: (etat) => parent.postMessage({ type: "cinema", ...etat }, location.origin) });
  film.avancer(0);
  dessiner(0);
  parent.postMessage({ type: "cinema", pret: true }, location.origin);
  window.__cinema = { ...film, figer };
} else if (!initiationSuivie() && !guides.ouvert()) {
  // Ouverte sur une station, la carte du parcours tient la place de celle de l'initiation : elle attendra une autre visite.
  aide.classList.add("parti");
  // Le voile du chargement finit de se lever avant qu'on s'adresse au visiteur.
  langueChoisie.then(() => setTimeout(commencerInitiation, 700));
}

// Points d'accroche de la vérification headless (cdp.py) : sans eux, impossible de
// savoir depuis un terminal si la page a fini de charger ni ce qu'elle montre.
window.__vue = (id) => { vues.allerVers(id); compagnon?.suivre(0); dessiner(0); };
window.__demande = montrerDemande;
window.__service = (id) => allerAuService(journee.services.find((service) => service.id === id));
window.__vues = () => [...reperes.entrees, ...reperes.vues].map((v) => v.id);
function poserLOeil(position, regard) {
  tete.position.copy(position); tete.lookAt(regard); marche.suivreLaCamera();
  marche.accorderRegard();
  compagnon?.suivre(0);
}
window.__poser = (x, y, z, cx, cy, cz) => poserLOeil(new THREE.Vector3(x, y, z), new THREE.Vector3(cx, cy, cz));
window.__cam = (...pose) => { window.__poser(...pose); dessiner(0); };
window.__rendre = () => dessiner(0);
window.__dessins = () => dessins;
// Une capture fige la boucle et la fait tourner elle-même, à pas fixe : la marche, les flammes et les figurants avancent d'autant.
window.__figer = figer;
window.__image = uneImage;
// Focale en mm sur un 24 × 36 : le champ horizontal qu'elle donne, rapporté au cadre de la page.
window.__focale = (mm) => {
  camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(18 / mm / camera.aspect));
  camera.updateProjectionMatrix();
};
window.__echelle = (voulue) => { echelle = voulue; redimensionner(); dessiner(0); };
// Une mesure de rythme se prend sans repos : l'image posée ne se retrace plus.
window.__repos = (permis) => { reposPermis = permis; };
window.__lueurs = (force) => { rendu.lueurs.regler({ force }); dessiner(0); };
window.__reflets = (voulus) => { dallage.allumer(voulus); dessiner(0); };
window.__etat = () => {
  const e = new THREE.Euler(0, 0, 0, "YXZ").setFromQuaternion(camera.quaternion);
  const d = 180 / Math.PI;
  return { lacet: +(e.y * d).toFixed(2), tangage: +(e.x * d).toFixed(2), roulis: +(e.z * d).toFixed(4),
           x: +tete.position.x.toFixed(3), y: +tete.position.y.toFixed(3), z: +tete.position.z.toFixed(3),
           piedsY: +marche.piedsY.toFixed(3), vise: survole, echelle: +echelle.toFixed(2), repos: toileAuRepos, definition: +(HAUTEUR_IMAGE.value / innerHeight).toFixed(2),
           fov: +camera.fov.toFixed(1), vol: marche.vol, lieu: lieuOccupe(), niveau: NIVEAU, coulisses: enCoulisse?.reste ?? 0,
           exposition: +renderer.toneMappingExposure.toFixed(3), fermeture: +oeilAdapte.fermeture.toFixed(2),
           luminance: rendu.mesure && +rendu.mesure.luminance.toFixed(4), blanc: BLANC.value.toArray().map((v) => +v.toFixed(2)) };
};
window.__ombres = (actives) => {
  renderer.shadowMap.enabled = actives;
  soleil.shadow.needsUpdate = true;
  scene.traverse((o) => { if (o.isMesh) o.material.needsUpdate = true; });
  dessiner(0);
};
Object.defineProperty(window, "__figurants", { get: troupes.chargements });
// Le banc dose chaque apport de lumière, de 0 à 1, à moment et pose fixés : les intensités de départ sont relevées au premier appel.
const intensitesDeDepart = new Map();
window.__contributions = ({ ciel = 1, appoint: partAppoint = 1, cuite = 1, chaleur = 1, reflets = 1, occlusion = 1, calcaire = 1, releve = 1 } = {}) => {
  const doser = (objet, cle, part) => {
    if (!intensitesDeDepart.has(objet)) intensitesDeDepart.set(objet, {});
    const depart = intensitesDeDepart.get(objet);
    depart[cle] ??= objet[cle];
    objet[cle] = depart[cle] * part;
  };
  doser(cielAmbiant, "intensity", ciel);
  const teinte = TEINTE_CUITE.value;
  if (!intensitesDeDepart.has(teinte)) intensitesDeDepart.set(teinte, teinte.clone());
  teinte.lerpColors(new THREE.Color(1, 1, 1), intensitesDeDepart.get(teinte), chaleur);
  doser(appoint, "intensity", partAppoint);
  scene.traverse((o) => {
    if (!o.isMesh) return;
    for (const materiau of [o.material].flat()) {
      if (materiau.lightMap) doser(materiau, "lightMapIntensity", cuite);
      if ("envMapIntensity" in materiau) doser(materiau, "envMapIntensity", reflets);
    }
  });
  rendu.doserLOcclusion(occlusion);
  rendu.doserLaReleve(releve);
  doser(PART_DU_CALCAIRE, "value", calcaire);
  dessiner(0);
};
// Ce que la page éclaire vraiment, pour que deux bancs servis depuis deux arbres se distinguent.
window.__lumieres = () => {
  const arrondi = (v) => +v.toFixed(4);
  const versLeSoleil = soleil.position.clone().sub(soleil.target.position).normalize();
  return { moment: eclairage.moment, soleil: { direction: versLeSoleil.toArray().map(arrondi), intensite: soleil.intensity, couleur: soleil.color.getHexString() },
           appoint: appoint.intensity, ciel: cielAmbiant.intensity, teinteCuite: TEINTE_CUITE.value.toArray().map(arrondi), calcaire: PART_DU_CALCAIRE.value,
           expositionDehors: EXPOSITION_DEHORS, ...rendu.reglages() };
};
window.__moteur = { renderer, scene, camera, rendu, eclairage, detail, temple: gltf.scene };
window.__sol = marche.solEn;
window.__sols = marche.solsLibres;
window.__mur = (origine, direction, portee) => {
  const rayon = new THREE.Raycaster(new THREE.Vector3(...origine), new THREE.Vector3(...direction).normalize(), 0, portee);
  const [touche] = rayon.intersectObjects(murs, false);
  return touche ? { distance: touche.distance, concept: touche.object.userData.concept ?? touche.object.name } : null;
};
window.__parcours = guides;
window.__plan = planMiddot;
window.__moment = (voulu) => eclairage.passerAu(voulu);
window.__journee = { cours, journee, liberer() { heureFigee = false; }, servirA(heure) { cours.mettreA(heure); eclairage.passerAu(heure); troupes.montrer(); } };
window.__figurantsVus = troupes.figurantsVus;
window.__temps = (t) => { troupes.reglerLeTemps(t); dessiner(0); };
window.__pret = true;
