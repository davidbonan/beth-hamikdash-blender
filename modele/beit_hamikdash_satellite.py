"""Tire du ciel ce qu'OpenStreetMap ne dit pas du pays : ses couleurs, ses arbres, et ce qu'on en voit jusqu'à l'horizon.

    $BLENDER -b --python-exit-code 1 -P modele/beit_hamikdash_satellite.py       # numpy de Blender, cwebp sur le PATH, ~1 min la première fois

- `pays/teintes.npy` : la couleur du sol nu, sans les maisons ni les chaussées, sur l'étendue de `relief.f32` ; albédo × 255, nord en haut.
- `pays/arbres_releves.npy` : chaque arbre vu du ciel — est et nord en mètres du rocher, hauteur, rayon du houppier.
- `visite/lointain.bin` et `visite/matieres/lointain.webp` : le pays au-delà du relief, jusqu'à 60 km — désert de Judée,
  mer Morte, monts de Moab. Une ligne par anneau, du bord du relief à l'horizon ; une colonne par azimut, de l'est vers le nord.

Données : Copernicus Sentinel-2 modifiées, 2025 ; hauteur des arbres, Meta et World Resources Institute (CC BY 4.0) ; relief, Mapzen Terrain Tiles.
"""
import array
import gzip
import json
import math
import pathlib
import subprocess
import sys

import numpy as np

MODELE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(MODELE))
from beit_hamikdash_pays import DEMI_COTE, PAS_RELIEF, ROCHER, geo  # noqa: E402
from imagerie import ImageDistante, descendre  # noqa: E402

PAYS, VISITE = MODELE / "pays", MODELE.parent / "visite"
# Un seul passage du satellite, sans un nuage : d'une tuile à l'autre la couleur ne saute pas.
JOUR, SATELLITE = "20251016", "S2C"
SCENES = {"YA": ("S", 699960, 3600000), "XA": ("S", 600000, 3600000), "YV": ("R", 699960, 3500040), "XV": ("R", 600000, 3500040)}
REFLECTANCE = 0.3558             # ce que vaut le blanc d'une image TCI
CALCAIRE = (1.72, 1.36)          # rouge et vert rapportés au bleu, juste avant la saturation
SOLEIL_DU_PASSAGE = (math.radians(47), math.radians(157))    # hauteur et azimut, à 8 h 20 TU
CANOPEE = "https://dataforgood-fb-data.s3.amazonaws.com/forests/v1/alsgedi_global_v6_float/chm/122130010.tif"
COTE_CANOPEE, ZOOM_CANOPEE = 65536, 9
HAUTEUR_D_UN_ARBRE = 2           # m : au-dessous, un buisson ou du bruit

HORIZON = 60000                  # m
AZIMUTS, ANNEAUX = 1024, 56
COURBURE = 0.87 / (2 * 6371000)  # la terre ronde, moins ce que l'air redresse
TEINTES_DU_LOINTAIN = (2048, 512)


# --- Projections ------------------------------------------------------------

def utm(lat, lon, meridien=33.0):
    """Est et nord dans le fuseau 36, à quelques centimètres (développement de Krüger)."""
    a, f = 6378137.0, 1 / 298.257223563
    n = f / (2 - f)
    grand = a / (1 + n) * (1 + n * n / 4 + n ** 4 / 64)
    alphas = (n / 2 - 2 * n * n / 3 + 5 * n ** 3 / 16, 13 * n * n / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240)
    phi, ecart = np.radians(lat), np.radians(np.asarray(lon) - meridien)
    e = 2 * math.sqrt(n) / (1 + n)
    t = np.sinh(np.arctanh(np.sin(phi)) - e * np.arctanh(e * np.sin(phi)))
    xi, eta = np.arctan2(t, np.cos(ecart)), np.arctanh(np.sin(ecart) / np.sqrt(1 + t * t))
    est = eta + sum(k * np.cos(2 * j * xi) * np.sinh(2 * j * eta) for j, k in enumerate(alphas, 1))
    nord = xi + sum(k * np.sin(2 * j * xi) * np.cosh(2 * j * eta) for j, k in enumerate(alphas, 1))
    return 500000 + 0.9996 * grand * est, 0.9996 * grand * nord


def mercator(lat, lon, cote):
    """Pixels dans le monde entier, large de `cote` pixels."""
    y = (1 - np.arcsinh(np.tan(np.radians(lat))) / math.pi) / 2
    return (np.asarray(lon) + 180) / 360 * cote, y * cote


def geo_au_loin(est, nord):
    """À soixante kilomètres le plan local de beit_hamikdash_pays.py s'écarterait de cent mètres : un grand cercle."""
    distance, cap = np.hypot(est, nord) / 6371000, np.arctan2(est, nord)
    lat0 = math.radians(ROCHER[0])
    lat = np.arcsin(math.sin(lat0) * np.cos(distance) + math.cos(lat0) * np.sin(distance) * np.cos(cap))
    lon = np.arctan2(np.sin(cap) * np.sin(distance) * math.cos(lat0), np.cos(distance) - math.sin(lat0) * np.sin(lat))
    return np.degrees(lat), ROCHER[1] + np.degrees(lon)


def interpoler(image, x, y):
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    x0, y0 = np.clip(x0, 0, image.shape[1] - 2), np.clip(y0, 0, image.shape[0] - 2)
    u, v = np.clip(x - x0, 0, 1), np.clip(y - y0, 0, 1)
    if image.ndim == 3:
        u, v = u[..., None], v[..., None]
    haut = image[y0, x0] * (1 - u) + image[y0, x0 + 1] * u
    return haut * (1 - v) + (image[y0 + 1, x0] * (1 - u) + image[y0 + 1, x0 + 1] * u) * v


# --- Couleurs ---------------------------------------------------------------

def scene(carre):
    bande = SCENES[carre][0]
    nom = f"{SATELLITE}_36{bande}{carre}_{JOUR}_0_L2A"
    return ImageDistante(f"https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/36/{bande}/{carre}/"
                         f"{JOUR[:4]}/{int(JOUR[4:6])}/{nom}/TCI.tif")


def couleurs(est, nord, niveau):
    """L'albédo aux points donnés, en UTM ; −1 là où aucune scène ne porte."""
    sortie = np.full((*est.shape, 3), -1.0)
    pas = 10 * 2 ** niveau
    for carre, (_, x0, y0) in SCENES.items():
        x, y = (est - x0) / pas - 0.5, (y0 - nord) / pas - 0.5
        cote = 109800 / pas
        dedans = (x >= 0) & (x < cote - 1) & (y >= 0) & (y < cote - 1) & (sortie[..., 0] < 0)
        if not dedans.any():
            continue
        x, y = x[dedans], y[dedans]
        cadre = (int(x.min()), int(y.min()), int(x.max()) + 3, int(y.max()) + 3)
        image = scene(carre).fenetre(niveau, *cadre).astype(np.float32)
        lus = interpoler(image, x - cadre[0], y - cadre[1])
        connus = lus.sum(axis=1) >= 3
        sortie[dedans] = np.where(connus[:, None], sans_ecretage(lus) * REFLECTANCE / 255, -1)
    return sortie


def sans_ecretage(image):
    """La roche claire du désert sature le rouge puis le vert : ils se retrouvent par le bleu, au ton du calcaire voisin qui ne sature pas."""
    rouge, vert, bleu = image.T
    sature = np.clip((rouge - 215) / 35, 0, 1)
    return np.stack([rouge + sature * np.maximum(CALCAIRE[0] * bleu - rouge, 0), vert + sature * np.maximum(CALCAIRE[1] * bleu - vert, 0), bleu], axis=1)


def sans_l_ombre_du_relief(albedo, pente_est, pente_nord):
    """La photo porte déjà le soleil d'octobre sur chaque versant : la visite y poserait le sien par-dessus."""
    hauteur, azimut = SOLEIL_DU_PASSAGE
    vers = (math.cos(hauteur) * math.sin(azimut), math.cos(hauteur) * math.cos(azimut), math.sin(hauteur))
    incidence = (vers[2] - pente_est * vers[0] - pente_nord * vers[1]) / np.sqrt(1 + pente_est ** 2 + pente_nord ** 2)
    return albedo / np.clip(incidence / vers[2], 0.55, 1.5)[..., None]


def flouter(carte, rayon):
    portee = math.ceil(3 * rayon)
    noyau = np.exp(-0.5 * (np.arange(-portee, portee + 1) / rayon) ** 2)
    noyau /= noyau.sum()
    for axe in (0, 1):
        carte = np.apply_along_axis(lambda ligne: np.convolve(ligne, noyau, mode="same"), axe, carte)
    return carte


def part_batie(cote):
    """Ce que maisons et chaussées couvrent de chaque pixel."""
    from beit_hamikdash_sol_de_la_ville import COTE, PORTEE, approcher, emplir
    batiments, rues = (json.loads((PAYS / f"{nom}.json").read_text()) for nom in ("batiments", "rues"))
    bati, chaussee = np.zeros((COTE, COTE), bool), np.full((COTE, COTE), PORTEE)
    for b in batiments:
        emplir(bati, b["anneau"])
    for largeur, trace in rues["chaussees"]:
        approcher(chaussee, trace, largeur / 2)
    pris = (bati | (chaussee < 0)).astype(np.float64)
    bords = np.linspace(0, COTE, cote + 1).astype(int)
    return np.add.reduceat(np.add.reduceat(pris, bords[:-1], axis=0), bords[:-1], axis=1) / np.outer(np.diff(bords), np.diff(bords))


def teintes_du_sol():
    """Un pixel de satellite sur une maison n'est pas du sol : le sol sous les maisons prend la couleur de celui d'alentour."""
    cote = 2 * DEMI_COTE // PAS_RELIEF
    axe = (np.arange(cote) + 0.5) * PAS_RELIEF - DEMI_COTE
    est, nord = np.meshgrid(axe, -axe)
    lat, lon = geo(est, nord)
    relief = np.frombuffer((PAYS / "relief.f32").read_bytes(), "<f4").reshape(cote + 1, cote + 1)[::-1]
    pente_est = (relief[:-1, 1:] - relief[:-1, :-1] + relief[1:, 1:] - relief[1:, :-1]) / (2 * PAS_RELIEF)
    pente_nord = (relief[:-1, :-1] - relief[1:, :-1] + relief[:-1, 1:] - relief[1:, 1:]) / (2 * PAS_RELIEF)
    albedo = sans_l_ombre_du_relief(couleurs(*utm(lat, lon), 0), pente_est, pente_nord)
    nu = np.clip(1 - flouter(part_batie(cote), 0.8) / 0.22, 0, 1) ** 2
    sortie, manque = np.zeros_like(albedo), np.ones((cote, cote))
    for rayon in (0.6, 1.5, 4, 12, 40):
        poids = flouter(nu, rayon)
        proche = np.stack([flouter(albedo[..., c] * nu, rayon) for c in range(3)], axis=2) / np.maximum(poids, 1e-6)[..., None]
        part = manque * np.clip(poids / 0.25, 0, 1)
        sortie += proche * part[..., None]
        manque -= part
    sortie += proche * manque[..., None]
    np.save(PAYS / "teintes.npy", np.clip(np.round(sortie * 255), 0, 255).astype(np.uint8))
    print("teintes", (sortie.mean(axis=(0, 1))).round(3), "nu", round(float((nu > 0.5).mean()), 2))


# --- Arbres -----------------------------------------------------------------

def maximum_glissant(carte, rayon):
    sortie = carte
    for axe in (0, 1):
        fenetre = np.lib.stride_tricks.sliding_window_view(np.pad(sortie, [(rayon, rayon) if a == axe else (0, 0) for a in (0, 1)]), 2 * rayon + 1, axis=axe)
        sortie = fenetre.max(axis=-1)
    return sortie


def arbres():
    """Le sommet de chaque houppier : là où la canopée est la plus haute à la ronde, d'autant plus loin qu'elle est haute."""
    monde = COTE_CANOPEE * 2 ** ZOOM_CANOPEE
    xr, yr = mercator(*ROCHER, monde)
    x0, y0 = int(xr // COTE_CANOPEE) * COTE_CANOPEE, int(yr // COTE_CANOPEE) * COTE_CANOPEE
    metre = 2 * math.pi * 6378137 / monde * math.cos(math.radians(ROCHER[0]))
    portee = int(DEMI_COTE / metre) + 2
    cx, cy = int(xr - x0), int(yr - y0)
    brute = ImageDistante(CANOPEE).fenetre(0, cx - portee, cy - portee, cx + portee, cy + portee)[..., 0]
    fine = flouter(brute.astype(np.float64), 0.9)
    sommets = np.zeros(brute.shape, bool)
    for bas, haut, rayon in ((HAUTEUR_D_UN_ARBRE, 5, 2), (5, 9, 3), (9, 99, 4)):
        voisins = maximum_glissant(fine, rayon)
        sommets |= (fine >= voisins) & (voisins >= bas) & (voisins < haut)
    lignes, colonnes = np.nonzero(sommets)
    couvert = flouter((brute >= HAUTEUR_D_UN_ARBRE).astype(np.float64), 2.5)[lignes, colonnes]
    est = (colonnes + cx - portee + x0 + 0.5 - xr) * metre
    nord = -(lignes + cy - portee + y0 + 0.5 - yr) * metre
    releve = np.stack([est, nord, fine[lignes, colonnes], couvert], axis=1).astype(np.float32)
    releve = releve[(np.abs(releve[:, :2]) < DEMI_COTE).all(axis=1)]
    np.save(PAYS / "arbres_releves.npy", releve)
    print(len(releve), "arbres vus du ciel, hauteur", np.percentile(releve[:, 2], [10, 50, 90]).round(1))


# --- Lointain ---------------------------------------------------------------

def altitudes(lat, lon, zoom):
    """Le relief des tuiles terrarium aux points donnés."""
    x, y = mercator(lat, lon, 256 * 2 ** zoom)
    x, y = x - 0.5, y - 0.5
    tx0, ty0, tx1, ty1 = (int(v) // 256 for v in (x.min(), y.min(), x.max() + 1, y.max() + 1))
    carte = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256))
    utiles = {(a, b) for a, b in zip((x // 256).astype(int).ravel(), (y // 256).astype(int).ravel())}
    utiles |= {(a + i, b + j) for a, b in utiles for i in (0, 1) for j in (0, 1) if a + i <= tx1 and b + j <= ty1}
    for tx, ty in utiles:
        png = descendre(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{tx}/{ty}.png")
        rgb = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             input=png, capture_output=True, check=True).stdout
        p = np.frombuffer(rgb, np.uint8).reshape(256, 256, 3).astype(np.float64)
        carte[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = p[..., 0] * 256 + p[..., 1] + p[..., 2] / 256 - 32768
    return interpoler(carte, x - tx0 * 256, y - ty0 * 256)


def anneaux(azimuts, rangs):
    """Est et nord : du carré du relief au cercle de l'horizon, chaque anneau plus large que le précédent. `rangs` va de 0 à 1."""
    c, s = np.cos(azimuts), np.sin(azimuts)
    bord = DEMI_COTE / np.maximum(np.abs(c), np.abs(s))
    rayon = bord * (HORIZON / bord) ** rangs[:, None]
    return rayon * c, rayon * s


def lointain():
    # Quatre mesures par maille en chaque sens : une crête entre deux nœuds manquait à l'horizon.
    fin = 4
    azimuts = 2 * math.pi * np.arange(AZIMUTS * fin) / (AZIMUTS * fin)
    rangs = np.arange((ANNEAUX - 1) * fin + 1) / ((ANNEAUX - 1) * fin)
    est, nord = anneaux(azimuts, rangs)
    lat, lon = geo_au_loin(est, nord)
    distance = np.hypot(est, nord)
    pres = distance < 14000
    z = np.where(pres, altitudes(lat, lon, 12) if pres.all() else 0, 0.0)
    premiers = int(pres.any(axis=1).sum())
    z[:premiers] = altitudes(lat[:premiers], lon[:premiers], 12)
    z[premiers:] = altitudes(lat[premiers:], lon[premiers:], 10)
    # Près du bord, la nappe rejoint celle du relief, tirée des mêmes tuiles ; au loin, chaque nœud garde la crête de sa maille.
    noeuds = np.empty((ANNEAUX, AZIMUTS))
    for k in range(ANNEAUX):
        a, b = max(k * fin - fin // 2, 0), min(k * fin + fin // 2 + 1, z.shape[0])
        autour = np.stack([np.roll(z[a:b], -d, axis=1)[:, ::fin] for d in range(-(fin // 2), fin // 2 + 1)])
        crete, juste = autour.max(axis=(0, 1)), z[k * fin, ::fin]
        noeuds[k] = juste + (crete - juste) * 0.8 * min(k / 20, 1)
    r = anneaux(azimuts[::fin], rangs[::fin])
    ronde = noeuds - (r[0] ** 2 + r[1] ** 2) * COURBURE
    mots = np.round(ronde * 4).astype("<i2")
    entete = json.dumps({"azimuts": AZIMUTS, "anneaux": ANNEAUX, "bord": DEMI_COTE, "horizon": HORIZON, "pas": 0.25}).encode()
    entete += b" " * (-len(entete) % 4)
    ecarts = np.diff(mots, axis=1, prepend=np.int16(0)).astype("<i2")
    (VISITE / "lointain.bin").write_bytes(gzip.compress(len(entete).to_bytes(4, "little") + entete + ecarts.tobytes(), 9, mtime=0))
    peindre_le_lointain()
    print("lointain", int(ronde.min()), "à", int(ronde.max()), "m,", (VISITE / "lointain.bin").stat().st_size // 1000, "ko")


def peindre_le_lointain():
    largeur, hauteur = TEINTES_DU_LOINTAIN
    azimuts, rangs = 2 * math.pi * (np.arange(largeur) + 0.5) / largeur, (np.arange(hauteur) + 0.5) / hauteur
    est, nord = anneaux(azimuts, rangs)
    lat, lon = geo_au_loin(est, nord)
    ici = utm(lat, lon)
    albedo = np.empty((hauteur, largeur, 3))
    pas = np.hypot(est, nord)[:, 0] * 2 * math.pi / largeur
    for niveau, (bas, haut) in enumerate(((0, 20), (20, 40), (40, 80), (80, 1e9)), 1):
        lignes = (pas >= bas) & (pas < haut)
        if lignes.any():
            albedo[lignes] = couleurs(ici[0][lignes], ici[1][lignes], niveau)
    delta = 90.0
    zoom = 11
    pente = lambda de, dn: (altitudes(*geo_au_loin(est + de, nord + dn), zoom) - altitudes(*geo_au_loin(est - de, nord - dn), zoom)) / (2 * delta)
    vus = albedo[..., 0] >= 0
    albedo = np.where(vus[..., None], sans_l_ombre_du_relief(np.maximum(albedo, 0), pente(delta, 0), pente(0, delta)), 0)
    # Au-delà des scènes, la couleur du dernier versant connu dans le même azimut.
    for k in range(1, hauteur):
        albedo[k] = np.where(vus[k][:, None], albedo[k], albedo[k - 1])
    image = np.where(albedo <= 0.0031308, 12.92 * albedo, 1.055 * np.maximum(albedo, 1e-6) ** (1 / 2.4) - 0.055)
    ppm = VISITE / "matieres" / "lointain.ppm"
    ppm.write_bytes(b"P6\n%d %d\n255\n" % (largeur, hauteur) + np.clip(np.round(image * 255), 0, 255).astype(np.uint8).tobytes())
    subprocess.run(["cwebp", "-quiet", "-q", "88", "-m", "6", str(ppm), "-o", str(ppm.with_suffix(".webp"))], check=True)
    ppm.unlink()
    print("couleurs du lointain", albedo.mean(axis=(0, 1)).round(3), "connu", round(float(vus.mean()), 2),
          ppm.with_suffix(".webp").stat().st_size // 1000, "ko")


if __name__ == "__main__":
    demandes = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for nom, tache in (("teintes", teintes_du_sol), ("arbres", arbres), ("lointain", lointain)):
        if not demandes or f"--{nom}" in demandes:
            tache()
