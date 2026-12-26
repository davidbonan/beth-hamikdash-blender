// Le curseur de l'heure : le bouton de la barre le déroule, le glisser fait tourner le ciel.
import { langue, suivreLangue, titrer } from "./langue.js";

const MINUTES_PAR_JOUR = 24 * 60;
const bouton = document.querySelector("#moment");
const fenetre = document.querySelector("#heure-choix");
const curseur = fenetre.querySelector("input");
const lecture = fenetre.querySelector(".lecture");

const lireLHeure = (heure) => new Intl.DateTimeFormat(langue(), { hour: "numeric", minute: "2-digit", timeZone: "UTC" })
  .format(Date.UTC(2000, 0, 1, 0, Math.round(heure * 60) % MINUTES_PAR_JOUR));
const soleilLeve = (heure) => heure >= 6 && heure < 18;

/** `glisser(heure)` à chaque cran, `lacher(heure)` quand le doigt quitte le curseur. */
export function curseurDeLHeure({ glisser, lacher }) {
  let heureMontree = 0;

  function montrer(heure) {
    heureMontree = heure;
    curseur.value = String(Math.round(heure * 60) % MINUTES_PAR_JOUR);
    lecture.textContent = lireLHeure(heure);
    curseur.setAttribute("aria-valuetext", lecture.textContent);
    bouton.querySelector("use").setAttribute("href", soleilLeve(heure) ? "#icone-soleil" : "#icone-lune");
    titrer(bouton, "heure");
  }

  // Sous le bouton ; sur un téléphone, le menu « ⋯ » qui le porte se replie : la fenêtre reste sous la barre.
  function placer() {
    const cadre = bouton.getBoundingClientRect();
    fenetre.style.setProperty("--heure-haut", `${document.querySelector("#barre").getBoundingClientRect().bottom + 6}px`);
    fenetre.style.setProperty("--heure-ancre", `${document.dir === "rtl" ? innerWidth - cadre.right : cadre.left}px`);
  }

  function ouvrir() {
    placer();
    fenetre.hidden = false;
    bouton.setAttribute("aria-expanded", "true");
    curseur.focus();
  }

  function fermer() {
    fenetre.hidden = true;
    bouton.setAttribute("aria-expanded", "false");
  }

  const heureDuCurseur = () => Number(curseur.value) / 60;
  bouton.onclick = (e) => { e.currentTarget.blur(); if (fenetre.hidden) ouvrir(); else fermer(); };
  curseur.oninput = () => { montrer(heureDuCurseur()); glisser(heureDuCurseur()); };
  curseur.onchange = () => lacher(heureDuCurseur());
  addEventListener("pointerdown", (e) => { if (!e.target.closest?.("#heure-choix, #moment")) fermer(); });
  addEventListener("keydown", (e) => { if (e.key === "Escape") fermer(); });
  addEventListener("resize", fermer);
  suivreLangue(() => montrer(heureMontree));

  return { montrer };
}
