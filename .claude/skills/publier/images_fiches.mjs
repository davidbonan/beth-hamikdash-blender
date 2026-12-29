// node images_fiches.mjs <url de la visite> <dossier> [--seulement id,id]
// L'image de chaque fiche : la vue que « Voir dans la visite » ouvre (`__demande`, comme `?vue=`), à l'heure de l'ouverture.
import { readFileSync } from "node:fs";
import { visiteAPhotographier } from "./prise_de_vue.mjs";

const options = process.argv.slice(2);
const i = options.indexOf("--seulement");
const seulement = i < 0 ? null : options.splice(i, 2)[1].split(",");
const [url, dossier] = options;
if (!url || !dossier) {
  console.error("usage: node images_fiches.mjs <url de la visite> <dossier> [--seulement id,id]   (playwright-core installé dans le dossier courant)");
  process.exit(2);
}

const visite = new URL("../../../visite/", import.meta.url);
const ids = ["a", "b", "c"].flatMap((f) => Object.keys(JSON.parse(readFileSync(new URL(`contenu_${f}.json`, visite)))))
  .filter((id) => !seulement || seulement.includes(id));

const { page, attendreLaScene, photographier, fermer } = await visiteAPhotographier(url);
const [ouverture, serviceDOuverture] = await page.evaluate(() => [window.__journee.cours.heure, window.__journee.cours.service?.id]);

for (const id of ids) {
  await page.evaluate(() => { if (window.__parcours.ouvert()) window.__parcours.fermer(); });
  await attendreLaScene();
  await page.evaluate((heure) => { if (window.__journee.cours.heure !== heure) window.__journee.servirA(heure); }, ouverture);
  await page.evaluate((id) => window.__demande(id), id);
  await page.waitForTimeout(250);
  await attendreLaScene();
  const ouvert = await page.evaluate(() => ({
    lieu: window.__etat().lieu, station: window.__parcours.ouvert() && window.__parcours.station(), service: window.__journee.cours.service?.id,
  }));
  // Un service joué de bout en bout a son image dans images/services, prise au bon instant.
  if (!ouvert.station && ouvert.service !== serviceDOuverture) { console.log(id, "se voit au service", ouvert.service); continue; }
  await photographier(`${dossier}/${id}.jpg`);
  console.log(id, JSON.stringify(ouvert));
}
await fermer();
