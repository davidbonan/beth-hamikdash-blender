// Décode les images hors du fil de la page, une à la fois : les soixante d'une troupe, ouvertes ensemble, pesaient 240 Mo à un iPhone. `images_a_part.js` lui parle.
const TELLE_QUELLE = { premultiplyAlpha: "none", colorSpaceConversion: "none" };

// Par moitiés, comme les niveaux que l'encodeur garde : toute autre taille se réduirait deux fois.
function mesureSous(plafond, { width, height }) {
  let moities = 0;
  while (Math.max(width, height) >> moities > plafond) moities++;
  return { resizeWidth: Math.max(width >> moities, 1), resizeHeight: Math.max(height >> moities, 1) };
}

async function decoder({ adresse, plafond, retourner }) {
  const reponse = await fetch(adresse);
  if (!reponse.ok) throw new Error(`${adresse} : ${reponse.status}`);
  const image = await createImageBitmap(await reponse.blob(), { ...TELLE_QUELLE, imageOrientation: retourner ? "flipY" : "none" });
  const mesure = mesureSous(plafond, image);
  if (mesure.resizeWidth === image.width) return image;
  const reduite = await createImageBitmap(image, { ...TELLE_QUELLE, ...mesure, resizeQuality: "high" });
  image.close();
  return reduite;
}

let tour = Promise.resolve();
onmessage = ({ data: { rang, ...demande } }) => {
  tour = tour.then(() => decoder(demande)).then((image) => postMessage({ rang, image }, [image]), (echec) => postMessage({ rang, echec: String(echec) }));
};
