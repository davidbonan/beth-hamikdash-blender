import math

import bmesh

from .gravures import _repere
from .volumes import courbe, fondre, mesh_from_pydata

# Le palmier sculpté en haut relief : « תִּמֹרָה — צורת דקל » (Ye'hezkel 40:16 ; 41:26). Le relief gravé de `timora` ne
# creuse que quelques centimètres ; à l'échelle d'une façade de cent amot il ne porte pas d'ombre.
PALMES = ((138, 0.72), (112, 0.92), (88, 1.0), (65, 1.0), (43, 1.0), (21, 1.0))   # (angle depuis la verticale, longueur), les plus basses d'abord
# Le tronc tourne de dix degrés par pan ; écailles et folioles, plus franches, gardent leur arête.
PLI_DU_STIPE = math.radians(14)
PALMETTE = ((100, 0.62), (76, 0.84), (50, 0.96), (25, 1.0))      # la même tête sans palmes tombantes, pour une frise


def _palme(angle, longueur, largeur, niveau, crans):
    """Une palme (sommets (u, z, d), faces) partant de l'origine : nervure saillante, folioles en dents, bords au mur.
    `angle` : la direction du départ depuis la verticale ; elle retombe d'autant plus qu'elle est couchée."""
    a = math.radians(angle)
    dehors, haut = math.sin(a), math.cos(a)
    axe = courbe((0.0, 0.0, 0.0), (dehors * longueur * 0.55, (haut * 0.62 + 0.24 * abs(dehors)) * longueur, 0.0),
                 (dehors * longueur, (haut - 0.22 * abs(dehors)) * longueur, 0.0), crans)
    verts = []
    for k, (u, z, _) in enumerate(axe):
        t = k / crans
        avant, apres = axe[min(k + 1, crans)], axe[max(k - 1, 0)]
        du, dz = avant[0] - apres[0], avant[1] - apres[1]
        n = math.hypot(du, dz) or 1.0
        du, dz = du / n, dz / n
        demi = largeur * math.sin(math.pi * min(1.0, 0.10 + 0.90 * t)) ** 0.55 * (1.0 if k % 2 else 0.42) + 0.02 * largeur
        fuite = 0.8 * demi if k % 2 else 0.0
        bord, dos = niveau * (0.55 - 0.15 * t), niveau * (1.0 - 0.25 * t)
        gauche, droite = (u - dz * demi + du * fuite, z + du * demi + dz * fuite), (u + dz * demi + du * fuite, z - du * demi + dz * fuite)
        verts += [(*gauche, 0.0), (*gauche, bord), (u, z, dos), (*droite, bord), (*droite, 0.0)]
    faces = [[5 * k + j, 5 * k + j + 1, 5 * k + j + 6, 5 * k + j + 5] for k in range(crans) for j in range(4)]
    return verts, faces + [[4, 3, 2, 1, 0], [5 * crans + j for j in range(5)]]


def _stipe(rayon, z0, z1, pas):
    """Un demi-tronc annelé, du pied `z0` à la tête `z1` : chaque écaille s'évase puis se retire."""
    n, cotes = max(2, round((z1 - z0) / pas)), 18
    anneaux = []
    for k in range(n):
        zb, h, r = z0 + (z1 - z0) * k / n, (z1 - z0) / n, rayon * (1.0 - 0.25 * k / n)
        anneaux += [(r * 0.80, zb), (r, zb + 0.82 * h), (r * 0.80, zb + h)]
    verts = [(r * math.cos(math.pi * j / cotes), z, r * math.sin(math.pi * j / cotes)) for r, z in anneaux for j in range(cotes + 1)]
    w = cotes + 1
    return verts, [[i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1] for i in range(len(anneaux) - 1) for j in range(cotes)]


def _regime(u, z, taille):
    """Un régime de dattes pendu sous les palmes."""
    cotes, profil = 6, ((0.0, 0.0), (0.16, -0.18), (0.24, -0.5), (0.18, -0.8), (0.0, -1.0))
    verts = [(u + taille * r * math.cos(2 * math.pi * j / cotes), z + taille * h, 0.12 * taille + taille * r * math.sin(2 * math.pi * j / cotes))
             for r, h in profil for j in range(cotes)]
    return verts, [[i * cotes + j, i * cotes + (j + 1) % cotes, (i + 1) * cotes + (j + 1) % cotes, (i + 1) * cotes + j]
                   for i in range(len(profil) - 1) for j in range(cotes)]


def _tourner_dehors(maillage):
    """Chaque face vers le dehors : la visite ne montre pas l'envers."""
    relief = bmesh.new()
    relief.from_mesh(maillage)
    bmesh.ops.recalc_face_normals(relief, faces=relief.faces)
    relief.to_mesh(maillage)
    relief.free()


def _sculpter(nom, paroi, morceaux, col, mat):
    point, _, normale = _repere(paroi)
    verts, faces = fondre(morceaux)
    monde = [tuple(point(u, z, 0.0) + normale * d) for u, z, d in verts]
    o = mesh_from_pydata(nom, monde, faces, col, mat)
    o.data.validate()
    _tourner_dehors(o.data)
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=PLI_DU_STIPE)
    o["sans_biseau"] = True
    return o


def couronne_de_palmes(centre, rayon, saillie, palmes=PALMES, crans=14):
    """Les `palmes` d'une tête de dattier autour de `centre` = (u, z), les plus couchées dessous."""
    (u, z), morceaux = centre, []
    for rang, (angle, part) in enumerate(palmes):
        for cote in (-1, 1):
            niveau = saillie * (0.55 + 0.45 * rang / (len(palmes) - 1))
            verts, faces = _palme(cote * angle, rayon * part, rayon * 0.13, niveau, crans)
            morceaux.append(([(u + a, z + b, d) for a, b, d in verts], faces))
    verts, faces = _palme(0.0, rayon, rayon * 0.13, saillie * 1.05, crans)
    return morceaux + [([(u + a, z + b, d) for a, b, d in verts], faces)]


def dattier_sculpte(nom, paroi, pied, dimensions, col, mat):
    """Un dattier entier, en haut relief sur `paroi` ; `pied` = (u, z), `dimensions` = (hauteur, rayon des palmes, saillie)."""
    (u, z), (hauteur, rayon, saillie) = pied, dimensions
    tete = z + hauteur - rayon
    stipe, faces = _stipe(rayon * 0.28, z, tete + 0.15 * rayon, rayon * 0.34)
    morceaux = [([(u + a, b, d) for a, b, d in stipe], faces)]
    morceaux += [_regime(u + c * rayon * 0.34, tete - 0.05 * rayon, rayon * 0.6) for c in (-1, 1)]
    return _sculpter(nom, paroi, morceaux + couronne_de_palmes((u, tete), rayon, saillie), col, mat)


def palme_de_frise(nom, paroi, centre, dimensions, col, mat):
    """La palmette, tête de dattier ouverte vers le haut sur un court pied ; `centre` = (u, z du pied), `dimensions` = (hauteur, saillie)."""
    (u, z), (hauteur, saillie) = centre, dimensions
    rayon = hauteur * 0.64
    stipe, faces = _stipe(hauteur * 0.10, z, z + hauteur * 0.42, hauteur * 0.14)
    return _sculpter(nom, paroi, [([(u + a, b, d) for a, b, d in stipe], faces)]
                     + couronne_de_palmes((u, z + hauteur * 0.36), rayon, saillie, PALMETTE, crans=9), col, mat)


def _feuille_de_chapiteau(largeur, hauteur, jet, crans=10):
    """Une feuille de palme dressée contre la corbeille, qui s'en écarte et retombe : (sommets (u, z, d), faces)."""
    def axe(t):
        return hauteur * math.sin(t * math.pi * 0.62), 0.10 + jet * t ** 2.6

    verts = []
    for k in range(crans + 1):
        t = k / crans
        z, d = axe(t)
        (z0, d0), (z1, d1) = axe(max(t - 0.01, 0.0)), axe(t + 0.01)
        pas = math.hypot(z1 - z0, d1 - d0)
        # L'épaisseur se prend en travers de la feuille : prise vers le dehors, elle s'annule où la feuille se couche, et la pointe cuit noire.
        vers_z, vers_d = (d0 - d1) / pas, (z1 - z0) / pas
        demi = largeur / 2 * (0.80 + 0.35 * math.sin(math.pi * t * 0.9)) * (1.0 - t ** 5) + 0.02
        demi *= 1.0 if k % 2 else 0.88
        nervure, dos = (z + 0.16 * vers_z, d + 0.16 * vers_d), (z - 0.22 * vers_z, d - 0.22 * vers_d)
        verts += [(-demi, z, d), (0.0, *nervure), (demi, z, d), (demi, *dos), (-demi, *dos)]
    faces = [[5 * k + j, 5 * k + (j + 1) % 5, 5 * k + 5 + (j + 1) % 5, 5 * k + 5 + j] for k in range(crans) for j in range(5)]
    return verts, faces + [[0, 4, 3, 2, 1], [5 * crans + j for j in range(5)]]


def rang_de_feuilles(nom, paroi, travee, elan, col, mat):
    """Un rang de feuilles de chapiteau sur `travee` = (u0, u1, nombre), d'`elan` = (z, hauteur, jet)."""
    (u0, u1, nombre), (z, hauteur, jet) = travee, elan
    pas = (u1 - u0) / nombre
    morceaux = []
    for k in range(nombre):
        verts, faces = _feuille_de_chapiteau(abs(pas) * 0.96, hauteur, jet)
        morceaux.append(([(u0 + pas * (k + 0.5) + a, z + b, d) for a, b, d in verts], faces))
    return _sculpter(nom, paroi, morceaux, col, mat)
