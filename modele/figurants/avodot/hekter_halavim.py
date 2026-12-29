"""La nuit : les graisses et les membres au feu jusqu'à l'aube ; deux cohanim les retournent sur la ma'arakha (Berakhot 1:1 ; Rambam Temidin 1:6)."""
import math

from mathutils import Matrix, Vector

from ..gestes_de_service import montee, porter_un_manche, repere_du_manche
from ..kelim import RAYON_DU_LONG_MANCHE, evar_consume, tzinora
from ..partition import ECART_AU_LACHER
from .dishun_hamizbeach import LES_DENTS_HAUTES, au_bout_de_la_fourche, piquer
from .lieux import GEDOLA, sur_le_mizbeach


def _retourner(cohen, evar, tour):
    """Piqué, soulevé, retourné sur l'autre face, et laissé un peu plus loin."""
    debut, duree, ici = cohen.t, 5.0, evar.matrice_a(cohen.t)
    la = cohen.avoda.sol.repos(Matrix.Translation(ici.translation + Vector((0.0, (0.24, -0.24, 0.12)[tour], 0.0))) @ Matrix.Rotation(math.pi, 4, "X") @ ici.to_3x3().to_4x4(), evar.forme[0])
    cohen.fait(duree, piquer(ici.translation))

    def en_l_air(t):
        u = (t - debut) / duree
        va = montee(u, 0.44, 0.62)
        place = ici.translation.lerp(la.translation, va)
        place.z += 0.16 * math.sin(math.pi * va)
        bascule = (Matrix.Rotation(math.pi * va, 3, "X") @ ici.to_3x3()).to_quaternion().slerp(la.to_quaternion(), va)
        return Matrix.Translation(place) @ bascule.to_matrix().to_4x4()
    evar.prises.append(evar.prises[-1]._replace(debut=debut, matrice=en_l_air, joueur=None))


def hekter_halavim(avoda):
    avoda.recul = 4.4
    avoda.etape(0.0, "Berakhot 1:1", fr="Les graisses et les membres du jour brûlent toute la nuit, jusqu'à l'aube.", en="The fats and limbs of the day burn all night, until dawn.",
                he="הֶקְטֵר חֲלָבִים וְאֵבָרִים, מִצְוָתָן עַד שֶׁיַּעֲלֶה עַמּוּד הַשַּׁחַר.")
    for k, (x, depart) in enumerate(((-34.0, -40.5), (-29.4, -27.0))):
        cohen = avoda.joueur(f"mehapekh_{k + 1}", (depart, -19.0, 8.83), 90.0)
        fourche = avoda.chose_tenue(f"tzinora_{k + 1}", tzinora, cohen, repere_du_manche(RAYON_DU_LONG_MANCHE))
        cohen.tient(porter_un_manche(RAYON_DU_LONG_MANCHE, LES_DENTS_HAUTES)).attend(duree=1.0 + 3.0 * k)
        evar = avoda.chose(f"evar_{k + 1}", evar_consume, Matrix.Translation(sur_le_mizbeach(x + 0.4, GEDOLA[2] - 0.6, 0.12))).deja_tombee(avoda.sol)
        tombe = evar.matrice_a(0.0)
        cohen.va([(x, -16.6), (x + 0.2, -14.9)]).se_tourne(88.0)
        prise = cohen.t + 2.0
        cohen.fait(4.0, piquer(tombe.translation))
        evar.tenu(cohen, au_bout_de_la_fourche(), des=prise, ecart=ECART_AU_LACHER)
        cohen.va([(x, -14.4)]).se_tourne(90.0)
        au_feu = avoda.sol.repos(Matrix.Translation(sur_le_mizbeach(x, GEDOLA[2] + 0.7, 0.75)), evar.forme[0])
        lache = cohen.t + 2.0
        cohen.fait(4.0, piquer(au_feu.translation))
        evar.pose_en(au_feu, des=lache)
        if k == 0:
            avoda.etape(cohen.t, "Rambam Temidin 1:6", fr="Ce que le feu n'a pas consumé, ils le retournent toute la nuit.", en="What the fire has not consumed they turn over, all through the night.",
                        he="וְאֵיבָרִין וְאֵימוּרִין שֶׁלֹּא נִתְאַכְּלוּ… מְהַפְּכִין בָּהֶן כָּל הַלַּיְלָה עַד הַבֹּקֶר.")
        for tour in range(3):
            cohen.attend(duree=2.0 + 1.2 * k)
            _retourner(cohen, evar, tour)
        cohen.va([(x + (-2.0 if k == 0 else 2.4), -17.5), (depart, -19.0)]).se_tourne(90.0).attend(duree=3.0)
