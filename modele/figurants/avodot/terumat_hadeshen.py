"""La teroumat hadeshen (Tamid 1:4 ; Rambam Temidin 2:12) : un seul cohen, du Kiyor au makom hadeshen."""
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA
from blockout.primitives.parametres import Z_AZ, Z_MAARAKHA

from ..gestes_de_service import porter_un_manche, prendre_un_manche, puiser, renverser, repere_de_la_pelle, verser_a_terre
from ..kelim import gehalim, gehalim_en_tas
from ..kelim import pelle as pelle_de
from ..mise_en_scene import repere_vers
from ..ustensiles import MACHTA_DE_CHAQUE_JOUR, RAYON_DU_MANCHE

DEVANT_LE_KIYOR = (-59.0, -17.4, Z_AZ)
# Le bassin de la ma'hta posée, dans l'angle du kevesh et de l'autel, à l'ouest (mizbeach.py : Machta_kessef).
BASSIN_POSE = Vector((-46.45, -24.62, Z_AZ)) * AMA
DU_POING_AU_BASSIN = 0.18 + 0.135 * MACHTA_DE_CHAQUE_JOUR.echelle_du_bassin
NORD = Vector((0.0, 1.0, 0.0))
POSEE = repere_vers(BASSIN_POSE - NORD * DU_POING_AU_BASSIN + G.HAUT * 0.012, NORD, G.HAUT)
# « אֶת הַגֶּחָלִים הַמְאֻכָּלוֹת הַפְּנִימִיּוֹת » : au bord sud de la grande ma'arakha (cotes_du_mizbeach.GEDOLA).
GEHALIM = Vector((-32.0, -12.8, Z_MAARAKHA + 0.30)) * AMA
# « רָחוֹק מִן הַכֶּבֶשׁ שְׁלשָׁה טְפָחִים » (mizbeach.py : Kevesh_makom_deshen).
MAKOM_HADESHEN = Vector((-28.5, -45.0, Z_AZ + 0.55)) * AMA


def terumat_hadeshen(avoda):
    pelle = avoda.chose("machta", lambda: pelle_de(MACHTA_DE_CHAQUE_JOUR), POSEE)
    braises = avoda.chose("gehalim", lambda: gehalim(MACHTA_DE_CHAQUE_JOUR), POSEE).visible(False)
    avoda.remplace.append("machta_kessef")
    cohen = avoda.joueur("toreme", DEVANT_LE_KIYOR, 90.0)

    avoda.etape(0.0, "Tamid 1:4", fr="Mains et pieds sanctifiés, il part seul, sans lampe : la ma'arakha l'éclaire.",
                en="Hands and feet sanctified, he goes alone, with no lamp: the altar's fire lights his way.",
                he="אֵין אָדָם נִכְנָס עִמּוֹ, וְלֹא נֵר בְּיָדוֹ, אֶלָּא מְהַלֵּךְ לְאוֹר הַמַּעֲרָכָה.")
    cohen.attend(duree=1.0).va([(-56.6, -21.0), (-56.0, -36.5), (-49.0, -36.5), (-47.0, -30.0), (-46.6, -26.3)]).se_tourne(90.0)

    avoda.etape(cohen.t, "Tamid 1:4", fr="Il prend la ma'hta d'argent, dans l'angle du kevesh et de l'autel.",
                en="He takes the silver machta from the corner between the ramp and the altar.",
                he="הַמַּחְתָּה נְתוּנָה בַּמִּקְצוֹעַ, בֵּין הַכֶּבֶשׁ לַמִּזְבֵּחַ. נָטַל מַחְתַּת הַכֶּסֶף.")
    prise = cohen.t + 0.5 * 3.6
    cohen.fait(3.6, prendre_un_manche(RAYON_DU_MANCHE, POSEE.translation, NORD))
    for chose in (pelle, braises):
        chose.tenu(cohen, repere_de_la_pelle(RAYON_DU_MANCHE), des=prise)
    cohen.tient(porter_un_manche(RAYON_DU_MANCHE))

    avoda.etape(cohen.t, "Zeva'him 6:3", fr="Il monte par la droite du kevesh, la pelle vide.",
                en="He goes up by the right side of the ramp, the pan empty.",
                he="כָּל הָעוֹלִים לַמִּזְבֵּחַ, עוֹלִין דֶּרֶךְ יָמִין.")
    cohen.va([(-47.6, -40.0), (-46.9, -53.0), (-43.0, -56.0), (-36.0, -56.0), (-33.0, -53.0), (-33.0, -23.0), (-32.0, -14.3)]).se_tourne(90.0)

    avoda.etape(cohen.t, "Tamid 1:4", fr="Il écarte les braises de part et d'autre, et puise dans celles du dedans, consumées.",
                en="He clears the coals to either side, and scoops from the consumed ones within.",
                he="פִּנָּה אֶת הַגֶּחָלִים הֵילָךְ וְהֵילָךְ, וְחָתָה מִן הַמְאֻכָּלוֹת הַפְּנִימִיּוֹת.")
    braises.visible(True, des=cohen.t + 0.72 * 9.0)
    cohen.fait(9.0, puiser(RAYON_DU_MANCHE, GEHALIM - NORD * DU_POING_AU_BASSIN))

    avoda.etape(cohen.t, "Tamid 1:4", fr="Il redescend. À terre il se tourne vers le nord et longe l'est du kevesh, dix amot.",
                en="He comes down. On the floor he turns north and walks along the east of the ramp, ten amot.",
                he="יָרַד. הִגִּיעַ לָרִצְפָּה, הָפַךְ פָּנָיו לַצָּפוֹן, הָלַךְ לְמִזְרָחוֹ שֶׁל כֶּבֶשׁ כְּעֶשֶׂר אַמּוֹת.")
    cohen.va([(-32.4, -23.0), (-32.4, -53.0), (-31.0, -56.0), (-28.5, -56.0), (-28.5, -47.0)]).se_tourne(90.0)

    avoda.etape(cohen.t, "Tamid 1:4", fr="Il entasse les braises sur le dallage, à trois tefa'him du kevesh.",
                en="He heaps the coals on the floor, three handbreadths from the ramp.",
                he="צָבַר אֶת הַגֶּחָלִים עַל גַּבֵּי הָרִצְפָּה, רָחוֹק מִן הַכֶּבֶשׁ שְׁלֹשָׁה טְפָחִים.")
    for chose in (pelle, braises):
        chose.tenu(cohen, repere_de_la_pelle(RAYON_DU_MANCHE, renverser(cohen.t, 5.0)))
    braises.visible(False, des=cohen.t + 0.62 * 5.0)
    avoda.chose("gehalim_al_haritzpa", gehalim_en_tas, Matrix.Translation(MAKOM_HADESHEN - G.HAUT * 0.03)).visible(False).visible(True, des=cohen.t + 0.58 * 5.0)
    cohen.fait(5.0, verser_a_terre(RAYON_DU_MANCHE, MAKOM_HADESHEN - NORD * DU_POING_AU_BASSIN))
    cohen.attend(duree=1.5)
