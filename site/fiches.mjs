#!/usr/bin/env node
/**
 * Écrit une page par fiche et par langue dans dist/ — /fiche/<id>/, /en/fiche/<id>/,
 * /he/fiche/<id>/ — et le plan de site qui les liste.
 *
 *     node site/fiches.mjs dist
 *
 * La fiche est celle que la visite ouvre : mêmes contenus, mêmes textes d'interface,
 * mêmes liens Sefaria (visite/sefaria.js). L'image est la vue que « Voir dans la
 * visite » ouvre (images_fiches.mjs et images_services.mjs, skill publier).
 */
import { existsSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { avecLeurStation, joue } from "../visite/journee.js";
import { LANGUE_SOURCE, PAGES, adresse, barre, echappe, ecrireDansChaqueLangue, imageOuPartage, insecables, lire, lireLHeure, planDuSite, reference, tete } from "./gabarit.mjs";

const FICHIERS_CONTENU = ["a", "b", "c"];
const DESCRIPTION_MAX = 160;
const DANS_LA_JOURNEE = { fr: "Dans la journée du Temple", en: "In the Temple’s day", he: "בסדר היום של המקדש" };

const pageDe = (id) => `fiche/${id}/`;

function contenusEn(code) {
  const suffixe = code === LANGUE_SOURCE ? "" : `.${code}`;
  return FICHIERS_CONTENU.map((f) => lire(`contenu_${f}${suffixe}.json`));
}

const apport = (contenus, id) => contenus.find((x) => x[id])?.[id] ?? {};

function fichesEn(code, concepts, source) {
  const traduits = code === LANGUE_SOURCE ? [] : contenusEn(code);
  const enPage = code === LANGUE_SOURCE ? insecables : (fiche) => fiche;
  return new Map(concepts.filter((c) => apport(source, c.id).resume)
    .map((c) => [c.id, enPage({ ...c, ...apport(source, c.id), ...apport(traduits, c.id) })]));
}

function resumeCourt(resume) {
  if (resume.length <= DESCRIPTION_MAX) return resume;
  const coupe = resume.slice(0, DESCRIPTION_MAX - 1);
  return `${coupe.slice(0, coupe.lastIndexOf(" "))}…`;
}

function sources(fiche, t) {
  return (fiche.sources ?? []).map((s) => {
    const citation = t.interface.guillemet_ouvrant + s.citation + t.interface.guillemet_fermant;
    return `<li>${reference(s, t.oeuvres)}${s.citation ? `<em>${echappe(citation)}</em>` : ""}</li>`;
  }).join("\n        ");
}

const heuresDe = (code, services) => services.map(({ id, debut, titre }) =>
  `<li><a href="${adresse(code, "journee/")}#${id}"><span class="heure">${lireLHeure(code, debut)}</span> ${echappe(titre[code])}</a></li>`).join("");

function page(code, { fiche, image, services, textes }) {
  const t = textes[code];
  // En hébreu le titre est déjà le nom hébreu, comme dans la fiche de la visite.
  const nomSeul = code === "he";
  const cotes = fiche.cotes?.length
    ? `\n      <h2>${echappe(t.interface.cotes)}</h2>\n      <ul class="cotes">${fiche.cotes.map((x) => `<li>${echappe(x)}</li>`).join("")}</ul>` : "";
  const liste = sources(fiche, t);
  const visite = `/visite/?vue=${fiche.id}&amp;lang=${code}`;
  return `${tete({ code, sens: t.sens, page: pageDe(fiche.id), titre: `${fiche.nom} · Beit HaMikdach`, titrePartage: fiche.nom, description: resumeCourt(fiche.resume), image, type: "article", feuille: "/fiche.css" })}

<main class="fiche">
  ${barre({ code, page: pageDe(fiche.id), textes })}
  <article>
    <p class="zone">${echappe(t.zones[fiche.zone] ?? fiche.zone)}</p>
    <h1>${echappe(fiche.nom)}</h1>${fiche.he && !nomSeul ? `\n    <p class="nom-he" lang="he" dir="rtl">${echappe(fiche.he)}</p>` : ""}${fiche.translit && !nomSeul ? `\n    <p class="translit">${echappe(fiche.translit)}</p>` : ""}
    <figure class="vue">
      <a href="${visite}"><img src="${image}" width="1200" height="630" alt="" fetchpriority="high"></a>
    </figure>
    <p class="action"><a class="entrer" href="${visite}">${echappe(PAGES[code].voir)}</a></p>
    <div class="texte">
      <p class="resume">${echappe(fiche.resume)}</p>${cotes}${services.length ? `\n      <h2>${echappe(DANS_LA_JOURNEE[code])}</h2>\n      <ul class="heures">${heuresDe(code, services)}</ul>` : ""}${liste ? `\n      <h2>${echappe(t.interface.sources)}</h2>\n      <ul class="sources">\n        ${liste}\n      </ul>` : ""}${fiche.note ? `\n      <p class="note"><b>${echappe(t.interface.arbitrage)}</b>${echappe(fiche.note)}</p>` : ""}
    </div>
  </article>
</main>

<script src="/audience.js" defer></script>
</html>
`;
}

const [dist] = process.argv.slice(2);
if (!dist) {
  console.error("usage : node site/fiches.mjs <dist>");
  process.exit(2);
}
const textes = lire("textes.json");
const { concepts } = lire("concepts.json");
const source = contenusEn(LANGUE_SOURCE);
const tamid = lire("parcours.json").parcours.find(({ id }) => id === "tamid");
const services = avecLeurStation(lire("journee.json").services, tamid.stations);

const servicesDe = (id) => services.filter((service) => service.concept === id || (joue(service, id) && !service.autour?.includes(id)));

// Ce que la journée joue de bout en bout n'a pas de vue à lui : la visite ouvre son service, la fiche en prend l'image.
function imageDe(id) {
  const service = services.find((service) => joue(service, id));
  const aLui = `/images/fiches/${id}.jpg`;
  return existsSync(new URL(`.${aLui}`, import.meta.url)) || !service ? imageOuPartage(aLui) : imageOuPartage(`/images/services/${service.id}.jpg`);
}

const fiches = Object.fromEntries(Object.keys(PAGES).map((code) => [code, fichesEn(code, concepts, source)]));
const ids = [...fiches[LANGUE_SOURCE].keys()];
for (const id of ids) {
  const image = imageDe(id), sesServices = servicesDe(id);
  ecrireDansChaqueLangue(dist, pageDe(id), (code) => page(code, { fiche: fiches[code].get(id), image, services: sesServices, textes }));
}
writeFileSync(join(dist, "sitemap-fiches.xml"), planDuSite(ids.map(pageDe)));
console.log(`${ids.length} fiches × ${Object.keys(PAGES).length} langues dans ${dist}`);
