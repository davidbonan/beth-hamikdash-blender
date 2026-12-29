// La lumière sans direction d'un figurant : celle que son lieu reçoit, cuite sur six faces par modele/beit_hamikdash_sondes.py.
// Sous le ciel global de la scène, il s'éclairait au fond d'une salle comme en pleine cour, et se lisait collé sur le décor.
import * as THREE from "three";
import { decoderAPart } from "./images_a_part.js";
import { CUITE_DU_MOMENT, DECLARATION_DES_LUEURS, ETENDUE_DE_LA_MENORA, PART_DU_CALCAIRE, REBOND_DU_FEU, RETOUR_DU_FEU, TEINTE_CUITE, UNIFORMES_DES_LUEURS, lueursDeLaSalle } from "./matieres.js";

// Ce que la pierre à l'ombre reprend de sa cour ensoleillée (REBOND_DU_CALCAIRE) : sans lui, le lin virait au gris devant elle.
const REBOND_DE_LA_COUR = "vec3(1.20, 1.15, 1.04)";

const LECTURE = /* glsl */`
uniform float uCalcaire;
uniform float uPresence;
#ifdef LUMIERE_CUITE
  uniform sampler2D uCarte;
  uniform float uEchelle;
#endif
uniform vec3 uRecu[6];
uniform vec3 uTeinteCiel;
uniform vec4 uMenora;
${RETOUR_DU_FEU}
${DECLARATION_DES_LUEURS}
const vec3 LUMA_LIEU = vec3(0.2126, 0.7152, 0.0722);
const float REFLET_DU_METAL = 1.6;
vec3 lumiereDuLieu(vec3 n) {
  vec3 part = n * n;
  return part.x * (n.x > 0.0 ? uRecu[0] : uRecu[1]) + part.y * (n.y > 0.0 ? uRecu[2] : uRecu[3])
       + part.z * (n.z > 0.0 ? uRecu[4] : uRecu[5]);
}
`;

const MONDE_DU_POINT = "vec3 mondeDuPoint = cameraPosition - (vec4(vViewPosition, 0.0) * viewMatrix).xyz;\n";
const POSE = /* glsl */`
{
  vec3 recu = lumiereDuLieu(inverseTransformDirection(normal, viewMatrix));
  #ifdef LUMIERE_CUITE
    // Cuite sur la forme : le grain de la peau et du lin s'y rajoute par ce que le lieu donne à sa normale.
    float lisse = dot(lumiereDuLieu(inverseTransformDirection(nonPerturbedNormal, viewMatrix)), LUMA_LIEU);
    vec3 carte = texture2D(uCarte, vMapUv).rgb;
    #ifdef CARTE_EN_RACINE
      carte *= carte;
    #endif
    recu = carte * uEchelle * clamp(dot(recu, LUMA_LIEU) / max(lisse, 1e-4), 0.5, 1.6);
  #endif
  vec3 teinte = uCuite * (uTeinteCiel + retourDuFeu(mondeDuPoint)) * mix(vec3(1.0), ${REBOND_DE_LA_COUR}, uCalcaire);
  float cache = clamp(dot(recu, LUMA_LIEU) / max(dot(lumiereDuLieu(inverseTransformDirection(normal, viewMatrix)), LUMA_LIEU), 1e-4), 0.0, 1.0);
  recu *= teinte;
  // Le reflet du ciel suit la part de ciel qui arrive jusqu'ici.
  float partDuCiel = clamp(dot(recu, LUMA_LIEU) / max(dot(irradiance + iblIrradiance, LUMA_LIEU), 1e-4), 0.0, 1.0);
  // Le ciel global est presque le même de tous côtés, l'or y perdait son galbe : il reflète ce que son lieu a en face de lui.
  vec3 enFace = lumiereDuLieu(inverseTransformDirection(reflect(-geometryViewDir, normal), viewMatrix)) * RECIPROCAL_PI * teinte;
  radiance = mix(radiance * partDuCiel, enFace * cache * REFLET_DU_METAL, metalnessFactor);
  irradiance = recu;
  iblIrradiance = vec3(0.0);
}
#include <lights_fragment_end>
`;

// Qui entre ou sort sous les yeux du visiteur se tisse point par point : transparent, il se verrait au travers de lui-même.
const TISSAGE = /* glsl */`#include <clipping_planes_fragment>
if (uPresence < 1.0 && fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) >= uPresence) discard;`;
const presenceDe = (figurant) => (figurant.userData.presence ??= { value: 1 });

/** `part` : 0 absent, 1 là. */
export function reglerLaPresence(figurant, part) {
  const presence = THREE.MathUtils.clamp(part, 0, 1);
  presenceDe(figurant).value = presence;
  figurant.traverse((o) => { if (o.isMesh) o.material.tisse = presence < 1; });
}

function remplacer(source, repere, greffe) {
  if (!source.includes(repere)) throw new Error(`three a changé ${repere} : figurant sans la lumière de son lieu`);
  return source.replace(repere, greffe);
}

// L'appoint, directionnelle sans ombre que three range après le soleil, traverse les murs : la sonde a déjà compté ce qu'il imite.
function soleilSeul() {
  const appel = "RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );";
  const morceau = THREE.ShaderChunk.lights_fragment_begin;
  const debut = morceau.indexOf("#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )");
  if (debut < 0) throw new Error("three a changé lights_fragment_begin : appoint compté deux fois sur les figurants");
  return morceau.slice(0, debut) + remplacer(morceau.slice(debut), appel, `
    #if UNROLLED_LOOP_INDEX < NUM_DIR_LIGHT_SHADOWS
      ${appel}
    #endif`);
}

// Réduite à un point, la Menora brûlait en blanc le visage de qui l'allume, à une coudée d'elle.
function menoraEtendue(morceau) {
  const lecture = "getPointLightInfo( pointLight, geometryPosition, directLight );";
  return remplacer(morceau, lecture, `${lecture}
    if (distance(pointLight.position, (viewMatrix * vec4(uMenora.xyz, 1.0)).xyz) < 0.01) {
      vec3 versLaMenora = pointLight.position - geometryPosition;
      float ecart = dot(versLaMenora, versLaMenora);
      directLight.color *= ecart / (ecart + uMenora.w);
    }`);
}

async function textureCuite({ carte, plafond }) {
  const texture = new THREE.Texture(await decoderAPart(carte, { plafond }));
  texture.flipY = false;
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.needsUpdate = true;
  return texture;
}

function recevoir(materiau, { uRecu, uPresence, echelle, racine }) {
  const cuite = materiau.lumiereCuite;
  if (cuite) {
    materiau.defines = { ...materiau.defines, LUMIERE_CUITE: "", ...(racine && { CARTE_EN_RACINE: "" }) };
    // La carte porte déjà l'ombre des creux.
    materiau.aoMap = null;
  }
  materiau.onBeforeCompile = (nuanceur) => {
    if (cuite) Object.assign(nuanceur.uniforms, { uCarte: { value: cuite }, uEchelle: { value: echelle } });
    Object.assign(nuanceur.uniforms, { uRecu, uPresence, uCuite: CUITE_DU_MOMENT, uTeinteCiel: TEINTE_CUITE, uRebondDuFeu: REBOND_DU_FEU, uCalcaire: PART_DU_CALCAIRE,
      uMenora: ETENDUE_DE_LA_MENORA, ...UNIFORMES_DES_LUEURS });
    let source = remplacer(nuanceur.fragmentShader, "#include <common>", `#include <common>\n${LECTURE}`);
    source = remplacer(source, "#include <clipping_planes_fragment>", TISSAGE);
    source = remplacer(source, "#include <lights_fragment_begin>", `${MONDE_DU_POINT}${menoraEtendue(soleilSeul())}${lueursDeLaSalle("mondeDuPoint")}`);
    nuanceur.fragmentShader = remplacer(source, "#include <lights_fragment_end>", POSE);
  };
  materiau.customProgramCacheKey = () => (cuite ? "lumiere_du_lieu_cuite" : "lumiere_du_lieu");
}

// Celui qui marche change de lieu : il se relit sur les faces rendues, que l'appelant tient à jour.
export function eclairerEnMarche(figurant) {
  const uRecu = { value: Array.from({ length: 6 }, () => new THREE.Vector3(0.6, 0.55, 0.5)) };
  figurant.traverse((o) => { if (o.isMesh) recevoir(o.material, { uRecu, uPresence: presenceDe(figurant) }); });
  return uRecu.value;
}

// `faces` : +x -x +y -y +z -z. Le bois et le métal se partagent entre figurants, leur lumière non : chacun a sa copie.
// `cuite` : la lumière cuite sur la maille d'un figurant pris en pose, { carte, plafond, echelle, racine } ; ses cordes gardent celle du lieu.
export async function eclairerParSonLieu(figurant, faces, cuite) {
  const texture = cuite && await textureCuite(cuite);
  const uRecu = { value: faces.map((face) => new THREE.Vector3(...face)) };
  const copies = new Map();
  figurant.traverse((o) => {
    if (!o.isMesh) return;
    if (!copies.has(o.material)) {
      const copie = o.material.clone();
      // Posée sur la matière, elle se plafonne, s'envoie et se libère avec ses autres textures.
      if (texture && o.name.endsWith("_corps")) copie.lumiereCuite = texture;
      recevoir(copie, { uRecu, uPresence: presenceDe(figurant), ...cuite });
      copies.set(o.material, copie);
    }
    o.material = copies.get(o.material);
  });
  return uRecu.value;
}
