// Le jour de la porte : ce que la baie du Heikhal, vue du dedans, traîne de lumière dans l'air sombre. Un flou radial depuis la baie, au quart de la définition.
import * as THREE from "three";
import { FullScreenQuad, Pass } from "three/addons/postprocessing/Pass.js";

const PORTEE = 0.75;
// Sous ce linéaire, la salle elle-même : seul ce que le jour éclaire traîne.
const SEUIL = 0.5;

export class JourDeLaPorte extends Pass {
  constructor(prises) {
    super();
    this.needsSwap = false;
    this.enabled = false;
    this.baie = new THREE.Vector3();
    this.nef = new THREE.Box3();
    this.cible = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.material = new THREE.ShaderMaterial({
      uniforms: { tDiffuse: { value: null }, uBaie: { value: new THREE.Vector2() } },
      vertexShader: /* glsl */`
        varying vec2 vUv;
        void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
      fragmentShader: /* glsl */`
        uniform sampler2D tDiffuse;
        uniform vec2 uBaie;
        varying vec2 vUv;
        void main(){
          vec2 pas = (uBaie - vUv) * ${(PORTEE / prises).toFixed(5)};
          vec2 p = vUv + pas * fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
          vec3 somme = vec3(0.0);
          float poids = 1.0;
          for (int i = 0; i < ${prises}; i++) {
            vec2 dans = step(vec2(0.0), p) * step(p, vec2(1.0));
            vec3 c = min(texture2D(tDiffuse, clamp(p, 0.0, 1.0)).rgb, 2.0);
            somme += poids * dans.x * dans.y * c * smoothstep(${SEUIL}, ${(3 * SEUIL).toFixed(3)}, max(c.r, max(c.g, c.b)));
            p += pas;
            poids *= ${Math.pow(0.16, 1 / prises).toFixed(5)};
          }
          gl_FragColor = vec4(somme / ${prises}.0, 1.0);
        }`,
      depthTest: false, depthWrite: false,
    });
    this.quad = new FullScreenQuad(this.material);
    this.versLaBaie = new THREE.Vector3();
    this.regard = new THREE.Vector3();
  }

  setSize(largeur, hauteur) {
    this.cible.setSize(Math.round(largeur / 4), Math.round(hauteur / 4));
  }

  entrerPar(porte, nef) {
    porte.getCenter(this.baie);
    this.nef.copy(nef);
  }

  /** La part que l'œil en reçoit : entière face à la baie, nulle dès qu'elle passe derrière lui. */
  viser(camera, part) {
    this.enabled = false;
    if (part <= 0.01 || !this.nef.containsPoint(camera.position)) return 0;
    this.versLaBaie.copy(this.baie).sub(camera.position).normalize();
    const face = THREE.MathUtils.smoothstep(this.versLaBaie.dot(camera.getWorldDirection(this.regard)), 0.35, 0.8);
    if (face <= 0) return 0;
    this.versLaBaie.copy(this.baie).project(camera);
    this.material.uniforms.uBaie.value.set(this.versLaBaie.x * 0.5 + 0.5, this.versLaBaie.y * 0.5 + 0.5);
    this.enabled = true;
    return face * part;
  }

  render(renderer, writeBuffer, readBuffer) {
    this.material.uniforms.tDiffuse.value = readBuffer.texture;
    renderer.setRenderTarget(this.cible);
    this.quad.render(renderer);
  }
}
