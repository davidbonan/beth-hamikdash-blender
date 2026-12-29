// L'ombre qu'un figurant pose autour de lui là où le soleil n'en trace pas : à l'ombre d'un mur, il flottait sur le dallage.
// Ses pieds et son corps y sont des capsules, relues sur ses os à chaque image. Chacun trace une boîte dans la cible de l'occlusion :
// ni carte ni passe de plus, et rien que les pixels qu'il peut ombrer, sol, marche ou mur.
import * as THREE from "three";
import { POSITION_LUE, PROFONDEUR_DE_LA_SCENE } from "./profondeur_de_la_scene.js";

const PLACES = 96;
// Au-delà, une ombre de contact ne tient plus que dans quelques pixels de la demi-définition.
const PORTEE = 32;
// En mètres.
const ETENDUE = 0.9, RAYON_DU_PIED = 0.05, HAUTEUR_DE_L_AXE = 0.035, RAYON_DU_CORPS = 0.15;
// La robe descend jusque-là entre les pieds et le bassin.
const HAUTEUR_DE_L_OURLET = 0.3;
// Ce que l'ombre gagne du côté opposé à la clarté du lieu.
const PENCHANT = 1.1;
const LUMA = new THREE.Vector3(0.2126, 0.7152, 0.0722);

const OS = { talonG: /^foot_l(_\d+)?$/, avantG: /^ball_l(_\d+)?$/, talonD: /^foot_r(_\d+)?$/, avantD: /^ball_r(_\d+)?$/,
  bassin: /^(pelvis|buste)(_\d+)?$/, poitrine: /^(spine_03|tete)(_\d+)?$/ };

const appuis = new Map();

// D'où vient la clarté du lieu, à plat : la part que les faces +x et +z de la sonde reçoivent de plus que leurs opposées.
function clarteDuLieu(faces) {
  if (!faces) return [0, 0];
  const recu = faces.map((face) => new THREE.Vector3(...face).dot(LUMA));
  return [[0, 1], [4, 5]].map(([a, b]) => (recu[a] - recu[b]) / Math.max(recu[a] + recu[b], 1e-4));
}

const enBrut = (attribut) => (attribut.isInterleavedBufferAttribute
  ? { array: attribut.data.array, pas: attribut.data.stride, depart: attribut.offset } : { array: attribut.array, pas: attribut.itemSize, depart: 0 });
// Le rang de l'os qui porte le plus chaque sommet, relevé une fois par maille : les corps d'une troupe la partagent.
const porteursParMaille = new WeakMap();
function porteursDe(geometry) {
  if (porteursParMaille.has(geometry)) return porteursParMaille.get(geometry);
  const os = enBrut(geometry.attributes.skinIndex), poids = enBrut(geometry.attributes.skinWeight);
  const porteurs = Uint16Array.from({ length: geometry.attributes.position.count }, (_, i) => {
    const p = i * poids.pas + poids.depart;
    let fort = 0;
    for (let k = 1; k < 4; k++) if (poids.array[p + k] > poids.array[p + fort]) fort = k;
    return os.array[i * os.pas + os.depart + fort];
  });
  porteursParMaille.set(geometry, porteurs);
  return porteurs;
}

// Les points de la maille que portent surtout ces os, dans la pose du moment.
function chairDe(figurant, os) {
  const points = [];
  figurant.traverse((o) => {
    if (!o.isSkinnedMesh) return;
    const [talon, avant] = os.map((un) => o.skeleton.bones.indexOf(un));
    porteursDe(o.geometry).forEach((porteur, i) => {
      if (porteur === talon || porteur === avant) points.push(o.getVertexPosition(i, new THREE.Vector3()).applyMatrix4(o.matrixWorld));
    });
  });
  return points;
}

// L'os ne court pas au milieu du pied : les deux bouts de la capsule se relèvent sur la chair, puis suivent leur os.
function boutsDuPied(figurant, talon, avant) {
  const bouts = [talon, avant].map((os) => ({ os, ecart: new THREE.Vector3() }));
  const chair = chairDe(figurant, [talon, avant]);
  if (!chair.length) return bouts;
  const [origine, axe] = [talon, avant].map((os) => new THREE.Vector3().setFromMatrixPosition(os.matrixWorld));
  axe.sub(origine).normalize();
  const rangs = chair.map((point) => ({ point, long: point.clone().sub(origine).dot(axe) }));
  const [debut, fin] = [Math.min, Math.max].map((extreme) => extreme(...rangs.map(({ long }) => long)));
  [debut + RAYON_DU_PIED, fin - RAYON_DU_PIED].forEach((long, k) => {
    const pres = rangs.filter((r) => Math.abs(r.long - long) < RAYON_DU_PIED).map((r) => r.point);
    const boite = new THREE.Box3().setFromPoints(pres);
    boite.getCenter(bouts[k].ecart).setY(boite.min.y + HAUTEUR_DE_L_AXE).applyMatrix4(bouts[k].os.matrixWorld.clone().invert());
  });
  return bouts;
}

export function appuyerAuSol(figurant, faces) {
  const os = {};
  figurant.traverse((o) => { if (o.isBone) for (const [nom, motif] of Object.entries(OS)) if (motif.test(o.name)) os[nom] ??= o; });
  if (Object.keys(os).length < Object.keys(OS).length) return;
  figurant.updateWorldMatrix(true, true);
  const [[talonG, avantG], [talonD, avantD]] = [[os.talonG, os.avantG], [os.talonD, os.avantD]].map((pied) => boutsDuPied(figurant, ...pied));
  appuis.set(figurant, { os, pieds: { talonG, avantG, talonD, avantD }, clarte: clarteDuLieu(faces) });
}

export const quitterLeSol = (figurant) => appuis.delete(figurant);

const estVu = (o) => o.visible && (!o.parent || estVu(o.parent));

const SOMMET = /* glsl */`
  in vec4 talonG, avantG, talonD, avantD, bas, haut;
  flat out vec4 vTalonG, vAvantG, vTalonD, vAvantD, vBas, vHaut;
  void main(){
    vTalonG = talonG; vAvantG = avantG; vTalonD = talonD; vAvantD = avantD; vBas = bas; vHaut = haut;
    vec3 coinBas = min(min(min(talonG.xyz, avantG.xyz), min(talonD.xyz, avantD.xyz)), min(bas.xyz, haut.xyz)) - ${ETENDUE};
    vec3 coinHaut = max(max(max(talonG.xyz, avantG.xyz), max(talonD.xyz, avantD.xyz)), max(bas.xyz, haut.xyz)) + ${ETENDUE};
    gl_Position = projectionMatrix * viewMatrix * vec4(mix(coinBas, coinHaut, position + 0.5), 1.0);
  }`;

const FRAGMENT = /* glsl */`
  ${POSITION_LUE}
  uniform vec2 uPas;
  uniform mat4 uMonde;
  flat in vec4 vTalonG, vAvantG, vTalonD, vAvantD, vBas, vHaut;
  out vec4 part;

  vec3 versLAxe(vec3 P, vec3 a, vec3 b){
    vec3 ab = b - a;
    return a + ab * clamp(dot(P - a, ab) / max(dot(ab, ab), 1e-6), 0.0, 1.0) - P;
  }

  // La part du ciel qu'une sphère bouche à une face, posée au point le plus proche de l'axe de la capsule.
  float bouche(vec3 v, vec3 N, float rayon){
    float d = max(length(v), 1e-4);
    vec3 dir = v / d;
    float vue = rayon / max(d, rayon);
    float penche = max(0.0, 1.0 + ${PENCHANT} * dot(dir.xz, vec2(vBas.w, vHaut.w)));
    return clamp(max(dot(N, dir), 0.0) * vue * vue * penche, 0.0, 0.9) * (1.0 - smoothstep(${(ETENDUE * 0.6).toFixed(2)}, ${ETENDUE}, d));
  }

  void main(){
    vec2 texel = 1.0 / vec2(textureSize(tProfondeur, 0));
    vec2 uv = (floor(gl_FragCoord.xy * uPas / texel) + 0.5) * texel;
    float z = distanceLue(uv);
    if (z <= 0.0) discard;
    vec3 vue = positionVue(uv, z);
    vec3 P = (uMonde * vec4(vue, 1.0)).xyz, N = mat3(uMonde) * normaleVue(uv, vue, texel);
    // Le dessus du pied est à lui : seul ce qui est au ras de sa semelle en reçoit l'ombre.
    float semelle = min(min(vTalonG.y, vAvantG.y), min(vTalonD.y, vAvantD.y)) - ${HAUTEUR_DE_L_AXE};
    float auSol = 1.0 - smoothstep(semelle + 0.008, semelle + 0.03, P.y);
    vec3 versG = versLAxe(P, vTalonG.xyz, vAvantG.xyz), versD = versLAxe(P, vTalonD.xyz, vAvantD.xyz);
    float pieds = (1.0 - bouche(versG, N, ${RAYON_DU_PIED})) * (1.0 - bouche(versD, N, ${RAYON_DU_PIED}));
    float horsDuPied = max(auSol, smoothstep(0.10, 0.16, min(length(versG.xz), length(versD.xz))));
    vec3 v = versLAxe(P, vBas.xyz, vHaut.xyz);
    // Sa manche et ce qu'il tient sont à lui : le corps n'ombre que ce qui est sous l'ourlet, ou plus loin qu'eux.
    float ailleurs = max(smoothstep(vBas.y, vBas.y - 0.1, P.y), smoothstep(${(RAYON_DU_CORPS + 0.15).toFixed(2)}, ${(RAYON_DU_CORPS + 0.3).toFixed(2)}, length(v)));
    part = vec4(1.0 - bouche(v, N, ${RAYON_DU_CORPS}) * ailleurs * horsDuPied, mix(1.0, pieds, auSol), 1.0, 1.0);
  }`;

export function ombreDeContact() {
  const boite = new THREE.BoxGeometry(1, 1, 1);
  const geometrie = new THREE.InstancedBufferGeometry();
  geometrie.setIndex(boite.index);
  geometrie.setAttribute("position", boite.getAttribute("position"));
  const places = Object.fromEntries(["talonG", "avantG", "talonD", "avantD", "bas", "haut"].map((nom) => {
    const attribut = new THREE.InstancedBufferAttribute(new Float32Array(PLACES * 4), 4).setUsage(THREE.DynamicDrawUsage);
    geometrie.setAttribute(nom, attribut);
    return [nom, attribut];
  }));
  const uniforms = { ...PROFONDEUR_DE_LA_SCENE, uTanFov: { value: 0 }, uAspect: { value: 1 },
    uPas: { value: new THREE.Vector2() }, uMonde: { value: new THREE.Matrix4() } };
  // Faces arrière : l'œil peut entrer dans la boîte. La cible multiplie, chaque figurant ajoute son ombre à celle des autres.
  const material = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms, vertexShader: SOMMET, fragmentShader: FRAGMENT,
    side: THREE.BackSide, depthTest: false, depthWrite: false, transparent: true,
    blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor });
  const boites = new THREE.Mesh(geometrie, material);
  boites.frustumCulled = false;
  const scene = new THREE.Scene().add(boites);
  scene.matrixWorldAutoUpdate = false;
  const lieu = Object.fromEntries([...Object.keys(OS), "oeil", "bas"].map((nom) => [nom, new THREE.Vector3()]));

  function suivre(camera) {
    let rang = 0;
    camera.getWorldPosition(lieu.oeil);
    for (const [figurant, { os, pieds, clarte }] of appuis) {
      if (rang === PLACES) break;
      lieu.bassin.setFromMatrixPosition(os.bassin.matrixWorld);
      if (lieu.bassin.distanceTo(lieu.oeil) > PORTEE || !estVu(figurant)) continue;
      lieu.poitrine.setFromMatrixPosition(os.poitrine.matrixWorld);
      for (const [nom, bout] of Object.entries(pieds)) lieu[nom].copy(bout.ecart).applyMatrix4(bout.os.matrixWorld);
      lieu.bas.copy(lieu.talonG).add(lieu.talonD).multiplyScalar(0.5).lerp(lieu.bassin, HAUTEUR_DE_L_OURLET);
      for (const nom of ["talonG", "avantG", "talonD", "avantD"]) places[nom].setXYZW(rang, ...lieu[nom], 0);
      places.bas.setXYZW(rang, ...lieu.bas, clarte[0]);
      places.haut.setXYZW(rang, ...lieu.poitrine, clarte[1]);
      rang++;
    }
    for (const attribut of Object.values(places)) attribut.needsUpdate = rang > 0;
    return rang;
  }

  function tracer(renderer, cible, camera) {
    geometrie.instanceCount = suivre(camera);
    if (!geometrie.instanceCount) return;
    uniforms.uPas.value.set(1 / cible.width, 1 / cible.height);
    uniforms.uMonde.value.copy(camera.matrixWorld);
    const { autoClear } = renderer;
    renderer.autoClear = false;
    renderer.setRenderTarget(cible);
    renderer.render(scene, camera);
    renderer.autoClear = autoClear;
  }

  return { uniforms, material, tracer };
}
