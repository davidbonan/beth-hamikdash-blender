#!/usr/bin/env node
/**
 * Écrit la journée du Temple, heure par heure, dans les trois langues : /journee/, /en/journee/, /he/journee/.
 *
 *     node site/journee.mjs dist
 *
 * Les services, leurs heures et leurs textes sont ceux que la visite joue (visite/journee.json) ;
 * chacun ouvre la visite à son heure, `?service=<id>`.
 */
import { avecLeurStation } from "../visite/journee.js";
import { adresse, barre, echappe, ecrireDansChaqueLangue, imageOuPartage, insecables, lire, lireLHeure, reference, tete } from "./gabarit.mjs";

const PAGE = "journee/";

// Une partie court jusqu'au début de la suivante ; `ciel` est la couleur de son fil.
const PARTIES = [
  { id: "avant-l-aube", debut: 4, ciel: "#4a5487", fr: "Avant l'aube", en: "Before dawn", he: "לפני עלות השחר" },
  { id: "matin", debut: 5.165, ciel: "#d08a4e", fr: "Le tamid du matin", en: "The morning tamid", he: "תמיד של שחר" },
  { id: "jour", debut: 9, ciel: "#f3e3b8", fr: "Entre les deux temidin", en: "Between the two temidin", he: "בין שני התמידים" },
  { id: "apres-midi", debut: 14.5, ciel: "#d8a552", fr: "Le tamid de l'après-midi", en: "The afternoon tamid", he: "תמיד של בין הערביים" },
  { id: "nuit", debut: 17, ciel: "#4a5487", fr: "La nuit", en: "The night", he: "הלילה" },
];

const TEXTES = {
  fr: insecables({
    titre: "La journée du Temple, heure par heure",
    intro: "Du premier tirage au sort, avant l'aube, à la garde de nuit : ce que les cohanim et les Léviim font un jour ordinaire, dans l'ordre de la Mishna Tamid. Dans la visite, l'heure avance d'elle-même et chaque service se joue de bout en bout.",
    heures: "Les heures sont celles de l'équinoxe, quand le jour en a douze. L'ordre suit Tamid et le Rambam (Temidin 6) ; l'heure d'un service est un choix de la visite, sauf là où une source la donne.",
    entrer: "Entrer dans la visite", voir: "Y assister", parties: "Les parties du jour",
  }),
  en: {
    titre: "A day in the Temple, hour by hour",
    intro: "From the first lottery, before dawn, to the night watch: what the kohanim and the Leviim do on an ordinary day, in the order of Mishnah Tamid. In the tour, the hours pass on their own and each service is played from beginning to end.",
    heures: "The hours are those of the equinox, when the day has twelve. The order follows Tamid and the Rambam (Temidin 6); the hour of a service is the tour's choice, except where a source gives it.",
    entrer: "Enter the tour", voir: "Watch it", parties: "Parts of the day",
  },
  he: {
    titre: "יום במקדש, שעה אחר שעה",
    intro: "מן הפיס הראשון, לפני עלות השחר, ועד משמרות הלילה: מה עושים הכהנים והלויים ביום רגיל, כסדר משנה תמיד. בסיור השעות עוברות מאליהן, וכל עבודה נעשית מתחילתה ועד סופה.",
    heures: "השעות הן של יום השוויון, שבו שתים עשרה שעות ביום. הסדר הוא כסדר תמיד והרמב״ם (תמידין ו); שעתה של כל עבודה היא בחירת הסיור, אלא אם כן נתן אותה מקור.",
    entrer: "כניסה לסיור", voir: "לצפות בסיור", parties: "חלקי היום",
  },
};

const enPage = (textes) => ({ ...textes, fr: insecables(textes.fr) });
const tamid = lire("parcours.json").parcours.find(({ id }) => id === "tamid");
const services = avecLeurStation(lire("journee.json").services, tamid.stations).sort((a, b) => a.debut - b.debut)
  .map((service) => ({ ...service, titre: enPage(service.titre), texte: enPage(service.texte) }));
const textes = lire("textes.json");

const servicesDe = (rang) => services.filter(({ debut }) => debut >= PARTIES[rang].debut && debut < (PARTIES[rang + 1]?.debut ?? Infinity));

function service(code, { id, debut, titre, texte, source }) {
  const visite = `/visite/?service=${id}&amp;lang=${code}`;
  return `
      <li id="${id}" class="service">
        <p class="heure">${lireLHeure(code, debut)}</p>
        <a class="image" href="${visite}" tabindex="-1" aria-hidden="true"><img src="${imageOuPartage(`/images/services/${id}.jpg`)}" width="1200" height="630" alt="" loading="lazy" decoding="async"></a>
        <div class="recit">
          <h3>${echappe(titre[code])}</h3>
          <p>${echappe(texte[code])}</p>
          <p class="source">${reference(source, textes[code].oeuvres)}</p>
          <a class="entrer-ici" href="${visite}">${echappe(TEXTES[code].voir)}</a>
        </div>
      </li>`;
}

const partie = (code, { id, ciel, ...noms }, rang) => `
  <section class="partie" id="${id}" style="--ciel: ${ciel}" aria-labelledby="${id}-titre">
    <h2 id="${id}-titre">${echappe(noms[code])}</h2>
    <ol>${servicesDe(rang).map((s) => service(code, s)).join("")}
    </ol>
  </section>`;

function page(code) {
  const t = TEXTES[code], { sens } = textes[code];
  return `${tete({ code, sens, page: PAGE, titre: `${t.titre} · Beit HaMikdach`, titrePartage: t.titre, description: t.intro, image: imageOuPartage("/images/services/leviim.jpg"), type: "article", feuille: "/journee.css" })}

<main class="journee">
  ${barre({ code, page: PAGE, textes })}
  <header>
    <h1>${echappe(t.titre)}</h1>
    <p class="intro">${echappe(t.intro)}</p>
    <p class="action"><a class="entrer" href="/visite/?lang=${code}">${echappe(t.entrer)}</a></p>
    <nav class="parties" aria-label="${echappe(t.parties)}">${PARTIES.map((p) => `<a href="#${p.id}" style="--ciel: ${p.ciel}"><span class="heure">${lireLHeure(code, p.debut)}</span>${echappe(p[code])}</a>`).join("")}</nav>
  </header>${PARTIES.map((p, rang) => partie(code, p, rang)).join("")}
  <p class="heures">${echappe(t.heures)}</p>
</main>

<script src="/audience.js" defer></script>
</html>
`;
}

const [dist] = process.argv.slice(2);
if (!dist) {
  console.error("usage : node site/journee.mjs <dist>");
  process.exit(2);
}
ecrireDansChaqueLangue(dist, PAGE, page);
console.log(`${services.length} services sur ${adresse("fr", PAGE)}, dans ${dist}`);
