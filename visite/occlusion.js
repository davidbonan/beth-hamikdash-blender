// Cartes de beit_hamikdash_occlusion.py : l'occlusion en aoMap n'assombrit que la lumière sans direction ; la lumière cuite la remplace.
import * as THREE from "three";
import { niveauxNoirs, ouvrirCompresseur, textureCompressee } from "./compression.js";
import { PROFIL, plafonner } from "./qualite.js";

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

async function encoder(compresseur, carte) {
  const image = await chargeur.loadAsync(carte);
  const enCours = compresseur.encoder(image, PROFIL.textures.lumiere.cote);
  image.close();
  return enCours;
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

async function avecUnCompresseur(travail) {
  const compresseur = PROFIL.textures.lumiere.cote ? ouvrirCompresseur() : null;
  try { return await travail(compresseur); } finally { compresseur?.fermer(); }
}

// Une image relâchée ne se renvoie pas : un contexte rendu par le navigateur recevait des cartes noires.
export function rechargerCartes() {
  return avecUnCompresseur((compresseur) => Promise.all(relances.map((relancer) => relancer(compresseur))));
}

// aoMap ne lit que le rouge : un seul canal, et l'image relâchée une fois envoyée au GPU.
export async function cartesOcclusion(cartes) {
  return new Map(await Promise.all(Object.entries(cartes).map(async ([concept, carte]) =>
    [concept, await textureBrute(carte, THREE.RedFormat, THREE.NoColorSpace, PROFIL.textures.decor)])));
}

// L'irradiance, divisée par son échelle et encodée en sRGB pour tenir les ombres sur huit bits.
export function cartesLumiere(cartes) {
  return avecUnCompresseur(async (compresseur) => new Map(await Promise.all(Object.entries(cartes).map(async ([concept, carte]) => {
    const [energie, direction] = await Promise.all([
      textureDeLumiere(compresseur, carte),
      carte.direction && PROFIL.textures.fines
        ? textureBrute({ carte: carte.direction, canal: carte.canal }, THREE.RGBAFormat, THREE.NoColorSpace, PROFIL.textures.decor)
        : null,
    ]);
    return [concept, { texture: energie, echelle: carte.echelle, canal: carte.canal, direction }];
  }))));
}
