// Un vantail a deux lumières cuites, ouvert contre son mur et fermé sur sa baie : il passe de l'une à l'autre en tournant. Cartes de beit_hamikdash_portes_fermees.py.
import * as THREE from "three";
import { json } from "./encyclopedie.js";
import { cartesLumiere } from "./occlusion.js";

const DECLARATION = "#include <lightmap_pars_fragment>";
const LECTURE = "#include <lights_fragment_maps>";
const UNE_CARTE = "texture2D( lightMap, vLightMapUv )";
if (!THREE.ShaderChunk.lights_fragment_maps.includes(UNE_CARTE)) throw new Error("three a changé lights_fragment_maps : portes fermées mal éclairées");

// La première case est celle du décor, porte ouverte.
const DEUX_CARTES = /* glsl */`
uniform vec4 uCases;
uniform float uFerme;
vec4 lumiereDuVantail() {
  vec4 ouvert = texture2D(lightMap, vLightMapUv / uCases.xy);
  return mix(ouvert, texture2D(lightMap, (vLightMapUv + uCases.zw) / uCases.xy), uFerme);
}`;

function lireLesDeuxCartes(nuanceur) {
  const { fragmentShader } = nuanceur;
  if (!fragmentShader.includes(DECLARATION) || !fragmentShader.includes(LECTURE)) throw new Error("la matière des portes ne lit plus sa carte de lumière");
  nuanceur.fragmentShader = fragmentShader.replace(DECLARATION, DECLARATION + DEUX_CARTES)
    .replace(LECTURE, THREE.ShaderChunk.lights_fragment_maps.replace(UNE_CARTE, "lumiereDuVantail()"));
}

const tourDe = ({ w }) => 2 * Math.acos(Math.min(Math.abs(w), 1));

async function lireLesCartes() {
  const fiche = await json("./lumiere_des_portes.json");
  const cartes = await cartesLumiere(fiche);

  function eclairerLeMorceau(morceau, vantail, { concept, place, tour }) {
    const { cases: [colonnes, rangees] } = fiche[concept], { texture, echelle } = cartes.get(concept);
    const vraie = morceau.material, rapport = echelle / fiche[concept].echelle_du_decor, ferme = { value: 0 };
    const cases = { value: new THREE.Vector4(colonnes, rangees, place % colonnes, Math.floor(place / colonnes)) };
    const propre = (value) => ({ value, configurable: true });
    morceau.material = Object.create(vraie, {
      id: propre(new THREE.Material().id),
      uuid: propre(THREE.MathUtils.generateUUID()),
      lightMap: propre(texture),
      lightMapIntensity: { get: () => vraie.lightMapIntensity * rapport },
      onBeforeCompile: propre((nuanceur, renderer) => {
        vraie.onBeforeCompile(nuanceur, renderer);
        Object.assign(nuanceur.uniforms, { uCases: cases, uFerme: ferme });
        lireLesDeuxCartes(nuanceur);
      }),
      customProgramCacheKey: propre(() => `${vraie.customProgramCacheKey()}-vantail`),
    });
    morceau.onBeforeRender = () => { ferme.value = Math.min(tourDe(vantail.parent.quaternion) / tour, 1); };
  }

  return (nom, vantail, tour) => {
    const concept = Object.keys(fiche).find((un) => nom in fiche[un].places);
    if (!concept) return;
    for (const morceau of vantail.children) eclairerLeMorceau(morceau, vantail, { concept, tour, place: fiche[concept].places[nom] });
  };
}

let lues = null;
/** Rend `eclairer(nom, vantail, tour)` : `vantail` tourne sous l'objet que son clip anime, et `tour` l'amène sur sa baie. */
export const lumiereDesPortes = () => (lues ??= lireLesCartes().catch((echec) => { lues = null; throw echec; }));
