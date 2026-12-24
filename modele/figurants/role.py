from typing import NamedTuple

from beit_hamikdash_visite import Z_AZ

from .corps import Gabarit, _alea
from .ustensiles import kinor, tziltzal
from .mise_en_scene import BATTEMENT, MESURES, TEKIA, Stade, frapper, jouer_kinor, repere_cymbale, repere_kinor, tenir
from .bigdei_kehouna import cohen
from .genere import passer_son_tour
from .pris_en_pose import (asperger_en_pose, chanter_en_pose, donner_sur_la_corne, frapper_en_pose, jeter_le_sang, pincer,
                           porter_en_pose, prendre_en_pose, preparer_la_meche, sonner_en_pose, veiller)
from .tenues import fidele, levi


class Role(NamedTuple):
    nom: str
    concept: str
    batir: object
    geste: object = None
    ou: tuple = None
    cap: float = 0.0
    duree: float = 16.0
    trajet: Stade = None
    foulee: float = 1.35
    vitesse: float = 1.15
    sol_haut: float = Z_AZ
    famille: str = None
    accessoires: tuple = ()
    # Debout sur ce qu'elle porte elle-même (une bima, ses marches) : `ou` donne son sol, qu'aucun rayon ne trouverait.
    sol_porte: bool = False


# Un objet que personne ne tient, posé une fois pour toutes : `batir` rend son objet Blender, `ou` en amot.
class Objet(NamedTuple):
    nom: str
    concept: str
    batir: object
    ou: tuple
    cap: float = 0.0


LEVIIM_Y = (-23.5, -20.0, -16.5, -13.0, -9.5, -6.0, 6.0, 9.5, 13.0, 16.5, 20.0, 23.5)
# Neuf kinorot, deux nevalim, un tziltzal : les douze qu'on ne descend jamais au-dessous (Arakhin 2:3-6).
LEVIIM_INSTRUMENTS = ("kinor",) * 4 + ("nevel", "kinor", "tziltzal", "nevel") + ("kinor",) * 4


def _levi(k, genre):
    nom = f"leviim_{k + 1}"
    cap = 180.0 + 10.0 * (_alea(nom, 3) - 0.5)
    return _musicien(nom, "leviim", genre, (-13.15, LEVIIM_Y[k], Z_AZ), cap, famille="leviim")


# Un figurant photographié dans son geste (pris_en_pose.py). Plusieurs se partagent une pose : `taille` et `miroir` les distinguent,
# `avance`, en secondes, décale leur geste.
class EnPose(NamedTuple):
    pose: str
    geste: object
    taille: float = 1.0
    miroir: bool = False
    avance: float = 0.0
    # Ce que le sol monte vers sa gauche et vers l'avant, en part.
    pente: tuple = (0.0, 0.0)
    # Un double partage tout, l'ustensile compris : l'or et l'argent ne se doublent pas l'un l'autre.
    ustensile: str = ""


# Jamais deux voisins du même visage ; l'avance garde la mesure, à un cheveu près.
# Relevé sous le tas de sel, du sud au nord.
PENTE_DU_KEVESH = 0.295

EN_POSE = {
    "leviim_1": EnPose("levi_kinnor_ancien", pincer),
    "leviim_2": EnPose("levi_kinnor_jeune", pincer),
    "leviim_3": EnPose("levi_kinnor", pincer, 0.98, avance=5 * BATTEMENT + 0.02),
    "leviim_4": EnPose("levi_kinnor_ancien", pincer, 0.97, avance=3 * BATTEMENT + 0.03),
    "leviim_5": EnPose("levi_nevel", pincer),
    "leviim_6": EnPose("levi_kinnor", pincer),
    "leviim_7": EnPose("levi_tziltzal", frapper_en_pose),
    "leviim_8": EnPose("levi_nevel", pincer, 0.97, avance=6 * BATTEMENT + 0.02),
    "leviim_9": EnPose("levi_kinnor_jeune", pincer, 0.97, avance=7 * BATTEMENT + 0.04),
    "leviim_10": EnPose("levi_kinnor_ancien", pincer, 1.02, avance=10 * BATTEMENT + 0.01),
    "leviim_11": EnPose("levi_kinnor", pincer, 1.03, avance=9 * BATTEMENT + 0.05),
    "leviim_12": EnPose("levi_kinnor_jeune", pincer, 1.02, avance=12 * BATTEMENT + 0.02),
    "tzoarei_haleviim_1": EnPose("levi_enfant", chanter_en_pose),
    "tzoarei_haleviim_2": EnPose("levi_enfant", chanter_en_pose, 0.95, miroir=True, avance=4 * BATTEMENT),
    "shomer_levi": EnPose("levi_garde", veiller),
    "zerika": EnPose("cohen_zerika", jeter_le_sang),
    "bigdei_zahav_1": EnPose("cohen_gadol_assis", porter_en_pose),
    "bigdei_zahav_4": EnPose("cohen_gadol_bokhe", porter_en_pose),
    "bigdei_zahav_6": EnPose("cohen_gadol_nerot", preparer_la_meche),
    "bigdei_lavan_1": EnPose("cohen_gadol_hazaa", porter_en_pose),
    "bigdei_lavan_2": EnPose("cohen_gadol_viduy_par", porter_en_pose),
    "bigdei_lavan_3": EnPose("cohen_gadol_goral", porter_en_pose),
    "bigdei_lavan_4": EnPose("cohen_gadol_machta", porter_en_pose),
    "bigdei_lavan_5": EnPose("cohen_gadol_hazaa", asperger_en_pose, ustensile="mizrak"),
    "bigdei_lavan_6": EnPose("cohen_gadol_hazaa", donner_sur_la_corne, ustensile="mizrak"),
    "bigdei_lavan_7": EnPose("cohen_gadol_kore", porter_en_pose),
    "sair_hamishtaleach": EnPose("cohen_gadol_viduy_seir", porter_en_pose),
    "bigdei_zahav_2": EnPose("cohen_gadol_zahav", porter_en_pose),
    "bigdei_zahav_3": EnPose("cohen_gadol_zahav", porter_en_pose),
    "bigdei_zahav_5": EnPose("cohen_gadol_zahav", jeter_le_sang, ustensile="mizrak"),
    "kiddoush_yadayim": EnPose("cohen_kiddoush", porter_en_pose),
    "melihat_haevarim": EnPose("cohen_melach", porter_en_pose, pente=(-PENTE_DU_KEVESH, 0.0)),
    "siddour_hamaarakha": EnPose("cohen_gizra", porter_en_pose),
    "hatavat_hanerot": EnPose("cohen_nerot", preparer_la_meche),
    "aliyat_hakevesh": EnPose("cohen_machta", porter_en_pose, pente=(0.0, PENTE_DU_KEVESH)),
    "bazikhin_1": EnPose("cohen_bazikh", porter_en_pose, ustensile="argent"),
    "bazikhin_2": EnPose("cohen_bazikh_jeune", porter_en_pose, ustensile="argent"),
    "bazikhin_3": EnPose("cohen_bazikh", porter_en_pose, 0.96, avance=5.3, ustensile="argent"),
    "bazikhin_4": EnPose("cohen_bazikh_jeune", porter_en_pose, 1.03, avance=7.1, ustensile="argent"),
    "bazikhin_5": EnPose("cohen_bazikh_jeune", porter_en_pose, 0.98, avance=2.9, ustensile="or"),
    "bazikhin_6": EnPose("cohen_bazikh", porter_en_pose, 1.02, avance=8.7, ustensile="or"),
    "bazikhin_7": EnPose("cohen_bazikh_jeune", porter_en_pose, 1.01, avance=11.3, ustensile="or"),
    "bazikhin_8": EnPose("cohen_bazikh", porter_en_pose, 0.97, avance=13.9, ustensile="or"),
    "hallel_bepessah_1": EnPose("cohen_tokea", sonner_en_pose),
    "hallel_bepessah_2": EnPose("cohen_tokea", sonner_en_pose, 0.97, miroir=True, avance=1.1),
    "tekiot_shaar_hamayim_1": EnPose("cohen_tokea", sonner_en_pose),
    "tekiot_shaar_hamayim_2": EnPose("cohen_tokea", sonner_en_pose, 0.97, miroir=True, avance=1.1),
    "tokei_hatzotzrot_1": EnPose("cohen_tokea", sonner_en_pose),
    "tokei_hatzotzrot_2": EnPose("cohen_tokea", sonner_en_pose, 0.97, miroir=True, avance=1.1),
    "aravot_2": EnPose("cohen_tokea", sonner_en_pose, 1.01, avance=0.6),
    "aravot_3": EnPose("cohen_tokea", sonner_en_pose, 0.98, miroir=True, avance=1.7),
    "leviim_hamaalot_1": EnPose("levi_kinnor_ancien", pincer),
    "leviim_hamaalot_2": EnPose("levi_nevel", pincer),
    "leviim_hamaalot_3": EnPose("levi_kinnor_jeune", pincer),
    "leviim_hamaalot_4": EnPose("levi_tziltzal", frapper_en_pose),
    "leviim_hamaalot_5": EnPose("levi_kinnor", pincer),
    "leviim_hamaalot_6": EnPose("levi_kinnor_ancien", pincer, 0.97, avance=5 * BATTEMENT + 0.02),
    "leviim_hamaalot_7": EnPose("levi_nevel", pincer, 0.98, miroir=True, avance=3 * BATTEMENT + 0.03),
    "leviim_hamaalot_8": EnPose("levi_kinnor", pincer, 0.98, avance=7 * BATTEMENT + 0.04),
    "leviim_hamaalot_9": EnPose("levi_kinnor_ancien", pincer, 1.02, avance=9 * BATTEMENT + 0.05),
    "leviim_hamaalot_10": EnPose("levi_tziltzal", frapper_en_pose, 0.97, miroir=True, avance=0.03),
    "leviim_hamaalot_11": EnPose("levi_nevel", pincer, 1.02, avance=6 * BATTEMENT + 0.02),
    "leviim_hamaalot_12": EnPose("levi_kinnor_jeune", pincer, 0.97, avance=4 * BATTEMENT + 0.03),
    "leviim_hamaalot_13": EnPose("levi_kinnor", pincer, 1.03, avance=10 * BATTEMENT + 0.04),
    "leviim_hamaalot_14": EnPose("levi_nevel", pincer, 0.96, miroir=True, avance=9 * BATTEMENT + 0.05),
    "leviim_hamaalot_15": EnPose("levi_kinnor_jeune", pincer, 1.02, avance=12 * BATTEMENT + 0.01),
}


def role_en_pose(nom, concept, ou, cap, **reglages):
    return Role(nom, concept, lambda: prendre_en_pose(nom, EN_POSE[nom].pose, EN_POSE[nom].pente), EN_POSE[nom].geste, ou, cap, **reglages)


def cohen_en_pose(nom, age, ou, cap, concept=None, **reglages):
    """Les autres cohanim de la troupe gardent le visage qu'ils avaient."""
    role = role_en_pose(nom, concept or nom, ou, cap, famille="cohanim", **reglages)

    def batir():
        passer_son_tour("cohen", age)
        return role.batir()
    return role._replace(batir=batir)


def gabarit_de_musicien(nom):
    age = 0.42 + 0.45 * _alea(nom, 0)
    return Gabarit(1.66 + 0.14 * _alea(nom, 1), age=age, peau="old_caucasian_male" if age > 0.78 else "middleage_caucasian_male")


def _musicien(nom, concept, genre, ou, cap, famille=None):
    if nom in EN_POSE:
        return role_en_pose(nom, concept, ou, cap, duree=MESURES * BATTEMENT, famille=famille)

    gabarit = gabarit_de_musicien(nom)
    age = gabarit.age
    retard = 0.06 * (_alea(nom, 2) - 0.5)
    echelle = 1.35 if genre == "nevel" else 1.0

    def batir():
        h = levi(nom, gabarit, gris=age > 0.72)
        if genre == "tziltzal":
            for cote in ("l", "r"):
                tenir(h, f"tziltzal_{cote}", tziltzal, f"hand_{cote}", repere_cymbale(h, cote))
        else:
            tenir(h, genre, lambda mm, r: kinor(mm, r, echelle), "spine_03", repere_kinor(h, echelle))
        return h

    if genre == "tziltzal":
        geste = lambda h, a, horloge, t: frapper(h, a, horloge, t, retard)
    else:
        geste = lambda h, a, horloge, t: jouer_kinor(h, a, horloge, t, echelle, retard)
    return Role(nom, concept, batir, geste, ou, cap, duree=MESURES * BATTEMENT, famille=famille)


def _israelite(nom, geste, ou, cap, concept, tete=None, apres=None):
    age = 0.30 + 0.60 * _alea(nom, 0)
    gabarit = Gabarit(1.64 + 0.18 * _alea(nom, 1), age=age, poids=0.35 + 0.35 * _alea(nom, 2),
                      peau="old_caucasian_male" if age > 0.8 else "middleage_caucasian_male")
    tete = tete or ("talith" if _alea(nom, 3) < 0.25 else "chapeau" if _alea(nom, 3) > 0.8 else "kippa")

    def batir():
        h = fidele(nom, "costume", gabarit, gris=age > 0.7, tete=tete)
        return apres(h) if apres else h
    return Role(nom, concept, batir, geste, ou, cap)


def _un_cohen(nom, ages=(0.35, 0.45)):
    age = ages[0] + ages[1] * _alea(nom, 0)
    return cohen(nom, Gabarit(1.66 + 0.14 * _alea(nom, 1), age=age), gris=age > 0.72)


def _tokea(nom, concept, ou, cap):
    return cohen_en_pose(nom, 0.45 + 0.3 * _alea(nom, 0), ou, cap, concept, duree=TEKIA)
