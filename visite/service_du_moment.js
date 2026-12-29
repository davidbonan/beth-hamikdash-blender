// Le service qui se fait : son nom et sa source paraissent sous la barre quand il commence, puis s'effacent ; la fenêtre de l'heure les garde.
import { ecrire, langue, libelle, suivreLangue } from "./langue.js";

const SECONDES_A_LIRE = 14;
const marque = document.querySelector("#service");
const detail = document.querySelector("#heure-choix .service");
const dans = (racine) => Object.fromEntries(["titre", "source", "geste", "texte", "aller"].map((nom) => [nom, racine.querySelector(`.${nom}`)]));
const MARQUE = dans(marque), DETAIL = dans(detail);

/** `rejoindre(service)` : le visiteur demande à y aller. */
export function serviceDuMoment({ rejoindre }) {
  let present = null, geste = null, extinction = 0;

  const traduit = (champ) => champ[langue()] ?? champ.fr;
  const sourceDe = ({ source: { oeuvre, ref } }) => `${libelle("oeuvres", oeuvre) ?? oeuvre} ${ref}`;

  function ecrireLeService() {
    detail.classList.toggle("entre-deux", !present);
    if (!present) return ecrire(DETAIL.titre, "service_aucun");
    for (const champs of [MARQUE, DETAIL]) {
      delete champs.titre.dataset.texte;
      champs.titre.textContent = traduit(present.titre);
      champs.source.textContent = sourceDe(geste ?? present);
      champs.geste.textContent = geste ? traduit(geste.texte) : "";
    }
    DETAIL.texte.textContent = traduit(present.texte);
  }

  // Masquée par les premiers pas, une fenêtre ou un parcours, personne ne l'a encore lue : son temps ne court pas.
  function estLisible() {
    const { visibility, display } = getComputedStyle(marque);
    return visibility === "visible" && display !== "none";
  }

  function taire() {
    clearInterval(extinction);
    marque.classList.remove("vue");
  }

  function annoncer() {
    clearInterval(extinction);
    marque.classList.add("vue");
    let restantes = SECONDES_A_LIRE;
    extinction = setInterval(() => { if (estLisible() && --restantes === 0) taire(); }, 1000);
  }

  // Chaque geste d'une avoda se dit quand il commence, avec la source qui le demande.
  function montrerLeGeste(etape) {
    geste = etape;
    if (!present) return;
    ecrireLeService();
    if (geste) annoncer();
  }

  function montrer(service) {
    present = service;
    geste = null;
    ecrireLeService();
    if (service) annoncer(); else taire();
  }

  for (const { aller } of [MARQUE, DETAIL]) aller.onclick = (e) => {
    e.currentTarget.blur();
    taire();
    if (present) rejoindre(present);
  };
  suivreLangue(ecrireLeService);
  ecrireLeService();

  return { montrer, montrerLeGeste, taire };
}
