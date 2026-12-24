import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA, Z_AZ, Z_BAT, Z_EZN
from blockout.primitives.parametres import Z_MAARAKHA

from ..matieres import BRONZE, CHENE, LIN, OR, SHANI, bois, laine, lin, metal
from ..corps import Gabarit, _alea
from ..maillage import TOUR, Maillage, pave
from ..habillage import HAUT_Z, _objet, lier, objet_du_maillage, porter
from ..ustensiles import MACHTA_DE_KIPPOUR, PRISE_DU_SEFER, machta, mizrak, sefer, tube_simple
from ..mise_en_scene import (Contact, poser_la_paume, assis, ecouter, lire_le_sefer, mains_aux_genoux,
                             repere_sefer_sur_les_genoux, repere_vers, saisir, tenir, tenir_le_sefer)
from ..bigdei_kehouna import cohen, pendre_les_grelots
from ..genere import plier_la_robe
from ..tenues import fidele
from ..role import Objet, Role, role_en_pose
from ..betes import FRONT_DU_SEIR, amener_le_par, amener_le_seir, poser_seir


def _charge(role, charger):
    """Le rôle, et ce qu'on ajoute à son figurant une fois bâti."""
    def batir():
        h = role.batir()
        charger(h)
        return h
    return role._replace(batir=batir)


def _en_or(nom, ou, cap, **reglages):
    return _charge(role_en_pose(nom, "bigdei_zahav", ou, cap, famille="cohanim", **reglages),
                   lambda h: pendre_les_grelots(h, h.ourlet, 0.0, "racine"))


def _en_lin(nom, ou, cap, **reglages):
    return role_en_pose(nom, "bigdei_lavan", ou, cap, famille="cohanim", **reglages)


def _tenir_le_mizrak(h):
    tenir(h, "mizrak", mizrak, "buste", repere_vers(h.paume, G.HAUT, G.GAUCHE))


# « הִשְׁתַּחֲוָיָה זֶה פִּשּׁוּט יָדַיִם וְרַגְלַיִם עַד שֶׁנִּמְצָא מֻטָּל עַל פָּנָיו אַרְצָה » (Rambam Tefila 5:13) :
# le bassin bascule d'un quart de tour et le corps entier le suit, étendu, les bras allongés devant la tête.
HAUTEUR_DU_BASSIN_COUCHE = 0.13


def prosternation(h, a, horloge, t):
    pivot = a.bassin
    couche = Matrix.Rotation(math.pi / 2.0, 3, G.GAUCHE)
    descente = Vector((0.0, 0.0, a.sol + HAUTEUR_DU_BASSIN_COUCHE - pivot.z))
    loin = Vector((0.0, 0.0, -1.0))

    def pointe(cote):
        return {f"foot_{cote}": lambda m, poses: G.viser(m, m.translation + couche @ (loin + G.LATERAL * 0.3)),
                f"ball_{cote}": lambda m, poses: G.viser(m, m.translation + couche @ loin)}

    def main_devant(s):
        return a.au("spine_03", Vector((s * 0.17, -0.10, h.z_tete + 0.32)))

    return G.composer(G.bassin(descente, tangage=math.pi / 2.0), G.respiration(horloge, t, ampleur=0.008),
                      G.buste(flexion=-0.06), G.tete(flexion=-0.10),
                      pointe("l"), pointe("r"),
                      G.bras(a, "l", main_devant(1.0)), G.bras(a, "r", main_devant(-1.0)),
                      G.paume(a, "l", lambda poses: a.dans("spine_03", poses, G.DEVANT)),
                      G.paume(a, "r", lambda poses: a.dans("spine_03", poses, G.DEVANT)),
                      G.doigts(a, "l", 0.08, 0.1), G.doigts(a, "r", 0.08, 0.1))


# Au nord-est de l'autel, où les boucs ont été tirés au sort (Yoma 3:9), tourné vers la porte de son départ (Yoma 4:2).
SEIR_OU = (-17.5, 10.6, Z_AZ)


# « וְסוֹמֵךְ שְׁתֵּי יָדָיו עָלָיו וּמִתְוַדֶּה » (Yoma 6:2), « בֵּין שְׁתֵּי קַרְנָיו » (Rambam Ma'asse HaKorbanot 3:14) : la tête du bouc
# sous ses deux paumes, le corps en travers devant lui (CHOIX).
def _sair_hamishtaleach():
    nom = "sair_hamishtaleach"
    role = role_en_pose(nom, nom, SEIR_OU, 0.0, famille="cohanim")
    return _charge(role, lambda h: amener_le_seir(h, Vector((h.paume.x, h.paume.y, h.sol + FRONT_DU_SEIR.z))))


# « בָּרִאשׁוֹנָה הָיוּ קוֹשְׁרִין לָשׁוֹן שֶׁל זְהוֹרִית עַל פֶּתַח אוּלָם מִבַּחוּץ » (Yoma 67a) : rouge au départ du bouc,
# blanche quand il est au désert (Yoma 6:8). Le jambage nord, au bord de la façade, l'anneau, la hauteur et la taille
# de la langue : CHOIX. Son nu regarde le sud et prend le soleil ; celui du jambage sud reste à l'ombre.
LASHON_OU = (-75.4, 10.0, Z_BAT + 4.5)
LASHON_CAP = 180.0
NEIGE = (0.88, 0.87, 0.84)


def _lashon_zehorit(k, couleur):
    nom = f"lashon_zehorit_{k}"

    def batir():
        ruban, anneau = Maillage(), Maillage()
        centre = Vector((0.0, 0.045, -0.04))
        tour = [centre + Vector((0.0, 0.04 * math.cos(a), 0.04 * math.sin(a))) for a in np.linspace(0.0, TOUR, 17)]
        anneau.nappe(tube_simple(tour, 0.006, 6), BRONZE, "objet")
        noeud = centre + Vector((0.0, 0.0, -0.04))
        boucle = [noeud + Vector((0.014 * math.sin(a), 0.014 * math.cos(a), 0.0)) for a in np.linspace(0.0, TOUR, 13)]
        ruban.nappe(tube_simple(boucle, 0.007, 6), couleur, "objet")
        pan = [noeud + Vector((0.006 * math.sin(2.1 * j), 0.012 * math.sin(1.3 * j), -0.04 * j)) for j in range(13)]
        ruban.nappe([[p + Vector((dx, dy, 0.0)) for dx, dy in ((-0.018, 0.002), (0.018, 0.002), (0.018, -0.002),
                                                                (-0.018, -0.002))] for p in pan], couleur, "objet")
        pose = objet_du_maillage(ruban, nom, laine())
        fer = objet_du_maillage(anneau, f"{nom}_anneau", metal())
        bpy.context.scene.collection.objects.link(fer)
        fer.parent = pose
        return pose
    return Objet(nom, "lashon_zehorit", batir, LASHON_OU, LASHON_CAP)


# Les cohanim dans l'Ezrat Cohanim, les Israélites dans l'Ezrat Israël (Middot 5:1), tous la tête vers le Heikhal.
# Couché, un homme tient 3,5 amot devant ses pieds et 2 derrière : ni sur le yessod, ni sous les lishkot qui flanquent Nikanor.
PROSTERNES_COHANIM = ((-17.5, 26.0), (-17.0, 18.5), (-17.8, -3.0), (-17.2, -14.0), (-17.6, -27.0))
PROSTERNES_ISRAEL = ((-4.5, -41.0), (-5.2, -33.5), (-4.2, -26.5), (-4.8, 24.5), (-4.0, 31.0), (-5.0, 37.5), (-4.4, 44.0))


def _gabarit_de_prosterne(nom):
    age = 0.35 + 0.55 * _alea(nom, 0)
    return Gabarit(1.66 + 0.16 * _alea(nom, 1), age=age, poids=0.4 + 0.3 * _alea(nom, 2),
                   peau="old_caucasian_male" if age > 0.8 else "middleage_caucasian_male")


def _prosterne(nom, batir, ou, famille=None):
    cap = 180.0 + 6.0 * (_alea(nom, 3) - 0.5)
    return Role(nom, "korim_oumishtahavim", batir, prosternation, (*ou, Z_AZ), cap, famille=famille)


def _cohen_prosterne(k):
    nom = f"korim_oumishtahavim_{k + 1}"
    gabarit = _gabarit_de_prosterne(nom)
    return _prosterne(nom, lambda: cohen(nom, gabarit, gris=gabarit.age > 0.7), PROSTERNES_COHANIM[k], "cohanim")


def _israel_prosterne(k):
    nom = f"korim_oumishtahavim_{len(PROSTERNES_COHANIM) + k + 1}"
    gabarit = _gabarit_de_prosterne(nom)
    tete = "talith" if k % 2 == 0 else "kippa"
    return _prosterne(nom, lambda: fidele(nom, "costume", gabarit, gris=gabarit.age > 0.7, tete=tete),
                      PROSTERNES_ISRAEL[k])


# « מָסְרוּ לוֹ זְקֵנִים מִזִּקְנֵי בֵית דִּין, וְקוֹרִין לְפָנָיו בְּסֵדֶר הַיּוֹם » (Yoma 1:3) : sur le banc de la Lishkat Parhedrin,
# l'un lit, l'autre écoute.
BANC_DES_ANCIENS = 1.0 * AMA


def _zaken(k, ou, lit):
    nom = f"zekenim_{k + 1}"
    gabarit = Gabarit(1.70 + 0.06 * _alea(nom, 1), age=0.88 + 0.08 * _alea(nom, 0), poids=0.45, peau="old_caucasian_male")

    def geste(h, a, horloge, t):
        corps = assis(a, horloge, t, BANC_DES_ANCIENS, 0.3 * k)
        if lit:
            return lire_le_sefer(h, a, corps, horloge, t)
        corps = G.composer(corps, G.buste(flexion=0.12))
        return G.composer(corps, G.tete(flexion=0.10 + 0.05 * horloge.onde(t, 5.3)), mains_aux_genoux(a, corps))

    def batir():
        h = plier_la_robe(fidele(nom, "costume", gabarit, gris=True, tete="talith"))
        return tenir_le_sefer(h, repere_sefer_sur_les_genoux) if lit else h
    return Role(nom, "zekenim", batir, geste, ou, -90.0)


# Assis devant eux, il écoute ; le siège est un CHOIX. En habits d'or : il les porte « בְּיוֹם עֲבוֹדָתוֹ וַאֲפִלּוּ שֶׁלֹּא
# בִּשְׁעַת עֲבוֹדָה » (Rambam Klei HaMikdash 8:11), et ces sept jours il sert (Yoma 1:2) — l'habit de l'étude, CHOIX.
# « הוּא פוֹרֵשׁ וּבוֹכֶה, וְהֵן פּוֹרְשִׁין וּבוֹכִין » (Yoma 1:5) : chacun détourné, la tête basse, la droite sur les yeux.
def pleurer(h, a, horloge, t):
    sanglot = 0.5 + 0.5 * horloge.onde(t, 3.4)
    yeux = a.au("spine_03", Vector((0.02, -0.15, h.z_epaule + 0.16)))
    sur_les_yeux = lambda poses: Contact(yeux(poses), a.dans("spine_03", poses, -G.DEVANT), a.dans("spine_03", poses, G.GAUCHE + G.HAUT * 0.6))
    return G.composer(G.debout(a, horloge, t, 0.5, regard=0.0), G.buste(flexion=0.10 + 0.04 * sanglot),
                      G.tete(flexion=0.30 + 0.06 * sanglot), poser_la_paume(a, "r", sur_les_yeux),
                      G.doigts(a, "r", 0.20, 0.1), G.doigts(a, "l", 0.35, 0.15))


# Les anciens de la kehouna qui le reçoivent au Beit Avtinas (Yoma 1:5), hors service : vêtus comme ceux du Beit Din.
def _zaken_kehuna(k, ou, cap):
    nom = f"zikenei_kehuna_{k + 1}"
    gabarit = Gabarit(1.70 + 0.06 * _alea(nom, 1), age=0.86 + 0.08 * _alea(nom, 0), poids=0.45, peau="old_caucasian_male")
    return Role(nom, "zikenei_kehuna", lambda: fidele(nom, "costume", gabarit, gris=True, tete="talith"), pleurer,
                ou, cap, famille="cohanim")


# « פֵּרְסוּ סָדִין שֶׁל בּוּץ בֵּינוֹ לְבֵין הָעָם » (Yoma 3:4, 3:6) : deux cohanim le tendent par ses coins hauts, face à face.
# Qui le tient, et à hauteur d'épaule — la tête du Cohen Gadol passe au-dessus — : CHOIX.
COIN_DU_DRAP = Vector((0.0, -0.32, 1.50))
RAYON_DU_LISERE = 0.012


# Du coin de celui qui le porte, droit devant lui sur `largeur`, dans son repère.
def sadin(mm, largeur, bas=0.12, colonnes=20, rangs=10):
    anneaux = []
    for i in range(rangs):
        v = i / (rangs - 1)
        rang = []
        for j in range(colonnes):
            u = j / (colonnes - 1)
            fleche = 0.08 * math.sin(math.pi * u) * (1.0 - 0.6 * v)
            pli = 0.03 * math.sin(TOUR * 3.0 * u) * v
            rang.append(Vector((pli, COIN_DU_DRAP.y - largeur * u, COIN_DU_DRAP.z - (COIN_DU_DRAP.z - bas) * v - fleche)))
        anneaux.append(rang)
    mm.nappe(anneaux, LIN, "objet", ferme=False)


def tenir_le_drap(h, a, horloge, t):
    lisere = {"l": COIN_DU_DRAP - G.HAUT * 0.05, "r": COIN_DU_DRAP - G.HAUT * 0.28}
    return saisir(a, G.debout(a, horloge, t, 0.4, regard=0.02), RAYON_DU_LISERE, lisere, {c: G.HAUT for c in lisere})


# Deux tenants face à face, de `a` à `b` en amot : le premier porte le drap.
def _tenants(k, a, b, z):
    largeur = (Vector(b) - Vector(a)).length * AMA + 2.0 * COIN_DU_DRAP.y
    cap = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    roles = []
    for j, (ou, regard) in enumerate(((a, cap), (b, cap + 180.0))):
        nom = f"sadin_shel_butz_{k + j}"
        gabarit = Gabarit(1.72 + 0.08 * _alea(nom, 1), age=0.35 + 0.3 * _alea(nom, 0))

        def batir(nom=nom, gabarit=gabarit, porte=j == 0):
            h = cohen(nom, gabarit)
            if porte:
                drap = Maillage()
                sadin(drap, largeur)
                _objet(h, drap, f"{nom}_sadin", lin())
            return h
        roles.append(Role(nom, "sadin_shel_butz", batir, tenir_le_drap, (*ou, z), regard, famille="cohanim"))
    return roles


# Derrière le drap, vêtu, il attend de sanctifier mains et pieds (Yoma 3:4, 3:6, 7:3) : seule la tête dépasse, coiffée
# de l'habit du moment.
# « פָּרוֹ הָיָה עוֹמֵד בֵּין הָאוּלָם וְלַמִּזְבֵּחַ, רֹאשׁוֹ לַדָּרוֹם … וְכֹהֵן עוֹמֵד בַּמִּזְרָח וּפָנָיו לַמַּעֲרָב, וְסוֹמֵךְ שְׁתֵּי
# יָדָיו עָלָיו » (Yoma 3:8) : face à l'ouest, le sud est à sa gauche ; la tête tournée vers l'ouest n'est pas faite.
def _viduy_rishon(nom, ou):
    return _charge(_en_lin(nom, ou, 180.0), lambda h: amener_le_par(h, h.paume - G.GAUCHE * 0.07 + G.DEVANT * 0.05, 0.0))


# « מַעֲמִידִין שְׁנֵי הַשְּׂעִירִים פְּנֵיהֶן לַמַּעֲרָב … וּשְׁנֵי הַשְּׂעִירִים לְפָנָיו אֶחָד לִימִינוֹ וְאֶחָד לִשְׂמֹאלוֹ » (Rambam Avodat
# Yom HaKippourim 3:2) ; la kalpi de bois où entrent ses deux mains, deux sorts d'or pareils (3:1). Le socle : CHOIX.
KALPI = (0.26, 0.17, 0.15)
SOCLE_DE_LA_KALPI = 0.80
DEVANT_LA_KALPI = -0.42


def kalpi(mm, sol):
    x, y, z = KALPI
    centre = Vector((0.0, DEVANT_LA_KALPI, sol))
    mm.nappe(tube_simple([centre, centre + HAUT_Z * SOCLE_DE_LA_KALPI], 0.05, 10), CHENE, "objet")
    plateau = centre + HAUT_Z * SOCLE_DE_LA_KALPI
    pave(mm, plateau, G.GAUCHE.copy(), G.LATERAL.copy(), (x + 0.06, y + 0.06), 0.02, CHENE, "objet")
    milieu = plateau + HAUT_Z * (0.02 + z / 2)
    for s in (-1.0, 1.0):
        pave(mm, milieu + G.LATERAL * (s * y / 2), G.GAUCHE * s, HAUT_Z.copy(), (x, z), 0.012, CHENE, "objet")
        pave(mm, milieu + G.GAUCHE * (s * x / 2), -G.LATERAL * s, HAUT_Z.copy(), (y, z), 0.012, CHENE, "objet")


def goral(mm, repere):
    pave(mm, repere @ Vector(), repere.to_3x3() @ G.GAUCHE, repere.to_3x3() @ G.LATERAL, (0.05, 0.035), 0.004, OR, "objet")


# « טָרַף בַּקַּלְפִּי וְהֶעֱלָה שְׁנֵי הַגּוֹרָלוֹת בִּשְׁתֵּי יָדָיו … וּפוֹתֵחַ יָדָיו … הַגְבֵּהַּ יְמִינְךָ » (Rambam Avodat Yom HaKippourim 3:3) :
# les mains ouvertes, un sort sur chaque paume, la droite plus haut — le sort du Nom y est monté, CHOIX.
def _poser_les_goralot(h):
    for cote, paume in (("r", h.paume), ("l", h.paume_gauche)):
        tenir(h, f"goral_{cote}", goral, "buste", repere_vers(paume, G.HAUT, G.DEVANT))


# Les boucs devant lui, croupe vers lui, face à l'ouest comme lui.
def _goral(nom, ou):
    def charger(h):
        _poser_les_goralot(h)
        for s, cote in ((-1.0, "yamin"), (1.0, "smol")):
            poser_seir(h, f"{nom}_seir_{cote}", Matrix.Translation((s * 0.50, -0.60, h.sol))
                       @ Matrix.Rotation(-math.pi / 2.0, 4, "Z"))
        mm = Maillage()
        kalpi(mm, h.sol)
        porter(h, mm, f"{nom}_kalpi")
    return _charge(_en_lin(nom, ou, 180.0, duree=12.0), charger)


# « הַסְּגָן מִימִינוֹ וְרֹאשׁ בֵּית אָב מִשְּׂמֹאלוֹ » (Yoma 4:1) : ils regardent ses mains.
def _aupres_du_goral(k, ou):
    nom = f"goral_{k + 1}"
    gabarit = Gabarit(1.74 + 0.05 * _alea(nom, 1), age=0.55 + 0.3 * _alea(nom, 0))
    vers_lui = 0.35 if k == 0 else -0.35
    return Role(nom, "goral", lambda: cohen(nom, gabarit, gris=gabarit.age > 0.7),
                lambda h, a, horloge, t: G.composer(ecouter(h, a, horloge, t), G.tete(flexion=0.14, lacet=vers_lui)),
                ou, 180.0, famille="cohanim")


# « עָלָה לְרֹאשׁ הַמִּזְבֵּחַ, וּפִנָּה גֶחָלִים אֵילָךְ וְאֵילָךְ, וְחוֹתֶה מִן הַמְאֻכָּלוֹת הַפְּנִימִיּוֹת » (Yoma 4:3) ; la ma'hta
# d'or au long manche (4:4), dans la droite (5:1).
# Il puise à la ma'arakha de Kippour (Bartenura Yoma 4:6), « מִצַּד מַעֲרָב » (Rashi Yoma 45b) : debout à l'est d'elle, face à l'ouest.
# Ses cotes sont celles de MAARAKHOT_DE_GZIRIN du blockout, qui bâtit à l'import et ne s'importe pas ici.
MAARAKHA_DE_KIPPOUR_OU = (-46.3, -3.5, Z_MAARAKHA)


# Du poing au bassin : tenue presque au bout, elle garde son manche entier devant lui.
AVANCE_DE_LA_MACHTA = 0.29


def _machta(nom, ou):
    def charger(h):
        poing, axe = h.manche
        pelle, braises = Maillage(), Maillage()
        machta(pelle, braises, repere_vers(poing + axe.normalized() * AVANCE_DE_LA_MACHTA, axe, G.HAUT), MACHTA_DE_KIPPOUR)
        lier(h, pelle, f"{nom}_machta", metal(), "buste")
        lier(h, braises, f"{nom}_gehalim", bois(), "buste")
    return _charge(_en_lin(nom, ou, 180.0, duree=8.0), charger)


# Le mizrak dans la gauche ; le doigt de la droite y a trempé et fouette, « כְּמַצְלִיף » (Yoma 5:3), une fois vers le haut
# et sept vers le bas, sur la parokhet face à l'Arche (5:4).
def _hazaot(nom):
    return _charge(_en_lin(nom, (-136.2, 0.0, Z_BAT), 180.0, duree=16.0), _tenir_le_mizrak)


# « מַתְחִיל … מִקֶּרֶן מִזְרָחִית צְפוֹנִית » (Yoma 5:5) ; il fait le tour de l'autel et donne sur les cornes « מִבַּחוּץ …
# מִלְּמַטָּן לְמַעְלָן » (Rambam Avodat Yom HaKippourim 4:2) : à l'angle nord-est, le doigt monte le long de la corne.
MIZBEACH_HAZAHAV_OU = (-117.71, 0.61, Z_BAT)
MIZBEACH_HAZAHAV_CAP = 250.0


def _matan_keranot(nom):
    return _charge(_en_lin(nom, MIZBEACH_HAZAHAV_OU, MIZBEACH_HAZAHAV_CAP, duree=12.0), _tenir_le_mizrak)


# « וְהַכֹּהֵן גָּדוֹל עוֹמֵד וּמְקַבֵּל וְקוֹרֵא » (Yoma 7:1) : debout, le rouleau ouvert ; en lin — il le peut —, CHOIX contre
# la tunique blanche à lui. Le 'hazan, le chef de la synagogue et le segan qui le lui ont passé se tiennent près.
# Chaque poing se ferme sur un des deux bois, sous le rouleau ; le haut s'éloigne du visage.
PENCHANT_DU_SEFER, ENTRE_LES_POINGS = Vector((0.0, -0.55, 1.0)).normalized(), 0.20


def _tenir_le_sefer_ouvert(h):
    centre = h.paume - PENCHANT_DU_SEFER * PRISE_DU_SEFER
    tenir(h, "sefer", lambda mm, repere: sefer(mm, repere, ecart=ENTRE_LES_POINGS), "buste", repere_vers(centre, PENCHANT_DU_SEFER, G.GAUCHE))


def _keriat_hatorah(nom, ou):
    return _charge(_en_lin(nom, ou, 180.0), _tenir_le_sefer_ouvert)


# En habits d'or, il fait lui-même le tamid : « קְרָצוֹ … וְקִבֵּל אֶת הַדָּם וּזְרָקוֹ » (Yoma 3:4), au coin nord-est (Tamid 4:1) ;
# le soir, la ketoret et les nerot (Yoma 7:4), sur la pierre de la Menora (Tamid 3:9). Places et caps du tamid.
def _zerika_du_cohen_gadol(nom):
    return _charge(_en_or(nom, (-20.5, 4.6, Z_AZ), 142.0), _tenir_le_mizrak)


# Sur le palier de la pierre de la Menora, la mèche de la première lampe au nord du milieu (kelim.py) sous ses doigts.
AUX_NEROT = (-124.1, -7.63, Z_BAT + 0.9)


def _aupres_du_sefer(k, ou, cap):
    nom = f"keriat_hatorah_{k + 1}"
    gabarit = Gabarit(1.70 + 0.08 * _alea(nom, 1), age=0.50 + 0.4 * _alea(nom, 0))
    if k == 0:
        return Role(nom, "keriat_hatorah", lambda: cohen(nom, gabarit, gris=gabarit.age > 0.7), ecouter, ou, cap,
                    famille="cohanim")
    return Role(nom, "keriat_hatorah", lambda: fidele(nom, "costume", gabarit, gris=gabarit.age > 0.7, tete="talith"),
                ecouter, ou, cap)


# Le seder ha'avoda, une figure du Cohen Gadol par étape, à la place que la Mishna lui donne : la visite n'en montre
# qu'une à la fois. Nulle au Kodesh HaKodashim (fiche §8e). Les places des aides, et les caps : CHOIX.
# Sur les toits, le drap tendu du côté de l'Azara : sur le Sha'ar HaMayim au nord de lui, sur le Beit HaParva à l'est,
# lui tourné vers le mikve.
TOIT_DE_LA_PARVA = 22.0
SUR_SHAAR_HAMAYIM = 26.0
PRES_DU_MIKVE = (-78.0, -62.5, TOIT_DE_LA_PARVA)


def roles_kippour():
    return [
        _en_or("bigdei_zahav_1", (-31.0, -76.3, Z_EZN), 90.0),
        _zaken(0, (-34.3, -73.9, Z_EZN), True), _zaken(1, (-31.9, -73.9, Z_EZN), False),
        # Au Beit Avtinas, lui à la fenêtre sur l'Azara, eux entre le mortier et la porte est.
        _en_or("bigdei_zahav_4", (-11.2, -74.8, SUR_SHAAR_HAMAYIM), 100.0),
        _zaken_kehuna(0, (-9.3, -77.2, SUR_SHAAR_HAMAYIM), 160.0), _zaken_kehuna(1, (-9.0, -79.2, SUR_SHAAR_HAMAYIM), 120.0),
        _en_or("bigdei_zahav_2", (-19.0, -82.95, SUR_SHAAR_HAMAYIM), 90.0),
        *_tenants(1, (-20.6, -81.6), (-17.4, -81.6), SUR_SHAAR_HAMAYIM),
        _zerika_du_cohen_gadol("bigdei_zahav_5"),
        _en_lin("bigdei_lavan_1", PRES_DU_MIKVE, 180.0),
        *_tenants(3, (-76.3, -64.6), (-76.3, -60.4), TOIT_DE_LA_PARVA),
        _viduy_rishon("bigdei_lavan_2", (-61.0, 15.2, Z_AZ)),
        _goral("bigdei_lavan_3", (-15.5, 38.0, Z_AZ)),
        _aupres_du_goral(0, (-14.0, 39.5, Z_AZ)), _aupres_du_goral(1, (-14.0, 36.5, Z_AZ)),
        _machta("bigdei_lavan_4", MAARAKHA_DE_KIPPOUR_OU),
        _hazaot("bigdei_lavan_5"),
        _matan_keranot("bigdei_lavan_6"),
        _sair_hamishtaleach(),
        _lashon_zehorit(1, SHANI), _lashon_zehorit(2, NEIGE),
        _keriat_hatorah("bigdei_lavan_7", (37.0, 0.0, Z_EZN)),
        _aupres_du_sefer(0, (37.4, 1.9, Z_EZN), 200.0), _aupres_du_sefer(1, (38.6, -1.9, Z_EZN), 160.0),
        _aupres_du_sefer(2, (40.0, -3.3, Z_EZN), 160.0),
        _en_or("bigdei_zahav_6", AUX_NEROT, 180.0, duree=10.0),
        _en_or("bigdei_zahav_3", PRES_DU_MIKVE, 180.0),
    ] + [_cohen_prosterne(k) for k in range(len(PROSTERNES_COHANIM))] + [
        _israel_prosterne(k) for k in range(len(PROSTERNES_ISRAEL))]
