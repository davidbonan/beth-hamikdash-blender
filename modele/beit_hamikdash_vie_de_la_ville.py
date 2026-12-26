#!/usr/bin/env python3
"""Ce qui vit dans les rues de la vieille ville : étals et toiles des marchés, linge, lanternes, arcs, pots, et le chemin des passants.

    python3 modele/beit_hamikdash_vie_de_la_ville.py        # sans Blender, quelques secondes

Écrit `visite/vie_de_la_ville.json`, en centimètres, dans le repère de la visite (x vers l'est, z vers le sud). Seules les places
sont tirées ici, entre les façades d'OSM ; visite/vie_de_la_ville.js les pose sur le sol et leur donne leur forme.

- étal, lanterne, pot : [x, z, cap de la normale de la façade en milliradians, graine]
- linge, arc, toile : [x, z de la façade gauche, x, z de la droite, graine]
- passants : une ligne de points par aller-retour
"""
import collections
import json
import math
import pathlib
import random

from beit_hamikdash_plan_de_la_ville import PAYS, chainer, longueur, vers_la_visite

SORTIE = pathlib.Path(__file__).resolve().parent.parent / "visite" / "vie_de_la_ville.json"
PAS = 1.0                     # m : la rue se sonde de proche en proche
PORTEE_D_UNE_FACADE = 7.0     # m : plus loin, ce n'est plus une rue mais une place
CASE = 12.0                   # m : la grille des façades
# Le Kotel et sa place ont leur propre mobilier ; le Har HaBayit n'est pas une rue.
RESERVES = (((-335.0, -185.0), (40.0, 345.0)), ((-215.0, 125.0), (-245.0, 245.0)))
MARCHES = ("Suq", "HaKardo", "Al Wadi", "Silsileh", "Beit HaBad", "Saint Helena", "Muristan", "Al-Battikh", "Jewish Quarter Street")
PASSAGE = 1.7                 # m : ce qu'un étal laisse au milieu de la rue
PROFONDEUR_D_UN_ETAL = 1.0


def facades():
    """{case: [(a, b)]}, les côtés des bâtiments."""
    grille = collections.defaultdict(list)
    for batiment in json.loads((PAYS / "batiments.json").read_text()):
        anneau = [vers_la_visite(p) for p in batiment["anneau"]]
        for a, b in zip(anneau, anneau[1:] + anneau[:1]):
            for case in {(math.floor((a[0] + (b[0] - a[0]) * t / 8) / CASE), math.floor((a[1] + (b[1] - a[1]) * t / 8) / CASE)) for t in range(9)}:
                grille[case].append((a, b))
    return grille


def facade_devant(grille, p, d):
    """(distance, normale vers `p`) de la première façade dans la direction `d`."""
    cases = {(math.floor((p[0] + d[0] * s) / CASE), math.floor((p[1] + d[1] * s) / CASE)) for s in range(0, int(PORTEE_D_UNE_FACADE) + 1)}
    proche = None
    for case in cases:
        for (ax, az), (bx, bz) in grille.get(case, ()):
            ex, ez = bx - ax, bz - az
            det = d[0] * -ez + ex * d[1]
            if abs(det) < 1e-9:
                continue
            t = ((ax - p[0]) * -ez + ex * (az - p[1])) / det
            u = (d[0] * (az - p[1]) - (ax - p[0]) * d[1]) / det
            if 0.0 < t < (proche[0] if proche else PORTEE_D_UNE_FACADE) and 0.0 <= u <= 1.0:
                cote = math.hypot(ex, ez)
                n = (ez / cote, -ex / cote)
                proche = (t, n if n[0] * d[0] + n[1] * d[1] < 0 else (-n[0], -n[1]))
    return proche


def muraille():
    points = [vers_la_visite(p) for trace in json.loads((PAYS / "pays.json").read_text())["murailles"] for p in trace]
    cx, cz = (sum(c) / len(points) for c in zip(*points))
    return sorted(points, key=lambda p: math.atan2(p[1] - cz, p[0] - cx))


def dans(p, anneau):
    dedans = False
    for (ax, az), (bx, bz) in zip(anneau, anneau[1:] + anneau[:1]):
        if (az > p[1]) != (bz > p[1]) and p[0] < (bx - ax) * (p[1] - az) / (bz - az) + ax:
            dedans = not dedans
    return dedans


def reserve(p):
    return any(x0 < p[0] < x1 and z0 < p[1] < z1 for (x0, x1), (z0, z1) in RESERVES)


def rues():
    """(est un marché, ligne), chaque rue pavée une seule fois."""
    noms = {}
    for rue in json.loads((PAYS / "noms_des_rues.json").read_text()):
        for p in rue["trace"]:
            noms[tuple(round(c, 1) for c in p)] = rue["nom"]["fr"] or ""
    lignes = {True: [], False: []}
    for _, trace in json.loads((PAYS / "rues.json").read_text())["pavees"]:
        nom = collections.Counter(noms.get(tuple(round(c, 1) for c in p), "") for p in trace).most_common(1)[0][0]
        lignes[any(m in nom for m in MARCHES)].append([vers_la_visite(p) for p in trace])
    return [(marche, ligne) for marche, groupe in lignes.items() for ligne in chainer(groupe)]


def sonder(ligne, grille):
    """La rue pas à pas : (abscisse, point, gauche, droite), gauche et droite étant leur façade ou None."""
    s = 0.0
    for a, b in zip(ligne, ligne[1:]):
        cote = math.dist(a, b)
        if cote < 1e-6:
            continue
        u = ((b[0] - a[0]) / cote, (b[1] - a[1]) / cote)
        for k in range(int(cote / PAS)):
            p = (a[0] + u[0] * k * PAS, a[1] + u[1] * k * PAS)
            yield s + k * PAS, p, *((facade_devant(grille, p, d), d) for d in ((u[1], -u[0]), (-u[1], u[0])))
        s += cote


def sur_la_facade(p, facade, retrait=0.0):
    (t, _), d = facade
    return p[0] + d[0] * (t - retrait), p[1] + d[1] * (t - retrait)


def au_milieu(p, gauche, droite):
    (ax, az), (bx, bz) = sur_la_facade(p, gauche), sur_la_facade(p, droite)
    return (ax + bx) / 2, (az + bz) / 2


def lisser(ligne, rayon=3):
    voisins = [ligne[max(0, i - rayon):i + rayon + 1] for i in range(len(ligne))]
    return [tuple(sum(c) / len(v) for c in zip(*v)) for v in voisins]


def cm(*metres):
    return [round(100 * v) for v in metres]


def cap(normale):
    return round(1000 * math.atan2(normale[0], normale[1]))


class Vie:
    def __init__(self):
        self.places = {genre: [] for genre in ("etals", "lanternes", "pots", "linges", "arcs", "toiles", "passants")}
        self.prises = collections.defaultdict(list)

    def libre(self, genre, p, ecart):
        """Deux rues se croisent ou se longent : la place prise par l'une l'est pour l'autre."""
        if any(math.dist(p, q) < ecart for q in self.prises[genre]):
            return False
        self.prises[genre].append(p)
        return True

    def contre(self, genre, p, facade, retrait, tirer):
        self.places[genre].append([*cm(*sur_la_facade(p, facade, retrait)), cap(facade[0][1]), tirer.randrange(1000)])

    def en_travers(self, genre, p, gauche, droite, tirer):
        self.places[genre].append([*cm(*sur_la_facade(p, gauche)), *cm(*sur_la_facade(p, droite)), tirer.randrange(1000)])


def animer(vie, marche, ligne, grille, ville, tirer):
    prochains = dict(lanterne=tirer.uniform(2, 8), linge=tirer.uniform(6, 25), arc=tirer.uniform(8, 30), toile=0.0, pot=tirer.uniform(2, 12))
    etal = [0.0, 0.0]
    cote = tirer.randrange(2)
    marchable = []
    for s, p, gauche, droite in sonder(ligne, grille):
        if reserve(p) or not dans(p, ville):
            continue
        facades_ = [gauche, droite]
        fermee = gauche[0] and droite[0]
        marchable.append(au_milieu(p, gauche, droite) if fermee else p)
        large = gauche[0][0] + droite[0][0] if fermee else math.inf
        droites = fermee and all(abs(f[0][1][0] * f[1][0] + f[0][1][1] * f[1][1]) > 0.94 for f in facades_)
        if s >= prochains["lanterne"] and facades_[cote][0] and vie.libre("lanternes", p, 7.0):
            vie.contre("lanternes", p, facades_[cote], 0.0, tirer)
            prochains["lanterne"] = s + tirer.uniform(11, 16)
            cote = 1 - cote
        if marche:
            for c, facade in enumerate(facades_):
                if s >= etal[c] and facade[0] and 1.2 < facade[0][0] and large - 2 * PROFONDEUR_D_UN_ETAL > PASSAGE:
                    if tirer.random() < 0.82 and vie.libre("etals", sur_la_facade(p, facade), 2.7):
                        vie.contre("etals", p, facade, 0.0, tirer)
                    etal[c] = s + tirer.uniform(2.9, 3.6)
            if s >= prochains["toile"] and droites and 2.5 < large < 9 and vie.libre("toiles", p, 4.4):
                if tirer.random() < 0.6:
                    vie.en_travers("toiles", p, gauche, droite, tirer)
                prochains["toile"] = s + 4.6
            continue
        if s >= prochains["linge"] and droites and 2.4 < large < 7.5 and vie.libre("linges", p, 9.0):
            vie.en_travers("linges", p, gauche, droite, tirer)
            prochains["linge"] = s + (tirer.uniform(1.5, 3) if tirer.random() < 0.3 else tirer.uniform(18, 45))
        if s >= prochains["arc"] and droites and 2.0 < large < 5.5 and vie.libre("arcs", p, 10.0):
            vie.en_travers("arcs", p, gauche, droite, tirer)
            prochains["arc"] = s + (tirer.uniform(3.5, 5) if tirer.random() < 0.35 else tirer.uniform(20, 50))
        if s >= prochains["pot"]:
            facade = facades_[tirer.randrange(2)]
            if facade[0] and facade[0][0] > 1.0 and vie.libre("pots", p, 3.0):
                vie.contre("pots", p, facade, 0.28, tirer)
            prochains["pot"] = s + tirer.uniform(5, 20)
    if longueur(marchable) > 45 and len(marchable) > 40:
        vie.places["passants"].append([c for p in lisser(marchable)[2:-2:3] for c in cm(*p)])


def main():
    tirer = random.Random(770)
    grille, ville, vie = facades(), muraille(), Vie()
    for marche, ligne in sorted(rues(), key=lambda r: (not r[0], -longueur(r[1]))):
        animer(vie, marche, ligne, grille, ville, tirer)
    SORTIE.write_text(json.dumps(vie.places, separators=(",", ":")))
    print(", ".join(f"{len(v)} {k}" for k, v in vie.places.items()), f"· {SORTIE.stat().st_size // 1024} Ko")


if __name__ == "__main__":
    main()
