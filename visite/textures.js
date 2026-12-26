// Ce qu'une texture pèse sur la carte graphique : encodée là où la mémoire manque, sinon seulement ramenée à la mesure du profil.
import { SRGBColorSpace } from "three";
import { compresser, teinteEncodee } from "./compression.js";
import { PROFIL, plafonner } from "./qualite.js";

const sorteDe = ({ colorSpace }) => (colorSpace === SRGBColorSpace ? "couleur" : "donnees");

export async function reduire(texture, { cote = Infinity, sorte = sorteDe(texture) } = {}) {
  if (PROFIL.textures.compressees && await compresser(texture, { cote, sorte })) return;
  await plafonner(texture, cote);
}

let pixel = null;
/** Rouge, vert, bleu sur 255, en sRGB. */
export function teinteMoyenne(texture) {
  if (texture.isCompressedTexture) return teinteEncodee(texture);
  pixel ??= Object.assign(document.createElement("canvas"), { width: 1, height: 1 }).getContext("2d", { willReadFrequently: true });
  pixel.drawImage(texture.image, 0, 0, 1, 1);
  return [...pixel.getImageData(0, 0, 1, 1).data].slice(0, 3);
}
