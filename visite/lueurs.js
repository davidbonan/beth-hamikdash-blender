// Les lueurs de cinéma : ce que chaque lumière — cour au soleil, salle d'or, nuit du feu — change à l'étalonnage, au halo, à l'air et aux nuées.
import * as THREE from "three";
import { escarbilles } from "./escarbilles.js";
import { EXPOSITION, EXPOSITION_DEHORS } from "./matieres.js";
import { poussieresAuSoleil, poussieresDOr } from "./poussieres.js";
import { PROFIL } from "./qualite.js";

// `neutre` est celui que mesure le banc.
export const ETALONNAGES = {
  neutre: { froid: new THREE.Color(0.94, 0.97, 1.06), chaud: new THREE.Color(1.00, 1.00, 0.99), saturation: 1, contraste: 0.25, vignette: 0.12 },
  cour: { froid: new THREE.Color(0.89, 0.97, 1.11), chaud: new THREE.Color(1.02, 1.00, 0.97), saturation: 1, contraste: 0.36, vignette: 0.14 },
  or: { froid: new THREE.Color(1.01, 0.94, 0.98), chaud: new THREE.Color(1.07, 0.99, 0.86), saturation: 0.95, contraste: 0.42, vignette: 0.50 },
  // Devant l'Arche le noir reste noir : sous l'étalonnage de l'or, la fumée et les murs tournaient à l'olive.
  arche: { froid: new THREE.Color(0.88, 0.85, 0.88), chaud: new THREE.Color(1.08, 1.00, 0.84), saturation: 0.95, contraste: 0.50, vignette: 0.60 },
  nuit: { froid: new THREE.Color(0.86, 0.97, 1.16), chaud: new THREE.Color(1.05, 1.00, 0.92), saturation: 1, contraste: 0.25, vignette: 0.30 },
};
const HALO_DE_LA_SALLE = { seuil: 0.9, gain: 1.6 };
// Le halo rouge de la pellicule : la lumière que le support renvoie dans la couche rouge, sur les seuls niveaux larges du halo.
const HALO_BLANC = new THREE.Vector3(1, 1, 1);
const HALO_ROUGE = [HALO_BLANC, HALO_BLANC, new THREE.Vector3(2.0, 1.2, 1), new THREE.Vector3(3.0, 1.4, 1), new THREE.Vector3(3.5, 1.5, 1)];
// L'air des cours tourné vers le soleil se dore, sans s'épaissir ; au soleil couchant, déjà orange, il ne prend que la moitié de sa teinte : à plein, toute la cour tournait au sépia.
const AIR_NEUTRE = new THREE.Color(1, 1, 1), AIR_DORE = new THREE.Color(1.10, 0.98, 0.82), PART_DU_COUCHANT = 0.5;
// La nuit, la porte ne donne que le feu de l'autel, déjà orange : elle traîne moins, et sans être teintée deux fois.
const ECLAT_DE_LA_PORTE = { jour: new THREE.Vector3(1.0, 0.70, 0.42).multiplyScalar(0.32), nuit: new THREE.Vector3(1.0, 0.85, 0.70).multiplyScalar(0.18) };

/** Les passes de `chaine.js` que les lueurs règlent ; `nuees` et `jourDeLaPorte` sont nulles au profil sans lueurs, dont l'image reste neutre. */
export function lueursDeCinema({ nuees, jourDeLaPorte, feu, tFeu, halo, airEclaire, etalonnage, sortie }) {
  // `nuit` : la part du feu seul dans le noir ; `dedans` : celle de la salle d'or ; `arche` : celle du Kodesh HaKodashim ; `cielOuvert` : celle du ciel au-dessus de l'œil ; `force` nulle, l'image est neutre.
  const parts = { nuit: 0, dedans: 0, arche: 0, cielOuvert: 1, eclatDeLAir: 0, force: 1 };
  const teinteDeLAir = new THREE.Color();
  const braises = nuees && feu && escarbilles(PROFIL.lueurs.escarbilles, { tFeu });
  const poussieresDeLaNef = nuees && poussieresDOr(PROFIL.lueurs.poussieres);
  const poussieresDesRais = nuees && poussieresAuSoleil(PROFIL.lueurs.rais);
  const toutes = [braises, poussieresDeLaNef, poussieresDesRais].filter(Boolean);
  nuees?.accueillir(...toutes);

  function accorder() {
    if (airEclaire) airEclaire.uniforms.uTeinte.value.copy(teinteDeLAir);
    if (!PROFIL.lueurs) return;
    const { force, cielOuvert } = parts;
    const nuit = parts.nuit * force, dedans = parts.dedans * force;
    if (feu) feu.uniforms.uAirRougi.value = nuit;
    braises?.doser(nuit);
    poussieresDeLaNef.doser(dedans);
    if (halo) {
      halo.bloomTintColors.forEach((teinte, niveau) => teinte.lerpVectors(HALO_BLANC, HALO_ROUGE[niveau], nuit * (1 - dedans)));
      halo.threshold = THREE.MathUtils.lerp(PROFIL.halo.seuil, HALO_DE_LA_SALLE.seuil, dedans);
      halo.strength = PROFIL.halo.force * THREE.MathUtils.lerp(1, HALO_DE_LA_SALLE.gain, dedans);
    }
    if (airEclaire) airEclaire.uniforms.uTeinte.value.copy(AIR_NEUTRE).lerp(AIR_DORE, force * (1 - parts.nuit)).multiply(teinteDeLAir);
    // Une salle couverte garde le neutre : ses ombres ne voient ni le soleil ni la nuit du dehors.
    etalonner([["cour", force * cielOuvert], ["nuit", nuit * cielOuvert], ["or", dedans], ["arche", parts.arche * force]]);
  }

  // Du neutre, chaque étalonnage recouvre les précédents de sa part.
  function etalonner(doses) {
    const { uFroid, uChaud, uSaturation, uContraste, uVignette } = etalonnage.uniforms;
    const { neutre } = ETALONNAGES;
    uFroid.value.copy(neutre.froid);
    uChaud.value.copy(neutre.chaud);
    let { saturation, contraste, vignette } = neutre;
    for (const [nom, part] of doses) {
      const voulu = ETALONNAGES[nom];
      uFroid.value.lerp(voulu.froid, part);
      uChaud.value.lerp(voulu.chaud, part);
      saturation += (voulu.saturation - saturation) * part;
      contraste += (voulu.contraste - contraste) * part;
      vignette += (voulu.vignette - vignette) * part;
    }
    uSaturation.value = saturation;
    uContraste.value = contraste;
    uVignette.value = vignette;
  }

  function regler(voulues) {
    Object.assign(parts, voulues);
    accorder();
  }

  return {
    regler,
    eclairerLAir(versLAstre, teinte, eclat) {
      teinteDeLAir.set(AIR_NEUTRE).lerp(teinte, PART_DU_COUCHANT);
      poussieresDesRais?.tournerVers(versLAstre);
      regler({ eclatDeLAir: eclat });
    },
    embraser: (foyer) => braises?.jaillirDe(foyer),
    /** La nef du Heikhal (Box3, en mètres) et sa porte : où flotte la poussière, et d'où vient le jour. */
    dorerLaSalle(nef, porte) {
      poussieresDeLaNef?.flotterDans(nef);
      jourDeLaPorte?.entrerPar(porte, nef);
    },
    /** À chaque image : l'heure de la scène, en secondes, et l'œil qui la regarde. */
    suivre(temps, camera) {
      if (!nuees) return;
      for (const nuee of toutes) nuee.avancerA(temps);
      // Sous un toit l'œil ouvre : sans retenue, un grain y brûlerait douze fois trop.
      poussieresDesRais.doser(parts.force * (1 - parts.nuit) * parts.eclatDeLAir * EXPOSITION_DEHORS / EXPOSITION.value);
      sortie.uniforms.uJour.value.lerpVectors(ECLAT_DE_LA_PORTE.jour, ECLAT_DE_LA_PORTE.nuit, parts.nuit)
        .multiplyScalar(jourDeLaPorte.viser(camera, parts.dedans * parts.force));
    },
  };
}
