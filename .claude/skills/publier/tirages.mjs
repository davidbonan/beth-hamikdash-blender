// Les tirages des images du site : ce que `pellicule.js` ajoute à chaque lumière. Une vue part de l'un d'eux et n'en change que ce qu'elle nomme.
// Au-delà, halos et rayons se voient comme un effet : la lumière doit sembler venir de la scène.
const HALO = { force: 0.08, rayon: 0.5, seuil: 1.4 };
const PAPIER = { contraste: 0.85, saturation: 1.1, vignette: 0.8, releve: 0.35, froid: [0.82, 0.94, 1.14], chaud: [1.1, 0.99, 0.88] };
// L'or à l'ombre verdissait sous les bleus du papier.
export const PAPIER_DORE = { contraste: 0.7, saturation: 1, vignette: 0.9, releve: 0.7, froid: [1.08, 0.95, 0.84], chaud: [1.08, 1, 0.88] };

export const COUCHANT = {
  exposition: 0.58, faisceaux: 0.4, stries: 0.12, aureole: 0.04, largeur: 0.055, couleur: [1, 0.52, 0.22],
  brume: { part: 0.12, pres: 120, portee: 900, dosAuSoleil: 0.15 }, halo: { ...HALO, force: 0.05 }, tirage: PAPIER,
};
export const LEVANT = {
  exposition: 0.75, faisceaux: 0.6, stries: 0.12, aureole: 0.07, largeur: 0.08, couleur: [1, 0.62, 0.32],
  brume: { part: 0.12, pres: 60, portee: 500 }, halo: HALO, tirage: PAPIER,
};
export const PLEIN_JOUR = { ...LEVANT, exposition: 1.05, tirage: { ...PAPIER, contraste: 0.75, froid: [0.97, 0.97, 1] } };
// Le feu jauni tirait au vert.
export const NUIT = { exposition: 1.05, halo: { ...HALO, force: 0.1 }, tirage: { ...PAPIER, releve: 0.4, froid: [0.88, 0.94, 1.06], chaud: [1.16, 0.95, 0.86] } };
export const SALLE_D_OR = { ...LEVANT, exposition: 1.4, faisceaux: 0.5, aureole: 0.05, tirage: PAPIER_DORE };
