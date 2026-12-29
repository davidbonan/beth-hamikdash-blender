// Les sept lampes de la Menora au fil du jour : ce que chaque avoda a trouvé éteint, nettoyé, rallumé.
import { instantDuClip } from "./avodot.js";

const COMBIEN = 7;

/** `allumer(etat)` reçoit, du sud au nord, celles qui brûlent, chaque fois qu'il en change une. */
export function nerotDuJour({ journee, fiches, allumer }) {
  let montrees = "";

  function a(heure) {
    const etat = Array(COMBIEN).fill(true), dernier = journee.dernierCommence(heure), part = journee.partFaite(dernier, heure);
    for (const service of journee.services) {
      const fiche = fiches[service.avoda], t = service === dernier && part < 1 && fiche ? instantDuClip(service, part, fiche) : Infinity;
      for (const [debut, rang, allumee] of fiche?.nerot ?? []) if (debut <= t) etat[rang] = allumee;
      if (service === dernier) return etat;
    }
  }

  // Un parcours guidé montre la Menora allumée : `heure` y est null.
  return function suivre(heure) {
    const etat = heure === null ? Array(COMBIEN).fill(true) : a(heure);
    if (String(etat) === montrees) return;
    montrees = String(etat);
    allumer(etat);
  };
}
