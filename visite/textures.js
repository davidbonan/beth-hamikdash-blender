// Ce qu'une texture pèse sur la carte graphique : encodée là où la mémoire manque, sinon seulement ramenée à la mesure du profil.
import { NoColorSpace, SRGBColorSpace, Texture } from "three";
import { compresser, teinteEncodee } from "./compression.js";
import { decoderAPart } from "./images_a_part.js";
import { PROFIL, plafonner } from "./qualite.js";

const sorteDe = ({ colorSpace }) => (colorSpace === SRGBColorSpace ? "couleur" : "donnees");

export async function reduire(texture, { cote = Infinity, sorte = sorteDe(texture) } = {}) {
  if (PROFIL.textures.compressees && await compresser(texture, { cote, sorte })) return;
  await plafonner(texture, cote);
}

/** Sous quel côté décoder d'avance une image qui sera réduite à `cote` : l'encodeur garde des moitiés, `plafonner` prend la mesure exacte. */
export const plafondDuDecodage = (cote) => (PROFIL.textures.compressees ? cote : Infinity);

/** La texture d'`adresse`, réduite à `cote`, sans retenir la page. */
export async function texturer(adresse, { cote = Infinity, colorSpace = NoColorSpace, sorte }) {
  const image = await decoderAPart(adresse, { plafond: plafondDuDecodage(cote), retourner: true });
  const texture = Object.assign(new Texture(image), { flipY: false, colorSpace, needsUpdate: true });
  await reduire(texture, { cote, sorte });
  return texture;
}

let pixel = null;
/** Rouge, vert, bleu sur 255, en sRGB. */
export function teinteMoyenne(texture) {
  if (texture.isCompressedTexture) return teinteEncodee(texture);
  pixel ??= Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true });
  pixel.drawImage(texture.image, 0, 0, 1, 1);
  return [...pixel.getImageData(0, 0, 1, 1).data].slice(0, 3);
}
