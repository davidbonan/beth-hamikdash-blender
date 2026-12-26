// Les escarbilles : ce que le feu de l'autel jette dans la nuit, chaque point suivant seul sa montée depuis la grande ma'arakha.
import * as THREE from "three";
import { DIAMETRE_VU, nuee } from "./nuee.js";

const TAILLE = 0.045;
const COULEUR = new THREE.Color(4.0, 1.1, 0.18);

/** `tFeu` : l'image du feu, dont l'alpha dit ce qui le traverse. `jaillirDe` attend le Vector4 de `foyersDuFeu`, centre et demi-côté. */
export function escarbilles(nombre, { tFeu }) {
  const braises = nuee(nombre, {
    couleur: COULEUR,
    uniforms: { uFoyer: { value: new THREE.Vector4() }, tFeu: { value: tFeu } },
    place: /* glsl */`
      uniform vec4 uFoyer;
      uniform float uTemps;
      attribute vec4 tirage;
      varying float vEclat, vDistance, vDerriere;
      ${DIAMETRE_VU}
      void main(){
        float duree = 3.5 + 5.0 * tirage.z;
        float age = fract(uTemps / duree + tirage.x * 7.13);
        float t = age * duree, tour = tirage.y * 6.2832;
        vec3 p = uFoyer.xyz + vec3(cos(tour), 0.0, sin(tour)) * uFoyer.w * sqrt(tirage.w);
        p.y += t * (1.3 + 1.5 * tirage.y);
        p.xz += 0.55 * (0.3 + age) * vec2(sin(t * 1.7 + tirage.x * 40.0), cos(t * 1.3 + tirage.z * 40.0));
        vec4 vue = viewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * vue;
        vDistance = -vue.z;
        vec2 versLeFoyer = normalize(uFoyer.xz - cameraPosition.xz);
        vDerriere = smoothstep(-0.5, 0.5, dot(p.xz - uFoyer.xz, versLeFoyer) / uFoyer.w);
        vEclat = pow(1.0 - age, 1.6) * smoothstep(0.0, 0.04, age) * poserLeDiametre(${TAILLE} * (0.5 + tirage.w), vue);
      }`,
    voile: {
      declare: "uniform sampler2D tFeu; varying float vDerriere;",
      part: "mix(1.0, texture2D(tFeu, ici).a, vDerriere)",
    },
  });
  return { ...braises, jaillirDe: (foyer) => braises.uniforms.uFoyer.value.copy(foyer) };
}
