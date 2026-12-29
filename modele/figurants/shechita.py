"""La she'hita : le couteau, le geste du sho'het, celui qui reçoit le sang. Pour le pessa'h comme pour le tamid."""
import numpy as np
from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G

from .maillage import pave
from .matieres import ARGENT, CHENE
from .mise_en_scene import Contact, mains_autour, poser_la_paume, saisir
from .posture import posture_pour, se_mettre
from .ustensiles import tube_simple


# Le couteau de la she'hita, la lame sortant du poing côté petit doigt ; tout : CHOIX.
RAYON_DU_MANCHE_DE_SAKIN = 0.012


def sakin(mm, repere):
    manche = [Vector((0.0, 0.0, z)) for z in np.linspace(-0.05, 0.06, 4)]
    mm.nappe([[repere @ p for p in a] for a in tube_simple(manche, RAYON_DU_MANCHE_DE_SAKIN)], CHENE, "objet")
    pave(mm, repere @ Vector((0.0, 0.0, -0.17)), repere.to_3x3() @ Vector((0.0, 1.0, 0.0)),
         repere.to_3x3() @ Vector((0.0, 0.0, 1.0)), (0.028, 0.23), 0.003, ARGENT, "objet")


# « שָׁחַט יִשְׂרָאֵל וְקִבֵּל הַכֹּהֵן » (Pesa'him 5:6) : penché sur l'agneau, le bazikh tenu sous la gorge — « שֶׁמָּא יַנִּיחוּם ».
def recevoir_le_sang(pied_de_la_coupe):
    return baisse_les_mains_autour(pied_de_la_coupe, 0.09, 0.06)


# Prise de biais sur un flanc, la main ne prolonge pas le bras : il faut se baisser d'autant plus.
MAIN_DE_BIAIS = 0.05


def baisse_les_mains_autour(pied, rayon, hauteur):
    def geste(h, a, horloge, t):
        flancs = [(cote, pied + Vector((s * rayon, 0.0, hauteur - MAIN_DE_BIAIS))) for cote, s in (("l", 1.0), ("r", -1.0))]
        return G.composer(G.respiration(horloge, t), se_mettre(a, posture_pour(a, flancs)),
                          mains_autour(a, lambda poses: Matrix.Translation(pied), rayon, hauteur))
    return geste


# Penché, la gauche sur la tête de l'agneau, la droite mène le couteau à la gorge.
def shechita(gorge):
    def geste(h, a, horloge, t):
        sur_la_tete = Contact(gorge + Vector((0.16, 0.0, -0.01)), -G.HAUT, G.DEVANT - G.HAUT * 0.4)
        poing = gorge + Vector((-0.17, 0.0, 0.06))
        corps = G.composer(G.respiration(horloge, t), se_mettre(a, posture_pour(a, [("l", sur_la_tete.point), ("r", poing)])))
        corps = G.composer(corps, poser_la_paume(a, "l", sur_la_tete), G.doigts(a, "l", 0.35))
        # La lame sort du côté du petit doigt, couchée en travers de la gorge.
        return saisir(a, corps, RAYON_DU_MANCHE_DE_SAKIN, {"r": poing + G.DEVANT * (0.05 * horloge.onde(t, 1.4))}, {"r": Vector((-1.0, 0.0, 0.25))})
    return geste
