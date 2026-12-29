"""Ses frères accourent et déblaient l'autel (Tamid 2:1-2 ; Rambam Temidin 2:13)."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from ..gestes_de_service import (COUPS_DE_PELLE, REPRISE, aller_retour, coup_de_pelle, poing_en_marche, porter_un_manche, prendre_un_manche,
                                  racler, repere_du_manche, sanctifier, se_baisser_vers, tenir_le_manche_vers)
from ..kelim import FER_DE_LA_MAGREFA, RAYON_DU_LONG_MANCHE, cendre, evar_consume, magrefa, tzinora
from ..mise_en_scene import repere_vers
from ..partition import ECART_AU_LACHER
from .lieux import DESCENDRE, KIYOR, MONTER, PASSAGE, TABLE_D_ARGENT, TAPUACH, sur_le_mizbeach

SUD, NORD, OUEST = Vector((0.0, -1.0, 0.0)), Vector((0.0, 1.0, 0.0)), Vector((-1.0, 0.0, 0.0))
AUTOUR_DU_KIYOR = ((-59.0, -17.6, 90.0), (-56.4, -16.6, 135.0), (-55.5, -14.0, 180.0), (-56.4, -11.4, 225.0))


def _sur_la_table(x, etage):
    prise = Vector((x, TABLE_D_ARGENT[1] + 0.55, TABLE_D_ARGENT[2] + 0.06 + 0.04 * etage)) * AMA
    return repere_vers(prise, SUD, G.HAUT)


# Le bec du Yam ferme l'ouest de la table : on la sert de l'est ou du nord, l'un après l'autre, et l'on passe à l'est.
A_L_EST, AU_NORD = ((-52.6, -38.4), 180.0), ((-54.0, -37.3), 270.0)
OUTILS = (("tzinora_1", tzinora, -53.62, 0, A_L_EST), ("tzinora_2", tzinora, -54.38, 0, AU_NORD),
          ("magrefa_1", magrefa, -54.0, 1, AU_NORD), ("magrefa_2", magrefa, -54.0, 0, AU_NORD))
# Les membres et les graisses que la nuit n'a pas consumés, au bord sud de la grande ma'arakha, puis sur les côtés de l'autel.
TOMBE = Matrix.Rotation(math.radians(40.0), 4, "Z")
EVARIM = (((-34.4, -12.3), (-34.4, -14.5), (-28.8, -20.2)), ((-30.2, -12.3), (-30.2, -14.7), (-26.4, -18.2)))
CENDRES = (((TAPUACH[0], -12.2), (TAPUACH[0], -13.7), 90.0), ((-41.2, TAPUACH[1]), (-42.7, TAPUACH[1]), 0.0))


def dishun_hamizbeach(avoda):
    avoda.remplace.append("magrefot_tsinorot")
    avoda.recul = 5.0
    freres = [avoda.joueur(f"ach_{k + 1}", (-46.0 - 3.6 * k, 39.0 + 0.9 * (k % 2), 0.0), 180.0) for k in range(4)]
    avoda.etape(0.0, "Tamid 2:1", fr="Ses frères l'ont vu redescendre : ils courent au Kiyor, se hâtent, mains et pieds.",
                en="His brothers have seen him come down: they run to the Kiyor and hasten, hands and feet.",
                he="רָאוּהוּ אֶחָיו שֶׁיָּרַד, וְהֵם רָצוּ וּבָאוּ. מִהֲרוּ וְקִדְּשׁוּ יְדֵיהֶן וְרַגְלֵיהֶן מִן הַכִּיּוֹר.")
    outils, libre = [], 0.0
    for k, (ach, (x, y, cap), (nom, forme, x_table, etage, (devant, regard))) in enumerate(zip(freres[::-1], AUTOUR_DU_KIYOR, OUTILS)):
        pose = _sur_la_table(x_table, etage)
        outils.append(avoda.chose(nom, forme, pose))
        ach.attend(duree=1.1 * k).court([(-55.8, 38.4 - 1.6 * k), (-55.3, 30.0), (-54.9, 4.0), (-55.0, y + 5.0), (x, y)]).regarde(KIYOR).fait(6.0, sanctifier).attend(duree=0.2 + 0.9 * k)
        ach.va([(-54.4, -22.0), (-54.8 - 1.5 * k, -32.0)]).attend(jusqu_a=max(libre, ach.t))
        ach.va([(-53.0, -35.8), devant] if devant == A_L_EST[0] else [devant]).se_tourne(regard)
        if k == 0:
            avoda.etape(ach.t, "Tamid 2:1", fr="Ils prennent les pelles et les fourches, et montent à la tête de l'autel.",
                        en="They take the shovels and the forks, and go up to the top of the altar.",
                        he="נָטְלוּ אֶת הַמַּגְרֵפוֹת וְאֶת הַצִּנּוֹרוֹת, וְעָלוּ לְרֹאשׁ הַמִּזְבֵּחַ.")
        ach.fait(2.4, prendre_un_manche(RAYON_DU_LONG_MANCHE, pose.translation, SUD))
        outils[-1].tenu(ach, repere_du_manche(RAYON_DU_LONG_MANCHE), des=ach.t - 1.2)
        ach.tient(porter_un_manche(RAYON_DU_LONG_MANCHE, LES_DENTS_HAUTES))
        libre = ach.t - 0.6
        ach.va([*([] if devant == A_L_EST[0] else [(-53.0, -36.2)]), (-52.3, -39.0), (-52.0, -44.0), (-52.0, -52.0), (-50.0, PASSAGE), (-42.0, PASSAGE), *MONTER])

    avoda.etape(freres[3].t, "Tamid 2:1", fr="Les membres que la nuit n'a pas consumés, ils les écartent sur les côtés de l'autel.",
                en="Limbs the night has not consumed they set aside, on the sides of the altar.",
                he="הָאֵבָרִין וְהַפְּדָרִין שֶׁלֹּא נִתְאַכְּלוּ מִבָּעֶרֶב, סוֹנְקִין אוֹתָם לְצִדְדֵי הַמִּזְבֵּחַ.")
    for ach, (feu, devant, cote) in zip(freres[::-1], EVARIM):
        evar = avoda.chose(f"evar_{ach.nom}", evar_consume, Matrix.Translation(sur_le_mizbeach(*feu, 0.55)) @ Matrix.Rotation(0.6, 4, "Z")).deja_tombee(avoda.sol)
        ou = evar.matrice_a(0.0).translation
        ach.va([devant]).se_tourne(90.0)
        pique = ach.t + 2.0
        ach.fait(4.0, piquer(ou))
        evar.tenu(ach, au_bout_de_la_fourche(), des=pique, ecart=ECART_AU_LACHER)
        ach.va([(cote[0], cote[1] - 1.7)]).se_tourne(90.0)
        depose = sur_le_mizbeach(*cote, 0.12)
        lache = ach.t + 2.0
        ach.fait(4.0, piquer(depose))
        evar.tombe_en(Matrix.Translation(depose) @ TOMBE, lache, avoda.sol)

    avoda.etape(freres[1].t, "Tamid 2:2", fr="Les autres font monter la cendre sur le tapoua'h, au milieu de l'autel.",
                en="The others heap the ash onto the tapuach, in the middle of the altar.",
                he="הֵחֵלּוּ מַעֲלִין בָּאֵפֶר עַל גַּבֵּי הַתַּפּוּחַ, וְתַפּוּחַ הָיָה בְאֶמְצַע הַמִּזְבֵּחַ.")
    for ach, (ou, devant, cap) in zip(freres[1::-1], CENDRES):
        ach.va([(-40.0, -19.0), devant] if cap == 90.0 else [(-41.0, -20.0), (-44.6, -14.0), devant]).se_tourne(cap)
        depart = sur_le_mizbeach(*ou, 0.05)
        vers = depart.lerp(sur_le_mizbeach(*TAPUACH, 0.8), 0.48)
        tas = avoda.chose(f"cendre_{ach.nom}", cendre, Matrix.Translation(depart))
        tas.prises.append(tas.prises[0]._replace(debut=ach.t, matrice=sous_le_fer(ach.t, 12.0, depart, vers)))
        ach.fait(12.0, racler(RAYON_DU_LONG_MANCHE, FER_DE_LA_MAGREFA, depart, vers))

    fin, libre = max(ach.t for ach in freres), 0.0
    for k, (ach, outil, (_, _, x_table, etage, (devant, regard))) in enumerate(sorted(zip(freres[::-1], outils, OUTILS), key=lambda trio: trio[0].t)):
        ach.attend(duree=2.5 * k).va([*DESCENDRE, (-50.0, PASSAGE), (-52.0, -52.0), (-52.0, -43.5 - 2.2 * min(k, 1))]).attend(jusqu_a=max(libre, ach.t))
        ach.va([(-52.4, -39.5), devant] if devant == A_L_EST[0] else [(-52.3, -39.0), (-52.8, -36.4), devant]).se_tourne(regard)
        pose = _sur_la_table(x_table, etage)
        ach.fait(2.4, prendre_un_manche(RAYON_DU_LONG_MANCHE, pose.translation, SUD)).tient(None)
        outil.pose_en(pose, des=ach.t - 1.2)
        libre = ach.t
        ach.va([(-53.5, -34.5), (-56.0 - 2.4 * k, -30.0)])
    avoda.etape(fin, "Zeva'him 6:3", fr="Ils redescendent par la gauche.", en="They go down by the left side.", he="יוֹרְדִין דֶּרֶךְ שְׂמֹאל.")


def sous_le_fer(debut, duree, de, vers):
    """Ce que `racler` pousse : elle n'avance que devant le fer, et reste au flanc du tapoua'h."""
    de, vers = Vector(de), Vector(vers)
    reprise = REPRISE * COUPS_DE_PELLE / (vers - de).length

    def matrice(t):
        fait, pousse, _ = coup_de_pelle((t - debut) / duree)
        return Matrix.Translation(de.lerp(vers, (fait + max(pousse - reprise * (1.0 - pousse), 0.0)) / COUPS_DE_PELLE))
    return matrice


LES_DENTS = Vector((0.0, 0.0, FER_DE_LA_MAGREFA))
# Les dents un peu relevées : ce qu'elles portent n'en glisse pas, et le manche ne passe jamais dans l'axe de l'avant-bras, où le poignet se retournerait.
LES_DENTS_HAUTES = Vector((0.0, -0.90, 0.44))
D_OU_VIENT_LE_MANCHE, TOUCHE = (0.72, 0.86, 1.00, 1.14, 1.28), 0.02


def piquer(ou):
    """La fourche va chercher en `ou`, le soulève, ou l'y dépose."""
    manche, appris = repere_du_manche(RAYON_DU_LONG_MANCHE), []

    def pencher(j, t, prise, axe, part):
        corps = se_baisser_vers(j, t, {"r": prise}, part)
        return tenir_le_manche_vers(j, corps, RAYON_DU_LONG_MANCHE, poing_en_marche(j).lerp(prise, part), LES_DENTS_HAUTES.lerp(axe, part).normalized())

    def viser_depuis(j, t, hauteur):
        """Le poignet ne donne pas au manche tout l'angle voulu : le poing se place d'après celui qu'il donne. Et ce qu'il s'en faut pour que les dents touchent."""
        bout = j.dans_son_repere(ou, t)
        axe = (bout - Vector((-0.20, -0.28, j.h.sol + hauteur))).normalized()
        for _ in range(4):
            prise = bout - axe * FER_DE_LA_MAGREFA
            tenu = manche(j, t, j.a.sq.resoudre(pencher(j, t, prise, axe, 1.0))[0])
            manque, axe = (tenu @ LES_DENTS - bout).length, (axe + tenu.col[2].to_3d().normalized()).normalized()
        return manque, bout - axe * FER_DE_LA_MAGREFA, axe

    def viser_juste(j, t):
        """D'assez haut pour que le manche ne se couche pas le long de l'avant-bras : la première hauteur d'où les dents touchent."""
        essais = []
        for hauteur in D_OU_VIENT_LE_MANCHE:
            essais.append(viser_depuis(j, t, hauteur))
            if essais[-1][0] < TOUCHE:
                break
        return min(essais, key=lambda essai: essai[0])[1:]

    def geste(j, u, t):
        if not appris:
            appris.append(viser_juste(j, t))
        return pencher(j, t, *appris[0], aller_retour(u, 0.42, 0.58))
    return geste


def au_bout_de_la_fourche():
    """Le membre reste sur les dents de la fourche, quoi qu'elle fasse."""
    manche = repere_du_manche(RAYON_DU_LONG_MANCHE)
    return lambda j, t, poses: Matrix.Translation(manche(j, t, poses) @ LES_DENTS) @ Matrix.Rotation(math.radians(40.0), 4, "Z")
