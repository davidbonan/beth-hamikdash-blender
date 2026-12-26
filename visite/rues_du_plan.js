// Les rues de la ville sur le plan : leurs noms couchés le long d'elles, et celle où l'on marche.
import { langue } from "./langue.js";

const SVG = "http://www.w3.org/2000/svg";
const TAILLE_NOM = 12;            // px
const CHASSE = 0.56;              // largeur moyenne d'une lettre, en corps
const AISANCE = 1.15;             // un nom ne va pas d'un bout à l'autre de sa rue
const BORD_DE_LA_RUE = 2.5;       // m : ce qu'on s'écarte d'une rue en y étant encore

const longueurDe = (ligne) => ligne.slice(1).reduce((somme, [x, z], i) => somme + Math.hypot(x - ligne[i][0], z - ligne[i][1]), 0);
// Vide là où personne ne l'a transcrit dans cette langue.
const nomDe = ({ nom }) => nom[langue()];

function auLongDe(ligne, distance) {
  let reste = distance;
  for (let i = 1; i < ligne.length; i++) {
    const [[x0, z0], [x1, z1]] = [ligne[i - 1], ligne[i]];
    const pas = Math.hypot(x1 - x0, z1 - z0);
    if (reste <= pas) return [x0 + ((x1 - x0) * reste) / pas, z0 + ((z1 - z0) * reste) / pas];
    reste -= pas;
  }
  return ligne.at(-1);
}

function distanceALaLigne(ligne, x, z) {
  let mini = Infinity;
  for (let i = 1; i < ligne.length; i++) {
    const [[x0, z0], [x1, z1]] = [ligne[i - 1], ligne[i]];
    const dx = x1 - x0, dz = z1 - z0;
    const t = Math.min(1, Math.max(0, ((x - x0) * dx + (z - z0) * dz) / (dx * dx + dz * dz || 1)));
    mini = Math.min(mini, Math.hypot(x - x0 - t * dx, z - z0 - t * dz));
  }
  return mini;
}

/** Le nom de la rue où tombe ce point, ou `null`. */
export function rueEn(rues, x, z) {
  let plusProche = null, ecart = Infinity;
  for (const rue of rues) {
    if (!nomDe(rue)) continue;
    const portee = rue.largeur / 2 + BORD_DE_LA_RUE;
    const { ligne } = rue;
    if (Math.abs(ligne[0][0] - x) + Math.abs(ligne[0][1] - z) > 2 * (rue.longueur ??= longueurDe(ligne)) + portee) continue;
    const distance = distanceALaLigne(ligne, x, z);
    if (distance < portee && distance < ecart) [plusProche, ecart] = [rue, distance];
  }
  return plusProche && nomDe(plusProche);
}

/** `versCarte` dit ce qui se lit de gauche à droite une fois le nord en haut. */
export function nomsDesRues(rues, versCarte) {
  const calque = document.createElementNS(SVG, "g");
  calque.setAttribute("class", "noms-des-rues");
  const noms = rues.map((rue, rang) => {
    const [debut, fin] = [versCarte(...rue.ligne[0]), versCarte(...rue.ligne.at(-1))];
    const ligne = debut[0] <= fin[0] ? rue.ligne : rue.ligne.toReversed();
    const chemin = document.createElementNS(SVG, "path");
    chemin.id = `rue-${rang}`;
    chemin.setAttribute("d", `M${ligne.map((p) => p.join(" ")).join("L")}`);
    const texte = document.createElementNS(SVG, "text");
    const surLeChemin = document.createElementNS(SVG, "textPath");
    surLeChemin.setAttribute("href", `#${chemin.id}`);
    surLeChemin.setAttribute("startOffset", "50%");
    texte.append(surLeChemin);
    texte.classList.add("tue");
    calque.append(chemin, texte);
    return { rue, ligne, longueur: longueurDe(ligne), texte, surLeChemin };
  });

  function nommer() {
    for (const { rue, surLeChemin } of noms) surLeChemin.textContent = nomDe(rue) ?? "";
  }

  // Un nom ne s'écrit que s'il tient dans sa rue, dans le champ, et libre de ceux déjà posés : `poses` les reçoit tous.
  function placer({ echelle, champ, poses, croise }) {
    calque.setAttribute("font-size", TAILLE_NOM / echelle);
    const demiHaut = (TAILLE_NOM * 0.7) / echelle;
    for (const { rue, ligne, longueur, texte } of noms) {
      const large = ((nomDe(rue)?.length ?? Infinity) * TAILLE_NOM * CHASSE) / echelle;
      const milieu = versCarte(...auLongDe(ligne, longueur / 2));
      const horsChamp = !croise({ x: milieu[0], y: milieu[1], l: 0, h: 0 }, champ);
      if (large * AISANCE > longueur || horsChamp) {
        texte.classList.add("tue");
        continue;
      }
      const cases = [-0.5, -0.25, 0, 0.25, 0.5].map((part) => {
        const [x, y] = versCarte(...auLongDe(ligne, longueur / 2 + part * large));
        return { x: x - demiHaut, y: y - demiHaut, l: 2 * demiHaut, h: 2 * demiHaut };
      });
      const tue = cases.some((c) => poses.some((p) => croise(c, p)));
      texte.classList.toggle("tue", tue);
      if (!tue) poses.push(...cases);
    }
  }

  nommer();
  return { calque, nommer, placer };
}
