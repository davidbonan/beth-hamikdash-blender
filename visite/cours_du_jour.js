// L'heure passe d'elle-même. Elle s'arrête quand on le demande, ou tant que `retenue()` dit qu'autre chose tient l'heure.
import { lireRetenu, retenir } from "./memoire.js";

const MEMOIRE = "visite.heure";
const ARRETEE = "arretee";

/** `passerA(heure)` à chaque image, `changerDeService(service)` quand un autre commence, ou null quand plus rien ne se fait. */
export function coursDuJour({ journee, depart, retenue, passerA, changerDeService }) {
  let heure = depart, service, passe = lireRetenu(MEMOIRE) !== ARRETEE;

  function annoncerLeService() {
    const present = journee.serviceA(heure);
    if (present === service) return;
    service = present;
    changerDeService(service);
  }

  return {
    get heure() { return heure; },
    get service() { return service ?? null; },
    get passe() { return passe; },
    get part() { return service ? journee.partFaite(service, heure) : 0; },
    laisserPasser(voulu) {
      passe = voulu;
      retenir(MEMOIRE, voulu ? "passe" : ARRETEE);
    },
    mettreA(voulue) {
      heure = voulue;
      annoncerLeService();
    },
    suivre(secondes) {
      if (!passe || retenue()) return;
      heure = journee.plusTard(heure, secondes);
      passerA(heure);
      annoncerLeService();
    },
  };
}
