"""« שְׁתֵּי מַתָּנוֹת שֶׁהֵן אַרְבַּע » : le sang au coin nord-est, puis au sud-ouest, et le reste sur le yessod du sud (Tamid 4:1)."""
import math

from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA
from blockout.cotes_du_mizbeach import CORPS, MX0, MY0, RETRAIT_MIZBEACH, Z_SIKRA

from ..gestes_de_service import JetDeSang, coupe_portee, d_aplomb, porter_la_coupe, verser
from ..kelim import dam_dans_la_coupe, filet_de_dam, jet_de_dam, mizrak_d_or, tache_de_dam
from .lieux import KIYOR, a_terre

# Sous le fil rouge, une demi-ama plus bas : « וְחוּט שֶׁל סִקְרָא חוֹגְרוֹ בָאֶמְצַע לְהַבְדִּיל » (Middot 3:1).
HAUTEUR_DU_SANG = Z_SIKRA - 1.4
JET, VOL = 3.2, 0.40


def _coin(x, y, tourne):
    return Matrix.Translation(Vector((x, y, HAUTEUR_DU_SANG)) * AMA) @ Matrix.Rotation(math.radians(tourne), 4, "Z")


def _en_marche(j, t, poses):
    return d_aplomb(coupe_portee(j, poses))


def zerika(avoda):
    zorek = avoda.joueur("zorek", (-51.0, 11.0, 0.0), 0.0)
    mizrak = avoda.chose_tenue("mizrak", mizrak_d_or, zorek, _en_marche)
    dam = avoda.chose("dam", dam_dans_la_coupe, Matrix.Identity(4))
    dam.dans(mizrak)
    deux_matanot(avoda, zorek.tient(porter_la_coupe), mizrak, dam)


def deux_matanot(avoda, zorek, mizrak, dam):
    """Du lieu de la réception aux deux coins, puis au yessod."""
    part_vers_l_autel = zorek.t

    def donner(rang, coin):
        jet = JetDeSang(zorek.t, JET)
        mizrak.tenu(zorek, jet.repere)
        zorek.fait(JET, jet.geste)
        mizrak.tenu(zorek, _en_marche)
        part = jet.debut + JET * JetDeSang.PART
        gerbe = avoda.chose(f"jet_{rang}", jet_de_dam, Matrix.Identity(4))
        bouche = mizrak.matrice_a(part) @ Vector((0.0, 0.0, 0.08))
        vol = (coin.translation - bouche).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4()
        lache, arrive = Matrix.Translation(bouche) @ vol, Matrix.Translation(coin.translation) @ vol
        gerbe.prises[0] = gerbe.prises[0]._replace(matrice=lambda t: lache)
        gerbe.jete_en(arrive, part, vol=VOL, hauteur=0.06)
        gerbe.visible(False).visible(True, part).visible(False, part + VOL)
        avoda.chose(f"tache_{rang}", tache_de_dam, coin).visible(False).visible(True, part + VOL)

    zorek.va([(-24.0, 10.6), (-19.6, 9.4)]).se_tourne(225.0)
    avoda.etape(part_vers_l_autel, "Tamid 4:1", fr="Celui qui a reçu le sang va au coin nord-est de l'autel.", en="The receiver goes to the north-east corner of the altar.",
                he="קִבֵּל הַמְקַבֵּל, בָּא לוֹ לְקֶרֶן מִזְרָחִית צְפוֹנִית.")
    avoda.etape(zorek.t, "Tamid 4:1", fr="Il donne à l'est et au nord, sur l'angle.",
                en="He casts it east and north, on the angle.", he="וְנוֹתֵן מִזְרָחָה צָפוֹנָה.")
    donner(1, _coin(CORPS[1], CORPS[3], 0.0))
    retour = zorek.t
    zorek.va([(-24.0, 10.8), (-46.0, 10.8), (-54.6, 10.4), (-56.0, 7.6), (-55.6, KIYOR[1]), (-55.6, -22.0), (-56.3, -27.3)]).se_tourne(45.0)
    avoda.etape(retour, "Tamid 4:1", fr="De là, au coin sud-ouest : il donne à l'ouest et au sud.",
                en="From there to the south-west corner: he casts it west and south.", he="מַעֲרָבִית דְּרוֹמִית, וְנוֹתֵן מַעֲרָבָה דָּרוֹמָה.")
    donner(2, _coin(CORPS[0], CORPS[2], 180.0))
    # « וְאוֹכֵל בַּדָּרוֹם אַמָּה אַחַת » (Middot 3:1) : au sud, le yessod n'a qu'une ama, à cet angle.
    yessod = a_terre(MX0 + 0.5, MY0 + 0.45, RETRAIT_MIZBEACH)
    zorek.va([(-55.0, -25.3)]).se_tourne(27.0)
    avoda.etape(zorek.t, "Tamid 4:1", fr="Le reste du sang, il le verse sur le yessod du sud.", en="The rest of the blood he pours on the southern base.",
                he="שְׁיָרֵי הַדָּם הָיָה שׁוֹפֵךְ עַל יְסוֹד דְּרוֹמִי.")
    debut, duree = zorek.t, 6.0
    geste, repere = verser(yessod, debut, duree)
    mizrak.tenu(zorek, repere)
    zorek.fait(duree, geste)
    mizrak.tenu(zorek, _en_marche)
    dam.visible(False, debut + 0.60 * duree)
    coulee = avoda.chose("coulee", lambda: filet_de_dam(0.20), Matrix.Translation(yessod + Vector((0.0, 0.0, 0.20))))
    coulee.visible(False).visible(True, debut + 0.45 * duree).visible(False, debut + 0.72 * duree)
    zorek.va([(-55.6, -21.0), (-55.0, -18.0)])
