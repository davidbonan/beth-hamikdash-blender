"""La hatava d'une lampe : la vieille mèche et son huile dans le kouz, l'huile neuve, puis le feu pris à sa voisine (Rambam Temidin 3:11-17)."""
import math

from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

from .gestes_de_service import bras_libre, dans_chaque_main, dans_la_main, montee, une_main


def _penche_vers_la_lampe(j, t, part):
    return G.composer(G.debout(j.a, j.avoda.horloge, t, regard=0.0), G.buste(flexion=0.16 * part), G.tete(flexion=0.14 + 0.06 * part))


def _devant_soi(j, corps, cote):
    return dans_chaque_main(j, cote, j.a.sq.resoudre(corps)[0])


def nettoyer_la_lampe(ner):
    """« מֵסִיר הַפְּתִילָה וְכָל הַשֶּׁמֶן שֶׁבַּנֵּר וּמְקַנְּחוֹ » (3:12) : la droite à la lampe, puis au kouz que tient la gauche."""
    def geste(j, u, t):
        va, au_kouz = montee(u, 0.0, 0.25) * (1.0 - montee(u, 0.55, 0.74)), montee(u, 0.56, 0.76) * (1.0 - montee(u, 0.90, 1.0))
        essuie = G.GAUCHE * (0.012 * math.sin(2.0 * math.pi * 4.0 * u)) - G.DEVANT * 0.03
        corps = _penche_vers_la_lampe(j, t, va)
        gauche, droite = _devant_soi(j, corps, "l"), _devant_soi(j, corps, "r")
        ou = droite.lerp(j.dans_son_repere(ner, t) + essuie, va).lerp(gauche + Vector((-0.04, 0.02, 0.20)), au_kouz)
        return une_main(j, une_main(j, corps, "r", ou), "l", gauche)
    return geste


def verser_l_huile(ner, debut, duree):
    """« חֲצִי לֹג שֶׁמֶן » à chaque lampe (3:11). Rend le geste, et la place du flacon."""
    def geste(j, u, t):
        va = montee(u, 0.0, 0.30) * (1.0 - montee(u, 0.80, 1.0))
        corps = _penche_vers_la_lampe(j, t, va)
        au_dessus = j.dans_son_repere(ner, t) - G.DEVANT * 0.10 + G.HAUT * 0.12
        return G.composer(une_main(j, corps, "r", _devant_soi(j, corps, "r").lerp(au_dessus, va)), bras_libre(j, "l"))

    def repere(j, t, poses):
        u = (t - debut) / duree
        return dans_la_main("r")(j, t, poses) @ Matrix.Rotation(1.25 * montee(u, 0.32, 0.46) * (1.0 - montee(u, 0.68, 0.80)), 4, "X")
    return geste, repere


def allumer_la_lampe(ner, voisine):
    """« כָּל נֵר שֶׁכָּבָה מֵהֶן מַדְלִיקוֹ מִנֵּר חֲבֵרוֹ » (3:13) : de la voisine à elle."""
    def geste(j, u, t):
        va, passe = montee(u, 0.0, 0.26) * (1.0 - montee(u, 0.82, 1.0)), montee(u, 0.42, 0.64)
        corps = _penche_vers_la_lampe(j, t, va)
        feu = j.dans_son_repere(Vector(voisine).lerp(Vector(ner), passe), t) - G.DEVANT * 0.05 + G.HAUT * (0.03 + 0.05 * math.sin(math.pi * passe))
        return G.composer(une_main(j, corps, "r", _devant_soi(j, corps, "r").lerp(feu, va)), bras_libre(j, "l"))
    return geste
