"""Du kevesh à la ma'arakha : ceux du quatrième payis montent les membres et les jettent au feu (Tamid 5:2, 7:3 ; Rambam Temidin 6:5). L'ola d'un particulier finit de même."""
from mathutils import Matrix

from ..gestes_de_service import entre_les_mains, jeter_devant, porter_devant, poser_a_deux_mains, prendre_a_deux_mains, prendre_de
from ..kelim import DEMI_GZIR, gzir_de_teena
from .haalaat_haevarim import X_DU_PORTEUR, Y_DES_CHARGES, charges_de, laisser_sur_le_kevesh, porter
from .lieux import GEDOLA, PASSAGE, redescendre, sur_le_mizbeach

# Le bord sud de la grande ma'arakha, et ce qu'ils visent dedans.
X_AU_FEU = (-34.6, -32.9, -31.2, -29.5, -34.6, -32.4)
DEVANT_LE_FEU = -15.0


def haktarat_evarim(avoda):
    avoda.recul = 4.8
    avoda.etape(0.0, "Tamid 5:2", fr="Ceux que le payis a désignés montent les membres, du kevesh à l'autel.", en="Those chosen by the lottery take the limbs up, from the ramp to the altar.",
                he="מִי מַעֲלֶה אֵבָרִים מִן הַכֶּבֶשׁ לַמִּזְבֵּחַ.")
    _jeter_les_evarim(avoda, 0.0)


def haktarat_haola(avoda):
    avoda.recul = 4.8
    avoda.etape(0.0, "Zeva'him 5:4", fr="Dépouillée et découpée, l'ola va tout entière au feu.", en="Flayed and cut up, the ola goes wholly to the fire.",
                he="וּטְעוּנָה הֶפְשֵׁט, וְנִתּוּחַ, וְכָלִיל לָאִשִּׁים.")
    _jeter_les_evarim(avoda, 0.0, attendent=())


def evarim_bein_haarbayim(avoda):
    """« וּשְׁנַיִם בְּיָדָם שְׁנֵי גִזְרֵי עֵצִים » (Yoma 2:5) : l'après-midi, deux cohanim de plus, chacun sa bûche."""
    avoda.recul = 4.8
    avoda.etape(0.0, "Yoma 2:5", fr="L'après-midi ils sont onze : deux de plus montent chacun une bûche.", en="In the afternoon they are eleven: two more each bring up a log.",
                he="בֵּין הָעַרְבַּיִם — בְּאַחַד עָשָׂר: הוּא עַצְמוֹ בְּתִשְׁעָה, וּשְׁנַיִם בְּיָדָם שְׁנֵי גִזְרֵי עֵצִים.")
    debut = _deux_buches(avoda)
    avoda.etape(debut + 4.0, "Yoma 3:5", fr="Puis les membres : l'après-midi, la ketoret vient après eux, avant le vin.", en="Then the limbs: in the afternoon the ketoret comes after them, before the wine.",
                he="שֶׁל בֵּין הָעַרְבַּיִם — בֵּין אֵבָרִים לִנְסָכִים.")
    _jeter_les_evarim(avoda, debut)


def _deux_buches(avoda):
    """Leur bois au feu, ils redescendent. Rend l'heure où le kevesh est aux porteurs."""
    for k in range(2):
        cohen = avoda.joueur(f"gzir_{k + 1}", (-43.5 - 3.0 * k, PASSAGE, 0.0), 0.0)
        bois = avoda.chose_tenue(f"etz_{k + 1}", gzir_de_teena, cohen, entre_les_mains)
        x = -29.6 - 3.4 * k
        cohen.tient(porter_devant(DEMI_GZIR)).attend(duree=0.4 + 0.6 * k).va([(-36.0, PASSAGE), (-33.0, -53.5), (-33.0, -23.0), (x, -14.2)]).se_tourne(90.0)
        ou, lache = sur_le_mizbeach(x, GEDOLA[2] + 0.3, 0.85), cohen.t + 2.0
        cohen.fait(4.0, poser_a_deux_mains(ou, DEMI_GZIR)).tient(None)
        bois.tombe_en(Matrix.Translation(ou), lache, avoda.sol)
        cohen.attend(duree=1.6 * (1 - k))
        libre = cohen.t
        cohen.va([(x - 1.0, -17.4), (-37.8, -19.6), (-38.6, -23.0), (-38.6, -53.0), (-42.0, PASSAGE), (-60.0 + 2.6 * (7 - k), PASSAGE)]).se_retire()
    return libre + 6.0


def _jeter_les_evarim(avoda, debut, attendent=range(6, 9)):
    """Six porteurs : cinq paires de membres, et les kravayim, dont le bazikh redescend. Ce que portent ceux qui `attendent` reste sur le kevesh. """
    laisser_sur_le_kevesh(avoda, attendent)
    au_feu = None
    for k in range(6):
        y = Y_DES_CHARGES[k]
        cohen = avoda.joueur(f"maaleh_{k + 1}", (-50.0 - 2.1 * k, -54.0, 0.0), 0.0)
        charges = charges_de(avoda, k)
        choses = [charge.montrer(avoda) for charge in charges]
        cohen.attend(jusqu_a=debut + 0.4 + 5.2 * k).parait().va([(-46.5, PASSAGE), (-42.6, PASSAGE), (-41.6, -54.4), (-41.6, y - 1.6), (X_DU_PORTEUR, y)]).se_tourne(180.0)
        prise = cohen.t + 1.4
        vase = None if charges[0].main else charges[0]
        cohen.fait(2.8, prendre_a_deux_mains(vase.ou, vase.demi) if vase else prendre_de({charge.main: charge.ou for charge in charges})).tient(porter(charges))
        for (chose, _), charge in zip(choses, charges):
            chose.tenu(cohen, charge.repere, des=prise)
        # « עוֹלִין דֶּרֶךְ יָמִין » : la charge en main, il regagne la droite du kevesh.
        cohen.va([(-38.6, y + 2.0), (-34.0, max(y + 9.0, -33.0)), (-33.0, -23.0), (X_AU_FEU[k], DEVANT_LE_FEU)]).se_tourne(90.0)
        if au_feu is None:
            au_feu = cohen.t
            avoda.etape(au_feu, "Tamid 7:3", acteur=cohen, fr="Il les jette au feu.", en="He throws them into the fire.", he="וּזְרָקָן.")
        lance = cohen.t + 0.5 * 2.6
        cohen.fait(2.6, jeter_devant(vase.demi if vase else 0.20)).tient(porter(charges) if vase else None)
        for rang, lance_au_feu in enumerate(choses[0][1] if vase else [chose for chose, _ in choses]):
            cible = sur_le_mizbeach(X_AU_FEU[k] + (0.7 if rang else -0.4), GEDOLA[2] + 1.9 + 0.8 * rang + 0.5 * (k % 3), 1.35)
            arrivee = lance_au_feu.s_arrete(Matrix.Translation(cible) @ Matrix.Rotation(0.9 * (k + rang), 4, "Z") @ Matrix.Rotation(0.5, 4, "X"), avoda.sol)
            lance_au_feu.jete_en(arrivee, lance, vol=0.72, hauteur=0.45)
        cohen.attend(duree=0.4).va([(X_AU_FEU[k] - 1.0, -17.4), (-38.6, -18.4), *redescendre(k)]).se_retire()
