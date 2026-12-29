"""Sur les marches de l'Oulam, une seule bénédiction, les mains plus hautes que la tête (Tamid 7:2 ; Rambam Temidin 6:5)."""
from mathutils import Matrix

from beit_hamikdash_visite import Z_BAT

from ..gestes_de_service import porter_devant, porter_la_coupe, porter_un_manche, repere_de_la_pelle, s_incliner, coupe_portee, d_aplomb
from ..gestes_du_heikhal import lever_les_mains
from ..kelim import DEMI_KAF, DEMI_TENI, MACHTA_D_OR, bazikh, couvercle_du_kaf, kaf, kouz, pelle, teni
from ..ustensiles import RAYON_DU_MANCHE
from .haalaat_haevarim import laisser_sur_le_kevesh
from .haktarat_haketoret import pendu_aux_mains

SUR_LA_PLUS_HAUTE = -73.9
# « הָרִאשׁוֹנִים » : ceux qui viennent de servir au Heikhal, leurs ustensiles vidés en main (Tiferet Israël sur Tamid 7:2).
QUI_A_SERVI = ("medashen_hamizbeach", "medashen_hamenora", "zokhe_bamachta", "ohev", "maktir")
Y_DES_CINQ, Y_DES_FRERES = (-8.8, -7.0, -5.2, -3.4, -1.6), (0.8, 2.8, 4.8, 6.8)


def birkat_cohanim(avoda):
    avoda.recul = 5.5
    laisser_sur_le_kevesh(avoda)
    en_coupe = lambda j, t, poses: d_aplomb(coupe_portee(j, poses))
    kelim = (("teni", teni, porter_devant(DEMI_TENI), pendu_aux_mains(0.10)), ("kouz", kouz, porter_devant(0.085), pendu_aux_mains(0.10)),
             ("machta", lambda: pelle(MACHTA_D_OR), porter_un_manche(RAYON_DU_MANCHE), repere_de_la_pelle(RAYON_DU_MANCHE)),
             ("bazikh", bazikh, porter_la_coupe, en_coupe), ("kaf", kaf, porter_devant(DEMI_KAF), pendu_aux_mains(0.05)))
    avoda.etape(0.0, "Tamid 7:2", fr="Ils sortent et se tiennent sur les marches de l'Oulam. Les premiers, au sud de leurs frères, ont cinq ustensiles en main.",
                en="They come out and stand on the steps of the Oulam. The first, south of their brothers, hold five vessels.",
                he="בָּאוּ וְעָמְדוּ עַל מַעֲלוֹת הָאוּלָם. עָמְדוּ הָרִאשׁוֹנִים לִדְרוֹם אֲחֵיהֶם הַכֹּהֲנִים, וַחֲמִשָּׁה כֵלִים בְּיָדָם.")
    cohanim = []
    for k, y in enumerate((*Y_DES_CINQ, *Y_DES_FRERES)):
        cohen = avoda.joueur(QUI_A_SERVI[k] if k < len(QUI_A_SERVI) else f"cohen_{k + 1}", (-83.0 - 1.8 * (k % 3), 0.75 * y, Z_BAT), 0.0)
        cohanim.append(cohen)
        if k < len(kelim):
            nom, forme, tenue, repere = kelim[k]
            cohen.tient(tenue)
            chose = avoda.chose_tenue(nom, forme, cohen, repere)
            if nom == "kaf":
                dessus = avoda.chose("kissoui", couvercle_du_kaf, Matrix.Identity(4))
                dessus.dans(chose)
        cohen.attend(duree=0.3 + 0.35 * (k % 3) + 0.12 * (k % 2)).va([(-77.5, y), (SUR_LA_PLUS_HAUTE, y)]).se_tourne(0.0)
    prets = max(c.t for c in cohanim) + 1.0
    avoda.etape(prets, "Tamid 7:2", fr="Au Mikdash ils disent une seule bénédiction, le Nom comme il s'écrit, les mains au-dessus de la tête.",
                en="In the Mikdash they say one blessing, the Name as it is written, their hands above their heads.",
                he="וּבֵרְכוּ אֶת הָעָם בְּרָכָה אַחַת. בַּמִּקְדָּשׁ הָיוּ אוֹמְרִים אֶת הַשֵּׁם כִּכְתָבוֹ. וּבַמִּקְדָּשׁ עַל גַּבֵּי רָאשֵׁיהֶן.")
    for k, cohen in enumerate(cohanim):
        cohen.attend(jusqu_a=prets + 0.13 * ((k * 5) % 7))
        if k >= len(kelim):
            cohen.fait(24.0, lever_les_mains).fait(3.6, s_incliner)
        cohen.attend(jusqu_a=prets + 30.0)
