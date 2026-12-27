/**
 * Le ciel : d'où vient la lumière, ce que la scène réfléchit, et ce qui l'éloigne.
 *
 * Deux dômes, pas un. Celui qu'on VOIT porte le disque solaire à sa taille vraie —
 * un demi-degré — sur le dégradé d'un matin de Jérusalem : un ciel d'où vient une
 * ombre franche sans qu'on voie d'où elle vient se lit en éclairage de studio.
 *
 * Celui qui ÉCLAIRE, filtré en PMREM, n'a pas les mêmes couleurs. Il n'y a pas de
 * rebond dans cette scène : sous un portique la seule lumière serait celle du bleu du
 * zénith, et le dallage à l'ombre y virait au bleu franc. Le ciel de l'éclairage est
 * donc désaturé vers le haut, et sa moitié basse porte le calcaire ensoleillé de
 * l'esplanade, qui est le vrai rebond de tout ce qui est à l'ombre ici.
 *
 * Son soleil, lui, est ÉLARGI, et son horizon RESSERRÉ. Un disque d'un demi-degré ne
 * survit pas au filtrage : il ne couvre pas un texel de la cube-map. Sans lui l'or ne
 * réfléchit qu'un dégradé lisse — un métal qui n'a pas d'image dans son reflet se lit
 * en plastique jaune, et c'est ce qu'on voyait. Étalé sur trois degrés il traverse le
 * filtrage, et la ligne d'horizon lui donne la seconde chose qu'un métal doit
 * réfléchir pour en être un : une arête.
 */
import * as THREE from "three";
import { FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { CIEL, HALO_DU_SOLEIL, SOLEIL as ASTRE_DU_JOUR } from "./partage.js";
import { PROFIL } from "./qualite.js";

// Quarante-cinq degrés, à l'est : plus bas, les murs de l'Azara mettaient la cour à l'ombre ; plus haut, le reflet du soleil sortait du dallage vu.
export const SOLEIL = new THREE.Vector3(...ASTRE_DU_JOUR.direction).normalize();

// L'AIR, et pas un brouillard. Un brouillard linéaire pose la même teinte à la même
// distance dans toutes les directions : un calque gris sur l'image. L'air est plus dense
// en bas qu'en haut, et ce qu'il ajoute à une chose lointaine est le ciel qu'on voit
// derrière elle. Chaque fragment reçoit donc l'épaisseur d'air traversée depuis l'œil —
// une densité qui décroît en exponentielle avec la hauteur, intégrée le long du rayon —,
// et ce qu'elle cache se remplace par le dôme VU dans la direction regardée.
//
// `densite` est celle du dallage de l'Azara (y = 0), par mètre : 0,0008 laisse 95 % d'un mur
// à soixante mètres. À 0,004 — une brume, trente fois l'air d'un jour clair — la cour
// tournait au laiteux dès qu'on regardait vers le soleil : une photographie prise par beau
// temps garde la cour nette et ne voile que le lointain, que `lointain` épaissit.
// `epaisseur` est la hauteur où l'air a perdu les deux tiers de sa densité : vu d'en haut,
// le pied des portiques se voile plus que leur faîte. `effacement` finit le travail avant que
// la caméra ne coupe à 6 km : un bord tranché net sur le ciel se lirait en décor.
//
// Le voile n'a pas la même couleur des deux côtés du ciel. La brume diffuse vers l'avant :
// regardée dans l'axe du soleil elle est plus claire et ambrée, dos à lui plus froide que
// le ciel qui la nourrit. Cet écart ne vaut que pour l'air proche et s'éteint au loin, où
// le voile rejoint le dôme exactement : c'est ce qui fond l'horizon au lieu d'y tracer
// une ligne.
// `lointain` : passé `pres` mètres, l'épaisseur croît `lointain` fois moins vite. Le Heikhal
// vu de la place du Kotel, vingt-cinq mètres plus bas dans un air plus dense, en garde son relief.
const AIR = { densite: 8e-4, epaisseur: 110, effacement: [48000, 60000], pres: 150, lointain: 0.25, aLHorizon: { depuis: 3000, densite: 4e-5 },
              froid: [0.90, 0.94, 1.06], chaud: [1.20, 1.08, 0.92] };

// Les nuages n'existent que sur le dôme VU : `couverture` 0..1, `lumiere` la face tournée vers l'astre, `ombre` l'autre, `argent` le liseré.
const SANS_NUAGE = { couverture: 0, lumiere: 0x000000, ombre: 0x000000, argent: 0x000000 };
const VU = { haut: CIEL.haut, bas: CIEL.bas, sol: CIEL.sol, ambiance: 1.0,
             soleil: 2.2, etendue: 7e-5, horizon: CIEL.horizon, halo: HALO_DU_SOLEIL, etoiles: 0, rayons: 1,
             nuages: { couverture: 0.62, lumiere: 0xfff3e2, ombre: 0x8aa2c4, argent: 0xffe2b0 } };
// Le dôme ÉCLAIRANT tient trois réglages que la scène ne sait pas calculer seule.
//
// `ambiance` pèse sur le dégradé et jamais sur le disque : c'est le rapport du soleil à
// ce qui n'en vient pas, et sur une face horizontale il était renversé. Une dalle au
// soleil ne devait qu'un cinquième de sa clarté au soleil et quatre cinquièmes au ciel
// — mesurée à 1,13 fois l'ombre voisine, quand une cour de Jérusalem en rend deux et
// demie. C'est ce rapport-là, et pas la teinte, qui donnait le chantier : une ombre
// qu'on ne voit pas est une scène sans soleil, donc sans heure et sans relief.
//
// `haut` n'est pas le bleu du ciel. Sous un soleil de 20°, une face horizontale ne
// reçoit du soleil qu'un tiers de ce qu'en prend un parement : c'est le zénith qui
// décide de la couleur du dallage, et à 0x8fa5bd il en faisait du béton — un chroma
// mesuré à 1/255, du côté froid du gris, sur la moitié basse de chaque cadre. Il n'est
// pas neutre pour autant : une dalle à l'ombre, dans une cour dont les murs sont au
// soleil, reçoit d'eux un rebond chaud qu'aucune passe ne calcule ici, et sans lui elle
// retombe en béton une seconde fois. Le bleu, lui, reste au dôme qu'on VOIT.
//
// `sol` est le rebond du dallage, et rien d'autre : il suit le dallage quand il change.
// Il a porté 0xc9b795 quand la cour était ocre, puis 0xc4bcae le temps qu'elle soit
// grise ; le rovad est revenu dans le meleke des murs (MAT_SOL), son rebond avec.
const ECLAIRANT = { haut: 0xb2aa9c, bas: 0xe0d9c9, sol: 0xcdc0a8, ambiance: 0.45,
                    soleil: 3.5, etendue: 1.6e-3, horizon: 26.0, halo: HALO_DU_SOLEIL, etoiles: 0 };

// La nuit après le premier jour de Souccot (Soucca 5:2) : le 16 Tishri, la lune est pleine et
// se lève à l'est au coucher du soleil. Elle prend donc la place du soleil du matin, disque compris.
const VU_NUIT = { haut: 0x0a1222, bas: 0x1a2436, sol: 0x121212, ambiance: 1.0,
                  soleil: 1.4, etendue: 7e-5, horizon: 6.0, halo: [0.05, 0.06, 0.08], etoiles: 0.8, rayons: 0.25,
                  nuages: { couverture: 0.35, lumiere: 0x1a2440, ombre: 0x060b16, argent: 0x6a7ca0 } };
const ECLAIRANT_NUIT = { haut: 0x1e2636, bas: 0x262e3c, sol: 0x2a2620, ambiance: 0.45,
                         soleil: 0.25, etendue: 1.6e-3, horizon: 26.0, halo: [0.02, 0.02, 0.03], etoiles: 0 };
// Avant l'aube d'un jour quelconque : sans lune, la phase n'en étant pas connue.
const VU_AVANT_L_AUBE = { haut: 0x04070e, bas: 0x0a101c, sol: 0x0a0a0a, ambiance: 1.0,
                          soleil: 0, etendue: 7e-5, horizon: 6.0, halo: [0, 0, 0], etoiles: 1.0, rayons: 0, nuages: SANS_NUAGE };
const ECLAIRANT_AVANT_L_AUBE = { haut: 0x0e121a, bas: 0x12161e, sol: 0x14120e, ambiance: 0.45,
                                 soleil: 0, etendue: 1.6e-3, horizon: 26.0, halo: [0, 0, 0], etoiles: 0 };
// « הֵאִיר פְּנֵי כָל הַמִּזְרָח » (Tamid 3:2) : l'est s'éclaire, le soleil n'est pas levé.
const VU_AUBE = { haut: 0x1c2a44, bas: 0x6e7688, sol: 0x2a2826, ambiance: 1.0,
                  soleil: 0, etendue: 7e-5, horizon: 6.0, halo: [0.55, 0.36, 0.20], etoiles: 0.15, rayons: 0,
                  nuages: { couverture: 0.55, lumiere: 0x9a7c82, ombre: 0x2c3450, argent: 0xc88c68 } };
const ECLAIRANT_AUBE = { haut: 0x3a4152, bas: 0x565c68, sol: 0x4a463e, ambiance: 0.45,
                         soleil: 0, etendue: 1.6e-3, horizon: 26.0, halo: [0.30, 0.20, 0.12], etoiles: 0 };
// Au chant du coq du 16 Tishri (Soucca 5:4), la même lune pleine se couche à l'ouest.
const LUNE_COUCHANTE = new THREE.Vector3(-150, 35, -20).normalize();
// La lumière de chaque moment qu'un parcours demande. La nuit est celle de Sim'hat Beit HaSho'éva
// (Soucca 5:2) : le 16 Tishri, la lune pleine se lève à l'est, là où la visite pose son soleil du matin.
// La lumière cuite est celle du ciel de jour : la nuit n'en garde que ce que la lune en laisse.
// Avant l'aube, sans lune, et à l'aube, sans soleil, l'astre n'est plus que la lueur de l'est.
// `feu` : le feu de l'autel, qui brûle toute la nuit (Vayikra 6:2) et que le jour noie.
// `lueurs` : la part de ce que l'objectif et l'air ajoutent au feu dans le noir (escarbilles, air rougi, halo rouge, teintes de nuit).
// `projecteurs` : ceux de la place du Kotel d'aujourd'hui, allumés tant que le soleil n'est pas levé.
const LUMIERES_DE_NUIT = { astre: { couleur: 0xa9bde0, intensite: 0.35 }, appoint: 0, ciel: 0.008, cuite: 0.05, shoeva: true, feu: true, projecteurs: true, lueurs: 1 };
// `chaleurCuite` : sous l'étalonnage d'un profil, ce que la lumière cuite du jour reprend en clarté, à peine en chaleur. Sous le soleil du matin, à (1,29 1,28 1,24), l'ombre portée se remplissait jusqu'au gris : un quart du surplus reste.
const CIELS = {
  jour: { vu: VU, eclairant: ECLAIRANT,
          lumieres: { astre: { couleur: ASTRE_DU_JOUR.couleur, intensite: ASTRE_DU_JOUR.intensite }, appoint: 0.12, ciel: 0.16, cuite: 1, shoeva: false, feu: false, projecteurs: false, lueurs: 0,
                      chaleurCuite: [1.07, 1.07, 1.06] } },
  nuit: { vu: VU_NUIT, eclairant: ECLAIRANT_NUIT, lumieres: LUMIERES_DE_NUIT },
  fin_de_nuit: { vu: VU_NUIT, eclairant: ECLAIRANT_NUIT, astre: LUNE_COUCHANTE, lumieres: LUMIERES_DE_NUIT },
  avant_l_aube: { vu: VU_AVANT_L_AUBE, eclairant: ECLAIRANT_AVANT_L_AUBE,
                  lumieres: { astre: { couleur: 0xa9bde0, intensite: 0 }, appoint: 0, ciel: 0.05, cuite: 0.12, shoeva: false, feu: true, projecteurs: true, lueurs: 1 } },
  aube: { vu: VU_AUBE, eclairant: ECLAIRANT_AUBE,
          lumieres: { astre: { couleur: 0xb4c0d8, intensite: 0.6 }, appoint: 0.03, ciel: 0.05, cuite: 0.25, shoeva: false, feu: true, projecteurs: true, lueurs: 0.6 } },
};

// Le dégradé des deux dômes, et le ciel que l'air ajoute à ce qu'il éloigne.
const DEGRADE = /* glsl */`
  // Trois portées : la moitié du ciel se réchauffe vers le soleil, le halo se
  // resserre autour, le disque tient dans son étendue.
  vec3 aureole(float s, vec3 halo){ return halo * (0.10 * pow(s, 4.0) + 0.45 * pow(s, 160.0)); }
  vec3 degradeCiel(float h, float s, vec3 haut, vec3 bas, vec3 sol, float ambiance, float horizon, vec3 halo){
    vec3 c = ambiance * (h > 0.0 ? mix(bas, haut, pow(h, 0.55))
                                 : mix(bas, sol, min(-h * horizon, 1.0)));
    return c + aureole(s, halo);
  }`;

// Le plan haut où le dôme projette ses nuages : la perspective y resserre le motif vers l'horizon.
const PLAN_DES_NUAGES = { hauteur: 0.10, echelle: 0.55 };
const DEMI_CHAMP = PLAN_DES_NUAGES.echelle / PLAN_DES_NUAGES.hauteur;

// Les deux bruits des nuages, le voile et les cirrus, cuits une fois sur ce plan : quarante bruits par pixel de ciel, que le dôme ne paie plus à chaque image.
const CHAMP_DES_NUAGES = /* glsl */`
  varying vec2 vUv;
  float hash2(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float bruit2(vec2 p){
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash2(i), hash2(i + vec2(1.0, 0.0)), f.x),
               mix(hash2(i + vec2(0.0, 1.0)), hash2(i + vec2(1.0, 1.0)), f.x), f.y);
  }
  float fractal(vec2 p){
    float a = 0.5, t = 0.0;
    for (int k = 0; k < 5; k++) { t += a * bruit2(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
    return t;
  }
  void main(){
    vec2 p = (vUv * 2.0 - 1.0) * ${DEMI_CHAMP.toFixed(3)};
    vec2 q = p + 1.7 * vec2(fractal(p * 0.6 + 5.3), fractal(p * 0.6 + 1.9));
    gl_FragColor = vec4(fractal(q * 0.9), fractal(vec2(q.x * 0.28, q.y * 1.9) + 11.0), 0.0, 1.0);
  }`;

// Le nuage se lit dans le champ cuit, et s'éclaire en relisant ce champ un cran vers l'astre.
const NUAGES = /* glsl */`
  uniform sampler2D champNuages;
  uniform vec3 nuageLumiere, nuageOmbre, nuageArgent;
  uniform float couverture;
  float epaisseurNuage(vec2 p){
    vec2 champ = texture2D(champNuages, p / ${(2 * DEMI_CHAMP).toFixed(3)} + 0.5).rg;
    float seuil = 0.78 - 0.5 * couverture;
    return clamp(smoothstep(seuil, seuil + 0.30, champ.r)
               + 0.55 * smoothstep(seuil + 0.02, seuil + 0.32, champ.g) * (1.0 - couverture * 0.4), 0.0, 1.0);
  }
  vec3 nuager(vec3 ciel, vec3 d, vec3 astre){
    float h = max(d.y, 0.0);
    vec2 p = d.xz / (h + ${PLAN_DES_NUAGES.hauteur.toFixed(3)}) * ${PLAN_DES_NUAGES.echelle.toFixed(3)};
    float epais = epaisseurNuage(p);
    float derriere = epaisseurNuage(p + normalize(astre.xz + 1e-4) * 0.12);
    float eclaire = clamp(0.55 + 2.2 * (epais - derriere), 0.0, 1.0);
    vec3 corps = mix(nuageOmbre, nuageLumiere, eclaire)
               + nuageArgent * pow(max(dot(d, astre), 0.0), 10.0) * (1.0 - epais * 0.6) * 0.6;
    float opacite = epais * (0.55 + 0.45 * smoothstep(0.0, 0.5, h)) * smoothstep(0.0, 0.07, h) * step(1e-3, couverture);
    return mix(ciel, corps, opacite);
  }`;

let champCuit = null;
// À refaire après une perte de contexte, qui vide la cible.
export function cuireLesNuages(renderer) {
  champCuit ??= new THREE.WebGLRenderTarget(PROFIL.textures.nuages, PROFIL.textures.nuages, {
    type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const plan = new FullScreenQuad(new THREE.ShaderMaterial({
    vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }",
    fragmentShader: CHAMP_DES_NUAGES,
  }));
  const cible = renderer.getRenderTarget();
  renderer.setRenderTarget(champCuit);
  plan.render(renderer);
  renderer.setRenderTarget(cible);
  plan.material.dispose();
  plan.dispose();
  return champCuit.texture;
}

const COULEURS = new Set(["haut", "bas", "sol", "lumiere", "ombre", "argent", "couleur"]);
const enCouleurs = (reglage) => Object.fromEntries(Object.entries(reglage).map(([cle, valeur]) => [cle,
  COULEURS.has(cle) ? new THREE.Color(valeur) : valeur?.constructor === Object ? enCouleurs(valeur) : valeur]));

// Un ciel : les teintes des deux dômes, les lumières, et quatre directions. `astre` porte le disque et son halo,
// `versLumiere` l'ombre portée, `dirLueur` la lueur du soleil sous l'horizon, `dirNuage` ce qui éclaire les nuages.
const cielsNommes = new Map();
export function cielDu(moment) {
  if (!cielsNommes.has(moment)) {
    const { vu, eclairant, lumieres, astre = SOLEIL } = CIELS[moment];
    cielsNommes.set(moment, {
      vu: { lueur: [0, 0, 0], ...enCouleurs(vu) },
      eclairant: { lueur: [0, 0, 0], ...enCouleurs(eclairant) },
      lumieres: { chaleurCuite: [1, 1, 1], ...enCouleurs(lumieres) },
      astre, versLumiere: astre, dirLueur: astre, dirNuage: astre,
    });
  }
  return cielsNommes.get(moment);
}

// L'heure du curseur. Le soleil se lève plein est à six heures et sa course passe par SOLEIL : c'est sous lui
// que la lumière a été cuite, le seul point du jour où elle est juste. Ailleurs elle ne suit que sa hauteur
// (`partDeLaCuisson`) et ne tourne pas avec lui : le rebond reste où le soleil du matin l'a posé. La lune est
// pleine, à l'opposé du soleil, comme le 16 Tishri : douze heures après HEURE_DU_JOUR, elle est là où la nuit la pose.
const EST = new THREE.Vector3(1, 0, 0);
const MONTEE = new THREE.Vector3(0, SOLEIL.y, SOLEIL.z).normalize();
const HEURE_DU_JOUR = 6 + (12 * Math.acos(SOLEIL.x)) / Math.PI;
const soleilA = (heure) => {
  const angle = ((heure - 6) / 12) * Math.PI;
  return EST.clone().multiplyScalar(Math.cos(angle)).addScaledVector(MONTEE, Math.sin(angle));
};
// Où le curseur se pose quand un parcours impose son moment.
const HEURES_DES_MOMENTS = { jour: HEURE_DU_JOUR, nuit: HEURE_DU_JOUR + 12, avant_l_aube: 4.5, fin_de_nuit: 5, aube: 5.25 };
export const heureDu = (moment) => (typeof moment === "number" ? moment : HEURES_DES_MOMENTS[moment]);

// Les moments qui jalonnent la journée ; entre deux, le ciel passe de l'un à l'autre.
const JALONS = [[4.25, "nuit"], [5.25, "aube"], [6.75, "jour"], [17.25, "jour"], [18.75, "aube"], [19.75, "nuit"]];
// L'astre passe de la lune au soleil là où le ciel n'a plus rien de la nuit ni du jour : ni disque ni halo n'y sautent.
const LEVER = JALONS[1][0], COUCHER = JALONS[4][0];
// À la cuisson, le ciel pose au sol le quart de ce qu'y pose le soleil (CIEL de beit_hamikdash_occlusion.py).
const CIEL_SUR_SOLEIL = 0.25;
const partDeLaCuisson = (hauteur) => (CIEL_SUR_SOLEIL * SOLEIL.y + Math.max(hauteur, 0)) / ((1 + CIEL_SUR_SOLEIL) * SOLEIL.y);
const SOLEIL_RASANT = new THREE.Color(0xffa868);
// Plus rasante, l'ombre d'un mur traverserait toute la cour : la lumière qui la porte ne descend pas sous dix degrés.
const HAUTEUR_MIN = Math.sin(THREE.MathUtils.degToRad(10));
const ecart = (a, b) => Math.min(Math.abs(a - b), 24 - Math.abs(a - b));
const { smoothstep } = THREE.MathUtils;

function releve(astre) {
  if (astre.y >= HAUTEUR_MIN) return astre;
  return new THREE.Vector3(astre.x, 0, astre.z).setLength(Math.sqrt(1 - HAUTEUR_MIN * HAUTEUR_MIN)).setY(HAUTEUR_MIN);
}

function sousLAstre(moment, hauteur, rougit) {
  const { vu, eclairant, lumieres } = cielDu(moment);
  const part = partDeLaCuisson(hauteur);
  const couleur = rougit ? lumieres.astre.couleur.clone().lerp(SOLEIL_RASANT, 1 - smoothstep(hauteur, 0.05, 0.45)) : lumieres.astre.couleur;
  return { vu, eclairant, lumieres: { ...lumieres, cuite: lumieres.cuite * part, ciel: lumieres.ciel * part, appoint: lumieres.appoint * part,
                                      astre: { couleur, intensite: lumieres.astre.intensite * smoothstep(hauteur, 0, 0.2) } } };
}

// À l'aube, la lueur de l'est n'est pas un halo de l'astre : elle suit le soleil sous l'horizon.
function aLAube() {
  const { vu, eclairant, lumieres } = cielDu("aube");
  return { vu: { ...vu, halo: [0, 0, 0], lueur: vu.halo }, eclairant: { ...eclairant, halo: [0, 0, 0], lueur: eclairant.halo }, lumieres };
}

function melange(a, b, t) {
  if (typeof a === "number") return a + (b - a) * t;
  if (typeof a === "boolean") return t < 0.5 ? a : b;
  if (a instanceof THREE.Color) return a.clone().lerp(b, t);
  if (Array.isArray(a)) return a.map((x, i) => x + (b[i] - x) * t);
  return Object.fromEntries(Object.keys(a).map((cle) => [cle, melange(a[cle], b[cle], t)]));
}

export function cielA(heure) {
  const h = ((heure % 24) + 24) % 24;
  const soleil = soleilA(h), lune = soleil.clone().negate();
  const jalon = (moment) => ({ jour: () => sousLAstre("jour", soleil.y, true), nuit: () => sousLAstre("nuit", lune.y, false), aube: aLAube })[moment]();
  const jalons = [[JALONS.at(-1)[0] - 24, JALONS.at(-1)[1]], ...JALONS, [JALONS[0][0] + 24, JALONS[0][1]]];
  const i = jalons.findLastIndex(([debut]) => debut <= h);
  const [[debut, avant], [fin, apres]] = [jalons[i], jalons[i + 1]];
  const ciel = melange(jalon(avant), jalon(apres), smoothstep(h, debut, fin));
  // Le soleil prend la place de la lune sans que l'ombre portée ne saute : la lumière s'éteint au passage.
  ciel.lumieres.astre.intensite *= smoothstep(Math.min(ecart(h, LEVER), ecart(h, COUCHER)), 0, 0.35);
  const astre = h >= LEVER && h < COUCHER ? soleil : lune;
  const nuitTombee = h <= JALONS[0][0] || h >= JALONS.at(-1)[0];
  return { ...ciel, astre, versLumiere: releve(astre), dirLueur: soleil, dirNuage: nuitTombee ? lune : soleil };
}

function dome(rayon, teintes, ciel) {
  const { nuages } = teintes;
  const coupole = new THREE.Mesh(
    new THREE.SphereGeometry(rayon, 64, 32),
    new THREE.ShaderMaterial({
      side: THREE.BackSide, depthWrite: false, fog: false,
      defines: nuages ? { NUAGES: "" } : {},
      uniforms: { hautCiel: { value: new THREE.Color() },
                  basCiel: { value: new THREE.Color() },
                  solCiel: { value: new THREE.Color() },
                  dirSoleil: { value: null },
                  dirLueur: { value: null },
                  dirNuage: { value: null },
                  ambiance: { value: 0 },
                  soleil: { value: 0 },
                  etendue: { value: 0 },
                  horizon: { value: 0 },
                  halo: { value: new THREE.Vector3() },
                  lueur: { value: new THREE.Vector3() },
                  etoiles: { value: 0 },
                  ...(nuages && { champNuages: { value: null },
                                  couverture: { value: 0 },
                                  nuageLumiere: { value: new THREE.Color() },
                                  nuageOmbre: { value: new THREE.Color() },
                                  nuageArgent: { value: new THREE.Color() } }) },
      vertexShader: /* glsl */`
        varying vec3 vD;
        void main(){ vD = position;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: /* glsl */`
        uniform vec3 hautCiel, basCiel, solCiel, dirSoleil, dirLueur, dirNuage;
        uniform vec3 halo, lueur;
        uniform float ambiance, soleil, etendue, horizon, etoiles;
        varying vec3 vD;
        ${DEGRADE}
        #ifdef NUAGES
        ${NUAGES}
        #endif
        void main(){
          vec3 d = normalize(vD);
          float s = max(dot(d, dirSoleil), 0.0);
          vec3 c = degradeCiel(d.y, s, hautCiel, basCiel, solCiel, ambiance, horizon, halo)
                 + aureole(max(dot(d, dirLueur), 0.0), lueur);
          #ifdef NUAGES
            c = nuager(c, d, dirNuage);
          #endif
          c += vec3(1.00, 0.95, 0.86) * soleil
             * smoothstep(1.0 - etendue, 1.0 - 0.3 * etendue, s);
          vec3 q = d * 420.0;
          float tirage = fract(sin(dot(floor(q), vec3(127.1, 311.7, 74.7))) * 43758.5453);
          float etoile = max(tirage - 0.996, 0.0) * 250.0 * smoothstep(0.35, 0.0, length(fract(q) - 0.5));
          c += etoiles * etoile * smoothstep(0.0, 0.2, d.y) * vec3(0.85, 0.92, 1.0);
          gl_FragColor = vec4(c, 1.0);
        }`,
    }));
  peindre(coupole, teintes, ciel);
  return coupole;
}

function peindre(coupole, teintes, ciel) {
  const { uniforms } = coupole.material;
  for (const cle of ["haut", "bas", "sol"]) uniforms[`${cle}Ciel`].value.set(teintes[cle]);
  for (const cle of ["ambiance", "soleil", "etendue", "horizon", "etoiles"]) uniforms[cle].value = teintes[cle];
  uniforms.halo.value.set(...teintes.halo);
  uniforms.lueur.value.set(...teintes.lueur);
  uniforms.dirSoleil.value = ciel.astre;
  uniforms.dirLueur.value = ciel.dirLueur;
  uniforms.dirNuage.value = ciel.dirNuage;
  const { nuages } = teintes;
  if (!nuages) return;
  uniforms.couverture.value = nuages.couverture;
  uniforms.nuageLumiere.value.set(nuages.lumiere);
  uniforms.nuageOmbre.value.set(nuages.ombre);
  uniforms.nuageArgent.value.set(nuages.argent);
}

export function domeVu(renderer, rayon) {
  const jour = cielDu("jour");
  const m = dome(rayon, jour.vu, jour);
  m.material.uniforms.champNuages.value = cuireLesNuages(renderer);
  m.frustumCulled = false;
  return m;
}

// Un seul filtre, gardé : jeté après usage, ses nuanceurs se recompilaient au suivant, page figée.
let filtre = null;
export function filtrePMREM(renderer) {
  if (filtre) return filtre;
  filtre = new THREE.PMREMGenerator(renderer);
  // Compilé pour une cible et non pour l'écran, dont l'espace de couleur entre dans la clé du nuanceur.
  const cible = renderer.getRenderTarget(), tampon = new THREE.WebGLRenderTarget(1, 1);
  renderer.setRenderTarget(tampon);
  filtre.compileCubemapShader();
  renderer.setRenderTarget(cible);
  tampon.dispose();
  return filtre;
}

// Un seul dôme éclairant, repeint à chaque ciel : en refaire un par heure du curseur laissait ses tampons au GPU.
const sceneEclairante = new THREE.Scene();
// Caché par la coupole : sans fond, PMREM peint le sien d'une matière neuve à chaque appel, un nuanceur compilé par cran du curseur.
sceneEclairante.background = Object.assign(new THREE.DataTexture(new Uint8Array(4), 1, 1), { needsUpdate: true });
let coupoleEclairante = null;
export function environnement(renderer, ciel) {
  if (coupoleEclairante) peindre(coupoleEclairante, ciel.eclairant, ciel);
  else sceneEclairante.add(coupoleEclairante = dome(20, ciel.eclairant, ciel));
  return filtrePMREM(renderer).fromScene(sceneEclairante, 0.04, 0.1, 200);
}

export const peindreDome = (domeVu, ciel) => peindre(domeVu, ciel.vu, ciel);

// Le voile est tiré du ciel de jour ; la couleur de la brume le ramène à celui du moment.
export function teinterAir(brume, ciel) {
  const jour = new THREE.Color(VU.bas), voulu = ciel.vu.bas;
  brume.color.setRGB(voulu.r / jour.r, voulu.g / jour.g, voulu.b / jour.b);
}

const litteral = (c) => `vec3(${c.map((x) => x.toFixed(4)).join(", ")})`;

// La brume de three remplacée à la source : toute matière qui la reçoit — pierre, or,
// étoffes, figurants — passe par le même air, et `scene.fog = null` l'éteint encore.
// Le rayon vient de la position vue, que toute matière écrit, skinnée ou non.
export function brumer(scene) {
  const teinte = (hex) => litteral(new THREE.Color(hex).toArray());
  Object.assign(THREE.ShaderChunk, {
    fog_pars_vertex: "#ifdef USE_FOG\nvarying vec3 vRayonAir;\n#endif",
    fog_vertex: "#ifdef USE_FOG\nvRayonAir = mvPosition.xyz * mat3(viewMatrix);\n#endif",
    fog_pars_fragment: /* glsl */`
      #ifdef USE_FOG
        uniform float fogDensity;
        uniform vec3 fogColor;
        varying vec3 vRayonAir;
        ${DEGRADE}
        vec3 voiler(vec3 couleur, vec3 rayon){
          float longueur = length(rayon);
          vec3 d = rayon / max(longueur, 1e-4);
          // Moyenne de e^(-y/H) le long du rayon : (1 - e^-m)/m avec m = Δy/H, 1 - m/2 à plat.
          // Au loin l'air s'étage : sans quoi la mer Morte, onze cents mètres plus bas, se perdait dans une brume sans fond.
          float m = rayon.y / max(1.0, longueur / ${AIR.aLHorizon.depuis.toFixed(1)}) / ${AIR.epaisseur.toFixed(1)};
          float moyenne = abs(m) > 1e-3 ? (1.0 - exp(-m)) / m : 1.0 - 0.5 * m;
          float traversee = min(longueur, ${AIR.pres.toFixed(1)}) + clamp(longueur - ${AIR.pres.toFixed(1)}, 0.0, ${(AIR.aLHorizon.depuis - AIR.pres).toFixed(1)}) * ${AIR.lointain.toFixed(3)};
          float epaisseur = fogDensity * exp(-cameraPosition.y / ${AIR.epaisseur.toFixed(1)}) * traversee * moyenne
            + max(longueur - ${AIR.aLHorizon.depuis.toFixed(1)}, 0.0) * ${AIR.aLHorizon.densite.toExponential(2)};
          float transmis = exp(-epaisseur)
            * (1.0 - smoothstep(${AIR.effacement[0].toFixed(1)}, ${AIR.effacement[1].toFixed(1)}, longueur));
          float versSoleil = dot(d, ${litteral(SOLEIL.toArray())});
          vec3 ciel = fogColor * degradeCiel(d.y, max(versSoleil, 0.0), ${teinte(VU.haut)}, ${teinte(VU.bas)},
                                 ${teinte(VU.sol)}, ${VU.ambiance.toFixed(3)}, ${VU.horizon.toFixed(3)}, ${litteral(VU.halo)});
          float cote = versSoleil * 0.5 + 0.5;
          vec3 air = mix(${litteral(AIR.froid)}, ${litteral(AIR.chaud)}, cote * cote);
          return mix(ciel * mix(vec3(1.0), air, transmis), couleur, transmis);
        }
      #endif`,
    fog_fragment: "#ifdef USE_FOG\ngl_FragColor.rgb = voiler(gl_FragColor.rgb, vRayonAir);\n#endif",
  });
  scene.fog = new THREE.FogExp2(0xffffff, AIR.densite);
  return scene.fog;
}
