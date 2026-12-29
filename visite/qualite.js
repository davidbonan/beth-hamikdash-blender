/**
 * Ce que la machine peut tenir.
 *
 * Un téléphone n'est pas une station de travail plus lente : c'est un GPU à tuiles,
 * qui doit trier ses fragments AVANT de les ombrer. Tout ce qui l'en empêche — des
 * faces des deux côtés, un bruit à trois octaves par pixel — lui coûte bien plus
 * qu'au bureau. Le profil ci-dessous décide donc de ceux-là, et le reste du fichier
 * n'en sait rien.
 *
 * Un appareil tactile ne dit rien de lui : au premier passage, un banc lie un vrai
 * programme de matière dans un contexte jetable — 10 ms sur un iPhone, 60 ms et bien
 * plus sur l'iPad qui perdrait son contexte au cinquantième — et le lent part en sobre.
 * Le visiteur peut aussi choisir son profil dans la barre.
 *
 * `?qualite=basse` force le profil léger depuis un bureau, `?qualite=minimale` le très
 * léger, `?qualite=sobre` le sobre : c'est ainsi qu'on les vérifie sans téléphone sous la main.
 */
import { confier, lireConfie, lireRetenu, oublier, oublierConfie, retenir } from "./memoire.js";

const demande = new URLSearchParams(location.search).get("qualite");

const tactile = matchMedia("(hover: none) and (pointer: coarse)").matches;
const coeurs = navigator.hardwareConcurrency || 8;
// Seul Chrome d'Android dit sa mémoire : un iPhone faible ne se reconnaît qu'à l'usage, par `seReplier`, et le téléphone pris pour faible se dément par `seRelever`.
const faible = tactile && navigator.deviceMemory <= 4;
// Changer `REGLES_EN_VIGUEUR` fait oublier les profils retenus sous les règles d'avant.
const REGLES = "visite-profil-regles", REGLES_EN_VIGUEUR = "6";
const RETENU = "visite-profil-tenu-a-30-images", REPLIS = "visite-profil-replis-a-30-images", CHOISI = "visite-profil-choisi", INACHEVE = "visite-chargement-inacheve";
// Du plus riche au plus pauvre.
export const NIVEAUX = ["haute", "basse", "minimale", "sobre"];
// Un téléphone descend et remonte d'un cran à la fois, jamais jusqu'au profil lourd.
const REPLIABLES = NIVEAUX.slice(NIVEAUX.indexOf("basse"));
// Une remontée qui a échoué ce nombre de fois ne se retente plus : le profil battrait d'une visite à l'autre.
const REPLIS_MAX = 2;
// Mesuré sur le programme du banc, contexte froid : 10 à 46 ms sur un iPhone et le simulateur, 60 à 4 800 sur l'iPad qui tombe.
const LIAISON_LENTE_MS = 50;
// Une machine vive dépasse le délai un chargement sur dix, quand le processus graphique défait encore la page d'avant : seule la lenteur répétée est la sienne.
const LIAISONS_JUGEES = 3;
const VERSION = new URL(import.meta.url).search;

const bureau = !tactile && coeurs > 4;
// Images par seconde que la définition et le profil automatique cherchent à tenir.
export const CADENCE = bureau ? 60 : 30;
const niveauRetenu = () => REPLIABLES.find((niveau) => niveau === lireRetenu(RETENU));
const niveauAutomatiqueConnu = () => (bureau ? "haute" : niveauRetenu() ?? (faible ? "minimale" : "basse"));

async function niveauDeLaMachine() {
  if (bureau) return "haute";
  if (niveauRetenu()) return niveauRetenu();
  if (await liaisonLente()) {
    retenir(RETENU, "sobre");
    return "sobre";
  }
  return faible ? "minimale" : "basse";
}

async function liaisonLente() {
  const gl = document.createElement("canvas").getContext("webgl2");
  if (!gl) return false;
  let sources;
  try { sources = await (await fetch("./banc.json" + VERSION)).json(); } catch { return false; }
  if (document.hidden) await new Promise((r) => document.addEventListener("visibilitychange", r, { once: true }));
  const durees = [];
  do durees.push(await dureeDeLiaison(gl, sources));
  while (durees.at(-1) >= LIAISON_LENTE_MS && durees.length < LIAISONS_JUGEES);
  const parallele = !!gl.getExtension("KHR_parallel_shader_compile");
  gl.getExtension("WEBGL_lose_context")?.loseContext();
  const lente = durees.at(-1) >= LIAISON_LENTE_MS;
  window.__banc = { ms: Math.round(durees.at(-1)), liaisons: durees.map(Math.round), parallele, lente };
  return lente;
}

// Avec KHR_parallel_shader_compile on n'attend pas la fin de la liaison : pas liée au délai, elle est lente.
// Sans elle, la question bloque jusqu'à la liaison, et c'est sa durée qui juge ; la liaison qui échoue vaut le délai.
async function dureeDeLiaison(gl, { sommet, fragment }) {
  const debut = performance.now();
  const programme = gl.createProgram();
  for (const [type, source] of [[gl.VERTEX_SHADER, sommet], [gl.FRAGMENT_SHADER, fragment]]) {
    const nuanceur = gl.createShader(type);
    gl.shaderSource(nuanceur, source);
    gl.compileShader(nuanceur);
    gl.attachShader(programme, nuanceur);
  }
  gl.linkProgram(programme);
  const parallele = gl.getExtension("KHR_parallel_shader_compile");
  const liee = () => gl.getProgramParameter(programme, parallele ? parallele.COMPLETION_STATUS_KHR : gl.LINK_STATUS);
  let finie = liee();
  while (parallele && !finie && performance.now() - debut < LIAISON_LENTE_MS) {
    await new Promise((r) => setTimeout(r, 4));
    finie = liee();
  }
  const duree = performance.now() - debut;
  return finie ? duree : Math.max(duree, LIAISON_LENTE_MS);
}

// `repos` : les définitions, en pixels par point, essayées quand on s'arrête (`repos.js`) ; `vivant`, la boucle y continue, sans quoi une seule image se pose ;
// `occlusion` et `reflets`, les prises et le miroir que seul l'arrêt se paie.
// Deux prises au repos : sans elles les joints verticaux se lisent en pointillé noir, et quatre pèsent 85 Mo de plus sur un iPhone 17 sans rien montrer de mieux.
// Autant en marche qu'au repos : à un autre nombre de prises, Metal prépare chaque matière une seconde fois, et la figeait au premier pas.
// Un ordinateur garde ses quatre prises : les moulures et les gradins du lointain y scintillaient encore à l'arrêt.
const REPOS_VIVANT = tactile ? { definitions: [2.5, 2], antiCrenelage: 2, vivant: true } : { definitions: [2, 1.75, 1.5, 1], antiCrenelage: 4, vivant: true };

// `fines` : la pierre de taille et le dallage en calcaire à vacuoles, en 2048 ; `irregularite` : ce qu'une pierre a de clarté, de chaleur, de pente et de bombé à elle,
// de chanfrein en plus (la part qu'il gagne sur JOINT et LISERE) et d'affleurement (l'écart de la pente de son joint) ;
// `assises` : les joints de la pierre de taille calés sur les arêtes de chaque face, plutôt que sur une trame du monde.
// `compressees` : les photos, les reliefs, la Parokhet et les figurants encodés en ASTC (`textures.js`), au quart de leur poids.
// `echelles` commence au-dessus de 1 : la machine qui tient en marche la définition du repos n'en change plus à l'arrêt.
// `lumiere` : le côté des cartes de lumière encodées en ASTC (`compression.js`), nul pour ne pas les encoder, et `brute`, leur côté là où la machine ne lit pas l'ASTC ou n'encode pas.
// `etalonnage` : la pierre au soleil sort de l'épaule de la courbe, où sa nappe se tassait ; l'ombre se relève, moins qu'au soleil de midi (0,6) qui ne creusait pas les ressauts, et la lumière cuite du jour reprend sa chaleur.
// Brutes, les cartes de lumière prennent 370 Mo : de trop sur un téléphone, dont la définition monte au repos.
const LUMIERE_LOURDE = { cote: tactile ? Infinity : null, brute: Infinity };
const LOURD = { journee: { ombres: { pose: 0.25, marche: 1 }, troupe: "figures_tamid", marcheurs: 7 }, etalonnage: { exposition: 0.85, releve: 0.48 }, dprMax: 2, definitionMax: 1.5, echelles: [4 / 3, 1, 0.85, 0.7, 0.6], echelleDepart: 1, repos: REPOS_VIVANT, antiCrenelage: 4, grainLeger: false, preProfondeur: true,
  habillageEssentiel: false, ville: { accessoires: true, passants: 12, feuilles: true, ombre: 4096, sol: 2048, tombes: 150 },
  textures: { decor: Infinity, lumiere: LUMIERE_LOURDE, figurants: Infinity, nappes: 1024, parokhet: 2048, nuages: 1024, fines: true, assises: true,
              compressees: tactile, irregularite: { bloc: 0.008, bombe: 0.004, chanfrein: 0.4, affleurement: 0.6, dalle: 0.012, bombeDalle: 0.003, nuance: 0.03, nuanceDalle: 0.12, poliDalle: 0.0 } }, ecartDetail: 1, porteeDetail: Infinity,
  ombres: { taille: 2048, portee: 40, penombre: true, lointaine: 2048 }, occlusion: { prises: 12, definition: 0.5 },
  halo: { force: 0.10, rayon: 0.6, seuil: 1.6 }, rayons: { densite: 0.001, prises: 40 }, sanctuaire: { ombre: true, carte: Infinity }, feux: { ombre: true, carte: Infinity }, figurants: { presents: true, ombre: true },
  fumee: { pas: 48, octaves: 3 }, feuDeLAutel: { flammes: 24, fumee: 48, octaves: 4 }, reflets: { definition: 0.5 }, sondes: true,
  bouge: { pose: 1 / 96, prises: 12 }, lueurs: { escarbilles: 260, poussieres: 900, rais: 4000, faisceaux: 40 } };

// Un téléphone part à `echelleDepart`, monte tant que le palier du dessus tiendrait ses 30 images et ne descend que sous elles : chaque iPhone trouve la sienne.
// `preProfondeur` : à 390 × 844 elle coûte plus de géométrie qu'elle n'épargne de pixels (50 → 39 ms mesurés sans elle).
// `dprMax` 2 : la toile garde deux pixels par point même quand la scène se rend en dessous, et l'image n'est plus agrandie trois fois par Safari.
const LEGER = { journee: { ombres: { pose: 2, marche: 3 }, troupe: "figures_tamid", marcheurs: 4 }, coulisses: tactile, dprMax: 2, definitionMax: 1, echelles: [2, 1.75, 1.5, 1.25, 1, 0.85, 0.75], echelleDepart: 1, repos: REPOS_VIVANT, antiCrenelage: REPOS_VIVANT.antiCrenelage, grainLeger: true, preProfondeur: false,
  habillageEssentiel: false, ville: { accessoires: true, passants: 4, attend: true, feuilles: true, ombre: 2048, sol: 1024, tombes: 60 },
  textures: { compressees: true, decor: 1024, lumiere: { cote: Infinity, brute: 1024 }, figurants: 512, nappes: 1024, parokhet: 2048, nuages: 512 }, ecartDetail: 1, porteeDetail: Infinity,
  ombres: { taille: 1024, portee: 26, penombre: false, lointaine: 1024 }, occlusion: { prises: 6, definition: 0.5 },
  halo: { force: 0.08, rayon: 0.6, seuil: 1.6 }, rayons: { densite: 0.001, prises: 12 }, sanctuaire: { ombre: true, carte: 256 }, feux: { ombre: false, carte: 256 }, figurants: { presents: true, ombre: false },
  fumee: { pas: 16, octaves: 2 }, feuDeLAutel: { flammes: 12, fumee: 18, octaves: 2 }, reflets: null, sondes: true, lueurs: { escarbilles: 120, poussieres: 350, rais: 1500, faisceaux: 20 } };

// Le profil lourd d'un ordinateur réserve 1,3 Go : un iPhone 16 Plus tue la page aussitôt ouverte. Celui d'un écran tactile en garde les matières, les figurants
// et la netteté des ombres, que la compression loge ; ce que chaque pixel paie — le miroir du dallage, l'occlusion fine — attend qu'on s'arrête.
const LOURD_TACTILE = { ...LEGER, etalonnage: LOURD.etalonnage, repos: { ...REPOS_VIVANT, occlusion: 12, reflets: true },
  ville: { ...LEGER.ville, passants: 6, sol: 2048 }, textures: { ...LOURD.textures, decor: 2048, figurants: 1024 },
  ombres: { taille: 2048, portee: 32, penombre: false, lointaine: 2048 }, rayons: { densite: 0.001, prises: 20 }, sanctuaire: { ombre: true, carte: 512 },
  fumee: { pas: 24, octaves: 2 }, feuDeLAutel: { flammes: 18, fumee: 28, octaves: 3 }, reflets: { definition: 0.5 },
  lueurs: { escarbilles: 180, poussieres: 600, rais: 2500, faisceaux: 28 } };

// `lueurs` : l'étalonnage de cinéma, avec le nombre des escarbilles de l'autel, ceux des poussières du Heikhal et des rais de soleil, et les prises du jour de sa porte ; nul, l'image reste neutre.
// `journee` : l'heure passe seule. `ombres` : les secondes entre deux tracés de l'ombre du soleil, à l'arrêt et en marche, `troupe` : celle qui sert, `marcheurs` : combien de cohanim marchent à la fois ;
// nul, l'image posée ne se refait pas et l'heure n'est qu'au curseur.
// `coulisses` : la visite s'ouvre sur les seules matières du premier regard (`coulisses.js`).
// `ville` : les cuves, les merlons des toits et ce qui vit dans les rues, combien de passants à la fois, si elle `attend` que la visite soit ouverte et ses figurants posés — bâtie en même temps, elle portait un iPhone au-delà de sa mémoire —, les arbres à feuilles de près, `tombes` à combien de mètres celles du mont des Oliviers prennent leur volume, et les côtés de la carte d'ombre de toute la ville et de celle de son sol ; nul, pas de ville.
// `occlusion`, `halo` et `rayons` nuls = pas de passe du tout, et pas seulement une force nulle : leurs cibles sont allouées par leur constructeur, qu'elles servent ou non.
// Ville sans détail ni ombre, nappes en 512, parokhet en 1024 : c'est le pic du chargement qu'iOS juge, et ce qui l'abaisse en perdant le moins.
const TRES_LEGER = { ...LEGER, journee: { ombres: { pose: 4, marche: 6 }, troupe: "figures", marcheurs: 0 }, dprMax: 1.5, echelles: [1.5, 1.25, 1, 0.85, 0.7, 0.55], echelleDepart: 0.7, repos: null, ville: { accessoires: false, attend: true, feuilles: false, ombre: null, sol: 1024 },
  textures: { compressees: true, decor: 512, lumiere: { cote: 1024, brute: 512 }, figurants: 256, nappes: 512, parokhet: 1024, nuages: 512 }, ecartDetail: 2,
  occlusion: null, halo: null, rayons: null,
  fumee: { pas: 8, octaves: 1 }, feuDeLAutel: null, lueurs: null };

// Un vieil iPad perd son contexte en compilant les nuanceurs de matière, passé la quarantaine : seules les familles qui couvrent l'écran gardent leur appareil, sans pays ni figurants, qui ont les leurs.
// Sans nappes ni ombre des lampes : sur son GPU l'image passait de 80-106 ms à 52-57, les nappes pour moitié. `plates` : la pierre et le marbre gardent leur photo en couleur, lue une fois et sans relief.
// `antiCrenelage` nul, le FXAA de la chaîne reste seul sur les arêtes : à deux prises, l'image d'un iPad de 6e génération passait de 60 à 73 ms dans l'Azara et de 75 à 107 dans l'Ezrat Nashim.
// `sondes` fausses : chaque matière qui reflète sa salle ou sa cour est un programme de plus, 42 gros au lieu de 22.
// `echelles` s'arrête à 0,7 : à 0,55 cet iPad ne gagnait que 3 à 14 ms, loin encore de ses 30 images.
// `porteeDetail` : du parvis, le Kotel et ses abords, derrière les murs, faisaient encore un quart des triangles tracés.
const SOBRE = { ...TRES_LEGER, journee: null, dprMax: 1, echelles: [1, 0.85, 0.7], repos: { definitions: [2], antiCrenelage: 0, vivant: false }, antiCrenelage: 0, habillageEssentiel: true, ville: null, figurants: { presents: false, ombre: false },
  textures: { compressees: true, decor: 512, lumiere: { cote: 1024, brute: 512 }, figurants: 256, nappes: null, plates: { pierre: 512, marbre: 512 }, parokhet: 1024, nuages: 512 }, sanctuaire: { ombre: false, carte: 256 }, porteeDetail: 150, sondes: false };

const PROFILS = { haute: tactile ? LOURD_TACTILE : LOURD, basse: LEGER, minimale: TRES_LEGER, sobre: SOBRE };
const force = demande in PROFILS;
const replis = () => Number(lireRetenu(REPLIS) ?? 0);

// Le profil automatique qui n'a pas tenu part au cran du dessous à la visite suivante ; faux s'il est déjà au dernier.
function replierDepuis(niveau) {
  const rang = REPLIABLES.indexOf(niveau);
  if (rang < 0 || rang === REPLIABLES.length - 1) return false;
  retenir(REPLIS, String(replis() + 1));
  retenir(RETENU, REPLIABLES[rang + 1]);
  return true;
}

// Choisi au-dessus de l'automatique, on y revient d'un coup ; à son niveau ou dessous, au cran du dessous ; sous le dernier, à l'automatique.
function niveauApresChute(choisi) {
  const rang = NIVEAUX.indexOf(choisi);
  if (rang < NIVEAUX.indexOf(niveauAutomatiqueConnu())) return "";
  return NIVEAUX[rang + 1] ?? "";
}

// "" : l'automatique.
export function choisir(niveau) {
  if (niveau) retenir(CHOISI, niveau);
  else oublier(CHOISI);
}

// iOS tue sans un mot la page qui dépasse sa mémoire, puis la recharge : la marque que le chargement d'avant n'a pas effacée dit qu'il n'a pas tenu.
function chuterSiChargementTue() {
  const tue = lireConfie(INACHEVE);
  if (!tue) return;
  oublierConfie(INACHEVE);
  const choisi = lireRetenu(CHOISI);
  if (choisi in PROFILS) choisir(niveauApresChute(choisi));
  else replierDepuis(tue);
}

if (lireRetenu(REGLES) !== REGLES_EN_VIGUEUR) {
  oublier(RETENU);
  oublier(REPLIS);
  retenir(REGLES, REGLES_EN_VIGUEUR);
}
if (!force) chuterSiChargementTue();
const choisi = lireRetenu(CHOISI);
const manuel = !force && choisi in PROFILS;
// Ce que la jauge montre : un profil forcé par `?qualite=` n'est pas un choix du visiteur.
export const AUTOMATIQUE = !manuel;

export const NIVEAU = force ? demande : manuel ? choisi : await niveauDeLaMachine();
export const PROFIL = avecLaPoseDemandee(PROFILS[NIVEAU]);
// Tenue ici sans peine, la définition dirait que le profil du dessus tiendrait son départ.
export const ECHELLE_A_L_AISE = PROFILS[REPLIABLES[REPLIABLES.indexOf(NIVEAU) - 1]]?.echelleDepart ?? PROFIL.echelles[0];

let chargementEnCours = !force;
// Quittée, rechargée ou passée à l'arrière-plan en plein chargement, la page n'a pas été tuée : seule la page visible porte la marque.
function tenirLaMarqueDuChargement() {
  if (chargementEnCours && !document.hidden) confier(INACHEVE, NIVEAU);
  else oublierConfie(INACHEVE);
}
tenirLaMarqueDuChargement();
// Lancé à froid, Safari vide le stockage de l'onglet quelques secondes après : la marque se renouvelle.
const renouvellement = setInterval(tenirLaMarqueDuChargement, 1000);
document.addEventListener("visibilitychange", tenirLaMarqueDuChargement);
addEventListener("pageshow", tenirLaMarqueDuChargement);
addEventListener("pagehide", () => oublierConfie(INACHEVE));

// `?pose=48` pose le flou de bougé à 1/48 s sur tout profil, `?pose=0` l'ôte : de quoi le comparer.
function avecLaPoseDemandee(profil) {
  const inverse = Number(new URLSearchParams(location.search).get("pose") ?? NaN);
  if (Number.isNaN(inverse)) return profil;
  return { ...profil, bouge: inverse > 0 ? { prises: 12, ...profil.bouge, pose: 1 / inverse } : null };
}

function leverLaMarqueDuChargement() {
  clearInterval(renouvellement);
  chargementEnCours = false;
  oublierConfie(INACHEVE);
}

// Un iPhone à bout de mémoire tombe dans les secondes qui suivent l'ouverture : la visite n'a tenu qu'une fois ce délai passé.
const TENUE_MS = 20000;
export function marquerChargementAcheve() {
  setTimeout(leverLaMarqueDuChargement, TENUE_MS);
}

let bascule = false;
const rang = REPLIABLES.indexOf(NIVEAU);

// Contexte perdu, rythme lent au dernier palier.
function seReplier() {
  if (force || manuel || bascule) return;
  bascule = replierDepuis(NIVEAU);
}

// Le profil moyen ne se quitte pas pour la lenteur : un iPhone y saccade un peu, mais au très léger il perdait sa définition et son occlusion.
export function seReplierSurLaLenteur() {
  if (NIVEAU === "basse") return;
  seReplier();
}

// Le profil tenu sans peine à `ECHELLE_A_L_AISE` repart au cran du dessus à la visite suivante.
export function seRelever() {
  if (force || manuel || bascule || rang < 1 || replis() >= REPLIS_MAX) return;
  bascule = true;
  retenir(RETENU, REPLIABLES[rang - 1]);
}

// La chute est comptée ici : la page que `pannes` recharge ne doit pas la recompter sur la marque.
export function tomber() {
  leverLaMarqueDuChargement();
  if (!manuel) return seReplier();
  choisir(niveauApresChute(NIVEAU));
}

// Ce que l'automatique prendrait : sous un profil choisi ou forcé, le banc ne se rejoue pas pour le dire.
export const niveauTenu = () => (!manuel && !force ? NIVEAU : niveauAutomatiqueConnu());

// Un cran au-dessus de ce que la machine tient risque de saccader, deux y sont trop lourds.
const CHARGES = ["fluide", "risque", "lourd"];
export function chargeDe(niveau) {
  const crans = NIVEAUX.indexOf(niveauTenu()) - NIVEAUX.indexOf(niveau);
  return CHARGES[Math.min(Math.max(crans, 0), CHARGES.length - 1)];
}

// La mémoire GPU est ce qui fait perdre son contexte WebGL à un iPhone : au-delà de `cote`, une texture pèse sans rien montrer de plus sur un petit écran.
// Safari prémultiplie tout ImageBitmap : une carte qui écrit sous un alpha nul, comme la parokhet, ne passe pas par ici.
export async function plafonner(texture, cote) {
  const { image } = texture;
  const plus = Math.max(image.width, image.height);
  if (plus <= cote) return;
  const k = cote / plus;
  texture.image = await createImageBitmap(image, {
    resizeWidth: Math.round(image.width * k), resizeHeight: Math.round(image.height * k), resizeQuality: "high",
    imageOrientation: texture.flipY ? "flipY" : "none", premultiplyAlpha: "none", colorSpaceConversion: "none",
  });
  texture.flipY = false;
  image.close?.();
  texture.needsUpdate = true;
}
