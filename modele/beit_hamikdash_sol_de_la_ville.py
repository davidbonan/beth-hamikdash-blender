"""Peint le sol de Jérusalem et y plante ses arbres, depuis `pays/`.

    $BLENDER -b -P modele/beit_hamikdash_sol_de_la_ville.py        # numpy de Blender, cwebp sur le PATH, ~10 s

- `visite/matieres/sol_de_la_ville.webp` : rouge, la distance au bord de la chaussée, ± 8 m autour de 0,5 ; vert, le
  pavé au-dessus de 0,5 et la verdure en dessous, par la même distance ; bleu, la part de ciel que les maisons
  laissent au sol. Carrée, nord en haut, l'étendue de `relief.f32`.
- `visite/arbres.bin`, en gzip : quatre mots de seize bits par arbre — est et nord en décimètres du rocher, espèce, taille en
  centièmes.
"""
import array
import gzip
import json
import math
import pathlib
import subprocess
import sys
import zlib

import numpy as np

MODELE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(MODELE / "blockout" / "pays"))
VISITE = MODELE.parent / "visite"
DEMI_COTE, COTE = 2900, 2048
METRE = COTE / (2 * DEMI_COTE)          # pixels par mètre
PORTEE = 8.0                            # m : ce que la carte garde de distance autour d'un bord
OLIVIER, CYPRES, PIN = range(3)
# Un arbre pour tant de mètres carrés, et ce qu'il est : CHOIX.
PLANTATIONS = {"bois": (75, (PIN, PIN, CYPRES)), "oliveraie": (70, (OLIVIER,)), "jardin": (190, (OLIVIER, CYPRES, PIN)),
               "cimetiere": (1500, (CYPRES,)), "garrigue": (900, (OLIVIER,))}
# Le kevesh de la para et la place de la sereifa, sur l'axe du Temple, restent dégagés : m, dans les axes de la scène.
ORIENTATION = math.radians(-6.0)
CHEMIN_DE_LA_PARA = (120, 1150, 26)


def pixels(points):
    p = np.asarray(points, dtype=np.float64)
    return np.stack([(p[:, 0] + DEMI_COTE) * METRE, (DEMI_COTE - p[:, 1]) * METRE], axis=1)


def _fenetre(p, marge):
    x0, y0 = np.floor(p.min(axis=0) - marge).astype(int)
    x1, y1 = np.ceil(p.max(axis=0) + marge).astype(int) + 1
    return max(x0, 0), max(y0, 0), min(x1, COTE), min(y1, COTE)


def approcher(distances, trace, demi_largeur):
    """Abaisse la carte des distances au bord d'un ruban, négatives dedans, en mètres."""
    p = pixels(trace)
    for a, b in zip(p, p[1:]):
        x0, y0, x1, y1 = _fenetre(np.stack([a, b]), (demi_largeur + PORTEE) * METRE)
        if x0 >= x1 or y0 >= y1:
            continue
        x, y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        ab = b - a
        t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / max(ab @ ab, 1e-9), 0, 1)
        d = np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1]) / METRE - demi_largeur
        distances[y0:y1, x0:x1] = np.minimum(distances[y0:y1, x0:x1], d)


def emplir(masque, contour):
    p = pixels(contour)
    x0, y0, x1, y1 = _fenetre(p, 0)
    if x0 >= x1 or y0 >= y1:
        return
    x, y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
    dedans = np.zeros(x.shape, dtype=bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, axis=0)):
        if ay != by:
            dedans ^= ((ay > y) != (by > y)) & (x < ax + (y - ay) * (bx - ax) / (by - ay))
    masque[y0:y1, x0:x1] |= dedans


def aplat(distances, contour):
    masque = np.zeros((COTE, COTE), dtype=bool)
    emplir(masque, contour)
    bord = np.full((COTE, COTE), PORTEE)
    approcher(bord, [*contour, contour[0]], 0)
    np.minimum(distances, np.where(masque, -np.abs(bord), bord), out=distances)


def flouter(carte, rayon):
    portee = math.ceil(3 * rayon)
    noyau = np.exp(-0.5 * (np.arange(-portee, portee + 1) / rayon) ** 2)
    noyau /= noyau.sum()
    for axe in (0, 1):
        carte = np.apply_along_axis(lambda ligne: np.convolve(ligne, noyau, mode="same"), axe, carte)
    return carte


def ville_close(murailles):
    points = [p for trace in murailles for p in trace]
    cx, cy = (sum(c) / len(points) for c in zip(*points))
    return sorted(points, key=lambda p: math.atan2(p[1] - cy, p[0] - cx))


def tirage(*cle):
    return zlib.crc32(repr(cle).encode()) / 0xffffffff


def planter(rues, bati, chaussee):
    arbres = [(e, n, (OLIVIER, CYPRES, PIN)[int(tirage(e, n) * 3)]) for e, n in rues["arbres"]]
    for k, (genre, contour) in enumerate(rues["verdures"]):
        (surface, especes), a = PLANTATIONS[genre], np.asarray(contour)
        masque = np.zeros((COTE, COTE), dtype=bool)
        emplir(masque, contour)
        lignes, colonnes = np.nonzero(masque)
        if not len(lignes):
            continue
        for i in range(min(int(len(lignes) / METRE ** 2 / surface), 400)):
            c = int(tirage(k, i, "ou") * len(lignes))
            e = (colonnes[c] + tirage(k, i, "e")) / METRE - DEMI_COTE
            n = DEMI_COTE - (lignes[c] + tirage(k, i, "n")) / METRE
            arbres.append((e, n, especes[int(tirage(k, i, "quoi") * len(especes))]))
    # Le jardin des fouilles, entre le pont et la muraille.
    arbres += [(-122 + 60 * tirage(i, "fouilles e"), -190 - 100 * tirage(i, "fouilles n"), OLIVIER) for i in range(26)]
    # Les pentes du Kidron et du mont des Oliviers, que le relevé laisse nues.
    for i in range(2600):
        e, n = 160 + 1500 * tirage(i, "kidron e"), -1300 + 2600 * tirage(i, "kidron n")
        arbres.append((e, n, OLIVIER if tirage(i, "kidron") < 0.85 else CYPRES))
    gardes = []
    for e, n, espece in arbres:
        x, y = e * math.cos(ORIENTATION) - n * math.sin(ORIENTATION), e * math.sin(ORIENTATION) + n * math.cos(ORIENTATION)
        if CHEMIN_DE_LA_PARA[0] < x < CHEMIN_DE_LA_PARA[1] and abs(y) < CHEMIN_DE_LA_PARA[2]:
            continue
        c, l = int((e + DEMI_COTE) * METRE), int((DEMI_COTE - n) * METRE)
        if not (0 <= c < COTE and 0 <= l < COTE) or bati[l, c] or chaussee[l, c] < 0.5:
            continue
        gardes.append((round(e * 10), round(n * 10), espece, round(100 * (0.7 + 0.6 * tirage(e, n, "taille")))))
    return sorted(set(gardes))


def main():
    pays, rues = (json.loads((MODELE / "pays" / f"{nom}.json").read_text()) for nom in ("pays", "rues"))
    batiments = json.loads((MODELE / "pays" / "batiments.json").read_text())
    chaussee, pave, verdure = (np.full((COTE, COTE), PORTEE) for _ in range(3))
    for largeur, trace in rues["chaussees"]:
        approcher(chaussee, trace, largeur / 2)
    for largeur, trace in rues["pavees"]:
        approcher(pave, trace, largeur / 2)
    for contour in [*rues["places"], pays["place_kotel"]]:
        aplat(pave, contour)
    close = ville_close(pays["murailles"])
    aplat(pave, close)
    for genre, contour in rues["verdures"]:
        if genre in ("jardin", "bois"):
            aplat(verdure, contour)
    intra = np.zeros((COTE, COTE), dtype=bool)
    emplir(intra, close)
    # Entre les murs la chaussée est de pierre, sauf le jardin qu'une rue n'y traverse pas.
    chaussee[intra] = PORTEE
    verdure[intra & (verdure < 0)] = np.maximum(verdure, -PORTEE)[intra & (verdure < 0)]
    pave = np.where(intra & (verdure < 0), -verdure, pave)
    bati = np.zeros((COTE, COTE), dtype=bool)
    for b in batiments:
        emplir(bati, b["anneau"])
    haram = np.zeros((COTE, COTE), dtype=bool)
    emplir(haram, pays["haram"])
    ciel = 1 - np.clip(1.25 * flouter(bati.astype(np.float64), 2.2), 0, 1)

    vert = np.where(pave < PORTEE, 0.5 - pave / (2 * PORTEE), 0.5)
    vert = np.where((verdure < 0) & (pave > 0), 0.5 + verdure / (2 * PORTEE), np.where(pave > 0, 0.5, vert))
    arbres = planter(rues, bati | haram, chaussee)
    ombrages = np.zeros((COTE, COTE))
    for e, n, _, taille in arbres:
        ombrages[int((DEMI_COTE - n / 10) * METRE), int((e / 10 + DEMI_COTE) * METRE)] = taille / 100
    ciel *= 1 - np.clip(2.6 * flouter(ombrages, 0.8), 0, 0.5)
    image = np.stack([0.5 + chaussee / (2 * PORTEE), vert, ciel], axis=2)
    octets = (np.clip(image, 0, 1) * 255).round().astype(np.uint8)
    ppm = VISITE / "matieres" / "sol_de_la_ville.ppm"
    ppm.write_bytes(b"P6\n%d %d\n255\n" % (COTE, COTE) + octets.tobytes())
    webp = ppm.with_suffix(".webp")
    subprocess.run(["cwebp", "-quiet", "-near_lossless", "20", "-m", "6", str(ppm), "-o", str(webp)], check=True)
    ppm.unlink()
    mots = array.array("h", (v for arbre in arbres for v in arbre))
    (VISITE / "arbres.bin").write_bytes(gzip.compress(mots.tobytes(), 9, mtime=0))
    print(f"{webp.name} {webp.stat().st_size / 1e6:.2f} Mo · {len(arbres)} arbres")


main()
