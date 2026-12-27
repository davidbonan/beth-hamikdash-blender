// Les matières de Jérusalem : les fenêtres, les portes et l'appareil d'une façade se calculent sur le mur, sans un triangle ; les rues se lisent dans une carte du sol.
import * as THREE from "three";
import { LECTURE_DE_L_OMBRE, OMBRE_DE_LA_VILLE } from "./ombre_de_la_ville.js";
import { OMBRE_LOINTAINE, assemblage } from "./ombres.js";
import { HAUTEUR_IMAGE } from "./matieres.js";
import { PROFIL } from "./qualite.js";
import { TOMBES } from "./mesures_des_tombes.js";

export const FENETRES_ALLUMEES = { value: 0 };
// xyz : la flamme ; w : ce qu'il lui reste d'éclat à cette distance de l'œil.
export const LANTERNES = { value: Array.from({ length: PROFIL.ville?.accessoires ? 16 : 0 }, () => new THREE.Vector4(0, -1e4, 0, 0)) };
const LUEUR_DES_LANTERNES = LANTERNES.value.length ? /* glsl */`
uniform vec4 uLanternes[${LANTERNES.value.length}];
uniform float uNuitDesRues;
vec3 lueurDesLanternes(vec3 P, vec3 N){
  if (uNuitDesRues <= 0.0) return vec3(0.0);
  float recu = 0.0;
  for (int k = 0; k < ${LANTERNES.value.length}; k++) {
    vec3 vers = uLanternes[k].xyz - P;
    float d2 = dot(vers, vers);
    recu += uLanternes[k].w * (0.25 + 0.75 * max(dot(N, vers) * inversesqrt(d2), 0.0)) / (0.6 + d2) * exp(-d2 * 0.012);
  }
  return vec3(1.0, 0.62, 0.30) * recu * uNuitDesRues * 1.6;
}
` : "vec3 lueurDesLanternes(vec3 P, vec3 N){ return vec3(0.0); }";
export const SOL_DE_LA_VILLE = { uCarteDuSol: { value: null }, uTeintesDuSol: { value: null }, uVersLaCarte: { value: new THREE.Matrix3() }, uPorteeDesTombes: { value: PROFIL.ville?.tombes ?? 0 } };

const COMMUN = /* glsl */`
varying vec3 vMonde;
varying vec3 vNMonde;
varying float vPixel;
vec3 hasard(vec3 p){
  uvec3 v = uvec3(ivec3(floor(p)) + 32768) * 1664525u + 1013904223u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u;
  v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y;
  return vec3(v) * (1.0 / 4294967295.0);
}
float bruit(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hasard(vec3(i, 7.0)).x, hasard(vec3(i + vec2(1.0, 0.0), 7.0)).x, f.x),
             mix(hasard(vec3(i + vec2(0.0, 1.0), 7.0)).x, hasard(vec3(i + 1.0, 7.0)).x, f.x), f.y);
}
float taches(vec2 p){ return 0.6 * bruit(p) + 0.28 * bruit(p * 2.7 + 11.0) + 0.12 * bruit(p * 7.1 + 5.0); }
// La part d'un pixel que couvre ce dont \`d\` est la distance signée, négative dedans ; plus mince qu'un pixel, elle s'efface à mesure.
float couvre(float d, float pixel){ return clamp(0.5 - d / pixel, 0.0, 1.0); }

struct Surface {
  vec3 teinte;
  vec3 pente;        // ce que le relief retire à la normale, dans le monde
  float rugosite;
  float metal;
  vec3 feu;
  float soleil;      // ce que le creux d'une baie garde du soleil
  float ciel;        // et du ciel
};
Surface surf;
vec3 facette;         // la normale du triangle : lue sur la normale lissée d'une coupole, l'ombre s'y zébrait
#ifdef PHOTO
uniform sampler2D uPhotoC, uPhotoN;
uniform vec3 uPhotoMoyenne;
#endif
// La photo de pierre sur un plan, décalée d'un bloc au suivant : rien n'en court à travers un joint.
void photographier(vec2 p, vec2 decalage, vec2 dx, vec2 dy, float force, float relief, vec3 u, vec3 v, inout Surface s){
  #ifdef PHOTO
    const float CARREAU = 1.0 / 1.7;
    vec2 q = p * CARREAU + decalage;
    vec3 c = textureGrad(uPhotoC, q, dx * CARREAU, dy * CARREAU).rgb / uPhotoMoyenne;
    s.teinte *= mix(vec3(1.0), mix(vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), c, 0.45), force);
    vec2 n = textureGrad(uPhotoN, q, dx * CARREAU, dy * CARREAU).xy * 2.0 - 1.0;
    s.pente -= (u * n.x + v * n.y) * relief;
  #endif
}
`;

const FACADES = /* glsl */`
varying vec4 vMur;               // le long du mur, sous la crête, longueur du mur, hauteur de la crête sur le sol : en mètres
flat varying vec2 vRepere;       // pente du sol le long du mur, code
uniform float uFenetresAllumees;
const float ETAGE = 3.1;
const int VIEILLE = 0, MODERNE = 1, VILLAGE = 2, REMPART = 3, RUINE = 4;
const int MUR = 0, TOIT = 1, TUILES = 2, CUVE = 3, PANNEAU = 4;

vec3 teinteDeLaPierre(vec3 r, int genre){
  vec3 claire = vec3(0.79, 0.71, 0.58), doree = vec3(0.74, 0.61, 0.44), grise = vec3(0.65, 0.60, 0.52);
  vec3 c = r.x < 0.5 ? mix(claire, doree, r.y * 0.8) : mix(claire, grise, r.y * 0.9);
  if (genre == REMPART) c = mix(doree, claire, 0.25 + 0.2 * r.y);
  if (genre == MODERNE) c = mix(c, claire, 0.55);
  if (genre == VILLAGE && r.z < 0.35) c = mix(c, vec3(0.70, 0.67, 0.61), 0.7);     // du béton enduit entre les maisons de pierre
  return c;
}

// L'appareil : lits à la hauteur \`assise\`, blocs de longueurs inégales, chacun sa teinte et son morceau de photo.
void parement(vec2 p, float assise, float graine, vec2 pixel, vec2 dx, vec2 dy, vec3 u, inout Surface s){
  float rang = floor(p.y / assise);
  vec3 lit = hasard(vec3(rang, graine, 3.0));
  float longueur = assise * mix(1.3, 2.3, lit.x), x = p.x / longueur + lit.y * 17.0, bloc = floor(x);
  vec3 r = hasard(vec3(bloc, rang, graine));
  vec2 dans_ = vec2(fract(x) * longueur, fract(p.y / assise) * assise), taille = vec2(longueur, assise);
  vec2 bord = min(dans_, taille - dans_);
  float fin = max(pixel.x, pixel.y), net = 1.0 - smoothstep(0.25, 0.9, fin / assise);
  s.teinte *= 1.0 + net * ((r.x - 0.5) * 0.26 + (lit.z - 0.5) * 0.06);
  s.teinte *= mix(vec3(1.0), r.y < 0.2 ? vec3(1.04, 0.96, 0.84) : r.y < 0.34 ? vec3(0.93, 0.95, 0.99) : vec3(1.0), net);
  photographier(p, r.yz * 5.0, dx, dy, 0.9 * net + 0.1, 0.55 * net, u, vec3(0.0, 1.0, 0.0), s);
  float creux = 0.008, joint = couvre(min(bord.x, bord.y) - creux, fin) * min(1.0, 2.0 * creux / fin + 0.12);
  s.teinte *= mix(vec3(1.0), vec3(0.72, 0.67, 0.60), joint);
  // L'arête adoucie du bloc : elle prend la lumière d'un côté et la perd de l'autre.
  vec2 versLeBord = vec2(dans_.x < taille.x * 0.5 ? -1.0 : 1.0, dans_.y < taille.y * 0.5 ? 1.0 : -1.0);
  vec2 chanfrein = (1.0 - smoothstep(creux, creux + 0.03, bord)) * step(bord, bord.yx) * net * min(1.0, 0.03 / fin);
  s.pente -= (u * versLeBord.x * chanfrein.x + vec3(0.0, 1.0, 0.0) * versLeBord.y * chanfrein.y) * 0.55;
}

struct Baie { vec2 centre; float demi, hauteur, fleche, fond; int sorte; vec3 r; };    // centre : le milieu du seuil, y vers le bas
const int AUCUNE = 0, FENETRE = 1, PORTE = 2, ECHOPPE = 3, MEURTRIERE = 4;

// Distance signée au bord d'une baie, à linteau droit ou en arc ; q part du milieu du seuil, y vers le haut.
float horsDeLaBaie(vec2 q, Baie b){
  float x = abs(q.x) / b.demi;
  return max(max(abs(q.x) - b.demi, -q.y), q.y - (b.hauteur - b.fleche * min(x * x, 1.2)));
}

Baie baieDe(vec2 p, int genre, float graine){
  float longueur = vMur.z, crete = vMur.w;
  Baie b = Baie(vec2(0.0), 1.0, 1.0, 0.0, 0.2, AUCUNE, vec3(0.0));
  if (genre == RUINE || longueur < 1.9) return b;
  vec3 mur = hasard(vec3(graine, longueur * 32.0, 1.0));
  if (genre == REMPART) {
    float pas = longueur / max(1.0, floor(longueur / 6.5));
    b.centre = vec2((floor(p.x / pas) + 0.5) * pas, 4.4);
    b.demi = 0.10; b.hauteur = 1.3; b.fond = 0.5;
    b.sorte = longueur > 6.0 ? MEURTRIERE : AUCUNE;
    return b;
  }
  float retrait = genre == MODERNE ? 1.0 : 1.15;
  float pas = longueur / max(1.0, floor((longueur - 0.5) / mix(2.6, genre == MODERNE ? 3.5 : 4.3, mur.x)));
  float colonne = floor(p.x / pas), rang = floor((p.y - retrait) / ETAGE);
  if (rang < 0.0) return b;
  vec3 r = b.r = hasard(vec3(colonne + graine * 7.0, rang, longueur * 32.0));
  // Une façade moderne aligne ses baies ; une vieille les décale, chacune ouverte à son heure.
  float jeu = genre == MODERNE ? 0.0 : (r.x - 0.5) * max(pas - 2.2, 0.0) * 0.8;
  float x = (colonne + 0.5) * pas + jeu, sol = crete + vRepere.x * (x - p.x), pied = retrait + (rang + 1.0) * ETAGE;
  bool auSol = sol - pied < 0.9;
  if (auSol) {
    if (sol - (pied - ETAGE) < 2.5) return b;
    b.centre = vec2(x, sol);
    if (genre == VIEILLE && r.y < 0.24 && pas > 2.5) { b.sorte = ECHOPPE; b.demi = 1.05; b.hauteur = min(2.75, sol - pied + ETAGE - 0.3); b.fleche = 0.75; b.fond = 0.45; return b; }
    if (r.y < (genre == VIEILLE ? 0.62 : 0.3)) { b.sorte = PORTE; b.demi = 0.52; b.hauteur = 2.15; b.fleche = r.z < 0.45 && genre != MODERNE ? 0.4 : 0.0; b.fond = 0.3; }
    return b;
  }
  if (r.y > (genre == MODERNE ? 0.93 : genre == VIEILLE ? 0.76 : 0.82)) return b;
  b.sorte = FENETRE;
  b.centre = vec2(x, pied - (genre == MODERNE ? 0.95 : 0.85));
  b.demi = genre == MODERNE ? mix(0.55, 0.85, mur.y) : mix(0.38, 0.58, r.z);
  b.hauteur = genre == MODERNE ? 1.35 : mix(1.25, 1.75, mur.z);
  b.fleche = genre != MODERNE && mur.y < 0.5 ? b.demi * 0.75 : 0.0;
  b.fond = genre == MODERNE ? 0.16 : 0.34;
  return b;
}

const vec3 PEINTURES[5] = vec3[5](vec3(0.05, 0.16, 0.30), vec3(0.06, 0.20, 0.14), vec3(0.22, 0.12, 0.06), vec3(0.30, 0.33, 0.33), vec3(0.10, 0.28, 0.33));

// Ce que l'on voit au travers d'une baie : le rayon de l'œil descend jusqu'au fond, ou s'arrête sur la joue du mur.
void percer(vec2 p, Baie b, int genre, vec2 pixel, vec3 vue, vec3 soleil, inout Surface s){
  vec2 q = vec2(p.x - b.centre.x, b.centre.y - p.y);
  float fin = max(pixel.x, pixel.y), bord = horsDeLaBaie(q, b);
  // Le cadre de pierre lisse autour, et la coulure sous l'appui.
  float cadre = couvre(bord - 0.17, fin) * step(0.0, q.y + 0.17);
  if (b.sorte != MEURTRIERE) {
    s.teinte = mix(s.teinte, s.teinte * 0.35 + vec3(0.78, 0.68, 0.53) * 0.68, cadre * 0.7);
    s.pente *= 1.0 - 0.8 * cadre;
    float arete = couvre(abs(bord - 0.17) - 0.008, fin) * min(1.0, 0.03 / fin);
    s.teinte *= 1.0 - 0.35 * arete;
  }
  if (b.sorte == FENETRE) s.teinte *= 1.0 - 0.22 * smoothstep(-1.1, -0.05, q.y) * step(q.y, -0.02) * couvre(abs(q.x) - b.demi, 0.2);
  float ouverte = couvre(bord, fin) * min(1.0, 2.0 * b.demi / fin);
  if (ouverte <= 0.0) return;

  vec2 glisse = vue.xy / max(-vue.z, 0.08);
  vec2 fond = q + glisse * b.fond;
  float joue = couvre(horsDeLaBaie(fond, b), fin * 1.5);              // 1 : le rayon atteint le fond
  vec2 retour = fond + soleil.xy / max(soleil.z, 0.02) * b.fond;
  float eclaire = soleil.z > 0.02 ? couvre(horsDeLaBaie(retour, b), 0.05 + fin) : 0.0;

  Surface f = Surface(vec3(0.018, 0.022, 0.028), vec3(0.0), 0.12, 0.0, vec3(0.0), eclaire, 0.75);
  vec3 peinture = PEINTURES[int(b.r.x * 4.99)];
  float proche = 1.0 - smoothstep(0.012, 0.05, fin);
  if (b.sorte == FENETRE) {
    float volet = fract(b.r.z * 7.3), tombe = b.hauteur * (volet < 0.3 ? 1.0 : volet < 0.62 ? 0.35 + volet : 0.0);
    bool ferme = genre == MODERNE ? fond.y > b.hauteur - tombe : volet < 0.26;
    float chassis = max(couvre(-(horsDeLaBaie(fond, b) + 0.06), fin), couvre(abs(fond.x) - 0.03, fin));
    chassis = max(chassis, genre == MODERNE ? 0.0 : couvre(abs(fond.y - b.hauteur * 0.62) - 0.025, fin));
    if (ferme) {
      float lame = fract(fond.y / 0.07);
      f.teinte = genre == MODERNE ? vec3(0.62, 0.60, 0.55) : peinture;
      f.teinte *= mix(0.82, 0.55 + 0.6 * lame, proche);
      f.rugosite = 0.55;
    } else {
      // Un rideau, le noir de la pièce, ou sa lampe à la nuit.
      float rideau = step(fract(b.r.y * 13.7), 0.4) * smoothstep(0.1, 0.32, abs(fond.x) / b.demi);
      f.teinte = mix(f.teinte, vec3(0.34, 0.31, 0.27), rideau * 0.6);
      float allumee = step(fract(b.r.x * 23.1 + b.r.y * 5.0), 0.42) * uFenetresAllumees;
      f.feu = mix(vec3(1.0, 0.62, 0.28), vec3(1.0, 0.82, 0.60), b.r.z) * allumee * (0.55 + 0.45 * rideau) * 0.9;
      f.teinte = mix(f.teinte, genre == MODERNE ? vec3(0.60, 0.59, 0.56) : peinture, chassis);
      f.rugosite = mix(f.rugosite, 0.6, chassis);
      f.feu *= 1.0 - chassis;
    }
    // La grille de fer, au nu du mur : elle glisse devant la vitre quand on marche.
    if (genre != MODERNE && b.r.z < 0.55) {
      vec2 barreaux = abs(fract(q / vec2(0.13, 0.30) + 0.5) - 0.5) * vec2(0.13, 0.30) - 0.009;
      float fer = max(couvre(barreaux.x, fin), couvre(barreaux.y, fin)) * min(1.0, 0.03 / fin + 0.12);
      f.teinte = mix(f.teinte, vec3(0.035), fer); f.rugosite = mix(f.rugosite, 0.6, fer); f.feu *= 1.0 - fer;
    }
  } else if (b.sorte == PORTE) {
    f.teinte = b.r.x < 0.3 ? vec3(0.17, 0.10, 0.055) : peinture; f.rugosite = 0.5;
    float panneau = abs(max(abs(abs(fond.x) - b.demi * 0.48) - b.demi * 0.34, abs(abs(fond.y - 1.05) - 0.5) - 0.38)) - 0.012;
    f.teinte *= 1.0 - 0.5 * couvre(panneau, fin) * proche;
  } else if (b.sorte == ECHOPPE) {
    // Un rideau de fer baissé, ou l'ombre d'une échoppe ouverte.
    bool ouvert = b.r.z < 0.4;
    f.teinte = ouvert ? vec3(0.03, 0.024, 0.018) : mix(vec3(0.20, 0.27, 0.24), vec3(0.32, 0.32, 0.30), b.r.x) * mix(0.85, 0.65 + 0.5 * fract(fond.y / 0.09), proche);
    f.rugosite = ouvert ? 0.9 : 0.5;
    f.feu = ouvert ? vec3(1.0, 0.66, 0.34) * uFenetresAllumees * 0.5 : vec3(0.0);
  } else f.teinte = vec3(0.02);

  Surface j = Surface(s.teinte * 0.8, vec3(0.0), 0.9, 0.0, vec3(0.0), eclaire * 0.5, 0.55);
  f.ciel = mix(0.75, 0.35, b.fond);
  #define FONDRE(champ) s.champ = mix(s.champ, mix(j.champ, f.champ, joue), ouverte)
  FONDRE(teinte); FONDRE(pente); FONDRE(rugosite); FONDRE(feu); FONDRE(soleil); FONDRE(ciel);
}

void facade(vec3 N, float graine, int genre, vec3 vueMonde, vec3 soleilMonde, inout Surface s){
  vec3 u = normalize(cross(vec3(0.0, 1.0, 0.0), N));
  vec2 p = vMur.xy, dx = dFdx(p), dy = dFdy(p), pixel = max(abs(dx) + abs(dy), 1e-4);
  float assise = genre == REMPART ? 0.62 : mix(0.27, 0.42, hasard(vec3(graine, 5.0, 5.0)).x);
  parement(p, assise, graine, pixel, dx, dy, u, s);
  float surLeSol = vMur.w - p.y;
  // Ce que le temps y a mis : la coulure sous la crête, l'usure du pied, les nuages de patine.
  float patine = taches(vec2(p.x * 0.35 + graine, p.y * 0.12)), coulure = bruit(vec2(p.x * 2.3 + graine * 3.0, p.y * 0.18));
  float age = genre == MODERNE ? 0.35 : 1.0;
  s.teinte *= 1.0 - age * (0.30 * smoothstep(0.5, 0.85, patine) + 0.38 * smoothstep(0.45, 0.8, coulure) * exp(-p.y * 0.55));
  s.teinte *= mix(vec3(1.0), vec3(0.70, 0.66, 0.60), age * exp(-max(surLeSol, 0.0) * 1.6) * (0.5 + 0.5 * patine));
  // Une ruelle ne voit qu'une bande de ciel : plus on descend sous la crête, moins il en arrive.
  float profondeur = clamp(p.y / max(vMur.w, 1.0), 0.0, 1.0);
  s.ciel = genre == VIEILLE ? mix(1.0, 0.70, profondeur) : genre == REMPART ? 1.0 : mix(1.0, 0.80, profondeur);
  // Le bandeau du parapet.
  if (genre != REMPART && genre != RUINE && vMur.z > 1.0) {
    float bandeau = abs(p.y - 1.0) - 0.07;
    s.teinte *= 1.0 + 0.10 * couvre(bandeau, pixel.y) - 0.35 * couvre(abs(p.y - 1.10) - 0.03, pixel.y) * min(1.0, 0.06 / pixel.y);
  }
  Baie b = baieDe(p, genre, graine);
  if (b.sorte != AUCUNE) percer(p, b, genre, pixel, vec3(dot(vueMonde, u), vueMonde.y, dot(vueMonde, N)), vec3(dot(soleilMonde, u), soleilMonde.y, dot(soleilMonde, N)), s);
}

void terrasse(vec3 P, vec3 N, float graine, int genre, vec3 soleilMonde, inout Surface s){
  vec3 r = hasard(vec3(graine, 11.0, 2.0));
  vec3 chaux = mix(vec3(0.74, 0.70, 0.62), vec3(0.62, 0.55, 0.44), r.x), beton = mix(vec3(0.60, 0.58, 0.53), vec3(0.72, 0.71, 0.68), r.x);
  s.teinte = genre == REMPART ? vec3(0.64, 0.54, 0.39) : genre == MODERNE ? beton : mix(chaux, beton, step(0.7, r.y));
  if (r.z > 0.93) s.teinte = vec3(0.44, 0.40, 0.35);
  float tache = taches(P.xz * 0.45 + r.xy * 30.0), fin = taches(P.xz * 3.0);
  s.teinte *= 0.78 + 0.34 * tache + 0.12 * (fin - 0.5);
  vec2 p = abs(N.y) > 0.75 ? P.xz : abs(N.x) > abs(N.z) ? P.zy : P.xy;
  float pixel = vPixel / max(abs(N.y), 0.2);
  vec2 dalle = abs(fract(p / 0.32) - 0.5) * 0.32;
  s.teinte *= 1.0 - 0.28 * (1.0 - couvre(max(dalle.x, dalle.y) - 0.152, pixel)) * (1.0 - smoothstep(0.015, 0.06, pixel)) * step(0.35, r.y) * step(0.999, facette.y);
  photographier(p, r.xy, dFdx(p), dFdy(p), 0.5, 0.25, vec3(1.0, 0.0, 0.0), vec3(0.0, 0.0, -1.0), s);
  s.rugosite = 0.92;
  // Une coupole est à facettes : celle que l'astre rase se zébrait de sa propre ombre.
  s.soleil = smoothstep(0.0, 0.1, dot(facette, soleilMonde));
}

void tuiles(vec3 P, vec3 N, float graine, inout Surface s){
  vec3 travers = normalize(cross(N, vec3(0.0, 1.0, 0.0)) + vec3(1e-4, 0.0, 0.0)), pente = cross(N, travers);
  vec2 q = vec2(dot(P, travers) / 0.21, dot(P, pente) / 0.34);
  float pixel = vPixel / 0.21, net = 1.0 - smoothstep(0.25, 0.8, pixel);
  vec3 r = hasard(vec3(floor(q), graine)), maison = hasard(vec3(graine, 4.0, 4.0));
  s.teinte = mix(vec3(0.42, 0.155, 0.075), vec3(0.50, 0.24, 0.13), maison.x) * (1.0 + net * (r.x - 0.5) * 0.45) * (0.8 + 0.35 * taches(P.xz * 0.6));
  s.teinte *= 1.0 - 0.45 * net * smoothstep(0.82, 1.0, fract(q.y));
  s.pente += travers * cos(fract(q.x) * 6.2832) * 0.55 * net;
  s.rugosite = 0.8;
}

Surface surfaceDe(vec3 P, vec3 N, vec3 vueMonde, vec3 soleilMonde){
  int code = int(vRepere.y + 0.5), genre = code & 7, sorte = (code >> 3) & 7;
  float graine = float(code >> 6);
  vec3 r = hasard(vec3(graine, 1.0, 9.0));
  Surface s = Surface(teinteDeLaPierre(r, genre), vec3(0.0), 0.92, 0.0, vec3(0.0), 1.0, 1.0);
  if (sorte == MUR && abs(N.y) < 0.5) facade(N, graine, genre, vueMonde, soleilMonde, s);
  else if (sorte == MUR || sorte == TOIT) terrasse(P, N, graine, genre, soleilMonde, s);
  else if (sorte == TUILES) tuiles(P, N, graine, s);
  else if (sorte == CUVE) { s.teinte = r.y < 0.6 || genre == MODERNE ? vec3(0.80) : vec3(0.03); s.rugosite = 0.45; }
  else { s.teinte = vec3(0.012, 0.018, 0.045); s.rugosite = 0.08; }
  return s;
}
`;

// Les dalles du mont des Oliviers, vues de loin : les mesures sont celles de tombes.js.
const vec2Glsl = ([x, y]) => `vec2(${x.toFixed(3)}, ${y.toFixed(3)})`;
const DALLES = /* glsl */`
// Distance signée à la dalle la plus proche dans sa case ; r : son tirage.
float horsDeLaTombe(vec2 p, out vec3 r){
  const vec2 PARCELLE = ${vec2Glsl(TOMBES.parcelle)}, PAS_ = ${vec2Glsl(TOMBES.pas)};
  vec2 case_ = floor(p / PARCELLE), q = p - (case_ + 0.5) * PARCELLE;
  float angle = (hasard(vec3(case_, 21.0)).x - 0.5) * ${TOMBES.biais.toFixed(3)}, c = cos(angle), s = sin(angle);
  vec2 t = vec2(q.x * c + q.y * s, -q.x * s + q.y * c), rang = floor(t / PAS_), milieu = (rang + 0.5) * PAS_;
  r = hasard(vec3(rang + case_ * 64.0, 22.0));
  vec2 centre = abs(vec2(milieu.x * c - milieu.y * s, milieu.x * s + milieu.y * c));
  if (r.x < ${TOMBES.vides.toFixed(3)} || any(greaterThan(centre, PARCELLE * 0.5 - ${vec2Glsl(TOMBES.marge)}))) return 1.0;
  vec2 d = abs(t - milieu) - ${vec2Glsl(TOMBES.demi)};
  return max(d.x, d.y);
}
`;

const SOL = DALLES + /* glsl */`
uniform sampler2D uCarteDuSol;       // r : la chaussée, g : le pavé au-dessus de 0,5 et le cimetière en dessous, b : la part de ciel entre les maisons
uniform sampler2D uTeintesDuSol;     // la couleur du sol nu, vue du ciel
uniform mat3 uVersLaCarte;
uniform float uPorteeDesTombes;
// Le satellite voit les herbes sèches et les cailloux mêlés ; vus du sol, la terre est plus chaude et plus claire que leur mélange.
const float CLARTE_DU_SOL = 1.30;
// Les versants de Judée se tiennent par des murets de pierre sèche, qui suivent les courbes de niveau.
void murerLesTerrasses(vec3 P, vec3 N, float petit, inout Surface s){
  float raideur = sqrt(max(1.0 - N.y * N.y, 0.0)) / max(N.y, 0.2), versant = smoothstep(0.13, 0.22, raideur) * (1.0 - smoothstep(0.62, 0.8, raideur));
  float garde = versant * smoothstep(0.42, 0.58, taches(P.xz * 0.011 + 31.0));
  if (garde <= 0.0) return;
  float hauteur = (P.y + 1.3 * bruit(P.xz * 0.045)) / 2.6, dans_ = fract(hauteur), pixel = max(vPixel * raideur / 2.6, 1e-4);
  // Soixante-dix centimètres de mur vus de dessus, quelle que soit la pente ; plus mince qu'un pixel, il ne laisse que sa moyenne.
  float epais = clamp(0.7 * raideur / 2.6, 0.03, 0.30);
  float mur = couvre(dans_ - epais, pixel) * couvre(-dans_, pixel) * min(1.0, epais / pixel + epais);
  vec3 r = hasard(vec3(floor(vec2(P.x + P.z, P.z - P.x) * 1.6), floor(hauteur * 11.0)));
  float net = 1.0 - smoothstep(0.05, 0.3, vPixel);
  vec3 pierre = vec3(0.50, 0.45, 0.37) * (0.86 + net * (r.x - 0.5) * 0.5 + 0.28 * (petit - 0.5));
  float breche = smoothstep(0.30, 0.44, bruit(P.xz * 0.09 + floor(hauteur) * 9.0));
  s.teinte = mix(s.teinte, pierre, mur * garde * breche * 0.8);
  s.pente -= normalize(vec3(N.x, 0.0, N.z) + 1e-5) * mur * garde * breche * 0.55;
  s.teinte *= 1.0 - 0.30 * garde * breche * couvre(abs(dans_ - 1.0 + 0.4 * epais) - 0.4 * epais, pixel);
}

void enterrer(vec3 P, vec3 soleilMonde, float cimetiere, inout Surface s){
  float net = 1.0 - smoothstep(0.28, 1.1, vPixel);
  if (net <= 0.0) return;
  vec3 r, voisine;
  float trait = max(vPixel, 0.02), dalle = couvre(horsDeLaTombe(P.xz, r), trait);
  // Là où les tombes ont leur volume, la dalle peinte n'a plus à porter son ombre.
  float peinte = smoothstep(uPorteeDesTombes * 0.7, uPorteeDesTombes, distance(P, cameraPosition));
  vec2 recul = soleilMonde.xz / max(soleilMonde.y, 0.35) * 0.45;
  float ombre = couvre(horsDeLaTombe(P.xz + min(1.0, 0.8 / max(length(recul), 1e-3)) * recul, voisine), trait) * (1.0 - dalle) * peinte;
  vec3 pierre = mix(vec3(0.66, 0.61, 0.53), vec3(0.76, 0.73, 0.67), r.y) * (0.82 + 0.30 * r.z);
  vec3 allee = s.teinte * 0.86;
  s.teinte = mix(s.teinte, mix(allee * (1.0 - 0.5 * ombre), pierre, dalle), net * cimetiere);
  s.soleil = mix(s.soleil, 1.0 - 0.6 * ombre, net * cimetiere);
}

Surface surfaceDe(vec3 P, vec3 N, vec3 vueMonde, vec3 soleilMonde){
  Surface s = Surface(vec3(1.0), vec3(0.0), 0.95, 0.0, vec3(0.0), 1.0, 1.0);
  vec2 uv = (uVersLaCarte * vec3(P.x, -P.z, 1.0)).xy;
  vec3 carte = texture2D(uCarteDuSol, uv).rgb;
  float grand = taches(P.xz * 0.018), moyen = taches(P.xz * 0.16), petit = taches(P.xz * 1.9);
  float loin = smoothstep(30.0, 260.0, vPixel * 1000.0);
  vec3 vue = texture2D(uTeintesDuSol, uv).rgb * CLARTE_DU_SOL;
  // Ce que dix mètres mêlent dans un pixel de satellite se démêle ici : la paille, la terre et la pierre, autour de la même moyenne.
  float clairiere = smoothstep(0.40, 0.62, grand * 0.45 + moyen * 0.55) - 0.5;
  vec3 terre = vue * mix(vec3(0.84, 0.80, 0.72), vec3(1.16, 1.18, 1.22), clairiere + 0.5);
  terre *= 0.80 + 0.40 * mix(petit, 0.5, loin);
  // Le calcaire affleure par éclats de toutes tailles, plus serrés par plaques.
  float eclats = mix(0.80, 0.66, taches(P.xz * 0.09 + 3.0)), net = 1.0 - smoothstep(0.03, 0.22, vPixel);
  float caillou = max(smoothstep(eclats, eclats + 0.06, bruit(P.xz * 3.1)), smoothstep(eclats, eclats + 0.08, bruit(P.zx * 8.3 + 5.0))) * net;
  terre = mix(terre, vec3(dot(terre, vec3(0.33))) * vec3(1.55, 1.47, 1.32), 0.55 * caillou * (0.6 + 0.8 * bruit(P.xz * 23.0)));
  float vert = smoothstep(-0.012, 0.022, vue.g - vue.r), plat = smoothstep(0.74, 0.88, N.y), pave = smoothstep(0.51, 0.56, carte.g) * plat;
  vec3 verdure = mix(vec3(0.13, 0.16, 0.07), vec3(0.25, 0.25, 0.12), moyen) * (0.75 + 0.5 * petit);
  // De près, des brins et de la terre entre eux.
  float brins = 1.0 - smoothstep(0.004, 0.03, vPixel);
  if (brins > 0.0) {
    float brin = bruit(P.xz * vec2(46.0, 31.0)) * 0.6 + bruit(P.zx * 17.0) * 0.4, motte = bruit(P.xz * 6.0);
    verdure *= mix(1.0, 0.45 + 1.1 * brin, brins);
    verdure = mix(verdure, terre * 0.8, brins * 0.6 * smoothstep(0.55, 0.8, motte));
    terre *= mix(1.0, 0.72 + 0.56 * brin, brins);
    s.pente = vec3(brin - 0.5, 0.0, motte - 0.5) * 0.9 * brins;
  }
  s.teinte = mix(terre, verdure, vert * 0.6);
  murerLesTerrasses(P, N, petit, s);
  // Une pente raide perd sa terre : le calcaire y affleure par bancs.
  if (plat < 1.0) {
    float banc = P.y * 1.1 + 0.9 * bruit(P.xz * 0.35), lit = fract(banc), fente = bruit(vec2((P.x + P.z) * 0.8, floor(banc) * 5.0));
    vec3 roche = vec3(0.60, 0.53, 0.42) * (0.72 + 0.35 * hasard(vec3(floor(banc), 3.0, 8.0)).x + 0.25 * (petit - 0.5));
    roche *= 1.0 - 0.45 * smoothstep(0.86, 1.0, lit) - 0.25 * smoothstep(0.62, 0.8, fente);
    s.teinte = mix(roche, s.teinte, plat);
  }

  float cimetiere = smoothstep(0.49, 0.46, carte.g);
  if (cimetiere > 0.0) enterrer(P, soleilMonde, cimetiere, s);

  if (pave > 0.0) {
    vec2 q = P.xz, d = vec2(0.62, 0.42);
    q.x += floor(q.y / d.y) * 0.27;
    vec2 bloc = floor(q / d), bord = (0.5 - abs(fract(q / d) - 0.5)) * d;
    vec3 r = hasard(vec3(bloc, 6.0));
    float net = 1.0 - smoothstep(0.08, 0.35, vPixel);
    Surface d_ = Surface(vec3(0.60, 0.52, 0.40) * (0.86 + 0.24 * moyen) * (1.0 + net * (r.x - 0.5) * 0.3), vec3(0.0), 0.9, 0.0, vec3(0.0), 1.0, 1.0);
    photographier(P.xz, r.yz * 4.0, dFdx(P.xz), dFdy(P.xz), 0.8, 0.35 * net, vec3(1.0, 0.0, 0.0), vec3(0.0, 0.0, -1.0), d_);
    d_.teinte *= 1.0 - 0.42 * couvre(min(bord.x, bord.y) - 0.010, max(vPixel, 0.004)) * net;
    // Poli par les pas : le milieu d'une dalle brille un peu.
    d_.rugosite = 0.78 - 0.22 * net * r.y;
    s.teinte = mix(s.teinte, d_.teinte, pave); s.pente = mix(s.pente, d_.pente, pave); s.rugosite = mix(s.rugosite, d_.rugosite, pave);
  }
  float bordure = (carte.r - 0.5) * 16.0, trait = max(vPixel, 0.05);
  vec3 bitume = vec3(0.115, 0.112, 0.108) * (0.85 + 0.3 * moyen + 0.15 * (petit - 0.5));
  s.teinte = mix(s.teinte, vec3(0.55, 0.52, 0.46), couvre(bordure - 1.5, trait) * (1.0 - pave) * 0.75);
  s.teinte = mix(s.teinte, bitume, couvre(bordure, trait));
  s.rugosite = mix(s.rugosite, 0.85, couvre(bordure, trait));
  s.ciel = mix(0.60, 1.0, carte.b);
  return s;
}
`;

const LOINTAIN = /* glsl */`
uniform sampler2D uTeintesDuLointain;
varying vec2 vPlan;
Surface surfaceDe(vec3 P, vec3 N, vec3 vueMonde, vec3 soleilMonde){
  Surface s = Surface(texture2D(uTeintesDuLointain, vPlan).rgb * 1.30, vec3(0.0), 0.95, 0.0, vec3(0.0), 1.0, 1.0);
  s.teinte *= 0.86 + 0.28 * mix(taches(P.xz * 0.03), 0.5, smoothstep(6.0, 30.0, vPixel));
  return s;
}
`;

const TOMBE = /* glsl */`
varying float vTombe;
Surface surfaceDe(vec3 P, vec3 N, vec3 vueMonde, vec3 soleilMonde){
  vec3 r = hasard(vec3(vTombe, 5.0, 23.0));
  Surface s = Surface(mix(vec3(0.66, 0.61, 0.53), vec3(0.76, 0.73, 0.67), r.y) * (0.82 + 0.30 * r.z), vec3(0.0), 0.86, 0.0, vec3(0.0), 1.0, 1.0);
  s.teinte *= 0.80 + 0.36 * taches(P.xz * 1.7 + r.xy * 20.0);
  vec2 plan = abs(N.y) > 0.6 ? P.xz : vec2(P.x + P.z, P.y);
  vec3 enBas = vec3(0.0, abs(N.y) > 0.6 ? 0.0 : 1.0, abs(N.y) > 0.6 ? 1.0 : 0.0);
  photographier(plan, r.xy * 7.0, dFdx(plan), dFdy(plan), 0.8, 0.4, cross(enBas, N), enBas, s);
  s.ciel = abs(N.y) > 0.6 ? 1.0 : 0.7;
  return s;
}
`;

const ARBRE = /* glsl */`
uniform sampler2D uBouquet;
varying vec2 vFeuille;
varying vec3 vArbre;              // espèce, tirage, écorce
varying float vDansLHouppier;     // 0 sous le houppier, 1 à son sommet
Surface surfaceDe(vec3 P, vec3 N, vec3 vueMonde, vec3 soleilMonde){
  Surface s = Surface(vec3(0.20, 0.16, 0.12), vec3(0.0), 0.95, 0.0, vec3(0.0), 1.0, 1.0);
  if (vArbre.z > 0.5) return s;
  vec4 bouquet = texture2D(uBouquet, vFeuille);
  if (bouquet.a < 0.4) discard;
  vec3 olivier = mix(vec3(0.19, 0.22, 0.12), vec3(0.27, 0.29, 0.18), vArbre.y), cypres = vec3(0.065, 0.105, 0.045), pin = mix(vec3(0.10, 0.15, 0.05), vec3(0.15, 0.19, 0.07), vArbre.y);
  s.teinte = vArbre.x < 0.5 ? olivier : vArbre.x < 1.5 ? cypres : pin;
  float detail = 1.0 - smoothstep(0.1, 0.5, vPixel);
  s.teinte *= mix(1.0, bouquet.r * 1.35, step(0.02, length(vFeuille - 0.5))) * mix(1.0, 0.55 + 0.9 * bruit(vec2(P.x + P.z, P.y - P.x) * 1.3), 0.75);
  s.ciel = mix(0.45, 1.0, vDansLHouppier);
  s.soleil = 0.85;
  s.pente = (vec3(bruit(P.xy * 2.1), bruit(P.yz * 2.1), bruit(P.zx * 2.1)) - 0.5) * 1.1;
  return s;
}
`;

const VIE = /* glsl */`
varying vec4 vTeinte;             // au carré : la teinte ; a : 0 étoffe ou bois, 0,5 pierre, 1 flamme de lanterne
uniform float uFenetresAllumees;
Surface surfaceDe(vec3 P, vec3 N, vec3 vueMonde, vec3 soleilMonde){
  Surface s = Surface(vTeinte.rgb * vTeinte.rgb, vec3(0.0), 0.92, 0.0, vec3(0.0), 1.0, 0.85);
  vec2 plan = abs(N.y) > 0.6 ? P.xz : vec2(P.x + P.z, P.y);
  if (vTeinte.a > 0.75) s.feu = vec3(1.0, 0.60, 0.26) * uFenetresAllumees * 5.0;
  else if (vTeinte.a > 0.25) {
    s.teinte *= mix(0.80, 1.12, taches(plan * 0.8));
    vec3 enBas = vec3(0.0, abs(N.y) > 0.6 ? 0.0 : 1.0, abs(N.y) > 0.6 ? 1.0 : 0.0);
    photographier(plan, vec2(0.0), dFdx(plan), dFdy(plan), 0.9, 0.55, cross(enBas, N), enBas, s);
  } else s.teinte *= mix(0.86, 1.08, taches(plan * 5.0));
  return s;
}
`;

const greffer = (source, repere, greffe) => {
  if (!source.includes(repere)) throw new Error(`three a changé ${repere} : la ville n'est pas habillée`);
  return source.replace(repere, greffe);
};

// Près du visiteur la fenêtre du soleil dit tout ; au-delà, la carte de la ville prend le relais, là où le profil en trace une.
const SOLEIL_AU_LOIN = PROFIL.ville?.ombre ? LECTURE_DE_L_OMBRE : "float soleilSurLaVille(vec3 point, vec3 normale){ return 1.0; }";
const OMBRE = /* glsl */`
#ifdef USE_SHADOWMAP
${SOLEIL_AU_LOIN}
float getShadow(sampler2D carte, vec2 taille, float biais, float rayon, vec4 coord){
  float soleil = ombreDuTemple(carte, taille, biais, rayon, coord) * surf.soleil;
  float sortie = sortieDe(vec3(coord.xy, coord.z + biais) / coord.w, 0.15);
  return sortie > 0.0 && soleil > 0.0 ? soleil * mix(1.0, soleilSurLaVille(vMonde, facette), sortie) : soleil;
}
#endif
`;

function matiere(nom, { surface, sommetEntete = "", sommet = "", uniformes = {}, photo, normaleDOmbre = "normalize(vNMonde)" }) {
  const materiau = new THREE.MeshStandardMaterial({ name: nom, color: 0xffffff, roughness: 1, metalness: 0 });
  const drapeaux = photo?.normale && photo.couleur ? "#define PHOTO\n" : "";
  const tous = { uHauteurImage: HAUTEUR_IMAGE, uLanternes: LANTERNES, uNuitDesRues: FENETRES_ALLUMEES, ...OMBRE_LOINTAINE, ...OMBRE_DE_LA_VILLE, ...uniformes };
  if (drapeaux) Object.assign(tous, { uPhotoC: { value: photo.couleur }, uPhotoN: { value: photo.normale }, uPhotoMoyenne: { value: photo.moyenne } });
  materiau.onBeforeCompile = (nuanceur) => {
    Object.assign(nuanceur.uniforms, tous);
    nuanceur.vertexShader = greffer(greffer(nuanceur.vertexShader,
      "#include <common>", `#include <common>\nuniform float uHauteurImage;\nvarying vec3 vMonde;\nvarying vec3 vNMonde;\nvarying float vPixel;\n${sommetEntete}`),
      "#include <begin_vertex>", `#include <begin_vertex>
        #ifdef USE_INSTANCING
          mat4 versLeMonde = modelMatrix * instanceMatrix;
          vec3 etirement = vec3(dot(instanceMatrix[0], instanceMatrix[0]), dot(instanceMatrix[1], instanceMatrix[1]), dot(instanceMatrix[2], instanceMatrix[2]));
          vNMonde = normalize(mat3(versLeMonde) * (objectNormal / etirement));
        #else
          mat4 versLeMonde = modelMatrix;
          vNMonde = normalize(mat3(versLeMonde) * objectNormal);
        #endif
        vMonde = (versLeMonde * vec4(transformed, 1.0)).xyz;
        vPixel = 2.0 * -(viewMatrix * vec4(vMonde, 1.0)).z / (projectionMatrix[1][1] * uHauteurImage);
        ${sommet}`);
    let f = nuanceur.fragmentShader;
    f = greffer(f, "#include <common>", `#include <common>\n${drapeaux}${COMMUN}${LUEUR_DES_LANTERNES}${surface}`);
    f = greffer(f, "#include <shadowmap_pars_fragment>", greffer(assemblage("vMonde", "facette", "vPixel"), "float getShadow(", "float ombreDuTemple(") + OMBRE);
    f = greffer(f, "#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>
      vec3 versLAstre = vec3(0.0, 1.0, 0.0);
      #if NUM_DIR_LIGHTS > 0
        versLAstre = directionalLights[0].direction * mat3(viewMatrix);
      #endif
      facette = ${normaleDOmbre};
      surf = surfaceDe(vMonde, normalize(vNMonde), normalize(vMonde - cameraPosition), versLAstre);`);
    f = greffer(f, "#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb = clamp(surf.teinte, 0.0, 0.95);");
    f = greffer(f, "#include <roughnessmap_fragment>", "float roughnessFactor = surf.rugosite;");
    f = greffer(f, "#include <normal_fragment_maps>", "#include <normal_fragment_maps>\nnormal = normalize(normal - mat3(viewMatrix) * surf.pente);");
    f = greffer(f, "#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += surf.feu + diffuseColor.rgb * lueurDesLanternes(vMonde, gl_FrontFacing ? normalize(vNMonde) : -normalize(vNMonde));");
    f = greffer(f, "#include <lights_fragment_end>", `// À l'ombre, un mur est éclairé par ceux d'en face : une lumière plus claire et plus neutre que celle du dôme, dont le bas est de terre.
      irradiance = mix(irradiance, vec3(dot(irradiance, vec3(0.2126, 0.7152, 0.0722))) * vec3(1.02, 1.0, 0.97), 0.65) * 1.5 * surf.ciel;
      #if defined( USE_ENVMAP ) && defined( RE_IndirectSpecular )
        iblIrradiance = mix(iblIrradiance, vec3(dot(iblIrradiance, vec3(0.2126, 0.7152, 0.0722))) * vec3(1.02, 1.0, 0.97), 0.65) * 1.5 * surf.ciel;
        radiance *= surf.ciel;
      #endif
      #include <lights_fragment_end>`);
    nuanceur.fragmentShader = f;
  };
  materiau.customProgramCacheKey = () => `${nom}-${drapeaux}`;
  return materiau;
}

const pierre = (jeux) => (PROFIL.habillageEssentiel ? null : jeux.get("pierre"));

export const matiereDeLaVille = (jeux) => matiere("Ville", {
  surface: FACADES, photo: pierre(jeux), normaleDOmbre: "normalize(cross(dFdx(vMonde), dFdy(vMonde)))", uniformes: { uFenetresAllumees: FENETRES_ALLUMEES },
  sommetEntete: "attribute vec4 mur;\nattribute vec2 repere;\nvarying vec4 vMur;\nflat varying vec2 vRepere;\n",
  sommet: "vMur = mur / 32.0;\nvRepere = vec2((repere.x - 32768.0) / 256.0, repere.y);",
});

export const matiereDuSol = (jeux) => matiere("Sol_de_la_ville", { surface: SOL, photo: pierre(jeux), uniformes: SOL_DE_LA_VILLE });

export const matiereDuLointain = (teintes) => matiere("Lointain", {
  surface: LOINTAIN, uniformes: { uTeintesDuLointain: { value: teintes } }, sommetEntete: "varying vec2 vPlan;\n", sommet: "vPlan = uv;",
});

export const matiereDesTombes = (jeux) => matiere("Tombes", {
  surface: TOMBE, photo: pierre(jeux), sommetEntete: "varying float vTombe;\n", sommet: "vTombe = floor(instanceMatrix[3].x * 3.0) + floor(instanceMatrix[3].z * 3.0) * 57.0;",
});

export const matiereDeLaVie = (jeux) => Object.assign(matiere("Vie", {
  surface: VIE, photo: pierre(jeux), uniformes: { uFenetresAllumees: FENETRES_ALLUMEES }, sommetEntete: "attribute vec4 teinte;\nvarying vec4 vTeinte;\n", sommet: "vTeinte = teinte;",
}), { side: THREE.DoubleSide });

/** Les arbres, de `depuis` à `jusque` mètres de l'œil : hors de là, chacun se replie sur un point. */
export function matiereDesArbres({ bouquet, depuis, jusque }) {
  const materiau = matiere("Arbres", {
    surface: ARBRE, uniformes: { uBouquet: { value: bouquet }, uPortee: { value: new THREE.Vector2(depuis, jusque) } },
    sommetEntete: "attribute float ecorce;\nattribute vec2 arbre;\nuniform vec2 uPortee;\nvarying vec2 vFeuille;\nvarying vec3 vArbre;\nvarying float vDansLHouppier;\n",
    sommet: `vFeuille = uv;
      vArbre = vec3(arbre, ecorce);
      vDansLHouppier = clamp(0.5 + 0.6 * objectNormal.y, 0.0, 1.0);
      float eloignement = distance(cameraPosition, (modelMatrix * instanceMatrix[3]).xyz);
      if (eloignement < uPortee.x || eloignement >= uPortee.y) transformed = vec3(0.0);`,
  });
  // Lu par la pré-passe de profondeur, qui saute ce qui se découpe.
  return Object.assign(materiau, { side: THREE.DoubleSide, alphaTest: 0.01 });
}
