// Le récit à voix haute : coupé à l'arrivée, un bouton de la barre l'allume pour toute la journée. Un haut-parleur seul promettrait une ambiance : le bouton, ou sa bulle, dit que ce sont les étapes qu'on entendra.
import { ecrire, suivreLangue, titrer } from "./langue.js";
import { lireRetenu, retenir } from "./memoire.js";

const MEMOIRE = "visite.son.invite";
const SECONDES_DE_L_ANNONCE = 7, SECONDES_DE_L_INVITATION = 14;
const bouton = document.querySelector("#son"), mot = bouton.querySelector("span");
const bulle = document.querySelector("#son-bulle");

/** `quandAllume()` : le visiteur vient de demander le récit. Rend `inviter()`, qui le propose une fois à qui ne lit pas le mot du bouton. */
export function boutonDuSon({ voix, quandAllume }) {
  let effacement = 0;

  function montrer() {
    bouton.hidden = !voix.existe;
    bouton.setAttribute("aria-pressed", String(voix.ecoutee));
    bouton.querySelector("use").setAttribute("href", voix.ecoutee ? "#icone-son" : "#icone-son-coupe");
    titrer(bouton, voix.ecoutee ? "son_couper" : "son_allumer");
  }

  function taireLaBulle() {
    clearTimeout(effacement);
    bulle.classList.remove("vue");
  }

  function dire(clef, secondes) {
    clearTimeout(effacement);
    ecrire(bulle, clef);
    const cadre = bouton.getBoundingClientRect();
    bulle.style.setProperty("--son-ancre", `${document.dir === "rtl" ? innerWidth - cadre.right : cadre.left}px`);
    bulle.style.setProperty("--son-fleche", `${(cadre.left + cadre.right) / 2 - bulle.getBoundingClientRect().left}px`);
    bulle.classList.add("vue");
    effacement = setTimeout(taireLaBulle, secondes * 1000);
  }

  function basculer() {
    bouton.blur();
    retenir(MEMOIRE, "vue");
    voix.ecouter(!voix.ecoutee);
    montrer();
    if (!voix.ecoutee) return taireLaBulle();
    dire("son_annonce", SECONDES_DE_L_ANNONCE);
    quandAllume();
  }

  bouton.onclick = basculer;
  // On touche l'invitation autant que le bouton qu'elle montre.
  bulle.onclick = () => { if (voix.ecoutee) taireLaBulle(); else basculer(); };
  suivreLangue(montrer);
  montrer();

  return {
    inviter() {
      const seLitDeLuiMeme = mot.offsetParent !== null;
      if (bouton.offsetParent === null || seLitDeLuiMeme || voix.ecoutee || lireRetenu(MEMOIRE)) return;
      retenir(MEMOIRE, "vue");
      dire("son_invite", SECONDES_DE_L_INVITATION);
    },
  };
}
