"""Bouche les vacuoles de la nappe fine du meleke, `visite/matieres/meleke_c_2048.webp`.

    .venv/bin/python modele/beit_hamikdash_meleke.py

Le scan criblait la pierre : sous la force de couleur de la nappe fine, chacune de ses
quarante mille vacuoles sortait en point noir, et un parement à l'ombre, où la couleur
est tout ce qu'on voit, se lisait en papier de verre. Sept sur dix sont bouchées par la
pierre saine d'à côté, rapportée à la clarté du lieu ; les trois autres, et les plus
grandes, restent. La normale n'est pas touchée : au soleil, le relief les montre encore.

Lit `visite/matieres/.scans/meleke_couleur_2048.png` — le scan d'origine, rugosité dans
l'alpha, laissé tel quel — et imprime la moyenne LINÉAIRE à recopier dans `visite/nappes.js`.
Demande numpy, Pillow et `cwebp`.
"""
import pathlib
import subprocess

import numpy as np
from PIL import Image, ImageFilter

MATIERES = pathlib.Path(__file__).resolve().parents[1] / "visite" / "matieres"
SCAN = MATIERES / ".scans" / "meleke_couleur_2048.png"
SORTIE = MATIERES / "meleke_c_2048.webp"

COTE_DU_FOND = 17          # px : la médiane prise sur ce carré est la pierre saine du lieu
SEUIL_VACUOLE = 0.25       # écart relatif sous ce fond à partir duquel un point est une vacuole
PART_GARDEE = 0.30
GRAINE = 7
# Des prises de pierre saine assez loin pour sortir de la vacuole et de sa voisine.
DECALAGES = [(23, 41), (-37, 19), (51, -29), (-17, -47), (61, 67), (-71, 13), (29, -83), (-53, -61)]
LUMINANCE = np.array([0.2126, 0.7152, 0.0722])


def lineaire(srgb):
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def srgb(lin):
    lin = np.clip(lin, 0, 1)
    return np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)


def voisins(image):
    return [np.roll(image, decalage, axis) for axis in (0, 1) for decalage in (1, -1)]


def dilater(masque, pas):
    for _ in range(pas):
        masque = masque | np.logical_or.reduce(voisins(masque))
    return masque


def adoucir(image):
    """Flou de σ = 1 px, raccordé d'un bord à l'autre comme la nappe."""
    for axe in (0, 1):
        image = sum(poids * np.roll(image, d, axe) for d, poids in zip(range(-2, 3), (1, 4, 6, 4, 1))) / 16
    return image


def fond_du_lieu(luminance):
    """Médiane locale, prise sur la nappe repliée : un carreau n'a pas de bord."""
    marge = COTE_DU_FOND
    replie = np.pad(luminance, marge, mode="wrap")
    octets = Image.fromarray((replie * 255).round().astype(np.uint8))
    mediane = np.asarray(octets.filter(ImageFilter.MedianFilter(COTE_DU_FOND)), np.float64) / 255
    return mediane[marge:-marge, marge:-marge]


def etiqueter(masque):
    """Un numéro par vacuole, en 4-connexité et repliée : le plus grand rang de ses pixels."""
    etiquettes = np.where(masque, np.arange(masque.size).reshape(masque.shape) + 1, 0)
    while True:
        suivantes = np.where(masque, np.maximum.reduce([etiquettes, *voisins(etiquettes)]), 0)
        if np.array_equal(suivantes, etiquettes):
            return etiquettes
        etiquettes = suivantes


def vacuoles(lin):
    luminance = lin @ LUMINANCE
    fond = fond_du_lieu(luminance)
    creux = np.clip((fond - luminance) / np.maximum(fond, 1e-3), 0, 1)
    etiquettes = etiqueter(dilater(creux > SEUIL_VACUOLE, 1) & dilater(creux > SEUIL_VACUOLE / 2, 1))
    return etiquettes, fond


def a_boucher(etiquettes):
    numeros, aires = np.unique(etiquettes[etiquettes > 0], return_counts=True)
    tirage = np.random.default_rng(GRAINE).random(numeros.size)
    bouchees = numeros[(tirage >= PART_GARDEE) & (aires <= np.percentile(aires, 99))]
    return np.isin(etiquettes, bouchees)


def pierre_saine(lin, fond, vacuoles_dilatees):
    """Pour chaque point, la première prise décalée qui ne tombe dans aucune vacuole."""
    saine = lin.copy()
    trouvee = np.zeros(fond.shape, bool)
    for decalage in DECALAGES:
        prise = np.roll(lin, decalage, (0, 1)) * (fond / np.maximum(np.roll(fond, decalage, (0, 1)), 1e-4))[..., None]
        libre = ~trouvee & ~np.roll(vacuoles_dilatees, decalage, (0, 1))
        saine[libre] = prise[libre]
        trouvee |= libre
    return saine


def main():
    rgba = np.asarray(Image.open(SCAN).convert("RGBA"), np.float64) / 255
    lin, rugosite = lineaire(rgba[..., :3]), rgba[..., 3]
    etiquettes, fond = vacuoles(lin)
    bouchees = a_boucher(etiquettes)
    masque = adoucir(dilater(bouchees, 2).astype(np.float64))
    saine = pierre_saine(lin, fond, dilater(etiquettes > 0, 3))
    bouche = lin + masque[..., None] * (saine - lin)

    couleur = SCAN.with_name("meleke_couleur_2048_bouchee.png")
    octets = (np.dstack([srgb(bouche), rugosite]) * 255).round().astype(np.uint8)
    Image.fromarray(octets, "RGBA").save(couleur)
    subprocess.run(["cwebp", "-quiet", "-q", "82", "-alpha_q", "72", "-m", "6", "-sharp_yuv",
                    str(couleur), "-o", str(SORTIE)], check=True)

    ecrite = np.asarray(Image.open(SORTIE).convert("RGBA"), np.float64) / 255
    teinte = lineaire(ecrite[..., :3]).reshape(-1, 3).mean(0)
    print(f"  vacuoles : {np.unique(etiquettes).size - 1}, bouchées : {np.unique(etiquettes[bouchees]).size}")
    print(f"  À recopier dans visite/nappes.js : moyenne: [{teinte[0]:.4f}, {teinte[1]:.4f}, {teinte[2]:.4f}], "
          f"rugosite: {ecrite[..., 3].mean():.4f}")


main()
