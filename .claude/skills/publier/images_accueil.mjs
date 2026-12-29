// node images_accueil.mjs <url de la visite> <dossier> [--seulement nom,nom]
// Les images de l'accueil : l'affiche, l'image de partage, les degrés et la plongée sur les lishkot, prises dans la visite.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync } from "node:fs";
import { FORMAT_DE_PARTAGE, visiteAPhotographier } from "./prise_de_vue.mjs";

const options = process.argv.slice(2);
const i = options.indexOf("--seulement");
const seulement = i < 0 ? null : options.splice(i, 2)[1].split(",");
const [url, dossier] = options;
if (!url || !dossier) {
  console.error("usage: node images_accueil.mjs <url de la visite> <dossier> [--seulement nom,nom]   (playwright-core installé dans le dossier courant)");
  process.exit(2);
}

const AMA = 0.48, OEIL = 1.55;
const AUBE = 6.35, MATIN = 9, SOIR = 17.2;
const PLEIN_CADRE = { width: 2000, height: 1125 };

// `pieds` et `vise` en amot : est, nord, hauteur au-dessus de l'Azara.
const VUES = [
  { nom: "affiche", pieds: [124, -6, 60], vise: [-70, 6, 31], heure: AUBE },
  { nom: "affiche_portrait", pieds: [150, -5, 66], vise: [-70, 1, 26], heure: AUBE, format: { width: 720, height: 1280 }, largeurs: [720] },
  { nom: "partage", pieds: [112, -5, 56], vise: [-70, 5, 36], heure: AUBE, format: FORMAT_DE_PARTAGE },
  { nom: "har_habayit", pieds: [205, -98, 15], vise: [-60, -2, 40], heure: AUBE },
  { nom: "heil", pieds: [178, -10, -16], vise: [120, 1, 2], heure: AUBE },
  { nom: "ezrat_nashim", pieds: [129, 3, -10], vise: [-60, 0, 22], heure: AUBE },
  { nom: "azara", pieds: [-13, 20, 0], vise: [-70, -8, 22], heure: AUBE },
  { nom: "mizbeach", pieds: [-9, -42, 1], vise: [-60, -4, 16], heure: AUBE },
  { nom: "oulam", pieds: [-57, 10, 3], vise: [-84, -2, 32], heure: AUBE },
  { nom: "apercu", pieds: [-57, 10, 3], vise: [-84, -2, 32], heure: AUBE, format: FORMAT_DE_PARTAGE },
  { nom: "heikhal", pieds: [-95, 2, 6], vise: [-138, -1, 15], heure: SOIR },
  { nom: "kodesh_hakodashim", pieds: [-144, 0, 6], vise: [-156, 0, 8.6], heure: SOIR },
  // Presque à la verticale : de plus bas, le Heikhal cache les chambres d'un côté. Décalée à droite, le texte tient à gauche.
  { nom: "lishkot", pieds: [-100, -60, 360], vise: [-106, -4, 0], heure: MATIN, objectif: { zoom: 1.04, decalage: 0.115 }, format: { width: 2000, height: 1117 } },
];
const LARGEURS = [1000, 2000];

const enMetres = ([est, nord, haut], hausse = 0) => [est * AMA, haut * AMA + hausse, -nord * AMA];
const { emprises } = JSON.parse(readFileSync(new URL("../../../visite/reperes.json", import.meta.url)));

function rangerEnWebp(png, nom, largeurs) {
  for (const largeur of largeurs) execFileSync("cwebp", ["-quiet", "-q", "82", "-resize", largeur, 0, png, "-o", `${dossier}/${nom}_${largeur}.webp`]);
  rmSync(png);
}

// Où chaque chambre tombe dans le cadre, en % : ce que CHAMBRES demande dans site/accueil.py.
const reperesDesChambres = (page) => page.evaluate(async (emprises) => {
  const { Vector3 } = await import("three"), { camera } = window.__moteur;
  return Object.entries(emprises).filter(([id]) => /^(lishkat|beit)_/.test(id)).map(([id, { min, max }]) => {
    const dessus = Math.max(max[1], 0);
    const p = new Vector3((min[0] + max[0]) / 2, dessus, (min[2] + max[2]) / 2).project(camera);
    return `${id} ${((p.x + 1) * 50).toFixed(1)}, ${((1 - p.y) * 50).toFixed(1)}`;
  }).join("\n");
}, emprises);

mkdirSync(dossier, { recursive: true });
for (const { nom, pieds, vise, heure, objectif, format = PLEIN_CADRE, largeurs = LARGEURS } of VUES.filter(({ nom }) => !seulement || seulement.includes(nom))) {
  const { page, attendreLaScene, photographier, fermer } = await visiteAPhotographier(url, format);
  await page.evaluate((heure) => window.__journee.servirA(heure), heure);
  await page.evaluate((pose) => window.__poser(...pose), [...enMetres(pieds, OEIL), ...enMetres(vise)]);
  // Le zoom, et pas la focale : la visite reprend la sienne dès que sa toile change de taille.
  if (objectif) await page.evaluate(({ zoom, decalage }) => {
    const { camera } = window.__moteur;
    camera.zoom = zoom;
    camera.setViewOffset(innerWidth, innerHeight, -decalage * innerWidth, 0, innerWidth, innerHeight);
  }, objectif);
  await page.waitForTimeout(500);
  await attendreLaScene();
  if (format === FORMAT_DE_PARTAGE) await photographier(`${dossier}/${nom}.jpg`, 86);
  else {
    await photographier(`${dossier}/${nom}.png`);
    rangerEnWebp(`${dossier}/${nom}.png`, nom, largeurs);
  }
  if (nom === "lishkot") console.log(await reperesDesChambres(page));
  console.log(nom);
  await fermer();
}
