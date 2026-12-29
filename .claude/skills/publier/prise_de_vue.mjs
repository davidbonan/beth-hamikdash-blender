// La visite ouverte pour qu'on la photographie : sous Metal, sans interface, l'heure à l'arrêt.
import { execFileSync } from "node:child_process";
import { mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname } from "node:path";
import { SUR_LA_CARTE_GRAPHIQUE, trouverChrome } from "./chromium.mjs";

export const FORMAT_DE_PARTAGE = { width: 1200, height: 630 };
// La taille des écrans denses : plus petite, l'image s'y étirait.
export const PLEIN_CADRE = { width: 2880, height: 1620 };
// Tracée plus grande que rendue : moulures et colonnades n'y scintillent plus.
const SURCROIT = 1.5;
export const agrandi = ({ width, height }) => ({ width: width * SURCROIT, height: Math.round(height * SURCROIT) });

/** `sorties` : { chemin, largeur, recadre }, où `recadre` est [x, y, largeur, hauteur] dans la prise ; la prise est effacée. */
export function rangerEnWebp(png, sorties) {
  for (const { chemin, largeur, recadre } of sorties)
    execFileSync("cwebp", ["-quiet", "-q", "84", "-sharp_yuv", ...(recadre ? ["-crop", ...recadre] : []), "-resize", largeur, 0, png, "-o", chemin].map(String));
  rmSync(png);
}

const FONDU_MS = 450;          // le voile se relève en 0,34 s
const SECONDES_POUR_S_ADAPTER = 5;   // l'œil, les ombres et la lampe, à pas fixe
const PAS = 0.1;

export async function visiteAPhotographier(url, format = FORMAT_DE_PARTAGE) {
  const { chromium } = createRequire(`${process.cwd()}/`)("playwright-core");
  const navigateur = await chromium.launch({
    executablePath: trouverChrome(), args: SUR_LA_CARTE_GRAPHIQUE,
  });
  const page = await navigateur.newPage({ viewport: format, deviceScaleFactor: 1 });
  await page.addInitScript(() => {
    localStorage.setItem("visite.langue", "fr");
    localStorage.setItem("visite.initiation", "suivie");
    localStorage.setItem("visite.heure", "arretee");
    // Sur une machine chargée, la boucle de la page retaillait l'image et reprenait sa focale entre la pose et la capture.
    const enchainer = window.requestAnimationFrame.bind(window);
    let retenues = null;
    window.requestAnimationFrame = (suite) => (retenues ? (retenues.push(suite), 0) : enchainer(suite));
    window.__retenirLaBoucle = () => new Promise((tenue) => { retenues = []; enchainer(() => enchainer(tenue)); });
    window.__relacherLaBoucle = () => { const suites = retenues; retenues = null; suites.forEach((suite) => enchainer(suite)); };
  });
  page.on("pageerror", (e) => console.log("[erreur]", String(e).slice(0, 300)));
  const cdp = await page.context().newCDPSession(page);

  // Une troupe neuve tient le voile noir le temps de descendre.
  async function attendreLaScene() {
    await page.waitForFunction(() => !document.querySelector("#voile.noir, #voile.attente"), null, { timeout: 180000 });
    await page.evaluate(() => window.__figurants);
    await page.waitForTimeout(FONDU_MS);
  }

  // `focale` en mm, `tirage` pris dans tirages.mjs ; `lampes.feu` : celui de l'autel, que le jour éteint.
  async function photographier(chemin, { qualite = 80, focale, tirage, lampes } = {}) {
    // Posée, l'image se trace à sa définition la plus fine.
    await page.waitForFunction(() => window.__etat().repos, null, { timeout: 20000 });
    await page.evaluate(() => window.__retenirLaBoucle());
    await page.evaluate(([secondes, pas, focale, tirage, lampes]) => {
      window.__pellicule(tirage ?? {});
      const { camera } = window.__moteur;
      camera.userData.fov ??= camera.fov;
      camera.fov = camera.userData.fov;
      camera.updateProjectionMatrix();
      if (focale) window.__focale(focale);
      for (let t = 0; t < secondes; t += pas) window.__image(pas);
      window.__temps(3);
      if (lampes) reglerLesLampes(lampes);
      for (let k = 0; k < 2; k++) window.__rendre();

      function reglerLesLampes({ feu }) {
        const { eclairage, rendu } = window.__moteur;
        eclairage.lumieres.feu = feu;
        rendu.lueurs.regler({ nuit: Math.min(feu, 0.6) });
      }
    }, [SECONDES_POUR_S_ADAPTER, PAS, focale, tirage, lampes]);
    const { data } = await cdp.send("Page.captureScreenshot", chemin.endsWith(".png") ? { format: "png" } : { format: "jpeg", quality: qualite });
    mkdirSync(dirname(chemin), { recursive: true });
    writeFileSync(chemin, Buffer.from(data, "base64"));
    await page.evaluate(() => window.__relacherLaBoucle());
  }

  // L'avoda descend quand son heure vient : on se place à une part de ce que dure le service.
  async function servir({ id, part }) {
    await page.evaluate(({ id, part }) => {
      const { debut, fin, reprises = 1 } = window.__journee.journee.services.find((service) => service.id === id);
      window.__service(id);
      window.__journee.servirA((debut + ((fin - debut + 24) % 24) * part / reprises) % 24);
    }, { id, part });
    await attendreLaScene();
  }

  // Les Léviim et le peuple viennent par troupe, ceux qui servent par leur avoda.
  const quelquUnEstLa = () => page.waitForFunction(() => {
    let present = window.__figurantsVus().length > 0;
    window.__moteur.scene.traverseVisible(({ name }) => { present ||= /^visage_\d$/.test(name); });
    return present;
  }, null, { timeout: 30000 });

  // Verrouillés invisibles : la visite les remontre à chaque image. Les flammes des torches, jetées en l'air, ne tiennent pas à leur main.
  const viderLesLieux = () => page.evaluate(() => {
    const { scene } = window.__moteur, presents = new Set(window.__figurantsVus()), places = [], troupes = new Set();
    scene.updateMatrixWorld();
    scene.traverse((o) => {
      if (!/^visage_\d/.test(o.name) && !presents.has(o.name)) return;
      places.push(o.getWorldPosition(o.position.clone()));
      while (o.parent !== scene) o = o.parent;
      troupes.add(o);
    });
    const tenue = ({ geometry, position }) => geometry?.type === "LatheGeometry" && places.some(({ x, z }) => Math.hypot(x - position.x, z - position.z) < 3);
    for (const o of [...troupes, ...scene.children.filter(tenue)]) Object.defineProperty(o, "visible", { configurable: true, get: () => false, set() {} });
  });

  await page.goto(url, { waitUntil: "load", timeout: 90000 });
  await page.waitForFunction(() => window.__complet === true, null, { timeout: 180000 });
  // La ville descend après le Temple : sans elle, l'horizon est vide.
  await page.waitForFunction(() => {
    let estLa = false;
    window.__moteur.scene.traverse(({ name }) => { estLa ||= name.startsWith("Ville_"); });
    return estLa;
  }, null, { timeout: 120000 });
  await page.addScriptTag({ type: "module", content: readFileSync(new URL("pellicule.js", import.meta.url), "utf8") });
  await page.waitForFunction(() => window.__pellicule, null, { timeout: 15000 });
  // La classe du cinéma cache toute l'interface ; la visite, elle, reste en marche libre.
  await page.evaluate(() => document.documentElement.classList.add("cinema"));
  return { page, attendreLaScene, servir, quelquUnEstLa, viderLesLieux, photographier, fermer: () => navigateur.close() };
}
