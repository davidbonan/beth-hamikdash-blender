"""Les lampes de la Menora, préparées l'une après l'autre du haut de la pierre à trois marches (Tamid 3:9 ; Rambam Temidin 3:11-17)."""
from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA, Z_BAT

from ..gestes_de_la_menora import allumer_la_lampe, nettoyer_la_lampe, verser_l_huile
from ..gestes_de_service import dans_la_main, echanger, porter_de
from ..kelim import kouz, pakh_hashemen, petila

# kelim.py du bayit : la pierre de la Menora, ses lampes, et le kouz sur la deuxième marche.
SUR_LA_PIERRE, VERS_LA_MENORA, VERS_LA_MARCHE = (-123.95, -7.5), 180.0, 42.0
KOUZ, PAKH = Vector((-123.15, -6.6, Z_BAT + 0.6)) * AMA, Vector((-123.15, -7.25, Z_BAT + 0.6)) * AMA
KOUZ_DU_DECOR = ("menora", (-123.45, -6.95, Z_BAT + 0.55), (-122.85, -6.2, Z_BAT + 1.2))
MONTER_A_LA_MENORA = [(-112.0, -4.0), (-119.5, -7.0), (-121.6, -7.5), SUR_LA_PIERRE]
# Du sud au nord : « נֵרוֹת הַמְּנוֹרָה כְּנֶגֶד רֹחַב הַבַּיִת בֵּין הַצָּפוֹן וּבֵין הַדָּרוֹם » (Rambam Beit HaBe'hira 3:12).
LAMPES = [Vector((-124.75, -7.5 + 0.5 * k, Z_BAT + 3.0)) * AMA for k in range(-3, 4)]
# « וְזֶה הַנֵּר הָאֶמְצָעִי… הוּא הַנִּקְרָא נֵר מַעֲרָבִי » (3:8) ; et celle qu'on prépare avec lui, sa voisine du nord : CHOIX.
NER_MAARAVI, SA_VOISINE = 3, 4
# Chacune prend son feu à celle d'avant, qui brûle déjà.
LES_CINQ = ((5, 4), (6, 5), (2, 3), (1, 2), (0, 1))
LES_SIX = ((4, 3), *LES_CINQ)
AU_KOUZ, AU_PAKH = Vector((0.0, 0.0, 0.10)), Vector((0.0, 0.0, 0.08))


def pendu_d_une_main(cote, sous):
    return lambda j, t, poses: dans_la_main(cote)(j, t, poses) @ Matrix.Translation((0.0, 0.0, -sous))


class Hatava:
    """Le kouz à gauche pour ce qu'on ôte, le flacon à droite pour l'huile neuve. Une main ne fait qu'une chose : ce qui ne sert pas attend sur la marche."""

    def __init__(self, avoda, zokhe, en_main="lr"):
        """`en_main` : « l » s'il entre avec le kouz, « r » avec le flacon ; l'autre l'attend sur la marche."""
        self.avoda, self.zokhe, self.mains = avoda, zokhe, set(en_main)
        self.pakh = avoda.chose_tenue("pakh", pakh_hashemen, zokhe, pendu_d_une_main("r", 0.08)) if "r" in en_main else avoda.chose("pakh", pakh_hashemen, Matrix.Translation(PAKH))
        self.kouz = avoda.chose_tenue("kouz", kouz, zokhe, pendu_d_une_main("l", 0.10)) if "l" in en_main else avoda.chose("kouz", kouz, Matrix.Translation(KOUZ))
        self.petila = avoda.chose_tenue("petila", petila, zokhe, dans_la_main("r")).visible(False)
        zokhe.tient(porter_de(sorted(self.mains)))

    def _echanger(self, laisse=(), prend=()):
        """Tourné vers la marche, ce qu'il y laisse et ce qu'il y prend, d'un seul geste."""
        zokhe, ou = self.zokhe.se_tourne(VERS_LA_MARCHE), {"l": KOUZ + AU_KOUZ, "r": PAKH + AU_PAKH}
        mi_geste = zokhe.t + 1.3
        zokhe.fait(2.6, echanger({c: ou[c] for c in laisse}, {c: ou[c] for c in prend}))
        for cote, vase, pose, repere in (("l", self.kouz, KOUZ, pendu_d_une_main("l", 0.10)), ("r", self.pakh, PAKH, pendu_d_une_main("r", 0.08))):
            if cote in laisse:
                vase.pose_en(Matrix.Translation(pose), des=mi_geste)
            elif cote in prend:
                vase.tenu(zokhe, repere, des=mi_geste)
        self.mains = (self.mains - set(laisse)) | set(prend)
        return zokhe.tient(porter_de(sorted(self.mains)) if self.mains else None)

    def preparer(self, lampes):
        """`lampes` : le rang de chacune, et celui de la voisine qui lui donne son feu."""
        laisse, prend = {"r"} & self.mains, {"l"} - self.mains
        zokhe = (self._echanger(laisse, prend) if laisse or prend else self.zokhe).se_tourne(VERS_LA_MENORA)
        for rang, _ in lampes:
            debut = zokhe.t
            zokhe.fait(3.0, nettoyer_la_lampe(LAMPES[rang]))
            self.avoda.nerot.append((debut + 0.9, rang, False))
            self.petila.visible(True, debut + 1.2).visible(False, debut + 2.4)
        self._echanger(laisse="l", prend="r").se_tourne(VERS_LA_MENORA)
        for rang, _ in lampes:
            geste, repere = verser_l_huile(LAMPES[rang], zokhe.t, 2.6)
            self.pakh.tenu(zokhe, lambda j, t, poses, repere=repere: repere(j, t, poses) @ Matrix.Translation(-AU_PAKH))
            zokhe.fait(2.6, geste)
        self.pakh.tenu(zokhe, pendu_d_une_main("r", 0.08))
        self._echanger(laisse="r").se_tourne(VERS_LA_MENORA)
        self.allumage = zokhe.t
        for rang, voisine in lampes:
            self.avoda.nerot.append((zokhe.t + 0.66 * 2.4, rang, True))
            zokhe.fait(2.4, allumer_la_lampe(LAMPES[rang], LAMPES[voisine]))

    def reprendre(self, mains):
        """Avant de descendre de la pierre."""
        return self._echanger(prend=mains)
