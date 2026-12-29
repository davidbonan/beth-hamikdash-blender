"""Le tamid en ses morceaux, comme la Mishna le partage entre ceux qui le portent (Tamid 4:2-3) : chacun taillé dans l'agneau étiré, et refermé."""
import math
from typing import NamedTuple

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

from .betes import JARRETS_DU_SEH, LAINE_DU_SEH, SEH_BLEND
from .maillage import Maillage
from .matieres import ARGENT, CHAIR, OR, bois, poil, teinter_maillage, teinter_par_point
from .ustensiles import tourner_profil, tube_simple

GAUCHE, DROITE = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
_NUQUE = ((0.74, 0.0, 0.60), (0.7, 0.0, 0.7))
_SOUS = lambda z: ((0.0, 0.0, z), (0.0, 0.0, -1.0))
_SUR = lambda z: ((0.0, 0.0, z), (0.0, 0.0, 1.0))
_DEVANT = lambda x: ((x, 0.0, 0.0), (1.0, 0.0, 0.0))
_DERRIERE = lambda x: ((x, 0.0, 0.0), (-1.0, 0.0, 0.0))
_COTE = lambda sens: ((0.0, 0.0, 0.0), sens)
_SANS_LA_TETE = (_NUQUE[0], tuple(-c for c in _NUQUE[1]))
_GENOU = 0.80
# Dans le repère de `Seh_etire` : les plans qui bornent chaque morceau, (point, normale vers ce qu'on garde).
DECOUPE = {
    "rosh": (_NUQUE,),
    "yad_yamin": (_DEVANT(0.56), _DERRIERE(_GENOU), _SOUS(0.42), _COTE(DROITE)),
    "yad_smol": (_DEVANT(0.56), _DERRIERE(_GENOU), _SOUS(0.42), _COTE(GAUCHE)),
    "haze": (_DEVANT(0.56), _SUR(0.42), _SANS_LA_TETE, _SOUS(0.56)),
    "gera": (_DEVANT(0.56), _SUR(0.56), _SANS_LA_TETE),
    "dofen_yamin": (_DEVANT(0.20), _DERRIERE(0.56), _COTE(DROITE)),
    "dofen_smol": (_DEVANT(0.20), _DERRIERE(0.56), _COTE(GAUCHE)),
    "regel_yamin": (_DERRIERE(0.20), _SOUS(0.50), _COTE(DROITE)),
    "regel_smol": (_DERRIERE(0.20), _SOUS(0.50), _COTE(GAUCHE)),
    "oketz": (_DERRIERE(0.20), _SUR(0.50)),
}
# « חָתַךְ אֶת הַכְּרָעַיִם » (Tamid 4:2) : le bas des pattes. Pendu par le jarret, celui de derrière est déjà hors de vue.
KRAAYIM = {"kraa_yamin": (_DEVANT(_GENOU), _SOUS(0.42), _COTE(DROITE)), "kraa_smol": (_DEVANT(_GENOU), _SOUS(0.42), _COTE(GAUCHE))}
# « רֹאשׁ… וּבֵית שְׁחִיטָתוֹ מִלְמַעְלָן » (Tamid 4:3) : portée comme elle pend, la coupe en haut.
REDRESSEE = Matrix.Rotation(math.pi / 2.0, 4, "Y")
JUSQU_A_LA_POITRINE = 0.42
# Où la lame détache chacun de ce qui pend encore, au ras des plans de `DECOUPE`.
OU_COUPER = {"rosh": (0.74, 0.0, 0.52), "yad_yamin": (0.56, -0.08, 0.34), "yad_smol": (0.56, 0.08, 0.34), "haze": (0.56, 0.0, 0.42), "gera": (0.56, 0.0, 0.54),
             "dofen_yamin": (0.36, -0.10, 0.40), "dofen_smol": (0.36, 0.10, 0.40), "oketz": (0.20, 0.0, 0.50), "regel_yamin": (0.20, -0.04, 0.46), "regel_smol": (0.20, 0.0, 0.46)}
FACES_D_UN_MORCEAU = 420
_PLANS = {**DECOUPE, **KRAAYIM}
_CENTRES = {}


def _tailler(plans, couleur, matiere, nom, gonfle=0.0):
    with bpy.data.libraries.load(str(SEH_BLEND)) as (_, charge):
        charge.meshes = ["Seh_etire"]
    me = charge.meshes[0]
    bm = bmesh.new()
    bm.from_mesh(me)
    for ou, normale in plans:
        tout = [*bm.verts, *bm.edges, *bm.faces]
        bmesh.ops.bisect_plane(bm, geom=tout, plane_co=ou, plane_no=normale, clear_inner=True)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0)
    if gonfle:
        for v in bm.verts:
            v.co += v.normal * gonfle
    centre = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    bmesh.ops.translate(bm, verts=bm.verts, vec=-centre)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if couleur is CHAIR:
        teinter_par_point(me, _chair_et_graisse)
    else:
        teinter_maillage(me, couleur)
    me.materials.append(matiere)
    objet = bpy.data.objects.new(nom, me)
    if len(me.polygons) > FACES_D_UN_MORCEAU:
        objet.modifiers.new("allege", "DECIMATE").ratio = FACES_D_UN_MORCEAU / len(me.polygons)
    return objet, centre


def _chair_et_graisse(p):
    """La viande dépouillée n'est pas d'un seul rouge : la graisse la couvre par nappes, blanche, et court entre les muscles."""
    nappe = noise.noise(p * 13.0) + 0.45 * noise.noise(p * 34.0 + Vector((7.0, 0.0, 0.0)))
    part = min(max((nappe + 0.05) / 0.35, 0.0), 1.0)
    return tuple(c + (g - c) * 0.80 * part * part * (3.0 - 2.0 * part) for c, g in zip(CHAIR, GRAISSE))


def centre_de(nom):
    if nom not in _CENTRES:
        objet, _CENTRES[nom] = _tailler(_PLANS[nom], CHAIR, bois(), nom)
        bpy.data.objects.remove(objet)
    return _CENTRES[nom]


def morceau(nom):
    """La tête garde sa laine : « חָתַךְ אֶת הָרֹאשׁ » avant que la peau n'en soit ôtée (Tamid 4:2)."""
    couleur, matiere = (LAINE_DU_SEH, poil) if nom in ("rosh", *KRAAYIM) else (CHAIR, bois)

    def construire():
        objet = _tailler(_PLANS[nom], couleur, matiere(), nom)[0]
        if nom == "rosh":
            objet.data.transform(REDRESSEE)
        return objet
    return construire


def pose_du_pendu(nom, pendu):
    """La place de ce morceau, encore sur la bête pendue."""
    tourne = pendu.to_3x3().to_4x4()
    return Matrix.Translation(pendu @ centre_de(nom)) @ (tourne @ REDRESSEE.inverted() if nom == "rosh" else tourne)


def peder():
    """« נָטַל אֶת הַפֶּדֶר, וּנְתָנוֹ עַל בֵּית שְׁחִיטַת הָרֹאשׁ מִלְמַעְלָן » (Tamid 4:2) ; dans le repère de la tête."""
    mm = Maillage()
    coupe = REDRESSEE @ (Vector(_NUQUE[0]) - centre_de("rosh"))
    tourner_profil(mm, Matrix.Translation(coupe), ((-0.020, 0.088), (0.004, 0.080), (0.016, 0.050), (0.020, 0.002)), GRAISSE, 16)
    return mm


def toison(plans, nom):
    """La peau encore sur lui, au-delà de `plans` ; dans le repère de la bête."""
    def construire():
        objet, centre = _tailler((_SANS_LA_TETE, *plans), LAINE_DU_SEH, poil(), nom, gonfle=0.008)
        objet.modifiers["allege"].ratio = min(6.0 * objet.modifiers["allege"].ratio, 1.0)
        objet.data.transform(Matrix.Translation(centre))
        return objet
    return construire


# « הָיָה מַפְשִׁיט וְיוֹרֵד, עַד שֶׁהוּא מַגִּיעַ לֶחָזֶה… מֵרַק אֶת הַהֶפְשֵׁט » (Tamid 4:2) : en deux fois, la tête et les kraayim coupés entre elles.
TOISONS = {"toison_du_haut": toison((_DERRIERE(JUSQU_A_LA_POITRINE),), "toison_du_haut"), "toison_du_bas": toison((_DEVANT(JUSQU_A_LA_POITRINE), _DERRIERE(_GENOU)), "toison_du_bas")}


def pendu_au_crochet(crochet):
    """« נוֹקְבוֹ מִתּוֹךְ עַרְכֻּבּוֹ וְתוֹלֶה בּוֹ » (Tamid 4:2) : la tête en bas, le ventre au sud, vers qui le dépèce."""
    tourne = Matrix(((0, -1, 0), (0, 0, 1), (-1, 0, 0)))
    m = tourne.to_4x4()
    m.translation = Vector(crochet) - tourne @ JARRETS_DU_SEH
    return m


def _bassin(mm, metal, rayon=0.13, haut=0.07):
    dehors = ((0.0, 0.002), (0.004, 0.55 * rayon), (0.35 * haut, 0.88 * rayon), (haut, rayon))
    tourner_profil(mm, Matrix.Identity(4), dehors + tuple((z + 0.004, 0.96 * r) for z, r in reversed(dehors[1:])) + ((0.006, 0.002),), metal, 26)


# « הַקְּרָבִים הַנְּתוּנִים בְּבָזֵךְ, וּכְרָעַיִם עַל גַּבֵּיהֶם מִלְמַעְלָה » (Tamid 4:3).
def bazikh_d_argent():
    mm = Maillage()
    _bassin(mm, ARGENT)
    return mm


def kravayim():
    mm = Maillage()
    boucle = [Vector((0.075 * math.cos(a) * (1.0 - 0.03 * a), 0.075 * math.sin(a) * (1.0 - 0.03 * a), 0.045 + 0.006 * a)) for a in np.linspace(0.0, 14.0, 44)]
    mm.nappe(tube_simple(boucle, 0.016, 7), (0.50, 0.28, 0.22), "objet")
    return mm


def kraayim():
    mm = Maillage()
    for k in range(4):
        d = Vector((math.cos(0.5 + 0.7 * k), math.sin(0.5 + 0.7 * k), 0.0))
        mm.nappe(tube_simple([d * -0.12 + Vector((0, 0, 0.135 + 0.01 * k)), d * 0.12 + Vector((0, 0, 0.14 + 0.01 * k))], 0.013, 7), CHAIR, "objet")
    return mm


GRAISSE, FARINE, PATE_CUITE, VIN = (0.80, 0.72, 0.56), (0.86, 0.80, 0.66), (0.52, 0.30, 0.12), (0.16, 0.008, 0.025)


def kli_solet():
    mm = Maillage()
    _bassin(mm, OR)
    return mm


def solet():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.055, 0.118), (0.085, 0.075), (0.102, 0.03), (0.106, 0.002)), FARINE, 20)
    return mm


# « מַחֲצִיתָהּ בַּבֹּקֶר » (Vayikra 6:13) : douze 'halot par issaron, six le matin (Rambam Maassei HaKorbanot 13:2-4).
def kli_havitin():
    mm = Maillage()
    _bassin(mm, OR, 0.15, 0.04)
    return mm


def havitin():
    mm = Maillage()
    for k in range(6):
        ou = Vector((0.065 * math.cos(k * math.pi / 3), 0.065 * math.sin(k * math.pi / 3), 0.03 + 0.016 * (k % 2)))
        tourner_profil(mm, Matrix.Translation(ou), ((0.0, 0.002), (0.0, 0.046), (0.012, 0.050), (0.016, 0.040), (0.017, 0.002)), PATE_CUITE, 14)
    return mm


def kli_yayin():
    mm = Maillage()
    _bassin(mm, OR, 0.085, 0.12)
    return mm


def yayin():
    mm = Maillage()
    tourner_profil(mm, Matrix.Identity(4), ((0.095, 0.078), (0.096, 0.002)), VIN, 18)
    return mm


# Qui porte quoi, et de quelle main (Tamid 4:3) ; les quatre derniers portent leur vase à deux mains.
PORTEURS = (
    {"r": "rosh", "l": "regel_yamin"},
    {"r": "yad_yamin", "l": "yad_smol"},
    {"r": "oketz", "l": "regel_smol"},
    {"r": "haze", "l": "gera"},
    {"r": "dofen_yamin", "l": "dofen_smol"},
)
class Vase(NamedTuple):
    """`demi` : du milieu à la paume. Le vase revient de l'autel ; ce qu'il contient y reste."""
    nom: str
    construire: object
    demi: float
    contenu: tuple


VASES = (Vase("bazikh_hakravayim", bazikh_d_argent, 0.13, (kravayim, kraayim)), Vase("kli_solet", kli_solet, 0.13, (solet,)),
         Vase("kli_havitin", kli_havitin, 0.15, (havitin,)), Vase("kli_yayin", kli_yayin, 0.085, (yayin,)))
