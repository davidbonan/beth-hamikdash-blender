// La voix de la journée : écoutée, elle dit chaque geste quand il commence, et finit sa phrase avant de passer au suivant.
import { langue, suivreLangue } from "./langue.js";

// Safari ne laisse parler qu'un lecteur mis en route sous le doigt, fût-ce sur du silence.
const SILENCE = "data:audio/wav;base64,UklGRiwAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQgAAACAgICAgICAgA==";

const PATIENCE_MS = 8000;           // aucune phrase ne déborde autant sur le geste suivant : au-delà, c'est le réseau qui cale

/** `enregistrements` : par langue, l'empreinte de chaque phrase dite ; `fiches` : les avodot et leurs gestes. */
export function voixDuJour({ enregistrements, fiches }) {
  const lecteur = new Audio();
  const dites = new Set();
  let ecoutee = false, parle = false, service = null, phrase = null, enAttente = null, patience = 0;

  // Une avoda qui se reprend rejoue ses gestes : chacun ne se dit qu'une fois par service.
  const phraseDe = (geste) => (geste ? `${service.avoda}_${fiches[service.avoda].etapes.indexOf(geste)}` : service.id);

  function laisserPasserLaSuite() {
    clearTimeout(patience);
    patience = 0;
    const suite = enAttente;
    enAttente = null;
    suite?.();
  }

  function finir() {
    parle = false;
    laisserPasserLaSuite();
    direLaPhrase();
  }

  async function lire(adresse) {
    parle = true;
    lecteur.src = adresse;
    try {
      await lecteur.play();
    } catch (echec) {
      if (echec.name === "AbortError") return;
      console.warn("voix", adresse.slice(0, 60), echec);
      parle = false;
      laisserPasserLaSuite();
    }
  }

  function direLaPhrase() {
    const empreinte = enregistrements[langue()]?.[phrase];
    if (!ecoutee || !empreinte || dites.has(phrase)) return;
    dites.add(phrase);
    lire(`./voix/${langue()}/${phrase}.mp3?v=${empreinte}`);
  }

  function couper() {
    parle = false;
    lecteur.pause();
    dites.clear();
    laisserPasserLaSuite();
  }

  lecteur.onended = finir;
  // Un appel, l'écran qui se verrouille, le réseau qui tombe : la phrase ne finira pas, la suivante se dira.
  lecteur.onpause = () => { if (parle && lecteur.paused && !lecteur.ended) finir(); };
  lecteur.onerror = () => { if (parle) finir(); };
  suivreLangue(() => {
    couper();
    direLaPhrase();
  });

  return {
    get existe() { return Object.keys(enregistrements[langue()] ?? {}).length > 0; },
    get ecoutee() { return ecoutee; },
    couper,
    ecouter(voulu) {
      ecoutee = voulu;
      couper();
      if (!voulu) return;
      direLaPhrase();
      if (!parle) lire(SILENCE);
    },
    /** `aSonTour()` : tout de suite, ou quand la phrase en cours est finie. */
    dire({ service: leService, geste, aSonTour }) {
      if (leService !== service) dites.clear();
      service = leService;
      phrase = service && phraseDe(geste);
      enAttente = aSonTour;
      if (parle) { patience ||= setTimeout(finir, PATIENCE_MS); return; }
      laisserPasserLaSuite();
      direLaPhrase();
    },
  };
}
