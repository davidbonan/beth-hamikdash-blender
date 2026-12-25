import math

from ..primitives.appareil import ASSISE_HERODE
from ..primitives.matieres import MAT_BRONZE, MAT_CHENE_SCULPTE, MAT_MARBRE_HERODE, MAT_MARBRE_VAGUES, MAT_MEHITZA_CLAIRE
from ..primitives.ouvrages import paroi_percee, poseur, profil_courant, troncons
from ..primitives.palmiers import dattier_sculpte, palme_de_frise, rang_de_feuilles
from ..primitives.parametres import Z_AZ, Z_BAT
from ..primitives.volumes import box, plage
from ..azara import H_PISHPESH
from .heikhal import FENETRE_EXT, HX_E, baies_heikhal
from .oulam import BAIE_DEMI, BX_E, BX_O, DEMI_MARCHES_ULAM, Y_PISHPESH_HALIFOT, Z_BAIE, Z_TOIT

# ----------------------------------------------------------------------------
# 40 — L'ÉLÉVATION DU BÂTIMENT
#   Chaque membre a son texte ; ce que les textes taisent, nombre, largeurs et motif des poutres, est un CHOIX, « וּמְפָאֲרִין
#   אוֹתוֹ וּמְיַפִּין כְּפִי כֹּחָן » (Rambam Beit HaBe'hira 1:11). Le mur : trois marbres, une assise sort, une rentre (Baba Batra
#   4a). La baie et ses poutres : Middot 3:7. Les fenêtres et leurs dattiers : Ye'hezkel 41:26. Le pied : Middot 4:6.
#   La tête : Melakhim I 7:9. La pierre reste nue d'or : « שבקיה דהכי שפיר טפי » (Baba Batra 4a).
# ----------------------------------------------------------------------------
COL = "40_Ulam"
FRONT = ("y", BX_E, 1)
Z_TETE = 91                    # le plafond de la salle, sous les cinq amot du toit (Middot 4:6)
TEFAH = 1 / 6

# --- Le mur de la façade, de 5 (Middot 4:7), et ses baies : celle de l'Oulam, une fenêtre par épaule. Au-dessus
#     des poutres le mur est nu : c'est lui qui dit la hauteur.
FENETRE_Y = 26.8
FENETRE = (4.4, 19.0, 41.0)    # largeur, bas, haut, au dehors
RETRAIT_DEDANS = 1.0           # « רחבות מבחוץ וצרות מבפנים » (Radak sur Ye'hezkel 40:16)
X_CLOISON = BX_E - 2.5


def baie_de_fenetre(y, fenetre, retrait=0.0):
    largeur, zb, zh = fenetre
    return y - largeur / 2 + retrait, y + largeur / 2 - retrait, zb + retrait, zh - retrait


for _nom, _s in (("S", -1), ("N", 1)):
    for _epaisseur, _x0, _x1, _retrait in (("dehors", X_CLOISON, BX_E, 0.0), ("dedans", BX_E - 5, X_CLOISON, RETRAIT_DEDANS)):
        paroi_percee(f"Ulam_facade_{_nom}_{_epaisseur}", _x0, _x1, *sorted((_s * BAIE_DEMI, _s * 50)), Z_BAT, Z_TOIT, COL,
                     MAT_MARBRE_HERODE(), [baie_de_fenetre(_s * FENETRE_Y, FENETRE, _retrait)])
box("Ulam_facade_linteau", BX_E - 5, BX_E, -BAIE_DEMI, BAIE_DEMI, Z_BAIE, Z_TOIT, COL, MAT_MARBRE_HERODE())

# --- Les moulures courent d'un seul tenant autour du bâtiment, « צַר מֵאֲחוֹרָיו וְרָחָב מִלְּפָנָיו » (Middot 4:7), et
#     s'interrompent devant ce que le mur ouvre. Le tracé part du milieu de la façade et tourne par le nord.
_moitie = [(BX_E, 0.0), (BX_E, 50.0), (HX_E, 50.0), (HX_E, 35.0), (BX_O, 35.0)]
POURTOUR = _moitie + [(x, -y) for x, y in reversed(_moitie)]
LONG_DU_POURTOUR = sum(math.dist(a, b) for a, b in zip(POURTOUR, POURTOUR[1:]))
_AU_RETOUR = 50 + BX_E - HX_E                  # l'abscisse de l'angle (HX_E, 50)
_AU_FLANC = _AU_RETOUR + 15


def des_deux_cotes(coupures):
    """Les coupures de la moitié nord du pourtour, et leurs symétriques au sud."""
    return [*coupures, *((LONG_DU_POURTOUR - b, LONG_DU_POURTOUR - a) for a, b in coupures)]


CADRE_HEIKHAL = 0.8


def percees(zb, zh):
    """Ce que le mur ouvre hors de la façade entre deux cotes : le pishpesh du Beit HaHalifot, les fenêtres du Heikhal."""
    coupures = []
    if zb < Z_BAT + H_PISHPESH + 0.6:
        coupures.append(tuple(sorted(_AU_RETOUR + 50 - y for y in Y_PISHPESH_HALIFOT)))
    if zb < Z_BAIE and zh > FENETRE_EXT[1]:
        coupures += [(_AU_FLANC + HX_E - x1 - CADRE_HEIKHAL, _AU_FLANC + HX_E - x0 + CADRE_HEIKHAL) for x0, x1, _, _ in baies_heikhal(*FENETRE_EXT)]
    return coupures


def ceinturer(nom, profil, mat, front=0.0):
    """`profil` autour du bâtiment, hors des percées ; sur la façade, il laisse libre `front` de part et d'autre de l'axe."""
    zb, zh = min(z for _, z in profil), max(z for _, z in profil)
    coupures = percees(zb, zh) + ([(0.0, front)] if front else [])
    for k, trace in enumerate(troncons(POURTOUR, des_deux_cotes(coupures))):
        profil_courant(f"{nom}_{k}", trace, profil, COL, mat)


# Le portail et les fenêtres, avec leur bord lisse, interrompent les assises.
PORTAIL, BORD_DE_FENETRE = 16.2, 0.7


def coupures_du_front(zb, zh):
    coupures = [(0.0, PORTAIL)] if zh < Z_BAIE + 19 else []
    largeur, bas, haut = FENETRE
    if zh > bas and zb < haut:
        demi = largeur / 2 + BORD_DE_FENETRE
        coupures.append((FENETRE_Y - demi, FENETRE_Y + demi))
    return coupures


for _nom, _paroi in (("S", ("x", -35, -1)), ("N", ("x", 35, 1))):
    _pierre = poseur(f"Corps_mur_{_nom}_fenetre", _paroi, COL, MAT_MARBRE_HERODE())
    for _k, (_u0, _u1, _zb, _zh) in enumerate(baies_heikhal(*FENETRE_EXT)):
        for _j, (_a, _b) in enumerate(((_u0 - CADRE_HEIKHAL, _u0), (_u1, _u1 + CADRE_HEIKHAL))):
            _pierre(f"{_k}_montant_{_j}", _a, _b, _zb, _zh, 0.0, 0.85)
        _pierre(f"{_k}_linteau", _u0 - CADRE_HEIKHAL, _u1 + CADRE_HEIKHAL, _zh, Z_BAIE, 0.0, 0.85)


def assise(nom, profil, mat):
    zb, zh = min(z for _, z in profil), max(z for _, z in profil)
    for k, trace in enumerate(troncons(POURTOUR, des_deux_cotes(percees(zb, zh) + coupures_du_front(zb, zh)))):
        profil_courant(f"{nom}_{k}", trace, profil, COL, mat)


# --- Le pied : l'אֹטֶם, six amot (Middot 4:6), qui sort du mur d'une ama, « נראה מבחוץ היסוד… רחבו שש אמות ורוחב הקיר לא היה
#     אלא חמש » (Malbim sur Ye'hezkel 41:8, des Tsela'ot ; à l'Oulam, qui a le même mur de cinq : par extension).
ceinturer("Ulam_facade_otem", [(0.0, Z_AZ), (1.0, Z_AZ), (1.0, Z_BAT - 0.12), (0.88, Z_BAT), (0.0, Z_BAT)], MAT_MARBRE_HERODE(),
          front=DEMI_MARCHES_ULAM)
# --- Les assises : une sort, une rentre, « אַפֵּיק שָׂפָה וְעַיֵּיל שָׂפָה » (Baba Batra 4a ; Soucca 51b). La mer est dans la teinte
#     des pierres, « כְּאִידְוָותָא דְיַמָּא », à peine dans le relief. Hauteurs et saillies : CHOIX.
SAILLIES, SAILLIE_ASSISE = (0.3, 0.08), 0.3
for k, zb in enumerate(plage(Z_BAT, Z_TETE - ASSISE_HERODE, ASSISE_HERODE)):
    # Celle qui sort part du nu de sa voisine : son dessous se voit alors d'un bout à l'autre.
    zh, saillie, dos = zb + ASSISE_HERODE, SAILLIES[k % 2], 0.0 if k % 2 else SAILLIES[1]
    assise(f"Ulam_facade_assise_{k:02d}", [(dos, zb), (saillie, zb), (saillie, zh), (dos, zh)], MAT_MARBRE_VAGUES())
# --- La tête du mur : « כעין לבזבז בשעור טפח בולט מהכותל אצל התקרה, והוא מתפארת המלאכה » (Metzudat David sur Melakhim I
#     7:9) : un seul ressaut, au plafond de la salle ; les cinq amot du toit (Middot 4:6) montent lisses au-dessus.
ceinturer("Ulam_facade_tete", [(SAILLIE_ASSISE, Z_TETE), (SAILLIE_ASSISE + TEFAH, Z_TETE), (SAILLIE_ASSISE + TEFAH, Z_TOIT), (0.0, Z_TOIT)], MAT_MARBRE_VAGUES())
# --- Les fenêtres : « וְחַלּוֹנִים אֲטֻמוֹת » (Ye'hezkel 41:26), « סתומות במחיצה בהירה וזכה » (Metzudat David), chacune entre deux
#     dattiers, « ומשני צדי כל חלון היו תמרים לנוי » (Malbim), hauts comme la baie. Blanc sur blanc, sans cadre : CHOIX.
RAYON_DES_PALMES, ECART_DES_DATTIERS = 3.3, 6.5


def fenetre_entre_deux_dattiers(nom, y):
    u0, u1, zb, zh = baie_de_fenetre(y, FENETRE, RETRAIT_DEDANS)
    dedans = poseur(nom, ("y", X_CLOISON - 0.8, 1), COL, MAT_BRONZE())
    dedans("cloison", u0, u1, zb, zh, 0.0, 0.05, MAT_MEHITZA_CLAIRE())
    for k in range(1, 3):
        u = u0 + (u1 - u0) * k / 3
        dedans(f"montant_{k}", u - 0.07, u + 0.07, zb, zh, 0.05, 0.2)
    n = round((zh - zb) / ((u1 - u0) / 3))
    for k in range(1, n):
        z = zb + (zh - zb) * k / n
        dedans(f"barreau_{k:02d}", u0, u1, z - 0.07, z + 0.07, 0.05, 0.17)
    v0, v1, zb, zh = baie_de_fenetre(y, FENETRE)
    rangs = [Z_BAT + ASSISE_HERODE * k for k in (math.floor((zb - Z_BAT) / ASSISE_HERODE), math.ceil((zh - Z_BAT) / ASSISE_HERODE))]
    paroi_percee(f"{nom}_bord", BX_E, BX_E + SAILLIE_ASSISE, v0 - BORD_DE_FENETRE, v1 + BORD_DE_FENETRE, *rangs, COL, MAT_MARBRE_VAGUES(),
                 [(v0, v1, zb, zh)])
    for k, axe in enumerate((y - ECART_DES_DATTIERS, y + ECART_DES_DATTIERS)):
        dattier_sculpte(f"{nom}_dattier_{k}", ("y", BX_E + SAILLIE_ASSISE, 1), (axe, Z_BAT), (Z_BAIE - Z_BAT - 1.5, RAYON_DES_PALMES, 1.2), COL,
                        MAT_MARBRE_HERODE())


for _nom, _s in (("S", -1), ("N", 1)):
    fenetre_entre_deux_dattiers(f"Ulam_fenetre_{_nom}", _s * FENETRE_Y)

# --- Le portail : « וְתִמֹרִים », « כותרות בצורות אילני תמר… על המזוזות ממעל » (Metzudat David sur Ye'hezkel 41:26), sur des
#     montants de cinq, « אילי האולם אשר על פתחו… כל אחד חמש אמות » (Radak sur 40:48). Hauteur du chapiteau, saillie : CHOIX.
MEZOUZA, SAILLIE_MEZOUZA, H_KOTERET = (BAIE_DEMI, BAIE_DEMI + 5.0), 2.0, 8.0
Z_KOTERET = Z_BAIE - H_KOTERET
for _nom, _s in (("S", -1), ("N", 1)):
    _pierre = poseur(f"Ulam_mezouza_{_nom}", FRONT, COL, MAT_MARBRE_HERODE())
    _u0, _u1 = _s * MEZOUZA[0], _s * MEZOUZA[1]
    _pierre("pied", _s * DEMI_MARCHES_ULAM, _u1, Z_AZ, Z_BAT, 0.0, SAILLIE_MEZOUZA + 0.5)
    _pierre("lisere", _u1, _s * PORTAIL, Z_BAT, Z_BAIE, 0.0, 0.9)
    _pierre("base", _u0, _s * (MEZOUZA[1] + 0.4), Z_BAT, Z_BAT + 1.6, 0.0, SAILLIE_MEZOUZA + 0.5)
    _pierre("base_tore", _u0, _s * (MEZOUZA[1] + 0.2), Z_BAT + 1.6, Z_BAT + 2.2, 0.0, SAILLIE_MEZOUZA + 0.25)
    _pierre("corps", _u0, _u1, Z_BAT + 2.2, Z_BAIE - 1.4, 0.0, SAILLIE_MEZOUZA - 0.45)
    _pierre("astragale", _u0, _s * (MEZOUZA[1] + 0.3), Z_KOTERET - 0.9, Z_KOTERET, 0.0, SAILLIE_MEZOUZA + 0.3)
    for _rang, (_z, _h, _jet, _nombre) in enumerate(((Z_KOTERET, 6.3, 2.0, 4), (Z_KOTERET, 3.9, 1.5, 5))):
        _d = SAILLIE_MEZOUZA - 0.45 + 0.35 * _rang
        rang_de_feuilles(f"Ulam_mezouza_{_nom}_koteret_front_{_rang}", ("y", BX_E + _d, 1), (min(_u0, _u1), max(_u0, _u1), _nombre), (_z, _h, _jet), COL,
                         MAT_MARBRE_HERODE())
        rang_de_feuilles(f"Ulam_mezouza_{_nom}_koteret_flanc_{_rang}", ("x", _u1 + _s * 0.1 * _rang, _s), (BX_E, BX_E + _d, 2), (_z, _h, _jet * 0.7), COL,
                         MAT_MARBRE_HERODE())
    _pierre("tailloir", _u0, _s * (MEZOUZA[1] + 1.2), Z_BAIE - 1.4, Z_BAIE - 0.7, 0.0, SAILLIE_MEZOUZA + 1.0)
    _pierre("tailloir_haut", _u0, _s * (MEZOUZA[1] + 1.5), Z_BAIE - 0.7, Z_BAIE, 0.0, SAILLIE_MEZOUZA + 1.4)

# --- Les cinq maltera'ot (Middot 3:7), « כל אחת יוצאת על האחרת ולא היו כולם בשטח אחד » (Rambam ad loc.), « הקורה המפותחת
#     שבה חופרין צורות ודמיונות » (Rambam, ibid.). Leur longueur est de la michna ; hauteur, pas et linteau d'une ama : CHOIX.
H_MALTERA, H_NIDBAKH, MALTERA_PAS = 2.2, 1.2, 0.65
box("Ulam_facade_linteau_nu", BX_E, BX_E + 1.0, -BAIE_DEMI - 6.5, BAIE_DEMI + 6.5, Z_BAIE, Z_BAIE + 1, COL, MAT_MARBRE_HERODE())
for _k in range(5):
    _demi, _saillie = BAIE_DEMI + 1 + _k, 1.2 + MALTERA_PAS * _k
    _z = Z_BAIE + 1 + _k * (H_MALTERA + H_NIDBAKH)
    _poutre = poseur(f"Maltera_{_k}", FRONT, COL, MAT_CHENE_SCULPTE())
    _poutre("corps", -_demi, _demi, _z, _z + H_MALTERA, -5.4, _saillie)
    _poutre("filet_bas", -_demi, _demi, _z, _z + 0.35, _saillie, _saillie + 0.14)
    _poutre("filet_haut", -_demi, _demi, _z + H_MALTERA - 0.35, _z + H_MALTERA, _saillie, _saillie + 0.14)
    _n = 5 + 2 * _k + 6
    for _j in range(_n):
        palme_de_frise(f"Maltera_{_k}_kiyour_{_j:02d}", ("y", BX_E + _saillie, 1), (-_demi + 2 * _demi * (_j + 0.5) / _n, _z + 0.38), (1.45, 0.3), COL,
                       MAT_CHENE_SCULPTE())
    if _k < 4:   # « וְנִדְבָּךְ שֶׁל אֲבָנִים הָיָה בֵּין כָּל אַחַת וְאַחַת »
        box(f"Maltera_nidbakh_{_k}", BX_E, BX_E + _saillie - 0.1, -_demi, _demi, _z + H_MALTERA, _z + H_MALTERA + H_NIDBAKH, COL,
            MAT_MARBRE_HERODE())
