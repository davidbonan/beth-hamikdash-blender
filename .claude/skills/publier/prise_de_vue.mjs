// La visite ouverte pour qu'on la photographie : sous Metal, sans interface, l'heure à l'arrêt.
import { mkdirSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname } from "node:path";
import { SUR_LA_CARTE_GRAPHIQUE, trouverChrome } from "./chromium.mjs";

export const FORMAT_DE_PARTAGE = { width: 1200, height: 630 };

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
  });
  page.on("pageerror", (e) => console.log("[erreur]", String(e).slice(0, 300)));
  const cdp = await page.context().newCDPSession(page);

  // Une troupe neuve tient le voile noir le temps de descendre.
  async function attendreLaScene() {
    await page.waitForFunction(() => !document.querySelector("#voile.noir, #voile.attente"), null, { timeout: 180000 });
    await page.evaluate(() => window.__figurants);
    await page.waitForTimeout(FONDU_MS);
  }

  async function photographier(chemin, qualite = 80) {
    await page.evaluate(([secondes, pas]) => {
      for (let t = 0; t < secondes; t += pas) window.__image(pas);
      window.__temps(3);
      window.__rendre();
    }, [SECONDES_POUR_S_ADAPTER, PAS]);
    const { data } = await cdp.send("Page.captureScreenshot", chemin.endsWith(".png") ? { format: "png" } : { format: "jpeg", quality: qualite });
    mkdirSync(dirname(chemin), { recursive: true });
    writeFileSync(chemin, Buffer.from(data, "base64"));
  }

  await page.goto(url, { waitUntil: "load", timeout: 90000 });
  await page.waitForFunction(() => window.__complet === true, null, { timeout: 180000 });
  // La classe du cinéma cache toute l'interface ; la visite, elle, reste en marche libre.
  await page.evaluate(() => document.documentElement.classList.add("cinema"));
  return { page, attendreLaScene, photographier, fermer: () => navigateur.close() };
}
