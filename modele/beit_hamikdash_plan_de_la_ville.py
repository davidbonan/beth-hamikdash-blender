#!/usr/bin/env python3
"""La ville autour du Temple sur le plan de la visite : bâtiments, murailles, rues et leurs noms, depuis `pays/`.

    python3 modele/beit_hamikdash_plan_de_la_ville.py        # sans Blender, 2 s

Écrit `visite/plan_de_la_ville.json`, en mètres, dans le repère de `plan.json` : x vers l'est, z vers le sud.

- `tuiles` : les aplats, par carreau de TUILE mètres, pour que la carte n'en peigne que ce qu'elle montre ; les rues par largeur.
- `rues` : une ligne par nom et par tronçon continu, du plus long au plus court, où la carte couche le nom.
"""
import collections
import json
import math
import pathlib

MODELE = pathlib.Path(__file__).resolve().parent
PAYS = MODELE / "pays"
SORTIE = MODELE.parent / "visite" / "plan_de_la_ville.json"
BORNES = ((-1250.0, 900.0), (-950.0, 950.0))      # x puis z : la vieille ville entre ses murs, le mont des Oliviers à l'est
TUILE = 200.0
# Le calage de blockout/pays/calage.py : le rocher, et la géographie tournée autour de lui.
AMA = 0.48
ROCHER_X = (-149 + 0.2) * AMA
ORIENTATION = math.radians(-6.0)
JOINT = 3.0                 # m : deux bouts plus proches que cela sont la même rue
VIRAGE = math.radians(50)   # au-delà, un nom couché sur la ligne se briserait
DEJA_NOMMES = {"Mur des Lamentations"}     # le plan du Temple dit « Kotel »
LONGUEUR_MIN = 18.0         # m : plus court, aucun nom n'y tient à aucune échelle


def vers_la_visite(point):
    est, nord = point
    return (ROCHER_X + est * math.cos(ORIENTATION) - nord * math.sin(ORIENTATION),
            -(est * math.sin(ORIENTATION) + nord * math.cos(ORIENTATION)))


def dans_les_bornes(points):
    return any(bas <= x <= haut and gauche <= z <= droite for (bas, haut), (gauche, droite) in [BORNES] for x, z in points)


def trait(points, ferme=False):
    return "M" + "L".join(f"{x:.1f} {z:.1f}" for x, z in points) + ("Z" if ferme else "")


def tuile_de(points):
    return tuple(math.floor(sum(c) / len(points) / TUILE) for c in zip(*points))


def tuiles():
    """{(i, j): {"batiments": d, "verdures": d, "rues": {largeur: d}}}"""
    carreaux = collections.defaultdict(lambda: {"batiments": "", "verdures": "", "places": "", "rues": collections.defaultdict(str)})
    for b in json.loads((PAYS / "batiments.json").read_text()):
        anneau = [vers_la_visite(p) for p in b["anneau"]]
        if dans_les_bornes(anneau):
            carreaux[tuile_de(anneau)]["batiments"] += trait(anneau, True)
    sol = json.loads((PAYS / "rues.json").read_text())
    for cle, contours in (("verdures", [v[1] for v in sol["verdures"]]), ("places", sol["places"])):
        for contour in contours:
            anneau = [vers_la_visite(p) for p in contour]
            if dans_les_bornes(anneau):
                carreaux[tuile_de(anneau)][cle] += trait(anneau, True)
    for genre in ("chaussees", "pavees"):
        for largeur, trace in sol[genre]:
            ligne = [vers_la_visite(p) for p in trace]
            if dans_les_bornes(ligne):
                carreaux[tuile_de(ligne)]["rues"][f"{genre} {largeur:g}"] += trait(ligne)
    return [{cle: valeur for cle, valeur in c.items() if valeur} for _, c in sorted(carreaux.items())]


def longueur(ligne):
    return sum(math.dist(a, b) for a, b in zip(ligne, ligne[1:]))


def chainer(lignes):
    """Bout à bout, les tronçons qui se touchent ; un carrefour garde la suite la plus droite, prise en premier."""
    restantes = sorted(lignes, key=longueur, reverse=True)
    chaines = []
    while restantes:
        chaine = restantes.pop(0)
        prolongee = True
        while prolongee:
            prolongee = False
            for autre in restantes:
                for candidat in (autre, autre[::-1]):
                    if math.dist(chaine[-1], candidat[0]) < JOINT:
                        chaine = chaine + candidat[1:]
                    elif math.dist(chaine[0], candidat[-1]) < JOINT:
                        chaine = candidat[:-1] + chaine
                    else:
                        continue
                    restantes.remove(autre)
                    prolongee = True
                    break
                if prolongee:
                    break
        chaines.append(chaine)
    return chaines


def couper_aux_virages(ligne):
    """Là où la rue tourne trop court, ou revient sur elle-même, le nom s'arrête et reprend."""
    morceaux, courant = [], [ligne[0]]
    for a, b, c in zip(ligne, ligne[1:], [*ligne[2:], None]):
        courant.append(b)
        if c is None:
            break
        virage = math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0])
        if abs(math.remainder(virage, math.tau)) > VIRAGE:
            morceaux.append(courant)
            courant = [b]
    return [*morceaux, courant]


def adoucir(ligne):
    """Deux passes de Chaikin : les lettres ne se cassent pas au sommet d'un angle."""
    for _ in range(2):
        if len(ligne) < 3:
            return ligne
        coupes = [((3 * ax + bx) / 4, (3 * az + bz) / 4, (ax + 3 * bx) / 4, (az + 3 * bz) / 4)
                  for (ax, az), (bx, bz) in zip(ligne, ligne[1:])]
        ligne = [ligne[0], *[p for x0, z0, x1, z1 in coupes for p in ((x0, z0), (x1, z1))], ligne[-1]]
    return ligne


def rues_nommees():
    par_nom = collections.defaultdict(list)
    for rue in json.loads((PAYS / "noms_des_rues.json").read_text()):
        ligne = [vers_la_visite(p) for p in rue["trace"]]
        if dans_les_bornes(ligne) and rue["nom"]["fr"] not in DEJA_NOMMES:
            par_nom[tuple(rue["nom"].values())].append((rue["largeur"], ligne))
    rues = []
    for (fr, he, en), troncons in par_nom.items():
        largeur = max(l for l, _ in troncons)
        for chaine in chainer([ligne for _, ligne in troncons]):
            for morceau in couper_aux_virages(chaine):
                if longueur(morceau) >= LONGUEUR_MIN:
                    rues.append({"nom": {"fr": fr, "he": he, "en": en}, "largeur": largeur,
                                 "ligne": [[round(x, 1), round(z, 1)] for x, z in adoucir(morceau)]})
    return sorted(rues, key=lambda r: (-r["largeur"], -longueur(r["ligne"])))


def main():
    murailles = [[vers_la_visite(p) for p in trace] for trace in json.loads((PAYS / "pays.json").read_text())["murailles"]]
    (x0, x1), (z0, z1) = BORNES
    ville = dict(min=[x0, z0], max=[x1, z1], tuiles=tuiles(), murailles="".join(map(trait, murailles)), rues=rues_nommees())
    SORTIE.write_text(json.dumps(ville, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(ville['tuiles'])} tuiles, {len(ville['rues'])} noms couchés, {SORTIE.stat().st_size // 1024} Ko")


if __name__ == "__main__":
    main()
