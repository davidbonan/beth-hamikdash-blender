"""$BLENDER -b --factory-startup -P modele/beit_hamikdash_caler_la_pose.py -- <volume brut.glb> <pose> [lacet de face] — écrit `cameras` et `accroches` dans modele/figurants/poses/<pose>.reperes.json.

La caméra de chaque photo se retrouve par la silhouette et les plages de peau et de poil ; les accroches, par corrélation locale
entre la photo et le volume vu de cette caméra. Les planches <pose>.<vue>.png, dans render/realisme/calage/, montrent chaque
accroche des deux côtés : ce que la photo montre et que le volume n'a pas (une lanière, le bout d'un péa) se pose à la main.
"""
import json
import pathlib
import sys
import time

import bpy
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from beit_hamikdash_prendre_en_pose import POSES, Camera, flou, importer, lire, mettre_a_l_echelle  # noqa: E402

PLANCHES = pathlib.Path(__file__).resolve().parent.parent / "render" / "realisme" / "calage"
GRIS = np.array([0.30, 0.59, 0.11])
# Le lacet attendu, en degrés, et en radians ce dont il peut s'écarter : la photo de face est prise de trois quarts.
LACETS = {"face": -35.0, "dos": 180.0}
LIBERTE_DU_LACET = 0.17
REDUCTION_DU_CALAGE, REDUCTION_DES_ACCROCHES = 8, 2
POINTS_PAR_TRIANGLE = 6
PART_DE_LA_TETE = 0.155
# Lacet, tangage, roulis, perspective, échelle, x, y : ce que la tête peut s'écarter du corps, et le premier pas de sa recherche.
REDUCTION_DU_VISAGE = 4
LIBERTE_DU_VISAGE = np.array([0.35, 0.30, 0.10, 0.0, 0.05, 0.05, 0.05])
PAS_DU_VISAGE = np.array([0.05, 0.04, 0.02, 0.0, 0.008, 0.006, 0.006])


def chaleur(image):
    return image[..., 0] - image[..., 2]


def reduire(image, facteur):
    h, l = image.shape[0] // facteur, image.shape[1] // facteur
    return image[:h * facteur, :l * facteur].reshape(h, facteur, l, facteur, 3).mean((1, 3))


class Volume:
    """Des points semés sur le volume brut, avec leur couleur et l'orientation de leur face."""

    def __init__(self, chemin, reperes):
        objet = importer(chemin)
        mettre_a_l_echelle(objet, reperes)
        me = objet.data
        me.calc_loop_triangles()
        n = len(me.loop_triangles)
        sommets_, boucles = np.empty(n * 3, int), np.empty(n * 3, int)
        me.loop_triangles.foreach_get("vertices", sommets_)
        me.loop_triangles.foreach_get("loops", boucles)
        co, uv = np.empty(len(me.vertices) * 3), np.empty(len(me.loops) * 2)
        me.vertices.foreach_get("co", co)
        me.uv_layers[0].data.foreach_get("uv", uv)
        coins, uv = co.reshape(-1, 3)[sommets_.reshape(-1, 3)], uv.reshape(-1, 2)[boucles.reshape(-1, 3)]
        poids = np.random.default_rng(1).dirichlet((1, 1, 1), (POINTS_PAR_TRIANGLE, n))[..., None]
        self.points = (coins * poids).sum(2).reshape(-1, 3)
        texture = lire(next(i for i in bpy.data.images if "diffuse" in i.name))[..., :3]
        lieu = ((uv * poids).sum(2).reshape(-1, 2) * texture.shape[1::-1]).astype(int)
        self.couleurs = texture[np.clip(lieu[:, 1], 0, texture.shape[0] - 1), np.clip(lieu[:, 0], 0, texture.shape[1] - 1)]
        normales = np.cross(coins[:, 1] - coins[:, 0], coins[:, 2] - coins[:, 0])
        self.normales = np.tile(normales / (np.linalg.norm(normales, axis=1, keepdims=True) + 1e-12), (POINTS_PAR_TRIANGLE, 1))
        self.hauteur = np.ptp(self.points[:, 2])


def peindre_les_points(camera, points, valeurs, fond):
    pixels, profondeur = camera(points)
    h, l = fond.shape[:2]
    x, y = pixels.astype(int).T
    dedans = (x >= 0) & (x < l) & (y >= 0) & (y < h)
    ordre = np.argsort(-profondeur[dedans])
    image = fond.copy()
    image[y[dedans][ordre], x[dedans][ordre]] = valeurs[dedans][ordre]
    return image


def silhouette(photo):
    """Le corps, détaché du fond gris par sa chaleur, ou sa froideur à l'avnet bleu qui le coupait en deux : la plus grande tache qui touche le milieu de l'image."""
    bord = np.concatenate([photo[:, :5], photo[:, -5:]], axis=1).mean(1, keepdims=True)
    # L'ombre au sol est chaude elle aussi, mais d'autant plus sombre ; le lin, lui, reste clair.
    chaud = chaleur(photo) - chaleur(bord)
    masque = (chaud + 0.35 * (photo - bord) @ GRIS > 0.028) | (np.abs(chaud) > 0.06) | (photo @ GRIS < 0.5)
    masque = flou(masque.astype(float), 1) > 0.5
    tache = np.zeros_like(masque)
    tache[len(masque) // 2] = masque[len(masque) // 2]
    while True:
        large = np.pad(tache, 1)
        suite = (large[:-2, 1:-1] | large[2:, 1:-1] | large[1:-1, :-2] | large[1:-1, 2:] | tache) & masque
        if (suite == tache).all():
            return tache
        tache = suite


def plages(couleurs, masque):
    """Ce qui se reconnaît d'une image à l'autre malgré l'éclairage : le corps, la peau, le poil."""
    return np.stack([masque, masque * np.clip((chaleur(couleurs) - 0.12) / 0.15, 0, 1),
                     masque * np.clip((0.45 - couleurs @ GRIS) / 0.2, 0, 1)], axis=-1)


class Calage:
    def __init__(self, volume, photo, lacet):
        self.lacet = np.radians(lacet)
        self.photo = reduire(photo, REDUCTION_DU_CALAGE)
        corps = silhouette(self.photo)
        self.cible = plages(self.photo, corps.astype(float))
        rangees, colonnes = np.nonzero(corps)
        l = corps.shape[1]
        self.depart = [np.ptp(rangees) / l / volume.hauteur * 0.98, np.median(colonnes) / l, (rangees.min() + rangees.max()) / 2 / l]
        tirage = np.random.default_rng(0).permutation(len(volume.points))[:60000]
        self.points = volume.points[tirage]
        self.valeurs = plages(volume.couleurs[tirage], np.ones(len(tirage)))
        self.hasard = np.random.default_rng(0)

    def ecart(self, reglages):
        vue = peindre_les_points(Camera(reglages, self.cible.shape[1]), self.points, self.valeurs, np.zeros_like(self.cible))
        lacet, tangage, roulis, perspective = reglages[:4]
        abus = max(0, abs(tangage) - 0.2) + max(0, abs(roulis) - 0.05) + max(0, -perspective) + max(0, perspective - 0.6)
        abus += max(0, abs(lacet - self.lacet) - LIBERTE_DU_LACET)
        return (np.abs(vue - self.cible) * [1.0, 0.7, 0.7]).mean() + 0.3 * abus

    def chercher(self, reglages, pas, essais):
        meilleur = self.ecart(reglages)
        for k in range(essais):
            essai = reglages + self.hasard.normal(size=7) * pas * (self.hasard.random(7) < 0.5)
            ecart = self.ecart(essai)
            if ecart < meilleur:
                reglages, meilleur = essai, ecart
            if k % 60 == 59:
                pas = pas * 0.8
        return reglages, meilleur

    def camera(self):
        departs = [self.chercher(np.array([self.lacet + ecart, 0.05, 0.0, 0.25, *self.depart]),
                                 np.array([0.1, 0.03, 0.01, 0.05, 0.02, 0.02, 0.02]), 150) for ecart in (-0.15, -0.05, 0.05, 0.15)]
        reglages = min(departs, key=lambda d: d[1])[0]
        return self.chercher(reglages, np.array([0.04, 0.02, 0.006, 0.04, 0.008, 0.006, 0.006]), 700)


class CalageDuVisage(Calage):
    """La tête seule, repartie de la caméra du corps : le volume ne la penche ni ne la tourne tout à fait comme la photo."""

    def __init__(self, volume, photo, reglages):
        super().__init__(volume, photo, np.degrees(reglages[0]))
        self.photo = reduire(photo, REDUCTION_DU_VISAGE)
        haut = volume.points[:, 2].max()
        tete = volume.points[:, 2] > haut - 1.3 * PART_DE_LA_TETE * volume.hauteur
        self.points = volume.points[tete]
        self.valeurs = plages(volume.couleurs[tete], np.ones(tete.sum()))
        pixels, _ = Camera(reglages, self.photo.shape[1])(self.points)
        self.bas = int(np.percentile(pixels[self.points[:, 2] > haut - PART_DE_LA_TETE * volume.hauteur][:, 1], 98))
        (gauche, cime), droite = pixels.min(0).astype(int) - 12, int(pixels[:, 0].max()) + 12
        self.cadre = np.s_[max(cime, 0):self.bas, max(gauche, 0):droite]
        self.sous_la_barbe = 2 * self.bas - cime
        self.cible = plages(self.photo, silhouette(self.photo).astype(float))
        self.depart = reglages

    def ecart(self, reglages):
        vue = peindre_les_points(Camera(reglages, self.cible.shape[1]), self.points, self.valeurs, np.zeros_like(self.cible))
        abus = np.maximum(np.abs(reglages - self.depart) - LIBERTE_DU_VISAGE, 0).sum()
        return (np.abs(vue - self.cible)[self.cadre] * [0.7, 1.0, 1.0]).mean() + abus

    def camera(self):
        departs = [self.chercher(self.depart + [lacet, tangage, 0, 0, 0, 0, 0], PAS_DU_VISAGE, 120) for lacet in (-0.12, 0.0, 0.12) for tangage in (-0.08, 0.08)]
        return self.chercher(min(departs, key=lambda d: d[1])[0], PAS_DU_VISAGE / 2, 500)


class Correlation:
    """Où un carré du volume, vu par la caméra, se retrouve sur la photo."""

    def __init__(self, vue, photo, masque):
        self.masque = masque
        self.cartes = [(vue @ GRIS, photo @ GRIS, 0.65), (chaleur(vue), chaleur(photo), 0.35)]

    def _ressemblance(self, a, b, lieu, attendu, rayon, portee):
        (x, y), (u, v), h, l = lieu, attendu, *a.shape
        loin = rayon + portee
        if min(x, y) < rayon or x + rayon >= l or y + rayon >= h or min(u, v) < loin or u + loin >= l or v + loin >= h:
            return None
        carre = a[y - rayon:y + rayon + 1, x - rayon:x + rayon + 1]
        carre = carre - carre.mean()
        force, cote = np.sqrt((carre ** 2).sum()), 2 * rayon + 1
        if force / cote < 0.012:
            return None
        fenetres = sliding_window_view(b[v - loin:v + loin + 1, u - loin:u + loin + 1], (cote, cote))
        moyennes = fenetres.mean((2, 3))
        energie = np.sqrt(np.maximum((fenetres ** 2).sum((2, 3)) - (moyennes * cote) ** 2, 1e-9))
        return (fenetres * carre).sum((2, 3)) / (force * energie)

    def relever(self, grille, rayon, portee, decalage):
        """(x, y sur le volume, x, y sur la photo) pour chaque point de la grille qui se retrouve sans doute."""
        trouves = []
        for x, y in grille:
            if not self.masque[y, x]:
                continue
            attendu = np.array([x, y]) + decalage(x, y)
            cartes = [(self._ressemblance(a, b, (x, y), attendu, rayon, portee), part) for a, b, part in self.cartes]
            if cartes[0][0] is None:
                continue
            lues = [(c, part) for c, part in cartes if c is not None]
            somme = sum(c * part for c, part in lues) / sum(part for _, part in lues)
            j, i = np.unravel_index(somme.argmax(), somme.shape)
            if somme[j, i] > 0.58 and 0 < i < 2 * portee and 0 < j < 2 * portee:
                trouves.append((x, y, attendu[0] + i - portee, attendu[1] + j - portee))
        return np.array(trouves, dtype=float).reshape(-1, 4)


def garder_les_accords(accroches, rayon, ecart):
    """Une accroche qui part autrement que ses voisines s'est trompée de pli."""
    lieux, decalages = accroches[:, :2], accroches[:, 2:] - accroches[:, :2]
    gardees = []
    for k, (lieu, decalage) in enumerate(zip(lieux, decalages)):
        voisines = np.linalg.norm(lieux - lieu, axis=1) < rayon
        voisines[k] = False
        gardees.append(voisines.sum() >= 2 and np.linalg.norm(decalage - np.median(decalages[voisines], axis=0)) < ecart)
    return accroches[np.array(gardees, dtype=bool)]


def decalage_autour(accroches):
    decalages = accroches[:, 2:] - accroches[:, :2]

    def decalage(x, y):
        poids = np.exp(-((accroches[:, :2] - [x, y]) ** 2).sum(1) / (2 * 40 ** 2)) + 1e-9
        return np.round((poids[:, None] * decalages).sum(0) / poids.sum()).astype(int)
    return decalage


def boucher(vue):
    """Un point semé par-ci par-là laisse des trous d'un pixel ; ce qui reste vide est le fond."""
    for _ in range(2):
        plein = ~np.isnan(vue[..., 0])
        large, compte = np.pad(np.nan_to_num(vue), ((1, 1), (1, 1), (0, 0))), np.pad(plein.astype(float), 1)
        h, l = plein.shape
        voisins = [(slice(1 + a, h + 1 + a), slice(1 + b, l + 1 + b)) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        somme, total = sum(large[v] for v in voisins), sum(compte[v] for v in voisins)
        gagne = ~plein & (total > 0)
        vue[gagne] = somme[gagne] / total[gagne, None]
    return ~np.isnan(vue[..., 0])


def accrocher(volume, photo, reglages):
    petite = reduire(photo, REDUCTION_DES_ACCROCHES)
    camera = Camera(reglages, petite.shape[1])
    devant = volume.normales @ camera.vers_l_oeil() > -0.05
    vue = peindre_les_points(camera, volume.points[devant], volume.couleurs[devant], np.full_like(petite, np.nan))
    masque = boucher(vue)
    vue[~masque] = np.median(petite[:40].reshape(-1, 3), axis=0)
    correlation = Correlation(vue, petite, masque)
    rangees, colonnes = np.nonzero(masque)
    haut, bas, gauche, droite = rangees.min(), rangees.max(), colonnes.min(), colonnes.max()
    menton = haut + int(PART_DE_LA_TETE * (bas - haut))

    def grille(y0, y1, pas):
        return [(x, y) for y in range(y0, y1, pas) for x in range(gauche, droite, pas)]
    corps = garder_les_accords(correlation.relever(grille(haut, bas, 28), 24, 26, lambda x, y: np.zeros(2, int)), 90, 9)
    autour = decalage_autour(corps)
    tete = garder_les_accords(correlation.relever(grille(haut, menton, 9), 11, 9, autour), 30, 4)
    chair = [(x, y) for x, y in grille(menton + 40, bas, 8) if chaleur(vue)[y, x] > 0.13]
    membres = garder_les_accords(correlation.relever(chair, 15, 20, autour), 30, 4)
    return np.vstack([corps[corps[:, 1] > menton], tete, membres]), vue, petite


def ecrire_la_planche(chemin, vue, photo, accroches):
    moities = []
    for image, points in ((vue, accroches[:, :2]), (photo, accroches[:, 2:])):
        marquee = image.copy()
        for x, y in points.astype(int):
            marquee[max(0, y - 1):y + 2, max(0, x - 1):x + 2] = (1.0, 0.0, 0.0)
        moities.append(marquee)
    planche = np.concatenate(moities, axis=1)
    image = bpy.data.images.new(chemin.stem, planche.shape[1], planche.shape[0])
    image.pixels.foreach_set(np.dstack([planche, np.ones(planche.shape[:2])])[::-1].astype(np.float32).ravel())
    image.filepath_raw, image.file_format = str(chemin), "PNG"
    image.save()


def main():
    debut = time.time()
    brut, pose, *lacet = sys.argv[sys.argv.index("--") + 1:]
    lacets = LACETS | ({"face": float(lacet[0])} if lacet else {})
    chemin = POSES / f"{pose}.reperes.json"
    reperes = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    volume = Volume(brut, reperes)
    PLANCHES.mkdir(parents=True, exist_ok=True)
    cameras, accroches = {}, {}
    for nom, attendu in lacets.items():
        photo = lire(bpy.data.images.load(str(POSES / f"{pose}.{nom}.jpg")))[::-1, :, :3]
        reglages, ecart = Calage(volume, photo, attendu).camera()
        trouvees, vue, petite = accrocher(volume, photo, reglages)
        ecrire_la_planche(PLANCHES / f"{pose}.{nom}.png", vue, petite, trouvees)
        cameras[nom] = reglages.tolist()
        accroches[nom] = (trouvees * REDUCTION_DES_ACCROCHES + REDUCTION_DES_ACCROCHES / 2).round(1).tolist()
        if nom == "face" and not {"bois", "barbe_grise"} & set(reperes):
            calage = CalageDuVisage(volume, photo, reglages)
            du_visage, ecart_du_visage = calage.camera()
            trouvees_au_visage, vue, petite = accrocher(volume, photo, du_visage)
            trouvees_au_visage = trouvees_au_visage[trouvees_au_visage[:, 1] < calage.sous_la_barbe * REDUCTION_DU_VISAGE / REDUCTION_DES_ACCROCHES]
            ecrire_la_planche(PLANCHES / f"{pose}.visage.png", vue, petite, trouvees_au_visage)
            cameras["visage"] = du_visage.tolist()
            accroches["visage"] = (trouvees_au_visage * REDUCTION_DES_ACCROCHES + REDUCTION_DES_ACCROCHES / 2).round(1).tolist()
            print(f"  visage : lacet {np.degrees(du_visage[0]):.1f}°, tangage {np.degrees(du_visage[1]):.1f}°, écart {ecart_du_visage:.4f}, {len(trouvees_au_visage)} accroches")
        print(f"  {nom} : lacet {np.degrees(reglages[0]):.1f}°, écart {ecart:.4f}, {len(trouvees)} accroches", flush=True)
    chemin.write_text(json.dumps(reperes | {"cameras": cameras, "accroches": accroches}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{pose} : calée en {time.time() - debut:.0f} s")


if __name__ == "__main__":
    main()
