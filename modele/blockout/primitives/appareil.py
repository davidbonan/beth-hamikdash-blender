"""L'appareil de la pierre de taille, du marbre et du dallage, en amot : le blockout le trace, la visite aussi.

Pur Python, sans bpy : modele/beit_hamikdash_partage.py le recopie dans visite/partage.js. Ne le chiffrer qu'ici."""
from typing import NamedTuple


# Appareil : le Temple est bâti d'אַבְנֵי גָזִית, et le Tanakh les mesure —
# « וּמְיֻסָּד אֲבָנִים יְקָרוֹת אֲבָנִים גְּדֹלוֹת אַבְנֵי עֶשֶׂר אַמּוֹת וְאַבְנֵי שְׁמֹנֶה אַמּוֹת »
# (Melakhim I 7:10). Deux longueurs, pas une : le verset les nomme toutes les deux, et
# l'assise en tire une. La pierre de 10 et celle de 8 valent aussi pour le Temple
# lui-même, « וְלַחֲצַר בֵּית ה' הַפְּנִימִית וּלְאֻלָם הַבָּיִת » (7:12). Le module d'une ama qui
# les précédait lisait en brique — quarante rangs sur la façade au lieu de dix blocs.
# La HAUTEUR d'assise n'est dans aucune source : c'est un CHOIX. Le pas valait 2,5 pour
# l'enceinte et 2 pour le bâtiment — cinquante lits sur les 100 amot de la façade,
# l'échelle d'un mur de brique. L'enceinte en prend 4 ; le bâtiment 5, une assise en débord et une en retrait.
PIERRE_LONG = (8.0, 10.0)   # Melakhim I 7:10 — l'assise tire l'une ou l'autre
ASSISE = 4.0                # CHOIX : hauteur d'assise, hors source
ASSISE_HERODE = 5.0         # CHOIX : une assise blanche et le lit de couleur qui la porte, dix-sept entre l'אֹטֶם et le plafond
H_OTEM = 6.0                # Middot 4:6 : les assises du bâtiment se comptent au-dessus
# La face est SCIÉE, pas rustiquée : « אֲבָנִים יְקָרֹת כְּמִדּוֹת גָּזִית מְגֹרָרוֹת בַּמְּגֵרָה
# מִבַּיִת וּמִחוּץ » (Melakhim I 7:9). Tout le relief tient donc au joint et au liseré qui
# le borde, jamais à un bossage éclaté. Largeur du liseré : CHOIX. À 0,35 ama il faisait
# un cadre de dix-sept centimètres autour de chaque bloc, assez large pour se lire en
# bordure rapportée ; 0,25 le ramène à un trait de ciseau.
JOINT = 0.045               # un trait fin : à 0,06, chaque bloc se cernait d'une rainure de chantier
LISERE = 0.25

# Le marbre est poli jusqu'à l'arête : pas de liseré, et un joint serré — CHOIX. Au
# joint du calcaire, ses blocs quadrillaient la façade de traits.
JOINT_MARBRE = 0.02
LISERE_MARBRE = 0.0


# Les trois marbres d'Hérode : « בְּאַבְנֵי כּוּחְלָא, שִׁישָׁא וּמַרְמְרָא » (Baba Batra 4a ; Soucca
# 51b). Rashi les nomme sur place (*ad loc.*) et ce sont trois FROIDS : « שישא — שיש
# ירוק », « מרמרא — שיש לבן », « כוחלא — שיש צבוע כעין כחול » — vert, blanc, bleu.
# Aucune source ne met de jaune sur ce bâtiment ; le troisième marbre en portait un, et
# c'est lui qui faisait lire la façade en assises de brique.
# C'est leur écart qui fait « כאדותא דימא » : « שהאבנים משונים במראיהן זו מזו »
# (Rashi sur Soucca 51b). Le blanc fait la crête de la vague, le vert et le bleu son creux ; valeurs : CHOIX.
class Marbre(NamedTuple):
    clair: tuple[float, float, float]
    profond: tuple[float, float, float]


MARMARA = Marbre((0.93, 0.91, 0.86), (0.84, 0.83, 0.79))
SHISHA, KOUHLA = (0.62, 0.74, 0.65), (0.52, 0.64, 0.77)
# La vague, du bas au haut : la place de chaque teinte entre deux crêtes blanches.
VAGUE = ((0.16, MARMARA.clair), (0.42, SHISHA), (0.68, KOUHLA))
HAUTEUR_DE_VAGUE = 30.0       # amot d'une crête à l'autre
RIVES = ((74.0, 0.6, 0.17), (29.0, 2.1, 0.06))     # (longueur en amot, départ, hauteur en vagues) des deux ondulations
ECART_DES_PIERRES = 0.26      # en vagues, d'une pierre à sa voisine


# Le sol va en RANGÉES, pas en carreaux. « כָּל שׁוּרָה וְשׁוּרָה שֶׁל אַבְנֵי הָרִצְפָּה קְרוּיָה
# רֹבֶד » (Bartenura sur Yoma 4:3), et on les COMPTE en sortant du Heikhal : Yoma 4:3
# pose le ממרס « עַל הָרֹבֶד הָרְבִיעִי שֶׁבָּעֲזָרָה ». Une rangée est donc une bande, et ses
# joints courent nord-sud, en travers de l'axe du bâtiment. Largeur : « וְרֹבֶד אַרְבַּע »
# (Middot 3:6, où Bartenura ad loc. glose le rovad en « שׁוּרַת הָרִצְפָּה »). La longueur
# des dalles dans la rangée n'est nulle part : elles prennent celle des blocs de gazit.
ROVAD_DALLE = 4.0
JOINT_DALLE = 0.05          # le lit entre deux dalles
CREUX_DALLE = 0.015         # 7 mm : un lit de dalle, pas une rainure


# Ce que devient la pierre au fond du joint : plus sombre, et PLUS CHAUDE. Le facteur
# est plus bas dans le bleu que dans le rouge, donc la rainure vire vers l'ocre.
OMBRE_JOINT = (0.72, 0.66, 0.58)
# Le fond du joint, moins chaud qu'OMBRE_JOINT : à sa teinte, le joint se lisait en mortier et chaque bloc se cernait d'un trait de chantier.
FOND_DU_JOINT = (0.68, 0.65, 0.60)


# Ce que la pluie laisse sur un parement, selon qu'on le lave ou non. Le Temple est en
# service et entretenu — le Mizbea'h est blanchi deux fois l'an (Middot 3:4) —, et une
# enceinte entièrement coulée s'y lit en ruine ; la muraille du Har HaBayit et la ville
# ne sont lavées par personne et gardent la pleine coulure. `_exposer` fait la seconde.
COULURE_ENTRETENUE, COULURE_EXPOSEE = 0.03, 0.16


# Cinq FINITIONS de taille, tirées par bloc. Un mur de gazit n'est pas taillé d'une seule main : les pierres
# sortent de bancs différents et passent sous la scie dans le sens où elles se
# présentent. `BANCS_CALCAIRE` donne à un bloc sa COULEUR, ceci lui donne son MOTIF —
# et c'est le motif qui manquait : un parement dont toutes les pierres se moucheturent
# au même pas se lit en papier peint, aussi large que soit sa bande de teintes.
# Aucune n'est un bossage éclaté : « אֲבָנִים יְקָרֹת כְּמִדּוֹת גָּזִית מְגֹרָרוֹת בַּמְּגֵרָה מִבַּיִת
# וּמִחוּץ » (Melakhim I 7:9) — ces faces sont SCIÉES, dedans et dehors. Ce qui change
# d'un bloc au suivant est le banc dont il sort et le lit sur lequel il est passé sous
# la scie, jamais l'outil.
# La PREMIÈRE est le parement d'avant, et reste la référence.
# `relief` est la porosité : ce qu'un bloc garde de vacuoles, en creux, en teinte et en lustre. La scie et le
# ciseau ferment la face, le piqué l'ouvre — à 1,0 partout, tous les blocs se piquaient de la même façon à un mètre,
# et le parement se lisait en travertin. Plus fermée, une face est aussi plus lisse (`lustre`). CHOIX.
FINITIONS = (
    #  pas   lit  force couche  fin   strie relief lustre
    (1.5,  1.0,  1.00,  0.0,  0.45, 0.090, 0.60, -0.02),   # sciée debout
    (1.7,  1.0,  1.00,  1.0,  0.50, 0.075, 0.55, -0.04),   # sciée couchée : stries en travers
    (0.9,  1.0,  1.15,  0.0,  0.22, 0.030, 1.30,  0.10),   # piquée : le meleke vacuolaire
    (2.2,  1.0,  0.90,  1.0,  0.32, 0.130, 0.75,  0.02),   # layée au ciseau, en peigne serré
    (2.6,  2.0,  1.10,  0.0,  0.60, 0.045, 0.90, -0.04),   # à banc : la pierre est LITÉE
)


# Les quatre bancs du calcaire de Jérusalem, en écart multiplicatif sur la teinte de
# base : le meleke n'est pas d'une couleur mais d'une bande, étroite, de l'ivoire au crème —
# du gris de cendre à l'ivoire, chaque bloc se lisait en pièce rapportée et le mur en chantier. Ce n'est pas qu'une valeur
# qui change d'un bloc au suivant, c'est la teinte — un mur dont les blocs ne diffèrent
# qu'en clarté rend un aplat sali, jamais de la pierre.
#
# La bande ne va PAS à l'ocre. Le meleke fraîchement
# scié est presque blanc ; le doré des assises d'Hérode est une patine de vingt
# siècles, l'état d'une ruine et non d'un Temple en service. La bande ocre qui les
# précédait (jusqu'à 1,18 0,99 0,89, écrêtée à 1,0 sur le rouge) mettait le pourtour
# dans la teinte du pays et de la ville : l'enceinte, les maisons et la montagne ne se
# séparaient plus, et l'or des six portes (Middot 2:3) n'avait plus rien contre quoi
# être de l'or.
# Un banc reste toutefois plus chaud que froid en absolu — rouge ≥ bleu partout : le
# banc le plus clair est parti une fois à (0,64 0,68 0,76), plus bleu que rouge, et à
# l'ombre, où la seule lumière est celle d'un ciel bleu, il rendait du béton. Ce qui
# change d'un bloc au suivant, c'est de combien il est chaud.
BANCS_CALCAIRE = ((1.04, 1.08, 1.17), (1.06, 1.10, 1.19),
                  (1.08, 1.11, 1.20), (1.10, 1.13, 1.21))
