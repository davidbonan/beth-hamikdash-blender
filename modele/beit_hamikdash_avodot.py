"""Les avodot de la journée, jouées de bout en bout par des cohanim.

Blender -b modele/beit_hamikdash.blend --python-exit-code 1 -P modele/beit_hamikdash_avodot.py -- --relever SOL.npz   une fois, après avoir touché au Temple
Blender -b --python-exit-code 1 -P modele/beit_hamikdash_avodot.py -- --sol SOL.npz [--planche DOSSIER] [--exporter | --fiches] [avoda …]
    mesure la continuité, photographie, et écrit visite/avodot/<avoda>.glb et sa fiche dans visite/avodot.json (la fiche seule avec --fiches) ; plusieurs peuvent tourner à la fois
Blender -b --python-exit-code 1 -P modele/beit_hamikdash_avodot.py -- --cohen    écrit visite/avodot/cohen.glb, le corps et les visages de tous"""
import fcntl
import json
import math
import pathlib
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
for _module in [nom for nom in sys.modules if nom.split(".")[0] == "figurants"]:
    del sys.modules[_module]

from beit_hamikdash_visite import AMA, DOSSIER, comprimer  # noqa: E402
from figurants.avodot.barkai import barkai  # noqa: E402
from figurants.avodot.bedikat_haazara import bedikat_haazara  # noqa: E402
from figurants.avodot.birkat_cohanim import birkat_cohanim  # noqa: E402
from figurants.avodot.clips import fiche_de, mettre_en_clips  # noqa: E402
from figurants.avodot.dishun_hamizbeach import dishun_hamizbeach  # noqa: E402
from figurants.avodot.dishun_hapnimi import dishun_hapnimi  # noqa: E402
from figurants.avodot.gehalim_umagrefa import gehalim_umagrefa  # noqa: E402
from figurants.avodot.haalaat_haevarim import haalaat_haevarim  # noqa: E402
from figurants.avodot.haktarat_evarim import evarim_bein_haarbayim, haktarat_evarim, haktarat_haola  # noqa: E402
from figurants.avodot.haktarat_haketoret import haktarat_haketoret, ketoret_bein_haarbayim  # noqa: E402
from figurants.avodot.hefshet_venitouach import hefshet_venitouach  # noqa: E402
from figurants.avodot.hekter_halavim import hekter_halavim  # noqa: E402
from figurants.avodot.hishtachavaya import hishtachavaya  # noqa: E402
from figurants.avodot.kiddoush_yadayim import kiddoush_yadayim  # noqa: E402
from figurants.avodot.korban_ola import korban_ola  # noqa: E402
from figurants.avodot.nissoukh_hayayin import nissoukh_hayayin  # noqa: E402
from figurants.avodot.payis import payis, payis_haketoret, payis_rishon  # noqa: E402
from figurants.avodot.planche import photographier  # noqa: E402
from figurants.avodot.shechitat_hatamid import shechita_bein_haarbayim, shechitat_hatamid  # noqa: E402
from figurants.avodot.shema import shema  # noqa: E402
from figurants.avodot.siddour_hamaarakha import siddour_hamaarakha  # noqa: E402
from figurants.avodot.terumat_hadeshen import terumat_hadeshen  # noqa: E402
from figurants.avodot.zerika import zerika  # noqa: E402
from figurants.bigdei_kehouna import cohen  # noqa: E402
from figurants.corps import Gabarit  # noqa: E402
from figurants.jupe import passer_sur, tailler_la_jupe  # noqa: E402
from figurants.mise_en_scene import IMAGES  # noqa: E402
from figurants.partition import Avoda, Sol, faces_ou_l_on_marche  # noqa: E402

# Dans l'ordre du jour.
AVODOT = {avoda.__name__: avoda for avoda in (
    payis_rishon, bedikat_haazara, kiddoush_yadayim, terumat_hadeshen, dishun_hamizbeach, siddour_hamaarakha, payis, barkai, dishun_hapnimi, shechitat_hatamid, zerika, hefshet_venitouach,
    haalaat_haevarim, shema, payis_haketoret, gehalim_umagrefa, haktarat_haketoret, hishtachavaya, birkat_cohanim, haktarat_evarim, nissoukh_hayayin, korban_ola,
    haktarat_haola, shechita_bein_haarbayim, evarim_bein_haarbayim, ketoret_bein_haarbayim, hekter_halavim)}
# Tous sur la même ossature : un clip joue sur n'importe lequel des visages.
COHEN = Gabarit(1.72, age=0.58)
VISAGES = 3
CLIPS, FICHES = DOSSIER / "avodot", DOSSIER / "avodot.json"
SAUT_D_UN_OBJET, SAUT_D_UN_CORPS = 0.30, 0.25   # m d'une image à la suivante
PIED_ARRACHE, RETOURNE, TETE_ARRACHEE = 0.03, math.radians(75.0), 1.15   # m, d'une image à la suivante, m/s
QUI_SE_RETOURNENT = [f"{os_}_{cote}" for cote in "lr" for os_ in ("upperarm", "lowerarm", "hand", "thigh", "calf", "foot")]


# En amot : l'Azara, l'Oulam et le Heikhal, du sol au plus haut où l'on serve.
EMPRISE_DU_SERVICE = ((-180.0, 10.0), (-90.0, 90.0), (-4.0, 12.0))


def relever_le_sol(chemin):
    """Une fois pour toutes : le Temple n'a plus à s'ouvrir."""
    sommets, triangles = faces_ou_l_on_marche(*(np.array([borne[k] for borne in EMPRISE_DU_SERVICE]) * AMA for k in (0, 1)))
    np.savez_compressed(chemin, sommets=sommets, triangles=triangles)
    print(f"SOL {len(sommets)} sommets · {len(triangles)} triangles · {pathlib.Path(chemin).stat().st_size / 1e6:.1f} Mo")


COUDE_A_COUDE = 0.42   # m d'axe à axe : en deçà, deux corps se traversent
TROP_LONGTEMPS = 15.0  # s sans rien faire, sous les yeux du visiteur


def durees(instants):
    """Les images qui se suivent, réunies : (première, dernière), en secondes."""
    suites = []
    for f in instants:
        if suites and f == suites[-1][1] + 1:
            suites[-1][1] = f
        else:
            suites.append([f, f])
    return ", ".join(f"{a / IMAGES:.1f}-{b / IMAGES:.1f} s" for a, b in suites)


def encombrements(avoda, images):
    """Deux cohanim ne sont jamais au même endroit, et personne ne traverse une table."""
    fautes, places = [], {j.nom: [j.image(f / IMAGES)[0].translation for f in range(images + 1)] for j in avoda.joueurs}
    for k, un in enumerate(avoda.joueurs):
        for autre in avoda.joueurs[k + 1:]:
            serres = [f for f, (p, q) in enumerate(zip(places[un.nom], places[autre.nom]))
                      if (p - q).length < COUDE_A_COUDE and un.est_la(f / IMAGES) and autre.est_la(f / IMAGES)]
            if serres:
                fautes.append(f"{un.nom} et {autre.nom} se traversent : {durees(serres)}")
        dedans = [f for f, p in enumerate(places[un.nom]) if avoda.sol.encombre(p)]
        if dedans:
            ou = places[un.nom][dedans[0]] / AMA
            fautes.append(f"{un.nom} dans un meuble, en ({ou.x:.1f}, {ou.y:.1f}) : {durees(dedans)}")
    return fautes


def attentes(joueur):
    """Ce qu'il passe debout sans rien faire, bout à bout, tant qu'on le voit."""
    suites = []
    for debut, fin in joueur.attentes:
        debut, fin = max(debut, joueur.parait_a), fin if joueur.se_retire_a is None else min(fin, joueur.se_retire_a)
        if fin <= debut:
            continue
        if suites and debut - suites[-1][1] < 0.1:
            suites[-1][1] = fin
        else:
            suites.append([debut, fin])
    return [(debut, fin) for debut, fin in suites if fin - debut > TROP_LONGTEMPS]


def sursauts(joueur):
    """Un pied posé ne quitte pas la dalle, un bras ne se retourne pas d'une image à la suivante, une tête ne part pas d'un coup."""
    fautes, avant, tetes = [], None, []
    for f in range(round(joueur.t * IMAGES) + 1):
        place, poses, bases, arrache = joueur.image_posee(f / IMAGES)
        tetes.append((place @ poses["head"]).translation)
        if len(tetes) > 2:
            a_coup = (tetes[-1] - 2.0 * tetes[-2] + tetes[-3]).length * IMAGES
            if a_coup > TETE_ARRACHEE:
                fautes.append(f"{joueur.nom} : la tête change de {a_coup:.1f} m/s en une image, à {f / IMAGES:.1f} s")
        if arrache > PIED_ARRACHE:
            fautes.append(f"{joueur.nom} : un pied posé glisse de {arrache * 100:.0f} cm à {f / IMAGES:.1f} s")
        for nom in QUI_SE_RETOURNENT if avant else ():
            tour = avant[nom].to_quaternion().rotation_difference(bases[nom].to_quaternion()).angle
            tour = min(tour, 2.0 * math.pi - tour)
            if tour > RETOURNE:
                fautes.append(f"{joueur.nom} : {nom} tourne de {math.degrees(tour):.0f}° en une image, à {f / IMAGES:.1f} s")
        avant = bases
    return fautes


def mesurer(avoda):
    """Rien ne se téléporte, et ce qui est tenu l'est vraiment."""
    fautes, images = [], round(avoda.duree * IMAGES)
    for j in avoda.joueurs:
        places = [j.image(f / IMAGES)[0].translation for f in range(images + 1)]
        pire = max(range(1, len(places)), key=lambda f: (places[f] - places[f - 1]).length)
        ecart = (places[pire] - places[pire - 1]).length
        fautes += sursauts(j)
        print(f"  {j.nom:14s} {j.t:6.1f} s  plus grand pas {ecart:.3f} m à {pire / IMAGES:.1f} s  z {min(p.z for p in places):.2f}..{max(p.z for p in places):.2f}")
        for debut, fin in attentes(j):
            print(f"  ATTENTE {j.nom} : {debut:.0f}-{fin:.0f} s")
        if ecart > SAUT_D_UN_CORPS:
            fautes.append(f"{j.nom} saute de {ecart:.2f} m à {pire / IMAGES:.1f} s")
    fautes += encombrements(avoda, images)
    for chose in avoda.choses:
        places = [chose.matrice_a(f / IMAGES).translation for f in range(images + 1)]
        pire = max(range(1, len(places)), key=lambda f: (places[f] - places[f - 1]).length)
        ecart = (places[pire] - places[pire - 1]).length
        prises = [(p.debut, (p.matrice(p.debut).translation - chose.prises[k].matrice(p.debut).translation).length, p.ecart)
                  for k, p in enumerate(chose.prises[1:])]
        print(f"  {chose.nom:14s} plus grand pas {ecart:.3f} m à {pire / IMAGES:.1f} s  prises " + ", ".join(f"{d:.1f} s à {e * 100:.0f} cm" for d, e, _ in prises))
        if ecart > SAUT_D_UN_OBJET:
            fautes.append(f"{chose.nom} saute de {ecart:.2f} m à {pire / IMAGES:.1f} s")
        fautes += [f"{chose.nom} pris à {e * 100:.0f} cm de la main, à {d:.1f} s" for d, e, permis in prises if e > permis]
    return fautes


def le_cohen_et_ses_visages():
    """Une seule ossature, et autant de peaux que de visages : la visite en montre une par cohen."""
    corps = cohen("avodot", COHEN)
    corps.rig.name = "cohen"
    peaux = [corps, *(cohen(f"avodot_{k}", COHEN) for k in range(1, VISAGES))]
    for k, h in enumerate(peaux):
        peau = next(o for o in tailler_la_jupe(h).rig.children if o.name.endswith("_genere"))
        if h is not corps:
            passer_sur(peau, h.rig, corps.rig)
        peau.name = f"visage_{k}"
        peau.parent = corps.rig
        next(m for m in peau.modifiers if m.type == "ARMATURE").object = corps.rig
        if h is not corps:
            bpy.data.objects.remove(h.rig)
    return corps


def ecrire_le_glb(nom, objets, **options):
    """Un fichier par avoda : la visite n'a en mémoire que celle qui se joue et la suivante."""
    bpy.ops.object.select_all(action="DESELECT")
    for objet in objets:
        objet.select_set(True)
    CLIPS.mkdir(exist_ok=True)
    glb = CLIPS / f"{nom}.glb"
    bpy.ops.export_scene.gltf(
        filepath=str(glb), export_format="GLB", use_selection=True, export_yup=True, export_apply=True, export_cameras=False,
        export_lights=False, export_extras=False, export_image_format="WEBP", export_image_quality=82, export_skins=True,
        export_influence_nb=4, export_vertex_color="MATERIAL", export_def_bones=False, **options)
    comprimer(glb, ("-af", str(IMAGES)))
    print(f"  {glb.name} {glb.stat().st_size / 1e6:.2f} Mo")


def exporter(avoda, corps):
    """Les clips et les ustensiles de cette avoda, puis la scène rendue à la suivante."""
    objets = mettre_en_clips(avoda)
    ecrire_le_glb(avoda.nom, (corps.rig, *objets), export_animations=True, export_animation_mode="NLA_TRACKS",
                  export_force_sampling=True, export_optimize_animation_size=True, export_optimize_animation_keep_anim_object=True)   # sans quoi qui ne bouge pas d'un pas perd sa place
    for piste in list(corps.rig.animation_data.nla_tracks):
        corps.rig.animation_data.nla_tracks.remove(piste)
    for objet in objets:
        bpy.data.objects.remove(objet)


def inscrire(nom, fiche):
    """Dans la fiche de toutes, sans écraser ce qu'un autre export y met au même moment."""
    with open(FICHES, "a+", encoding="utf-8") as fichier:
        fcntl.flock(fichier, fcntl.LOCK_EX)
        fichier.seek(0)
        fiches = {**json.loads(fichier.read() or "{}"), nom: fiche}
        fichier.truncate(0)
        fichier.write(json.dumps({n: fiches[n] for n in AVODOT if n in fiches}, ensure_ascii=False, indent=2) + "\n")


def instants_a_voir(avoda, combien=24):
    """Tour à tour chez chaque cohen : ce sont les gestes qu'on juge, la marche une fois suffit."""
    parts = {True: (0.2, 0.4, 0.55, 0.8), False: (0.5,)}
    vus = [(k, a.debut + a.duree * u) for k, j in enumerate(avoda.joueurs) for a in j.actes if a.duree > 2.0
           for u in parts[a.lieu(0.0)[0] == a.lieu(1.0)[0]]]
    pas = max(1.0, len(vus) / combien)
    return [vus[int(i * pas)] for i in range(min(combien, len(vus)))]


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    if arguments[0] == "--relever":
        return relever_le_sol(arguments[1])
    bpy.context.scene.render.fps, bpy.context.scene.render.fps_base = IMAGES, 1.0
    corps = le_cohen_et_ses_visages()
    if arguments[0] == "--cohen":
        return ecrire_le_glb("cohen", (corps.rig, *corps.rig.children), export_animations=False)
    noms = [a for a in arguments if a in AVODOT] or list(AVODOT)
    releve = np.load(arguments[arguments.index("--sol") + 1])
    sol, fautes = Sol(releve["sommets"].tolist(), releve["triangles"].tolist()), []
    for nom in noms:
        debut = time.time()
        avoda = Avoda(nom, corps, sol)
        AVODOT[nom](avoda)
        avoda.ecrite = True
        print(f"\n{nom} · {avoda.duree:.1f} s · {len(avoda.joueurs)} cohanim · {len(avoda.etapes)} étapes")
        siennes = mesurer(avoda)
        fautes += [f"{nom} : {faute}" for faute in siennes]
        if "--planche" in arguments:
            dossier, instants = pathlib.Path(arguments[arguments.index("--planche") + 1]), instants_a_voir(avoda)
            photographier(avoda, instants, (releve["sommets"], releve["triangles"]), dossier / f"{nom}.png")
            print("  planche :", " ".join(f"{k}@{t:.1f}" for k, t in instants))
        if "--exporter" in arguments and not siennes:
            exporter(avoda, corps)
        if {"--exporter", "--fiches"} & set(arguments) and not siennes:
            inscrire(nom, fiche_de(avoda))
        print(f"  calculé en {time.time() - debut:.1f} s")
    for faute in fautes:
        print("FAUTE", faute)
    if fautes:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
