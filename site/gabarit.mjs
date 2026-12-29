/** Ce que les pages générées au build ont en commun : les langues, la tête, la barre et le plan de site. */
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { lienSefaria } from "../visite/sefaria.js";

const SITE = dirname(fileURLToPath(import.meta.url));
const VISITE = join(SITE, "..", "visite");
const DOMAINE = "https://bethhamikdach.com";
const PARTAGE = "/images/partage.jpg";

export const LANGUE_SOURCE = "fr";
export const PAGES = {
  fr: { chemin: "", voir: "Voir dans la visite", langue: "Langue" },
  en: { chemin: "en/", voir: "See it in the tour", langue: "Language" },
  he: { chemin: "he/", voir: "לראות בסיור", langue: "שפה" },
};
const LANGUES = Object.keys(PAGES);

export const lire = (fichier) => JSON.parse(readFileSync(join(VISITE, fichier), "utf8"));
export const echappe = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
/** Le français colle ses signes doubles et ses guillemets au mot : sans ça, un « ; » commence une ligne. */
export function insecables(texte) {
  if (typeof texte === "string") return texte.replace(/ (?=[;:!?»])|(?<=«) /g, "\u00a0");
  if (Array.isArray(texte)) return texte.map(insecables);
  if (texte && typeof texte === "object") return Object.fromEntries(Object.entries(texte).map(([cle, valeur]) => [cle, insecables(valeur)]));
  return texte;
}
export const adresse = (code, page) => `/${PAGES[code].chemin}${page}`;

/** L'heure, écrite comme le curseur de la visite l'écrit. */
export const lireLHeure = (code, heure) => new Intl.DateTimeFormat(code, { hour: "numeric", minute: "2-digit", timeZone: "UTC" })
  .format(Date.UTC(2000, 0, 1, 0, Math.round(heure * 60)));

export function imageOuPartage(chemin) {
  if (existsSync(join(SITE, chemin))) return chemin;
  console.warn(`sans image : ${chemin}`);
  return PARTAGE;
}

export function reference({ oeuvre, ref }, oeuvres) {
  const lien = lienSefaria(oeuvre, ref);
  const nom = `${echappe(oeuvres?.[oeuvre] ?? oeuvre)} <bdi>${echappe(ref)}</bdi>`;
  return lien ? `<a href="${lien}" rel="noopener">${nom}</a>` : nom;
}

const alternances = (page) => [...LANGUES.map((code) => [code, code]), ["x-default", LANGUE_SOURCE]]
  .map(([hreflang, code]) => `<link rel="alternate" hreflang="${hreflang}" href="${DOMAINE}${adresse(code, page)}">`).join("\n");

export function tete({ code, sens, page, titre, titrePartage = titre, description, image, type, feuille }) {
  const url = `${DOMAINE}${adresse(code, page)}`;
  return `<!doctype html>
<html lang="${code}" dir="${sens}">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#100e0b">
<title>${echappe(titre)}</title>
<meta name="description" content="${echappe(description)}">
<link rel="canonical" href="${url}">
${alternances(page)}
<meta property="og:type" content="${type}">
<meta property="og:site_name" content="Beit HaMikdach">
<meta property="og:title" content="${echappe(titrePartage)}">
<meta property="og:description" content="${echappe(description)}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${DOMAINE}${image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Marcellus&family=Source+Serif+4:ital,opsz,wght@0,8..60,300..600;1,8..60,300..600&family=Frank+Ruhl+Libre:wght@300;400;500&display=swap">
<link rel="stylesheet" href="/style.css">
<link rel="stylesheet" href="${feuille}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">`;
}

export function barre({ code, page, textes }) {
  const langues = LANGUES.map((autre) => {
    const courant = autre === code ? ' aria-current="page"' : "";
    return `<a href="${adresse(autre, page)}" lang="${autre}" dir="${textes[autre].sens}"${courant}>${echappe(textes[autre].nom)}</a>`;
  }).join("\n      ");
  return `<div class="barre">
    <a class="maison" href="${adresse(code, "")}"><bdi lang="he" dir="rtl">בית המקדש</bdi> · <bdi dir="ltr">Beit HaMikdach</bdi></a>
    <nav aria-label="${echappe(PAGES[code].langue)}">
      ${langues}
    </nav>
  </div>`;
}

/** `ecrire(code)` rend la page `page` dans chaque langue. */
export function ecrireDansChaqueLangue(dist, page, ecrire) {
  for (const code of LANGUES) {
    const dossier = join(dist, adresse(code, page));
    mkdirSync(dossier, { recursive: true });
    writeFileSync(join(dossier, "index.html"), ecrire(code));
  }
}

export function planDuSite(pages) {
  const urls = pages.flatMap((page) => LANGUES.map((code) => {
    const autres = LANGUES.map((autre) =>
      `\n    <xhtml:link rel="alternate" hreflang="${autre}" href="${DOMAINE}${adresse(autre, page)}"/>`).join("");
    return `  <url><loc>${DOMAINE}${adresse(code, page)}</loc>${autres}\n  </url>`;
  }));
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${urls.join("\n")}
</urlset>
`;
}
