// Le ciel que l'air fait du soleil, lu dans les tables de modele/beit_hamikdash_atmosphere.py : une par hauteur d'astre, en azimut depuis lui et en hauteur.
import * as THREE from "three";

const [reglage, octets] = await Promise.all([
  fetch("./atmosphere.json").then((reponse) => reponse.json()),
  fetch("./atmosphere.bin").then((reponse) => reponse.arrayBuffer()),
]);
const { hauteurs, azimuts, elevations, soleil, gains } = reglage;
const RVB = 3;
const TAILLE = azimuts * elevations * RVB;
// Deux bandes par hauteur : ce que l'air diffuse de partout, puis ce que la poussière renvoie autour de l'astre, avant sa phase.
const BANDES = 2;
const tables = Float32Array.from(new Uint16Array(octets), THREE.DataUtils.fromHalfFloat);
const HORIZONS = 8;
const PHASE_DE_LA_POUSSIERE = 0.8;

export const hauteurDe = (direction) => THREE.MathUtils.radToDeg(Math.asin(THREE.MathUtils.clamp(direction.y, -1, 1)));

function entreDeux(hauteur) {
  const h = THREE.MathUtils.clamp(hauteur, hauteurs[0], hauteurs.at(-1));
  const i = Math.min(hauteurs.findLastIndex((borne) => borne <= h), hauteurs.length - 2);
  return { i, t: (h - hauteurs[i]) / (hauteurs[i + 1] - hauteurs[i]) };
}
const melerLignes = (lignes, { i, t }) => lignes[i].map((v, k) => v + (lignes[i + 1][k] - v) * t);

/** Ce que l'air laisse du soleil à cette hauteur, vu par l'œil qui s'y est fait, en parts de celui de la cuisson. */
export const soleilTransmis = (hauteur) => melerLignes(soleil, entreDeux(hauteur));
/** L'ouverture et le blanc de l'œil à cette hauteur : 1 au soleil de la cuisson. */
export function gainDeLOeil(hauteur) {
  const { i, t } = entreDeux(hauteur);
  return gains[i].map((gain, c) => gain * (gains[i + 1][c] / gain) ** t);
}

function lireLaTable(hauteur) {
  const { i, t } = entreDeux(hauteur);
  const table = new Float32Array(TAILLE * BANDES);
  const a = i * TAILLE * BANDES, b = a + TAILLE * BANDES;
  for (let k = 0; k < table.length; k++) table[k] = tables[a + k] + (tables[b + k] - tables[a + k]) * t;
  return table;
}

const phase = (cosinus) => {
  const g = PHASE_DE_LA_POUSSIERE;
  return (1 - g * g) / (4 * Math.PI * (1 + g * g - 2 * g * cosinus) ** 1.5);
};

function cielEn(table, ligne, colonne, hauteur) {
  const k = (ligne * azimuts + colonne) * RVB;
  const elevation = (ligne / (elevations - 1)) ** 2 * Math.PI / 2, azimut = (colonne / (azimuts - 1)) * Math.PI, h = THREE.MathUtils.degToRad(hauteur);
  const poussiere = phase(Math.sin(elevation) * Math.sin(h) + Math.cos(elevation) * Math.cos(h) * Math.cos(azimut));
  return [0, 1, 2].map((c) => table[k + c] + table[TAILLE + k + c] * poussiere);
}

const LIGNE_DE_L_HORIZON = 3;
// Ce que les murs laissent du ciel à une cour, en radians au-dessus de l'horizon.
const FAITE_DES_MURS = 0.3;

// Ce qu'une dalle en reçoit, au cosinus : la bande du couchant, que les murs cachent, n'y compte pas.
function auDessusDesMurs(table, hauteur) {
  const somme = [0, 0, 0];
  let poids = 0;
  for (let ligne = 0; ligne < elevations; ligne++) {
    const u = ligne / (elevations - 1), elevation = u * u * Math.PI / 2;
    if (elevation < FAITE_DES_MURS) continue;
    const part = u * Math.sin(elevation) * Math.cos(elevation);
    for (let colonne = 0; colonne < azimuts; colonne += 2) {
      cielEn(table, ligne, colonne, hauteur).forEach((v, c) => { somme[c] += part * v; });
      poids += part;
    }
  }
  return somme.map((v) => v / poids);
}
const gardees = new Map();
/** Le ciel sous un soleil de cette hauteur : sa table, l'horizon de l'azimut de l'astre à l'opposé, le zénith, sa clarté moyenne et celle qu'une cour en reçoit. */
export function cielSousLeSoleil(hauteur) {
  const cle = Math.round(hauteur * 50) / 50;
  if (!gardees.has(cle)) {
    if (gardees.size > 8) gardees.delete(gardees.keys().next().value);
    const table = lireLaTable(cle);
    const horizons = Array.from({ length: HORIZONS }, (_, k) => cielEn(table, LIGNE_DE_L_HORIZON, Math.round((k / (HORIZONS - 1)) * (azimuts - 1)), cle));
    const zenith = cielEn(table, elevations - 1, 0, cle);
    const moyenne = [0, 1, 2].map((c) => 0.5 * zenith[c] + 0.5 * horizons.reduce((somme, horizon) => somme + horizon[c], 0) / HORIZONS);
    gardees.set(cle, { table, horizons, zenith, moyenne, surLaCour: auDessusDesMurs(table, cle) });
  }
  return gardees.get(cle);
}

const demis = new Uint16Array(azimuts * elevations * BANDES * 4);
const TEXTURE = new THREE.DataTexture(demis, azimuts, elevations * BANDES, THREE.RGBAFormat, THREE.HalfFloatType);
Object.assign(TEXTURE, { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false });

/** Les tables passent au GPU, à l'intensité du soleil de la visite. */
export function peindreLAtmosphere(table, intensite) {
  for (let i = 0, k = 0; i < table.length; i += RVB, k += 4) {
    for (let c = 0; c < RVB; c++) demis[k + c] = THREE.DataUtils.toHalfFloat(Math.min(table[i + c] * intensite, 6e4));
  }
  TEXTURE.needsUpdate = true;
  return TEXTURE;
}

export const LECTURE_DE_L_ATMOSPHERE = /* glsl */`
  uniform sampler2D tAtmosphere;
  uniform float uAtmosphere;
  vec3 atmosphere(vec3 d, vec3 versLeSoleil){
    const vec2 TAILLE = vec2(${azimuts}.0, ${elevations}.0);
    float azimut = acos(clamp(dot(normalize(d.xz + 1e-5), normalize(versLeSoleil.xz + 1e-5)), -1.0, 1.0)) / PI;
    float ligne = sqrt(asin(clamp(d.y, 0.0, 1.0)) / (0.5 * PI));
    vec2 p = (vec2(azimut, ligne) * (TAILLE - 1.0) + 0.5) / TAILLE;
    vec3 partout = texture2D(tAtmosphere, vec2(p.x, p.y * 0.5)).rgb;
    vec3 poussiere = texture2D(tAtmosphere, vec2(p.x, 0.5 + p.y * 0.5)).rgb;
    const float g = ${PHASE_DE_LA_POUSSIERE};
    float phase = (1.0 - g * g) / (4.0 * PI * pow(1.0 + g * g - 2.0 * g * dot(d, versLeSoleil), 1.5));
    return uAtmosphere * (partout + poussiere * phase);
  }`;

// Ce que l'air ajoute à ce qu'il éloigne : la direction du soleil, l'horizon de son azimut à l'opposé, le zénith et le sol. Un seul tableau, partagé par toutes les matières.
const RANG_DU_ZENITH = 1 + HORIZONS, RANG_DU_SOL = RANG_DU_ZENITH + 1;
export const AIR_DU_CIEL = { value: new Float32Array((RANG_DU_SOL + 1) * RVB) };
export function peindreLAir({ versLeSoleil, horizons, zenith, sol }) {
  [versLeSoleil.toArray(), ...horizons, zenith, sol].forEach((couleur, rang) => AIR_DU_CIEL.value.set(couleur, rang * RVB));
}
export const CIEL_DERRIERE = /* glsl */`
  uniform vec3 uAirDuCiel[${RANG_DU_SOL + 1}];
  vec3 cielDerriere(vec3 d){
    float azimut = acos(clamp(dot(normalize(d.xz + 1e-5), normalize(uAirDuCiel[0].xz + 1e-5)), -1.0, 1.0)) * ${((HORIZONS - 1) / Math.PI).toFixed(6)};
    int rang = int(min(azimut, ${(HORIZONS - 2).toFixed(1)}));
    vec3 horizon = mix(uAirDuCiel[1 + rang], uAirDuCiel[2 + rang], azimut - float(rang));
    return d.y > 0.0 ? mix(horizon, uAirDuCiel[${RANG_DU_ZENITH}], pow(d.y, 0.55)) : mix(horizon, uAirDuCiel[${RANG_DU_SOL}], min(-d.y * 6.0, 1.0));
  }`;
