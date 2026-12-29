// Cartes de beit_hamikdash_occlusion.py : l'occlusion en aoMap n'assombrit que la lumière sans direction ; la lumière cuite la remplace.
import * as THREE from "three";
import { avecLeCompresseur, niveauxNoirs, textureCompressee } from "./compression.js";
import { PROFIL, plafonner } from "./qualite.js";
import { reduire } from "./textures.js";

const LUE = "vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;";
const sansRacine = THREE.ShaderChunk.lights_fragment_maps;
THREE.ShaderChunk.lights_fragment_maps = sansRacine.replace(LUE, `
#ifdef CARTE_EN_RACINE
  lightMapTexel.rgb *= lightMapTexel.rgb;
#endif
${LUE}`);
if (THREE.ShaderChunk.lights_fragment_maps === sansRacine) throw new Error("three a changé lights_fragment_maps : cartes en racine mal lues");

const chargeur = new THREE.ImageBitmapLoader()
  .setOptions({ imageOrientation: "none", premultiplyAlpha: "none", colorSpaceConversion: "none" });

// Ce qui refait chaque carte relâchée une fois envoyée au GPU.
const relances = [];

async function charger(texture, carte, cote) {
  texture.image = await chargeur.loadAsync(carte);
  await plafonner(texture, cote);
  texture.needsUpdate = true;
}

async function textureBrute({ carte, canal }, format, colorSpace, cote) {
  const texture = new THREE.Texture();
  texture.format = format;
  texture.flipY = false;
  texture.channel = canal;
  texture.colorSpace = colorSpace;
  await charger(texture, carte, cote);
  texture.onUpdate = () => texture.image.close();
  relances.push(() => charger(texture, carte, cote));
  return texture;
}

// Encodée, elle garde ses blocs en mémoire et n'a pas à se relancer.
async function textureDeDirection(carte, canal) {
  if (!PROFIL.textures.compressees) return textureBrute({ carte, canal }, THREE.RGBAFormat, THREE.NoColorSpace, PROFIL.textures.decor);
  const texture = new THREE.Texture(await chargeur.loadAsync(carte));
  Object.assign(texture, { flipY: false, channel: canal, needsUpdate: true });
  await reduire(texture, { cote: PROFIL.textures.decor });
  return texture;
}

async function encoder(compresseur, carte) {
  const image = await chargeur.loadAsync(carte);
  const niveaux = await compresseur.encoder(image, { cote: PROFIL.textures.lumiere.cote });
  image.close();
  return niveaux;
}

async function textureDeLumiere(compresseur, { carte, canal }) {
  const niveaux = compresseur && await encoder(compresseur, carte);
  if (!niveaux) return textureBrute({ carte, canal }, THREE.RGBAFormat, THREE.SRGBColorSpace, PROFIL.textures.lumiere.brute);
  const texture = textureCompressee(niveaux);
  texture.channel = canal;
  texture.onUpdate = () => { texture.mipmaps = niveauxNoirs(); };
  relances.push(async (compresseurRouvert) => {
    const refaits = await encoder(compresseurRouvert, carte);
    // Une image tracée entre-temps a pu réserver le bloc noir, trop petit pour la carte.
    texture.dispose();
    texture.mipmaps = refaits;
    texture.needsUpdate = true;
  });
  return texture;
}

const avecUnCompresseur = (travail) => (PROFIL.textures.lumiere.cote ? avecLeCompresseur(travail) : travail(null));

// Une image relâchée ne se renvoie pas : un contexte rendu par le navigateur recevait des cartes noires.
export function rechargerCartes() {
  return avecUnCompresseur((compresseur) => Promise.all(relances.map((relancer) => relancer(compresseur))));
}

// aoMap ne lit que le rouge : un seul canal, et l'image relâchée une fois envoyée au GPU.
export async function cartesOcclusion(cartes) {
  return new Map(await Promise.all(Object.entries(cartes).map(async ([concept, carte]) =>
    [concept, await textureBrute(carte, THREE.RedFormat, THREE.NoColorSpace, PROFIL.textures.decor)])));
}

// L'irradiance, divisée par son échelle puis, pour tenir les ombres sur huit bits, mise en racine et encodée en sRGB ; les cartes d'avant n'ont pas de racine.
export function cartesLumiere(cartes) {
  return avecUnCompresseur(async (compresseur) => new Map(await Promise.all(Object.entries(cartes).map(async ([concept, carte]) => {
    const [energie, direction] = await Promise.all([
      textureDeLumiere(compresseur, carte),
      carte.direction && PROFIL.textures.fines ? textureDeDirection(carte.direction, carte.canal) : null,
    ]);
    return [concept, { texture: energie, echelle: carte.echelle, racine: carte.racine, canal: carte.canal, direction }];
  }))));
}
