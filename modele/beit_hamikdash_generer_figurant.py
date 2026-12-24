"""python3 modele/beit_hamikdash_generer_figurant.py <sorte>_<k> <âge MakeHuman> "<qui, sa tenue>" [--depuis <variante>] [--modele-seul]
python3 modele/beit_hamikdash_generer_figurant.py --tete <sorte>_<k> "<qui>" [--modele-seul]

Écrit modele/figurants/generes/<sorte>_<k>.png, .glb et .json : le portrait (Nano Banana Pro) puis son volume (Rodin 2.5,
20 000 triangles) sur fal.ai, environ 0,55 $. `--depuis` repart du portrait d'une autre variante, pour le même visage sous
une autre tenue. `--tete` : sa tête seule, en gros plan, dans generes/tetes/ : en pied, son visage n'a qu'une centaine
de texels de large.
"""
import json
import pathlib
import sys

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / ".claude" / "skills" / "fal-video"))
import fal_commun as F  # noqa: E402

DOSSIER = ICI / "figurants" / "generes"
TETES = DOSSIER / "tetes"
# Les bras écartés du corps : collés, Rodin les soude à la robe et la ceinture suit le coude.
CADRE = ("Full-body character reference photograph, standing straight in a strict A-pose: both arms held straight out and down "
         "at 40 degrees from the body, well clear of the torso and of any sash or mantle, palms facing down, fingers together, "
         "legs slightly apart, front view, barefoot. {qui} Plain light grey seamless studio background, soft even lighting, "
         "photorealistic, sharp focus, whole body visible from head to feet.")
DEPUIS = ("Same person, same face, same A-pose, same framing and background. Change only the clothing: {qui}")
# Peot, moustache pleine et front net : sans eux, le modèle rend un homme barbu à la calotte avec les marques d'un musulman pratiquant.
TETE = ("Tight head-and-neck studio reference photograph for 3D scanning: strict frontal view, camera at eye level, long lens; the head, the "
        "whole beard and the bare neck down to the collarbones fill the frame, nothing cropped. {qui} A Jewish man of Judea in the Second "
        "Temple period: peot, long curled sidelocks falling in front of both ears down to the jaw; a full, uncut beard with a full thick "
        "moustache covering the upper lip and joining the beard; clear smooth forehead, no mark or callus on it. On his head a soft cap of "
        "plain woven white linen, folded and wound like a low turban, no knitting, no lace, no embroidery. Neutral relaxed expression, mouth "
        "closed, eyes open looking straight ahead. Real skin with visible pores and fine wrinkles, individual beard hairs. Bare skin at the "
        "neck and collarbones, no garment. Flat shadowless even lighting, plain light grey seamless background, photorealistic, sharp focus.")
RODIN = {"TAPose": True, "geometry_file_format": "glb", "material": "PBR", "quality_mesh_option": "20K Triangle",
         "tier": "Gen-2.5-Medium", "texture_delight": True}


def portrait(qui, depuis, cle):
    image = {"aspect_ratio": "3:4", "num_images": 1, "output_format": "png"}
    if depuis:
        source = json.loads((DOSSIER / f"{depuis}.json").read_text())["portrait"]
        prompt = DEPUIS.format(qui=qui)
        r = F.genere("fal-ai/nano-banana-pro/edit", {"prompt": prompt, "image_urls": [source], **image}, cle)
    else:
        prompt = CADRE.format(qui=qui)
        r = F.genere("fal-ai/nano-banana-pro", {"prompt": prompt, **image}, cle)
    return prompt, r["images"][0]["url"]


def modeler(chemin, provenance, cle):
    r = F.genere("fal-ai/hyper3d/rodin/v2.5", {"image_urls": [provenance["portrait"]], **RODIN}, cle)
    provenance.update(rodin=RODIN, modele=r["model_mesh"]["url"])
    F.telecharge(provenance["modele"], str(chemin.with_suffix(".glb")))
    chemin.with_suffix(".json").write_text(json.dumps(provenance, ensure_ascii=False, indent=1))
    print(f"{chemin.stem} : {chemin.with_suffix('.glb')}")


def generer_la_tete(variante, qui, modele_seul, cle):
    TETES.mkdir(exist_ok=True)
    chemin = TETES / f"{variante}.json"
    if modele_seul:
        return modeler(chemin, json.loads(chemin.read_text()), cle)
    prompt = TETE.format(qui=qui)
    r = F.genere("fal-ai/nano-banana-pro", {"prompt": prompt, "aspect_ratio": "3:4", "resolution": "2K", "num_images": 1,
                                            "output_format": "png"}, cle)
    provenance = {"prompt": prompt, "portrait": r["images"][0]["url"]}
    F.telecharge(provenance["portrait"], str(chemin.with_suffix(".png")))
    chemin.write_text(json.dumps(provenance, ensure_ascii=False, indent=1))
    print(f"portrait : {chemin.with_suffix('.png')}")


def main():
    if sys.argv[1] == "--tete":
        return generer_la_tete(sys.argv[2], sys.argv[3], "--modele-seul" in sys.argv, F.cle_api())
    variante, age, qui, *options = sys.argv[1:]
    DOSSIER.mkdir(exist_ok=True)
    cle = F.cle_api()
    trace = DOSSIER / f"{variante}.json"
    if "--modele-seul" in options:
        provenance = json.loads(trace.read_text())
    else:
        depuis = options[options.index("--depuis") + 1] if "--depuis" in options else None
        prompt, url = portrait(qui, depuis, cle)
        provenance = {"age": float(age), "prompt": prompt, "portrait": url}
        F.telecharge(url, str(DOSSIER / f"{variante}.png"))
        trace.write_text(json.dumps(provenance, ensure_ascii=False, indent=1))
    modeler(trace, provenance, cle)


if __name__ == "__main__":
    main()
