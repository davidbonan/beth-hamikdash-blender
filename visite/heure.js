// Le curseur de l'heure : le bouton de la barre le déroule, le glisser fait tourner le ciel, et la journée passe d'elle-même tant qu'on ne l'arrête pas.
import { friseDuJour } from "./frise_du_jour.js";
import { langue, suivreLangue, titrer } from "./langue.js";

const MINUTES_PAR_JOUR = 24 * 60;
const bouton = document.querySelector("#moment");
const lectureCourte = bouton.querySelector(".lecture");
const fenetre = document.querySelector("#heure-choix");
const curseur = fenetre.querySelector("input");
const lecture = fenetre.querySelector(".lecture");
const passer = fenetre.querySelector(".passer");
const precedent = fenetre.querySelector(".precedent"), suivant = fenetre.querySelector(".suivant");

const lireLHeure = (heure) => new Intl.DateTimeFormat(langue(), { hour: "numeric", minute: "2-digit", timeZone: "UTC" })
  .format(Date.UTC(2000, 0, 1, 0, Math.round(heure * 60) % MINUTES_PAR_JOUR));
const soleilLeve = (heure) => heure >= 6 && heure < 18;

/** `glisser(heure)` à chaque cran, `lacher(heure)` quand le doigt quitte le curseur ; `laisserPasser(voulu)`, nul là où la journée ne passe pas ; `journee` dit l'heure des services voisins. */
export function curseurDeLHeure({ glisser, lacher, laisserPasser, journee }) {
  let heureMontree = 0, minuteMontree = null, tenu = false, passe = false;
  const frise = friseDuJour({ journee, lireLHeure, annoncer: montrer, choisir: allerA });

  function ecrireLHeure() {
    curseur.value = String(minuteMontree);
    lecture.textContent = lectureCourte.textContent = lireLHeure(heureMontree);
    curseur.setAttribute("aria-valuetext", lecture.textContent);
    bouton.querySelector("use").setAttribute("href", soleilLeve(heureMontree) ? "#icone-soleil" : "#icone-lune");
    titrer(bouton, "heure");
  }

  function montrer(heure) {
    const minute = Math.round(heure * 60) % MINUTES_PAR_JOUR;
    heureMontree = heure;
    if (minute === minuteMontree) return;
    minuteMontree = minute;
    ecrireLHeure();
    frise.suivre(heure);
  }

  function montrerLeCours(voulu) {
    passe = voulu;
    passer.setAttribute("aria-pressed", String(passe));
    passer.querySelector("use").setAttribute("href", passe ? "#icone-pause" : "#icone-lecture");
    titrer(passer, passe ? "heure_arretee" : "heure_passe");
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
    frise.recentrer();
    bouton.setAttribute("aria-expanded", "true");
    curseur.focus({ focusVisible: false });
  }

  function fermer() {
    fenetre.hidden = true;
    bouton.setAttribute("aria-expanded", "false");
  }

  const heureDuCurseur = () => Number(curseur.value) / 60;
  bouton.onclick = (e) => { e.currentTarget.blur(); if (fenetre.hidden) ouvrir(); else fermer(); };
  curseur.oninput = () => { tenu = true; montrer(heureDuCurseur()); glisser(heureDuCurseur()); };
  curseur.onchange = () => { tenu = false; lacher(heureDuCurseur()); };
  function allerA(heure) {
    montrer(heure);
    lacher(heure);
  }
  precedent.onclick = () => allerA(journee.heureDuPrecedent(heureMontree));
  suivant.onclick = () => allerA(journee.heureDuSuivant(heureMontree));
  passer.hidden = !laisserPasser;
  passer.onclick = (e) => { e.currentTarget.blur(); montrerLeCours(!passe); laisserPasser(passe); };
  addEventListener("pointerdown", (e) => { if (!e.target.closest?.("#heure-choix, #moment")) fermer(); });
  addEventListener("keydown", (e) => { if (e.key === "Escape") fermer(); });
  addEventListener("resize", fermer);
  frise.ecrire();
  suivreLangue(() => { frise.ecrire(); if (minuteMontree !== null) ecrireLHeure(); montrerLeCours(passe); });

  return { montrer, montrerLeCours, fermer, get tenu() { return tenu || frise.defile; } };
}
