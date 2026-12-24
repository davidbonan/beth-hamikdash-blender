"""python3 modele/beit_hamikdash_photographier_la_pose.py <face|reprendre|corriger|dos|volume|rechauffer> <pose> [<pose> …]

Les trois générations fal.ai d'un figurant pris en pose, à regarder l'une après l'autre : sa photo de face (Nano Banana Pro,
~0,15 $), la même scène de dos (~0,15 $), puis son volume (Rodin 2.5, 0,40 $). Écrit modele/figurants/poses/<pose>.{face,dos}.jpg,
render/realisme/poses_brutes/<pose>.glb, et dans <pose>.json d'où vient chacun. Ensuite : beit_hamikdash_caler_la_pose.py.

`reprendre` (~0,15 $) garde l'homme et ses habits, et ne refait que son geste ; `corriger` (~0,15 $) ne refait que ce que dit sa correction.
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
MODELE_DE_PRISE = "levi_kinnor"

STUDIO = ("Same studio, same framing, same light, same plain light grey background as the reference photograph. But a DIFFERENT person, "
          "a different face and a different pose. {qui} {tenue} {geste} {pieds}, seen "
          "slightly from his right. Whole body from the top of the head covering to the toes visible with margin. No text, no engraving, "
          "no carving anywhere. Real skin with visible pores, individual hairs. Photorealistic, extremely sharp.")
DOS = ("The exact same person in the exact same frozen pose at the same instant, photographed from directly behind him (camera rotated 180 "
       "degrees around him), same height, same distance, same scale, whole body from head covering to heels. We see {dos}, heels of bare "
       "feet. Same soft light, plain uniform light grey background, photorealistic, extremely sharp.")
MEME_HOMME = ("Change the pose of the man in this photograph, completely. THE NEW POSE, to follow exactly, both arms and both hands: {geste} {pieds}, seen slightly from his "
              "right. HE STAYS the exact same man: same face, same eyes, same nose, same skin, same long pointed brown beard with silver at the chin, same moustache, same curled "
              "sidelocks, same height. {tenue} Same studio, same framing, same light, same plain light grey background. Whole body from the top of the head covering to the "
              "toes visible with margin. No other object, no animal, no other person. No text, no letters, no engraving anywhere. Real skin with visible pores, individual "
              "hairs. Photorealistic, extremely sharp.")
REPRISE = ("The exact same person as in the photograph, same face, same beard and sidelocks, same garments, same studio, same framing, same light, same "
           "plain light grey background. Only the pose changes, completely: {geste} {pieds}. Whole body from the top of the head covering to the toes visible "
           "with margin. Photorealistic, extremely sharp.")
CORRECTION = ("Edit this photograph. Keep the same studio, same framing, same camera, same light, same plain light grey background, same standing pose, same "
              "sleeveless blue robe, same bells and pomegranates, same white tunic, same bare feet. Change ONLY the following. {correction} No text, no letters, no "
              "engraving anywhere. Real skin with visible pores, individual hairs. Photorealistic, extremely sharp, whole body visible with margin.")
RODIN = {"tier": "Gen-2.5-Extreme-High", "is_micro": True, "quality_mesh_option": "500K Triangle", "texture_mode": "high",
         "hd_texture": True, "texture_delight": True, "material": "PBR", "geometry_file_format": "glb"}

# Peot, barbe et moustache pleines, front net : sans eux, le modèle rend un homme barbu à la calotte.
VISAGE_JUIF = ("a full uncut beard with a full thick moustache joining it, long curled sidelocks (peot) falling in front of both ears down "
               "to the jaw, clear smooth forehead without any mark")
VISAGE_DU_COHEN_GADOL = ("long narrow face, high cheekbones, hollow cheeks, high forehead, long straight thin nose, deep-set grey-green eyes, thin arched eyebrows, fair "
                         "skin, long beard ending in a point, chestnut brown with two silver streaks at the chin, sidelocks chestnut brown")
LIN_DU_LEVI = ("He wears the same garment as in the reference: an ankle-length tunic of natural white handwoven linen with long sleeves to "
               "the wrists, no belt, and the same wound white linen cap.")
DOS_DU_LEVI = ("the back of the wound linen cap, hair at the nape, the back of the plain linen tunic with natural folds falling to just "
               "above the ankles")
KINNOR = ("a small wooden kinnor (ancient Judean lyre: rounded shallow sound box at the bottom, two curved arms, one straight plain crossbar "
          "on top). The lyre has NO strings: the space between its arms is open and empty.")


# Le lin, l'avnet et la coiffe du cohen de la zerika : tous les cohanim portent les mêmes.
HABITS_DU_COHEN = ("He wears exactly the same garments as the priest of the reference: the ankle-length close-fitting tunic of fine white woven linen "
                   "with long sleeves to the wrists; around his body at elbow height the same woven sash wound layer over layer, in narrow stripes "
                   "of sky blue, purple, crimson and white, tied in front, its two ends hanging to the knees; on his head a close-fitting white "
                   "linen hat, a narrow band of linen wound neatly round and round into a small rounded cone, 15 centimetres high. No pocket, "
                   "no slit, no other ornament. The gold bowl of the reference is gone.")
DOS_DU_COHEN = ("the back of the wound white linen priestly hat, hair at the nape, the back of the white linen tunic with natural folds, the "
                "striped sash wound around his body at elbow height")
COHEN_DEBOUT = "A bearded priest in an ankle-length white linen tunic with a striped sash wound around the body at elbow height and a wound linen hat"
DEBOUT = "Standing upright and barefoot, both feet flat on the floor"


# Les huit habits (Rambam Klei HaMikdash 8:4) : me'il sans manches (9:3), clochettes et grenades (9:4), 'hoshen (9:6), éphod, 'heshev et épaulettes
# (9:9-11), tsits d'une oreille à l'autre (9:1) sous la mitznefet, les cheveux entre les deux (Zeva'him 19a). L'avnet, sous le me'il (10:1), ne se voit pas.
HABITS_D_OR = ("His garments are DIFFERENT from the reference: he is the High Priest in his golden vestments. Under everything, the same white linen tunic, "
               "of which only the long white linen sleeves to the wrists and the lowest hand's breadth above the ankles are visible. Over it a SLEEVELESS plain robe "
               "entirely of sky-blue wool, with a round neck opening, falling straight to a hand's breadth above the hem of the white tunic; along its hem a "
               "single row of small golden bells alternating with small closed wool pomegranates in blue, purple and crimson. Over the blue robe the ephod: an "
               "apron of heavy cloth woven of gold, sky-blue, purple, crimson and white threads in fine narrow stripes, covering his BACK and hips down to the ankles, "
               "open in front so that the blue robe shows; its woven belt of the same cloth, five centimetres wide, is tied in front just under the breastplate; its "
               "two shoulder straps of the same cloth each carry on top of the shoulder one square dark onyx stone in a gold setting. On his chest the "
               "breastplate: a square of the same gold-woven cloth, 24 centimetres wide, with twelve rectangular gemstones of different colours, each in a gold "
               "setting, in four rows of three, hung from the shoulder straps by two short twisted gold chains. No striped sash is visible. On his head a white "
               "linen turban, a long band wound flat round and round, rounded, set a little high; on his forehead below the turban a thin plain polished gold plate, "
               "two fingers high, reaching from ear to ear, held by a sky-blue cord, a little hair showing between the plate and the turban. No letters, no writing.")


MEMES_HABITS_D_OR = ("He wears exactly the same golden vestments as in the photograph, unchanged: the white turban with the plain gold band on his forehead, the sleeveless "
                     "sky-blue robe with bells and pomegranates along its hem, the white linen sleeves and tunic, the breastplate with its twelve stones in four rows of three, "
                     "the two onyx stones on the shoulders, the gold chains, the striped ephod apron on his back and its narrow belt tied in front.")
DOS_EN_OR = ("the back of the white linen turban, the blue cord of the gold plate tied at the nape, dark hair at the nape, the two shoulder straps of the ephod, the "
             "ephod as a wide apron of gold, blue, purple, crimson and white striped cloth covering his whole back down to the ankles, the sleeveless sky-blue robe at its "
             "sides and below it, with golden bells and pomegranates along the hem above the white tunic, the white linen sleeves")
VOLUME_EN_OR = ("The bearded High Priest of the Jerusalem Temple in a white linen turban, a thin gold band across his forehead, a sleeveless blue robe with golden bells along the "
                "hem over a white tunic, a long striped gold-woven apron covering only his back, tied in front with a narrow belt, and a square breastplate with twelve "
                "gemstones, barefoot")

# Les quatre habits de lin de Kippour (Vayikra 16:4) : rien d'or, ni tsits, ni 'hoshen ; l'avnet de lin lui aussi.
HABITS_DE_LIN = ("His garments are DIFFERENT from the photograph: he has taken off ALL the golden vestments. No blue robe, no apron, no breastplate, no stones, no chains, no gold "
                 "band, no bells. He wears ONLY plain white linen: an ankle-length close-fitting tunic of fine natural white woven linen with long sleeves to the wrists; around "
                 "his body at elbow height a plain white linen sash, six centimetres wide, wound layer over layer, tied in front, its two ends hanging to the knees; and "
                 "the same white linen turban, set directly on his hair, his forehead bare. The linen is a warm natural white, clearly lighter and warmer than the grey background.")
MEMES_HABITS_DE_LIN = ("He wears exactly the same plain white linen garments as in the photograph, unchanged: the ankle-length tunic with long sleeves, the plain white linen sash wound "
                       "around his body at elbow height with its two hanging ends, the white linen turban, his forehead bare.")
DOS_EN_LIN = ("the back of the white linen turban, brown hair at the nape, the back of the plain white linen tunic with natural folds, the plain white linen sash wound around his "
              "body at elbow height")
VOLUME_EN_LIN = ("A bearded High Priest in an ankle-length plain white linen tunic with long sleeves, a plain white linen sash wound around the body at elbow height and a white linen "
                 "turban, barefoot")


class Prise(NamedTuple):
    qui: str
    geste: str
    dos: str
    volume: str
    tenue: str = LIN_DU_LEVI
    pieds: str = DEBOUT
    modele: str = MODELE_DE_PRISE
    correction: str = ""


def _cohen(age, traits, geste, dos, volume, pieds=DEBOUT):
    qui = f"A Jewish priest (kohen) serving in the Second Temple in Jerusalem, about {age}, {traits}, {VISAGE_JUIF}."
    return Prise(qui, geste, f"{DOS_DU_COHEN}, {dos}", f"{COHEN_DEBOUT}, barefoot, {volume}", HABITS_DU_COHEN, pieds, "cohen_zerika")


# Un seul homme sous tous ses habits : `modele` donne son visage, et `qui` reste vide.
def _cohen_gadol_en_or(geste, dos, volume, pieds=DEBOUT):
    return Prise("", geste, f"{DOS_EN_OR}, {dos}", f"{VOLUME_EN_OR}, {volume}", MEMES_HABITS_D_OR, pieds, "cohen_gadol_zahav")


def _cohen_gadol_en_lin(geste, dos, volume, pieds=DEBOUT):
    return Prise("", geste, f"{DOS_EN_LIN}, {dos}", f"{VOLUME_EN_LIN}, {volume}", MEMES_HABITS_DE_LIN, pieds, "cohen_gadol_hazaa")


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
    # « מַנִּיחַ יָדוֹ הַיְמָנִית עַל גַּבֵּי רַגְלוֹ הַיְמָנִית וְיָדוֹ הַשְּׂמָאלִית עַל גַּבֵּי רַגְלוֹ הַשְּׂמָאלִית … וְשׁוֹחֶה וּמְקַדֵּשׁ » (Rambam Biat HaMikdash 5:16).
    "cohen_kiddoush": _cohen(
        "forty-five", "lean, light olive skin, brown eyes, beard and sidelocks dark brown",
        "Seen from three quarters front. He washes his hands and feet together, in a low deep bow: knees well bent, back horizontal, chest almost against "
        "his thighs, shoulders at knee height, arms straight down. The palm and fingers of his right hand LIE FLAT ON TOP of his bare right foot, covering "
        "the instep, touching it; the palm and fingers of his left hand LIE FLAT ON TOP of his bare left foot, covering the instep, touching it. His face "
        "looks at the floor ahead of him, still visible, mouth closed. No water, no basin.",
        "NOTHING of his head, face, hat or hands: he bows AWAY from the camera, so we see only the seat and the back of the long tunic from behind, rounded over "
        "his hips, falling to his calves, the sash as a narrow striped band along the top edge of his hips, the backs of his bare calves",
        "bent forward deeply from the hips, back nearly horizontal, each hand flat on top of the foot of the same side",
        "Barefoot, both feet flat on the floor side by side, 25 centimetres apart, knees slightly bent under the tunic"),
    # « נָטַל מַחְתַּת הַכֶּסֶף וְעָלָה לְרֹאשׁ הַמִּזְבֵּחַ » (Tamid 1:4).
    "cohen_machta": _cohen(
        "thirty-two", "tall and strong, light olive skin, dark eyes, beard and sidelocks black",
        "He carries a long-handled fire shovel with ONE hand, his right: right elbow bent at a right angle against his ribs, right forearm horizontal and "
        "pointing straight forward, away from his body, right fist closed around the END of a plain straight silver rod, two centimetres thick, that extends "
        "FORWARD from his fist, away from him, in the direction he is facing, continuing the line of his forearm, 30 centimetres past the fist. The rod never "
        "crosses in front of his body. His left arm hangs down along his left side, the left hand empty, relaxed, far from the rod. He looks straight ahead, focused, "
        "mouth closed. His left foot is half a step forward.",
        "his right elbow bent, the forearm and the rod hidden in front of him, his left arm hanging",
        "his right fist held forward at waist height gripping a thin straight horizontal silver rod, his left arm hanging"),
    # « הֵחֵלּוּ מַעֲלִין בְּגִזְרִין לְסַדֵּר אֵשׁ הַמַּעֲרָכָה » (Tamid 2:3).
    "cohen_gizra": _cohen(
        "thirty-eight", "broad shoulders, round face, fair skin, brown eyes, beard and sidelocks chestnut brown",
        "He carries a single plain straight round log of light oak wood without bark, 70 centimetres long and 9 centimetres thick, held "
        "horizontally in front of his belly, across his body, from below: both elbows bent, both hands under the log, palms up, fingers "
        "curled around it, hands 45 centimetres apart. The log does not touch his body. His head is a little lowered, he looks at the place "
        "in front of him where he will set it, mouth closed.",
        "both elbows bent, his hands hidden in front of him, both ends of the horizontal log showing on each side of his body",
        "carrying a horizontal wooden log in front of his belly on both upturned hands"),
    # « הָיוּ מוֹלְחִין אוֹתָן » (Tamid 4:3), tenu par le jarret.
    "cohen_melach": _cohen(
        "fifty", "medium build, light olive skin, green-brown eyes, beard and sidelocks dark brown with grey threads",
        "He salts a piece of an offering held in front of the middle of his belly: his left hand, in front of his navel, grips the shank of the skinned raw "
        "lamb shoulder, clean, pinkish red, 45 centimetres long, held out HORIZONTALLY in front of him, across his body, at waist height, 20 centimetres away from his "
        "sash. His right hand is directly ABOVE the middle of the meat, 10 centimetres over it, palm down, thumb and fingertips gathered, sprinkling coarse "
        "salt on it; a few white grains lie on the meat, none in the air. His head is lowered, he looks at the meat, eyes open, mouth closed.",
        "both elbows bent, his hands hidden in front of him",
        "his left hand holding a skinned lamb shoulder hanging in front of his waist, his right hand above it with fingertips gathered"),
    # « וּמֵטִיב אֶת הַנֵּרוֹת » (Tamid 3:9) : la main à la hauteur des lampes, 1,05 m.
    "cohen_nerot": _cohen(
        "seventy", "thin, gentle face, fair skin, light brown eyes, long beard and sidelocks entirely white",
        "He tends an oil lamp that is not shown, straight in front of him at waist height: his right arm reaches FORWARD in front of his belly, elbow a little "
        "bent, the BACK of his right hand facing up and the palm facing the floor, wrist level, thumb and forefinger pointing down and pinched together as if "
        "pulling a tiny wick out of a lamp below them, the other fingers relaxed; nothing in his hand. His left arm hangs down naturally, slightly away from his body, "
        "hand empty and relaxed. His head is lowered a little, he looks at his fingertips, eyes open, careful and tender, mouth closed.",
        "his right arm reaching forward and mostly hidden, his left arm hanging",
        "leaning slightly forward, his right hand reaching forward at waist height with thumb and forefinger pinched, his left arm hanging"),
    # « עֲשֵׂה לְךָ שְׁתֵּי חֲצוֹצְרֹת כֶּסֶף » (Bamidbar 10:2).
    "cohen_tokea": _cohen(
        "forty-two", "strong, full cheeks, light olive skin, brown eyes, beard and sidelocks dark brown",
        "He sounds a silver trumpet: one single straight thin plain silver tube, 60 centimetres long, one centimetre thick, ending in a small "
        "flared bell 12 centimetres wide, no valves, no loops, no keys. The mouthpiece is pressed to his closed lips, the trumpet points forward and "
        "slightly upward. His right hand holds the tube 15 centimetres from his lips, his left hand holds it 30 centimetres from his lips, both "
        "elbows raised a little away from his body. His cheeks are firm, eyes open looking ahead.",
        "both elbows raised, his hands hidden in front of his face, the trumpet hidden by his head",
        "sounding a straight thin silver trumpet held to his lips with both hands, pointing forward and slightly upward"),
    # La main droite seule (Rambam Biat HaMikdash 5:18), le bazikh posé dans la paume : il n'a pas de fond plat (Pesa'him 5:5).
    "cohen_bazikh": _cohen(
        "fifty-five", "stout, wide face, light olive skin, dark eyes, beard and sidelocks black turning grey",
        "He stands in a row of priests, ready to pass a vessel that is not shown: his right forearm is held forward at waist height, elbow bent, his right hand "
        "empty, palm up, fingers spread a little and curved upward as if a round bowl rested in it. His left arm hangs down naturally, "
        "slightly away from his body, hand empty and relaxed. He looks straight ahead, eyes open, mouth closed, intent.",
        "his right elbow bent, the forearm hidden in front of him, his left arm hanging",
        "his empty right hand held forward at waist height, palm up, fingers curved, his left arm hanging"),
    "cohen_bazikh_jeune": _cohen(
        "twenty-six", "slim, narrow face, fair skin, hazel eyes, shorter but full beard and sidelocks light brown",
        "He stands in a row of priests, reaching out to pass a vessel that is not shown: his right arm is stretched forward at the height of his lower ribs, elbow almost straight, "
        "his right hand empty, palm up, fingers spread a little and curved upward as if a round bowl rested in it. His left arm hangs "
        "down naturally, slightly away from his body, hand empty and relaxed. His head is turned a little to his left, eyes open, mouth closed.",
        "his right arm reaching forward and mostly hidden, his left arm hanging",
        "his empty right hand stretched forward at the height of his lower ribs, palm up, fingers curved, his left arm hanging"),
    # « קְרָצוֹ … וְקִבֵּל אֶת הַדָּם וּזְרָקוֹ » (Yoma 3:4), en habits d'or ; la main droite seule (Rambam Biat HaMikdash 5:18), le mizrak posé dans la paume.
    "cohen_gadol_zahav": Prise(
        f"The Jewish High Priest (Kohen Gadol) of the Second Temple in Jerusalem, about fifty, tall, noble and calm, {VISAGE_DU_COHEN_GADOL}, {VISAGE_JUIF}.",
        "He is ready to receive a vessel that is not shown: his right forearm is held forward at waist height, elbow bent, his right hand empty, palm up, fingers "
        "spread a little and curved upward as if a round bowl rested in it. His left arm hangs down naturally, slightly away from his body, hand empty and "
        "relaxed. He looks straight ahead, eyes open, mouth closed, intent.",
        "the back of the white linen turban, the blue cord of the gold plate tied at the nape, dark hair at the nape, the two shoulder straps of the ephod, the "
        "ephod as a wide apron of gold, blue, purple, crimson and white striped cloth covering his whole back from the elbows to the ankles, the sleeveless "
        "sky-blue robe at its sides and below it, with golden bells and pomegranates along the hem above the white tunic, the white linen sleeves, his right elbow bent with the forearm hidden, his left arm "
        "hanging",
        "The bearded High Priest of the Jerusalem Temple in a white linen turban, a thin gold band across his forehead, a sleeveless blue robe with golden bells along the hem over a "
        "white tunic, a long striped gold-woven apron covering only his back, tied in front with a narrow belt, and a square breastplate with twelve gemstones, barefoot, his empty right hand held forward "
        "at waist height, palm up, his left arm hanging",
        HABITS_D_OR, modele="cohen_bazikh", correction=(
            f"1) THE FACE: replace it with the face of an entirely different man, not recognisable as the first one: {VISAGE_DU_COHEN_GADOL}, {VISAGE_JUIF}. "
            "2) THE GOLD PLATE: remove the small rectangular plate and its blue cords from the turban, leaving the turban plain white linen. Instead a thin, smooth, "
            "plain polished gold band, only two fingers (4 centimetres) high, lies directly on the SKIN of his forehead, midway between eyebrows and hairline, "
            "curving horizontally all the way from his right ear to his left ear like a diadem. A finger's breadth of his dark hair shows between the top of the "
            "gold band and the lower edge of the turban. "
            "3) THE EPHOD: remove the whole gold front panel hanging below the belt and the whole gold bib covering his chest: there, only the plain blue robe is seen. "
            "The ephod is an apron worn on his BACK: from the front only its two side edges appear, wrapping around his hips and falling behind his legs to the "
            "ankles, two shoulder straps, 6 centimetres wide, coming down from the shoulders to the breastplate, and its narrow belt tied in front just "
            "under the breastplate. All this cloth is woven in fine straight narrow stripes of gold, sky-blue, purple, crimson and white: NO flowers, NO "
            "leaves, NO figures, NO brocade. Each shoulder strap carries on top of the shoulder one square black onyx in a gold setting. "
            "4) THE BREASTPLATE: a perfect square of the same striped cloth, high on his chest, hung from the shoulder straps by two short twisted gold chains, all "
            "twelve stones visible in four rows of three, nothing in front of it. "
            "5) THE RIGHT HAND: lower the right forearm to just below the belt, at navel height, horizontal, reaching forward, so that it no longer hides the breastplate; "
            "hand empty, palm up, fingers curved upward.")),
    # « וְקוֹרִין לְפָנָיו בְּסֵדֶר הַיּוֹם » (Yoma 1:3) : assis, il écoute.
    "cohen_gadol_assis": _cohen_gadol_en_or(
        "He is SEATED, upright, on a plain low backless oak stool, 46 centimetres high, thighs horizontal, knees 30 centimetres apart, shins vertical. The blue robe and the "
        "white tunic drape over his knees and fall to his ankles. Both forearms rest on his thighs, each hand lying flat, palm down, on the knee of its side, fingers "
        "relaxed. The breastplate is fully visible. His head is a little lowered, he listens, eyes open, mouth closed.",
        "he is seated on a low backless oak stool, the ephod falling behind him over the seat, his elbows close to his sides, his hands hidden in front",
        "seated upright on a low backless wooden stool, both hands resting flat on his knees",
        "Both bare feet flat on the floor side by side, 25 centimetres apart"),
    # « הוּא פוֹרֵשׁ וּבוֹכֶה » (Yoma 1:5).
    "cohen_gadol_bokhe": _cohen_gadol_en_or(
        "He weeps in silence: his head is bowed forward, his right hand covers his eyes, thumb on one temple, fingers together lying across both closed eyelids, the nose, the "
        "moustache and the beard still visible below the hand; the right elbow is bent and close to his chest, the forearm vertical, to the right of the breastplate, "
        "which stays visible. His left arm hangs down naturally, slightly away from his body, hand empty and relaxed. His shoulders are a little rounded.",
        "his head bowed forward, his right elbow bent with the hand hidden in front of his face, his left arm hanging",
        "head bowed, his right hand covering his eyes, his left arm hanging"),
    # « וְנִכְנַס לְהַקְטִיר קְטֹרֶת שֶׁל בֵּין הָעַרְבַּיִם וּלְהֵטִיב אֶת הַנֵּרוֹת » (Yoma 7:4) : la main à la hauteur des lampes, 1,05 m.
    "cohen_gadol_nerot": _cohen_gadol_en_or(
        "He tends an oil lamp that is not shown, straight in front of him at waist height: his right arm reaches FORWARD, elbow a little bent, the BACK of his right hand "
        "facing up and the palm facing the floor, just below the level of the breastplate, thumb and forefinger pointing down and pinched together as if pulling a tiny "
        "wick out of a lamp below them, the other fingers relaxed; nothing in his hand. His left arm hangs down naturally, slightly away from his body, hand empty and "
        "relaxed. His head is lowered a little, he looks at his fingertips, eyes open, careful, mouth closed.",
        "his right arm reaching forward and mostly hidden, his left arm hanging",
        "his right hand reaching forward at waist height with thumb and forefinger pinched, his left arm hanging"),
    # « וְהִזָּה מִמֶּנּוּ אַחַת לְמַעְלָה וְשֶׁבַע לְמַטָּה … כְּמַצְלִיף » (Yoma 5:3) ; le même doigt sur les cornes de l'autel d'or (5:5), à 0,88 m.
    "cohen_gadol_hazaa": Prise(
        "", "His LEFT forearm is held forward at waist height, elbow bent against his ribs, his left hand empty, palm up, fingers spread a little and curved upward as if a round "
        "bowl rested in it. His RIGHT arm reaches forward and a little downward, elbow almost straight, in front of his right hip, the right hand at hip height, the "
        "forefinger alone extended, pointing forward and slightly down, the thumb and the other three fingers folded into the palm. The two hands are 30 centimetres apart. "
        "He looks at the tip of his right forefinger, head slightly lowered, eyes open, mouth closed, intent.",
        f"{DOS_EN_LIN}, both elbows a little bent, his hands hidden in front of him",
        f"{VOLUME_EN_LIN}, his empty left hand held forward at waist height, palm up, his right arm reaching forward and down with the forefinger extended",
        HABITS_DE_LIN, modele="cohen_gadol_zahav"),
    # « וְסוֹמֵךְ שְׁתֵּי יָדָיו עָלָיו וּמִתְוַדֶּה » (Yoma 3:8) : le front du taureau à 1,17 m, à sa gauche.
    "cohen_gadol_viduy_par": _cohen_gadol_en_lin(
        "He leans with both hands on something that is not shown, in front of him and a little to his left, at the height of the bottom of his chest: both arms reach forward, "
        "elbows slightly bent, both hands side by side, almost touching, palms facing DOWN and flat, fingers together pointing forward, all at the same height, pressing "
        "down. His shoulders lean forward over his hands, his back a little inclined, his head bowed, his lips slightly parted in confession, eyes lowered.",
        "his back a little inclined forward, both arms reaching forward and hidden in front of him",
        "leaning slightly forward, both arms reaching forward at lower chest height, both hands side by side, palms down and flat"),
    # « בָּא לוֹ אֵצֶל שָׂעִיר הַמִּשְׁתַּלֵּחַ וְסוֹמֵךְ שְׁתֵּי יָדָיו עָלָיו » (Yoma 6:2) : le front du bouc à 0,97 m, à sa droite.
    "cohen_gadol_viduy_seir": _cohen_gadol_en_lin(
        "He leans with both hands on something low that is not shown, in front of him and to his RIGHT, at the height of his hips: he bends forward from the hips, his back "
        "inclined about 30 degrees, his chest turned a little to his right, both arms reaching forward and down, almost straight, both hands side by side, almost touching, "
        "palms facing DOWN and flat, fingers together pointing forward, at hip height, pressing down. His head is bowed, his lips slightly parted in confession, eyes "
        "lowered, his face still visible.",
        "his back inclined forward and turned a little to his right, both arms reaching forward and down, hidden in front of him",
        "bending forward from the hips, turned a little to his right, both arms reaching down in front of him, both hands side by side at hip height, palms down and flat"),
    # « הֶעֱלָה שְׁנֵי הַגּוֹרָלוֹת בִּשְׁתֵּי יָדָיו … הַגְבֵּהַּ יְמִינְךָ » (Rambam Avodat Yom HaKippourim 3:3).
    "cohen_gadol_goral": _cohen_gadol_en_lin(
        "He shows what he holds in his two open hands: his RIGHT hand is raised high in front of his right shoulder, at the height of the top of his head, elbow bent; his LEFT "
        "hand is raised in front of his left shoulder, at the height of his chin, elbow bent. Both hands are EMPTY and OPEN, palms turned up and a little toward his face, "
        "fingers together and slightly curved. The right hand is clearly higher than the left. Neither hand hides his face. He looks up at his right hand, solemn, "
        "mouth closed.",
        "both elbows bent and raised, his right hand higher than his left, both hands seen from behind on each side of his head",
        "both open hands raised in front of his shoulders, palms up, the right hand as high as the top of his head, the left at chin height"),
    # « וְחוֹתֶה מִן הַמְאֻכָּלוֹת הַפְּנִימִיּוֹת » (Yoma 4:3), la ma'hta dans la droite (5:1).
    "cohen_gadol_machta": _cohen_gadol_en_lin(
        "He scoops with a long-handled shovel held in ONE hand, his right: he leans forward from the hips, his back inclined about 25 degrees, knees a little bent, right arm "
        "reaching forward and down, right fist at hip height closed around the END of a plain straight golden rod, two centimetres thick, that extends FORWARD and DOWN "
        "from his fist, away from him, 30 centimetres past the fist, continuing the line of his forearm. The rod never crosses in front of his body. His left arm "
        "hangs down along his left side, a little back, the left hand empty and relaxed, far from the rod. He looks at the end of the rod, mouth closed.",
        "his back inclined forward, the right arm and the rod hidden in front of him, his left arm hanging",
        "leaning forward, his right fist at hip height gripping a thin straight golden rod that points forward and down, his left arm hanging",
        "Barefoot, both feet flat on the floor, his left foot half a step forward"),
    # « וְהַכֹּהֵן גָּדוֹל עוֹמֵד וּמְקַבֵּל וְקוֹרֵא » (Yoma 7:1).
    "cohen_gadol_kore": _cohen_gadol_en_lin(
        "He reads from a scroll that is not shown: both forearms are held forward at belly height, elbows bent against his ribs; each fist is closed around a plain thin round "
        "wooden rod, two and a half centimetres thick and 25 centimetres long, standing up out of the fist, the two rods parallel, 35 centimetres apart, tilted a little away "
        "from him. Between the two rods there is NOTHING, empty air. His head is lowered, he looks between his hands, eyes open, lips slightly parted, reading aloud.",
        "both elbows bent, his hands hidden in front of him",
        "both forearms held forward at belly height, each fist gripping a thin upright wooden rod, the two rods parallel"),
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
    gabarit = STUDIO if prise.qui else MEME_HOMME
    prompt = gabarit.format(qui=prise.qui, tenue=prise.tenue, geste=prise.geste, pieds=prise.pieds)
    retoucher(pose, "face", prompt, F.televerse(str(POSES / f"{prise.modele}.face.jpg"), cle), cle)


def reprendre(pose, cle):
    face = json.loads((POSES / f"{pose}.json").read_text(encoding="utf-8"))["face"]["url"]
    retoucher(pose, "face", REPRISE.format(geste=PRISES[pose].geste, pieds=PRISES[pose].pieds), face, cle)


def corriger(pose, cle):
    face = json.loads((POSES / f"{pose}.json").read_text(encoding="utf-8"))["face"]["url"]
    retoucher(pose, "face", CORRECTION.format(correction=PRISES[pose].correction), face, cle)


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


ETAPES = {"face": photographier_de_face, "reprendre": reprendre, "corriger": corriger, "dos": photographier_de_dos, "volume": modeler, "rechauffer": rechauffer}


def main():
    etape, *poses = sys.argv[1:]
    if inconnues := set(poses) - set(PRISES):
        raise SystemExit(f"poses sans prise : {', '.join(sorted(inconnues))}")
    if etape == "corriger" and (muettes := [pose for pose in poses if not PRISES[pose].correction]):
        raise SystemExit(f"poses sans correction : {', '.join(muettes)}")
    F.DELAI_MAX = 2700
    BRUTS.mkdir(parents=True, exist_ok=True)
    cle = F.cle_api()
    with ThreadPoolExecutor(len(poses)) as ensemble:
        suivies = {pose: ensemble.submit(ETAPES[etape], pose, cle) for pose in poses}
    for pose, suivie in suivies.items():
        print(f"{pose} : {'échec — ' + repr(suivie.exception()) if suivie.exception() else etape + ' prête'}")


if __name__ == "__main__":
    main()
