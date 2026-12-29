"""« הָיָה מַפְשִׁיט וְיוֹרֵד » : l'agneau pendu au crochet, dépecé, découpé, chaque membre à qui l'a gagné, et les kravayim rincés (Tamid 3:5, 4:2-3)."""
from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA

from ..evarim import DECOUPE, KRAAYIM, OU_COUPER, PORTEURS, TOISONS, bazikh_d_argent, kraayim, kravayim, morceau, peder, pendu_au_crochet, pose_du_pendu
from ..gestes_de_service import (couteau_en_main, dans_la_main, ecorcher, entre_les_mains, porter_de, porter_devant, poser_a_deux_mains, prendre_a_deux_mains,
                                 prendre_de, remettre, repere_du_manche, rincer, trancher)
from ..kelim import couteau
from ..partition import ECART_AU_LACHER
from ..shechita import RAYON_DU_MANCHE_DE_SAKIN
from .lieux import a_terre

# Un des huit piliers nains et son crochet du milieu (Middot 3:5 ; azara.py).
CROCHET = (-31.7, 53.2, 3.6)
# Celui qui découpe à l'ouest de la bête, celui qui reçoit à l'est, le suivant derrière lui.
QUI_DECOUPE, QUI_RECOIT, LE_SUIVANT = (-32.4, 52.0), (-30.85, 52.0), (-28.3, 51.2)
RANG = lambda k: (-21.4 - 1.9 * k, 47.0)
LE_SIXIEME = 5
# « עַל שֻׁלְחָנוֹת שֶׁל שַׁיִשׁ שֶׁבֵּין הָעַמּוּדִים » (Tamid 4:2) : azara.py les dresse au sud des piliers.
TABLE_DE_MARBRE = (-36.0, 43.1, 1.5)
DEMI_BAZIKH = 0.13


def hefshet_venitouach(avoda):
    avoda.recul = 4.4
    pendu = pendu_au_crochet(Vector(CROCHET) * AMA)
    menateach = avoda.joueur("menateach", (*QUI_DECOUPE, 0.0), 66.0)
    avoda.chose_tenue("sakin", couteau, menateach, repere_du_manche(RAYON_DU_MANCHE_DE_SAKIN))
    menateach.tient(couteau_en_main)
    zokhim = [avoda.joueur(f"zokhe_{k + 1}", (*RANG(k), 0.0), 100.0) for k in range(6)]
    decoupe = Decoupe(avoda, menateach, zokhim, pendu)

    avoda.etape(0.0, "Tamid 4:2", fr="Pendu par le jarret, l'os intact. Il le dépouille en descendant, jusqu'à la poitrine.",
                en="Hung by the hock, no bone broken. He flays it downward, until he reaches the breast.",
                he="לֹא הָיָה שׁוֹבֵר בּוֹ אֶת הָרֶגֶל, אֶלָּא נוֹקְבוֹ מִתּוֹךְ עַרְכּוּבוֹ, וְתוֹלֶה בּוֹ. הָיָה מַפְשִׁיט וְיוֹרֵד, עַד שֶׁהוּא מַגִּיעַ לֶחָזֶה.")
    decoupe.ecorcher("toison_du_haut", (0.05, 0.0, 0.30), (0.42, 0.0, 0.30), 8.0)

    avoda.etape(menateach.t, "Tamid 4:2", fr="Il coupe la tête, puis le bas des pattes : à ceux qui les ont gagnés.", en="He cuts off the head, then the shins: to those who won them.",
                he="הִגִּיעַ לֶחָזֶה, חָתַךְ אֶת הָרֹאשׁ, וּנְתָנוֹ לְמִי שֶׁזָּכָה בוֹ; חָתַךְ אֶת הַכְּרָעַיִם, וּנְתָנָן לְמִי שֶׁזָּכָה בָהֶן.")
    decoupe.donner(0, "r")
    decoupe.donner_au_bazikh(kraayim, KRAAYIM, -0.09)

    avoda.etape(menateach.t, "Tamid 4:2", fr="Il achève la peau, fend le cœur et en sort le sang.", en="He finishes the flaying, tears the heart and draws out its blood.",
                he="מֵרַק אֶת הַהֶפְשֵׁט. קָרַע אֶת הַלֵּב, וְהוֹצִיא אֶת דָּמוֹ.")
    decoupe.ecorcher("toison_du_bas", (0.46, 0.0, 0.30), (0.78, 0.0, 0.30), 6.0)
    menateach.fait(3.0, trancher(pendu @ Vector((0.62, 0.0, 0.42))))

    avoda.etape(menateach.t, "Tamid 4:2", fr="Les deux pattes avant, puis la patte droite, qui va avec la tête.", en="The two forelegs, then the right leg, which goes with the head.",
                he="חָתַךְ אֶת הַיָּדַיִם, וּנְתָנָן לְמִי שֶׁזָּכָה בָהֶן; עָלָה לָרֶגֶל הַיְמָנִית, חֲתָכָהּ, וּנְתָנָהּ לְמִי שֶׁזָּכָה בָהּ.")
    decoupe.donner(1, "rl")
    decoupe.donner(0, "l", reste=True)
    avoda.etape(menateach.t, "Tamid 4:2", fr="Il l'ouvre, prend la graisse et la met sur la tête, là où l'on a égorgé ; puis les kravayim, à qui les rincera.",
                en="He opens it, takes the fat and sets it on the head, over the place of slaughter; then the innards, to the one who will rinse them.",
                he="קְרָעוֹ, וְנִמְצָא כֻלּוֹ גָּלוּי לְפָנָיו. נָטַל אֶת הַפֶּדֶר, וּנְתָנוֹ עַל בֵּית שְׁחִיטַת הָרֹאשׁ מִלְמַעְלָן. נָטַל אֶת הַקְּרָבַיִם, וּנְתָנָן לְמִי שֶׁזָּכָה בָהֶם לַהֲדִיחָן.")
    decoupe.mettre_le_peder()
    decoupe.donner_au_bazikh(kravayim, (), 0.0)

    avoda.etape(menateach.t, "Tamid 4:3", fr="La poitrine, puis le flanc droit, le foie avec lui.", en="The breast, then the right flank, the liver with it.",
                he="נָקַב אֶת הֶחָזֶה, וּנְתָנוֹ לְמִי שֶׁזָּכָה בוֹ. עָלָה לַדֹּפֶן הַיְמָנִית, חֲתָכָהּ, וּנְתָנָהּ לְמִי שֶׁזָּכָה בָהּ, וְהַכָּבֵד תְּלוּיָה בָהּ.")
    decoupe.donner(3, "r")
    decoupe.donner(4, "r")
    rincage = _rincer_les_kravayim(avoda, zokhim[LE_SIXIEME], decoupe)
    avoda.etape(max(menateach.t, rincage), "Tamid 4:2", acteur=zokhim[LE_SIXIEME], fr="On rince les intestins trois fois au moins, sur une table de marbre ; la panse, au Beit HaMedi'hin.",
                en="The intestines are rinsed at least three times, on a marble table; the stomach, in the rinsing chamber.",
                he="וְהַכָּרֵס מְדִיחִין אוֹתָהּ בְּבֵית מְדִיחִין. וְהַקְּרָבַיִם מְדִיחִין אוֹתָן שְׁלֹשָׁה פְעָמִים בְּמֻעָטָהּ, עַל שֻׁלְחָנוֹת שֶׁל שַׁיִשׁ שֶׁבֵּין הָעַמּוּדִים.")
    gorge = menateach.t
    decoupe.donner(3, "l")
    decoupe.donner(4, "l")
    avoda.etape(max(gorge, rincage + 7.0), "Tamid 4:3", fr="La gorge, puis le flanc gauche avec l'échine.", en="The neck, then the left flank with the spine.",
                he="בָּא לוֹ לַגֵּרָה. בָּא לוֹ לַדֹּפֶן הַשְּׂמָאלִית. חֲתָכָהּ, וּנְתָנָהּ לְמִי שֶׁזָּכָה בָהּ, וְהַשִּׁדְרָה עִמָּהּ.")
    avoda.etape(menateach.t, "Tamid 4:3", fr="La queue et les deux reins ; et la patte gauche, la dernière.", en="The tail and the two kidneys; and the left leg, the last.",
                he="בָּא לוֹ לָעֹקֶץ, חוֹתְכוֹ, וּנְתָנוֹ לְמִי שֶׁזָּכָה בוֹ. נָטַל רֶגֶל הַשְּׂמָאלִית, וּנְתָנָהּ לְמִי שֶׁזָּכָה בָהּ.")
    decoupe.donner(2, "r", reste=True)
    decoupe.donner(2, "l")
    fin = max(j.t for j in avoda.joueurs)
    avoda.etape(fin - 1.0, "Tamid 4:3", fr="Ils se tiennent en rang, les membres à la main.", en="They stand in a row, the limbs in their hands.",
                he="נִמְצְאוּ כֻלָּן עוֹמְדִין בְּשׁוּרָה, וְהָאֵבָרִים בְּיָדָם.")
    for j in avoda.joueurs:
        j.attend(jusqu_a=fin + 3.5)


class Decoupe:
    """La bête au crochet, et ceux qui viennent tour à tour recevoir leur part, dans l'ordre de la Mishna."""

    def __init__(self, avoda, menateach, zokhim, pendu):
        self.avoda, self.menateach, self.zokhim, self.pendu = avoda, menateach, zokhim, pendu
        self.place_libre, self.suivant_libre = 0.0, 0.0
        self.en_place, self.mains = None, {k: "" for k in range(len(zokhim))}
        self.peaux = {nom: avoda.chose(nom, construire, pendu) for nom, construire in TOISONS.items()}
        self.morceaux = {nom: avoda.chose(nom, morceau(nom), pose_du_pendu(nom, pendu)) for nom in (*DECOUPE, *KRAAYIM)}
        for nom, dessous in ((n, x) for n, x in self.morceaux.items() if n != "rosh"):
            dessous.visible(nom in KRAAYIM)
        self.bazikh = avoda.chose_tenue("bazikh_hakravayim", bazikh_d_argent, zokhim[LE_SIXIEME], entre_les_mains)
        zokhim[LE_SIXIEME].tient(porter_devant(DEMI_BAZIKH))
        self.kravayim = None

    def ecorcher(self, nom, haut, bas, duree):
        self.menateach.attend(duree=0.4).fait(duree, ecorcher(self.pendu @ Vector(haut), self.pendu @ Vector(bas), 4))
        self.peaux[nom].visible(True).visible(False, self.menateach.t)
        sous_elle = {"toison_du_haut": ("regel_yamin", "regel_smol", "oketz", "dofen_yamin", "dofen_smol"), "toison_du_bas": ("yad_yamin", "yad_smol", "haze", "gera")}
        for morceau_ in sous_elle[nom]:
            self.morceaux[morceau_].visible(False).visible(True, self.menateach.t - 0.5 * duree)

    def approcher(self, k):
        """Il passe par la place du suivant, puis vient à celle qui reçoit dès qu'elle se libère."""
        zokhe = self.zokhim[k]
        if self.en_place is zokhe:
            return zokhe
        if self.en_place:
            self.renvoyer()
        trajet = (Vector(LE_SUIVANT) - Vector(RANG(k))).length * AMA / 1.25 + 2.0
        zokhe.attend(jusqu_a=max(zokhe.t, self.suivant_libre + 0.6, self.place_libre - trajet)).va([(RANG(k)[0], 49.2), (RANG(k)[0] - 0.4, 50.4), LE_SUIVANT]).se_tourne(180.0)
        zokhe.attend(jusqu_a=max(zokhe.t, self.place_libre - 0.4))
        self.suivant_libre = zokhe.t
        self.en_place = zokhe.va([QUI_RECOIT]).se_tourne(165.0 if k == LE_SIXIEME else 118.0)
        return zokhe

    def renvoyer(self):
        zokhe, k = self.en_place, self.zokhim.index(self.en_place)
        self.place_libre, self.en_place = zokhe.t + 0.4, None
        if k == LE_SIXIEME and self.kravayim:
            return
        zokhe.va([(-30.6, 49.0), (RANG(k)[0] - 1.6, 48.7), RANG(k)]).se_tourne(100.0)

    def donner(self, k, mains, reste=False):
        """« חֲתָכָהּ, וּנְתָנָהּ לְמִי שֶׁזָּכָה בָהּ » : la lame passe, et celui qui l'a gagnée reçoit ce qu'elle détache."""
        zokhe = self.approcher(k)
        noms = {main: PORTEURS[k][main] for main in mains}
        cibles = {main: self.pendu @ self._centre(nom) for main, nom in noms.items()}
        debut = max(self.menateach.t, zokhe.t - 0.4)
        self.menateach.attend(jusqu_a=debut).fait(3.0, trancher(self.pendu @ Vector(OU_COUPER[noms[mains[0]]])))
        deja, self.mains[k] = self.mains[k], self.mains[k] + mains
        prise = debut + 2.9
        zokhe.attend(jusqu_a=prise - 1.4).fait(2.8, prendre_de(cibles, deja)).tient(porter_de(self.mains[k]))
        for main, nom in noms.items():
            self.morceaux[nom].tenu(zokhe, dans_la_main(main), des=prise)
        if not reste:
            self.renvoyer()

    def donner_au_bazikh(self, forme, coupes, descendu):
        """Ce qui n'a pas de main à lui : la gauche le détache et le met dans le bazikh, à `descendu` m du bord."""
        zokhe = self.approcher(LE_SIXIEME)
        self.menateach.attend(jusqu_a=max(self.menateach.t, zokhe.t - 0.4))
        ou = self.pendu @ (self._centre("kraa_smol") if coupes else Vector((0.40, 0.0, 0.36)))
        debut, duree = self.menateach.t, 4.4
        dedans = lambda t: self.bazikh.matrice_a(t) @ Vector((0.0, 0.0, 0.14))
        self.menateach.fait(duree, remettre(ou, dedans))
        chose = self.avoda.chose(forme.__name__, forme, Matrix.Translation(ou + Vector((0.0, 0.0, descendu - 0.14)))).visible(False).visible(True, debut + 0.30 * duree)
        for nom in coupes:
            self.morceaux[nom].visible(False, debut + 0.30 * duree)
        sous_la_main = Matrix.Translation((0.0, 0.0, descendu - 0.14))
        chose.tenu(self.menateach, lambda j, t, poses: dans_la_main("l")(j, t, poses) @ sous_la_main, des=debut + 0.30 * duree, ecart=0.2)
        au_fond = Matrix.Translation((0.0, 0.0, descendu))
        chose.tenu(zokhe, lambda j, t, poses: entre_les_mains(j, t, poses) @ au_fond, des=debut + 0.70 * duree, ecart=0.2)
        if forme is kravayim:
            self.kravayim = chose
        else:
            self.kraayim = chose
        zokhe.attend(jusqu_a=self.menateach.t)
        self.renvoyer()

    def mettre_le_peder(self):
        """Sur la tête que tient le premier, resté là."""
        zokhe, tete = self.en_place.se_tourne(200.0), self.morceaux["rosh"]
        self.menateach.fait(3.0, trancher(self.pendu @ Vector((0.40, 0.0, 0.33))))
        debut, duree, ou = self.menateach.t, 4.4, self.pendu @ Vector((0.40, 0.0, 0.36))
        zokhe.attend(jusqu_a=debut + duree)
        self.menateach.fait(duree, remettre(ou, lambda t: tete.matrice_a(t).translation + Vector((0.0, 0.0, 0.20))))
        graisse = self.avoda.chose("peder", peder, Matrix.Translation(ou - Vector((0.0, 0.0, 0.16)))).visible(False).visible(True, debut + 0.30 * duree)
        graisse.tenu(self.menateach, lambda j, t, poses: dans_la_main("l")(j, t, poses) @ Matrix.Translation((0.0, 0.0, -0.16)), des=debut + 0.30 * duree, ecart=0.2)
        graisse.tenu(zokhe, lambda j, t, poses: dans_la_main("r")(j, t, poses), des=debut + 0.70 * duree, ecart=0.2)

    def _centre(self, nom):
        return self.pendu.inverted() @ self.morceaux[nom].prises[0].matrice(0.0).translation


def _rincer_les_kravayim(avoda, zokhe, decoupe):
    """« שְׁלֹשָׁה פְעָמִים בְּמֻעָטָהּ » : le bazikh posé, il les plonge et les relève trois fois. Rend l'heure du rinçage."""
    zokhe.va([(-31.0, 49.6), (-34.6, 48.8), (-35.6, 46.4), (TABLE_DE_MARBRE[0], 44.75)]).se_tourne(270.0)
    pose = a_terre(TABLE_DE_MARBRE[0], TABLE_DE_MARBRE[1] + 0.5, TABLE_DE_MARBRE[2])
    lache = zokhe.t + 1.4
    main = Vector((0.0, 0.0, 0.05))
    zokhe.fait(2.8, poser_a_deux_mains(pose + main, DEMI_BAZIKH)).tient(None)
    decoupe.bazikh.pose_en(Matrix.Translation(pose), des=lache)
    for chose, z in ((decoupe.kravayim, 0.0), (decoupe.kraayim, -0.09)):
        chose.pose_en(Matrix.Translation(pose + Vector((0.0, 0.0, z))), des=lache)
    debut, duree = zokhe.t, 10.0
    zokhe.fait(duree, rincer(pose + main + Vector((0.0, 0.0, 0.06)), 3))
    decoupe.kravayim.tenu(zokhe, lambda j, t, poses: entre_les_mains(j, t, poses) @ Matrix.Translation((0.0, 0.0, -0.06)), des=debut + 0.14 * duree, ecart=0.2)
    decoupe.kravayim.pose_en(Matrix.Translation(pose), des=debut + 0.88 * duree)
    prise = zokhe.t + 1.4
    zokhe.fait(2.8, prendre_a_deux_mains(pose + main, DEMI_BAZIKH)).tient(porter_devant(DEMI_BAZIKH))
    decoupe.bazikh.tenu(zokhe, entre_les_mains, des=prise)
    # « וּכְרָעַיִם עַל גַּבֵּיהֶם מִלְמַעְלָה » (Tamid 4:3).
    for chose in (decoupe.kravayim, decoupe.kraayim):
        chose.tenu(zokhe, entre_les_mains, des=prise, ecart=0.16)
    zokhe.va([(-34.6, 46.0), RANG(LE_SIXIEME)]).se_tourne(100.0)
    return debut
