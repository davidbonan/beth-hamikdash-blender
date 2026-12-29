// Le jour et la nuit n'allument pas les mêmes lampes : chaque matière a un nuanceur pour l'un et pour l'autre. Celui qu'on ne voit pas
// se prépare d'avance, par lots, quand rien ne bouge ; demandé trop tôt, l'image garde la dernière lumière prête et l'heure file ensuite.
import { heureDu } from "./ciel.js";

const CALME_MS = 1200, ENTRE_DEUX_LOTS_MS = 60;
const GLISSE_MS = 2500;
const UNE_MINUTE = 1 / 60;
// Douze moitiés d'un jour : vingt secondes près.
const MOITIES = 12;

const patienter = (ms) => new Promise((attendu) => setTimeout(attendu, ms));
const uneImage = () => new Promise(requestAnimationFrame);
const enDouceur = (part) => part * part * (3 - 2 * part);

/** `immobileDepuis()` en millisecondes ; `attendre(vrai)` quand l'heure demandée se fait attendre, `arriver()` quand l'image l'a rejointe. */
export function changementDeLampes({ rendu, eclairage, immobileDepuis, attendre, arriver }) {
  let voulu = null, passage = null, lotEnCours = null, preparation = null;

  const preparerUnLot = () => (lotEnCours ??= rendu.amorcerLaSuite().finally(() => { lotEnCours = null; }));
  const resteAPreparer = () => rendu.suite > 0 || lotEnCours !== null;
  const seFaitAttendre = (moment) => resteAPreparer() && eclairage.changeDeLampes(moment);

  async function preparerAuCalme() {
    for (;;) {
      const auCalme = rendu.suite > 0 && !document.hidden && immobileDepuis() > CALME_MS;
      if (auCalme) await preparerUnLot();
      await patienter(auCalme ? ENTRE_DEUX_LOTS_MS : CALME_MS);
    }
  }

  // En allant vers `moment`, la dernière heure que les lampes d'à présent éclairent encore.
  function dernierePrete(moment) {
    let prete = heureDu(eclairage.moment), autre = heureDu(moment);
    for (let i = 0; i < MOITIES; i++) {
      const milieu = (prete + autre) / 2;
      if (eclairage.changeDeLampes(milieu)) autre = milieu;
      else prete = milieu;
    }
    return prete;
  }

  async function preparerCeQuOnAttend() {
    while (voulu !== null && resteAPreparer()) {
      if (!document.hidden) await preparerUnLot();
      await uneImage();
    }
  }

  // Au départ l'astre n'éclaire presque plus : ses ombres prennent déjà leur place d'arrivée, et montent avec lui.
  async function glisser() {
    if (voulu !== null) eclairage.porterLesOmbresDe(voulu);
    const depart = heureDu(eclairage.moment), debut = performance.now();
    while (voulu !== null) {
      const part = Math.min((performance.now() - debut) / GLISSE_MS, 1);
      if (part === 1) return rejoindre(voulu);
      eclairage.teinter(depart + (heureDu(voulu) - depart) * enDouceur(part));
      await uneImage();
    }
  }

  function rejoindre(moment) {
    voulu = null;
    attendre(false);
    eclairage.passerAu(moment);
    arriver();
  }

  function passerAu(moment) {
    if (!seFaitAttendre(moment)) {
      if (voulu !== null) attendre(false);
      voulu = null;
      eclairage.passerAu(moment);
      return;
    }
    voulu = moment;
    attendre(true);
    const heure = dernierePrete(moment);
    if (Math.abs(heure - heureDu(eclairage.moment)) > UNE_MINUTE) eclairage.passerAu(heure);
    passage ??= preparerCeQuOnAttend().then(glisser).finally(() => { passage = null; });
  }

  return {
    passerAu, seFaitAttendre,
    preparer() { preparation ??= preparerAuCalme(); },
    get enPassage() { return voulu !== null; },
  };
}
