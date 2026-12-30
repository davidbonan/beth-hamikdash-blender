// La journée sous le doigt : une case par service, aussi large pour les deux minutes de « Barkaï ! » que pour la nuit entière. À l'échelle des heures, vingt et un services tenaient dans la largeur d'un pouce.
import { langue } from "./langue.js";

const ARRET_MS = 160;
const frise = document.querySelector("#heure-choix .avodot");
const sansElan = matchMedia("(prefers-reduced-motion: reduce)");

const milieuDe = (element) => { const { left, width } = element.getBoundingClientRect(); return left + width / 2; };
const ecartAuMilieu = (element) => milieuDe(element) - milieuDe(frise);

/** `annoncer(heure)` à chaque service qui passe au milieu, `choisir(heure)` quand la frise s'y arrête. */
export function friseDuJour({ journee, lireLHeure, annoncer, choisir }) {
  const services = journee.desLAube;
  let auMilieu = -1, sousLeDoigt = false, defile = false, arret = 0;

  const cases = services.map((service) => {
    const bouton = document.createElement("button");
    bouton.type = "button";
    bouton.style.setProperty("--debut", service.debut);
    bouton.append(...["quand", "nom"].map((classe) => Object.assign(document.createElement("span"), { className: classe })));
    bouton.onclick = () => choisir(journee.entreeDans(service));
    return bouton;
  });
  frise.append(...cases);

  function ecrire() {
    cases.forEach((bouton, rang) => {
      const { debut, titre } = services[rang];
      bouton.querySelector(".quand").textContent = lireLHeure(debut);
      bouton.querySelector(".nom").textContent = titre[langue()] ?? titre.fr;
    });
  }

  // Une seule case s'atteint au clavier, celle du milieu : trente-quatre arrêts barreraient la route au récit.
  const marquer = (courant) => cases.forEach((bouton, rang) => {
    bouton.toggleAttribute("aria-current", rang === courant);
    bouton.tabIndex = rang === auMilieu ? 0 : -1;
  });

  function centrer(behavior) {
    sousLeDoigt = false;
    frise.scrollBy({ left: ecartAuMilieu(cases[auMilieu]), behavior: sansElan.matches ? "auto" : behavior });
  }

  function suivre(heure) {
    if (defile) return;
    const present = journee.serviceA(heure);
    const rang = services.indexOf(present ?? journee.dernierCommence(heure));
    const change = rang !== auMilieu;
    auMilieu = rang;
    marquer(present ? rang : -1);
    if (change) centrer("smooth");
  }

  function tenir(voulu) {
    defile = voulu;
    frise.closest("#heure-choix").classList.toggle("defile", voulu);
  }

  function arreter() {
    if (!defile) return;
    tenir(false);
    choisir(journee.entreeDans(services[auMilieu]));
  }

  // Seul le doigt choisit : une frise que l'heure fait avancer défile aussi.
  for (const geste of ["touchstart", "touchmove", "wheel"]) frise.addEventListener(geste, () => { sousLeDoigt = true; }, { passive: true });
  frise.addEventListener("scroll", () => {
    if (!sousLeDoigt) return;
    tenir(true);
    clearTimeout(arret);
    // Safari n'a dit la fin d'un défilement que tard : sans elle, le silence en tient lieu.
    if (!("onscrollend" in window)) arret = setTimeout(arreter, ARRET_MS);
    const ecarts = cases.map((bouton) => Math.abs(ecartAuMilieu(bouton)));
    const rang = ecarts.indexOf(Math.min(...ecarts));
    if (rang === auMilieu) return;
    auMilieu = rang;
    marquer(rang);
    annoncer(journee.entreeDans(services[rang]));
  }, { passive: true });
  frise.addEventListener("scrollend", arreter);
  frise.addEventListener("keydown", (e) => {
    const sens = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!sens) return;
    e.preventDefault();
    const pas = document.dir === "rtl" ? -sens : sens;
    const voisin = (auMilieu + pas + services.length) % services.length;
    choisir(journee.entreeDans(services[voisin]));
    cases[voisin].focus({ preventScroll: true });
  });

  return { ecrire, suivre, recentrer: () => centrer("auto"), get defile() { return defile; } };
}
