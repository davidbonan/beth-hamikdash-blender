"""Les cotes du Mizbea'h et de ses ma'arakhot, en amot du blockout : mizbeach.py les bâtit, la visite y pose la suie et le sang.

Pur Python, sans bpy : modele/beit_hamikdash_partage.py les recopie dans visite/partage.js. Ne les chiffrer qu'ici."""
from .primitives.parametres import TEFAH, Z_AZ, Z_SOVEV


MX0, MX1 = -54, -22          # 32 amot, à 22 amot de l'Oulam
MY0, MY1 = -25, 7            # CHOIX : centre 9 amot au sud de l'axe, bord nord à 60.5 du mur nord
                             # (Middot 5:2 ; Rambam Beit HaBe'hira 5:13-15). R. Yehouda (autel centré,
                             # Zeva'him 58b) non retenu. Voir README « Tranché ».
# Le yessod ne fait pas le tour : « הַיְסוֹד הָיָה מְהַלֵּךְ עַל פְּנֵי כָל הַצָּפוֹן וְעַל פְּנֵי כָל
# הַמַּעֲרָב, וְאוֹכֵל בַּדָּרוֹם אַמָּה אַחַת וּבַמִּזְרָח אַמָּה אַחַת » (Middot 3:1 ; fiche §6). Tout le
# nord et tout l'ouest, une ama à l'angle sud-ouest sur le sud, une ama à l'angle
# nord-est sur l'est ; le corps descend donc jusqu'au sol sur les faces est et sud.
# « עָלָה חֲמִשָּׁה טְפָחִים וְכָנַס חֲמִשָּׁה טְפָחִים זֶהוּ יְסוֹד… עָלָה שְׁלֹשִׁים טְפָחִים וְכָנַס חֲמִשָּׁה טְפָחִים זֶהוּ סוֹבֵב » (Rambam Beit HaBe'hira 2:7) :
# yessod, sovev et keranot se comptent « בְּאַמָּה בַּת חֲמִשָּׁה » (Mena'hot 97b), en hauteur comme en retrait.
RETRAIT_MIZBEACH = 5 * TEFAH

CORPS = (MX0 + RETRAIT_MIZBEACH, MX1 - RETRAIT_MIZBEACH, MY0 + RETRAIT_MIZBEACH, MY1 - RETRAIT_MIZBEACH, Z_AZ, Z_SOVEV)
HAUT = (CORPS[0] + RETRAIT_MIZBEACH, CORPS[1] - RETRAIT_MIZBEACH, CORPS[2] + RETRAIT_MIZBEACH, CORPS[3] - RETRAIT_MIZBEACH)

# « וְחוּט שֶׁל סִקְרָא חוֹגְרוֹ בָאֶמְצַע » (Middot 3:1) : la ligne rouge à mi-hauteur, qui sépare
# les sangs d'en haut des sangs d'en bas — le seul trait de couleur sur la chaux. La moitié des 58 tefa'him,
# « כְּשִׁשָּׁה טְפָחִים מִסּוֹף הַסּוֹבֵב וּלְמַטָּה » (Rambam 2:8-9). Largeur du trait : CHOIX.
Z_SIKRA = Z_SOVEV - 6 * TEFAH

# « מְקוֹם הַקְּרָנוֹת אַמָּה מִזֶּה וְאַמָּה מִזֶּה… מְקוֹם הִלּוּךְ רַגְלֵי הַכֹּהֲנִים, אַמָּה מִזֶּה וְאַמָּה מִזֶּה… מְקוֹם הַמַּעֲרָכָה » (Middot 3:1).
MAQOM_HAMAARAKHA = (HAUT[0] + 2, HAUT[1] - 2, HAUT[2] + 2, HAUT[3] - 2)
# « וְתַפּוּחַ הָיָה בְאֶמְצַע הַמִּזְבֵּחַ » (Tamid 2:2) ; ses « שְׁלֹשׁ מֵאוֹת כּוֹר » sont « בִּלְשׁוֹן הֲבַאי » (Tamid 29a). Taille : CHOIX.
TAPUACH, R_TAPUACH, H_TAPUACH = ((MX0 + MX1) / 2, (MY0 + MY1) / 2), 2.0, 1.5
# La grande à l'est du tapoua'h, qu'elle touche (Tamid 2:4) ; 8 × 8 amot : CHOIX.
GEDOLA = (TAPUACH[0] + R_TAPUACH, TAPUACH[0] + R_TAPUACH + 8, TAPUACH[1] - 4, TAPUACH[1] + 4)
_X0 = MAQOM_HAMAARAKHA[0]
# Trois chaque jour, une de plus à Kippour (R. Yossé, Yoma 4:6 ; Rambam Temidin 2:4-5). Leur taille, 3 × 3 amot : CHOIX.
# La ketoret « מִכְּנֶגֶד קֶרֶן מַעֲרָבִית דְּרוֹמִית, מָשׁוּךְ מִן הַקֶּרֶן כְּלַפֵּי צָפוֹן אַרְבַּע אַמּוֹת » (Tamid 2:5) : « אַמָּה יְסוֹד, וְאַמָּה סוֹבֵב,
# וְאַמָּה מָקוֹם קְרָנוֹת, וְאַמָּה מְקוֹם רַגְלֵי הַכֹּהֲנִים » (Zeva'him 58b), puis le bûcher aussitôt, au coin de la place de la ma'arakha ;
# l'autel au sud, le Rambam ne la veut pas face à la porte (Lechem Mishneh sur Temidin 2:8).
# Le kiyoum haesh « בְּכָל מָקוֹם שֶׁיִּרְצֶה מִן הַמִּזְבֵּחַ » (Rambam Temidin 2:9) : sa place, CHOIX.
# Kippour, pour les braises de la ketoret du Kodesh HaKodashim (Bartenura Yoma 4:6), « מִלִּפְנֵי ה׳ מִצַּד מַעֲרָב » (Rashi Yoma 45b),
# face aux portes de l'Oulam et du Heikhal : sa place sur ce bord, CHOIX.
MAARAKHOT_DE_GZIRIN = (("ketoret", _X0, _X0 + 3, MAQOM_HAMAARAKHA[2], MAQOM_HAMAARAKHA[2] + 3),
                       ("kiyum", TAPUACH[0] - 6, TAPUACH[0] - 3, TAPUACH[1] + 8, TAPUACH[1] + 11),
                       ("kippour", _X0, _X0 + 3, TAPUACH[1] + 4, TAPUACH[1] + 7))
