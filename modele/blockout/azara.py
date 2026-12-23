import math

from .primitives.parametres import Z_AZ, Z_EZI, Z_EZN
from .primitives.taille_des_cours import parement
from .primitives.matieres import (MAT_ARGENT, MAT_BRONZE, MAT_CEDRE, MAT_CHENE, MAT_MEHITZA, MAT_NEHOSHET,
                                  MAT_NEHOSHET_MARTELE, MAT_OR, MAT_PIERRE, MAT_SOL)
from .primitives.volumes import alea, box, cone, crochet, cyl, mur_perce, revolution, revolution_axe
from .primitives.gravures import largeur_gravure, timora
from .primitives.ouvrages import (CHAMBRANLE_CORNICHE, CHAMBRANLE_FILET, CHAMBRANLE_LISERE, CORNICHE,
                                  FILET_EPAISSEUR, FILET_PART, LISHKA_DEBORD, baie_de_shaar,
                                  battants, massif_evide, poseur, shaar, vantail)
from .ezrat_nashim import EIL_NIKANOR, X_ULAM_NIKANOR


# ----------------------------------------------------------------------------
# 20 — AZARA (187 × 135), Middot 5:1–2
# ----------------------------------------------------------------------------
AX0, AX1, AY0, AY1 = -187, 0, -67.5, 67.5
X_DOUKHAN = AX1 - 13.5       # pied de la volée : marche d'une ama puis trois demies, sur 2,5 amot de large
H_MUR = 25
T = 5   # épaisseur des murs
# Un cadre de porte s'arrête sous le couronnement du mur : au-dessus, c'est le larmier
# qui sort le plus et lui qui porte l'ombre. `CORNICHE` se cote depuis la crête.
SOUS_CORNICHE = Z_AZ + H_MUR + min(zb for zb, _, _ in CORNICHE)
box("EzratIsrael_sol", X_DOUKHAN, AX1, AY0, AY1, Z_EZI - 1, Z_EZI, "20_Azara", MAT_SOL())
# L'Azara et l'Ezrat Nashim sont des terrasses taillées dans le Har HaBayit, pas des
# dalles posées en l'air : hors de leurs murs le sol retombe à Z_HAR. Sans la masse
# qui les porte, les murs, les chambres d'angle et les quatre lishkot du pourtour
# flottaient — 13,5 amot au-dessus du dallage, visible plein cadre au plan 1.
# Deux blocs et non un : le mur est de l'Azara (x 0..5) descend déjà à Z_EZN, une
# masse qui monterait à Z_AZ sous lui lui donnerait une face coplanaire.
# Chaque podium s'arrête UNE AMA sous sa terrasse, et le dallage fait sa croûte sur
# toute son emprise, murs compris. Deux faces coplanaires ne se départagent pas : le
# rayon qui repart du dallage retombe aussitôt sur la face jumelle, et Cycles rendait
# l'Azara et l'Ezrat Nashim en noir plein. Le podium de l'Ezrat Israël le faisait
# déjà juste ; les deux autres montaient au ras de leur sol.
# Le dallage de l'Azara, les deux podiums et le sol de l'Ezrat Nashim sont posés plus bas,
# « SOUS L'AZARA », une fois connus les vides qu'y creusent la mesiba et le shit.
# Chambres sous l'Ezrat Israël : « וּלְשָׁכוֹת הָיוּ תַחַת עֶזְרַת יִשְׂרָאֵל, וּפְתוּחוֹת לְעֶזְרַת הַנָּשִׁים,
# שֶׁשָּׁם הַלְוִיִּם נוֹתְנִים כִּנּוֹרוֹת וּנְבָלִים וּמְצִלְתַּיִם וְכָל כְּלֵי שִׁיר » (Middot 2:6). Avec elles,
# les deux de Shekalim 5:6, que nul ne situe — « צְרִיכָה עִיּוּן בְּאֵיזֶה מָקוֹם הָיְתָה עוֹמֶדֶת » (Raavad,
# dans Melekhet Shelomoh sur Tamid 3:5) : CHOIX, sur « אולי גם הן נפתחו לעזרת נשים » (Mishnat
# Eretz Israël). Les Léviim de part et d'autre des marches, où ils montent avec leurs
# instruments ; HaKelim au nord, 'Hashaïm au sud, au-delà : CHOIX.
# Sous l'Ezrat Israël seulement — « מְקוֹם דְּרִיסַת יִשְׂרָאֵל אַחַת עֶשְׂרֵה אַמָּה » (Middot 5:1) ; le
# Doukhan et ses marches commencent à l'ouest —, du sol de l'Ezrat Nashim au dallage d'au-dessus.
# Chacune a ses murs d'une demi-ama : taillée dans le podium, elle n'aurait pour parois que
# ses blocs, et la visite ne saurait pas qu'on y est entré.
# Portes 3 × 6 : la cote de Middot 2:3 n'est pas pour elles (voir PORTE_LISHKA) ; CHOIX.
X_EZI = AX1 - 11
MUR_LISHKA_EZI = 0.5
H_PORTE_EZI = 6
# Un cadre de porte prend `cadre` + 0,9 de chaque côté : à CADRE_LISHKA_EN, celui des Léviim
# entrait dans la plus basse marche et chevauchait celui de HaKelim.
CADRE_LISHKA_EZI = 0.6
# Nom, emprise en y murs compris, centre de la porte.
LISHKOT_EZI = (("Leviim_N", 13.5, 20.5, 17.75), ("HaKelim", 20.5, 32.5, 24.0),
               ("Leviim_S", -20.5, -13.5, -17.75), ("Chashaim", -32.5, -20.5, -24.0))
massif_evide("Podium_ezrat_israel", X_DOUKHAN, AX1, AY0 - T, AY1 + T, Z_EZN, Z_EZI - 1,
             [(X_EZI, AX1, y0, y1, Z_EZN, Z_EZI - 1) for _, y0, y1, _ in LISHKOT_EZI], "00_HarHabayit")
# Le seuil de Nikanor : le sol de l'Ezrat Israël continue dans l'épaisseur du mur, sinon la
# baie ouvre sur le vide entre ses deux vantaux.
box("Nikanor_seuil", AX1, AX1 + T, -5, 5, Z_EZN, Z_EZI, "20_Azara", MAT_SOL())
# Mur est avec la porte de Nikanor (10 × 20) au centre, et au pied les portes des chambres
# sous l'Ezrat Israël.
for _nom, _y0, _y1 in (("Azara_mur_est_S", AY0 - T, -5), ("Azara_mur_est_N", 5, AY1 + T)):
    mur_perce(_nom, AX1, AX1 + T, _y0, _y1, Z_EZN, Z_AZ + H_MUR, "20_Azara",
              [(porte, 3) for _, _, _, porte in LISHKOT_EZI if _y0 < porte < _y1], H_PORTE_EZI)
box("Nikanor_linteau", AX1, AX1 + T, -5, 5, Z_EZI + 20, Z_AZ + H_MUR, "20_Azara")
# Battants rabattus dans l'embrasure, comme ceux du Heikhal : les portes de l'Azara
# sont ouvertes dès l'aube (Tamid 3:7 ; Yoma 3:1-2), et à Kippour pendant l'avoda.
# Fermés, ils bouchaient l'axe est-ouest — la colonne vertébrale du film : les plans
# 6, 13 et 14 finissaient sur deux vantaux de bronze là où le découpage demande
# l'ouverture de l'Oulam au fond. Ils contredisaient aussi la ligne de mire de la
# para adouma (Middot 2:4), que le mur est bas est fait pour dégager.
# Le שער de Nikanor se regarde des DEUX côtés, et c'est le seul du Temple dans ce cas :
# de l'Ezrat Nashim par les quinze marches, et de toute l'Azara par la mire est-ouest
# que Middot 2:4 dégage. Côté Azara, son encadrement est celui des six autres ; ce qui
# l'en sépare est son métal — « חוּץ מִשַּׁעֲרֵי נִיקָנוֹר… מִפְּנֵי שֶׁנְּחֻשְׁתָּן מַצְהִיב » (Middot 2:3).
shaar("Nikanor_ouest", ("y", AX1, -1), 0, Z_EZI, SOUS_CORNICHE, T / 2, "20_Azara", metal=MAT_NEHOSHET(), ressauts=2)
battants("Nikanor_porte", "y", 0, AX1 + T, AX1, Z_EZI, 20, "20_Azara", MAT_NEHOSHET())
# Côté Ezrat Nashim, son אוּלָם (`ULAM_NIKANOR`, dans `ezrat_nashim`) : « וְאֵלַמָּו אֶל־חָצֵר הַחִצוֹנָה » (Ye'hezkel 40:31).
# Les eilim au bout de son creux, « כְּמִין אִילָנוֹת עֲגוּלִין עֲשׂוּיִין מֵאַבְנֵי גָזִית… בִּמְקוֹם מְזוּזוֹת », épais de deux
# amot, « וְעוֹמְדִין בְּסוֹף חֲלַל הָאוּלָם דְּבוּקִים, זֶה לְכוֹתֶל יָמִין וְזֶה לְכוֹתֶל שְׂמֹאל » (Rashi sur 40:9), hauts de
# soixante, « וַיַּעַשׂ אֶת־אֵילִים שִׁשִּׁים אַמָּה » (40:14 et Rashi), et le שער intérieur est « כַּמִּדּוֹת הָאֵלֶּה » (40:32).
# Les dresser à Nikanor, qui est du Second Temple, est un CHOIX. Leurs soixante amot se comptent du sol de l'Ezrat
# Nashim : CHOIX. Entre eux restent les dix amot de la baie (Middot 2:3) : l'אוּלָם en a donc quatorze au-dedans.
# Sa baie a celles du שער qu'il précède, « כַּמִּדּוֹת הָאֵלֶּה » (40:32) : vingt de haut. Les eilim en sont les montants, sans
# ressauts autour d'eux, et le front s'arrête à leur bord : un jambage et son liseré à peine saillants, comme des
# antes ; le jambage, large de cinq, porte un dattier entier dans un panneau, une frise de palmes de bronze court au-dessus, et la corniche fait le tour
# des joues sur trois gradins. Joues, jambages, panneaux, frise, corniche, caissons : CHOIX (Beit HaBe'hira 1:11).
# Le tout tient sous le couronnement du mur, que la mire de Middot 2:4 passe.
ULAM_X0, ULAM_X1 = AX1 + T, X_ULAM_NIKANOR
ULAM_DEDANS = 5 + EIL_NIKANOR
ULAM_BAIE = Z_EZI + 20
ULAM_SOMMET = SOUS_CORNICHE
ULAM_TETE = ULAM_SOMMET - CHAMBRANLE_CORNICHE
ULAM_JAMBAGE, ULAM_NU = 5.2, 0.35
ULAM_DEHORS = ULAM_DEDANS + ULAM_JAMBAGE + CHAMBRANLE_LISERE
ULAM_FACE = ULAM_X1 + ULAM_NU                      # le nu des jambages, d'où sortent frise et corniche
ULAM_FRISE = (ULAM_BAIE + 0.2, ULAM_TETE - 0.6)
EIL_R, EIL_X = EIL_NIKANOR / 2, ULAM_X1 - EIL_NIKANOR / 2
EIL_BASE = [(EIL_R + 0.35, 0.0), (EIL_R + 0.35, 0.5), (EIL_R + 0.2, 0.65), (EIL_R + 0.25, 0.85), (EIL_R, 1.1)]
EIL_Y = ULAM_DEDANS - EIL_R
EIL_SOMMET = Z_EZN + 60
EMPRISE_ULAM = (-ULAM_DEHORS, ULAM_DEHORS)
box("Nikanor_ulam_sol", ULAM_X0, ULAM_X1, -ULAM_DEDANS, ULAM_DEDANS, Z_EZN, Z_EZI, "20_Azara", MAT_SOL())
for _cote, _s in (("S", -1), ("N", 1)):
    box(f"Nikanor_ulam_joue_{_cote}", ULAM_X0, ULAM_X1, *sorted((_s * ULAM_DEDANS, _s * ULAM_DEHORS)), Z_EZN, ULAM_TETE,
        "20_Azara")
# Le toit, et entre les eilim le linteau qui le mène jusqu'au front : les eilim passent à travers.
ULAM_PLAFOND = ULAM_TETE - 1.0                          # au-dessus des ressauts de la baie du fond
box("Nikanor_ulam_toit", ULAM_X0, ULAM_X1 - EIL_NIKANOR, -ULAM_DEDANS, ULAM_DEDANS, ULAM_PLAFOND, ULAM_TETE, "20_Azara")
box("Nikanor_ulam_linteau", ULAM_X1 - EIL_NIKANOR, ULAM_X1, -EIL_Y + EIL_R, EIL_Y - EIL_R, ULAM_BAIE, ULAM_TETE,
    "20_Azara")
# Au fond, la baie de bronze et ses deux ressauts, sans chambranle : c'est l'אוּלָם qui la cadre.
baie_de_shaar("Nikanor_est", ("y", ULAM_X0, 1), 0, Z_EZI, T / 2, "20_Azara", MAT_NEHOSHET(), ressauts=2)


def fenetre_evasee(nom, paroi, u, z0, z1):
    """Fenêtre sur `paroi` = (axe, cote de la face, sens) — 'y' : face est ou ouest, 'x' : flanc."""
    pose = poseur(nom, paroi, "20_Azara", MAT_PIERRE())
    for k, (demi, marge, saillie) in enumerate(((1.35, 0.7, 0.6), (0.95, 0.35, 0.35))):
        for cote, (a, b) in (("g", (u - demi, u - 0.55)), ("d", (u + 0.55, u + demi))):
            pose(f"ressaut_{k}_{cote}", a, b, z0 - marge, z1 + marge, 0.0, saillie)
        pose(f"ressaut_{k}_haut", u - demi, u + demi, z1, z1 + marge, 0.0, saillie)
        pose(f"ressaut_{k}_bas", u - demi, u + demi, z0 - marge, z0, 0.0, saillie)
    pose("cloison", u - 0.55, u + 0.55, z0, z1, 0.0, 0.05, MAT_MEHITZA())
    for k in range(1, 4):
        z = z0 + k * (z1 - z0) / 4
        pose(f"barreau_{k}", u - 0.55, u + 0.55, z - 0.06, z + 0.06, 0.05, 0.14, MAT_NEHOSHET())
    pose("appui", u - 1.6, u + 1.6, z0 - 1.1, z0 - 0.7, 0.0, 0.8)


def palme_de_bronze(nom, paroi, u, z0, h):
    """Timora de bronze appliquée sur `paroi` : `timora` taille dans la face, la plaque en sort ici d'un rien."""
    axe, nu, sens = paroi
    timora(nom, (axe, nu + sens * 0.08, sens), u, z0, h, "20_Azara", MAT_NEHOSHET())


PANNEAU_BORD, PANNEAU_SAILLIE, STIPE_PAS = 0.35, 0.25, 1.2


def panneau_a_palmier(nom, paroi, u, largeur, z0, z1):
    """Un panneau bordé de pierre sur `paroi`, et dedans un dattier de bronze : un stipe annelé, une timora pour couronne."""
    demi, b = largeur / 2, PANNEAU_BORD
    pierre = poseur(nom, paroi, "20_Azara", MAT_PIERRE())
    for cote, (a, c) in (("g", (u - demi, u - demi + b)), ("d", (u + demi - b, u + demi))):
        pierre(f"bord_{cote}", a, c, z0, z1, 0.0, PANNEAU_SAILLIE)
    pierre("bord_bas", u - demi + b, u + demi - b, z0, z0 + b, 0.0, PANNEAU_SAILLIE)
    pierre("bord_haut", u - demi + b, u + demi - b, z1 - b, z1, 0.0, PANNEAU_SAILLIE)
    bronze = poseur(nom, paroi, "20_Azara", MAT_NEHOSHET())
    couronne = (largeur - 2 * b - 0.4) / largeur_gravure("timora")
    pied, tete = z0 + b + 0.3, z1 - b - 0.2 - couronne
    n = max(1, round((tete + 0.3 - pied) / STIPE_PAS))
    pas = (tete + 0.3 - pied) / n
    for k in range(n):
        zb, epais = pied + k * pas, 0.28 - 0.08 * k / n
        bronze(f"stipe_{k:02d}", u - epais, u + epais, zb, zb + pas, 0.0, 0.12)
        bronze(f"anneau_{k:02d}", u - epais - 0.07, u + epais + 0.07, zb + pas - 0.14, zb + pas, 0.0, 0.17)
    palme_de_bronze(f"{nom}_couronne", paroi, u, tete, couronne)


FRISE_PAS = 2.6


def frise_de_palmes(nom, paroi, travee, hauteur):
    """Un fond de bronze martelé sur `paroi`, de `travee` = (u0, u1) et `hauteur` = (z0, z1), et une palme polie tous les `FRISE_PAS`."""
    (u0, u1), (z0, z1) = travee, hauteur
    poseur(nom, paroi, "20_Azara", MAT_NEHOSHET_MARTELE())("fond", u0, u1, z0, z1, 0.0, 0.1)
    axe, nu, sens = paroi
    n = max(1, round((u1 - u0) / FRISE_PAS))
    for k in range(n):
        palme_de_bronze(f"{nom}_{k}", (axe, nu + sens * 0.1, sens), u0 + (u1 - u0) * (k + 0.5) / n, z0 + 0.15,
                        z1 - z0 - 0.3)


def fenetre_etroite(nom, paroi, u, z0, z1):
    """Le dedans d'une `fenetre_evasee`, « צרות מבפנים » (Radak) : une fente sous un seul cadre."""
    pierre = poseur(nom, paroi, "20_Azara", MAT_PIERRE())
    demi, cadre = 0.35, 0.45
    for cote, (a, b) in (("g", (u - demi - cadre, u - demi)), ("d", (u + demi, u + demi + cadre))):
        pierre(f"cadre_{cote}", a, b, z0 - cadre, z1 + cadre, 0.0, 0.3)
    pierre("cadre_haut", u - demi, u + demi, z1, z1 + cadre, 0.0, 0.3)
    pierre("cadre_bas", u - demi, u + demi, z0 - cadre, z0, 0.0, 0.3)
    pierre("cloison", u - demi, u + demi, z0, z1, 0.0, 0.05, MAT_MEHITZA())
    for k in range(1, 4):
        z = z0 + k * (z1 - z0) / 4
        pierre(f"barreau_{k}", u - demi, u + demi, z - 0.06, z + 0.06, 0.05, 0.14, MAT_NEHOSHET())


# Le front. Le jambage descend au sol de l'Ezrat Nashim, dans les marches.
_front = ("y", ULAM_X1, 1)
_pose = poseur("Nikanor_ulam", _front, "20_Azara", MAT_PIERRE())
_bronze = poseur("Nikanor_ulam", _front, "20_Azara", MAT_NEHOSHET())
_jambage = (ULAM_DEDANS, ULAM_DEDANS + ULAM_JAMBAGE)
for _cote, _s in (("S", -1), ("N", 1)):
    _pose(f"jambage_{_cote}", _s * _jambage[0], _s * _jambage[1], Z_EZN, ULAM_TETE, 0.0, ULAM_NU)
    _pose(f"lisere_{_cote}", _s * _jambage[1], _s * ULAM_DEHORS, Z_EZN, ULAM_TETE, 0.0, ULAM_NU * 0.45)
    for _nommage, _u in (("baie", _jambage[0]), ("bord", _jambage[1] - CHAMBRANLE_FILET)):
        _bronze(f"filet_{_nommage}_{_cote}", _s * _u, _s * (_u + CHAMBRANLE_FILET), Z_EZN, ULAM_TETE,
                ULAM_NU - FILET_EPAISSEUR, ULAM_NU + FILET_EPAISSEUR)
    _bronze(f"plinthe_{_cote}", _s * _jambage[0], _s * _jambage[1], Z_EZI + 0.2, Z_EZI + 0.6,
            ULAM_NU - FILET_EPAISSEUR, ULAM_NU + FILET_EPAISSEUR)
    panneau_a_palmier(f"Nikanor_ulam_panneau_{_cote}", ("y", ULAM_FACE, 1), _s * sum(_jambage) / 2,
                      ULAM_JAMBAGE - 0.8, Z_EZI + 1.0, ULAM_FRISE[0] - 0.4)
_pose("traverse", -ULAM_DEDANS, ULAM_DEDANS, ULAM_BAIE, ULAM_TETE, 0.0, ULAM_NU)
# « וְחַלּוֹנוֹת לוֹ וּלְאֵלַמָּיו סָבִיב סָבִיב » (40:29) — « וְכֵן הָיוּ חַלּוֹנוֹת לָאֵילַמּוֹת שֶׁל כָּל שַׁעַר וְשַׁעַר »
# (Rashi sur 40:16) —, « חַלֹּנוֹת אֲטֻמוֹת » : « רחבות מבחוץ וצרות מבפנים » (Radak), fermées « במחיצה בהירה וזכה
# לבוא האורה » (Metzudat David). Une par joue, au flanc : CHOIX. « וְתִמֹרִים לוֹ אֶחָד מִפּוֹ וְאֶחָד מִפּוֹ » (40:26) :
# un dattier sur chaque jambage du front, un autre sur chaque paroi du creux.
ULAM_FENETRE = (Z_EZI + 9, Z_EZI + 15.8)
ULAM_MILIEU = (ULAM_X0 + ULAM_X1 - EIL_NIKANOR) / 2
for _cote, _s in (("S", -1), ("N", 1)):
    fenetre_evasee(f"Nikanor_ulam_fenetre_{_cote}", ("x", _s * ULAM_DEHORS, _s), ULAM_MILIEU, *ULAM_FENETRE)
# La frise de bronze martelé aux palmes polies, sur le front et ses deux retours.
for _nom, _paroi, _travee in (("front", ("y", ULAM_FACE, 1), (-_jambage[1], _jambage[1])),
                              ("S", ("x", -ULAM_DEHORS, -1), (ULAM_X0, ULAM_X1)),
                              ("N", ("x", ULAM_DEHORS, 1), (ULAM_X0, ULAM_X1))):
    frise_de_palmes(f"Nikanor_ulam_frise_{_nom}", _paroi, _travee, ULAM_FRISE)
# Le dedans : une plinthe ; sur chaque paroi, un grand cadre où se tiennent un dattier, la fenêtre étroite et une
# timora ; la frise et sa corniche sur les quatre faces ; un plafond à caissons, une rosette de bronze dans chacun.
# CHOIX (Beit HaBe'hira 1:11).
_frise_dedans = (ULAM_PLAFOND - 1.7, ULAM_PLAFOND - 0.9)
_fond_du_creux = ULAM_X1 - EIL_NIKANOR
_dedans = (("S", ("x", -ULAM_DEDANS, 1), (ULAM_X0, _fond_du_creux)),
           ("N", ("x", ULAM_DEDANS, -1), (ULAM_X0, _fond_du_creux)),
           ("fond", ("y", ULAM_X0, 1), (-ULAM_DEDANS, ULAM_DEDANS)),
           ("linteau", ("y", _fond_du_creux, -1), (-EIL_Y + EIL_R, EIL_Y - EIL_R)))
for _nom, _paroi, _travee in _dedans:
    frise_de_palmes(f"Nikanor_ulam_dedans_frise_{_nom}", _paroi, _travee, _frise_dedans)
    poseur(f"Nikanor_ulam_dedans_{_nom}", _paroi, "20_Azara", MAT_PIERRE())(
        "corniche", *_travee, _frise_dedans[1], _frise_dedans[1] + 0.35, 0.0, 0.35)
for _nom, _paroi, _travee in _dedans[:2]:
    _pierre = poseur(f"Nikanor_ulam_dedans_{_nom}", _paroi, "20_Azara", MAT_PIERRE())
    _pierre("plinthe", _travee[0], EIL_X - EIL_BASE[0][0], Z_EZI, Z_EZI + 1.0, 0.0, 0.3)
    poseur(f"Nikanor_ulam_dedans_{_nom}", _paroi, "20_Azara", MAT_NEHOSHET())(
        "plinthe_filet", _travee[0], EIL_X - EIL_BASE[0][0], Z_EZI + 0.85, Z_EZI + 1.0, 0.3, 0.33)
    _u0, _u1, _z0, _z1 = ULAM_MILIEU - 2.4, ULAM_MILIEU + 2.4, Z_EZI + 1.5, _frise_dedans[0] - 0.5
    for _bord, (_a, _b, _c, _d) in (("g", (_u0, _u0 + 0.3, _z0, _z1)), ("d", (_u1 - 0.3, _u1, _z0, _z1)),
                                    ("bas", (_u0 + 0.3, _u1 - 0.3, _z0, _z0 + 0.3)),
                                    ("haut", (_u0 + 0.3, _u1 - 0.3, _z1 - 0.3, _z1))):
        _pierre(f"cadre_{_bord}", _a, _b, _c, _d, 0.0, 0.15)
    panneau_a_palmier(f"Nikanor_ulam_dedans_{_nom}_dattier", _paroi, ULAM_MILIEU, 3.6, _z0 + 0.5,
                      ULAM_FENETRE[0] - 1.3)
    fenetre_etroite(f"Nikanor_ulam_dedans_{_nom}_fenetre", _paroi, ULAM_MILIEU, *ULAM_FENETRE)
    palme_de_bronze(f"Nikanor_ulam_dedans_{_nom}_timora", _paroi, ULAM_MILIEU, ULAM_FENETRE[1] + 1.2,
                    _z1 - 0.6 - ULAM_FENETRE[1] - 1.2)
_caissons_x = [ULAM_X0 + (_fond_du_creux - ULAM_X0) * _k / 4 for _k in range(5)]
_caissons_y = [-ULAM_DEDANS + 2 * ULAM_DEDANS * _k / 6 for _k in range(7)]
_poutre = (ULAM_PLAFOND - 0.55, ULAM_PLAFOND)
for _k, _x in enumerate(_caissons_x[1:-1]):
    box(f"Nikanor_ulam_poutre_{_k}", _x - 0.2, _x + 0.2, -ULAM_DEDANS, ULAM_DEDANS, *_poutre, "20_Azara")
for _i, (_xa, _xb) in enumerate(zip(_caissons_x, _caissons_x[1:])):
    _xa, _xb = _xa + (0.2 if _i else 0.0), _xb - (0.2 if _i < 3 else 0.0)
    for _j, (_ya, _yb) in enumerate(zip(_caissons_y, _caissons_y[1:])):
        if _j:
            box(f"Nikanor_ulam_lierne_{_i}_{_j}", _xa, _xb, _ya - 0.2, _ya + 0.2, *_poutre, "20_Azara")
        _xc, _yc = (_xa + _xb) / 2, (_ya + _yb) / 2
        box(f"Nikanor_ulam_caisson_{_i}_{_j}", _xa, _xb, _ya + (0.2 if _j else 0.0), _yb - (0.2 if _j < 5 else 0.0),
            ULAM_PLAFOND - 0.04, ULAM_PLAFOND, "20_Azara", MAT_NEHOSHET_MARTELE())
        cyl(f"Nikanor_ulam_rosette_{_i}_{_j}", _xc, _yc, ULAM_PLAFOND - 0.16, ULAM_PLAFOND - 0.04, 0.5, "20_Azara",
            MAT_NEHOSHET(), verts=24)
        cyl(f"Nikanor_ulam_rosette_{_i}_{_j}_coeur", _xc, _yc, ULAM_PLAFOND - 0.32, ULAM_PLAFOND - 0.16, 0.22,
            "20_Azara", MAT_NEHOSHET(), verts=16)
# La corniche : un talon, le larmier qui porte l'ombre, la couvertine qui se retire, chacun débordant le nu du
# front (`ULAM_FACE`) et celui des flancs (`ULAM_DEHORS`) d'autant ; un filet de bronze au larmier.
for _nom, _zb, _zh, _debord in (("talon", ULAM_TETE - 0.4, ULAM_TETE, 0.4),
                                ("larmier", ULAM_TETE, ULAM_SOMMET - 0.35, 1.0),
                                ("couvertine", ULAM_SOMMET - 0.35, ULAM_SOMMET, 0.7)):
    box(f"Nikanor_ulam_corniche_{_nom}", ULAM_X0, ULAM_FACE + _debord, -ULAM_DEHORS - _debord, ULAM_DEHORS + _debord,
        _zb, _zh, "20_Azara")
_z = (ULAM_TETE + ULAM_SOMMET - 0.35) / 2
_m = (ULAM_SOMMET - 0.35 - ULAM_TETE) * FILET_PART / 2
_bord = 1.0 + FILET_EPAISSEUR
box("Nikanor_ulam_corniche_filet_front", ULAM_FACE + 1.0, ULAM_FACE + _bord, -ULAM_DEHORS - _bord, ULAM_DEHORS + _bord,
    _z - _m, _z + _m, "20_Azara", MAT_NEHOSHET())
for _cote, _s in (("S", -1), ("N", 1)):
    box(f"Nikanor_ulam_corniche_filet_{_cote}", ULAM_X0, ULAM_FACE + 1.0,
        *sorted((_s * (ULAM_DEHORS + 1.0), _s * (ULAM_DEHORS + _bord))), _z - _m, _z + _m, "20_Azara", MAT_NEHOSHET())
# « בְּרֹאשׁ הָאַיִל הָיָה עָשׂוּי כְּמִין כּוֹתֶרֶת, דּוֹמֶה לְדֶקֶל » (Rashi sur 40:16) : un chapiteau, et qui a la forme d'un
# palmier — une cloche de seize palmes de bronze serrées, nervurées, liées au col par cinq anneaux, leurs pointes
# rabattues en coupole basse : l'eil ne porte rien. Base, cloche, anneaux et bronze : CHOIX.
EIL_ANNEAUX = [(EIL_R + d, 0.2 * k + h) for k in range(5) for d, h in ((0.0, 0.0), (0.1, 0.04), (0.1, 0.16), (0.0, 0.2))]
EIL_PALMES, EIL_CLOCHE, EIL_EVASEMENT = 16, 4.6, 1.15
EIL_CLOCHE_PROFIL = ([(EIL_R * (1.03 + EIL_EVASEMENT * (k / 40) ** 1.7), EIL_CLOCHE * k / 40) for k in range(41)]
                     + [(EIL_R * (1.06 + EIL_EVASEMENT), EIL_CLOCHE + 0.12), (EIL_R * (0.9 + EIL_EVASEMENT), EIL_CLOCHE + 0.2),
                        (EIL_R * 1.4, EIL_CLOCHE + 0.5), (EIL_R * 0.6, EIL_CLOCHE + 0.7), (0.0, EIL_CLOCHE + 0.78)])


def palmes_de_la_cloche(th, t):
    """Le rayon de la cloche en part de son profil : seize lobes qui s'écartent en montant, une nervure au milieu de
    chacun, et les folioles en stries serrées."""
    phase = (th * EIL_PALMES / (2 * math.pi)) % 1.0 - 0.5
    lobe = math.cos(math.pi * phase) ** 0.5
    ecart = 0.03 + 0.13 * t
    nervure = 0.025 * math.exp(-(phase / 0.06) ** 2)
    folioles = 0.012 * t * lobe * math.cos(2 * math.pi * 22 * t)
    return 1.0 - ecart + ecart * lobe + nervure + folioles


_z_cloche = EIL_SOMMET - EIL_CLOCHE_PROFIL[-1][1]
_z_anneaux = _z_cloche - EIL_ANNEAUX[-1][1]
for _cote, _s in (("S", -1), ("N", 1)):
    _nom, _y = f"Nikanor_eil_{_cote}", _s * EIL_Y
    revolution(f"{_nom}_base", EIL_X, _y, Z_EZI, EIL_BASE, "20_Azara", verts=48)
    cyl(f"{_nom}_fut", EIL_X, _y, Z_EZI + EIL_BASE[-1][1], _z_anneaux, EIL_R, "20_Azara", verts=48)
    revolution(f"{_nom}_anneaux", EIL_X, _y, _z_anneaux, EIL_ANNEAUX, "20_Azara", MAT_NEHOSHET(), verts=48)
    revolution_axe(f"{_nom}_cloche", (EIL_X, _y, _z_cloche), (0, 0, 1), EIL_CLOCHE_PROFIL, "20_Azara", MAT_NEHOSHET(),
                   verts=EIL_PALMES * 12, forme=palmes_de_la_cloche)
# « שְׁנֵי פִשְׁפְּשִׁין הָיוּ לוֹ לְשַׁעַר נִיקָנוֹר, אֶחָד בִּימִינוֹ וְאֶחָד בִּשְׂמֹאלוֹ » (Middot 2:6) : deux
# guichets de bronze de part et d'autre de la grande porte, côté Azara. Cote (3 × 8) :
# CHOIX. Les vantaux sont posés sur le nu du mur — la baie n'est pas percée, et la face
# est, dix amot au-dessus du sol de l'Ezrat Nashim, n'en reçoit pas.
PISHPESHIM = (("S", -14.5, -11.5), ("N", 11.5, 14.5))
H_PISHPESH = 8
for cote, y0, y1 in PISHPESHIM:
    vantail(f"Nikanor_pishpesh_{cote}", ("y", AX1, -1), y0, y1, Z_EZI, H_PISHPESH, "20_Azara", MAT_NEHOSHET(), gond=y0)
    box(f"Nikanor_pishpesh_{cote}_linteau", AX1 - 0.6, AX1, y0 - 0.3, y1 + 0.3, Z_EZI + H_PISHPESH, Z_EZI + H_PISHPESH + 0.4, "20_Azara", MAT_NEHOSHET())
# Les chambres sous l'Ezrat Israël : leurs murs, et un cadre de pierre sur chaque porte,
# comme aux chambres d'angle — un פתח de chambre n'est pas un שער.
for _nom, _y0, _y1, _porte in LISHKOT_EZI:
    massif_evide(f"Lishkat_{_nom}_murs", X_EZI, AX1, _y0, _y1, Z_EZN, Z_EZI - 1,
                 [(X_EZI + MUR_LISHKA_EZI, AX1, _y0 + MUR_LISHKA_EZI, _y1 - MUR_LISHKA_EZI, Z_EZN, Z_EZI - 1)],
                 "10_EzratNashim")
    shaar(f"Lishkat_{_nom}_cadre", ("y", AX1 + T, 1), _porte, Z_EZN, Z_EZI, T, "10_EzratNashim", MAT_PIERRE(),
          largeur=3, hauteur=H_PORTE_EZI, cadre=CADRE_LISHKA_EZI)


def instrument_range(nom, genre, x, y, z0, le_long, col):
    """Instrument de Lévi rangé, et non tenu comme dans `instrument_de_levi` : kinor ou nevel
    debout, son cadre parallèle à la paroi qui court le long de l'axe `le_long` ; tziltzal
    couché, ses deux disques l'un sur l'autre."""
    if genre == "tziltzal":
        for k in range(2):
            cyl(f"{nom}_{k}", x, y, z0 + 0.05 * k, z0 + 0.05 * k + 0.04, 0.28, col, MAT_BRONZE(), verts=12)
        return
    bois = MAT_CHENE()

    def piece(suffixe, a0, a1, b0, b1, zb, zh):
        bornes = (x + a0, x + a1, y + b0, y + b1) if le_long == "x" else (x + b0, x + b1, y + a0, y + a1)
        box(f"{nom}_{suffixe}", *bornes, zb, zh, col, bois)

    large, haut = (0.30, 1.10) if genre == "kinor" else (0.42, 1.70)
    if genre == "kinor":
        piece("caisse", -large, large, -0.06, 0.06, z0, z0 + 0.30)
    else:
        cone(f"{nom}_caisse", x, y, z0, z0 + 0.70, 0.36, 0.26, col, bois, verts=10)   # tient dans l'étagère
    for s in (-1, 1):
        a = s * (large - 0.04)
        cyl(f"{nom}_bras{s:+d}", x + (a if le_long == "x" else 0), y + (0 if le_long == "x" else a),
            z0 + (0.30 if genre == "kinor" else 0.70), z0 + haut, 0.04, col, bois, verts=6)
    piece("joug", -large - 0.01, large + 0.01, -0.04, 0.04, z0 + haut - 0.08, z0 + haut)


# Lishkot HaLéviim : « שֶׁשָּׁם הַלְוִיִּם נוֹתְנִים כִּנּוֹרוֹת וּנְבָלִים וּמְצִלְתַּיִם » (Middot 2:6). Des
# rayonnages de cèdre le long des deux grands murs — les nevalim en bas, les kinorot au-dessus,
# les metziltayim en haut — et trois kinorot aux crochets du fond. Pas de 'hatzotzrot : la michna
# ne les nomme pas, et les cohanim en sonnent (« וּבְנֵי אַהֲרֹן הַכֹּהֲנִים יִתְקְעוּ בַּחֲצֹצְרוֹת », Bamidbar
# 10:8) ; Soucca 5:4 en met pourtant aux Léviim à Sim'hat Beit HaSho'éva. Tout : CHOIX.
PLANCHES_LEVIIM = (-9.7, -7.7, -6.0, -4.6)      # dessous de chaque planche
MONTANTS_LEVIIM = [X_EZI + 0.7 + k * 2.5 for k in range(5)]
for _nom, _s in (("Leviim_N", 1), ("Leviim_S", -1)):
    for _mur, _nu in (("a", 14.0), ("b", 20.0)):
        _dedans = 1 if _mur == "a" else -1       # sens de la paroi vers la chambre
        _y0, _y1 = sorted((_s * _nu, _s * (_nu + _dedans * 0.8)))
        _y = (_y0 + _y1) / 2
        for k, x in enumerate(MONTANTS_LEVIIM):
            box(f"Lishkat_{_nom}_etagere_{_mur}_montant_{k}", x, x + 0.12, _y0, _y1, Z_EZN, PLANCHES_LEVIIM[-1] + 0.1,
                "10_EzratNashim", MAT_CEDRE())
        for k, (xa, xb) in enumerate(zip(MONTANTS_LEVIIM, MONTANTS_LEVIIM[1:])):
            for j, z in enumerate(PLANCHES_LEVIIM):
                box(f"Lishkat_{_nom}_etagere_{_mur}_planche_{k}{j}", xa + 0.12, xb, _y0, _y1, z, z + 0.1,
                    "10_EzratNashim", MAT_CEDRE())
            xc = (xa + 0.12 + xb) / 2
            instrument_range(f"Lishkat_{_nom}_{_mur}_nevel_{k}", "nevel", xc, _y, PLANCHES_LEVIIM[0] + 0.1,
                             "x", "10_EzratNashim")
            for i, u in enumerate((-0.55, 0.55)):
                instrument_range(f"Lishkat_{_nom}_{_mur}_kinor_{k}{i}", "kinor", xc + u, _y,
                                 PLANCHES_LEVIIM[1] + 0.1, "x", "10_EzratNashim")
            for i, u in enumerate((-0.7, 0.0, 0.7)):
                instrument_range(f"Lishkat_{_nom}_{_mur}_tziltzal_{k}{i}", "tziltzal", xc + u, _y,
                                 PLANCHES_LEVIIM[2] + 0.1, "x", "10_EzratNashim")
    for i, y in enumerate((15.6, 17.0, 18.4)):
        crochet(f"Lishkat_{_nom}_crochet_{i}", X_EZI + MUR_LISHKA_EZI, _s * y, -6.3, 1, "10_EzratNashim")
        instrument_range(f"Lishkat_{_nom}_fond_kinor_{i}", "kinor", X_EZI + MUR_LISHKA_EZI + 0.2, _s * y, -7.4,
                         "y", "10_EzratNashim")
# Lishkat HaKelim : « כָּל מִי שֶׁהוּא מִתְנַדֵּב כְּלִי, זוֹרְקוֹ לְתוֹכָהּ. וְאַחַת לִשְׁלשִׁים יוֹם, גִּזְבָּרִין
# פּוֹתְחִין אוֹתָהּ » (Shekalim 5:6). Fermée : deux vantaux de bronze, et au-dessus, dans le même
# plan, une imposte percée d'une baie où l'on jette le don ; dedans, ce qui y est tombé. Tout : CHOIX.
_porte = next(p for n, _, _, p in LISHKOT_EZI if n == "HaKelim")
_plan = (AX1 + T / 2 - 0.15, AX1 + T / 2 + 0.15)
for _part, (_ya, _yb, _za, _zb) in (("bas", (-1.5, 1.5, 4.5, 5.0)), ("haut", (-1.5, 1.5, 5.6, H_PORTE_EZI)),
                                    ("S", (-1.5, -1.0, 5.0, 5.6)), ("N", (1.0, 1.5, 5.0, 5.6))):
    box(f"Lishkat_HaKelim_imposte_{_part}", *_plan, _porte + _ya, _porte + _yb, Z_EZN + _za, Z_EZN + _zb,
        "10_EzratNashim", MAT_BRONZE())
for _cote, (_ya, _yb) in (("S", (_porte - 1.5, _porte - 0.01)), ("N", (_porte + 0.01, _porte + 1.5))):
    box(f"Lishkat_HaKelim_vantail_{_cote}", AX1 + T / 2 - 0.15, AX1 + T / 2 + 0.15, _ya, _yb,
        Z_EZN, Z_EZN + 4.5, "10_EzratNashim", MAT_BRONZE())
_metaux = (MAT_ARGENT, MAT_OR, MAT_BRONZE, MAT_BRONZE)
for k in range(18):
    _n = f"Lishkat_HaKelim_keli_{k:02d}"
    x, y = AX1 - 0.5 - 2.2 * alea(_n, 0), _porte - 1.3 + 2.6 * alea(_n, 1)
    z, r, mat = Z_EZN + 0.3 * alea(_n, 2), 0.15 + 0.2 * alea(_n, 3), _metaux[k % 4]()
    forme = k % 3
    if forme == 0:      # plat
        cyl(_n, x, y, z, z + 0.04, r + 0.1, "10_EzratNashim", mat, verts=16)
    elif forme == 1:    # coupe
        cone(_n, x, y, z, z + 0.25, 0.5 * r, r, "10_EzratNashim", mat, verts=16)
    else:               # cruche
        revolution(_n, x, y, z, [(0.0, 0.0), (0.6 * r, 0.0), (r, 0.3), (0.5 * r, 0.75), (0.6 * r, 0.9),
                                 (0.5 * r, 0.9), (0.0, 0.85)], "10_EzratNashim", mat, verts=16)
# Lishkat 'Hashaïm : « יִרְאֵי חֵטְא נוֹתְנִים לְתוֹכָהּ בַּחֲשַׁאי, וַעֲנִיִּים בְּנֵי טוֹבִים מִתְפַּרְנְסִים מִתוֹכָהּ
# בַּחֲשַׁאי » (Shekalim 5:6). Ouverte, un coffre au milieu, où l'on dépose et d'où l'on prend. CHOIX.
_y = next(p for n, _, _, p in LISHKOT_EZI if n == "Chashaim") - 3.5
box("Lishkat_Chashaim_coffre", -6.5, -4.5, _y - 0.6, _y + 0.6, Z_EZN, Z_EZN + 1.1, "10_EzratNashim", MAT_CEDRE())
box("Lishkat_Chashaim_coffre_couvercle", -6.55, -4.45, _y - 0.65, _y + 0.65, Z_EZN + 1.1, Z_EZN + 1.3,
    "10_EzratNashim", MAT_CEDRE())
for k, x in enumerate((-6.0, -5.0)):
    box(f"Lishkat_Chashaim_coffre_bande_{k}", x - 0.08, x + 0.08, _y - 0.67, _y + 0.67, Z_EZN, Z_EZN + 1.32,
        "10_EzratNashim", MAT_BRONZE())
# Mur ouest
parement("Azara_mur_ouest", ((AX0 - T, AX0, AY0 - T, AY1 + T, Z_AZ, Z_AZ + H_MUR), "E", None), "20_Azara")
# Murs nord et sud avec trois portes chacun (10 × 20). Positions : CHOIX (Middot 1:4)
# Les trois portes de chaque mur, nommées. La Mishna les compte « סמוכים למערב »,
# c'est-à-dire en partant de la plus occidentale (Middot 2:6 = Shekalim 6:3 : « les
# portes du sud, à partir de celle qui est près de l'ouest : Sha'ar HaElyon, Sha'ar
# HaDelek, Sha'ar HaBekhorot, Sha'ar HaMayim » ; Bartenura sur Shekalim 6:3 : « la
# porte proche de l'ouest est Sha'ar HaElyon, et APRÈS elle Sha'ar HaDelek » ;
# Tosfot Yom Tov sur Middot 5:3 : c'est l'absence de « סמוכים למערב » qui fait
# compter les lishkot d'est en ouest, sa présence fait compter les portes de l'ouest
# vers l'est). La liste des sept portes (Middot 1:4-5) donne les mêmes trois portes
# du sud dans le même ordre : Sha'ar HaMayim est donc la plus ORIENTALE.
PORTE_DELEK, PORTE_BEKHOROT, PORTE_MAYIM = -120, -66, -12       # sud, ouest -> est
# Le Beit HaMoked est « בַּיִת גָּדוֹל » (Middot 1:8), « בית גדול בשיעורו » (Rambam sur Middot 1:6), ses quatre
# chambres « לְאַרְבַּע פִּנּוֹתָיו » (Bartenura sur Middot 1:5) : deux de chaque côté d'un שער de dix amot, il lui
# faut trente amot de façade. Son mur est garde ses deux amot avant l'angle de l'Azara ; il gagne donc
# vers l'ouest, et sa porte, au milieu de la façade, avec lui. CHOIX, comme les deux autres x.
PORTE_NITZOTZ, PORTE_KORBAN, PORTE_MOKED = -120, -66, -17       # nord, ouest -> est
# La Lishkat HaGazit est à cheval sur la limite du sacré, avec deux ouvertures —
# « חֶצְיָהּ בַּקֹּדֶשׁ וְחֶצְיָהּ בַּחוֹל… שְׁנֵי פְתָחִים הָיוּ לָהּ, אֶחָד פָּתוּחַ בַּקֹּדֶשׁ וְאֶחָד
# פָּתוּחַ בַּחוֹל » (Yoma 25a ; Rambam, Beit HaBe'hira 5:17). Elle enjambe
# le mur, qui s'interrompt sur sa largeur. Ce ne sont pas des portes de plus : Middot 1:4
# compte sept **שערים**, et Yoma 25a appelle celles-ci des פתחים.
# Les x du groupe du nord (Gazit, Gola, HaEtz) sont un CHOIX : voir plus bas, c'est la
# seule portée de mur assez longue pour les deux corps. HaGazit est la plus orientale, les
# lishkot se comptant d'est en ouest (Tosfot Yom Tov sur Middot 5:3, « מִדְּלֹא תְּנַן הָכָא
# סְמוּכִין לַמַּעֲרָב… שְׁמַעִינַן דְּהָכָא מִמִּזְרָח לְמַעֲרָב קָא חָשֵׁיב דֶּרֶךְ כְּנִיסַת הָעֲזָרָה »).
GAZIT_X0, GAZIT_X1 = -158, -138
GOLA_X0, GOLA_X1 = -182, -162
MOKED_X0, MOKED_X1 = PORTE_MOKED - 15, PORTE_MOKED + 15
# Le Beit HaMoked et la Lishkat HaGazit enjambent le mur : il s'interrompt sur leur
# largeur, et leurs baies sont dans leurs propres faces. Un mur qui les traverserait en
# ferait deux culs-de-sac de dix amot.
TRAVERSEES = {"nord": [(MOKED_X0, MOKED_X1), (GAZIT_X0, GAZIT_X1)], "sud": []}
OUVERTURES = {"nord": [PORTE_KORBAN, PORTE_NITZOTZ],
              "sud": [PORTE_MAYIM, PORTE_BEKHOROT, PORTE_DELEK]}
for (y0, y1, nm) in [(AY1, AY1 + T, "nord"), (AY0 - T, AY0, "sud")]:
    ouvertures = OUVERTURES[nm]
    coupures = sorted([(p - 5, p + 5) for p in ouvertures] + TRAVERSEES[nm])
    bornes = [AX0] + [u for coupure in coupures for u in coupure] + [AX1]
    for k in range(0, len(bornes) - 1, 2):
        # Au-dessus de l'Ezrat Israël, le mur descend jusqu'au podium : posé à Z_AZ, il laissait un vide dessous.
        pied = Z_EZI - 1 if bornes[k] >= X_DOUKHAN else Z_AZ
        pan = (bornes[k], bornes[k + 1], y0, y1, pied, Z_AZ + H_MUR)
        parement(f"Azara_mur_{nm}_{k // 2}", (pan, "S" if nm == "nord" else "N", None), "20_Azara")
    # Le cadre se pose du côté de la COUR : dehors, ces murs soutiennent dix amot de
    # remblai et leur pied est sur la terrasse du 'Heil — c'est aussi de ce côté-là que
    # le mur porte son socle et son couronnement.
    face = (AY1, -1) if nm == "nord" else (AY0, 1)
    for p in ouvertures:
        box(f"Azara_porte_{nm}_{p:+.0f}_linteau", p - 5, p + 5, y0, y1,
            Z_AZ + 20, Z_AZ + H_MUR, "20_Azara")
        # Six שערים aux battants d'or, Nikanor seule en bronze (Middot 2:3 ; Yoma 3:10) ;
        # ouverts dès l'aube (Tamid 3:7).
        # Sha'ar HaMayim déborde sur l'Ezrat Israël, deux amot et demie plus bas : ses jambages descendent à son sol.
        shaar(f"Azara_porte_{nm}_{p:+.0f}", ("x", *face), p, Z_AZ, SOUS_CORNICHE, T,
              "20_Azara", metal=MAT_OR(), ressauts=2, pied=Z_EZI if p + 5 > X_DOUKHAN else None)
        dehors, dedans = (y1, y0) if nm == "nord" else (y0, y1)
        battants(f"Azara_porte_{nm}_{p:+.0f}_battants", "x", p, dehors, dedans, Z_AZ, 20, "20_Azara", MAT_OR())
SAILLIE = 12          # ce que les corps débordent du mur ; = la profondeur du Beit Avtinas
SAILLIE_INT = 10      # profondeur des corps bâtis DANS la cour, contre le mur. Au-delà, au sud,
                      # le débord du socle mordrait sur le pied du kevesh : Rambam, Beit HaBe'hira
                      # 5:15, « וּבֵין הַכֶּבֶשׁ וּלְכֹתֶל דְּרוֹמִי י"ב אַמָּה וּמֶחֱצָה ».
AXE_MUR_N = AY1 + T / 2
NORD_Y1 = AY1 + T + SAILLIE
NORD_Y0 = 2 * AXE_MUR_N - NORD_Y1     # symétrique du précédent par rapport à l'axe du mur
NORD_INT = (AY1 - SAILLIE_INT, AY1)   # la Lishkat HaGola, dans la cour comme les trois du sud
POURTOUR_Y1 = NORD_Y1 + LISHKA_DEBORD   # la face bâtie la plus saillante du complexe, corps de porte compris
# Ezrat Israël → Ezrat Kohanim (Middot 2:6, R. Eliezer ben Yaakov) : « מַעֲלָה גְבוֹהָה אַמָּה
# וְהַדּוּכָן נָתוּן עָלֶיהָ וּבוֹ שָׁלֹשׁ מַעֲלוֹת שֶׁל חֲצִי חֲצִי אַמָּה, נִמְצֵאת עֶזְרַת כֹּהֲנִים גְּבוֹהָה
# מֵעֶזְרַת יִשְׂרָאֵל שְׁתֵּי אַמּוֹת וּמֶחֱצָה ». Une volée qui monte vers l'ouest, sur toute la largeur :
# la marche d'une ama, puis les trois demi-marches du Doukhan, la dernière affleurant la cour.
# Les boîtes emboîtées d'avant faisaient un mur de 2,5 amot en travers de la porte.
# Au nord, la volée s'arrête au Beit HaMoked, qui avance de douze amot dans la cour.
box("Marche_EzratIsrael_Cohanim", AX1 - 12, AX1 - 11, AY0, NORD_Y0, Z_EZI - 1, Z_EZI + 1, "20_Azara")
for i in range(3):
    box(f"Doukhan_{i}", AX1 - 12.5 - i * 0.5, AX1 - 12 - i * 0.5, AY0, NORD_Y0, Z_EZI - 1, Z_EZI + 1.5 + 0.5 * i, "20_Azara")
