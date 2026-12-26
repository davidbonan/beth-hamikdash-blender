// Les nuées : des points que leur nuanceur place seul, chacun d'après son `tirage`, quatre nombres au hasard. Éteintes tant qu'on ne les dose pas.
import * as THREE from "three";
import { Pass } from "three/addons/postprocessing/Pass.js";
import { HAUTEUR_IMAGE } from "./matieres.js";
import { DISTANCE_LUE, PROFONDEUR_DE_LA_SCENE } from "./profondeur_de_la_scene.js";

/** `place` : le nuanceur de sommet, qui pose `vEclat` et `vDistance` ; `voile` : ce que l'air devant le grain en laisse passer, à l'écran `ici`. */
export function nuee(nombre, { couleur, uniforms, place, voile = { declare: "", part: "1.0" } }) {
  const geometrie = new THREE.BufferGeometry()
    .setAttribute("position", new THREE.BufferAttribute(new Float32Array(nombre * 3), 3))
    .setAttribute("tirage", new THREE.BufferAttribute(Float32Array.from({ length: nombre * 4 }, Math.random), 4));
  const points = new THREE.Points(geometrie, new THREE.ShaderMaterial({
    uniforms: { ...PROFONDEUR_DE_LA_SCENE, uHauteurImage: HAUTEUR_IMAGE, uTemps: { value: 0 }, uPart: { value: 0 }, uCouleur: { value: couleur }, ...uniforms },
    vertexShader: place,
    fragmentShader: /* glsl */`
      ${DISTANCE_LUE}
      uniform vec3 uCouleur;
      uniform float uPart;
      varying float vEclat, vDistance;
      ${voile.declare}
      void main(){
        vec2 ici = gl_FragCoord.xy / vec2(textureSize(tProfondeur, 0));
        float z = distanceLue(ici);
        if (z > 0.0 && z < vDistance) discard;
        float r = length(gl_PointCoord - 0.5) * 2.0;
        gl_FragColor = vec4(uCouleur * (uPart * vEclat * ${voile.part} * smoothstep(1.0, 0.2, r)), 1.0);
      }`,
    transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending,
  }));
  points.frustumCulled = false;
  points.visible = false;
  const { uPart, uTemps } = points.material.uniforms;
  return {
    points,
    uniforms: points.material.uniforms,
    doser(part) {
      uPart.value = part;
      points.visible = part > 0.01;
    },
    avancerA(temps) { uTemps.value = temps; },
  };
}

// Sous le diamètre minimal le point garde sa taille et perd de l'éclat : plus petit, il clignoterait.
export const DIAMETRE_VU = /* glsl */`
  uniform float uHauteurImage;
  const float DIAMETRE_MIN = 1.4;
  float poserLeDiametre(float taille, vec4 vue){
    float diametre = taille * projectionMatrix[1][1] * 0.5 * uHauteurImage / max(0.3, -vue.z);
    gl_PointSize = max(DIAMETRE_MIN, diametre);
    float part = min(1.0, diametre / DIAMETRE_MIN);
    return part * part;
  }`;

/** Les nuées se tracent hors de la scène, après le feu : son voile les assombrirait, et les sondes de reflet les figeraient dans l'or. */
export class PasseDesNuees extends Pass {
  constructor(camera) {
    super();
    this.needsSwap = false;
    this.camera = camera;
    this.scene = new THREE.Scene();
  }

  accueillir(...nuees) {
    for (const { points } of nuees) this.scene.add(points);
  }

  render(renderer, writeBuffer, readBuffer) {
    if (!this.scene.children.some((points) => points.visible)) return;
    const { autoClear } = renderer;
    renderer.autoClear = false;
    renderer.setRenderTarget(readBuffer);
    renderer.render(this.scene, this.camera);
    renderer.autoClear = autoClear;
  }
}
