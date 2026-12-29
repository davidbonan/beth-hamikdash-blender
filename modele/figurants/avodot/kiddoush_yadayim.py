"""Il va seul, sans lampe ; la mukhni de Ben Katin remonte le Kiyor de son puits, et il se sanctifie avant de toucher à aucun ustensile (Tamid 1:4 ; Zeva'him 19b)."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from ..du_decor import PieceDuDecor
from ..gestes_de_service import aller_retour, lever_la_main, montee, montrer_a, porter_un_manche, repere_du_manche, sanctifier, une_main
from ..kelim import RAYON_DE_L_AVOUKA, avouka_allumee, corde, filet_d_eau
from ..matieres import BRONZE, CHENE, bois
from .lieux import KIYOR

# mizbeach.py : Mukhni_roue, son moyeu et ses huit poignées ; Mukhni_tabaat, l'anneau du Kiyor ; Kiyor_dad_tahton_09.
MOYEU, RAYON_DE_LA_ROUE, POIGNEES = (-62.5, -14.62, 3.8), 0.8, 8
ANNEAU, POULIE = 4.15, 4.80
BEC = (-59.0, -16.05, 1.34)
# La réserve de corde du tambour, 1,8 tour (mizbeach.py : TOURS) : de cette hauteur le Kiyor plonge, « מֵימָיו מְחֻבָּרִים בַּבּוֹר » (Bartenura sur Yoma 3:10).
PLONGEE = 2.9
TOURS = 1.8
EN_BOIS = ("Mukhni_roue", "Mukhni_rayon", "Mukhni_yad", "Mukhni_essieu", "Mukhni_tambour")


def kiddoush_yadayim(avoda):
    toreme = avoda.joueur("toreme", (-31.0, 46.0, 0.0), 0.0)
    memouneh = avoda.joueur("memouneh", (-28.6, 46.4, 0.0), 180.0)
    freres = [avoda.joueur(nom, (*ou, 0.0), cap) for nom, ou, cap in (("ach_1", (-28.4, 48.6), 205.0), ("ach_2", (-29.6, 44.2), 150.0))]
    avoda.chose_tenue("avouka", avouka_allumee, freres[0], repere_du_manche(RAYON_DE_L_AVOUKA))
    freres[0].tient(porter_un_manche(RAYON_DE_L_AVOUKA, Vector((-0.10, -0.40, 0.90))))
    kiyor = KiyorALaMukhni(avoda)

    avoda.etape(0.0, "Tamid 1:4", acteur=memouneh, fr="« Prends garde : ne touche à aucun ustensile avant de t'être sanctifié au Kiyor. La ma'hta est dans l'angle, entre le kevesh et l'autel. »",
                en="“Take care: touch no vessel until you have sanctified your hands and feet at the Kiyor. The machta lies in the corner, between the ramp and the altar.”",
                he="הִזָּהֵר! שֶׁמָּא תִגַּע בַּכְּלִי עַד שֶׁתְּקַדֵּשׁ יָדֶיךָ וְרַגְלֶיךָ מִן הַכִּיּוֹר. וַהֲרֵי הַמַּחְתָּה נְתוּנָה בַמִּקְצוֹעַ, בֵּין הַכֶּבֶשׁ לַמִּזְבֵּחַ.")
    memouneh.attend(duree=0.4).fait(3.0, lever_la_main).fait_en_se_tournant(3.0, 235.0, montrer_a(0.0))
    parti = memouneh.t
    for k, (cohen, y) in enumerate(((memouneh, 46.4), (freres[0], 48.6), (freres[1], 44.2))):
        cohen.attend(jusqu_a=memouneh.t + 2.0 + 0.5 * k if cohen is not memouneh else memouneh.t + 1.6).va([(-21.0, y)]).se_retire()
    toreme.attend(jusqu_a=parti - 0.6).va([(-41.0, 45.4), (-54.4, 45.0), (-55.4, 32.0), (-55.5, 6.0), (-55.2, -13.0), (-56.6, -18.2), (-61.0, -18.0), (-62.75, -16.9), (-62.75, -15.85)], allure=1.5).se_tourne(90.0)
    avoda.etape(parti, "Tamid 1:4", acteur=toreme, fr="Nul n'entre avec lui, et il n'a pas de lampe : il marche à la lueur de la ma'arakha.",
                en="No one enters with him, and he carries no lamp: he walks by the light of the ma'arakha.",
                he="אֵין אָדָם נִכְנָס עִמּוֹ, וְלֹא נֵר בְּיָדוֹ, אֶלָּא מְהַלֵּךְ לְאוֹר הַמַּעֲרָכָה.")
    avoda.etape(toreme.t, "Tamid 1:4", acteur=toreme, fr="Le Kiyor a passé la nuit dans son puits : il tourne la mukhni de Ben Katin. Au bruit du bois, ses frères disent : « L'heure est venue ! »",
                en="The Kiyor has spent the night in its well: he turns Ben Katin's wheel. At the sound of the wood his brothers say: “The time has come!”",
                he="לֹא הָיוּ רוֹאִין אוֹתוֹ, וְלֹא שׁוֹמְעִין אֶת קוֹלוֹ, עַד שֶׁשּׁוֹמְעִין קוֹל הָעֵץ, שֶׁעָשָׂה בֶּן קָטִין מוּכְנִי לַכִּיּוֹר, וְהֵן אוֹמְרִים: הִגִּיעַ עֵת!")
    kiyor.remonter(toreme, 13.0)
    toreme.va([(-61.6, -17.2), (KIYOR[0], -17.6)]).se_tourne(90.0)
    avoda.etape(toreme.t, "Zeva'him 19b", acteur=toreme, fr="La main droite sur le pied droit, la gauche sur le gauche, ensemble.",
                en="Right hand on right foot, left hand on left foot, together.",
                he="מַנִּיחַ יָדוֹ הַיְמָנִית עַל גַּבֵּי רַגְלוֹ הַיְמָנִית, וְיָדוֹ הַשְּׂמָאלִית עַל גַּבֵּי רַגְלוֹ הַשְּׂמָאלִית, וּמְקַדֵּשׁ.")
    eau = avoda.chose("mayim", filet_d_eau, Matrix.Translation(Vector(BEC) * AMA))
    eau.visible(False).visible(True, toreme.t + 0.8).visible(False, toreme.t + 9.4)
    toreme.fait(10.0, sanctifier).attend(duree=1.5)


class KiyorALaMukhni:
    """La roue tourne, le tambour enroule, et le Kiyor monte de ce qu'il enroule."""

    def __init__(self, avoda):
        ici = Vector((*KIYOR, 0.0))
        self.debut, self.duree = math.inf, 1.0
        self._bouger(avoda.emprunte("kiyor", PieceDuDecor(("Kiyor", "Mukhni_shalshelet", "Mukhni_tabaat"), ici).teinte(BRONZE), Matrix.Identity(4)),
                     lambda t: Matrix.Translation(ici * AMA - Vector((0.0, 0.0, self.sous_l_eau(t)))))
        moyeu = Vector(MOYEU)
        self._bouger(avoda.emprunte("galgal", PieceDuDecor(EN_BOIS, moyeu).teinte(CHENE, bois), Matrix.Identity(4)),
                     lambda t: Matrix.Translation(moyeu * AMA) @ Matrix.Rotation(-self.tour(t), 4, "Y"))
        jeu = (POULIE - ANNEAU) * AMA
        hevel = avoda.chose("hevel", lambda: corde(jeu), Matrix.Translation(Vector((*KIYOR, POULIE)) * AMA))
        hevel.allongement = lambda t: 1.0 + self.sous_l_eau(t) / jeu

    @staticmethod
    def _bouger(chose, matrice):
        chose.prises[0] = chose.prises[0]._replace(matrice=matrice)

    def _part(self, t):
        """Il tire d'une main puis de l'autre : la roue avance par à-coups."""
        u = min(max((t - self.debut) / self.duree, 0.0), 1.0)
        return G.lisse(u) if u in (0.0, 1.0) else montee(u, 0.0, 1.0) * 0.35 + u * 0.65

    def tour(self, t):
        return 2.0 * math.pi * TOURS * self._part(t)

    def sous_l_eau(self, t):
        return PLONGEE * AMA * (1.0 - self._part(t))

    def _main_a(self, t, retard):
        """Elle prend une poignée en haut, la mène en bas du côté du couchant, la lâche, et remonte."""
        phase = (self.tour(t) + retard) % math.pi
        tire = math.radians(105.0)
        angle = math.radians(80.0) + (phase if phase < tire else tire * (1.0 - G.lisse((phase - tire) / (math.pi - tire))))
        moyeu = Vector(MOYEU) * AMA
        return moyeu + RAYON_DE_LA_ROUE * AMA * Vector((math.cos(angle), 0.0, math.sin(angle))) + Vector((0.0, -0.05, 0.0))

    def remonter(self, cohen, duree):
        self.debut, self.duree = cohen.t + 0.12 * duree, 0.80 * duree

        def geste(j, u, t):
            part = aller_retour(u, 0.12, 0.92)
            mains = {"r": self._main_a(t, 0.0), "l": self._main_a(t, math.pi / 2.0)}
            corps = G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.tete(flexion=-0.16 * part),
                               G.bassin(Vector((0.0, 0.0, -0.03 * part * (1.0 + math.sin(2.0 * self.tour(t)))))), G.buste(torsion=0.10 * part * math.sin(self.tour(t))))
            for cote, ou in mains.items():
                corps = une_main(j, corps, cote, j.dans_son_repere(ou, t), part)
            return corps
        cohen.fait(duree, geste)
