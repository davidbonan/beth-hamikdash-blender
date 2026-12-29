// node images_services.mjs <url de la visite> <dossier> [--accueil] [--seulement id,id]
// L'image de chaque service de la journée : là où « Y aller » mène, à l'instant où il se reconnaît. `--accueil` : ceux que l'accueil montre, en plein cadre et resserrés pour le téléphone.
import { readFileSync } from "node:fs";
import { FORMAT_DE_PARTAGE, PLEIN_CADRE, agrandi, rangerEnWebp, visiteAPhotographier } from "./prise_de_vue.mjs";
import { LEVANT, NUIT, PAPIER_DORE, PLEIN_JOUR, SALLE_D_OR } from "./tirages.mjs";

const options = process.argv.slice(2);
const i = options.indexOf("--seulement");
const seulement = i < 0 ? null : options.splice(i, 2)[1].split(",");
const pourLAccueil = options.includes("--accueil");
const [url, dossier] = options.filter((option) => option !== "--accueil");
if (!url || !dossier) {
  console.error("usage: node images_services.mjs <url de la visite> <dossier> [--accueil] [--seulement id,id]   (playwright-core installé dans le dossier courant)");
  process.exit(2);
}

// La part du service faite, choisie à l'œil sur une planche ; à mi-course sinon.
const INSTANTS = {
  mishmarot: 0.15, payis_rishon: 0.65, bedikat_haazara: 0.4, kiddoush_yadayim: 0.55, terumat_hadeshen: 0.65, dishun_hamizbeach: 0.65,
  siddour_hamaarakha: 0.88, payis: 0.4, barkai: 0.28, dishun_hapnimi: 0.65, shechitat_hatamid: 0.65, zerika: 0.4, hefshet_venitouach: 0.4,
  melihat_haevarim: 0.65, shema: 0.88, payis_haketoret: 0.65, gehalim_umagrefa: 0.4, ketoret: 0.4, hishtachavaya: 0.4, birkat_cohanim: 0.4,
  haktarat_evarim: 0.4, nissoukh_hayayin: 0.88, korbanot_hayakhid: 0.88, hefshet_hayakhid: 0.65, haktarat_haola: 0.4, shechita_bein_haarbayim: 0.65,
  zerika_bein_haarbayim: 0.88, hefshet_bein_haarbayim: 0.4, haalaat_bein_haarbayim: 0.65, evarim_bein_haarbayim: 0.65, nerot_bein_haarbayim: 0.65,
  shirat_haleviim_bein_haarbayim: 0.65, hekter_halavim: 0.88,
};
const AMA = 0.48, OEIL = 1.55;
// Où « Y aller » ne donne pas la plus belle vue ; `pieds` et `vise` en amot : est, nord, hauteur ; `heure` : la lumière, qui peut devancer celle du service.
const CADRAGES = {
  barkai: { part: 0.12, pieds: [-117.5, 79.6, 25.4], vise: [-60, 84.5, 33], heure: 5.85, focale: 28, tirage: { ...LEVANT, exposition: 0.95 } },
  birkat_cohanim: { pieds: [-84, 3, 6], vise: [-40, -2, 14], heure: 6.75, focale: 20, tirage: { ...LEVANT, exposition: 0.75 } },
  leviim: { pieds: [-7, 25, 1], vise: [-52, -2, 12], heure: 7.2, focale: 22, tirage: { ...LEVANT, exposition: 0.8 } },
  shechita_bein_haarbayim: { part: 0.65, pieds: [-17, 25, 0], vise: [-42, 14, 10], heure: 15.6 },
  payis_rishon: { tirage: { ...NUIT, exposition: 1.25 } },
  terumat_hadeshen: { tirage: { ...NUIT, exposition: 0.85 } },
  mishmarot: { tirage: { ...NUIT, exposition: 0.6 } },
  bedikat_haazara: { tirage: { ...NUIT, exposition: 1.5 } },
  dishun_hamizbeach: { tirage: { ...NUIT, exposition: 0.42 } },
  siddour_hamaarakha: { tirage: { ...NUIT, exposition: 0.75 } },
  shechitat_hatamid: { tirage: { ...LEVANT, exposition: 1.15 } },
  zerika: { tirage: { ...LEVANT, exposition: 1.15 } },
  hefshet_venitouach: { tirage: { ...LEVANT, exposition: 1.5 } },
  melihat_haevarim: { tirage: { ...LEVANT, exposition: 1.4 } },
  haktarat_evarim: { part: 0.4, pieds: [-70, -4, 12], vise: [-20, -6, 16], heure: 6.35, focale: 20, tirage: { ...LEVANT, exposition: 0.68 }, lampes: { feu: 0.5 } },
  nissoukh_hayayin: { tirage: { ...LEVANT, exposition: 1.3 } },
};

// Où se tient, en part de la largeur, ce que garde le cadre du téléphone sur l'accueil.
const SUJETS = {
  payis_rishon: 0.45, terumat_hadeshen: 0.6, barkai: 0.45, shechitat_hatamid: 0.52, ketoret: 0.48, birkat_cohanim: 0.55,
  leviim: 0.4, shechita_bein_haarbayim: 0.5, nerot_bein_haarbayim: 0.62, hekter_halavim: 0.62,
};
const TELEPHONE = { format: 4 / 3, largeur: 1200 };

const { services } = JSON.parse(readFileSync(new URL("../../../visite/journee.json", import.meta.url)));
const { page, attendreLaScene, servir, quelquUnEstLa, photographier, fermer } = await visiteAPhotographier(url, pourLAccueil ? agrandi(PLEIN_CADRE) : FORMAT_DE_PARTAGE);

function tirageDe({ lieu, heure }) {
  if (lieu === "heikhal") return SALLE_D_OR;
  if (lieu === "lishkat_hagazit") return { ...NUIT, exposition: 1.15, tirage: PAPIER_DORE };
  if (heure < 5.6 || heure > 18.2) return NUIT;
  return heure < 8.5 || heure > 16.5 ? LEVANT : PLEIN_JOUR;
}

// La visite rejoint celui qui sert à son premier arrêt, parfois après la pose : on se repose jusqu'à y rester.
async function seTenir({ pieds: [est, nord, haut], vise: [x, y, z] }) {
  const oeil = [est * AMA, haut * AMA + OEIL, -nord * AMA];
  for (let essai = 0; essai < 5; essai++) {
    await page.evaluate((pose) => window.__poser(...pose), [...oeil, x * AMA, z * AMA, -y * AMA]);
    await page.waitForTimeout(700);
    await attendreLaScene();
    const ici = await page.evaluate(() => { const { x, y, z } = window.__etat(); return [x, y, z]; });
    if (Math.hypot(...ici.map((v, i) => v - oeil[i])) < 0.3) return;
  }
  throw new Error("la visite ne reste pas où l'on se tient");
}

function cadresDeLAccueil(id) {
  const { width, height } = agrandi(PLEIN_CADRE), large = Math.round(height * TELEPHONE.format);
  const gauche = Math.round(Math.min(Math.max(SUJETS[id] * width - large / 2, 0), width - large));
  return [
    ...[1200, 2000].map((largeur) => ({ chemin: `${dossier}/${id}_${largeur}.webp`, largeur })),
    { chemin: `${dossier}/${id}_telephone.webp`, largeur: TELEPHONE.largeur, recadre: [gauche, 0, large, height] },
  ];
}

const montres = services.filter(({ id }) => (!pourLAccueil || SUJETS[id]) && (!seulement || seulement.includes(id)));
for (const { id } of montres) {
  const cadrage = CADRAGES[id] ?? {};
  await servir({ id, part: cadrage.part ?? INSTANTS[id] ?? 0.5 });
  await quelquUnEstLa();
  if (cadrage.pieds) await seTenir(cadrage);
  else await page.evaluate(() => document.querySelector("#service .aller").click());
  await page.waitForTimeout(250);
  await attendreLaScene();
  if (cadrage.heure) await page.evaluate((heure) => window.__moment(heure), cadrage.heure);
  const ici = await page.evaluate(() => ({ lieu: window.__etat().lieu, heure: window.__journee.cours.heure }));
  const prise = { focale: cadrage.focale, tirage: cadrage.tirage ?? tirageDe(ici), lampes: cadrage.lampes };
  if (pourLAccueil) {
    await photographier(`${dossier}/${id}.png`, prise);
    rangerEnWebp(`${dossier}/${id}.png`, cadresDeLAccueil(id));
  } else await photographier(`${dossier}/${id}.jpg`, { ...prise, qualite: 84 });
  console.log(id, ici.heure.toFixed(2), ici.lieu);
}
await fermer();
