import beit_hamikdash_gestes as G
from beit_hamikdash_visite import Z_AZ, Z_BAT
from blockout.primitives.parametres import Z_MAARAKHA

from ..corps import Gabarit, _alea
from ..habillage import lier
from ..maillage import Maillage
from ..matieres import bois, metal
from ..ustensiles import MACHTA_DE_CHAQUE_JOUR, machta
from ..mise_en_scene import BATTEMENT, MESURES, ecouter, priere, repere_vers
from ..tenues import fidele
from ..role import LEVIIM_INSTRUMENTS, Role, _levi, cohen_en_pose, role_en_pose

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
    ]


VUES = [
    # Face au Kiyor, entre la Mer de bronze et l'autel : de plus loin, l'un ou l'autre le cache.
    dict(id="vue_kiddoush_yadayim", position=(-54.8, -29.2, Z_AZ), cap=105, tangage=-4),
    # Les Léviim font face au Sanctuaire ; neuf amot entre l'autel et le Doukhan ne cadrent pas les douze de face.
    dict(id="vue_leviim", position=(-20.5, -30.0, Z_AZ), cadre=["leviim"]),
    # De dos, l'autel devant lui : depuis le seuil de Nikanor, dans l'Ezrat Israël.
    dict(id="vue_anshei_maamad", position=(-1.5, -26.5, Z_AZ - 2.5), cap=180),
]
