// node images_accueil.mjs <url de la visite> <dossier> [--seulement nom,nom]
// Les images de l'accueil : l'affiche, l'image de partage, les degrés, la plongée sur les lishkot et le carrousel de la journée, prises dans la visite.
import { mkdirSync, readFileSync } from "node:fs";
import { FORMAT_DE_PARTAGE, PLEIN_CADRE, agrandi, rangerEnWebp, visiteAPhotographier } from "./prise_de_vue.mjs";
import { COUCHANT, GRAND_JOUR, LEVANT, NUIT, PAPIER_DORE, PLEIN_JOUR, SALLE_D_OR } from "./tirages.mjs";

const options = process.argv.slice(2);
const i = options.indexOf("--seulement");
const seulement = i < 0 ? null : options.splice(i, 2)[1].split(",");
const [url, dossier] = options;
if (!url || !dossier) {
  console.error("usage: node images_accueil.mjs <url de la visite> <dossier> [--seulement nom,nom]   (playwright-core installé dans le dossier courant)");
  process.exit(2);
}

const AMA = 0.48, OEIL = 1.55;
const FEU_VIF = { feu: 2 };
const enMetres = ([est, nord, haut], hausse = 0) => [est * AMA, haut * AMA + hausse, -nord * AMA];

// La façade au soleil du matin, le feu de l'autel, et le pays derrière les portiques. Le Temple se tient à droite du titre.
const AU_GRAND_JOUR = { cours: 9.1, heure: 8.8, pieds: [36, 160, 84], vise: [-36, -44, 45], focale: 26, tirage: GRAND_JOUR };
// À la taille des écrans denses, où l'affiche paraissait étirée.
const AFFICHE = { format: { width: 2880, height: 1620 }, largeurs: [1000, 2000, 2880] };
const AFFICHE_DEBOUT = { format: { width: 1620, height: 2880 }, largeurs: [1080, 1620] };
// Par la porte ouverte, tout ce qui est au-delà du mur éclaire.
const PAR_LA_PORTE = { ...COUCHANT, exposition: 0.92, source: enMetres([135, 0, 3]), derriere: 40, faisceaux: 0.35, stries: 0.12, largeur: 0.09 };

// De si haut, brume et faisceaux n'ont rien à dorer et voileraient les chambres.
const VU_DU_CIEL = { ...PLEIN_JOUR, exposition: 1, faisceaux: 0, aureole: 0, brume: {}, tirage: PLEIN_JOUR.tirage };

// L'accueil montre les lieux, jamais ceux qui y servent. `pieds` et `vise` en amot : est, nord, hauteur au-dessus de l'Azara ; `cours` : l'heure des feux et des lampes, entre deux avodot pour que rien ne reste en l'air ; `heure` : la lumière, si elle en diffère ; `sujet` : ce que garde le téléphone, en part de la largeur.
const DEGRES = [
  { nom: "affiche", ...AU_GRAND_JOUR, ...AFFICHE },
  // Pour la page hébraïque, au titre à droite.
  { nom: "affiche_temple_a_gauche", ...AU_GRAND_JOUR, ...AFFICHE, pieds: [36, -160, 84], vise: [-36, 44, 45] },
  { nom: "affiche_portrait", ...AU_GRAND_JOUR, ...AFFICHE_DEBOUT, pieds: [46, 190, 90], vise: [-56, -22, 8], focale: 50 },
  { nom: "partage", ...AU_GRAND_JOUR, format: FORMAT_DE_PARTAGE },
  { nom: "har_habayit", cours: 17.55, pieds: [262, -135, 46], vise: [-40, -96, 22], focale: 24, tirage: { ...COUCHANT, exposition: 0.6 }, lampes: FEU_VIF },
  { nom: "heil", cours: 17.5, heure: 17.3, pieds: [166, -3, -18], vise: [132, 1, 3], focale: 20, tirage: PAR_LA_PORTE },
  // Les candélabres ne se dressent qu'à la fête.
  { nom: "ezrat_nashim", parcours: ["simhat_beit_hashoeva", 4], heure: "nuit", pieds: [93, 18.5, -11.6], vise: [40, 6, 6], focale: 22, tirage: NUIT },
  { nom: "azara", cours: 5.33, heure: 5.32, pieds: [-16, 20, 14], vise: [-66, -10, 20], tirage: NUIT },
  { nom: "mizbeach", cours: 6.87, heure: 6.35, pieds: [-70, -4, 12], vise: [-20, -6, 16], focale: 20, tirage: { ...LEVANT, exposition: 0.68 }, lampes: { feu: 0.5 } },
  { nom: "oulam", cours: 6.87, heure: 7.3, pieds: [-56.5, 3, 0.5], vise: [-78, -1, 15], tirage: { ...LEVANT, exposition: 0.68 } },
  { nom: "heikhal", cours: 6.87, heure: 6.3, pieds: [-128, 1.5, 7], vise: [-90, 0, 12], tirage: { ...SALLE_D_OR, couleur: [1, 0.72, 0.46], tirage: { ...PAPIER_DORE, saturation: 0.88 } } },
  // Presque à la verticale : de plus bas, le Heikhal cache les chambres d'un côté. Décalée à droite, le texte tient à gauche.
  { nom: "lishkot", cours: 9.1, pieds: [-100, -60, 360], vise: [-106, -4, 0], heure: 9.5, objectif: { zoom: 1.04, decalage: 0.115 }, format: { width: 2000, height: 1117 }, tirage: VU_DU_CIEL },
  // Le fond d'écran de l'ouverture : la scène y succède, sans tirage.
  { nom: "apercu", cours: 6.87, pieds: [-57, 10, 3], vise: [-84, -2, 32], heure: 6.35, format: FORMAT_DE_PARTAGE },
];
// Le carrousel : le lieu de chaque avoda de SERVICES_MONTRES (site/accueil.py), à sa lumière.
const JOURNEE = [
  { nom: "payis_rishon", sujet: 0.5, cours: 4.11, pieds: [-16.6, 48, -1], vise: [-17, 72, 4], focale: 17, tirage: { ...NUIT, exposition: 1.9 } },
  { nom: "terumat_hadeshen", sujet: 0.55, cours: 4.48, pieds: [-20, -57, 1.5], vise: [-58, 2, 22], focale: 18, tirage: { ...NUIT, exposition: 1.05 } },
  { nom: "barkai", sujet: 0.5, cours: 5.197, heure: 6.15, pieds: [-73, 6, 44], vise: [60, -4, 40], focale: 20, tirage: { ...LEVANT, exposition: 0.62 } },
  { nom: "shechitat_hatamid", sujet: 0.55, cours: 5.33, heure: 6.6, pieds: [-58, 16, 3], vise: [-10, 8, 14], focale: 18, tirage: { ...LEVANT, exposition: 0.95 } },
  { nom: "ketoret", sujet: 0.5, cours: 6.502, heure: "nuit", pieds: [-111.5, 0, 4.2], vise: [-126, 0, 7.6], focale: 22, tirage: { ...SALLE_D_OR, exposition: 1.15 } },
  { nom: "birkat_cohanim", sujet: 0.5, cours: 6.67, heure: 8.2, pieds: [-20, 0.5, 13], vise: [-80, 0, 39], focale: 17, tirage: { ...LEVANT, exposition: 0.68 } },
  { nom: "leviim", sujet: 0.55, cours: 7, heure: 8.5, pieds: [22, 46, 44], vise: [-60, -6, 26], focale: 21, tirage: { ...LEVANT, exposition: 0.68 } },
  { nom: "shechita_bein_haarbayim", sujet: 0.6, cours: 14.4, heure: 16.3, pieds: [-70, 12, 18], vise: [-20, -8, 9], focale: 20, tirage: { ...PLEIN_JOUR, exposition: 1 } },
  { nom: "nerot_bein_haarbayim", sujet: 0.5, cours: 15.97, heure: "nuit", pieds: [-117.5, -9, 4.4], vise: [-125, -7.2, 8.2], focale: 32, tirage: { ...SALLE_D_OR, exposition: 0.9 } },
  { nom: "hekter_halavim", sujet: 0.5, cours: 17.55, heure: 19.5, pieds: [-14, -26, 8], vise: [-70, 6, 19], focale: 18, tirage: { ...NUIT, exposition: 0.7 } },
].map((vue) => ({ ...vue, nom: `journee/${vue.nom}`, largeurs: [1200, 2000] }));
const VUES = [...DEGRES, ...JOURNEE];
const LARGEURS = [1000, 2000];
const TELEPHONE = { format: 4 / 3, largeur: 1200 };

const { emprises } = JSON.parse(readFileSync(new URL("../../../visite/reperes.json", import.meta.url)));

// Où chaque chambre tombe dans le cadre, en % : ce que CHAMBRES demande dans site/accueil.py.
const reperesDesChambres = (page) => page.evaluate(async (emprises) => {
  const { Vector3 } = await import("three"), { camera } = window.__moteur;
  return Object.entries(emprises).filter(([id]) => /^(lishkat|beit)_/.test(id)).map(([id, { min, max }]) => {
    const dessus = Math.max(max[1], 0);
    const p = new Vector3((min[0] + max[0]) / 2, dessus, (min[2] + max[2]) / 2).project(camera);
    return `${id} ${((p.x + 1) * 50).toFixed(1)}, ${((1 - p.y) * 50).toFixed(1)}`;
  }).join("\n");
}, emprises);

async function mettreEnScene({ page, attendreLaScene }, { parcours, cours, heure }) {
  await page.evaluate(() => { if (window.__parcours.ouvert()) window.__parcours.fermer(); });
  if (parcours) await page.evaluate((station) => window.__parcours.ouvrir(...station), parcours);
  else await page.evaluate((cours) => window.__journee.servirA(cours), cours);
  await page.waitForTimeout(500);
  await attendreLaScene();
  if (heure !== undefined) await page.evaluate((heure) => window.__moment(heure), heure);
  await attendreLaScene();
}

// Le zoom, et pas la focale : la visite reprend la sienne dès que sa toile change de taille.
const decaler = (page, objectif) => page.evaluate(({ zoom, decalage }) => {
  const { camera } = window.__moteur;
  camera.zoom = zoom;
  camera.setViewOffset(innerWidth, innerHeight, -decalage * innerWidth, 0, innerWidth, innerHeight);
}, objectif);

function resserre(sujet) {
  const { width, height } = agrandi(PLEIN_CADRE), large = Math.round(height * TELEPHONE.format);
  return [Math.round(Math.min(Math.max(sujet * width - large / 2, 0), width - large)), 0, large, height];
}

async function prendre(visite, vue) {
  const { nom, pieds, vise, objectif, format = PLEIN_CADRE, largeurs = LARGEURS, sujet, focale, tirage, lampes } = vue;
  const { page, attendreLaScene, viderLesLieux, photographier } = visite;
  await mettreEnScene(visite, vue);
  await page.evaluate((pose) => window.__poser(...pose), [...enMetres(pieds, OEIL), ...enMetres(vise)]);
  await page.waitForTimeout(500);
  await attendreLaScene();
  if (objectif) await decaler(page, objectif);
  await viderLesLieux();
  if (format === FORMAT_DE_PARTAGE) await photographier(`${dossier}/${nom}.jpg`, { qualite: 88, focale, tirage, lampes });
  else {
    await photographier(`${dossier}/${nom}.png`, { focale, tirage, lampes });
    const sorties = largeurs.map((largeur) => ({ chemin: `${dossier}/${nom}_${largeur}.webp`, largeur }));
    if (sujet) sorties.push({ chemin: `${dossier}/${nom}_telephone.webp`, largeur: TELEPHONE.largeur, recadre: resserre(sujet) });
    rangerEnWebp(`${dossier}/${nom}.png`, sorties);
  }
  if (nom === "lishkot") console.log(await reperesDesChambres(page));
  console.log(nom);
}

mkdirSync(dossier, { recursive: true });
const voulues = VUES.filter(({ nom }) => !seulement || seulement.includes(nom));
// Une visite ouverte par format : elle met quinze secondes à venir.
for (const format of new Set(voulues.map(({ format = PLEIN_CADRE }) => format))) {
  const visite = await visiteAPhotographier(url, format === FORMAT_DE_PARTAGE ? format : agrandi(format));
  for (const vue of voulues) if ((vue.format ?? PLEIN_CADRE) === format) await prendre(visite, vue);
  await visite.fermer();
}
