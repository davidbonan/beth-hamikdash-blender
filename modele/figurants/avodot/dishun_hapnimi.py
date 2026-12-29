"""Au Heikhal, avant la zerika : le guichet du nord, le grand portail ouvert de l'intérieur, l'autel d'or déblayé dans le teni, cinq lampes préparées, le teni et le kouz laissés là (Tamid 3:6-9)."""
import math

from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA, Z_BAT

from ..gestes_de_service import balayer, dans_la_main, porter_de, poser_a_deux_mains, remplir_a_deux_mains, suivre_de
from ..kelim import DEMI_TENI, efer_dans_le_teni, mafteach, teni
from .hatavat_hanerot import KOUZ_DU_DECOR, LES_CINQ, MONTER_A_LA_MENORA, NER_MAARAVI, SA_VOISINE, Hatava
from .portes_du_heikhal import MILIEU_DU_GUICHET, grand_portail, guichet_du_nord, laisser_dans_la_serrure, serrure_du_guichet

# kelim.py du bayit : l'autel d'or et le teni.
# Deux amot jusqu'au bout des cornes ; son toit est un tefa'h et demi plus bas.
AUTEL_D_OR, HAUT_DE_L_AUTEL_D_OR = (-119.0, 0.0), Z_BAT + 1.75
DEVANT_L_AUTEL_D_OR = (-116.95, 0.0)
TENI = (-117.95, -0.15, Z_BAT)
PAR_L_OULAM = [(-73.0, 1.6), (-84.0, 6.0), (-88.0, 8.4)]
# « אֶחָד יוֹרֵד לְאַמַּת הַשֶּׁחִי, וְאֶחָד פּוֹתֵחַ כֵּיוָן » (Tamid 3:6) : l'une plonge le bras jusqu'à l'aisselle, l'autre ouvre d'emblée.
AMAT_HASHECHI, KEIVAN, TOUR_DE_CLEF = 0.75, 2.35, 3.4
TENI_DU_DECOR = ("mizbeach_hazahav", (-118.3, -0.45, Z_BAT - 0.05), (-117.6, 0.15, Z_BAT + 0.4))


def dishun_hapnimi(avoda):
    avoda.efface(*TENI_DU_DECOR)
    avoda.efface(*KOUZ_DU_DECOR)
    zokhe, menakeh = avoda.joueur("medashen_hamizbeach", (-59.0, 1.6, 0.0), 180.0), avoda.joueur("medashen_hamenora", (-56.2, 1.6, 0.0), 180.0)
    avoda.nerot += [(0.0, rang, rang in (NER_MAARAVI, SA_VOISINE)) for rang in range(7)]
    avoda.etape(0.0, "Tamid 3:6", acteur=zokhe, fr="Les deux qui ont gagné l'autel d'or et la Menora passent devant, quatre objets en main : le teni, le kouz et deux clefs.",
                en="The two who won the golden altar and the Menora go first, four things in their hands: the teni, the kuz and two keys.",
                he="הָיוּ מַקְדִּימִין, וְאַרְבָּעָה כֵלִים בְּיָדָם: הַטֶּנִי, וְהַכּוּז, וּשְׁנֵי מַפְתְּחוֹת.")
    panier = avoda.chose_tenue("teni", teni, zokhe, par_le_bord)
    hatava = Hatava(avoda, menakeh, en_main="l")
    _entrer_par_le_guichet(avoda, zokhe.tient(porter_de("l")), menakeh)
    _ouvrir_le_grand_portail(avoda, zokhe, menakeh)
    _deblayer_l_autel_d_or(avoda, zokhe, panier)

    menakeh.va([(-101.0, -2.6), *MONTER_A_LA_MENORA])
    avoda.etape(max(menakeh.t, zokhe.t - 12.0), "Rambam Temidin 3:12", acteur=menakeh, fr="Cinq lampes d'abord. De chacune il ôte la mèche consumée et l'huile qui reste, dans le kouz, et l'essuie.",
                en="Five lamps first. From each he removes the spent wick and the leftover oil, into the kuz, and wipes it.",
                he="כָּל נֵר שֶׁכָּבָה מֵסִיר הַפְּתִילָה וְכָל הַשֶּׁמֶן שֶׁבַּנֵּר וּמְקַנְּחוֹ וְנוֹתֵן בּוֹ פְּתִילָה אַחֶרֶת וְשֶׁמֶן אַחֵר בְּמִדָּה.")
    hatava.preparer(LES_CINQ)
    avoda.etape(hatava.allumage, "Rambam Temidin 3:13", acteur=menakeh, fr="Il les rallume l'une à l'autre. Les deux dernières attendent qu'une autre avoda soit faite entre-temps.",
                en="He lights them one from another. The last two wait until another service has been done in between.",
                he="כָּל נֵר שֶׁכָּבָה מֵהֶן מַדְלִיקוֹ מִנֵּר חֲבֵרוֹ.")
    hatava.reprendre("r")
    avoda.etape(menakeh.t, "Tamid 3:9", acteur=menakeh, fr="Il laisse le kouz sur la deuxième marche, et sort.", en="He leaves the kuz on the second step, and goes out.",
                he="וְהִנִּיחַ אֶת הַכּוּז עַל מַעֲלָה שְׁנִיָּה, וְיָצָא.")
    menakeh.va([(-121.6, -6.6), (-115.0, -4.0), (-100.0, -0.9), (-86.0, -0.9)]).se_retire()


def par_le_bord(j, t, poses):
    """Le teni, d'une main : elle le tient par sa lèvre, il est contre le flanc."""
    return dans_la_main("l")(j, t, poses) @ Matrix.Translation((-0.125, 0.0, -0.10))


def _entrer_par_le_guichet(avoda, zokhe, menakeh):
    guichet = guichet_du_nord(avoda)
    clefs = [avoda.chose_tenue(f"mafteach_{k + 1}", mafteach, cohen, dans_la_main("r")) for k, cohen in enumerate((zokhe, menakeh))]
    for cohen in (zokhe, menakeh):
        cohen.tient(porter_de("lr"))
    zokhe.va([*PAR_L_OULAM, (-90.9, MILIEU_DU_GUICHET + 0.3)]).se_tourne(180.0)
    menakeh.attend(duree=0.4).va([*PAR_L_OULAM[:2], (-86.6, 9.4)]).se_tourne(200.0)
    avoda.etape(zokhe.t - 0.6, "Tamid 3:7", acteur=zokhe, fr="Le grand portail s'ouvre de l'intérieur : ils vont au guichet du nord. Pour une clef le bras plonge jusqu'à l'aisselle, l'autre ouvre d'emblée.",
                en="The great gate is opened from within: they go to the northern wicket. For one key the arm reaches down to the armpit; the other opens straight away.",
                he="בָּא לוֹ לַפִּשְׁפָּשׁ הַצְּפוֹנִי. נָטַל אֶת הַמַּפְתֵּחַ וּפָתַח אֶת הַפִּשְׁפָּשׁ.")
    for cohen, clef, hauteur in zip((zokhe, menakeh), clefs, (AMAT_HASHECHI, KEIVAN)):
        serrure = serrure_du_guichet(guichet, cohen.t, hauteur)
        laisser = cohen.t + 0.6 * TOUR_DE_CLEF
        cohen.tient(porter_de("l")).fait_en_tenant(TOUR_DE_CLEF, suivre_de({"r": lambda t, serrure=serrure: serrure}))
        laisser_dans_la_serrure(clef, guichet, laisser)
        if cohen is zokhe:
            zokhe.va([(-89.4, 9.8)]).se_tourne(200.0)
            menakeh.attend(jusqu_a=zokhe.t - 1.2).va([(-90.9, MILIEU_DU_GUICHET + 0.3)]).se_tourne(180.0)
    guichet.mene_par(menakeh, 4.0, 0.0, -1.0)
    menakeh.va([(-97.0, MILIEU_DU_GUICHET), (-99.8, MILIEU_DU_GUICHET - 0.2), (-101.2, 4.6), (-101.2, 0.0), (-99.45, -1.2)]).se_tourne(0.0)
    zokhe.attend(jusqu_a=menakeh.t - 6.0).va([(-90.9, MILIEU_DU_GUICHET), (-97.0, MILIEU_DU_GUICHET), (-99.8, MILIEU_DU_GUICHET - 0.2), (-100.6, 4.2), (-99.45, 1.2)]).se_tourne(0.0)


def _ouvrir_le_grand_portail(avoda, zokhe, menakeh):
    """Chacun son côté ; Tamid ne parle que d'un seul : CHOIX."""
    dedans, dehors = grand_portail(avoda)
    ensemble = max(zokhe.t, menakeh.t)
    avoda.etape(ensemble - 1.0, "Tamid 3:7", acteur=menakeh, fr="Du dedans, ils ôtent la cheville et les serrures, et ouvrent le grand portail. Tant qu'on n'en a pas entendu le bruit, on n'égorge pas le tamid ; on l'entendait de Jéricho (3:8).",
                en="From within they remove the bolt and the locks, and open the great gate. Until its sound is heard the tamid is not slaughtered; it was heard as far as Jericho (3:8).",
                he="הִגִּיעַ לַשַּׁעַר הַגָּדוֹל, הֶעֱבִיר אֶת הַנֶּגֶר וְאֶת הַפּוֹתְחוֹת, וּפְתָחוֹ. לֹא הָיָה שׁוֹחֵט הַשּׁוֹחֵט, עַד שֶׁשּׁוֹמֵעַ קוֹל שַׁעַר הַגָּדוֹל שֶׁנִּפְתַּח.")
    for cohen, cote in ((zokhe, 1.0), (menakeh, -1.0)):
        cohen.attend(jusqu_a=ensemble)
        for hauteur, duree in ((0.8, 3.4), (2.45, 2.4)):
            verrou = Vector((-98.35, 0.75 * cote, Z_BAT + hauteur)) * AMA
            cohen.fait_en_tenant(duree, suivre_de({"r": lambda t, verrou=verrou: verrou + Vector((0.0, 0.0, 0.10 * math.sin(2.2 * (t - ensemble))))}))
        dedans[cote].mene_par(cohen, 8.0, 0.0, -cote)
        cohen.va([(-99.8, 3.6 * cote), (-95.6, 1.5 * cote), (-93.35, 0.85 * cote)]).se_tourne(0.0)
    ensemble = max(zokhe.t, menakeh.t)
    for cohen, cote in ((zokhe, 1.0), (menakeh, -1.0)):
        cohen.attend(jusqu_a=ensemble)
        dehors[cote].mene_par(cohen, 5.6, 0.0, -cote)


def _deblayer_l_autel_d_or(avoda, zokhe, panier):
    cendre = avoda.chose("efer", efer_dans_le_teni, Matrix.Identity(4)).dans(panier)
    zokhe.va([(-101.0, 2.2), (-112.0, 0.6), DEVANT_L_AUTEL_D_OR]).se_tourne(180.0)
    pose = Vector(TENI) * AMA
    avoda.etape(zokhe.t, "Tamid 3:9", acteur=zokhe, fr="Il pose le teni devant lui, puise la cendre à pleines mains et l'y met.",
                en="He sets the teni before him, scoops the ash by handfuls and puts it in.",
                he="נִכְנַס וְנָטַל הַטֶּנִי, וְהִנִּיחוֹ לְפָנָיו, וְהָיָה חוֹפֵן וְנוֹתֵן לְתוֹכוֹ.")
    lache = zokhe.t + 1.5
    zokhe.fait(3.0, poser_a_deux_mains(pose + Vector((0.0, 0.0, 0.10)), DEMI_TENI)).tient(None)
    panier.pose_en(Matrix.Translation(pose) @ Matrix.Rotation(-math.pi / 2.0, 4, "Z"), des=lache)
    puise = zokhe.t
    dessus = Vector((*AUTEL_D_OR, HAUT_DE_L_AUTEL_D_OR + 0.05)) * AMA
    zokhe.fait(13.0, remplir_a_deux_mains(dessus, pose + Vector((0.0, 0.0, 0.14))))
    cendre.visible(False).visible(True, puise + 5.0)
    avoda.etape(zokhe.t, "Tamid 3:9", acteur=zokhe, fr="À la fin il y balaie le reste, laisse le teni là, et sort.", en="At last he sweeps in the rest, leaves the teni there, and goes out.",
                he="וּבָאַחֲרוֹנָה, כִּבֵּד אֶת הַשְּׁאָר לְתוֹכוֹ, וְהִנִּיחוֹ, וְיָצָא.")
    zokhe.fait(6.0, balayer(dessus + Vector((-0.16, 0.0, 0.02)), dessus + Vector((0.24, 0.0, 0.02))))
    zokhe.va([(-114.5, 1.2), (-100.0, 0.9), (-84.0, 0.9)]).se_retire()
