// node images_services.mjs <url de la visite> <dossier> [--seulement id,id]
// L'image de chaque service de la journée : là où « Y aller » mène, à l'instant où il se reconnaît.
import { readFileSync } from "node:fs";
import { visiteAPhotographier } from "./prise_de_vue.mjs";

const options = process.argv.slice(2);
const i = options.indexOf("--seulement");
const seulement = i < 0 ? null : options.splice(i, 2)[1].split(",");
const [url, dossier] = options;
if (!url || !dossier) {
  console.error("usage: node images_services.mjs <url de la visite> <dossier> [--seulement id,id]   (playwright-core installé dans le dossier courant)");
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
const TOUR = 24;
const heureDe = ({ id, debut, fin, reprises = 1 }) => (debut + ((fin - debut + TOUR) % TOUR) * (INSTANTS[id] ?? 0.5) / reprises) % TOUR;

const { services } = JSON.parse(readFileSync(new URL("../../../visite/journee.json", import.meta.url)));
const { page, attendreLaScene, photographier, fermer } = await visiteAPhotographier(url);

// L'avoda descend quand son heure vient ; les Léviim, eux, sont d'une troupe déjà là.
const quelquUnSert = () => page.waitForFunction(() => {
  let present = false;
  window.__moteur.scene.traverseVisible((o) => { present ||= /^visage_\d$/.test(o.name); });
  return present;
}, null, { timeout: 15000 });

for (const service of services.filter(({ id }) => !seulement || seulement.includes(id))) {
  await page.evaluate(([id, heure]) => { window.__service(id); window.__journee.servirA(heure); }, [service.id, heureDe(service)]);
  await attendreLaScene();
  if (service.avoda !== undefined || !service.station || INSTANTS[service.id]) await quelquUnSert();
  await page.evaluate(() => document.querySelector("#service .aller").click());
  await page.waitForTimeout(250);
  await attendreLaScene();
  await photographier(`${dossier}/${service.id}.jpg`);
  console.log(service.id, heureDe(service).toFixed(2));
}
await fermer();
