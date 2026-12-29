/**
 * Matières procédurales, lues en coordonnées de MONDE.
 *
 * Le blockout définit ses matières comme des arbres de nœuds Blender branchés sur
 * `Geometry > Position` : un mur percé est fait de cinq boîtes, et des coordonnées
 * d'objet y recadreraient la pierre cinq fois. glTF ne transporte pas de nœuds, et
 * l'export n'en garde que la couleur de base — d'où ces volumes uniformément gris.
 *
 * Ce fichier remet le relief là où il était, avec les mêmes entrées : la position du
 * point dans le monde, et rien d'autre. Aucune UV dépliée — les maillages n'en ont
 * pas. Les assises d'une ama, leur alternance et leur grain sont donc calculés ici
 * comme ils l'étaient dans Blender, et se poursuivent d'un objet au suivant sans saut
 * de motif. Les deux images qui s'y ajoutent sont des cartes de hauteur écrites par
 * les scripts, pas des peintures : le motif de la parokhet, lu en position de monde,
 * et les gravures des parois, que leurs plaques visent par des UV que le blockout
 * a calculées.
 */
import * as THREE from "three";
import { PROFIL } from "./qualite.js";
import { LAMPE_SANS_OMBRE, OMBRE_LOINTAINE, assemblage } from "./ombres.js";
import { LECTURE_DU_REFLET, REFLET } from "./reflet_du_dallage.js";
import { sommetsDansLeMonde } from "./sommets_du_monde.js";
import { AMA, APPAREIL, MARTELAGE, MIZBEACH } from "./partage.js";

// Les cotes du blockout dans le GLSL, qui ne convertit pas un entier en flottant.
const flottant = (x) => (Number.isInteger(x) ? x.toFixed(1) : String(x));
const vecteur = (v) => `vec${v.length}(${v.map(flottant).join(", ")})`;
const finitionGlsl = (f) => `Finition(${[f.pas, f.lit, f.force, f.couche, f.fin, f.strie, f.relief, f.lustre].map(flottant).join(", ")})`;
// Un dégradé adouci entre des teintes [place, couleur], celui du ColorRamp « Ease » de Blender.
const degradeGlsl = (teintes) => [`vec3 couleur = ${vecteur(teintes[0][1])};`,
  ...teintes.slice(1).map(([place, couleur], k) => `couleur = mix(couleur, ${vecteur(couleur)}, smoothstep(${flottant(teintes[k][0])}, ${flottant(place)}, f));`),
  "return couleur;"].join("\n  ");
const maarakha = ([x, z, demiCote]) => `vec3(${flottant(x)} * AMA, ${flottant(z)} * AMA, ${flottant(demiCote)})`;

// Familles : le nom de la matière exportée décide du traitement.
const LISSE = 0, PIERRE = 1, MARBRE = 2, METAL = 3, BOIS = 4, ETOFFE = 5, EAU = 6, ENDUIT = 7, SUIE = 8,
      MARBRE_HERODE = 9, TAMBOUR = 10, MAISON = 11, BRAISE = 12, DALLE = 13, MURAILLE = 14, ROCHE = 15,
      LAMBRIS = 16, MIKSHE = 17, CHAUX = 18, KOTEL_HERODIEN = 19, KOTEL_OMEYYADE = 20, KOTEL_MAMELOUK = 21,
      DALLE_KOTEL = 22, DALLE_DE_PRIERE = 23, LUMINAIRE = 24, BUCHE = 25, MONOLITHE = 26;
// Les seuls volumes qu'on regarde des deux côtés : on les traverse, et une étoffe
// n'a pas d'endroit. Tout le reste du blockout est une boîte fermée.
export const ETOFFES = new Set(["Parokhet_tissee", "Lin_blanc", "Tekhelet_meil",
  "Figure_Lin", "Figure_Laine", "Figure_Velours", "Figure_Kutonet", "Figure_Kutonet_Ceinte", "Figure_Robe", "Figure_Robe_Royale", "Figure_Voile", "Figure_Meil",
  "Figure_Ephod", "Toile_blanche", "Drapeau_blanc", "Drapeau_bleu", "Caprier", "Caprier_sec", "Palme"]);
// Les matières dont le grain passe par `temperance` : la pierre et le marbre.
const MINERAUX = new Set([PIERRE, MARBRE, MARBRE_HERODE, TAMBOUR, MONOLITHE, MAISON, DALLE, DALLE_KOTEL, DALLE_DE_PRIERE, MURAILLE, ROCHE,
                          KOTEL_HERODIEN, KOTEL_OMEYYADE, KOTEL_MAMELOUK]);
// Celles dont le fil suit chaque pièce, que l'export oriente.
const BOISEES = new Set([BOIS, LAMBRIS, BUCHE]);
// Celles dont les joints se calent sur les arêtes de chaque face, aux profils `assises`.
// Le marbre d'Hérode aussi : en coordonnée monde, un lit tombait à y = 0 et cernait le pied du Beit d'un trait noir.
const CALEES = new Set([PIERRE, MURAILLE, MARBRE_HERODE]);
// Ce que la pierre de taille reçoit du dallage ensoleillé en plus de la carte cuite : à 1, une paroi à l'ombre restait grise, quand un calcaire de Jérusalem en plein jour s'éclaire de sa cour.
// Dehors, les angles et le pied des murs ne tombent pas sous cette part du ciel ouvert : la cour blanche les éclaire de partout.
const PLANCHER_DU_CALCAIRE = 1.1;
// La carte cuite porte déjà les rebonds de Cycles : à 1,44 1,52 1,72, la cour les comptait deux fois et le mur de meleke
// sortait 13 L plus clair que sa référence Cycles. La moitié du surplus garde la crème de l'ombre (banc realisme, étape 2).
const REBOND_DU_CALCAIRE = new Map([[PIERRE, [1.22, 1.26, 1.36]], [DALLE, [1.38, 1.4, 1.45]]]);
// Celles qui gardent leur appareil au profil sobre : les murs, les sols, le marbre du Beit, l'or, et l'étoffe pour les keruvim de la Parokhet.
const ESSENTIELLES = new Set([PIERRE, DALLE, MARBRE_HERODE, METAL, ETOFFE]);
// Le dôme éclairant est beige et désaturé : à 1, l'or au soleil n'en reflétait qu'un gris-vert.
const REFLET_DU_METAL = 1.6;
// Ce que reflète la sonde d'une cour : ses métaux. Le dallage s'en tient au miroir, ou au ciel : prise au centre, la sonde
// ne sait pas ce qu'une dalle a vraiment en face d'elle, et le sol se tachait de l'or et du rouge vus par la porte.
export const refleteSaCour = (materiau) => [METAL, MIKSHE].includes(FAMILLES[materiau.name.replace(/_grave$/, "")]);
// Hauteur du tampon d'image en pixels, tenue à jour par visite.js.
export const HAUTEUR_IMAGE = { value: 1 };
// Ce que l'étalonnage du profil rend à la lumière cuite du jour, en clarté et en chaleur.
export const TEINTE_CUITE = { value: new THREE.Color(1, 1, 1) };
// La part de la lumière cuite au ciel de jour que le moment garde.
export const CUITE_DU_MOMENT = { value: 1 };
// Le foyer de l'autel (xyz) et ce que la cour blanche en renvoie (w), rapporté à la part de lumière cuite que le moment garde :
// sans ce retour, tout ce que le brasier n'éclairait pas de face restait d'un noir plein à dix mètres de lui.
export const REBOND_DU_FEU = { value: new THREE.Vector4() };
export const RETOUR_DU_FEU = /* glsl */`
uniform float uCuite;
uniform vec4 uRebondDuFeu;
vec3 retourDuFeu(vec3 monde){
  const float PORTEE = 13.0;
  vec3 d = monde - uRebondDuFeu.xyz;
  return uRebondDuFeu.w * vec3(1.0, 0.44, 0.17) / pow(1.0 + dot(d, d) / (PORTEE * PORTEE), 1.5);
}`;
// La part du plancher et du rebond du calcaire : à plein, sous le soleil du matin, les marches et la cour à l'ombre remontaient au gris laiteux. Le banc la dose.
export const PART_DU_CALCAIRE = { value: 0.65 };
// xyz : la lampe unique qui tient lieu des sept mèches ; w : le carré, retenu, de leur largeur.
export const ETENDUE_DE_LA_MENORA = { value: new THREE.Vector4() };
// Exposition du tonemapping à ciel ouvert, et celle du moment, que visite.js tient à jour à mesure que l'œil s'adapte.
export const EXPOSITION_DEHORS = 0.80 * (PROFIL.etalonnage?.exposition ?? 1);
export const EXPOSITION = { value: EXPOSITION_DEHORS };
// Ce que l'œil habitué à la lumière d'une salle rend à chaque couleur.
export const BLANC = { value: new THREE.Vector3(1, 1, 1) };
// La courbe de l'écran : PBR Neutral de Khronos, l'épaule plus longue. ACES rendait le ciel et le bronze gris et jaunissait les blancs ;
// celle-ci garde la teinte de ce qu'elle reçoit jusqu'à 0,56, puis couche les hautes lumières : à 0,76, le marbre au soleil sortait d'un blanc sans veine ni ombre.
export const COURBE_DE_L_ECRAN = /* glsl */`
vec3 courbeDeLEcran(vec3 c){
  float x = min(c.r, min(c.g, c.b));
  c -= x < 0.08 ? x - 6.25 * x * x : 0.04;
  float pic = max(c.r, max(c.g, c.b));
  const float DEBUT = 0.56;
  if (pic < DEBUT) return c;
  const float D = 1.0 - DEBUT;
  float nouveauPic = 1.0 - D * D / (pic + D - DEBUT);
  c *= nouveauPic / pic;
  return mix(c, vec3(nouveauPic), 1.0 - 1.0 / (0.15 * (pic - nouveauPic) + 1.0));
}`;
// La pièce sans lumière (Box3, mètres), et ce qui y reste du ciel : ambiance, rebond,
// soleil et environnement réfléchi y sont ramenés à cette part. Le point qui l'éclaire
// — les braises — est une lampe ordinaire, que la pénombre ne touche pas.
const PENOMBRE_MIN = { value: new THREE.Vector3(1, 1, 1) };
const PENOMBRE_MAX = { value: new THREE.Vector3(0, 0, 0) };
const PENOMBRE_RESTE = 0.03;

export function assombrir(boite) {
  PENOMBRE_MIN.value.copy(boite.min);
  PENOMBRE_MAX.value.copy(boite.max);
}

// Les lueurs d'une salle close : des lampes sans carte d'ombre, qui n'éclairent que ce qui est dans sa
// boîte, tournée comme elle. Une lampe de three à ombre prend une unité de texture à tous les nuanceurs,
// et la nuit en est déjà au bord des seize ; sans ombre, elle passerait les murs. `w` : les candela.
const SALLES_MAX = 3;
const LUEURS_MAX = 4;
const PORTEE_LUEUR = 14.0;
const LUEURS = { value: Array.from({ length: SALLES_MAX * LUEURS_MAX }, () => new THREE.Vector4()) };
const LUEUR_COULEUR = { value: Array.from({ length: SALLES_MAX }, () => new THREE.Color()) };
// Du monde au cube unité de la salle ; tant qu'elle n'est pas posée, tout point tombe dehors.
const VERS_SALLE = { value: Array.from({ length: SALLES_MAX }, () => new THREE.Matrix4().makeScale(0, 0, 0).setPosition(2, 2, 2)) };
let sallesEclairees = 0;
export const UNIFORMES_DES_LUEURS = { uLueurs: LUEURS, uLueurCouleur: LUEUR_COULEUR, uVersSalle: VERS_SALLE };
export const DECLARATION_DES_LUEURS = /* glsl */`
uniform vec4 uLueurs[${SALLES_MAX * LUEURS_MAX}];
uniform vec3 uLueurCouleur[${SALLES_MAX}];
uniform mat4 uVersSalle[${SALLES_MAX}];
`;
/** Comme des lampes ponctuelles de three, la carte d'ombre en moins ; `monde` : le nom du point éclairé, dans le nuanceur. */
export const lueursDeLaSalle = (monde) => /* glsl */`
#if defined( RE_Direct )
  for (int salle = 0; salle < ${SALLES_MAX}; salle++) {
    vec3 dansLaSalle = (uVersSalle[salle] * vec4(${monde}, 1.0)).xyz;
    if (any(greaterThan(abs(dansLaSalle), vec3(1.0)))) continue;
    for (int i = 0; i < ${LUEURS_MAX}; i++) {
      vec4 lueur = uLueurs[salle * ${LUEURS_MAX} + i];
      vec3 versLueur = (viewMatrix * vec4(lueur.xyz, 1.0)).xyz - geometryPosition;
      float distanceLueur = length(versLueur);
      directLight.direction = versLueur / distanceLueur;
      directLight.color = uLueurCouleur[salle] * lueur.w * getDistanceAttenuation(distanceLueur, ${PORTEE_LUEUR.toFixed(1)}, 2.0);
      directLight.visible = true;
      RE_Direct(directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight);
    }
  }
#endif
`;

/** Pose les lueurs d'une salle ; renvoie un Vector4 par lampe, dont l'appelant règle le `w`. */
export function eclairerLaSalle(versSalle, points, couleur) {
  if (sallesEclairees === SALLES_MAX) throw new Error(`plus de ${SALLES_MAX} salles à lueurs : relever SALLES_MAX`);
  const salle = sallesEclairees++;
  VERS_SALLE.value[salle].copy(versSalle);
  LUEUR_COULEUR.value[salle].set(couleur);
  return points.slice(0, LUEURS_MAX).map((p, i) => LUEURS.value[salle * LUEURS_MAX + i].set(...p, 0));
}

// Le verre d'une lampe allumée : celui des projecteurs, que la nuit allume, et celui des suspensions, qui ne s'éteint pas.
export const VERRE_ALLUME = { couleur: 0xffe6c0, eclat: 6 };

const IRREG = PROFIL.textures.irregularite ?? { bloc: 0, bombe: 0, chanfrein: 0, affleurement: 0, dalle: 0, bombeDalle: 0, nuance: 0, nuanceDalle: 0, poliDalle: 0 };
// En mètres, où le relief puis la teinte du dessin se fondent.
const PORTEES = { relief: [16, 65], teinte: [60, 200] };

const PIXEL = /* glsl */`
uniform float uHauteurImage;
varying float vPixel;
float pixelVu(vec3 p){
  vec4 vue = modelViewMatrix * vec4(p, 1.0);
  return 2.0 * -vue.z / (projectionMatrix[1][1] * uHauteurImage);
}
`;

const FLOU_DU_FIL = 0.5;
// Plus fin qu'un pixel, un fil tombe entre les échantillons et scintille : grossi à ¾ px de rayon, il s'éclaircit d'autant.
const FIL = /* glsl */`
#ifdef FIL
uniform float uRayonFil;
varying float vCouverture;
vec3 grossirFil(vec3 p, vec3 n){
  float pixel = pixelVu(p);
  float rayonVu = max(uRayonFil, 0.75 * pixel);
  vCouverture = uRayonFil / rayonVu;
  vec3 dir = normalize(n);
  return p + dir * (rayonVu - uRayonFil) / length(mat3(modelMatrix) * dir);
}
#endif
`;

// Un fil courbe range dans un pixel les normales d'un arc d'autant plus large qu'il est petit à l'écran :
// le reflet doit s'y étaler, sinon il naît et meurt d'une image à l'autre (la chaîne d'or de l'Oulam
// clignotait de 14 niveaux). Variance des normales du pixel ajoutée à alpha², comme le fait le filtrage
// spéculaire : sans effet de près, où le fil couvre bien des pixels.
const REFLET_DU_FIL = /* glsl */`
float elargirLeReflet(float rugosite){
  float etendue = vPixel / uRayonFil;
  return sqrt(sqrt(pow4(rugosite) + ${FLOU_DU_FIL.toFixed(2)} * etendue * etendue));
}
`;

// Famille → nappe photographique. L'or et l'eau n'en ont pas : une feuille martelée
// et une ride se décrivent, elles ne se photographient pas à plat.
const NAPPE_DE = { 1: "pierre", 2: "pierre", 9: "marbre", 10: "pierre", 11: "pierre",
                   13: "pierre", 14: "pierre", 15: "pierre", 19: "pierre", 20: "pierre", 21: "pierre", 22: "pierre", 23: "pierre", 26: "pierre",
                   3: "metal", 17: "metal", 4: "bois", 5: "etoffe", 7: "enduit", 8: "enduit", 16: "placage", 18: "enduit", 25: "ecorce" };
// Côté du carreau en mètres, puis les forces de couleur, de CHROMA, de relief et de
// rugosité. Un carreau trop grand se lit en taches, trop petit il grésille. Le poli —
// marbre, gazit scié — prend la même pierre que le reste, en moins appuyé : c'est cette
// retenue-là qui sépare une paroi taillée d'un mur de carrière.
// Le chroma est bas partout, et c'est le coeur de l'affaire : la photo apporte le
// MODELÉ, pas sa couleur. Le calcaire scanné porte ses lichens et ses mousses ; sans ce
// frein, le dallage de l'Azara s'en couvrait de piqûres vertes et jaunes. La teinte
// reste ce que Blender et les bancs du calcaire ont décidé.
// La COULEUR, elle, se règle à l'ombre et jamais au soleil, parce que la courbe de l'écran
// ne la rend pas au même taux des deux côtés : un parement ensoleillé est à 1,3 de
// linéaire, sur l'épaule, où un écart d'albédo ressort tassé ; le même parement à l'ombre
// est à 0,20, sur la partie droite, où il ressort entier. Réglée à l'œil sur un mur au
// soleil, la nappe passait à 0,62 et couvrait de salissures tout ce que le soleil ne
// touchait pas. Ce qui porte le parement au soleil, ce n'est pas sa couleur mais son
// RELIEF : il monte d'autant que la couleur descend. Ni l'un ni l'autre ne sort plus à l'ombre qu'au soleil : c'est
// l'affaire de `temperance`, qui ne laisse pas la courbe les grossir.
const CARREAU = {
  1: [2.4, 0.28, 0.28, 1.20, 0.65], 2: [1.6, 0.30, 0.20, 0.30, 0.30],
  3: [1.6, 0.34, 0.14, 0.60, 0.70], 17: [1.6, 0.34, 0.14, 0.60, 0.70],
  // Le bois équarri prend sa photo à sa taille en travers, une face de 60 cm, et un relief mesuré : un bois raboté, pas une épave.
  4: [0.6, 0.55, 0.35, 0.80, 0.45], 5: [0.6, 0.00, 0.00, 0.70, 0.30],
  7: [1.4, 0.75, 0.35, 0.90, 0.50],
  // La chaux du Mizbea'h est plane : la photo n'y ajoute que le grain, et sous la cendre presque rien.
  18: [1.4, 0.22, 0.20, 0.90, 0.50], 8: [1.4, 0.15, 0.20, 0.50, 0.40],
  // L'écorce de la bûche prend tout son relief ; sa couleur reste celle de ce que le feu en a laissé.
  25: [1.0, 0.50, 0.25, 0.40, 0.50],
  // Le marbre prend sa photo presque entière : ses veines sont sa matière, pas une salissure.
  9: [4.8, 1.00, 0.35, 0.15, 1.00], 10: [2.4, 0.28, 0.28, 1.20, 0.65], 26: [2.4, 0.28, 0.28, 1.20, 0.65],
  11: [1.6, 0.85, 0.55, 1.00, 0.60],
  // Le dallage prend le carreau le plus court et la plus faible couleur de tous les
  // calcaires : une cour est lavée et balayée, et la nappe scannée y posait des lichens
  // de deux amot que rien dans l'Azara ne justifie. Poli, il n'en garde que la moitié du
  // relief et du lustre : le poli efface les creux de la pierre brute, qui s'allumaient en piqûres sur une dalle lisse.
  13: [1.6, 0.35, 0.20, 0.30, 0.20], 14: [2.4, 0.28, 0.28, 1.20, 0.65],
  22: [1.6, 0.35, 0.20, 0.60, 0.45], 23: [1.6, 0.35, 0.20, 0.60, 0.45],
  19: [2.4, 0.28, 0.28, 1.20, 0.65], 20: [2.4, 0.28, 0.28, 1.20, 0.65], 21: [2.4, 0.28, 0.28, 1.20, 0.65],
  // Le rocher de la Even HaShetiya n'a ni appareil ni lustre : la nappe y porte tout son relief.
  15: [1.0, 0.60, 0.40, 1.60, 0.70],
  // Le lambris de cèdre est un bois choisi et poli : un placage, plus grand et plus calme qu'une poutre équarrie.
  16: [2.8, 0.45, 0.40, 0.50, 0.35],
};

// Sans relief pour porter la pierre, la couleur en dit davantage.
const CARREAU_PLAT = { 1: [2.4, 0.55, 0.28, 0, 0.65], 9: CARREAU[9], 13: [1.6, 0.45, 0.20, 0, 0.20] };

// Aux profils `fines`, la pierre de taille et le dallage prennent un calcaire scié à ses vacuoles, deux fois plus fin.
// Le parement est scié lisse : ses vacuoles sont des points de COULEUR. En relief, elles le grainaient en crépi ; appuyées, en travertin.
// Le dallage, foulé, garde un peu plus de relief que le parement.
const NAPPE_FINE_DE = { 1: "meleke", 10: "meleke", 14: "meleke", 26: "meleke", 13: "dallage" };
const CARREAU_FIN = { meleke: [2.0, 0.55, 0.3, 0.30, 0.8], dallage: [2.2, 0.8, 0.6, 0.7, 0.6] };

const FAMILLES = {
  Pierre_claire: PIERRE, Pierre_muraille: MURAILLE, Sol: DALLE, Pierre_posee: PIERRE, Sol_pose: DALLE,
  Dallage_kotel: DALLE_KOTEL, Dallage_de_priere: DALLE_DE_PRIERE, Pierre_de_Jerusalem: MAISON,
  Pierre_kotel_herodien: KOTEL_HERODIEN, Pierre_kotel_omeyyade: KOTEL_OMEYYADE, Pierre_kotel_mamelouk: KOTEL_MAMELOUK,
  Maisons: MAISON, Pierre_colonne: TAMBOUR, Pierre_monolithe: MONOLITHE,
  Marbre_blanc: MARBRE, Marbre_Herode: MARBRE_HERODE, Marbre_vagues: MARBRE_HERODE,
  Or: METAL, Or_maillon: METAL, Or_plaque: METAL, Or_mikshe: MIKSHE, Argent: METAL, Bronze: METAL, Nehoshet_matzhiv: METAL,
  Nehoshet_martele: METAL, Fer: METAL, Fer_lame: METAL, Fer_brun: METAL, Tole: METAL, Acier_blanc: METAL,
  Cedre: BOIS, Cedre_echelle_montant: BOIS, Cedre_echelle_barreau: BOIS, Chene: BOIS, Chene_sculpte: BOIS,
  Bois_du_pont: BOIS, Bois_maarakha: BUCHE, Bois_roussi: BUCHE, Bois_charbon: BUCHE, Cedre_lambris: LAMBRIS,
  Parokhet_tissee: ETOFFE, Lin_blanc: ETOFFE, Tekhelet_meil: ETOFFE,
  Toile_blanche: ETOFFE, Peau: ETOFFE, Laine: ETOFFE, Avnet_kilayim: ETOFFE,
  Eau_Kiyor: EAU,
  Chaux_blanche: CHAUX, Sikra: ENDUIT, Terre_cuite: ENDUIT, Roche_shetiya: ROCHE, Roche_taillee: ROCHE, Roche_eraflee: ROCHE, Sel: ENDUIT, Ketoret: ENDUIT, Cendre: ENDUIT, Lechem_afui: ENDUIT,
  Solet: ENDUIT, Teven: ENDUIT, Klaf: ENDUIT, Mehitza_behira: ENDUIT, Mehitza_claire: ENDUIT, Poussiere: ENDUIT, Calcite: ENDUIT, Terre_cuite_ancienne: ENDUIT,
  Chaux_noircie: SUIE, Braise: BRAISE, Verre_de_suspension: LUMINAIRE,
};

// La braise sort du .glb en boîte rouge uniforme : sa couleur de base est celle que
// Blender donnait à des charbons dont tout le reste — les fentes, la cendre, l'orge du
// feu — venait de nœuds que glTF ne transporte pas. On lui rend un gris MOYEN, pas le
// noir du charbon : la matière ne fait que multiplier, et sur un noir elle n'a plus de
// place pour monter jusqu'à la cendre.
const CHARBON = 0x6e6660, ORGE = 0xff5a12;
// Ce que le feu a pris de chaque lit du bûcher, du bas au haut ; la bûche sort neutre, et le nuanceur lui rend écorce, charbon et cendre.
const BRULURE_DE = { Bois_maarakha: 0.12, Bois_roussi: 0.5, Bois_charbon: 0.92 };
const BUCHE_NEUTRE = 0.5;

const COMMUN = /* glsl */`
varying vec3 vMonde;
varying vec3 vNMonde;
uniform float uTemps;
uniform float uBrulure;
uniform float uMartelage;
uniform vec3 uPenombreMin, uPenombreMax;
${DECLARATION_DES_LUEURS}
varying float vPixel;
uniform vec3 uTeinteCiel;
uniform float uCalcaire;
#ifdef CIEL_ORIENTE
uniform sampler2D uDirectionCuite;
#endif
#ifdef PIERRE_POSEE
varying float vChamp;
flat varying float vBloc;
#endif

// 1 dehors, PENOMBRE_RESTE dans la pièce sans lumière : le ciel n'y entre pas.
float penombre(vec3 p){
  bool dedans = all(greaterThan(p, uPenombreMin)) && all(lessThan(p, uPenombreMax));
  return dedans ? ${PENOMBRE_RESTE.toFixed(2)} : 1.0;
}

// 0 dans une salle à lueurs : sans carte d'ombre, une lampe du dehors y passerait les murs.
float horsDesSalles(vec3 p){
  for (int salle = 0; salle < ${SALLES_MAX}; salle++) {
    if (all(lessThan(abs((uVersSalle[salle] * vec4(p, 1.0)).xyz), vec3(1.0)))) return 0.0;
  }
  return 1.0;
}

float alea1(float p){ p = fract(p * 0.1031); p *= p + 33.33; p *= p + p; return fract(p); }
float alea3(vec3 p){ p = fract(p * 0.1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float bruit(vec3 x){
  vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(alea3(i), alea3(i + vec3(1,0,0)), f.x),
                 mix(alea3(i + vec3(0,1,0)), alea3(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(alea3(i + vec3(0,0,1)), alea3(i + vec3(1,0,1)), f.x),
                 mix(alea3(i + vec3(0,1,1)), alea3(i + vec3(1,1,1)), f.x), f.y), f.z);
}
// L'appareil de gazit demande quatre à cinq grains par pixel, et chaque grain trois
// bruits : c'est le plus gros poste de fragment de la visite. La troisième octave
// travaille sous 7 cm — la moucheture du calcaire, pas son appareil : on la retire là
// où le reste ne passerait pas.
#ifdef GRAIN_LEGER
float grain(vec3 p){ return 0.5 * bruit(p) + 0.25 * bruit(p * 2.03); }
#else
float grain(vec3 p){ return 0.5 * bruit(p) + 0.25 * bruit(p * 2.03) + 0.125 * bruit(p * 4.01); }
#endif
// Les octaves de grain somment à 0,875 — 0,75 sans la troisième —, et sa moyenne est
// la moitié de ça. Un seuil écrit sur la valeur brute ne veut donc pas dire la même
// chose d'un profil à l'autre : celui qui doit couper à un endroit précis de la
// distribution le prend ici, sur une valeur ramenée à [0, 1].
#ifdef GRAIN_LEGER
#define GRAIN_PLEIN 0.75
#else
#define GRAIN_PLEIN 0.875
#endif
float grainNorme(vec3 p){ return grain(p) / GRAIN_PLEIN; }

#ifdef TEMPERE
// Un écart de matière ne sort pas à l'écran au même taux partout sur la courbe :
// une paroi à l'ombre, vers 0,3 de linéaire, le rend deux fois plus fort qu'un
// parement au soleil, vers 1,3. Réglés au soleil, veines et relief salissaient donc
// tout ce qu'il ne touche pas. temperance() est l'exposant qui ramène un rapport de
// matière, à cette clarté-là, au contraste qu'il a au soleil.
// Le soleil se juge à l'exposition du dehors : à celle de l'œil adapté (×8) il saturait, et la pierre des salles perdait grain et relief.
uniform float uExposition;
const float CLARTE_SOLEIL = 1.3, EXPOSITION_SOLEIL = ${EXPOSITION_DEHORS.toFixed(2)};
${COURBE_DE_L_ECRAN}
float ecran(float L, float exposition){ return pow(clamp(courbeDeLEcran(vec3(L * exposition)).r, 0.0, 1.0), 1.0 / 2.2); }
float contrasteEcran(float L, float exposition){ return ecran(L * 1.1, exposition) - ecran(L / 1.1, exposition); }
float temperance(float clarte){
  return clamp(contrasteEcran(CLARTE_SOLEIL, EXPOSITION_SOLEIL) / max(contrasteEcran(clarte, uExposition), 1e-4), 0.0, 1.0);
}
#endif
// Une octave plus serrée que le pixel rend sa moyenne au lieu de scintiller.
float octave(vec3 p, float largeur){ return mix(bruit(p), 0.5, smoothstep(0.5, 1.0, largeur)); }
#ifdef GRAIN_LEGER
float grain(vec3 p, float largeur){ return 0.5 * octave(p, largeur) + 0.25 * octave(p * 2.03, largeur * 2.03); }
#else
float grain(vec3 p, float largeur){
  return 0.5 * octave(p, largeur) + 0.25 * octave(p * 2.03, largeur * 2.03)
       + 0.125 * octave(p * 4.01, largeur * 4.01);
}
#endif

// Le bruit de valeur suit la grille des axes, et un seuil l'y lit en carrés : chaque octave tourne, aucune ne s'aligne sur une face.
const mat3 TOUR = mat3(0.00, 0.80, 0.60, -0.80, 0.36, -0.48, -0.60, -0.48, 0.64);
float grainOblique(vec3 p, float largeur){
  vec3 a = TOUR * p, b = TOUR * a * 2.03;
#ifdef GRAIN_LEGER
  return (0.5 * octave(a, largeur) + 0.25 * octave(b, largeur * 2.03)) / GRAIN_PLEIN;
#else
  vec3 c = TOUR * b * 1.975;
  return (0.5 * octave(a, largeur) + 0.25 * octave(b, largeur * 2.03) + 0.125 * octave(c, largeur * 4.01)) / GRAIN_PLEIN;
#endif
}

// Posé par matiere() avant tout motif : ce que couvre le pixel au point ombré, sans dérivée d'écran.
struct Regard { vec3 vue; float incidence; float pixel; };
Regard regard;
// Un plan vu de biais étire le pixel le long de la ligne de visée, pas en travers.
float empreinte(vec3 axe){ float r = dot(regard.vue, axe) / regard.incidence; return regard.pixel * sqrt(1.0 + r * r); }
float empreinteMax(){ return regard.pixel / regard.incidence; }

// Aucune dérivée d'écran dans ce fichier, et c'est délibéré. Aux angles rasants — un
// mur vu presque par la tranche, ce qui est la moitié des cadres dans un couloir de
// 40 amot — deux pixels voisins tombent sur des points du monde très éloignés : toute
// dérivée y explose, et ce qu'elle pilote se met à clignoter d'un pixel à l'autre. Le
// détail se fond donc sur la DISTANCE à l'œil, qui varie doucement.
// Tout le relief de ce fichier tient au même principe : la hauteur est une fonction
// écrite de la position dans le monde, et on la dérive à la main plutôt que de
// demander à l'écran de le faire.
// Les nappes font exception, et c'est le même raisonnement qui les y autorise : leur
// dérivée ne pilote pas un seuil, elle choisit un niveau de mipmap. Là où elle explose,
// la nappe se moyenne — ce qui est exactement ce qu'on veut d'elle.

const float AMA = ${flottant(AMA)};
// Le cœur du mur ouest et des murs nord et sud des cours : au-delà, le parement ne voit plus la cour.
const vec2 MILIEU_DU_MUR = vec2(189.5, 70.0) * AMA;
const float JOINT = ${flottant(APPAREIL.joint)};     // largeur du joint entre deux blocs, en amot : un trait fin, pas une rainure
const float LISERE = ${flottant(APPAREIL.lisere)};     // liseré ciselé qui le borde
const float PIERRE_COURTE = ${flottant(APPAREIL.longueurs[0])}, PIERRE_LONGUE = ${flottant(APPAREIL.longueurs[1])};
// Le marbre est poli jusqu'à l'arête, sans liseré, et ses blocs se touchent presque : un joint
// de calcaire y quadrillait la façade de traits.
const float JOINT_MARBRE = ${flottant(APPAREIL.jointMarbre)};
const float LISERE_MARBRE = ${flottant(APPAREIL.lisereMarbre)};
// Hauteur d'assise, hors source : 4 amot, un CHOIX. À 2 amot la façade portait cinquante lits et se lisait en brique.
const float ASSISE = ${flottant(APPAREIL.assise)};
// Celles du bâtiment, l'assise qui sort et son lit, se comptent au-dessus de l'אוטם (Middot 4:6).
const float ASSISE_HERODE = ${flottant(APPAREIL.assiseHerode)}, H_OTEM = ${flottant(APPAREIL.otem)};
// « אפיק שפה ועייל שפה, כי היכי דלקבל סידא » (Soucca 51b ; Baba Batra 4a) : une assise
// déborde, la suivante rentre, pour que l'enduit prenne. La vague est dans la teinte, pas
// dans ce relief. Le blockout le pose en bump sur la parité de l'assise (DEBORD_ASSISE) ;
// ici, sans dérivée d'écran, la marche se donne par le LIT — creusé plus profond du côté
// de l'assise rentrante, presque plat du côté de celle qui déborde.
const float DEBORD = 0.16;
// Le sol va en RANGÉES, pas en carreaux : « כל שורה ושורה של אבני הרצפה קרויה רובד »
// (Bartenura sur Yoma 4:3), et on les compte en sortant du Heikhal — Yoma 4:3 pose le
// ממרס sur le quatrième rovad de l'Azara. Largeur « ורובד ארבע » (Middot 3:6).
const float ROVAD_DALLE = ${flottant(APPAREIL.rovadDalle)};   // largeur d'une rangée, en amot
const float JOINT_DALLE = ${flottant(APPAREIL.jointDalle)};  // le lit entre deux dalles, en amot
const float CREUX_DALLE = ${flottant(APPAREIL.creuxDalle)} * AMA;   // 7 mm : un lit de dalle, pas une rainure
// Ce que devient la pierre au fond du joint : plus sombre et PLUS CHAUDE. Multiplier
// vers le noir suffisait à creuser, mais un calcaire assombri sans teinte vire au gris
// et le mur se retrouvait quadrillé de traits grisâtres. Un joint est de la pierre à
// l'ombre. Plus sombre et plus saturé, à (0,50 0,40 0,29), le joint cesse d'être une ombre et devient une matière,
// du mortier étalé entre des blocs, et le mur rend un chantier plutôt qu'un parement.
const vec3 OMBRE_JOINT = ${vecteur(APPAREIL.ombreJoint)};
// Le fond du joint, moins chaud qu'OMBRE_JOINT : à sa teinte, le joint se lisait en mortier et chaque bloc se cernait d'un trait de chantier.
const vec3 FOND_DU_JOINT = ${vecteur(APPAREIL.fondDuJoint)};
// Creux du joint, en mètres : le versant garde la pente d'une rainure sciée sur un joint resserré.
const float CREUX_M = 0.016;
// Part de la coulure qu'un parement garde : la muraille et la ville entière, le Temple lavé la moitié.
const float COULURE_ENTRETENUE = ${flottant(APPAREIL.coulureEntretenue)}, COULURE_EXPOSEE = ${flottant(APPAREIL.coulureExposee)};
float exposition(){ return FAMILLE == 11 || FAMILLE == 14 || (FAMILLE >= 19 && FAMILLE != 26) ? 1.0 : COULURE_ENTRETENUE / COULURE_EXPOSEE; }
// Le Kotel au-dessus de sa place : Hérode, les Omeyyades, puis les petites assises, chaque
// bande calée sur son premier lit. Mêmes valeurs que APPAREILS_KOTEL du blockout, en amot.
const float Z_PLACE_KOTEL = -51.5833, Z_KOTEL_OMEYYADE = -35.5417, Z_KOTEL_MAMELOUK = -28.875;

// Ce que le feu laisse sur la chaux du Mizbea'h, en écart multiplicatif sur elle. La
// suie est du CARBONE : elle n'a pas de couleur, et le blockout la peint chaude —
// (0,20 0,18 0,165) sur une chaux exportée à (0,95 0,95 0,92), soit un rapport de
// (0,211 0,189 0,179). Sur un clair cette chaleur passe ; sur un sombre, et sous le
// soleil de l'Azara qui est chaud lui aussi, elle rend de la TERRE. Elle est donc
// reprise neutre ici, et plus basse : un âtre est noir, pas gris de boue.
const vec3 NOIR_SUIE = vec3(0.165, 0.165, 0.170);
// Les Parokhot : le sol du Bayit, ce dont une figure tissée bombe l'étoffe, et les
// quatre FACES du tissage — les mêmes lectures que parokhet() du blockout, et la
// palette de visite/matieres/parokhet.json (linéaire) : le fond bleu-violet de
// tekhelet et d'argaman, le chaud cramoisi de tola'at shani, le clair de lin, et le
// coin lin-cramoisi que seul un fondu atteint. La carte les parcourt en (clarté, rougeur) ;
// le fond est la couleur que le glb porte, les autres s'en déduisent par rapport.
const float BOMBE_PAROKHET = 0.12 * AMA;
const vec3 FOND_PAROKHET = vec3(0.1695, 0.1018, 0.2955);
const vec3 CHAUD_PAROKHET = vec3(0.3510, 0.0953, 0.1740);
const vec3 CLAIR_PAROKHET = vec3(0.5527, 0.4624, 0.4507);
const vec3 CLAIR_CHAUD_PAROKHET = vec3(0.5059, 0.3165, 0.3128);
const vec2 TEXEL_PAROKHET = vec2(1.0 / ${PROFIL.textures.parokhet.toFixed(1)}, 1.0 / ${(2 * PROFIL.textures.parokhet).toFixed(1)});
// Les gravures des parois : le modelé bombe de RELIEF_GRAVURE fois la hauteur de la
// figure au-dessus de sa plaque — 1,5 cm sur un keruv de paroi, 1 sur la timora d'un
// jambage —, et une tuile de l'atlas couvre CADRE_GRAVURE hauteurs de figure sur
// TAILLE_TUILE d'UV (beit_hamikdash_gravures.py). En part de la hauteur, la pente ne
// dépend pas de la taille de la plaque : rien à lui transmettre.
const float RELIEF_GRAVURE = 0.015;
const float CADRE_GRAVURE = 1.2;
const float TAILLE_TUILE = 1.0 / 3.0;
const float TEXEL_GRAVURE = 1.0 / 3072.0;
// Le creux du modelé — un point plus bas que ses abords, lus seize texels plus loin dans le mipmap — ne voit
// qu'un peu de la salle : l'or s'y assombrit, et au pied de la figure la plaque prend son ombre de contact.
const float ABORDS_GRAVURE = 4.0;
const float PROFONDEUR_CREUX = 0.12;
const float CREUX_GRAVURE = 0.35;
// La distance à sa lampe où le reflet d'une salle tombe à moitié, en mètres.
const float PORTEE_DU_FOYER = 9.0;
// La cendre de bois, elle, est claire et froide. C'est le contraste des deux — et non
// le grain de l'un ou de l'autre — qui fait lire un lit de feu.
const vec3 GRIS_CENDRE = vec3(0.42, 0.42, 0.43);

// Les quatre bancs du calcaire de Jérusalem, en écart multiplicatif : le meleke n'est
// pas d'une couleur mais d'une bande, étroite, de l'ivoire au crème — du gris de cendre
// à l'ivoire, chaque bloc se lisait en pièce rapportée et le mur en chantier. Un mur dont
// les blocs ne diffèrent qu'en clarté rend un aplat sali, jamais de la pierre.
// La bande ne va PLUS à l'ocre : le doré des assises d'Hérode est une patine de vingt
// siècles, l'état d'une ruine et non d'un Temple en service, et il mettait le pourtour
// dans la teinte du pays et de la ville — plus rien ne s'en détachait, à commencer par
// l'or des six portes (Middot 2:3). Chaque banc reste plus chaud que froid en absolu,
// rouge ≥ bleu : parti plus bleu que rouge, le plus clair rendait du béton à l'ombre,
// où la seule lumière est celle d'un ciel bleu. Ce qui change d'un bloc au suivant,
// c'est de combien il est chaud.
vec3 banc(float t){
  vec3 a = ${vecteur(APPAREIL.bancs[0])}, b = ${vecteur(APPAREIL.bancs[1])},
       c = ${vecteur(APPAREIL.bancs[2])}, d = ${vecteur(APPAREIL.bancs[3])};
  t = clamp(t, 0.0, 1.0) * 3.0;
  return t < 1.0 ? mix(a, b, t) : (t < 2.0 ? mix(b, c, t - 1.0) : mix(c, d, t - 2.0));
}

// Ce qu'un bloc porte de son chantier, et que le banc ne dit pas. Un mur de gazit
// n'est pas taillé d'une seule main : les pierres sortent de bancs différents et
// passent sous la scie dans le sens où elles se présentent. Le banc donne la COULEUR
// d'un bloc, la finition donne son MOTIF — et c'est le motif qui manquait : un
// parement dont toutes les pierres se moucheturent au même pas se lit en papier
// peint, quelle que soit la largeur de sa bande de teintes.
// Aucune n'est un bossage éclaté : « אֲבָנִים יְקָרֹת כְּמִדּוֹת גָּזִית מְגֹרָרוֹת בַּמְּגֵרָה מִבַּיִת
// וּמִחוּץ » (Melakhim I 7:9) — toutes ces faces sont SCIÉES, dedans et dehors. Ce qui
// change d'un bloc au suivant est le banc dont il sort et le lit sur lequel il est
// passé sous la scie, jamais l'outil.
struct Finition {
  float pas;      // pas de la moucheture large, en amot
  float lit;      // compression de ce pas sur la verticale : un bloc lité rend des bandes
  float force;    // amplitude de la moucheture, autour d'une moyenne qui ne bouge pas
  float couche;   // 1 si le bloc est passé COUCHÉ sous la scie : ses stries traversent
  float fin;      // pas de la moucheture fine, en amot
  float strie;    // ce que la scie laisse de lustre sur le champ
  float relief;   // ce que le bloc prend du relief de la nappe : sa porosité
  float lustre;   // écart de rugosité propre à la taille
};

// La table est FINITIONS du blockout (appareil.py), dans le même ordre : sciée debout, la référence, puis couchée, piquée, layée, à banc.
const Finition FINITIONS[${APPAREIL.finitions.length}] = Finition[](${APPAREIL.finitions.map(finitionGlsl).join(", ")});
Finition finition(float t){
  return FINITIONS[clamp(int(t * ${flottant(APPAREIL.finitions.length)}), 0, ${APPAREIL.finitions.length - 1})];
}

// Distance au joint le plus proche, en amot, le long d'une coordonnée de monde.
// Le signe dit de quel côté du joint on est : la distance croît d'un côté, décroît de
// l'autre, et c'est ce signe-là qui donne les deux versants de la rainure.
float ecart(float coord, float taille, out float rang, out float sens){
  rang = coord / (taille * AMA);
  float f = fract(rang);
  sens = f < 0.5 ? 1.0 : -1.0;
  return min(f, 1.0 - f) * taille;
}

#ifdef ASSISES
varying vec3 vBornesMin;
varying vec3 vBornesMax;
// En pas égaux entre les arêtes de la face, et jamais sur elles : une arête est un angle de bloc, pas un joint.
// Ni à moins de MARGE_CALEE d'elles : un pilastre ou un chanfrein portait sinon un joint en pointillé, d'une assise à l'autre.
const float MARGE_CALEE = 0.3;
float ecartCale(float coord, float debut, float etendue, float taille, float decalage, out float rang, out float sens, out float pas){
  float n = max(1.0, floor(etendue / (taille * AMA) + 0.5));
#ifdef PIERRE_DE_COUR
  // Sur une face large d'un seul bloc, le décalage d'une demi-pierre
  // fendait verticalement le milieu du fût une assise sur deux.
  if (n == 1.0) decalage = 0.0;
#endif
  // Plus étroite que deux marges, la face n'a pas de joint et garde le pas du bloc : le bombé d'un chanfrein pris pour un bloc de 1 cm le criblait de points.
  pas = etendue < 2.0 * MARGE_CALEE ? taille * AMA : etendue / n;
  rang = (coord - debut) / pas + decalage;
  float k = floor(rang), f = rang - k;
  float marge = MARGE_CALEE / pas;
  float bas = k - decalage > marge && n - (k - decalage) > marge ? f : 1.0e4;
  float haut = k + 1.0 - decalage > marge && n - (k + 1.0 - decalage) > marge ? 1.0 - f : 1.0e4;
  sens = bas < haut ? 1.0 : -1.0;
  return min(bas, haut) * pas / AMA;
}
#endif

// Un joint plus fin que le pixel s'élargit jusqu'à lui en s'éclaircissant d'autant : un trait, pas un pointillé.
float horsJoint(float d, float largeur, float pixel){
  float l = max(largeur, pixel);
  return 1.0 - (1.0 - clamp(d / l, 0.0, 1.0)) * largeur / l;
}
float penteRampe(float d, vec2 rampe, float pixel){
  float l = max(rampe.y, pixel);
  return d >= rampe.x && d < rampe.x + l ? 1.0 / l : 0.0;
}

// Appareil de gazit. Le Tanakh mesure ces pierres : « אַבְנֵי עֶשֶׂר אַמּוֹת וְאַבְנֵי שְׁמֹנֶה
// אַמּוֹת » (Melakhim I 7:10) — deux longueurs, l'assise en tire une —, et les dit sciées
// lisses dedans et dehors, « מְגֹרָרוֹת בַּמְּגֵרָה מִבַּיִת וּמִחוּץ » (7:9). Tout le relief tient
// donc au joint creusé et au liseré ciselé qui le borde, jamais à un bossage éclaté.
// L'assise saillante et l'assise rentrante sont le אבן יוצא ואבן נכנס de Baba Batra 4a :
// c'est ce jeu-là, et non un placage, qui a fait renoncer Hérode à dorer le bâtiment.
// courte et longue : les deux longueurs de bloc, en amot, dont l'assise tire
// l'une. Un tambour de colonne est UNE pierre : il les prend énormes toutes les deux,
// ce qui supprime le joint vertical et ne laisse que le lit d'un tambour au suivant.
// Le dallage en rangées. usure ressort avec la teinte parce qu'elle se lit DEUX fois :
// la tache de vingt amot qui assombrit la dalle est le passage de la cour, et une dalle
// foulée est aussi plus lustrée. Le dessus d'un mur prend la première et pas la seconde
// — personne n'y marche.
// rovad : la largeur d'une rangée ; longueurs : les deux longueurs de dalle ; nuance : l'écart de valeur d'une dalle à l'autre ;
// poli : l'écart de rugosité d'une dalle à l'autre — toutes n'ont pas été polies de la même main, et ce sont les plus lisses qui accrochent le soleil.
// Aucune pierre posée n'est dans le plan de ses voisines : chacune penche un peu et bombe un peu, et le soleil rasant le dit bloc par bloc.
vec3 mInclinaison = vec3(0.0);
#ifdef IRREGULARITE
// Ce qui sépare une pierre de sa voisine en clarté et en chaleur, au-delà du banc ; la graine est tirée par bloc.
vec3 nuancer(float graine, float ecart){
  float clair = (alea1(graine * 9.1 + 0.2) - 0.5) * 2.0, chaud = (alea1(graine * 4.3 + 0.9) - 0.5) * 2.0;
  return (1.0 + clair * ecart) * vec3(1.0 + 0.30 * chaud * ecart, 1.0, 1.0 - 0.45 * chaud * ecart);
}
vec3 incliner(vec2 dans, vec2 taille, vec3 axeU, vec3 axeV, float graine, float penche, float bombe){
  vec2 tilt = (vec2(alea1(graine * 3.7 + 0.1), alea1(graine * 5.3 + 0.7)) - 0.5) * 2.0 * penche;
  vec2 c = dans * 2.0 - 1.0;
  vec2 dome = -2.0 * c * bombe * (0.4 + 0.6 * alea1(graine * 7.1 + 0.3)) / max(taille * 0.5, vec2(1e-3));
  vec2 g = tilt + dome;
  return axeU * g.x + axeV * g.y;
}
#endif
struct Pavage { float rovad; vec2 longueurs; float nuance; float poli; };
const Pavage PAVAGE_DES_COURS = Pavage(ROVAD_DALLE, vec2(PIERRE_COURTE, PIERRE_LONGUE), 0.03, 0.15);

void dalles(vec3 P, Pavage pavage, out vec3 teinte, out vec3 pente, out float rugo, out float usure,
            out vec4 photo){
#ifdef NAPPE_PLATE
  float g = 0.5 * GRAIN_PLEIN;
#else
  float g = grain(P * 7.0, empreinteMax() * 7.0);
#endif
  // Les rovadim se comptent en sortant du Heikhal, qui est à l'ouest : les rangées
  // s'empilent sur X et chacune court sur Z, d'un bout à l'autre de la cour.
  float ligne, sensX, sensZ;
  float dx = ecart(P.x, pavage.rovad, ligne, sensX);
  float num = floor(ligne);
  float tireRang = alea1(num * 1.7 + 3.1);
  float longueur = tireRang > 0.5 ? pavage.longueurs.y : pavage.longueurs.x;   // dans les cours : Melakhim I 7:10, comme les murs
  // Les joints en travers se décalent d'une rangée à la suivante : alignés, ils
  // feraient une grille, et la rangée cesserait de se lire comme une rangée.
  float v = P.z + (mod(num, 2.0) * 0.5 + tireRang * 0.37) * longueur * AMA;
  float colonne;
  float dz = ecart(v, longueur, colonne, sensZ);
  float d = min(dx, dz);
  float pixelX = empreinte(vec3(1.0, 0.0, 0.0)) / AMA, pixelZ = empreinte(vec3(0.0, 0.0, 1.0)) / AMA;
  float lit = min(horsJoint(dx, JOINT_DALLE, pixelX), horsJoint(dz, JOINT_DALLE, pixelZ));
  float tireDalle = alea3(vec3(floor(colonne), num, 0.0));
#ifdef IRREGULARITE
  mInclinaison = incliner(vec2(fract(ligne), fract(colonne)), vec2(pavage.rovad, longueur) * AMA, vec3(1.0, 0.0, 0.0), vec3(0.0, 0.0, 1.0),
                          tireDalle * 61.0 + num, ${IRREG.dalle.toFixed(4)}, ${IRREG.bombeDalle.toFixed(4)});
#endif
  usure = grain(P / (20.0 * AMA));
  teinte = vec3((1.0 + (g - 0.5) * 0.10) * (1.0 - pavage.nuance * 0.5 + tireDalle * pavage.nuance) * mix(0.70, 1.0, lit))
         * mix(vec3(1.0), OMBRE_JOINT, 0.45 * usure);
  vec3 dir = dx < dz ? vec3(sensX, 0.0, 0.0) : vec3(0.0, 0.0, sensZ);
  pente = penteRampe(d, vec2(0.0, JOINT_DALLE), dx < dz ? pixelX : pixelZ) * dir * (CREUX_DALLE / AMA);
  rugo = (g - 0.5) * 0.10 - pavage.poli * tireDalle;
#ifdef PIERRE_DE_COUR
  // Le lavage polit le champ plus que la rive abritée du passage. La bande
  // se fond dès qu'elle tient dans un pixel, y compris à incidence rasante.
  float rive = 1.0 - min(horsJoint(dx, 0.18, pixelX), horsJoint(dz, 0.18, pixelZ));
  float fil = grainOblique(P * vec3(1.7, 1.0, 0.48) + tireDalle * 19.0, empreinteMax() * 1.7) - 0.5;
  teinte *= (0.90 + 0.20 * tireDalle + 0.18 * fil) * (1.0 - 0.09 * rive);
  rugo += 0.10 * rive + 0.09 * fil;
#endif
#ifdef IRREGULARITE
  teinte *= nuancer(tireDalle * 37.0 + num, ${IRREG.nuanceDalle.toFixed(3)});
  rugo -= ${IRREG.poliDalle.toFixed(3)};
#endif
  photo = vec4(vec3(tireDalle, tireRang, alea3(vec3(num, floor(colonne), 11.0))) * 13.0, 1.0);
}

#ifdef PIERRE_POSEE
// U monte du fond du chanfrein au champ. Les deux faces d'une arête
// partagent le même banc, le même grain et le même degré de polissage.
void pierrePosee(vec3 P, vec3 N, out vec3 teinte, out vec3 pente, out float rugo, out vec4 photo){
  // Sur un chanfrein subpixel, le centre du pixel peut sortir du triangle.
  // Une teinte extrapolée négative rendrait pow(mTeinte, …) puis le halo invalides.
  float bloc = clamp(vBloc, 0.0, 1.0), rive = 1.0 - clamp(vChamp, 0.0, 1.0);
  float poli = alea1(bloc * 59.0);
  vec3 origine = vec3(bloc, poli, alea1(bloc * 17.0)) * 13.0;
  vec3 echelle = FAMILLE == 13 ? vec3(1.7, 1.0, 0.48) : vec3(0.65, 2.4, 0.65);
  float fil = grainOblique(P * echelle + origine, empreinteMax() * 2.4) - 0.5;
  float chaleur = bloc - 0.5;
  teinte = vec3(1.0 + 0.06 * chaleur, 1.0, 1.0 - 0.08 * chaleur)
           * (0.97 + 0.22 * chaleur + 0.21 * fil) * mix(FOND_DU_JOINT, vec3(1.0), 1.0 - rive);
  pente = vec3(0.0);
  rugo = 0.18 * rive + 0.12 * fil;
#ifndef GRAIN_LEGER
  // Les petites cassures restent sur le biseau. Leur contraste disparaît
  // quand un pixel couvre la largeur d'un éclat.
  float pixel = empreinteMax();
  float taille = grain(P * 38.0 + origine, pixel * 38.0);
  float eclat = rive * smoothstep(0.55, 0.78, taille) * (1.0 - smoothstep(0.006, 0.023, pixel));
  teinte *= 1.0 - 0.28 * eclat;
  rugo += 0.24 * eclat;
#endif
  if (FAMILLE == 13) {
    float passage = grain(P / (20.0 * AMA));
    teinte *= mix(vec3(1.0), OMBRE_JOINT, 0.45 * passage);
    rugo -= (0.085 + 0.18 * passage + 0.15 * poli) * (1.0 - 0.6 * rive);
    // Une faible variation de planéité dans le reflet, sans déplacer le sol.
    pente.xz = (vec2(poli, bloc) - 0.5) * 0.02 * max(N.y, 0.0);
  } else {
    rugo += (poli - 0.5) * 0.18;
#ifndef GRAIN_LEGER
    float strie = grain(vec3(P.x + P.z, P.y * 42.0, bloc * 13.0), pixel * 42.0) - 0.5;
    rugo += 0.16 * strie;
    pente.y += 0.055 * strie * (1.0 - abs(N.y));
    // Une veine discontinue par banc, coupée au joint et filtrée à distance.
    float niveau = P.y + 0.13 * fil + 0.04 * grain(P * 3.2 + origine, empreinteMax() * 3.2);
    float veine = abs(fract(niveau * 0.83 + bloc) - 0.5);
    float trace = (1.0 - smoothstep(0.003, 0.025, veine)) * smoothstep(-0.2, 0.14, fil)
                  * (1.0 - smoothstep(0.012, 0.045, empreinteMax()));
    teinte *= mix(vec3(1.0), vec3(0.87, 0.82, 0.74), trace);
    rugo += trace * 0.07;
#endif
  }
  photo = vec4(origine, 1.0);
}
#endif

#ifdef MARCHES_NIKANOR
uniform vec3 uOrigineNikanor;
// CHOIX de taille : claveaux décalés d'une marche à la suivante. Le dessus
// et la contremarche partagent leur pierre, jusqu'au retour sur le nez.
void marcheNikanor(vec3 P, vec3 N, out vec3 teinte, out vec3 pente, out float rugo, out vec4 photo){
  vec3 q = P - uOrigineNikanor;
  float rayon = max(length(q.xz), 0.001);
  vec3 tangente = vec3(-q.z, 0.0, q.x) / rayon;
  float niveau = q.y / (0.5 * AMA);
  float rang = max(0.0, ceil(niveau - 0.001) - 1.0);
  float angle = atan(q.z, max(q.x, 0.001)) + 0.5 * PI;
  float pas = PI / (10.0 - floor(rang / 4.0));
  float colonne = angle / pas + 0.5 * mod(rang, 2.0);
  float f = fract(colonne);
  float d = min(f, 1.0 - f) * rayon * pas / AMA;
  float pixel = empreinte(tangente) / AMA;
  float joint = 1.0 - horsJoint(d, JOINT_DALLE, pixel);
  float bloc = alea3(vec3(floor(colonne), rang, 4.0));
  float pied = (1.0 - smoothstep(0.0, 0.23 + vPixel / AMA, niveau - rang)) * (1.0 - abs(N.y));
  teinte = vec3((0.89 + 0.20 * bloc) * (1.0 - 0.45 * joint) * (1.0 - 0.32 * pied));
  pente = tangente * (f < 0.5 ? 1.0 : -1.0) * joint * (CREUX_DALLE / (JOINT_DALLE * AMA));
  rugo = 0.10 * (bloc - 0.5) + 0.12 * joint - 0.09 * max(N.y, 0.0);
  float nez = 1.0 - horsJoint(abs(13.5 - rang * 0.5 - rayon / AMA), 0.12, vPixel / AMA);
  rugo -= 0.06 * nez * max(N.y, 0.0) * (1.0 - joint);
  photo = vec4(bloc * 11.0, rang, 3.0 * bloc, 1.0);
}
#endif

// assise, longueurs courte et longue de bloc, débord, joint et liseré : tout en amot.
struct Appareil { float assise; float courte; float longue; float debord; float joint; float lisere; };
// Ce que tailler() lit en un point : les tirages du bloc, la pente de son joint et le masque du creux.
struct Bloc { float num; float parite; float tireAssise; float tireBloc; float tireFini;
              float u; vec3 axe; vec3 pente; float creux; vec2 dans; vec2 taille; };

// Le lit où tombe un point : son écart au joint (amot), le sens de ce joint, le rang continu, le pas (m) et le numéro de l'assise.
struct Lit { float ecart; float sens; float rang; float pas; float num; };

// Les assises de la face, en pas égaux entre ses arêtes.
Lit litsDeLaFace(vec3 P, Appareil a){
  Lit l;
  l.pas = a.assise * AMA;
#ifdef ASSISES
  vec3 etendue = vBornesMax - vBornesMin;
  if (etendue.y > 0.01) {
    l.ecart = ecartCale(P.y, vBornesMin.y, etendue.y, a.assise, 0.0, l.rang, l.sens, l.pas);
    // Pair, pour garder la parité : deux faces calées comptent toutes deux leurs assises depuis zéro.
    l.num = floor(l.rang) + 2.0 * floor(alea3(floor(vBornesMin * 4.0)) * 50.0);
    return l;
  }
#endif
  l.ecart = ecart(P.y, a.assise, l.rang, l.sens);
  l.num = floor(l.rang);
  return l;
}

// Les assises comptées depuis l'אוטם, comme APPAREIL_HERODE du blockout : tous les morceaux du bâtiment partagent leurs lits.
Lit litsDuBatiment(vec3 P, Appareil a){
  Lit l;
  l.pas = a.assise * AMA;
  l.ecart = ecart(P.y - H_OTEM * AMA, a.assise, l.rang, l.sens);
  l.num = floor(l.rang);
  return l;
}

Bloc tailler(vec3 P, vec3 N, Appareil a, Lit lit){
  Bloc b;
  float sensU, du, colonne;
#ifdef ASSISES
  vec3 etendue = vBornesMax - vBornesMin;
  bool calee = etendue.y > 0.01;
#else
  const bool calee = false;
#endif
  float rang = lit.rang, sensZ = lit.sens, dz = lit.ecart;
  vec2 pas = vec2(0.0, lit.pas);
  b.parite = mod(floor(rang), 2.0);
  b.num = lit.num;
  b.tireAssise = alea1(b.num * 1.7 + 3.1);
  float longueur = b.tireAssise > 0.5 ? a.longue : a.courte;
  pas.x = longueur * AMA;
  b.axe = abs(N.x) > abs(N.z) ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
  b.u = dot(P, b.axe);                            // la face décide de l'axe des joints
#ifdef ASSISES
  if (calee) du = ecartCale(b.u, dot(vBornesMin, b.axe), dot(etendue, b.axe), longueur, b.parite * 0.5, colonne, sensU, pas.x);
  else {
#endif
  // Les joints verticaux se décalent d'une assise à la suivante : alignés, ils font un
  // damier, que ne montre aucun appareil de pierre de taille.
  b.u += (b.parite * 0.5 + b.tireAssise * 0.37) * longueur * AMA;
  du = ecart(b.u, longueur, colonne, sensU);
#ifdef ASSISES
  }
#endif
  b.tireBloc = alea3(vec3(floor(colonne), b.num, 0.0));
#ifdef IRREGULARITE
  // Chaque pierre a été ciselée de sa main : son liseré et l'arête de son joint, jamais plus fins que la cote, élargis à sa dose.
  // Rétrécis, les joints fins crénelaient en marchant.
  float chanfrein = 1.0 + alea1(b.tireBloc * 11.3 + 0.5) * ${IRREG.chanfrein.toFixed(4)};
  a.joint *= chanfrein;
  a.lisere *= chanfrein;
#endif
  // La finition se tire À PART du banc. Sur le même tirage, la pierre la plus claire
  // serait toujours la plus piquée : les cinq finitions se liraient en cinq calcaires,
  // et le mur retomberait dans le nuancier qu'on cherche à quitter.
  b.tireFini = alea3(vec3(floor(colonne) + 19.0, b.num + 7.0, 3.0));
  b.dans = vec2(fract(colonne), fract(rang));
  b.taille = pas;
  float d = min(dz, du);
  // Le profil du bloc, en deux pentes : le joint, puis le liseré presque plat.
  // 0,62 de la course descend dans le joint ; le champ affleure le liseré. Une marche
  // de 0,32 entre eux traçait un second trait autour de chaque bloc, un cadre de chantier.
  // Ce profil est linéaire par morceaux : sa dérivée s'écrit. C'est elle qui creuse le
  // joint pour la lumière, là où la teinte seule ne faisait qu'un trait peint.
  float pixelJoint = (dz < du ? empreinte(vec3(0.0, 1.0, 0.0)) : empreinte(b.axe)) / AMA;
  float dprofil = 0.62 * penteRampe(d, vec2(0.0, a.joint), pixelJoint)
                + 0.06 * penteRampe(d, vec2(a.joint, a.lisere), pixelJoint);
  // La marche d'assise n'agit que sur le LIT : un joint vertical sépare deux blocs du
  // même rang, qui affleurent. Les deux versants d'un même lit tombent dans des assises
  // de parité opposée, donc dans des marches opposées — c'est cette dissymétrie-là qui
  // se lit en débord, là où une rainure symétrique ne se lit qu'en trait.
  float marche = dz < du ? 1.0 + (b.parite * 2.0 - 1.0) * a.debord : 1.0;
#ifdef IRREGULARITE
  // Aucune pierre n'affleure tout à fait sa voisine : celle qui ressort descend plus fort vers le joint, et le soleil rasant le lit.
  marche *= 1.0 + (alea1(b.tireBloc * 13.7 + 0.2) - 0.5) * 2.0 * ${IRREG.affleurement.toFixed(4)};
#endif
  vec3 dir = dz < du ? vec3(0.0, sensZ, 0.0) : b.axe * sensU;
  b.pente = dprofil * marche * dir * (CREUX_M / AMA);
  // Le JOINT seul, sans le liseré : l'ombre s'arrête au fond de la rainure. Étalée sur
  // le liseré, elle cerne chaque bloc d'un cadre sombre que ne montre aucun mur ; le
  // liseré est de la pierre en plein soleil et ne doit rien perdre.
  b.creux = horsJoint(d, a.joint * 1.15 * marche, pixelJoint);
  return b;
}

// Les stylolithes du meleke : des coutures sombres, fines et dentées, qui courent dans le lit de la pierre et s'arrêtent à
// son bord. Une pierre sur sept en porte, presque jamais deux — même table que les *_STYLOLITHE de pierre.py, en amot.
const float PART_STYLOLITHEE = 0.15, DEUX_STYLOLITHES = 0.03, LARGEUR_STYLOLITHE = 0.015;
const vec2 ONDE_STYLOLITHE = vec2(0.8, 0.25), DENTS_STYLOLITHE = vec2(0.06, 0.04);   // pas, amplitude
const vec3 OMBRE_STYLOLITHE = vec3(0.72, 0.69, 0.63);

float stylolithe(vec3 P, Bloc b, Appareil a, float graine){
  float assise = b.taille.y / AMA;
  float dans = b.dans.y * assise;
  float hauteur = (0.2 + 0.6 * alea1(graine * 97.0 + 1.3)) * assise;
  vec3 q = vec3(b.u / AMA, graine * 17.0, b.num * 3.1);
  float onde = (grain(q / ONDE_STYLOLITHE.x, empreinte(b.axe) / (ONDE_STYLOLITHE.x * AMA)) - 0.44) * 2.0 * ONDE_STYLOLITHE.y;
#ifndef GRAIN_LEGER
  onde += (grain(q / DENTS_STYLOLITHE.x, empreinte(b.axe) / (DENTS_STYLOLITHE.x * AMA)) - 0.44) * 2.0 * DENTS_STYLOLITHE.y;
#endif
  return horsJoint(abs(dans - hauteur - onde), LARGEUR_STYLOLITHE, empreinte(vec3(0.0, 1.0, 0.0)) / AMA);
}

float stylolithes(vec3 P, Bloc b, Appareil a){
  float tire = alea3(vec3(b.tireBloc * 31.0, b.num, 5.0));
  if (tire > PART_STYLOLITHEE) return 1.0;
  float ligne = stylolithe(P, b, a, tire);
  return tire < DEUX_STYLOLITHES ? min(ligne, stylolithe(P, b, a, tire + 0.5)) : ligne;
}

// Le meleke est NUÉ : chaque pierre passe du blanc au beige en un dégradé qui la traverse, à son sens et à sa dose, filé
// de veines verticales. Des plages rondes, tirées d'un bruit, se lisaient en taches.
const float FIL_DE_NUEE = 0.3, LONG_DE_NUEE = 1.2;    // amot : largeur et longueur d'une veine
const vec3 BEIGE_DE_NUEE = vec3(0.93, 0.87, 0.76);
vec3 nuee(vec3 P, Bloc b){
  float angle = b.tireFini * 6.2832;
  float degrade = dot(b.dans - 0.5, vec2(cos(angle), sin(angle)));
  vec3 q = vec3(b.u / FIL_DE_NUEE, P.y / LONG_DE_NUEE, b.tireBloc * 37.0) / AMA;
  float veine = octave(q, empreinteMax() / (FIL_DE_NUEE * AMA)) - 0.5;
  float plage = smoothstep(-0.55, 0.55, degrade * 1.1 + veine * 0.3);
  return mix(vec3(1.0), BEIGE_DE_NUEE, plage * (0.3 + 0.55 * alea1(b.tireBloc * 7.3 + 1.1)));
}

void appareil(vec3 P, vec3 N, Appareil a, out vec3 teinte, out vec3 pente, out float rugo, out vec4 photo){
  if (abs(N.y) > 0.7) {                 // à plat : des dalles, une assise n'y a pas de sens
    float usure;
    dalles(P, PAVAGE_DES_COURS, teinte, pente, rugo, usure, photo);
    return;
  }
  Bloc b = tailler(P, N, a, litsDeLaFace(P, a));
#ifdef IRREGULARITE
  mInclinaison = incliner(b.dans, b.taille, b.axe, vec3(0.0, 1.0, 0.0), b.tireBloc * 53.0 + b.num, ${IRREG.bloc.toFixed(4)}, ${IRREG.bombe.toFixed(4)});
#endif
  Finition taille = finition(b.tireFini);
  pente = b.pente;
  // Une coulure, pas une tache : un bruit étiré à la verticale. Une tache sur un mur se
  // lit en défaut de matière ; une coulure se lit en pierre. Et une moucheture par-
  // dessus : le banc donne au bloc SA couleur, mais un bloc d'une seule couleur est un
  // échantillon de nuancier — le calcaire est nué à l'intérieur de chaque pierre.
  float coulure = COULURE_EXPOSEE * exposition() * smoothstep(0.52, 0.88, grain(vec3(P.x, P.y / 12.0, P.z) / (3.0 * AMA), empreinteMax() / (3.0 * AMA)));
  // La moucheture DÉVIE autour d'une moyenne fixe : d'un bloc au suivant c'est son
  // motif qui change, jamais sa valeur. La teinte est l'affaire du banc, et cinq
  // finitions qui s'éclairciraient l'une l'autre rendraient cinq calcaires.
#ifdef NAPPE_PLATE
  float mouchete = 0.14, lustre = 0.0;
#else
  float mouchete = 0.14 + ((grain(P * vec3(1.0, taille.lit, 1.0) / (taille.pas * AMA), empreinteMax() * taille.lit / (taille.pas * AMA)) - 0.5) * 0.03
                         + (grain(P / (taille.fin * AMA), empreinteMax() / (taille.fin * AMA)) - 0.5) * 0.02) * taille.force;
  float lustre = (grain(P / (0.35 * AMA), empreinteMax() / (0.35 * AMA)) - 0.5) * 0.16;
#endif
  float f = b.parite * 0.10 + grain(P / (30.0 * AMA)) * 0.22 + b.tireBloc * 0.68;
  vec3 base = banc(f) * mix(vec3(1.0), OMBRE_JOINT, clamp(coulure + mouchete, 0.0, 1.0))
            * mix(OMBRE_STYLOLITHE, vec3(1.0), stylolithes(P, b, a));
#ifdef IRREGULARITE
  base *= nuancer(b.tireBloc * 29.0 + b.num, ${IRREG.nuance.toFixed(3)});
#endif
  base *= nuee(P, b);
#ifdef PIERRE_DE_COUR
  // La nuée suit le lit et s'interrompt à la coupe. Le bord taillé prend
  // moins le poli que le champ, même quand la pente du joint s'estompe.
  float lit = grainOblique(vec3(b.u * 0.65, P.y * 2.4, b.tireBloc * 17.0), empreinteMax() * 2.4);
  base *= (0.87 + 0.22 * b.tireBloc) * (0.90 + 0.20 * lit);
  base *= mix(vec3(0.76, 0.74, 0.72), vec3(1.0), b.creux);
#endif
  teinte = mix(base * FOND_DU_JOINT, base, b.creux);
  // La rugosité varie DANS le bloc, pas seulement d'un bloc à l'autre : sous un soleil
  // rasant c'est le lustre qui donne la surface, la teinte ne fait que la colorer.
  rugo = (b.tireBloc - 0.5) * 0.18 + lustre + taille.lustre;
#ifdef PIERRE_DE_COUR
  rugo += 0.16 * (1.0 - b.creux);
#endif
#ifndef GRAIN_LEGER
  // « מְגֹרָרוֹת בַּמְּגֵרָה מִבַּיִת וּמִחוּץ » (Melakhim I 7:9) : ces blocs sont SCIÉS, et une
  // scie laisse sur le champ des stries parallèles de quelques centimètres de pas.
  // Elles ne sont que du lustre — aucune profondeur, donc aucune pente : c'est au
  // soleil rasant qu'un parement travaillé se sépare d'un aplat bruité, et la teinte
  // n'y peut rien. Étirées quarante fois le long de la face pour rester des stries.
  // Leur SENS est celui dans lequel la pierre est passée sous la scie : les unes
  // traversent la face, les autres la descendent. Deux voisins qui ne les portent pas
  // dans le même sens sont ce qui sépare un parement bâti d'une trame imprimée sur
  // tout le mur.
  vec2 scie = mix(vec2(0.7, 26.0), vec2(26.0, 0.7), taille.couche);
#ifdef NAPPE_FINE
  // La nappe fine porte ses propres traits de scie : les stries écrites s'y ajoutaient en rayures sur toute la face.
  const float PART_DES_STRIES = 0.25;
#else
  const float PART_DES_STRIES = 1.0;
#endif
  rugo += (grain(vec3(b.u * scie.x, P.y * scie.y, 0.0), max(empreinte(b.axe) * scie.x, empreinte(vec3(0.0, 1.0, 0.0)) * scie.y)) - 0.5) * taille.strie * PART_DES_STRIES;
#endif
  // Le carreau de la nappe se recale sur CHAQUE bloc. Photographié à plat et lu en
  // coordonnées de monde, le même éclat de calcaire revenait tous les 2,4 m sur toute
  // la façade : c'est cette récurrence-là, bien plus qu'une teinte, qui faisait lire
  // une image répétée. Le saut tombe dans le joint, où la dérivée d'écran explose sur
  // un pixel — c'est le fond de la rainure, et il est déjà à l'ombre.
  photo = vec4(vec3(b.tireBloc, b.tireAssise, b.tireFini) * 13.0, taille.relief);
}

// « כאדותא דימא » : dans chaque pierre la teinte roule en houle couchée le long du lit, et la pierre entière penche vers le clair ou le profond.
float houle(vec3 P, Bloc b){
  float phase = b.tireBloc * 6.2832;
  float creux = P.y / (6.0 * AMA) + 0.45 * sin(b.u / (9.0 * AMA) + phase) + 1.1 * grain(P / (8.0 * AMA));
  float onde = sin(creux * 6.2832 + phase);
  float penche = (b.dans.y - 0.5) * (b.tireFini * 2.0 - 1.0) + (b.dans.x - 0.5) * (b.tireBloc * 2.0 - 1.0) * 0.6;
  return clamp(0.45 + 0.28 * onde + 0.80 * penche + (b.tireFini - 0.5) * 0.35, 0.0, 1.0);
}

// Les trois marbres mêlés en mer, « כגלי הים… שהאבנים משונים במראיהן זו מזו » (Rashi sur Soucca 51b) : même formule que _mer() du blockout.
const vec3 MARBRE_PROFOND = ${vecteur(APPAREIL.marbreProfond)};
vec3 teinteDeLaMer(vec3 P, Bloc b){
  float leLong = P.x - P.z;
  float f = fract(P.y / (${flottant(APPAREIL.vague.hauteur)} * AMA) + (b.tireBloc - 0.5) * ${flottant(APPAREIL.vague.ecart)}
    ${APPAREIL.vague.rives.map(([longueur, depart, hauteur]) => `+ ${flottant(hauteur)} * sin(leLong * 6.2832 / (${flottant(longueur)} * AMA) + ${flottant(depart)})`).join(" ")});
  ${degradeGlsl([[0, [1, 1, 1]], ...APPAREIL.vague.teintes, [1, [1, 1, 1]]])}
}

void marbreHerode(vec3 P, vec3 N, out vec3 teinte, out vec3 pente, out float rugo, out vec4 photo){
  if (abs(N.y) > 0.7) {
    float usure;
    dalles(P, PAVAGE_DES_COURS, teinte, pente, rugo, usure, photo);
    return;
  }
  Appareil a = Appareil(ASSISE_HERODE, PIERRE_COURTE, PIERRE_LONGUE, DEBORD, JOINT_MARBRE, LISERE_MARBRE);
  Bloc b = tailler(P, N, a, litsDuBatiment(P, a));
  pente = b.pente;
#ifdef VAGUES
  vec3 marbre = teinteDeLaMer(P, b);
#else
  vec3 marbre = mix(vec3(1.0), MARBRE_PROFOND, houle(P, b));
#endif
  teinte = mix(marbre * FOND_DU_JOINT, marbre, b.creux);
  rugo = (b.tireBloc - 0.5) * 0.06;
  // Deux tirages du bloc sur chaque plan : celui de l'assise alignait la même veine sur tout le rang.
  photo = vec4(vec3(b.tireBloc, b.tireFini, b.tireBloc + b.tireFini) * 13.0, 1.0);
}

#ifdef FIBRE
flat varying vec3 vFibre;   // sens des fibres × demi-travers de la pièce (m) ; nul hors d'une pièce orientée
flat varying vec3 vCoeur;
// Le pendant de TEMOIN_DES_FIBRES (beit_hamikdash_visite.py) : du côté opposé, la pièce est ronde.
const vec3 TEMOIN_DES_FIBRES = vec3(0.23, 0.90, -0.37);
// q : le point dans le repère de sa pièce, xy en travers, z le long des fibres ; n : la normale dans ce repère.
struct Piece { vec3 fil; vec3 e1; vec3 e2; vec3 q; vec3 n; float travers; bool ronde; float graine; };
Piece mPiece;
float mGrisaille = 0.0;
void poserLaPiece(vec3 P, vec3 N){
  float travers = length(vFibre);
  vec3 fil = travers > 1e-4 ? vFibre / travers : vec3(0.0, 1.0, 0.0);
  vec3 haut = abs(fil.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
  vec3 e1 = normalize(haut - fil * dot(haut, fil));
  vec3 e2 = cross(fil, e1);
  vec3 d = P - vCoeur;
  mPiece = Piece(fil, e1, e2, vec3(dot(d, e1), dot(d, e2), dot(d, fil)), vec3(dot(N, e1), dot(N, e2), dot(N, fil)),
                 travers, dot(vFibre, TEMOIN_DES_FIBRES) < 0.0, alea3(vCoeur * 1.7 + 0.5));
}

// Une pièce de plus d'un mètre de large (plafond, lambris) est un assemblage de planches : chacune a sa photo, sa teinte et son joint.
const float LARGEUR_DE_PLANCHE = 0.30;
const float TRAVERS_D_UN_PLANCHER = 0.6;
bool estPlanchee(){ return mPiece.travers > TRAVERS_D_UN_PLANCHER; }
float enTravers(){ return abs(mPiece.n.x) > abs(mPiece.n.y) ? mPiece.q.y : mPiece.q.x; }
float graineDePlanche(float travers){
  return estPlanchee() ? alea1(floor(travers / LARGEUR_DE_PLANCHE) + mPiece.graine * 113.0) : mPiece.graine;
}
float jointDePlanche(){
  if (!estPlanchee()) return 0.0;
  float d = abs(fract(enTravers() / LARGEUR_DE_PLANCHE + 0.5) - 0.5) * LARGEUR_DE_PLANCHE;
  float pixel = empreinteMax();
  return (1.0 - smoothstep(0.0015, 0.0015 + pixel, d)) * (1.0 - smoothstep(0.01, 0.03, pixel));
}

// Le long du fil, des veines étirées ; d'une pièce à l'autre, une teinte à elle ; le long d'une même pièce, des taches lentes.
void filDuBois(float force, out vec3 teinte, out float rugo){
  float pixel = empreinteMax();
  vec3 graine = vec3(mPiece.graine * 17.0, mPiece.graine * 5.0, mPiece.graine * 11.0);
  float f = grain(vec3(mPiece.q.xy * 9.0, mPiece.q.z * 1.1), pixel * 9.0);
  float tache = grain(vec3(mPiece.q.xy * 2.5, mPiece.q.z * 0.6) + graine, pixel * 2.5);
  teinte = vec3(1.0 + ((f - 0.5) * 0.18 - fract(f * 7.0) * 0.06 + (graineDePlanche(enTravers()) - 0.5) * 0.18 + (tache - 0.5) * 0.25) * force);
  rugo = ((f - 0.5) * 0.10 + 0.06) * force;
}

// Le bois au soleil pâlit un peu par plaques, sans tourner au gris d'abandon : le Temple est entretenu.
float grisaille(){
  vec3 graine = vec3(mPiece.graine * 11.0, mPiece.graine * 17.0, mPiece.graine * 5.0);
  float plaque = smoothstep(0.3, 0.65, grain(vec3(mPiece.q.xy * 1.5, mPiece.q.z * 0.4) + graine, empreinteMax() * 1.5));
  return (0.10 + 0.15 * plaque) * (0.5 + 0.5 * mPiece.graine);
}

// Les fentes de séchage d'une pièce équarrie : de longs traits sombres le long du fil, par tronçons, sur une pièce sur trois.
float fentesDeSechage(){
  if (fract(mPiece.graine * 7.3) > 0.33) return 0.0;
  float pixel = empreinteMax();
  vec3 graine = vec3(mPiece.graine * 23.0, mPiece.graine * 7.0, 0.0);
  float trace = grain(vec3(mPiece.q.xy * 6.0, mPiece.q.z * 0.35) + graine, pixel * 6.0);
  float troncon = smoothstep(0.45, 0.65, grain(vec3(mPiece.q.xy * 3.0, mPiece.q.z * 0.8) + graine.yxz));
  float largeur = 0.012 + pixel * 3.0;
  return (1.0 - smoothstep(0.0, largeur, abs(trace - 0.5))) * troncon * (1.0 - smoothstep(0.004, 0.012, pixel));
}

float bout(){ return smoothstep(0.6, 0.85, abs(mPiece.n.z)); }

// Le bout d'une coupe prend la poussière et grisaille, par plaques ; la scie ou la hache y laisse ses traits.
float boutUse(){
  float pixel = empreinteMax();
  float plaque = grain(vec3(mPiece.q.xy * 14.0, mPiece.graine * 9.0), pixel * 14.0);
  float trait = grain(vec3(mPiece.q.x * 3.0, mPiece.q.y * 60.0, mPiece.graine * 3.0), pixel * 60.0);
  return 0.78 * (0.85 + 0.3 * plaque) * (0.92 + 0.16 * trait);
}

// Le bois d'été de chaque cerne, sombre, de 0 à 1. Une pièce sciée a laissé sa moelle hors d'elle ; une pièce ronde la garde au cœur.
const float CERNES_PAR_METRE = 110.0;
float cerne(){
  float angle = mPiece.graine * 6.2832;
  // Un arbre ne pousse pas droit : même au cœur d'un rondin, la moelle est à côté, et les cernes plus larges du côté du jour.
  vec2 sens = vec2(cos(angle), sin(angle));
  vec2 moelle = sens * mPiece.travers * (mPiece.ronde ? 0.08 + 0.17 * alea1(mPiece.graine * 97.0) : 0.6 + 1.6 * alea1(mPiece.graine * 97.0));
  vec2 r = mPiece.q.xy - moelle;
  float rayon = length(r) * (1.0 - 0.18 * dot(normalize(r + 1e-5), sens));
  float t = rayon * CERNES_PAR_METRE + 4.0 * grain(vec3(rayon * 9.0, mPiece.graine * 40.0, 0.0))
          + 2.5 * grain(vec3(mPiece.q.xy * 12.0, mPiece.graine * 40.0));
  float annee = alea1(floor(t) + mPiece.graine * 61.0);
  return mix(pow(fract(t), 3.0 + 6.0 * annee) * (0.5 + annee), 0.2, smoothstep(0.4, 1.0, empreinteMax() * CERNES_PAR_METRE));
}

// La fente de retrait d'un rondin sur deux, de la moelle vers l'écorce, sur un rayon tiré au hasard.
float fenteDeRetrait(){
  if (fract(mPiece.graine * 13.7) < 0.5) return 0.0;
  float r = length(mPiece.q.xy);
  float a = atan(mPiece.q.y, mPiece.q.x) - mPiece.graine * 6.2832;
  float ecart = abs(mod(a + 3.1416, 6.2832) - 3.1416) * r;
  float largeur = 0.012 * r / max(mPiece.travers, 1e-3);
  return (1.0 - smoothstep(largeur, largeur + empreinteMax(), ecart)) * smoothstep(0.1, 0.25, r / max(mPiece.travers, 1e-3));
}
#endif

#ifdef PAROKHET
uniform sampler2D uParokhet;   // rgb hauteur du bombé, a masque de la figure
varying vec2 vParokhet;        // la nappe au repos, simulée avec le rideau : le motif suit les plis
varying vec3 vVersU;           // dans le monde, les sens de u et de v sur l'étoffe : son repère tangent
varying vec3 vVersV;
#endif
#ifdef GRAVURE
uniform sampler2D uGravure;    // r hauteur du modelé
varying vec2 vGravure;
#endif

#ifdef NAPPE_PLATE
uniform sampler2D uNappeC;
uniform vec4 uCarreau;
uniform float uChroma;
uniform vec3 uMoyenne;
uniform float uRugoMoy;
// Une seule prise, sur l'axe que la face regarde : le blockout est en cubes, et trois prises doublaient l'image d'un vieil iPad.
vec4 nappePlate(vec3 p, vec3 N){
  vec3 a = abs(N);
  return texture2D(uNappeC, a.x > max(a.y, a.z) ? p.zy : a.y > a.z ? p.xz : p.xy);
}
#endif

#ifdef NAPPE
uniform sampler2D uNappeN;
uniform vec4 uCarreau;        // x carreaux/m, y couleur, z relief, w rugosité
uniform float uChroma;
#ifdef NAPPE_COULEUR
uniform sampler2D uNappeC;    // rgb albédo, a rugosité
uniform vec3 uMoyenne;
uniform float uRugoMoy;
#endif

// Trois prises pondérées par la normale de monde. La puissance 8 annule le mélange dès
// qu'on quitte l'arête d'un cube, et tout le blockout est en cubes : deux des trois
// prises n'y pèsent rien. Elles sont prises quand même — un branchement les rendrait
// plus chères que la texture qu'il évite, et la dérivée y deviendrait indéfinie.
vec3 poidsTri(vec3 N){
  vec3 w = pow(abs(N), vec3(8.0));
  return w / max(w.x + w.y + w.z, 1e-5);
}

vec4 nappe(sampler2D carte, vec3 p, vec3 w){
  return texture2D(carte, p.zy) * w.x + texture2D(carte, p.xz) * w.y
       + texture2D(carte, p.xy) * w.z;
}

// Toksvig : la normale qu'un mipmap moyenne raccourcit, et ce qu'elle perd est l'écart des pentes
// qu'un pixel couvre. Rendu en rugosité, il étale le reflet des pores au loin et en rasant, où il
// grésillait. Un texel plein garde ~0,4 % d'écart d'arrondi : sous 0,005, rien.
float mEcartNappe = 0.0;
float ecartDuTexel(vec3 n){ float l = clamp(length(n), 1e-3, 1.0); return max((1.0 - l) / l - 0.005, 0.0); }
float ecartTri(vec3 x, vec3 y, vec3 z, vec3 w){ return ecartDuTexel(x) * w.x + ecartDuTexel(y) * w.y + ecartDuTexel(z) * w.z; }

// La nappe ressort en PENTE de monde et pas en normale : le joint écrit et le grain
// photographié sont alors deux gradients qui s'additionnent, au lieu de deux normales
// qui se disputent la dernière. Une normale tangente (x, y, z) vient d'une hauteur dont
// le gradient vaut -xy/z ; le plancher sur z borne ce que rend un texel presque couché.
#ifdef NAPPE_FINE
// Un quart de tour par unité : la même nappe, posée dans un autre sens d'un bloc au suivant.
mat2 sens(float o){ float a = o * 1.5707963; float c = floor(cos(a) + 0.5), s = floor(sin(a) + 0.5); return mat2(c, s, -s, c); }
vec4 nappeOrientee(sampler2D carte, vec3 p, vec3 w, mat2 R, vec2 d){
  return texture2D(carte, R * p.zy + d) * w.x + texture2D(carte, R * p.xz + d) * w.y + texture2D(carte, R * p.xy + d) * w.z;
}
vec3 penteNappeOrientee(vec3 p, vec3 w, mat2 R, vec2 d){
  vec3 x = texture2D(uNappeN, R * p.zy + d).xyz * 2.0 - 1.0;
  vec3 y = texture2D(uNappeN, R * p.xz + d).xyz * 2.0 - 1.0;
  vec3 z = texture2D(uNappeN, R * p.xy + d).xyz * 2.0 - 1.0;
  mEcartNappe += ecartTri(x, y, z, w);
  vec2 sx = (-x.xy / max(x.z, 0.2)) * R, sy = (-y.xy / max(y.z, 0.2)) * R, sz = (-z.xy / max(z.z, 0.2)) * R;
  return vec3(0.0, sx.y, sx.x) * w.x + vec3(sy.x, 0.0, sy.y) * w.y + vec3(sz.x, sz.y, 0.0) * w.z;
}
#endif

vec3 penteNappe(vec3 p, vec3 w){
  vec3 x = texture2D(uNappeN, p.zy).xyz * 2.0 - 1.0;
  vec3 y = texture2D(uNappeN, p.xz).xyz * 2.0 - 1.0;
  vec3 z = texture2D(uNappeN, p.xy).xyz * 2.0 - 1.0;
  mEcartNappe += ecartTri(x, y, z, w);
  vec2 sx = -x.xy / max(x.z, 0.2), sy = -y.xy / max(y.z, 0.2), sz = -z.xy / max(z.z, 0.2);
  return vec3(0.0, sx.y, sx.x) * w.x + vec3(sy.x, 0.0, sy.y) * w.y
       + vec3(sz.x, sz.y, 0.0) * w.z;
}

#ifdef FIBRE
// Deux prises le long des fibres, dans le repère de la pièce et décalées d'une pièce à l'autre ; le bout n'en prend aucune.
// Sur une planche de plusieurs mètres, un carreau seul revenait tous les 60 cm, nœuds compris, en grille : il s'étire le long
// du fil, où le bois ne fait que filer, et une seconde prise décalée prend le relais par tronçons d'un mètre.
const float ETIREMENT_DU_FIL = 0.4;
const vec2 RELAIS_DU_FIL = vec2(0.47, 0.29);
vec3 poidsDuFil(){ vec3 w = pow(abs(mPiece.n), vec3(4.0, 4.0, 8.0)); return w / max(w.x + w.y + w.z, 1e-5); }
vec2 decalageDeLaPiece(){ return vec2(mPiece.graine * 7.13, fract(mPiece.graine * 31.7) * 3.71); }
float relaisDuFil(){ return smoothstep(0.32, 0.68, grain(vec3(mPiece.q.xy * 0.7, mPiece.q.z * 0.9 + mPiece.graine * 29.0))); }
vec2 surLeFil(vec2 travers_long, float carreau){
  float planche = graineDePlanche(travers_long.x);
  return travers_long * carreau * vec2(1.0, ETIREMENT_DU_FIL) + decalageDeLaPiece() + vec2(planche * 0.53, planche * 7.9);
}
vec4 priseDuFil(sampler2D carte, vec2 uv, vec4 moyenne){
  float r = relaisDuFil();
  vec4 c = mix(texture2D(carte, uv), texture2D(carte, uv + RELAIS_DU_FIL), r);
  return moyenne + (c - moyenne) * inversesqrt(r * r + (1.0 - r) * (1.0 - r));
}
vec4 nappeDuFil(sampler2D carte, float carreau, vec4 moyenne){
  vec3 w = poidsDuFil();
  return priseDuFil(carte, surLeFil(mPiece.q.yz, carreau), moyenne) * w.x
       + priseDuFil(carte, surLeFil(mPiece.q.xz, carreau), moyenne) * w.y + moyenne * w.z;
}
vec2 penteDuFil(vec2 uv){
  float r = relaisDuFil();
  vec3 a = texture2D(uNappeN, uv).xyz * 2.0 - 1.0, b = texture2D(uNappeN, uv + RELAIS_DU_FIL).xyz * 2.0 - 1.0;
  vec2 s = mix(-a.xy / max(a.z, 0.2), -b.xy / max(b.z, 0.2), r) * inversesqrt(r * r + (1.0 - r) * (1.0 - r));
  return s * vec2(1.0, ETIREMENT_DU_FIL);
}
vec3 penteNappeDuFil(float carreau){
  vec3 w = poidsDuFil();
  vec2 sa = penteDuFil(surLeFil(mPiece.q.yz, carreau)), sb = penteDuFil(surLeFil(mPiece.q.xz, carreau));
  return (mPiece.e2 * sa.x + mPiece.fil * sa.y) * w.x + (mPiece.e1 * sb.x + mPiece.fil * sb.y) * w.y;
}
#endif
#endif

#if defined(NAPPE_PLATE) || defined(NAPPE_COULEUR)
// porosite (Finition.relief) : un bloc scié garde moins de vacuoles qu'un bloc piqué, en couleur et en lustre comme en relief.
void teinterDeLaPhoto(vec4 c, float porosite, inout vec3 teinte, inout float rugo){
  vec3 rapport = c.rgb / uMoyenne;
  rapport = mix(vec3(dot(rapport, vec3(0.2126, 0.7152, 0.0722))), rapport, uChroma);
  // Poussé au-delà de 1, l'écart rendrait une vacuole négative.
  teinte *= max(mix(vec3(1.0), rapport, uCarreau.y * porosite), vec3(0.15));
  rugo += (c.a - uRugoMoy) * uCarreau.w * porosite;
}
#endif

// Ce que le temps fait à une paroi et qu'aucun blockout ne porte. La pluie de
// Jérusalem tombe l'hiver et descend : elle laisse des TRAÎNÉES, pas des taches, et
// c'est le seul vieillissement qui se lise en pierre plutôt qu'en défaut de matière.
// D'où un bruit étiré quatorze fois sur la hauteur, et un seuil haut — une paroi
// entièrement coulée serait sale, une paroi qui l'est par endroits est ancienne.
// force dit qui lave son parement : le Temple est en service et entretenu — le
// Mizbea'h est blanchi deux fois l'an (Middot 3:4) —, et une enceinte entièrement
// coulée s'y lit en ruine. La muraille des 500 amot et la ville la gardent entière.
void patiner(vec3 P, vec3 N, float force, inout vec3 teinte, inout float rugo){
  float debout = 1.0 - abs(N.y);
  float trainee = smoothstep(0.54, 0.90, grain(P * vec3(2.6, 0.19, 2.6), empreinteMax() * 2.6)) * debout * force;
  teinte *= mix(vec3(1.0), OMBRE_JOINT, trainee * 0.22);
  rugo += trainee * 0.10;
}

// La Menora est מִקְשָׁה, et « מְשֻׁקָּדִים » : « שהן מכין בפטיש העשת עד שיהיה כולו שקדים שקדים » (Rambam
// sur Mena'hot 3:7). Chaque coup laisse une cupule en amande, deux fois plus longue que large
// sur la verticale ; sa pente est celle du carré de la distance à son centre, écrite et non
// dérivée à l'écran. Elle s'efface quand la cupule passe sous le pixel.
const float AMANDE = 0.006, CREUX_AMANDE = 0.0004;
void facettesAmande(vec3 P, vec3 N, inout vec3 pente, inout float rugo){
  float fin = 1.0 - smoothstep(0.25, 0.7, empreinteMax() / AMANDE);
  if (fin <= 0.0) return;
  vec3 taille = vec3(AMANDE, 2.0 * AMANDE, AMANDE);
  vec3 q = P / taille, i = floor(q), f = fract(q);
  float d = 9.0; vec3 r = vec3(0.0);
  for (int x = -1; x <= 1; x++)
  for (int y = -1; y <= 1; y++)
  for (int z = -1; z <= 1; z++) {
    vec3 c = vec3(float(x), float(y), float(z));
    vec3 v = c + vec3(alea3(i + c), alea3(i + c + 17.0), alea3(i + c + 41.0)) - f;
    float dv = dot(v, v);
    if (dv < d) { d = dv; r = v; }
  }
  vec3 g = -2.0 * CREUX_AMANDE * r / taille;
  pente += (g - N * dot(g, N)) * fin;
  rugo += (d - 0.35) * 0.04 * fin;
}

#ifdef ERAFLURE
// Les barres de l'Arche, à l'épaule, ont rayé l'angle abattu des virages. Paliers à un multiple de cinq amot : la hauteur s'y lit au modulo.
const float PALIER = 5.0 * AMA, CREUX_SILLON = 0.0012;
const int SILLONS = 6;
void eraflures(vec3 P, vec3 N, vec3 t1, inout vec3 teinte, inout vec3 pente, inout float rugo){
  if (abs(N.y) > 0.5) return;
  float s = dot(P, t1), h = mod(P.y, PALIER), pixel = empreinte(vec3(0.0, 1.0, 0.0));
  float trace = 0.0, versLeHaut = 0.0;
  for (int k = 0; k < SILLONS; k++) {
    float i = float(k);
    float centre = 1.16 + 0.06 * i + 0.03 * (alea1(i * 7.3) - 0.5) + 0.02 * sin(s * (0.7 + alea1(i * 3.1)) + i)
                 + 0.010 * (bruit(vec3(s * 3.0, i * 5.0, 0.0)) - 0.5);
    float largeur = 0.002 + 0.007 * alea1(i * 11.7), vue = max(largeur, pixel);
    float tenue = smoothstep(0.30, 0.55, bruit(vec3(s * (1.6 + alea1(i * 2.9)) + i * 13.0, i, 1.0)));
    float d = (h - centre) / vue, profil = exp(-d * d) * tenue * largeur / vue;
    trace += profil;
    versLeHaut += -2.0 * d / vue * profil;
  }
  trace = min(trace, 1.0);
  float stries = mix(1.0, 0.55 + 0.45 * sin(h * 2600.0 + 6.0 * bruit(vec3(s * 40.0, 0.0, 2.0))), 1.0 - smoothstep(0.0006, 0.0018, pixel));
  float repoudre = 0.45 + 0.55 * smoothstep(0.30, 0.70, bruit(P * 9.0));
  float frais = trace * stries * repoudre, poli = exp(-pow((h - 1.31) / 0.10, 2.0)) * repoudre;
  // « וְצִפִּיתָ אֹתָם זָהָב » (Shemot 25:13) : la barre dorée a laissé de son or au fond des sillons.
  float dore = trace * smoothstep(0.80, 0.92, bruit(vec3(s * 70.0, h * 260.0, 3.0))) * (1.0 - smoothstep(0.0015, 0.004, pixel));
  teinte *= mix(vec3(1.0), vec3(1.55, 1.60, 1.72), frais) * (1.0 + 0.15 * poli);
  teinte = mix(teinte, vec3(2.6, 2.2, 1.2), 0.6 * dore);
  rugo -= 0.20 * frais + 0.10 * poli + 0.25 * dore;
  pente += vec3(0.0, 1.0, 0.0) * (CREUX_SILLON * versLeHaut * repoudre);
}
#endif

// Les trois ma'arakhot de chaque jour — grande, ketoret, kiyoum haesh — : leur centre en mètres de three (x, z), leur demi-côté
// en amot. Celle de Kippour ne brûle qu'un jour, et l'autel est reblanchi deux fois l'an (Middot 3:4).
const vec3 MAARAKHOT[3] = vec3[3](${["gedola", "ketoret", "kiyum"].map((nom) => maarakha(MIZBEACH.maarakhot[nom])).join(", ")});
// Les cotes de l'autel, en amot (Rambam, Beit HaBe'hira 2:7-9) ; ses angles en (x, z) de three.
const float Z_YESSOD = ${flottant(MIZBEACH.zYessod)}, Z_SIKRA = ${flottant(MIZBEACH.zSikra)}, Z_MAARAKHA = ${flottant(MIZBEACH.zMaarakha)}, RETRAIT_MIZBEACH = ${flottant(MIZBEACH.retrait)};
const vec2 MIZBEACH_NE = ${vecteur(MIZBEACH.nordEst)}, MIZBEACH_SO = ${vecteur(MIZBEACH.sudOuest)}, VERS_LE_SO = vec2(-RETRAIT_MIZBEACH, RETRAIT_MIZBEACH);
const float HAUT_MIZBEACH = Z_MAARAKHA * AMA;

// Chaux coulée au moule (Rambam, Beit HaBe'hira 2:16) et reblanchie au linge (Middot 3:4) : une face plane et mate, où ne se
// lisent que le grain, le geste du linge, la coulure du lait de chaux et le pied sali par la cour. Ni bosse, ni fissure, ni écaille.
const vec3 GESTE_A = vec3(0.940, 0.342, 0.0), GESTE_B = vec3(0.866, -0.5, 0.0);
float gesteDuLinge(vec3 P, vec3 t1, vec3 t2, vec3 sens, float pixel, out float creux){
  vec3 le_long = sens.x * t1 + sens.y * t2, en_travers = sens.x * t2 - sens.y * t1;
  vec3 q = le_long * dot(P, le_long) * 1.3 + en_travers * dot(P, en_travers) * 34.0;
  float trace = octave(q, pixel * 34.0);
  creux = octave(q + en_travers * 0.35, pixel * 34.0) - trace;
  return trace;
}
void chaux(vec3 P, vec3 N, out vec3 teinte, out vec3 pente, out float rugo){
  float pixel = empreinteMax();
  float debout = 1.0 - abs(N.y);
  vec3 t1 = normalize(abs(N.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : cross(N, vec3(0.0, 1.0, 0.0)));
  vec3 t2 = cross(N, t1);
  vec3 r = P * 13.0 + 7.3;
  float e = 0.12;
  float g = octave(TOUR * r, pixel * 13.0);
  pente = ((octave(TOUR * (r + t1 * e), pixel * 13.0) - g) * t1 + (octave(TOUR * (r + t2 * e), pixel * 13.0) - g) * t2) * (0.03 / e);
  // Deux passes du linge qui se croisent, chacune sur ses plages.
  float plage = grainOblique(P * 0.9 + 3.1, pixel * 0.9);
  float creuxA, creuxB;
  float traceA = gesteDuLinge(P, t1, t2, GESTE_A, pixel, creuxA), traceB = gesteDuLinge(P, t1, t2, GESTE_B, pixel, creuxB);
  float partA = smoothstep(0.35, 0.65, plage);
  pente += (mix(GESTE_B.x * t2 - GESTE_B.y * t1, GESTE_A.x * t2 - GESTE_A.y * t1, partA)) * mix(creuxB, creuxA, partA) * 0.05;
  float trace = mix(traceB, traceA, partA);
  // Le lait de chaux coule avant de prendre : des filets en relief, plus blancs que le fond, qui s'arrêtent où ils sèchent.
  float colonne = dot(P, t1) * 21.0;
  float filet = 1.0 - smoothstep(0.0, 0.16, abs(octave(vec3(colonne, 3.7, 0.0), pixel * 21.0) - 0.5));
  float fin_du_filet = octave(vec3(floor(colonne * 0.5), 9.1, 0.0), 0.0);
  float coulure = filet * debout * smoothstep(0.62, 0.80, octave(vec3(dot(P, t1) * 1.7, P.y * 0.5 + fin_du_filet * 5.0, 2.0), pixel * 1.7));
  pente += t1 * (octave(vec3(colonne + 0.4, 3.7, 0.0), pixel * 21.0) - octave(vec3(colonne - 0.4, 3.7, 0.0), pixel * 21.0)) * coulure * 0.10;
  // Une couche plus mince laisse passer le ton du mortier : à peine, par grandes plages.
  teinte = vec3(1.0 + (trace - 0.5) * 0.03 + coulure * 0.02) * mix(vec3(1.0), vec3(0.985, 0.975, 0.95), smoothstep(0.40, 0.75, plage));
  float pied = (1.0 - smoothstep(0.0, 0.7 * AMA, P.y)) * debout;
  teinte *= mix(vec3(1.0), OMBRE_JOINT, pied * 0.30 * (0.6 + 0.8 * g));
  rugo = (g - 0.5) * 0.08 + (trace - 0.5) * 0.05;
}

// Le sang d'une semaine sur la chaux : « כָּל עֶרֶב שַׁבָּת מְלַבְּנִים אוֹתוֹ בְמַפָּה מִפְּנֵי הַדָּמִים » (Middot 3:4).
// Séché, il brunit ; mince, il ne laisse qu'un lavis rosé. Coins et cotes du blockout, en mètres de three (x, z).
const vec3 SANG = vec3(0.40, 0.09, 0.07), LAVIS_SANG = vec3(0.80, 0.58, 0.52);
const vec2 ZERIQA_NE = (MIZBEACH_NE + VERS_LE_SO) * AMA, ZERIQA_SO = (MIZBEACH_SO - VERS_LE_SO) * AMA;
const vec2 YESSOD_SO = MIZBEACH_SO * AMA;

// Deux jets en diagonale, sous la ligne rouge, qui prennent le coin « כְּמִין גַּ״ם » (Rambam, Ma'asse HaKorbanot 5:6).
// Lancé du bassin, le sang s'écrase en éventail : plein au point d'impact, en doigts puis en gouttes autour, et il file vers le yessod.
const float IMPACT_ZERIQA = 3.3;
float zeriqa(vec3 P, vec2 coin, float pixel){
  float le_long = length(P.xz - coin) / AMA;
  float hauteur = P.y / AMA;
  vec2 depuis = vec2(le_long, (hauteur - IMPACT_ZERIQA) * 0.85);
  float loin = length(depuis), angle = atan(depuis.y, depuis.x);
  float doigts = grainOblique(vec3(angle * 3.0, loin * 0.6, coin.x), pixel * 3.0 / max(loin, 0.3));
  float eventail = 1.0 - smoothstep(0.25, 0.95, loin * (0.75 + 0.5 * doigts) + (grainOblique(P * 9.0 + coin.xyx, pixel * 9.0) - 0.5) * 0.4);
  float gouttes = smoothstep(0.70, 0.76, grainOblique(P * 38.0 + coin.xyx, pixel * 38.0))
                * (1.0 - smoothstep(1.0, 2.4, loin)) * smoothstep(0.4, 1.0, loin);
  // Ce qui n'a pas pris coule en filets d'un doigt, chacun à sa longueur.
  float colonne = (P.x + P.z) * 34.0;
  float rang = floor(colonne * 0.5);
  float file = (1.0 - smoothstep(0.0, 0.15, abs(octave(vec3(colonne, coin.y, 1.0), pixel * 34.0) - 0.5)))
             * step(0.55, octave(vec3(rang * 1.7, 2.0, coin.x), 0.0));
  float longueur = 0.6 + 2.2 * octave(vec3(rang, coin.x, 5.0), 0.0);
  float filet = file * (1.0 - smoothstep(0.2, 1.3, le_long)) * step(hauteur, IMPACT_ZERIQA)
              * smoothstep(IMPACT_ZERIQA - longueur - 0.3, IMPACT_ZERIQA - longueur, hauteur);
  return clamp(max(eventail, max(gouttes, filet * 0.85)), 0.0, 1.0) * step(Z_YESSOD + 0.02, hauteur) * step(hauteur, Z_SIKRA - 0.05);
}

// Le sang des 'hatatot, au doigt sur l'arête de chaque keren, « וְיוֹרֵד כְּנֶגֶד חֻדָּהּ שֶׁל קֶרֶן » (ibid. 5:7).
float arete(vec3 P, vec2 coin, float pixel){
  float loin = length(P.xz - coin) / AMA;
  float fin = Z_MAARAKHA - 0.4 + 1.0 * grainOblique(vec3(coin * 3.0, 1.0), 0.0) + (grainOblique(P * 5.0, pixel * 5.0) - 0.5) * 0.6;
  return (1.0 - smoothstep(0.12, 0.40, loin + (grainOblique(P * 9.0, pixel * 9.0) - 0.5) * 0.25))
       * smoothstep(fin, fin + 0.4, P.y / AMA);
}

void sang(vec3 P, vec3 N, inout vec3 teinte, inout float rugo){
  float pixel = empreinteMax(), debout = 1.0 - abs(N.y);
  float tache = 0.0;
  if (FAMILLE == 18) {
    tache = max(zeriqa(P, ZERIQA_NE, pixel), zeriqa(P, ZERIQA_SO, pixel)) * debout;
    // Les shirayim, versés sur le yessod ouest et sud, gagnent les deux « חֳטָמִין » du coin sud-ouest (Middot 3:2).
    float versant = length(P.xz - YESSOD_SO) / AMA + (grainOblique(P * 1.6 + 9.0, pixel * 1.6) - 0.5) * 3.0;
    // Sur le yessod seulement : la petite rampe qui y mène, à un cheveu de lui, n'en reçoit rien.
    float flaque = (1.0 - smoothstep(2.0, 7.0, versant)) * step(YESSOD_SO.x, P.x) * step(P.z, YESSOD_SO.y)
                 * smoothstep(0.7, 0.9, N.y) * (1.0 - smoothstep(Z_YESSOD + 0.05, Z_YESSOD + 0.25, P.y / AMA)) * step(Z_YESSOD - 0.1, P.y / AMA);
    tache = max(tache, flaque * 0.9);
  } else {
    for (int k = 0; k < 4; k++) {
      vec2 nord_est = MIZBEACH_NE + 2.0 * VERS_LE_SO, sud_ouest = MIZBEACH_SO - 2.0 * VERS_LE_SO;
      vec2 coin = vec2(k < 2 ? nord_est.x : sud_ouest.x, k % 2 == 0 ? nord_est.y : sud_ouest.y) * AMA;
      tache = max(tache, arete(P, coin, pixel) * 0.85);
    }
  }
  if (tache <= 0.0) return;
  float epais = grainOblique(P * 3.0 + 1.7, pixel * 3.0);
  teinte *= mix(vec3(1.0), mix(LAVIS_SANG, SANG, smoothstep(0.3, 0.8, epais) * 0.8 + 0.2), tache);
  rugo -= tache * 0.12;
}

void matiere(vec3 P, vec3 N, out vec3 teinte, out vec3 pente, out float rugo, out vec3 feu){
  teinte = vec3(1.0); pente = vec3(0.0); rugo = 0.0; feu = vec3(1.0);
  // Où la nappe se prend pour ce point, et ce que ce point en garde de relief : un
  // appareil recale son carreau sur chaque bloc et lui donne sa porosité, le reste la
  // lit d'un seul tenant.
  vec4 photo = vec4(0.0, 0.0, 0.0, 1.0);
  // Le détail se fond sur la distance à l'oeil. La borne a suivi l'appareil : des blocs
  // de huit à dix amot tiennent à deux cents mètres, là où le module d'une ama
  // scintillait passé quarante et laissait la moitié des cadres en volumes gris.
  float loin = distance(P, cameraPosition);
  vec3 vue = (P - cameraPosition) / loin;
  // Plancher d'incidence : vu par la tranche, un plan étirerait le pixel à l'infini.
  regard = Regard(vue, max(abs(dot(N, vue)), 0.02), vPixel);
#ifdef FIBRE
  poserLaPiece(P, N);
#endif
  float nettete = 1.0 - smoothstep(${PORTEES.teinte[0].toFixed(1)}, ${PORTEES.teinte[1].toFixed(1)}, loin);
  // Le relief se retire BIEN plus tôt que la couleur. Une teinte qui rétrécit sous le
  // pixel se moyenne toute seule ; une normale, non — elle bascule d'un pixel au
  // suivant et la façade se met à grésiller de blocs noirs et blancs.
  float finesse = 1.0 - smoothstep(${PORTEES.relief[0].toFixed(1)}, ${PORTEES.relief[1].toFixed(1)}, loin);
#ifdef PIERRE_POSEE
  pierrePosee(P, N, teinte, pente, rugo, photo);
#elif defined(MARCHES_NIKANOR)
  marcheNikanor(P, N, teinte, pente, rugo, photo);
#else
  if (FAMILLE == 1 || FAMILLE == 14) {   // le pourtour, et la muraille des 500 amot
    appareil(P, N, Appareil(ASSISE, PIERRE_COURTE, PIERRE_LONGUE, DEBORD, JOINT, LISERE), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 13) {          // le dallage des cours : rangées, et lustre
    float usure;
    dalles(P, PAVAGE_DES_COURS, teinte, pente, rugo, usure, photo);
    // Une dalle passée est plus sombre ET plus lisse. C'est ce lustre, et non la
    // teinte, qui sépare une cour lavée d'une esplanade de grès ; même lecture qu'au
    // blockout, où l'usure descend la rugosité de 0,60 à 0,42. Le dallage entier est
    // poli de trois quarts de cran de plus : à un demi il se lisait mat, à un cran entier mouillé.
    rugo -= usure * 0.18 + 0.085;
  }
  else if (FAMILLE == 22 || FAMILLE == 23) {   // la place du Kotel : pavé en rangs étroits, grandes dalles devant le mur
    float usure;
    Pavage pavage = Pavage(1.6, vec2(2.0, 3.2), 0.08, 0.0);
    if (FAMILLE == 22) pavage = Pavage(0.9, vec2(1.3, 2.2), 0.14, 0.0);
    dalles(P, pavage, teinte, pente, rugo, usure, photo);
    rugo -= usure * 0.18;
  }
  else if (FAMILLE == 19) {
    appareil(P - vec3(0.0, Z_PLACE_KOTEL * AMA, 0.0), N, Appareil(2.2917, 2.0, 6.0, DEBORD, 0.02, 0.3), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 20) {
    appareil(P - vec3(0.0, Z_KOTEL_OMEYYADE * AMA, 0.0), N, Appareil(1.6667, 1.5, 2.5, DEBORD, JOINT, 0.0), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 21) {
    appareil(P - vec3(0.0, Z_KOTEL_MAMELOUK * AMA, 0.0), N, Appareil(0.9926, 1.0, 1.6, DEBORD, JOINT, 0.0), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 11) {          // la ville : de la pierre de pays, pas du gazit
    appareil(P, N, Appareil(0.8, 1.5, 2.5, DEBORD, JOINT, LISERE), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 10) {          // tambour de colonne : pas de joint vertical
    // Sur un cylindre le joint vertical était pire qu'inutile : la face choisit son axe
    // sur la normale, qui bascule quatre fois autour du fût, et la trame sautait quatre
    // fois par colonne.
    appareil(P, N, Appareil(1.4, 1.0e4, 1.0e4, 0.0, JOINT, LISERE), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 26) {          // un bloc d'une pièce : ni lit ni joint
    appareil(P, N, Appareil(1.0e4, 1.0e4, 1.0e4, 0.0, JOINT, LISERE), teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 9) {           // le bâtiment : trois marbres, polis et veinés
    marbreHerode(P, N, teinte, pente, rugo, photo);
  }
  else if (FAMILLE == 2) {                                   // marbre : veines lentes
    float v = grain(P * vec3(2.2, 5.0, 2.2) + grain(P * 1.1) * 2.0, empreinteMax() * 5.0);
    teinte = vec3(1.0 + (v - 0.5) * 0.13);
    rugo = (v - 0.5) * 0.06;
  }
  else if (FAMILLE == 3 || FAMILLE == 17) {                // métal battu au marteau, ou coulé et poli
    // La nappe apporte le terni et les éraflures, pas les creux : une tôle laminée n'en
    // a pas. Or l'or du Heikhal est BATTU, et un creux de marteau ne se voit qu'au
    // reflet — c'est là, et jamais dans la teinte, que se joue le métal. uMartelage
    // dit de combien (MARTELAGE du blockout) : le bronze coulé du Kiyor n'en garde qu'un quart.
    // Le gradient se prend dans le plan de la face, pas sur les axes du monde : ces
    // feuilles couvrent des murs verticaux autant que des dessus de table.
    vec3 q = P * 6.0;
    vec3 t1 = normalize(abs(N.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : cross(N, vec3(0.0, 1.0, 0.0)));
    vec3 t2 = cross(N, t1);
    float e = 0.10;
    float g = grain(q, empreinteMax() * 6.0);
    pente = ((grain(q + t1 * e, empreinteMax() * 6.0) - g) * t1 + (grain(q + t2 * e, empreinteMax() * 6.0) - g) * t2) * (0.055 * uMartelage / e);
    teinte = vec3(1.0 + (g - 0.5) * 0.05);
    rugo = (g - 0.5) * 0.10 * uMartelage;
    if (FAMILLE == 17) facettesAmande(P, N, pente, rugo);
  }
#ifdef FIBRE
  else if (FAMILLE == 4 || FAMILLE == 16) {                // bois : fil étiré le long de la pièce, cernes au bout
    // Le fil reste écrit — une planche de cèdre du Heikhal fait 20 amot de haut, et
    // aucune nappe d'un mètre ne porte une veine de cette longueur. Le lambris le garde
    // à moitié : c'est un bois choisi et poli.
    filDuBois(FAMILLE == 16 ? 0.5 : 1.0, teinte, rugo);
    float b = bout();
    float fente = mPiece.ronde ? fenteDeRetrait() : 0.0;
    teinte *= 1.0 - 0.55 * jointDePlanche() * (1.0 - b);
    teinte *= mix(1.0 - 0.4 * fentesDeSechage() * (FAMILLE == 16 ? 0.0 : 1.0), (1.0 - 0.35 * cerne()) * (1.0 - 0.6 * fente) * boutUse(), b);
    rugo += 0.10 * b;
    // Le lambris est à l'abri, dans le Heikhal : il garde sa couleur.
    if (FAMILLE == 4) mGrisaille = grisaille();
  }
#endif
  else if (FAMILLE == 5) {                                   // étoffe
    // La trame vient de la nappe : le sinus qui la portait valait 38 périodes au mètre
    // et grésillait dès deux pas de recul, ce qu'aucun mipmap ne pouvait rattraper.
    teinte = vec3(1.0 + (grain(P * 45.0, empreinteMax() * 45.0) - 0.5) * 0.10);
    rugo = -0.03;
#ifdef PAROKHET
    // Le motif tissé, lu sur la nappe au repos (vParokhet, 20 × 40 amot) : il suit l'étoffe
    // dans ses plis et sur le rabat. La hauteur (r) se dérive en pente, comme le joint d'un
    // bloc, et (g, b) choisit la face qui affleure. La pente se pose sur les sens de u et de v
    // que l'étoffe porte (orienterLeTissage), ramenés dans le plan ombré.
    vec2 uv = vParokhet;
    vec2 pas = TEXEL_PAROKHET * 2.0;
    float dU = texture2D(uParokhet, uv + vec2(pas.x, 0.0)).r - texture2D(uParokhet, uv - vec2(pas.x, 0.0)).r;
    float dV = texture2D(uParokhet, uv + vec2(0.0, pas.y)).r - texture2D(uParokhet, uv - vec2(0.0, pas.y)).r;
    vec3 versU = normalize(vVersU - N * dot(N, vVersU) + vec3(1e-6));
    vec3 versV = normalize(vVersV - N * dot(N, vVersV) + vec3(1e-6));
    pente = BOMBE_PAROKHET * (versV * dV / (2.0 * pas.y * 40.0 * AMA) + versU * dU / (2.0 * pas.x * 20.0 * AMA));
    vec4 tisse = texture2D(uParokhet, uv);
    vec3 face = mix(mix(FOND_PAROKHET, CHAUD_PAROKHET, tisse.b),
                    mix(CLAIR_PAROKHET, CLAIR_CHAUD_PAROKHET, tisse.b), tisse.g);
    teinte *= face / FOND_PAROKHET;
#endif
  }
  else if (FAMILLE == 6) {                                   // eau : ride lente
    // La ride se voit au reflet, pas à la teinte : c'est la seule famille hors pierre
    // dont la hauteur vaille une pente, et son bruit se dérive au pas fini, en monde.
    vec3 q = P * 5.5 + vec3(0.0, uTemps * 0.12, 0.0);
    float r = grain(q);
    float e = 0.03;
    pente = vec3(grain(q + vec3(e, 0.0, 0.0)) - grain(q - vec3(e, 0.0, 0.0)), 0.0,
                 grain(q + vec3(0.0, 0.0, e)) - grain(q - vec3(0.0, 0.0, e))) * (0.35 / e);
    teinte = vec3(1.0 + (r - 0.5) * 0.08);
    rugo = -0.02;
  }
  else if (FAMILLE == 7) {                                   // enduit à la chaux
    float g = grain(P * 11.0, empreinteMax() * 11.0), fin = grain(P * 47.0, empreinteMax() * 47.0);
    teinte = vec3(1.0 + (g - 0.5) * 0.20 + (fin - 0.5) * 0.09);
    rugo = (g - 0.5) * 0.12;
  }
  else if (FAMILLE == 15) {                                  // rocher nu : ni joint ni lit
    // Relief dérivé dans le plan de la face, comme le métal.
    vec3 t1 = normalize(abs(N.y) > 0.7 ? vec3(1.0, 0.0, 0.0) : cross(N, vec3(0.0, 1.0, 0.0)));
    vec3 t2 = cross(N, t1);
    vec3 q = P * 7.0;
    float e = 0.08;
    float g = grainNorme(q);
    pente = ((grainNorme(q + t1 * e) - g) * t1 + (grainNorme(q + t2 * e) - g) * t2) * (0.30 / e);
    teinte = vec3(0.80 + grainNorme(P * 2.2 + 17.0) * 0.40 + (grainNorme(P * 40.0) - 0.5) * 0.12);
    rugo = 0.10;
#ifdef ERAFLURE
    eraflures(P, N, t1, teinte, pente, rugo);
#endif
  }
  else if (FAMILLE == 12) {                                  // gehalim : les braises
    // Le charbon se lit à deux échelles : des morceaux qui se cassent, et le réseau de
    // fentes où le rouge affleure entre eux. Le maillage ne porte que le tas.
    // Un charbon fait la taille d'un poing, une fente celle d'un doigt : au mètre, le
    // réseau se lisait en coulée de lave.
    vec3 q = P * 15.0;
    float e = 0.014;
    pente = vec3(grain(q + vec3(e, 0.0, 0.0)) - grain(q - vec3(e, 0.0, 0.0)), 0.0,
                 grain(q + vec3(0.0, 0.0, e)) - grain(q - vec3(0.0, 0.0, e))) * (0.13 / e);
    // Le creux entre deux charbons, et la fente qui court sur l'un d'eux. La fente est
    // une CRÊTE de bruit, pas un seuil : un seuil donne des plaques, une crête un trait.
    float creux = 1.0 - smoothstep(0.34, 0.62, grainNorme(P * 8.0));
    float fente = 1.0 - smoothstep(0.0, 0.06, abs(grainNorme(P * 21.0) - 0.5));
    // En plein jour un bûcher est GRIS : la cendre en couvre la moitié, et le rouge ne
    // sort qu'où une fente tombe dans un creux. Un charbon qui rougeoie sur toute sa
    // surface est de la lave.
    float cendre = smoothstep(0.40, 0.74, grainNorme(P * 2.4 + 31.0)) * smoothstep(0.0, 0.6, N.y);
    teinte = mix(vec3(0.07 + 0.16 * grainNorme(q) + 0.06 * grainNorme(P * 44.0)),
                 vec3(1.75, 1.66, 1.52), cendre);
    rugo = 0.32 - fente * 0.20;
    // Le tirage passe par le rewa'h entre les gzirin : la braise RESPIRE, lentement.
    // Un clignotement rapide se lit en néon, pas en feu.
    float souffle = 0.5 + 0.5 * bruit(P * 0.9 + vec3(0.0, uTemps * 0.5, 0.0));
    float coeur = fente * creux * souffle * (1.0 - cendre);
    feu = vec3(0.85 * coeur) * (vec3(1.0) + vec3(0.0, 0.5, 1.1) * coeur * coeur);
  }
  else if (FAMILLE == 18) {
    chaux(P, N, teinte, pente, rugo);
    sang(P, N, teinte, rugo);
  }
  else if (FAMILLE == 8) {                                   // la chaux du sommet, prise par le feu
    chaux(P, N, teinte, pente, rugo);
    float pixel = empreinteMax();
    float dessus = smoothstep(0.5, 0.9, N.y) * step(HAUT_MIZBEACH - 0.1, P.y) * step(P.y, HAUT_MIZBEACH + 0.3 * AMA);
    // Le feu est à deux amot du bord : la paroi ne noircit pas, la pluie y descend la cendre du sommet en traînées qui s'épuisent.
    float sous_la_levre = (HAUT_MIZBEACH - P.y) / AMA;
    float trainee = smoothstep(0.50, 0.85, grainOblique(P * vec3(3.4, 0.16, 3.4), pixel * 3.4))
                  * (1.0 - smoothstep(0.2, 2.6, sous_la_levre)) * step(0.0, sous_la_levre) * (1.0 - abs(N.y));
    // À quelle distance du bûcher le plus proche, en amot ; négative dessous.
    float pres = 99.0;
    for (int k = 0; k < 3; k++) {
      vec2 ecart = abs(P.xz - MAARAKHOT[k].xy) / AMA - MAARAKHOT[k].z;
      pres = min(pres, length(max(ecart, 0.0)) + min(max(ecart.x, ecart.y), 0.0));
    }
    // Aucune limite droite : le feu lèche, la cendre vole. Trois octaves déplacent chaque seuil.
    float large = grainOblique(P * 1.3 + 4.0, pixel * 1.3) - 0.5, moyen = grainOblique(P * 4.5 + 2.0, pixel * 4.5) - 0.5;
    float poudre = grainOblique(P * 13.0, pixel * 13.0) - 0.5, fin = grainOblique(P * 38.0, pixel * 38.0) - 0.5;
    float lisiere = pres + large * 1.4 + moyen * 0.6 + poudre * 0.25;
    // La chaux cuit et noircit au pied d'un bûcher, sur une ama, et grise encore un peu plus loin.
    float brulure = 1.0 - smoothstep(-0.3, 1.3, lisiere);
    float fumee = 1.0 - smoothstep(0.5, 4.0, lisiere);
    float suie = max(trainee * 0.55, dessus * (brulure * 0.85 + fumee * 0.16));
    // La cendre retombe en poussière, serrée près du feu, clairsemée au loin : un grain, pas des plaques.
    float retombee = 1.0 - smoothstep(0.0, 8.0, pres + large * 2.0);
    float semis = 0.45 * (large + 0.5) + 0.30 * (moyen + 0.5) + 0.25 * (poudre + 0.5) + fin * 0.25;
    float cendre = smoothstep(0.62 - 0.30 * retombee, 0.82 - 0.22 * retombee, semis) * dessus;
    // Des miettes de charbon ont roulé du bûcher.
    float miettes = smoothstep(0.30, 0.36, fin) * smoothstep(0.1, 0.3, moyen + 0.35 * retombee) * (1.0 - smoothstep(0.5, 3.5, lisiere)) * dessus;
    float ec = 0.03;
    pente += vec3(grainOblique((P + vec3(ec, 0.0, 0.0)) * 13.0, pixel * 13.0) - 0.5 - poudre, 0.0,
                  grainOblique((P + vec3(0.0, 0.0, ec)) * 13.0, pixel * 13.0) - 0.5 - poudre) * (0.05 / ec) * max(cendre, brulure * dessus);
    vec3 brule = mix(vec3(1.0), NOIR_SUIE * (1.0 + poudre * 0.5 + fin * 0.4), suie);
    teinte *= mix(brule, GRIS_CENDRE * (1.45 + poudre * 0.25 + fin * 0.25), cendre * 0.75);
    teinte *= mix(vec3(1.0), NOIR_SUIE * 0.6, miettes);
    rugo += suie * 0.16 + cendre * 0.10;
    sang(P, N, teinte, rugo);
  }
#ifdef FIBRE
  else if (FAMILLE == 25) {                                  // gzirin : écorce, aubier cerné au bout, charbon en écailles, cendre
    float pixel = empreinteMax();
    // Le feu prend une bûche par plaques : la brûlure du lit décide de la part, un bruit de l'endroit.
    float pris = smoothstep(-0.25, 0.25, uBrulure * 1.5 - 0.25 - grainOblique(P * 3.0, pixel * 3.0));
    // Le charbon de bois se fend en carreaux : une crête de bruit, comme la braise.
    float ecaille = grainOblique(P * 24.0, pixel * 24.0);
    float fente = (1.0 - smoothstep(0.0, 0.07, abs(ecaille - 0.5))) * pris;
    // Le relief de l'écorce vient de la nappe ; coupée, la bûche montre son aubier cerné, bordé d'écorce.
    float b = bout();
    float aLEcorce = smoothstep(0.80, 0.86, length(mPiece.q.xy) / max(mPiece.travers, 1e-3));
    float plaque = grain(vec3(mPiece.q.xy * 4.0, mPiece.q.z * 1.2) + mPiece.graine * 13.0, pixel * 4.0);
    vec3 ecorce = vec3(0.26, 0.21, 0.165) * (0.8 + 0.4 * mPiece.graine) * mix(vec3(0.82, 0.84, 0.86), vec3(1.12, 1.06, 1.0), plaque);
    vec3 aubier = vec3(0.50, 0.38, 0.25) * (1.0 - 0.35 * cerne()) * (1.0 - 0.7 * fenteDeRetrait()) * boutUse() / 0.78;
    vec3 bois = mix(ecorce, mix(aubier, ecorce, aLEcorce), b);
    vec3 charbon = vec3(0.035, 0.033, 0.033) * (0.7 + 0.9 * ecaille) * (1.0 - 0.6 * fente);
    float cendre = smoothstep(0.50, 0.72, grainOblique(P * 6.0 + 3.0, pixel * 6.0)) * smoothstep(0.1, 0.9, N.y) * pris;
    teinte = mix(mix(bois, charbon, pris), GRIS_CENDRE * 1.25, cendre * 0.8) / ${BUCHE_NEUTRE.toFixed(2)};
    rugo = 0.15 - fente * 0.2 + 0.08 * b;
  }
#endif
#endif
  // Le dehors seulement : le Heikhal n'a pas vu la pluie, et l'enduit se refait.
  if (FAMILLE == 1 || FAMILLE == 10 || FAMILLE == 11 || FAMILLE == 14 || FAMILLE >= 19) patiner(P, N, exposition(), teinte, rugo);
#ifdef GRAVURE
  // Le modelé d'une plaque gravée, dérivé de la carte au pas du texel. u de la tuile
  // court le long de la paroi — l'axe x de Blender sur un mur nord ou sud, l'axe y
  // (le -z de three) sur un mur ouest — et v monte. Les flancs de la taille ne portent
  // pas de modelé.
  {
    vec3 tu = abs(N.z) > abs(N.x) ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 0.0, -1.0);
    vec2 pas = vec2(TEXEL_GRAVURE, 0.0);
    float dU = texture2D(uGravure, vGravure + pas.xy).r - texture2D(uGravure, vGravure - pas.xy).r;
    float dV = texture2D(uGravure, vGravure + pas.yx).r - texture2D(uGravure, vGravure - pas.yx).r;
    pente += (RELIEF_GRAVURE * TAILLE_TUILE / CADRE_GRAVURE / (2.0 * TEXEL_GRAVURE))
           * (dU * tu + dV * vec3(0.0, 1.0, 0.0)) * (1.0 - step(0.5, abs(N.y)));
    float sousSesAbords = texture2D(uGravure, vGravure, ABORDS_GRAVURE).r - texture2D(uGravure, vGravure).r;
    teinte *= mix(1.0, CREUX_GRAVURE, smoothstep(0.0, PROFONDEUR_CREUX, sousSesAbords) * (1.0 - step(0.5, abs(N.y))));
  }
#endif
  teinte = mix(vec3(1.0), teinte, nettete);
  pente *= finesse;
  rugo *= nettete;
#ifdef IRREGULARITE
  pente += mInclinaison;
#endif
  // La nappe passe APRÈS ces trois fondus, et n'en subit aucun : son fondu à elle est
  // le mipmap, qui la ramène à sa moyenne — donc à un rapport de 1 — exactement quand
  // elle cesse de tenir sous le pixel. L'y soumettre en plus l'effacerait à seize
  // mètres, là où le grain de la pierre porte encore.
#ifdef NAPPE_PLATE
  vec4 c = nappePlate(P * uCarreau.x + photo.xyz, N);
  teinterDeLaPhoto(c, photo.w, teinte, rugo);
#endif
#ifdef NAPPE
  vec3 p = P * uCarreau.x;
  vec3 pb = p + photo.xyz;      // le carreau recalé sur le bloc, quand il y a des blocs
  vec3 w = poidsTri(N);
#ifdef NAPPE_FINE
  // Deux prises tournées l'une de l'autre, mêlées par plages d'un mètre : le carreau n'a plus de période qu'on reconnaisse.
  // Le mélange se renormalise, sans quoi l'écart à la moyenne fondrait là où les deux prises se partagent.
  mat2 sensA = sens(floor(fract(photo.x * 0.731 + photo.y * 0.177) * 4.0)), sensB = sens(floor(fract(photo.z * 0.519 + 0.25) * 4.0));
  const vec2 DECALAGE = vec2(0.37, 0.61);
  float melange = smoothstep(0.30, 0.58, grain(P / 0.9));
  float garde = inversesqrt(melange * melange + (1.0 - melange) * (1.0 - melange));
  pente += mix(penteNappeOrientee(pb, w, sensA, vec2(0.0)), penteNappeOrientee(pb, w, sensB, DECALAGE), melange) * (garde * uCarreau.z * photo.w);
  mEcartNappe *= 0.5 * pow2(garde * uCarreau.z * photo.w);
#elif defined(FIBRE)
  pente += penteNappeDuFil(uCarreau.x) * uCarreau.z;
#else
  pente += penteNappe(pb, w) * (uCarreau.z * photo.w);
  mEcartNappe *= pow2(uCarreau.z * photo.w);
#endif
#ifdef NAPPE_COULEUR
#ifdef NAPPE_FINE
  vec4 c = mix(nappeOrientee(uNappeC, pb, w, sensA, vec2(0.0)), nappeOrientee(uNappeC, pb, w, sensB, DECALAGE), melange);
  c = max(vec4(uMoyenne, uRugoMoy) + (c - vec4(uMoyenne, uRugoMoy)) * garde, vec4(0.03));
#elif defined(FIBRE)
  vec4 c = nappeDuFil(uNappeC, uCarreau.x, vec4(uMoyenne, uRugoMoy));
#else
  vec4 c = nappe(uNappeC, pb, w);
#endif
  // Une seconde échelle cinq fois plus lente, projetée à plat : ce sont des taches, pas
  // du grain, et une seule prise suffit à les porter. C'est elle qui empêche l'œil de
  // reconnaître le carreau et de voir un papier peint là où il y a de la pierre.
  // Elle se prend sur le carreau NON recalé : recalées bloc à bloc, ces taches-là
  // cesseraient d'être grandes et retomberaient au rang de moucheture.
#ifdef NAPPE_FINE
  // En projection à plat, sur une paroi, la tache ne varie que d'un côté : la nappe contrastée s'y étirait en bandes verticales.
  c.rgb *= mix(vec3(1.0), nappe(uNappeC, p * 0.2, w).rgb / uMoyenne, 0.35);
#elif defined(FIBRE)
  c.rgb *= mix(vec3(1.0), nappeDuFil(uNappeC, uCarreau.x * 0.2, vec4(uMoyenne, uRugoMoy)).rgb / uMoyenne, 0.35);
#else
  c.rgb *= mix(vec3(1.0), texture2D(uNappeC, p.xz * 0.2).rgb / uMoyenne, 0.35);
#endif
  teinterDeLaPhoto(c, photo.w, teinte, rugo);
#endif
#endif
}
`;

// Three range les lampes ponctuelles sans carte d'ombre après les autres : une salle à lueurs n'en reçoit que les siennes.
function lampesSansOmbreHorsDesSalles(morceau) {
  if (!morceau.includes(LAMPE_SANS_OMBRE)) throw new Error("la boucle des lampes a changé : celles sans ombre passent les murs des salles");
  return morceau.replace(LAMPE_SANS_OMBRE, `if (mHorsDesSalles < 0.0) mHorsDesSalles = horsDesSalles(vMonde);
      directLight.color *= mHorsDesSalles;`);
}

/**
 * Le morceau de three, sa boucle directionnelle encadrée : ce qu'elle ajoute est repris par la pénombre.
 * Sur une matière cuite, l'appoint — la seule directionnelle sans ombre, que three range après le
 * soleil — s'écarte dans `mAppoint` : sans ombre, il traversait les murs des salles.
 */
function soleilEnPenombre() {
  const morceau = lampesSansOmbreHorsDesSalles(THREE.ShaderChunk.lights_fragment_begin);
  const avant = "#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )";
  const apres = "#if ( NUM_RECT_AREA_LIGHTS > 0 ) && defined( RE_Direct_RectArea )";
  const appel = "RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );";
  const debut = morceau.indexOf(avant), fin = morceau.indexOf(apres);
  const boucle = morceau.slice(debut, fin);
  if (debut < 0 || fin < 0 || !boucle.includes(appel)) throw new Error("three a changé lights_fragment_begin : pénombre perdue");
  const ecartee = boucle.replace(appel, `
    #if defined( USE_LIGHTMAP ) && ( UNROLLED_LOOP_INDEX >= NUM_DIR_LIGHT_SHADOWS )
      ${appel.replace("reflectedLight )", "mAppoint )")}
    #else
      ${appel}
    #endif`);
  return morceau.slice(0, debut)
    + "ReflectedLight avantSoleil = reflectedLight;\n"
    + "ReflectedLight mAppoint = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );\n"
    + ecartee
    + "reflectedLight.directDiffuse = mix(avantSoleil.directDiffuse, reflectedLight.directDiffuse, mPenombre);\n"
    + "reflectedLight.directSpecular = mix(avantSoleil.directSpecular, reflectedLight.directSpecular, mPenombre);\n"
    + lueursDeLaSalle("vMonde")   // la pénombre ne les touche pas
    + morceau.slice(fin);
}

// Un morceau que three aurait renommé laissait la greffe sans effet, et la matière nue sans rien dire.
// Le reflet d'une sonde de cour, lu au point et non au centre : le rayon réfléchi est recoupé avec la boîte de la cour.
// Hors de la boîte, l'or d'une façade qui la dépasse, il garde sa direction.
function environnementEnBoite() {
  const repere = "reflectVec = inverseTransformDirection( reflectVec, viewMatrix );";
  const morceau = THREE.ShaderChunk.envmap_physical_pars_fragment;
  if (!morceau.includes(repere)) throw new Error(`three a changé ${repere} : sonde non projetée`);
  return /* glsl */`
    uniform vec3 uSondeMin, uSondeMax, uSondeCentre;
    #ifdef FOYER
    uniform vec3 uFoyer;
    #endif
    vec3 recouperLaBoite(vec3 d){
      if (any(lessThan(vMonde, uSondeMin)) || any(greaterThan(vMonde, uSondeMax))) return d;
      vec3 sortie = max((uSondeMax - vMonde) / d, (uSondeMin - vMonde) / d);
      return normalize(vMonde + d * min(min(sortie.x, sortie.y), sortie.z) - uSondeCentre);
    }
` + morceau.replace(repere, repere + "\nreflectVec = recouperLaBoite(reflectVec);");
}

const greffable = (source) => ({
  source,
  greffer(repere, greffe) {
    if (!source.includes(repere)) throw new Error(`three a changé ${repere} : matière non habillée`);
    return greffable(source.replace(repere, greffe));
  },
});

/**
 * Branche le calcul procédural sur une matière standard, sans la remplacer : le
 * modèle d'éclairage, les ombres et le tonemapping de three restent ceux d'origine.
 */
function composantes(index, nombre) {
  const parent = Int32Array.from({ length: nombre }, (_, i) => i);
  const racine = (i) => {
    while (parent[i] !== i) i = parent[i] = parent[parent[i]];
    return i;
  };
  for (let t = 0; t < index.length; t += 3) {
    const a = racine(index[t]);
    parent[racine(index[t + 1])] = a;
    parent[racine(index[t + 2])] = a;
  }
  return Int32Array.from({ length: nombre }, (_, i) => racine(i));
}

// Le vert de la couleur numérote le mur dont un morceau fait partie (beit_hamikdash_visite.py) : ses morceaux prennent tous la boîte du mur.
function rattacherAuxMurs(racines, couleur) {
  if (!couleur) return racines;
  const murs = new Map();
  return racines.map((racine, i) => {
    const mur = Math.round(couleur.getY(i) * 65535);
    if (!mur) return racine;
    if (!murs.has(mur)) murs.set(mur, racine);
    return murs.get(mur);
  });
}

// Chaque morceau d'un seul tenant reçoit sa boîte dans le monde, celle de son mur s'il en est un : les joints de `tailler` s'y calent.
export function calerLesAssises(maillage) {
  if (maillage.material.name === "Pierre_posee") return;
  const famille = FAMILLES[maillage.material.name.replace(/_grave$/, "")];
  const { geometry } = maillage;
  if (!PROFIL.textures.assises || !CALEES.has(famille) || !geometry.index) return;
  const { count } = geometry.attributes.position;
  const racines = rattacherAuxMurs(composantes(geometry.index.array, count), geometry.attributes.color);
  maillage.updateWorldMatrix(true, false);
  const sommets = sommetsDansLeMonde(maillage), min = new Float64Array(count * 3).fill(Infinity), max = new Float64Array(count * 3).fill(-Infinity);
  for (let i = 0; i < count; i++) for (let axe = 0; axe < 3; axe++) {
    const valeur = sommets[i * 3 + axe], borne = racines[i] * 3 + axe;
    if (valeur < min[borne]) min[borne] = valeur;
    if (valeur > max[borne]) max[borne] = valeur;
  }
  const bornesMin = new Float32Array(count * 3), bornesMax = new Float32Array(count * 3);
  for (let i = 0; i < count; i++) for (let axe = 0; axe < 3; axe++) {
    bornesMin[i * 3 + axe] = min[racines[i] * 3 + axe];
    bornesMax[i * 3 + axe] = max[racines[i] * 3 + axe];
  }
  geometry.setAttribute("bornesMin", new THREE.BufferAttribute(bornesMin, 3));
  geometry.setAttribute("bornesMax", new THREE.BufferAttribute(bornesMax, 3));
}

// Le rouge de la couleur numérote la pièce de bois, la table du nœud donne son sens des fibres et son cœur (beit_hamikdash_visite.py).
// Sans numéro, la pièce garde un fil droit : sans attribut du tout, WebGL lirait celui qu'un autre programme a laissé.
export function deplierLesFibres(maillage) {
  const { geometry, material } = maillage;
  const numeros = geometry.attributes.color;
  if (numeros) {
    geometry.deleteAttribute("color");
    material.vertexColors = false;
  }
  if (!BOISEES.has(FAMILLES[material.name])) return;
  let table;
  for (let n = maillage; n && !table; n = n.parent) table = n.userData.fibres;
  const nombre = geometry.attributes.position.count;
  const fibre = new Float32Array(nombre * 3), coeur = new Float32Array(nombre * 3);
  for (let i = 0; numeros && table && i < nombre; i++) {
    const piece = Math.round(numeros.getX(i) * 65535) - 1;
    if (piece < 0) continue;
    fibre.set(table.slice(piece * 6, piece * 6 + 3), i * 3);
    coeur.set(table.slice(piece * 6 + 3, piece * 6 + 6), i * 3);
  }
  geometry.setAttribute("_fibre", new THREE.BufferAttribute(fibre, 3));
  geometry.setAttribute("_coeur", new THREE.BufferAttribute(coeur, 3));
}

// Le repère tangent de la Parokhet, tiré de ses UV au chargement : dans un pli, les axes du
// monde projetés sur l'étoffe ne disent plus où courent u et v. Seule matière qui en ait besoin.
export function orienterLeTissage(maillage) {
  const { geometry, material } = maillage;
  if (material.name !== "Parokhet_tissee" || !geometry.index || !geometry.attributes.uv) return;
  geometry.computeTangents();
  geometry.setAttribute("_tissage", geometry.attributes.tangent);
  geometry.deleteAttribute("tangent");
}

// Une pièce du Temple mise en mouvement (pieces_du_decor.js) garde le grain de l'endroit où elle repose.
const AU_REPOS = "#ifdef PIECE_MOBILE\nvarying vec3 vRepos;\nvarying vec3 vNRepos;\n#endif\n";

export function habiller(materiau, horloges, jeux) {
  // Une matière `_grave` est sa matière de base, plus la carte des gravures.
  const gravure = materiau.name.endsWith("_grave");
  const nom = gravure ? materiau.name.slice(0, -"_grave".length) : materiau.name;
  // Un feuillage ou un drapeau sans famille reste nu : vu des deux côtés, il lirait à l'endroit la lumière cuite de son envers.
  if (!(nom in FAMILLES) && ETOFFES.has(nom)) return;
  // Sans famille, une matière reste lisse mais prend pénombre, lueurs et lumière cuite : nue, elle recevrait le ciel entier sous un toit.
  const famille = FAMILLES[nom] ?? LISSE;
  const uniformes = { uTemps: { value: 0 },
                      uHauteurImage: HAUTEUR_IMAGE,
                      uExposition: EXPOSITION, uPenombreMin: PENOMBRE_MIN, uPenombreMax: PENOMBRE_MAX,
                      ...UNIFORMES_DES_LUEURS,
                      ...OMBRE_LOINTAINE };
  if (famille === EAU || famille === BRAISE) horloges.push(uniformes.uTemps);
  if (famille === METAL || famille === MIKSHE) {
    materiau.envMapIntensity = REFLET_DU_METAL;
    uniformes.uMartelage = { value: MARTELAGE[nom] ?? 1.0 };
  }
  if (famille === BRAISE) {
    materiau.color = new THREE.Color(CHARBON);
    materiau.emissive = new THREE.Color(ORGE);
    materiau.emissiveIntensity = 1.6;
  }
  if (famille === BUCHE) {
    materiau.color = new THREE.Color().setScalar(BUCHE_NEUTRE);
    uniformes.uBrulure = { value: BRULURE_DE[nom] };
  }
  if (famille === LUMINAIRE) {
    materiau.emissive = new THREE.Color(VERRE_ALLUME.couleur);
    materiau.emissiveIntensity = VERRE_ALLUME.eclat;
  }

  const rendue = PROFIL.habillageEssentiel && !ESSENTIELLES.has(famille) ? LISSE : famille;
  const fine = PROFIL.textures.fines && NAPPE_FINE_DE[rendue];
  const jeu = jeux.get(fine || NAPPE_DE[rendue]);
  if (jeu) {
    const [cote, couleur, chroma, relief, rugosite] = fine ? CARREAU_FIN[fine] : (jeu.normale ? CARREAU : CARREAU_PLAT)[rendue];
    if (jeu.normale) uniformes.uNappeN = { value: jeu.normale };
    uniformes.uCarreau = { value: new THREE.Vector4(1 / cote, couleur, relief, rugosite) };
    uniformes.uChroma = { value: chroma };
    if (jeu.couleur) {
      uniformes.uNappeC = { value: jeu.couleur };
      uniformes.uMoyenne = { value: jeu.moyenne };
      uniformes.uRugoMoy = { value: jeu.rugosite };
    }
  }
  const parokhet = materiau.name === "Parokhet_tissee";
  const eraflee = nom === "Roche_eraflee" && rendue === ROCHE;
  if (parokhet) uniformes.uParokhet = { value: jeux.get("parokhet").motif };
  if (gravure) uniformes.uGravure = { value: jeux.get("gravures").motif };
  const refletDuDallage = materiau.userData.refletDuDallage === true;
  if (refletDuDallage) Object.assign(uniformes, REFLET);
  uniformes.uTeinteCiel = TEINTE_CUITE;
  if (materiau.userData.recoitLeFeu) Object.assign(uniformes, { uCuite: CUITE_DU_MOMENT, uRebondDuFeu: REBOND_DU_FEU });
  uniformes.uCalcaire = PART_DU_CALCAIRE;
  const { sonde } = materiau.userData;
  if (sonde) Object.assign(uniformes, { uSondeMin: { value: sonde.min }, uSondeMax: { value: sonde.max }, uSondeCentre: { value: sonde.centre } });
  if (sonde?.foyer) uniformes.uFoyer = { value: sonde.foyer };
  const rayonFil = materiau.userData.rayon;
  if (rayonFil) {
    uniformes.uRayonFil = { value: rayonFil };
    materiau.transparent = true;
  }
  const origineNikanor = materiau.userData.origineNikanor;
  if (origineNikanor) uniformes.uOrigineNikanor = { value: origineNikanor };
  const directionCuite = materiau.userData.directionCuite;
  if (directionCuite) uniformes.uDirectionCuite = { value: directionCuite };
  const drapeaux = `#define FAMILLE ${rendue}\n`
    + (nom === "Pierre_posee" || nom === "Sol_pose" ? "#define PIERRE_POSEE\n" : "")
    + (directionCuite ? "#define CIEL_ORIENTE\n" : "")
    + (materiau.userData.recoitLeFeu ? `#define RECOIT_LE_FEU\n${RETOUR_DU_FEU}\n` : "")
    + (materiau.userData.pierreDeCour ? "#define PIERRE_DE_COUR\n" : "")
    + (origineNikanor ? "#define MARCHES_NIKANOR\n" : "")
    + (PROFIL.grainLeger ? "#define GRAIN_LEGER\n" : "")
    + (MINERAUX.has(rendue) ? "#define TEMPERE\n" : "")
    + (jeu?.normale ? "#define NAPPE\n" : jeu ? "#define NAPPE_PLATE\n" : "")
    + (jeu?.normale && jeu.couleur ? "#define NAPPE_COULEUR\n" : "")
    + (nom === "Marbre_vagues" ? "#define VAGUES\n" : "")
    + (parokhet ? "#define PAROKHET\n" : "")
    + (eraflee ? "#define ERAFLURE\n" : "")
    + (gravure ? "#define GRAVURE\n" : "")
    + (rayonFil ? "#define FIL\n" : "")
    + (refletDuDallage ? "#define REFLET_DU_DALLAGE\n" : "")
    + (sonde ? "#define SONDE_EN_BOITE\n" : "")
    + (sonde?.foyer ? "#define FOYER\n" : "")
    + (fine ? "#define NAPPE_FINE\n" : "")
    + (PROFIL.textures.irregularite ? "#define IRREGULARITE\n" : "")
    + (nom !== "Pierre_posee" && PROFIL.textures.assises && CALEES.has(rendue) ? "#define ASSISES\n" : "")
    + (BOISEES.has(rendue) ? "#define FIBRE\n" : "")
    // Sur la vue oblique, l'ancien dallage dépassait Cycles de 8 L* avec le supplément de ciel.
    + (nom !== "Sol_pose" && REBOND_DU_CALCAIRE.has(rendue) ? `#define PLANCHER_DU_CALCAIRE ${PLANCHER_DU_CALCAIRE.toFixed(2)}\n#define REBOND_DU_CALCAIRE vec3(${REBOND_DU_CALCAIRE.get(rendue).map((k) => k.toFixed(2)).join(", ")})\n` : "");

  // La sonde du Heikhal pose son propre reflet, celui de la salle : ce n'est plus le ciel qu'il faut éteindre.
  const refletDuCiel = sonde?.voitLeCiel === false ? "" : "#define REFLET_DU_CIEL\n";
  materiau.onBeforeCompile = (nuanceur) => {
    Object.assign(nuanceur.uniforms, uniformes);
    nuanceur.vertexShader = greffable(nuanceur.vertexShader)
      .greffer("#include <common>", "#include <common>\n" + drapeaux + PIXEL + FIL + "varying vec3 vMonde;\nvarying vec3 vNMonde;\n" + AU_REPOS
               + "#ifdef PIERRE_POSEE\nvarying float vChamp;\nflat varying float vBloc;\n#endif\n"
               + "#ifdef GRAVURE\nvarying vec2 vGravure;\n#endif\n#ifdef PAROKHET\nattribute vec4 _tissage;\nvarying vec2 vParokhet;\nvarying vec3 vVersU;\nvarying vec3 vVersV;\n#endif\n"
               + "#ifdef ASSISES\nattribute vec3 bornesMin;\nattribute vec3 bornesMax;\nvarying vec3 vBornesMin;\nvarying vec3 vBornesMax;\n#endif\n"
               + "#ifdef FIBRE\nattribute vec3 _fibre;\nattribute vec3 _coeur;\nflat varying vec3 vFibre;\nflat varying vec3 vCoeur;\n#endif\n")
      .greffer("#include <begin_vertex>",
               "#include <begin_vertex>\n#ifdef FIL\ntransformed = grossirFil(transformed, objectNormal);\n#endif\n" +
               "vMonde = (modelMatrix * vec4(transformed, 1.0)).xyz;\n#ifdef PIECE_MOBILE\nvRepos = transformed;\nvNRepos = objectNormal;\n#endif\nvPixel = pixelVu(transformed);\n" +
               // L'exporteur glTF retourne v (0 en haut) ; l'atlas se lit v montant, comme
               // Blender l'a écrit et comme la parokhet — sinon la plaque keruv lit la tuile
               // fleuron, et la timora un quart vide.
               "vNMonde = normalize(mat3(modelMatrix) * objectNormal);\n#ifdef GRAVURE\nvGravure = vec2(uv.x, 1.0 - uv.y);\n#endif\n#ifdef PAROKHET\nvParokhet = vec2(uv.x, 1.0 - uv.y);\nvVersU = mat3(modelMatrix) * _tissage.xyz;\nvVersV = -_tissage.w * (mat3(modelMatrix) * cross(objectNormal, _tissage.xyz));\n#endif\n"
               + "#ifdef PIERRE_POSEE\nvChamp = uv.x;\nvBloc = 1.0 - uv.y;\n#endif\n"
               + "#ifdef ASSISES\nvBornesMin = bornesMin;\nvBornesMax = bornesMax;\n#endif\n"
               + "#ifdef FIBRE\nvFibre = _fibre;\nvCoeur = _coeur;\n#endif\n")
      .source;

    nuanceur.fragmentShader = greffable(nuanceur.fragmentShader)
      .greffer("#include <common>", "#include <common>\n" + drapeaux + refletDuCiel + AU_REPOS + "#ifdef PIECE_MOBILE\nuniform mat4 modelMatrix;\n#endif\n" + COMMUN + LECTURE_DU_REFLET + "#ifdef FIL\nvarying float vCouverture;\nuniform float uRayonFil;\n" + REFLET_DU_FIL + "#endif\n")
      .greffer("#include <shadowmap_pars_fragment>", assemblage("vMonde", "normalize(vNMonde)", "vPixel"))
      // Les maillages sont exportés sans normales : three les tire des dérivées.
      // La normale de monde se prend donc au même endroit, pas d'un attribut absent.
      // La normale vient de l'attribut, pas des dérivées de la position : c'est elle
      // qui décide si la face est un sol ou un mur, et sur quel axe courent les
      // joints. Tirée des dérivées, elle devenait aléatoire aux angles rasants et
      // chaque pixel changeait d'avis — la pierre grouillait.
      .greffer("#include <clipping_planes_fragment>", /* glsl */`
        #include <clipping_planes_fragment>
        vec3 mTeinte, mPente, mFeu; float mRugo;
        #ifdef PIECE_MOBILE
          matiere(vRepos, normalize(vNRepos), mTeinte, mPente, mRugo, mFeu);
          mPente = mat3(modelMatrix) * mPente;
        #else
          matiere(vMonde, normalize(vNMonde), mTeinte, mPente, mRugo, mFeu);
        #endif
        float mPenombre = penombre(vMonde);
        float mHorsDesSalles = -1.0;`)
      // Le soleil et le rebond sont des lumières directionnelles, qui ne connaissent
      // aucun mur : la pénombre reprend ce que leur boucle a ajouté. Les lampes
      // ponctuelles — braises, Menora, lampe de tête — passent avant elle et restent.
      .greffer("#include <lights_fragment_begin>", soleilEnPenombre())
      .greffer("#include <color_fragment>",
               "#include <color_fragment>\n#ifdef FIBRE\ndiffuseColor.rgb = mix(diffuseColor.rgb, vec3(dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722))) * vec3(0.94, 1.0, 1.08), mGrisaille);\n#endif\n#ifndef TEMPERE\ndiffuseColor.rgb *= mTeinte;\n#endif\n#ifdef FIL\ndiffuseColor.a *= vCouverture;\n#endif")
      // La teinte d'un minéral se pose APRÈS l'éclairage : son exposant dépend de la
      // clarté reçue. Le relief, lui, se tempère sur la lumière du ciel seule — celle
      // que l'ombre portée ne coupe pas, et qui l'écrivait sur les parois à l'ombre.
      // La lumière cuite remplace le ciel sans direction, et prend le relief que ce ciel donne à la normale du grain.
      .greffer("#include <lights_fragment_end>", /* glsl */`
        #if defined(TEMPERE) || defined(USE_LIGHTMAP)
          const vec3 LUMA = vec3(0.2126, 0.7152, 0.0722);
          vec3 cielPlat = getAmbientLightIrradiance(ambientLightColor);
          #if NUM_HEMI_LIGHTS > 0
            for (int i = 0; i < NUM_HEMI_LIGHTS; i++)
              cielPlat += getHemisphereLightIrradiance(hemisphereLights[i], nonPerturbedNormal);
          #endif
          #if defined(USE_ENVMAP) && defined(STANDARD) && defined(ENVMAP_TYPE_CUBE_UV)
            cielPlat += getIBLIrradiance(nonPerturbedNormal);
          #endif
          vec3 mSansDirection = cielPlat;
          vec3 mCielRelief = irradiance + iblIrradiance;
          #ifdef USE_LIGHTMAP
            mSansDirection = lightMapIrradiance;
            mCielRelief -= lightMapIrradiance;
          #endif
          // Sans ciel (la sonde du Heikhal l'éteint), 0/0 : les GPU d'iPhone en tirent un NaN que le halo étale.
          float mCiel = dot(cielPlat, LUMA);
          float mRelief = mCiel > 1e-4 ? max(dot(mCielRelief, LUMA), 1e-4) / mCiel : 1.0;
        #endif
        #ifdef USE_LIGHTMAP
          // Le rebond du ciel est cuit dans la carte : l'appoint ne garde que la part de ciel qu'elle a reçue, entière dehors, nulle dans une salle.
          float mPartDuCiel = clamp(dot(lightMapIrradiance, LUMA) / max(mCiel, 1e-4), 0.0, 1.0);
          reflectedLight.directDiffuse += mAppoint.directDiffuse * mPartDuCiel * mPenombre;
          reflectedLight.directSpecular += mAppoint.directSpecular * mPartDuCiel * mPenombre;
        #endif
        #ifdef TEMPERE
          float mTemperance = temperance(dot(reflectedLight.directDiffuse
                                             + mSansDirection * BRDF_Lambert(material.diffuseColor), LUMA));
          #ifdef PIERRE_DE_COUR
            mTemperance = mix(mTemperance, 1.0, 0.32);
          #endif
          float mReliefCiel = pow(mRelief, mTemperance - 1.0);
          irradiance *= mReliefCiel;
          iblIrradiance *= mReliefCiel;
        #endif
        #ifdef USE_LIGHTMAP
          // La carte RGB donne l'énergie ; le premier moment oriente le relief là où il est disponible.
          const float VENUE_HAUT = 1.0, VENUE_OEIL = 0.5, RELIEF_CUIT = 2.5;
          #ifdef CIEL_ORIENTE
          vec3 fluxLocal = mat3(viewMatrix) * (texture2D(uDirectionCuite, vLightMapUv).rgb * 2.0 - 1.0);
          vec3 mVenue = normalize(nonPerturbedNormal + fluxLocal * 0.85);
          #elif defined(PIERRE_DE_COUR) && NUM_DIR_LIGHTS > 0
          // Dans les cours, approximation fixe dans le monde : la pierre
          // abritée prend le rebond des faces au soleil, la pierre découverte
          // surtout le ciel. La lumière des joints ne suit plus le visiteur.
          vec3 hautCour = normalize(mat3(viewMatrix)[1]);
          vec3 astreCour = directionalLights[0].direction;
          vec3 retourCour = hautCour * dot(hautCour, astreCour) - astreCour;
          vec3 mVenue = normalize(nonPerturbedNormal * 1.4 + hautCour * mix(0.35, 1.0, mPartDuCiel)
                                  + retourCour * mix(0.85, 0.25, mPartDuCiel));
          #else
          vec3 mVenue = normalize(nonPerturbedNormal + VENUE_HAUT * normalize(mat3(viewMatrix)[1]) + VENUE_OEIL * geometryViewDir);
          #endif
          float mReliefCuit = max(1.0 + RELIEF_CUIT * ((1.0 + dot(normal, mVenue)) / (1.0 + dot(nonPerturbedNormal, mVenue)) - 1.0), 0.0);
          #ifdef TEMPERE
            vec3 mCuite = lightMapIrradiance * pow(max(mRelief * mReliefCuit, 1e-4), mTemperance) * mPenombre;
          #else
            vec3 mCuite = lightMapIrradiance * mRelief * mReliefCuit * mPenombre;
          #endif
          #ifdef RECOIT_LE_FEU
            mCuite *= uTeinteCiel + retourDuFeu(vMonde);
          #else
            mCuite *= uTeinteCiel;
          #endif
          #ifdef REBOND_DU_CALCAIRE
            // Le plancher apporte le ciel : seulement à découvert, sans quoi il grise une salle vue par sa porte.
            float mDecouvert = smoothstep(0.55, 0.85, mPartDuCiel) * uCalcaire;
            mCuite = mix(mCuite, max(mCuite, cielPlat * uTeinteCiel * PLANCHER_DU_CALCAIRE * mReliefCuit), mDecouvert);
            vec3 rebond = REBOND_DU_CALCAIRE;
            #if defined(PIERRE_DE_COUR) && FAMILLE != 13
              // La pierre à l'abri reçoit davantage de lumière réfléchie par
              // les parements. Laisser au dallage sa réponse propre.
              bool mDehors = abs(vMonde.z) > MILIEU_DU_MUR.y || vMonde.x < -MILIEU_DU_MUR.x;
              if (!mDehors) rebond = mix(vec3(1.06, 1.01, 0.79), vec3(1.16, 1.12, 0.96), mPartDuCiel);
            #endif
            mCuite *= mix(vec3(1.0), rebond, smoothstep(0.25, 0.55, mPartDuCiel) * uCalcaire);
          #endif
        #endif
        float mPlan = 0.0;
        #ifdef REFLET_DU_DALLAGE
          mPlan = refleterLaCour(radiance, vMonde, normalize(vNMonde), normal, material.roughness);
        #endif
        irradiance *= mPenombre;
        #if defined(RECOIT_LE_FEU) && !defined(USE_LIGHTMAP)
          irradiance += uCuite * retourDuFeu(vMonde);
        #endif
        iblIrradiance *= mPenombre;
        radiance *= mPenombre;
        #ifdef FOYER
          // La salle ne s'éclaire qu'à sa lampe : ce que l'or y reflète faiblit loin d'elle, et le plafond reste dans l'ombre.
          vec3 mVersFoyer = vMonde - uFoyer;
          float mPresDuFoyer = PORTEE_DU_FOYER * PORTEE_DU_FOYER / (PORTEE_DU_FOYER * PORTEE_DU_FOYER + dot(mVersFoyer, mVersFoyer));
          radiance *= mPresDuFoyer;
          iblIrradiance *= mPresDuFoyer;
        #endif
        #include <lights_fragment_end>
        #ifdef USE_LIGHTMAP
          reflectedLight.indirectDiffuse = mCuite * BRDF_Lambert(material.diffuseColor);
          // Sous un toit, pierre ou or reflète la salle, pas le ciel : son reflet suit la part de ciel que la carte a reçue.
          #ifdef REFLET_DU_CIEL
            reflectedLight.indirectSpecular *= mix(mPartDuCiel, 1.0, mPlan);
          #endif
        #endif
        #ifdef TEMPERE
          vec3 mTeinteVue = pow(mTeinte, vec3(mTemperance));
          reflectedLight.directDiffuse *= mTeinteVue;
          reflectedLight.indirectDiffuse *= mTeinteVue;
        #endif`)
      .greffer("#include <roughnessmap_fragment>",
               "#include <roughnessmap_fragment>\nroughnessFactor = clamp(roughnessFactor + mRugo, 0.03, 1.0);\n#ifdef NAPPE\nroughnessFactor = sqrt(sqrt(pow4(roughnessFactor) + mEcartNappe));\n#endif\n#ifdef FIL\nroughnessFactor = elargirLeReflet(roughnessFactor);\n#endif")
      // L'incandescence est une TEXTURE, pas une constante de matière : une braise dont
      // chaque point rougeoie autant est une boîte orange, et c'est ce que la visite
      // montrait. Ailleurs `mFeu` vaut 1 et l'émission reste celle de three.
      .greffer("#include <emissivemap_fragment>",
               "#include <emissivemap_fragment>\ntotalEmissiveRadiance *= mFeu;")
      // Le joint se creuse pour la LUMIERE et pas seulement pour la couleur. Sans UV
      // ni tangentes, la voie ordinaire serait la derivee d'ecran, bannie ici parce
      // qu'elle explose aux angles rasants. Mais la hauteur est ici une fonction
      // ecrite de la position dans le monde : sa pente s'obtient en la derivant, ce
      // qui ne depend pas du pixel voisin et ne grouille donc jamais.
      .greffer("#include <normal_fragment_maps>", /* glsl */`
        #include <normal_fragment_maps>
        normal = normalize(normal - mat3(viewMatrix) * mPente);`)
      .greffer("#include <envmap_physical_pars_fragment>", sonde ? environnementEnBoite() : "#include <envmap_physical_pars_fragment>")
      .source;
  };
  materiau.customProgramCacheKey = () => `mikdash-${drapeaux}${refletDuCiel}`;
}
