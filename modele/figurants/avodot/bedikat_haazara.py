"""La dalle des clefs, le guichet, deux torches, deux groupes qui font le tour de l'Azara, « הַכֹּל שָׁלוֹם », et les 'havitin (Middot 1:9 ; Tamid 1:3 ; Rambam Beit HaBe'hira 8:11)."""
import math

from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA
from blockout.primitives.parametres import Z_EZI

from ..du_decor import PieceDuDecor
from ..gestes_de_service import compter_du_doigt, dans_la_main, eclairer, lever_la_main, montee, montrer_a, petrir, porter_de, porter_un_manche, repere_du_manche, suivre_de
from ..kelim import MARBRE, RAYON_DE_L_AVOUKA, avouka_allumee, bor_hamaftechot, halla_crue, maftechot
from ..matieres import bois
from ..partition import Prise
from .portes_du_moked import MILIEU_DU_GUICHET, guichet_de_l_azara

# lishkot.py : TAVLA_X, TAVLA_Y ; elle se lève par le couchant, sur son bord du levant.
TAVLA, DEMI_TAVLA = (-17.0, 76.5), 0.5
ALLURE_DE_L_INSPECTION = 1.75
# « דֶּרֶךְ הַמִּזְרָח… דֶּרֶךְ הַמַּעֲרָב » : sous les portiques, jusqu'à la chambre des 'havitin, au sud de Nikanor.
PAR_L_OUEST = [(-24.0, 50.6), (-60.0, 50.2), (-120.0, 50.2), (-176.0, 50.0), (-181.0, 44.0), (-181.0, 0.0), (-181.0, -46.0), (-176.0, -50.4), (-120.0, -50.4), (-66.0, -51.6), (-54.0, -56.0),
               (-30.0, -56.0), (-19.0, -50.0), (-15.6, -40.0)]
RENCONTRE_NORD, RENCONTRE_SUD = ((-14.9, -9.6), (-16.3, -8.4), (-14.9, -7.0)), ((-15.2, -14.3), (-16.5, -12.9), (-15.1, -16.0))
# Ce que ceux du levant regardent en passant : où ils s'arrêtent, et ce qu'ils éclairent, en amot.
LE_LONG_DES_TABLES, LE_LONG_DU_DOUKHAN = (-46.6, -39.1, -31.9, -24.4), (27.0, 15.0, 4.6)
ENTRE_EUX = 1.95
VERS_LE_LEVANT = (-18.6, 46.6)
TABLE_DES_HAVITIN, FOYER_DES_HAVITIN = (-1.75, -12.4, Z_EZI + 1.55), (-1.6, -16.5, Z_EZI + 1.45)


def bedikat_haazara(avoda):
    memouneh = avoda.joueur("memouneh", (-18.2, TAVLA[1], 0.0), 0.0)
    levant = [avoda.joueur(nom, (*ou, 0.0), 270.0) for nom, ou in (("avouka_est", (-16.7, 69.2)), ("bodek_est", (-17.4, 71.2)))]
    couchant = [avoda.joueur(nom, (*ou, 0.0), 270.0) for nom, ou in (("avouka_ouest", (-15.4, 71.0)), ("bodek_ouest_1", (-14.9, 73.4)), ("bodek_ouest_2", (-14.9, 76.4)))]
    for porteur, nom in ((levant[0], "avouka_1"), (couchant[0], "avouka_2")):
        avoda.chose_tenue(nom, avouka_allumee, porteur, repere_du_manche(RAYON_DE_L_AVOUKA))
        porteur.tient(porter_un_manche(RAYON_DE_L_AVOUKA, Vector((-0.10, -0.40, 0.90))))
    guichet = guichet_de_l_azara(avoda)
    _prendre_les_clefs(avoda, memouneh)
    sortie = _ouvrir_le_guichet(avoda, memouneh, guichet)
    _passer(sortie, levant, couchant)

    avoda.etape(sortie + 5.0, "Tamid 1:3", acteur=levant[0], fr="Deux torches, deux groupes : les uns par l'est, sous les portiques, les autres par l'ouest. Ils vérifient en marchant que chaque ustensile est à sa place.",
                en="Two torches, two groups: some go by the east, under the porticoes, the others by the west. As they walk they check that every vessel is in its place.",
                he="וּשְׁתֵּי אֲבוּקוֹת שֶׁל אוּר בְּיָדָם. וְנֶחְלְקוּ לִשְׁתֵּי כִתּוֹת: אֵלּוּ הוֹלְכִים בָּאַכְסַדְרָא דֶּרֶךְ הַמִּזְרָח, וְאֵלּוּ הוֹלְכִים בָּאַכְסַדְרָא דֶּרֶךְ הַמַּעֲרָב. הָיוּ בוֹדְקִין וְהוֹלְכִין.")
    for k, cohen in enumerate(couchant):
        cohen.va([*PAR_L_OUEST, (-15.4 - 0.9 * k, -24.0), RENCONTRE_SUD[k]], allure=ALLURE_DE_L_INSPECTION).se_tourne(90.0)
    arrivee = max(c.t for c in couchant)
    _inspecter_au_levant((memouneh, *levant))
    avoda.etape(arrivee - 3.0, "Tamid 1:3", acteur=levant[0], fr="Ils se rejoignent au lieu de ceux qui font les 'havitin : « Shalom ? — Tout est shalom ! »",
                en="They meet at the place of those who make the chavitin: “Shalom? — All is shalom!”",
                he="הִגִּיעוּ אֵלּוּ וָאֵלּוּ, אָמְרוּ: שָׁלוֹם, הַכֹּל שָׁלוֹם!")
    salut = arrivee + 0.6
    for k, cohen in enumerate((memouneh, levant[1], couchant[1], couchant[2])):
        cohen.attend(jusqu_a=max(cohen.t, salut + 0.35 * k)).fait(3.0, lever_la_main)
    _mettre_a_l_ouvrage(avoda, memouneh)
    for k, cohen in enumerate((*levant, *couchant)):
        cohen.attend(jusqu_a=max(cohen.t, memouneh.t + 2.0 + 0.5 * k)).va([(cohen.ici.x / AMA - 6.0, cohen.ici.y / AMA)]).se_retire()


def _prendre_les_clefs(avoda, memouneh):
    gond = Vector((TAVLA[0] + DEMI_TAVLA, TAVLA[1], 0.0))
    dalle = avoda.emprunte("tavla", PieceDuDecor(("Beit_HaMoked_tavla",), gond).teinte(MARBRE, bois), Matrix.Translation(gond * AMA))
    avoda.chose("bor", bor_hamaftechot, Matrix.Translation(Vector((*TAVLA, 0.0)) * AMA))
    avoda.etape(0.0, "Middot 1:9", acteur=memouneh, fr="Au milieu du Beit HaMoked, une dalle de marbre d'une ama, et son anneau : dessous pend la chaîne où sont les clefs de l'Azara.",
                en="In the Beit HaMoked, a marble slab one amah square, with its ring: beneath it hangs the chain that holds the keys of the Azara.",
                he="וּמָקוֹם הָיָה שָׁם אַמָּה עַל אַמָּה, וְטַבְלָא שֶׁל שַׁיִשׁ וְטַבַּעַת הָיְתָה קְבוּעָה בָהּ, וְשַׁלְשֶׁלֶת שֶׁהַמַּפְתְּחוֹת הָיוּ תְלוּיוֹת בָּהּ.")
    debut, duree = memouneh.t + 0.3, 6.4

    def leve(t):
        u = (t - debut) / duree
        return montee(u, 0.20, 0.40) * (1.0 - montee(u, 0.68, 0.86))

    def matrice(t):
        return Matrix.Translation(gond * AMA) @ Matrix.Rotation(math.radians(62.0) * leve(t), 4, "Y")
    dalle.prises.append(Prise(debut, matrice))
    anneau = lambda t: matrice(t) @ Vector((-DEMI_TAVLA * AMA, 0.0, 0.07))
    fond = Vector((TAVLA[0] - 0.1, TAVLA[1], 0.05)) * AMA
    au_dessus = lambda t: fond + Vector((-0.10, -0.06, 0.24)) * (1.0 - montee((t - debut) / duree, 0.40, 0.50) * (1.0 - montee((t - debut) / duree, 0.56, 0.66)))
    clefs = avoda.chose("maftechot", maftechot, Matrix.Translation(fond)).visible(False).visible(True, debut + 0.45 * duree)
    clefs.tenu(memouneh, dans_la_main("r"), des=debut + 0.54 * duree, ecart=0.20)
    memouneh.attend(jusqu_a=debut).fait(duree, suivre_de({"l": anneau, "r": au_dessus}, au_plus_loin=debut + 0.53 * duree))


def _ouvrir_le_guichet(avoda, memouneh, guichet):
    memouneh.tient(porter_de(("r",))).va([(-19.1, 75.6), (-19.2, 71.6), (-21.0, 66.0), (-20.9, 61.5), (MILIEU_DU_GUICHET + 0.1, 59.4)]).se_tourne(270.0)
    avoda.etape(memouneh.t - 6.0, "Tamid 1:3", acteur=memouneh, fr="Il prend la clef et ouvre le guichet, la petite porte dans le grand vantail ; il passe du Beit HaMoked à l'Azara, et ils entrent après lui.",
                en="He takes the key and opens the wicket, the small door within the great one; he passes from the Beit HaMoked to the Azara, and they enter after him.",
                he="נָטַל אֶת הַמַּפְתֵּחַ וּפָתַח אֶת הַפִּשְׁפָּשׁ, וְנִכְנַס מִבֵּית הַמּוֹקֵד לָעֲזָרָה, וְנִכְנְסוּ אַחֲרָיו.")
    serrure = guichet.anneau_a(memouneh.t)
    memouneh.fait(2.6, suivre_de({"r": lambda t: serrure}))
    guichet.mene_par(memouneh.tient(None), 3.2, 0.0, 1.0, main="r")
    sortie = memouneh.t
    memouneh.tient(porter_de(("r",))).va([(-19.0, 59.6), (MILIEU_DU_GUICHET, 58.4), (MILIEU_DU_GUICHET, 54.4), (-20.6, 51.2)])
    return sortie


# Le dernier au couchant part de derrière la margelle : tout droit, il l'enjamberait.
LE_COIN_DU_FOYER = (-14.6, 72.6)
ATTENTE_AU_GUICHET = ((-18.0, 61.8), (-16.2, 62.6), (-18.6, 64.4), (-16.8, 65.2), (-19.2, 67.0))


def _passer(sortie, levant, couchant):
    """L'un derrière l'autre : le guichet n'a que deux amot."""
    for k, cohen in enumerate((*levant, *couchant)):
        cohen.attend(jusqu_a=sortie - 9.5 + 0.8 * k).va([*([LE_COIN_DU_FOYER] if cohen is couchant[-1] else []), ATTENTE_AU_GUICHET[k]]).se_tourne(270.0)
        cohen.attend(jusqu_a=sortie + 2.2 + 1.5 * k).va([(MILIEU_DU_GUICHET, 60.6), (MILIEU_DU_GUICHET, 58.0), (MILIEU_DU_GUICHET, 54.4)])


def _inspecter_au_levant(groupe):
    """Toujours dans le même ordre : au bout des tables, celui qui était le plus à l'est tourne le premier vers le sud."""
    memouneh, porteur, bodek = groupe
    rangs = ((bodek, 1.0), (porteur, 0.0), (memouneh, -1.0))
    for x in LE_LONG_DES_TABLES:
        for cohen, rang in rangs:
            cohen.va([*([(-21.2, 47.6)] if x == LE_LONG_DES_TABLES[0] else []), (x + ENTRE_EUX * rang, 44.6)]).se_tourne(270.0)
        _regarder_de_pres(groupe, (x, 43.0, 1.6))
    for y in LE_LONG_DU_DOUKHAN:
        for cohen, rang in rangs:
            cohen.va([*([VERS_LE_LEVANT] if y == LE_LONG_DU_DOUKHAN[0] else []), (-15.4, y - ENTRE_EUX * rang)]).se_tourne(0.0)
        _regarder_de_pres(groupe, (-13.7, y, 0.8))
    for (cohen, _), ou in zip(rangs, RENCONTRE_NORD):
        cohen.va([ou]).se_tourne(270.0)


def _regarder_de_pres(groupe, objet):
    memouneh, porteur, bodek = groupe
    ensemble, cible = max(c.t for c in groupe) + 0.2, Vector(objet) * AMA
    for cohen in groupe:
        cohen.attend(jusqu_a=ensemble)
    porteur.fait(8.0, eclairer(cible))
    devant = {cohen: cible + (cohen.ici - porteur.ici).to_3d() for cohen in (bodek, memouneh)}
    bodek.fait(8.0, compter_du_doigt(devant[bodek]))
    memouneh.fait(3.4, montrer_a(-0.5)).attend(duree=0.6).fait(4.0, compter_du_doigt(devant[memouneh]))


def _mettre_a_l_ouvrage(avoda, memouneh):
    avoda.etape(memouneh.t + 1.0, "Tamid 1:3", fr="Et l'on met à l'ouvrage ceux qui font les 'havitin du Cohen Gadol : la pâte pétrie à l'huile, puis la poêle sur les braises.",
                en="And those who make the Cohen Gadol's chavitin are set to work: the dough kneaded with oil, then the pan on the coals.",
                he="הֶעֱמִידוּ עוֹשֵׂי חֲבִתִּים לַעֲשׂוֹת חֲבִתִּים.")
    memouneh.fait_en_se_tournant(2.6, 335.0, montrer_a(0.0))
    petrit = avoda.joueur("lash", (-7.2, -11.6, Z_EZI), 0.0).attend(jusqu_a=memouneh.t - 1.5).parait()
    cuit = avoda.joueur("ofeh", (-7.6, -13.4, Z_EZI), 0.0).attend(jusqu_a=memouneh.t - 0.8).parait()
    avoda.chose("bassek", halla_crue, Matrix.Translation(Vector(TABLE_DES_HAVITIN) * AMA))
    petrit.va([(-3.05, -12.4)]).se_tourne(0.0).fait(16.0, petrir(Vector(TABLE_DES_HAVITIN) * AMA))
    sur_la_poele = Vector(FOYER_DES_HAVITIN) * AMA
    cuit.va([(-4.6, -15.0), (-3.3, -16.5)]).se_tourne(0.0)
    cuit.fait(petrit.t - cuit.t, suivre_de({"r": lambda t: sur_la_poele + Vector((0.05 * math.cos(2.4 * t) - 0.12, 0.05 * math.sin(2.4 * t), 0.10))}))
