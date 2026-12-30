// Quel geste du service se fait à cette heure. L'heure et les fiches suffisent à le dire : un téléphone sans figurants, ou qui les attend encore, l'annonce comme les autres.
import { etapeA, instantDuClip } from "./avodot.js";

const HEURE_POSEE = 0.4;           // s : le curseur qui traverse la journée n'annonce pas tout ce qu'il survole

/** `changerDeGeste(geste)` quand un autre commence, et de nouveau après un saut, fût-ce le même. */
export function gestesDuJour({ fiches, changerDeGeste }) {
  let service = null, geste = null, posee = Infinity;

  return {
    sauter() {
      geste = null;
      posee = 0;
    },
    suivre(dt, leService, part) {
      posee += dt;
      // Deux services jouent parfois la même avoda : le geste y est le même, et pourtant il commence.
      if (leService !== service) [service, geste] = [leService, null];
      if (!service?.avoda || posee < HEURE_POSEE) return;
      const fiche = fiches[service.avoda];
      const voulu = etapeA(fiche, instantDuClip(service, part, fiche), service);
      if (voulu && voulu !== geste) changerDeGeste(geste = voulu);
    },
  };
}
