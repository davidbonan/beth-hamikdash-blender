// Les poussières : un champ de grains qui suit l'œil et se referme sur lui-même, que seule montre la lumière qu'il traverse.
import * as THREE from "three";
import { DIAMETRE_VU, nuee } from "./nuee.js";
import { AU_SOLEIL, OMBRE_LOINTAINE } from "./ombres.js";

const COTE_DU_CHAMP = 14;

/** `eclairement` : en GLSL, la fonction `float eclairement(vec3 p)`, ce que le grain posé en `p` reçoit et renvoie vers l'œil. */
const poussieres = (nombre, { taille, couleur, uniforms, eclairement, voile }) => nuee(nombre, {
  couleur, uniforms, voile,
  place: /* glsl */`
    uniform float uTemps;
    attribute vec4 tirage;
    varying float vEclat, vDistance;
    ${DIAMETRE_VU}
    ${eclairement}
    const float COTE = ${COTE_DU_CHAMP.toFixed(1)};
    void main(){
      vec3 derive = vec3(0.05, 0.03, 0.04) * uTemps * (tirage.w - 0.3)
                  + 0.12 * vec3(sin(uTemps * 0.31 + tirage.x * 30.0), cos(uTemps * 0.23 + tirage.y * 30.0), sin(uTemps * 0.27 + tirage.z * 30.0));
      vec3 ecart = (fract(tirage.xyz + (derive - cameraPosition) / COTE) - 0.5) * COTE;
      vec3 p = cameraPosition + ecart;
      vec4 vue = viewMatrix * vec4(p, 1.0);
      gl_Position = projectionMatrix * vue;
      vDistance = -vue.z;
      // Le bord du champ s'éteint avant de se refermer, et rien ne passe au ras de l'œil.
      float portee = length(ecart);
      float visible = smoothstep(0.5, 0.35, portee / COTE) * smoothstep(1.0, 2.5, portee);
      vEclat = (0.5 + 0.5 * sin(uTemps * 0.7 + tirage.w * 40.0)) * visible * eclairement(p) * poserLeDiametre(${taille} * (0.5 + tirage.w), vue);
    }`,
});

/** Celles du Heikhal, que le jour de la porte et les lampes allument entre les murs de la nef. */
export function poussieresDOr(nombre) {
  const grains = poussieres(nombre, {
    taille: 0.011, couleur: new THREE.Color(2.6, 1.8, 0.90),
    uniforms: { uMin: { value: new THREE.Vector3() }, uMax: { value: new THREE.Vector3() } },
    eclairement: /* glsl */`
      uniform vec3 uMin, uMax;
      float eclairement(vec3 p){
        vec3 dedans = step(uMin, p) * step(p, uMax);
        return dedans.x * dedans.y * dedans.z;
      }`,
  });
  return {
    ...grains,
    flotterDans(nef) {
      grains.uniforms.uMin.value.copy(nef.min);
      grains.uniforms.uMax.value.copy(nef.max);
    },
  };
}

/** Celles des rais de soleil : en plein soleil comme en pleine ombre un grain ne se voit pas, seulement là où les deux se touchent. */
export function poussieresAuSoleil(nombre) {
  const grains = poussieres(nombre, {
    taille: 0.012, couleur: new THREE.Color(4.0, 3.2, 2.1),
    // Devant le ciel, un grain se lirait comme une étoile en plein jour.
    voile: { declare: "", part: "(z > 0.0 ? 1.0 : 0.15)" },
    uniforms: { uCarteLointaine: OMBRE_LOINTAINE.uCarteLointaine, uOmbreLointaine: OMBRE_LOINTAINE.uOmbreLointaine, uVersLAstre: { value: new THREE.Vector3(0, 1, 0) } },
    eclairement: /* glsl */`
      ${AU_SOLEIL}
      uniform vec3 uVersLAstre;
      float eclairement(vec3 p){
        if (auSoleil(p) == 0.0) return 0.0;
        const float VOISINAGE = 2.5;
        float ombre = 4.0 - auSoleil(p + vec3(VOISINAGE, 0.0, 0.0)) - auSoleil(p - vec3(VOISINAGE, 0.0, 0.0))
                          - auSoleil(p + vec3(0.0, 0.0, VOISINAGE)) - auSoleil(p - vec3(0.0, 0.0, VOISINAGE));
        float versLAstre = max(0.0, dot(normalize(p - cameraPosition), uVersLAstre));
        return min(1.0, 0.5 * ombre) * (0.3 + 0.7 * versLAstre * versLAstre);
      }`,
  });
  return { ...grains, tournerVers: (astre) => grains.uniforms.uVersLAstre.value.copy(astre) };
}
