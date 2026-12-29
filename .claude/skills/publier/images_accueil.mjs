// node images_accueil.mjs <url de la visite> <dossier> [--seulement nom,nom]
// Les images de l'accueil : l'affiche, l'image de partage, les degrés et la plongée sur les lishkot, prises dans la visite.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync } from "node:fs";
import { FORMAT_DE_PARTAGE, visiteAPhotographier } from "./prise_de_vue.mjs";
import { COUCHANT, LEVANT, NUIT, PAPIER_DORE, PLEIN_JOUR, SALLE_D_OR } from "./tirages.mjs";

const options = process.argv.slice(2);
const i = options.indexOf("--seulement");
const seulement = i < 0 ? null : options.splice(i, 2)[1].split(",");
const [url, dossier] = options;
if (!url || !dossier) {
  console.error("usage: node images_accueil.mjs <url de la visite> <dossier> [--seulement nom,nom]   (playwright-core installé dans le dossier courant)");
  process.exit(2);
}

const AMA = 0.48, OEIL = 1.55;
const PLEIN_CADRE = { width: 2000, height: 1125 };
// Tracée plus grande que rendue : moulures et colonnades n'y scintillent plus.
const SURCROIT = 1.5;
const FEU_VIF = { feu: 2 };
const enMetres = ([est, nord, haut], hausse = 0) => [est * AMA, haut * AMA + hausse, -nord * AMA];

const DU_LEVANT = { pieds: [170, -28, 60], vise: [-76, -8, 50], heure: 17.35, focale: 26, tirage: COUCHANT, lampes: FEU_VIF };
// Par la porte ouverte, tout ce qui est au-delà du mur éclaire.
const PAR_LA_PORTE = { ...COUCHANT, exposition: 0.72, source: enMetres([135, 0, 3]), derriere: 40, faisceaux: 0.5, stries: 0.3, largeur: 0.09 };

// De si haut, brume et faisceaux n'ont rien à dorer et voileraient les chambres.
const VU_DU_CIEL = { ...PLEIN_JOUR, exposition: 1, faisceaux: 0, aureole: 0, brume: {}, tirage: { ...PLEIN_JOUR.tirage, chaud: [1.05, 1, 0.94] } };

// `pieds` et `vise` en amot : est, nord, hauteur au-dessus de l'Azara ; `service` ou `parcours` : qui l'on y voit ; `heure` : la lumière, qui peut n'être pas celle du service.
const VUES = [
  { nom: "affiche", ...DU_LEVANT },
  { nom: "affiche_portrait", ...DU_LEVANT, vise: [-76, -10, 58], focale: 40, format: { width: 720, height: 1280 }, largeurs: [720] },
  { nom: "partage", ...DU_LEVANT, format: FORMAT_DE_PARTAGE },
  { nom: "har_habayit", pieds: [330, -190, 64], vise: [-40, -128, 22], heure: 17.55, tirage: { ...COUCHANT, exposition: 0.62 }, lampes: FEU_VIF },
  { nom: "heil", parcours: ["bikkourim", 0], pieds: [196, -4, -18], vise: [135, 0, -1], heure: 17.5, focale: 28, tirage: PAR_LA_PORTE },
  { nom: "ezrat_nashim", parcours: ["simhat_beit_hashoeva", 4], pieds: [93, 18.5, -11.6], vise: [40, 6, 6], heure: "nuit", focale: 22, tirage: NUIT },
  { nom: "azara", service: { id: "siddour_hamaarakha", part: 0.6 }, pieds: [-16, 20, 14], vise: [-66, -10, 20], heure: 5.32, tirage: NUIT },
  { nom: "mizbeach", service: { id: "haktarat_evarim", part: 0.4 }, pieds: [-70, -4, 12], vise: [-20, -6, 16], heure: 6.35, focale: 20, tirage: { ...LEVANT, exposition: 0.68 }, lampes: { feu: 0.5 } },
  { nom: "oulam", service: { id: "birkat_cohanim", part: 0.45 }, pieds: [-56.5, 3, 0.5], vise: [-78, -1, 15], heure: 6.55, tirage: { ...LEVANT, exposition: 0.85 } },
  { nom: "heikhal", service: { id: "hishtachavaya", part: 0.4 }, pieds: [-128, 1.5, 7], vise: [-90, 0, 12], heure: 6.3, tirage: { ...SALLE_D_OR, couleur: [1, 0.72, 0.46], tirage: { ...PAPIER_DORE, saturation: 0.88 } } },
  // Presque à la verticale : de plus bas, le Heikhal cache les chambres d'un côté. Décalée à droite, le texte tient à gauche.
  { nom: "lishkot", pieds: [-100, -60, 360], vise: [-106, -4, 0], heure: 9.5, objectif: { zoom: 1.04, decalage: 0.115 }, format: { width: 2000, height: 1117 }, tirage: VU_DU_CIEL },
  // Le fond d'écran de l'ouverture : la scène y succède, sans tirage.
  { nom: "apercu", pieds: [-57, 10, 3], vise: [-84, -2, 32], heure: 6.35, format: FORMAT_DE_PARTAGE },
];
const LARGEURS = [1000, 2000];

const { emprises } = JSON.parse(readFileSync(new URL("../../../visite/reperes.json", import.meta.url)));

function rangerEnWebp(png, nom, largeurs) {
  for (const largeur of largeurs) execFileSync("cwebp", ["-quiet", "-q", "84", "-sharp_yuv", "-resize", largeur, 0, png, "-o", `${dossier}/${nom}_${largeur}.webp`]);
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

async function mettreEnScene({ page, attendreLaScene, servir, quelquUnEstLa }, { service, parcours, heure }) {
  await page.evaluate(() => { if (window.__parcours.ouvert()) window.__parcours.fermer(); });
  if (service) await servir(service);
  if (parcours) await page.evaluate((station) => window.__parcours.ouvrir(...station), parcours);
  if (service || parcours) {
    await page.waitForTimeout(500);
    await attendreLaScene();
    await quelquUnEstLa();
    // Leur heure reste la leur : seule la lumière change.
    if (heure !== undefined) await page.evaluate((heure) => window.__moment(heure), heure);
  } else await page.evaluate((heure) => window.__journee.servirA(heure), heure);
  await attendreLaScene();
}

// Le zoom, et pas la focale : la visite reprend la sienne dès que sa toile change de taille.
const decaler = (page, objectif) => page.evaluate(({ zoom, decalage }) => {
  const { camera } = window.__moteur;
  camera.zoom = zoom;
  camera.setViewOffset(innerWidth, innerHeight, -decalage * innerWidth, 0, innerWidth, innerHeight);
}, objectif);

async function prendre(visite, vue) {
  const { nom, pieds, vise, objectif, format = PLEIN_CADRE, largeurs = LARGEURS, focale, tirage, lampes } = vue;
  const { page, attendreLaScene, photographier } = visite;
  await mettreEnScene(visite, vue);
  await page.evaluate((pose) => window.__poser(...pose), [...enMetres(pieds, OEIL), ...enMetres(vise)]);
  await page.waitForTimeout(500);
  await attendreLaScene();
  if (objectif) await decaler(page, objectif);
  if (format === FORMAT_DE_PARTAGE) await photographier(`${dossier}/${nom}.jpg`, { qualite: 88, focale, tirage, lampes });
  else {
    await photographier(`${dossier}/${nom}.png`, { focale, tirage, lampes });
    rangerEnWebp(`${dossier}/${nom}.png`, nom, largeurs);
  }
  if (nom === "lishkot") console.log(await reperesDesChambres(page));
  console.log(nom);
}

mkdirSync(dossier, { recursive: true });
const voulues = VUES.filter(({ nom }) => !seulement || seulement.includes(nom));
const agrandi = ({ width, height }) => ({ width: width * SURCROIT, height: Math.round(height * SURCROIT) });
// Une visite ouverte par format : elle met quinze secondes à venir.
for (const format of new Set(voulues.map(({ format = PLEIN_CADRE }) => format))) {
  const visite = await visiteAPhotographier(url, format === FORMAT_DE_PARTAGE ? format : agrandi(format));
  for (const vue of voulues) if ((vue.format ?? PLEIN_CADRE) === format) await prendre(visite, vue);
  await visite.fermer();
}
