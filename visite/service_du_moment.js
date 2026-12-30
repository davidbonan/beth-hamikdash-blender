// Le service qui se fait : un sous-titre dit chacun de ses gestes quand il commence, puis s'efface ; masqué, il attend le service suivant. La fenêtre de l'heure garde son récit entier.
import { ecrire, langue, libelle, suivreLangue } from "./langue.js";

// Lire en découvrant l'écran : le temps d'apercevoir le sous-titre, puis une lecture lente.
const SECONDES_POUR_LA_VOIR = 8, LETTRES_PAR_SECONDE = 12;
const sousTitre = document.querySelector("#service");
const detail = document.querySelector("#heure-choix .service");

/** `rejoindre(service)` : le visiteur demande à y aller ; `estSurPlace(service)` : il y est déjà ; `voix` : celle qui dit ce que le sous-titre écrit. */
export function serviceDuMoment({ rejoindre, estSurPlace, voix }) {
  let present = null, geste = null, ferme = null, extinction = 0;

  // Un « ; » ou un guillemet ne commence jamais une ligne seul.
  const traduit = (champ) => (champ[langue()] ?? champ.fr).replace(/ (?=[;:!?»])|(?<=«) /g, "\u00a0");
  const sourceDe = ({ source: { oeuvre, ref } }) => `${libelle("oeuvres", oeuvre) ?? oeuvre} ${ref}`;
  const remplir = (racine, champs) => {
    for (const [classe, contenu] of Object.entries(champs)) racine.querySelector(`.${classe}`).textContent = contenu;
  };

  // Un service sans avoda ne se découpe pas en gestes : son récit entier en tient lieu, comme à la voix.
  const ceQuiSeDit = () => (geste ?? (present.avoda ? null : present))?.texte;

  function ecrireLeSousTitre() {
    if (!present) return;
    const dit = ceQuiSeDit();
    remplir(sousTitre, { titre: traduit(present.titre), geste: dit ? traduit(dit) : "" });
  }

  function ecrireLaFenetre() {
    detail.classList.toggle("entre-deux", !present);
    const titre = detail.querySelector(".titre");
    if (!present) return ecrire(titre, "service_aucun");
    delete titre.dataset.texte;
    remplir(detail, { titre: traduit(present.titre), texte: traduit(present.texte), source: sourceDe(present) });
  }

  // Masqué par les premiers pas, une fenêtre ou un parcours, personne ne l'a encore lu : son temps ne court pas.
  function estLisible() {
    const { visibility, display } = getComputedStyle(sousTitre);
    return visibility === "visible" && display !== "none";
  }

  function effacer() {
    clearInterval(extinction);
    sousTitre.classList.remove("vue");
  }

  function annoncer() {
    clearInterval(extinction);
    if (!present || present === ferme) return;
    sousTitre.classList.toggle("sur-place", estSurPlace(present));
    sousTitre.classList.add("vue");
    let restantes = SECONDES_POUR_LA_VOIR + Math.ceil(sousTitre.querySelector(".geste").textContent.length / LETTRES_PAR_SECONDE);
    extinction = setInterval(() => { if (estLisible() && --restantes === 0) effacer(); }, 1000);
  }

  function sousTitrer() {
    ecrireLeSousTitre();
    if (present) annoncer(); else effacer();
  }

  // La voix finit parfois sa phrase après que le geste suivant a commencé : on lit ce qu'on entend.
  const dire = () => voix.dire({ service: present, geste, aSonTour: sousTitrer });

  function montrerLeGeste(etape) {
    geste = etape;
    dire();
  }

  function montrer(service) {
    if (service !== present) ferme = null;
    present = service;
    geste = null;
    ecrireLaFenetre();
    dire();
  }

  function taire() {
    voix.couper();
    voix.dire({ service: null, geste: null, aSonTour: effacer });
  }

  function rouvrir() {
    ferme = null;
    annoncer();
  }

  async function yAller() {
    if (!present) return;
    await rejoindre(present);
    rouvrir();
  }

  function fermer() {
    ferme = present;
    effacer();
  }

  const auClic = (bouton, action) => { bouton.onclick = () => { bouton.blur(); action(); }; };
  for (const racine of [sousTitre, detail]) auClic(racine.querySelector(".aller"), yAller);
  auClic(sousTitre.querySelector(".fermer"), fermer);
  suivreLangue(() => { ecrireLaFenetre(); ecrireLeSousTitre(); });
  ecrireLaFenetre();

  return { montrer, montrerLeGeste, rouvrir, taire };
}
