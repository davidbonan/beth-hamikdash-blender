"""Neuf en file, du Beit HaMitba'haïm au kevesh : ils posent les membres à sa moitié basse, à l'ouest, et les salent (Tamid 4:3)."""
from typing import NamedTuple

from mathutils import Matrix, Vector

from beit_hamikdash_visite import AMA
from blockout.cotes_du_mizbeach import MY0

from ..evarim import PORTEURS, VASES, morceau, peder
from ..gestes_de_service import dans_la_main, entre_les_mains, porter_de, porter_devant, poser_a_deux_mains, poser_de, semer_le_sel, suivre_de

ECART = 1.55                       # s d'un porteur au suivant
# « מֵחֲצִי הַכֶּבֶשׁ וּלְמַטָּה בְּמַעֲרָבוֹ » : le milieu du kevesh est à y = -40 ; le tas de sel coupe la rangée.
Y_DES_CHARGES = (-40.9, -42.3, -43.7, -48.0, -49.2, -50.4, -51.6, -52.8, -54.0)
X_DE_POSE, X_DU_PORTEUR, SEL = -44.7, -43.15, (-43.3, -46.0)
CHEMIN = ((-20.0, 45.0), (-17.4, 38.0), (-17.2, 0.0), (-17.2, -48.0), (-19.5, -55.0), (-30.0, -56.0), (-39.5, -56.0), (-41.6, -54.6))


def sur_le_kevesh(avoda, x, y, dessus=0.0):
    """Le point de la rampe, relevé sur le Temple bâti."""
    ici, z = Vector((x, y)) * AMA, 0.0
    for pas in range(1, 61):
        z = avoda.sol(ici.x, (MY0 - 30.5) * AMA + (y - MY0 + 30.5) * AMA * pas / 60.0, z)
    return Vector((ici.x, ici.y, z + dessus))


class Charge(NamedTuple):
    """Un membre dans la main `main`, ou un vase à deux mains, `demi` de large ; `dedans` : ce qui va avec lui. `ou` : où il se pose sur le kevesh."""
    nom: str
    construire: object
    ou: Vector
    main: str | None
    demi: float
    dedans: tuple

    @property
    def pose(self):
        return Matrix.Translation(self.ou) @ Matrix.Rotation(1.57 if self.main else 0.0, 4, "Z")

    @property
    def repere(self):
        return dans_la_main(self.main) if self.main else entre_les_mains

    def montrer(self, avoda, porteur=None):
        """Posée sur le kevesh, ou en main de `porteur` qui entre avec elle. Rend l'objet et ce qu'il contient."""
        chose = avoda.chose_tenue(self.nom, self.construire, porteur, self.repere) if porteur else avoda.chose(self.nom, self.construire, self.pose)
        return chose, [avoda.chose(forme.__name__, forme, self.pose).dans(chose) for forme in self.dedans]


def charges_de(avoda, k):
    """Ce que le k-ième porteur monte au kevesh."""
    y = Y_DES_CHARGES[k]
    if k < len(PORTEURS):
        return [Charge(nom, morceau(nom), sur_le_kevesh(avoda, X_DE_POSE, y + (0.42 if main == "r" else -0.42), 0.07), main, 0.0, (peder,) if nom == "rosh" else ())
                for main, nom in PORTEURS[k].items()]
    vase = VASES[k - len(PORTEURS)]
    return [Charge(vase.nom, vase.construire, sur_le_kevesh(avoda, X_DE_POSE, y, 0.02), None, vase.demi, vase.contenu)]


def porter(charges):
    return porter_de([charge.main for charge in charges]) if charges[0].main else porter_devant(charges[0].demi)


def deposer(charges):
    return poser_de({charge.main: charge.ou for charge in charges}) if charges[0].main else poser_a_deux_mains(charges[0].ou, charges[0].demi)


def laisser_sur_le_kevesh(avoda, porteurs=range(9)):
    """Ce que ces porteurs ont posé et que nul ne touche encore : cela attend le feu, salé, pendant les services qui suivent."""
    for k in porteurs:
        for charge in charges_de(avoda, k):
            charge.montrer(avoda)


def haalaat_haevarim(avoda):
    avoda.recul = 5.0
    avoda.etape(0.0, "Tamid 4:3", fr="Neuf cohanim en file : les membres, la farine, les 'havitin et le vin.",
                en="Nine kohanim in file: the limbs, the flour, the griddle cakes and the wine.",
                he="הַשְּׁבִיעִי בַסֹּלֶת. הַשְּׁמִינִי בַחֲבִתִּין. הַתְּשִׁיעִי בַיָּיִן.")
    porteurs, premier = [], None
    for k in range(9):
        porteur = avoda.joueur(f"nose_{k + 1}", (-23.0 - 1.9 * k, 47.6, 0.0), 0.0)
        porteurs.append(porteur)
        charges, y = charges_de(avoda, k), Y_DES_CHARGES[k]
        porteur.tient(porter(charges))
        choses = [charge.montrer(avoda, porteur)[0] for charge in charges]
        # Le rang marche d'un même pas : chacun part quand celui de devant a pris sa distance.
        porteur.attend(duree=0.4 + max(ECART * k - 1.9 * k * AMA / 1.25, 0.0)).va([*CHEMIN, (-41.6, max(y - 1.6, -54.2)), (X_DU_PORTEUR, y)]).se_tourne(180.0)
        premier = premier or porteur.t
        lache = porteur.t + 1.6
        porteur.fait(3.2, deposer(charges)).tient(None)
        for chose, charge in zip(choses, charges):
            chose.pose_en(charge.pose, des=lache)
    avoda.etape(premier, "Tamid 4:3", fr="Ils les posent à l'ouest du kevesh, à sa moitié basse.", en="They set them down on the west of the ramp, on its lower half.",
                he="הָלְכוּ וּנְתָנוּם מֵחֲצִי הַכֶּבֶשׁ וּלְמַטָּה בְּמַעֲרָבוֹ.")

    poses = max(p.t for p in porteurs)
    sel = sur_le_kevesh(avoda, *SEL, 0.12)
    avoda.etape(poses, "Tamid 4:3", fr="Et ils les salent.", en="And they salt them.", he="וּמְלָחוּם.")
    saleurs = {2: (1, 0), 3: (4, 5, 6)}
    for k, suivants in saleurs.items():
        saleur = porteurs[k]
        saleur.attend(jusqu_a=poses + (3.0 if k == 3 else 5.0)).va([(SEL[0] + 0.7, SEL[1] + (-0.9 if k == 3 else 0.9))]).regarde(SEL).fait(2.6, suivre_de({"r": lambda t: sel}))
        for charge in (k, *suivants):
            saleur.va([(X_DU_PORTEUR + 0.1, Y_DES_CHARGES[charge])]).se_tourne(180.0).fait(2.8, semer_le_sel(sur_le_kevesh(avoda, X_DE_POSE, Y_DES_CHARGES[charge])))
    ordre = sorted(range(9), key=lambda k: (k in saleurs, -k))
    libre = poses + 0.5
    for rang, k in enumerate(ordre):
        partant = porteurs[k]
        partant.attend(jusqu_a=max(partant.t, libre))
        libre = partant.t + 1.9
        i, rangee = rang % 5, rang // 5
        partant.va([(-40.2, Y_DES_CHARGES[k] - 0.8), (-40.0, -53.8), (-42.5, -56.0), (-49.0, -56.0 if rangee == 0 else -53.6), (-58.5 + 2.3 * i, -56.0 if rangee == 0 else -52.6)])
    avoda.etape(poses + 9.0, "Tamid 4:3", du_matin=True, fr="Puis ils redescendent, et vont à la Lishkat HaGazit lire le Shema.",
                en="Then they come down, and go to the Lishkat HaGazit to recite the Shema.", he="וְיָרְדוּ וּבָאוּ לָהֶם לְלִשְׁכַּת הַגָּזִית, לִקְרוֹת אֶת שְׁמַע.")
