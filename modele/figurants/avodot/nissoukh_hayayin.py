"""La farine, les 'havitin, puis le vin : le segan à la corne, deux trompettes, le soudar levé, et les Léviim chantent (Tamid 7:3 ; Rambam Temidin 6:5-7)."""
from mathutils import Matrix, Vector

from blockout.cotes_du_mizbeach import HAUT

from ..gestes_de_service import (coupe_portee, d_aplomb, dans_la_main, porter_de, porter_la_coupe, porter_un_manche, prendre_a_deux_mains, repere_du_manche,
                                 se_prosterner, verser)
from ..gestes_du_heikhal import TROMPETTE_AU_REPOS, agiter, sonner, soudar_au_vent
from ..kelim import RAYON_DE_LA_TROMPETTE, filet_de_vin, soudar, trompette
from ..partition import ECART_AU_LACHER
from .haalaat_haevarim import X_DU_PORTEUR, Y_DES_CHARGES, charges_de
from .lieux import DESCENDRE, DESCENTE, GEDOLA, PASSAGE, sur_le_mizbeach

# mizbeach.py : Sefel_yayin, à la corne sud-ouest.
SEFEL_DU_VIN = (HAUT[0] + 2.3, HAUT[2] + 0.5)
# « שְׁנֵי כֹהֲנִים עוֹמְדִים עַל שֻׁלְחַן הַחֲלָבִים » : la table de marbre, à l'ouest du kevesh (Shekalim 6:4).
PRES_DU_SHULCHAN = ((-52.3, -46.6), (-52.3, -44.0))
# Ben Arza et son tziltzal : le septième du Doukhan (role.py : LEVIIM_Y).
BEN_ARZA = (-13.15, 6.0)
TEKIA_TEROUA_TEKIA = (("tekia", 2.6), ("silence", 0.5), ("teroua", 2.4), ("silence", 0.5), ("tekia", 2.6))
# « שְׁלֹשָׁה פְרָקִים… וְעַל כָּל פֶּרֶק וּפֶרֶק הָיוּ הַכֹּהֲנִים תּוֹקְעִים שָׁלֹשׁ תְּקִיעוֹת » (Bartenura sur Souka 5:5) : neuf en tout.
PERAKIM, DUREE_D_UN_PEREK, DUREE_DES_TROIS = 3, 20.0, 11.0
# Ceux de l'Azara que l'on voit se prosterner ; leur nombre et leur place : CHOIX.
DANS_L_AZARA = ((-20.6, 10.6), (-20.6, 14.4), (-20.6, -30.0), (-20.6, -34.0))
# Leur rang parmi les neuf porteurs du kevesh.
SOLET, HAVITIN, YAYIN = 6, 7, 8


def nissoukh_hayayin(avoda):
    avoda.recul = 4.4
    en_coupe = lambda j, t, poses: d_aplomb(coupe_portee(j, poses))

    # Les trois vases attendent sur le kevesh depuis qu'on les y a posés avec les membres.
    au_kevesh = {k: (charges_de(avoda, k)[0], *charges_de(avoda, k)[0].montrer(avoda)) for k in (SOLET, HAVITIN, YAYIN)}

    def prendre_au_kevesh(k, nom, des):
        charge, vase, (contenu,) = au_kevesh[k]
        y = Y_DES_CHARGES[k]
        j = avoda.joueur(nom, (-49.0, PASSAGE, 0.0), 0.0).attend(jusqu_a=des).parait()
        j.va([(-42.6, PASSAGE), (-41.6, y - 0.6), (X_DU_PORTEUR, y)]).se_tourne(180.0)
        vase.tenu(j, charge.repere, des=j.t + 1.4)
        j.fait(2.8, prendre_a_deux_mains(charge.ou, charge.demi)).tient(porter_la_coupe)
        vase.tenu(j, en_coupe, des=j.t, ecart=ECART_AU_LACHER)
        return j, vase, contenu

    avoda.etape(0.0, "Rambam Temidin 6:5", fr="Les membres au feu, on monte la fleur de farine de la min'ha.", en="The limbs on the fire, the fine flour of the mincha is taken up.",
                he="וְאַחַר כָּךְ מַעֲלִין סֹלֶת הַנְּסָכִים.")
    libre = 0.0
    for k, (nom, charge, x) in enumerate((("mekatir_solet", SOLET, -33.4), ("mekatir_havitin", HAVITIN, -30.8))):
        cohen, vase, contenu = prendre_au_kevesh(charge, nom, 0.3 + 4.0 * k)
        cohen.va([(-38.6, Y_DES_CHARGES[charge] + 2.0), (-34.0, -42.0), (-33.0, -33.0), (-33.0, -23.0), (x, -14.6)]).se_tourne(90.0).attend(jusqu_a=max(cohen.t, libre))
        feu, verse = sur_le_mizbeach(x, GEDOLA[2] + 0.25, 0.75), cohen.t
        geste, repere = verser(feu, verse, 5.0)
        vase.tenu(cohen, repere)
        cohen.fait(5.0, geste)
        vase.tenu(cohen, en_coupe)
        contenu.jete_en(Matrix.Translation(feu + Vector((0.0, 0.15, 0.0))), verse + 0.50 * 5.0, vol=0.45, hauteur=0.05)
        libre = cohen.t
        if k == 0:
            avoda.etape(libre - 1.0, "Rambam Temidin 6:5", fr="Après la farine, les 'havitin du Cohen Gadol ; puis le vin.", en="After the flour, the Cohen Gadol's griddle cakes; then the wine.",
                        he="וְאַחַר הַסֹּלֶת מַקְטִיר הַחֲבִתִּין. וְאַחַר הַחֲבִתִּין מַעֲלִין אֶת הַיַּיִן לְנַסּוֹךְ.")
        cohen.va([(x - 1.5, -17.8), (-38.6, -18.6), *DESCENDRE]).se_retire()

    segan = avoda.joueur("segan", (-46.2, -52.0, 0.0), 0.0)
    linge = avoda.chose_tenue("soudar", soudar, segan, dans_la_main("r"))
    segan.tient(porter_de("r")).attend(jusqu_a=libre - 14.0).parait().va([(-46.8, -55.2), (-44.0, PASSAGE), (-42.6, -53.8), (-42.8, -24.0), (-45.6, -22.7)]).se_tourne(180.0)
    # « חוּץ מִן הָעוֹלֶה לִשְׁלֹשָׁה דְבָרִים אֵלּוּ » : le nissekh monte par la gauche et revient sur ses talons (Zeva'him 6:3).
    menassekh, vin, dedans = prendre_au_kevesh(YAYIN, "menassekh", libre - 22.0)
    menassekh.va([(-42.2, -52.4), (-42.2, -24.0), (-46.0, -22.0), (-48.55, -22.35)]).se_tourne(195.0)
    segan.attend(jusqu_a=max(segan.t, menassekh.t))
    en_place = max(menassekh.t, segan.t) + 0.5

    tokim = []
    for k, ou in enumerate(PRES_DU_SHULCHAN):
        tokea = avoda.joueur(f"tokea_{k + 1}", (-57.6, -51.0 + 2.2 * k, 0.0), 0.0)
        cor = avoda.chose_tenue(f"hatzotzra_{k + 1}", trompette, tokea, repere_du_manche(RAYON_DE_LA_TROMPETTE))
        tokim.append(tokea.tient(porter_un_manche(RAYON_DE_LA_TROMPETTE, TROMPETTE_AU_REPOS)).attend(jusqu_a=en_place - 8.0 - k).parait().va([ou]).se_tourne(0.0))
    avoda.etape(en_place, "Tamid 7:3", fr="On lui tend le vin. Le segan se tient à la corne, le soudar à la main ; deux cohanim, à la table des graisses : tekia, teroua, tekia.",
                en="He is given the wine. The segan stands at the corner, the cloth in his hand; two kohanim at the table of fats: tekia, terua, tekia.",
                he="נָתְנוּ לוֹ יַיִן לְנַסֵּךְ. הַסְּגָן עוֹמֵד עַל הַקֶּרֶן, וְהַסּוּדָרִים בְּיָדוֹ, וּשְׁנֵי כֹהֲנִים עוֹמְדִים עַל שֻׁלְחַן הַחֲלָבִים, וּשְׁתֵּי חֲצוֹצְרוֹת שֶׁל כֶּסֶף בְּיָדָם, תָּקְעוּ, וְהֵרִיעוּ, וְתָקְעוּ.")
    for k, (tokea, cote) in enumerate(zip(tokim, (1.0, -1.0))):
        tokea.attend(jusqu_a=en_place).fait(11.0, sonner(TEKIA_TEROUA_TEKIA)).attend(duree=1.8 + 1.3 * k)
        tokea.va([(-51.4, -52.6), (-47.0, PASSAGE), (-28.0, PASSAGE), (-19.6, -54.0), (-17.2, -47.0), (-17.2, -2.0), (-15.9, BEN_ARZA[1] + 1.35 * cote)], allure=1.9).se_tourne(180.0)
    aupres = max(t.t for t in tokim)
    avoda.etape(en_place + 11.0, "Tamid 7:3", fr="Ils vont se tenir auprès de Ben Arza, l'un à sa droite, l'autre à sa gauche.", en="They go and stand by Ben Arza, one at his right, one at his left.",
                he="בָּאוּ וְעָמְדוּ אֵצֶל בֶּן אַרְזָא, אֶחָד מִימִינוֹ, וְאֶחָד מִשְּׂמֹאלוֹ.")

    menassekh.attend(jusqu_a=aupres + 0.6)
    avoda.etape(menassekh.t, "Tamid 7:3", fr="Il se penche pour verser : le segan lève le soudar, Ben Arza frappe le tziltzal, et les Léviim chantent.",
                en="He bends to pour: the segan waves the cloth, Ben Arza strikes the cymbal, and the Leviim break into song.",
                he="שָׁחָה לְנַסֵּךְ, וְהֵנִיף הַסְּגָן בַּסּוּדָרִין, וְהִקִּישׁ בֶּן אַרְזָא בַּצֶּלְצָל, וְדִבְּרוּ הַלְוִיִּם בַּשִּׁיר.")
    debut, sefel = menassekh.t, sur_le_mizbeach(*SEFEL_DU_VIN, 0.30)
    geste, repere = verser(sefel, debut, 8.0)
    vin.tenu(menassekh, repere)
    menassekh.fait(8.0, geste)
    vin.tenu(menassekh, en_coupe)
    dedans.visible(False, debut + 0.72 * 8.0)
    coulee = avoda.chose("coulee", filet_de_vin, Matrix.Translation(sefel + Vector((0.0, 0.0, 0.17))))
    coulee.visible(False).visible(True, debut + 0.44 * 8.0).visible(False, debut + 0.76 * 8.0)
    segan.attend(jusqu_a=debut + 0.6)
    linge.tenu(segan, soudar_au_vent(segan.t, 6.0, 4))
    segan.fait(6.0, agiter(4))
    linge.tenu(segan, dans_la_main("r"))

    mishtachavim = [avoda.joueur(f"mishtachaveh_{k + 1}", (x + 3.0, y, 0.0), 180.0).attend(jusqu_a=debut + 5.0 + 0.4 * k).parait().va([(x, y)]) for k, (x, y) in enumerate(DANS_L_AZARA)]
    for perek in range(PERAKIM):
        pause = debut + 8.0 + DUREE_D_UN_PEREK * (perek + 1) - DUREE_DES_TROIS
        for k, cohen in enumerate(mishtachavim):
            cohen.attend(jusqu_a=pause + 1.6 + 0.25 * ((k * 3) % 4)).fait(9.0, se_prosterner)
        if perek == 0:
            avoda.etape(pause, "Tamid 7:3", fr="Trois pauses dans le chant ; à chacune on sonne, et le peuple se prosterne. Neuf sonneries en tout.", en="Three pauses in the song; at each they sound the trumpets, and the people bow down. Nine blasts in all.",
                        he="עַל כָּל פֶּרֶק — תְּקִיעָה, וְעַל כָּל תְּקִיעָה — הִשְׁתַּחֲוָיָה.")
        for k, tokea in enumerate(tokim):
            tokea.attend(jusqu_a=pause + 0.08 * k).fait(DUREE_DES_TROIS, sonner(TEKIA_TEROUA_TEKIA))
    for tokea in tokim:
        tokea.attend(duree=2.0)
    menassekh.attend(duree=1.0).va([(-46.6, -20.9), (-43.6, -21.0), (-42.6, -24.0), (-42.4, -53.8), (-44.0, PASSAGE), (-52.0, -54.6)]).se_retire()
    segan.attend(jusqu_a=debut + 8.0 + 8.0).va([(-42.8, -24.0), (DESCENTE - 1.6, -53.8), (-44.0, PASSAGE), (-49.0, -54.4)]).se_retire()
