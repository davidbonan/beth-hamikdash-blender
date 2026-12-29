// Les images de la ville et des figurants, décodées par un ouvrier (`decodeur.js`) : sur le fil de la page, chacune retenait une image de la visite.
let ouvrier = null, rangs = 0;
const attendues = new Map();

function recevoir({ data: { rang, image, echec } }) {
  const { rendre, echouer } = attendues.get(rang);
  attendues.delete(rang);
  if (image) rendre(image); else echouer(new Error(echec));
}
function ouvrirLOuvrier() {
  const nouveau = new Worker(new URL("./decodeur.js", import.meta.url), { type: "module" });
  nouveau.onmessage = recevoir;
  nouveau.onerror = () => {
    for (const { echouer } of attendues.values()) echouer(new Error("decodeur.js ne démarre pas"));
    attendues.clear();
    ouvrier = null;
  };
  return nouveau;
}

/** L'ImageBitmap d'`adresse`, réduite par moitiés sous `plafond` ; `retourner` : le bas en premier, comme WebGL le lit. */
export const decoderAPart = (adresse, { plafond = Infinity, retourner = false } = {}) => new Promise((rendre, echouer) => {
  ouvrier ??= ouvrirLOuvrier();
  attendues.set(++rangs, { rendre, echouer });
  ouvrier.postMessage({ rang: rangs, adresse: new URL(adresse, document.baseURI).href, plafond, retourner });
});

/** À donner à `GLTFLoader.register` : les images du fichier passent par l'ouvrier. */
export const imagesAPart = (plafond) => (lecteur) => {
  lecteur.textureLoader = {
    isImageBitmapLoader: true,
    load: (adresse, rendre, _suivre, echouer) => { decoderAPart(adresse, { plafond }).then(rendre, echouer); },
  };
  return { name: "images_a_part" };
};
