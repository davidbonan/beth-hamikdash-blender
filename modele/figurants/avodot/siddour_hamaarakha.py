"""La ma'arakha se dresse : la grande à l'est, la seconde pour la ketoret, les deux gzirim, puis les membres de la nuit remis au feu (Tamid 2:3-5 ; Rambam Temidin 2:7-8, 4:5)."""
import math

from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA

from ..gestes_de_service import dans_la_main, entre_les_mains, porter_de, porter_devant, porter_un_manche, poser_a_deux_mains, poser_de, prendre_de, repere_du_manche
from ..kelim import DEMI_GZIR, RAYON_DU_LONG_MANCHE, deux_gzirim, evar_consume, gzir_de_teena, oud_boer, tzinora
from ..partition import ECART_AU_LACHER
from .dishun_hamizbeach import EVARIM, LES_DENTS_HAUTES, TOMBE, au_bout_de_la_fourche, piquer
from .lieux import DESCENDRE, GEDOLA, KETORET, MONTER, redescendre, sur_le_mizbeach

# « וַחֲזִיתָהּ מִזְרָחָה » : on la dresse de l'est, « וְרָאשֵׁי גִזְרִין הַפְּנִימִיִּם הָיוּ נוֹגְעִין בַּתַּפּוּחַ » (Tamid 2:4).
DE_L_EST = GEDOLA[1] + 1.2
AU_PIED = (-47.5, -56.0, 0.0)


def siddour_hamaarakha(avoda):
    avoda.recul = 4.6
    charges = [("esh_1", gzir_de_teena, (GEDOLA[1] - 0.1, -7.6), None), ("esh_2", gzir_de_teena, (GEDOLA[1] - 0.1, -10.6), None),
               ("toreme", gzir_de_teena, None, (KETORET[0] + 1.5, KETORET[3] - 0.5)), ("gzirim", deux_gzirim, (GEDOLA[1] - 0.1, -9.1), None)]
    avoda.etape(0.0, "Tamid 2:3", fr="Ils font monter les bûches : figuier, noyer, bois à résine ; ni olivier ni vigne.",
                en="They bring up the logs: fig, walnut, pine; neither olive nor vine.",
                he="הֵחֵלּוּ מַעֲלִין בַּגִּזְרִין: בְּמֻרְבִּיּוֹת שֶׁל תְּאֵנָה וְשֶׁל אֱגוֹז וְשֶׁל עֵץ שֶׁמֶן, חוּץ מִשֶּׁל זַיִת וְשֶׁל גֶּפֶן.")
    for k, (nom, forme, gedola, ketoret) in enumerate(charges):
        cohen = avoda.joueur(nom, (AU_PIED[0] - 3.0 * k, AU_PIED[1], 0.0), 0.0)
        bois = avoda.chose(f"etz_{nom}", forme, Matrix.Identity(4))
        cohen.tient(porter_devant(DEMI_GZIR))
        bois.prises.clear()
        bois.tenu(cohen, entre_les_mains, des=0.0)
        cohen.attend(duree=0.4 + 3.4 * k + 5.5 * (k == 3)).va(MONTER)
        if gedola:
            cohen.va([(-30.0, -22.6), (DE_L_EST + 0.4, -20.5), (DE_L_EST, gedola[1])]).se_tourne(180.0)
            ou = sur_le_mizbeach(*gedola, 0.85)
        else:
            cohen.va([(-40.0, -16.6), (ketoret[0], ketoret[1] + 1.4)]).se_tourne(270.0)
            ou = sur_le_mizbeach(*ketoret, 0.75)
        if nom == "esh_1":
            avoda.etape(cohen.t, "Tamid 2:4", fr="La grande ma'arakha, à l'est de l'autel, sa façade à l'est, un vide entre les bûches.",
                        en="The great ma'arakha, on the east of the altar, facing east, with space between the logs.",
                        he="סִדֵּר הַמַּעֲרָכָה גְּדוֹלָה מִזְרָחָה, וַחֲזִיתָהּ מִזְרָחָה. וְרֶוַח הָיָה בֵּין הַגִּזְרִים.")
        if nom == "toreme":
            avoda.etape(cohen.t, "Tamid 2:5", fr="La seconde ma'arakha, pour la ketoret : du beau bois de figuier, à quatre amot du coin sud-ouest.",
                        en="The second ma'arakha, for the ketoret: fine fig wood, four amot from the south-west corner.",
                        he="בֵּרְרוּ מִשָּׁם עֲצֵי תְאֵנָה יָפִין, לְסַדֵּר הַמַּעֲרָכָה שְׁנִיָּה לַקְּטֹרֶת, מִכְּנֶגֶד קֶרֶן מַעֲרָבִית דְּרוֹמִית.")
        if nom == "gzirim":
            avoda.etape(cohen.t, "Yoma 33a", fr="Puis on dispose les deux gzirim de bois.",
                        en="Then the two gizrei etzim are laid.",
                        he="וְסִדּוּר שְׁנֵי גִזְרֵי עֵצִים.")
        lache = cohen.t + 0.5 * 4.0
        cohen.fait(4.0, poser_a_deux_mains(ou, DEMI_GZIR)).tient(None)
        bois.tombe_en(Matrix.Translation(ou) @ Matrix.Rotation(math.radians(90.0 if gedola else 0.0), 4, "Z"), lache, avoda.sol)
        # Le toreme n'a que quatre pas à faire : il laisse passer celui qui vient de l'est.
        cohen.attend(duree=0.0 if gedola else 3.0)
        cohen.va([(DE_L_EST + 1.4, gedola[1] - 2.5), (DE_L_EST + 1.0, -19.0), (-31.0, -19.4), *redescendre(k)] if gedola else [(-45.0, -17.0), *redescendre(k)])
    _remettre_les_evarim(avoda, max(j.t for j in avoda.joueurs) - 12.0)


def _remettre_les_evarim(avoda, debut):
    """Les membres écartés sur les côtés avant de déblayer, à la fourche ; puis un tison de la grande ma'arakha pour allumer la seconde."""
    cohen = avoda.joueur("mahzir", (AU_PIED[0], AU_PIED[1], 0.0), 0.0)
    fourche = avoda.chose_tenue("tzinora", tzinora, cohen, repere_du_manche(RAYON_DU_LONG_MANCHE))
    cohen.tient(porter_un_manche(RAYON_DU_LONG_MANCHE, LES_DENTS_HAUTES)).attend(jusqu_a=debut).parait().va(MONTER)
    avoda.etape(cohen.t - 1.0, "Tamid 2:5", acteur=cohen, fr="Les membres et les graisses que la nuit n'a pas consumés, on les remet au feu.", en="The limbs and fats the night has not consumed are put back on the fire.",
                he="הָאֵבָרִים וְהַפְּדָרִים שֶׁלֹּא נִתְאַכְּלוּ מִבָּעֶרֶב, מַחֲזִירִין אוֹתָן לַמַּעֲרָכָה.")
    for rang, (_, _, (x, y)) in enumerate(EVARIM):
        evar = avoda.chose(f"evar_{rang + 1}", evar_consume, Matrix.Translation(sur_le_mizbeach(x, y, 0.12)) @ TOMBE).deja_tombee(avoda.sol)
        depose = evar.matrice_a(0.0)
        cohen.va([(x - 0.8, y - 2.4), (x, y - 1.7)]).se_tourne(90.0)
        pique = cohen.t + 1.7
        cohen.fait(3.4, piquer(depose.translation - Vector((0.0, 0.0, 0.05))))
        evar.tenu(cohen, au_bout_de_la_fourche(), des=pique, ecart=ECART_AU_LACHER)
        devant = (-33.6 + 3.0 * rang, -14.6)
        cohen.va([(devant[0], -17.6), devant]).se_tourne(90.0)
        au_feu = evar.s_arrete(Matrix.Translation(sur_le_mizbeach(devant[0] + 0.1, GEDOLA[2] + 0.6, 0.75)) @ TOMBE, avoda.sol)
        lache = cohen.t + 1.7
        cohen.fait(3.4, piquer(au_feu.translation - Vector((0.0, 0.0, 0.05))))
        evar.pose_en(au_feu, des=lache)
    cohen.va([(-36.0, -17.8), (-39.0, -19.0), *DESCENDRE]).se_retire()
    _mettre_le_feu(avoda, cohen.t - 24.0)


def _mettre_le_feu(avoda, debut):
    cohen = avoda.joueur("toreme_madlik", (AU_PIED[0], AU_PIED[1], 0.0), 0.0).attend(jusqu_a=debut).parait().va([*MONTER, (-35.6, -16.0), (-35.4, -14.0)]).se_tourne(70.0)
    au_feu, a_allumer = sur_le_mizbeach(GEDOLA[0] + 0.9, GEDOLA[2] + 0.5, 0.80), sur_le_mizbeach(KETORET[1] - 0.6, KETORET[2] + 1.1, 0.75)
    tison = avoda.chose("oud", oud_boer, Matrix.Translation(au_feu)).deja_tombee(avoda.sol)
    au_feu = tison.matrice_a(0.0).translation
    avoda.etape(cohen.t, "Tamid 2:5", acteur=cohen, fr="Ils mettent le feu aux deux ma'arakhot, redescendent, et vont à la Lishkat HaGazit.", en="They set fire to both ma'arakhot, go down, and come to the Lishkat HaGazit.",
                he="הִצִּיתוּ שְׁתֵּי הַמַּעֲרָכוֹת בָּאֵשׁ, וְיָרְדוּ וּבָאוּ לָהֶם לְלִשְׁכַּת הַגָּזִית.")
    prise = cohen.t + 1.4
    cohen.fait(2.8, prendre_de({"r": au_feu})).tient(porter_de("r"))
    tison.tenu(cohen, dans_la_main("r"), des=prise)
    cohen.va([(-38.0, -17.0), (-44.0, -19.0), (a_allumer.x / AMA + 1.4, a_allumer.y / AMA - 1.0)]).se_tourne(145.0)
    lache = cohen.t + 1.4
    cohen.fait(2.8, poser_de({"r": a_allumer})).tient(None)
    tison.tombe_en(Matrix.Translation(a_allumer), lache, avoda.sol)
    cohen.attend(duree=0.8).va([(-43.0, -20.4), *DESCENDRE]).se_retire()
