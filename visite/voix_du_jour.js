// La voix de la journée : écoutée, elle dit chaque geste quand il commence, et finit sa phrase avant de passer au suivant.
import { langue, suivreLangue } from "./langue.js";

// Safari ne laisse parler qu'un lecteur mis en route sous le doigt, fût-ce sur du silence.
const SILENCE = "data:audio/wav;base64,UklGRiwAAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQgAAACAgICAgICAgA==";

/** `enregistrements` : par langue, l'empreinte de chaque phrase dite ; `fiches` : les avodot et leurs gestes. */
export function voixDuJour({ enregistrements, fiches }) {
  const lecteur = new Audio();
  const dites = new Set();
  let ecoutee = false, parle = false, service = null, phrase = null;

  // Une avoda qui se reprend rejoue ses gestes : chacun ne se dit qu'une fois par service.
  const phraseDe = (geste) => (geste ? `${service.avoda}_${fiches[service.avoda].etapes.indexOf(geste)}` : service.id);

  async function lire(adresse) {
    parle = true;
    lecteur.src = adresse;
    try {
      await lecteur.play();
    } catch (echec) {
      if (echec.name === "AbortError") return;
      parle = false;
      console.warn("voix", adresse.slice(0, 60), echec);
    }
  }

  function direLaPhrase() {
    const empreinte = enregistrements[langue()]?.[phrase];
    if (!ecoutee || !empreinte || dites.has(phrase)) return;
    dites.add(phrase);
    lire(`./voix/${langue()}/${phrase}.mp3?v=${empreinte}`);
  }

  function couper() {
    lecteur.pause();
    parle = false;
  }

  lecteur.onended = () => {
    parle = false;
    direLaPhrase();
  };
  suivreLangue(() => {
    couper();
    dites.clear();
    direLaPhrase();
  });

  return {
    get existe() { return Object.keys(enregistrements[langue()] ?? {}).length > 0; },
    get ecoutee() { return ecoutee; },
    couper,
    ecouter(voulu) {
      ecoutee = voulu;
      if (!voulu) return couper();
      dites.clear();
      direLaPhrase();
      if (!parle) lire(SILENCE);
    },
    dire(leService, geste) {
      if (leService !== service) dites.clear();
      service = leService;
      phrase = service && phraseDe(geste);
      if (!parle) direLaPhrase();
    },
  };
}
