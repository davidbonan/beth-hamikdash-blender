// Le fil de la page : le rendre au navigateur entre deux tranches de calcul, ou le temps qu'il peigne une image.
export const rendreLaMain = () => new Promise((reprise) => {
  const canal = new MessageChannel();
  canal.port1.onmessage = () => reprise();
  canal.port2.postMessage(null);
});
// Sans cette image, ce qu'on vient d'afficher ne se peignait jamais ; un onglet caché n'en donne aucune, d'où le délai.
export const laisserPeindre = () => new Promise((suite) => {
  requestAnimationFrame(() => setTimeout(suite));
  setTimeout(suite, 200);
});

// Sous le voile rien ne bouge : de grosses tranches s'enchaînent. Visite ouverte, chaque image n'en donne qu'une, juste après s'être peinte :
// enchaînées, celles de la ville laissaient trois images par seconde à un iPhone.
const SOUS_LE_VOILE = { ceder: rendreLaMain, tranche: 30 }, VISITE_OUVERTE = { ceder: laisserPeindre, tranche: 6 };      // ms
let regime = SOUS_LE_VOILE;
export const partagerChaqueImage = () => { regime = VISITE_OUVERTE; };
export const ceder = () => regime.ceder();

// Tout ce qui se prépare se partage la même tranche, à tour de rôle : chacun la sienne, trois chargements figeaient ce qu'un seul laissait passer.
const travaux = [];
function avancer({ pas, finir, echouer }) {
  try {
    const { done, value } = pas.next();
    if (!done) return true;
    finir(value);
  } catch (echec) {
    echouer(echec);
  }
  return false;
}
async function menerLesTravaux() {
  while (travaux.length) {
    await ceder();
    const fin = performance.now() + regime.tranche;
    while (travaux.length && performance.now() < fin) if (!avancer(travaux[0])) travaux.shift();
    if (travaux.length > 1) travaux.push(travaux.shift());
  }
}

/** Mène un générateur jusqu'au bout sans figer la page et rend ce qu'il rend : chacun de ses `yield` est un endroit où l'image peut passer. */
export const auFilDesImages = (pas) => new Promise((finir, echouer) => {
  travaux.push({ pas, finir, echouer });
  if (travaux.length === 1) menerLesTravaux();
});

export const parTranches = (elements, traiter) => auFilDesImages((function* () {
  for (const element of elements) {
    traiter(element);
    yield;
  }
})());
