"""L'agneau amené par celui qui l'égorgera, abreuvé, examiné à la torche, tenu, égorgé, et son sang reçu (Tamid 3:3-7, 4:1 ; Rambam Temidin 6:1)."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import AMA

from ..betes import DEMI_EPAISSEUR_DU_SEH
from ..gestes_de_service import (LAME_AU_REPOS, aller_retour, coupe_portee, couteau_au_repos, couteau_en_main, d_aplomb, entre_les_mains, montee, porter_devant,
                                 porter_la_coupe, porter_un_manche, repere_du_manche, se_baisser, se_baisser_vers, sur_soi, une_main)
from ..kelim import RAYON_DE_L_AVOUKA, avouka_allumee, couteau, dam_dans_la_coupe, filet_de_dam, kos_d_or, mizrak_d_or
from ..mise_en_scene import repere_vers, saisir
from ..posture import posture_pour
from ..seh_en_marche import SehEnMarche, main_sur_l_encolure
from ..shechita import RAYON_DU_MANCHE_DE_SAKIN
from .lieux import a_terre

# « עַל קֶרֶן צְפוֹנִית מַעֲרָבִית, עַל טַבַּעַת שְׁנִיָּה » (Tamid 4:1) ; l'après-midi « עַל קֶרֶן מִזְרָחִית צְפוֹנִית ». L'écart entre les deux, en amot.
GORGE = (-50.0, 18.6)
VERS_L_EST = 24.0
DU_LISHKAT_HATLAIM = (-38.0, 58.0)


def shechitat_hatamid(avoda):
    _shechita(avoda, 0.0)


def shechita_bein_haarbayim(avoda):
    _shechita(avoda, VERS_L_EST)


def shechita_d_une_ola(avoda, est):
    """Celle d'un particulier : au nord comme le tamid, sans la coupe d'or ni l'attente du portail. Rend le mekabel, sa coupe et le sang."""
    return _shechita(avoda, est, est_le_tamid=False)


def _shechita(avoda, est, est_le_tamid=True):
    du_matin = est_le_tamid and not est
    ici = lambda x, y: (x + est, y)
    gorge = a_terre(*ici(*GORGE))
    shochet = avoda.joueur("shochet", (*DU_LISHKAT_HATLAIM, 0.0), 270.0)
    ohez = avoda.joueur("ohez", (DU_LISHKAT_HATLAIM[0] - 0.3, DU_LISHKAT_HATLAIM[1] + 3.2, 0.0), 270.0)
    mekabel = avoda.joueur("mekabel", (*ici(-55.5, 9.0), 0.0), 60.0)
    avoda.chose_tenue("sakin", couteau, shochet, repere_du_manche(RAYON_DU_MANCHE_DE_SAKIN))

    if est_le_tamid:
        avoda.etape(0.0, "Tamid 3:5", fr="Celui qui a gagné le tamid le tire vers le Beit HaMitba'haïm ; ceux qui ont gagné les membres le suivent.",
                    en="The one who won the tamid draws it to the slaughtering place; those who won the limbs follow him.",
                    he="מִי שֶׁזָּכָה בַתָּמִיד, מוֹשְׁכוֹ, וְהוֹלֵךְ לְבֵית הַמִּטְבָּחַיִם. וּמִי שֶׁזָּכוּ בָאֵבָרִים הוֹלְכִין אַחֲרָיו.")
    seh = SehEnMarche(avoda, Matrix.Identity(4))
    seh.corps.prises.clear()
    seh.suit(shochet, des=0.0)
    shochet.tient(lambda j, regles, t: main_sur_l_encolure(j, couteau_en_main(j, regles, t), t)).va([(-38.0, 47.6)]).se_tourne(270.0)
    if est_le_tamid:
        _abreuver_le_seh(avoda, shochet, du_matin)
    derriere = shochet.t
    detour = {0.0: [(-46.0, 38.2)], VERS_L_EST: [(-30.5, 38.2)]}.get(est, [])
    shochet.va([(-38.0, 38.6), *detour, ici(-51.8, 36.5), ici(-51.9, 28.0), ici(-51.35, 20.1)]).se_tourne(270.0)
    ohez.va([(-38.3, 51.2)]).attend(jusqu_a=derriere).va([(-38.3, 40.0), *detour, ici(-52.6, 36.5), ici(-53.6, 28.0), ici(-53.7, 20.6)]).se_tourne(350.0)
    arrivee = shochet.t + 0.4
    seh.s_arrete(shochet.t)
    shochet.tient(couteau_en_main).attend(jusqu_a=arrivee).va([ici(-51.5, 22.7), ici(-48.4, 22.7), ici(-48.2, 20.2), ici(-48.5, 18.6)]).se_tourne(180.0)
    ohez.attend(jusqu_a=max(ohez.t, arrivee + 1.0)).va([ici(-51.35, 20.1)]).se_tourne(270.0)
    avoda.etape(arrivee, "Tamid 4:1", fr="On ne l'attache pas : ceux des membres le tiennent, la tête au sud, la face à l'ouest.",
                en="It is not tied: those of the limbs hold it, its head to the south, its face to the west.",
                he="לֹא הָיוּ כוֹפְתִין אֶת הַטָּלֶה, אֶלָּא מְעַקְּדִין אוֹתוֹ. רֹאשׁוֹ לַדָּרוֹם וּפָנָיו לַמַּעֲרָב.")
    ohez.fait(3.0, coucher(seh.se_couche(gorge, ohez.t + 0.8, 1.9), ohez.t, 3.0))
    pattes = a_terre(*ici(-50.75, 19.9), 0.35)

    mizrak = avoda.chose_tenue("mizrak", mizrak_d_or, mekabel, lambda j, t, poses: d_aplomb(coupe_portee(j, poses)))
    mekabel.tient(porter_la_coupe).attend(jusqu_a=arrivee - 3.0).parait().va([ici(-52.0, 16.2), ici(-51.0, 16.9)]).se_tourne(65.0)

    attente = max(shochet.t, mekabel.t, ohez.t) + (3.0 if du_matin else 0.5)
    shochet.attend(jusqu_a=attente)
    if du_matin:
        avoda.etape(attente - 3.0, "Tamid 3:7", fr="Le sho'het n'égorge pas avant d'entendre s'ouvrir le grand portail du Heikhal.",
                    en="The slaughterer does not slaughter until he hears the great gate of the Heikhal open.",
                    he="לֹא הָיָה שׁוֹחֵט הַשּׁוֹחֵט, עַד שֶׁשּׁוֹמֵעַ קוֹל שַׁעַר הַגָּדוֹל שֶׁנִּפְתַּח.")
    coupe = 2.6
    avoda.etape(attente, "Tamid 4:1", fr="Le sho'het se tient à l'est, la face à l'ouest. Il égorge, et le mekabel reçoit le sang.",
                en="The slaughterer stands to the east, facing west. He slaughters, and the receiver receives the blood.",
                he="הַשּׁוֹחֵט עוֹמֵד בַּמִּזְרָח, וּפָנָיו לַמַּעֲרָב. שָׁחַט הַשּׁוֹחֵט, וְקִבֵּל הַמְקַבֵּל.")
    a_la_gorge = gorge + Vector((0.0, 0.0, DEMI_EPAISSEUR_DU_SEH))
    shochet.fait(7.0, egorger(a_la_gorge)).attend(duree=5.0).se_retire()
    sous_la_gorge = gorge + Vector((-0.10, -0.10, 0.02))
    mekabel.attend(jusqu_a=attente - 0.8)
    recevoir = Recevoir(sous_la_gorge, mekabel.t, 9.5)
    mizrak.tenu(mekabel, recevoir.repere)
    mekabel.fait(9.5, recevoir.geste)
    mizrak.tenu(mekabel, lambda j, t, poses: d_aplomb(coupe_portee(j, poses)))
    dam = avoda.chose("dam", dam_dans_la_coupe, Matrix.Identity(4)).visible(False).visible(True, attente + coupe + 1.0)
    dam.dans(mizrak)
    filet = avoda.chose("filet", filet_de_dam, Matrix.Translation(a_la_gorge + Vector((-0.10, -0.08, -0.02))))
    filet.visible(False).visible(True, attente + coupe).visible(False, attente + coupe + 3.4)
    ohez.fait(attente + 8.5 - ohez.t, tenir_les_pattes(pattes)).attend(duree=3.0).se_retire()
    mekabel.va([ici(-51.6, 14.0), ici(-51.0, 11.0)])
    return mekabel, mizrak, dam


def _abreuver_le_seh(avoda, meneur, a_la_torche):
    mashke = avoda.joueur("mashke", (-42.0, 46.4, 0.0), 0.0)
    # Le museau de l'agneau, quand son meneur s'arrête : à sa gauche, une demi-ama devant.
    museau = (Vector((-38.0, 47.6, 0.0)) * AMA) + Vector((0.40, -0.46, 0.50))
    kos = avoda.chose_tenue("kos", kos_d_or, mashke, entre_les_mains)
    mashke.tient(porter_devant(0.10)).attend(duree=0.5).va([(-37.1, 44.9)]).se_tourne(90.0).attend(jusqu_a=max(mashke.t, meneur.t))
    avoda.etape(mashke.t, "Tamid 3:4", fr="On l'abreuve dans une coupe d'or.", en="They give it to drink from a golden cup.", he="הִשְׁקוּ אֶת הַתָּמִיד בְּכוֹס שֶׁל זָהָב.")
    if a_la_torche:
        _examiner_a_la_torche(avoda, mashke.t)
    mashke.fait(7.0, abreuver(museau))
    meneur.attend(jusqu_a=mashke.t + (3.0 if a_la_torche else 0.0))
    mashke.va([(-35.4, 45.6), (-34.3, 44.0), (-34.3, 41.0)]).se_retire()


def _examiner_a_la_torche(avoda, debut):
    """Le second examen, ce matin même, avant de l'égorger (Rambam Temidin 1:9)."""
    mevaker = avoda.joueur("mevaker", (-33.4, 50.6, 0.0), 200.0)
    avoda.chose_tenue("avouka", avouka_allumee, mevaker, repere_du_manche(RAYON_DE_L_AVOUKA))
    mevaker.tient(porter_un_manche(RAYON_DE_L_AVOUKA, Vector((-0.15, -0.35, 0.92)))).attend(jusqu_a=max(debut - 4.0, 0.0)).va([(-34.6, 48.4)]).se_tourne(180.0)
    flanc = Vector((-37.0, 48.6, 0.0)) * AMA + Vector((0.15, 0.0, 0.62))
    avoda.etape(debut + 4.5, "Tamid 3:4", acteur=mevaker, fr="Examiné la veille, on l'examine encore, à la lumière des torches.", en="Though examined the evening before, it is examined again, by the light of torches.",
                he="אַף עַל פִּי שֶׁהוּא מְבֻקָּר מִבָּעֶרֶב, מְבַקְּרִין אוֹתוֹ לְאוֹר הָאֲבוּקוֹת.")
    mevaker.attend(jusqu_a=max(mevaker.t, debut + 0.5)).fait(8.0, examiner(flanc)).va([(-32.6, 47.4), (-32.0, 44.6)]).se_retire()


def egorger(gorge):
    """« מֵבִיא וּמוֹלִיךְ » : la gauche tient la tête, la lame va et vient en travers de la gorge."""
    def geste(j, u, t):
        part, ou = aller_retour(u, 0.30, 0.82), j.dans_son_repere(gorge, t)
        va = 0.07 * math.sin(2.0 * math.pi * 3.0 * montee(u, 0.36, 0.74))
        corps = se_baisser_vers(j, t, {"r": ou + Vector((-0.16, 0.0, 0.09)), "l": ou + Vector((0.17, 0.0, 0.08))}, part)
        corps = une_main(j, corps, "l", ou + Vector((0.17, 0.0, 0.08)), part)
        repos = couteau_au_repos(j, j.a.sq.resoudre(corps)[0])
        poing = repos.lerp(ou + Vector((-0.16, va, 0.09)), part)
        return saisir(j.a, corps, RAYON_DU_MANCHE_DE_SAKIN, {"r": poing}, {"r": LAME_AU_REPOS.lerp(Vector((-1.0, 0.0, 0.25)), part)})
    return geste


def examiner(flanc):
    """La gauche passe dans la laine, la torche au-dessus."""
    def geste(j, u, t):
        part, va = aller_retour(u, 0.18, 0.86), math.sin(2.0 * math.pi * 1.5 * u)
        la = j.dans_son_repere(flanc, t)
        ou, corps = la + G.GAUCHE * (0.16 * va), se_baisser_vers(j, t, {"l": la}, part)
        repos = j.a.au("spine_03", j.a.poignet["l"] + G.GAUCHE * 0.03)(j.a.sq.resoudre(corps)[0])
        corps = une_main(j, corps, "l", repos.lerp(ou, part), part)
        poing = j.a.au("spine_03", Vector((-0.26, -0.34, j.h.z_epaule - 0.16)))(j.a.sq.resoudre(corps)[0])
        return saisir(j.a, corps, RAYON_DE_L_AVOUKA, {"r": poing}, {"r": Vector((-0.10, -0.45, 0.88))})
    return geste


def abreuver(museau):
    """La coupe levée sous le museau, puis reprise contre soi."""
    def geste(j, u, t):
        part, ou = aller_retour(u, 0.22, 0.80), j.dans_son_repere(museau, t) + Vector((0.0, 0.0, -0.09))
        corps = se_baisser_vers(j, t, {"l": ou + Vector((0.10, 0.0, 0.0)), "r": ou + Vector((-0.10, 0.0, 0.0))}, part)
        devant = j.a.au("spine_03", Vector((0.0, -0.34, j.h.z_epaule - 0.36)))(j.a.sq.resoudre(corps)[0])
        for cote, s in (("l", 1.0), ("r", -1.0)):
            corps = une_main(j, corps, cote, devant.lerp(ou, part) + G.GAUCHE * (0.10 * s))
        return corps
    return geste


def coucher(place_du_seh, debut, duree):
    """Les deux mains à la laine, il accompagne l'agneau jusqu'à terre."""
    def geste(j, u, t):
        def prises_a(instant):
            flanc = j.dans_son_repere(place_du_seh(instant) @ Vector((0.55, 0.0, 0.50)), t)
            return {"l": flanc + Vector((0.0, -0.10, 0.06)), "r": flanc + Vector((-0.10, -0.12, 0.08))}
        prises, part = prises_a(t), montee(u, 0.0, 0.30)
        saisi, a_terre = (posture_pour(j.a, prises_a(quand).items()) for quand in (debut, debut + duree))
        corps = se_baisser(j, t, saisi.a(part).vers(a_terre, montee(u, 0.25, 0.95)))
        return une_main(j, une_main(j, corps, "l", prises["l"], part), "r", prises["r"], part)
    return geste


def tenir_les_pattes(pattes):
    """« מִי שֶׁזָּכוּ בָּאֵבָרִים אוֹחֲזִים בּוֹ » (Tamid 4:1)."""
    def geste(j, u, t):
        ou = j.dans_son_repere(pattes, t)
        tremble = Vector((0.0, 0.0, 0.006 * math.sin(9.0 * t)))
        corps = G.composer(se_baisser_vers(j, t, {"l": ou}, 1.0), G.buste(torsion=0.45))
        return une_main(j, une_main(j, corps, "l", ou + tremble + G.GAUCHE * 0.09), "r", ou + tremble - G.GAUCHE * 0.09)
    return geste


class Recevoir:
    """Accroupi, la coupe sous la gorge, jusqu'à ce qu'elle soit pleine."""

    def __init__(self, ou, debut, duree):
        self.ou, self.debut, self.duree = ou, debut, duree

    def coupe(self, j, t):
        part = aller_retour((t - self.debut) / self.duree, 0.22, 0.78)
        portee = Vector((-0.06, -0.33, j.h.z_epaule - 0.34))
        return repere_vers(portee.lerp(j.dans_son_repere(self.ou, t), part), G.HAUT, G.GAUCHE)

    def geste(self, j, u, t):
        ou = j.dans_son_repere(self.ou, t)
        corps = se_baisser_vers(j, t, {"r": ou, "l": ou + Vector((0.11, 0.0, 0.06))}, aller_retour(u, 0.22, 0.78))
        return sur_soi(j, self.coupe(j, t))(corps)

    def repere(self, j, t, poses):
        return self.coupe(j, t)
