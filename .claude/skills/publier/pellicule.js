// La pellicule des images du site : ce qu'un objectif et l'air ajoutent face à une lumière — faisceaux, auréole, brume dorée, halo — et le tirage. La visite ne la charge pas.
import * as THREE from "three";
import { FullScreenQuad, Pass } from "three/addons/postprocessing/Pass.js";
import { AIR_DU_CIEL } from "./atmosphere.js";
import { EXPOSITION } from "./matieres.js";
import { DISTANCE_LUE, PROFONDEUR_DE_LA_SCENE } from "./profondeur_de_la_scene.js";

const { camera, rendu, scene } = window.__moteur;
const PLEIN_CADRE = "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }";
const nuanceur = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, vertexShader: PLEIN_CADRE, fragmentShader, depthTest: false, depthWrite: false });

// `uSource` : la source dans le cadre, qui peut en sortir ; `uLargeur` : celle de son auréole, en hauteurs d'image.
const partages = { uSource: { value: new THREE.Vector2() }, uCouleur: { value: new THREE.Vector3() }, uLargeur: { value: 0.2 }, uAspect: { value: 1 }, ...PROFONDEUR_DE_LA_SCENE };
const AUREOLE = /* glsl */`
  uniform vec2 uSource; uniform float uLargeur, uAspect;
  float aureole(vec2 p, float largeur){ vec2 e = (p - uSource) * vec2(uAspect, 1.0); return exp(-length(e) / largeur); }`;

const SOURCE = nuanceur({ ...partages, tDiffuse: { value: null }, uPortee: { value: 0 } }, /* glsl */`
  ${DISTANCE_LUE} ${AUREOLE}
  uniform sampler2D tDiffuse; uniform float uPortee; varying vec2 vUv;
  void main(){
    float z = distanceLue(vUv);
    float libre = z == 0.0 || (uPortee > 0.0 && z > uPortee) ? 1.0 : 0.0;
    vec3 c = texture2D(tDiffuse, vUv).rgb;
    float nuage = clamp(dot(c, vec3(0.3333)), 0.0, 4.0);
    gl_FragColor = vec4(vec3(libre * aureole(vUv, uLargeur) * mix(1.0, nuage, 0.6)), 1.0);
  }`);

const FAISCEAUX = nuanceur({ ...partages, tSource: { value: null }, uElan: { value: 1 } }, /* glsl */`
  uniform sampler2D tSource; uniform vec2 uSource; uniform float uElan; varying vec2 vUv;
  const int PRISES = 180;
  void main(){
    float decale = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    float somme = 0.0, poids = 0.0;
    for (int i = 0; i < PRISES; i++) {
      float t = (float(i) + decale) / float(PRISES);
      vec2 p = mix(vUv, uSource, t * uElan);
      float w = 1.0 - 0.75 * t;
      vec2 dedans = step(vec2(0.0), p) * step(p, vec2(1.0));
      somme += w * texture2D(tSource, clamp(p, 0.0, 1.0)).r * mix(0.55, 1.0, dedans.x * dedans.y);
      poids += w;
    }
    gl_FragColor = vec4(vec3(somme / poids), 1.0);
  }`);

const FONDRE = nuanceur({ tSource: { value: null }, uPas: { value: new THREE.Vector2() } }, /* glsl */`
  uniform sampler2D tSource; uniform vec2 uPas; varying vec2 vUv;
  void main(){
    float somme = 0.0, poids = 0.0;
    for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) {
      float w = exp(-float(i * i + j * j) / 6.0);
      somme += w * texture2D(tSource, vUv + uPas * vec2(i, j)).r; poids += w;
    }
    gl_FragColor = vec4(vec3(somme / poids), 1.0);
  }`);

const TIRAGE = nuanceur({ ...partages, tDiffuse: { value: null }, tFaisceaux: { value: null }, uPortee: SOURCE.uniforms.uPortee, uDoses: { value: new THREE.Vector4() }, uBrume: { value: new THREE.Vector4() } }, /* glsl */`
  ${DISTANCE_LUE} ${AUREOLE}
  uniform sampler2D tDiffuse, tFaisceaux; uniform vec3 uCouleur; uniform vec4 uDoses, uBrume; uniform float uPortee; varying vec2 vUv;
  // Le bruit fait le tour en n pas et se referme ; pas de mod() : Metal rend mod(41, 41) = 41, et une couture barre le ciel.
  float hasard(float i, float n){ return fract(sin((i - n * step(n - 0.5, i) + n) * 91.17) * 4375.85); }
  float onde(float tour, float n){ float x = tour * n, i = floor(x), f = fract(x); return mix(hasard(i, n), hasard(i + 1.0, n), f * f * (3.0 - 2.0 * f)); }
  // Ce que l'air a d'inégal autour de la source : des rais larges, et de plus fins.
  float stries(){
    vec2 e = (vUv - uSource) * vec2(uAspect, 1.0);
    float tour = atan(e.y, e.x) / 6.283185 + 0.5;
    return mix(1.0, 2.0 * onde(tour, 41.0) * (0.45 + 1.1 * onde(tour, 143.0)), uDoses.w * smoothstep(0.03, 0.3, length(e)));
  }
  // Un mur devant l'astre éteint son auréole ; sorti du cadre, on le tient pour visible.
  float partVue(){
    float vue = 0.0;
    for (int i = 0; i < 32; i++) {
      float a = float(i) * 2.399963, r = 0.012 + 0.11 * sqrt(float(i) / 32.0);
      vec2 p = uSource + r * vec2(cos(a) / uAspect, sin(a));
      vec2 dedans = step(vec2(0.0), p) * step(p, vec2(1.0));
      float z = distanceLue(p);
      vue += dedans.x * dedans.y < 0.5 || z == 0.0 || (uPortee > 0.0 && z > uPortee) ? 1.0 : 0.0;
    }
    return vue / 32.0;
  }
  void main(){
    vec4 c = texture2D(tDiffuse, vUv);
    float z = distanceLue(vUv);
    float rai = texture2D(tFaisceaux, vUv).r * stries();
    // La brume s'épaissit au loin et du côté de la source : elle détache les plans.
    float loin = z == 0.0 ? 0.0 : 1.0 - exp(-max(z - uBrume.y, 0.0) / uBrume.z);
    float vers = mix(uBrume.w, 1.0, aureole(vUv, 0.55));
    c.rgb = mix(c.rgb * uDoses.z, uCouleur * vers, uBrume.x * loin);
    float voile = aureole(vUv, uLargeur * 0.5) + 0.35 * aureole(vUv, uLargeur * 2.2);
    c.rgb += uCouleur * (uDoses.x * rai + uDoses.y * voile * partVue());
    gl_FragColor = c;
  }`);

const CONSIGNE = { exposition: 1, couleur: [1, 0.62, 0.3], eclat: 1, largeur: 0.22, elan: 1, faisceaux: 0, stries: 0, aureole: 0, source: null, derriere: 0, air: 1, brume: {}, halo: {}, tirage: {} };
const BRUME = { part: 0, pres: 20, portee: 200, dosAuSoleil: 0.25 };
const TIRAGES = { froid: "uFroid", chaud: "uChaud", contraste: "uContraste", saturation: "uSaturation", vignette: "uVignette", releve: "uReleve" };
// Les niveaux larges se dorent : au rouge de la visite, un feu de près rougissait tout le ciel.
const BLANC = new THREE.Vector3(1, 1, 1), HALO_DORE = new THREE.Vector3(1.25, 0.92, 0.58);
const LARGEUR_DU_HALO = 960;
let consigne = CONSIGNE;

const { passes } = rendu.composeur, ayant = (nom) => passes.find((passe) => passe.uniforms?.[nom]);
const passeDuHalo = passes.find((passe) => "strength" in passe), etalonnage = ayant("uVignette"), densiteDeLAir = scene.fog.density;

// La visite refait son halo et son étalonnage à chaque image : la consigne les reprend juste avant qu'ils ne servent.
class Halo extends Pass {
  constructor() { super(); this.needsSwap = false; }
  render() {
    const { force, rayon, seuil } = consigne.halo;
    if (force === undefined) return;
    // Ses flous se comptent en pixels : sans largeur fixe, il rétrécirait quand la définition monte.
    const { width, height } = rendu.composeur.renderTarget1;
    if (passeDuHalo.renderTargetBright.width !== LARGEUR_DU_HALO / 2) passeDuHalo.setSize(LARGEUR_DU_HALO, LARGEUR_DU_HALO * height / width);
    // Le seuil se lit à l'écran : la nuit, l'œil ouvre, et tout passait au-dessus.
    Object.assign(passeDuHalo, { strength: force, radius: rayon, threshold: seuil / (EXPOSITION.value * consigne.exposition) });
    passeDuHalo.bloomTintColors.forEach((teinte, niveau) => teinte.lerpVectors(BLANC, HALO_DORE, niveau / 4));
  }
}

class Pellicule extends Pass {
  constructor() {
    super();
    this.quad = new FullScreenQuad();
    this.cibles = [0, 1].map(() => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false }));
  }
  setSize(l, h) { for (const cible of this.cibles) cible.setSize(Math.ceil(l / 2), Math.ceil(h / 2)); }
  tracer(renderer, materiau, vers) {
    this.quad.material = materiau;
    renderer.setRenderTarget(vers);
    this.quad.render(renderer);
  }
  render(renderer, ecriture, lecture) {
    regler();
    const [a, b] = this.cibles;
    SOURCE.uniforms.tDiffuse.value = TIRAGE.uniforms.tDiffuse.value = lecture.texture;
    this.tracer(renderer, SOURCE, a);
    FAISCEAUX.uniforms.tSource.value = a.texture;
    this.tracer(renderer, FAISCEAUX, b);
    // Une fois de près, une fois de loin : les départs décalés se liraient en trame.
    for (const [de, vers, pas] of [[b, a, 1], [a, b, 3]]) {
      FONDRE.uniforms.tSource.value = de.texture;
      FONDRE.uniforms.uPas.value.set(pas / de.width, pas / de.height);
      this.tracer(renderer, FONDRE, vers);
    }
    TIRAGE.uniforms.tFaisceaux.value = b.texture;
    this.tracer(renderer, TIRAGE, ecriture);
  }
}

// Rend si la source est devant l'objectif : dans son dos, elle ne fait ni faisceau ni auréole.
function viserLaSource() {
  const point = consigne.source ? new THREE.Vector3(...consigne.source) : camera.position.clone().addScaledVector(new THREE.Vector3().fromArray(AIR_DU_CIEL.value), 5000);
  const devant = point.clone().applyMatrix4(camera.matrixWorldInverse).z < 0;
  point.project(camera);
  partages.uSource.value.set(point.x * 0.5 + 0.5, point.y * 0.5 + 0.5);
  partages.uAspect.value = camera.aspect;
  return devant;
}

function regler() {
  const { exposition, stries, couleur, eclat, largeur, elan, faisceaux, aureole, derriere, tirage } = consigne;
  const devant = viserLaSource(), brume = { ...BRUME, ...consigne.brume };
  partages.uCouleur.value.set(...couleur).multiplyScalar(eclat / EXPOSITION.value);
  partages.uLargeur.value = largeur;
  SOURCE.uniforms.uPortee.value = derriere;
  FAISCEAUX.uniforms.uElan.value = elan;
  TIRAGE.uniforms.uDoses.value.set(devant ? faisceaux : 0, devant ? aureole : 0, exposition, stries);
  TIRAGE.uniforms.uBrume.value.set(brume.part, brume.pres, brume.portee, brume.dosAuSoleil);
  for (const [nom, valeur] of Object.entries(tirage)) {
    const { value } = etalonnage.uniforms[TIRAGES[nom]];
    if (value.isColor) value.setRGB(...valeur);
    else etalonnage.uniforms[TIRAGES[nom]].value = valeur;
  }
}

const pellicule = new Pellicule();
rendu.composeur.insertPass(pellicule, passes.indexOf(ayant("uExposition")));
rendu.composeur.insertPass(new Halo(), 0);

/** Les doses se lisent à l'écran, quelle que soit l'ouverture de l'œil. `source` : un point du monde, en mètres ; nulle, le soleil. `derriere` : passé tant de mètres, ce qu'on voit compte pour du ciel. */
window.__pellicule = (voulue = {}) => {
  consigne = { ...CONSIGNE, ...voulue };
  scene.fog.density = densiteDeLAir * consigne.air;
};
