from mathutils import Matrix, Vector

import beit_hamikdash_gestes as G
from beit_hamikdash_visite import Z_AZ, Z_BAT
from blockout.primitives.parametres import Z_MAARAKHA

from ..betes import DEMI_EPAISSEUR_DU_SEH, poser_seh, seh_akoud
from ..corps import Gabarit, _alea
from ..genere import plier_la_robe
from ..habillage import lier, porter
from ..maillage import Maillage
from ..matieres import bois, metal
from ..ustensiles import MACHTA_DE_CHAQUE_JOUR, machta, mizrak
from ..mise_en_scene import BATTEMENT, MESURES, Accessoire, dans_la_poigne, ecouter, priere, repere_vers, vers_la_figure
from ..shechita import RAYON_DU_MANCHE_DE_SAKIN, baisse_les_mains_autour, sakin, shechita
from ..tenues import fidele
from ..role import LEVIIM_INSTRUMENTS, Role, _levi, _un_cohen, cohen_en_pose, role_en_pose

# Sur le palier de la pierre de la Menora (Tamid 3:9 ; kelim.py), les orteils à son bord, les doigts de la main droite à la
# mèche de la première lampe au nord du milieu quand il regarde l'ouest.
SUR_LA_PIERRE_DE_LA_MENORA = (-124.08, -7.725, Z_BAT + 0.9)
# Au bord du tas (Kevesh_melach, mizbeach.py).
PRES_DU_SEL = (-42.15, -46.2, 3.0)
SUR_LE_KEVESH = (-38.0, -40.0, 4.83)

# À terre, dans l'Ezrat Israël au pied du Doukhan : la tête à hauteur des pieds des Léviim (Arakhin 2:6, R. Eliézer ben Yaakov).
def _tzoar(k, y):
    nom = f"tzoarei_haleviim_{k + 1}"
    return role_en_pose(nom, "tzoarei_haleviim", (-10.4, y, Z_AZ), 180.0 + 8.0 * (_alea(nom, 3) - 0.5), duree=MESURES * BATTEMENT)


# « נָטַל מַחְתַּת הַכֶּסֶף וְעָלָה לְרֹאשׁ הַמִּזְבֵּחַ » (Tamid 1:4) : le poing au bout du manche, le bassin en avant.
def _porteur_de_la_machta():
    role = cohen_en_pose("aliyat_hakevesh", 0.62, SUR_LE_KEVESH, 90.0)

    def batir():
        h = role.batir()
        prise, axe = h.manche
        pelle, braises = Maillage(), Maillage()
        machta(pelle, braises, repere_vers(prise, axe, G.HAUT), MACHTA_DE_CHAQUE_JOUR._replace(manche_derriere_la_prise=0.03))
        lier(h, pelle, "aliyat_hakevesh_machta", metal(), "buste")
        lier(h, braises, "aliyat_hakevesh_gehalim", bois(), "buste")
        return h
    return role._replace(batir=batir)


# Un des cinq postes des Léviim aux portes de l'Azara (Middot 1:1), hors de la porte, sur le palier des quinze marches,
# devant l'אוּלָם de Nikanor.
def _shomer_levi():
    return role_en_pose("shomer_levi", "shomer_levi", (17.0, 4.0, Z_AZ), 0.0, duree=24.0)


# « רֹאשׁוֹ לַדָּרוֹם וּפָנָיו לַמַּעֲרָב, הַשּׁוֹחֵט עוֹמֵד בַּמִּזְרָח וּפָנָיו לַמַּעֲרָב. שֶׁל שַׁחַר הָיָה נִשְׁחָט עַל קֶרֶן צְפוֹנִית מַעֲרָבִית, עַל טַבַּעַת שְׁנִיָּה » (Tamid 4:1) :
# le premier anneau de la deuxième rangée (le Mefaresh). La visite les mène au coin nord-est pour celui du soir.
GORGE_DU_TAMID = (-50.0, 18.6, Z_AZ)
# Ce que tient celui qui l'a gagné, « מִי שֶׁזָּכוּ בָּאֵבָרִים אוֹחֲזִים בּוֹ » : une patte avant contre une patte arrière.
PATTES_DU_TAMID = (-51.05, 19.45, Z_AZ)
SHOCHET_DU_TAMID, MEKABEL_DU_TAMID, OHEZ_DU_TAMID = (-48.6, 18.6, Z_AZ), (-51.0, 17.85, Z_AZ), (-52.1, 20.1, Z_AZ)


def _shechitat_hatamid():
    def vers(ou, cap, point, sol, hauteur):
        return vers_la_figure(ou, cap, point, sol) + Vector((0.0, 0.0, hauteur))

    def gorge(a_ou_h):
        return vers(SHOCHET_DU_TAMID, 180.0, GORGE_DU_TAMID, a_ou_h.sol, DEMI_EPAISSEUR_DU_SEH)

    def coupe(a_ou_h):
        return vers(MEKABEL_DU_TAMID, 37.0, GORGE_DU_TAMID, a_ou_h.sol, 0.05) + Vector((0.0, 0.10, 0.0))

    def batir_le_shochet():
        h = _un_cohen("shechitat_hatamid_1")
        poser_seh(h, "shechitat_hatamid_1_seh", seh_akoud(gorge(h)))
        return plier_la_robe(h)

    def batir_le_mekabel():
        h = plier_la_robe(_un_cohen("shechitat_hatamid_2"))
        or_ = Maillage()
        mizrak(or_, Matrix.Translation(coupe(h)))
        porter(h, or_, "shechitat_hatamid_2_mizrak")
        return h

    def role(k, batir, geste, ou, cap):
        return Role(f"shechitat_hatamid_{k}", "shechitat_hatamid", batir, geste, ou, cap, famille="cohanim")

    return [role(1, batir_le_shochet, lambda h, a, horloge, t: shechita(gorge(a))(h, a, horloge, t), SHOCHET_DU_TAMID, 180.0)._replace(
                accessoires=(Accessoire("sakin", sakin, dans_la_poigne("r", RAYON_DU_MANCHE_DE_SAKIN)),)),
            role(2, batir_le_mekabel, lambda h, a, horloge, t: baisse_les_mains_autour(coupe(a), 0.10, 0.05)(h, a, horloge, t), MEKABEL_DU_TAMID, 37.0),
            role(3, lambda: plier_la_robe(_un_cohen("shechitat_hatamid_3")),
                 lambda h, a, horloge, t: baisse_les_mains_autour(vers(OHEZ_DU_TAMID, -32.0, PATTES_DU_TAMID, a.sol, 0.12), 0.045, 0.02)(h, a, horloge, t),
                 OHEZ_DU_TAMID, -32.0)]


# « וּבַמִּקְדָּשׁ עַל גַּבֵּי רָאשֵׁיהֶן » (Tamid 7:2) : les mains plus hautes que la tête, les paumes vers le peuple.
def nesiat_kapayim(h, a, horloge, t):
    def main(cote, s):
        au_dessus = a.au("spine_03", Vector((0.17 * s, -0.17, h.z_tete + 0.05 + 0.01 * horloge.onde(t, 5.3))))
        return [G.bras(a, cote, au_dessus, lambda poses: a.dans("spine_03", poses, Vector((s, -0.15, -0.45)))),
                G.paume(a, cote, G.DEVANT - G.HAUT * 0.3), G.doigts(a, cote, 0.04, 0.05)]
    return G.composer(G.debout(a, horloge, t, _alea(h.nom, 5), regard=0.0), G.tete(flexion=0.12), *main("l", 1.0), *main("r", -1.0))


# « בָּאוּ וְעָמְדוּ עַל מַעֲלוֹת הָאוּלָם » (Tamid 7:2) : sur la plus haute, face au peuple. Leur nombre : CHOIX.
def _birkat_cohanim():
    def debout(k, y):
        nom = f"birkat_cohanim_{k + 1}"
        return Role(nom, "birkat_cohanim", lambda: _un_cohen(nom), nesiat_kapayim, (-73.6 + 0.5 * _alea(nom, 6), y, Z_BAT), 0.0, famille="cohanim")
    return [debout(k, y) for k, y in enumerate((-7.0, -4.2, -1.4, 1.4, 4.2, 7.0))]


# Chaque figure fait un geste du tamid du matin, à l'endroit que la Mishna lui donne ; son nom est son concept.
def roles_du_tamid():
    return [
        # Au Kiyor (Middot 3:6) : main droite sur le pied droit, main gauche sur le pied gauche, penché.
        cohen_en_pose("kiddoush_yadayim", 0.55, (-59.0, -17.4, Z_AZ), 90.0),
        # Le kevesh au sud de l'autel (Middot 3:3) : on monte par la droite, on descend par la gauche (Zeva'him 6:3).
        _porteur_de_la_machta(),
        # Le sang du tamid au coin nord-est (Tamid 4:1).
        cohen_en_pose("zerika", 0.82, (-20.5, 4.6, Z_AZ), 142.0),
        # Les membres salés sur la moitié basse du kevesh, à l'ouest, où le sel est posé (Tamid 4:3).
        cohen_en_pose("melihat_haevarim", 0.50, PRES_DU_SEL, 180.0),
        # Le bois monté sur l'autel pour la ma'arakha, dressée à l'est (Tamid 2:3-4).
        cohen_en_pose("siddour_hamaarakha", 0.42, (-26.0, -9.0, Z_MAARAKHA), 180.0),
        cohen_en_pose("hatavat_hanerot", 0.58, SUR_LA_PIERRE_DE_LA_MENORA, 180.0),
    ] + [_levi(k, genre) for k, genre in enumerate(LEVIIM_INSTRUMENTS)] + [
        _tzoar(0, 3.2), _tzoar(1, -3.2),
        # Les anshei ma'amad, debout sur leur korban dans l'Ezrat Israël (Ta'anit 4:2 ; Middot 5:1).
        Role("anshei_maamad_1", "anshei_maamad",
             lambda: fidele("anshei_maamad_1", "costume", Gabarit(1.76, age=0.68), tete="talith"), priere,
             (-5.0, -26.0, Z_AZ), 180.0),
        Role("anshei_maamad_2", "anshei_maamad",
             lambda: fidele("anshei_maamad_2", "costume", Gabarit(1.69, age=0.85, peau="old_caucasian_male"), gris=True),
             ecouter, (-5.5, 24.0, Z_AZ), 186.0),
    ] + _shechitat_hatamid() + _birkat_cohanim() + [_shomer_levi()]


VUES = [
    # Face au Kiyor, entre la Mer de bronze et l'autel : de plus loin, l'un ou l'autre le cache.
    dict(id="vue_kiddoush_yadayim", position=(-54.8, -29.2, Z_AZ), cap=105, tangage=-4),
    # Les Léviim font face au Sanctuaire ; neuf amot entre l'autel et le Doukhan ne cadrent pas les douze de face.
    dict(id="vue_leviim", position=(-20.5, -30.0, Z_AZ), cadre=["leviim"]),
    # De dos, l'autel devant lui : depuis le seuil de Nikanor, dans l'Ezrat Israël.
    dict(id="vue_anshei_maamad", position=(-1.5, -26.5, Z_AZ - 2.5), cap=180),
]
