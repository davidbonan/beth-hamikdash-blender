import bpy
import math
from typing import NamedTuple

from .matieres import MAT_BRONZE, MAT_CEDRE, MAT_MARBRE_HERODE, MAT_OR, braise
from .parametres import m
from .volumes import _lisser, box, braises, cyl, mesh_from_pydata, morceau_de_mur, piece_tournee, plage, prism, tore
from .gravures import largeur_gravure, timora


# Appareil des lishkot, en amot. Aucune source ne décrit l'élévation des chambres du
# pourtour : ces cotes sont un CHOIX, dicté par ce que le plan 1 peut montrer. Le
# soleil de l'aube y est à 12° au-dessus de l'horizon et à 15° de l'axe de la caméra,
# donc dans son dos : les faces est que le plan regarde sont éclairées de face, un
# ressaut vertical n'y creuse aucune ombre — seul un débord horizontal en jette, et
# 1,5 ama de saillie sous un soleil de 12° font 7 amot d'ombre sur le mur. D'où le socle
# et la corniche en fort débord, et des baies assez profondes pour rester noires de face.
# De près, trois boîtes en saillie se lisaient en gros œuvre : leurs profils, les pilastres
# et l'encadrement des fenêtres sont ceux des deux cours. CHOIX (Rambam, Beit HaBe'hira 1:11).
LISHKA_DEBORD = 1.5       # saillie du socle et de la corniche
LISHKA_CORNICHE = 4       # épaisseur du toit, du plafond à la crête
LISHKA_LINTEAU = 3        # ce qu'une baie laisse au moins de mur sous le plafond
LISHKA_PAREMENT = 2       # profondeur d'embrasure : en deçà, la baie n'est pas noire
# Middot 2:3 : « כָּל הַפְּתָחִים וְהַשְּׁעָרִים… גָּבְהָן עֶשְׂרִים אַמָּה וְרָחְבָּן עֶשֶׂר ». Le Rambam
# (Beit HaBe'hira 5:5) ne rapporte la cote qu'aux **portes de l'Azara** — et c'est la
# seule lecture tenable ici : une porte de 20 amot n'entre pas dans une chambre de 15.
# D'où deux cotes : PORTE_SHAAR pour ce que la Mishna appelle un שער (les deux du Beit
# HaMoked, Middot 1:7 ; celle du corps de porte sur le 'Heil, Middot 1:5), et
# PORTE_LISHKA — cote inventée, CHOIX — pour les chambres.
PORTE_SHAAR = (10, 20)
PORTE_LISHKA = (8, 16)
LISHKA_BAIE = 3           # largeur des fenêtres hautes
# Écart entre deux corps voisins, pris de nu à nu : leurs socles se manquent alors
# d'une ama. À corps plus rapprochés les deux débords s'interpénètrent et leurs faces
# supérieures, coplanaires, clignotent — ce qui arrivait entre la Lishkat Parhedrin et
# le corps de porte de Sha'ar HaMayim.
ECART_LISHKA = 2 * LISHKA_DEBORD + 1
MAAKE_H, MAAKE_EP = 3, 1.5


def paroi_percee(name, x0, x1, y0, y1, z0, z1, col, mat, baies):
    """Paroi percée de baies quelconques `(u0, u1, zb, zh)` le long de son grand côté.

    `mur_perce` ne sait ouvrir que des portes posées au sol et de même hauteur ; il
    faut ici mêler une porte et des fenêtres hautes dans la même paroi.
    """
    horizontal = (x1 - x0) >= (y1 - y0)
    a0, a1 = (x0, x1) if horizontal else (y0, y1)

    def pose(suffixe, u0, u1, zb, zh):
        if u1 - u0 <= 0 or zh - zb <= 0:
            return
        if horizontal:
            morceau_de_mur(box(f"{name}_{suffixe}", u0, u1, y0, y1, zb, zh, col, mat), name)
        else:
            morceau_de_mur(box(f"{name}_{suffixe}", x0, x1, u0, u1, zb, zh, col, mat), name)

    bord = a0
    for k, (u0, u1, zb, zh) in enumerate(sorted(baies)):
        pose(f"trumeau_{k}", bord, u0, z0, z1)
        pose(f"allege_{k}", u0, u1, z0, zb)
        pose(f"linteau_{k}", u0, u1, zh, z1)
        bord = u1
    pose("trumeau_fin", bord, a1, z0, z1)


def dalle_percee(name, x0, x1, y0, y1, z0, z1, col, mat, tremies=(), alignees="x"):
    """Dalle horizontale percée de trémies `(tx0, tx1, ty0, ty1)`.

    `paroi_percee` ouvre des baies dans un mur debout ; il faut ici percer un plancher,
    et les trous ne descendent pas jusqu'à un bord comme le fait une porte.
    `alignees` dit sur quel axe les trémies se suivent — la dalle se coupe en bandes sur
    cet axe, et chaque bande s'ouvre sur l'autre. Deux trémies qui se chevauchent sur
    l'axe des bandes se recouvriraient : les distribuer sur l'axe où elles se suivent.
    """
    if not tremies:
        box(name, x0, x1, y0, y1, z0, z1, col, mat)
        return
    en_x = alignees == "x"
    a0, a1 = (x0, x1) if en_x else (y0, y1)
    b0, b1 = (y0, y1) if en_x else (x0, x1)

    def pose(suffixe, u0, u1, v0, v1):
        if u1 - u0 <= 0 or v1 - v0 <= 0:
            return
        coord = (u0, u1, v0, v1) if en_x else (v0, v1, u0, u1)
        box(f"{name}_{suffixe}", *coord, z0, z1, col, mat)

    trous = sorted((t[0], t[1], t[2], t[3]) if en_x else (t[2], t[3], t[0], t[1])
                   for t in tremies)
    bord = a0
    for k, (ta0, ta1, tb0, tb1) in enumerate(trous):
        assert ta0 >= bord, f"{name}: trémies qui se chevauchent sur l'axe {alignees}"
        pose(f"bande_{k}", bord, ta0, b0, b1)
        pose(f"avant_{k}", ta0, ta1, b0, tb0)
        pose(f"apres_{k}", ta0, ta1, tb1, b1)
        bord = ta1
    pose("bande_fin", bord, a1, b0, b1)


def couches_middot(name, x0, x1, y0, y1, zbas, col, tremies=()):
    """Les cinq amot qui séparent deux niveaux du bâtiment (Middot 4:6).

    אַמָּה כִּיּוּר, אַמָּתַיִם בֵּית דִּלְפָה, אַמָּה תִּקְרָה, אַמָּה מַעֲזִיבָה. Bartenura ad loc. : le כיור
    est la poutre basse d'une ama, ciselée et dorée, d'où son nom ; le בית דלפה les deux
    amot au-dessus, laissées vides pour recevoir le dégât d'eau (Rambam, Beit HaBe'hira
    4:3, « שֶׁיִּכָּנֵס בּוֹ הַדֶּלֶף ») ; la תקרה les planches ; la מעזיבה le blocage qui les couvre
    et fait le sol du niveau suivant.
    """
    dalle_percee(f"{name}_kiyour", x0, x1, y0, y1, zbas, zbas + 1, col, MAT_CEDRE(), tremies)
    dalle_percee(f"{name}_tikra", x0, x1, y0, y1, zbas + 3, zbas + 4, col, MAT_CEDRE(), tremies)
    dalle_percee(f"{name}_maaziva", x0, x1, y0, y1, zbas + 4, zbas + 5, col, MAT_MARBRE_HERODE(), tremies)


class Porte(NamedTuple):
    """Baie d'une lishka. `seuil` : le sol qu'elle dessert ; `centre` : sa cote le long de
    la face, le milieu du mur par défaut ; `metal` : ce dont un שער a été changé ; `vantaux` : ceux de cèdre,
    que n'a pas un שער, puisque Middot 2:3 les dit tous changés en or."""
    face: str
    largeur: float
    hauteur: float
    seuil: float
    centre: float | None = None
    metal: bpy.types.Material | None = None
    vantaux: bool = True


def _bandes(x0, x1, y0, y1, dedans, dehors, adossee):
    """Pourtour d'une emprise en bandes par face, de `dehors` hors du nu à `dedans` en retrait.

    Les bandes est et ouest s'arrêtent entre celles du nord et du sud : prolongées, leurs
    faces seraient coplanaires avec elles. La face `adossee` n'en reçoit pas, et ses deux
    voisines s'arrêtent à son nu.
    """
    hors = {f: 0 if f == adossee else dehors for f in "OE"}
    retrait = {f: 0 if f == adossee else dedans for f in "SN"}
    bandes = {"S": (x0 - hors["O"], x1 + hors["E"], y0 - dehors, y0 + dedans),
              "N": (x0 - hors["O"], x1 + hors["E"], y1 - dedans, y1 + dehors),
              "O": (x0 - dehors, x0 + dedans, y0 + retrait["S"], y1 - retrait["N"]),
              "E": (x1 - dedans, x1 + dehors, y0 + retrait["S"], y1 - retrait["N"])}
    bandes.pop(adossee, None)
    return bandes


def travees_de(a0, a1):
    return max(2, round((a1 - a0) / 12))


def fenetres_hautes(a0, a1, zb, zh, portes):
    """Une baie de LISHKA_BAIE au milieu de chaque travée entre `a0` et `a1`, sauf au droit des `portes`."""
    n = travees_de(a0, a1)
    centres = (a0 + (a1 - a0) * (k + 0.5) / n for k in range(n)) if zh - zb >= 2 else ()
    return [(c - LISHKA_BAIE / 2, c + LISHKA_BAIE / 2, zb, zh) for c in centres
            if not any(c + LISHKA_BAIE / 2 > b0 and c - LISHKA_BAIE / 2 < b1 for b0, b1, _, _ in portes)]


def le_long(face, bornes):
    """L'intervalle que `bornes` (x0, x1, y0, y1) occupe le long de `face`."""
    return bornes[:2] if face in "SN" else bornes[2:4]


def parois_de(x0, x1, y0, y1):
    """Les quatre faces d'un corps, comme `shaar` et `poseur` les prennent."""
    return {"S": ("x", y0, -1), "N": ("x", y1, 1), "O": ("y", x0, -1), "E": ("y", x1, 1)}


def ceinture_de_corps(name, emprise, z, profil, col, mat=None, saillie=LISHKA_DEBORD, adossee=None, baies=None, filet=None):
    """La moulure de `ceinture`, mais autour d'un corps couvert : au-dehors seulement, et pas sur la face `adossee`."""
    baies = baies or {}

    def poser(suffixe, dedans, dehors, zb, zh, matiere):
        for face, bornes in _bandes(*emprise, dedans, dehors, adossee).items():
            reserve = [(u0, u1, zb, zh) for u0, u1 in baies.get(face, ())]
            for j, (u0, u1) in enumerate(_hors_reserve(*le_long(face, bornes), zb, zh, reserve)):
                plan = (u0, u1, *bornes[2:]) if face in "SN" else (*bornes[:2], u0, u1)
                box(f"{name}_{suffixe}{face}{j}", *plan, zb, zh, col, matiere)

    for i, (zb, zh, part) in enumerate(profil):
        poser(f"{i}_", 0, saillie * part, z + zb, z + zh, mat)
    if filet is None:
        return
    zb, zh, part = max(profil, key=lambda membre: membre[2])
    milieu, moitie, nu = z + (zb + zh) / 2, (zh - zb) * FILET_PART / 2, saillie * part
    poser("filet_", FILET_EPAISSEUR - nu, nu + FILET_EPAISSEUR, milieu - moitie, milieu + moitie, filet)


FENETRE_CADRE = 0.4       # CHOIX : largeur du cadre d'une fenêtre haute


def encadrer_la_fenetre(name, paroi, baie, col, mat=None):
    """Appui, jambages et linteau à larmier en saillie autour de `baie` (u0, u1, zb, zh)."""
    u0, u1, zb, zh = baie
    c = FENETRE_CADRE
    pose = poseur(name, paroi, col, mat)
    pose("appui", u0 - c - 0.05, u1 + c + 0.05, zb - 0.35, zb, 0, 0.45)
    pose("jambage_0", u0 - c, u0, zb, zh, 0, 0.2)
    pose("jambage_1", u1, u1 + c, zb, zh, 0, 0.2)
    pose("linteau", u0 - c, u1 + c, zh, zh + 0.45, 0, 0.26)
    pose("larmier", u0 - c - 0.05, u1 + c + 0.05, zh + 0.45, zh + 0.65, 0, 0.45)


PILASTRE_MIN = 1.2        # en deçà, un pilastre se lit en baguette
TRAVEE_MIN = 7            # en deçà, un pilastre de plus se lit en palissade

def pilastres_de_face(name, paroi, travee, hauteur, col, mat=None, reserve=(), bague=None):
    """Un pilastre à chaque angle de la face et un entre deux travées ; celui d'angle se resserre
    contre l'encadrement d'une porte, et disparaît sous PILASTRE_MIN."""
    a0, a1 = travee
    libre = min([a1 - a0] + [d for r0, r1 in reserve for d in (r0 - a0, a1 - r1)])
    angle = min(2.5, libre - 0.6)
    if angle >= PILASTRE_MIN:
        for k, u in enumerate((a0 + angle / 2, a1 - angle / 2)):
            pilastre(f"{name}_angle_{k}", paroi, u, *hauteur, col, mat, largeur=angle, bague=bague)
    n = travees_de(a0, a1)
    if (a1 - a0) / n < TRAVEE_MIN:
        return
    for k in range(1, n):
        u = a0 + (a1 - a0) * k / n
        if not any(u + 1.9 > r0 and u - 1.9 < r1 for r0, r1 in reserve):
            pilastre(f"{name}_{k}", paroi, u, *hauteur, col, mat, bague=bague)


def lishka(name, x0, x1, y0, y1, z0, z1, col, portes, adossee=None, mat=None, tremies=(), fenetres=None):
    """Chambre du pourtour, creuse : murs percés de baies, toit, et la modénature des cours —
    socle, pilastres, bandeau au-dessus des portes, corniche.

    `portes` : des `Porte`. Chacune s'ouvre à son seuil, et le socle s'interrompt devant elle
    quand ce seuil est plus bas que lui. Le sol intérieur n'est pas bâti ici : il dépend
    de ce que la chambre enjambe. `adossee` : la face collée à un mur d'enceinte, qui lui
    sert de mur — ni parement, ni socle, ni saillie. `tremies` : ce que le toit laisse
    ouvert, le puits d'une mesiba qui monte au-dessus de lui. `fenetres` : {face: [(u0, u1, zb, zh)]},
    les baies de ces faces à la place des fenêtres hautes qu'elles auraient reçues.
    """
    emprise, parois = (x0, x1, y0, y1), parois_de(x0, x1, y0, y1)
    plafond, d = z1 - LISHKA_CORNICHE, LISHKA_PAREMENT
    murs = _bandes(*emprise, d, 0, adossee)
    dorure = MAT_OR() if FILET_OR and col == "80_Lishkot" else None
    portes = [p._replace(hauteur=min(p.hauteur, plafond - p.seuil - LISHKA_LINTEAU),
                         centre=sum(le_long(p.face, murs[p.face])) / 2 if p.centre is None else p.centre)
              for p in portes]
    z_bandeau = max((p.seuil + p.hauteur for p in portes), default=z0 + PORTE_LISHKA[1]) + PORTE_COURONNEMENT
    haut_bandeau, sous_corniche = z_bandeau + BANDEAU_CHAMBRE[-1][1], z1 + CORNICHE_LISHKA[0][0]
    z_baies = [haut_bandeau + (plafond - haut_bandeau) * part for part in (0.25, 0.75)]

    dalle_percee(f"{name}_toit", *emprise, plafond, z1, col, mat, tremies)
    cadres = {}
    for face, bornes in murs.items():
        baies = []
        for p in (p for p in portes if p.face == face):
            baies.append((p.centre - p.largeur / 2, p.centre + p.largeur / 2, p.seuil, p.seuil + p.hauteur))
            cadre = min(2.0, p.largeur / 4)
            # Plus étroit que celui d'un שער de l'Azara : sur une face de vingt amot, un chambranle de trois mangerait le trumeau.
            shaar(f"{name}_{face}_cadre", parois[face], p.centre, p.seuil, p.seuil + p.hauteur + PORTE_COURONNEMENT, d,
                  col, mat, metal=p.metal, largeur=p.largeur, hauteur=p.hauteur, cadre=cadre)
            if p.vantaux:
                vantaux_replies(f"{name}_{face}_vantail", parois[face], p, d, col)
            cote = p.largeur / 2 + cadre + CHAMBRANLE_LISERE
            cadres.setdefault(face, []).append((p.centre - cote, p.centre + cote, p.seuil))
        fenetres_de_face = (fenetres[face] if fenetres is not None and face in fenetres
                            else fenetres_hautes(*le_long(face, bornes), *z_baies, baies))
        for k, fenetre in enumerate(fenetres_de_face):
            encadrer_la_fenetre(f"{name}_{face}_fenetre_{k}", parois[face], fenetre, col, mat)
        paroi_percee(f"{name}_{face}", *bornes, z0, plafond, col, mat, baies + fenetres_de_face)
        pilastres_de_face(f"{name}_{face}_pilastre", parois[face], le_long(face, emprise),
                          (z0, sous_corniche), col, mat,
                          [(u0 - 0.4, u1 + 0.4) for u0, u1, _ in cadres.get(face, ())]
                          + [(u0 - FENETRE_CADRE, u1 + FENETRE_CADRE) for u0, u1, _, _ in fenetres_de_face], bague=dorure)
    haut_socle = z0 + SOCLE[-1][1]
    ceinture_de_corps(f"{name}_socle", emprise, z0, SOCLE, col, mat, adossee=adossee,
                      baies={f: [(u0, u1) for u0, u1, seuil in c if seuil < haut_socle] for f, c in cadres.items()})
    ceinture_de_corps(f"{name}_bandeau", emprise, z_bandeau, BANDEAU_CHAMBRE, col, mat, SAILLIE_BANDEAU, adossee)
    ceinture_de_corps(f"{name}_corniche", emprise, z1, CORNICHE_LISHKA, col, mat, adossee=adossee, filet=dorure)


DEGRE = 0.5   # « רוּם מַעֲלָה חֲצִי אַמָּה וְשִׁלְחָהּ חֲצִי אַמָּה » (Middot 2:3)


def escalier(name, x0, x1, y0, y1, z_bas, z_haut, descente, col, mat=None):
    """Volée de degrés d'une demi-ama sur l'emprise donnée, chacun plein jusqu'à `z_bas`.

    `descente` : '+x', '-x', '+y' ou '-y', le sens où l'on descend. Le premier degré
    affleure `z_haut`, le sol d'où l'on part ; le dernier est à un degré de `z_bas`.
    """
    axe, sens = descente[1], 1 if descente[0] == "+" else -1
    a0, a1 = (x0, x1) if axe == "x" else (y0, y1)
    n = round((z_haut - z_bas) / DEGRE)
    pas, depart = (a1 - a0) / n, a0 if sens > 0 else a1
    for k in range(n):
        u0, u1 = sorted((depart + sens * pas * k, depart + sens * pas * (k + 1)))
        emprise = (u0, u1, y0, y1) if axe == "x" else (x0, x1, u0, u1)
        box(f"{name}_{k:02d}", *emprise, z_bas, z_haut - DEGRE * k, col, mat)


def escalier_a_vis(name, cx, cy, rayon, z_haut, z_bas, sortie, col, mat=None):
    """Vis de degrés d'une demi-ama autour d'un noyau, douze au tour, qui descend dans le
    sens trigonométrique. `sortie` : le cap, en degrés, par où l'on quitte le dernier degré ;
    le degré du tour d'au-dessus y laisse cinq amot de passage."""
    noyau, par_tour = 0.35, 12
    pas = 2 * math.pi / par_tour
    n = round((z_haut - z_bas) / DEGRE) - 1
    depart = math.radians(sortie) - pas * (n + 0.5)
    axe = cyl(f"{name}_noyau", cx, cy, z_bas, z_haut, noyau, col, mat, verts=12)
    # La visite y fait tourner le pas autour du noyau : à 0,26 m de giron, marcher droit ne la gravit pas.
    axe["vis"] = {"centre": [m(cx), m(cy)], "rayon": m(rayon), "noyau": m(noyau), "haut": m(z_haut), "bas": m(z_bas)}
    for k in range(n):
        a0, a1 = depart + pas * k, depart + pas * (k + 1)
        rayons = [(noyau, a0)] + [(rayon, a0 + (a1 - a0) * t / 2) for t in range(3)] + [(noyau, a1)]
        z = z_haut - DEGRE * (k + 1)
        prism(f"{name}_{k:02d}", [(cx + r * math.cos(a), cy + r * math.sin(a)) for r, a in rayons],
              z - 1, z, col, mat)


# Aucune source ne dit par où l'on montait à l'aliyah de Middot 1:5 : la Mishna y poste
# les cohanim — « שֶׁהַכֹּהֲנִים שׁוֹמְרִים מִלְמַעְלָן » — sans jamais les y faire monter. CHOIX :
# une vis, comme celle qui mène au toit du Beit HaParva (Middot 5:3), dans l'angle est de
# la cage. Vingt-six amot de montée ne tiennent pas en volée droite dans les seize de la
# cage, et « וּכְמִין אַכְסַדְרָה הָיָה » ne laisse rien dépasser au-dehors. Son puits traverse
# la corniche et la terrasse ; la cage garde treize amot pour ses vingt degrés, plus que
# les dix du שער qu'ils desservent.
MESIBA_PORTE = 3          # côté du puits de la vis ; le reste de l'angle fait palier


def puits_de_mesiba(x1, y0, y1):
    """Le carré que la vis d'un corps de porte réserve dans l'angle est de sa cage."""
    cy = (y0 + y1) / 2
    return (x1 - MESIBA_PORTE, x1, cy - MESIBA_PORTE / 2, cy + MESIBA_PORTE / 2)


def terrasse_de_porte(name, x0, x1, y0, y1, z, chambre, col, mat=None, tremies=()):
    """Toit d'un corps de porte : dalle, garde-corps sur le pourtour resté libre.

    C'est elle qui assoit la chambre haute — l'aliyah de Middot 1:5 et de Tamid 1:1.
    `chambre` : l'intervalle en x qu'occupe cette chambre ; le garde-corps s'arrête
    contre elle, deux parois coplanaires clignoteraient. `tremies` : le puits par où
    la mesiba de la cage débouche sur la terrasse.
    """
    dalle_percee(f"{name}_terrasse", x0, x1, y0, y1, z, z + 1, col, mat, tremies)
    garde_corps(f"{name}_garde", (x0, x1, y0, y1), (z + 1, z + 3), 1, col, mat, chambre)


CHAPERON = ((-0.52, -0.38, 0.45), (-0.38, 0.0, 1.0))     # CHOIX : depuis la crête du garde-corps
SAILLIE_CHAPERON = 0.28


def garde_corps(name, emprise, hauteur, epaisseur, col, mat=None, chambre=None):
    """Muret et chaperon débordant sur le pourtour d'un toit ; il s'arrête contre la `chambre`, l'intervalle en x
    d'un corps posé en travers : deux parois coplanaires clignoteraient."""
    bas, haut = hauteur
    niveaux = [("mur", bas, haut + CHAPERON[0][0], 0)]
    niveaux += [(f"chaperon_{i}", haut + zb, haut + zh, SAILLIE_CHAPERON * part) for i, (zb, zh, part) in enumerate(CHAPERON)]
    for suffixe, zb, zh, d in niveaux:
        for face, bornes in _bandes(*emprise, epaisseur + d, d, None).items():
            coupes = [(*chambre, zb, zh)] if chambre and face in "SN" else []
            for j, (u0, u1) in enumerate(_hors_reserve(*le_long(face, bornes), zb, zh, coupes)):
                plan = (u0, u1, *bornes[2:]) if face in "SN" else (*bornes[:2], u0, u1)
                box(f"{name}_{suffixe}_{face}{j}", *plan, zb, zh, col, mat)


def aliyah(name, x0, x1, y0, y1, z0, h, col, fenetre, portes, mat=None):
    """Chambre haute posée sur un corps de porte, murs d'une ama, une fenêtre et une porte.

    « בֵּית אַבְטִינָס וּבֵית הַנִּיצוֹץ הָיוּ עֲלִיּוֹת » (Middot 1:1 ; Tamid 1:1) : ce sont
    des étages, et un étage a un rez-de-chaussée. `fenetre` et chacune des `portes` : (face, u0, u1) —
    la face percée et l'intervalle de la baie le long d'elle. La fenêtre va de 3 à 7 amot
    du sol, les portes du sol à 8 ; elles ouvrent sur la terrasse, où débouche la mesiba.
    """
    baies = {fenetre[0]: [(fenetre[1], fenetre[2], z0 + 3, z0 + 7)]}
    for face, u0, u1 in portes:
        baies.setdefault(face, []).append((u0, u1, z0, z0 + 8))
    emprise, parois = (x0, x1, y0, y1), parois_de(x0, x1, y0, y1)
    dorure = MAT_OR() if FILET_OR else None
    box(f"{name}_toit", *emprise, z0 + h - 1, z0 + h, col, mat)
    for cote, bornes in (("ouest", (x0, x0 + 1, y0, y1)), ("est", (x1 - 1, x1, y0, y1)),
                         ("sud", (x0, x1, y0, y0 + 1)), ("nord", (x0, x1, y1 - 1, y1))):
        paroi_percee(f"{name}_mur_{cote}", *bornes, z0, z0 + h, col, mat, baies.get(cote, []))
        paroi = parois[cote[0].upper()]
        for k, baie in enumerate(baies.get(cote, [])):
            encadrer_la_fenetre(f"{name}_{cote}_baie_{k}", paroi, baie, col, mat)
        a0, a1 = le_long(cote[0].upper(), emprise)
        libre = min([a1 - a0] + [d for u0, u1, _, _ in baies.get(cote, []) for d in (u0 - a0, a1 - u1)])
        angle = min(1.4, libre - FENETRE_CADRE - 0.4)
        if angle >= 0.6:
            for k, u in enumerate((a0 + angle / 2, a1 - angle / 2)):
                pilastre(f"{name}_{cote}_pilastre_{k}", paroi, u, z0, z0 + h + CORNICHE_LISHKA[0][0], col, mat,
                         largeur=angle, saillie=0.4, bague=dorure)
    ceinture_de_corps(f"{name}_corniche", emprise, z0 + h, CORNICHE_LISHKA, col, mat, ALIYAH_DEBORD, filet=dorure)


def maake(name, x0, x1, y0, y1, z, col, mat=None):
    """Garde-corps de toit — « ועשית מעקה לגגך » (Deut. 22:8). Rambam, Rotzea'h 11:2 :
    « גגך » exclut ce qui n'est pas fait pour l'habitation. La Lishkat Parhedrin l'est —
    le Cohen Gadol y habite sept jours (Yoma 1:1), au point qu'elle est tenue à la
    mezouza (Yoma 11a). Hauteur minimale 10 tefa'him (Rotzea'h 11:3) ;
    3 amot est un CHOIX de lisibilité : c'est le décrochement qui, au-dessus de la
    corniche en saillie, donne au toit sa silhouette en gradin.
    """
    garde_corps(f"{name}_maake", (x0, x1, y0, y1), (z, z + MAAKE_H), MAAKE_EP, col, mat)


def kippa(name, x0, x1, y0, y1, z0, z1, rayon, col, mat=None, epaisseur=1.5, segments=48):
    """Toit plat de z0 à z1 sur l'ouverture (x0..x1, y0..y1) que laisse la corniche d'une lishka,
    percé en son milieu d'un oculus de `rayon` que coiffe une demi-sphère d'`epaisseur`.
    « כִּפָּה » (Middot 1:8), « שגגה דומה למקצת עגולה » (Rambam sur Tamid 1:1)."""
    cx, cy, hx, hy = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    exterieur = rayon + epaisseur
    index, verts, faces = {}, [], []

    def sommet(p):
        cle = tuple(round(c, 6) for c in p)
        if cle not in index:
            index[cle] = len(verts)
            verts.append(p)
        return index[cle]

    def face(*ids):
        ids = [i for k, i in enumerate(ids) if i != ids[k - 1]]
        if len(set(ids)) >= 3:
            faces.append(ids)

    coins = [math.atan2(sy * hy, sx * hx) % math.tau for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    angles = sorted(set(round(a, 9) for a in [math.tau * k / segments for k in range(segments)] + coins))

    def bord(a, z):
        c, s_ = math.cos(a), math.sin(a)
        t = min(hx / abs(c) if abs(c) > 1e-9 else math.inf, hy / abs(s_) if abs(s_) > 1e-9 else math.inf)
        return sommet((cx + t * c, cy + t * s_, z))

    def cercle(a, r, z):
        return sommet((cx + r * math.cos(a), cy + r * math.sin(a), z))

    latitudes = max(2, segments // 4)
    meridien = lambda r, i: (r * math.cos(math.pi / 2 * i / latitudes), r * math.sin(math.pi / 2 * i / latitudes))
    n = len(angles)
    for k in range(n):
        a, b = angles[k], angles[(k + 1) % n]
        face(bord(a, z1), bord(b, z1), cercle(b, exterieur, z1), cercle(a, exterieur, z1))
        face(bord(b, z0), bord(a, z0), cercle(a, rayon, z0), cercle(b, rayon, z0))
        face(bord(a, z0), bord(b, z0), bord(b, z1), bord(a, z1))
        face(cercle(b, rayon, z0), cercle(a, rayon, z0), cercle(a, rayon, z1), cercle(b, rayon, z1))
        for i in range(latitudes):
            (ro0, zo0), (ro1, zo1) = meridien(exterieur, i), meridien(exterieur, i + 1)
            (ri0, zi0), (ri1, zi1) = meridien(rayon, i), meridien(rayon, i + 1)
            face(cercle(a, ro0, z1 + zo0), cercle(b, ro0, z1 + zo0), cercle(b, ro1, z1 + zo1), cercle(a, ro1, z1 + zo1))
            face(cercle(b, ri0, z1 + zi0), cercle(a, ri0, z1 + zi0), cercle(a, ri1, z1 + zi1), cercle(b, ri1, z1 + zi1))
    return _lisser(mesh_from_pydata(name, verts, faces, col, mat), segments)


def medura(name, x0, x1, y0, y1, z, col, mat=None):
    """Foyer à même le sol : une bordure de pierre d'une demi-ama, et le lit de braises dedans."""
    lx, ly, bord, h = x1 - x0, y1 - y0, 0.5, 0.6
    for face, a, b, c, d in (("S", 0, lx, 0, bord), ("N", 0, lx, ly - bord, ly),
                             ("O", 0, bord, bord, ly - bord), ("E", lx - bord, lx, bord, ly - bord)):
        box(f"{name}_{face}", x0 + a, x0 + b, y0 + c, y0 + d, z, z + h, col, mat)
    braises(f"{name}_braises", x0 + bord, x1 - bord, y0 + bord, y1 - bord, z + 0.35, col, braise("Braise"))

def profil_courant(name, trace, profil, col, mat):
    """Un `profil` (saillie, cote) lu de bas en haut, tiré le long d'un `trace` (x, y) dont le dehors est à droite,
    coupé d'onglet à chaque angle : la moulure d'un seul tenant que les boîtes de `moulure` ne savent pas arrondir.
    Sans dos : enterré dans le mur, il prendrait sa part de la carte de lumière."""
    normales = []
    for (xa, ya), (xb, yb) in zip(trace, trace[1:]):
        long = math.hypot(xb - xa, yb - ya)
        normales.append(((yb - ya) / long, (xa - xb) / long))
    onglets = []
    for k in range(len(trace)):
        (ax, ay), (bx, by) = normales[max(k - 1, 0)], normales[min(k, len(normales) - 1)]
        part = 1 + ax * bx + ay * by
        onglets.append(((ax + bx) / part, (ay + by) / part))
    n, cotes = len(profil), len(trace) - 1
    # Chaque côté a ses sommets : plié aux angles, un dessous étroit passait pour large au dépliage et cuisait noir.
    verts = [(x + ox * d, y + oy * d, z) for k in range(cotes)
             for (x, y), (ox, oy) in zip(trace[k:k + 2], onglets[k:k + 2]) for d, z in profil]
    faces = [[2 * k * n + j, (2 * k + 1) * n + j, (2 * k + 1) * n + j + 1, 2 * k * n + j + 1]
             for k in range(cotes) for j in range(n - 1)]
    o = mesh_from_pydata(name, verts, faces + [list(range(n)), [(2 * cotes - 1) * n + j for j in reversed(range(n))]], col, mat)
    o["sans_biseau"] = True
    return o


def troncons(trace, coupures):
    """Le `trace` privé des `coupures` (début, fin), abscisses curvilignes, en morceaux qui gardent leurs angles."""
    cumuls = [0.0]
    for (xa, ya), (xb, yb) in zip(trace, trace[1:]):
        cumuls.append(cumuls[-1] + math.hypot(xb - xa, yb - ya))

    def en(s):
        k = min(max(i for i, c in enumerate(cumuls) if c <= s + 1e-9), len(trace) - 2)
        t = (s - cumuls[k]) / (cumuls[k + 1] - cumuls[k])
        return tuple(a + (b - a) * t for a, b in zip(trace[k], trace[k + 1]))

    libres, bord = [], 0.0
    for a, b in sorted(coupures):
        libres.append((bord, a))
        bord = max(bord, b)
    libres.append((bord, cumuls[-1]))
    return [[en(a), *(p for p, c in zip(trace, cumuls) if a + 1e-6 < c < b - 1e-6), en(b)] for a, b in libres if b - a > 1e-3]


def _hors_reserve(a0, a1, zb, zh, reserve):
    """Ce qui reste de [a0, a1] une fois retirés les intervalles que ce bandeau croise."""
    bord, morceaux = a0, []
    for r0, r1 in sorted((r0, r1) for r0, r1, rb, rh in reserve if zh > rb and zb < rh):
        if r0 > bord:
            morceaux.append((bord, min(r0, a1)))
        bord = max(bord, r1)
    if bord < a1:
        morceaux.append((bord, a1))
    return [(u0, u1) for u0, u1 in morceaux if u1 > u0]


def creneaux(name, x0, x1, y0, y1, z, col, mat=None, pas=4.0, large=2.0, haut=2.0):
    """Merlons sur la crête d'un mur, le long de son grand côté.

    Aucune source halakhique : c'est l'appareil hérodien que les stylisations des
    plans 1 et 14b dessinent d'elles-mêmes (« crenellated outer wall »), et que le
    blockout doit donc porter pour qu'il ne change pas d'une image à l'autre. CHOIX.
    """
    long_x = (x1 - x0) >= (y1 - y0)
    a0, a1 = (x0, x1) if long_x else (y0, y1)
    for k, c in enumerate(plage(a0 + pas / 2, a1 - pas / 2, pas)):
        if long_x:
            box(f"{name}_{k:03d}", c - large / 2, c + large / 2, y0, y1, z, z + haut, col, mat)
        else:
            box(f"{name}_{k:03d}", x0, x1, c - large / 2, c + large / 2, z, z + haut, col, mat)


# Profils des moulures, de bas en haut : (cote depuis la référence, cote suivante, part
# de la saillie). PLUSIEURS assises et non une seule : un mur qui s'arrête net se lit en
# boîte, et une assise unique en débord ne fait qu'élargir la boîte. Ce qu'on lit d'un
# socle ou d'une corniche, ce sont leurs LIGNES D'OMBRE, et il en faut deux — l'assise
# qui déborde le plus, puis celle qui se retire.
# CORNICHE se réfère à la crête et monte d'une demi-ama au-dessus ; SOCLE se réfère au
# sol où le mur se pose. Aucune source ne moulure l'enceinte : CHOIX, mais dans la
# langue que les sources donnent au Temple — le כַּרְכֹּב du Mizbea'h (Shemot 27:5 ; Zeva'him 62a),
# l'assise en débord du Bayit
# (« אַפֵּיק שָׂפָה וְעַיֵּיל שָׂפָה », Baba Batra 4a).
# CHOIX de taille pour les deux cours : gradins sous le larmier, gorge sous
# la tablette du socle. Même enveloppe et même lit de pose du filet d'or.
CORNICHE = ((-2.20, -1.98, 0.34), (-1.98, -1.77, 0.54), (-1.77, -1.55, 0.72),
            (-1.55, -0.30, 1.00), (-0.30, -0.12, 0.78), (-0.12, 0.60, 0.60))
SOCLE = ((0.00, 0.32, 1.00), (0.32, 1.54, 0.84), (1.54, 1.69, 0.72),
         (1.69, 1.90, 1.00), (1.90, 2.14, 0.66), (2.14, 2.60, 0.42))
BANDEAU = ((0.00, 1.30, 1.00), (1.30, 1.70, 0.40))
# Les chambres : leur bandeau est plus mince, et leur corniche tient sous la crête, que leur toit et son garde-corps prolongent.
BANDEAU_CHAMBRE = ((0, 0.18, 0.74), (0.18, 0.38, 1), (0.38, 1.10, 0.74), (1.10, 1.30, 1), (1.30, 1.70, 0.40))
CORNICHE_LISHKA = tuple((zb - CORNICHE[-1][1], zh - CORNICHE[-1][1], part) for zb, zh, part in CORNICHE)
PORTE_COURONNEMENT = 2.0  # CHOIX : de la baie d'une chambre à son bandeau, le linteau et sa corniche
ALIYAH_DEBORD = 0.9       # CHOIX : saillie de la corniche d'une chambre haute
# La saillie est calée sur celle des lishkot de l'Azara (LISHKA_DEBORD), et pour la même
# raison : c'est la mesure au-dessous de laquelle une moulure cesse de jeter une ombre.
# À 0,75 ama, la corniche se lisait encore en filet sale au sommet d'un mur de dix-sept
# mètres ; à 1,4, sous un soleil rasant, elle porte son ombre sur six amot de parement.
SAILLIE_MOULURE = 1.4
SAILLIE_BANDEAU = 0.8
# Un filet d'or sur la face du larmier. AUCUNE SOURCE ne dore une corniche : c'est le
# seul poste purement électif de l'enceinte, couvert par « וּמְפָאֲרִין אוֹתוֹ וּמְיַפִּין כְּפִי
# כֹּחָן… לָטוּחַ אוֹתוֹ בְּזָהָב » (Rambam, Beit HaBe'hira 1:11). Il se coupe d'ici, et il faut
# le garder mince : les six portes d'or de Middot 2:3 ne se lisent comme de l'or que
# tant que l'or est rare dans le champ.
FILET_OR = True
FILET_PART, FILET_EPAISSEUR = 0.34, 0.05


def _mitre(a, dehors, regle, p):
    """Où s'arrête un membre de moulure au bout d'un mur, selon ce qu'il y trouve.

    Chaque assise déborde de sa propre valeur : le bout ne peut donc pas être chiffré
    au point d'appel, sinon les membres les plus minces laissent une encoche à l'angle
    et les plus larges un moignon en l'air.
    """
    return {"deborde": a + dehors * p,     # ce mur prend l'angle
            "bute": a - dehors * p,        # il s'arrête contre la saillie de l'autre
            "libre": a}[regle]             # il n'y a rien à cet angle


def moulure(name, x0, x1, y0, y1, z, profil, col, mat=None, saillie=SAILLIE_MOULURE,
            mitres=("libre", "libre"), cotes=(True, True), reserve=(), filet=None):
    """Assises en débord au pied ou à la crête d'un mur, cotées par `profil` depuis `z`.

    Le blockout le disait déjà des lishkot de l'Azara — « posée en boîte nue, une lishka
    ne se lit pas : à 750 amot elle n'a ni pied, ni sommet, ni ombre sur elle-même » —
    et leur donnait socle, bandeau et corniche. L'enceinte et les cours n'en avaient
    jamais eu : leurs murs s'arrêtaient sur une arête vive et sortaient de terre sans
    pied, ce qui les faisait lire en gros œuvre non fini.

    `mitres` dit ce que rencontre chaque bout du grand côté (voir `_mitre`) ; `cotes`,
    de quelle face du mur la moulure sort — un mur de soutènement n'a pas le même sol
    des deux côtés ; `reserve`, les intervalles du grand côté qu'elle saute ; `filet`,
    la matière d'un mince bandeau posé sur la face de l'assise la plus saillante.
    """
    long_x = (x1 - x0) >= (y1 - y0)
    a0, a1 = (x0, x1) if long_x else (y0, y1)
    bas, haut = z + min(zb for zb, _, _ in profil), z + max(zh for _, zh, _ in profil)
    larmier = max(range(len(profil)), key=lambda k: profil[k][2])
    for i, (zb, zh, part) in enumerate(profil):
        p = saillie * part
        p0, p1 = (p if cotes[0] else 0.0), (p if cotes[1] else 0.0)
        u0, u1 = _mitre(a0, -1, mitres[0], p), _mitre(a1, 1, mitres[1], p)
        morceaux = _hors_reserve(u0, u1, z + zb, z + zh,
                                 [(r0, r1, bas, haut) for r0, r1 in reserve])
        for j, (v0, v1) in enumerate(morceaux):
            if long_x:
                box(f"{name}_{i}{j}", v0, v1, y0 - p0, y1 + p1, z + zb, z + zh, col, mat)
            else:
                box(f"{name}_{i}{j}", x0 - p0, x1 + p1, v0, v1, z + zb, z + zh, col, mat)
        if filet is None or i != larmier:
            continue
        e = FILET_EPAISSEUR
        milieu, moitie = z + (zb + zh) / 2, (zh - zb) * FILET_PART / 2
        for j, (v0, v1) in enumerate(morceaux):
            for k, (sort, face) in enumerate(((cotes[0], y0 - p0 if long_x else x0 - p0),
                                              (cotes[1], y1 + p1 if long_x else x1 + p1))):
                if not sort:
                    continue
                bornes = ((v0, v1, face - e, face + e) if long_x else
                          (face - e, face + e, v0, v1))
                box(f"{name}_filet_{k}{j}", *bornes, milieu - moitie, milieu + moitie,
                    col, filet)


def ceinture(name, x0, x1, y0, y1, epaisseur, z, profil, col, mat=None,
             saillie=SAILLIE_MOULURE, filet=None, baies=None):
    """La moulure de `moulure`, mais sur les quatre côtés d'une enceinte fermée.

    Un mur seul se coupe là où un corps de porte passe la crête ; ici les quatre côtés
    sont solidaires, et ce qui compte est qu'ils s'aboutent au lieu de se recouvrir —
    deux boîtes coplanaires clignotent. Les côtés sud et nord prennent les angles, les
    côtés est et ouest s'arrêtent contre eux.

    `baies` : `{face: [(u0, u1), …]}`, ce que la moulure laisse libre le long d'une face.
    Un socle qui court devant une porte la rehausse d'autant, et en fait une fenêtre.
    """
    baies = baies or {}
    larmier = max(range(len(profil)), key=lambda k: profil[k][2])
    for i, (zb, zh, part) in enumerate(profil):
        p, e = saillie * part, epaisseur
        for face, bornes in (("S", (x0 - p, x1 + p, y0 - p, y0 + e + p)),
                             ("N", (x0 - p, x1 + p, y1 - e - p, y1 + p)),
                             ("O", (x0 - p, x0 + e + p, y0 + e, y1 - e)),
                             ("E", (x1 - e - p, x1 + p, y0 + e, y1 - e))):
            if face not in baies:
                box(f"{name}_{face}{i}", *bornes, z + zb, z + zh, col, mat)
                continue
            paroi_percee(f"{name}_{face}{i}", *bornes, z + zb, z + zh, col, mat,
                         [(u0, u1, z + zb, z + zh) for u0, u1 in baies[face]])
        if filet is None or i != larmier:
            continue
        # Le filet ne court que sur les faces EXTÉRIEURES : à l'intérieur d'une lishka
        # à ciel ouvert, il n'y a personne pour le voir.
        d = FILET_EPAISSEUR
        milieu, moitie = z + (zb + zh) / 2, (zh - zb) * FILET_PART / 2
        for suffixe, bornes in (
                ("S", (x0 - p, x1 + p, y0 - p - d, y0 - p + d)),
                ("N", (x0 - p, x1 + p, y1 + p - d, y1 + p + d)),
                ("O", (x0 - p - d, x0 - p + d, y0 + e, y1 - e)),
                ("E", (x1 + p - d, x1 + p + d, y0 + e, y1 - e))):
            box(f"{name}_filet_{suffixe}", *bornes, milieu - moitie, milieu + moitie,
                col, filet)


def dalle_trouee(name, x0, x1, y0, y1, z0, z1, trou, col, mat=None):
    """Dalle percée d'une ouverture rectangulaire : quatre boîtes qui l'entourent.

    Le blockout ne fait aucune booléenne — chaque volume est posé en `bpy.data`. Une
    cuve enterrée demande pourtant que le dallage ET le podium s'écartent d'elle, sinon
    elle est pleine de pierre.
    """
    tx0, tx1, ty0, ty1 = trou
    box(f"{name}_S", x0, x1, y0, ty0, z0, z1, col, mat)
    box(f"{name}_N", x0, x1, ty1, y1, z0, z1, col, mat)
    box(f"{name}_O", x0, tx0, ty0, ty1, z0, z1, col, mat)
    box(f"{name}_E", tx1, x1, ty0, ty1, z0, z1, col, mat)


def _retrancher(bloc, vide):
    """Ce qui reste de la boîte `bloc` une fois ôtée la boîte `vide` : six boîtes au plus."""
    x0, x1, y0, y1, z0, z1 = bloc
    a0, a1, b0, b1, c0, c1 = vide
    if a0 >= x1 or a1 <= x0 or b0 >= y1 or b1 <= y0 or c0 >= z1 or c1 <= z0:
        return [bloc]
    zb, zh = max(z0, c0), min(z1, c1)
    xa, xb = max(x0, a0), min(x1, a1)
    restes = [(x0, x1, y0, y1, z0, zb), (x0, x1, y0, y1, zh, z1),
              (x0, xa, y0, y1, zb, zh), (xb, x1, y0, y1, zb, zh),
              (xa, xb, y0, max(y0, b0), zb, zh), (xa, xb, min(y1, b1), y1, zb, zh)]
    return [r for r in restes if r[0] < r[1] and r[2] < r[3] and r[4] < r[5]]


def massif_evide(name, x0, x1, y0, y1, z0, z1, vides, col, mat=None):
    """Masse pleine dont on ôte des vides `(x0, x1, y0, y1, z0, z1)` : les boîtes qui restent.

    `dalle_trouee` perce un plancher de part en part ; un tunnel passe à mi-hauteur d'une
    masse. Les coupes ne sont pas des arêtes de pierre : les morceaux ne prennent pas de
    biseau, qui creuserait une rainure le long de chacune, en travers du dallage.
    """
    blocs = [(x0, x1, y0, y1, z0, z1)]
    for vide in vides:
        blocs = [reste for bloc in blocs for reste in _retrancher(bloc, vide)]
    if len(blocs) == 1:
        box(name, *blocs[0], col, mat)
        return
    for k, bloc in enumerate(blocs):
        morceau_de_mur(box(f"{name}_{k:02d}", *bloc, col, mat), name)


EPAISSEUR_PLACAGE = 0.1   # amot : l'or est une feuille, la boîte doit rester visible

# Un שער a ses vantaux — « כָּל הַפְּתָחִים שֶׁהָיוּ שָׁם הָיוּ לָהֶן דְּלָתוֹת, חוּץ מִשֶּׁל אוּלָם » (Middot 2:3) — sur un pivot (Rambam sur Middot 2:3, « ציר השער »).
# Cadre, panneaux, clous et anneau : CHOIX (Beit HaBe'hira 1:11), sans figure, que le corpus réserve aux portes du Bayit.
VANTAIL_EP = 0.3
VANTAIL_CADRE = 0.55
VANTAIL_PANNEAU = 3.6     # hauteur visée d'un panneau
VANTAIL_RELIEF = 0.12     # saillie du cadre sur l'âme ; le panneau en prend la moitié
VANTAIL_CLOU = 0.15
VANTAIL_PIVOT = 0.2


def _hors_trou(rect, trou):
    """Ce qui reste du rectangle `(u0, u1, zb, zh)` une fois retiré `trou`, en quatre morceaux au plus."""
    u0, u1, zb, zh = rect
    if trou is None or trou[0] >= u1 or trou[1] <= u0 or trou[2] >= zh or trou[3] <= zb:
        return [rect]
    t0, t1, tb, th = max(trou[0], u0), min(trou[1], u1), max(trou[2], zb), min(trou[3], zh)
    morceaux = [(u0, u1, zb, tb), (u0, u1, th, zh), (u0, t0, tb, th), (t1, u1, tb, th)]
    return [r for r in morceaux if r[1] - r[0] > 1e-6 and r[3] - r[2] > 1e-6]


def vantail(nom, paroi, a0, a1, z0, h, col, mat, garniture=None, gond=None, guichet=None):
    """Un vantail de `a0` à `a1` le long de `paroi` = (axe, cote de son dos, sens de sa face ouvragée).

    Âme, cadre de montants et de traverses, panneaux en table saillante, clous de `garniture` aux
    croisées, pivot sur le chant `gond`, anneau près du chant libre. `guichet` = (u0, u1, zb, zh) : la
    baie d'un פִּשְׁפָּשׁ que l'âme laisse ouverte et que le décor contourne.
    """
    axe, cote, sens = paroi
    garniture = garniture or mat

    def pose(suffixe, rect, d0, d1, matiere):
        for k, (u0, u1, zb, zh) in enumerate(_hors_trou(rect, guichet)):
            ds = sorted((cote + sens * d0, cote + sens * d1))
            bornes = (u0, u1, *ds) if axe == "x" else (*ds, u0, u1)
            box(f"{nom}_{suffixe}{'' if k == 0 else f'_{k}'}", *bornes, zb, zh, col, matiere)

    ep, c, r = VANTAIL_EP, VANTAIL_CADRE, VANTAIL_RELIEF
    ds = sorted((cote, cote + sens * ep))
    ame = (a0, a1, *ds) if axe == "x" else (*ds, a0, a1)
    if guichet is None:
        box(f"{nom}_ame", *ame, z0, z0 + h, col, mat)
    else:
        paroi_percee(f"{nom}_ame", *ame, z0, z0 + h, col, mat, [guichet])
    colonnes = 2 if a1 - a0 >= 3.5 else 1
    rangs = max(1, round((h - c) / VANTAIL_PANNEAU))
    montants = [a0 + c / 2 + (a1 - a0 - c) * k / colonnes for k in range(colonnes + 1)]
    traverses = [z0 + c / 2 + (h - c) * k / rangs for k in range(rangs + 1)]
    for k, u in enumerate(montants):
        pose(f"montant_{k}", (u - c / 2, u + c / 2, z0, z0 + h), ep, ep + r, mat)
    for k, z in enumerate(traverses):
        pose(f"traverse_{k}", (a0 + c, a1 - c, z - c / 2, z + c / 2), ep, ep + r, mat)
    retrait = 0.25
    for i, (ua, ub) in enumerate(zip(montants, montants[1:])):
        for j, (za, zb) in enumerate(zip(traverses, traverses[1:])):
            pose(f"panneau_{i}{j}", (ua + c / 2 + retrait, ub - c / 2 - retrait, za + c / 2 + retrait,
                                     zb - c / 2 - retrait), ep, ep + r / 2, mat)
    e = VANTAIL_CLOU
    for i, u in enumerate(montants):
        for j, z in enumerate(traverses):
            tete = (u - e, u + e, z - e, z + e)
            if _hors_trou(tete, guichet) == [tete]:
                pose(f"clou_{i}{j}", tete, ep + r, ep + r + 0.08, garniture)
    if gond is not None:
        x, y = (gond, cote + sens * ep / 2) if axe == "x" else (cote + sens * ep / 2, gond)
        cyl(f"{nom}_pivot", x, y, z0, z0 + h, VANTAIL_PIVOT, col, garniture, verts=12)
    if guichet is not None or gond is None:
        return
    libre = a1 if abs(gond - a0) < abs(gond - a1) else a0
    u = libre - math.copysign(1.0, libre - gond)
    z = z0 + min(2.6, h / 3)
    pose("anneau_platine", (u - 0.3, u + 0.3, z - 0.3, z + 0.3), ep + r, ep + r + 0.06, garniture)
    d = cote + sens * (ep + r + 0.1)
    x, y = (u, d) if axe == "x" else (d, u)
    tore(f"{nom}_anneau", x, y, z - 0.35, 0.35, 0.06, col, garniture,
         rotation=(math.pi / 2, 0, 0) if axe == "x" else (0, math.pi / 2, 0), majeur=24, mineur=8)


def battants(nom, axe, centre, d0, d1, z0, h, col, mat, garniture=None, largeur=10):
    """Les deux vantaux d'un שער ouvert, rabattus contre ses jambages, la face ouvragée vers le passage.

    `axe` : celui le long duquel court le mur. `d0` : la face où ils pivotent ; ils courent jusqu'à `d1`,
    dans l'épaisseur du mur et au-delà quand elle est plus mince qu'eux.
    """
    autre = "y" if axe == "x" else "x"
    a0, a1 = sorted((d0, d1))
    for cote, sens, cote_nom in ((centre - largeur / 2 + EPAISSEUR_PLACAGE, 1, "O" if axe == "x" else "S"),
                                 (centre + largeur / 2 - EPAISSEUR_PLACAGE, -1, "E" if axe == "x" else "N")):
        vantail(f"{nom}_{cote_nom}", (autre, cote, sens), a0, a1, z0, h, col, mat, garniture, gond=d0)


TEFAH_DE_MEZUZA = 0.3     # ce que le vantail laisse nu du jambage, au-dehors


def vantaux_replies(nom, paroi, porte, epaisseur, col, mat=None, garniture=None):
    """Les vantaux ouverts d'une `porte`, de cèdre à un פתח de chambre, dans l'épaisseur de son mur : « כָּל הַפְּתָחִים… הָיוּ לָהֶן דְּלָתוֹת » (Middot 2:3).

    Un vantail plus long que le mur n'est épais buterait, rabattu, dans les degrés ou le mobilier : il se plie en deux,
    comme « שְׁנֵי צְלָעִים הַדֶּלֶת הָאַחַת גְּלִילִים » (Melakhim I 6:34). Bois, pli, clous de bronze : CHOIX.
    """
    mat, garniture = mat or MAT_CEDRE(), garniture or mat or MAT_BRONZE()
    axe, cote, sens = paroi
    plis = 1 if porte.largeur / 2 <= epaisseur else 2
    pli = porte.largeur / 2 / plis
    retrait = TEFAH_DE_MEZUZA if pli <= epaisseur else epaisseur - pli
    dehors, dedans = cote - sens * retrait, cote - sens * (retrait + pli)
    a0, a1 = sorted((dehors, dedans))
    for bout, vers in (("0", 1), ("1", -1)):
        jambage = porte.centre - vers * porte.largeur / 2
        if plis == 2:
            d0, d1 = sorted((jambage, jambage + vers * VANTAIL_EP))
            bornes = (d0, d1, a0, a1) if axe == "x" else (a0, a1, d0, d1)
            box(f"{nom}_{bout}_pli", *bornes, porte.seuil, porte.seuil + porte.hauteur, col, mat)
            jambage += vers * (VANTAIL_EP + 0.03)
        vantail(f"{nom}_{bout}", ("y" if axe == "x" else "x", jambage, vers), a0, a1, porte.seuil, porte.hauteur, col,
                mat, garniture, gond=dehors)


# Encadrement d'un שער. Ce que les sources donnent à une porte du Temple, et rien de
# plus : un LINTEAU — « כָּל הַשְּׁעָרִים שֶׁהָיוּ שָׁם הָיוּ לָהֶן שְׁקוֹפוֹת » (Middot 2:3), et c'est
# la michna qui exclut l'arc, pas une règle de style ; l'OR sur toute la baie — « כָּל
# הַשְּׁעָרִים… נִשְׁתַּנּוּ לִהְיוֹת שֶׁל זָהָב, חוּץ מִשַּׁעַר נִקָּנוֹר » (2:3), lu comme la baie entière
# et non ses seuls vantaux (ARBITRAGE, fiche §3) ; et une TIMORA par jambage —
# « וְתִמֹרִים אֶל־אֵילָיו, אֶחָד מִפּוֹ וְאֶחָד מִפּוֹ » (Ye'hezkel 40:26, 31, 34, 37), le seul
# ornement que le corpus pose sur une baie de cour.
# Le chambranle et sa corniche sont un CHOIX, dans la langue des moulures de l'enceinte
# et couverts par « וּמְפָאֲרִין אוֹתוֹ וּמְיַפִּין כְּפִי כֹּחָן » (Rambam, Beit HaBe'hira 1:11).
# Ils sont ce qui manquait : une baie percée dans un nu de vingt-cinq amot n'est pas
# une porte, c'est un trou — rien n'y dit où l'on entre, et les six portes d'or de
# Middot 2:3 ne se voyaient pas mieux que les trumeaux entre elles.
CHAMBRANLE = 3.0          # largeur du jambage bâti, en amot
# Ce dont un chambranle de `CHAMBRANLE` de large sort du parement. Il part de
# `SAILLIE_MOULURE`, pour la raison qui y est chiffrée — au-dessous, un ressaut ne jette
# plus d'ombre sur un mur de dix-sept mètres et redevient un filet sale ; mesuré ici, à
# 0,7 ama le chambranle de Nikanor était bâti et INVISIBLE, un jambage étant vertical et
# n'ayant que sa saillie pour se donner. Et il en sort un rien de PLUS, parce qu'il
# traverse le socle et le bandeau du mur : à saillie égale, sa face et la leur se
# disputeraient le même plan sur toute la hauteur du jambage.
CHAMBRANLE_NU = SAILLIE_MOULURE + 0.3
CHAMBRANLE_LISERE = 0.5   # le filet qui le borde, et sa seconde ligne d'ombre
CHAMBRANLE_FILET = 0.15   # largeur du filet de métal sur ses arêtes
# La corniche qui couronne le chambranle sort plus que lui, comme le larmier d'un mur
# sort de son nu et pour la même raison : c'est le ressaut le plus fort qui porte
# l'ombre, et une porte qui n'en jette pas ne se voit pas du fond de la cour.
CHAMBRANLE_CORNICHE = 1.7        # sa hauteur, quand la place au-dessus de la baie le permet
# Largeur du palmier, en part de la largeur du jambage : c'est le jambage qui doit le
# contenir. Réglé par la HAUTEUR (deux fois le cadre), le dattier aux palmes ouvertes
# — large des trois quarts de sa hauteur — débordait le jambage d'un quart de chaque côté,
# et se lisait posé sur le mur ; sur le cadre étroit d'un corps de porte, une timora à
# cote fixe faisait de même.
TIMORA_SUR_CADRE = 0.7
# « הָאַיִל מְזוּזוֹת חֲמִשִׁית » (Melakhim I 6:31) : « חמש צלעות זו לפנים מזו » (Radak), des ressauts emboîtés entre le chambranle et la baie.
# Leur nombre croît avec la sainteté — « החמשית לדביר והרביעית להיכל… והראשונה לעזרה » (Ralbag) : un aux cours extérieures, deux à l'Azara.
RESSAUT, RESSAUT_HAUT, RESSAUTS_MAX = 0.6, 0.4, 2
# L'emprise d'un cadre de porte de part et d'autre de sa baie, ressauts et corniche compris.
ENCADREMENT_SHAAR = RESSAUTS_MAX * RESSAUT + CHAMBRANLE + CHAMBRANLE_LISERE + 0.4


def poseur(nom, paroi, col, mat):
    """`pose(suffixe, u0, u1, zb, zh, d0, d1, matiere)` : une boîte le long de `paroi`, de `d0` à `d1` hors de son nu."""
    axe, cote, sens = paroi

    def pose(suffixe, u0, u1, zb, zh, d0, d1, matiere=None):
        bornes = ((u0, u1, cote + sens * d0, cote + sens * d1) if axe == "x" else
                  (cote + sens * d0, cote + sens * d1, u0, u1))
        if abs(u1 - u0) > 1e-6 and zh - zb > 1e-6:
            box(f"{nom}_{suffixe}", *sorted(bornes[:2]), *sorted(bornes[2:]), zb, zh,
                col, mat if matiere is None else matiere)
    return pose


def baie_de_shaar(nom, paroi, centre, z0, ebrasement, col, metal, largeur=10, hauteur=20, ressauts=0, pied=None,
                  nu=CHAMBRANLE_NU):
    """La baie d'un שער sans son chambranle : ses ressauts en `metal`, et ce métal sur `ebrasement` de l'embrasure.

    Mêmes `paroi`, `ressauts` et `pied` que `shaar`, qui la pose sous son cadre ; `nu`, la saillie du chambranle,
    dont les ressauts prennent leur part. Un `ebrasement` nul laisse l'embrasure nue.
    """
    demi, haut = largeur / 2, z0 + hauteur
    pied = z0 if pied is None else pied
    pose = poseur(nom, paroi, col, metal)
    for k in range(1, ressauts + 1):
        a, saillie = demi + k * RESSAUT, nu * k / (ressauts + 1)
        for face, sortie in (("O", -1), ("E", 1)):
            pose(f"ressaut_{k}_jambage_{face}", centre + sortie * (a - RESSAUT), centre + sortie * a,
                 pied, haut + k * RESSAUT_HAUT, 0.0, saillie)
        pose(f"ressaut_{k}_traverse", centre - a, centre + a, haut + (k - 1) * RESSAUT_HAUT,
             haut + k * RESSAUT_HAUT, 0.0, saillie)
    if not ebrasement:
        return
    # L'or prend l'ÉBRASEMENT, sur toute l'épaisseur du mur, et la שקופה avec lui : la
    # michna dit le שער, et deux michnayot plus haut elle donne à chaque שער sa שקופה.
    # Posé sur la seule face extérieure il ne se voyait que de face ; c'est dans
    # l'embrasure qu'on le regarde, et de toute la cour.
    e = EPAISSEUR_PLACAGE
    for face, sortie in (("O", -1), ("E", 1)):
        pose(f"or_jambage_{face}", centre + sortie * demi, centre + sortie * (demi - e),
             z0, haut, 0.0, -ebrasement)
    pose("or_shkufa", centre - demi, centre + demi, haut - e, haut, 0.0, -ebrasement)


def habiller_jambage(pose, limites, niveaux):
    """CHOIX de restitution : deux montants en relief encadrent la timora.
    Le socle et le tailloir restent dans la largeur du jambage, hors du passage.
    """
    a, b, nu = limites
    pied, tete, milieu, palmier = niveaux
    rive = (b - a) * 0.085
    for rang, (bas, haut, sortie) in enumerate((
        (pied, pied + 0.36, 0.42), (pied + 0.36, pied + 1.68, 0.23),
        (pied + 1.68, pied + 1.86, 0.36), (pied + 1.86, pied + 2.12, 0.15),
        (tete - 1.24, tete - 1.06, 0.31), (tete - 1.06, tete - 0.64, 0.16),
        (tete - 0.64, tete - 0.39, 0.35), (tete - 0.39, tete, 0.54),
    )):
        pose(f"assise_{rang}", a, b, bas, haut, nu, nu + sortie)
    for i, u in enumerate((a, b - rive)):
        pose(f"montant_{i}", u, u + rive, pied + 2.12, tete - 1.24, nu, nu + 0.14)
    for i, sens in enumerate((-1, 1)):
        z = milieu + sens * (palmier / 2 + 0.28)
        pose(f"table_{i}", a + rive, b - rive, z - 0.09, z + 0.09, nu, nu + 0.11)


def shaar(nom, paroi, centre, z0, sommet, ebrasement, col, mat=None, metal=None,
          largeur=10, hauteur=20, cadre=CHAMBRANLE, ressauts=0, pied=None):
    """L'encadrement bâti d'une porte : ressauts, chambranle, corniche, timorim, or de la baie.

    `paroi` : (axe, cote de la face, sens de la saillie) — la face EXTÉRIEURE, celle
    qu'on regarde en arrivant, dans le repère de `_repere`. Tout le bâti SORT du nu :
    une pièce rapportée dont la face arrière est au nu du mur tourne le dos à celle du
    mur, et les deux ne se disputent pas le même plan ; posée à cheval, elle
    clignoterait sur toute sa longueur.
    `sommet` : la cote où le cadre s'arrête — sous le couronnement du mur, qu'il ne doit
    pas traverser. `ebrasement` : la profondeur que l'or de CETTE face tapisse dans la
    baie ; une porte cadrée des deux côtés en donne la moitié à chacune, et les deux
    plaques s'aboutent au milieu du mur au lieu de se recouvrir. `metal` : ce dont ce
    שער « a été changé » (Middot 2:3) — l'or partout, le bronze à Nikanor, rien pour un
    פתח de chambre, qui n'est pas un שער. `ressauts` : de la baie au chambranle, de plus en plus saillants,
    du métal de la baie. `pied` : où descendent les jambages quand le sol devant la face est plus bas que le seuil.
    """
    axe, cote, sens = paroi
    demi, haut = largeur / 2, z0 + hauteur
    pied = z0 if pied is None else pied
    corniche = min(CHAMBRANLE_CORNICHE, (sommet - haut) * 0.55)
    tete = sommet - corniche
    interieur, dessus = demi + ressauts * RESSAUT, haut + ressauts * RESSAUT_HAUT
    assert dessus < tete, f"{nom} : {ressauts} ressauts ne tiennent pas sous la corniche"
    # La saillie suit la largeur du chambranle : un cadre étroit qui sortirait autant
    # qu'un large serait un boudin, et c'est celui d'un corps de porte qui le montrait.
    nu = CHAMBRANLE_NU * cadre / CHAMBRANLE
    pose = poseur(nom, paroi, col, mat)
    baie_de_shaar(nom, paroi, centre, z0, ebrasement if metal else 0, col, metal or mat, largeur, hauteur, ressauts,
                  pied, nu)
    # Le chambranle : deux jambages et la traverse qui les joint, puis le liseré qui les
    # borde. Une seule assise en débord n'élargirait que la baie ; ce qui fait lire un
    # cadre, ce sont ses DEUX lignes d'ombre — la même règle qu'aux corniches de
    # l'enceinte, et la même raison : sous un demi-pied de ressaut, un soleil rasant
    # n'écrit plus rien.
    for nommage, large, saillie in (("cadre", cadre, nu),
                                    ("lisere", cadre + CHAMBRANLE_LISERE, nu * 0.45)):
        for face, sortie in (("O", -1), ("E", 1)):
            pose(f"{nommage}_jambage_{face}", centre + sortie * interieur,
                 centre + sortie * (interieur + large), pied, tete, 0.0, saillie)
        pose(f"{nommage}_traverse", centre - interieur, centre + interieur, dessus, tete, 0.0, saillie)
    # Le larmier puis la couvertine qui se retire : les deux mêmes lignes d'ombre qu'aux
    # corniches de l'enceinte, et tout tient SOUS `sommet` — au-dessus commence le
    # couronnement du mur, qui sort davantage et avalerait ce qui monterait dedans.
    debord = interieur - demi + cadre + CHAMBRANLE_LISERE + 0.4
    pose("corniche_larmier", centre - demi - debord, centre + demi + debord,
         tete, sommet - 0.35, 0.0, nu * 1.5)
    pose("corniche_couvertine", centre - demi - debord + 0.3, centre + demi + debord - 0.3,
         sommet - 0.35, sommet, 0.0, nu * 1.1)
    # « וְתִמֹרִים אֶל־אֵילָיו » : le palmier se pose sur la face du jambage, pas sur le nu du
    # mur — c'est de l'איל que parle le verset. Il se dore avec le שער, et reste de la
    # pierre du mur là où aucune source ne met d'or.
    jambage = (axe, cote + sens * nu, sens)
    palmier = min(cadre * TIMORA_SUR_CADRE / largeur_gravure("timora"), hauteur * 0.4)
    for face, sortie in (("O", -1), ("E", 1)):
        timora(f"{nom}_timora_{face}", jambage, centre + sortie * (interieur + cadre / 2),
               z0 + (hauteur - palmier) / 2, palmier, col, metal or mat)
        if nom.startswith(("Azara_porte_", "Nikanor_ouest", "Lishkat_", "Beit_")) and hauteur >= 12 and cadre >= 2:
            bord = CHAMBRANLE_FILET if metal else 0
            a, b = sorted(centre + sortie * (interieur + d) for d in (bord, cadre - bord))
            habiller_jambage(poseur(f"{nom}_{face}", paroi, col, mat), (a, b, nu),
                              (pied, tete, z0 + hauteur / 2, palmier))
    if metal is None:
        return
    # Filets du métal de la baie sur les arêtes du chambranle et au larmier, comme `FILET_OR` aux corniches : CHOIX (Beit HaBe'hira 1:11).
    f, d = CHAMBRANLE_FILET, (nu - FILET_EPAISSEUR, nu + FILET_EPAISSEUR)
    for face, sortie in (("O", -1), ("E", 1)):
        pose(f"filet_baie_{face}", centre + sortie * interieur, centre + sortie * (interieur + f), pied, dessus + f,
             *d, metal)
        pose(f"filet_bord_{face}", centre + sortie * (interieur + cadre - f), centre + sortie * (interieur + cadre),
             pied, tete, *d, metal)
    pose("filet_shkufa", centre - interieur - f, centre + interieur + f, dessus, dessus + f, *d, metal)
    milieu, moitie = (tete + sommet - 0.35) / 2, (sommet - 0.35 - tete) * FILET_PART / 2
    pose("filet_larmier", centre - demi - debord - FILET_EPAISSEUR, centre + demi + debord + FILET_EPAISSEUR,
         milieu - moitie, milieu + moitie, nu * 1.5 - FILET_EPAISSEUR, nu * 1.5 + FILET_EPAISSEUR, metal)


# Pilastre engagé : fût, astragale, chapiteau. CHOIX (Rambam, Beit HaBe'hira 1:11). Sous
# le soleil rasant du plan 1 un ressaut vertical ne jette pas d'ombre (voir l'appareil des
# lishkot) : c'est le chapiteau, en débord, qui le fait lire de loin.
PILASTRE_CHAPITEAU = 1.2

def pilastre(nom, paroi, u, z0, z1, col, mat=None, largeur=2.5, saillie=0.9, bague=None):
    """`paroi` : (axe, cote de la face, sens de la saillie), comme pour `shaar`. `bague` : la matière de l'astragale."""
    axe, cote, sens = paroi

    def pose(suffixe, demi, zb, zh, d, matiere=mat):
        if axe == "x":
            box(f"{nom}_{suffixe}", u - demi, u + demi, cote, cote + sens * d, zb, zh, col, matiere)
        else:
            box(f"{nom}_{suffixe}", cote, cote + sens * d, u - demi, u + demi, zb, zh, col, matiere)

    pied_chapiteau = z1 - PILASTRE_CHAPITEAU
    pose("fut", largeur / 2, z0, pied_chapiteau, saillie)
    pose("astragale", largeur / 2 + 0.15, pied_chapiteau, pied_chapiteau + 0.3, saillie + 0.15, bague or mat)
    if col in ("10_EzratNashim", "20_Azara", "80_Lishkot"):
        # CHOIX : un col en retrait et une échine sous le tailloir, dans
        # l'emprise du chapiteau déjà réservée près des baies.
        pose("col", largeur / 2 + 0.06, pied_chapiteau + 0.3, z1 - 0.62, saillie + 0.06)
        pose("echine", largeur / 2 + 0.22, z1 - 0.62, z1 - 0.34, saillie + 0.24)
        pose("chapiteau", largeur / 2 + 0.35, z1 - 0.34, z1, saillie + 0.4)
        return
    pose("chapiteau", largeur / 2 + 0.35, pied_chapiteau + 0.3, z1, saillie + 0.4)


# Ce qu'un pilastre laisse libre de part et d'autre de son chapiteau : sans lui, il se colle
# au chambranle d'une porte ou à l'angle d'un corps bâti.
DEGAGEMENT_PILASTRE = 1.0

def ordre_de_pilastres(nom, paroi, travee, hauteur, col, reserve=(), mat=None,
                       pas=10.0, largeur=2.5, saillie=0.9, bague=None):
    """Pilastres au pas le plus proche de `pas` sur `travee` = (u0, u1), les deux bouts
    compris, sauf ceux qui empiètent sur un intervalle de `reserve` — une porte avec son
    cadre, un corps bâti, ce qui se dresse contre le mur. `hauteur` = (z0, z1)."""
    demi = largeur / 2 + 0.35 + DEGAGEMENT_PILASTRE
    u0, u1 = travee[0] + largeur / 2, travee[1] - largeur / 2
    n = max(1, round((u1 - u0) / pas))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        if any(u + demi > r0 and u - demi < r1 for r0, r1 in reserve):
            continue
        pilastre(f"{nom}_{i:03d}", paroi, u, *hauteur, col, mat, largeur=largeur, saillie=saillie, bague=bague)


# Le pied d'une table de service, en (rayon, part de sa hauteur) : tore d'assise, panse, col, tailloir.
PIED_DE_TABLE = ((0.25, 0.0), (0.27, 0.025), (0.25, 0.05), (0.18, 0.075), (0.155, 0.12), (0.175, 0.20), (0.21, 0.30),
                 (0.215, 0.38), (0.19, 0.50), (0.14, 0.64), (0.115, 0.74), (0.115, 0.79), (0.16, 0.82), (0.17, 0.85),
                 (0.13, 0.88), (0.15, 0.93), (0.22, 0.975), (0.24, 1.0))
PLATEAU_DE_TABLE, CEINTURE_DE_TABLE, SOCLE_DE_TABLE = 0.16, 0.36, 0.10


def table_de_service(name, emprise, z0, h, col, mat):
    """Une table des cours, `emprise` (x0, x1, y0, y1) : plateau débordant, ceinture, deux pieds tournés sur leur socle. Forme : CHOIX.

    La ceinture descend sous la hauteur où la visite tire son rayon de garde : sans elle on passerait entre les pieds.
    """
    x0, x1, y0, y1 = emprise
    sous_plateau = z0 + h - PLATEAU_DE_TABLE
    box(f"{name}_plateau", x0, x1, y0, y1, sous_plateau, z0 + h, col, mat)
    box(f"{name}_ceinture", x0 + 0.07, x1 - 0.07, y0 + 0.07, y1 - 0.07, sous_plateau - CEINTURE_DE_TABLE, sous_plateau, col, mat)
    en_long = y1 - y0 >= x1 - x0
    centre, demi = ((x0 + x1) / 2, (y0 + y1) / 2), (max(x1 - x0, y1 - y0) / 2 - 0.45)
    hauteur = h - PLATEAU_DE_TABLE - CEINTURE_DE_TABLE - SOCLE_DE_TABLE
    for k, sens in enumerate((-1, 1)):
        px, py = (centre[0], centre[1] + sens * demi) if en_long else (centre[0] + sens * demi, centre[1])
        box(f"{name}_socle_{k}", px - 0.3, px + 0.3, py - 0.3, py + 0.3, z0, z0 + SOCLE_DE_TABLE, col, mat)
        piece_tournee(f"{name}_pied_{k}", px, py, z0 + SOCLE_DE_TABLE, [(r, t * hauteur) for r, t in PIED_DE_TABLE], col, mat, verts=24)
