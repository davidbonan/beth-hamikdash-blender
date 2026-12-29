// Les tirages des images du site : ce que `pellicule.js` ajoute à chaque lumière. Une vue part de l'un d'eux et n'en change que ce qu'elle nomme.
const HALO = { force: 0.3, rayon: 0.8, seuil: 1 };
const PAPIER = { contraste: 0.85, saturation: 1.1, vignette: 0.8, releve: 0.35, froid: [0.82, 0.94, 1.14], chaud: [1.1, 0.99, 0.88] };
// L'or à l'ombre verdissait sous les bleus du papier.
export const PAPIER_DORE = { contraste: 0.7, saturation: 1, vignette: 0.9, releve: 0.7, froid: [1.08, 0.95, 0.84], chaud: [1.08, 1, 0.88] };

// Le soleil dans le cadre suffit : des faisceaux plus forts noyaient le Temple.
export const COUCHANT = {
  exposition: 0.58, faisceaux: 0.75, stries: 0.5, aureole: 0.055, largeur: 0.055, couleur: [1, 0.52, 0.22],
  brume: { part: 0.12, pres: 120, portee: 900, dosAuSoleil: 0.15 }, halo: { force: 0.12, rayon: 0.7, seuil: 1.2 }, tirage: PAPIER,
};
export const LEVANT = {
  exposition: 0.75, faisceaux: 1.6, stries: 0.45, aureole: 0.15, largeur: 0.09, couleur: [1, 0.62, 0.32],
  brume: { part: 0.12, pres: 60, portee: 500 }, halo: { ...HALO, seuil: 1.1 }, tirage: PAPIER,
};
export const PLEIN_JOUR = { ...LEVANT, exposition: 1.05, tirage: { ...PAPIER, contraste: 0.75, froid: [0.97, 0.97, 1] } };
// Le feu jauni tirait au vert.
export const NUIT = { exposition: 1.05, halo: { force: 0.4, rayon: 0.85, seuil: 0.9 }, tirage: { ...PAPIER, releve: 0.4, froid: [0.88, 0.94, 1.06], chaud: [1.16, 0.95, 0.86] } };
export const SALLE_D_OR = { ...LEVANT, exposition: 1.4, faisceaux: 1.2, aureole: 0.1, tirage: PAPIER_DORE };
