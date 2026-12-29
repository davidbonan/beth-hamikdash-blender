"""Les braises de la ketoret prises à la seconde ma'arakha, versées dans l'or ; la magrefa jetée, et les frères accourent (Tamid 5:5-6)."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA
from blockout.primitives.parametres import Z_AZ

from ..gestes_de_service import porter_un_manche, pousser_du_fer, prendre_un_manche, puiser, renverser, repere_de_la_pelle, repere_du_manche, verser_a_terre
from ..gestes_du_heikhal import lancer_un_manche
from ..kelim import DE_LA_PRISE_AU_DISQUE, MACHTA_D_OR, RAYON_DE_LA_GRANDE_MAGREFA, gehalim, gehalim_en_tas, grande_magrefa, pelle
from ..mise_en_scene import repere_vers
from ..ustensiles import MACHTA_DE_CHAQUE_JOUR, RAYON_DU_MANCHE
from .haalaat_haevarim import laisser_sur_le_kevesh
from .lieux import DESCENTE, KETORET, MONTER, PASSAGE, sur_le_mizbeach
from .terumat_hadeshen import DU_POING_AU_BASSIN, NORD, POSEE

OUEST = Vector((-1.0, 0.0, 0.0))
DU_POING_A_L_OR = 0.18 + 0.135 * MACHTA_D_OR.echelle_du_bassin
# Là où l'Azara la montre, tombée (mizbeach.py : MAGREFA_X, MAGREFA_Y).
DISQUE_TOMBE = Vector((-60.5, 13.5, Z_AZ)) * AMA
AU_PIED = (-50.6, -55.0)
PELLE_D_OR = Vector((-50.6, -52.9, Z_AZ)) * AMA


def gehalim_umagrefa(avoda):
    avoda.remplace += ["machta_kessef", "magrefa"]
    laisser_sur_le_kevesh(avoda)
    d_argent = avoda.chose("machta_kessef", lambda: pelle(MACHTA_DE_CHAQUE_JOUR), POSEE)
    braises = avoda.chose("gehalim", lambda: gehalim(MACHTA_DE_CHAQUE_JOUR), POSEE).visible(False)
    couchee = repere_vers(PELLE_D_OR - NORD * DU_POING_A_L_OR + G.HAUT * 0.012, NORD, G.HAUT)
    d_or = avoda.chose("machta_zahav", lambda: pelle(MACHTA_D_OR), couchee)
    dans_l_or = avoda.chose("gehalim_zahav", lambda: gehalim(MACHTA_D_OR), couchee).visible(False)
    dans_l_or.dans(d_or)

    zokhe = avoda.joueur("zokhe_bamachta", (-49.0, -36.5, 0.0), 80.0)
    avoda.etape(0.0, "Tamid 5:5", fr="Celui qui a gagné la ma'hta prend celle d'argent, et monte à la tête de l'autel.",
                en="The one who won the machta takes the silver one, and goes up to the top of the altar.",
                he="מִי שֶׁזָּכָה בַמַּחְתָּה, נָטַל מַחְתַּת הַכֶּסֶף, וְעָלָה לְרֹאשׁ הַמִּזְבֵּחַ.")
    zokhe.attend(duree=0.5).va([(-47.0, -30.0), (-46.6, -26.3)]).se_tourne(90.0)
    prise = zokhe.t + 1.8
    zokhe.fait(3.6, prendre_un_manche(RAYON_DU_MANCHE, POSEE.translation, NORD))
    for chose in (d_argent, braises):
        chose.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE), des=prise)
    zokhe.tient(porter_un_manche(RAYON_DU_MANCHE)).va([(-47.6, -40.0), (-46.9, -53.0), (-43.0, PASSAGE), *MONTER, (-38.0, -19.6), (-45.7, -19.8)]).se_tourne(180.0)
    avoda.etape(zokhe.t, "Tamid 5:5", fr="À la ma'arakha de la ketoret, il écarte les braises et puise.", en="At the fire of the ketoret he clears the coals aside and scoops.",
                he="וּפִנָּה אֶת הַגֶּחָלִים הֵילָךְ וְהֵילָךְ, וְחָתָה.")
    au_bord = sur_le_mizbeach(KETORET[1] - 0.2, -19.8, 0.32)
    braises.visible(True, des=zokhe.t + 0.72 * 8.0)
    zokhe.fait(8.0, puiser(RAYON_DU_MANCHE, au_bord - OUEST * DU_POING_AU_BASSIN))
    descend = zokhe.t
    zokhe.va([(-43.0, -20.4), (DESCENTE, -23.0), (DESCENTE, -53.0), (-43.0, PASSAGE), (-48.8, PASSAGE), AU_PIED]).se_tourne(90.0)
    avoda.etape(descend, "Tamid 5:5", fr="Il redescend, et vide la ma'hta d'argent dans celle d'or.", en="He comes down, and empties the silver machta into the golden one.",
                he="יָרַד וְעֵרָן לְתוֹךְ שֶׁל זָהָב.")
    debut = zokhe.t
    for chose in (d_argent, braises):
        chose.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE, renverser(debut, 5.0)))
    braises.visible(False, des=debut + 0.62 * 5.0)
    dans_l_or.visible(True, des=debut + 0.60 * 5.0)
    zokhe.fait(5.0, verser_a_terre(RAYON_DU_MANCHE, PELLE_D_OR + G.HAUT * 0.16 - NORD * DU_POING_AU_BASSIN))
    a_cote = repere_vers(couchee.translation + Vector((0.42, 0.0, 0.0)), NORD, G.HAUT)
    d_argent.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE))
    _balayer_ce_qui_s_est_repandu(avoda, zokhe, debut + 0.60 * 5.0)
    lache = zokhe.t + 1.5
    zokhe.fait(3.0, prendre_un_manche(RAYON_DU_MANCHE, a_cote.translation, NORD))
    d_argent.pose_en(a_cote, des=lache)
    prise = zokhe.t + 1.5
    zokhe.fait(3.0, prendre_un_manche(RAYON_DU_MANCHE, couchee.translation, NORD))
    d_or.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE), des=prise)
    zokhe.va([(-52.2, -52.0), (-52.0, -44.0), (-52.3, -37.8), (-55.2, -30.0), (-55.3, -12.0), (-55.4, -3.0)])
    entre_les_deux = zokhe.t
    zokhe.se_tourne(180.0).va([(-66.0, -1.0), (-72.0, -1.0)])

    zorek = avoda.joueur("zorek_hamagrefa", (-44.0, 12.5, 0.0), 180.0)
    outil = avoda.chose_tenue("magrefa", grande_magrefa, zorek, repere_du_manche(RAYON_DE_LA_GRANDE_MAGREFA))
    zorek.tient(porter_un_manche(RAYON_DE_LA_GRANDE_MAGREFA)).attend(jusqu_a=entre_les_deux - 6.6).parait().va([(-54.6, 13.0)]).se_tourne(178.0)
    avoda.etape(entre_les_deux - 5.0, "Tamid 5:6", acteur=zorek, fr="Entre l'Oulam et l'autel, l'un prend la magrefa et la jette : à Jérusalem, nul n'entend plus son voisin.",
                en="Between the Oulam and the altar, one takes the magrefa and throws it: in Jerusalem no one can hear his neighbour.",
                he="הִגִּיעוּ בֵּין הָאוּלָם וְלַמִּזְבֵּחַ, נָטַל אֶחָד אֶת הַמַּגְרֵפָה, וְזוֹרְקָהּ בֵּין הָאוּלָם וְלַמִּזְבֵּחַ.")
    lance = zorek.t + 1.2
    zorek.fait(2.6, lancer_un_manche(RAYON_DE_LA_GRANDE_MAGREFA)).tient(None)
    outil.jete_en(repere_vers(DISQUE_TOMBE - OUEST * DE_LA_PRISE_AU_DISQUE + G.HAUT * 0.03, OUEST, G.HAUT), lance, vol=0.75, hauteur=0.35)
    fracas = lance + 0.75
    zorek.attend(duree=2.0).va([(-55.4, 9.0), (-64.0, 7.5)])
    avoda.etape(fracas + 0.4, "Tamid 5:6", fr="Le cohen qui l'entend sait que ses frères entrent se prosterner : il court.", en="A kohen who hears it knows his brothers are entering to bow: he comes running.",
                he="כֹּהֵן שֶׁשּׁוֹמֵעַ אֶת קוֹלָהּ, יוֹדֵעַ שֶׁאֶחָיו הַכֹּהֲנִים נִכְנָסִים לְהִשְׁתַּחֲווֹת, וְהוּא רָץ וּבָא.")
    for k, (ou, cap, chemin, marche) in enumerate((((-46.0, 38.0), 230.0, [(-48.0, 14.5), (-54.8, 9.6)], (-63.0, 4.4)), ((-38.0, 12.0), 0.0, [(-46.0, 10.4), (-54.8, 7.4)], (-62.0, 1.8)),
                                           ((-58.2, -24.5), 90.0, [(-55.4, -20.0), (-55.3, -9.0)], (-62.0, -5.0)), ((-57.0, 41.0), 90.0, [(-55.6, 30.0), (-55.2, 12.0)], (-64.0, 6.4)))):
        ach = avoda.joueur(f"ach_{k + 1}", (*ou, 0.0), cap)
        ach.attend(jusqu_a=fracas + 0.5 + 0.35 * k).parait().court(chemin).va([marche], allure=1.8)


def _balayer_ce_qui_s_est_repandu(avoda, zokhe, tombe):
    """Trois kabin tiennent dans l'or, quatre dans l'argent : le quatrième tombe (Tamid 5:5 ; Yoma 4:4)."""
    ou, vers = PELLE_D_OR + Vector((-0.24, 0.16, 0.0)), PELLE_D_OR + Vector((-0.78, 0.20, 0.0))
    avoda.etape(zokhe.t, "Tamid 5:5", acteur=zokhe, fr="Un kav de braises s'est répandu : il les balaie vers l'amah.", en="About a kav of coals has scattered: he sweeps them toward the channel.",
                he="נִתְפַּזֵּר מִמֶּנּוּ כְּקַב גֶּחָלִים, וְהָיָה מְכַבְּדָן לָאַמָּה.")
    debut, duree, coups = zokhe.t, 6.0, 3
    zokhe.fait(duree, pousser_du_fer(RAYON_DU_MANCHE, ou - NORD * DU_POING_AU_BASSIN + G.HAUT * 0.05, vers - NORD * DU_POING_AU_BASSIN + G.HAUT * 0.05, coups))
    tas = avoda.chose("gehalim_epars", gehalim_en_tas, Matrix.Translation(ou - G.HAUT * 0.012)).visible(False).visible(True, des=tombe)

    def pousse(t):
        u = min(max((t - debut) / duree - 0.18, 0.0) / 0.68, 1.0) * coups
        fait = min((math.floor(u) + G.lisse(min(u % 1.0 / 0.60, 1.0))) / coups, 1.0)
        return Matrix.Translation(ou.lerp(vers, fait) - G.HAUT * 0.012)
    tas.prises.append(tas.prises[0]._replace(debut=debut, matrice=pousse))
