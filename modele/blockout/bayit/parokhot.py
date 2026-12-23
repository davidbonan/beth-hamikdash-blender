import bpy

from ..primitives.parametres import AMA, MODELE, Z_BAT, m
from ..primitives.matieres import MAT_OR, MAT_PAROKHET
from ..primitives.volumes import ellipsoide, mesh_from_pydata
from .heikhal import ARON_Y_BAD, ARON_Z_BAD, TR0, TR1


# --- Les deux Parokhot (Yoma 5:1) : « הַחִיצוֹנָה הָיְתָה פְרוּפָה מִן הַדָּרוֹם, וְהַפְּנִימִית מִן הַצָּפוֹן ».
#     « אָרְכָּהּ אַרְבָּעִים אַמָּה וְרָחְבָּהּ עֶשְׂרִים אַמָּה », « עָבְיָהּ טֶפַח » (Shekalim 8:5).
PAROKHET_EP = 1 / 6            # טפח : l'épaisseur que la michna donne à l'étoffe
PERIFA_BLEND = MODELE / "perifa.blend"
BOSSE_RAYON = 1.1              # amot : CHOIX
BOSSE_FLECHE = 0.45            # amot : de quoi couvrir le bout du bad, qui passe le rideau d'un dixième d'ama


def perifa(nom):
    """La parokhet `nom`, coin replié compris, et son anneau, lus dans `perifa.blend`.

    C'est `beit_hamikdash_perifa.py` qui les simule en tissu, chacune avec le rideau voisin
    pour obstacle. Les maillages sont en mètres, dans le repère du coin : x depuis le mur,
    y vers l'est, z depuis le sol ; la couche UVMap est la nappe au repos.
    """
    with bpy.data.libraries.load(str(PERIFA_BLEND)) as (_, charge):
        charge.meshes = [f"Perifa_{nom}", f"Perifa_{nom}_keres"]
    return charge.meshes


def poser_la_simulation(name, modele, x_pli, cote, col, mat):
    """Le maillage simulé, posé à sa place : x du coin court vers le centre depuis le mur
    `cote` (+1 nord, -1 sud), y du coin vers l'est. Au sud, ce repère retourne l'espace et
    les faces se relisent à l'envers. Le motif se lit u vers le nord comme la visite le pose
    (matieres.js) : au nord, le mur du repli est en u = 1."""
    verts = [(x_pli + v.co.y / AMA, cote * (10 - v.co.x / AMA), Z_BAT + v.co.z / AMA)
             for v in modele.vertices]
    faces = [list(f.vertices) if cote > 0 else list(f.vertices)[::-1] for f in modele.polygons]
    uv = None
    if "UVMap" in modele.uv_layers:
        uv = [None] * len(modele.vertices)
        for boucle, donnee in zip(modele.loops, modele.uv_layers["UVMap"].data):
            u, v = donnee.uv
            uv[boucle.vertex_index] = (1 - u if cote > 0 else u, v)
    o = mesh_from_pydata(name, verts, faces, col, mat, uv=uv)
    o.data.shade_smooth()
    return o


def parokhet_perufa(name, nom_coin, x_ouest, cote):
    """Rideau de mur à mur dont le coin du côté `cote` est relevé par-dessus l'étoffe et
    tenu par un keres d'or : ce que le repli découvre est le passage.

    « פְּרוּפָה — רֹאשָׁהּ כְּפוּלָה לְצַד הַחִיצוֹן וְנֶאֱחֶזֶת בְּקֶרֶס שֶׁל זָהָב לִהְיוֹת פְּתוּחָה וְעוֹמֶדֶת »
    (Rashi Yoma 52b ; Bartenura 5:1). Le rideau a la largeur du Heikhal et se replie sur
    lui-même (Rashash, ibid.) ; Tosfot Yom Tov, qui le fait déborder le long du mur, est écarté.
    Tout le rideau est simulé, pendu à ses attaches.
    """
    etoffe, anneau = perifa(nom_coin)
    x_pli = x_ouest + PAROKHET_EP / 2
    rideau = poser_la_simulation(name, etoffe, x_pli, cote, "60_KodeshHakodashim", MAT_PAROKHET())
    poser_la_simulation(f"{name}_keres", anneau, x_pli, cote, "60_KodeshHakodashim", MAT_OR())
    bpy.data.meshes.remove(etoffe)
    bpy.data.meshes.remove(anneau)
    return rideau


def deplier_sur_le_rideau(o):
    """Une pièce d'étoffe hors simulation lit le motif là où elle est : u, v de la nappe au repos
    pris de sa position, (y + 10) / 20 vers le nord et (z - Z_BAT) / 40 vers le haut."""
    couche = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    co = [o.matrix_world @ v.co for v in o.data.vertices]
    couche.data.foreach_set("uv", [c for boucle in o.data.loops
                                   for c in ((co[boucle.vertex_index].y / AMA + 10) / 20, (co[boucle.vertex_index].z / AMA - Z_BAT) / 40)])


def bomber_vers_l_est(etoffe, centres):
    """Pousse l'étoffe, ses deux faces ensemble, autour de chaque (y, z) en amot. Le bombé
    s'annule au bord avec sa pente : il reste de la même étoffe, sans arête."""
    for v in etoffe.data.vertices:
        for y, z in centres:
            r2 = ((v.co.y - m(y)) ** 2 + (v.co.z - m(z)) ** 2) / m(BOSSE_RAYON) ** 2
            if r2 < 1:
                v.co.x += m(BOSSE_FLECHE) * (1 - r2) ** 3
    etoffe.data.update()


exterieure = parokhet_perufa("Parokhet_ext", "ext", TR0 - PAROKHET_EP, -1)
interieure = parokhet_perufa("Parokhet_int", "int", TR1, +1)
# Le motif est dans la matière (voir `parokhet`), et le même sur les deux faces. Un
# maassé 'hoshev en porte un AUTRE au revers — « מצד זה ארי ומצד זה נשר » (Rashi sur Yoma
# 72b) ; aucun plan ne cadre le revers, et il n'est pas tissé.
# Les badim de l'Arche pressent le rideau et se voient du Heikhal « כִּשְׁנֵי דַּדֵּי אִשָּׁה »
# (Yoma 54a ; Mena'hot 98b ; Melakhim I 8:8). Yoma 54a n'a qu'une parokhet ; avec deux, la
# barre emporte l'intérieure à travers l'ama de Traksin jusqu'à l'extérieure, qui bombe
# seule dans le Heikhal. Rien de ces volumes ne passe à l'ouest de la parokhet intérieure.
TENSION = 0.3                  # amot : le rayon de l'étoffe que la barre emporte, en travers et en hauteur
bomber_vers_l_est(exterieure, [(ARON_Y_BAD, ARON_Z_BAD), (-ARON_Y_BAD, ARON_Z_BAD)])


def face_dans_l_ama_de_traksin(etoffe, y, z, cote):
    """Le x (amot) de la face d'`etoffe` tournée vers l'ama de Traksin, au plus avancé sous la barre en (y, z) :
    `cote` +1 pour l'intérieure (sa face est), -1 pour l'extérieure (sa face ouest)."""
    sous = [v.co.x / AMA for v in etoffe.data.vertices
            if ((v.co.y / AMA - y) ** 2 + (v.co.z / AMA - z) ** 2) < TENSION ** 2]
    return max(sous) if cote > 0 else min(sous)


# La tension va de l'intérieure telle qu'elle pend à l'extérieure telle que la barre la bombe : sur l'ama de Traksin
# plate, elle entrait de deux centimètres dans l'intérieure, qui ballonne vers l'est.
for ns, y in (("N", ARON_Y_BAD), ("S", -ARON_Y_BAD)):
    x0 = face_dans_l_ama_de_traksin(interieure, y, ARON_Z_BAD, +1)
    x1 = face_dans_l_ama_de_traksin(exterieure, y, ARON_Z_BAD, -1)
    deplier_sur_le_rideau(ellipsoide(f"Parokhet_int_tension_{ns}", (x0 + x1) / 2, y, ARON_Z_BAD,
                                     ((x1 - x0) / 2, TENSION, TENSION), "60_KodeshHakodashim", MAT_PAROKHET()))
