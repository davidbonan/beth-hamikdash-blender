# Beit HaMikdash

![Beit HaMikdash](hero.jpg)

Le Beit HaMikdash bâti en volumes, à l'échelle, depuis les sources — puis filmé plan
par plan. Le dépôt donne trois choses : une **scène Blender générée par script**, un
moyen d'y **poser la caméra qu'on veut** et d'en sortir les deux images clés, et de
quoi les **styliser puis les animer** par IA. Ce qu'on tourne avec, personne ne le
décide à votre place : il n'y a aucun découpage figé dans le dépôt.

Le Temple modélisé est celui **à venir**, et il n'est ni le Premier ni le Second : le
plan et les cotes viennent de *Middot*, la seule description mesurée d'un bâtiment
debout, et ce que le Premier Temple avait sans que *Middot* le répète y revient quand le
Tanakh le décrit et que rien ne l'abroge. Dans le Kodesh HaKodashim, l'Arche est de
retour sur l'Even HaShetiya — celle de Moïse, cachée sous le Temple et révélée (*Yoma*
54a ; Rambam *Beit HaBe'hira* 4:1), avec la kaporet et ses deux keruvim (fiche §8h) ;
dans l'Oulam, **Ya'hin et Boaz** sont debout aux cotes de *Melakhim I* 7 (fiche §8a-bis).

![Planche de contrôle : première et dernière image de chaque plan](render/planche/planche.jpg)

*Planche de contrôle — une ligne par plan de `modele/cameras.json`, première image à gauche,
dernière à droite.*

## Fichiers

Trois dossiers portent le dépôt : `modele/` bâtit le Temple dans Blender, `visite/` le donne à parcourir dans le navigateur, `site/` l'entoure de ses pages. `render/` reçoit ce qu'on tourne et ce qu'on chante avec — images clés, plans, montages, musique — et reste hors git.

| Fichier | Rôle |
|---|---|
| `fiche_technique_beit_hamikdash.md` | Référence architecturale : cotes en amot, sources (*Middot*, *Yoma*, *Tamid*, *Pesa'him*, Rambam), matériaux, §9 = liste des erreurs à ne jamais laisser passer. |
| `modele/beit_hamikdash_blockout.py` | Script Blender : génère toute la scène en volumes. **Aucune caméra.** Point d'entrée : il importe dans l'ordre (`SECTIONS`) les zones du paquet `modele/blockout/`. |
| `modele/blockout/` | Le code du blockout, une zone par module — `har_habayit`, `ezrat_nashim`, `azara`, `lishkot`, `heil`, `mizbeach`, `sous_l_azara`, `mehilat_parva`, `para_adouma`, `bayit/` (Oulam, Heikhal, kelim, Parokhot, parois d'or, Kodesh HaKodashim), `pays/`, `foule`, `finitions`, `eclairage` — et ce qu'elles partagent dans `primitives/` : paramètres, matières, volumes, gravures, ouvrages. |
| `modele/cameras.json` | Les plans : nom, focale, durée, course de la caméra et course de sa cible, en amot. La source ; le .blend en est l'artefact. |
| `modele/beit_hamikdash_cameras.py` | Pose dans la scène les plans déclarés dans `modele/cameras.json`. |
| `modele/beit_hamikdash.blend` | Scène générée (à regénérer après toute modification du script ou de `modele/cameras.json`). |
| `modele/beit_hamikdash_export.py` | Images clés : planche de contrôle 640 × 360 (`-- --planche`), ou fichiers de production couleur + profondeur 1920 × 1080. Seul script qui sauvegarde le .blend. |
| `modele/beit_hamikdash_analyse_plans.py` | Mesure, plan par plan, ce que les deux frames ont en commun — le chiffre qui décide si un i2v peut tenir le plan. |
| `modele/beit_hamikdash_inspect.py` | Lit la scène sauvegardée et répond : où est un objet, ce qu'une caméra a vraiment dans le cadre. Ne reconstruit rien. |
| `modele/beit_hamikdash_marche.py` | Rejoue la règle de marche de la visite sur une grille posée sur la scène et dit où l'on passe à pied, où l'on bute et pourquoi — marche trop haute, vide, fente, mur. Ne reconstruit rien. |
| `modele/beit_hamikdash_visite.py` | Exporte la scène vers la visite interactive : un maillage par concept, l'emprise de chacun, les points d'entrée et la lumière cuite. Lit le .blend, ne le réécrit pas. |
| `modele/beit_hamikdash_occlusion.py` | La lumière indirecte (ou l'occlusion du ciel) cuite par Cycles sur l'architecture de la visite : une couche UV et une carte WebP par concept. Appelé par le précédent. |
| `modele/beit_hamikdash_collees.py` | Les faces collées de la scène, retirées ou reculées d'1 cm avant la cuisson. La décision, six minutes, se reprend tant que la géométrie n'a pas bougé. |
| `modele/beit_hamikdash_depliage.py` | La couche UV `Occlusion` de chaque concept, où se cuit sa carte. Reprise tant que le maillage et la taille n'ont pas bougé. |
| `modele/beit_hamikdash_memoire.py` | La mémoire de l'export, dans `.git/memoire-export/` commun aux worktrees : chaque résultat gardé sous la clé des maillages, du source de son module et de la version de Blender. |
| `modele/beit_hamikdash_figures.py` | Les figurants de la visite, en troupes : chaque figure fait un geste que la Mishna lui donne, à la place qu'elle lui donne, et chaque parcours n'appelle que la sienne. Visite libre (`figures`) : la zerika à l'autel, deux Léviim qui jouent sur le Doukhan, un anshei ma'amad dans l'Ezrat Israël, le Lévi de garde à Nikanor. Tamid (`figures_tamid`) : kiddoush yadayim au Kiyor, montée du kevesh, zerika, salage des membres, bois de la ma'arakha, hatavat hanerot dans le Heikhal, douze Léviim et deux enfants au Doukhan, deux anshei ma'amad. Yom Kippour (`figures_kippour`) : le Cohen Gadol à chaque étape du seder ha'avoda, en habits d'or ou de lin selon l'heure — écoutant les anciens à la Lishkat Parhedrin, pleurant au Beit Avtinas avec les anciens de la kehouna, derrière le drap de lin aux tevilot, jetant le sang du tamid, sur son taureau, au tirage au sort, à la ma'hta, aux aspersions, aux cornes de l'autel d'or, sur le bouc émissaire, lisant la Torah, aux lampes de la Menora le soir —, et l'Azara prosternée face contre terre (*Yoma* 6:2), la langue d'écarlate de l'Oulam, rouge au départ du bouc, blanche à son arrivée au désert (*Yoma* 67a) ; chaque étape n'en montre qu'un (`figurants` dans `parcours.json`). Sim'hat Beit HaSho'éva (`figures_shoeva`) : la nuit de l'Ezrat Nashim. Korban Pessa'h (`figures_pessah`) : les groupes, les rangées de bazikhin, le sang de main en main, le Hallel, les crochets. Bikkourim (`figures_bikkourim`) : la montée des corbeilles, « Aromimkha », la lecture et la tenoufa. Souccot au matin (`figures_souccot`) : la libation de l'eau, les aravot, le tour de l'autel. Hakhel (`figures_hakhel`) : le roi sur la bima de bois, le rouleau de main en main, le peuple autour. Nazir et metzora (`figures_nazir`) : le nazir au foyer de sa lishka, le metzora au mikve et sur le seuil de Nikanor. Un rôle = un concept = une fiche. Corps MakeHuman (CC0), vêtus et animés, fidèles pieds nus (*Berakhot* 9:5) ; écrit `visite/<troupe>.glb` et `.json`. Ni le .blend ni le film ne les voient. Point d'entrée : la table `TROUPES` et l'export ; le code est dans `modele/figurants/`. |
| `modele/figurants/` | Le code des figurants : un module par troupe dans `troupes/` (`figures`, `figures_tamid`, `figures_kippour`…), et ce qu'elles partagent — corps MakeHuman (`corps`, `etoffes`), habillage et bigdei kehouna, ustensiles, bêtes, mise en scène et danse, rôles communs, animation. Un pied posé n'y glisse jamais : `demarche.py` mène la marche et la course, `appuis.py` les pas de qui se tourne, s'avance ou travaille ; `posture.py` se baisse juste assez pour que les mains arrivent ; `jupe.py` rend la robe au tissu, portée par seize colonnes d'os. |
| `modele/beit_hamikdash_gestes.py` | Les gestes des figurants : IK à deux os, mains et poignets, balancement, écriture des actions. Importé par le précédent. |
| `modele/beit_hamikdash_photographier_la_pose.py` | Pour un nouveau figurant pris en pose : ses photos de face et de dos, puis son volume, générés sur fal.ai (~0,70 $ en tout). Écrit `modele/figurants/poses/<pose>.{face,dos}.jpg`, et dans `<pose>.json` d'où vient chacun. |
| `modele/beit_hamikdash_detourer.swift` | Le masque du personnage sur sa photo, par Vision de macOS : un lin de la teinte du fond perdait sa silhouette au calage. |
| `modele/beit_hamikdash_caler_la_pose.py` | Pour un nouveau figurant pris en pose : retrouve la caméra de chacune de ses deux photos et relève les accroches entre photo et volume, dans son `.reperes.json`. |
| `modele/beit_hamikdash_prendre_en_pose.py` | Un figurant pris dans son geste : du volume généré d'après photo, tire une maille légère et ses cartes, où la photo de face et de dos est reprojetée. Lit `modele/figurants/poses/<pose>.{face,dos}.jpg` et `.reperes.json`, écrit `<pose>.glb`, que `modele/figurants/pris_en_pose.py` anime. Le volume brut (25 Mo) reste hors du dépôt, dans `render/realisme/poses_brutes/`. |
| `modele/beit_hamikdash_sondes.py` | La lumière que chaque figurant reçoit à sa place, cuite dans Cycles sur six faces, et sur la maille même d'un figurant pris en pose, ombres qu'il se fait et transparence de la peau comprises ; `<troupe>:<concept>` n'en cuit qu'une partie ; écrit les clés `lumiere` et `cartes` de `visite/<troupe>.json` et `visite/lumiere_des_figurants/<nom>.webp`. |
| `modele/beit_hamikdash_portes_fermees.py` | La lumière des vantaux que les avodot ferment, cuite sur leur baie ; écrit `visite/lumiere_des_portes/` et `visite/lumiere_des_portes.json`. |
| `modele/beit_hamikdash_sondes_du_sol.py` | La lumière que reçoit qui marche, cuite dans Cycles sur six faces, une sonde par cellule de `visite/visibilite.json` sur le Har HaBayit ; écrit `visite/lumiere_du_sol.json`. |
| `modele/beit_hamikdash_avodot.py`, `modele/figurants/avodot/` | Les avodot du jour, jouées de bout en bout : un module par avoda, chaque étape avec sa source, chaque cohen une suite d'actes (marcher, prendre, verser…) écrite dans `modele/figurants/partition.py`. Refuse d'exporter si un objet saute, si une main tient à côté, si deux cohanim se traversent ; signale qui attend plus de 15 s. Une pièce du Temple mise en mouvement (`modele/figurants/du_decor.py`) n'est pas exportée : sa fiche dit où la visite la découpe. Écrit `visite/avodot/<avoda>.glb` et `visite/avodot.json` |
| `modele/beit_hamikdash_marcheur.py`, `modele/beit_hamikdash_passants.py` | Ceux qui marchent hors de toute troupe : le cohen que le visiteur accompagne, et les passants de la vieille ville, tous juifs — kippa, talith, voile. Écrivent `visite/marcheur.glb` et `visite/passants.glb`. |
| `modele/beit_hamikdash_vie_de_la_ville.py` | Python pur : place entre les façades d'OpenStreetMap les étals, les toiles, le linge, les lanternes, les arcs, les pots et les chemins des passants. |
| `modele/beit_hamikdash_seir.py` | Le bouc émissaire de Kippour, en champ de distance comme le bœuf de la Mer (`modele/beit_hamikdash_shor.py`) — chèvre noire du pays, barbe, cornes en cimeterre ; écrit `modele/seir.blend`, que `modele/beit_hamikdash_figures.py` pose à côté du Cohen Gadol. Grille et polygonisation communes : `modele/beit_hamikdash_champ.py`. |
| `modele/beit_hamikdash_keruvim.py` | Les deux keruvim de la kaporet : enfants MakeHuman agenouillés, mains jointes, ailes plumées ; écrit `modele/keruvim.blend`, que le blockout lit. À relancer après toute modification de ce script, puis reconstruire la scène. |
| `modele/keruvim.blend` | Les deux maillages générés (à regénérer après toute modification du script précédent). |
| `modele/beit_hamikdash_parokhet.py` | Le motif tissé des deux Parokhot — deux grands keruvim face à face qui portent une couronne, deux lions assis entre leurs sabots —, lu d'un dessin validé redessiné sur fond vert par gpt-image-2 (`modele/tissages/`, source versionnée) — en carte : R = hauteur du bombé, (G, B) = face du tissage qui affleure, alpha = figure ; écrit `visite/matieres/parokhet_2048.webp` et `parokhet.json` (laines, dosages, palette), que la matière du blockout et le nuanceur de la visite lisent tous deux en coordonnées de rideau. À relancer après toute modification, puis reconstruire. |
| `modele/beit_hamikdash_satellite.py`, `modele/imagerie.py` | Tire du ciel ce qu'OpenStreetMap ne dit pas : couleur du sol (Copernicus Sentinel-2), arbres (Meta et World Resources Institute, CC BY 4.0), horizon jusqu'à 60 km (Mapzen Terrain Tiles). Écrit `modele/pays/teintes.npy`, `modele/pays/arbres_releves.npy`, `visite/lointain.bin` et `visite/matieres/lointain.webp`. |
| `modele/beit_hamikdash_sol_de_la_ville.py` | Peint le sol de Jérusalem (chaussées, pavé, cimetière du mont des Oliviers, part de ciel entre les maisons), sa couleur vue du ciel, et y plante ses arbres, depuis `modele/pays/` ; écrit `visite/matieres/sol_de_la_ville.webp`, `visite/matieres/teintes_du_sol.webp`, `visite/cimetiere.json` et `visite/arbres.bin` (~15 s, à relancer si `modele/pays/` bouge). |
| `modele/beit_hamikdash_gravures.py` | Les motifs des parois du Bayit — keruv, palmette, timora, fleuron, bouton, cordon, tresse, panneau. Le script dessine les guides de la timora, du fleuron et du bouton (composition et iconographie, en dômes et sillons) ; le keruv et la palmette n'ont pas de guide mais une esquisse validée (`modele/gravures/esquisses/`) ; les cinq **figures** sont ensuite taillées par gpt-image-2 (fal.ai) dans la manière de l'ornement judéen du Second Temple — ossuaires, portes de 'Houlda —, les tuiles taillées `modele/gravures/*.png` étant la source versionnée. Le **cordon, la tresse et le panneau ne passent par aucun modèle** : une torsade est une figure géométrique qu'un compas dit exactement, et surtout une tuile qui se RÉPÈTE le long d'une paroi doit s'aboucher au pixel avec sa voisine, ce qu'aucun modèle ne garantit deux fois de suite. Le tout compose l'atlas `visite/matieres/gravures_3072.webp`, neuf tuiles de 1024, toutes prises (luminance = modelé, distance au bord = volume), plus `gravures.json` : la silhouette de chaque motif, tracée sur la carte même. Sur l'or du Bayit le blockout pose chaque figure à cette silhouette en **saillie** de 0,10 ama, sa face aux UV qui visent la tuile ; sur la pierre des jambages il la taille 0,07 ama sous le nu, et le support perd le trou par un booléen. La matière et le nuanceur lisent le modelé. Une bande qui répète une tuile (`_bande_saillante`) n'est qu'UNE plaque dont le dessus se subdivise, là où des centaines de tuiles isolées auraient été autant d'objets. À relancer après toute modification, puis reconstruire — et `TAILLE_TUILE` / `TEXEL_GRAVURE` (`visite/matieres.js`) et le nom de fichier (`visite/nappes.js`) suivent la grille. |
| `modele/gravures/` | Les tuiles taillées (`keruv.png`, `palmette.png`, `timora.png`, `fleuron.png`, `bouton.png`), sources de l'atlas ; les esquisses validées du keruv, de sa tête et de la palmette dans `esquisses/` ; les guides des motifs qui en ont un dans `guides/`. `keruv_dresse.png`, hors de l'atlas, reste l'esquisse du keruv tissé de la parokhet. |
| `modele/beit_hamikdash_carte.py` | La rasterisation partagée des deux précédents : remplir un contour, bomber, creuser un sillon, fondre, tracer une silhouette, écrire le WebP. |
| `modele/beit_hamikdash_contours.py` | Les contours des figures — corps du keruv, bras, plis, crâne à deux faces, aile plumée, corolle, dattier à sept palmes — les rubans et le lissage de Chaikin qui en font des silhouettes. Importé par les deux scripts de cartes, dont les guides partagent ces figures. |
| `visite/` | La visite elle-même : page web où l'on marche dans le Temple et où l'on clique un élément pour savoir ce que c'est, avec sa source. |
| `.claude/skills/camera/` | Skill Claude Code + `camera.py` : déclare un plan, en rend les deux images clés et mesure son recouvrement, en une commande. |
| `.claude/skills/blender/` | Skill Claude Code : les incantations headless des huit scripts, et l'invariant « le script est la source, le .blend est l'artefact ». |
| `.claude/skills/fal-video/` | Skill Claude Code + `fal_image.py` / `fal_video.py` : stylise une frame clé et génère un plan sur fal.ai en ligne de commande. |
| `.claude/skills/fal-retouche/` | Skill Claude Code + `retouche.py` : corrige un défaut localisé d'une image validée sans regénérer le cadre. |
| `.claude/skills/mikdash/` | Skill Claude Code : banque de sources (*Middot*, *Tamid*, *Yoma*, Rambam) pour répondre cote en main plutôt que de mémoire. |
| `site/` | Les pages autour de la visite : accueil (`accueil.py`), fiches (`fiches.mjs`), journée heure par heure (`journee.mjs`), leur gabarit commun (`gabarit.mjs`), et `empreintes.py`, qui signe les URL de `dist/`. `construire_site.sh`, à la racine, assemble le tout. |
| `render/` | Sorties du film et de la musique, une étape du pipeline par dossier — voir ci-dessous. |

### Le dossier `render/`

Un dossier par étape, et rien à la racine :

| Dossier | Étape | Contenu |
|---|---|---|
| `render/blockout/` | 1 | rendus Blender 1920 × 1080 : `<caméra>_{debut,fin}.png` et `..._profondeur.png`. Ce sont les entrées de l'i2i. |
| `render/planche/` | 1 | planche de contrôle 640 × 360 + `planche.html` : première et dernière image de chaque plan, avec focale et frames. `planche.jpg` les assemble en une mosaïque. |
| `render/style/` | 2 | images clés stylisées (`fal_image.py`). |
| `render/video/` | 4 | les mp4 (`fal_video.py`). |
| `render/montage/` | 5 | les clips montés et leurs pistes. |
| `render/audio/` | — | la musique (`render/audio/musique/`, skill `elevenlabs-musique`) et les morceaux de référence. |

Le dossier est ignoré par git : ce sont des artefacts, ils se regénèrent. Seule
exception, `render/planche/planche.jpg`, versionnée pour s'afficher en tête de ce README.

L'export **remet `render.filepath` à vide avant de sauvegarder** le .blend. Sans quoi
n'importe quel rendu d'animation lancé ensuite déverse ses frames dans le dernier
dossier rendu, sous le nom du dernier fichier suffixé du numéro d'image.

### Le dossier `visite/`

Une page web où l'on marche dans le Temple à hauteur d'homme et où l'on clique un
élément pour obtenir sa fiche : nom hébreu, cotes en amot, et la source, en lien vers
le passage sur Sefaria. Le film montre le Temple ; la visite le laisse regarder.

Trois dossiers portent le dépôt : `modele/` bâtit le Temple dans Blender, `visite/` le donne à parcourir dans le navigateur, `site/` l'entoure de ses pages. `render/` reçoit ce qu'on tourne et ce qu'on chante avec — images clés, plans, montages, musique — et reste hors git.

| Fichier | Rôle |
|---|---|
| `visite/index.html` | La page. Aucune dépendance locale : three.js est chargé depuis un CDN. |
| `visite/visite.js` | Le chef d'orchestre : la scène, le chargement du Temple et l'habillage de ses matières, la barre, la boucle d'image, et ce qui relie les modules ci-dessous. |
| `visite/telechargement.js` | La descente d'un binaire et sa progression, dépaqueté s'il est en gzip : Netlify sert les `.glb` tels quels, `construire_site.sh` ramène `temple.glb` de 44 à 16 Mo. |
| `visite/ville.js`, `visite/ville.bin` | Jérusalem autour du Temple : `ville.bin` ne porte que le relief et les volumes des maisons (deux mégaoctets), maillés à l'arrivée, un maillage par tuile de 480 m. |
| `visite/matiere_de_la_ville.js` | Ses matières : appareil de pierre, fenêtres en creux, grilles, volets, portes et échoppes se calculent sur le mur, sans un triangle ; les rues, le pavé et la verdure se lisent dans `matieres/sol_de_la_ville.webp`. Les fenêtres s'allument quand l'astre faiblit. |
| `visite/ombre_de_la_ville.js` | L'ombre de toute la ville, tracée d'un coup quand l'astre tourne ; absente du profil très léger. |
| `visite/arbres.js`, `visite/arbres.bin` | Ses vingt et un mille arbres, placés d'après un relevé du ciel, instanciés : bouquets de feuilles de près, masse au loin. |
| `visite/lointain.js`, `visite/lointain.bin` | Le pays au-delà du relief, jusqu'à soixante kilomètres : désert de Judée, mer Morte, monts de Moab, en anneaux qui s'élargissent, aux couleurs du satellite. |
| `visite/tombes.js`, `visite/mesures_des_tombes.js`, `visite/cimetiere.json` | Le cimetière juif du mont des Oliviers : ses dalles se peignent sur le sol de loin et prennent leur volume de près (150 m au bureau, 60 sur téléphone), au même endroit. |
| `visite/vie_de_la_ville.js`, `visite/vie_de_la_ville.json` | Ce qui vit dans ses rues, maillé à l'arrivée, un maillage par carreau de 90 m, éteint au-delà de 260 m ; les seize lanternes les plus proches éclairent murs, pavé et passants. |
| `visite/passants.js`, `visite/passants.glb` | Ses passants : la place de chacun ne dépend que de l'heure, et seuls les plus proches prennent corps, douze au bureau, cinq sur téléphone. Téléchargés à l'approche de la ville. |
| `visite/marche.js` | Le marcheur : ses pieds sur le dallage, ses collisions, son vol libre, et la tête qu'il tourne. |
| `visite/ombres_mobiles.js` | L'ombre au soleil en deux temps : la carte du décor se garde tant que la fenêtre ne glisse pas, et ce qui marche — le cohen, les passants, les troupes — se trace par-dessus une copie, à chaque image. |
| `visite/coulisses.js` | Sur un écran tactile, la visite s'ouvre dès que les matières du premier regard sont prêtes (40 programmes sur 130 : 9 s au lieu de 37 à froid, au simulateur) ; les autres entrent à la file, ce qui manque sous les yeux d'abord, à commencer par ce qui tient le plus de place, puis le plus proche : liées par six, tracées une à une quand l'image se pose (`accalmie.js`), une doublure tenant leur place jusque-là (`doublures.js`) ; plus un tracé coûte sur l'appareil, plus le suivant attend un arrêt. Les sondes de reflet se prennent sur les doublures, puis une fois encore après la dernière matière. La marche, l'arrêt et les sondes se tracent au même format de cible : Metal prépare une matière par format, et les gelait une seconde fois en pleine marche. Un saut prépare sous le voile ce que l'œil va voir. |
| `visite/doublures.js` | Une matière qui attend en coulisse se montre par sa doublure : même teinte, même lumière cuite, même gravure et même salle reflétée, sans grain ni joints. Une quinzaine de tracés en préparent 440, sous le voile : le Temple est entier à la première image, avant tout personnage. Sans elle, il fallait préparer la matière en pleine marche ou laisser un trou. La Parokhet, dont le motif est toute la matière, entre en même temps qu'elles. Chaque doublure est jetée quand sa matière entre. |
| `visite/sommets_du_monde.js` | Les sommets d'un maillage dans le monde, en une table de nombres : l'ouverture y cale les assises, sépare le Heikhal et trouve les coupes de la Shoeva. |
| `visite/compagnon.js`, `visite/marcheur.glb` | Le cohen qui marche d'office devant le visiteur, sans bouton ni touche : il marche ou, en course, il court ; la caméra se tient droit derrière lui et rentre d'elle-même dans ses yeux là où la place manque, au seuil de l'Oulam, aux stations des parcours et hors du Har HaBayit. Absent au profil sobre. |
| `visite/demarche.js`, `visite/appuis.js`, `visite/elan.js`, `visite/regard.js` | La marche de qui n'a pas de partition — le cohen du visiteur, les cohanim qui passent, les passants : les jambes suivent la distance et non l'horloge ; le pied qui porte reste où il s'est posé, sur sa marche à lui ; le corps penche quand il part, freine ou tourne ; la tête se tourne avant les épaules. |
| `visite/jupe.js` | La robe de tous ceux qu'on voit de près : elle tombe de la taille, les jambes la poussent, elle se couche sur un genou levé et s'étale au sol. Ses os ne sont dans aucun fichier d'animation : sans ce module, elle reste raide. |
| `visite/lumiere_du_sol.js`, `visite/lumiere_du_sol.json` | La lumière du lieu où il marche, lue entre quatre sondes. |
| `visite/eclairage.js` | Les lampes du Temple — Menora, Arche, braises, feu de l'autel, mâts de la Shoéva —, les lueurs des salles closes (Lishkat HaGazit, arche de Wilson), l'astre dont l'ombre suit le visiteur, et le passage d'un moment du jour à l'autre : celui qu'un parcours demande, d'un coup sous le voile, ou celui du curseur et de l'heure qui passe, par étapes : la lumière tout de suite, les ombres et le reflet du ciel un pas par image. |
| `visite/figurants.js` | Les figurants, en troupes : celle de la visite libre et celle de chaque parcours, chargées à la demande, montrées station par station, libérées en partant ; pendant un parcours, celle de la visite libre rend ses textures au GPU. |
| `visite/avodot.js`, `visite/avodot/`, `visite/avodot.json` | Joue l'avoda de l'heure : un corps par cohen, qui garde son visage d'une avoda à l'autre, ne paraît que le temps qu'il sert, et ce qu'il tient avec lui ; qui passe sur le visiteur s'efface |
| `visite/pieces_du_decor.js` | Ce que le Temple bâtit et qu'une avoda met en mouvement (vantaux du Beit HaMoked et du Heikhal, Kiyor et roue de la mukhni, dalle des clefs) : découpé dans le décor, avec sa matière et sa lumière cuite, puis rendu à sa place |
| `visite/lumiere_des_portes.js` | Un vantail passe de sa lumière cuite de porte ouverte à celle de porte fermée en tournant. |
| `visite/nerot.js` | Les sept lampes de la Menora, éteintes et rallumées une à une selon l'heure |
| `visite/aupres.js` | « Y aller » : une place d'où l'on voit les mains de celui qui sert, ni collée à un mur ni derrière un dos ; elle le suit d'un arrêt à l'autre, le regard l'accompagne, et le retrouve quand un mur le cache plus de deux secondes |
| `visite/journee.js`, `visite/journee.json` | Les services du jour, leurs heures, leurs textes et l'avoda que chacun joue |
| `visite/cours_du_jour.js`, `visite/heure.js` | L'heure qui passe d'elle-même dès le voile levé, et sa fenêtre : le curseur, l'arrêt, et la frise des services, où l'on arrive une seconde après son début, quand quelqu'un y est entré |
| `visite/service_du_moment.js` | Le service en cours, en sous-titre : il dit chaque geste quand il commence, puis s'efface ; « Aller voir » y mène, la croix le tait jusqu'au service suivant ; au téléphone il tient sous le manche et les flèches |
| `visite/gestes_du_jour.js` | Quel geste du service se fait à cette heure, avec ou sans figurants pour le faire |
| `visite/frise_du_jour.js` | La journée en frise, une case par service, au doigt, à la souris et aux flèches du clavier |
| `visite/voix_du_jour.js`, `visite/voix/`, `visite/voix.json` | La voix qui dit chaque geste, une fois le son allumé : elle finit sa phrase avant la suivante, et se coupe quand on change d'heure. Artefacts d'ElevenLabs — `modele/voix_du_jour.py` les fait dire, et ne redit que ce qui a changé ; une langue sans enregistrement n'a pas de bouton |
| `visite/bouton_du_son.js` | Le bouton « Récit audio » de la barre, coupé à chaque arrivée ; au téléphone, où il n'a que son icône, une bulle le montre une fois et se touche comme lui |
| `visite/doubles.js` | Les figurants d'une même pose dans une troupe : une seule maille et un seul jeu de textures, chacun sa place, sa taille, son miroir et son moment du geste (`doubles` de `<troupe>.json`). |
| `visite/lumiere_des_figurants.js` | Éclaire chaque figurant par la lumière cuite de son lieu (`lumiere` de sa troupe), au lieu du ciel ouvert, et par sa propre carte s'il en a une (`cartes`). Sans ces clés, rien ne change. |
| `visite/ombre_de_contact.js` | L'ombre que chaque figurant pose au sol là où le soleil n'en trace pas : pieds et corps en capsules relues sur ses os à chaque image, multipliées dans la cible de l'occlusion de `chaine.js`, en un appel instancié. Force calée sur Cycles. Éteinte au-delà de 32 m ; absente des profils sans occlusion (minimale, sobre). |
| `visite/vues.js` | Où poser le visiteur, et vers quoi le tourner, pour une entrée, une vue de `reperes.json`, un élément ou un point visé sur le plan — le sol du niveau affiché, jamais un toit ni le dessus d'un mur, recalé à 3 m au plus. |
| `visite/designation.js` | Ce que le curseur ou le doigt vise dans la scène, et l'élément que l'initiation montre du doigt. |
| `visite/encyclopedie.js` | Le chargement des données : les concepts de la charnière fusionnés avec les trois relevés et leurs traductions. |
| `visite/passe_des_ombres.js` | Ce que la visite greffe sur la passe d'ombres de three — l'ombre de ce qui marche, celle des matières en coulisses, le retour de ce qui est voilé à l'œil —, reposé quand un contexte perdu revient : three en refait alors une neuve. |
| `visite/pannes.js` | Ce qui tourne mal : l'erreur de chargement qu'on affiche, et le contexte WebGL qu'un téléphone retire puis rend. |
| `visite/fil.js` | Rendre le fil de la page au navigateur entre deux tranches de calcul, ou le temps qu'il peigne une image. Tout ce qui se prépare visite ouverte (ville, arbres, lointain, figurants) y partage une seule tranche de 6 ms par image, à tour de rôle. |
| `visite/accalmie.js` | Attendre une image immobile, un temps donné au plus : le premier tracé d'une matière retient l'affichage un dixième de seconde, et ne se voit pas quand rien ne bouge. |
| `visite/collisions.js` | Les rayons de la marche, de l'œil et du doigt contre le décor : chaque pièce est coupée en deux jusqu'à des lots de 500 triangles, et seul un lot croisé reçoit son arbre, au premier rayon qui passe. Une pièce recoupée à l'ouverture se retrie d'abord, sinon `visibilite.js` ne reconnaît plus ses tuiles et ne voile plus rien. |
| `visite/corps_en_mouvement.js` | Ce que partagent les corps qui vont et viennent (compagnon, passants, cohanim en marche, avodot) : leur matière à eux, jamais écartés du cadre, et leur sphère prise au fichier au lieu d'être calculée os par os. |
| `visite/images_a_part.js`, `visite/decodeur.js` | Les images de la ville et des figurants, décodées une à une par un ouvrier et déjà ramenées à la mesure du profil. |
| `visite/pilotage.js` | Les commandes : clavier au bureau, manche du pouce gauche — montré en permanence, il vient sous le pouce — et regard du pouce droit au doigt. |
| `visite/recherche.js` | La recherche : la liste des éléments par zone, qu'un mot tapé resserre — nom, nom hébreu ou translittération, sans égard aux accents. |
| `visite/initiation.js` | Les premiers pas : regarder, avancer, interroger un élément — chaque geste montré là où il se fait et validé quand le visiteur l'a fait. Au premier passage, et depuis « Aide » dans la barre ; la carte de fin propose de suivre une visite guidée, les dix degrés de sainteté. Quitter le sol, monter et redescendre s'apprennent à part, la première fois qu'on décolle. |
| `visite/parcours.js`, `visite/parcours.json` | Les parcours guidés, au choix dans le menu « Visites guidées… » : le tamid du matin (neuf stations, Tamid 1–7), le seder ha'avoda de Yom Kippour (dix-sept stations, de la Lishkat Parhedrin au Heikhal du soir, Yoma 1–7), la nuit de Sim'hat Beit HaSho'éva (Soucca 5:1–4), le korban Pessa'h (7 stations, Pessa'him 5:5–10), les bikkourim (5 stations, Bikkourim 3:2–6), les dix degrés de sainteté (9 stations, Kelim 1:6–9, sans figurants), Souccot au matin (4 stations, Soucca 4:5, 4:9), Hakhel (5 stations, Sota 7:8) et le nazir et le metzora (5 stations, Middot 2:5 ; Nega'im 14:7–10). La visite marche seule d'une station à la suivante — au pas, ×2 ou ×4 — sauf vers les hauts qu'aucun escalier ne dessert (l'étage du Beit Avtinas, les tevilot du Sha'ar HaMayim et du Beit HaParva), rejoints en fondu, et dit ce qu'on y voit ; chaque station ne montre que ses `figurants` ; la fiche du concept attend derrière le lien « Lire la fiche » de la carte. Les stations, en amot comme `cinema.json`, portent leurs points de passage et leur source. |
| `visite/trajet.js` | Le pas du marcheur et le trajet d'une caméra qui marche seule : la vitesse, le sous-pas qui ne saute aucune contremarche, la polyligne des points de passage — ce que la marche libre, les parcours et le cinéma ont en commun. |
| `visite/champ.js` | Le champ de la caméra : serré à la marche, plus ouvert dans la course et le vol rapide. |
| `visite/cadrage.js` | D'où un élément tient entier dans le champ de l'écran : le recul le long d'un cap, borné. |
| `visite/plan.js` | Le plan : minicarte qui suit le visiteur ; la carte entière qu'elle ouvre, du Temple à la place du Kotel dans la vieille ville, en niveaux (surface, coupe du Heikhal où l'on entre en zoomant, souterrains), où un point visé pose une épingle et « Aller ici » y mène, tourné dans le sens du trajet. |
| `visite/gestes_du_plan.js` | La carte se manie comme une carte : glisser avec inertie, pincer, molette, double appui, flèches ; un appui bref vise un point. |
| `visite/aller_a.js` | « Aller à un lieu », dans la carte : entrées et lieux par zone, qu'un mot tapé resserre ; le choix y mène la carte et y pose l'épingle. |
| `visite/plan.json` | Le plan à plat, en mètres : polygones par catégorie (esplanade, cours, bâti, sanctuaire, autel, murs…) que la feuille de style teinte, coupes du Heikhal et des souterrains, et le point où poser le nom de chaque lieu vu d'en haut. Artefact — `modele/beit_hamikdash_plan.py` le dessine depuis le .blend. |
| `visite/plan_de_la_ville.json` | La ville autour, tirée d'OpenStreetMap par `modele/beit_hamikdash_plan_de_la_ville.py` : bâtiments, verdure et rues par tuile, murailles, et les noms des rues en trois langues, chacun avec la ligne où il se couche |
| `visite/fiche.js` | La fiche d'un concept : panneau latéral au bureau, tiroir à deux crans au doigt, et les liens Sefaria. |
| `visite/qualite.js` | Le profil de rendu — ombres, occlusion, grain, définition — selon ce que la machine tient. « Élevée » n'est pas le même profil au doigt et à la souris : celui d'un ordinateur réserve 1,3 Go et fait tomber un iPhone, celui d'un écran tactile en garde les matières fines et les figurants pour 790 Mo, et ne paie le miroir du dallage et l'occlusion à douze prises qu'à l'arrêt. Au profil léger, les cartes de lumière cuite et l'atlas des gravures sont ramenés à 1024, les textures des figurants à 512 : un iPhone perd son contexte WebGL passé quelques centaines de mégaoctets. Les lampes du sanctuaire y gardent leurs ombres, en cartes de 256 : sans elles la ménora éclairait le Kodesh HaKodashim à travers le mur. Sous lui, le profil très léger, pour le téléphone qui ne tient pas le léger : cartes à 512 et figurants à 256, nappes photographiques à 512, parokhet à 1024, pays simplifié (`visite/pays_leger.glb`, 750 000 triangles au lieu de 1,14 million, écart de 32 cm sur le relief) — c'est le pic du chargement qu'iOS juge, et ce qui l'abaisse en perdant le moins —, écran à sa définition CSS au plus, ni occlusion, ni halo, ni rayons, niveaux de détail à deux pixels d'écart, fumée à huit pas. Y partent d'emblée les tactiles à 4 Go ou moins (`deviceMemory`, que seul Chrome d'Android donne) ; un iPhone ne dit rien de lui, et n'y tombe qu'à l'usage — contexte WebGL perdu, ou rythme resté au dernier palier de définition sous la moitié des 30 images par seconde qu'un téléphone vise —, retenu pour la visite suivante. Avant cela, au premier passage d'un tactile, un banc lie dans un contexte jetable le vrai programme de `Pierre_claire` (`visite/banc.json`, 150 Ko, recapturé par `banc.py` du skill `mobile`) : liaison finie sous 40 ms — 10 à 20 sur un iPhone et le simulateur — on part au léger ; pas finie — 60 ms à 4,8 s sur l'iPad de 2017 qui perdait son contexte au cinquantième programme — on part au sobre, retenu, sans crash d'abord. Une liaison lente se rejoue, jusqu'à trois : une machine vive dépasse les 40 ms un rechargement sur dix, quand le processus graphique défait encore la page d'avant (3 sur 28 au simulateur d'iPhone, 0 sur 40 depuis), et seule la lenteur répétée envoie au sobre. Avec `KHR_parallel_shader_compile` chaque liaison ne bloque jamais plus de 40 ms ; sans elle, c'est la liaison elle-même qui est chronométrée. La bascule joue dans les deux sens : le très léger tenu une minute à son premier palier repart au léger à la visite suivante, et une remontée ratée deux fois ne se retente plus. Sous le très léger, le profil sobre, pour l'appareil qui perd son contexte en compilant les nuanceurs de matière — un iPad de 2017 n'en garde qu'une quarantaine de gros, et le sobre en compile 22 : seules la pierre, le dallage, le métal et l'étoffe gardent leur appareil, les autres familles sont lisses ; ni pays, ni figurants, ni MSAA — le FXAA reste seul sur les arêtes —, ni nappes photographiques, ni ombre des lampes du sanctuaire, ni sondes de reflet — l'or du Heikhal et des cours reprend le reflet du ciel, que la lumière cuite atténue —, et rien ne se trace au-delà de 150 m de l'œil : du Temple on ne trace plus le Kotel, caché par les murs, et de la place du Kotel le Heikhal ne dépasse plus de la muraille. Les crans se descendent et se remontent un à la fois. `?qualite=` ne retient rien. Le visiteur peut aussi choisir son profil dans la barre (« Qualité de l'image », sous « ⋯ » en écran étroit), dans une fenêtre où chaque profil porte une pastille — verte s'il est au niveau que la machine tient ou en dessous, orange un cran au-dessus, rouge au-delà : le choix est retenu, la visite se recharge à la même place et à la même heure, et le choix manuel coupe les bascules automatiques. Aucun profil n'est interdit : un choix manuel sous lequel le contexte est perdu descend d'un cran à la visite suivante, et rend la main à l'automatique sous le dernier. `comparer.py` du skill `mobile` mesure l'écart d'un profil à l'autre. |
| `visite/tuiles.js` | Le découpage d'un maillage en tuiles, partagé par `detail.js` et par `.claude/skills/publier/ranger.mjs`, qui range d'avance leurs triangles dans `temple.glb` : la visite s'ouvre sans construire ses arbres de collision, qui se font au premier rayon ou à la file. |
| `visite/detail.js`, `visite/simplification.js` | Les niveaux de détail : chaque maillage découpé en tuiles, chaque tuile allégée en niveaux (meshoptimizer, dans deux Workers, après l'ouverture, sur ses seuls sommets), et rendue au plus léger dont l'écart tient sous un pixel. Les Workers sont congédiés une fois la file vide : un tas WebAssembly ne rend jamais sa mémoire, et gardés ils pesaient 400 Mo sur iPhone. Les maillages d'origine restent, cachés, pour les rayons. |
| `visite/echelle.js` | La définition qui suit ce que la machine tient : des paliers du profil (un téléphone part de la définition de son écran CSS et vise 30 images par seconde, le bureau 60 : il monte jusqu'à 1,5 tant que le palier du dessus les tiendrait, au prorata de ses pixels, et ne descend que sous elles, une montée de trop se jugeant en trente images), jugés sur la médiane des 120 dernières images — une image figée par un chargement ne fait plus perdre un palier —, et une remontée ratée qui attend deux fois plus longtemps avant de se retenter — sans quoi l'échelle battait entre deux paliers toutes les trois secondes. |
| `visite/matieres.js` | Les matières : l'appareil de pierre écrit en coordonnées de monde comme dans Blender, et les nappes photographiques posées par-dessus. |
| `visite/nappes.js` | Les cinq jeux de scans, chargés en 1024 ; aucun au profil sobre. |
| `visite/matieres/` | Les scans eux-mêmes, en 1024, la carte tissée des Parokhot et l'atlas des gravures avec ses silhouettes. Artefacts — `modele/beit_hamikdash_nappes.py`, `modele/beit_hamikdash_parokhet.py` et `modele/beit_hamikdash_gravures.py` les refabriquent. |
| `visite/ciel.js` | Le ciel : d'où vient la lumière, ce que le métal réfléchit, ce qui éloigne les plans. Le dôme vu porte un voile et des cirrus à chaque moment sauf avant l'aube : leurs deux bruits sont cuits une fois dans une texture (1024 au profil élevé, 512 ailleurs), refaite après une perte de contexte, et le dôme ne fait que la lire. Les reflets du métal ne les montrent pas. |
| `visite/reflet_du_dallage.js` | Trois dallages reflètent ce qui les entoure : la pierre de l'Azara et de l'Ezrat Nashim, l'or du Heikhal. Un seul miroir, posé sous le sol où l'œil se tient : ce qui s'y voit est rendu une seconde fois, à demi-définition, et le sol le lit d'autant plus flou que la chose est haute. Ce flou se lit dans une pyramide réduite niveau par niveau sous un noyau 1-3-3-1, deux textures se réduisant l'une depuis l'autre : sous les mipmaps du GPU, réduits en boîte, un reflet flou avançait par crans pendant que le décor glissait — en tournant par pas de 0,6° dans l'Ezrat Nashim sous Safari, de 4,2 à 16,4 px par pas pour un décor à 10,4–11,2, contre 6,8 à 10,9 avec la pyramide. Elle coûte 2 ms par image dans l'Ezrat Nashim sous Chromium (18,8 → 20,8), une à deux images par seconde en marche sous Safari. Chaque dallage a son lobe, l'étalement du reflet, et sa force, la part du reflet dans ce que le sol renvoie : l'or poli du Heikhal reflète net (0,15 et 0,6), la pierre des cours, sèche et polie par les pas, n'en garde qu'une lueur (0,6 et 0,3) — net ou entier, il faisait un sol mouillé de pluie. Au profil élevé seulement. Sur un téléphone il ne s'allume qu'à l'arrêt, et seulement une fois ses matières préparées une à une : au premier arrêt elles se préparaient toutes dans la même image. Il coûte par dessin et non par pixel, et surtout par changement de matière : il se trace donc avec une poignée de matières épurées, une par teinte voisine, au lieu d'une par maillage — ce que la sonde du Heikhal éclaire y garde son reflet de salle et sa lumière cuite. Tracé une image sur deux il coûtait moins (en rétina, 59 images par seconde dans l'Azara contre 62 sans miroir) mais gardait une image de retard sur l'œil ; tracé à chaque image, 53 dans l'Azara, 40 à 55 dans l'Ezrat Nashim, 48 à 59 dans le Heikhal. Dans les cours, où le reflet est flou, le décor fixe se trace d'une seule matière, sa teinte portée par les sommets (`uni`, quatre octets par sommet) : c'est le nombre de matières qui coûtait, pas les pixels ni les dessins — en rétina dans l'Azara, à la définition 0,6 sous synchro, 57 images par seconde et une image manquée sur cinq avec 64 matières, 70 et une sur seize avec 12, contre 77 sans miroir. Le régulateur ne lâche plus le miroir : seule la définition cède, jusqu'à 0,6 au profil élevé. |
| `visite/feu_de_l_autel.js` | Le feu de l'autel : les flammes de chaque ma'arakha et la colonne de fumée de la grande, parcourues en volume à demi-définition par une passe de `chaine.js`, que la profondeur de la scène coupe derrière les murs. De nuit, l'air rougit autour de la grande ma'arakha et s'éteint à dix mètres, intégré exactement le long du rayon, sans pas à marcher. Nul aux profils très léger et sobre, qui n'ont pas cette passe. |
| `visite/lueurs.js` | Les lueurs de cinéma : l'étalonnage, le halo, l'air et les nuées que règle chaque lumière — cour au soleil, salle d'or, nuit du feu. Une salle couverte garde l'étalonnage neutre. `window.__lueurs(0)` les coupe et rend l'image que `realisme` compare à Cycles ; les profils très léger et sobre n'ont que celle-là. |
| `visite/nuee.js`, `visite/escarbilles.js`, `visite/poussieres.js` | Les escarbilles que la grande ma'arakha jette dans la nuit, les poussières de la nef du Heikhal et celles des rais de soleil, lues dans la carte d'ombre lointaine : des points animés dans leur nuanceur, en un appel par nuée. Ils se tracent hors de la scène, après le feu : ni son voile ni les sondes de reflet ne les prennent. |
| `visite/jour_de_la_porte.js` | Du dedans du Heikhal, la lumière que sa porte traîne dans l'air sombre : un flou radial depuis la baie, au quart de la définition, sauté dès qu'on lui tourne le dos. |
| `visite/chaine.js`, `visite/profondeur_de_la_scene.js` | La chaîne d'image : occlusion ambiante aux deux échelles, halo, rayons de l'astre dans l'air des cours (marchés dans la carte d'ombre lointaine), anti-crénelage, étalonnage. Le décor ne se trace qu'une fois par image : occlusion, fumée, feu, rayons et flou de bougé relisent la profondeur que la scène vient d'écrire, la normale s'en déduisant des pixels voisins. |
| `visite/visibilite.js`, `visite/visibilite.json`, `visite/visibilite_ville.json` | La visibilité précalculée : l'enceinte du Har HaBayit et la place du Kotel sont découpées en cellules de 8 amot sur 2 m d'étage, et de chacune les tuiles du Temple, les maisons, les collines et les bois qu'aucun regard n'atteint ne se tracent pas (de la place du Kotel, 2,3 millions de triangles tombent à 0,7) — pour l'œil seulement, les ombres, le miroir du dallage et les sondes gardant le décor entier. Hors de ces deux zones, en vol, ou l'œil à plus de 30 cm des hauteurs regardées, tout se trace. Les tuiles se reconnaissent à leur géométrie : une seule qui manque ou a changé, et rien ne se voile. `visibilite.mjs` du skill `publier` recuit les fichiers après chaque export de `temple.glb` (`--ville` pour la ville, `--zone place_kotel` pour la place) — un œil tous les 2 amot sur chaque sol libre, et un au ras de chaque mur, parapet ou bord de toit, six regards chacun, trente minutes — et `--verifier` le confronte à des yeux tirés au hasard : 24 tuiles voilées à tort sur 181 000, toutes de 26 pixels au plus hors un œil perché sur une corniche. |
| `visite/ombres.js` | La carte d'ombre et sa pénombre, qui s'élargit avec la distance au bloqueur ; la carte lointaine du Har HaBayit, refaite par bandes quand l'heure change. Et la boucle des lampes, qui donne au jour et à la nuit les mêmes nuanceurs. |
| `visite/occlusion.js` | Charge les cartes cuites : la lumière indirecte, posée en `lightMap`, et l'occlusion, en `aoMap`. |
| `visite/adaptation.js` | L'œil qui s'habitue : l'exposition monte à mesure que le ciel se ferme autour du visiteur. |
| `visite/sonde.js` | Le reflet du Heikhal : la salle rendue une fois depuis le milieu des kelim, éclairée par la seule Menora, remplace le ciel pour ce qui s'y trouve. |
| `visite/concepts.json` | **La charnière.** Un concept par entrée : son identifiant, sa zone, les préfixes de noms d'objets Blender qui lui appartiennent, et `lieu` quand on s'y tient — la barre en donne alors le nom et le plan le dessine. |
| `visite/contenu_a.json`, `_b`, `_c` | L'encyclopédie : résumé, cotes, sources. Trois fichiers parce qu'ils ont été relevés en trois passes ; le viewer les fusionne au chargement. |
| `visite/contenu_a.en.json`, `.he.json`… | Les traductions de l'encyclopédie, un miroir par fichier et par langue. Le français fait foi. En hébreu, une citation est le texte original relevé sur Sefaria, jamais une retraduction du français. |
| `visite/textes.json` | Par langue : son nom, son sens d'écriture, les textes de l'interface, les zones, les points d'entrée et les titres des œuvres citées. |
| `visite/langue.js` | La langue : le choix au premier passage, retenu dans le navigateur, et le sélecteur à drapeau de la barre. |
| `visite/memoire.js` | Ce que le navigateur retient d'une visite à l'autre — la langue, l'initiation suivie —, sans casser quand le stockage est refusé. |
| `visite/temple.glb` | Géométrie exportée, compressée meshopt. Artefact — se regénère, et son poids avec : l'export l'annonce en dernière ligne. |
| `visite/reperes.json` | Emprise de chaque concept, entrées de « Aller à un lieu… » sur le plan, vues que « Chercher » prend pour les concepts que le recul automatique cadre mal (les gros volumes, les creux souterrains), et position des flammes de la Menora, cartes de lumière et d'occlusion et couche UV de chacune. Chaque entrée ou vue nomme ce qu'elle `cadre` ; sans position, le navigateur recule jusqu'à le faire tenir dans le champ. Artefact. |
| `visite/lumiere/` | Une carte de lumière indirecte par concept d'architecture, WebP. Artefact de l'export. |
| `visite/occlusion/` | Une carte d'occlusion par concept que l'export n'a pas cuit en lumière, WebP. Artefact de l'export. |

```bash
$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_visite.py -- --lumiere tout   # regénère temple.glb, reperes.json, lumiere/
cd visite && python3 -m http.server 8777                       # puis http://127.0.0.1:8777/
```

Un serveur est nécessaire : la page est un module ES, `file://` ne la charge pas.

**En ligne.** Netlify déploie ce dépôt sur https://bethhamikdach.com à chaque push sur
`main` : `construire_site.sh` assemble `dist/` — les pages de `site/` et la visite filtrée
sous `dist/visite/` —, `site/empreintes.py` appose sur chaque URL d'asset l'empreinte de son
contenu (`visite.js?v=03a1168a`), et `netlify.toml` dit le reste : les pages se revalident
à chaque visite, tout ce qu'elles citent est `immutable`. Une modification se voit donc
sans vider le cache, sur mobile comme ailleurs. La visite est servie à `/visite/` ;
l'accueil (`site/accueil.py`) montre d'abord la journée du Temple, dix services à leur heure,
puis les lishkot : une plongée sur les cours porte un repère par chambre, à sa place dans
l'image (`CHAMBRES` dans `site/accueil.py`, que `images_accueil.mjs` recalcule quand on
recadre). Viennent les degrés de sainteté sur une scène épinglée — chaque vue se fond dans la
suivante au fil du défilement (animations CSS au défilement, repli en fondu par classes
ailleurs), la nuit tombe degré après degré, et le Kodesh HaKodashim monte du noir sous une
fumée qui dérive —, chaque légende menant à la visite en `?vue=<degré>`. `/journee/`
(`site/journee.mjs`) donne tous les services heure par heure, lus dans `visite/journee.json` ;
chacun ouvre la visite à son heure, `?service=<id>`. Toutes les images du site sont prises
dans la visite (`images_accueil.mjs`, `images_services.mjs`, `images_fiches.mjs`, skill `publier`).
Le mode `?cinema` (`visite/cinema.js`, parcours dans
`visite/cinema.json`) fait marcher la scène seule ; l'accueil ne s'en sert plus.
`?qualite=basse` force le profil léger depuis un bureau — c'est ainsi qu'on vérifie le
rendu du téléphone sans téléphone sous la main ; `?qualite=minimale` force le très léger,
`?qualite=sobre` le sobre, `?qualite=haute` fait l'inverse. Pour
Safari d'iPhone lui-même, le skill `mobile` (`.claude/skills/mobile/`) ouvre la visite dans
le simulateur iOS avec une sonde qui rapporte erreurs, pertes de contexte, rythme, mémoire
GPU et empreinte des processus WebKit, et la pilote depuis le terminal.
Un iPhone à court de mémoire retire son contexte WebGL. Quand le navigateur le rend, la
visite reprend sur place : cartes de lumière rechargées (elles sont relâchées une fois
envoyées, et revenaient noires — les ombres de l'Ezrat Nashim tournaient au noir d'un
coup), environnements et ombres refaits. Perdu pendant le chargement, ou pas rendu en
cinq secondes, elle se recharge d'elle-même une fois, et dit ce qui se passe si ça
recommence dans les deux minutes.

**Au doigt.** Un manche se montre en permanence à gauche de l'écran ; le pouce gauche
le prend là où il touche et marche à sa course ; pousser au-delà du cercle, c'est
courir. Le pouce droit tourne la tête. Un appui bref interroge l'élément touché. La fiche monte alors du bas en deux crans, l'aperçu laissant voir l'élément
dont elle parle ; en paysage, où c'est la hauteur qui manque, elle redevient un panneau
latéral.

**Le champ.** Fixé à l'horizontale et non à la verticale : le champ vertical d'un
écran 16/9 ne laisserait que 26° de large à un téléphone tenu debout. À la marche, 20 mm
en équivalent 24 × 36 (24 debout) ; dans la course et le vol rapide il s'ouvre peu à peu
jusqu'à 17 mm (21 debout), puis se resserre à l'arrêt. Qui a demandé moins de mouvement
garde le champ de la marche. Une vue se cadre toujours pour le visiteur arrêté.

**La matière.** Le blockout n'a pas d'UV — `export_texcoords=False` — et n'en aura pas :
ses volumes sont refusionnés par concept à chaque export, et aucun dépliage n'y
survivrait. Tout se pose donc sur la position de MONDE, en projection triplanaire, et
sur le seul nom de la matière exportée. Trois couches se superposent : l'appareil est
*écrit* — assises de 4 amot, joints creusés, rangées du dallage, tout ce qui a une cote
et une source —, la nappe photographique porte le grain, et une seconde échelle cinq
fois plus lente casse la répétition du carreau.

La photo n'apporte jamais sa couleur, seulement son ÉCART : elle est appliquée en
rapport à sa propre moyenne, et son chroma est bridé famille par famille. Sans ce frein,
le dallage de l'Azara se couvrait des lichens verts du calcaire scanné. La teinte reste
ce que Blender et les bancs du meleke ont décidé — c'est aussi ce qui fait qu'une
retouche dans la scène ne demande jamais de retoucher une image.

Six jeux, tous CC0, refabriqués par `modele/beit_hamikdash_nappes.py` : *worn_rock_natural_01*,
*beige_wall_001*, *hinoki_planks* et *rough_linen* de [Poly Haven](https://polyhaven.com),
*Metal007* et *Marble001* d'[ambientCG](https://ambientcg.com). 2,3 Mo en 1024, téléphone compris. L'or
n'en tire que son terni : une feuille BATTUE a des creux, et
une tôle scannée n'en a pas — le martelage est écrit, comme l'appareil.

**Les arêtes.** Le blockout porte ses chanfreins sur toute l'architecture, et l'export les
cuit tous, à UN segment : une pierre de taille a un arêtier, pas un congé. Les six
collections qu'on longe à bout de bras — Mizbea'h, Oulam, Heikhal, Kodesh HaKodashim, Aron,
kelim — les avaient seules ; l'Azara, l'Ezrat Nashim, les lishkot et le Har HaBayit sortaient
en arêtes vives, et c'est justement là qu'on marche le long des murs, des portes et des
marches.
La visite les ramène à **0,03 ama** (`LARGEUR_CHANFREIN`), kelim et Aron gardant leurs
0,015 : à 0,06, la largeur du film, le chanfrein couvre trois ou quatre pixels à quelques
mètres, éclairé à mi-chemin entre ses deux faces, et se lit en dégradé mou — un congé. À 0,03
il redevient un liseré franc. Les normales n'y sont pour rien : les faces restent plates
jusque dans le .glb.
Le « un segment » ne tenait pas : le graphe de dépendances était lu avant le passage à un
segment, et rendait encore les deux du blockout. Corrigé, les six collections d'origine
coûtent deux fois moins, ce qui paie les quatre nouvelles. Mesuré sur un export sans
occlusion : de 2 563 000 à 2 025 000 triangles, et de 22,7 à 18,9 Mo.

**La lumière.** Ce qui restait de « vieille 3D » ne tenait plus à la matière mais à la
formation de l'image. Quatre choses, mesurées avant d'être crues.

Le soleil était à **38°** au-dessus de l'horizon : il éclairait les surfaces au lieu de
les raser, et tout le relief acquis — assises, joints, chanfreins, grain des nappes —
recevait la même clarté. Il est à **20°**, et rien ne coûte moins cher qu'un vecteur.
Plus bas encore, le dallage ne recevrait plus qu'un quart du soleil et l'ambiance
reprendrait le dessus ; le rapport soleil/ciel est donc rouvert en même temps (3,1 contre
0,30) et le soleil réchauffé, comme le fait l'atmosphère qu'il traverse plus longuement.

Le brouillard commençait à **220 m**. Dans l'Azara rien n'est à plus de soixante : son
facteur valait exactement zéro sur toute vue de cour, un mur à quarante mètres avait le
contraste d'une marche à deux, et l'œil lisait une maquette. Avancé à six mètres, il restait
un brouillard linéaire : la même teinte à la même distance dans toutes les directions, 2 %
à soixante mètres, et un calque gris sur le lointain.

C'est maintenant **de l'air** (`brumer`, dans `ciel.js`). Sa densité vaut **0,004 par
mètre** au dallage de l'Azara et décroît en exponentielle avec la hauteur (**110 m** pour en
perdre les deux tiers) ; elle est intégrée analytiquement le long de chaque rayon, sans
volume ni pas de marche — un mur à soixante mètres garde 80 % de son contraste, les
portiques d'en face 40 %, et vu d'en haut leur pied se voile plus que leur faîte. À 0,0018,
essayé d'abord, l'Oulam vu de l'Ezrat Nashim gardait le contraste du premier plan. Ce que
l'air cache se remplace par **le dôme qu'on voit, dans la direction regardée** — le même
dégradé, écrit une fois (`degradeCiel`) — et non par une couleur : au loin le voile rejoint
le ciel exactement, et l'horizon se fond au lieu d'y tracer une ligne. Un effacement de 620
à 880 m finit le travail avant que la caméra ne coupe à 900.

Près de l'œil, le voile n'a pas la même couleur des deux côtés du ciel — la brume diffuse
vers l'avant : regardée dans l'axe du soleil elle est claire et ambrée, dos à lui plus
froide que le ciel qui la nourrit. C'est cet écart qui fait lire une distance, pas le voile ;
il s'éteint à mesure que l'air s'épaissit, pour que le lointain retombe sur le ciel.

Les chunks `fog_*` de three sont remplacés à la source : pierre, or, étoffes et figurants
passent par le même air, et la sonde du Heikhal l'éteint toujours en coupant `scene.fog`.
Le rayon s'y tire de la position vue, que toute matière écrit, skinnée ou non. Sous un
toit ou sous terre, la densité descend à zéro : cet air-là ne voit pas le ciel. Laissé à
0,004, il posait au fond de la mesiba un voile bleu-gris sur la roche noire, et grisait
l'ombre du Heikhal vue depuis l'Oulam. Elle suit **l'ouverture au ciel que l'œil mesure
déjà** (`adaptation.js`), et non une liste de concepts écrite à la main : cette liste-là
avait oublié les lishkot couvertes, et le voile y couvrait le cèdre du lambris — mesuré
dans la Lishkat HaGazit, un panneau rendait 14/17/23 en sRGB, bleu, contre 4/3/2, brun,
l'air éteint. Une salle se ferme donc quand son ciel se ferme, et un portique n'en perd
que ce qu'il en cache.

L'environnement que le métal réfléchissait n'avait **pas de soleil** : un dégradé à trois
couleurs, sans disque et sans horizon franc. Un métal dont le reflet ne contient aucune
image se lit en plastique jaune, et c'est ce que l'or rendait. Le dôme d'éclairage porte
maintenant un soleil ÉLARGI à trois degrés — un demi-degré ne couvre pas un texel de la
cube-map et ne survit pas au filtrage PMREM — et un horizon resserré, les deux seules
choses qu'un métal doit réfléchir pour en être un.

Enfin, `antialias: true` sur le moteur ne servait à **rien** : il ne vaut que pour le
tampon d'écran, dans lequel la chaîne de post-traitement n'écrit jamais. Toute la visite
sortait crénelée. L'anti-crénelage est passé en fin de chaîne, après le tonemapping :
un multi-échantillonnage de la cible du composeur coûterait 165 Mo sur un écran retina et
ne dirait rien du crénelage qui ne vient pas de la géométrie — celui de l'occlusion,
calculée en demi-résolution, ou celui du disque solaire.

**Le contact, la pénombre, le grain.** Ce qui précède corrigeait des fautes. Ce qui suit
est ce qui fait lire une photographie, et rien de tout cela ne se remarque une fois là :
on remarque son absence.

L'occlusion ambiante avait UN rayon, 1,8 m. Il dit « ce coin est un coin » ; il ne dit
rien du pli de trois centimètres où la contremarche rencontre le giron, où le fût pose
sur sa base, où court le joint d'une assise — et sans ce trait-là deux surfaces qui se
touchent restent deux aplats posés l'un contre l'autre. Un **second rayon de 8 cm**
partage les directions du premier : la seconde échelle ne coûte qu'une prise de plus par
direction. Il s'éteint dès 12 m, où il vaut moins d'un pixel de la passe en
demi-résolution et où le pas du demi-flottant dépasse le rayon lui-même.

Ces deux rayons disaient juste, mais trop bas : sous les lampes d'une salle, un banc
restait posé sur son plancher sans y tenir. Le grand rayon est passé à 1,5 m et le
contact à 25 cm, l'un et l'autre trois fois plus forts ; la loi est exponentielle, pour
qu'une force au-dessus de 1 ne passe pas sous zéro ; le contact s'éteint entre 14 et
30 m. Le plein soleil efface sept dixièmes de la grande occlusion et quatre du contact :
entières, elles salissaient les aplats qu'il éclaire de face.

Trois fois plus forts, c'était trop : la lumière cuite porte déjà l'ombre des coins, et la
passe la comptait deux fois. À l'ombre, les moulures, les bancs et les balustres
traînaient une auréole noire que Cycles ne montre pas. Le grand rayon est revenu de 2,4 à
0,5 et le contact de 2,2 à 0,9 ; un objet à plus de deux rayons devant un fond ne
l'assombrit plus ; le flou de la composition lit la distance de chaque voisin, et
l'occlusion d'un objet ne déborde plus sur le ciel ni sur le mur derrière lui.

Les ombres portées avaient la même dureté partout : le pied d'une colonne et la crête
d'un mur à quarante mètres y avaient un bord aussi net l'un que l'autre. Le soleil fait
un demi-degré, et l'ombre qu'il porte s'élargit d'un centimètre par mètre séparant
l'objet de ce qui le reçoit. `visite/ombres.js` lit la distance de ce qui bouche le
soleil, et c'est elle qui donne la largeur du bord — un contact reste tranchant, l'ombre
d'une façade de cinquante mètres ne l'est plus. three n'offre
pas de point d'entrée : on renomme SA fonction dans son propre morceau de nuanceur, et
le module **échoue bruyamment** si une version future change ce nom, plutôt que de rendre
des ombres dures sans le dire.

Cette carte est une fenêtre serrée de quatre-vingts mètres, qui suit le visiteur : hors
d'elle il n'y avait pas d'ombre du tout, et celles de l'Ezrat Nashim naissaient d'un
trait à quarante mètres. Une seconde carte, deux fois plus large que haute, tient tout
le Har HaBayit entre ses murs, à quinze centimètres le texel. Le Temple ne bouge pas :
elle se trace une fois par moment du jour — le décor seul, sans figurants, tuiles
nivelées — et ne coûte ensuite aucune passe de géométrie. Les deux se fondent sur les
six derniers mètres de la fenêtre. Chaque prise s'y compare au plan de la face plutôt
qu'à un biais constant : sous un soleil de vingt degrés, celui qu'il faudrait au dallage
décollerait toutes les ombres de leur pied. Elle prend une unité de texture à chaque
nuanceur, et la nuit de Sim'hat Beit HaSho'éva en est à quinze sur seize.

La pénombre se rendait d'abord par douze prises tournées d'un angle tiré du pixel : le
bord sortait en trame, et la trame, attachée à l'écran, glissait sur la pierre à chaque
pas. Les deux cartes se lisent maintenant sur un carré de quatre texels de côté pondérés
en tente, ancré dans le monde. La fenêtre donne le bord net, douze centimètres ; la
carte lointaine le bord large, quarante-cinq, et la distance du bloqueur ; on passe de
l'une à l'autre avec cette distance. Ce que la carte lointaine ne voit pas — un denticule,
un balustre, un figurant — garde donc le bord net, même porté de loin.

Les deux cartes du soleil se tracent par la face tournée vers lui, et non par l'arrière
comme three : sous un bandeau de façade, l'ombre est plus mince qu'un texel, et par
l'arrière elle sortait en dents de scie ou en pointillé. Ce qui l'empêche de s'ombrer
elle-même, c'est la lecture au plan de la face. Les lampes, lues sans ce plan, gardent
la face arrière — le sol du Heikhal se striait sinon —, et le profil léger aussi.

La grille des deux cartes est cisaillée sur les murs (`grilleSurLesMurs`) : un axe suit
les arêtes est-ouest, l'autre les arêtes nord-sud, à surface de texel égale. En biais
dans la grille, l'arête d'un bandeau y montait en marches d'un texel, et son ombre de dix
centimètres ondulait d'autant. three refait la projection de l'œil en créant sa carte :
le cisaillement vit dans `updateProjectionMatrix`, pas dans la matrice seule.

Enfin le **grain**, qui ne correspond à rien de physique ici : rien ne le produit, aucune
source ne le demande. Il est là parce que l'absence de grain est ce qui reste de plus
reconnaissable dans une image de synthèse — une surface parfaitement propre n'existe dans
aucune photographie. Avec lui, une bascule de teinte sur la clarté (ombres au froid,
lumières au chaud, ce que le nuanceur de matière fait déjà là où il connaît les deux) et
un vignettage.

**La facture.** Mesurée au `gl.readPixels`, qui force la synchronisation GPU — le
`requestAnimationFrame` est calé sur le balayage à 16,7 ms et ne mesure rien.

| | avant | 1–5 | 1–8 |
|---|---|---|---|
| bureau | 9,0 ms | 9,4 | **11,6** |
| profil léger | 2,6 ms | 3,1 | **3,1** |

La pénombre à elle seule valait 1,75 ms des 2,6 : vingt-quatre prises dans la carte d'ombre
au lieu de neuf — trente-deux depuis qu'elle se lit en tente, sans écart mesurable. Le
profil léger ne la prend pas et garde le PCF de three.

**Le lien géométrie ↔ encyclopédie.** `concepts.json` déclare, pour chaque concept,
les préfixes de noms d'objets qui le composent — le préfixe le plus long gagne. L'export
fusionne tous les volumes d'un concept en **un seul maillage** portant son identifiant :
les milliers de volumes du blockout deviennent 75 maillages, et le clic tombe sur *le Mizbea'h*
plutôt que sur l'une des cinq boîtes qui font un mur percé.

Corollaire, et c'est la seule discipline à tenir : **un volume ajouté au blockout dont le
nom ne tombe sous aucun préfixe est versé dans `_non_classe`** et devient un maillage
anonyme. L'export l'annonce en fin de course, groupé par racine de nom — cette liste est
exactement ce qu'il reste à déclarer dans `concepts.json`.

**Les langues.** Français, hébreu, anglais : choisies au premier passage, retenues dans
le navigateur, changées au drapeau de la barre. Le français est la source, et la même
discipline vaut pour lui : **tout changement dans `concepts.json` ou `contenu_*.json` se
reporte dans les miroirs `.en` et `.he`**. `python3 modele/beit_hamikdash_traductions.py` dit ce
qui manque ou a dérivé — un concept nouveau, une cote ajoutée, une source changée — et
sort en erreur tant qu'il en reste. Une langue non traduite retombe sur le français.

**Ce que la visite ne prend pas.** Les lumières de rendu, le pays, les caméras et le proxy de
fumée du film — mise en scène, pas architecture. Le feu de l'autel, lui, y brûle : flammes et
colonne de fumée sont tracées par `visite/feu_de_l_autel.js`, au-dessus des lits de braises que
l'export relève sous `foyers` dans `reperes.json`.

**Les matières.** L'export n'emporte de chaque matière Blender que sa couleur de base :
glTF ne transporte pas de nœuds, et les maillages n'ont aucune UV. `matieres.js` refait
donc le calcul dans le nuanceur, à partir de la même entrée que Blender — la position du
point dans le monde. L'appareil de gazit — blocs de dix et de huit amot (*Melakhim I*
7:10), assises alternées saillante/rentrante (*Baba Batra* 4a), joint creusé et liseré
ciselé — se poursuit ainsi d'un objet au suivant sans saut de motif, exactement comme au
rendu. Une famille par matière, choisie sur son nom ; `banc()` et `BANCS_CALCAIRE`
portent les mêmes valeurs des deux côtés, et une retouche de palette se fait aux deux.

**Aucune dérivée d'écran dans ce fichier, et c'est la règle à ne pas rouvrir.** Elles
s'imposent d'elles-mêmes — pour anticréneler un joint, pour simuler du relief sans UV ni
tangentes, pour retrouver la normale d'une face. Toutes échouent de la même façon : aux
angles rasants, un mur vu presque par la tranche — la moitié des cadres dans un couloir
de 40 amot — deux pixels voisins tombent sur des points du monde très éloignés, la
dérivée explose, et ce qu'elle pilote clignote d'un pixel à l'autre. Le symptôme est une
pierre qui grouille, présente même toutes ombres coupées. La normale vient donc de
l'attribut de sommet (c'est elle qui décide si une face est un sol ou un mur, et sur quel
axe courent les joints), et le détail se fond sur la **distance à l'œil**, qui varie
doucement. Le relief passe par la couleur et la rugosité, pas par la normale : le vrai
relief est déjà modélisé — les assises en débord de la façade.

C'est aussi pourquoi l'export emporte les normales (`export_normals=True`) malgré son
coût — 3,8 Mo sans, 14,5 Mo avec : sans elles, ni les matières ni `shadow.normalBias`
n'ont de quoi travailler. Si le fichier devait passer en ligne, le levier est la
compression Draco, pas la suppression des normales.

**Regarder et désigner.** Le regard suit le **glissé**, bouton gauche enfoncé ; relâché,
la souris redevient libre pour la barre du haut et pour la fiche. C'est le contraire du
verrouillage de pointeur, qui rendait ces deux-là inatteignables : l'invite plein écran
que le navigateur impose pour rentrer dans le verrou (`inset: 0`) passait devant la barre
exactement quand le curseur était libre, et avalait le clic. Un déplacement de moins de
5 px reste un **clic** et interroge l'élément sous le curseur — le tir de rayon part de la
souris, plus du centre de l'écran, d'où la disparition du réticule et l'étiquette de survol
accrochée au curseur. Le clavier est neutralisé tant que le focus est dans la barre ou la
fiche, sans quoi une flèche changerait d'entrée dans un menu tout en faisant marcher.

**Se déplacer.** À pied, le Temple ne se laisse traverser que par où il se traversait :
les douze degrés du 'Heil, les quinze marches de Nikanor, et l'autel se contourne. Les
degrés font ½ ama — 0,24 m — et c'est cette valeur qui commande la règle de collision :
la garde se place juste au-dessus de la hauteur franchissable et sa portée reste plus
courte qu'une marche n'est profonde, sinon elle heurte la marche suivante avant qu'on ait
gravi la première. Le pas qui arrive sur du vide regarde un pied plus loin — 0,25 m —
dans le même sens : une fente plus étroite qu'un pied ne fait tomber personne. C'est ce
qui fait monter sur l'autel : un quart d'ama d'air sépare la tête du kevesh de l'autel
(*Zeva'him* 62b), un cheveu le petit kevesh du sovev, et le rayon de sol, tiré en un
point, y tombait à chaque fois. **`Espace` (▲) fait quitter le sol, `C` (▼) descend** : en
l'air, plus de collisions, on traverse les murs — un modèle se regarde aussi d'où l'on n'a
pas le droit de se tenir. Près du sol on vole au pas, la vitesse ne vient qu'avec la
hauteur (9 m/s à 6 m). Descendre pose sur le premier sol libre rencontré — de l'air
au-dessus, pas le dallage sous un mur —, toit compris ; relâcher `C` puis le reprendre
passe sous ce sol, et sous lui seul. Lâcher tout à moins de 0,5 m d'un sol y pose aussi ;
plus haut on reste suspendu, et le vol à niveau traverse ce qu'il rase.

Trois concepts sont traversables : les deux parokhot et les chaînes du Devir — une étoffe
ne barre pas le passage, et une visite qui s'arrête devant la parokhet n'atteint jamais le
Kodesh HaKodashim — et le **Soreg**, pour une autre raison : le blockout le pose continu
sur tout le pourtour, sans les ouvertures qu'il avait (*Middot* 2:3). S'y cogner serait
buter sur un manque du modèle, pas sur l'architecture.

**Ce que la marche a révélé du blockout.** Marcher dans un modèle en éprouve la
continuité, ce qu'aucun rendu de caméra ne fait — et `modele/beit_hamikdash_marche.py` la
mesure sans y marcher : il rejoue la règle de collision sur une grille au pas du
marcheur, relie les cases qu'on enchaîne dans les deux sens, et nomme chaque frontière
avec sa raison. Ce qu'il dit aujourd'hui :

- **Tout ce qu'on doit atteindre à pied est d'un seul tenant** — Har HaBayit, degrés du
  'Heil et ses terrasses, Ezrat Nashim et ses quatre lishkot, quinze marches, seuil de
  Nikanor, Ezrat Israël, Azara, kevesh, sovev et yessod par leurs petits kevashim, douze
  degrés, Oulam, Heikhal, Kodesh HaKodashim, lishkot des cours, Beit HaMoked et sa
  mesiba jusqu'au bain — à une exception près : **le sommet de l'autel**, que le quart
  d'ama d'air entre la tête du kevesh et l'autel coupait de tout. C'est la règle de
  marche qui a plié, pas le modèle : voir la fente ci-dessus.
- **Quatre lieux se refusent par choix du modèle**, pas par accident : la gezuztra de
  l'Ezrat Nashim, dont aucun escalier n'est bâti ; le Beit HaKisse du bain, dont la
  porte est fermée — c'est ainsi qu'on savait la place prise (*Tamid* 1:1) ; le toit du
  Beit HaParva, dont la mesiba est une tour pleine ; la Lishkat HaKelim, que les
  trésoriers n'ouvrent qu'une fois par trente jours (*Shekalim* 5:6).
- **Le Soreg n'a aucune ouverture** : ses poteaux se suivent tous les 3 amot sur les
  quatre côtés, y compris sur l'axe est.

**La règle de la fiche technique s'applique ici aussi** : un concept modélisé dont aucune
source n'a été relevée affiche « pas encore documenté », jamais une cote plausible.

## Démarrage

```bash
BLENDER=/Applications/Blender.app/Contents/MacOS/Blender

# la scène seule, pour vérifier que le script tourne (rien n'est sauvegardé)
$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_blockout.py

# la scène, les plans de modele/cameras.json, et la planche de contrôle — le .blend est sauvegardé
$BLENDER -b modele/beit_hamikdash.blend \
    -P modele/beit_hamikdash_blockout.py \
    -P modele/beit_hamikdash_cameras.py \
    -P modele/beit_hamikdash_export.py -- --planche
open render/planche/planche.html
```

Ou : Blender → onglet *Scripting* → ouvrir `modele/beit_hamikdash_blockout.py` depuis le disque
(le paquet `modele/blockout/` est à côté) → *Run Script*. Vérifié sur
Blender 5.2 : **9 178 objets** en architecture seule (`FOULE = False`), **18 913** avec
la foule de Yom Kippour. Les marqueurs de timeline changent de caméra automatiquement ;
`Ctrl+Numpad0` pour activer une caméra.

Constantes dans `modele/blockout/primitives/parametres.py` : `AMA = 0.48` (Rav 'Haïm Naeh), `MENORA_DROITE` (branches
droites Rambam / courbes), `GEVIIM_RENVERSES` (coupes de la Menora bouche en bas, comme au
dessin du Rambam), `PORTES_HEIKHAL_OUVERTES` (battants rabattus dans
l'embrasure, comme pendant l'avoda), `FOULE` (peuple, cohanim, Léviim et leurs
instruments), `CANDELABRES_SHOEVA` (les mâts d'or de *Soucca* 5:2 dans l'Ezrat Nashim),
`FPS`.

**La génération prend une vingtaine de secondes** depuis que le pays est bâti (une nappe
de 58 000 sommets, 1 200 maisons, 1 000 oliviers) ; elle en prenait 3 avant.
Elle en prenait une quinzaine de *minutes* tant que le script posait ses volumes avec
`bpy.ops.mesh.primitive_*` : chaque appel d'opérateur réévalue le graphe de
dépendances, et le coût est quadratique en nombre d'objets (mesuré : 0,44 s pour 200
cubes, 11,9 s pour 800, 52,6 s pour 1600). Les volumes se construisent maintenant
directement en `bpy.data`, sommet par sommet, à travers les helpers `box`, `prism`,
`cyl`, `cone`, `sphere`, `tore`, `cyl_between`. **Ajouter une forme, c'est ajouter un
helper, pas un opérateur.**

Le passage aux `bpy.data` a été vérifié plutôt que cru : les objets portaient les mêmes
noms, le même nombre de sommets et de faces, et chaque sommet était à **17 µm au plus**
de celui que posait la primitive (0,000035 ama, sur un bâtiment de 100 amot — c'est la
résolution du float32 à 115 m de l'origine, pas un déplacement). Aucune normale n'est
rentrante, ce qui compte parce que c'est la passe Normal qui conditionne l'i2i.

### Poser un plan

Les caméras ne sont pas dans le script : elles vivent dans `modele/cameras.json`, un objet par
plan — nom, focale, durée, course de l'objectif et course de son point de visée, en
amot. Un seul point ne bouge pas, deux donnent une droite, plus donnent une polyligne.

```bash
python3 .claude/skills/camera/camera.py ajouter --nom CAM_04_Rampe --focale 35 \
    --duree 12 --camera "-38,-62,3" "-38,-57,3" --cible "-38,-28,9"
```

La commande écrit la déclaration, rebâtit la scène, rend les deux images clés du plan
dans `render/blockout/` et affiche la mesure de recouvrement. `lister`, `rendre` et
`supprimer` complètent le jeu. Détail dans `.claude/skills/camera/SKILL.md`.

### Interroger la scène sans la reconstruire

`modele/beit_hamikdash_inspect.py` ouvre le .blend sauvegardé et répond — pas de
`-P modele/beit_hamikdash_blockout.py` devant, donc pas de reconstruction :

```bash
$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_inspect.py -- --voit CAM_04_Rampe
```

`--scene` (défaut) donne les collections, les plans et l'étendue ; `--objets <motif>`
les bornes en amot d'un objet ; `--camera <plan>` la pose, le champ et la vitesse aux
deux frames clés ; `--voit <plan> [debut|fin]` **ce que le cadre contient vraiment**,
mesuré à la grille de rayons et par part d'écran. C'est cette dernière qui répond aux
questions du type « la fenêtre du Beit Avtinas montre-t-elle la cour » sans y répondre
à l'œil. Le plan se nomme en entier, par son numéro, ou par un fragment de son nom.

Le .blend qu'il lit date du dernier export : `modele/beit_hamikdash_export.py` est le seul
script qui appelle `wm.save_mainfile`.

### Matière et rendu

Le blockout n'est plus en volumes gris : les matières sont **procédurales et lues en
coordonnées de monde** (`Geometry > Position`), donc les assises d'un mur se
poursuivent d'une boîte à la suivante — un mur percé en est fait de cinq. Ce sont
elles, avec le **biseau** posé sur toute l'architecture (1057 modificateurs, 2 segments,
limite à 30°), qui remplissent la passe **Normal** : plate, elle laissait l'i2i
redessiner chaque arête à chaque image.

| Fonction | Ce qu'elle donne |
|---|---|
| `pierre` | calcaire en **assises** de 4 amot, blocs de 8 ou 10 (*Melakhim I* 7:10), chacun tirant son banc (fiche §7), joint creusé et liseré ciselé |
| `enduit` / `enduit_noirci` | chaux des pierres non taillées (*Middot* 3:4) ; noircie au sommet du Mizbea'h par le feu (fiche §5) |
| `dallage` | dallage en **rangées** de 4 amot (*rovadim*), dalles de 8 ou 10 dedans, joint creux — c'est le joint, en lumière rasante, qui donne la fuyante des cours |
| `metal` | or et bronze **vraiment métalliques**, rugosité brouillée au bruit (l'or du Temple est martelé, pas poli) |
| `marbre` | veiné, pour les huit tables du Beit HaMitba'haïm et celle de l'Oulam |
| `marbre_herode` | le corps du bâtiment : **assises** de 8 amot (CHOIX), trois marbres tirés par assise (*Baba Batra* 4a), **poli**, sans liseré ciselé, veiné par le scan *Marble001* recalé sur chaque bloc — le même que la visite (CHOIX) |
| `bois` | cèdre des plafonds (*Melakhim I* 6:9), chêne des maltera'ot (*Middot* 3:7) |
| `etoffe` | bigdei lavan, laine de la foule (quand `FOULE` est vrai) |
| `parokhet` | les deux rideaux : **les quatre laines dans chaque cordon** (*Shekalim* 8:5), et quatre **faces** du tissage qui les dosent autrement — fond de tekhelet assombri d'argaman (Menachot 43b), ailes en rangs de plumes de lin, de cramoisi et de pourpre, lions cramoisis à crinière de trois couleurs —, lues dans la carte de `modele/beit_hamikdash_parokhet.py` : deux grands keruvim face à face dont les ailes portent une couronne, deux lions assis entre leurs sabots, composition validée le 22/09 et tissée par gpt-image-2 ; aucun fil d'or (Ex. 26:31). Moyennées à parts égales, les quatre laines rendaient un mauve uni ; en grille d'aplats vectoriels, un papier peint |
| `bois_sculpte` | les maltera'ot, « קוֹרוֹת מְצֻיָּרוֹת וּמְכֻיָּרוֹת » (Bartenura sur *Middot* 3:7) : le fil du bois plus un relief de rinceaux en travers |
| `terre` | les collines : roche et garrigue mêlées au bruit, **terrasses** en dents de scie lues en Z (pas de 4 amot), et le **voile** ci-dessous |
| `eau` | l'eau du Kiyor, sombre et lisse |
| `braise` | charbons des ma'arakhot, plus une lampe surfacique sur la grande : l'autel n'était pas allumé. Côté visite, la matière `BRAISE` de `matieres.js` en refait le détail — croûte, cendre et fentes incandescentes |
| `nuee` | proxy de fumée — **opaque à dessein**, il doit écrire la passe Z sur laquelle l'export mesure sa plage |

`_voiler` : perspective atmosphérique **dans la matière** — passé 1500 amot de l'origine, terre, maisons et oliviers se fondent vers la brume du ciel (85 % à 5500). Eevee n'a pas de brouillard sans volume, et un volume sur un pays de six mille amot se paye à chaque frame ; sans le voile, une colline à cinq mille amot rendue au contraste d'un mur à cent se lisait collée sur le Sanctuaire (plan 1).

Volumes : `box`, `cyl`, `cone`, `sphere`, `prism`, `tore`, `cyl_between`, et `revolution` — un profil (rayon, hauteur) tourné autour d'une verticale, paroi extérieure en montant puis intérieure en descendant, pour ce qui est creux (le kaf, le Kiyor). Et `relief` : la nappe du sol naturel, une face par case de 50 amot, cote par `altitude(x, y)`.

Ajouts de géométrie : les colonnes des portiques et de la Stoa ont **base et chapiteau**
(235 chapiteaux), et la nef de la Stoa un **plafond à caissons** (100 poutres) — c'est la
cadence des poutres qui donne sa vitesse à un travelling dans la nef, et elle entre dans la
passe Depth. Puis la passe de finitions du 8/09, détaillée dans « Tranché » : le pays
autour de l'esplanade (relief, ville, oliviers), les portiques couverts et crénelés, le
couronnement des murs, les battants d'or des six portes, le soreg en treillis, la galerie
des femmes sur colonnes, le yessod de *Middot* 3:1, le trait de sikra, les deux petites
rampes, les quatre ma'arakhot en bûches, le Kiyor à douze robinets, les crochets des
ninnasin, les vraies fenêtres du Heikhal, les caissons d'or, les klonsot de l'Oulam, la
vigne palissée, la couronne sur ses chaînes, les pointes du kaleh orev, la Menora à coupes,
boutons et fleurs, les jarres du Beit Avtinas.

Éclairage : soleil d'aube inchangé (4 W/m², 12° au-dessus de l'horizon), fond en
**dégradé de brume** (bleu au zénith, brume près de l'horizon, pas de ligne d'horizon).
Un vrai ciel physique (*Sky Texture*) a été essayé et écarté : mesuré, il éclaire quatre
fois plus, et il assombrit tout ce qui est sous l'horizon — comme rien n'est modélisé
au-delà du Har HaBayit, le Temple s'y lisait posé sur une mer.

Moteur : Eevee avec **ombres, raytracing écran et fast GI** (sans rebond, les intérieurs
tombaient en aplat : le Heikhal n'est éclairé que par la Menora et
quatre fenêtres hautes). Pour les images clés seulement, **`--rendu-cycles`** au blockout bascule
en Cycles 128 échantillons, GPU si disponible :

```bash
$BLENDER -b modele/beit_hamikdash.blend \
    -P modele/beit_hamikdash_blockout.py -P modele/beit_hamikdash_cameras.py \
    -P modele/beit_hamikdash_export.py -- --rendu-cycles
```

Deux frames par plan, pas la totalité de la timeline : le film ne sort pas de Blender.
Les deux rendus de données par frame (mesure de la plage Z, carte de profondeur)
retombent alors à un seul échantillon — ils ne dépendent pas de l'échantillonnage.
Compter large : sur Metal (M5 Pro), un intérieur en 640 × 360 met déjà ~2 min,
chargement du .blend compris.

Le blockout n'est à rechaîner que si le **script** ou `modele/cameras.json` ont changé :
l'export sauvegarde le .blend, donc pour re-rendre sur la scène déjà générée il suffit
de `-P modele/beit_hamikdash_export.py -- --planche`.

Et la mesure qui va avec — pour chaque plan, ce que ses deux frames ont en commun :

```bash
$BLENDER -b modele/beit_hamikdash.blend \
    -P modele/beit_hamikdash_blockout.py -P modele/beit_hamikdash_cameras.py \
    -P modele/beit_hamikdash_analyse_plans.py
```

**Un plan à couverture faible se coupe en deux dans `modele/cameras.json`, jamais au prompt.**
Un i2v à deux frames n'interpole que ce que les deux frames partagent : un panoramique
de 142°, un relevé de 56° pour 46° de champ, une traversée de mur, une grue qui
franchit une ligne d'horizon ne partagent rien. Deux caméras à la place d'une, chacune
gardant la moitié de la durée.

## Pipeline

Quatre étapes, chacune vérifiable avant de payer la suivante.

1. **Poser le plan.** Déclarer la caméra, rendre ses deux images clés, lire la mesure de
   recouvrement.

   ```bash
   python3 .claude/skills/camera/camera.py ajouter --nom CAM_04_Rampe --focale 35 \
       --duree 12 --camera "-38,-62,3" "-38,-57,3" --cible "-38,-28,9"
   ```

   La colonne **couvert** décide : sous 40 %, le plan se coupe en deux au lieu de se
   générer. Vérifier ensuite ce que le cadre contient vraiment —
   `inspect.py -- --voit CAM_04_Rampe` — plutôt que de le juger sur la planche : une
   caméra dans un mur, un sujet masqué par l'autel, cela se mesure.

   Sortie : `render/blockout/CAM_04_Rampe_{debut,fin}.png` et leurs `_profondeur.png`.
   La carte de profondeur est normalisée 0-1 sur la plage réellement visible du frame
   (mesurée sur la passe Z), **échelle logarithmique, proche = blanc** : ni le proche ni
   le lointain n'est écrasé.

2. **Styliser les deux images clés.** Le modèle d'édition repeint le rendu Blender sans
   rien y déplacer : la géométrie de la Mishna reste celle de Blender, l'IA n'apporte
   que matière et lumière.

   ```bash
   python3 .claude/skills/fal-video/fal_image.py --camera CAM_04_Rampe --frame debut \
       --seed 4041 --prompt "..." --simulation
   ```

   **La même seed pour les deux frames d'un plan.** `--simulation` d'abord, toujours :
   il affiche le prompt et la charge utile sans payer. Ce qu'un bon prompt contient, et
   dans quel ordre, est dans `.claude/skills/fal-video/SKILL.md`.

3. **Contrôler.** Chaque image clé contre la §9 de la fiche technique, et les zones
   d'accès de la §12 : qui a le droit d'être où. Corriger en retouche ciblée
   (`.claude/skills/fal-retouche/`) plutôt qu'en regénérant — le modèle n'a aucune
   mémoire d'un appel à l'autre, et regénérer une image bonne à 95 % perd les 95 %.

4. **Animer.** Image-to-video, en ne décrivant **que la caméra** : ce qui est dans le
   cadre est déjà dans les deux images.

   ```bash
   python3 .claude/skills/fal-video/fal_video.py --camera CAM_04_Rampe \
       --depart render/style/..._debut_....png --fin render/style/..._fin_....png \
       --prompt "the camera rises slowly along the ramp; nothing else moves"
   ```

   À deux frames quand la caméra avance ; à **une seule image + prompt de mouvement**
   (`--sans-fin`) quand elle est fixe — deux frames identiques ne donnent rien à
   interpoler et le modèle comble en inventant une dérive.

   L'i2v ne corrige rien : il amplifie la frame de départ. Une silhouette mal placée s'y
   met à marcher. D'où le contrôle de l'étape 3, à refaire sur le mp4.

Clé `FAL_AI_KEY` dans le `.env` à la racine.

## Règles non négociables

- Aucun visage. Le Cohen Gadol est de dos ou en silhouette ; le sujet est l'architecture et la lumière.
- Kodesh HaKodashim = pénombre, l'Arche et ses keruvim pris dans la lumière que l'Arche donne (« לְאוֹרוֹ שֶׁלְּאָרוֹן », *Yerushalmi Yoma* 5:3, fiche §8e) et dans la lueur de la braise, fumée ; aucun autre décor, aucun personnage. L'Arche est **fermée**, ses deux keruvim ont des visages d'enfant tournés l'un vers l'autre, ailes au-dessus des têtes (fiche §8h) — jamais d'anges adultes, jamais de tables de la Loi visibles.
- Menora à **7** branches ; Table au **nord**, Menora au **sud** ; autel d'or au centre, sans feu à Kippour.
- Mizbea'h **blanc** (chaulé) avec **rampe**, jamais d'escalier. Oulam **sans portes**.
- Quatre vêtements de lin blanc pour tout le service intérieur de Kippour (Lév. 16:4). Les huit vêtements d'or ne se montrent qu'au revêtement, sur la parole « il revêtait les habits d'or » (*Yoma* 3:4, 7:3) — jamais dans un plan intérieur.
- Pas de coupole, arc en fer à cheval, minaret, statue, colonne corinthienne intérieure.
- Mouvements de caméra lents uniquement : travelling, grue, pan. Aucun zoom, aucune caméra portée. Mesuré, pas jugé à l'œil : `modele/beit_hamikdash_analyse_plans.py` donne la glisse de l'image en largeurs de cadre par seconde, et refuse au-delà de 0,06.
- Portes de l'Azara **ouvertes**, Nikanor comprise : elles le sont dès l'aube (*Tamid* 3:7 ; *Yoma* 3:1–2). Fermées, elles bouchent l'axe est-ouest, qui est l'axe du bâtiment.
- Personne dans une zone qui lui est fermée (fiche §12) : peuple à l'est de l'Ezrat Israël, Léviim sur le Doukhan, cohanim au-delà, Cohen Gadol seul dans le Kodesh HaKodashim ; Oulam et Heikhal vides à l'heure de l'encens. Contrôlé sur les deux frames avant toute génération vidéo, puis sur le mp4.

## Tranché

Les décisions d'architecture, avec ce qui les a tranchées. Beaucoup ont été prises en
regardant un cadre précis : les numéros de plan cités sont ceux du film pour lequel le
blockout a d'abord été bâti — ces plans ne sont plus dans le dépôt, la géométrie qu'ils
ont fait corriger, si.

- **Portes du Heikhal** : ouvertes pendant l'avoda, battants rabattus dans l'embrasure de 6 amot (`PORTES_HEIKHAL_OUVERTES = True`). Pivoter un battant autour de son centre ne l'ouvre pas — il traverse le mur.
- **Colonne de fumée** : proxy géométrique `Colonne_fumee_NN` dans le blockout (quinze volutes chevauchées au-dessus de la ma'arakha, collection `77_Fumee`, ombre portée coupée). Sans volume à cet endroit le styliseur invente la source — il a sorti un petit autel d'or à cornes posé sur le mur est de l'Azara. Depuis le mont des Oliviers l'autel lui-même n'est jamais visible : 10 amot derrière un mur de 25, il faudrait la caméra à 337 amot au-dessus du sol de l'Azara.
- **Position du Mizbea'h** : décalé de **9 amot vers le sud** par rapport à l'axe du Heikhal, bord nord à 60,5 amot du mur nord de l'Azara (*Middot* 5:2 ; Rambam *Beit HaBe'hira* 5:13–15). L'avis de R. Yehouda (*Zeva'him* 58b : autel centré face à l'ouverture) n'est pas retenu. Fiche §5 et script alignés sur cette ligne.

- **Où est l'or, et où il n'est pas.** *Middot* 4:1 : « כָּל הַבַּיִת טוּחַ בְּזָהָב, חוּץ מֵאַחַר הַדְּלָתוֹת » — tout le Bayit plaqué d'or **sauf derrière les battants**, codifié par Rambam *Beit HaBe'hira* 4:7 (« וכל ההיכל היה טפוח זהב חוץ ממקום אחורי הדלתות »). Dehors, c'est l'inverse : *Baba Batra* 4a (et *Soucca* 51b) — Hérode bâtit en marbre blanc et vert, **une assise en débord, une en retrait**, voulut le dorer, et les Sages l'en dissuadèrent : « laisse, c'est plus beau ainsi, cela ressemble aux vagues de la mer ». L'or s'arrête donc au fond de l'Oulam, et le corps du bâtiment reste pierre.
  → **Or** : intérieur du Heikhal (murs et plafond), Kodesh HaKodashim (« כל הבית » ne s'y arrête pas ; *Melakhim I* 6:20-22 dore le devir au Premier Temple), le mur autour de la porte du Heikhal **des deux côtés**, et la **façade est de l'Oulam**.
  → **Pas d'or** : le corps du bâtiment vu du dehors — murs nord, sud, ouest, et les épaules — en marbre d'Hérode.
  → **Pas d'or derrière les battants**, et c'est structurant : les faces de l'embrasure ne portent aucune plaque, ce qui est précisément la raison pour laquelle les portes intérieures se rabattent vers l'intérieur.
  L'or est modélisé en **plaques rapportées de 0,1 ama** sur la face intérieure, jamais comme matière du mur : une boîte ne porte qu'une matière, et dorer le mur du Heikhal aurait doré son extérieur, ce que *Baba Batra* interdit. Le sol reste en pierre (fiche §8b), non tranché par ces sources.
- **Le marbre d'Hérode fait sa vague par la couleur.** La teinte est tirée par assise entre les trois marbres (*shesh*, *marmara*, *kuchla* — vert, blanc, bleu selon Rashi), et c'est leur écart qui fait « les vagues de la mer » : « שהאבנים משונים במראיהן זו מזו » (Rashi sur *Soucca* 51b). Le relief — « une assise en débord, une en retrait », « כי היכי דלקבל סידא », pour que l'enduit prenne — est le même que sur l'enceinte, et c'est lui qui entre dans la passe Normal. Sa face, elle, est celle d'un marbre et non d'un calcaire scié : polie, veinée, sans liseré, sans stries de scie, sans moucheture ni coulure.
- **La pierre fait huit ou dix amot, pas une.** « וּמְיֻסָּד אֲבָנִים יְקָרוֹת אֲבָנִים גְּדֹלוֹת אַבְנֵי עֶשֶׂר אַמּוֹת וְאַבְנֵי שְׁמֹנֶה אַמּוֹת » (*Melakhim I* 7:10), et ces pierres valent pour l'enceinte comme pour le bâtiment (7:12). Le module d'une ama qui les précédait donnait quarante rangs sur la façade au lieu de dix blocs, et se lisait en brique. Les faces sont **sciées lisses** (7:9, « מְגֹרָרוֹת בַּמְּגֵרָה מִבַּיִת וּמִחוּץ ») : tout le relief tient au joint et au liseré qui le borde, jamais à un bossage éclaté. La HAUTEUR d'assise n'est dans aucune source — **4 amot** pour l'enceinte, un CHOIX : une assise y vaut le pas d'un rovad de l'Oulam. Le bâtiment en prend **8** : à 4, ses vingt-cinq lits le lisaient en carrelage.
- **Le calcaire n'est pas d'une couleur mais d'une bande**, et c'est le BLOC qui tire son banc, pas l'assise : dans un mur de gazit deux pierres voisines diffèrent plus que deux assises. `BANCS_CALCAIRE` va du gris cendré à l'ocre. Par-dessus, deux échelles de moucheture — un bloc d'une seule couleur est un échantillon de nuancier, pas une pierre.
- **Le ciel n'est pas un remplissage.** C'est lui qui faisait l'aplat : une brume presque blanche à 0,6 sur tout l'hémisphère éclairait chaque face d'autant que le soleil, sans direction et sans couleur. Mesuré sur `CAM_02` : le mur sortait à 0,77 en display avec un écart R-B de 5 centièmes — un gris —, et baisser le soleil seul n'y changeait presque rien. Ciel à **0,30** et bleui, soleil à **3,2** : le même mur sort à 0,71 avec un écart R-B de 12 centièmes et un écart-type de modelé passé de 0,054 à 0,088. La lumière du soleil est chaude, son ombre est FROIDE, et c'est cet écart-là — pas l'appareil — qui fait lire une pierre comme de la pierre. Même arbitrage dans la visite (`HemisphereLight` 0,75 → 0,30, soleil 1,9 → 3,1).

- **L'environnement de la visite est le ciel, pas une pièce grise.** `scene.environment` sortait d'un `RoomEnvironment` — un studio neutre. Chaque face à l'ombre y recevait un gris sans teinte, et c'est ce qui rendait le calcaire des faces nord couleur de béton, l'appareil n'y étant pour rien. Il est maintenant cuit depuis le dôme de ciel lui-même. Mais le dôme qui éclaire n'a pas les couleurs du dôme qu'on voit : sans rebond, sous un portique la seule lumière serait celle du zénith et le dallage à l'ombre virait au bleu franc. Le ciel d'éclairage est donc désaturé vers le haut (`0x8fa5bd`) et sa moitié basse porte le calcaire ensoleillé de l'esplanade (`0xc9b795`), qui est le vrai rebond de tout ce qui est à l'ombre ici.
- **Le joint se creuse pour la LUMIÈRE, et sa pente s'écrit.** Dans Blender le relief passe par des `Bump` ; la visite calculait la même hauteur puis la jetait, faute de pouvoir la dériver — sans UV ni tangentes, la voie ordinaire est la dérivée d'écran, bannie ici parce qu'elle explose aux angles rasants et fait grouiller la pierre. Mais cette hauteur est une fonction ÉCRITE de la position dans le monde : le profil du bloc est linéaire par morceaux, la bande du dallage est un produit de `smoothstep`, et leurs dérivées s'obtiennent à la main. La normale est donc perturbée exactement, sans jamais regarder le pixel voisin. Le relief se retire à 16–65 m, bien avant la couleur (60–200) : une teinte qui rétrécit sous le pixel se moyenne toute seule, une normale bascule et la façade grésille.
- **La visite n'avait aucune occlusion ambiante**, là où le rendu Blender passe par le lancer de rayons d'EEVEE. Un angle rentrant, un dessous de corniche, le pied d'une colonne y recevaient le ciel entier quoi qu'il y ait devant eux, et une colonne posée sur un dallage semblait collée dessus. `visite/chaine.js` la rend, avec une contrainte propre à cette scène : elle **ne lit pas le tampon de profondeur**, qui est logarithmique — le plaquage d'or est posé exactement sur la pierre qu'il couvre — et ne se reconvertit pas en distance sans connaître l'encodage du moteur. Une passe séparée écrit normale et distance en clair, en mètres, dans une cible flottante ; l'occlusion s'en déduit à douze échantillons, en demi-résolution, sur deux rayons partageant leurs directions — 1,8 m pour dire « ce coin est un coin » sans ombrer la cour, 8 cm pour le trait de contact au pied de chaque volume.
- **Le soleil est dessiné dans le ciel, et le brouillard porte la couleur du ciel.** Une ombre franche venue d'un ciel où l'on ne voit pas le soleil se lit en éclairage de studio. Le dôme porte donc un disque d'un demi-degré, un halo et un réchauffement large de la moitié du ciel qui le contient. Le brouillard était à `0xc9cec8` sur 120 m — un gris-vert qui repeignait tout ce qui passait le milieu d'une esplanade de 500 amot de côté ; il est accordé au bas du dôme (`0xdcd7cc`, 220–900 m). Accordé il éloigne, désaccordé il salit.
- **Le joint est une ombre chaude, pas un trait gris**, et il tient dans la rainure. Il passait par un multiply vers le noir étalé sur toute la largeur du liseré : sous AgX un calcaire assombri sans teinte vire au gris, et chaque bloc se retrouvait cerné d'un cadre grisâtre. Le liseré est de la pierre en plein soleil et ne perd rien ; seul le fond de la rainure s'assombrit, vers l'ocre (`OMBRE_JOINT`). Même correction pour la patine du dallage.
- **Un bloc scié n'est proéminent que d'un cheveu.** Le profil du relief descendait de 0,44 dans la marche du bloc, soit sept centimètres : le Bump cernait chaque pierre d'un jonc CLAIR et le mur rendait un carrelage. 0,32 sur une course de 0,10 ama ramène la marche à un centimètre et demi, et le liseré de 0,35 à 0,25 ama — un trait de ciseau, pas une bordure rapportée.
- **Le kaleh orev est une lame, pas des pointes.** Le Rambam le décrit sur *Middot* 4:6 : « בְּחֶשֶׁק שֶׁל בַּרְזֶל גֹּבַהּ אַמָּה חַד כְּמוֹ הַסַּיִף » — un cerclage de **fer** continu d'une ama, affilé comme une épée, sur les quatre côtés au-dessus du maake. Le blockout en faisait une lisse de bronze hérissée d'une pointe par ama — une lecture qui ne vient d'aucune source juive.
- **Les quatre chambres d'angle de l'Ezrat Nashim n'ont pas de toit, et n'en auront pas.** « וְלֹא הָיוּ מְקוֹרוֹת. וְכָךְ הֵם עֲתִידִים לִהְיוֹת » (*Middot* 2:5) : la michna le dit du Temple à venir, qui est celui que le film bâtit. Ce qu'elles ont reçu est le couronnement de leurs murs (`ceinture`), qui manquait — leurs quatre crêtes s'arrêtaient net et se lisaient en boîtes découpées, ce que le reste de l'enceinte ne fait nulle part.
- **Ordre des sept portes de l'Azara** : la Mishna les compte « סמוכים למערב », en partant de la plus **occidentale** (*Middot* 2:6 = *Shekalim* 6:3, Bartenura *ad loc.*, Tosfot Yom Tov sur *Middot* 5:3). Au sud, d'ouest en est : Delek, Bekhorot, **Mayim** — **Sha'ar HaMayim est la porte la plus orientale**. Au nord, même sens : Nitzotz, Korban, Beit HaMoked. Les portes sont nommées dans le script ; les distances entre elles ne viennent d'aucune source, seul l'ordre est halakhique.
- **Le Beit Avtinas a déménagé** : il était posé sur la porte du **milieu** du mur sud, il est sur **Sha'ar HaMayim**, donc à l'extrémité **est** (x −17..−7) — *Yerushalmi Yoma* 1:5 : « על גבי שער המים היתה וסמוך ללשכתו היתה ». Le Bavli *Yoma* 19a laisse la question ouverte (« ולא ידענא ») ; on suit le Yerushalmi, explicite. La Lishkat Parhedrin l'a suivi (contre le corps de porte, x −41..−26) et le Beit HaMoked est passé à l'extrémité est du mur nord.
- **Le Beit Avtinas flottait, et il n'était pas seul.** « על גבי שער המים » se prend au mot : la chambre est le **haut d'un bâtiment de porte**, qui n'existait pas. Elle pendait à 38,5 amot au-dessus du dallage, collée à la face sud du mur de l'Azara, sans rien dessous — c'est le bloc en l'air du plan 1. Le corps de porte de Sha'ar HaMayim (x −22..−2) est modelé **plein**, comme le Beit HaMoked l'est déjà au-dessus de la porte nord : la baie franchie reste celle du mur de l'Azara. Sa terrasse et son garde-corps portent la chambre.
- **Et l'Azara entière flottait.** L'Azara et l'Ezrat Nashim sont des **terrasses taillées dans le Har HaBayit**, mais rien ne les portait : hors de leurs murs le sol retombe à Z_HAR, et les murs, les chambres d'angle et les quatre lishkot du pourtour partaient de leur propre niveau, 13,5 amot au-dessus du dallage. Deux blocs (`Podium_har` jusqu'à Z_EZN, `Podium_azara` jusqu'à Z_AZ) les asseyent ; les lishkot du pourtour partent désormais de **Z_HAR**, puisqu'elles sont bâties sur le Har HaBayit et bordent une cour qui est 13,5 amot plus haut. Le soreg, qu'elles coupent maintenant au nord comme au sud, se construit **après** elles et s'interrompt contre elles au lieu de les traverser.
- **Une aliyah a un rez-de-chaussée, et il en manquait trois.** *Tamid* 1:1 : « בֵּית אַבְטִינָס וּבֵית הַנִּיצוֹץ **הָיוּ עֲלִיּוֹת** » — ce sont des **étages**. *Middot* 1:5 en donne même le type complet, pour Sha'ar HaNitzotz : « וּכְמִין אַכְסַדְרָה הָיָה, **וַעֲלִיָּה בְנוּיָה עַל גַּבָּיו**, שֶׁהַכֹּהֲנִים שׁוֹמְרִים מִלְמַעְלָן וְהַלְוִיִּם מִלְּמַטָּן, **וּפֶתַח הָיָה לוֹ לַחֵיל** ». La scène a donc trois corps de porte de 20 amot de large débordant de 12, posés sur le Har HaBayit : Sha'ar HaMayim (aliyah = Beit Avtinas), **Sha'ar HaNitzotz** (aliyah = Beit HaNitzotz, qui manquait alors que c'est le seul décrit en entier) et le Beit HaMoked.
- **Le Beit HaMoked et la Lishkat HaGazit enjambent la limite du sacré.** *Middot* 1:6 : « שְׁתַּיִם בַּקֹּדֶשׁ וּשְׁתַּיִם בַּחֹל, וְרָאשֵׁי פִסְפָּסִין מַבְדִּילִין בֵּין קֹדֶשׁ לַחֹל » ; *Yoma* 25a sur HaGazit : « חֶצְיָהּ בַּקֹּדֶשׁ וְחֶצְיָהּ בַּחוֹל… שְׁנֵי פְתָחִים הָיוּ לָהּ ». Ils étaient posés **derrière** le mur ; ils sont maintenant centrés dessus, avec deux ouvertures opposées et un **couloir** entre elles — au Beit HaMoked on entre du 'Heil et on ressort dans l'Azara (*Middot* 1:7). Le petit percement du mur nord pour HaGazit n'est pas une huitième porte : *Middot* 1:4 compte sept **שערים**, *Yoma* 25a appelle celles-ci des **פתחים**. Restent écartés : la כִּפָּה du Beit HaMoked (*Middot* 1:8) — la coupole a déjà dû être retirée du plan 1 — et ses quatre chambres d'angle. Largeur (20) et hauteur (30 au-dessus de l'Azara) sont des CHOIX : la hauteur passe le mur de 25 pour que les deux toits ne soient pas coplanaires.
- **Le 'Heil faisait 5 amot au lieu de 10.** *Middot* 2:3 : « לִפְנִים מִמֶּנּוּ הַחֵיל, **עֶשֶׂר אַמּוֹת** ». Le soreg était à 5 amot du mur, et les 12 marches étaient enfouies dans le podium. Les marches sont ressorties contre la face est du mur (x 145..151) et le soreg est repoussé à 10 amot de la face **bâtie** la plus saillante, corps de porte compris — mesuré depuis le mur, il traversait le Beit Avtinas et le Beit HaMoked. Il est de nouveau **continu** : ses treize פרצות ont été rebouchées (« חָזְרוּ וּגְדָרוּם »), les coupures d'une version précédente n'étaient pas elles.
- **Les deux lishkot de Sha'ar Nikanor manquaient.** « וּשְׁתֵּי לְשָׁכוֹת הָיוּ לוֹ, אַחַת מִימִינוֹ וְאַחַת מִשְּׂמֹאלוֹ, אַחַת לִשְׁכַּת פִּנְחָס הַמַּלְבִּישׁ, וְאַחַת לִשְׁכַּת עוֹשֵׂי חֲבִתִּין » (*Middot* 1:4 ; Rambam *Beit HaBe'hira* 5:17). Ajoutées dans l'Ezrat Israël de part et d'autre de la porte, elles encadrent l'axe que les plans 1, 4 et 6 regardent. CHOIX : Pin'has au nord, la cote et la hauteur, qu'aucune source ne donne.
- **Gazit au nord et Parhedrin au sud, en connaissance de cause.** Le nord de HaGazit suit la girsa de *Yoma* 19a, celle du Rambam (*Beit HaBe'hira* 5:17) et la préférence de Tosfot Yom Tov, contre le texte imprimé de *Middot* 5:4. Mais **le même Rambam identifie Lishkat HaEtz à la Lishkat Parhedrin**, que le Yerushalmi met au sud contre le Beit Avtinas ; or *Middot* 5:4 veut les trois du même côté (« וְגַג שְׁלָשְׁתָּן שָׁוֶה »). La scène tient donc que le Cohen Gadol avait **deux** lishkot — ce que *Yoma* 19a laisse ouvert (« וְלֹא יָדַעְנָא » laquelle est au nord, laquelle au sud) — et non que Parhedrin = HaEtz. C'est un arbitrage, il est écrit dans le script.
- **Le Sanhédrin a quitté la limite du sacré.** Le demi-cercle avait son diamètre sur l'axe du mur, et ses gradins se justifiaient par « 71 sièges ne tiennent pas sur un rang » — ce que les trois gradins ne tenaient pas non plus. Or *Sanhedrin* 4:4 met devant les juges « שָׁלֹשׁ שׁוּרוֹת שֶׁל תַּלְמִידֵי חֲכָמִים », assis eux aussi, donc dans le 'hol (« אֵין יְשִׁיבָה בָּעֲזָרָה », *Yoma* 25a) : il leur faut la place entre l'arc et la limite. L'arc recule au nord du פתח de 'hol, trois bancs droits le précèdent, deux pupitres pour les sofrim debout (*Sanhedrin* 4:3), le Nasi « בָּאֶמְצַע » (Tosefta *Sanhedrin* 8:1) et l'Av Beit Din à sa droite (Rambam *Sanhedrin* 1:3) sur deux sièges à dossier, et un filet de marbre marque la limite comme au Beit HaMoked. La salle montre la disposition, pas le nombre ; l'agrandir déplacerait tout le groupe du nord.
- **La Gazit prend son décor au Tanakh, pas à Rome.** Une première version l'avait faite majestueuse à la romaine — colonnes cannelées engagées, entablement, caissons à rosaces, édicule à fronton —, contre la consigne « rien de l'archéologie hérodienne » : la licence de Rambam *Beit HaBe'hira* 1:11 permet d'embellir, elle ne donne pas de forme. Refaite avec les versets : gazit coupée de « טוּר כְּרֻתֹת אֲרָזִים » au sud de la limite (*Melakhim I* 6:36 ; 7:12) ; au nord, la salle de jugement, sol de cèdre (7:7) et parois de cèdre sculptées de coloquintes et de fleurs (6:15, 6:18) ; plafond de poutres de cèdre (6:9) ; sièges sur le trône de Shlomo, dossier arrondi et accoudoirs (10:18-19), sans lions. Deux lectures corrigées en chemin : « סָפוּן בָּאֶרֶז מֵהַקַּרְקַע עַד הַקַּרְקָע » est un **sol** chez Rashi et Radak, pas un lambris — le lambris vient du Bayit ; et le « כֶּבֶשׁ בַּזָּהָב » du trône (*Divrei HaYamim II* 9:18) est une rampe (Metzudat Tzion), pas un marchepied, qui a donc disparu. Le revêtement de trois murs a été ramené au mur du fond, voir la puce suivante.
- **Le cèdre faisait chalet, et ce n'était pas le cèdre.** La nappe photographique du bois est un sapin à lames de 9 cm et à nœuds, réglée fort (couleur 0,70, relief 0,80) : sur 26 amot de paroi continue, un bardage. Trois corrections. Une famille `LAMBRIS` dans `visite/matieres.js`, pour la matière `Cedre_lambris` : même nappe, carreau de 3,6 m au lieu de 1,2, couleur 0,22, relief 0,30, fil procédural à moitié ; le bois des échelles, des bûches et des poutres ne change pas. Un revêtement en panneaux cadrés — fond, montants, traverses devant eux, un panneau par case — au lieu d'une surface nue, les fleurs et les coloquintes sur les traverses, les fleurs agrandies pour se lire de l'entrée. Et moins de bois : seul le mur du fond est revêtu, l'est et l'ouest reviennent à la gazit et à ses rangs de cèdre, ce qui borne aussi l'emprunt au Bayit.
- **La façade a perdu ses bandeaux et gagné ses assises.** Les rovadim du Rambam (*Beit HaBe'hira* 4:9) ceinturaient l'Oulam de vingt-deux bandeaux d'une ama de saillie. Il est seul à lire ainsi *Middot* 3:6 : R. Shemaya, Bartenura et Tiferet Israël y voient les paliers des douze marches, que la visite bâtit déjà. La majorité tranche, les bandeaux sont partis. À leur place, « אַפֵּיק שָׂפָה וְעַיֵּיל שָׂפָה » (*Baba Batra* 4a ; *Soucca* 51b) est bâti, sur tout le bâtiment : une assise sort, une rentre, et les trois marbres y montent en vague, « כאידוותא דימא ». L'ordonnance est dans `bayit/facade.py`, ses palmiers en haut relief dans `primitives/palmiers.py` : pied de six amot en saillie d'une (*Middot* 4:6, Malbim), mur nu au-dessus des poutres, tête en saillie d'un tefa'h (Metsoudat David sur *Melakhim I* 7:9). Les cinq maltera'ot montent en encorbellement, une fenêtre entre deux dattiers et un montant à chapiteau de palmes flanquent la baie (*Ye'hezkel* 41:26), et le rideau de l'entrée (*Ketoubot* 106a) pend ouvert.
- **Pas de colonnes devant, et ce n'est pas un oubli.** *Middot* 3:7-8 et 4:6-7, le Rambam : aucun ne met un fût devant cette façade. Ya'hin et Boaz (*Melakhim I* 7:21) sont du Premier Temple et *Middot* les ignore ; Radak, Ralbag et Metsoudat David les lisent dans l'Oulam, le Malbim seul devant. Les autres fûts de la zone sont les כְּלוֹנָסוֹת de cèdre tendus du mur du Heikhal à celui de l'Oulam (*Middot* 3:8), dedans eux aussi.
- **Le mur montait à 100, il devait s'arrêter à 96.** *Middot* 4:6 compte אֹטֶם 6 + 40 + 1 + 2 + 1 + 1 + 40 + 1 + 2 + 1 + 1 = 96, puis **מַעֲקֶה 3** et **כָּלֵה עוֹרֵב 1**. Le blockout montait le mur à 100 et posait la crête de bronze **au-dessus**, à 101 : le bâtiment dépassait sa propre mesure et n'avait pas de garde-corps. Le mur s'arrête maintenant à 96, le maake et les pointes tiennent dans les 100, et le pourtour suit le vrai contour du toit — il décroche à l'aplomb du mur du Heikhal, l'Oulam débordant de 15 amot au nord et au sud (*Middot* 4:7).
- **Les douze marches avaient le mauvais giron.** *Middot* 3:6 : « רוּם מַעֲלָה חֲצִי אַמָּה **וְשִׁלְחָהּ אַמָּה** ». Elles étaient bâties à 0,5 ama de giron, soit un escalier deux fois trop raide occupant 6 des 22 amot qui séparent l'Oulam du Mizbea'h ; elles en occupent 12, le reste est du plat. C'est là que se tiennent les cohanim pour bénir le peuple (*Tamid* 7:2), et c'est le premier plan du plan 1. Six amot de marches en plus, ce sont six amot de plat en moins : le **Kiyor** (x −65) et les **proxys du plan 5** avaient les pieds enfouis dedans, et sont ressortis sur les 10 amot qui restent. Au passage, *Yoma* 3:8 met le Cohen Gadol **à l'est** du par, face à l'ouest (« וְהַכֹּהֵן עוֹמֵד בַּמִּזְרָח וּפָנָיו לַמַּעֲרָב ») — il était à l'ouest. Vu du nord-est il reste de dos, mais il est passé de l'autre côté de la tête, et la cible du plan 5 a suivi le taureau.
- **Les six lishkot de *Middot* 5:3-4 sont bâties, et pas du même côté du mur.** « שֵׁשׁ לְשָׁכוֹת הָיוּ בָעֲזָרָה » : au nord HaGazit, HaGola et HaEtz, au sud HaMelah, HaParva et HaMedi'hin — girsa de *Yoma* 19a, du Rambam (*Beit HaBe'hira* 5:17) et de Tosfot Yom Tov sur *Middot* 5:3, contre le texte imprimé qui inverse les deux murs. **Les trois du sud et HaGola sont DANS l'Azara**, contre la face intérieure ; HaGazit est à cheval sur le mur, HaEtz seule sur la terrasse du 'Heil, comme les corps de porte. C'est le **Beit HaParva** qui impose le dedans : quatre des cinq immersions du Cohen Gadol se font sur son **toit**, et la Mishna dit ce toit dans le sacré — « וְכֻלָּן בַּקֹּדֶשׁ עַל בֵּית הַפַּרְוָה » (*Yoma* 3:3), « הֱבִיאוּהוּ לְבֵית הַפַּרְוָה, וּבַקֹּדֶשׁ הָיְתָה » (*Yoma* 3:6). Or un bâtiment élevé dans le 'hol et ouvert au קדש a son intérieur sanctifié et **pas son toit** (Tosfot Yom Tov *ad loc.*, d'après *Maasser Sheni* 3:8) : posée dehors, la Parva mettrait l'avoda dans le 'hol. Les deux autres du sud la suivent — HaMedi'hin par la מסיבה qui monte à son toit, HaMelah parce que *Middot* 5:3 les donne comme un groupe. Au nord, HaEtz est « אֲחוֹרֵי שְׁתֵּיהֶן », derrière HaGola : derrière, il n'y a que le mur, et la même règle **autorise** le dehors à une chambre sans usage connu. Ordre le long des murs : d'est en ouest, la formule « סמוכים למערב » manquant à la liste des lishkot (Tosfot Yom Tov, appuyé sur le schéma du commentaire du Rambam). Les x, eux, ne viennent d'aucune source.
- **HaGazit, HaGola, HaEtz : la disposition de Tosfot Yom Tov.** « וְהִיא הָיְתָה אֲחוֹרֵי שְׁתֵּיהֶן, וְגַג שְׁלָשְׁתָּן שָׁוֶה » (*Middot* 5:4) : Tosfot Yom Tov (*ad loc.*, d'après Shiltei HaGiborim) en tire HaGazit à l'est, devant ; HaGola derrière elle, côté cour ; HaEtz derrière HaGola, dos au nord — le mur passe entre les deux, comme il passe au milieu de HaGazit. Le groupe demande 44 amot de mur continu, que seule la portée à l'ouest de Sha'ar HaNitzotz offre — d'où le déplacement de HaGazit, de x −52..−32 à x −158..−138. Tous les corps du pourtour tiennent dans la même saillie de douze amot, et le soreg est à dix amot d'elle, au nord comme au sud. **Écart assumé** : HaEtz est entière dans le 'hol, alors que *Middot* 5:3 donne les six « בָּעֲזָרָה » — derrière HaGola, il n'y a que le mur.
- **Les chambres d'angle de l'Ezrat Nashim n'avaient pas de porte.** *Middot* 2:5 leur refuse le **toit** (« ולא היו מקורות », rattaché aux « חצרות קטורות » d'*Ezekiel* 46:21-22) et ne décrit **aucune porte** — mais des usages qui la supposent : les nazirs y cuisent leurs shelamim, les metzoraim s'y immergent. Quatre murs aveugles ne sont pas une lishka mais une fosse, et c'est ce que le plan 1 en montrait. Chacune s'ouvre sur la cour par la face tournée vers l'axe — **porte inventée**, 6 × 12, faute de pouvoir loger les 20 amot de *Middot* 2:3 dans un mur de 15 dont la hauteur n'a elle-même pas de source.
- **Fenêtre du Beit Avtinas, ce qu'elle ne montre jamais** : la cour. L'appui est à 2 amot du sol d'une chambre posée 26 amot au-dessus de l'Azara, et la caméra n'est que 1,3 ama plus haut que lui : la mire qui rase l'appui franchit le mur de l'Azara à 27 amot et n'atteindrait le sol qu'à 214 amot, bien au-delà du mur nord. Décrire « la cour » dans le prompt revient à la faire inventer.

- **Un travelling avant n'est pas un panoramique.** La première version de la mesure prenait le plus faible des deux sens et condamnait le travelling de la Stoa à 0 % : dans un couloir, aucune pierre n'est commune aux deux frames alors que l'image d'arrivée est l'agrandissement du centre de l'image de départ — exactement ce qu'un i2v sait faire. Ce qui compte n'est pas ce qui sort du cadre, c'est ce qui y entre sans avoir été annoncé. Corollaire : l'occultation doit être testée, sinon une grue qui se lève au-dessus d'un mur passe à 100 % de couverture pour un pays qu'elle n'avait jamais vu (mesuré sur le plan 14).
- **La colonne de fumée était une tour.** 12 amot de large sur 80 de haut : elle barrait le cadre de haut en bas et couvrait la façade depuis l'est. Ramenée à 7 amot au sommet sur 45 de haut. Un proxy doit dire « de la fumée, ici », pas devenir le sujet.
- **Puis une colonne de pierre.** Le tronc de cône lisse, même évasé, gardait un bord droit et une section constante — le styliseur y voyait un fût. Quinze sphères chevauchées, de plus en plus larges et écartées de l'axe en montant, dérive au sud en haut : silhouette bosselée, passe Z toujours écrite (`nuee` reste opaque).
- **Israël, Lévi, Cohen ne se distinguaient pas.** Une seule silhouette pour tous, et Léviim comme cohanim en `MAT_LIN` : à vingt amot le styliseur ne lit qu'un corps. Trois tenues (`silhouette(..., tenue=)`) : le peuple en talith rabattu sur la tête (capuche, six sur dix) ou tête nue ; les Léviim en robe de lin **avec leur instrument** — neuf kinorot, deux nevalim, un tziltzal (*Arakhin* 2:5, 2:3 ; *Tamid* 7:3), les ketanim sans (*Arakhin* 2:6) ; les cohanim en lin, coiffe plate et avnet (*Yoma* 7:5), sans couleur.
- **La foule était au garde-à-vous.** Grille à pas de 2 amot et jitter d'un quart de pas : des rangs. `foule()` défait la grille par trois tirages — écart de plus de la moitié du pas, lacet ±20° (les pièces sont bâties à l'origine et posées avec `rotation_euler`), et des vides : une case de 3 × 3 sur trois clairsemée. Léviim en rang, sans lacet : un chœur. Le portique sud passe par le même `figurant()`.
- **Le sol ne se lisait ni en relief ni en dallage.** Joint de 1,2 cm invisible passé vingt amot, et ±5 % de valeur tirés par dalle : des taches. Joint à 0,05 ama, plus creusé dans la passe Normal ; dalles à ±1,5 %.
- **`inspect --foule` comptait les pièces.** Depuis que la silhouette a sept pièces, chaque objet comptait pour une figure et les groupes tombaient sous le seuil de cinq. Les pièces sont regroupées par figure (`figure_de_foule`), boîte enveloppante par figure.
- **Ce qui reste illisible en couleur se stylise avec `--structure`.** La rampe — chaulée, contre un autel chaulé, sur un dallage clair, en lumière ambiante — ne donne aucune arête au rendu couleur, quel que soit le poste de caméra : trois cadrages essayés, aucun ne la détache. C'est le cas de la Stoa du plan 2, et la réponse est la même : joindre la carte de profondeur. Un défaut de matière ne se corrige pas en déplaçant la caméra.
- **Valeur de l'ama : 0,48 m, gelée.** Elle ne change aucun cadrage — toute la géométrie passe par `m()` et la perspective est invariante d'échelle. Elle ne touche que deux choses : `H_HOMME = 3.65`, où l'homme est défini en mètres (1,75 m ÷ 0,48), et les trois lampes ponctuelles en watts (ma'arakha 1500, flammes de la Menora 15, ma'hta 8), dont l'éclairement varie en 1/ama² quand le soleil, en W/m², est invariant. À l'image, la seule différence est la taille d'un homme contre le bâtiment : 3,65 % de la façade de 100 amot ici, 3,04 % à 0,576 — et le plan 6 n'a pas besoin d'une foule 20 % plus petite.
- **Branches de la Menora : droites, en diagonale** (Rambam, Rashi ; `MENORA_DROITE = True`). Le choix ne vit pas dans la géométrie : dans le Heikhal, sur 920 rayons, seules les deux marches de pierre touchent l'écran — la tige, les branches et les coupes tiennent sous 0,1 % du cadre. C'est le styliseur qui dessine les branches, et sans consigne il peint la courbe de l'Arc de Titus. La forme est donc écrite dans les prompts 9a et 13a et dans le NÉGATIF commun ; sans cela le réglage du script ne décide de rien. Dans la visite, où l'on s'approche à pied, c'est au contraire la géométrie qui la porte.
- **Couronne d'Hélène, sortie du mur.** Posée à x −92,5, l'anneau de 2,4 amot s'enfonçait de 1,9 dans le linteau du mur est du Heikhal (x −98..−92) : le plan 8 ne la touchait d'aucun rayon alors que son prompt la décrit. Centre reporté à **x −90,6**, à l'est de la face du mur d'au moins son rayon, sous la vigne (vigne z 29,7..36,3, couronne 27,9..28,1).

### Finitions du 8/09

- **Architecture seule.** `FOULE = False` : plus un personnage — ni peuple, ni cohanim, ni Léviim, toute la collection `76_Foule` reste à bâtir. Remettre `True` la reconstruit.
- **Le pays existe.** Rien n'était modélisé au-delà du Har HaBayit : le Temple se lisait posé sur une mer (c'est pour cela que le ciel physique avait été écarté), et une grue découvrait par-dessus le mur un vide que le styliseur remplissait à sa guise. Collection `01_Pays` : une nappe de 12 000 × 12 000 amot dont la cote suit un profil est-ouest et nord-sud lissé sur les cotes réelles (esplanade 740 m, Kidron 650, mont des Oliviers 810, Tyropéon 700, ville haute 770 — en amot depuis le dallage, **CHOIX**, aucune source), plus un bruit ; ~1200 maisons à toit plat, denses à l'ouest et au sud (la ville haute, la cité de David), clairsemées sur le mont des Oliviers ; ~1000 oliviers, presque tous à l'est. Vers l'ouest la crête est tenue à 60 amot pour passer **sous la ligne de toit du plan 1** (à 850 amot le faîte est vu 0,35° sous l'horizontale) : le Sanctuaire garde sa silhouette sur le ciel à l'arrivée, et l'a sur les collines au départ. Sous l'esplanade, un bloc de soutènement descend au rocher (−240) : les murs d'Hérode.
- **L'export ne mesure pas le pays.** La plage de la carte de profondeur se mesure sur la passe Z ; à trois kilomètres, le pays tirait la borne lointaine des plans 1, 1b, 14b et 15 hors du Temple et l'échelle log n'y laissait plus qu'un cinquième de sa plage. `plage_z` masque `01_Pays` le temps de la mesure ; dans la carte il reste, écrêté au noir du fond — ce qu'il était déjà quand il n'existait pas.
- **Enceinte : portiques couverts, crête crénelée.** « הַר הַבַּיִת סְטָיו כָּפוּל הָיָה… סְטָיו לִפְנִים מִסְּטָיו » (*Pesa'him* 13b) : colonnade double, et la même page parle du « גַּג הָאִיצְטְבָא », son toit — sur lequel on posait les deux hallot. À ciel ouvert, vues d'en haut, les colonnes se lisaient en rangées de bornes. Toit du mur à la rangée de colonnes sur les quatre côtés (plafond de cèdre, dessus en pierre — un toit de cèdre faisait une bande brune de cinq cents amot), et le portique est **bas comme son mur** (*Middot* 2:4 ; colonnes à 21). Merlons sur les quatre crêtes : **CHOIX**, appareil hérodien que les stylisations des plans 1 et 14b dessinaient d'elles-mêmes (« crenellated outer wall »). Couronnement d'une ama en débord sur les murs de l'Azara et de l'Ezrat Nashim, interrompu aux corps de porte qui passent la crête.
- **Six portes à battants d'or.** « כָּל הַשְּׁעָרִים שֶׁהָיוּ שָׁם נִשְׁתַּנּוּ לִהְיוֹת שֶׁל זָהָב, חוּץ מִשַּׁעֲרֵי נִיקָנוֹר » (*Middot* 2:3 ; *Yoma* 3:10) : rabattus dans l'embrasure comme ceux de Nikanor et du Heikhal, ouverts dès l'aube (*Tamid* 3:7). Le פתח de HaGazit n'en a pas — ce n'est pas un שער. La porte est de l'Ezrat Nashim aussi.
- **Soreg en treillis.** Poteaux au pas de 3 amot et deux lisses de bois : la lame pleine se lisait en muret, quand la fiche (§2) veut « une séparation légère, pas un mur ».
- **Gezuztra sur colonnes.** La galerie des femmes (*Middot* 2:5 ; *Soucca* 51b) traversait les chambres d'angle et flottait : elle court maintenant entre elles, sur des colonnes, avec un garde-corps.
- **Le yessod ne fait pas le tour.** « הַיְסוֹד הָיָה מְהַלֵּךְ עַל פְּנֵי כָל הַצָּפוֹן וְעַל פְּנֵי כָל הַמַּעֲרָב, וְאוֹכֵל בַּדָּרוֹם אַמָּה אַחַת וּבַמִּזְרָח אַמָּה אַחַת » (*Middot* 3:1 ; fiche §6) : la base était bâtie sur les quatre côtés. Nord et ouest entiers, une ama à l'angle sud-ouest, une à l'angle nord-est, et le corps descend au sol sur les faces est et sud. Avec lui : le **'hout hasikra** à mi-hauteur (*Middot* 3:1), les **deux petites rampes** vers le sovev (à l'ouest) et vers le yessod (à l'est) (*Middot* 3:3 ; Rambam *Beit HaBe'hira* 2:14), et **quatre ma'arakhot** en lits de bûches croisées — Rambam *Temidin ouMousafin* 2:4 en compte quatre le jour de Kippour (l'avis de R. Yossi, *Yoma* 4:6 ; R. Meir cinq, R. Yehouda trois) : la grande à l'est, celle de la ketoret à l'angle sud-ouest (*Tamid* 2:4-5), les deux autres où l'on veut. La colonne de fumée part de la grande.
- **Kiyor à douze robinets.** Profil tourné sur son כַּן (Ex. 30:18), les « שְׁנֵים עָשָׂר דַּד » de Ben Katin (*Yoma* 3:10), l'eau dans la vasque.
- **Les crochets des ninnasin.** « וְאֻנְקְלָיוֹת שֶׁל בַּרְזֶל הָיוּ קְבוּעִין בָּהֶן, שְׁלֹשָׁה סְדָרִים » (*Middot* 3:5) : trois rangs de crochets de fer sur les deux faces de chaque bloc de cèdre, qui monte à 1,2 ama pour les porter.
- **Les fenêtres du Heikhal sont des baies.** Elles étaient des boîtes de chaux noyées dans le mur, coplanaires avec ses faces : un rectangle blanc qui clignotait sur l'or du plan 9a. « שְׁקוּפִים אֲטוּמִים », étroites dedans et larges dehors (*Mena'hot* 86b) : embrasure extérieure de 3 × 6, intérieure de 1,2 × 4, percées dans le mur **et** dans le placage d'or — les murs nord et sud du corps sont bâtis en deux épaisseurs, chacune par `paroi_percee`.
- **L'or est articulé.** Sous le plafond d'or du Heikhal et du Kodesh HaKodashim, des poutres de caissons d'or ; corniche et plinthe le long des murs. Le lambris de cèdre (fiche §8b) est derrière l'or, « כָּל הַבַּיִת טוּחַ בְּזָהָב » (*Middot* 4:1). Le relevé du plan 9b finissait sur un aplat.
- **L'Oulam a ses klonsot, et sa hauteur.** « כְּלוֹנָסוֹת שֶׁל אֶרֶז הָיוּ קְבוּעִין מִכָּתְלוֹ שֶׁל הֵיכָל לְכָתְלוֹ שֶׁל אוּלָם » (*Middot* 3:8) : dix poutres rondes tendues d'un mur à l'autre, au-dessus de la baie (R. Shemaya). La salle s'arrêtait à 40 amot sous une masse pleine ; elle monte maintenant à 91, sous le toit (Tiferet Israël sur 3:8).
- **La vigne est palissée.** « גֶּפֶן שֶׁל זָהָב… מֻדְלָה עַל גַּבֵּי כְלוֹנָסוֹת, וְכָל מִי שֶׁהוּא מִתְנַדֵּב עָלֶה אוֹ גַרְגִּיר אוֹ אֶשְׁכּוֹל, מֵבִיא וְתוֹלֶה בָהּ » (*Middot* 3:8) : l'anneau nu se stylisait en cerceau. Deux perches montent sous les klonsot, une traverse, vingt-quatre feuilles et douze grappes sur l'anneau. La couronne d'Hélène pend au bas de la vigne par trois chaînes (**CHOIX**) et porte huit pointes : une couronne, pas un anneau.
- **La Menora a ses coupes, boutons et fleurs** (Ex. 25:31-36 ; *Mena'hot* 28b) : trois coupes, un bouton et une fleur par branche, un bouton sous chaque paire de branches, quatre coupes sur la tige ; pied à trois jambes (Rambam *Beit HaBe'hira* 3:2). À 0,1 % du cadre au plan 9a cela ne décide toujours de rien — les branches restent écrites dans les prompts —, mais la tige nue et ses six tubes se lisaient en râteau.
- **La Menora se regarde de près.** Dans la visite on marche jusqu'à elle, et des cônes et des sphères à dix facettes n'y tenaient pas. Chaque ornement est maintenant tourné sur son profil, le long de sa tige ou de sa branche (`revolution_axe`) : la tige posée tefa'h par tefa'h comme dans *Mena'hot* 28b, une seule taille par sorte d'ornement (Rambam sur *Mena'hot* 3:7), coupes, boutons et fleurs aux formes de *Beit HaBe'hira* 3:9 et côtes d'amande, yerekh et trois pieds, lampes à bec tournées vers celle du milieu (3:8), et le kuz sur la deuxième marche (*Tamid* 3:9). Elle était aussi trop fine : creuse, ce que *Beit HaBe'hira* 3:4 permet, elle prend l'épaisseur d'un chandelier de temple sans dépasser son kikar d'or (Rashi sur *Shemot* 25:39). La visite y bat les cupules d'amande de l'or (`Or_mikshe`) et fait vaciller ses sept flammes. Tout est dans la fiche, avec ce qui reste CHOIX.

### Tradition juive seulement (8/09, second passage)

Consigne : embellir d'après les textes, **rien de l'archéologie hérodienne** — pas de bossage, pas de chapiteaux corinthiens, pas de façade dorée (*Baba Batra* 4a la refuse de toute façon), pas d'Antonia, pas d'arches. Priorité au Premier Temple (Tanakh), puis à la Mishna quand elle est compatible. Chaque objet cite sa source dans le script.

**Josèphe est sorti du dépôt (8/09, troisième passage).** Il ne restait de lui que des cotes ou des formes qu'aucune source juive ne portait, et à chaque fois le corpus disait la même chose ou mieux : les portiques de l'esplanade viennent maintenant de *Pesa'him* 13b (« הַר הַבַּיִת סְטָיו כָּפוּל הָיָה », et « גַּג הָאִיצְטְבָא » pour leur toit), le cèdre des plafonds de *Melakhim I* 6:9, le kaleh orev du Rambam sur *Middot* 4:6, la taille des pierres de *Melakhim I* 7:10. Les passages qui ne servaient qu'à dire « le film suit la guemara **contre** Josèphe » disent maintenant ce que dit la guemara, sans l'adversaire.

**Le liseré n'est pas un bossage.** L'appareil porte un joint creusé et un liseré ciselé qui le borde, mais le champ du bloc reste **plat et lisse** : « אֲבָנִים יְקָרֹת כְּמִדּוֹת גָּזִית מְגֹרָרוֹת בַּמְּגֵרָה מִבַּיִת וּמִחוּץ » (*Melakhim I* 7:9), des pierres sciées à la mesure, dedans et dehors. C'est le verset lui-même qui interdit le bossage rustique, et la largeur du liseré qui reste un CHOIX.

**Premier Temple, dans le Second.** Le principe est celui de *Menachot* 98b, qui range les dix menorot et les dix tables de Shlomo autour de celles de Moshé : les kelim de Shlomo cohabitent avec ceux de la Mishna.
- **Ya'hin et Boaz** (*Melakhim I* 7:15-22, 41-42 ; *Divrei HaYamim II* 3:15-17) : **dans l'Oulam**, de part et d'autre de la baie, 18 amot de fût et 5 de chapiteau (fiche §8a-bis). Une version les avait dressées devant la façade, à 75 amot : écartée. Les marches font 22 amot de large, face à la baie seule (R. Yaakov Emden sur *Middot* 3:6).
- **La Mer** (*Melakhim I* 7:23-26, 39) : dix amot de bord à bord, lèvre en lys, deux rangs de coloquintes, douze bœufs, trois par vent, croupe au centre. Au sud-est du bâtiment, entre les marches de l'Oulam et la rampe.
- **Les dix mekhonot** (*Melakhim I* 7:27-39) : socles 4 × 4 × 3 sur roues d'une ama et demie, cuve de quatre amot ; cinq par flanc, **sur l'épaule du bâtiment** — à côté du corps, sur le sol de l'Azara : l'otem de six amot ne déborde pas le corps (*Middot* 4:7). Les panneaux à lions, bœufs et keruvim ne sont que des cadres.
- **Keruvim, palmiers, fleurs épanouies, boutons et cordes** (*Melakhim I* 6:29 et 6:18 ; ordre de *Yé'hezkel* 41:18-19, keruv à deux visages) : en **relief** sur l'or de tous les murs du Heikhal et du Kodesh HaKodashim, « וּבוֹלֵט בִּמְקוֹם בְּלִיטָתוֹ » (Rashi 6:35) : deux registres jusqu'au-dessus de l'entrée (*Ye'hezkel* 41:20), keruv et **palmette de même hauteur, tangents** — sur les parois la תִּמֹרָה est « צוּרַת דִּקְלִין » (Targum Yonatan 6:29), rendue en grand éventail de palmes étagées plutôt qu'en arbre, et non le chapiteau que Rashi décrit sur *Ye'hezkel* 40:16, qui parle des jambages, **guirlandes** entre eux — un cordon torsadé, et boutons et corolles enfilés dessus, « אָטוּנִין שׁוֹשַׁנִין » (Targum Yonatan 6:29), « פְּטוּרֵי לְשׁוֹן חֲבָלִים » (Rashi 6:18) —, **montants tressés** aux deux angles (« מֵסַב קָלַע » = « מֻקֶּפֶת צִיּוּרִין », Rashi), et au-dessus de 22 amot le **panneautage** que *Ye'hezkel* 41:16-17 fait monter jusqu'au haut du mur — quatre rangs de panneaux carrés d'une même mesure (« מִדּוֹת »), chacun fermé par un cordon, sans aucune FIGURE (41:20), mais portant la brindille que *Melakhim I* 6:18 taille dans le lambris lui-même : « מִקְלַעַת פְּקָעִים וּפְטוּרֵי צִצִּים », le bouton et la fleur ouverte. 0,10 ama de saillie. Le keruv est la 'haya de la vision (*Ye'hezkel* 10:20) : deux ailes qui couvrent le corps, deux immenses ailes levées au-dessus de la tête à rangs de plumes étagés (1:11), les mains dessous, une jambe au sabot fendu (1:7), une petite tête à un seul crâne portant la face du lion et celle de l'homme, sans traits ; tendues à l'horizontale, les ailes se lisaient en aile d'Isis. Les vantaux portent les mêmes figures (41:25). Remplace le motif générique de rinceaux comme ornement du bâtiment (les maltera'ot gardent le leur).
- **Sol d'or** (*Melakhim I* 6:30) dans le Heikhal et le Devir.
- **Chaînes d'or devant le Devir** (*Melakhim I* 6:21) : trois chaînettes sous le plafond, de mur à mur, devant la parokhet.
- **Dix menorot et dix tables** (*Melakhim I* 7:48-49 ; *Menachot* 98b) : essayées en rang est-ouest autour de celles de Moshé, puis **retirées** — dans le Heikhal, onze menorot se lisent comme un bug, pas comme Shlomo. `menora()` et `shulchan()` restent des fonctions.

**Mishna, là où c'est compatible.**
- **Treize shofarot** (*Shekalim* 6:5) le long du mur est de l'Ezrat Nashim, étroits en haut, larges en bas.
- **Candélabres de Simhat Beit HaShoeva** (*Soucca* 5:2-3 ; 52b) : quatre mâts d'or de cinquante amot, quatre coupes et quatre échelles chacun, dans l'Ezrat Nashim. CHOIX assumé : c'est une installation de Soucot, laissée dressée le jour de Kippour ; `CANDELABRES_SHOEVA = False` les retire. Ils dominent l'enceinte dans les plans 4, 6 et 14b.
- **Les deux pishpeshim de Nikanor** (*Middot* 2:6), vantaux de bronze côté Azara seulement — la face est domine les marches de sept amot et demie.
- **Le mukhni de Ben Katin** (*Yoma* 3:10 ; 37a) : potence, roue et chaîne au bord du Kiyor.
- **La magrefa** (*Tamid* 5:6 ; *Arakhin* 10b) posée entre l'Oulam et l'autel.
- **La tablette d'or d'Hélène** (*Yoma* 3:10) sur l'or du mur est de l'Oulam. Sa nivreshet existait déjà : c'est `Nivreshet_Helene` (*Yoma* 37b).
- **Le dessin de Shushan** (*Middot* 1:3) en bas-relief au-dessus de la porte est du Har HaBayit.
- Écarté : les trois étages des ta'im (*Middot* 4:4) n'ont aucune expression extérieure sourcée ; les treize brèches du soreg ne sont plus visibles une fois réparées.

### Niveaux et accès (8/09, troisième passage)

Trois défauts relevés à l'œil dans le .blend, tous réels, corrigés dans le script.
- **Le Doukhan était un mur.** Trois boîtes emboîtées, la plus haute la plus large : 2,5 amot de haut sur 80 de long en travers de la porte de Nikanor, à 11 amot d'elle. *Middot* 2:6 (R. Eliezer ben Yaakov) décrit une volée : une marche d'une ama, puis le Doukhan et ses trois demi-marches, « נִמְצֵאת עֶזְרַת כֹּהֲנִים גְּבוֹהָה מֵעֶזְרַת יִשְׂרָאֵל שְׁתֵּי אַמּוֹת וּמֶחֱצָה ». C'est maintenant un escalier sur toute la largeur, et **l'Ezrat Israël est 2,5 amot sous l'Ezrat Kohanim** (`Z_EZI = -2.5`, x −11..0). Par conséquent, avec les quinze marches de *Middot* 2:5, l'Ezrat Nashim passe de −7,5 à **−10**, et le Har HaBayit de −13,5 à **−16** avec les douze marches du 'Heil. Tout le reste est relatif à ces constantes et suit.
- **Le trou entre les vantaux de Nikanor.** Le sol de l'Azara s'arrêtait au nu du mur, les marches commençaient à l'autre nu : dans les cinq amot d'épaisseur, on voyait le dallage du Har HaBayit. `Nikanor_seuil` continue le sol de l'Ezrat Israël dans la baie ; vantaux, linteau, pishpeshim et les deux lishkot de Nikanor descendent avec elle.
- **Les portes latérales sur le vide.** Les douze marches du 'Heil n'existaient qu'à l'est ; au nord, au sud et à l'ouest, les portes ouvraient sur une chute de 13,5 amot. Le 'Heil est maintenant une **terrasse** au niveau de l'Ezrat Nashim sur les trois autres côtés, avec ses douze marches vers le soreg (*Middot* 2:3), à l'ouest sans terrasse (dix amot : quatre de plat et six de marches). Les corps de porte et lishkot du pourtour sont posés dessus — leur porte sur le 'Heil s'ouvre au niveau de la terrasse. Devant les trois portes sans corps de porte (Korban, Bekhorot, Delek), **vingt marches de demi-ama** montent de la terrasse à la baie ; Moked, Nitzotz et Mayim montent dans leur bâtiment (non modelé).

### Les ma'arakhot (9/09)

De près, dans la visite, les quatre bûchers étaient une dalle orange posée sur six
bûches : deux lits jointifs sous une boîte de braise, et une matière procédurale que
glTF ne transporte pas — il n'en restait que la couleur de base, uniforme.

- **Les gzirin ne sont pas jointifs.** « וְרֶוַח הָיָה בֵין הַגִּזְרִין, שֶׁהָיוּ מַצִּיתִין אֶת הָאֲלִיתָא
  מִשָּׁם » (*Tamid* 2:4 ; Rambam *Temidin ouMousafin* 2:7) : entre les bûches on glissait le
  petit bois d'allumage. C'est ce vide-là qui fait lire un bûcher. Trois lits croisés,
  bûches de longueur, de diamètre et de position tirées du nom (`alea`), bouts qui
  dépassent.
- **Le bûcher n'est pas en chêne.** « בְּמֻרְבִּיּוֹת שֶׁל תְּאֵנָה וְשֶׁל אֱגוֹז וְשֶׁל עֵץ שָׁמֶן »
  (*Tamid* 2:3) — figuier, noyer, pin ; olivier et vigne exclus. Bois sec et sombre, là
  où le chêne des maltera'ot est clair. Et il ne le reste pas : `Bois_maarakha`,
  `Bois_roussi`, `Bois_charbon` du lit du bas au lit du dessus — le feu descend, et un
  bûcher d'un seul ton se lit en palette.
- **Les gehalim sont un maillage, pas une boîte.** `braises()` pose une nappe de
  charbons empilés — grille déformée en hauteur et en plan, bord tenu à la maille
  exacte, un seul maillage. Aucune matière ne rend sa silhouette à une dalle.
- **La braise se lit en plein jour.** Famille `BRAISE` dans `visite/matieres.js` : croûte
  de charbon à l'échelle du poing, plaques de cendre grise, et le rouge SEULEMENT là où
  une fente tombe dans un creux, avec un souffle lent. L'émission passe par
  `emissivemap_fragment` — une braise dont chaque point rougeoie autant est de la lave,
  et c'est ce que donnait `material.emissive` seul. Le .glb sort une couleur de base
  presque noire : la visite lui rend un gris moyen, sinon la matière n'a plus de place
  pour monter jusqu'à la cendre.
- **Seuils normalisés.** `grainNorme()` : les octaves de `grain` somment à 0,875, ou 0,75
  sans la troisième. Un seuil écrit sur la valeur brute ne coupe donc pas au même endroit
  de la distribution selon le profil — celui de la braise se prend sur [0, 1].
- **Le tapoua'h** (*Tamid* 2:2 ; Rambam *Temidin ouMousafin* 2:7), non fait ici, est
  modelé depuis le 14/09.

### La vigne et la couronne (9/09)

De près, dans la visite, la Gefen Zahav n'avait aucun travail de modélisation : un
tore de 3 amot ceint de vingt-quatre plaques rectangulaires plantées à 15° pile, des
grappes de six sphères recopiées douze fois. À l'écran, un pignon de vélo. La couronne
d'Hélène, sous lui, était un tore et huit cônes à six faces.

- **La vigne est palissée, donc elle n'est pas un cercle.** « גֶּפֶן שֶׁל זָהָב הָיְתָה עוֹמֶדֶת
  עַל פִּתְחוֹ שֶׁל הֵיכָל, וּמֻדְלָה עַל גַּבֵּי כְלוֹנָסוֹת » (*Middot* 3:8) : מֻדְלָה, palissée sur des
  perches. Aucune source ne met d'anneau ici. Deux perches montent du sol de l'Oulam
  aux klonsot (y ±5,5, **hors des jambages** de la porte de 10), trois lits les
  traversent, un cep monte le long de la perche sud (**CHOIX** : la michna ne dit pas
  d'où il part), huit guirlandes retombent entre deux points d'un même lit — et c'est
  de leur creux que pendent les grappes.
- **Le désordre est dans la michna, pas dans le goût.** « כָּל מִי שֶׁהוּא מִתְנַדֵּב עָלֶה, אוֹ
  גַרְגִּיר, אוֹ אֶשְׁכּוֹל, מֵבִיא וְתוֹלֶה בָהּ » (*ibid.*), que Bartenura lit « כִּדְמוּת גַּרְגִּיר אוֹ עָלֶה
  אוֹ אֶשְׁכּוֹל » : ce sont des dons séparés, faits par des mains différentes. Un pas de 15°
  et vingt-quatre feuilles identiques disaient le contraire. Cinquante-quatre feuilles
  à cinq lobes pliées en gouttière, seize grappes de vingt-huit baies, neuf vrilles,
  taille et inclinaison tirées du nom (`alea`).
- **Rien ne descend dans la mire.** Le point le plus bas de la vigne est une grappe à
  z 27,6, au-dessus du linteau de la porte du Heikhal (26) ; les perches sont hors des
  jambages. Les feuilles ne poussent que sur les sarments, pas sur le cep — sur le cep
  l'une d'elles tombait à z 9,2, devant la porte (*Middot* 2:4).
- **La couronne devait renvoyer le soleil.** « בְּשָׁעָה שֶׁהַחַמָּה זוֹרַחַת נִיצוֹצוֹת יוֹצְאִין מִמֶּנָּה,
  וְהַכֹּל יוֹדְעִין שֶׁהִגִּיעַ זְמַן קְרִיאַת שְׁמַע » (*Yoma* 37b sur *Yoma* 3:10) : c'est son emploi,
  prendre le premier jour par l'ouverture est de l'Oulam. Un tore et huit cônes à six
  faces n'en renvoyaient rien. Bandeau plein tourné, douze fleurons creux tournés vers
  l'est, douze gouttes sous le jonc, et trois **chaînes à maillons** jusqu'au premier
  lit — un cylindre tendu se lisait en tige. Middot n'en donne pas les cotes.
- **Trois helpers de plus, aucun opérateur.** `limbe` (lame à contour libre : la
  `plaque` qui a droit à des lobes et à un creux), `chaine` (maillons enfilés, un plan
  sur deux tourné), `courbe` (bézier quadratique, le tracé d'un sarment ou d'une
  guirlande). `revolution(capots=False)` pour un bandeau creux, ouvert en haut comme en
  bas : les deux disques d'extrémité en faisaient un seau.
- **Les שַׁרְשְׁרוֹת de l'Oulam sont posées.** « וְשַׁרְשְׁרוֹת שֶׁל זָהָב הָיוּ קְבוּעוֹת בְּתִקְרַת הָאוּלָם,
  שֶׁבָּהֶן פִּרְחֵי כְהֻנָּה עוֹלִין וְרוֹאִין אֶת הָעֲטָרֹת » (*Middot* 3:8). R. Shemaya, cité par le Tossefot
  Yom Tov (*ad loc.*), dit comment : « וְתוֹלוֹת לְמַטָּה בָּאוּלָם שֶׁאוֹחֲזִין בָּהֶן פִּרְחֵי כְהֻנָּה מְפַסְּגִין
  וְעוֹלִין » — elles pendent dans le vide de l'Oulam et on y monte à la force des bras. Elles
  descendent donc **à hauteur de main** (z 9,5), pas à mi-hauteur. Quatre chaînes sous la
  poutre centrale du plafond (x −86,5), à y ±13 et ±24 : au-delà de la mire de *Middot* 2:4
  et à l'écart des kotarot de Ya'hin et Boaz. Nombre et place : **CHOIX**. Concept
  `sharsherot_oulam` dans la visite, avec sa notice.
- **Une chaîne longue se paie en sommets.** 476 maillons à 10 × 6 segments ajoutaient 4 Mo
  au `.glb` — plus que la vigne entière, pour un détail qu'on ne voit que dans l'Oulam.
  Maillon plus gros (R 0,24) et moins facetté (8 × 5) : 396 maillons, +2,5 Mo, et à
  hauteur d'œil la différence ne se lit pas. `chaine` prend `majeur`/`mineur` ; la
  couronne garde les siens.
- **Les עֲטָרֹת ne sont pas modelées.** Leur place est disputée : aux fenêtres de l'**aliyah
  de l'Oulam** (Melekhet Shlomo *ad loc.*), étage que ce blockout ne bâtit pas (CHOIX de
  suivre Rashi), ou aux **fenêtres du Heikhal** (Bartenura *ad loc.* ; Abravanel sur
  *Zekharia* 6:14), qui ne se voient pas de l'Oulam.

### Revue des sources (10/09)

La relecture des notices de la visite contre Sefaria a trouvé des écarts que le blockout
portait aussi. Ils sont corrigés dans le script, la fiche et les trois langues de la visite.

- **Les douze marches ont leurs rovadim.** « אַמָּה אַמָּה וְרֹבֶד שָׁלֹשׁ, וְאַמָּה אַמָּה וְרֹבֶד שָׁלֹשׁ.
  וְהָעֶלְיוֹנָה, אַמָּה אַמָּה וְרֹבֶד אַרְבַּע » (*Middot* 3:6) : la 4e et la 7e font trois amot de
  giron, la 12e quatre (Bartenura *ad loc.*). Les marches prennent **19** des 22 amot, pas
  12, et il ne reste que 3 amot de plat au pied du Mizbea'h (`GIRONS_ULAM`). Le **Kiyor**
  n'y tenait plus : il passe au sud de la volée (y −8 → −14), ce que « וּמָשׁוּךְ כְּלַפֵּי
  הַדָּרוֹם » demandait déjà. Le repère « Au Kiyor » suit.
- **La nivreshet est une lampe.** « מנורה », glose Bartenura sur *Yoma* 3:10, que Tosfot
  Yom Tov rapproche de la « נברשתא » de Daniel 5:5. Le bandeau à fleurons devient une vasque
  d'or bombée à douze becs, pendue aux mêmes trois chaînes. Forme : **CHOIX**. Les objets
  s'appellent `Nivreshet_Helene` et le préfixe de `concepts.json` suit.
- **Les portes de 'Houlda font 10 de large.** « כָּל הַפְּתָחִים וְהַשְּׁעָרִים שֶׁהָיוּ שָׁם, גָּבְהָן עֶשְׂרִים
  אַמָּה, וְרָחְבָּן עֶשֶׂר אַמּוֹת, חוּץ מִשֶּׁל אוּלָם » (*Middot* 2:3) : elles en avaient 20.
- **Le Heikhal a ses battants intérieurs.** « וְהַפְּנִימִיּוֹת נִפְתָּחוֹת לְתוֹךְ הַבַּיִת לְכַסּוֹת אַחַר
  הַדְּלָתוֹת » (*Middot* 4:1) : deux vantaux sculptés à plat contre le mur est, dans le
  Heikhal. Derrière eux, ni placage ni champ sculpté sur vingt amot — « שֶׁכָּל הַבַּיִת טוּחַ בְּזָהָב,
  חוּץ מֵאַחַר הַדְּלָתוֹת » (*Middot* 4:1) ; le bandeau haut du champ court au-dessus.
- **La magrefa qu'on jette est une pelle.** « כלי גדול שהיו זורקים אותו כדי להשמיע קול » (Bartenura
  sur *Tamid* 5:6), « כלי שלישי שמשמיע קול והיה גם צורתו כצורת מגריפה » (Tosfot Yom Tov *ad loc.*) :
  pas l'instrument à dix trous d'*Arakhin* 10b-11a, qui se serait brisé. La boîte à dix tuyaux
  devient un couvercle de bronze à manche couché au sol, « כמין כסוי הקדרה של מתכת דק ולו בית
  יד » (Rashi sur *Shemot* 27:3). Écarté : le Raavad, rapporté par le Rashash, qui les
  identifie. Diamètre et manche : **CHOIX**.
- **Le portique double fait le tour.** Ni le nom « Stoa royale » ni le second rang réservé au
  sud ne viennent du corpus. « הַר הַבַּיִת סְטָיו כָּפוּל הָיָה… סְטָיו לִפְנִים מִסְּטָיו » (*Pesa'him* 13b), que
  Rashi lit « האיצטבא סביב סביב מקפת ובתוך אותו הקף עוד אחר » : deux rangs en anneaux sur les
  quatre côtés (`RANGS_PORTIQUE`), à 15 et 30 amot du mur. Plus de colonne devant les cinq
  portes. `stoa_royale` fusionne dans le concept `portiques`, `Stoa_sud_*` devient
  `Portique_sud_*`.
- **L'Azara n'était pas à sa place sur l'esplanade.** « רֻבּוֹ מִן הַדָּרוֹם, שֵׁנִי לוֹ מִן הַמִּזְרָח, שְׁלִישִׁי לוֹ
  מִן הַצָּפוֹן, מִעוּטוֹ מִן הַמַּעֲרָב » (*Middot* 2:1) se mesure du mur du Har HaBayit à celui de
  l'Azara, « חומת העזרה » (Rambam et Bartenura *ad loc.*), l'Ezrat Nashim comptant dans l'est
  (Tosfot Yom Tov). Le modèle donnait est 283 contre sud 197,5, et ne laissait à l'ouest que
  12 amot entre le mur et le soreg — le rang de portique à 15 amot y était planté dans le
  soreg. L'enceinte reste à 500 × 500 (`HX0, HX1 = -274, 226` ; `HY0, HY1 = -307, 193`) : sud
  234,5, est 221, nord 120,5, ouest 82. Le bâtiment est centré d'est en ouest (81 amot devant
  l'Ezrat Nashim, 82 derrière l'Azara) ; seul le nord-sud est décentré, comme l'ordre l'exige.
  Écarté : R. Yehosef Ashkenazi (Melekhet Shelomoh), qui compte l'est depuis l'Ezrat Nashim —
  avec 163 amot libres d'est en ouest à partager, il coince le Temple dans l'angle nord-ouest
  (essayé : sud 265,5, est 110, nord 89,5, ouest 53). Le repère « Har HaBayit, sur l'axe est »
  passe en x 185. Le relief suit `HX0`, `HX1`, `HY0` et `HY1`.
- **Les keruvim sont tournés de biais.** « ומצודדים פניהם כתלמיד הנפטר מרבו » (*Bava Batra*
  99a) : ni tout à fait l'un vers l'autre, ni tout à fait vers la Maison. 20° vers l'est
  (`BIAIS_KERUV`, **CHOIX**), les mains se rejoignent toujours au milieu de la kaporet.
- **Citations des commentaires.** Yam « מִכֶּתֶף » et non « עַל כֶּתֶף » (*Melakhim I* 7:39) ;
  mekhonot « מִשְּׂמֹאלוֹ » ; l'aliyah bâtie est en *Beit HaBe'hira* **4:3** ; l'aigle et le lion
  de la parokhet sont de **Rashi** sur *Yoma* 72b ; les fenêtres qui répandent la lumière
  sont Rashi sur *Mena'hot* 86b, pas la guemara ; le pain de proposition fait 10 × 5
  tefa'him, relevé sur la Table de 6.

### Le Mizbea'h relu (14/09)

Relecture de *Middot* 3:1-4, du Rambam *Beit HaBe'hira* 2 et de *Zeva'him* 62b contre le
blockout. Corrigé dans le script, la fiche §6 et les trois langues de la visite.

- **Les petites rampes étaient inversées.** « אותו שפונין בו לסובב יצא במזרחו של כבש… והפונה
  ליסוד יוצא למערבו » (Rashi sur *Zeva'him* 62b) : le sovev à l'est, le yessod à l'ouest.
  Celle du yessod butait sur la face sud nue, le yessod du sud n'étant qu'à l'angle sud-ouest
  (Rambam 2:10) ; elle part du pied du kevesh et descend en biais jusqu'à l'angle (**CHOIX** du tracé ; un premier palier le long de la face sud laissait une tranchée d'une ama contre l'autel). Celle du sovev
  monte en biais depuis le sol, à 18 amot de l'autel (**CHOIX** : le deshen est à dix amot du
  pied, *Tamid* 1:4). Le texte cité n'était pas *Middot* 3:3 mais Rav Yehouda, et l'écart est
  « מְלֹא נִימָא », pas une ama.
- **Le kevesh ne touche pas l'autel.** « וּפוֹרֵחַ מִמֶּנָּה אַמָּה עַל הַיְסוֹד וְאַמָּה עַל הַסּוֹבֵב. וַאֲוִיר מְעַט
  הָיָה מַפְסִיק » (Rambam 2:13) : `Kevesh_raccord`, plein jusqu'au sol, devient `Kevesh_rosh`,
  une tête en porte-à-faux arrêtée à ¼ d'ama (**CHOIX**).
- **Les keranot sont creuses** (Rambam 2:8, 2:16) : quatre murets autour d'un vide.
- **Ajoutés** : la revouva dans la face ouest du kevesh (*Middot* 3:3), les tables de marbre
  et d'argent à son ouest (*Shekalim* 6:4), le lieu du deshen à son est (*Tamid* 1:4), le
  tapoua'h au centre du sommet (*Tamid* 2:2). Matières `Cendre` et `Argent`. Places et
  tailles : **CHOIX**.
- **Commentaires.** La quatrième ma'arakha de Kippour, chez R. Yossi, donne les braises de la
  ketoret du Kodesh HaKodashim, pas les membres de la veille (Bartenura sur *Yoma* 4:6) ; et
  *Yoma* 4:6 n'a pas de tana kama. Le כַּרְכֹּב est *Shemot* 27:5 et *Zeva'him* 62a, pas *Middot* 3:1.
- **Le sel et les sefalim.** Le sel sur le kevesh, là où l'on sale les membres (*Mena'hot* 21b ;
  *Tamid* 4:3, « מֵחֲצִי הַכֶּבֶשׁ וּלְמַטָּה בְּמַעֲרָבוֹ »), celui du sommet pour le kometz, la levona et la
  ketoret (*Mena'hot* 21b), et les deux coupes d'argent des nessakhim
  au sommet, contre la corne sud-ouest (*Soucca* 4:9 ; Rashi 48b). Tailles et places : **CHOIX**.
- **Une fiche par élément.** L'autel n'avait que six fiches pour une vingtaine de pièces : le
  yessod, les keranot, les petites rampes, la revouva, les tables, le lieu du deshen, les deux sels, le
  tapoua'h et les sefalim ont maintenant chacun la leur (`visite/concepts.json`).

### La lumière cuite (16/09)

La visite éclairait tout ce qui n'était pas au soleil par le ciel entier, quoi qu'il y ait
devant : l'Oulam couvert était aussi clair que la cour, et le Heikhal, sans ouverture sur
le ciel, rendait un or plat de maquette. Deux ajouts, vérifiés en captures contre la
version précédente, même glb, même pose.

- **L'occlusion du ciel est cuite par Cycles** à l'export (`modele/beit_hamikdash_occlusion.py`)
  et posée en `aoMap` (`visite/occlusion.js`) : elle n'assombrit que la lumière sans
  direction, le soleil et les lampes gardent leurs ombres. Portée 8 m. 53 concepts, 1,8 Mo
  de WebP, +1,2 Mo de glb pour les UV, ~11 min de cuisson sur Metal (M5 Pro). Cuite au
  double puis réduite, sans quoi le bruit de Cycles doublait le poids.
- **Écartés de la cuisson.** Ce qui fait moins de 10 texels par face — échelles des
  candélabres, treillis du soreg, portes du Heikhal, ma'arakhot, vigne : plus fin qu'un
  texel, un barreau prend l'ombre de ses faces cachées et vire au noir. Et le Kodesh
  HaKodashim, qui a sa pénombre : cuite, l'occlusion y assombrissait les parois mais pas les
  plaques gravées de `sculptures_murs`, qui ressortaient claires derrière les keruvim.
- **Les faces collées sont retirées avant la cuisson.** Deux volumes du blockout qui se
  touchent laissent des faces l'une contre l'autre : la cachée cuisait noire, et les GPU de
  téléphone, moins précis en profondeur, la faisaient percer en bandes et en moucheté. Une
  face couverte à moins d'1 cm par une face tournée du même côté, en tous ses points témoins
  (un tous les 25 cm sur sa vraie triangulation), sort du maillage ; de deux faces confondues,
  une seule. Dos à dos, les faces restent : chacune est dans le volume de l'autre, invisible.
  Recouvertes en partie seulement — un socle qui s'arrête au nu de l'embrasure d'une porte
  mais déborde du mur —, les deux restaient et noircissaient ensemble : la plus petite
  recule d'1 cm derrière l'autre, sauf dans un volume de moins de 2 cm. 1 882 faces retirées
  et 2 332 reculées sur 125 750, ~1,5 min de plus à l'export.
- **Le Heikhal reflète la salle, pas le ciel** (`visite/sonde.js`) : une carte cubique
  rendue une fois au chargement depuis le milieu des kelim, soleil, ciel et lampes éteints
  — la Menora seule, un rebond, intensité 0,5. L'or étant métallique, c'est son reflet qui
  porte la lumière de la salle ; un lightmap du rebond n'y aurait rien changé. Portée
  d'occlusion ramenée à 3 m dans la salle, où la sonde écarte déjà le ciel. `sculptures_murs`
  court sur les parois des deux pièces : ce qui sort du Heikhal est détaché au chargement et
  garde le ciel assombri du Kodesh HaKodashim.
  Ciel éteint, la tempérance du relief des pierres (`matieres.js`) divisait 0 par 0 : le Mac
  en tire 1, l'iPhone 16 Plus (Safari, iOS 18.7) un NaN — mesuré sur l'appareil, 7 311 pixels
  sur une face de la carte, que le PMREM puis le halo étalaient en noir sur toute la visite.
  Sans ciel, le relief n'est plus tempéré.
- **Non mesuré** : le temps par image. Rien n'est retiré — la SSAO de `chaine.js` reste,
  pour les contacts et les figurants — et la cuisson ajoute une lecture de texture ; aucun
  gain de performance n'est à attendre de ce changement.

### La lumière indirecte cuite (17/09)

L'occlusion assombrissait le ciel sans rien renvoyer : une ombre ne recevait jamais le
soleil que lui rendent les murs voisins, et la lumière hémisphérique, l'appoint et la
couleur `sol` du ciel en tenaient lieu. `-- --lumiere tout` cuit à la place, par concept,
l'irradiance E que la visite n'a pas : le ciel qui arrive sans rebond, et tout ce qui
rebondit — soleil, Menora, Arche, braises. Le soleil direct et les lampes restent en temps réel.

- **Unités vérifiées sur plans témoins.** La passe Diffuse de Cycles sans couleur rend E/π,
  la `lightMap` de three attend E ; une lampe ponctuelle de P watts a l'intensité P / 4π.
  Ciel au sol 0,55 pour 0,55 visé, soleil 1,674 pour 1,672 attendu.
- **Le ciel qui éclaire** est le dôme vu, désaturé de moitié et ramené au tiers du soleil
  au sol (`DIFFUS`, ordre de grandeur d'un ciel clair, non mesuré) : entier, il bleuissait
  les ombres des cours.
- **L'albédo de la visite.** Rendus depuis la même caméra, la visite est 7 à 12 % plus
  claire que Cycles sur le marbre d'Hérode et le dallage : la cuisson prend ces rapports, pour que le rebond ait la couleur qu'on voit. Le jaune du rebond sous
  les assises de l'Oulam n'en vient pas : c'est l'ambre du soleil renvoyé par le marbre.
- **Dans `matieres.js`,** la carte remplace l'hémisphère, le diffus de l'environnement et
  l'occlusion ; elle prend le relief que le ciel donne à la normale du grain, tempéré comme
  avant. Le reflet de l'environnement et la sonde du Heikhal restent.
- **L'œil s'habitue.** Cuite juste, une salle couverte est noire à l'exposition du plein
  soleil — la Lishkat HaGazit était devenue noire, et une exposition ×5 la rendait lisible ;
  le ciel hémisphérique la remplissait avant. Trois rayons par image, sur 48 directions de la demi-sphère haute et
  40 m de portée, mesurent la part du ciel ouverte autour de l'œil (0,15 ms sur un Mac) :
  de 0 à 0,10 dans les salles, de 0,19 à 0,48 dans les cours. L'exposition monte jusqu'à
  ×5 de 0,2 à 0,02, en fondu d'une seconde. Le Heikhal et le Kodesh HaKodashim, réglés à
  leurs lampes, n'en ont pas. Vue du portique, une salle reste sombre : c'est dedans que
  l'œil s'y fait.
- **La lampe de tête s'éteint dehors et sous l'Oulam**, où elle ne posait plus qu'une tache ;
  elle reste dans les ta'im et sous terre, où rien n'entre, divisée par l'adaptation pour
  garder son éclat, et à 0,6 et 0,5 dans le Heikhal — dont l'emprise couvre aussi les
  cellules — et le Kodesh HaKodashim.
- **Coût.** 53 cartes, 2,5 Mo de WebP (1,8 Mo d'occlusion avant), 39 min de cuisson et 42 min d'export. `--lumiere-seule` recuit la lumière en gardant les occlusions — 10 min au test : le dépliage ressort à l'identique (4 coordonnées sur 3,5 millions bougent d'un
  demi-texel).
- **Ce qui coûte, ce n'est pas le plafond d'échantillons, c'est le seuil de bruit.** Cycles
  échantillonne en adaptatif : de 256 à 2048 échantillons, l'Ezrat Nashim ne passait que de
  284 à 405 s. Le seuil, lui, commande tout — 884 s à 0,005, 416 s à 0,01, 224 s à 0,02,
  138 s à 0,04. À **0,02** (`SEUIL_REBONDS`), la carte s'écarte de 1,7 niveau sRGB en moyenne
  d'une référence à 0,002, et la cuisson tombe de moitié. La passe du ciel, elle, ne bouge
  plus au-delà de 256 échantillons. Cuire en 2048² plutôt qu'en 4096² irait cinq fois plus
  vite et n'est pas une option : 6,5 niveaux d'écart moyen et des franges au bord des îlots UV.
- **La cuisson ne vide plus `visite/`.** Elle écrit ses cartes, son .glb et son reperes.json
  dans un dossier temporaire, et `livrer` remplace le tout à la fin, cartes d'abord et
  reperes.json en dernier : la visite servie garde sa lumière pendant les 40 min de cuisson,
  au lieu de réclamer des cartes effacées au premier texel.
- **Non vérifié** : le rendu et le temps par image sur téléphone ; les intérieurs des lishkot ;
  le feu du Beit HaMoked, qui n'a pas de lampe dans la visite et n'éclaire donc rien.

### Les lishkot meublées (17/09)

Hors HaGazit, Avtinas et le Beit HaTevila, les chambres étaient des boîtes vides ou presque.
Elles reçoivent ce que les sources y mettent, un jour ordinaire en plein jour ; formes, cotes
et places restent des CHOIX, la présence de chaque objet ne l'est pas (fiche §3, §5).

- **Lishkat Parhedrin** : la mezouza du seul logement du Mikdash (Rambam *Mezouza* 6:6, 6:12),
  le lit, le banc des anciens (*Yoma* 1:3), le pupitre et les rouleaux d'Iyov, Ezra, Divrei
  HaYamim et Daniel (1:6), deux lampes pour la nuit de veille (1:7).
- **Beit HaMoked** : l'enclos des agneaux sans animaux (*Arakhin* 2:5) ; le four, les moules et
  la pelle du le'hem hapanim (*Mena'hot* 11:1-4) ; la literie roulée des anciens et des
  pir'hei kehouna (*Tamid* 1:1, Bartenura).
- **Lishkat Pin'has HaMalbish** : les quatre placards du mishmar de service ouverts, un vêtement
  chacun, leurs inscriptions et le nom du mishmar (*Klei HaMikdash* 8:8-9).
- **Lishkat Osei 'Havitin** : les douze 'hallot, le demi-issaron et le quart de log, la jarre
  des trois log, l'eau qui bout sur un second feu (*Ma'asse HaKorbanot* 13:2-4).
- **HaGola, HaMela'h, HaParva, HaMedi'hin** et les chambres d'angle de l'Ezrat Nashim : seau,
  auge et cruches ; paniers de sel ; peaux salées et séchées ; bec d'eau et bassines ; vrac,
  billots et rebut du bois ; panier du nazir ; mesures des liquides.
- **Laissées vides, exprès** : la Lishkat HaEtz (« שָׁכַחְתִּי מֶה הָיְתָה מְשַׁמֶּשֶׁת ») et le Beit
  HaNitzotz, où les sources ne mettent que des gardes.
- **Le socle de l'Azara traversait cinq chambres.** Il sautait les corps de porte, pas les
  lishkot : celui du mur est passait dans Pin'has et Osei 'Havitin, à hauteur des placards ;
  celui du mur sud dans HaMela'h, HaParva et HaMedi'hin. Il saute maintenant leurs emprises.
- **Divergences notées** : *Tamid* 3:3 ne donne pas les mêmes chambres au Beit HaMoked que
  *Middot* 1:6 ; le Rambam sale les peaux dans la Lishkat HaMela'h, *Middot* 5:3 dans la Parva.
  La scène suit *Middot*.
- **Non fait** : la cuisson de la lumière et l'export de la visite, à relancer (`--lumiere` sur
  les concepts touchés) ; `temple.glb` et `visite/lumiere/` ne montrent pas encore ces meubles.

### La galerie, les chambres sous l'Ezrat Israël, les petits tribunaux (23/09)

- **La gezuztra fait le tour.** « הִקִּיפוּ סָבִיב לְעֶזְרַת נָשִׁים » (Bartenura sur *Middot* 2:5) : elle
  ne courait qu'au nord et au sud, entre les chambres d'angle, dix amot au-dessus de la cour.
  Elle monte à leur crête et passe sur leurs murs côté cour, sans les couvrir (« וְלֹא הָיוּ
  מְקוֹרוֹת ») ; colonnes le long des murs nord, sud et est, balustrade des deux côtés où elle
  longe une chambre. Ouverte à l'ouest, coupée à la porte est. Les attiques des chambres
  tombent : la galerie tient leur silhouette. Le bandeau des murs monte avec elle, dehors
  seulement. Toujours aucun escalier : aucune source n'en donne.
- **Quatre chambres sous l'Ezrat Israël** (*Middot* 2:6 ; *Shekalim* 5:6) : deux des Léviim
  de part et d'autre des marches, avec leurs instruments ; Lishkat HaKelim au nord, fermée ;
  Lishkat 'Hashaïm au sud, et son coffre. Ranger là celles de *Shekalim* est un CHOIX : personne
  ne les situe (fiche §4).
- **Beit HaHalifot fermé** (Tiferet Israël sur *Middot* 4:7 ; *Zeva'him* 55b) : une cloison, une
  porte sur l'Oulam, un pishpesh à l'angle ouest et ses douze degrés vers l'Azara. Les niches
  restent où elles étaient.
- **Deux tribunaux de vingt-trois**, chacun au-dedans d'une porte est (*Sanhedrin* 11:2 ; Tiferet
  Israël) : l'un sous le portique, derrière Sha'ar Shushan, l'autre dans l'Ezrat Nashim, dos à la
  galerie. En demi-cercle, le chef au milieu, deux greffiers, trois bancs d'élèves — la
  disposition, pas le nombre. Code propre : rien n'est pris à la Lishkat HaGazit, qui reste à reprendre.

### Le Mizbea'h en chaux et en feu (12/11)

Dans la visite, l'autel se lisait en volumes de CAO sous une matière nuageuse, ses bûchers en
palettes, sans flamme ni fumée.

- **Le feu brûle.** « אֵשׁ תָּמִיד תּוּקַד עַל הַמִּזְבֵּחַ » (*Vayikra* 6:6) : des flammes sur les quatre
  ma'arakhot, et sur la grande une colonne de fumée qui monte droit, « וְלֹא נָצְחָה הָרוּחַ אֶת עַמּוּד
  הֶעָשָׁן » (*Avot* 5:5). Hauteur des flammes, hauteur et évasement de la colonne : **CHOIX**. La décision
  du 8/09 — pas de fumée dans la visite — est levée ; le proxy `Colonne_fumee_NN` reste celui du film.
- **L'autel est coulé, donc plan.** « מֵבִיא אֲבָנִים שְׁלֵמוֹת… וְסִיד וְזֶפֶת וְקוּנְיָא וּמְמַחֶה וְשׁוֹפֵךְ לְתוֹךְ מַלְבֵּן גָּדוֹל
  כְּמִדָּתוֹ » (Rambam, *Beit HaBe'hira* 2:16) : un moule à sa mesure donne des faces planes et des arêtes
  droites. Une première version le bossuait de 0,16 ama en lisant *Middot* 3:4 (« pas de truelle de
  fer ») comme une chaux posée à la main : il se lisait ondulé, fondu. Faces planes, arête adoucie
  de 0,06 ama (**CHOIX**), ligne de sikra droite.
- **Le kevesh et les petites rampes sont de la même chaux** que l'autel : ils étaient des coins gris.
  La revouva n'est plus une bande grise : une niche ouverte dans le flanc (`baie`), ses parois en
  concept à part, cuit comme le reste.
- **Ce qui se continue est un seul maillage.** Le yessod, et le kevesh avec sa tête, sont soudés
  (`souder_la_chaux`) : deux blocs voisins, même à sommets confondus, gardaient chacun leur lissé
  et leur île de lumière cuite, et le joint se lisait en trait sombre.
- **La chaux est passée au linge.** « מְלַבְּנִים אוֹתוֹ בְמַפָּה » (*Middot* 3:4) : deux passes croisées à peine
  lisibles, de rares coulures de lait de chaux, le pied sali par la cour. Ni fissure ni écaille : un enduit refait
  chaque semaine (**CHOIX**). Le sommet ne noircit plus par bande : la chaux cuit au pied de
  chaque bûcher, la cendre retombe en semis de grain — serré près du feu, clairsemé au loin, sans
  plaque ni zone droite —, et la pluie la descend sur les parois en traînées.
- **Les keranot sont coulées avec l'autel** (Rambam 2:7, 2:16) : leurs flancs continuent ceux du
  sommet, dont l'arête ne tourne pas sous elles (`socles`). Posées en blocs à part, elles laissaient
  un trait sombre à leur pied.
- **L'autel se compte en tefa'him, comme le Rambam.** « עָלָה חֲמִשָּׁה טְפָחִים וְכָנַס חֲמִשָּׁה טְפָחִים זֶהוּ יְסוֹד… עָלָה שְׁלֹשִׁים טְפָחִים
  וְכָנַס חֲמִשָּׁה טְפָחִים זֶהוּ סוֹבֵב » (*Beit HaBe'hira* 2:7), « גֹּבַהּ כָּל קֶרֶן וְקֶרֶן חֲמִשָּׁה טְפָחִים » (2:8) : yessod, sovev et
  keranot se mesurent « בְּאַמָּה בַּת חֲמִשָּׁה » (*Mena'hot* 97b). Yessod à 5 tefa'him, sovev à 35, ma'arakha à 53
  (`Z_YESSOD`, `Z_SOVEV`, `Z_MAARAKHA` dans `primitives/parametres.py`), keranot de 5, retraits de 5, sikra à 29 (2:9) ;
  le script comptait dix amot rondes, et la fiche notait la corne « non tranché ». La tête du kevesh ne couvre
  plus que ces deux retraits : la rampe fait 31 amot et 4 tefa'him moins l'air, là où la michna dit 32 (**CHOIX**).
  **Écartés** : le retrait des keranot que propose le Raavad, et la corne d'une ama du Semag (Kessef Mishné sur 2:7).
  Les nuanceurs (`visite/matieres.js`) et les figurants posés sur l'autel lisent les mêmes cotes.
- **Les gzirin sont du bois fendu.** Rondins, moitiés et quartiers de 2,6 amot posés bout à bout
  sur quatre lits croisés, le feu ayant mangé ceux du haut (**CHOIX** des longueurs et du nombre de
  lits) ; écorce, charbon en écailles et cendre viennent du nuanceur, selon le lit. Le bassin de
  braises tient sous le lit du haut, qui le déborde : on n'en voit que la nappe, entre les bûches.
- **Tapoua'h, deshen et sel sont des tas versés**, plus des cônes.
- **Le sang de la zeriqa** s'écrase en éventail sur ses deux coins et file vers le yessod en filets. Les shirayim
  restent sur le yessod : la petite rampe, à une nima de lui, n'en reçoit pas.

### Les ma'arakhot selon Bartenura (19/11)

- **La grande n'est plus un empilement de lits.** Bartenura (*Tamid* 2:3–4) : des מֻרְבִּיּוֹת, « עֲנָפִים שֶׁל תְּאֵנָה », et
  « שְׁנֵי עֵצִים אֲרֻכִּים וּמְשׁוּפִין… לְתוֹךְ אֹרֶךְ הַמַּעֲרָכָה », dont les bouts intérieurs touchent le tapoua'h ; entre
  eux l'aliyta, « חֲרִיּוֹת וְקִסְמִין דַּקִּין », et à l'est « הַפֶּתַח וְהַחַלּוֹן ». Le script couche 420 branches en tas,
  deux gzirin est-ouest à une ama l'un de l'autre, du petit bois entre eux, et laisse le petah et le 'halon vides
  (**CHOIX** des nombres et des tailles). Le Rambam, Tif'eret Israël et le Raavad, écartés, sont à la fiche §6.
- **La ketoret longe le bord ouest**, 4 amot au nord de la corne sud-ouest (*Tamid* 2:5 ; Tif'eret Israël 2:32) : elle
  était rentrée de près de 6 amot en diagonale. Le kiyoum haesh va « בְּכָל מָקוֹם שֶׁיִּרְצֶה » (Rambam *Temidin* 2:9).
  Celle de Kippour passe au bord ouest, en face des portes de l'Oulam et du Heikhal, « מִלִּפְנֵי ה׳ — מִצַּד מַעֲרָב »
  (Rashi *Yoma* 45b). Les positions se calculent depuis le מְקוֹם הַמַּעֲרָכָה de *Middot* 3:1 (`MAQOM_HAMAARAKHA`).
- **La quatrième ne brûle qu'à Kippour.** Elle a son concept, `maarakha_kippour`, et `fete: "kippour"` dans
  `concepts.json` ; le parcours de Yom Kippour porte la même `fete`. `visite/fete.js` cache ses maillages, les sort de
  ce que le doigt vise et de ce qu'on heurte, et n'allume son foyer que ce jour-là — `reperes.json` donne à chaque
  foyer son concept.

## Licence

- **Code** — scripts Python, JavaScript, shell et `visite/index.html` : [MIT](LICENSE).
- **Contenus** — `modele/beit_hamikdash.blend`, `visite/temple.glb`, la fiche technique, ce README,
  les textes de la visite (`visite/*.json`) et les images : [CC BY 4.0](LICENSE-CC-BY-4.0),
  © 2026 David Bonan.
- **Textures** de `visite/matieres/` : refabriquées depuis des jeux CC0 de Poly Haven et
  ambientCG, elles restent CC0.
- **Figurants** de `visite/figures*.glb` : corps et vêtements MakeHuman, CC0, sauf la robe
  *Medieval Dress* de punkduck (CC BY 4.0) et le voile *Charity Veil* d'Elvaerwyn (CC BY),
  teints pour la visite.
- **Icône du vol** de `visite/index.html` (l'oiseau) : *bird* de Material Design Icons, Pictogrammers,
  Apache 2.0.
