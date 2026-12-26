// L'ombre de toute la ville, tracée d'un coup quand l'astre a tourné : la fenêtre du soleil ne tient que quarante mètres autour du visiteur, la carte lointaine que le Har HaBayit.
import * as THREE from "three";
import { CALQUE_LOINTAIN } from "./ombres.js";

const CALQUE_DE_LA_VILLE = 5;
const DEMI_ETENDUE = 1150, RECUL = 1500, COURSE = 3000;       // m
const ECART_D_ASTRE = Math.cos(THREE.MathUtils.degToRad(0.4));
const SURFACE = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 2 });

export const OMBRE_DE_LA_VILLE = {
  uOmbreDeLaVille: { value: null },
  uVersLOmbre: { value: new THREE.Matrix4() },
  uTexelDOmbre: { value: new THREE.Vector2() },     // en parts de la carte, en mètres
};

export const LECTURE_DE_L_OMBRE = /* glsl */`
uniform highp sampler2D uOmbreDeLaVille;
uniform mat4 uVersLOmbre;
uniform vec2 uTexelDOmbre;
float soleilSurLaVille(vec3 point, vec3 normale){
  vec3 p = (uVersLOmbre * vec4(point + normale * uTexelDOmbre.y * 1.6, 1.0)).xyz;
  vec2 bord = abs(p.xy - 0.5) * 2.0;
  float sortie = smoothstep(0.92, 1.0, max(bord.x, bord.y));
  if (sortie >= 1.0 || p.z >= 0.999) return 1.0;
  // Comparée ici et non par l'échantillonneur, qui rendait zéro partout dans Safari d'iPhone.
  vec2 grille = p.xy / uTexelDOmbre.x, reste = fract(grille);
  ivec2 coin = ivec2(grille);
  vec3 poidsX = vec3(1.0 - reste.x, 1.0, reste.x), poidsY = vec3(1.0 - reste.y, 1.0, reste.y);
  float somme = 0.0;
  for (int j = 0; j < 3; j++) for (int i = 0; i < 3; i++)
    somme += poidsX[i] * poidsY[j] * step(p.z, texelFetch(uOmbreDeLaVille, coin + ivec2(i - 1, j - 1), 0).r);
  return mix(somme / 4.0, 1.0, sortie);
}
`;

export const porterSurLaVille = (maillage) => maillage.layers.enable(CALQUE_DE_LA_VILLE);

/** Rend `suivre(versLAstre)`, qui retrace la carte quand l'astre a tourné. */
export function ombreDeLaVille(renderer, scene, { cote, centre }) {
  const profondeur = new THREE.DepthTexture(cote, cote, THREE.UnsignedShortType);
  const cible = new THREE.WebGLRenderTarget(cote, cote, { depthTexture: profondeur, format: THREE.RedFormat });
  const oeil = new THREE.OrthographicCamera(-DEMI_ETENDUE, DEMI_ETENDUE, DEMI_ETENDUE, -DEMI_ETENDUE, 1, COURSE);
  oeil.layers.set(CALQUE_DE_LA_VILLE);
  oeil.layers.enable(CALQUE_LOINTAIN);
  const decor = Object.assign(new THREE.Scene(), { overrideMaterial: SURFACE });
  const tracee = new THREE.Vector3();
  OMBRE_DE_LA_VILLE.uOmbreDeLaVille.value = profondeur;

  function tracer(versLAstre) {
    oeil.position.copy(centre).addScaledVector(versLAstre, RECUL);
    oeil.lookAt(centre);
    oeil.updateMatrixWorld();
    decor.children = scene.children;
    const precedente = renderer.getRenderTarget(), ombresSuivies = renderer.shadowMap.autoUpdate;
    renderer.shadowMap.autoUpdate = false;
    try {
      renderer.setRenderTarget(cible);
      renderer.clear();
      renderer.render(decor, oeil);
    } finally {
      renderer.setRenderTarget(precedente);
      renderer.shadowMap.autoUpdate = ombresSuivies;
    }
    OMBRE_DE_LA_VILLE.uVersLOmbre.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1)
      .multiply(oeil.projectionMatrix).multiply(oeil.matrixWorldInverse);
    OMBRE_DE_LA_VILLE.uTexelDOmbre.value.set(1 / cote, 2 * DEMI_ETENDUE / cote);
  }

  return function suivre(versLAstre) {
    if (tracee.dot(versLAstre) > ECART_D_ASTRE) return;
    tracee.copy(versLAstre);
    tracer(versLAstre);
  };
}
