"""Lire une fenêtre d'une grande image TIFF en ligne sans la descendre toute : ses en-têtes, puis les seules tuiles utiles."""
import concurrent.futures
import hashlib
import math
import pathlib
import struct
import urllib.request
import zlib

import numpy as np

CACHE = pathlib.Path(__file__).with_name("pays") / ".tuiles"
TETE = 1 << 16
TAILLES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8, 16: 8}
FORMATS = {1: "B", 3: "H", 4: "I", 11: "f", 12: "d", 16: "Q"}
LARGEUR, HAUTEUR, COMPRESSION, BANDES, PREDICTEUR = 256, 257, 259, 277, 317
DEBUTS_DE_BANDE, LIGNES_PAR_BANDE, OCTETS_DE_BANDE = 273, 278, 279
LARGEUR_DE_TUILE, HAUTEUR_DE_TUILE, DEBUTS, OCTETS = 322, 323, 324, 325
DEFLATE = (8, 32946)


def descendre(adresse, debut=None, nombre=None):
    """Les octets d'une adresse, ou d'une plage, gardés dans le cache."""
    CACHE.mkdir(parents=True, exist_ok=True)
    fichier = CACHE / hashlib.sha1(f"{adresse}:{debut}:{nombre}".encode()).hexdigest()
    if not fichier.exists():
        entetes = {"User-Agent": "open-data-client/1.0"}
        if debut is not None:
            entetes["Range"] = f"bytes={debut}-{debut + nombre - 1}"
        fichier.write_bytes(urllib.request.urlopen(urllib.request.Request(adresse, headers=entetes), timeout=120).read())
    return fichier.read_bytes()


class ImageDistante:
    """`niveaux` : la pleine définition puis ses réductions, chacune un dictionnaire d'étiquettes TIFF."""

    def __init__(self, adresse):
        self.adresse = adresse
        self.tete = descendre(adresse, 0, TETE)
        self.boutisme = "<" if self.tete[:2] == b"II" else ">"
        self.grand = self._lire("H", 2) == 43
        self.niveaux = []
        suite = self._lire("Q", 8) if self.grand else self._lire("I", 4)
        while suite:
            etiquettes, suite = self._niveau(suite)
            if BANDES in etiquettes and etiquettes[LARGEUR][0] > 1:
                self.niveaux.append(etiquettes)

    def _octets(self, debut, nombre):
        return self.tete[debut:debut + nombre] if debut + nombre <= len(self.tete) else descendre(self.adresse, debut, nombre)

    def _lire(self, forme, debut):
        return struct.unpack(self.boutisme + forme, self._octets(debut, struct.calcsize(forme)))[0]

    def _niveau(self, debut):
        mot, pas, place = ("Q", 20, 8) if self.grand else ("I", 12, 4)
        nombre = self._lire("Q" if self.grand else "H", debut)
        entrees, etiquettes = debut + (8 if self.grand else 2), {}
        for k in range(nombre):
            ici = entrees + k * pas
            cle, genre, compte = self._lire("H", ici), self._lire("H", ici + 2), self._lire(mot, ici + 4)
            if genre not in FORMATS:
                continue
            valeurs = ici + 4 + place
            taille = TAILLES[genre] * compte
            if taille > place:
                valeurs = self._lire(mot, valeurs)
            etiquettes[cle] = struct.unpack(f"{self.boutisme}{compte}{FORMATS[genre]}", self._octets(valeurs, taille))
        return etiquettes, self._lire(mot, entrees + nombre * pas)

    def fenetre(self, niveau, x0, y0, x1, y1):
        """Les pixels [y0, y1[ × [x0, x1[ d'un niveau, zéro hors de l'image."""
        e = self.niveaux[niveau]
        assert e[COMPRESSION][0] in DEFLATE, f"compression {e[COMPRESSION][0]} non lue"
        largeur, hauteur, bandes = e[LARGEUR][0], e[HAUTEUR][0], e[BANDES][0]
        en_tuiles = DEBUTS in e
        l = e[LARGEUR_DE_TUILE][0] if en_tuiles else largeur
        h = e[HAUTEUR_DE_TUILE][0] if en_tuiles else e.get(LIGNES_PAR_BANDE, (hauteur,))[0]
        debuts, tailles = (e[DEBUTS], e[OCTETS]) if en_tuiles else (e[DEBUTS_DE_BANDE], e[OCTETS_DE_BANDE])
        par_rang = math.ceil(largeur / l)
        rangs = range(max(y0, 0) // h, math.ceil(min(y1, hauteur) / h))
        colonnes = range(max(x0, 0) // l, math.ceil(min(x1, largeur) / l))
        morceaux = {(i, j): j * par_rang + i for j in rangs for i in colonnes}
        octets = self._morceaux([(debuts[k], tailles[k]) for k in morceaux.values()])
        sortie = np.zeros((y1 - y0, x1 - x0, bandes), np.uint8)
        for (i, j), brut in zip(morceaux, octets):
            if not brut:
                continue
            tuile = np.frombuffer(zlib.decompress(brut), np.uint8).reshape(-1, l, bandes)
            if e.get(PREDICTEUR, (1,))[0] == 2:
                tuile = np.cumsum(tuile, axis=1, dtype=np.uint8)
            gx, gy = i * l, j * h
            a, b = max(gx, x0), min(gx + l, x1, largeur)
            c, d = max(gy, y0), min(gy + tuile.shape[0], y1, hauteur)
            sortie[c - y0:d - y0, a - x0:b - x0] = tuile[c - gy:d - gy, a - gx:b - gx]
        return sortie

    def _morceaux(self, plages):
        """Des bandes qui se suivent descendent d'un seul tenant ; les autres, à huit de front."""
        utiles = [p for p in plages if p[1]]
        debut, fin = min(d for d, _ in utiles), max(d + n for d, n in utiles)
        if fin - debut < 1.2 * sum(n for _, n in utiles):
            tout = descendre(self.adresse, debut, fin - debut)
            return [tout[d - debut:d - debut + n] for d, n in plages]
        with concurrent.futures.ThreadPoolExecutor(8) as file:
            return list(file.map(lambda p: descendre(self.adresse, *p) if p[1] else b"", plages))
