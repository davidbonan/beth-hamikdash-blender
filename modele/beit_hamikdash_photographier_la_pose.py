"""python3 modele/beit_hamikdash_photographier_la_pose.py <face|dos|volume|rechauffer> <pose> [<pose> …]

Les trois générations fal.ai d'un figurant pris en pose, à regarder l'une après l'autre : sa photo de face (Nano Banana Pro,
~0,15 $), la même scène de dos (~0,15 $), puis son volume (Rodin 2.5, 0,40 $). Écrit modele/figurants/poses/<pose>.{face,dos}.jpg,
render/realisme/poses_brutes/<pose>.glb, et dans <pose>.json d'où vient chacun. Ensuite : beit_hamikdash_caler_la_pose.py.

`rechauffer`, sans frais : un lin aussi neutre que le fond du studio, dont le calage ne retrouve plus la silhouette, prend la teinte de celui des Léviim.
"""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI.parent / ".claude" / "skills" / "fal-video"))
import fal_commun as F  # noqa: E402

POSES = ICI / "figurants" / "poses"
BRUTS = ICI.parent / "render" / "realisme" / "poses_brutes"
# Son studio, son cadre et son lin valent pour tous : chaque photo en repart.
MODELE_DE_PRISE = POSES / "levi_kinnor.face.jpg"

STUDIO = ("Same studio, same framing, same light, same plain light grey background as the reference photograph. But a DIFFERENT person, "
          "a different face and a different pose. {qui} {tenue} {geste} Standing upright and barefoot, both feet flat on the floor, seen "
          "slightly from his right. Whole body from the top of the head covering to the toes visible with margin. No text, no engraving, "
          "no carving anywhere. Real skin with visible pores, individual hairs. Photorealistic, extremely sharp.")
DOS = ("The exact same person in the exact same frozen pose at the same instant, photographed from directly behind him (camera rotated 180 "
       "degrees around him), same height, same distance, same scale, whole body from head covering to heels. We see {dos}, heels of bare "
       "feet. Same soft light, plain uniform light grey background, photorealistic, extremely sharp.")
RODIN = {"tier": "Gen-2.5-Extreme-High", "is_micro": True, "quality_mesh_option": "500K Triangle", "texture_mode": "high",
         "hd_texture": True, "texture_delight": True, "material": "PBR", "geometry_file_format": "glb"}

# Peot, barbe et moustache pleines, front net : sans eux, le modèle rend un homme barbu à la calotte.
VISAGE_JUIF = ("a full uncut beard with a full thick moustache joining it, long curled sidelocks (peot) falling in front of both ears down "
               "to the jaw, clear smooth forehead without any mark")
LIN_DU_LEVI = ("He wears the same garment as in the reference: an ankle-length tunic of natural white handwoven linen with long sleeves to "
               "the wrists, no belt, and the same wound white linen cap.")
DOS_DU_LEVI = ("the back of the wound linen cap, hair at the nape, the back of the plain linen tunic with natural folds falling to just "
               "above the ankles")
KINNOR = ("a small wooden kinnor (ancient Judean lyre: rounded shallow sound box at the bottom, two curved arms, one straight plain crossbar "
          "on top). The lyre has NO strings: the space between its arms is open and empty.")


class Prise(NamedTuple):
    qui: str
    geste: str
    dos: str
    volume: str
    tenue: str = LIN_DU_LEVI


PRISES = {
    "levi_kinnor_ancien": Prise(
        f"A Jewish Levite musician of the Second Temple period, about sixty-five, lean face, light olive skin, {VISAGE_JUIF}; beard and "
        "sidelocks grey turning white.",
        f"He plays {KINNOR} It rests upright against his left hip and ribs, its arms rising in front of his left shoulder; his left hand "
        "grips the outer arm from behind, his right hand is in front of the instrument, fingers relaxed and curved in the act of plucking. "
        "His head is level, eyes open looking straight ahead, mouth slightly open, singing.",
        f"{DOS_DU_LEVI}, both elbows bent forward, the lyre mostly hidden by his body",
        "An old bearded Levite in an ankle-length linen tunic and wound linen cap, standing barefoot, playing a small wooden lyre with an "
        "open unstrung frame"),
    "levi_kinnor_jeune": Prise(
        f"A Jewish Levite musician of the Second Temple period, about twenty-eight, slim, light olive skin, brown eyes, {VISAGE_JUIF}; beard "
        "and sidelocks black, the beard shorter.",
        f"He plays {KINNOR} He holds it higher, against his chest and tilted forward away from him; his left hand supports the outer arm, his "
        "right hand is in front of the instrument, thumb and fingers spread in the act of plucking. His head is raised a little, eyes open "
        "looking ahead, mouth closed, intent.",
        f"{DOS_DU_LEVI}, both elbows bent forward, the lyre mostly hidden by his body",
        "A young bearded Levite in an ankle-length linen tunic and wound linen cap, standing barefoot, playing a small wooden lyre with an "
        "open unstrung frame"),
    # « הִיא נֶבֶל הִיא כִינּוֹר, נִימִין יְתֵירוֹת בֵּין זֶה לָזֶה … עוֹר שֶׁאֵינוֹ עָבוּד » (Yerushalmi Soucca 5:6).
    "levi_nevel": Prise(
        f"A Jewish Levite musician of the Second Temple period, about fifty-five, heavy-set and stout with a round belly, full round cheeks, "
        f"short wide nose, thick bushy eyebrows, fair skin, {VISAGE_JUIF}; the beard very long and wide, spread over his chest, salt and pepper, "
        "the sidelocks brown turning grey.",
        "The small lyre is gone. He plays a much BIGGER instrument, a nevel (ancient Judean great lyre), 90 centimetres tall, as tall as his "
        "whole torso: a big deep rounded wooden sound box, 40 centimetres wide, resting on his left hip, its front covered with a stretched "
        "cream-coloured rawhide skin; two long thick curved wooden arms rising beside his left shoulder; one long straight plain crossbar at "
        "the height of the top of his head. It has NO strings: the wide space between its arms is open and empty. His left arm goes behind "
        "it, the left hand gripping the outer arm at shoulder height; his right hand is in front of the open space at chest height, fingers "
        "curved in the act of plucking. His face is turned to the camera, eyes open looking ahead, mouth closed, a gentle expression.",
        f"{DOS_DU_LEVI}, both elbows bent forward, the large lyre partly hidden by his body",
        "A bearded Levite in an ankle-length linen tunic and wound linen cap, standing barefoot, playing a large wooden lyre with a rawhide "
        "sound box and an open unstrung frame"),
    "levi_garde": Prise(
        f"A Jewish Levite gatekeeper of the Second Temple in Jerusalem, about thirty-five, tall and strong, light olive skin, {VISAGE_JUIF}; "
        "beard and sidelocks dark brown.",
        "He stands guard, attentive and dignified, holding nothing: his right hand closed around his left wrist in front of his belt line, "
        "elbows slightly away from the body, back straight, shoulders open, head level, eyes open looking straight ahead, mouth closed.",
        f"{DOS_DU_LEVI}, both elbows slightly bent, his hands hidden in front of him",
        "A bearded Levite guard in an ankle-length linen tunic and wound linen cap, standing barefoot, his right hand closed around his left "
        "wrist in front of him"),
    # « וְרָאשֵׁיהֶן מִבֵּין רַגְלֵי הַלְוִיִּם » (Arakhin 2:6) : ils chantent, sans instrument.
    "levi_enfant": Prise(
        "A Jewish Levite boy of the Second Temple period in Jerusalem, about ten years old, child proportions, light olive skin, brown eyes, "
        "smooth beardless cheeks, dark brown hair, curled sidelocks (peot) falling in front of both ears.",
        "He sings in the Temple choir, holding nothing: hands joined in front of his belly, right hand resting on the left, elbows slightly "
        "away from the body, head raised a little, eyes open looking up ahead, mouth open singing. He fills the frame as the man of the "
        "reference does.",
        f"{DOS_DU_LEVI}, both elbows bent, his hands hidden in front of him",
        "A ten-year-old boy in an ankle-length linen tunic and wound linen cap, standing barefoot, singing, hands joined in front of him"),
    # La main droite seule : « אֵין עֲבוֹדָה אֶלָּא בְּיָמִין » (Rambam Biat HaMikdash 5:18). L'avnet à hauteur du coude, tour sur tour (Rambam Klei HaMikdash
    # 10:1), la coiffe « כְּכוֹבַע » (8:2).
    "cohen_zerika": Prise(
        f"A Jewish priest (kohen) serving in the Second Temple in Jerusalem, about sixty, dignified, light olive skin, {VISAGE_JUIF}; beard "
        "and sidelocks grey.",
        "He is about to dash the contents of a bowl against the altar: his right arm reaches forward at chest height, elbow slightly bent, his "
        "right hand alone holding from below a plain polished gold bowl, 20 centimetres wide, hemispherical with a pointed base, tilted a "
        "little forward, its inside in shadow; his left arm hangs down naturally, slightly away from his body, hand empty and relaxed. His "
        "left foot is half a step forward. He looks at the place in front of him, focused, mouth closed.",
        "the back of the wound white linen priestly hat, grey hair at the nape, the back of the white linen tunic with natural folds, the "
        "striped sash wound around his body at elbow height, his right arm reaching forward and mostly hidden, his left arm hanging",
        "A bearded priest in an ankle-length white linen tunic with a striped sash wound around the body at elbow height and a tall wound "
        "linen hat, standing barefoot, his right hand holding a gold bowl out in front of him, his left arm hanging",
        "He wears an ankle-length close-fitting tunic of fine white woven linen with long sleeves to the wrists; around his body at elbow "
        "height, just under the chest, a woven sash six centimetres wide wound many times layer over layer, in narrow stripes of sky blue, "
        "purple, crimson and white, tied in front, its two ends hanging to the knees; on his head a close-fitting white linen hat, a "
        "narrow band of linen wound neatly round and round into a small rounded cone, no wider than his head and only 15 centimetres high. No other ornament."),
}


def consigner(pose, **provenance):
    chemin = POSES / f"{pose}.json"
    connue = json.loads(chemin.read_text(encoding="utf-8")) if chemin.exists() else {}
    chemin.write_text(json.dumps(connue | provenance, ensure_ascii=False, indent=1), encoding="utf-8")


def retoucher(pose, vue, prompt, depuis, cle):
    r = F.genere("fal-ai/nano-banana-pro/edit", {"prompt": prompt, "image_urls": [depuis], "aspect_ratio": "3:4", "resolution": "2K",
                                                 "num_images": 1, "output_format": "png"}, cle)
    url = r["images"][0]["url"]
    brute = BRUTS / f"{pose}.{vue}.png"
    F.telecharge(url, str(brute))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(brute), "-q:v", "2", str(POSES / f"{pose}.{vue}.jpg")], check=True)
    consigner(pose, **{vue: {"prompt": prompt, "url": url}})


def photographier_de_face(pose, cle):
    prise = PRISES[pose]
    prompt = STUDIO.format(qui=prise.qui, tenue=prise.tenue, geste=prise.geste)
    retoucher(pose, "face", prompt, F.televerse(str(MODELE_DE_PRISE), cle), cle)


def photographier_de_dos(pose, cle):
    face = json.loads((POSES / f"{pose}.json").read_text(encoding="utf-8"))["face"]["url"]
    retoucher(pose, "dos", DOS.format(dos=PRISES[pose].dos), face, cle)


def rechauffer(pose, _cle):
    for vue in ("face", "dos"):
        brute, masque = BRUTS / f"{pose}.{vue}.png", BRUTS / f"{pose}.{vue}.masque.png"
        subprocess.run(["swift", str(ICI / "beit_hamikdash_detourer.swift"), str(brute), str(masque)], check=True)
        teinte = "[0]format=gbrp,split[fond][corps];[corps]colorchannelmixer=rr=1.02:bb=0.94[chaud];[1]format=gbrp[masque];[fond][chaud][masque]maskedmerge"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(brute), "-i", str(masque), "-filter_complex", teinte, "-frames:v", "1", "-q:v", "2",
                        str(POSES / f"{pose}.{vue}.jpg")], check=True)
    consigner(pose, lin="réchauffé")


def modeler(pose, cle):
    provenance = json.loads((POSES / f"{pose}.json").read_text(encoding="utf-8"))
    reglages = RODIN | {"image_urls": [provenance["face"]["url"], provenance["dos"]["url"]], "prompt": PRISES[pose].volume}
    url = F.genere("fal-ai/hyper3d/rodin/v2.5", reglages, cle)["model_mesh"]["url"]
    F.telecharge(url, str(BRUTS / f"{pose}.glb"))
    consigner(pose, volume={"reglages": reglages, "url": url})


ETAPES = {"face": photographier_de_face, "dos": photographier_de_dos, "volume": modeler, "rechauffer": rechauffer}


def main():
    etape, *poses = sys.argv[1:]
    if inconnues := set(poses) - set(PRISES):
        raise SystemExit(f"poses sans prise : {', '.join(sorted(inconnues))}")
    F.DELAI_MAX = 2700
    BRUTS.mkdir(parents=True, exist_ok=True)
    cle = F.cle_api()
    with ThreadPoolExecutor(len(poses)) as ensemble:
        suivies = {pose: ensemble.submit(ETAPES[etape], pose, cle) for pose in poses}
    for pose, suivie in suivies.items():
        print(f"{pose} : {'échec — ' + repr(suivie.exception()) if suivie.exception() else etape + ' prête'}")


if __name__ == "__main__":
    main()
