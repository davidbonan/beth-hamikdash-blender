// La journée du Temple : quel service se fait à quelle heure, et combien de secondes il prend à qui la regarde passer.
// L'ordre est celui de Tamid et du Rambam (Temidin 6), les heures sont celles de l'équinoxe ; sauf là où une source la dit, l'heure d'un service est un CHOIX.
const TOUR = 24;
const depuis = (debut, heure) => (heure - debut + TOUR) % TOUR;
const dureeDe = ({ debut, fin }) => depuis(debut, fin);

export function journeeDuTemple({ secondesParHeure, services }) {
  const serviceA = (heure) => services.find((service) => depuis(service.debut, heure) < dureeDe(service)) ?? null;
  const partFaite = (service, heure) => depuis(service.debut, heure) / dureeDe(service);

  const lePlusProche = (parmi, ecart) => parmi.reduce((a, b) => (ecart(b) < ecart(a) ? b : a), parmi[0]);
  const dernierCommence = (heure) => lePlusProche(services, ({ debut }) => depuis(debut, heure));
  // Celui qui commence à l'instant est à un tour d'ici : il n'est ni le prochain ni le précédent.
  const prochain = (parmi, heure) => lePlusProche(parmi, ({ debut }) => depuis(heure, debut) || TOUR);
  const precedent = (heure) => lePlusProche(services, ({ debut }) => depuis(debut, heure) || TOUR);
  const jouees = services.filter(({ avoda }) => avoda);
  const aube = services.find(({ debut, fin }) => fin < debut)?.fin ?? 0;
  const desLAube = [...services].sort((a, b) => depuis(aube, a.debut) - depuis(aube, b.debut));

  // Vingt minutes de service demandent une minute à voir : l'heure ralentit quand on sert, et court entre deux.
  function heuresParSeconde(heure) {
    const service = serviceA(heure);
    return service ? dureeDe(service) / service.secondes : 1 / secondesParHeure;
  }

  const plusTard = (heure, secondes) => (heure + secondes * heuresParSeconde(heure)) % TOUR;
  // Une seconde après son début : à l'instant même, personne n'y est encore entré.
  const entreeDans = ({ debut }) => plusTard(debut, 1);

  return {
    services, desLAube, serviceA, dernierCommence, partFaite, plusTard, entreeDans,
    heureDuSuivant: (heure) => entreeDans(prochain(services, heure)),
    heureDuPrecedent: (heure) => entreeDans(precedent(serviceA(heure)?.debut ?? heure)),
    prochaineAvoda: (heure) => prochain(jouees, heure)?.avoda ?? null,
  };
}

/** Un service qui a sa station dans le parcours du tamid lui prend son titre, son texte, sa source et l'endroit d'où on le voit. */
export const avecLeurStation = (services, stations) => services.map((service) =>
  (service.station ? { ...stations.find(({ id }) => id === service.station), ...service } : service));

/** Le service fait-il paraître cet élément, par un figurant ou par ce qu'il `montre` ? */
export const joue = ({ figurants, montre = [] }, id) => montre.includes(id) || figurants.some((nom) => nom === id || nom.replace(/_\d+$/, "") === id);
