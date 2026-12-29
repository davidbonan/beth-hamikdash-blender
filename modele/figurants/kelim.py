"""Les ustensiles et les charges qu'on porte d'un lieu à l'autre dans une avoda ; chacun rend sa maille, la prise à l'origine."""
import math

import numpy as np
from mathutils import Matrix, Vector

from .matieres import BRONZE, LIN, OR
from .maillage import Maillage
from .shechita import sakin
from .ustensiles import BRAISE, Machta, avouka, hatzotzra, machta, mizrak, tourner_profil, tube_simple

# Les outils de la table d'argent, à leurs cotes (mizbeach.py : Magrefot, Tsinorot).
RAYON_DU_LONG_MANCHE = 0.0145
FER_DE_LA_MAGREFA, DERRIERE_LA_PRISE = 0.52, 0.12
CENDRE, CHAIR_ROUSSIE, ECORCE, COUPE_DU_BOIS = (0.46, 0.44, 0.42), (0.13, 0.055, 0.035), (0.23, 0.17, 0.12), (0.52, 0.38, 0.23)
# « אׇרְכָּן אַמָּה » (Rambam Issurei HaMizbeach 7:3) ; leur épaisseur : CHOIX.
DEMI_GZIR, RAYON_DU_GZIR = 0.20, 0.062


def _manche(mm):
    fibre = [Vector((0.0, 0.0, z)) for z in np.linspace(-DERRIERE_LA_PRISE, FER_DE_LA_MAGREFA - 0.12, 6)]
    mm.nappe(tube_simple(fibre, RAYON_DU_LONG_MANCHE, 8), BRONZE, "objet")


def magrefa():
    mm = Maillage()
    _manche(mm)
    fer = Matrix.Translation((-0.012, 0.0, FER_DE_LA_MAGREFA)) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
    tourner_profil(mm, fer, ((0.0, 0.002), (0.004, 0.100), (0.020, 0.140), (0.024, 0.142), (0.010, 0.100), (0.006, 0.002)), BRONZE, 24)
    return mm


def tzinora():
    mm = Maillage()
    _manche(mm)
    pied = Vector((0.0, 0.0, FER_DE_LA_MAGREFA - 0.12))
    for ecart in (-0.055, 0.0, 0.055):
        dent = [pied, pied + Vector((0.0, 0.8 * ecart, 0.04)), pied + Vector((0.0, ecart, 0.10)), pied + Vector((-0.012, ecart, 0.19))]
        mm.nappe(tube_simple(dent, 0.0065, 6), BRONZE, "objet")
    return mm


def cendre():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.0, 0.30), (0.03, 0.24), (0.07, 0.14), (0.09, 0.05), (0.095, 0.002)), CENDRE, 18)
    return mm


def evar_consume():
    """Un membre roussi : l'os et ce que le feu en a laissé."""
    mm = Maillage()
    profil = ((-0.17, 0.004), (-0.16, 0.022), (-0.10, 0.018), (-0.02, 0.040), (0.07, 0.055), (0.13, 0.040), (0.16, 0.004))
    tourner_profil(mm, Matrix.Rotation(math.pi / 2.0, 4, "Y"), profil, CHAIR_ROUSSIE, 12)
    return mm


def _gzir(mm, repere):
    profil = ((-DEMI_GZIR - 0.04, 0.002), (-DEMI_GZIR - 0.04, RAYON_DU_GZIR), (0.0, RAYON_DU_GZIR * 1.05),
              (DEMI_GZIR + 0.04, RAYON_DU_GZIR), (DEMI_GZIR + 0.04, 0.002))
    couleur = lambda i, _: COUPE_DU_BOIS if i in (0, len(profil) - 2) else ECORCE
    tourner_profil(mm, repere @ Matrix.Rotation(math.pi / 2.0, 4, "Y"), profil, couleur, 14)


def gzir_de_teena():
    mm = Maillage()
    _gzir(mm, Matrix.Identity(4))
    return mm


def deux_gzirim():
    mm = Maillage()
    for cote in (-1.0, 1.0):
        _gzir(mm, Matrix.Translation((0.0, cote * RAYON_DU_GZIR, 0.0)))
    return mm


def oud_boer():
    """Un tison : une branche, son bout pris au feu."""
    mm = Maillage()
    branche = Matrix.Rotation(-math.pi / 2.0, 4, "X")
    tourner_profil(mm, branche, ((-0.12, 0.002), (-0.12, 0.014), (0.16, 0.017), (0.18, 0.002)), ECORCE, 10)
    tourner_profil(mm, branche, ((0.15, 0.019), (0.24, 0.022), (0.30, 0.012), (0.33, 0.001)), BRAISE, 10)
    return mm


DAM = (0.32, 0.008, 0.008)


def dam_dans_la_coupe():
    """Ce que le mizrak contient : une nappe au ras de sa panse."""
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.030, 0.002), (0.058, 0.078), (0.059, 0.070), (0.060, 0.002)), DAM, 20)
    return mm


def filet_de_dam(longueur=0.10):
    mm = Maillage()
    mm.nappe(tube_simple([Vector((0.0, 0.0, -longueur * k / 5)) for k in range(6)], 0.006, 6), DAM, "objet")
    return mm


def jet_de_dam():
    """La gerbe en l'air, groupée comme elle quitte la coupe ; son z est le sens du vol."""
    mm, hasard = Maillage(), np.random.default_rng(7)
    for _ in range(16):
        ou, r = Vector((*hasard.normal(0.0, 0.035, 2), hasard.normal(0.0, 0.09))), hasard.uniform(0.006, 0.015)
        tourner_profil(mm, Matrix.Translation(ou), ((-2.2 * r, 0.001), (-0.8 * r, 0.8 * r), (0.4 * r, r), (1.4 * r, 0.001)), DAM, 6)
    return mm


def tache_de_dam():
    """Sur les deux faces de l'angle : « שְׁתַּיִם שֶׁהֵן אַרְבַּע » (Zeva'him 5:3). L'arête le long du z, les faces vers +x et +y."""
    mm, hasard = Maillage(), np.random.default_rng(11)
    for face in (Matrix.Rotation(math.pi / 2.0, 4, "Y"), Matrix.Rotation(-math.pi / 2.0, 4, "X")):
        for _ in range(13):
            loin, haut, r = abs(hasard.normal(0.0, 0.13)), hasard.normal(0.0, 0.13), hasard.uniform(0.012, 0.045)
            au_mur = Vector((0.004, -loin, haut)) if face.col[2].x > 0.5 else Vector((-loin, 0.004, haut))
            tourner_profil(mm, Matrix.Translation(au_mur) @ face, ((0.0, r), (0.002, 0.8 * r), (0.003, 0.002)), DAM, 9)
    return mm


def mizrak_d_or():
    mm = Maillage()
    mizrak(mm, Matrix.Identity(4))
    return mm


def kos_d_or():
    """« הִשְׁקוּ אֶת הַתָּמִיד בְּכוֹס שֶׁל זָהָב » (Tamid 3:4) ; assez large pour un museau : CHOIX."""
    mm = Maillage()
    dehors = ((0.0, 0.002), (0.004, 0.045), (0.012, 0.040), (0.030, 0.075), (0.070, 0.100), (0.090, 0.104))
    tourner_profil(mm, Matrix.Identity(4), dehors + tuple((z + 0.004, 0.95 * r) for z, r in reversed(dehors[2:])) + ((0.034, 0.002),), OR, 28)
    return mm


RAYON_DE_L_AVOUKA = 0.017


def avouka_allumee():
    mm = Maillage()
    avouka(mm, Matrix.Identity(4))
    tourner_profil(mm, Matrix.Translation((0.0, 0.0, 0.42)), ((0.0, 0.030), (0.05, 0.046), (0.12, 0.034), (0.20, 0.012), (0.25, 0.001)), BRAISE, 12)
    return mm


def couteau():
    mm = Maillage()
    sakin(mm, Matrix.Identity(4))
    return mm


TEFAH_M = 0.08
DEMI_TENI = 0.118


def teni():
    """Aux cotes de celui que le Heikhal montre (bayit/kelim.py) ; la base à l'origine."""
    mm = Maillage()
    profil = ((0.0, 0.001), (0.0, 0.072), (0.067, 0.096), (0.120, 0.108), (0.133, 0.1176), (0.139, 0.115), (0.139, 0.108), (0.072, 0.091), (0.014, 0.067), (0.014, 0.001))
    tourner_profil(mm, Matrix.Identity(4), profil, OR, 30)
    return mm


def efer_dans_le_teni():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.110, 0.099), (0.128, 0.060), (0.136, 0.025), (0.138, 0.001)), CENDRE, 18)
    return mm


def kouz():
    """« דּוֹמֶה לְקִיתוֹן גָּדוֹל שֶׁל זָהָב » (Tamid 3:6), aux cotes de bayit/kelim.py ; tenu au fond."""
    mm = Maillage()
    tefah = ((0.0, 0.0), (0.0, 0.62), (0.1, 0.7), (0.8, 1.05), (1.2, 1.12), (1.75, 0.95), (2.1, 0.5), (2.3, 0.42), (2.62, 0.6), (2.62, 0.5), (2.35, 0.36), (2.2, 0.01))
    tourner_profil(mm, Matrix.Identity(4), tuple((z * TEFAH_M, max(r * TEFAH_M, 0.001)) for z, r in tefah), OR, 28)
    return mm


MECHE = (0.10, 0.08, 0.07)


def pakh_hashemen():
    """L'huile neuve, « חֲצִי לֹג » par lampe (Mena'hot 9:3) ; la forme du flacon : CHOIX."""
    mm = Maillage()
    profil = ((0.0, 0.001), (0.0, 0.032), (0.020, 0.048), (0.075, 0.052), (0.115, 0.030), (0.145, 0.017), (0.168, 0.027), (0.168, 0.020), (0.146, 0.012), (0.130, 0.001))
    tourner_profil(mm, Matrix.Identity(4), profil, OR, 24)
    return mm


def petila():
    """La mèche consumée, entre deux doigts."""
    mm = Maillage()
    mm.nappe(tube_simple([Vector((0.0, -0.05, 0.02 - 0.012 * k)) for k in range(6)], 0.005, 6), MECHE, "objet")
    return mm


# Où la droite tient la trompette, depuis l'embouchure, qui est du côté du pouce ; la prise à l'origine.
LONGUEUR_DE_LA_PRISE, RAYON_DE_LA_TROMPETTE = 0.24, 0.0075


def trompette():
    mm = Maillage()
    hatzotzra(mm, Matrix.Rotation(math.pi, 4, "X") @ Matrix.Translation((0.0, 0.0, -LONGUEUR_DE_LA_PRISE)))
    return mm


def soudar():
    """« וְהַסּוּדָרִים בְּיָדוֹ » (Tamid 7:3) : un linge plié sur son long, pendu à la main."""
    mm = Maillage()
    rangs = [[Vector((0.10 * x * (0.35 + 0.65 * min(k / 3.0, 1.0)), 0.018 * math.sin(2.2 * x + 0.8 * k), -0.055 * k)) for x in np.linspace(-1.0, 1.0, 7)] for k in range(11)]
    mm.nappe(rangs, LIN, "objet", ferme=False)
    mm.nappe([rang[::-1] for rang in rangs], LIN, "objet", ferme=False)
    return mm


# « וְהַכַּף דּוֹמֶה לְתַרְקָב גָּדוֹל שֶׁל זָהָב, מַחֲזִיק שְׁלֹשֶׁת קַבִּים. וְהַבָּזֶךְ הָיָה בְתוֹכוֹ » (Tamid 5:4).
DEMI_KAF, DEMI_BAZIKH = 0.115, 0.075


def kaf():
    mm = Maillage()
    dehors = ((0.0, 0.002), (0.0, 0.075), (0.03, 0.095), (0.11, DEMI_KAF))
    tourner_profil(mm, Matrix.Identity(4), dehors + ((0.112, 0.108), (0.035, 0.088), (0.010, 0.070), (0.010, 0.002)), OR, 30)
    return mm


def couvercle_du_kaf():
    mm = Maillage()
    tourner_profil(mm, Matrix.Translation((0.0, 0.0, 0.112)), ((0.0, 0.118), (0.012, 0.112), (0.030, 0.050), (0.034, 0.010), (0.050, 0.014), (0.058, 0.002)), OR, 28)
    return mm


KETORET = (0.20, 0.10, 0.045)


def bazikh():
    mm = Maillage()
    dehors = ((0.0, 0.002), (0.0, 0.040), (0.020, 0.062), (0.060, DEMI_BAZIKH))
    tourner_profil(mm, Matrix.Identity(4), dehors + ((0.062, 0.070), (0.022, 0.056), (0.008, 0.036), (0.008, 0.002)), OR, 26)
    return mm


def ketoret_dans_le_bazikh():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.050, 0.068), (0.072, 0.046), (0.086, 0.018), (0.089, 0.001)), KETORET, 16)
    return mm


def ketoret_dans_les_paumes():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((-0.010, 0.050), (0.008, 0.042), (0.022, 0.018), (0.026, 0.001)), KETORET, 14)
    return mm


def ketoret_sur_les_braises():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.0, 0.105), (0.012, 0.080), (0.020, 0.040), (0.023, 0.001)), KETORET, 18)
    return mm


# « שֶׁל זָהָב », trois kabin contre quatre (Yoma 4:4) : le bassin d'un dixième plus étroit que celui d'argent.
MACHTA_D_OR = Machta(OR, 0.12, 1.0)


def pelle(modele):
    mm = Maillage()
    machta(mm, Maillage(), Matrix.Identity(4), modele)
    return mm


def gehalim(modele):
    mm = Maillage()
    machta(Maillage(), mm, Matrix.Identity(4), modele)
    return mm


def gehalim_en_tas():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.0, 0.150), (0.022, 0.120), (0.036, 0.060), (0.040, 0.001)), BRAISE, 20)
    return mm


# Aux cotes de celle que l'Azara garde à terre (mizbeach.py : Magrefa).
DE_LA_PRISE_AU_DISQUE, RAYON_DE_LA_GRANDE_MAGREFA = 0.936, 0.024


def grande_magrefa():
    mm = Maillage()
    mm.nappe(tube_simple([Vector((0.0, 0.0, z)) for z in np.linspace(-0.14, 0.62, 6)], RAYON_DE_LA_GRANDE_MAGREFA, 9), BRONZE, "objet")
    disque = Matrix.Translation((-0.012, 0.0, DE_LA_PRISE_AU_DISQUE)) @ Matrix.Rotation(math.pi / 2.0, 4, "Y")
    tourner_profil(mm, disque, ((0.0, 0.002), (0.0, 0.36), (0.014, 0.36), (0.043, 0.264), (0.058, 0.096), (0.058, 0.002)), BRONZE, 30)
    return mm


def filet_de_vin():
    mm = Maillage()
    mm.nappe(tube_simple([Vector((0.0, 0.0, -0.04 * k)) for k in range(6)], 0.007, 6), (0.16, 0.008, 0.025), "objet")
    return mm


MARBRE, FER, NOIR, PATE = (0.78, 0.75, 0.70), (0.20, 0.19, 0.18), (0.012, 0.011, 0.010), (0.78, 0.68, 0.48)


def bor_hamaftechot():
    """Le creux sous la dalle, une ama sur une ama (Middot 1:9)."""
    mm = Maillage()
    demi = 0.23
    coins = [Vector((x * demi, y * demi, 0.004)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    mm.nappe([coins, [0.5 * c + Vector((0.0, 0.0, 0.002)) for c in coins]], NOIR, "objet", pole_fin=Vector((0.0, 0.0, 0.004)))
    return mm


def mafteach():
    """La clef d'une serrure du Heikhal ; sa forme : CHOIX."""
    mm = Maillage()
    mm.nappe(tube_simple([Vector((0.0, -0.20 + 0.06 * k, 0.0)) for k in range(6)], 0.008, 7), FER, "objet")
    for y in (-0.19, -0.16, -0.13):
        mm.nappe(tube_simple([Vector((0.0, y, 0.0)), Vector((0.0, y, -0.05))], 0.005, 6), FER, "objet")
    return mm


def maftechot():
    """Les clefs à leur chaîne : deux longues tiges dentées, un anneau ; leur forme : CHOIX."""
    mm = Maillage()
    anneau = [Vector((0.028 * math.cos(a), 0.0, 0.028 * math.sin(a))) for a in np.linspace(0.0, 2.0 * math.pi, 15)]
    mm.nappe(tube_simple(anneau, 0.004, 6), FER, "objet")
    for sens in (-1.0, 1.0):
        axe = Vector((0.22 * sens, 0.03 * sens, -1.0)).normalized()
        depart = Vector((0.012 * sens, 0.0, -0.028))
        mm.nappe(tube_simple([depart + axe * z for z in np.linspace(0.0, 0.24, 5)], 0.007, 7), FER, "objet")
        for k in range(3):
            pied = depart + axe * (0.17 + 0.03 * k)
            mm.nappe(tube_simple([pied, pied + Vector((0.045, 0.0, 0.0))], 0.005, 6), FER, "objet")
    return mm


def halla_crue():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.0, 0.002), (0.0, 0.105), (0.030, 0.110), (0.055, 0.075), (0.062, 0.002)), PATE, 18)
    return mm


EAU = (0.50, 0.60, 0.64)


def filet_d_eau(elan=1.25, chute=0.52):
    """Du bec vers les mains, en arc ; il part vers le -y."""
    mm = Maillage()
    fin = math.sqrt(2.0 * chute / 9.81)
    chemin = [Vector((0.0, -elan * t, -4.905 * t * t)) for t in np.linspace(0.0, fin, 9)]
    mm.nappe(tube_simple(chemin, 0.008, 7), EAU, "objet")
    return mm


def corde(longueur):
    """Pendue à l'origine, longue de `longueur` avant qu'on l'étire."""
    mm = Maillage()
    mm.nappe(tube_simple([Vector((0.0, 0.0, -longueur * k / 6)) for k in range(7)], 0.017, 8), (0.34, 0.24, 0.13), "objet")
    return mm
