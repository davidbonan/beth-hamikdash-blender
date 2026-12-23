"""$BLENDER -b --factory-startup -P .claude/skills/realisme/mesurer.py -- <dossier> [<dossier> …] [--suffixe __variante]

La clarté des captures du banc, image entière et par zone (`zones` de modele/cadrages.json) : L* p5, médiane, p95,
part écrêtée, contraste local (écart type de L* sur des fenêtres de 8 × 8 d'une grille au quart). Écrit clarte.json
dans chaque dossier et imprime un tableau par cadrage, dossier contre dossier. Le Python de Blender, pour numpy.
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

RACINE = pathlib.Path(__file__).resolve().parents[3]
CADRAGES = json.loads((RACINE / "modele" / "cadrages.json").read_text())["cadrages"]
LARGEUR_MESUREE = 1280


def lire(chemin):
    sonde = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(chemin)],
                           capture_output=True, text=True, check=True).stdout
    l, h = map(int, sonde.strip().split(","))
    if l != LARGEUR_MESUREE:
        l, h = LARGEUR_MESUREE, round(h * LARGEUR_MESUREE / l)
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", str(chemin), "-vf", f"scale={l}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          capture_output=True, check=True).stdout
    return np.frombuffer(brut, np.uint8).reshape(h, l, 3).astype(float) / 255


def clarte(srgb):
    lineaire = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    return 116 * np.cbrt(np.maximum(lineaire @ np.array([0.2126, 0.7152, 0.0722]), 0.008856)) - 16


def chiffres(srgb, L):
    grille = L[::4, ::4]
    local = np.std(sliding_window_view(grille, (8, 8)), axis=(-1, -2)).mean() if min(grille.shape) >= 8 else float(np.std(L))
    p5, p50, p95 = np.percentile(L, [5, 50, 95])
    return {"p5": round(p5, 1), "mediane": round(p50, 1), "p95": round(p95, 1),
            "ecrete": round(100 * float((srgb.max(-1) >= 0.98).mean()), 1), "contraste_local": round(float(local), 1)}


def mesurer(image, zones):
    srgb = lire(image)
    L = clarte(srgb)
    h, l = L.shape
    tranche = lambda x0, y0, x1, y1: (slice(round(y0 * h), round(y1 * h)), slice(round(x0 * l), round(x1 * l)))
    return {"image": chiffres(srgb, L), **{nom: chiffres(srgb[tranche(*z)], L[tranche(*z)]) for nom, z in zones.items()}}


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:]
    suffixe = ""
    if "--suffixe" in arguments:
        i = arguments.index("--suffixe")
        suffixe = arguments[i + 1]
        del arguments[i:i + 2]
    dossiers = [pathlib.Path(a) for a in arguments]
    releves = {}
    for dossier in dossiers:
        releves[dossier] = {c["id"]: mesurer(dossier / f"{c['id']}{suffixe}.png", c.get("zones", {}))
                            for c in CADRAGES if (dossier / f"{c['id']}{suffixe}.png").exists()}
        (dossier / f"clarte{suffixe}.json").write_text(json.dumps(releves[dossier], indent=1, ensure_ascii=False))
    for cadrage in CADRAGES:
        vus = [d for d in dossiers if cadrage["id"] in releves[d]]
        if not vus:
            continue
        print(f"\n{cadrage['id']} — L* p5 / médiane / p95 · contraste local")
        for zone in releves[vus[0]][cadrage["id"]]:
            cellules = [f"{releves[d][cadrage['id']][zone]['p5']:5.1f} {releves[d][cadrage['id']][zone]['mediane']:5.1f} "
                        f"{releves[d][cadrage['id']][zone]['p95']:5.1f} · {releves[d][cadrage['id']][zone]['contraste_local']:4.1f}" for d in vus]
            print(f"  {zone:18s} " + " | ".join(cellules))
    print("\ncolonnes : " + " | ".join(d.name for d in dossiers))


main()
