"""Les quatre payisot : le premier au Beit HaMoked, avant l'inspection (Tamid 1:2), les autres à la Lishkat HaGazit (Tamid 3:1, 5:2 ; Yoma 2:2-4 et 25a ; Rambam Temidin 4:1-8)."""
import math
from typing import NamedTuple

from mathutils import Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from ..gestes_de_service import aller_retour, appeler, bras_libre, frapper, lever_le_doigt, montrer_a, pointer, se_chauffer, toucher_la_mitznefet
from ..mise_en_scene import assis, mains_aux_genoux
from .portes_du_moked import SEUIL_DU_NORD, porte_du_heil, portes_de_l_azara


class Salle(NamedTuple):
    """Où ils font cercle, en amot, et ce que les murs en laissent : (x0, x1, y0, y1)."""
    centre: tuple
    rayon: float
    libre: tuple


# « פַּיִס בְּמִזְרָחָהּ » (Yoma 25a), dans la moitié consacrée : au sud de la limite, à soixante-dix amot (lishkot.py).
GAZIT = Salle((-148.0, 64.0), 5.2, (-155.2, -140.8, 58.4, 71.6))
# « בַּחֲצִי שֶׁבַּקֹּדֶשׁ » (le Mefaresh, chez Tosfot Yom Tov sur Tamid 1:2) : la nef, au sud de la limite.
MOKED = Salle((-17.0, 63.7), 4.3, (-21.6, -13.1, 59.0, 71.4))
# « מֵאָה אוֹ שִׁשִּׁים, הַרְבֵּה יוֹתֵר מִמַּה שֶּׁהַכֹּהֲנִים שָׁם » (Rachi, Yoma 22a) ; « שְׁמוֹנִים מֵאָה אוֹ אֶלֶף » (Rambam Temidin 4:3).
LE_NOMBRE = 60
CADENCE, DESIGNER = 0.36, 0.95
AU_NORD = 90.0

# Autour des deux foyers, du rang 1 au rang 9 du cercle : où il se chauffe, le feu qu'il a devant lui, et quand il part.
FOYERS = ((-17.0, 74.0), (-17.0, 79.0))
AU_FEU = (((-19.1, 79.6), 1, 4.2), ((-19.15, 77.0), 1, 2.6), ((-19.15, 74.2), 0, 2.2), ((-18.5, 71.6), 0, 1.0), ((-17.0, 71.2), 0, 0.0),
          ((-15.5, 71.6), 0, 0.7), ((-14.85, 74.2), 0, 1.8), ((-14.8, 76.8), 1, 0.9), ((-14.9, 79.0), 1, 0.0))
QUI_OUVRE = 8
# Le vantail tourne vers la salle, assez pour qu'un homme passe : plus loin, il battrait les gradins.
ENTROUVERT = 1.70


def payis_rishon(avoda):
    """« הַמְמֻנֶּה בָּא וְדוֹפֵק עֲלֵיהֶם, וְהֵם פָּתְחוּ לוֹ » (Tamid 1:2)."""
    portes_de_l_azara(avoda)
    porte = porte_du_heil(avoda)
    memouneh = avoda.joueur("memouneh", (-16.7, 86.6, 0.0), 270.0)
    cohanim = [avoda.joueur(f"cohen_{k + 1}", (*ou, 0.0), 0.0) for k, (ou, _, _) in enumerate(AU_FEU)]
    for cohen, (ou, foyer, _) in zip(cohanim, AU_FEU):
        cohen.cap = math.atan2(FOYERS[foyer][1] - ou[1], FOYERS[foyer][0] - ou[0])
    avoda.etape(0.0, "Tamid 1:2", acteur=cohanim[4], fr="Qui veut retirer la cendre s'est levé tôt et s'est trempé avant que vienne le memouneh ; il se chauffe au feu du Beit HaMoked.",
                en="Whoever wants to remove the ash has risen early and immersed before the appointed one comes; he warms himself at the fire of the Beit HaMoked.",
                he="מִי שֶׁהוּא רוֹצֶה לִתְרֹם אֶת הַמִּזְבֵּחַ, מַשְׁכִּים, וְטוֹבֵל עַד שֶׁלֹּא יָבֹא הַמְמֻנֶּה.")
    memouneh.attend(duree=0.4).va([(-16.7, SEUIL_DU_NORD + 1.35)]).se_tourne(270.0)
    avoda.etape(memouneh.t, "Tamid 1:2", acteur=cohanim[QUI_OUVRE], fr="Au chant du coq, ou près de là, le memouneh vient et frappe à la porte ; et ils lui ouvrent.",
                en="At cockcrow, or near it, the appointed one comes and knocks at the gate; and they open to him.",
                he="פְּעָמִים שֶׁהוּא בָא מִקְּרִיאַת הַגֶּבֶר, אוֹ סָמוּךְ לוֹ. הַמְמֻנֶּה בָּא וְדוֹפֵק עֲלֵיהֶם, וְהֵם פָּתְחוּ לוֹ.")
    entendu = memouneh.t + 1.6
    memouneh.fait(3.4, frapper(Vector((-16.7, SEUIL_DU_NORD + 0.3, 0.0)) * AMA + Vector((0.0, 0.0, 1.42))))
    ouvreur = cohanim[QUI_OUVRE]
    ouvreur.fait(entendu, se_chauffer).va([(-15.4, 81.0)]).regarde((-16.4, SEUIL_DU_NORD))
    porte.mene_par(ouvreur, 4.6, ENTROUVERT, 1.0)
    memouneh.attend(jusqu_a=ouvreur.t - 0.8).va([(-16.9, 83.0), (-18.4, 81.4)])
    porte.mene_par(ouvreur.attend(jusqu_a=max(ouvreur.t, memouneh.t - 0.4)), 4.2, 1.0, 1.0)

    avoda.etape(memouneh.t, "Tamid 1:2", fr="« Qui s'est trempé, qu'il vienne et tire au sort » : ils font cercle, dans la moitié consacrée de la salle.",
                en="“Whoever has immersed, let him come and draw lots”: they form a circle, in the consecrated half of the hall.",
                he="אָמַר לָהֶן: מִי שֶׁטָּבַל, יָבֹא וְיָפִיס.")
    appel = memouneh.t
    memouneh.fait(2.8, appeler)
    cercle = Cercle(MOKED, memouneh, cohanim)
    for k, (cohen, (_, _, tarde)) in enumerate(zip(cohanim, AU_FEU)):
        if k != QUI_OUVRE:
            cohen.fait(appel + 1.2 + tarde - cohen.t, se_chauffer)
        cercle.prendre_place(k, ([(-14.4, 80.4)] if k == QUI_OUVRE else []) + ([(-14.2, 76.0)] if k in (QUI_OUVRE, 7) else []) + [(cohen.ici.x / AMA, 70.6)])
    memouneh.attend(jusqu_a=appel + 7.4).va([(-19.2, 80.4), (-19.3, 77.0), (-19.2, 72.0), cercle.la_sienne])
    memouneh.regarde(MOKED.centre)

    cercle.tirer(premier=1, etape=lambda debut: avoda.etape(debut, "Rambam Temidin 4:1", acteur=memouneh, fr="Il ôte la mitznefet de l'un d'eux et la lui remet : c'est de lui qu'on comptera. Ils ont convenu d'un nombre, bien plus grand qu'eux.",
                en="He lifts the mitznefet off one of them and puts it back: the count will start from him. They have agreed on a number, far greater than theirs.",
                he="וְהַמְמֻנֶּה נוֹטֵל מִצְנֶפֶת מֵעַל רֹאשׁוֹ שֶׁל אֶחָד מֵהֶן וּמַחֲזִירָהּ, וְהוּא הָאִישׁ שֶׁמַּתְחִילִין לִמְנוֹת מִמֶּנּוּ."))
    avoda.etape(cercle.compte_a, "Yoma 2:1", acteur=memouneh, fr="« Montrez vos doigts » : on compte les doigts, pas les hommes, un tour après l'autre. Où le nombre s'arrête, celui-là a gagné.",
                en="“Put out your fingers”: the fingers are counted, not the men, round after round. Where the number ends, that one has won.",
                he="הַצְבִּיעוּ! וּמָה הֵן מוֹצִיאִין, אַחַת אוֹ שְׁתַּיִם, וְאֵין מוֹצִיאִין אֲגוּדָל בַּמִּקְדָּשׁ.")
    avoda.etape(memouneh.t, "Tamid 1:4", fr="Celui-là retirera la cendre de l'autel ; nul n'entrera avec lui. Il dressera aussi la ma'arakha (Rambam Temidin 4:5).",
                en="He is the one who will remove the ash from the altar; no one will go in with him. He will also lay out the ma'arakha (Rambam Temidin 4:5).",
                he="מִי שֶׁזָּכָה לִתְרֹם אֶת הַמִּזְבֵּחַ, הוּא יִתְרֹם אֶת הַמִּזְבֵּחַ.")
    cercle.designer(1)
    cercle.se_disperser()


def _cercle_a_la_gazit(avoda, combien):
    """Ils entrent dans le cercle d'un pas ; « וְזָקֵן יוֹשֵׁב בְּמַעֲרָבָהּ » (Yoma 25a), au nord de la limite : « אֵין יְשִׁיבָה בָּעֲזָרָה »."""
    memouneh = avoda.joueur("memouneh", (GAZIT.centre[0], 70.2, 0.0), 270.0)
    cohanim = [avoda.joueur(f"cohen_{k + 1}", (*_autour(GAZIT, _angle(k, combien), 1.3), 0.0), _angle(k, combien) + 180.0) for k in range(combien)]
    cercle = Cercle(GAZIT, memouneh, cohanim)
    for k, cohen in enumerate(cohanim):
        cohen.attend(duree=0.25 * (k * 3 % 5))
        cercle.prendre_place(k)
    memouneh.va([cercle.la_sienne]).regarde(GAZIT.centre)
    return cercle, avoda.joueur("ancien", *ANCIEN)


# Au premier gradin, du côté du couchant (lishkot.py : gradin) ; la hauteur de son siège, en mètres.
ANCIEN, SIEGE = ((-151.1, 77.6, 0.0), 328.0), 0.40


def payis(avoda):
    """« שְׁלֹשָׁה עָשָׂר כֹּהֲנִים זָכוּ בוֹ » (Yoma 2:3)."""
    cercle, ancien = _cercle_a_la_gazit(avoda, 14)
    memouneh = cercle.memouneh
    avoda.etape(0.0, "Tamid 3:1", acteur=memouneh, fr="« Venez et tirez au sort » : qui égorge, qui jette le sang, qui nettoie l'autel d'or, qui la Menora, et qui monte chaque membre au kevesh.",
                en="“Come and draw lots”: who slaughters, who casts the blood, who clears the golden altar, who the Menora, and who takes each limb up to the ramp.",
                he="אָמַר לָהֶם הַמְמֻנֶּה: בֹּאוּ וְהָפִיסוּ! מִי שׁוֹחֵט, מִי זוֹרֵק, מִי מְדַשֵּׁן מִזְבֵּחַ הַפְּנִימִי, מִי מְדַשֵּׁן אֶת הַמְּנוֹרָה, מִי מַעֲלֶה אֵבָרִים לַכֶּבֶשׁ.")
    cercle.tirer(premier=12)
    avoda.etape(cercle.compte_a, "Rambam Temidin 4:3", acteur=memouneh, fr="Un ou deux doigts, jamais le pouce. On compte tour après tour jusqu'au nombre convenu ; un ancien du beit din est assis au couchant (Yoma 25a).",
                en="One or two fingers, never the thumb. The count goes round after round to the agreed number; an elder of the beit din sits to the west (Yoma 25a).",
                he="וּמוֹנֶה עַל אֶצְבְּעוֹתֵיהֶן, וְחוֹזֵר חָלִילָה עַד שֶׁיַּשְׁלִים הַמִּנְיָן שֶׁהִסְכִּימוּ עָלָיו.")
    avoda.etape(memouneh.t, "Rambam Temidin 4:6", acteur=memouneh, fr="Celui sur qui le compte s'arrête égorge ; son voisin de droite reçoit le sang et le jette. Treize en tout, dans l'ordre où ils se tiennent.",
                en="The one on whom the count ends slaughters; his neighbour to the right receives the blood and casts it. Thirteen in all, in the order they stand.",
                he="הַפַּיִס הַשֵּׁנִי זוֹכִין בּוֹ שְׁלֹשָׁה עָשָׂר עַל סֵדֶר עֲמִידָתָן. וְהַשֵּׁנִי שֶׁעוֹמֵד בְּצִדּוֹ הוּא מְקַבֵּל אֶת דַּם הַתָּמִיד וְהוּא זוֹרְקוֹ.")
    cercle.designer(13)
    cercle.se_disperser()
    _rester_assis(ancien, avoda.duree)


def payis_haketoret(avoda):
    """Le troisième, puis le quatrième (Tamid 5:2)."""
    cercle, ancien = _cercle_a_la_gazit(avoda, 10)
    memouneh = cercle.memouneh
    avoda.etape(0.0, "Tamid 5:2", acteur=memouneh, fr="Troisième payis : « Nouveaux pour la ketoret, venez et tirez au sort. » Seuls ceux qui ne l'ont jamais fait fumer.",
                en="The third lottery: “Those new to the ketoret, come and draw lots.” Only those who have never burned it.", he="אָמַר לָהֶם: חֲדָשִׁים לַקְּטֹרֶת בֹּאוּ וְהָפִיסוּ! הֵפִיסוּ, זָכָה מִי שֶׁזָּכָה.")
    cercle.tirer(premier=8)
    cercle.designer(1)
    avoda.etape(memouneh.t, "Tamid 5:2", acteur=memouneh, fr="Quatrième payis, nouveaux et anciens : qui monte les membres du kevesh à l'autel.", en="The fourth lottery, new and old together: who takes the limbs up from the ramp to the altar.",
                he="חֲדָשִׁים עִם יְשָׁנִים בֹּאוּ וְהָפִיסוּ, מִי מַעֲלֶה אֵבָרִים מִן הַכֶּבֶשׁ לַמִּזְבֵּחַ!")
    cercle.tirer(premier=1)
    cercle.designer(1)
    cercle.se_disperser()
    _rester_assis(ancien, avoda.duree)


def _rester_assis(ancien, jusqu_a):
    def geste(j, u, t):
        corps = G.composer(assis(j.a, j.avoda.horloge, t, SIEGE), G.tete(lacet=-0.45 + 0.20 * math.sin(0.21 * t)))
        return G.composer(corps, mains_aux_genoux(j.a, corps))
    ancien.fait(jusqu_a, geste)


def _angle(k, combien):
    """Le memouneh au nord du cercle ; après lui, chacun à la droite du précédent."""
    return AU_NORD + 360.0 * (k + 1) / (combien + 1)


def _autour(salle, angle, part=1.0):
    x0, x1, y0, y1 = salle.libre
    x, y = (c + part * salle.rayon * f(math.radians(angle)) for c, f in zip(salle.centre, (math.cos, math.sin)))
    return min(max(x, x0), x1), min(max(y, y0), y1)


class Cercle:
    """« עוֹמְדִין בְּהֶקֵּף » (Rambam Temidin 4:1) : le memouneh en est, et les compte de sa droite à sa gauche."""

    def __init__(self, salle, memouneh, cohanim):
        self.salle, self.memouneh, self.cohanim = salle, memouneh, cohanim
        self.angles = [_angle(k, len(cohanim)) for k in range(len(cohanim))]
        self.la_sienne = _autour(salle, AU_NORD)
        self.avances, self.gagnant = set(), 0

    def prendre_place(self, k, par=()):
        self.cohanim[k].va([*par, _autour(self.salle, self.angles[k])]).regarde(self.salle.centre)

    def tirer(self, premier, etape=None):
        """La mitznefet de `premier`, les doigts, puis le compte, qui s'arrête sur `gagnant`."""
        memouneh = self.memouneh
        memouneh.attend(jusqu_a=max(memouneh.t, max(j.t for j in self.cohanim) - 1.0))
        if etape:
            etape(memouneh.t)
        self._montrer_de_qui_l_on_part(premier)
        self.compte_a = memouneh.t
        debut = memouneh.t + 1.6
        fin = debut + LE_NOMBRE * CADENCE + 0.6
        for k, cohen in enumerate(self.cohanim):
            cohen.attend(jusqu_a=self.compte_a + 0.11 * (k * 5 % 7)).fait(fin - cohen.t, lever_le_doigt)
        compte = Compte([self._cap_vers(k) for k in range(len(self.cohanim))], premier, debut)
        ici, de_face = memouneh.ici.copy(), math.radians(AU_NORD + 180.0)
        duree = fin - memouneh.t
        memouneh.accompagne(duree, lambda u: (ici, de_face + compte.corps(self.compte_a + u * duree) * aller_retour(u, 0.05, 0.97)), compte.geste(self.compte_a, duree))
        self.gagnant = (premier + LE_NOMBRE - 1) % len(self.cohanim)

    def _cap_vers(self, k):
        """De la face du memouneh, tourné vers le centre, au cohen `k`, en radians, la gauche positive."""
        (x, y), (mx, my) = _autour(self.salle, self.angles[k]), self.la_sienne
        vers = math.atan2(y - my, x - mx) - math.radians(AU_NORD + 180.0)
        return math.atan2(math.sin(vers), math.cos(vers))

    def _montrer_de_qui_l_on_part(self, premier):
        cohen, memouneh = self.cohanim[premier], self.memouneh
        devant = Vector(self.salle.centre) * AMA - cohen.ici
        memouneh.va([(cohen.ici + devant.normalized() * 0.62) / AMA]).regarde(cohen.ici / AMA)
        tete = Vector((*cohen.ici, cohen.z + cohen.h.z_tete - cohen.h.sol + 0.02))
        memouneh.fait(3.4, toucher_la_mitznefet(tete))
        memouneh.va([self.la_sienne]).se_tourne(AU_NORD + 180.0)

    def designer(self, combien):
        """L'un après l'autre, il montre ceux qui ont gagné ; chacun s'avance."""
        memouneh = self.memouneh
        for n in range(combien):
            k = (self.gagnant + n) % len(self.cohanim)
            azimut = self._cap_vers(k)
            memouneh.fait_en_se_tournant(DESIGNER, AU_NORD + 180.0 + math.degrees(0.55 * azimut), montrer_a(0.45 * azimut))
            cohen = self.cohanim[k]
            cohen.attend(jusqu_a=max(cohen.t, memouneh.t - 0.4)).va([_autour(self.salle, self.angles[k], 1.0 - 1.4 / self.salle.rayon)])
            self.avances.add(k)
        memouneh.attend(duree=0.6).se_tourne(AU_NORD + 180.0)

    def se_disperser(self):
        """Ceux qui n'ont pas gagné s'écartent d'un pas, là où un mur ne les retient pas."""
        fin = self.memouneh.t
        for k, cohen in enumerate(self.cohanim):
            cohen.attend(jusqu_a=max(cohen.t, fin + 0.3 * (k * 3 % 5)))
            plus_loin = _autour(self.salle, self.angles[k], 1.3)
            if k not in self.avances and (Vector(plus_loin) * AMA - cohen.ici).length > 0.3:
                cohen.va([plus_loin])
        self.memouneh.attend(duree=2.5)


class Compte:
    """Le doigt saute de l'un à l'autre, le corps le suit de plus loin ; au bout du rang, il revient au premier."""
    DU_CORPS, RETARD = 0.55, 0.9

    def __init__(self, caps, premier, debut):
        self.caps, self.premier, self.debut = caps, premier, debut

    def _de_qui(self, n):
        return self.caps[(self.premier + min(max(n, 0), LE_NOMBRE - 1)) % len(self.caps)]

    def doigt(self, t):
        """Au voisin en 0,6 compte ; revenir au premier lui en prend plus, et il part plus tôt."""
        s = (t - self.debut) / CADENCE
        n = math.floor(s)
        cap = self._de_qui(n - 2)
        for k in (n - 1, n, n + 1):
            saut = self._de_qui(k) - self._de_qui(k - 1)
            cap += saut * G.lisse((s - k - 0.3) / min(0.6 + 0.6 * max(abs(saut) - 0.4, 0.0), 1.6) + 0.5)
        return cap

    def corps(self, t):
        fenetre = [self.doigt(t + self.RETARD * (k / 8.0 - 0.5)) for k in range(9)]
        return self.DU_CORPS * sum(fenetre) / len(fenetre)

    def geste(self, depuis, duree):
        def geste(j, u, t):
            part, phase = aller_retour(u, 0.05, 0.96), ((t - self.debut) / CADENCE) % 1.0
            corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), bras_libre(j, "l"))
            return pointer(self.doigt(t) - self.corps(t) * part, part, math.sin(math.pi * phase))(j, corps)
        return geste
