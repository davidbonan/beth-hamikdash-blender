"""Repère d'armature : devant = -Y, gauche = +X, haut = +Z. Une règle rend la matrice de son os à partir de sa base nulle."""
import math
from typing import NamedTuple

import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Matrix, Quaternion, Vector

TOUR = 2.0 * math.pi
DEVANT = Vector((0.0, -1.0, 0.0))
GAUCHE = Vector((1.0, 0.0, 0.0))
HAUT = Vector((0.0, 0.0, 1.0))
COUDE = Vector((-1.0, 0.0, 0.0))
GENOU = Vector((1.0, 0.0, 0.0))


def lisse(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


# Chaque oscillation fait un nombre entier de tours dans la boucle : la fin rejoint le début.
class Horloge:
    def __init__(self, duree):
        self.duree = duree

    def onde(self, t, periode, phase=0.0):
        tours = max(1, round(self.duree / periode))
        return math.sin(2.0 * math.pi * (tours * t / self.duree + phase))


class Squelette:
    def __init__(self, rig):
        self.rig = rig
        self.ordre = []

        def descendre(os_):
            self.ordre.append(os_)
            # Les jambes d'abord : le coude doit savoir où sont les cuisses.
            for enfant in sorted(os_.children, key=lambda b: not b.name.startswith("thigh")):
                descendre(enfant)

        for os_ in rig.data.bones:
            if os_.parent is None:
                descendre(os_)
        self.repos = {b.name: b.matrix_local.copy() for b in self.ordre}
        self.relatif = {b.name: (b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local.copy())
                        for b in self.ordre}
        self.parent = {b.name: b.parent.name if b.parent else None for b in self.ordre}
        self.longueur = {b.name: b.length for b in self.ordre}

    def tete(self, nom):
        return self.repos[nom].translation.copy()

    def queue(self, nom):
        return self.repos[nom] @ Vector((0.0, self.longueur[nom], 0.0))

    def resoudre(self, regles):
        poses, bases = {}, {}
        for os_ in self.ordre:
            nom = os_.name
            parent = self.parent[nom]
            propagee = poses[parent] @ self.relatif[nom] if parent else self.repos[nom].copy()
            regle = regles.get(nom)
            pose = regle(propagee, poses) if regle else propagee
            poses[nom] = pose
            bases[nom] = propagee.inverted() @ pose
        return poses, bases


def tourner(m, axe, angle, pivot=None):
    if not angle:
        return m
    pivot = m.translation.copy() if pivot is None else pivot
    return Matrix.Translation(pivot) @ Matrix.Rotation(angle, 4, axe) @ Matrix.Translation(-pivot) @ m


def orienter(m, rotation):
    r = rotation.to_matrix().to_4x4() if isinstance(rotation, Quaternion) else rotation.to_4x4()
    sortie = r @ m.to_3x3().to_4x4()
    sortie.translation = m.translation
    return sortie


def viser(m, cible, torsion=0.0):
    tete = m.translation
    d = cible - tete
    if d.length < 1e-6:
        return m
    d.normalize()
    y = m.col[1].to_3d().normalized()
    sortie = orienter(m, y.rotation_difference(d))
    return orienter(sortie, Quaternion(d, torsion)) if torsion else sortie


def deux_os(racine, cible, l1, l2, pole):
    d = cible - racine
    distance = min(max(d.length, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9995)
    u = d.normalized()
    a = (l1 * l1 + distance * distance - l2 * l2) / (2.0 * distance)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    p = pole - u * pole.dot(u)
    p = p.normalized() if p.length > 1e-6 else u.orthogonal().normalized()
    return racine + u * a + p * h, racine + u * distance


def lire(valeur, poses):
    return valeur(poses) if callable(valeur) else valeur


def angle_autour(axe, actuelle, voulue):
    a = actuelle - axe * actuelle.dot(axe)
    b = voulue - axe * voulue.dot(axe)
    if a.length < 1e-5 or b.length < 1e-5:
        return 0.0
    angle = a.normalized().angle(b.normalized())
    return -angle if a.cross(b).dot(axe) < 0.0 else angle


# À demi-part, +180° et -180° font deux torsions opposées : la part s'efface avant ce demi-tour, et l'os ne saute pas de l'une à l'autre.
def part_du_tour(angle, part):
    marge = math.pi / 2.0 * min(4.0 * (1.0 - part), 1.0)
    return angle * part * (1.0 - lisse((abs(angle) - math.pi + marge) / marge)) if marge > 1e-6 else angle


def rouler(m, actuelle, voulue, part=1.0):
    axe = m.col[1].to_3d().normalized()
    return tourner(m, axe, part_du_tour(angle_autour(axe, actuelle, voulue), part))


# Viser seul laisse la torsion de l'os au hasard : `charniere`, normale du plan de flexion au repos, la fixe ; le pôle donne ce plan, même au membre tendu.
def chaine(squelette, haut, bas, cible, pole, charniere):
    etat = {}

    def plier(m, os_):
        locale = squelette.repos[os_].to_3x3().inverted() @ charniere
        return rouler(m, m.to_3x3() @ locale, etat["normale"])

    def regle_haut(propagee, poses):
        racine, voulue = propagee.translation.copy(), lire(cible, poses)
        axe = (voulue - racine).normalized()
        vers_le_pli = lire_le_pole(pole, poses, axe)
        milieu, bout = deux_os(racine, voulue, squelette.longueur[haut], squelette.longueur[bas], vers_le_pli)
        etat.update(bout=bout, normale=vers_le_pli.cross(axe))
        return plier(viser(propagee, milieu), haut)

    def regle_bas(propagee, poses):
        return plier(viser(propagee, etat["bout"]), bas)

    return {haut: regle_haut, bas: regle_bas}


# Deux règles sur un même os s'enchaînent dans l'ordre donné.
def composer(*groupes):
    sortie = {}
    for groupe in groupes:
        for nom, regle in groupe.items():
            if nom in sortie:
                avant = sortie[nom]
                sortie[nom] = (lambda a, b: lambda m, poses: b(a(m, poses), poses))(avant, regle)
            else:
                sortie[nom] = regle
    return sortie


LATERAL = Vector((0.0, 1.0, 0.0))
DOIGTS = ("index", "middle", "ring", "pinky")
# Part de la flexion d'un doigt à chaque phalange, et d'un doigt à l'autre : la main détendue plie plus vers l'auriculaire.
PHALANGES = (0.8, 1.15, 0.75)
CASCADE = {"index": 0.85, "middle": 1.0, "ring": 1.1, "pinky": 1.2}
POUCE = (0.55, 0.55, 0.65)
DEMI_DOIGT = 0.010


DEMI_ECART, PIEDS_OUVERTS = 0.095, math.radians(9.0)   # m, de l'axe du corps à la cheville
GENOUX_OUVERTS = 0.45


class Acteur:
    def __init__(self, squelette, sol, humeur=0.0):
        """`humeur` : où il en est de son propre balancement, pour que des voisins ne bougent pas ensemble."""
        sq = self.sq = squelette
        self.sol, self.humeur = sol, humeur
        self.cheville = {c: sq.tete(f"foot_{c}") for c in "lr"}
        self.balle = {c: sq.tete(f"ball_{c}") for c in "lr"}
        self.orteil = {c: sq.queue(f"ball_{c}") for c in "lr"}
        self.poignet = {c: sq.tete(f"hand_{c}") for c in "lr"}
        self.epaule = {c: sq.tete(f"upperarm_{c}") for c in "lr"}
        self._se_tenir()
        self.bassin = sq.tete("pelvis")
        self.nuque = sq.tete("neck_01")
        self.paume, self.jointure = {}, {}
        for c, s in (("l", 1.0), ("r", -1.0)):
            long_doigt = (sq.tete(f"middle_02_{c}") - sq.tete(f"middle_01_{c}")).normalized()
            travers = (sq.tete(f"index_01_{c}") - sq.tete(f"pinky_01_{c}")).normalized()
            normale = long_doigt.cross(travers).normalized()
            if normale.x * -s < 0.0:
                normale = -normale
            self.paume[c] = normale
            self.jointure[c] = long_doigt
        # L'axe de flexion de chaque phalange, dans son propre plan : un axe commun à la main vrillait les doigts écartés.
        # Le pouce, hors du plan de la paume, plie autour du x de ses os (vérifié au rendu, des deux côtés).
        self.flechir = {}
        for c in "lr":
            for k in (1, 2, 3):
                self.flechir[f"thumb_{k:02d}_{c}"] = Vector((1.0, 0.0, 0.0))
                for doigt in DOIGTS:
                    nom = f"{doigt}_{k:02d}_{c}"
                    long_ = sq.repos[nom].col[1].to_3d().normalized()
                    self.flechir[nom] = sq.repos[nom].to_3x3().inverted() @ long_.cross(self.paume[c]).normalized()
        self.prises, self.postures = {}, {}

    def _se_tenir(self):
        """L'ossature se tient jambes écartées, pour la couture ; un homme, les pieds sous les hanches."""
        for c, s in (("l", 1.0), ("r", -1.0)):
            talon, long_ = self.cheville[c], self.balle[c] - self.cheville[c]
            la = Vector((s * DEMI_ECART, talon.y, talon.z))
            tourne = Matrix.Rotation(math.atan2(-long_.x, -long_.y) + s * PIEDS_OUVERTS, 3, "Z")
            self.balle[c], self.orteil[c] = (la + tourne @ (p - talon) for p in (self.balle[c], self.orteil[c]))
            self.cheville[c] = la

    def au(self, os_, point):
        inverse = self.sq.repos[os_].inverted()
        return lambda poses: poses[os_] @ (inverse @ point)

    def racine_du_bras(self, cote):
        return lambda poses: (poses[f"clavicle_{cote}"] @ self.sq.relatif[f"upperarm_{cote}"]).translation

    def repere(self, os_, matrice):
        passage = self.sq.repos[os_].inverted() @ matrice
        return lambda poses: poses[os_] @ passage

    def dans(self, os_, poses, vecteur):
        return poses[os_].to_3x3() @ (self.sq.repos[os_].to_3x3().inverted() @ vecteur)


# Colonnes : le long des doigts, hors de la paume, en travers.
def repere_de_la_main(doigts, paume):
    paume = paume.normalized()
    doigts = (doigts - paume * doigts.dot(paume)).normalized()
    return Matrix((doigts, paume, doigts.cross(paume))).transposed()


def bassin(decalage=Vector(), lacet=0.0, tangage=0.0, roulis=0.0):
    def regle(m, poses):
        m = tourner(tourner(tourner(m, HAUT, lacet), GAUCHE, tangage), LATERAL, roulis)
        return Matrix.Translation(decalage) @ m
    return {"pelvis": regle}


def buste(flexion=0.0, inclinaison=0.0, torsion=0.0, parts=(0.25, 0.35, 0.40)):
    regles = {}
    for nom, part in zip(("spine_01", "spine_02", "spine_03"), parts):
        regles[nom] = (lambda p: lambda m, poses: tourner(tourner(tourner(m, GAUCHE, flexion * p),
                                                                  LATERAL, inclinaison * p), HAUT, torsion * p))(part)
    return regles


def tete(flexion=0.0, lacet=0.0, inclinaison=0.0):
    regles = {}
    for nom, part in (("neck_01", 0.4), ("head", 0.6)):
        regles[nom] = (lambda p: lambda m, poses: tourner(tourner(tourner(m, HAUT, lacet * p), GAUCHE, flexion * p),
                                                          LATERAL, inclinaison * p))(part)
    return regles


def accroupi(acteur, hanche):
    """De 0, debout, à 1, d'après la hauteur de la hanche."""
    return lisse((0.80 - (hanche.z - acteur.sol) / (acteur.sq.longueur["thigh_l"] + acteur.sq.longueur["calf_l"])) / 0.28)


def genou_vers(acteur, cote, hanche, cheville):
    """Accroupi, les genoux s'ouvrent et le buste passe entre eux ; debout, assis, ou le pied loin derrière, ils regardent devant."""
    devant = hanche.y - cheville.y
    ouvert = GENOUX_OUVERTS * accroupi(acteur, hanche) * (1.0 - lisse(-devant / 0.20)) * (1.0 - lisse((devant - 0.32) / 0.14))
    return DEVANT + GAUCHE * ((1.0 if cote == "l" else -1.0) * (0.12 + ouvert))


# `tangage` > 0 lève la pointe autour du talon, ou le talon autour de la balle.
def pied(acteur, cote, decalage=Vector(), tangage=0.0, pivot="talon", sol=0.0):
    a = acteur
    points = [a.cheville[cote], a.balle[cote], a.orteil[cote]]
    points = [p + decalage + Vector((0.0, 0.0, sol)) for p in points]
    if tangage:
        centre = points[1] if pivot == "balle" else Vector((points[0].x, points[0].y + 0.05, a.sol + decalage.z + sol))
        r = Matrix.Rotation(-tangage if pivot == "talon" else tangage, 3, GAUCHE)
        points = [centre + r @ (p - centre) for p in points]
    cheville, balle, orteil = points
    haut, bas = f"thigh_{cote}", f"calf_{cote}"

    def genou(poses):
        return genou_vers(a, cote, (poses[a.sq.parent[haut]] @ a.sq.relatif[haut]).translation, cheville)
    regles = chaine(a.sq, haut, bas, cheville, genou, GENOU)
    regles[f"foot_{cote}"] = lambda m, poses: viser(m, balle)
    regles[f"ball_{cote}"] = lambda m, poses: viser(m, orteil)
    return regles


# La main devant soi, vers la taille : le coude s'y écrit, et la rotation qui mène le bras ailleurs l'y mène aussi. Son seul point aveugle est en haut dans le dos.
MAIN_DEVANT_SOI = Vector((0.15, -0.75, -0.65)).normalized()
COUDE_NATUREL = Vector((0.3, 1.0, -0.3))
# rad, du bras qui pend : en deçà le coude est derrière quoi qu'on lui demande, sans quoi l'épaule tournait d'un quart de tour à la fin de chaque geste.
PENDANT, LEVE = math.radians(10.0), math.radians(95.0)


class Coude(NamedTuple):
    """De quel côté il plie, pour un bras tourné vers `axe`. `prefere` : la main devant soi, bras gauche, dans le repère du buste."""
    acteur: object
    cote: str
    prefere: Vector

    def vers(self, poses, axe):
        miroir = Vector((1.0 if self.cote == "l" else -1.0, 1.0, 1.0))
        devant = MAIN_DEVANT_SOI * miroir
        du_buste = poses["spine_03"].to_3x3() @ self.acteur.sq.repos["spine_03"].to_3x3().inverted()
        bras_ = du_buste.inverted() @ axe
        prefere = COUDE_NATUREL.lerp(self.prefere, lisse((bras_.angle(-HAUT) - PENDANT) / (LEVE - PENDANT))) * miroir
        return du_buste @ (devant.rotation_difference(bras_) @ (prefere - devant * prefere.dot(devant)))


def lire_le_pole(pole, poses, axe):
    return pole.vers(poses, axe) if isinstance(pole, Coude) else lire(pole, poses)


def pole_du_bras(acteur, cote):
    return Coude(acteur, cote, COUDE_NATUREL)


# m, de l'axe de la cuisse à celui de l'avant-bras : les deux chairs et le lin entre elles.
HORS_DE_LA_CUISSE = 0.14
TOURS_DU_COUDE = np.radians(np.arange(-110.0, 111.0, 5.0))
VERS_LE_DEDANS, INDIFFERENCE_DU_COUDE = 3.0, math.radians(6.0) ** 2


def entre_segments(departs, bout, a, b):
    """De chaque segment `departs[k]`–`bout` au segment `a`–`b`."""
    d1, d2, r = bout - departs, b - a, departs - a
    aa, bb, cc = (d1 * d1).sum(1), d1 @ d2, (d1 * r).sum(1)
    ee, ff = d2 @ d2, r @ d2
    s = np.clip((bb * ff - cc * ee) / np.maximum(aa * ee - bb * bb, 1e-9), 0.0, 1.0)
    t = np.clip((bb * s + ff) / ee, 0.0, 1.0)
    s = np.clip((bb * t - cc) / aa, 0.0, 1.0)
    return np.linalg.norm(r + d1 * s[:, None] - d2 * t[:, None], axis=1)


def coude_hors_des_cuisses(acteur, cote, cible, pole):
    """Le coude tourne autour du bras, le moins possible, jusqu'à ce que l'avant-bras passe à côté de la cuisse."""
    l1, l2 = acteur.sq.longueur[f"upperarm_{cote}"], acteur.sq.longueur[f"lowerarm_{cote}"]
    epaule, dehors = acteur.racine_du_bras(cote), GAUCHE * (1.0 if cote == "l" else -1.0)

    def regle(poses):
        racine, voulue = epaule(poses), lire(cible, poses)
        axe = (voulue - racine).normalized()
        voulu = lire_le_pole(pole, poses, axe)
        pli = voulu - axe * voulu.dot(axe)
        if pli.length < 1e-6:
            return voulu
        pli.normalize()
        travers = axe.cross(pli)
        coude, poignet = deux_os(racine, voulue, l1, l2, pli)
        centre = racine + axe * (coude - racine).dot(axe)
        plis = np.outer(np.cos(TOURS_DU_COUDE), pli) + np.outer(np.sin(TOURS_DU_COUDE), travers)
        coudes = np.array(centre) + (coude - centre).length * plis
        manque = np.zeros(len(TOURS_DU_COUDE))
        for jambe in "lr":
            hanche, genou = (np.array(poses[f"{os_}_{jambe}"].translation) for os_ in ("thigh", "calf"))
            manque = np.maximum(manque, HORS_DE_LA_CUISSE - entre_segments(coudes, np.array(poignet), hanche, genou))
        if not manque.any():
            return voulu
        dedans = np.maximum(plis @ np.array(-dehors) - max(-pli.dot(dehors), 0.0), 0.0)
        effort = TOURS_DU_COUDE ** 2 + VERS_LE_DEDANS * dedans ** 2 + (12.0 * manque / HORS_DE_LA_CUISSE) ** 2
        poids = np.exp((effort.min() - effort) / INDIFFERENCE_DU_COUDE)
        tour = float((TOURS_DU_COUDE * poids).sum() / poids.sum())
        return pli * math.cos(tour) + travers * math.sin(tour)
    return regle


# rad : ce que la clavicule monte pour un bras à la verticale ; d'où elle part et où elle arrive, du bras qui pend.
MONTEE_DE_L_EPAULE = 0.48
EPAULE_QUI_PART, EPAULE_EN_HAUT = math.radians(75.0), math.radians(160.0)


def epaule_qui_suit(acteur, cote, cible):
    """L'épaule monte avec le bras : sans elle, levé, il semble partir de la poitrine."""
    sq, nom = acteur.sq, f"clavicle_{cote}"
    portee = sq.longueur[f"upperarm_{cote}"] + sq.longueur[f"lowerarm_{cote}"]

    def regle(_, poses):
        au_repos = poses[sq.parent[nom]] @ sq.relatif[nom]
        bras_, haut = lire(cible, poses) - (au_repos @ sq.relatif[f"upperarm_{cote}"]).translation, acteur.dans("spine_03", poses, HAUT)
        leve = lisse((bras_.angle(-haut, 0.0) - EPAULE_QUI_PART) / (EPAULE_EN_HAUT - EPAULE_QUI_PART))
        # La main à l'épaule, le coude est en bas : elle n'a pas à monter.
        return tourner(au_repos, au_repos.col[1].to_3d().cross(haut).normalized(), MONTEE_DE_L_EPAULE * leve * lisse((bras_.length / portee - 0.35) / 0.30))
    return {nom: regle}


def bras(acteur, cote, cible, pole=None):
    libre = coude_hors_des_cuisses(acteur, cote, cible, pole or pole_du_bras(acteur, cote))
    return {**epaule_qui_suit(acteur, cote, cible), **chaine(acteur.sq, f"upperarm_{cote}", f"lowerarm_{cote}", cible, libre, COUDE)}


def bras_ballant(acteur, cote, avance=0.0, ecart=0.0, hauteur=0.0):
    s = 1.0 if cote == "l" else -1.0
    point = acteur.poignet[cote] + DEVANT * avance + GAUCHE * (s * ecart) + HAUT * hauteur
    return bras(acteur, cote, acteur.au("spine_03", point))


# La moitié du tour se fait dans l'avant-bras. Tournée vers où pointent les doigts, la paume n'a plus de sens : elle y garde celui du bras.
def paume(acteur, cote, direction, part=1.0):
    main, coude = f"hand_{cote}", f"lowerarm_{cote}"
    locale = acteur.sq.repos[main].to_3x3().inverted() @ acteur.paume[cote]

    def vers(m, actuelle, poses, combien):
        voulue = lire(direction, poses).normalized()
        return rouler(m, actuelle, voulue, combien * lire(part, poses) * en_travers(m.col[1].to_3d().normalized(), voulue))
    return {coude: lambda m, poses: vers(m, (m @ acteur.sq.relatif[main]).to_3x3() @ locale, poses | {coude: m}, PRONATION_DANS_L_AVANT_BRAS),
            main: lambda m, poses: vers(m, m.to_3x3() @ locale, poses, 1.0)}


# `tour` depuis la paume en dedans, comme elle est le bras pendant ou tendu devant ; positif, elle va vers le bas, puis vers l'avant quand la main se lève.
def paume_tournee(acteur, cote, tour):
    s = 1.0 if cote == "l" else -1.0

    def en_dedans(m):
        axe = m.col[1].to_3d().normalized()
        return axe, DEVANT.rotation_difference(axe) @ (GAUCHE * -s)

    def regle(m, poses):
        axe, dedans = en_dedans(m)
        actuelle = acteur.dans(f"hand_{cote}", {f"hand_{cote}": m}, acteur.paume[cote])
        return rouler(m, actuelle, Quaternion(axe, tour * s) @ dedans)
    return {f"hand_{cote}": regle}


def _plier(acteur, nom, angle):
    axe = acteur.flechir[nom]
    return lambda m, poses: tourner(m, (m.to_3x3() @ axe).normalized(), angle)


def _main(acteur, cote, angles, pouce):
    regles = {}
    for doigt, triple in angles.items():
        for k, angle in zip((1, 2, 3), triple):
            regles[f"{doigt}_{k:02d}_{cote}"] = _plier(acteur, f"{doigt}_{k:02d}_{cote}", angle)
    for k, part in zip((1, 2, 3), POUCE):
        regles[f"thumb_{k:02d}_{cote}"] = _plier(acteur, f"thumb_{k:02d}_{cote}", pouce * part)
    return regles


def doigts(acteur, cote, flexion=0.35, pouce=0.15):
    return _main(acteur, cote, {d: [flexion * CASCADE[d] * p for p in PHALANGES] for d in DOIGTS}, pouce)


def _centre_du_cercle(a, b, c):
    ab, ac = b - a, c - a
    n = ab.cross(ac)
    return a + (ab.length_squared * ac.cross(n) + ac.length_squared * n.cross(ab)) / (2.0 * n.length_squared)


POUCE_TENANT = 0.9
# rad, au-delà du repos : jointure, phalange moyenne, phalangette.
FLEXION_MAX = (1.55, 1.85, 1.30)


# Chaque phalange est une corde du cercle que le doigt fait autour d'un manche de `rayon` : l'angle d'une
# articulation est la demi-somme des arcs de ses deux phalanges, moins le pli du repos. Le manche passe par
# le centre de ces cercles, de l'auriculaire vers l'index.
def prise(acteur, cote, rayon):
    cle = (cote, round(rayon, 4))
    if cle in acteur.prises:
        return acteur.prises[cle]
    sq = acteur.sq
    r = rayon + DEMI_DOIGT
    angles, centres = {}, {}
    for doigt in DOIGTS:
        noms = [f"{doigt}_{k:02d}_{cote}" for k in (1, 2, 3)]
        jointures = [sq.tete(n) for n in noms] + [sq.queue(noms[2])]
        pans = [q - p for p, q in zip(jointures, jointures[1:])]
        arcs = [2.0 * math.asin(min(1.0, v.length / (2.0 * r))) for v in pans]
        voulus = (arcs[0] / 2.0 + 0.2, (arcs[0] + arcs[1]) / 2.0 - pans[0].angle(pans[1]),
                  (arcs[1] + arcs[2]) / 2.0 - pans[1].angle(pans[2]))
        angles[doigt] = [min(max(v, 0.0), m) for v, m in zip(voulus, FLEXION_MAX)]
        poses, _ = sq.resoudre({n: _plier(acteur, n, v) for n, v in zip(noms, angles[doigt])})
        centres[doigt] = _centre_du_cercle(*(poses[n].translation for n in noms))
    axe = (centres["index"] - centres["pinky"]).normalized()
    centre = sum(centres.values(), Vector()) / len(centres)
    acteur.prises[cle] = (angles, centre, axe)
    return acteur.prises[cle]


# La main fermée sur un manche de `rayon` ; `manche(poses)` rend son axe, du petit doigt vers le pouce, en repère d'armature.
def poigne(acteur, cote, rayon):
    flexions, _, _ = prise(acteur, cote, rayon)
    return _main(acteur, cote, flexions, POUCE_TENANT)


def lacher(acteur, cote, rayon, part):
    """Après `poigne` : les doigts rouvrent ce qu'ils serraient."""
    flexions, _, _ = prise(acteur, cote, rayon)
    return _main(acteur, cote, {d: [-0.85 * part * angle for angle in angles] for d, angles in flexions.items()}, -0.85 * part * POUCE_TENANT)


DEVIATION_CUBITALE = math.radians(30.0)
DEVIATION_RADIALE = math.radians(20.0)
PRONATION_DANS_L_AVANT_BRAS = 0.5
MARGE_DU_POIGNET = math.radians(5.0)
JEU_DU_MANCHE = math.radians(22.0)      # ce que le poing lui laisse, quand le coude ne peut faire mieux
INDECIS = 0.3


# Angles permis entre le manche, côté pouce, et l'avant-bras : le poignet dévie de 30° vers l'auriculaire et de 20°
# vers le pouce ; un manche mince se tient du bout des doigts, dans tous les sens.
def bornes_du_manche(acteur, cote, rayon):
    _, _, axe = prise(acteur, cote, rayon)
    repos = axe.angle(acteur.sq.repos[f"lowerarm_{cote}"].col[1].to_3d())
    doigts = math.pi * lisse((0.015 - rayon) / 0.008)
    return max(repos - DEVIATION_CUBITALE - doigts, 0.0), min(repos + DEVIATION_RADIALE + doigts, math.pi)


def en_travers(axe, direction):
    """De 0, le long de l'axe, à 1 dès 30° : ce que vaut `direction` pour tourner autour de lui."""
    return lisse(direction.normalized().cross(axe).length / 0.5)


def borner_au_poignet(avant_bras, voulu, bornes, neutre):
    angle = voulu.angle(avant_bras)
    borne = min(max(angle, bornes[0]), bornes[1])
    if borne == angle:
        return voulu
    # Un manche couché le long de l'avant-bras ne dit pas de quel côté le tenir : le poignet reste où il est.
    travers = voulu - avant_bras * voulu.dot(avant_bras)
    travers += (neutre - avant_bras * neutre.dot(avant_bras)).normalized() * (1.0 - en_travers(avant_bras, voulu))
    return avant_bras * math.cos(borne) + travers.normalized() * math.sin(borne)


# Le coude se place pour que l'avant-bras croise le manche sous un angle que le poignet tient, au plus près de `pole`.
def coude_pour_manche(acteur, cote, rayon, cible, direction, pole=None):
    pole = pole or pole_du_bras(acteur, cote)
    l1, l2 = acteur.sq.longueur[f"upperarm_{cote}"], acteur.sq.longueur[f"lowerarm_{cote}"]
    ouvert, ferme = bornes_du_manche(acteur, cote, rayon)
    cos_min = math.cos(min(ferme - MARGE_DU_POIGNET, math.pi))
    cos_max = math.cos(max(ouvert + MARGE_DU_POIGNET, 0.0))
    epaule = acteur.racine_du_bras(cote)

    def regle(poses):
        vers_main = lire(cible, poses) - epaule(poses)
        u = vers_main.normalized()
        voulu = lire_le_pole(pole, poses, u)
        d = lire(direction, poses).normalized()
        distance = min(max(vers_main.length, abs(l1 - l2) + 1e-4), (l1 + l2) * 0.9995)
        a = (l1 * l1 + distance * distance - l2 * l2) / (2.0 * distance)
        h = math.sqrt(max(l1 * l1 - a * a, 0.0))
        travers = d - u * d.dot(u)
        pres = voulu - u * voulu.dot(u)
        if h < 1e-4 or travers.length < 1e-4 or pres.length < 1e-6:
            return voulu
        e1 = travers.normalized()
        e2 = u.cross(e1)
        long_ = (distance - a) * u.dot(d)
        bas = (long_ - cos_max * l2) / (h * travers.length)
        haut = (long_ - cos_min * l2) / (h * travers.length)
        pres.normalize()
        alpha = min(max(min(max(pres.dot(e1), bas), haut), -1.0), 1.0)
        # Des deux coudes qui conviennent, le plus proche ; à égale distance, entre les deux : il ne saute pas de l'un à l'autre.
        cote_ = pres.dot(e2) / math.sqrt(max(1.0 - pres.dot(e1) ** 2, 1e-9))
        beta = math.sqrt(1.0 - alpha * alpha) * cote_ / math.sqrt(cote_ * cote_ + INDECIS * INDECIS) * math.sqrt(1.0 + INDECIS * INDECIS)
        tenable = e1 * alpha + e2 * beta
        # Dans l'axe du bras, ou le bras tendu, le manche ne demande plus rien au coude ; et jamais assez pour le retourner.
        return pres + tenable * (0.8 * lisse(travers.length / 0.45) * lisse(h / 0.09))
    return regle


# Le poing tourne jusqu'à ce que le manche tenu pointe vers `direction`, pour la part `part` du chemin : la pronation
# se partage entre l'avant-bras et le poignet, qui n'y ajoute qu'une déviation bornée.
def aligner_prise(acteur, cote, rayon, direction, part=1.0):
    _, _, axe = prise(acteur, cote, rayon)
    main, coude = f"hand_{cote}", f"lowerarm_{cote}"
    locale = acteur.sq.repos[main].to_3x3().inverted() @ axe
    relatif = acteur.sq.relatif[main]

    def manche_neutre(m):
        return (m.to_3x3() @ locale).normalized()

    def pronation(m, poses):
        voulue = lire(direction, poses)
        return rouler(m, manche_neutre(m @ relatif), voulue, PRONATION_DANS_L_AVANT_BRAS * part * en_travers(m.col[1].to_3d().normalized(), voulue))

    ouvert, ferme = bornes_du_manche(acteur, cote, rayon)
    bornes = max(ouvert - JEU_DU_MANCHE, 0.0), min(ferme + JEU_DU_MANCHE, math.pi)

    def regle(m, poses):
        avant_bras = poses[coude].col[1].to_3d().normalized()
        voulu = borner_au_poignet(avant_bras, lire(direction, poses).normalized(), bornes, manche_neutre(m))
        m = tourner(m, avant_bras, angle_autour(avant_bras, manche_neutre(m), voulu) * part)
        q = Quaternion().slerp(manche_neutre(m).rotation_difference(voulu), part)
        return orienter(m, q)
    return {coude: pronation, main: regle}


def manche(acteur, cote, rayon, poses):
    _, centre, axe = prise(acteur, cote, rayon)
    return acteur.au(f"hand_{cote}", centre)(poses), acteur.dans(f"hand_{cote}", poses, axe).normalized()


def respiration(horloge, t, ampleur=0.016, periode=4.2, phase=0.0):
    return buste(flexion=-ampleur * horloge.onde(t, periode, phase), parts=(0.0, 0.3, 0.7))


def balancement(t, battement, ampleur=1.0, retard=0.0):
    b = t / battement - retard
    cote = math.sin(math.pi * b)
    creux = 0.5 - 0.5 * math.cos(TOUR * b)
    return composer(bassin(Vector((0.018 * ampleur * cote, 0.0, -0.012 * ampleur * creux)), roulis=-0.020 * ampleur * cote),
                    buste(inclinaison=0.005 * ampleur * cote, flexion=0.025 * ampleur * creux),
                    tete(inclinaison=0.045 * ampleur * math.sin(math.pi * b - 0.4), flexion=0.05 * ampleur * creux))


def tenu(onde, fermete=2.6):
    """Une onde qui s'attarde à ses deux bouts : on s'installe, on y reste, puis on change."""
    return math.tanh(fermete * onde) / math.tanh(fermete)


def debout(acteur, horloge, t, graine=0.0, regard=0.10):
    """Le poids sur une jambe puis sur l'autre : sa hanche monte, l'autre genou se relâche, les épaules rattrapent."""
    phase = graine + acteur.humeur
    report = tenu(horloge.onde(t, 19.0, phase) + 0.3 * horloge.onde(t, 7.3, 2.3 * phase))
    return composer(
        pied(acteur, "l"), pied(acteur, "r"),
        bassin(Vector((0.024 * report, 0.003 * horloge.onde(t, 5.3, phase), -0.006 - 0.003 * abs(report))), lacet=-0.02 * report, roulis=-0.028 * report),
        buste(inclinaison=0.034 * report, torsion=0.015 * report),
        respiration(horloge, t, phase=phase),
        tete(flexion=0.03 * horloge.onde(t, 9.1, phase + 0.3), lacet=regard * tenu(horloge.onde(t, 11.7, phase + 0.6), 2.0), inclinaison=-0.012 * report))


class Enregistreur:
    def __init__(self, rig, squelette, nom):
        self.rig, self.squelette, self.nom = rig, squelette, nom
        self.cles = {b.name: ([], [], []) for b in squelette.ordre}
        self.objet = ([], [], [])

    def image(self, trame, bases, place=None):
        for nom, base in bases.items():
            positions, rotations, trames = self.cles[nom]
            positions.append(base.translation.copy())
            rotations.append(base.to_quaternion())
            trames.append(trame)
        if place is not None:
            positions, rotations, trames = self.objet
            positions.append(place.translation.copy())
            rotations.append(place.to_quaternion())
            trames.append(trame)

    def ecrire(self):
        rig = self.rig
        action = bpy.data.actions.new(self.nom)
        rig.animation_data_create()
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots.new(id_type="OBJECT", name=rig.name)
        sac = anim_utils.action_ensure_channelbag_for_slot(action, rig.animation_data.action_slot)
        for b in self.squelette.ordre:
            rig.pose.bones[b.name].rotation_mode = "QUATERNION"
        for nom, (positions, rotations, trames) in self.cles.items():
            chemin = f'pose.bones["{nom}"]'
            self._courbes(sac, chemin, nom, positions, rotations, trames)
        positions, rotations, trames = self.objet
        if trames:
            rig.rotation_mode = "QUATERNION"
            self._courbes(sac, "", "Objet", positions, rotations, trames)
        return action

    # Un objet tenu sans peau, torche ou trompette : sa matrice dans le repère de l'armature, image par image.
    @staticmethod
    def objet(objet, matrices):
        action = bpy.data.actions.new(objet.name)
        objet.animation_data_create()
        objet.animation_data.action = action
        objet.animation_data.action_slot = action.slots.new(id_type="OBJECT", name=objet.name)
        sac = anim_utils.action_ensure_channelbag_for_slot(action, objet.animation_data.action_slot)
        objet.rotation_mode = "QUATERNION"
        objet.matrix_basis = matrices[0]
        Enregistreur._courbes(sac, "", "Objet", [m.translation.copy() for m in matrices],
                              [m.to_quaternion() for m in matrices], list(range(len(matrices))))

    @staticmethod
    def _courbes(sac, chemin, groupe, positions, rotations, trames):
        prefixe = chemin + "." if chemin else ""
        for k, q in enumerate(rotations[1:], 1):
            if q.dot(rotations[k - 1]) < 0.0:
                rotations[k] = -q
        # Un os posé loin de son repos y reste : seul celui qui n'en bouge jamais se passe de courbe.
        au_repos = all(p.length < 1e-5 for p in positions)
        canaux = [] if au_repos and chemin else [("location", i, [p[i] for p in positions]) for i in range(3)]
        canaux += [("rotation_quaternion", i, [q[i] for q in rotations]) for i in range(4)]
        for propriete, indice, valeurs in canaux:
            courbe = sac.fcurves.new(prefixe + propriete, index=indice, group_name=groupe)
            courbe.keyframe_points.add(len(trames))
            co = [0.0] * (2 * len(trames))
            co[0::2], co[1::2] = trames, valeurs
            courbe.keyframe_points.foreach_set("co", co)
            courbe.keyframe_points.foreach_set("interpolation", [1] * len(trames))
            courbe.update()
