"""Comment un homme marche et court, de la flânerie à la course : le pied posé ne bouge plus, et la jambe qui revient suit ses angles, non sa pointe."""
import math
from bisect import bisect_right
from typing import NamedTuple

from mathutils import Matrix, Quaternion, Vector

import beit_hamikdash_gestes as G

PESANTEUR = 9.81
# m, hanche-genou-cheville : la jambe pour laquelle les allures sont écrites ; toute autre les met à son échelle.
JAMBE = 0.851
HANCHE = 0.917
TALON = 0.05                 # m en arrière de la cheville


class Allure(NamedTuple):
    """Angles en degrés, longueurs en mètres. Une table s'interpole entre deux allures, nœud à nœud."""
    vitesse: float
    foulee: float            # deux pas
    appui: float             # part du cycle où un pied porte
    pose: float              # la balle du pied devant la hanche, quand il se pose à plat
    hauteur: float           # des hanches
    rebond: float            # demi-débattement des hanches ; None : la pesanteur le donne
    ecart: float             # de la ligne de marche au pied
    dandinement: float
    lacet: float
    roulis: float
    thorax: float
    penche: float
    epaule: tuple            # milieu et demi-débattement
    coude: tuple
    ecart_du_coude: float
    doigts: float
    tangage: tuple           # du pied, talon levé > 0, à chaque nœud d'APPUI
    orteils: tuple           # levée des orteils quand le pied quitte le sol
    cuisse: tuple            # à chaque nœud de RETOUR, devant > 0
    genou: tuple
    cheville: tuple          # pointe tendue > 0


# Parts de l'appui et du retour où les tables se lisent.
APPUI = (0.0, 0.13, 0.46, 0.72, 1.0)
RETOUR = (0.12, 0.22, 0.32, 0.43, 0.54, 0.65, 0.76, 0.87, 0.95)

FLANERIE = Allure(
    vitesse=0.9, foulee=1.12, appui=0.62, pose=0.355, hauteur=0.903, rebond=0.011, ecart=0.062, dandinement=0.022,
    lacet=4.0, roulis=2.5, thorax=2.5, penche=2.0, epaule=(-2.0, 11.0), coude=(16.0, 6.0), ecart_du_coude=6.0, doigts=0.35,
    tangage=(-15.0, 0.0, 0.0, 14.0, 60.0), orteils=(38.0,),
    cuisse=(1.0, 8.5, 15.5, 21.0, 23.5, 23.5, 22.0, 19.5, 18.0),
    genou=(52.0, 58.0, 59.0, 54.0, 42.0, 27.0, 13.0, 5.0, 4.0),
    cheville=(12.0, 5.0, -1.0, -4.0, -5.0, -4.0, -2.0, 0.0, 1.0))
PAS = Allure(
    vitesse=2.0, foulee=1.65, appui=0.56, pose=0.443, hauteur=0.889, rebond=0.021, ecart=0.062, dandinement=0.014,
    lacet=7.0, roulis=4.0, thorax=5.5, penche=4.0, epaule=(-4.0, 23.0), coude=(22.0, 9.0), ecart_du_coude=10.0, doigts=0.40,
    tangage=(-20.0, 0.0, 0.0, 20.0, 70.0), orteils=(50.0,),
    cuisse=(0.0, 9.0, 18.0, 25.5, 30.5, 32.5, 32.0, 29.5, 27.5),
    genou=(58.0, 66.0, 67.0, 60.0, 46.0, 30.0, 14.0, 4.0, 3.0),
    cheville=(14.0, 6.0, -1.0, -5.0, -6.0, -5.0, -3.0, 0.0, 2.0))
TROT = Allure(
    vitesse=3.0, foulee=2.15, appui=0.36, pose=0.345, hauteur=0.884, rebond=None, ecart=0.045, dandinement=0.008,
    lacet=6.0, roulis=4.0, thorax=9.0, penche=6.0, epaule=(-14.0, 22.0), coude=(92.0, 8.0), ecart_du_coude=12.0, doigts=0.70,
    tangage=(-4.0, 0.0, 2.0, 24.0, 62.0), orteils=(38.0,),
    cuisse=(-13.0, -3.0, 10.0, 23.0, 32.5, 36.5, 35.5, 30.0, 25.5),
    genou=(52.0, 75.0, 90.0, 95.0, 87.0, 68.0, 42.0, 19.0, 13.0),
    cheville=(18.0, 11.0, 4.0, -1.0, -4.0, -4.0, -1.0, 3.0, 4.0))
COURSE = Allure(
    vitesse=4.8, foulee=3.2, appui=0.265, pose=0.408, hauteur=0.875, rebond=None, ecart=0.038, dandinement=0.008,
    lacet=7.0, roulis=3.5, thorax=10.0, penche=8.0, epaule=(-20.0, 34.0), coude=(98.0, 14.0), ecart_du_coude=14.0, doigts=0.80,
    tangage=(-3.0, 0.0, 4.0, 28.0, 62.0), orteils=(36.0,),
    cuisse=(-15.0, 0.0, 18.0, 36.0, 49.0, 55.0, 53.0, 44.0, 34.0),
    genou=(60.0, 90.0, 111.0, 117.0, 107.0, 83.0, 52.0, 26.0, 18.0),
    cheville=(22.0, 14.0, 8.0, 3.0, 0.0, -2.0, 0.0, 4.0, 7.0))


def entre(a, b, part):
    melange = lambda x, y: tuple(map(melange, x, y)) if isinstance(x, tuple) else x if x is None else x + (y - x) * part
    return Allure(*map(melange, a, b))


def allure_de_marche(vitesse):
    return entre(FLANERIE, PAS, (vitesse - FLANERIE.vitesse) / (PAS.vitesse - FLANERIE.vitesse))


def allure_de_course(vitesse):
    return entre(TROT, COURSE, (vitesse - TROT.vitesse) / (COURSE.vitesse - TROT.vitesse))


class Courbe:
    """Cubique par morceaux, sans dépassement ; une pente donnée aux deux bouts la raccorde à ce qui l'entoure."""

    def __init__(self, xs, ys, pentes=None):
        self.xs, self.ys = xs, ys
        secantes = [(b - a) / (v - u) for a, b, u, v in zip(ys, ys[1:], xs, xs[1:])]
        milieu = [0.0 if s * t <= 0.0 else 2.0 * s * t / (s + t) for s, t in zip(secantes, secantes[1:])]
        debut, fin = pentes or (secantes[0], secantes[-1])
        self.pentes = [debut, *milieu, fin]

    def __call__(self, x):
        k = min(max(bisect_right(self.xs, x) - 1, 0), len(self.xs) - 2)
        pas = self.xs[k + 1] - self.xs[k]
        u = min(max((x - self.xs[k]) / pas, 0.0), 1.0)
        return ((1 + 2 * u) * (1 - u) ** 2 * self.ys[k] + u * (1 - u) ** 2 * pas * self.pentes[k]
                + u * u * (3 - 2 * u) * self.ys[k + 1] + u * u * (u - 1) * pas * self.pentes[k + 1])


# Plan de la marche : (devant, haut), un angle positif lève le talon.
def _bascule(devant, haut, degres):
    a = math.radians(degres)
    return devant * math.cos(a) + haut * math.sin(a), -devant * math.sin(a) + haut * math.cos(a)


class Pied(NamedTuple):
    balle: tuple
    tangage: float
    orteils: float


PAS_DE_DERIVEE = 1e-4


class Demarche:
    """Une allure à la taille d'un acteur. `pied(p)` : le pied gauche à la phase `p`, 0 quand il se pose, le droit une demi-phase après."""

    def __init__(self, acteur, allure):
        sq = acteur.sq
        self.a, self.allure = acteur, allure
        self.cuisse, self.mollet = sq.longueur["thigh_l"], sq.longueur["calf_l"]
        self.echelle = (self.cuisse + self.mollet) / JAMBE
        self.foulee, self.periode = allure.foulee * self.echelle, allure.foulee / allure.vitesse * math.sqrt(self.echelle)
        self.balle = acteur.balle["l"].z - acteur.sol
        self.cou_de_pied = ((acteur.cheville["l"] - acteur.balle["l"]).to_2d().length, acteur.cheville["l"].z - acteur.balle["l"].z)
        self.orteil = (acteur.orteil["l"] - acteur.balle["l"]).length
        self.demi_bassin = sq.tete("thigh_l").x
        fin = allure.appui
        self.tangage = Courbe([u * fin for u in APPUI], allure.tangage, (0.0, (allure.tangage[-1] - allure.tangage[-2]) / ((1.0 - APPUI[-2]) * fin)))
        self.orteils = Courbe([0.0, 0.80 * fin, fin], [0.0, 0.0, allure.orteils[0]], (0.0, 2.0 * allure.orteils[0] / (0.2 * fin)))
        self._preparer_le_retour()

    def _preparer_le_retour(self):
        fin = self.allure.appui
        phases = [fin, *(fin + w * (1.0 - fin) for w in RETOUR), 1.0]
        leve, pose = self._angles(self._appui(fin), fin), self._angles(self._appui(0.0), 1.0)
        avant, apres = self._angles(self._appui(fin - PAS_DE_DERIVEE), fin - PAS_DE_DERIVEE), self._angles(self._appui(PAS_DE_DERIVEE), PAS_DE_DERIVEE)
        self.angles = []
        for k, table in enumerate((self.allure.cuisse, self.allure.genou)):
            pentes = (leve[k] - avant[k]) / PAS_DE_DERIVEE, (apres[k] - pose[k]) / PAS_DE_DERIVEE
            self.angles.append(Courbe(phases, [leve[k], *table, pose[k]], pentes))
        tangages = [p - c + g for c, g, p in zip(self.allure.cuisse, self.allure.genou, self.allure.cheville)]
        self.tangage_au_retour = Courbe(phases, [self.allure.tangage[-1], *tangages, self.allure.tangage[0]], (self.tangage.pentes[-1], 0.0))

    def _hanche(self, p):
        """Où est la hanche gauche : le bassin tourne vers la jambe qui avance."""
        return self.demi_bassin * math.sin(math.radians(self.allure.lacet) * math.cos(G.TOUR * p)), self.hauteur(p)

    def hauteur(self, p):
        """Des hanches. En marche elles passent par-dessus le pied qui porte ; en course elles tombent dessus, puis volent."""
        al, moyenne = self.allure, self.allure.hauteur * self.echelle
        if al.rebond is not None:
            return moyenne - al.rebond * self.echelle * math.cos(2.0 * G.TOUR * (p - 0.03))
        p %= 0.5
        appui, vol = al.appui * self.periode, (0.5 - al.appui) * self.periode
        elan = PESANTEUR * vol / 2.0
        if p < al.appui:
            return moyenne - elan * appui / math.pi * math.sin(math.pi * p / al.appui)
        t = (p - al.appui) * self.periode
        return moyenne + elan * t - PESANTEUR * t * t / 2.0

    def _appui(self, p):
        sur_place, plat = self.deroule(p), self.allure.pose * self.echelle - self.foulee * p
        return sur_place._replace(balle=(plat + sur_place.balle[0], sur_place.balle[1]))

    def deroule(self, p, ampleur=1.0):
        """Le talon, puis la plante, puis la pointe, là où le pied est posé : ce qui porte ne glisse pas."""
        tangage, leve = self.tangage(p) * ampleur, self.orteils(p) * ampleur
        if tangage < 0.0:
            longueur = self.cou_de_pied[0] + TALON * self.echelle
            devant, haut = _bascule(longueur, 0.0, tangage)
            return Pied((devant - longueur, haut), tangage, tangage)
        devant, haut = _bascule(-self.orteil, 0.0, leve)
        return Pied((self.orteil + devant, haut), tangage, leve)

    def en_vol(self, w):
        """À la part `w` du retour : la part du chemin faite, et le pied, sa balle en hauteur seulement."""
        p = self.allure.appui + w * (1.0 - self.allure.appui)
        avance = lambda q: self.pied(min(q, 1.0 - 1e-9)).balle[0] + self.foulee * q
        depart, arrivee = self._appui(self.allure.appui).balle[0] + self.foulee * self.allure.appui, avance(1.0)
        return (avance(p) - depart) / (arrivee - depart), self.pied(min(p, 1.0 - 1e-9))

    def _angles(self, pied, p):
        """Cuisse et genou qui mettent la cheville où ce pied la veut."""
        devant, haut = self._cheville(pied)
        hanche = self._hanche(p)
        x, z = devant - hanche[0], hanche[1] - haut
        distance = min(math.hypot(x, z), (self.cuisse + self.mollet) * 0.9995)
        genou = math.pi - math.acos((self.cuisse ** 2 + self.mollet ** 2 - distance ** 2) / (2.0 * self.cuisse * self.mollet))
        cuisse = math.atan2(x, z) + math.asin(self.mollet * math.sin(genou) / distance)
        return math.degrees(cuisse), math.degrees(genou)

    def _cheville(self, pied):
        devant, haut = _bascule(-self.cou_de_pied[0], self.cou_de_pied[1], pied.tangage)
        return pied.balle[0] + devant, pied.balle[1] + self.balle + haut

    def pied(self, p):
        p %= 1.0
        if p <= self.allure.appui:
            return self._appui(p)
        cuisse, genou = (math.radians(courbe(p)) for courbe in self.angles)
        tangage, hanche = self.tangage_au_retour(p), self._hanche(p)
        cheville = (hanche[0] + self.cuisse * math.sin(cuisse) + self.mollet * math.sin(cuisse - genou),
                    hanche[1] - self.cuisse * math.cos(cuisse) - self.mollet * math.cos(cuisse - genou))
        devant, haut = _bascule(-self.cou_de_pied[0], self.cou_de_pied[1], tangage)
        plies = (self.allure.tangage[-1] - self.allure.orteils[0]) * (1.0 - G.lisse((p - self.allure.appui) / (0.3 * (1.0 - self.allure.appui))))
        return Pied((cheville[0] - devant, cheville[1] - haut - self.balle), tangage, tangage - plies)


OUVERTURE_DU_PIED = math.radians(6.0)


def _poser(acteur, cote, pied, ecart, sol):
    """`sol(cote, decalage)` relève un pied posé plus haut."""
    s = 1.0 if cote == "l" else -1.0
    repos = acteur.balle[cote]
    long_ = repos - acteur.cheville[cote]
    balle = Vector((s * ecart, -pied.balle[0], repos.z + pied.balle[1]))
    if sol:
        balle.z += sol(cote, balle - repos)
    droit = Matrix.Rotation(math.atan2(-long_.x, -long_.y), 3, "Z")
    ouvert = Matrix.Rotation(s * OUVERTURE_DU_PIED, 3, "Z")
    cheville = balle + ouvert @ Matrix.Rotation(math.radians(pied.tangage), 3, G.GAUCHE) @ droit @ (acteur.cheville[cote] - repos)
    orteil = balle + ouvert @ Matrix.Rotation(math.radians(pied.orteils), 3, G.GAUCHE) @ droit @ (acteur.orteil[cote] - repos)
    regles = G.chaine(acteur.sq, f"thigh_{cote}", f"calf_{cote}", cheville, G.DEVANT + G.GAUCHE * (0.10 * s), G.GENOU)
    regles[f"foot_{cote}"] = lambda m, poses: G.viser(m, balle)
    regles[f"ball_{cote}"] = lambda m, poses: G.viser(m, orteil)
    return regles


def jambes(demarche, phase, sol=None):
    """Les pieds, les hanches et le buste ; les bras restent à qui les appelle."""
    ecart = demarche.allure.ecart * demarche.echelle
    return G.composer(*(_poser(demarche.a, cote, demarche.pied(phase + decal), ecart, sol) for cote, decal in (("l", 0.0), ("r", 0.5))), tronc(demarche, phase))


def tronc(demarche, phase):
    """Les hanches, le buste et la tête, pour qui pose ses pieds lui-même."""
    a, al, e = demarche.a, demarche.allure, demarche.echelle
    tour = G.TOUR * phase
    lacet, thorax = math.radians(al.lacet) * math.cos(tour), math.radians(al.thorax) * math.cos(tour)
    roulis = -math.radians(al.roulis) * math.cos(tour - G.TOUR * (0.15 if al.rebond is not None else al.appui / 2.0))
    penche = math.radians(al.penche)
    repos = a.sq.tete("thigh_l").z - a.sol
    decalage = Vector((al.dandinement * e * math.cos(tour - G.TOUR * al.appui / 2.0), 0.0, demarche.hauteur(phase) - repos))
    return G.composer(
        G.bassin(decalage, lacet=-lacet, tangage=penche * 0.4, roulis=roulis),
        G.buste(flexion=penche * 0.6 + math.radians(0.15 * al.penche) * math.cos(2.0 * tour - 0.6), inclinaison=-0.8 * roulis, torsion=lacet + thorax),
        tete_droite(a))


def tete_droite(acteur, part=0.9):
    """Le regard ne suit pas le balancement du corps : la nuque le rend."""
    def rendre(nom, combien):
        repos = acteur.sq.repos[nom].to_quaternion()
        return lambda m, poses: G.orienter(m, Quaternion().slerp(repos @ m.to_quaternion().inverted(), combien))
    return {"neck_01": rendre("neck_01", 0.5 * part), "head": rendre("head", part)}


class Bras(NamedTuple):
    """En degrés : l'épaule et le coude devant > 0, l'écart du coude, et de combien la main rentre vers le milieu du corps."""
    epaule: float
    coude: float
    ecart: float
    rentre: float


# La paume regarde la cuisse, un peu en arrière et vers le sol.
PAUME = Vector((-1.0, 0.20, -0.30))


def _tourner_la_paume(acteur, cote):
    s = 1.0 if cote == "l" else -1.0
    return G.paume(acteur, cote, lambda poses: acteur.dans("spine_03", poses, Vector((s * PAUME.x, PAUME.y, PAUME.z))))


def bras_qui_balance(acteur, cote, pose):
    s = 1.0 if cote == "l" else -1.0
    haut, bas = acteur.sq.longueur[f"upperarm_{cote}"], acteur.sq.longueur[f"lowerarm_{cote}"]
    a, b, dehors, rentre = (math.radians(x) for x in (pose.epaule, pose.epaule + pose.coude, pose.ecart, pose.rentre))
    bras = Vector((s * math.sin(dehors), -math.sin(a) * math.cos(dehors), -math.cos(a) * math.cos(dehors)))
    avant_bras = Vector((-s * math.sin(rentre), -math.sin(b) * math.cos(rentre), -math.cos(b) * math.cos(rentre)))
    epaule_ = acteur.epaule[cote]
    pli, poignet = epaule_ + bras * haut, epaule_ + bras * haut + avant_bras * bas
    vers_le_coude = pli - (epaule_ + poignet) / 2.0
    return G.composer(G.bras(acteur, cote, acteur.au("spine_03", poignet), lambda poses: acteur.dans("spine_03", poses, vers_le_coude)),
                      _tourner_la_paume(acteur, cote))


RETARD_DU_BRAS = 0.03        # de cycle, sur la jambe d'en face


def bras(demarche, phase, cotes="lr"):
    al = demarche.allure
    regles = []
    for cote in cotes:
        elan = -math.cos(G.TOUR * (phase - RETARD_DU_BRAS)) * (1.0 if cote == "l" else -1.0)
        coude = al.coude[0] + al.coude[1] * elan
        # En arrière, la main passe le long de la hanche ; elle ne rentre qu'en revenant devant.
        regles += [bras_qui_balance(demarche.a, cote, Bras(al.epaule[0] + al.epaule[1] * elan, coude, al.ecart_du_coude, coude * (0.11 + 0.10 * elan))),
                   G.doigts(demarche.a, cote, flexion=al.doigts, pouce=0.15 + 0.4 * max(al.doigts - 0.4, 0.0))]
    return G.composer(*regles)


def avancer(demarche, phase, sol=None):
    return G.composer(jambes(demarche, phase, sol), bras(demarche, phase))
