"""Exporte la scène sauvegardée vers la visite interactive du dossier `visite/`.

    /Applications/Blender.app/Contents/MacOS/Blender -b modele/beit_hamikdash.blend \
        -P modele/beit_hamikdash_visite.py

Comme `beit_hamikdash_inspect.py`, ce script **lit** le .blend et ne le réécrit
jamais : il détruit sa copie en mémoire (fusion des volumes, aplatissement des
matières) puis quitte. Ne jamais y appeler `wm.save_mainfile`.

Il produit deux fichiers :
    visite/temple.glb    la géométrie, un maillage par concept
    visite/reperes.json  l'emprise de chaque concept, les points d'entrée, les vis de degrés et les cartes d'occlusion
    visite/occlusion/    l'occlusion du ciel cuite par Cycles (`beit_hamikdash_occlusion.py`)
    visite/lumiere/      la lumière indirecte cuite par Cycles, pour les concepts de `--lumiere`

`-- --sans-occlusion` saute la cuisson (quelques minutes) : le .glb sort alors sans couche
d'occlusion, et reperes.json sans cartes, ce qui reste cohérent.
`-- --lumiere azara,oulam` cuit ces concepts en lumière indirecte plutôt qu'en occlusion, `-- --lumiere tout` tous.
`-- --pays` n'écrit que `visite/ville.bin` : le relevé de la ville et du relief que le blockout garde sur `01_Pays`,
que la visite charge après le Temple.
`-- --recuire [azara,oulam]` ne recuit en lumière que ces concepts, ceux dont la carte ne correspond
plus à la scène, et leurs voisins (`beit_hamikdash_recuisson.py`) ; les autres cartes restent.
`-- --simuler`, avec `--recuire`, dit ce qui serait recuit et combien de temps, sans rien cuire.
`-- --sans-recuire` ne cuit rien non plus, mais garde la carte de chaque concept que la scène n'a pas changé ;
les autres sortent sans carte, et le prochain `--recuire` les refera.
Une seule cuisson à la fois sur la machine, worktrees compris.

Le lien géométrie ↔ encyclopédie passe par `visite/concepts.json` : chaque concept y
déclare les préfixes de noms d'objets qui lui appartiennent, le préfixe le plus long
gagnant. Les volumes d'un même concept sont fusionnés en un seul maillage — 7 000
objets deviennent une soixantaine —, ce qui donne au navigateur autant de dessins
qu'il y a de choses à nommer, et fait du clic un concept plutôt qu'une des cinq
boîtes d'un mur percé.
"""
import contextlib
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

MODELE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(MODELE))
from beit_hamikdash_collees import separer_collees  # noqa: E402
from beit_hamikdash_partage import ecrire_le_partage  # noqa: E402
from beit_hamikdash_occlusion import (LAMPES_DE_SALLE, cuire_occlusion, reglages_de_la_lumiere, reglages_du_concept,  # noqa: E402
                                      retenus)
from beit_hamikdash_recuisson import Recuisson, empreinte, verrou  # noqa: E402
from blockout.pays.releve_de_la_ville import RELEVE  # noqa: E402
from unites import AMA  # noqa: E402

DOSSIER = MODELE.parent / "visite"

# Le peuple, la fumée et les accessoires de plan sont une mise en scène, pas le
# bâtiment ; le pays et les caméras ne se visitent pas.
COLLECTIONS = ("00_HarHabayit", "10_EzratNashim", "20_Azara", "30_Mizbeach", "40_Ulam",
               "50_Heikhal", "60_KodeshHakodashim", "65_Aron", "70_Kelim", "80_Lishkot")

# En mètres. Le blockout chanfreine à 0.06 ama pour le film ; à hauteur d'homme, ce liseré-là se lit en congé.
LARGEUR_CHANFREIN = 0.03 * AMA
# Cosinus : une face tournée vers le bas à moins de 25° repose sur ce qui la porte, ou ne se voit que d'en dessous.
DESSOUS = 0.9

# En amot. `cadre` : concepts à montrer entiers ; sans `position`, le navigateur recule le long du `cap` (0 = est, 90 = nord).
Z_HAR, Z_EZN, Z_EZI, Z_AZ, Z_BAT = -16.0, -10.0, -2.5, 0.0, 6.0
Z_PLACE_KOTEL = -51.58
Z_SEREIFA = 139.5

REPERES = [
    dict(id="har_habayit", nom="Har HaBayit, sur l'axe est",
         position=(185.0, 0.0, Z_HAR), cadre=["oulam"]),
    dict(id="face_porte_est", nom="Face à la porte orientale",
         position=(176.0, 0.0, Z_HAR), cap=180, tangage=16),
    dict(id="ezrat_nashim", nom="Ezrat Nashim",
         position=(137.0, 0.0, Z_EZN), cadre=["oulam"]),
    dict(id="quinze_marches", nom="Pied des quinze marches",
         cadre=["quinze_marches", "shaar_nikanor"], cap=180, sol=Z_EZN, recul_max=40.0),
    # Sur l'axe, le Mizbea'h cache l'Oulam : un pas au nord de Nikanor, le long des Léviim.
    dict(id="azara", nom="Ezrat Israël",
         position=(-11.5, 31.25, Z_AZ), cap=190, tangage=12),
    # Seul, l'autel se lit comme un mur : avec son kevesh, depuis le sud-est, sans reculer jusqu'aux marches de l'Ezrat Israël.
    dict(id="mizbeach", nom="Devant le Mizbea'h",
         position=(-16.0, -35.4, Z_AZ), cap=130, tangage=3),
    dict(id="kiyor", nom="Au Kiyor",
         cadre=["kiyor"], cap=135, sol=Z_AZ, recul_max=8.0),
    dict(id="oulam", nom="Sous l'Oulam",
         cadre=["portes_heikhal"], cap=180, sol=Z_BAT, recul_max=17.0),
    dict(id="heikhal", nom="Dans le Heikhal",
         cadre=["menora", "shulchan", "mizbeach_hazahav"], cap=180, sol=Z_BAT, recul_max=24.0),
    # Les badim touchent la parokhet (Yoma 54a) : l'Aron ne se voit entier que de flanc, depuis le mur sud.
    dict(id="kodesh_hakodashim", nom="Kodesh HaKodashim",
         cadre=["aron", "kaporet", "even_hashetiya"], cap=90, sol=Z_BAT, recul_max=9.0),
    # Au sud-ouest de la place : ailleurs, le Kotel et le nord cachent le Heikhal. La place est à
    # Z_PLACE_KOTEL du blockout : le dallage d'Hérode moins les dix-neuf mètres du mur.
    dict(id="place_kotel", nom="Place du Kotel",
         position=(-522.1, -362.9, Z_PLACE_KOTEL), cap=41, tangage=10),
    # La place du cohen qui brûle la para, au bord est de la fosse : le regard file vers l'ouverture du Heikhal.
    dict(id="har_hamishcha", nom="Mont des Oliviers, face à la porte orientale",
         position=(1661.0, 0.0, Z_SEREIFA), cap=180, tangage=-3),
]

# Ce que « Un élément… » et le plan montrent de `<id>` quand le recul automatique n'y suffit pas ; une cour ne tient entière qu'en vol.
# Tout lieu du plan en a une : reculé depuis l'est, l'œil finissait dans un mur ou devant une façade aveugle.
VUES = [
    dict(id="vue_azara", cadre=["azara"], cap=180, sol=90.0, recul_max=300.0, vol=True),
    dict(id="vue_ezrat_nashim",
         cadre=["porte_est_ezrat_nashim", "lishkat_haetzim", "lishkat_hanezirim",
                "lishkat_hametzoraim", "lishkat_beit_shemanya", "quinze_marches"],
         cap=180, sol=60.0, recul_max=300.0, vol=True),
    dict(id="vue_sol_har_habayit", position=(187.5, -291.7, 163.4), cap=131, tangage=-23.5, vol=True),
    dict(id="vue_place_kotel", position=(-522.1, -362.9, Z_PLACE_KOTEL), cap=41, tangage=10),
    dict(id="vue_arche_wilson", position=(-410.2, -255.3, Z_PLACE_KOTEL), cap=77, tangage=8),
    dict(id="vue_heikhal", cadre=["menora", "shulchan", "mizbeach_hazahav"], cap=180, sol=Z_BAT,
         recul_max=24.0),
    dict(id="vue_tavla_hasota", position=(-105.0, 3.0, Z_BAT), cap=42, tangage=-24),
    dict(id="vue_kiyor", cadre=["kiyor"], cap=135, sol=Z_AZ, recul_max=8.0),
    dict(id="vue_kodesh_hakodashim", cadre=["aron", "kaporet", "even_hashetiya"], cap=90, sol=Z_BAT,
         recul_max=9.0),
    dict(id="vue_mizbeach", position=(-16.0, -35.4, Z_AZ), cap=130, tangage=3),
    dict(id="vue_oulam", position=(-45.8, 25.0, Z_AZ), cap=205, tangage=20),
    dict(id="vue_douze_marches_oulam", position=(-45.8, 18.75, Z_AZ), cap=219, tangage=2),
    dict(id="vue_beit_hahalifot", position=(-84.0, 37.0, Z_BAT), cap=90, tangage=12),
    dict(id="vue_niche_bilga", position=(-84.0, -37.0, Z_BAT), cap=270, tangage=4),
    dict(id="vue_quinze_marches", cadre=["quinze_marches", "shaar_nikanor"], cap=180,
         sol=Z_EZN, recul_max=40.0),
    # Les lishkot de l'Ezrat Nashim sont à ciel ouvert : depuis leur seuil, on voit ce qu'elles gardent.
    dict(id="vue_lishkat_haetzim", position=(120.0, 31.8, Z_EZN), cap=90, tangage=-6),
    dict(id="vue_ritzpa_meshuna", position=(121.0, 34.0, Z_EZN), cap=85, tangage=-16),
    dict(id="vue_lishkat_hanezirim", position=(120.0, -31.8, Z_EZN), cap=270, tangage=-6),
    dict(id="vue_lishkat_hametzoraim", position=(25.0, 31.8, Z_EZN), cap=90, tangage=-6),
    dict(id="vue_lishkat_beit_shemanya", position=(25.0, -31.8, Z_EZN), cap=270, tangage=-6),
    # Celles de sous l'Ezrat Israël sont couvertes : on les regarde depuis leur seuil, vers le fond.
    dict(id="vue_lishkot_haleviim", position=(-0.5, 16.5, Z_EZN), cap=180, tangage=-4),
    dict(id="vue_lishkat_chashaim", position=(-0.5, -23.0, Z_EZN), cap=215, tangage=-8),
    dict(id="vue_taim", position=(-116.0, 19.0, Z_BAT), cap=180),
    dict(id="vue_mesiba", position=(-101.0, 28.5, Z_BAT), cap=180, tangage=5),
    dict(id="vue_aliyah", position=(-162.5, 0.0, 51.0), cap=0),
    dict(id="vue_lishkat_hagazit", position=(-147.9, 59.0, Z_AZ), cap=90),
    dict(id="vue_lishkat_hagola", position=(-172.0, 55.0, Z_AZ), cap=90, tangage=-5),
    dict(id="vue_lishkat_haetz", position=(-178.3, 78.5, Z_EZN), cap=0, tangage=3),
    dict(id="vue_lishkat_hamelach", position=(-42.7, -63.3, Z_AZ), cap=0),
    dict(id="vue_lishkat_haparva", position=(-83.1, -57.5, Z_AZ), cap=270, tangage=-10),
    dict(id="vue_lishkat_hamedichin", position=(-104.4, -57.5, Z_AZ), cap=270, tangage=-10),
    dict(id="vue_lishkat_parhedrin", position=(-33.5, -75.0, Z_EZN), cap=270),
    dict(id="vue_lishkat_osei_chavitin", position=(-20.8, -12.5, Z_AZ), cap=0, tangage=12),
    dict(id="vue_beit_hamoked", position=(-17.1, 60.0, Z_AZ), cap=90),
    # Ses éléments se regardent depuis la nef : une chambre par sa porte, la limite par le passage entre deux chambres.
    dict(id="vue_kippa_beit_hamoked", position=(-22.5, 70.75, Z_AZ), cap=0, tangage=60),
    dict(id="vue_shaarei_beit_hamoked", position=(-17.0, 68.0, Z_AZ), cap=270, tangage=5),
    dict(id="vue_medurat_beit_hamoked", position=(-17.0, 70.5, Z_AZ), cap=90, tangage=-12),
    dict(id="vue_lishkat_hatlaim", position=(-20.0, 64.5, Z_AZ), cap=180, tangage=-8),
    dict(id="vue_lishkat_lechem_hapanim", position=(-14.0, 64.0, Z_AZ), cap=0, tangage=-8),
    dict(id="vue_lishkat_hachotamot", position=(-14.0, 77.25, Z_AZ), cap=0, tangage=-8),
    dict(id="vue_lishkat_beit_hamoked", position=(-20.0, 77.75, Z_AZ), cap=180, tangage=-10),
    dict(id="vue_rovadim_beit_hamoked", position=(-14.0, 68.0, Z_AZ), cap=150, tangage=-5),
    dict(id="vue_rashei_pispasin", position=(-22.5, 70.9, Z_AZ), cap=180, tangage=12),
    dict(id="vue_tavla_hamaftechot", position=(-17.0, 71.5, Z_AZ), cap=90, tangage=-20),
    dict(id="vue_kesatot_beit_hamoked", position=(-13.0, 71.0, Z_AZ), cap=120, tangage=-10),
    dict(id="vue_shaar_hamayim", position=(-12.1, -61.5, Z_AZ), cap=270, tangage=-8),
    dict(id="vue_shaar_hanitzotz", position=(-121.5, 65.6, Z_AZ), cap=90, tangage=-8),
    # Le Beit Avtinas et le Beit HaNitzotz sont à l'étage de leur porte : ils se montrent depuis la cour.
    dict(id="vue_beit_avtinas", position=(-12.1, -33.3, Z_AZ), cap=270, tangage=20),
    dict(id="vue_beit_hanitzotz", position=(-114.6, 41.7, Z_AZ), cap=97, tangage=20),
    dict(id="vue_shaar_tadi", position=(-100.0, 158.3, Z_HAR), cap=90, tangage=8),
    dict(id="vue_mesiba_bira", position=(-18.25, 70.0, -15.5), cap=270),
    dict(id="vue_beit_hatevila", position=(-162.0, 38.0, -12.0), cap=146),
    dict(id="vue_shit", position=(-48.0, -19.0, -9.0), cap=225, tangage=10),
    # Dans la galerie, vers le puits qui monte à la brèche.
    dict(id="vue_mehilat_parva", position=(-77.6, -95.0, Z_HAR - 6), cap=90),
    # Les fiches sans géométrie se lisent depuis ce dont elles parlent.
    dict(id="vue_course_kevesh", position=(-58.0, -50.0, Z_AZ), cap=40, tangage=8),
    dict(id="vue_shimon_hatsadik", cadre=["menora", "shulchan"], cap=180, sol=Z_BAT, recul_max=24.0),
    # Le jambage nord de l'Oulam, où le parcours de Yom Kippour noue la langue.
    dict(id="vue_lashon_zehorit", position=(-74.0, -3.0, Z_BAT), cap=96, tangage=6),
    # Le chemin de la para, de la chambre du cohen au sommet du mont des Oliviers.
    dict(id="vue_beit_even", position=(176.0, 100.0, Z_HAR), cap=90, tangage=-6),
    dict(id="vue_kelalim", position=(155.0, 12.0, Z_HAR), cap=180, tangage=-30),
    dict(id="vue_chalal", position=(216.0, 0.0, Z_HAR - 12), cap=180, tangage=4),
    # D'en face, le kevesh est un trait sur la pente : il se lit au-dessus du Kidron, ses étages décalés montant au sommet.
    dict(id="vue_kevesh_hapara", position=(480.0, -190.0, 0.0), cap=41, tangage=-8, vol=True),
    dict(id="vue_makom_hasereifa", position=(1678.0, 0.0, Z_SEREIFA), cap=180, tangage=-6),
    dict(id="vue_maarakhat_hapara", position=(1661.0, 0.0, Z_SEREIFA), cap=180, tangage=-30),
    dict(id="vue_beit_tevila_har_hamishcha", position=(1668.0, 19.0, Z_SEREIFA), cap=270, tangage=-35),
    dict(id="vue_para_adouma", position=(1661.0, 0.0, Z_SEREIFA), cap=180, tangage=-3),
    # Le départ de la visite : sous la porte orientale de l'Ezrat Nashim, entre les candélabres, face au Nikanor et à l'Oulam.
    dict(id="depart", position=(131.0, 0.0, Z_EZN), cap=180, tangage=16),
    dict(id="vue_mur_herode", position=(447.9, -718.8, 25.6), cap=137, tangage=-8, vol=True),
    dict(id="vue_esplanade_herode", position=(156.2, -666.7, 79.8), cap=124, tangage=-14, vol=True),
    dict(id="vue_mur_har_habayit", position=(125.0, -447.9, Z_HAR), cap=129, tangage=3),
    dict(id="vue_soreg", position=(70.8, -116.7, Z_HAR), cap=158, tangage=-3),
    dict(id="vue_hout_hasikra", position=(-10.4, -35.4, Z_AZ), cap=135, tangage=3),
    dict(id="vue_portes_houlda", position=(20.8, -395.8, Z_HAR), cap=103, tangage=7),
    # Le sommet du Heikhal se voit d'en l'air ; du sol, l'autel le cache.
    dict(id="vue_tefahot", position=(-40.0, -72.0, 84.0), cap=131, tangage=8, vol=True),
    dict(id="vue_maake", position=(-52.0, -20.0, 103.0), cap=128, tangage=-9, vol=True),
    dict(id="vue_kaleh_orev", position=(-60.0, -66.0, 106.0), cap=138, tangage=-11, vol=True),
    dict(id="vue_batiment", position=(28.0, -95.0, 62.0), cap=143, tangage=-7, vol=True),
    # D'un recul calculé, l'œil finissait dans le kevesh, dans l'autel ou derrière une colonne.
    dict(id="vue_keranot", position=(-15.0, -34.0, 5.0), cap=128, tangage=2, vol=True),
    dict(id="vue_yessod", position=(-15.0, 13.0, 0.0), cap=220, tangage=-6),
    dict(id="vue_sharsherot_oulam", position=(-66.0, 0.0, 3.0), cap=143, tangage=53),
    dict(id="vue_mukhni", position=(-57.0, -26.0, 0.0), cap=104, tangage=-3),
    dict(id="vue_machta_kessef", position=(-49.5, -27.5, 1.0), cap=40, tangage=-47, vol=True),
    dict(id="vue_chaines_devir", position=(-121.0, 0.0, 30.0), cap=180, tangage=19, vol=True),
    dict(id="vue_beit_din_har_habayit", position=(214.0, -2.0, -16.0), cap=285, tangage=-8),
    dict(id="vue_beit_din_haazara", position=(114.0, -9.0, -10.0), cap=330, tangage=-6),
    dict(id="vue_kotel", position=(-480.0, -330.0, -44.0), cap=37, tangage=3, vol=True),
    dict(id="vue_lishkat_hakelim", position=(-9.0, 24.0, -10.0), cap=16, tangage=-5),
]


def comprimer(glb, options=()):
    """Recompresse le .glb en place avec meshopt.

    C'est la seule optimisation qui compte sur un téléphone en 4G, et l'export glTF de
    Blender ne sait pas la faire. `-kn` garde les noms de nœuds, qui sont le lien
    géométrie ↔ encyclopédie.

    `-vpf` : les positions en flottants, pas en entiers. En entiers, gltfpack pose UNE
    grille pour tout le fichier, celle de l'étendue de la scène — 604 m depuis que la
    vieille ville y entre, soit 9,2 mm même à 16 bits. Les keruvim de la kaporet, hauts
    d'1,2 m et emplumés de pennes de 2,5 mm d'épaisseur, en ressortaient taillés en
    cubes. En flottants, la précision se rapporte aux coordonnées de chaque maillage et
    non à l'étendue du pays : recentrés par `recentrer`, ils gardent 6 µm.

    `-cc` plutôt que `-c` : l'hébergeur sert le .glb sans compression de transport —
    `curl -I https://bethhamikdach.com/visite/temple.glb` ne renvoie aucun `content-encoding`
    —, donc ce sont les octets du fichier qui voyagent, et un cinquième de moins vaut
    l'encodage plus lent. Le décodeur, lui, est le même.
    """
    sortie = glb.with_suffix(".pack.glb")
    # `-kv` : les UV des plaques gravées ne servent à aucune texture glTF — c'est
    # matieres.js qui les lit — et gltfpack les jetait comme inutilisées. `-vtf` : quantifiées,
    # il les recadre sur leur boîte englobante et compense par une KHR_texture_transform
    # sur la texture de la matière, qu'aucune matière n'a ici — à 16 bits l'écart
    # restait, un dixième de figure en haut de l'atlas, et le modelé glissait sous sa
    # plaque. En flottants, il les laisse telles quelles.
    # `-vc 16` : la couleur porte un numéro de pièce, exact sur 16 bits.
    commande = ["npx", "-y", "gltfpack", "-i", str(glb), "-o", str(sortie),
                "-cc", "-kn", "-km", "-ke", "-kv", "-vp", "16", "-vpf", "-vn", "12", "-vtf", "-vc", "16", *options]
    try:
        subprocess.run(commande, check=True, capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as erreur:
        sortie.unlink(missing_ok=True)
        print(f"\n  gltfpack indisponible, .glb laissé non compressé : {erreur}")
        return
    sortie.replace(glb)


# Chanfreinée, l'arête d'un mur posé sur le dallage ouvrait à son pied une rainure d'un centimètre que l'écran crénelait en pointillé noir.
def epargner_le_dessous(objet, biseau):
    """Passe `biseau` aux poids d'arête : chanfreinées comme sous sa limite d'angle, sauf celles qui bordent une face tournée vers le bas."""
    if objet.data.users > 1:
        objet.data = objet.data.copy()
    vers_le_monde = objet.matrix_world.to_3x3().inverted_safe().transposed()
    bm = bmesh.new()
    bm.from_mesh(objet.data)
    poids = bm.edges.layers.float.get(biseau.edge_weight) or bm.edges.layers.float.new(biseau.edge_weight)
    for arete in bm.edges:
        faces = arete.link_faces
        vive = len(faces) == 2 and arete.calc_face_angle() > biseau.angle_limit
        dessous = any((vers_le_monde @ face.normal).normalized().z < -DESSOUS for face in faces)
        arete[poids] = 1.0 if vive and not dessous else 0.0
    bm.to_mesh(objet.data)
    bm.free()
    biseau.limit_method = "WEIGHT"


def chanfreiner(gardes):
    """Cuit les chanfreins. À faire AVANT la fusion.

    Une arête vive n'accroche aucune lumière, et c'est ce qui trahit le plus sûrement une
    maquette : à hauteur d'homme, le long des murs des cours comme au pied du Mizbea'h.

    `object.join` ne garde que les modificateurs de l'objet actif : un chanfrein encore
    en attente au moment de la fusion est perdu sans bruit. Et l'export ne peut pas s'en
    charger non plus, puisqu'il vient après. Le maillage est donc remplacé ici par son
    évaluation — ce que fait `modifier_apply`, sans son contexte ni sa lenteur.

    Un seul segment : une pierre de taille a un ARÊTIER, pas un congé. Le blockout en
    pose deux pour les passes Normal de l'i2i, ce qui arrondit — et double la facture.
    """
    for objet in gardes:
        objet["faces_sans_chanfrein"] = len(objet.data.polygons)
    biseautes = [o for o in gardes if o.modifiers]
    for objet in biseautes:
        for modificateur in objet.modifiers:
            if modificateur.type == "BEVEL":
                modificateur.segments = 1
                modificateur.width = min(modificateur.width, LARGEUR_CHANFREIN)
                epargner_le_dessous(objet, modificateur)
    # Lu après le passage à un segment : pris avant, il rendait encore les deux du blockout.
    deps = bpy.context.evaluated_depsgraph_get()
    for objet in biseautes:
        objet.data = bpy.data.meshes.new_from_object(objet.evaluated_get(deps))
        objet.modifiers.clear()
    print(f"  {len(biseautes)} volumes chanfreinés, {len(gardes) - len(biseautes)} sans chanfrein")


def en_repere_gltf(v):
    return np.array([v[0], v[2], -v[1]], dtype=np.float32)


def axe_de_revolution(objet, rotation):
    """L'axe d'une pièce tournée : la direction de normale que ses faces ne partagent pas avec les deux autres."""
    maillage = objet.data
    normales = np.empty(len(maillage.polygons) * 3)
    aires = np.empty(len(maillage.polygons))
    maillage.polygons.foreach_get("normal", normales)
    maillage.polygons.foreach_get("area", aires)
    normales = normales.reshape(-1, 3) @ np.linalg.inv(rotation)
    tenseur = (normales * aires[:, None]).T @ normales
    valeurs, vecteurs = np.linalg.eigh(tenseur)
    return vecteurs[:, 0] if valeurs[1] - valeurs[0] > valeurs[2] - valeurs[1] else vecteurs[:, 2]


# Le sens des fibres n'a pas de signe : en repère glTF, il pointe du côté de ce témoin pour une pièce sciée, à l'opposé pour une pièce ronde, dont la moelle est au cœur (`TEMOIN_DES_FIBRES` de matieres.js).
TEMOIN_DES_FIBRES = np.array([0.23, 0.90, -0.37])


def fibres_de(objet):
    """(sens des fibres × demi-travers, cœur) d'une pièce de bois, en mètres et en repère de monde Blender."""
    monde = np.array(objet.matrix_world)
    rotation = monde[:3, :3]
    sommets = np.empty(len(objet.data.vertices) * 3)
    objet.data.vertices.foreach_get("co", sommets)
    sommets = sommets.reshape(-1, 3) @ rotation.T + monde[:3, 3]
    centre = sommets.mean(axis=0)
    ronde = "pli_vif" in objet or "moelle" in objet
    if "moelle" in objet:
        bouts = np.array(objet["moelle"]).reshape(2, 3) @ rotation.T + monde[:3, 3]
        axe = (bouts[1] - bouts[0]) / np.linalg.norm(bouts[1] - bouts[0])
        centre = bouts.mean(axis=0)
    elif ronde:
        axe = axe_de_revolution(objet, rotation)
    else:
        axe = np.linalg.eigh(np.cov((sommets - centre).T))[1][:, 2]
    le_long = (sommets - centre) @ axe
    coeur = centre + axe * (le_long.min() + le_long.max()) / 2
    travers = np.linalg.norm((sommets - coeur) - np.outer((sommets - coeur) @ axe, axe), axis=1).max()
    # Une rondelle (plateau rond, billot plus large que haut) a son fil en travers, pas le long de son axe ; une moelle déclarée fait foi.
    if le_long.max() - le_long.min() < travers and "moelle" not in objet:
        horizontal = np.array([1.0, 0.0, 0.0]) if abs(axe[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
        axe = horizontal - axe * (horizontal @ axe)
        axe /= np.linalg.norm(axe)
        travers = np.linalg.norm((sommets - coeur) - np.outer((sommets - coeur) @ axe, axe), axis=1).max()
        ronde = False
    if (en_repere_gltf(axe) @ TEMOIN_DES_FIBRES > 0) == ronde:
        axe = -axe
    return axe * travers, coeur


# gltfpack jette tout attribut hors du glTF standard : la couleur porte les numéros, les extras du nœud la table des fibres.
PIECES = "Pieces"


def peindre_le_numero(objet, canal, numero):
    """Écrit `numero` dans le `canal` (0 rouge, 1 vert) de COLOR_0 sur tous les sommets d'`objet`."""
    if objet.data.users > 1:
        objet.data = objet.data.copy()
    couleur = objet.data.color_attributes.get(PIECES) or objet.data.color_attributes.new(PIECES, "FLOAT_COLOR", "POINT")
    valeurs = np.empty(len(objet.data.vertices) * 4, dtype=np.float32)
    couleur.data.foreach_get("color", valeurs)
    valeurs[canal::4] = numero / 65535
    couleur.data.foreach_set("color", valeurs)


def numeroter_les_pieces(objets):
    """Numérote chaque pièce de bois dans le rouge de COLOR_0 et rend la table (sens des fibres, cœur) de ces numéros, en repère glTF."""
    pieces = [o for o in objets if any(f.material and f.material.get("bois") for f in o.material_slots)]
    table = []
    for numero, objet in enumerate(pieces, start=1):
        fibre, coeur = fibres_de(objet)
        table += [*map(float, en_repere_gltf(fibre)), *map(float, en_repere_gltf(coeur))]
        peindre_le_numero(objet, 0, numero)
    return table


def numeroter_les_parements(objets):
    """Numérote dans le vert de COLOR_0 les morceaux de chaque mur (`morceau_de_mur`) : la visite cale leurs assises sur le mur entier."""
    murs = sorted({o["parement"] for o in objets if "parement" in o})
    for objet in objets:
        if "parement" in objet:
            peindre_le_numero(objet, 1, murs.index(objet["parement"]) + 1)


def concepts():
    """(préfixe, id) du plus long au plus court : le préfixe le plus précis gagne."""
    fiche = json.loads((DOSSIER / "concepts.json").read_text(encoding="utf-8"))
    regles = [(p, c["id"]) for c in fiche["concepts"] for p in c["prefixes"]]
    return sorted(regles, key=lambda r: -len(r[0]))


# Un concept qui n'est là qu'un jour (`fete`) : la cuisson ne le voit pas, sans quoi son ombre resterait tous les autres jours.
def concepts_d_un_jour():
    fiche = json.loads((DOSSIER / "concepts.json").read_text(encoding="utf-8"))
    return {c["id"] for c in fiche["concepts"] if c.get("fete")}


def concept_de(nom, regles):
    for prefixe, ident in regles:
        if nom.startswith(prefixe):
            return ident
    return None


def aplatir(mat):
    """Remplace l'arbre procédural par la seule couleur qu'il tire du Principled.

    Les matières du blockout sont lues en coordonnées de monde et se recalculent à
    chaque point ; glTF n'a pas de nœuds. La couleur de base, le métal et la rugosité
    restent lisibles dans les valeurs par défaut des entrées, même quand un lien les
    recouvre — c'est ce qui reste ici, et c'est exactement le gris de blockout.
    """
    if not mat or not mat.use_nodes:
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf is None:
        return
    valeurs = {clef: tuple(bsdf.inputs[clef].default_value) if clef == "Base Color"
               else bsdf.inputs[clef].default_value
               for clef in ("Base Color", "Metallic", "Roughness")}
    arbre = mat.node_tree
    arbre.nodes.clear()
    sortie = arbre.nodes.new("ShaderNodeOutputMaterial")
    neuf = arbre.nodes.new("ShaderNodeBsdfPrincipled")
    arbre.links.new(neuf.outputs["BSDF"], sortie.inputs["Surface"])
    for clef, valeur in valeurs.items():
        neuf.inputs[clef].default_value = valeur
    mat.diffuse_color = valeurs["Base Color"]


def fusionner(nom, objets):
    """Un seul maillage pour tout un concept, portant son identifiant en propriété."""
    tete = objets[0]
    # `object.join` ne garde que les propriétés de l'objet actif.
    faces_sans_chanfrein = sum(o["faces_sans_chanfrein"] for o in objets)
    if len(objets) > 1:
        with bpy.context.temp_override(active_object=tete, selected_editable_objects=objets):
            bpy.ops.object.join()
    tete.name = nom
    tete.data.name = nom
    tete["concept"] = nom
    tete["faces_sans_chanfrein"] = faces_sans_chanfrein
    return tete


def recentrer(obj):
    """Origine au centre de l'emprise : le maillage sort en coordonnées locales, et le
    nœud glTF porte le reste. Sans ça, un concept est écrit dans les coordonnées du Har
    HaBayit — la kaporet vers x = −72 m — et la quantification des positions s'y
    rapporte, même en flottants, au lieu de se rapporter à sa propre taille."""
    # `bound_box` traîne l'état d'avant la fusion et la séparation des faces collées ;
    # les sommets, eux, sont à jour.
    coins = [[fonction(v.co[k] for v in obj.data.vertices) for k in range(3)] for fonction in (min, max)]
    centre = (Vector(coins[0]) + Vector(coins[1])) / 2
    obj.data.transform(Matrix.Translation(-centre))
    obj.matrix_world = obj.matrix_world @ Matrix.Translation(centre)


def bornes(obj):
    """Emprise du maillage en repère glTF (Y vers le haut), en mètres."""
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    if not points:
        return None
    bas = [min(p[k] for p in points) for k in range(3)]
    haut = [max(p[k] for p in points) for k in range(3)]
    return {"min": [bas[0], bas[2], -haut[1]], "max": [haut[0], haut[2], -bas[1]]}


def en_metres(vue, emprises):
    inconnus = [c for c in vue.get("cadre", []) if c not in emprises]
    if inconnus:
        raise ValueError(f"{vue['id']} : cadre sans géométrie {inconnus}")
    sortie = {clef: valeur for clef, valeur in vue.items()
              if clef in ("id", "nom", "cadre", "cap", "tangage", "vol")}
    if "position" in vue:
        x, y, z = vue["position"]
        sortie["position"] = [x * AMA, z * AMA, -y * AMA]
    if "sol" in vue:
        sortie["sol"] = vue["sol"] * AMA
    if "recul_max" in vue:
        sortie["recul_max"] = vue["recul_max"] * AMA
    return sortie


# Le concept d'une salle à lueurs → le préfixe de ses lampes (`_lueur`) et de son vide CUBE (`_salle`) dans le blockout.
SALLES_A_LUEURS = {"lishkat_hagazit": "Lishkat_HaGazit", "arche_wilson": "Wilson", "beit_hamoked": "Beit_HaMoked"}


# À lire avant le tri des objets : ce sont des lampes, pas des maillages.
def lampes(prefixe):
    return [[o.matrix_world.translation.x, o.matrix_world.translation.z, -o.matrix_world.translation.y]
            for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith(prefixe)]


def foyers(regles):
    """Le lit de braises de chaque ma'arakha, en mètres de la visite, le plus étendu d'abord, et son concept : la visite n'allume celui d'une fête que ce jour-là."""
    lits = [{**bornes(o), "concept": concept_de(o.name, regles)}
            for o in bpy.data.objects if o.type == "MESH" and re.fullmatch(r"Maarakha_.+_gehalim", o.name)]
    return sorted(lits, key=lambda lit: (lit["min"][0] - lit["max"][0]) * (lit["max"][2] - lit["min"][2]))


def vides(prefixe):
    return [[o.matrix_world.translation.x, o.matrix_world.translation.z, -o.matrix_world.translation.y]
            for o in sorted(bpy.data.objects, key=lambda o: o.name) if o.type == "EMPTY" and o.name.startswith(prefixe)]


def vis():
    """Les vis de degrés que `escalier_a_vis` a marquées sur leur noyau, centre en repère glTF, en mètres."""
    sortie = []
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        if "vis" not in o:
            continue
        v = o["vis"]
        x, y = v["centre"]
        sortie.append({"centre": [x, -y], "rayon": v["rayon"], "noyau": v["noyau"], "haut": v["haut"], "bas": v["bas"]})
    return sortie


VISITE_VERS_BLENDER = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def repere_de(nom):
    """Des axes de la visite à ceux d'un vide CUBE, dont l'intérieur est le cube unité : les colonnes d'une Matrix4 de three."""
    vers_le_vide = bpy.data.objects[nom].matrix_world.inverted() @ VISITE_VERS_BLENDER
    return [vers_le_vide[ligne][colonne] for colonne in range(4) for ligne in range(4)]


def livrer(chantier):
    """Remplace l'export servi par celui du chantier, cartes d'abord, reperes.json en dernier : la visite reste servie pendant la cuisson."""
    reperes = json.loads((chantier / "reperes.json").read_text(encoding="utf-8"))
    cartes = {c["carte"] for nature in ("occlusion", "lumiere") for c in reperes[nature].values()}
    cartes.update(c["direction"] for c in reperes["lumiere"].values() if "direction" in c)
    for carte in chantier.glob("*/*.webp"):
        destination = DOSSIER / carte.relative_to(chantier)
        destination.parent.mkdir(exist_ok=True)
        shutil.move(carte, destination)
    shutil.move(chantier / "temple.glb", DOSSIER / "temple.glb")
    shutil.move(chantier / "reperes.json", DOSSIER / "reperes.json")
    ecrire_le_partage()
    # Une nature que la cuisson n'a pas ouverte n'a rien recuit — `--sans-occlusion` garde donc ses cartes.
    for nature in ("occlusion", "lumiere"):
        if not (chantier / nature).is_dir():
            continue
        for ancienne in (DOSSIER / nature).glob("*.webp"):
            if f"{nature}/{ancienne.name}" not in cartes:
                ancienne.unlink()


def option(nom):
    return sys.argv[sys.argv.index(nom) + 1] if nom in sys.argv else None


def recuisson_demandee():
    """None sans `--recuire`, sinon les concepts nommés après lui, peut-être aucun."""
    if "--recuire" not in sys.argv:
        return None
    suite = sys.argv[sys.argv.index("--recuire") + 1:]
    return frozenset(suite[0].split(",")) if suite and not suite[0].startswith("--") else frozenset()


def cuire(fusionnes, chantier, lampes):
    """(occlusion, lumière, empreintes) pour reperes.json ; None quand `--simuler` s'arrête au plan de recuisson."""
    choisis = list(retenus(fusionnes))
    eclaires = frozenset(filter(None, (option("--lumiere") or "").split(",")))
    demandes, recuisson, gardees = recuisson_demandee(), None, None
    sans_recuire = "--sans-recuire" in sys.argv
    if demandes is not None or sans_recuire:
        if eclaires:
            raise ValueError("--recuire choisit lui-même ce qui cuit en lumière : ne pas y joindre --lumiere")
        precedent = json.loads((DOSSIER / "reperes.json").read_text(encoding="utf-8"))
        recuisson = Recuisson(precedent, demandes or frozenset(), {ident for ident, _, _ in choisis})
    separer_collees([obj for _, obj, _ in choisis])
    reglages = reglages_de_la_lumiere(lampes)
    tailles = {ident: taille for ident, _, taille in choisis}
    empreintes = {ident: empreinte(obj, tailles.get(ident, 0), reglages_du_concept(ident, reglages, lampes)) for ident, obj in fusionnes.items()}
    if sans_recuire:
        sans_carte = recuisson.modifies(empreintes) & recuisson.cuits
        print(f"\n  sans recuisson : {len(sans_carte)} concepts sans carte jusqu'au prochain --recuire : {', '.join(sorted(sans_carte))}\n", flush=True)
        intacts = [choisi for choisi in choisis if choisi[0] not in sans_carte]
        return (*cuire_occlusion(intacts, chantier, frozenset(), lampes, recuisson.gardees(frozenset(sans_carte))), empreintes)
    if recuisson is not None:
        eclaires = recuisson.cibles(fusionnes, empreintes)
        if "--simuler" in sys.argv:
            return None
        gardees = recuisson.gardees(eclaires)
    return (*cuire_occlusion(choisis, chantier, eclaires, lampes, gardees), empreintes)


def rassembler(regles):
    """Un maillage chanfreiné par concept, tel que la visite le reçoit : ({concept: objet}, {concept: emprise}, [volumes sans concept]). Ce qui ne se visite pas quitte la scène."""
    gardes = {o for nom in COLLECTIONS if (c := bpy.data.collections.get(nom))
              for o in c.objects if o.type == "MESH"}
    # Avant le tri : les outils des tailles (99_Outils) ne sont pas gardés, et leurs booléens les lisent.
    chanfreiner(gardes)
    for o in list(bpy.data.objects):
        if o not in gardes:
            bpy.data.objects.remove(o, do_unlink=True)

    groupes, orphelins = {}, []
    for o in gardes:
        ident = concept_de(o.name, regles)
        if ident is None:
            orphelins.append(o.name)
            ident = "_non_classe"
        groupes.setdefault(ident, []).append(o)

    emprises, fusionnes = {}, {}
    for ident in sorted(groupes):
        objets = sorted(groupes[ident], key=lambda o: o.name)
        fibres = numeroter_les_pieces(objets)
        numeroter_les_parements(objets)
        fusionnes[ident] = fusionner(ident, objets)
        if fibres:
            fusionnes[ident]["fibres"] = fibres
        emprises[ident] = bornes(fusionnes[ident])
        print(f"  {ident:26s} {len(objets):5d} volumes")
    return fusionnes, emprises, orphelins


def exporter(chantier):
    regles = concepts()
    connus = {ident for _, ident in regles}
    flammes, arche, braises = lampes("Menora_flamme"), lampes("Aron_lumiere"), lampes("Machta_braise")
    lueurs = {salle: {"points": lampes(f"{prefixe}_lueur"), "salle": repere_de(f"{prefixe}_salle")}
              for salle, prefixe in SALLES_A_LUEURS.items()}
    projecteurs = vides("Kotel_projecteur_")
    fenetres = vides("Heikhal_fenetre_")
    lits_de_braises = foyers(regles)
    vis_de_degres = vis()
    fusionnes, emprises, orphelins = rassembler(regles)

    # Avant l'aplatissement : la cuisson voit encore les matières du blockout.
    d_un_jour = [fusionnes[ident] for ident in sorted(concepts_d_un_jour() & fusionnes.keys())]
    for obj in d_un_jour:
        obj.hide_render = True
    cartes = ({}, {}, {}) if "--sans-occlusion" in sys.argv else cuire(
        fusionnes, chantier, {"flammes": flammes, "arche": arche, "braises": braises, "lueurs": lueurs["lishkat_hagazit"]["points"],
                              **{salle: lueurs[salle]["points"] for salle in LAMPES_DE_SALLE}})
    for obj in d_un_jour:
        obj.hide_render = False
    if cartes is None:
        return False
    occlusion, lumiere, empreintes = cartes

    # Après la cuisson : l'empreinte d'un concept tient à ses sommets et à sa matrice
    # monde, et recentrer avant ferait recuire toutes les cartes sans qu'une seule ait
    # bougé dans la scène.
    for obj in fusionnes.values():
        recentrer(obj)
    for mat in bpy.data.materials:
        aplatir(mat)
    entrees = [en_metres(v, emprises) for v in REPERES]
    vues = [en_metres(v, emprises) for v in VUES]

    bpy.ops.export_scene.gltf(
        filepath=str(chantier / "temple.glb"),
        export_format="GLB",
        export_extras=True,
        export_yup=True,
        # `chanfreiner` a déjà cuit les chanfreins : il ne subsiste aucun modificateur à appliquer.
        export_apply=False,
        export_cameras=False,
        export_lights=False,
        export_materials="EXPORT",
        # Les normales pèsent, mais `shadow.normalBias` n'a rien pour décaler sans
        # elles : la carte d'ombre se mord alors elle-même, et l'intérieur du Heikhal
        # se couvre d'un damier clair/sombre à l'échelle du texel.
        export_normals=True,
        # UV générées pour les plaques gravées et la coupe des pierres des cours.
        # Un maillage sans couche UV ne sort aucune coordonnée ; les concepts qui
        # mêlent plaques et volumes nus en portent pour tous, à zéro sur les nus.
        export_texcoords=True,
        export_vertex_color="NAME",
        export_vertex_color_name=PIECES,
        export_all_vertex_colors=False,
        export_skins=False,
        export_animations=False,
    )

    comprimer(chantier / "temple.glb")

    (chantier / "reperes.json").write_text(json.dumps({
        "ama": AMA,
        "emprises": emprises,
        "entrees": entrees,
        "vues": vues,
        "flammes": flammes,
        "arche": arche,
        "braises": braises,
        "foyers": lits_de_braises,
        "lueurs": lueurs,
        "projecteurs": projecteurs,
        "fenetres": fenetres,
        "vis": vis_de_degres,
        "occlusion": occlusion,
        "lumiere": lumiere,
        "empreintes": empreintes,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    absents = sorted(connus - set(fusionnes))
    if orphelins:
        # Le blockout grossit : ce relevé est la liste de ce qu'il reste à déclarer
        # dans concepts.json, et la seule chose qui empêche un ajout de disparaître
        # silencieusement dans un maillage anonyme.
        racines = {}
        for nom in orphelins:
            racines["_".join(re.sub(r"\d+", "#", nom).split("_")[:3])] = \
                racines.get("_".join(re.sub(r"\d+", "#", nom).split("_")[:3]), 0) + 1
        print(f"\n{len(orphelins)} volumes sans concept, versés dans _non_classe :")
        for racine, combien in sorted(racines.items(), key=lambda r: -r[1]):
            print(f"    {racine:44s} {combien:5d}")
    if absents:
        print(f"\n{len(absents)} concepts déclarés sans géométrie : {', '.join(absents)}")
    taille = (chantier / "temple.glb").stat().st_size / 1e6
    print(f"\n{len(fusionnes)} maillages · temple.glb {taille:.1f} Mo")
    return True


PAYS = "01_Pays"
def exporter_pays():
    """`visite/ville.bin` : Jérusalem autour du Temple, chargée après lui et maillée à l'arrivée (visite/ville.js)."""
    releve = bytes(bpy.data.collections[PAYS][RELEVE])
    (DOSSIER / "ville.bin").write_bytes(releve)
    print(f"\nville.bin {len(releve) / 1e6:.1f} Mo")


def main():
    DOSSIER.mkdir(exist_ok=True)
    if "--pays" in sys.argv:
        return exporter_pays()
    sans_cuisson = bool({"--sans-occlusion", "--simuler", "--sans-recuire"} & set(sys.argv))
    with contextlib.nullcontext() if sans_cuisson else verrou(), \
            tempfile.TemporaryDirectory(prefix="visite_") as chantier:
        if exporter(pathlib.Path(chantier)):
            livrer(pathlib.Path(chantier))


if __name__ == "__main__":
    main()
