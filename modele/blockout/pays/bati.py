"""Ce qui fait d'une emprise une maison de Jérusalem : volumes de hauteurs inégales, parapets, coupoles,
cages d'escalier, cuves, toits de tuile ; et la muraille, ses merlons et ses tours.

Pur Python, en mètres dans les axes de la scène, z vers le haut. Il en sort des volumes et non des triangles :
pose_de_la_ville.py les maille dans Blender, releve_de_la_ville.py les écrit pour la visite, qui les maille à
l'arrivée. Les fenêtres et les portes n'ont pas de géométrie : visite/ville.js les calcule sur le mur.
"""
import math
from typing import NamedTuple

from .geometrie import aire, centre, dans, direct, distance_au_bord, rentrer, scinder, tirage

VIEILLE_VILLE, MODERNE, VILLAGE, REMPART, RUINE = range(5)
ETAGE = 3.1
PARAPET, EPAISSEUR_PARAPET = 0.95, 0.28
EPAISSEUR_DU_TOIT = 0.18
AIRE_D_UN_CORPS = 95        # m² : au-delà, une emprise de la vieille ville est plusieurs maisons mitoyennes
H_REMPART, EPAISSEUR_REMPART = 11.5, 2.8
PAS_DES_TOURS = 75


class Maison(NamedTuple):
    cle: str
    anneau: list            # (x, y)
    trous: list
    sols: list              # le sol sous chaque point de l'anneau
    haut: float
    genre: int
    detaille: bool          # assez près du Temple pour porter parapets, coupoles et cuves
    toit: str = ""          # `roof:shape` d'OSM


MUR, TOIT, TUILES, CUVE, PANNEAU = range(5)
SURFACES = 8                # le poids de la surface dans le code d'un volume
GRAINES = 1024              # et celui de sa graine : le code tient sur seize bits


class Enceinte(NamedTuple):
    """Des murs debout sur un contour, extérieur à droite de la marche."""
    code: int
    accessoire: bool
    anneau: list
    sols: list
    bas: float
    haut: float


class Dalle(NamedTuple):
    code: int
    accessoire: bool
    anneaux: list           # le contour, puis ses trous
    z: float


class Couronne(NamedTuple):
    """Le dessus d'un parapet, entre deux contours de même nombre de points."""
    code: int
    accessoire: bool
    dehors: list
    dedans: list
    z: float


class Pan(NamedTuple):
    code: int
    accessoire: bool
    points: list            # (x, y, z)


class Coupole(NamedTuple):
    code: int
    accessoire: bool
    centre: tuple
    base: float
    rayon: float
    fleche: float


class Fut(NamedTuple):
    code: int
    accessoire: bool
    centre: tuple
    bas: float
    rayon: float
    hauteur: float


def _code(cle, genre):
    return int(tirage(cle, 90) * (GRAINES - 1)) * 8 * SURFACES + genre


def _en(surface, code):
    return code + surface * SURFACES


def boite(volumes, coin, u, v, bas, haut, code, accessoire=True, dessus=MUR):
    """Un pavé posé sur le parallélogramme (coin, coin + u, coin + u + v, coin + v)."""
    (x, y), (ux, uy), (vx, vy) = coin, u, v
    anneau = direct([(x, y), (x + ux, y + uy), (x + ux + vx, y + uy + vy), (x + vx, y + vy)])
    volumes.append(Enceinte(code, accessoire, anneau, [bas] * 4, bas, haut))
    volumes.append(Dalle(_en(dessus, code), accessoire, [anneau], haut))


def _toit_de_tuiles(volumes, anneau, haut, code, debord=0.35):
    """Quatre pans et un faîte sur un quadrilatère, une pointe sur les autres polygones convexes."""
    bord = rentrer(anneau, -debord) or anneau
    code = _en(TUILES, code)
    # Le bord du toit et son dessous : sans eux le jour passait sous les tuiles.
    dessous = haut - EPAISSEUR_DU_TOIT
    volumes.append(Enceinte(code, False, bord, [dessous] * len(bord), dessous, haut))
    volumes.append(Pan(code, False, [(*p, dessous) for p in reversed(bord)]))
    if len(bord) != 4:
        sommet = (*centre(bord), haut + 0.45 * distance_au_bord(centre(bord), bord))
        volumes += [Pan(code, False, [(*p, haut), (*q, haut), sommet]) for p, q in zip(bord, bord[1:] + bord[:1])]
        return
    if math.dist(bord[0], bord[1]) < math.dist(bord[1], bord[2]):
        bord = bord[1:] + bord[:1]
    a, b, c, d = bord
    milieu = lambda p, q: ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    ouest, est = milieu(d, a), milieu(b, c)
    demi_largeur = min(math.dist(d, a), math.dist(b, c)) / 2
    retrait = min(demi_largeur / max(math.dist(ouest, est), 0.1), 0.48)
    faite = haut + 0.5 * demi_largeur
    f0 = (ouest[0] + (est[0] - ouest[0]) * retrait, ouest[1] + (est[1] - ouest[1]) * retrait, faite)
    f1 = (est[0] + (ouest[0] - est[0]) * retrait, est[1] + (ouest[1] - est[1]) * retrait, faite)
    a, b, c, d = ((*p, haut) for p in (a, b, c, d))
    volumes += [Pan(code, False, pan) for pan in ([a, b, f1, f0], [b, c, f1], [c, d, f0, f1], [d, a, f0])]


def _convexe(anneau):
    return all((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0]) > -1e-6
               for p, q, r in zip(anneau, anneau[1:] + anneau[:1], anneau[2:] + anneau[:2]))


def _toit_terrasse(volumes, anneau, trous, haut, code, detaille):
    """Rend le contour et la cote du plancher de la terrasse, ou None sans parapet."""
    dedans = rentrer(anneau, EPAISSEUR_PARAPET) if detaille and not trous else None
    toit = _en(TOIT, code)
    if dedans is None:
        volumes.append(Dalle(toit, False, [anneau, *trous], haut))
        return None
    plancher = haut - PARAPET
    volumes.append(Couronne(toit, False, anneau, dedans, haut))
    volumes.append(Enceinte(toit, False, dedans[::-1], [plancher] * len(dedans), plancher, haut))
    volumes.append(Dalle(toit, False, [dedans], plancher))
    return dedans, plancher


def _meubler_la_terrasse(volumes, cle, terrasse, plancher, genre, code):
    c = centre(terrasse)
    if not dans(c, terrasse):
        return
    rayon = distance_au_bord(c, terrasse)
    coupole = genre == VIEILLE_VILLE and rayon > 1.4 and tirage(cle, 1) < 0.42
    if coupole:
        r = min(rayon * 0.82, 4.2)
        volumes.append(Coupole(_en(TOIT, code), False, c, plancher, r, r * (0.42 + 0.25 * tirage(cle, 2))))
    p, q = max(zip(terrasse, terrasse[1:] + terrasse[:1]), key=lambda cote: math.dist(*cote))
    longueur = math.dist(p, q)
    u = ((q[0] - p[0]) / longueur, (q[1] - p[1]) / longueur)
    v = (-u[1], u[0])
    pose = lambda s, t: (p[0] + u[0] * s + v[0] * t, p[1] + u[1] * s + v[1] * t)
    if not coupole and rayon > 1.9 and longueur > 4.5 and tirage(cle, 3) < 0.55:
        large, profond = 2.3, 2.9
        boite(volumes, pose(0.1, 0.02), (u[0] * profond, u[1] * profond), (v[0] * large, v[1] * large),
              plancher, plancher + 2.35, _code(cle, RUINE), False, TOIT)
    for n in range(int(3.2 * tirage(cle, 4))):
        s = longueur - 0.9 - 1.3 * n
        if s < 3.2 or not dans(pose(s, 0.8), terrasse):
            break
        if genre == MODERNE or tirage(cle, 5) < 0.45:
            _chauffe_eau(volumes, pose(s, 0.8), plancher, code)
        else:
            volumes.append(Fut(_en(CUVE, code), True, pose(s, 0.8), plancher, 0.45, 1.25))


def _chauffe_eau(volumes, c, bas, code):
    """Le doud shemesh : une cuve blanche debout, et son panneau tourné vers le sud."""
    volumes.append(Fut(_en(CUVE, code), True, c, bas + 0.5, 0.28, 1.1))
    x, y = c
    haut_, pied = bas + 1.25, bas + 0.2
    panneau = [(x - 0.5, y - 1.6, pied), (x + 0.5, y - 1.6, pied), (x + 0.5, y - 0.45, haut_), (x - 0.5, y - 0.45, haut_)]
    volumes.append(Pan(_en(PANNEAU, code), True, panneau))


def _sols_de(corps, maison):
    """Le sol sous un point né d'une coupe : celui du plus proche point de l'emprise."""
    return [min(zip(maison.anneau, maison.sols), key=lambda a: math.dist(a[0], p))[1] for p in corps]


def batir(maison):
    """Les volumes d'une maison."""
    anneau, volumes = maison.anneau, []
    if len(anneau) < 3 or aire(anneau) < 3:
        return volumes
    if aire(anneau, signee=True) < 0:
        maison = maison._replace(anneau=anneau[::-1], sols=maison.sols[::-1])
        anneau = maison.anneau
    scindee = maison.genre == VIEILLE_VILLE and maison.detaille and not maison.trous and aire(anneau) > AIRE_D_UN_CORPS
    corps = scinder(anneau, AIRE_D_UN_CORPS, maison.cle) if scindee else [anneau]
    pied = min(maison.sols) - 1
    for i, contour in enumerate(corps):
        cle = f"{maison.cle}/{i}"
        code = _code(cle, maison.genre)
        haut = maison.haut
        if len(corps) > 1:
            haut = max(haut + (tirage(cle, 6) - 0.55) * 2 * ETAGE, max(maison.sols) + ETAGE + PARAPET)
        sols = maison.sols if contour is anneau else _sols_de(contour, maison)
        volumes.append(Enceinte(code, False, contour, sols, pied, haut))
        volumes += [Enceinte(code, False, direct(trou)[::-1], [pied + 1] * len(trou), pied, haut) for trou in maison.trous]
        en_tuiles = maison.toit == "hipped" or tirage(cle, 7) < {MODERNE: 0.16, VIEILLE_VILLE: 0.05}.get(maison.genre, 0.02)
        if en_tuiles and maison.genre != RUINE and not maison.trous and _convexe(contour) and aire(contour) < 700:
            _toit_de_tuiles(volumes, contour, haut, code)
            continue
        terrasse = _toit_terrasse(volumes, contour, maison.trous, haut, code, maison.detaille)
        if terrasse:
            _meubler_la_terrasse(volumes, cle, *terrasse, maison.genre, code)
    return volumes


# --- La muraille ----------------------------------------------------------

def _merlons(p, q, dehors, haut, code, large=1.15, creneau=0.65, epais=0.6, h=1.1):
    volumes = []
    longueur = math.dist(p, q)
    u = ((q[0] - p[0]) / longueur, (q[1] - p[1]) / longueur)
    n = max(1, int(longueur / (large + creneau)))
    pas = longueur / n
    for k in range(n):
        s = k * pas + (pas - large) / 2
        boite(volumes, (p[0] + u[0] * s, p[1] + u[1] * s), (u[0] * large, u[1] * large),
              (-dehors[0] * epais, -dehors[1] * epais), haut, haut + h, code)
    return volumes


def _massif(contour, sols, pied, haut, code):
    return [Enceinte(code, False, contour, sols, pied, haut), Dalle(code, False, [contour], haut)]


def _pan_de_muraille(p, q, dehors, sol, code):
    """Un pan droit et sa cote : le corps, son chemin de ronde, et le parapet crénelé du côté du dehors."""
    pied, haut = min(sol(*p), sol(*q)) - 3, round((sol(*p) + sol(*q)) / 2 + H_REMPART)
    demi = EPAISSEUR_REMPART / 2
    dehors_p, dehors_q = ((r[0] + dehors[0] * demi, r[1] + dehors[1] * demi) for r in (p, q))
    dedans_p, dedans_q = ((r[0] - dehors[0] * demi, r[1] - dehors[1] * demi) for r in (p, q))
    contour = direct([dehors_p, dehors_q, dedans_q, dedans_p])
    volumes = _massif(contour, [sol(*r) for r in contour], pied, haut, code)
    boite(volumes, dehors_p, (q[0] - p[0], q[1] - p[1]), (-dehors[0] * 0.6, -dehors[1] * 0.6), haut, haut + 1.0, code, False)
    return volumes + _merlons(dehors_p, dehors_q, dehors, haut + 1.0, code), haut


def _tour(c, u, dehors, sol, haut, code, large=9.0, saillie=5.0):
    demi = EPAISSEUR_REMPART / 2
    coin = lambda s, t: (c[0] + u[0] * s + dehors[0] * t, c[1] + u[1] * s + dehors[1] * t)
    contour = direct([coin(-large / 2, -demi - 1), coin(large / 2, -demi - 1),
                      coin(large / 2, demi + saillie), coin(-large / 2, demi + saillie)])
    volumes = _massif(contour, [sol(*r) for r in contour], sol(*c) - 4, haut + 2, code)
    for p, q in zip(contour, contour[1:] + contour[:1]):
        longueur = math.dist(p, q)
        volumes += _merlons(p, q, ((q[1] - p[1]) / longueur, -(q[0] - p[0]) / longueur), haut + 2, code)
    return volumes


def rempart(trace, coeur, sol, cle, pan=22.0):
    """La muraille le long de `trace`, tournée à l'opposé de `coeur`, un point de la ville close :
    pour chaque pan, son milieu et ses volumes."""
    depuis_la_tour = PAS_DES_TOURS / 2
    for i, (a, b) in enumerate(zip(trace, trace[1:])):
        longueur = math.dist(a, b)
        if longueur < 0.3:
            continue
        u = ((b[0] - a[0]) / longueur, (b[1] - a[1]) / longueur)
        dehors = (u[1], -u[0])
        if (a[0] - coeur[0]) * dehors[0] + (a[1] - coeur[1]) * dehors[1] < 0:
            dehors = (-dehors[0], -dehors[1])
        n = max(1, round(longueur / pan))
        for k in range(n):
            p, q = ((a[0] + u[0] * longueur * t / n, a[1] + u[1] * longueur * t / n) for t in (k, k + 1))
            milieu = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            code = _code(f"{cle}/{i}/{k}", REMPART)
            volumes, haut = _pan_de_muraille(p, q, dehors, sol, code)
            depuis_la_tour += longueur / n
            if depuis_la_tour > PAS_DES_TOURS and longueur / n > 8:
                depuis_la_tour = 0
                volumes += _tour(milieu, u, dehors, sol, haut, code)
            yield milieu, volumes
