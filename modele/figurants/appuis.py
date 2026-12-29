"""Où se pose chaque pied, et quand : le pied posé ne bouge plus, l'autre va d'un appui au suivant."""
import math
from bisect import bisect_right
from functools import cached_property
from typing import NamedTuple

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

BALLE_AU_TALON, BALLE_A_LA_POINTE = 0.18, 0.08   # m
UN_DEGRE, UNE_MARCHE_ETROITE = 0.05, 0.34         # m : plus haut c'est une marche ; plus long, le pied y tient sans qu'on l'y cale
LEVIER_DU_TOUR = 0.20                             # m par radian : ce que pèse un pied mal tourné face à un pied mal placé
JAMBE_TENDUE, JAMBE_LIBRE = 0.992, 0.90
FLECHIT_AU_PLUS = 0.22                            # m
TALON_AU_PLUS_HAUT, TALON_LEVE_SANS_PEINE = math.radians(65.0), math.radians(25.0)


def ecart_d_angle(de, a):
    return math.atan2(math.sin(a - de), math.cos(a - de))


def vers(cap):
    return Vector((math.cos(cap), math.sin(cap), 0.0))


class Pied(NamedTuple):
    """La balle du pied dans le monde, où il pointe, et ce qu'il lève : talon et orteils, en radians."""
    balle: Vector
    cap: float
    tangage: float
    orteils: float
    cote: str = "l"
    en_l_air: float = 0.0   # 0 posé, 1 au milieu de son vol

    @property
    def porte(self):
        return self.en_l_air == 0.0


class Appui(NamedTuple):
    """De `pose` à `leve`, la balle est là. `roule(t)` : (devant, haut, tangage, orteils) du pied qui déroule sur place."""
    pose: float
    balle: Vector
    cap: float
    pente: float = 0.0
    roule: object = None
    vol: object = None      # `vol(w)`, comment il y est venu : part du chemin, haut, tangage, orteils


def caler(sol, balle, cap, depart):
    """Le pied entier sur sa marche, à plat ou selon la pente : rend l'endroit et la pente, talon plus bas > 0."""
    devant = vers(cap)
    hauteur = lambda d, z: sol(balle.x + devant.x * d, balle.y + devant.y * d, z)
    ici = hauteur(0.0, depart)
    if abs(hauteur(-BALLE_AU_TALON, ici) - ici) < 0.002 and abs(hauteur(BALLE_A_LA_POINTE, ici) - ici) < 0.002:
        return Vector((balle.x, balle.y, ici)), 0.0
    bouts = []
    for sens in (-1.0, 1.0):
        d, z = 0.0, ici
        while d < UNE_MARCHE_ETROITE and abs((plus_loin := hauteur(sens * (d + 0.02), z)) - z) < UN_DEGRE:
            d, z = d + 0.02, plus_loin
        bouts.append(sens * d)
    arriere, avant = bouts
    if avant - arriere < UNE_MARCHE_ETROITE:
        decale = (arriere + avant + BALLE_AU_TALON - BALLE_A_LA_POINTE) / 2.0
    else:
        decale = max(arriere + BALLE_AU_TALON, 0.0) + min(avant - BALLE_A_LA_POINTE, 0.0)
    la = Vector((balle.x, balle.y, 0.0)) + devant * decale
    la.z = hauteur(decale, ici)
    talon = max(arriere, decale - BALLE_AU_TALON)
    return la, math.atan2(la.z - hauteur(talon, la.z), decale - talon) if decale - talon > 0.05 else 0.0


class Traces:
    """Les appuis des deux pieds d'un bout à l'autre."""

    def __init__(self, cap):
        """`cap(t)` : où le corps fait face ; un pied en l'air tourne avec lui, jamais à rebours."""
        self.appuis, self.levees, self.cap = {"l": [], "r": []}, {"l": [], "r": []}, cap

    def pose(self, cote, appui):
        self.appuis[cote].append(appui)

    def leve(self, cote, t):
        self.levees[cote].append(max(t, self.appuis[cote][-1].pose))

    def dernier(self, cote):
        return self.appuis[cote][-1]

    def en_l_air(self, cote, t):
        return len(self.levees[cote]) == len(self.appuis[cote]) or self.appuis[cote][-1].pose > t

    def _pose_sur(self, appui, t):
        devant, haut, tangage, orteils = appui.roule(t) if appui.roule else (0.0, 0.0, 0.0, 0.0)
        return Pied(appui.balle + vers(appui.cap) * devant + Vector((0.0, 0.0, haut)), appui.cap, tangage - appui.pente, orteils - appui.pente)

    def pied(self, cote, t):
        appuis, levees = self.appuis[cote], self.levees[cote]
        rang = max(bisect_right([a.pose for a in appuis], t + 1e-9) - 1, 0)
        if rang >= len(levees) or t <= levees[rang] or rang + 1 >= len(appuis):
            return self._pose_sur(appuis[rang], t)._replace(cote=cote)
        de, a = appuis[rang], appuis[rang + 1]
        duree = max(a.pose - levees[rang], 1e-6)
        w = min((t - levees[rang]) / duree, 1.0)
        parti, arrive = self._pose_sur(de, levees[rang]), self._pose_sur(a, a.pose)
        part, haut, tangage, orteils = a.vol(w)
        _, haut_0, tangage_0, orteils_0 = a.vol(0.0)
        _, haut_1, tangage_1, orteils_1 = a.vol(1.0)
        quitte, touche = 1.0 - G.lisse(w / 0.45), G.lisse((w - 0.55) / 0.45)
        balle = parti.balle.lerp(arrive.balle, part)
        monte = a.balle.z - de.balle.z
        degre = 0.0 if a.pente or de.pente else monte
        # D'une marche à l'autre il monte avant d'avancer et descend après : le nez passe dessous.
        balle.z = (de.balle.z + monte * (G.lisse(w / 0.55) if degre > UN_DEGRE else G.lisse((w - 0.35) / 0.65) if degre < -UN_DEGRE else part)
                   + haut + (parti.balle.z - de.balle.z - haut_0) * quitte + (arrive.balle.z - a.balle.z - haut_1) * touche)
        ouvert, fermera = ecart_d_angle(self.cap(levees[rang]), de.cap), ecart_d_angle(self.cap(a.pose), a.cap)
        return Pied(balle, self.cap(t) + ouvert + (fermera - ouvert) * G.lisse(w),
                    tangage + (parti.tangage - tangage_0) * quitte + (arrive.tangage - tangage_1) * touche,
                    orteils + (parti.orteils - orteils_0) * quitte + (arrive.orteils - orteils_1) * touche, cote, max(min(4.0 * w, 1.0, 4.0 * (1.0 - w)), 1e-3))


def petit_pas(distance):
    """Le vol d'un pied qui se replace : d'autant plus haut qu'il va loin."""
    ampleur = min(distance / 0.5, 1.0)

    def vol(w):
        leve = G.lisse(w / 0.25) * (1.0 - G.lisse((w - 0.35) / 0.5))
        return G.lisse(w), (0.022 + 0.045 * ampleur) * math.sin(math.pi * w) ** 1.2, math.radians(8.0 + 22.0 * ampleur) * leve, math.radians(3.0 + 9.0 * ampleur) * leve
    return vol


def duree_du_pas(distance):
    return min(0.24 + 0.24 * distance, 0.34)


class Souhait(NamedTuple):
    """Où la règle du geste voudrait ce pied : dans le monde, et ce qu'elle lui fait lever."""
    balle: Vector
    cap: float
    haut: float
    tangage: float
    orteils: float


def _montee(v):
    return math.atan2(-v.z, v.to_2d().length)


def souhait(acteur, cote, place, poses):
    cheville, balle = poses[f"foot_{cote}"].translation, poses[f"ball_{cote}"].translation
    orteil = poses[f"ball_{cote}"] @ Vector((0.0, acteur.sq.longueur[f"ball_{cote}"], 0.0))
    dans_le_monde = place.to_3x3()
    long_ = dans_le_monde @ (balle - cheville)
    if long_.to_2d().length < 0.03:
        long_ = dans_le_monde @ (orteil - balle)
    au_repos = acteur.balle[cote] - acteur.cheville[cote], acteur.orteil[cote] - acteur.balle[cote]
    return Souhait(place @ balle, math.atan2(long_.y, long_.x), balle.z - acteur.balle[cote].z,
                   _montee(balle - cheville) - _montee(au_repos[0]), _montee(orteil - balle) - _montee(au_repos[1]))


LE_GENOU_SUIT = math.radians(50.0)


def manque_de_hauteur(acteur, place, poses, pied):
    """De combien les hanches sont trop hautes pour ce pied, son talon déjà un peu levé."""
    sq, cote = acteur.sq, pied.cote
    hanche = place @ (poses[sq.parent[f"thigh_{cote}"]] @ sq.relatif[f"thigh_{cote}"]).translation
    tangage = max(pied.tangage, TALON_LEVE_SANS_PEINE)
    long_ = acteur.balle[cote] - acteur.cheville[cote]
    derriere = -math.cos(tangage) * long_.to_2d().length - math.sin(tangage) * long_.z
    haut = math.sin(tangage) * long_.to_2d().length - math.cos(tangage) * long_.z
    cheville = pied.balle + vers(pied.cap) * derriere + G.HAUT * (haut + acteur.balle[cote].z - acteur.sol)
    portee, loin = JAMBE_TENDUE * (sq.longueur[f"thigh_{cote}"] + sq.longueur[f"calf_{cote}"]), (hanche - cheville).to_2d().length
    return max(hanche.z - cheville.z - math.sqrt(max(portee * portee - loin * loin, 0.0)), 0.0)


def poser_les_jambes(acteur, place, poses, pieds):
    """Les deux jambes de `poses` refaites pour ces pieds ; rend les poses, les bases qui changent, et de combien un pied n'a pu être atteint."""
    sq, dedans, manques = acteur.sq, place.inverted(), {}
    poses, bases = dict(poses), {}
    cap_du_corps = math.atan2(*(place.to_3x3() @ G.DEVANT).yx)
    for cote, pied in pieds.items():
        haut, bas = f"thigh_{cote}", f"calf_{cote}"
        hanche = (poses[sq.parent[haut]] @ sq.relatif[haut]).translation
        balle, tour = dedans @ pied.balle + G.HAUT * (acteur.balle[cote].z - acteur.sol), ecart_d_angle(cap_du_corps, pied.cap)
        long_ = acteur.balle[cote] - acteur.cheville[cote]
        tourne = Matrix.Rotation(tour, 3, "Z")
        droit = Matrix.Rotation(math.atan2(-long_.x, -long_.y), 3, "Z")
        pose_a = lambda angle: tourne @ Matrix.Rotation(angle, 3, G.GAUCHE) @ droit
        portee, tangage = JAMBE_TENDUE * (sq.longueur[haut] + sq.longueur[bas]), pied.tangage
        # Trop loin derrière, le talon se lève ; c'est ce qui garde la pointe où elle est.
        while pied.porte and (balle - pose_a(tangage) @ long_ - hanche).length > portee and tangage < TALON_AU_PLUS_HAUT:
            tangage += math.radians(2.0)
        cheville = balle - pose_a(tangage) @ long_
        cheville = hanche + (cheville - hanche) * (1.0 + pied.en_l_air * (_sans_se_raidir((cheville - hanche).length / portee) - 1.0))
        manques[cote] = max((cheville - hanche).length - 0.9995 / JAMBE_TENDUE * portee, 0.0)
        genou = Matrix.Rotation(0.6 * min(max(tour, -LE_GENOU_SUIT), LE_GENOU_SUIT), 3, "Z") @ G.genou_vers(acteur, cote, hanche, cheville)
        # Allongé, la jambe part droit derrière : son genou regarde le sol, pas devant lui.
        genou.rotate((-G.HAUT).rotation_difference(cheville - hanche))
        regles = G.chaine(sq, haut, bas, cheville, genou, G.GENOU)
        regles[f"foot_{cote}"] = _orientee(sq, f"foot_{cote}", pose_a(tangage))
        regles[f"ball_{cote}"] = _orientee(sq, f"ball_{cote}", pose_a(pied.orteils))
        for nom in (haut, bas, f"foot_{cote}", f"ball_{cote}"):
            propagee = poses[sq.parent[nom]] @ sq.relatif[nom]
            poses[nom] = regles[nom](propagee, poses)
            bases[nom] = propagee.inverted() @ poses[nom]
    return poses, bases, manques


def _sans_se_raidir(part):
    """En l'air, la jambe ne se tend jamais d'un coup : ce qu'on ôte à sa portée quand elle y touche presque."""
    if part < JAMBE_LIBRE:
        return 1.0
    reste = 1.0 - JAMBE_LIBRE
    return (JAMBE_LIBRE + reste * (1.0 - math.exp(-(part - JAMBE_LIBRE) / reste))) / part


def _orientee(sq, nom, rotation):
    voulue = rotation @ sq.repos[nom].to_3x3()

    def regle(m, poses):
        sortie = voulue.to_4x4()
        sortie.translation = m.translation
        return sortie
    return regle


UNE_MARCHE_ENTIERE = 1.0       # m : plus long, c'est un palier où l'on marche
TOUR_PAR_PAS, TOUR_PAR_SECONDE = math.radians(62.0), math.radians(150.0)
MONTER_COUTE = 1.35            # ce que dure un mètre d'escalier pour un mètre de plat


def degres_du_chemin(chemin, pas_du_releve):
    """Le milieu de chaque marche que le chemin foule, en mètres depuis son départ."""
    releve, bords = chemin.releve, [0]
    bords += [k for k in range(1, len(releve)) if abs(releve[k] - releve[k - 1]) > UN_DEGRE]
    milieux = [(a + b - 1) / 2.0 * pas_du_releve for a, b in zip(bords[1:], bords[2:]) if (b - a) * pas_du_releve < UNE_MARCHE_ENTIERE]
    retenus = []
    for m in milieux:
        if not retenus or m - retenus[-1] >= UNE_MARCHE_ETROITE:
            retenus.append(m)
    return retenus


class Trajet:
    """Une marche d'un bout à l'autre d'un chemin : un pas par marche, des pas égaux sur le plat, le pied qui porte sous le corps au départ comme à l'arrivée."""

    def __init__(self, chemin, debut, duree, demarche, avance):
        """`avance(ecoule, duree, longueur)` : l'élan, l'allure et l'arrêt."""
        self.chemin, self.debut, self.duree, self.demarche, self.avance = chemin, debut, duree, demarche, avance
        self.premier = None
        self.devant = -demarche.a.balle["l"].y
        pas, longueur = chemin.PAS_DU_RELEVE, chemin.longueur
        degres = [d - self.devant for d in degres_du_chemin(chemin, pas)]
        caps = [chemin.cap(k * pas) for k in range(math.ceil(longueur / pas) + 1)]
        # rad/m : ce que le chemin tourne.
        self.courbure = [abs(ecart_d_angle(a, b)) / pas for a, b in zip(caps, caps[1:])]
        self.poses = self._ou_il_passe([d for d in degres if 0.3 < d < longueur - 0.3], longueur)
        self._cadencer(degres, pas, longueur)
        moyenne = 2.0 * longueur / (len(self.poses) - 1)
        self.phase_au_depart = max(demarche.allure.pose * demarche.echelle * min(moyenne / demarche.foulee, 1.0) - self.devant, 0.0) / max(moyenne, 1e-6)

    @cached_property
    def _serre(self):
        """Combien de pas il aura faits à chaque relevé du chemin : tous les demi-pas, ou plus souvent là où il tourne."""
        serre = [0.0]
        for c in self.courbure:
            serre.append(serre[-1] + self.chemin.PAS_DU_RELEVE * max(2.0 / self.demarche.foulee, c / TOUR_PAR_PAS))
        return serre

    def _pas_faits(self, s):
        rang, part = divmod(s / self.chemin.PAS_DU_RELEVE, 1.0)
        rang = int(rang)
        return self._serre[rang] + (self._serre[min(rang + 1, len(self._serre) - 1)] - self._serre[rang]) * part

    def _au_bout_de(self, pas_faits):
        rang = min(bisect_right(self._serre, pas_faits), len(self._serre) - 1) - 1
        return (rang + (pas_faits - self._serre[rang]) / (self._serre[rang + 1] - self._serre[rang])) * self.chemin.PAS_DU_RELEVE

    def _ou_il_passe(self, degres, longueur):
        """Où est le corps à chaque pied qui le porte."""
        poses = [0.0]
        for borne in [*degres, longueur]:
            debut, fin = self._pas_faits(poses[-1]), self._pas_faits(borne)
            n = max(1, math.ceil(fin - debut - 0.15))
            poses += [self._au_bout_de(debut + (fin - debut) * k / n) for k in range(1, n)] + [borne]
        return poses

    def _cadencer(self, degres, pas, longueur):
        n = math.ceil(longueur / pas) + 1
        monte = [any(abs(k * pas - d) < 0.35 for d in degres) for k in range(n)]
        portee = round(0.4 / pas)
        self.cumul = [0.0]
        for k in range(n - 1):
            autour = monte[max(k - portee, 0):k + portee + 1]
            vire = self.courbure[max(k - 4, 0):k + 5]
            lent = max(1.0 + (MONTER_COUTE - 1.0) * sum(autour) / len(autour), sum(vire) / len(vire) * self.demarche.allure.vitesse / TOUR_PAR_SECONDE)
            self.cumul.append(self.cumul[-1] + max(min(pas, longueur - k * pas), 1e-6) * lent)
        self.pas_du_cumul = pas

    def parcouru(self, ecoule):
        """En mètres, depuis le départ."""
        voulu = self.avance(min(max(ecoule, 0.0), self.duree), self.duree, self.cumul[-1])
        k = min(max(bisect_right(self.cumul, voulu) - 1, 0), len(self.cumul) - 2)
        s = (k + (voulu - self.cumul[k]) / max(self.cumul[k + 1] - self.cumul[k], 1e-9)) * self.pas_du_cumul
        return min(s, self.chemin.longueur)

    def rang(self, t):
        """Combien de pas faits, et la part du suivant."""
        s = self.parcouru(t - self.debut)
        k = min(max(bisect_right(self.poses, s) - 1, 0), len(self.poses) - 2)
        return k + (s - self.poses[k]) / max(self.poses[k + 1] - self.poses[k], 1e-9)

    def phase(self, t):
        """Celle du pied gauche."""
        return self.phase_au_depart + self.rang(t) / 2.0 + (0.0 if self.premier == "l" else 0.5)

    def instant(self, rang):
        """Quand il en est à ce pas."""
        if rang <= 0.0:
            return self.debut
        tot, tard = self.debut, self.debut + self.duree
        for _ in range(24):
            milieu = (tot + tard) / 2.0
            tot, tard = (milieu, tard) if self.rang(milieu) < rang else (tot, milieu)
        return tard

    def _ampleur(self, m, monte):
        """Un petit pas déroule moins, une marche moins encore."""
        demi = self.poses[min(m + 1, len(self.poses) - 1)] - self.poses[max(m - 1, 0)]
        return min(demi / self.demarche.foulee, 1.0) * (0.55 if abs(monte) > UN_DEGRE else 1.0)

    def roule(self, m, monte=0.0):
        """Le pied du pas `m`, d'un bout à l'autre de son appui ; en descendant une marche, la pointe la touche avant le talon."""
        d, ampleur, attaque = self.demarche, self._ampleur(m, monte), -1.0 if monte < -UN_DEGRE else 1.0

        def au(t):
            p = min(max(self.phase_au_depart + (self.rang(t) - m) / 2.0, 0.0), d.allure.appui)
            pied = d.deroule(p, ampleur)
            if pied.tangage < 0.0 and attaque < 0.0:
                return 0.0, 0.0, -math.radians(pied.tangage), 0.0
            return pied.balle[0], pied.balle[1], math.radians(pied.tangage), math.radians(pied.orteils)
        return au

    def vol(self, m, monte=0.0):
        d, ampleur = self.demarche, self._ampleur(m, monte)

        def au(w):
            part, pied = d.en_vol(w)
            return part, pied.balle[1] * ampleur, math.radians(pied.tangage) * ampleur, math.radians(pied.orteils) * ampleur
        return au

    def appui(self, sol, cote, m):
        """L'appui du pas `m`, là où le corps passera au-dessus de lui."""
        d, s, sens = self.demarche, self.poses[m], 1.0 if cote == "l" else -1.0
        cap, au_corps = self.chemin.cap(s), self.chemin.en(s)
        la = Vector((au_corps.x, au_corps.y, 0.0)) + vers(cap) * self.devant + vers(cap + math.pi / 2.0) * (d.allure.ecart * d.echelle * sens)
        balle, pente = caler(sol, la, cap + OUVERTURE * sens, self.chemin.dalle(s + self.devant))
        return Appui(0.0, balle, cap + OUVERTURE * sens, pente)


class Ronde(Trajet):
    """Une marche en boucle : `chemin` déroule le tour entre deux `abord`, et le tour compte un nombre pair de pas, pour que le dernier mène au premier."""

    def __init__(self, chemin, abord, duree_du_tour, demarche):
        self.abord = abord
        super().__init__(chemin, 0.0, 1.0, demarche, lambda ecoule, duree, longueur: longueur * ecoule / duree)
        self.premier = "l"
        part, fin = ((self.cumul[round(s / self.pas_du_cumul)]) / self.cumul[-1] for s in (abord, chemin.longueur - abord))
        self.duree = duree_du_tour / (fin - part)
        self.debut = -part * self.duree

    def _ou_il_passe(self, degres, longueur):
        debut, fin = self._pas_faits(self.abord), self._pas_faits(longueur - self.abord)
        un_pas = (fin - debut) / (2 * round((fin - debut) / 2.0))
        avant = 2 * int(debut / un_pas / 2.0)
        return [self._au_bout_de(debut + k * un_pas) for k in range(-avant, int((self._serre[-1] - debut) / un_pas))]

    def traces(self, sol):
        traces, portee = Traces(lambda t: self.chemin.cap(self.parcouru(t - self.debut))), 2.0 * (self.demarche.allure.appui - self.phase_au_depart)
        for m in range(len(self.poses)):
            cote = "lr"[m % 2]
            pose_a = self.instant(m - 2.0 * self.phase_au_depart)
            traces.pose(cote, self.appui(sol, cote, m)._replace(pose=pose_a, roule=self.roule(m), vol=self.vol(m)))
            traces.leve(cote, self.instant(m + portee))
        return traces


def flexion(manques, au_rang):
    """De combien les hanches descendent à chaque image, d'avance et en douceur ; `au_rang(k)` : l'image `k`, même passé les bouts."""
    n = len(manques)
    pire = [max(manques[au_rang(k + d)] for d in range(-2, 3)) for k in range(n)]
    return [min(sum(pire[au_rang(k + d)] for d in range(-2, 3)) / 5.0, FLECHIT_AU_PLUS) for k in range(n)]


def l_autre(cote):
    return "r" if cote == "l" else "l"


def enchainer(avant, instant, apres):
    return lambda t: avant(t) if t < instant - 1e-6 else apres(t)


SE_REPLACE = 0.055                          # m : l'écart qui fait lever un pied
EN_BAS = 0.15                               # m : ce pied-là serait descendu de sa marche
PAS_DE_COTE, PIED_CROISE = 0.22, 0.17       # m : au-delà on croise, et de combien le pied passe devant l'autre
PIEDS_JOINTS = 0.12                         # m entre les deux balles, en travers
PRESSE = 0.03                               # s des deux pieds au sol entre deux pas


class Traceur:
    """Fait les appuis d'un homme. `souhait(cote, t)` : où le geste du moment veut ce pied ; `sol(x, y, depart)` : la dalle dessous ; `cap(t)` : où il fait face."""

    def __init__(self, souhait, sol, cap):
        self.souhait, self.sol, self.cap, self.traces = souhait, sol, cap, Traces(cap)
        self.libre_a, self.horizon = 0.0, 0.0
        for cote in "lr":
            self.traces.pose(cote, self._la(cote, 0.0))

    def _au_repos(self, cote):
        def roule(t):
            s = self.souhait(cote, t)
            return 0.0, max(s.haut, 0.0), s.tangage, s.orteils
        return roule

    def _voulu(self, cote, t):
        """Où ce pied devrait être ; sur un degré étroit, serré contre l'autre plutôt qu'en bas."""
        s = self.souhait(cote, min(t, self.horizon))
        if abs(self.sol(*s.balle) - s.balle.z) > EN_BAS:
            milieu = (s.balle + self.souhait(l_autre(cote), min(t, self.horizon)).balle) / 2.0
            serres = (milieu.lerp(s.balle, part) for part in (0.7, 0.4, 0.1))
            return s._replace(balle=next((la for la in serres if abs(self.sol(*la) - s.balle.z) <= EN_BAS), s.balle))
        return s

    def _la(self, cote, t, **suite):
        s = self._voulu(cote, t)
        balle, pente = caler(self.sol, s.balle, s.cap, s.balle.z)
        return Appui(t, balle, s.cap, pente, self._au_repos(cote), **suite)

    def _ecart(self, cote, t):
        s, la = self._voulu(cote, t), self.traces.dernier(cote)
        return (s.balle - la.balle).to_2d().length + LEVIER_DU_TOUR * abs(ecart_d_angle(la.cap, s.cap))

    def _faire_un_pas(self, cote, t, duree=None, avance=0.18):
        la = self.traces.dernier(cote)
        duree = duree or duree_du_pas(self._ecart(cote, t + 0.4))
        pose = self._la(cote, t + duree + avance)
        # Un pied ne se pose pas sur l'autre ni en travers de lui.
        autre, gauche = self.traces.dernier(l_autre(cote)).balle, vers(self.cap(min(t + duree, self.horizon)) + math.pi / 2.0) * (1.0 if cote == "l" else -1.0)
        serre = PIEDS_JOINTS - (pose.balle - autre).dot(gauche)
        if serre > 0.0:
            # Mené vite de côté, il croise en passant devant ; sinon il joint les pieds.
            a_cote = vers(pose.cap) * PIED_CROISE if serre > PAS_DE_COTE else gauche * serre
            balle, pente = caler(self.sol, pose.balle + a_cote, pose.cap, pose.balle.z)
            if abs(balle.z - pose.balle.z) <= EN_BAS:
                pose = pose._replace(balle=balle, pente=pente)
        self.traces.leve(cote, t)
        self.traces.pose(cote, pose._replace(pose=t + duree, vol=petit_pas((pose.balle - la.balle).to_2d().length)))
        self.libre_a = t + duree + PRESSE

    def pietiner(self, debut, fin, cadence=1.0 / 15.0):
        """Sur place, ou poussé par ce qu'il mène : un pied après l'autre, quand il n'est plus où il devrait."""
        t = debut
        while t < fin - 1e-6:
            if t >= self.libre_a:
                ecarts = {c: self._ecart(c, t + 0.12) for c in "lr" if not self.traces.en_l_air(c, t)}
                if ecarts:
                    dernier_leve = max("lr", key=lambda c: self.traces.dernier(c).pose)
                    # En tournant, le pied du dedans s'ouvre le premier.
                    dedans = "l" if ecart_d_angle(self.cap(t), self.cap(min(t + 0.3, self.horizon))) > 0.0 else "r"
                    cote = max(ecarts, key=lambda c: ecarts[c] - (0.06 if c == dernier_leve else 0.0) + (0.03 if c == dedans else 0.0))
                    if ecarts[cote] > SE_REPLACE:
                        self._faire_un_pas(cote, t)
            t += cadence

    def porteur(self, t):
        """Au départ, le pied le mieux placé porte, et l'autre s'en va."""
        ecarts = {c: self._ecart(c, t) for c in "lr"}
        dernier_leve = max("lr", key=lambda c: self.traces.dernier(c).pose)
        return dernier_leve if abs(ecarts["l"] - ecarts["r"]) < 0.03 else min(ecarts, key=ecarts.get)

    def marcher(self, trajet):
        """Les appuis d'un trajet, d'un pied sur l'autre."""
        d, fin, dernier = trajet.demarche, trajet.debut + trajet.duree, len(trajet.poses) - 1
        tenu = 2.0 * (d.allure.appui - trajet.phase_au_depart)
        porte = self.traces.dernier(trajet.premier)
        self.traces.appuis[trajet.premier][-1] = porte._replace(roule=enchainer(porte.roule, trajet.debut, trajet.roule(0)))
        for m in range(1, dernier + 1):
            cote = trajet.premier if m % 2 == 0 else l_autre(trajet.premier)
            quitte = self.traces.dernier(cote)
            part_a = max(trajet.instant(m - 2 + tenu), quitte.pose + PRESSE, self.libre_a if m == 1 else 0.0)
            pose_a = max(trajet.instant(m - 2.0 * trajet.phase_au_depart), part_a + 0.2)
            appui = self._la(cote, fin) if m == dernier else trajet.appui(self.sol, cote, m)
            monte = 0.0 if appui.pente else appui.balle.z - self.traces.dernier(l_autre(cote)).balle.z
            self.traces.leve(cote, part_a)
            self.traces.pose(cote, appui._replace(pose=pose_a, vol=trajet.vol(m, monte), roule=enchainer(trajet.roule(m, monte), fin, self._au_repos(cote))))
        traine = l_autre(cote)
        part_a = max(trajet.instant(dernier - 1 + tenu), self.traces.dernier(traine).pose + PRESSE)
        self._faire_un_pas(traine, part_a, duree=max((1.0 - d.allure.appui) * d.periode, 0.32), avance=0.0)
        self.libre_a = max(self.libre_a, pose_a + PRESSE)


OUVERTURE = math.radians(6.0)
