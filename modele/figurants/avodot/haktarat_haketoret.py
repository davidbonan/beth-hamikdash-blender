"""Au Heikhal : le teni et les deux dernières lampes, les braises sur l'autel d'or, puis tous se retirent, et la ketoret fume (Tamid 6:1-3 ; Rambam Temidin 3:3-9)."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA, Z_BAT

from ..gestes_de_service import (coupe_portee, d_aplomb, entre_les_mains, lever_le_doigt, porter_de, porter_devant, porter_la_coupe, porter_un_manche,
                                 poser_a_deux_mains, poser_de, prendre_a_deux_mains, prendre_de, prendre_un_manche, renverser, repere_de_la_pelle, se_prosterner,
                                 verser, verser_a_terre)
from ..gestes_du_heikhal import au_creux_des_paumes, egaliser, faire_fumer, paumes_ouvertes
from ..kelim import (DEMI_BAZIKH, DEMI_KAF, DEMI_TENI, MACHTA_D_OR, bazikh, couvercle_du_kaf, efer_dans_le_teni, gehalim, gehalim_en_tas, kaf, ketoret_dans_le_bazikh,
                     ketoret_dans_les_paumes, ketoret_sur_les_braises, pelle, teni)
from ..mise_en_scene import repere_vers
from ..partition import ECART_AU_LACHER
from ..ustensiles import RAYON_DU_MANCHE
from .dishun_hapnimi import AUTEL_D_OR, DEVANT_L_AUTEL_D_OR, HAUT_DE_L_AUTEL_D_OR, TENI, TENI_DU_DECOR
from .gehalim_umagrefa import DU_POING_A_L_OR, NORD, OUEST
from .haalaat_haevarim import laisser_sur_le_kevesh
from .hatavat_hanerot import KOUZ_DU_DECOR, LES_SIX, MONTER_A_LA_MENORA, NER_MAARAVI, SA_VOISINE, Hatava, pendu_d_une_main

PROSTERNATION = 9.0
SUR_L_AUTEL = Vector((*AUTEL_D_OR, HAUT_DE_L_AUTEL_D_OR)) * AMA


def haktarat_haketoret(avoda):
    avoda.efface(*TENI_DU_DECOR)
    avoda.efface(*KOUZ_DU_DECOR)
    laisser_sur_le_kevesh(avoda)
    libre = _reprendre_le_teni(avoda)
    _une_lampe(avoda)
    _la_ketoret(avoda, _braises(avoda, libre))


def ketoret_bein_haarbayim(avoda):
    """« קְטֹרֶת קוֹדֶמֶת לַנֵּרוֹת » (Pesa'him 59a) : l'après-midi, les lampes viennent après."""
    avoda.efface(*KOUZ_DU_DECOR)
    laisser_sur_le_kevesh(avoda, range(6, 9))
    avoda.etape(0.0, "Pesachim 59a", fr="L'après-midi aussi on fait fumer la ketoret ; elle passe avant les lampes.", en="In the afternoon too the ketoret is burned; it comes before the lamps.",
                he="קְטֹרֶת קוֹדֶמֶת לְנֵרוֹת.")
    _les_lampes_du_soir(avoda, _la_ketoret(avoda, _braises(avoda, 0.0)))


def _entre(j, retard, y):
    return j.attend(duree=retard).parait().va([(-73.0, y), (-93.0, 0.55 * y), (-98.0, 0.6 * y), (-106.0, y)])


def _se_prosterne(j, ou, poser=None, reprendre=None):
    """Ce qu'il tient, il le pose à sa droite, se prosterne et le reprend."""
    j.va([ou])
    if poser:
        j.se_tourne(90.0)
        poser()
    j.se_tourne(180.0).fait(PROSTERNATION, se_prosterner)
    if reprendre:
        j.se_tourne(90.0)
        reprendre()
    return j


def _sort(j, y):
    """« פּוֹרְשִׁין כָּל הָעָם מִן הַהֵיכָל וּמִבֵּין הָאוּלָם וְלַמִּזְבֵּחַ » (Rambam Temidin 3:3) : il va jusqu'au nord de l'autel."""
    return j.va([(-100.0, 0.5 * y), (-93.0, 0.5 * y), (-84.0, 1.0), (-76.0, 2.4), (-62.0, 4.0), (-55.5, 9.6), (-49.0, 11.0)], allure=1.5).se_retire()


def _reprendre_le_teni(avoda):
    zokhe = _entre(avoda.joueur("medashen_hamizbeach", (-55.6, 3.0, 0.0), 180.0), 0.0, 2.4)
    pose = Matrix.Translation(Vector(TENI) * AMA) @ Matrix.Rotation(-math.pi / 2.0, 4, "Z")
    panier, cendre = avoda.chose("teni", teni, pose), avoda.chose("efer", efer_dans_le_teni, pose)
    cendre.dans(panier)
    zokhe.va([(-112.0, 0.4), DEVANT_L_AUTEL_D_OR]).se_tourne(180.0)
    avoda.etape(0.0, "Tamid 6:1", fr="Ils montent les marches de l'Oulam ; ceux de l'autel d'or et de la Menora passent devant.",
                en="They go up the steps of the Oulam; those of the golden altar and the Menora go first.",
                he="הֵחֵלּוּ עוֹלִים בְּמַעֲלוֹת הָאוּלָם. מִי שֶׁזָּכוּ בְדִשּׁוּן מִזְבֵּחַ הַפְּנִימִי וְהַמְּנוֹרָה, הָיוּ מַקְדִּימִין לִפְנֵיהֶם.")
    avoda.etape(zokhe.t, "Tamid 6:1", acteur=zokhe, fr="Il prend le teni, se prosterne, et sort.", en="He takes the teni, bows down, and goes out.", he="נָטַל אֶת הַטֶּנִי, וְהִשְׁתַּחֲוָה, וְיָצָא.")
    main = G.HAUT * 0.10
    zokhe.fait(3.0, prendre_a_deux_mains(pose.translation + main, DEMI_TENI)).tient(porter_devant(DEMI_TENI))
    panier.tenu(zokhe, pendu_aux_mains(0.10), des=zokhe.t - 1.5)
    libre = zokhe.t
    a_cote = Vector((-110.4, 3.9, Z_BAT)) * AMA

    def poser():
        panier.pose_en(Matrix.Translation(a_cote), des=zokhe.t + 1.4)
        zokhe.fait(2.8, poser_a_deux_mains(a_cote + main, DEMI_TENI)).tient(None)

    def reprendre():
        panier.tenu(zokhe, pendu_aux_mains(0.10), des=zokhe.t + 1.4)
        zokhe.fait(2.8, prendre_a_deux_mains(a_cote + main, DEMI_TENI)).tient(porter_devant(DEMI_TENI))
    _sort(_se_prosterne(zokhe, (-110.4, 2.6), poser, reprendre), 1.0)
    return libre


def pendu_aux_mains(sous):
    """Tenu par les flancs, à `sous` m de son pied."""
    return lambda j, t, poses: entre_les_mains(j, t, poses) @ Matrix.Translation((0.0, 0.0, -sous))


def _reposer_les_deux(hatava, zokhe):
    """Le kouz et le flacon, à terre le temps de se prosterner."""
    ou = Vector((-111.4, -4.3, Z_BAT)) * AMA
    places = {"l": ou - Vector((0.18, 0.0, 0.0)), "r": ou + Vector((0.18, 0.0, 0.0))}
    vases = {"l": (hatava.kouz, pendu_d_une_main("l", 0.10), 0.10), "r": (hatava.pakh, pendu_d_une_main("r", 0.08), 0.08)}
    mains = {cote: place + G.HAUT * vases[cote][2] for cote, place in places.items()}

    def poser():
        for cote, (vase, _, _) in vases.items():
            vase.pose_en(Matrix.Translation(places[cote]), des=zokhe.t + 1.4)
        zokhe.fait(2.8, poser_de(mains)).tient(None)

    def reprendre():
        for vase, repere, _ in vases.values():
            vase.tenu(zokhe, repere, des=zokhe.t + 1.4)
        zokhe.fait(2.8, prendre_de(mains)).tient(porter_de("lr"))
    return poser, reprendre


def _une_lampe(avoda):
    zokhe = avoda.joueur("medashen_hamenora", (-55.6, -3.0, 0.0), 180.0)
    hatava = Hatava(avoda, zokhe, en_main="r")
    _entre(zokhe, 0.5, -2.4).va(MONTER_A_LA_MENORA)
    avoda.etape(zokhe.t, "Tamid 6:1", acteur=zokhe, fr="Des deux lampes qui restaient, il prépare l'une et laisse brûler l'occidentale : d'elle on allumera la Menora le soir.",
                en="Of the two remaining lamps he tends one and leaves the western one burning: from it the Menora is lit in the evening.",
                he="מְדַשֵּׁן אֶת הַמִּזְרָחִי, וּמַנִּיחַ אֶת הַמַּעֲרָבִי דּוֹלֵק, שֶׁמִּמֶּנּוּ הָיָה מַדְלִיק אֶת הַמְּנוֹרָה בֵּין הָעַרְבָּיִם.")
    hatava.preparer(((SA_VOISINE, NER_MAARAVI),))
    hatava.reprendre("lr")
    avoda.etape(zokhe.t, "Tamid 6:1", acteur=zokhe, fr="Il prend le kouz sur la deuxième marche, se prosterne et sort.", en="He takes the kuz from the second step, bows down and goes out.",
                he="נָטַל אֶת הַכּוּז מִמַּעֲלָה שְׁנִיָּה, וְהִשְׁתַּחֲוָה, וְיָצָא.")
    zokhe.va([(-121.6, -6.6)])
    _sort(_se_prosterne(zokhe, (-111.4, -5.5), *_reposer_les_deux(hatava, zokhe)), -3.8)


def _les_lampes_du_soir(avoda, libre):
    zokhe = avoda.joueur("medashen_hamenora", (-55.6, -3.0, 0.0), 180.0)
    avoda.nerot += [(0.0, rang, rang == NER_MAARAVI) for rang in range(7)]
    hatava = Hatava(avoda, zokhe)
    debut = libre - 14.0
    _entre(zokhe, debut, -2.4).va(MONTER_A_LA_MENORA)
    avoda.etape(max(zokhe.t, libre), "Rambam Temidin 3:12", acteur=zokhe, fr="Puis les lampes. De chacune des six éteintes il ôte la mèche consumée et l'huile qui reste, l'essuie, et y met mèche et huile neuves.",
                en="Then the lamps. From each of the six that went out he removes the spent wick and the leftover oil, wipes it, and puts in a new wick and new oil.",
                he="כָּל נֵר שֶׁכָּבָה מֵסִיר הַפְּתִילָה וְכָל הַשֶּׁמֶן שֶׁבַּנֵּר וּמְקַנְּחוֹ וְנוֹתֵן בּוֹ פְּתִילָה אַחֶרֶת וְשֶׁמֶן אַחֵר בְּמִדָּה.")
    hatava.preparer(LES_SIX)
    avoda.etape(hatava.allumage, "Tamid 6:1", acteur=zokhe, fr="De l'occidentale, restée allumée depuis le matin, il rallume la Menora pour la nuit.",
                en="From the western lamp, burning since morning, he lights the Menora for the night.", he="שֶׁמִּמֶּנּוּ הָיָה מַדְלִיק אֶת הַמְּנוֹרָה בֵּין הָעַרְבָּיִם.")
    hatava.reprendre("lr")
    zokhe.va([(-121.6, -6.6)])
    _sort(_se_prosterne(zokhe, (-111.4, -5.5), *_reposer_les_deux(hatava, zokhe)), -3.8)


def _braises(avoda, libre):
    """Rend l'heure où l'autel d'or se libère, et celle où le porteur de braises est sorti."""
    zokhe = avoda.joueur("zokhe_bamachta", (-55.6, 1.0, 0.0), 180.0)
    d_or = avoda.chose_tenue("machta", lambda: pelle(MACHTA_D_OR), zokhe, repere_de_la_pelle(RAYON_DU_MANCHE))
    braises = avoda.chose_tenue("gehalim", lambda: gehalim(MACHTA_D_OR), zokhe, repere_de_la_pelle(RAYON_DU_MANCHE))
    zokhe.tient(porter_un_manche(RAYON_DU_MANCHE))
    _entre(zokhe, min(3.0, libre), 0.8)
    zokhe.attend(jusqu_a=max(zokhe.t, libre + 1.5)).va([(-112.0, -0.4), DEVANT_L_AUTEL_D_OR]).se_tourne(180.0)
    avoda.etape(zokhe.t, "Tamid 6:2", acteur=zokhe, fr="Il entasse les braises sur l'autel d'or, et les étale du dos de la ma'hta.", en="He heaps the coals on the golden altar, and spreads them with the back of the machta.",
                he="צָבַר אֶת הַגֶּחָלִים עַל גַּבֵּי הַמִּזְבֵּחַ, וְרִדְּדָן בְּשׁוּלֵי הַמַּחְתָּה, וְהִשְׁתַּחֲוָה, וְיָצָא.")
    debut, poing = zokhe.t, SUR_L_AUTEL + G.HAUT * 0.06 - OUEST * DU_POING_A_L_OR
    for chose in (d_or, braises):
        chose.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE, renverser(debut, 4.6)))
    zokhe.fait(4.6, verser_a_terre(RAYON_DU_MANCHE, poing))
    braises.visible(False, des=debut + 0.62 * 4.6)
    avoda.chose("gehalim_al_hamizbeach", gehalim_en_tas, Matrix.Translation(SUR_L_AUTEL)).visible(False).visible(True, des=debut + 0.58 * 4.6)
    d_or.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE))
    zokhe.fait(4.0, egaliser(RAYON_DU_MANCHE, poing + G.HAUT * 0.03))
    place_libre = zokhe.t
    couchee = Vector((-108.0, 0.6, Z_BAT)) * AMA + G.HAUT * 0.02

    def poser():
        d_or.pose_en(repere_vers(couchee, NORD, G.HAUT), des=zokhe.t + 1.4)
        zokhe.fait(2.8, prendre_un_manche(RAYON_DU_MANCHE, couchee, NORD)).tient(None)

    def reprendre():
        d_or.tenu(zokhe, repere_de_la_pelle(RAYON_DU_MANCHE), des=zokhe.t + 1.4)
        zokhe.fait(2.8, prendre_un_manche(RAYON_DU_MANCHE, couchee, NORD)).tient(porter_un_manche(RAYON_DU_MANCHE))
    _sort(_se_prosterne(zokhe, (-108.0, -0.8), poser, reprendre), -3.2)
    return place_libre


# Le maktir et son ami face à face, le kaf à terre à côté d'eux.
MAKTIR, OHEV, OU_VA_LE_KAF, OU_VA_LE_COUVERCLE = (-114.6, 1.6), (-113.6, 3.4), (-113.6, 0.5), (-114.5, 0.0)
FACE_A_L_AMI = 61.0


def _la_ketoret(avoda, libre):
    """Rend l'heure où le maktir quitte le Heikhal."""
    maktir, ohev, memouneh = (avoda.joueur(nom, (-55.6, y, 0.0), 180.0) for nom, y in (("maktir", 4.4), ("ohev", 6.0), ("memouneh", 0.4)))
    vases = KeleiHaketoret(avoda, maktir)
    _entre(maktir, max(libre - 25.0, 4.0), 4.4)
    _entre(ohev, max(libre - 15.0, 5.5), 6.0)
    maktir.attend(jusqu_a=max(maktir.t, libre + 4.5)).va([MAKTIR]).se_tourne(312.0)
    vases.ouvrir()
    maktir.se_tourne(FACE_A_L_AMI)
    ohev.attend(jusqu_a=max(ohev.t, maktir.t - 4.5)).va([(-111.6, 3.9), OHEV]).se_tourne(FACE_A_L_AMI + 180.0)
    avoda.etape(maktir.t - 4.0, "Tamid 6:3", acteur=maktir, fr="Il tire le bazikh du kaf et le donne à son ami, qui lui verse la ketoret dans les paumes.",
                en="He takes the bazikh out of the kaf and gives it to his friend, who pours the ketoret into his palms.",
                he="הָיָה נוֹטֵל אֶת הַבָּזֵךְ מִתּוֹךְ הַכַּף, וְנוֹתְנוֹ לְאוֹהֲבוֹ אוֹ לִקְרוֹבוֹ.")
    vases.remettre_a(ohev)
    vases.verser_dans_les_paumes(ohev)

    avoda.etape(ohev.t, "Tamid 6:3", acteur=ohev, fr="« Prends garde de ne pas commencer devant toi, tu te brûlerais. » Puis il se prosterne et sort.", en="“Take care not to begin in front of you, lest you be burned.” Then he bows down and goes out.",
                he="וּמְלַמְּדִים אוֹתוֹ: הֱוֵי זָהִיר! שֶׁמָּא תַתְחִיל לְפָנֶיךָ, שֶׁלֹּא תִכָּוֶה.")
    maktir.attend(jusqu_a=ohev.t + 0.6).va([(-115.6, 0.9), DEVANT_L_AUTEL_D_OR]).se_tourne(180.0)
    _se_prosterne(ohev, (-109.2, 4.4), *vases.reposer_le_bazikh(ohev))
    ordre = ohev.t + 0.4
    _entre(memouneh, ordre - 25.6, 0.4).va([(-104.0, 2.6)]).se_tourne(190.0)
    memouneh.attend(jusqu_a=ordre - 1.0).fait(3.0, lever_le_doigt)
    avoda.etape(ordre - 1.0, "Rambam Temidin 3:9", acteur=memouneh, fr="Le memouneh lui dit : « Fais fumer ! » Et tous se retirent, du Heikhal et d'entre l'Oulam et l'autel.",
                en="The appointed one says to him: “Burn it!” And all withdraw, from the Heikhal and from between the Oulam and the altar.",
                he="אֵין הַמַּקְטִיר מַקְטִיר עַד שֶׁהַמְמֻנֶּה אוֹמֵר לוֹ הַקְטֵר. וְאַחַר שֶׁאוֹמֵר יִפְרְשׁוּ כָּל הָעָם וְיַקְטִיר הַמַּקְטִיר.")
    _sort(memouneh, 3.2)
    _sort(ohev.attend(duree=3.6), 3.2)
    # Nul autre que lui, « עַד שֶׁיֵּצֵא זֶה שֶׁהִקְטִיר » (Rambam Temidin 3:3).
    maktir.attend(jusqu_a=max(j.se_retire_a for j in avoda.joueurs if j.se_retire_a) + 0.5)
    avoda.etape(maktir.t, "Tamid 6:3", acteur=maktir, fr="Seul, il fait fumer la ketoret, de l'autre côté vers lui.", en="Alone, he burns the ketoret, from the far side toward himself.", he="פָּרְשׁוּ הָעָם, וְהִקְטִיר, וְהִשְׁתַּחֲוָה, וְיָצָא.")
    vases.faire_fumer()
    _se_prosterne(maktir, (-111.6, -1.4))
    vases.refermer()
    quitte = maktir.t
    _sort(maktir, 0.4)
    return quitte


class KeleiHaketoret:
    """Le kaf, son couvercle, le bazikh au-dedans et la ketoret : « וְהַבָּזֵךְ הָיָה בְתוֹכוֹ, מָלֵא וְגָדוּשׁ קְטֹרֶת » (Tamid 5:4)."""
    MAIN = G.HAUT * 0.05

    def __init__(self, avoda, maktir):
        self.avoda, self.maktir = avoda, maktir
        self.kaf = avoda.chose_tenue("kaf", kaf, maktir, pendu_aux_mains(0.05))
        self.couvercle = avoda.chose("kissoui", couvercle_du_kaf, Matrix.Identity(4)).dans(self.kaf)
        self.bazikh = avoda.chose("bazikh", bazikh, Matrix.Identity(4)).dans(self.kaf)
        self.ketoret = avoda.chose("ketoret", ketoret_dans_le_bazikh, Matrix.Identity(4)).dans(self.bazikh)
        self.a_terre, self.a_cote = (Vector((*ou, Z_BAT)) * AMA for ou in (OU_VA_LE_KAF, OU_VA_LE_COUVERCLE))
        maktir.tient(porter_devant(DEMI_KAF))

    def ouvrir(self):
        """Le kaf à terre, le couvercle à côté, le bazikh en main."""
        maktir, bord = self.maktir, G.HAUT * 0.155
        self.kaf.pose_en(Matrix.Translation(self.a_terre), des=maktir.t + 1.3)
        maktir.fait(2.6, poser_a_deux_mains(self.a_terre + self.MAIN, DEMI_KAF)).tient(None)
        tenu_par_le_bord = pendu_aux_mains(0.155)
        self.couvercle.tenu(maktir, tenu_par_le_bord, des=maktir.t + 1.2)
        maktir.fait(2.4, prendre_a_deux_mains(self.a_terre + bord, DEMI_KAF)).tient(porter_devant(DEMI_KAF)).se_tourne(268.0)
        self.couvercle.pose_en(Matrix.Translation(self.a_cote - G.HAUT * 0.11), des=maktir.t + 1.2)
        maktir.fait(2.4, poser_a_deux_mains(self.a_cote + G.HAUT * 0.045, DEMI_KAF)).tient(None).se_tourne(312.0)
        self.bazikh.tenu(maktir, pendu_aux_mains(0.04), des=maktir.t + 1.3)
        maktir.fait(2.6, prendre_a_deux_mains(self.a_terre + G.HAUT * 0.04, DEMI_BAZIKH)).tient(porter_devant(DEMI_BAZIKH))

    def remettre_a(self, ohev):
        """De ses mains à celles de son ami."""
        maktir, debut = self.maktir, max(self.maktir.t, ohev.t)
        maktir.attend(jusqu_a=debut + 1.5)
        entre_eux = self.bazikh.matrice_a(debut).translation + G.HAUT * 0.04
        ohev.attend(jusqu_a=debut).fait(3.0, prendre_a_deux_mains(entre_eux, DEMI_BAZIKH))
        self.bazikh.tenu(ohev, pendu_aux_mains(0.04), des=debut + 1.5)
        ohev.tient(porter_la_coupe).attend(duree=0.4)
        self.bazikh.tenu(ohev, _en_coupe_portee, des=ohev.t - 0.3, ecart=ECART_AU_LACHER)
        maktir.tient(paumes_ouvertes).attend(jusqu_a=ohev.t)

    def verser_dans_les_paumes(self, ohev):
        maktir, debut = self.maktir, ohev.t
        paumes = maktir.image(debut)[0] @ au_creux_des_paumes(maktir, debut, maktir.image(debut)[1]).translation
        geste, repere = verser(paumes, debut, 5.0)
        self.bazikh.tenu(ohev, repere)
        ohev.fait(5.0, geste)
        self.bazikh.tenu(ohev, _en_coupe_portee)
        self.ketoret.visible(False, des=debut + 2.9)
        self.poignee = self.avoda.chose_tenue("ketoret_behafnav", ketoret_dans_les_paumes, maktir, au_creux_des_paumes).visible(False).visible(True, des=debut + 2.4)

    def reposer_le_bazikh(self, ohev):
        ou = Vector((-109.2, 5.6, Z_BAT)) * AMA

        def poser():
            self.bazikh.tenu(ohev, pendu_aux_mains(0.04), ecart=ECART_AU_LACHER)
            self.bazikh.pose_en(Matrix.Translation(ou), des=ohev.t + 1.4)
            ohev.fait(2.8, poser_a_deux_mains(ou + G.HAUT * 0.04, DEMI_BAZIKH)).tient(None)

        def reprendre():
            self.bazikh.tenu(ohev, pendu_aux_mains(0.04), des=ohev.t + 1.4)
            ohev.fait(2.8, prendre_a_deux_mains(ou + G.HAUT * 0.04, DEMI_BAZIKH)).tient(porter_devant(DEMI_BAZIKH))
        return poser, reprendre

    def faire_fumer(self):
        maktir, debut = self.maktir, self.maktir.t
        maktir.fait(9.0, faire_fumer(SUR_L_AUTEL + G.HAUT * 0.04)).tient(None)
        self.poignee.visible(False, des=debut + 0.74 * 9.0)
        self.avoda.chose("ketoret_al_hagehalim", ketoret_sur_les_braises, Matrix.Translation(SUR_L_AUTEL + G.HAUT * 0.036)).visible(False).visible(True, des=debut + 0.52 * 9.0)

    def refermer(self):
        """« וְכַף וְכִסּוּיָהּ בְּיַד אֶחָד » (Tamid 7:2) : il les emporte."""
        maktir = self.maktir.va([(-113.6, -0.75)]).se_tourne(140.0)
        self.couvercle.tenu(maktir, pendu_aux_mains(0.155), des=maktir.t + 1.2)
        maktir.fait(2.4, prendre_a_deux_mains(self.a_cote + G.HAUT * 0.045, DEMI_KAF)).tient(porter_devant(DEMI_KAF)).se_tourne(90.0)
        self.couvercle.pose_en(Matrix.Translation(self.a_terre), des=maktir.t + 1.2)
        maktir.fait(2.4, poser_a_deux_mains(self.a_terre + G.HAUT * 0.155, DEMI_KAF)).tient(None)
        for chose in (self.kaf, self.couvercle):
            chose.tenu(maktir, pendu_aux_mains(0.05), des=maktir.t + 1.3)
        maktir.fait(2.6, prendre_a_deux_mains(self.a_terre + self.MAIN, DEMI_KAF)).tient(porter_devant(DEMI_KAF))


def _en_coupe_portee(j, t, poses):
    return d_aplomb(coupe_portee(j, poses))
