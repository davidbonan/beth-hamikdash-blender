import math

from ..primitives.matieres import MAT_FER_LAME, MAT_MARBRE_HERODE
from ..primitives.ouvrages import MAAKE_EP, MAAKE_H, poseur, profil_courant
from ..primitives.parametres import Z_BAT
from ..primitives.volumes import mesh_from_pydata
from .facade import POURTOUR, SAILLIE_ASSISE, TEFAH, Z_TETE
from .heikhal import HX_E
from .oulam import BX_O, Z_FAITE, Z_TOIT

# ----------------------------------------------------------------------------
# 50 — LE SOMMET DU BÂTIMENT
#   Les טפחות : « האבנים שמניחין ראשי הקורות עליהם יוצאים חוץ לכותל כמדת טפח מבית ומחוץ » (Radak sur Melakhim I 7:9), « כמדת טפח או
#   יותר מעט… מבואר בבניינים היפים והשלמים » (Ralbag, ibid.). Une pierre sort sous chaque tête de poutre, à chaque plafond : celui de la
#   salle basse, à 46, et celui de l'étage, à 91 (Middot 4:6). Le nombre des ressauts, le galbe et le pas des corbeaux : CHOIX, « וּמְפָאֲרִין
#   אוֹתוֹ וּמְיַפִּין כְּפִי כֹּחָן » (Rambam Beit HaBe'hira 1:11). Le nu du mur garde ses 100 amot (Middot 4:6-7).
# ----------------------------------------------------------------------------
COL = "50_Heikhal"
NU_DE_LA_TETE = SAILLIE_ASSISE + TEFAH
CORNICHE = 1.4                              # la saillie de celles de l'enceinte : au-dessous, une moulure ne jette plus d'ombre
Z_ASTRAGALE, Z_CORBEAU, Z_LARMIER = Z_TETE + 1.6, Z_TETE + 2.0, Z_TETE + 3.55
PAS_DES_CORBEAUX, LARGEUR_D_UN_CORBEAU = 2.5, 1.0


def quart_de_rond(d0, z0, d1, z1, pans=5):
    """De (d0, z0) à (d1, z1), concave : la gorge qui passe du mur au débord."""
    return [(d0 + (d1 - d0) * (1 - math.cos(k * math.pi / 2 / pans)), z0 + (z1 - z0) * math.sin(k * math.pi / 2 / pans)) for k in range(pans + 1)]


def cotes_du_pourtour(trace):
    """Chaque côté : son départ, sa direction, son dehors, sa longueur."""
    for (xa, ya), (xb, yb) in zip(trace, trace[1:]):
        long = math.hypot(xb - xa, yb - ya)
        ux, uy = (xb - xa) / long, (yb - ya) / long
        yield (xa, ya), (ux, uy), (uy, -ux), long


def corbeau(nom, pied, sens, dehors, mat):
    """Une console galbée, `pied` au milieu de son dos contre le mur."""
    galbe = [(NU_DE_LA_TETE, Z_LARMIER), (NU_DE_LA_TETE, Z_CORBEAU), (NU_DE_LA_TETE + 0.16, Z_CORBEAU),
             *quart_de_rond(NU_DE_LA_TETE + 0.16, Z_CORBEAU + 0.1, CORNICHE - 0.35, Z_LARMIER - 0.45), (CORNICHE - 0.35, Z_LARMIER)]
    demi, n = LARGEUR_D_UN_CORBEAU / 2, len(galbe)
    verts = [(pied[0] + sens[0] * u + dehors[0] * d, pied[1] + sens[1] * u + dehors[1] * d, z) for u in (-demi, demi) for d, z in galbe]
    # Ni dos ni dessus : pris dans le mur et sous le larmier, ils prendraient leur part de la carte de lumière.
    flancs = [list(range(n)), list(reversed(range(n, 2 * n)))]
    tour = [[j, j + n, j + 1 + n, j + 1] for j in range(1, n - 1)]
    mesh_from_pydata(nom, verts, flancs + tour, COL, mat)["sans_biseau"] = True


def ranger(long, pas, marge):
    """Des axes à pas égal, au plus près de `pas`, le premier et le dernier à `marge` des angles."""
    n = max(round((long - 2 * marge) / pas), 1)
    return [marge + (long - 2 * marge) * k / n for k in range(n + 1)]


# --- La corniche : l'astragale, un corbeau par poutre, le larmier et sa doucine.
profil_courant("Tefahot_astragale", POURTOUR, [(NU_DE_LA_TETE, Z_ASTRAGALE), (NU_DE_LA_TETE + 0.14, Z_ASTRAGALE + 0.08), (NU_DE_LA_TETE + 0.18, Z_ASTRAGALE + 0.2),
                                               (NU_DE_LA_TETE + 0.14, Z_ASTRAGALE + 0.32), (NU_DE_LA_TETE, Z_ASTRAGALE + 0.4)], COL, MAT_MARBRE_HERODE())
for k, (depart, sens, dehors, long) in enumerate(cotes_du_pourtour(POURTOUR)):
    for j, u in enumerate(ranger(long, PAS_DES_CORBEAUX, NU_DE_LA_TETE + LARGEUR_D_UN_CORBEAU / 2 + 0.25)):
        corbeau(f"Tefahot_corbeau_{k}_{j:02d}", (depart[0] + sens[0] * u, depart[1] + sens[1] * u), sens, dehors, MAT_MARBRE_HERODE())
profil_courant("Tefahot_larmier", POURTOUR, [(NU_DE_LA_TETE, Z_LARMIER), (CORNICHE - 0.12, Z_LARMIER), (CORNICHE - 0.12, Z_LARMIER + 0.62), (CORNICHE - 0.04, Z_LARMIER + 0.70),
                                             *quart_de_rond(CORNICHE - 0.04, Z_LARMIER + 0.70, CORNICHE + 0.22, Z_TOIT - 0.14), (CORNICHE + 0.22, Z_TOIT), (0.0, Z_TOIT + 0.12)],
               COL, MAT_MARBRE_HERODE())

# --- Le même débord au plafond de la salle basse, 46 : au corps seul, l'Oulam n'a pas d'étage.
Z_SALLE = Z_BAT + 40
CORPS = [(HX_E, 35.0), (BX_O, 35.0), (BX_O, -35.0), (HX_E, -35.0)]
profil_courant("Tefahot_cordon", CORPS, [(SAILLIE_ASSISE, Z_SALLE - 0.5), (SAILLIE_ASSISE + TEFAH, Z_SALLE - 0.4), (SAILLIE_ASSISE + TEFAH, Z_SALLE),
                                         *quart_de_rond(SAILLIE_ASSISE + TEFAH, Z_SALLE, 0.8, Z_SALLE + 0.45), (0.8, Z_SALLE + 0.95), (0.0, Z_SALLE + 1.2)],
               COL, MAT_MARBRE_HERODE())

# --- מַעֲקֶה : trois amot (Middot 4:6), de 96 à 99, un seul mur autour du toit, qui décroche où l'Oulam déborde de 15 (Middot 4:7).
#     Son pied, ses piles et sa tablette : CHOIX.
Z_MAAKE, PAS_DES_PILES, LARGEUR_D_UNE_PILE = Z_TOIT + MAAKE_H, 8.4, 1.7
profil_courant("Maake_mur", POURTOUR, [(0.32, Z_TOIT), (0.32, Z_TOIT + 0.45), (0.20, Z_TOIT + 0.55), (0.0, Z_TOIT + 0.55), (0.0, Z_MAAKE - 0.55), (0.20, Z_MAAKE - 0.55),
                                       (0.38, Z_MAAKE - 0.40), (0.38, Z_MAAKE - 0.12), (0.30, Z_MAAKE), (-MAAKE_EP - 0.2, Z_MAAKE), (-MAAKE_EP - 0.2, Z_MAAKE - 0.4),
                                       (-MAAKE_EP, Z_MAAKE - 0.5), (-MAAKE_EP, Z_TOIT)], COL, MAT_MARBRE_HERODE())
for k, ((xa, ya), (ux, uy), (nx, ny), long) in enumerate(cotes_du_pourtour(POURTOUR)):
    paroi = ("y", xa, round(nx)) if abs(nx) > 0.5 else ("x", ya, round(ny))
    origine, sens = (ya, uy) if abs(nx) > 0.5 else (xa, ux)
    pile = poseur(f"Maake_pile_{k}", paroi, COL, MAT_MARBRE_HERODE())
    if long < LARGEUR_D_UNE_PILE * 2:
        continue
    for j, u in enumerate(ranger(long, PAS_DES_PILES, LARGEUR_D_UNE_PILE / 2 + 0.2)):
        pile(f"{j:02d}", *sorted((origine + sens * (u - LARGEUR_D_UNE_PILE / 2), origine + sens * (u + LARGEUR_D_UNE_PILE / 2))), Z_TOIT + 0.55, Z_MAAKE - 0.55, 0.0, 0.2)

# --- כָּלֵה עוֹרֵב : « שֶׁהָיָה מַקִּיף הַהֵיכָל לְמַעְלָה מִן הַמַּעֲקֶה מֵאַרְבַּע רוּחוֹתָיו בְּחֶשֶׁק שֶׁל בַּרְזֶל גֹּבַהּ אַמָּה חַד כְּמוֹ הַסַּיִף » (Rambam sur Middot 4:6) :
#     une lame de fer continue, large au pied, au fil en haut. R. Yehouda ne la compte pas et donne quatre amot au maake : écarté.
PIED_DE_LA_LAME = 0.17
_milieu = -MAAKE_EP / 2
profil_courant("Kaleh_orev_lame", POURTOUR, [(_milieu + PIED_DE_LA_LAME, Z_MAAKE), (_milieu + 0.06, Z_MAAKE + 0.55), (_milieu, Z_FAITE), (_milieu - 0.06, Z_MAAKE + 0.55),
                                             (_milieu - PIED_DE_LA_LAME, Z_MAAKE)], COL, MAT_FER_LAME())
