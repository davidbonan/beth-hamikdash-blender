"""`visite/ville.bin` : le relief et les volumes de la ville, tels que visite/ville.js les relit et les maille.

gzip d'un en-tête JSON (longueur sur quatre octets, complété à quatre) puis de mots de seize bits : le relief,
ligne par ligne en écarts, puis les volumes tuile par tuile, une forme et ses mesures à la suite. Les points d'un
contour sont en écarts du précédent ; tout est en pas de 1/FINESSE de mètre, compté depuis le coin de la tuile et
le sol du Har HaBayit.
"""
import array
import gzip
import json
import sys
from typing import NamedTuple

from .bati import Coupole, Couronne, Dalle, Enceinte, Fut, Pan

FINESSE = 32
RELEVE = "releve_de_la_ville"       # la propriété de la collection du pays qui le porte dans le .blend


class Relief(NamedTuple):
    """Le nœud (i, j) est en origine + i·est + j·nord ; cotes ligne par ligne."""
    n: int
    origine: tuple
    est: tuple
    nord: tuple
    cotes: list


FORMES = {Enceinte: 0, Dalle: 1, Couronne: 2, Pan: 3, Coupole: 4, Fut: 5}


def _ecarts(points, depuis):
    mots, dernier = [], depuis
    for p in points:
        mots += [a - b for a, b in zip(p, dernier)]
        dernier = p
    return mots


def _mots(volume, plan, cote, long_):
    contour = lambda anneau: [plan(p) for p in anneau]
    match volume:
        case Enceinte():
            points = [(*plan(p), cote(s)) for p, s in zip(volume.anneau, volume.sols)]
            corps = [len(points), cote(volume.bas), cote(volume.haut), *_ecarts(points, (0, 0, 0))]
        case Dalle():
            corps = [cote(volume.z), len(volume.anneaux)]
            for anneau in volume.anneaux:
                corps += [len(anneau), *_ecarts(contour(anneau), (0, 0))]
        case Couronne():
            corps = [cote(volume.z), len(volume.dehors), *_ecarts(contour(volume.dehors), (0, 0)),
                     *_ecarts(contour(volume.dedans), (0, 0))]
        case Pan():
            corps = [len(volume.points), *_ecarts([(*plan(p), cote(p[2])) for p in volume.points], (0, 0, 0))]
        case Coupole():
            corps = [*plan(volume.centre), cote(volume.base), long_(volume.rayon), long_(volume.fleche)]
        case Fut():
            corps = [*plan(volume.centre), cote(volume.bas), long_(volume.rayon), long_(volume.hauteur)]
    code = volume.code - 65536 if volume.code > 32767 else volume.code
    return [FORMES[type(volume)], code, *corps]


def emballer(tuiles, cote_tuile, z_har, relief):
    """Les octets de `ville.bin`."""
    n = relief.n
    long_ = lambda v: round(v * FINESSE)
    cote = lambda z: long_(z - z_har)
    rangs = [cote(z) for z in relief.cotes]
    mots = array.array("h", (z - (rangs[k - 1] if k % n else rangs[k - n] if k else 0) for k, z in enumerate(rangs)))
    entete = {"finesse": FINESSE, "z": z_har, "tuile": cote_tuile,
              "relief": {"n": n, "origine": relief.origine, "est": relief.est, "nord": relief.nord}, "tuiles": []}
    for (i, j), volumes in tuiles.items():
        plan = lambda p: (long_(p[0] - i * cote_tuile), long_(p[1] - j * cote_tuile))
        debut = len(mots)
        # Les volumes d'abord, leurs accessoires ensuite : de loin la visite s'arrête aux premiers.
        for volume in sorted(volumes, key=lambda v: v.accessoire):
            mots.extend(_mots(volume, plan, cote, long_))
        principaux = sum(not v.accessoire for v in volumes)
        entete["tuiles"].append([i, j, debut, len(mots) - debut, principaux])
    if sys.byteorder == "big":
        mots.byteswap()
    texte = json.dumps(entete, separators=(",", ":")).encode()
    texte += b" " * (-len(texte) % 4)
    return gzip.compress(len(texte).to_bytes(4, "little") + texte + mots.tobytes(), 9, mtime=0)
