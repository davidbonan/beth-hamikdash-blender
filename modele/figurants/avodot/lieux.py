"""Où l'on sert, en amot du blockout : chaque place est prise au module qui la bâtit."""
from mathutils import Vector

from beit_hamikdash_visite import AMA
from blockout.cotes_du_mizbeach import GEDOLA, MAARAKHOT_DE_GZIRIN, TAPUACH
from blockout.primitives.parametres import Z_AZ, Z_MAARAKHA

KIYOR = (-59.0, -14.0)
# « מֵחֲצִי הַכֶּבֶשׁ וּלְמַטָּה » : mizbeach.py, KY0 et MY0.
PIED_DU_KEVESH, TETE_DU_KEVESH = -55.0, -25.0
# On monte par la droite, on descend par la gauche (Zeva'him 6:3) : l'est, puis l'ouest.
MONTEE, DESCENTE = -33.0, -41.0
# Deux amot de passage entre le pied du kevesh et le parapet de la mesiba.
PASSAGE = -56.0
MONTER = [(MONTEE - 3.0, PASSAGE), (MONTEE, -53.5), (MONTEE, -23.0)]
DESCENDRE = [(DESCENTE, -21.0), (DESCENTE, -53.5), (DESCENTE - 1.5, PASSAGE)]


def redescendre(rang):
    """Par la gauche, puis chacun à son rang au pied du kevesh, le premier arrivé le plus loin."""
    return [*DESCENDRE, (-60.0 + 2.6 * rang, PASSAGE)]


# La table d'argent des ustensiles, à l'ouest du kevesh (Shekalim 6:4 ; mizbeach.py : SHULCHAN_KESSEF).
TABLE_D_ARGENT = (-54.0, -39.0, Z_AZ + 1.5)
KETORET = next(lit for lit in MAARAKHOT_DE_GZIRIN if lit[0] == "ketoret")[1:]


def sur_le_mizbeach(x, y, hauteur=0.0):
    return Vector((x, y, Z_MAARAKHA + hauteur)) * AMA


def a_terre(x, y, hauteur=0.0):
    return Vector((x, y, Z_AZ + hauteur)) * AMA


__all__ = ["DESCENDRE", "GEDOLA", "KETORET", "KIYOR", "MONTER", "TABLE_D_ARGENT", "TAPUACH", "a_terre", "redescendre", "sur_le_mizbeach"]
