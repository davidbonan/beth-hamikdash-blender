# Journal — roadmap réalisme, étapes 1 à 5, consolidation, puis consolidation finale

Ce journal retrace la mise en œuvre de [roadmap_realisme.md](roadmap_realisme.md), étapes 1 à 5, partie de la révision `79ab1fb`. Les tableaux de mesures complets sont dans la roadmap ; on garde ici les décisions, leurs raisons et ce qui a été écarté. Rien n'est commité.

## État

| Étape | Statut | Pourquoi |
|---|---|---|
| 1. Banc de comparaison | `en cours` | il manque la mesure sur un vrai téléphone |
| 2. Lumière et traitement de l'image | `done` | |
| 3. Paramètres partagés Blender ↔ visite | `done` | |
| 4. Finitions de la pierre et des métaux | `done` | restent la tablette d'Hélène et les joints de l'Oulam, plus fins qu'un pixel |
| 5. Assemblages | `done` | `escalier()` n'est pas généralisé |

## 1. Banc de comparaison

**Ce qui est fait**
- [modele/cadrages.json](modele/cadrages.json) est la source unique des cadrages : 13 cadrages et 2 trajets. Les 3 cadrages ajoutés à l'étape 5 sont dans le compte.
- [.claude/skills/realisme/](.claude/skills/realisme/SKILL.md), avec `banc.mjs`, capture chaque cadrage et chaque trajet, puis mesure le chargement, la mémoire GPU, les ms, les appels de dessin et les triangles.
- [modele/beit_hamikdash_reference.py](modele/beit_hamikdash_reference.py) rend les cadrages marqués `cycles` avec la même caméra, puis calcule le ΔE Lab par blocs de 8 px.
- La recherche de Chromium (`trouverChrome`) est sortie de `verifier.mjs` vers [chromium.mjs](.claude/skills/publier/chromium.mjs), qu'elle partage maintenant avec le banc.
- La sonde mobile relève `__voileLeve` et porte le tampon des ressources à 5 000 entrées, parce que Safari n'en garde que 250.

**Décisions**
- Le banc se lance comme un skill et non comme un script isolé : on le refait avant et après chaque retouche.
- On compare toujours deux dossiers du même appareil, du même profil et de la même session.
  - Le temps d'image dérive d'une session à l'autre : 11 → 14 ms avec le même code.
  - Deux captures du même code s'écartent déjà de 35 à 53 dB de PSNR, à cause de la fumée et des flammes. C'est le seuil de « pas de différence ».
- Le Beit HaMoked se compare sur des bancs complets uniquement. Son rendu dépend de l'ordre des cadrages : une capture partielle donnait 29 dB.

## 2. Lumière et image

**Décisions**
- On a réglé une chose à la fois, chacune avec son banc (`render/realisme/e2_*`).
- L'accentuation `uNettete` passe de 0,5 à 0,25 : le liseré clair des arêtes disparaît, les chaînes et les gravures restent nettes.
- Le halo passe de 0,20 à 0,10 en `haute` et de 0,16 à 0,08 en `basse` : les reliefs d'or de la Menora redeviennent lisibles.
- **Grain inchangé** : à 0,005, on ne voit aucune différence, donc la modification ne valait rien.
- `REBOND_DU_CALCAIRE` est ramené à **la moitié de son surplus**.
  - Sans rebond, le ΔE tombe à 8,6 au Kiyor, mais l'ombre vire au bleu. Écarté.
  - Avec le rebond plein, issu de `51c5445`, le mur de meleke est trop clair (L 58,2 contre 44,9 dans Cycles), parce que le rebond est compté deux fois : la cuisson Cycles le contient déjà.
  - La moitié est un compromis entre les deux, documenté au-dessus de la constante dans `matieres.js`.
- `PLANCHER_DU_CALCAIRE`, la compression des hautes lumières et l'adaptation ne changent pas. Mesurés isolément, ils ne sont pas en faute.

## 3. Paramètres partagés

**Décisions**
- **Le blockout est la source**, et la visite reçoit un fichier généré. Les cotes vivent dans des modules sans `bpy`, que Python peut importer hors de Blender :
  - [appareil.py](modele/blockout/primitives/appareil.py) : assises, joints, dallage, coulures, bancs, table `FINITIONS` ;
  - [facture_des_metaux.py](modele/blockout/primitives/facture_des_metaux.py) : `MARTELAGE` de chaque métal ;
  - [cotes_du_mizbeach.py](modele/blockout/cotes_du_mizbeach.py) : l'autel, les ma'arakhot et les bûchers.
- `beit_hamikdash_finitions.py` écrivait `visite/finitions.js` ; renommés à la consolidation en [beit_hamikdash_partage.py](modele/beit_hamikdash_partage.py) et [visite/partage.js](visite/partage.js).
  - L'export (`livrer`) le regénère à chaque fois.
  - `--verifier` dit s'il est à jour. La commande est ajoutée à la séquence du skill `publier`.
- `matieres.js` interpole ces valeurs dans le GLSL : on ne recopie plus aucune constante à la main.
- Les valeurs ont été déplacées **à l'identique** avant d'être retouchées. Ainsi la parité se vérifie seule, et l'étape 4 change les valeurs dans un second temps.

**Vérification**
- Banc complet contre l'étape 2 : même écart qu'entre deux passages du même code, au bruit près.
- Le blockout reconstruit a la même empreinte de maillages que le `.blend` sauvegardé : 16 958 objets.
- Test de propagation : `JOINT` doublé dans `appareil.py` élargit bien le joint dans la visite, puis la valeur est remise.

**Bug trouvé**
- L'export aplati (`aplatir`) lisait la valeur par défaut du Principled, même quand l'entrée était reliée à un nœud. Les 17 métaux arrivaient donc tous à une rugosité de 0,5.
- Corrigé à la source : `metal()` écrit sa rugosité dans le Principled, et `aplatir` reste tel quel.

## 4. Finitions

**Décisions, pierre**
- Le `relief` de `FINITIONS` devient une **porosité**. Il va de 0,55 (sciée couchée) à 1,30 (piquée), au lieu de 0,95 à 1,20.
- La porosité règle maintenant le creux des vacuoles, mais aussi leur teinte et leur rugosité, pour que couleur, relief et rugosité restent cohérents.
- Une face plus fermée est aussi plus lisse : `lustre` va de −0,04 à +0,10.
- **Aucune trace d'usage ajoutée** : seules celles du dallage, au passage de la cour, restent justifiées.

**Décisions, métal**
- `MARTELAGE` va de 0 (laminé) à 1,3 (`Nehoshet_martele`) ; un métal absent de la table vaut 1. Il règle les creux et l'écart de rugosité, de la même façon dans Blender (`metal()`) et dans la visite (`uMartelage`).
- Valeurs qui sont des CHOIX, signalés dans le fichier :
  - bronze coulé et poli du Kiyor : 0,25 ;
  - Nikanor, מְצֻחְצָח : 0,35 ;
  - plaques d'or des parois : 0,6 ;
  - or battu : 1.
- Sous les sondes, l'or massif est à 0,25 et les plaques d'or à 0,33, au lieu de 0,25 pour tous. Le facteur `POLI_DE_L_OR` de `visite.js` remplace l'ancienne valeur fixe.

## 5. Assemblages

**Décisions**
- **Marches de l'Oulam** : chaque degré était un bloc plein jusqu'au sol, et le flanc se lisait en « dos de livres ». Chaque degré est maintenant une assise d'une demi-ama, avec la même enveloppe, les mêmes girons et les mêmes hauteurs.
- **Poteau du mukhni** : il était posé à cru sur le dallage. Il s'emboîte maintenant dans un dé de pierre de 0,8 ama, et le poteau part de 0,15 au-dessus du sol.
- **Poulie** : ses chapes flottaient. Une frette de fer ceinture la potence et un axe porte la poulie.
- **Colonnes** : elles ont déjà plinthe et base, rien n'a été repris.
- **`escalier()` non généralisé** : ses 22 volées touchent les collisions et le tracé des parcours. La roadmap demande de comparer d'abord le coût et la silhouette sur un cas, ici l'Oulam.

**Vérification**
- Trois cadrages ajoutés pour suivre ces raccords : `flanc_marches`, `pied_du_poteau`, `potence_du_kiyor`.
- Reconstruction, puis export avec `--recuire` : 90 cartes de lumière sur 97, en 29 min.
- `visibilite.json` et `niveaux.bin` sont regénérés.
  - Une seule tuile d'architecture changée invalide la carte, et la visite ne masque plus rien.
  - Avec l'ancienne carte, les appels de dessin montaient de 30 à 110 %. Avec la nouvelle, ils sont identiques à avant.
- Coût : au plus 3 000 triangles de plus sur 3,3 millions, sans changement mesurable de temps de trame.
- Les 9 parcours guidés, passés au vérificateur de `publier` : aucun sol perdu, aucun mur frôlé.

## Consolidation ([consolidation_realisme.md](consolidation_realisme.md))

Banc final : `render/realisme/consolidation/` (haute), `consolidation_basse/`, `_minimale/`, `_sobre/`, `_iphone/` (simulateur, basse). Protocole 2, empreinte `d98d7bc4d0ff`, Chromium 151, Apple M5 Pro.

### 1. Un rendu par pas — validé

- Les trajets dessinaient deux fois par pas (`__cam` puis `__image`). Le banc pose l'œil avec `__poser` et rend une fois ; `__dessins()` compte les appels à `dessiner()` : **1 par pas** sur les quatre trajets.
- L'œil ne s'adaptait jamais pendant le banc : le photomètre attend un `fenceSync`, qui ne se signale qu'au retour dans la boucle d'événements. Le banc rend la main entre deux images. Conséquence : l'exposition 0,806 du Beit HaMoked « dépendant de l'ordre » était un artefact ; elle vaut 0,68 au cadrage, et monte bien en marchant.
- Deux mesures par trajet : « un pas » (rendu attendu par `readPixels`) et « fluidité » (boucle du navigateur, sans attente, saccade = 1,5 × médiane).
- `mesures.json` porte `protocole: 2`, l'empreinte des fichiers modifiés (pas seulement le commit), le navigateur et la machine.

| Trajet (haute) | Protocole 1 p50 / p95 | Protocole 2 un pas p50 / p95 | Fluidité p50 / p95, saccades |
|---|---|---|---|
| lateral_kiyor | 12,4 / 21,3 | 14,6 / 22,6 | 8,3 / 8,5, 0 |
| soleil_ombre_heikhal | 11,6 / 19,6 | 11,2 / 19,9 | 8,3 / 8,7, 0 |
| lateral_mur_meleke | — | 8,4 / 11,5 | 8,3 / 8,8, 0 |
| aller_retour_beit_hamoked | — | 12,7 / 19,8 | 8,3 / 8,5, 0 |

Les anciens temps ne sont pas divisés par deux : ils ne mesuraient pas la même chose. La fluidité plafonne à la cadence de l'écran (120 Hz).

### 2. Poulie du Kiyor — validé

- `revolution_axe` tourne un réa de cèdre : moyeu percé, flasques, gorge ronde de 0,038 amot pour une corde de 0,035. La gorge en V coupait la corde.
- La poulie descend de 0,15 amot (`Z_POULIE = Z_POTENCE - 0.5`) : sa jante entrait dans la potence.
- Une seule corde `Mukhni_hevel` (`fil()`, déplacé dans `volumes.py`) : verticale jusqu'à la gorge, arc sur le réa, tangente extérieure commune jusqu'au tambour, puis enroulée. Le code n'en faisait que 0,9 tour (`1.8 * math.pi`) ; corrigé en P2 (point 10).
- Contrôle par BVH en coordonnées monde : aucun contact avec chapes, potence ni frette ; l'axe traverse le moyeu.
- Visibilité regénérée (416 + 101 tuiles), niveaux regénérés. Les 9 parcours guidés rejoués : 60 marches sans sol perdu, mur frôlé ni saut.

### 3. Figurants — validé

Le levi isolé (`c3_levi_seul`) et dans le banc complet : 51 dB, même pose, mains sur la harpe. Le protocole 1 le prenait à 11 s au lieu de 3 s : 35 dB.

### 4. Adaptation aller-retour — validé

Nouveau trajet `aller_retour_beit_hamoked` (cour → salle → cour, deux pauses). L'exposition part de 0,68, monte progressivement jusqu'à 1,00 dans la salle, se stabilise, revient à 0,68 dans la cour. Pas plus de 0,01 par pas, un seul changement de sens. Courbes : `consolidation/aller_retour_beit_hamoked/courbes.svg`.

Observation : `soleil_ombre_heikhal` monte à 0,90 dans le Beit HaHalifot, puis redescend à 0,68 dans le Heikhal, réglé `SANS_ADAPTATION`. Pompage voulu par ce réglage, non corrigé.

### 5. Scintillement en marchant — non validé

`--film` capture chaque image du trajet, hors chrono. `scintillement.mjs` recale les cases de 32 px d'une image à l'autre et marque celles qui clignotent (pic isolé), à part de la parallaxe. `c5_film/lateral_kiyor` : 51 cases sur 1 000.

| Défaut | Où | Images |
|---|---|---|
| chaîne d'or et portes de l'Oulam, jusqu'à 14 niveaux | haut de l'image, x 704–928, y 0–64 | tout le trajet |
| pores du dallage, ~5 niveaux | bord droit rasant, y ≈ 576 | tout le trajet |

Cuve du Kiyor, joints du meleke, marches : stables. **Non corrigé** : la chaîne d'or demande un filtrage de son relief à distance ; à rejouer après correction.

### 6. Profils et téléphone — non validé

| Profil | Prête | Mo | GPU | ms cadrages | Un pas p50 / p95 (4 trajets) | Saccades |
|---|---|---|---|---|---|---|
| haute | 6,6 s | 83,1 | 1 131 Mo | 2,6–4,2 | 8,4–14,6 / 11,5–22,6 | 0 |
| basse | 12,7 s | 74,9 | 1 020 Mo | 5,1–7,1 | 9,4–19,5 / 14,1–23 | 0 |
| minimale | 9,9 s | 65,2 | 581 Mo | 2,3–3,1 | 7,8–9,9 / 11,9–16,3 | 0 |
| sobre | 2,2 s | 52,7 | 312 Mo | 0,8–2,1 | 3,4–5 / 6–9,5 | 0 |
| iPhone 17 simulé, basse | 34,1 s | 74,5 | 676 Mo | — | 7–10 / 12–17 | 9 sur 715 (soleil_ombre_heikhal) |

Aucune perte de contexte. Les saccades du simulateur tombent dans `soleil_ombre_heikhal`, max 49 ms ; le temps du simulateur n'est pas celui d'un iPhone. Vrai téléphone : **pas fait**, il faut l'appareil (et brancher `serveur.py --reseau` au banc).

### 7. Références photographiques — validé

22 photos Wikimedia Commons (licences libres, auteurs, URL) dans `render/realisme/references/`, provenance dans `provenance.json`. Familles : meleke (mur occidental, pierre de Jérusalem sciée, bloc de meleke, calcaire de Zihor), bronze (bols chantants, gongs, cloches, miroir), or martelé (masques de Mycènes).

- **Meleke** : la pierre sciée moderne (tribunal de Jérusalem) est plus proche du mur de la visite que les blocs patinés du Kotel ; c'est le parement d'un mur entretenu. Gardé.
- **Bronze** : rugosité 0,45 → **0,35** (`MAT_BRONZE`). À 0,45 la cuve se lisait satinée ; les bols battus puis tournés montrent des reflets en bandes nettes. 0,30 brillait comme un chrome. Essais : `c7_bronze_045` à `_030`.
- **Or martelé** : les masques de Mycènes ont les mêmes cupules et le même lustre doux que les parois du Heikhal. Gardé.
- Cycles, zone de la cuve du Kiyor : ΔE 16,5 → 20,1. La visite est plus claire (L 45 contre 35), Cycles n'ayant pas la réflexion de la cour dans le métal plus poli. Pierre, bois et dallage inchangés (9,6, 14,4, 13,5). Le ΔE est un indicateur complémentaire : la décision suit les photos.

### 8. Irrégularités des murs — validé

| Variation | Mesure | Décision |
|---|---|---|
| planéité ×2,5 | 48–49 dB contre la base : invisible | écartée |
| chanfrein ±45 % | visible ; pics de scintillement 67 contre 60–63 | réduite |
| chanfrein élargi seul, +0 à +40 % | pics 64 contre 63 ; invisible depuis la cour (47,5 dB) | **gardée** (`chanfrein: 0.4`) |
| affleurement ±60 % | visible aux joints ; pics 62 | **gardée** (`affleurement: 0.6`) |

Les deux sont dans le shader, profil haute seulement : 0 triangle, 0 octet de GLB, coût dans le bruit (mur_meleke 3,5 ms). Les escaliers n'ont pas été touchés.

### 9. Parokhet simulée — validé avec réserve

- `beit_hamikdash_perifa.py` simule tout le rideau (20 × 40 amot, pas 0,12 m) et non plus le seul coin : attaches à chaque ama en haut, bord du mur tenu, ourlet posé au sol au-delà du pli. Le maillage garde ses UV de repos ; `parokhot.py` le pose tel quel.
- `matieres.js` lit le motif dans ces UV (`vParokhet`) : le dessin suit les plis. Le repère tangent ne prend pas de dérivées d'écran, comme le reste du fichier.
- Étirement des arêtes : médiane 0,2 %, p95 1,5 %, p99 5 %. Le maximum (32 à 39 %) est au pied du pli, à moins d'une ama du sol, x 3,4–4,1 amot. Libérer une ama d'ourlet n'y change rien (39,2 %).
- Vues `c9_parokhet/` : le rabat montre son étoffe et non plus l'aile projetée au travers ; de près, le dessin passe du rideau au rabat sans saut. Passage libre : le parcours de Yom Kippour entre au Kodesh HaKodashim (marche 8 → 9) sans saut ni mur.

### 10. Sources partagées — validé

- `modele/sources_de_lumiere.py` tient soleil, ciel, halo, lampes et lueurs de salle ; `beit_hamikdash_partage.py` (ancien `_finitions.py`) écrit `visite/partage.js` ; la cuisson importe le même module.
- Test : Menora 35 → 70 apparaît dans `partage.js` et dans les lampes de Blender, sans recopie ; puis remis.
- L'empreinte de cuisson est identique avant et après : rien à recuire pour ce changement. Vues de contrôle : 45–47 dB, dans la variabilité entre deux passages.

## Consolidation finale (revue technique, P0 à P1)

Ordre de la mission, chaque constat de la revue vérifié avant correction. La Parokhet simulée entière est gardée (choix de l'utilisateur).

### P0.1 — Intersections entre les deux Parokhot : corrigé

- **Reproduit** dans `beit_hamikdash.blend` : 408 paires de triangles entre `Parokhet_ext` et `Parokhet_int`, emprise (-66,49 ; 1,33 ; 3,33) → (-66,31 ; 3,13 ; 4,77), soit les coordonnées de la revue.
- **Cause** : chaque rideau était simulé contre un plan qui figurait l'autre resté plat, à 0,32 m. Les deux ballonnaient dans l'ama de Traksin, jusqu'à 0,31 m chacun, et se croisaient au milieu. Ni l'épaississement ni les badim n'y sont pour rien : la bosse des badim pousse l'extérieure vers l'est, hors de l'ama.
- **Correction** (`beit_hamikdash_perifa.py`) : l'intérieure est simulée d'abord, contre le plan ; l'extérieure ensuite, contre l'intérieure telle qu'elle pend, épaissie, avec son keres. Les deux repères sont reliés par `dans_le_repere_voisin` : x retourné, entraxe d'une ama moins un tefa'h. Collision à un demi-tefa'h plus 1 cm. Une simulation simultanée à collisions mutuelles a été écartée : Blender ne fait pas collisionner deux tissus entre eux de façon reproductible, alors que l'ordre intérieure → extérieure est déterministe.
- **Bosse de tension** : l'ellipsoïde de la barre gardait la largeur de l'ama plate et entrait de 19 mm dans l'intérieure. Elle va désormais de la face est de l'intérieure à la face ouest de l'extérieure, mesurées sous la barre (`face_dans_l_ama_de_traksin`).
- **Résultat** sur le modèle assemblé et exporté : 0 pénétration entre rideaux, 0 auto-intersection ; écart minimal entre les deux étoffes 27,6 mm. Étirement inchangé : p95 2,34 % contre 2,35 %, maximum 38,1 % contre 38,6 %, toujours au pied du pli. Dimensions, tefa'h, ama de Traksin, attaches et coins relevés inchangés.

### P0.2 — UV de la Parokhet dans Blender : corrigé

`tissage.py` lisait le motif et le tissage (cellules de chaîne et de trame) dans la position du monde. Ils se lisent maintenant dans `UVMap` (`_nappe_au_repos`), la même couche que la visite lit par `vParokhet`. Sens vérifié : u vers le nord sur les deux rideaux (`poser_la_simulation` retourne u au nord), v vers le haut ; l'export glTF retourne v, la visite le remet. Seules les bosses de tension, hors simulation, n'avaient pas de couche : `deplier_sur_le_rideau` leur donne la projection d'un rideau plat, qui est la nappe au repos. Aucun autre objet ne porte `MAT_PAROKHET`. Comparaisons : `render/realisme/p0_parokhet_avant/` et `p0_parokhet_apres/` (entrée du Heikhal, rideau de près, pli ; visite et Cycles). Dans Cycles comme dans la visite, plumes et lions tombent aux mêmes places, au pli compris. Dans la vue rapprochée, le trait sombre où l'intérieure perçait l'extérieure (bas de l'image, au centre) a disparu. ΔE à Cycles : entrée 18,5 → 18,4, rideau 22,1 → 21,9, pli 17,7 → 17,3. L'écart restant préexistait (section « Écart à Cycles »).

### P0.3 — Contrôle géométrique permanent : fait

`modele/beit_hamikdash_intersections.py` lit le `.blend` après modificateurs, dans le repère du monde, en triangles. Pour chaque paire de triangles qui se coupent (BVH), la profondeur est celle de la pointe qui franchit l'autre triangle, comptée sur les seuls sommets qui tombent dans ce triangle : deux triangles qui se croisent par un coin ne pénètrent pas. Les triangles voisins (sommet commun) ne comptent pas.

- **Tolérance** : 2 mm. En deçà, c'est un contact (simulation de tissu, arrondi des sommets).
- **Groupes** (`GROUPES`) : des pièces, motifs de noms réunis en un maillage, et des `traversees` voulues avec leur raison. Ajouter vêtements, ustensiles, personnages ou mécanismes revient à ajouter un groupe.
- Intégré au skill `publier` (si le `.blend` a bougé) et à la table des scripts du skill `blender`.
- Il a trouvé dans la poulie du Kiyor trois défauts que mon contrôle précédent avait manqués, tous corrigés :
  - la corde passait **sous** la poulie : l'angle de tangence sortait à −253,8° au lieu de 106,2° ;
  - elle quittait la gorge en biais et la joue la coupait : la poulie se tourne de 7,2° vers le tambour ;
  - les chapes partaient du cœur de la potence (55 mm dedans) : elles pendent de la surface de la frette.

  De plus, `fil()` garde un repère sans torsion, et la corde s'enroule en hélice d'un pas de 2,4 fois son rayon : à plat, la fin du tour touchait la corde qui arrive.
- Faux positifs écartés en chemin : la première mesure de profondeur, le franchissement de plan, gonflait les coins (poulie/corde 11 mm, alors qu'aucun sommet de la corde n'est dans la poulie).
- Traversées déclarées dans le groupe `kiyor` : l'axe dans le moyeu (`revolution_axe` ferme le moyeu à ses deux bouts) et dans l'œil des chapes.
- Reste : les chapes partent du cercle de la frette, mais la frette est un décagone. Leur tête flotte de 0,5 à 9,5 mm sous ses pans, à 7 m de haut. Le contrôle ne mesure que les pénétrations, pas les jours.

### P1.4 — Scintillement : dallage corrigé, la « chaîne » était mal diagnostiquée

`scintillement.mjs` compte désormais aussi l'**excès** : l'écart moyen d'une case à ses images voisines, en niveaux par image. Le nombre de pics ne suffisait pas, car il est relatif à la médiane de la case : un dallage moins bruité montre plus de pics pour moins d'énergie. Avant : copie de la visite sans les nouveaux filtrages, ancien `temple.glb` (`render/realisme/p1_avant/`). Après : `p1_apres/`.

| lateral_kiyor | Avant | Après |
|---|---|---|
| excès total (niveaux / image) | 96,7 | 80,6 |
| dallage (y ≥ 544) | 46,5 | 29,2 |
| pire écart d'une case au-dessus de sa médiane, dallage | 17,8 | 8,7 |
| colonnes de la chaîne (x 832–896, y ≤ 160) | 2,52 | 2,29 |
| p99 des cases | 0,78 | 0,47 |

- **Dallage** : les mipmaps moyennaient les normales de la nappe sans élargir le reflet. Correction de Toksvig (`ecartDuTexel`, `mEcartNappe`) : ce que la normale perd au mipmap passe en rugosité, en alpha². De près, le texel garde sa longueur : rien ne change (seuil 0,005).
- **Anisotropie 16 essayée, retirée** : avec Toksvig, elle ne change rien au dallage (excès 29,1 à 8, 29,2 à 16) et coûte 45 % du pas synchronisé de `lateral_kiyor` (p50 10,5 → 15 ms ; cadrages fixes +0,5 ms). Elle reste à 8.
- **Métaux fins** : le maillon d'or porte le rayon de son fil (`MAT_OR_MAILLON`, extra glTF), comme les échelles. La visite le tient à un pixel et élargit son reflet de la variance des normales sous le pixel (`elargirLeReflet`, `FLOU_DU_FIL` 0,5). Effet faible sur la zone (−9 %). À l'image près, la chaîne est stable. Ce qui clignote encore là, ce sont les **lettres gravées de la tablette d'or d'Hélène** (points de 1 px) et les **joints du marbre de l'Oulam** (trait d'un pixel). Non corrigés ; prochaine piste : estomper au loin ces détails procéduraux plus fins qu'un pixel.
- **Heikhal** : nouveau trajet `lateral_heikhal`, le long du mur sud, gravures d'or en biais et Menora devant (sans `focale`, le premier film sortait noir ; 24 mm). Excès 431,6 avant, 430 après : les corrections n'y changent rien, et il n'y a rien à corriger dans la matière. L'excès vient de la parallaxe du mur tout proche, au bord gauche (médianes 8 à 17), et d'images entières où toutes les cases sautent ensemble : l'image 0, sans image précédente, puis 3 ou 4 images. Ce n'est pas un scintillement de gravure.
- Films côte à côte (avant au-dessus), à vitesse normale et au ralenti ×4 : `render/realisme/p1_apres/*_avant_dessus_apres_dessous_{normal,ralenti}.mp4`.
- Pas de flou global : les filtrages n'agissent que là où la taille projetée passe sous le pixel.
- **Perf**, ms, Chromium M5 Pro, avant → après. Haute : médiane de 4 passes ; les autres profils : 1 passe. `pas` = p50 du pas synchronisé.

  | profil | cadrage kiyor | cadrage menora | pas lateral_kiyor | pas lateral_heikhal |
  |---|---|---|---|---|
  | haute | 4,4 → 4,3 | 2,9 → 2,9 | 12,1 → 11,0 | 10,7 → 10,8 |
  | basse | 5,8 → 5,6 | 5,3 → 5,3 | 9,5 → 9,7 | 10,1 → 9,8 |
  | minimale | 2,6 → 2,5 | 2,6 → 2,7 | 9,4 → 9,5 | 9,5 → 9,1 |
  | sobre | 1,8 → 2,0 | 1,2 → 1,3 | 4,2 → 4,4 | 3,2 → 3,7 |

  Tout reste dans le bruit d'une passe à l'autre (`lateral_kiyor` en haute varie de 8,8 à 15,2 ms entre passes identiques). La fluidité reste calée sur 120 Hz partout (p99 ≈ 9,2 ms). Piège rencontré : après la reconstruction, `visibilite.json` était périmé et la visite ne voilait plus rien, d'où +50 % sur un trajet ; visibilité et niveaux sont regénérés.

### P1.5 — Une seule source pour l'ama : fait

`modele/unites.py` ne dépend pas de `bpy` et porte `AMA = 0.48`. `parametres.py` le réexporte. Les générateurs qui le recopiaient (`beit_hamikdash_visite.py`, `marche.py`, `keruvim.py`, `perifa.py`, `inspect.py`) l'importent. Côté visite, `visite/partage.js` reste généré par `beit_hamikdash_partage.py`. `verifier.mjs` (publier) et `capter.mjs` (promo-video) l'importent de là au lieu de recopier 0,48.

- **Test de propagation isolé**, sur une copie du dépôt avec AMA = 0,525 : `partage.js` à 0,525, `m(10)` à 5,25 m, `LARGEUR` de la Parokhet à 10,5 m. Le dépôt n'a pas bougé.
- **À valeur égale** : `partage.py --verifier` répond « partage à jour ». La recuisson n'a refait que les cartes autour des pièces retouchées (24 puis la 2ᵉ passe), pas l'ensemble : toutes les autres empreintes de maillage sont restées identiques.
- Références périmées : la consolidation citait `parametres_partages` ; corrigé en `beit_hamikdash_partage.py`.

### P1.6 — Références photographiques versionnées : fait

`modele/references/references.json` décrit les 22 photographies : titre et page Commons, fichier, famille de matière, auteur, licence, date, description, taille, conditions. Il porte aussi les trois choix de matière (meleke, bronze, or martelé). Les images ne sont pas versionnées. `python3 modele/references/telecharger.py [--toutes]` les remet dans `render/realisme/references/` (par `Special:FilePath`, 1 280 px, reprise sur 429/503) : 22/22 vérifiées.

### P1.7 — Mémoire par poste : mesurée ; une optimisation appliquée, l'anisotropie 16 retirée

`banc.mjs` ventile la mémoire GPU de la sonde (`window.__allocation`, `mobile/sonde.js`) par poste (`memoireParPoste`, dans `mesures.json` et en tête de `mesures.md`), avec la toile et l'échelle de rendu. Les tuiles des niveaux de détail partagent les sommets de leur maillage : seuls leurs index allégés comptent (le groupe s'appelle `niveaux_de_detail`). Il ventile aussi les temps en p50 / p95 / p99 / max et compte les images au-delà de 8,33 / 16,67 / 33,33 / 50 / 100 ms. Le pas synchronisé (rendu GPU attendu) et la fluidité (boucle du navigateur) restent deux colonnes distinctes.

Mo, cadrage `kiyor` (`render/realisme/p1_memoire/`) :

| poste | haute avant | haute après | basse Chromium | basse iPhone (simulateur) | minimale | sobre |
|---|---|---|---|---|---|---|
| cartes de lumière | 250,8 | 250,8 | 154,8 | 154,8 | 74,8 | 74,8 |
| textures des matières | 274,7 | **238,7** | 134,7 | 134,7 | 41,7 | 21,7 |
| géométrie | 182,8 | 182,0 | 151,1 | 151,1 | 151,1 | 151,1 |
| tampons de rendu (MSAA) | 101,5 | 101,5 | 216,8 | 46,8 | 120,5 | 9 |
| cibles de la chaîne d'image | 64,4 | 64,4 | 212,9 | 40,3 | 87,1 | 43,2 |
| personnages | 81,8 | 81,8 | 21,8 | 21,8 | 6,8 | — |
| Jérusalem | 53,3 | 53,3 | 53,3 | 53,3 | 33,5 | — |
| cartes d'ombre | 53,3 | 53,3 | 13,3 | 13,3 | 13,3 | 5,3 |
| sondes de réflexion | 35,6 | 35,6 | 32 | 32 | 32 | — |
| index des niveaux de détail | 23,4 | 23,4 | 22,3 | 24,3 | 17,5 | 16,2 |
| autres objets | 10,8 | 10,8 | 2,8 | 2,8 | 2,8 | 2,8 |
| écart non ventilé | −5,9 | −5,9 | −4,8 | −8,1 | −5,5 | −19,5 |
| **total (sonde)** | **1126,5** | **1089,7** | 1011,1 | **667,2** | 575,6 | 304,6 |

- **Appliqué** : la carte des gravures n'est lue qu'en rouge (`matieres.js`), elle monte en un canal (`RedFormat`, comme les cartes d'occlusion). Gain : −36 Mo en haute, −4 Mo en basse, −1 Mo en minimale et en sobre. Image identique.
- **Fiabilité des chiffres** : en Chromium sur ce Mac, basse et minimale montent leur échelle de rendu tant que 30 images/s tiennent (jusqu'à 2 et 1,5). Leurs tampons de rendu et de chaîne y pèsent 430 et 208 Mo, contre 87 Mo dans le simulateur d'iPhone. Seul le simulateur vaut pour le téléphone, d'où l'échelle désormais écrite à côté de la mémoire. Les chiffres sont ceux de la sonde, calculés à partir des formats alloués : ils ne viennent pas du pilote. L'écart non ventilé (négatif, jusqu'à −20 Mo) est la marge de la ventilation. Aucun téléphone physique disponible : la limite jetsam réelle et l'échelle qu'un iPhone atteint restent non mesurées.
- **Pistes non appliquées** (choix de qualité ou chantier d'export, à décider) :
  - basse : rideau en 1 024 (−32 Mo) ;
  - MSAA coupé quand l'échelle dépasse 1,5, l'image étant déjà suréchantillonnée (sur un iPhone rapide qui monterait à 2, plusieurs centaines de Mo) ;
  - positions et UV quantifiées en int16 à l'export (`position` 48 Mo et `uv` 28 Mo en float32, soit environ −38 Mo) ;
  - cartes de lumière en KTX2 compressé (155 à 251 Mo, le premier poste).
- `uv` ne peut pas être retiré des maillages qui ne sont ni gravés ni tissés : 67 cartes de lumière sur 97 sont sur le canal 0.

### P1.8 — Repère tangent du tissage : corrigé

La visite construisait la direction de la chaîne à partir de la normale et d'un axe du monde. Sur les plis, le motif tournait et la trame se tordait. Les tangentes ne sont pas exportées : glTF les exige normalisées, et Blender les calcule sur sa couche active, pas forcément `UVMap`. La visite les calcule donc au chargement depuis les UV (`orienterLeTissage`, `computeTangents` de three) dans un attribut `_tissage`, que les autres matières ignorent. Dans le nuanceur, T et B sont projetés sur la normale interpolée : la bitangente vient de `w` (signe du repère), ce qui retourne correctement les faces miroirs (u retourné au nord de l'intérieure). Seule la Parokhet le porte : quelques centaines de ko.

## P2 — Exposition et poulie

### 9. Exposition au seuil du Heikhal : transition anticipée, retenue

- **Constat**, trajet `soleil_ombre_heikhal`, profil haute : l'exposition monte de 0,68 à 0,903 dans le passage de l'Oulam, que l'œil voit se fermer. Passé le seuil, le Heikhal relâche l'adaptation (`SANS_ADAPTATION`), et elle redescend à 0,684 en ~4 s : un changement de sens.
- **Correction** (`visite.js`, `adaptation.js`) : à moins de 4 m de l'emprise du seuil (`portes_heikhal` pour le Heikhal, `parokhet` pour le Kodesh), l'œil retient son adaptation. La retenue va de 0 à 1 en douceur avec la distance au sol ; dans le Heikhal elle vaut 1, comme avant. Ni le Heikhal ni les chambres de l'Oulam ne changent d'exposition.
- **Mesure**, même code par ailleurs (`p2_tree`) :

  | | Avant | Après |
  |---|---|---|
  | exposition max | 0,903 | 0,684 |
  | changements de sens | 1 | 0 |
  | plus grand pas d'une image | 0,007 | 0,001 |
  | clarté moyenne de l'image | 69 → 81 → 77 | 67 → 76, sans retour |

  Dans le passage, les images d'avant sont délavées puis s'assombrissent. Après, elles ont d'emblée la clarté du Heikhal.
- **Défaut trouvé en chemin** : l'occlusion, la fumée, le feu et les faisceaux reconstruisent la position d'un pixel avec le champ de la caméra. Ce champ n'était relevé qu'au redimensionnement, alors que le film (`cinema.js`) et la focale du banc le changent sans redimensionner. L'occlusion se lisait alors dans un champ périmé. `suivreLeChamp` le relève à chaque image (`chaine.js`).
- **Écart d'exposition entre profils**, Beit HaMoked, facteur d'adaptation au maximum (exposition / exposition de base), mesuré après `suivreLeChamp` :

  | | haute | basse | minimale | sobre |
  |---|---|---|---|---|
  | Chromium, paysage 1 280 × 800 | 1,58 | 1,98 | 1,48 | 1,43 |
  | Chromium, portrait 402 × 714 | 1,69 | 2,08 | 1,44 | 1,41 |
  | Safari simulé, même cadre | — | 2,09 | — | — |

  - Les 1,775 de Safari venaient du cadre portrait et du champ périmé de l'occlusion. Au même cadre et corrigé, Safari = Chromium (2,09 contre 2,08).
  - L'exposition de base vaut 0,68 en haute (`etalonnage.exposition` 0,85) et 0,80 ailleurs : les expositions brutes ne se comparent pas d'un profil à l'autre.
  - Le reste est la scène elle-même, pas l'œil. Mesuré au même point (luminance linéaire de la salle) : l'occlusion l'assombrit de 22 % en haute (0,098 → 0,077) comme en basse (0,081 → 0,063). La minimale et la sobre n'en ont pas. À occlusion égale, la haute voit la salle 22 % plus claire que la basse : cause non isolée (étalonnage de la lumière cuite, cartes de lumière pleine taille). Les reflets du dallage n'y sont pour rien (0,0765 contre 0,0760).
  - L'adaptation compense : la clarté visée à l'écran est la même. Rien à corriger.
  - Toutes les captures du banc antérieures à `suivreLeChamp` ont une occlusion calculée dans le champ de la visite, pas dans celui de la focale du cadrage : leurs écarts à Cycles sont à reprendre.
  - Le banc prend désormais `--format LxH@densité` pour comparer à un téléphone à cadre égal.

### 10. Poulie : 1,8 tour réel, moyeu percé

- **Intention** : le journal annonçait 1,8 tour, le code en faisait 0,9. Je retiens 1,8 tour. Le Kiyor remonté, le tambour garde la corde de sa descente au puits, soit 2,9 amot (CHOIX). L'hélice avance de 2,4 rayons de corde par tour : 0,22 amot avec la corde, entre des joues espacées de 0,26. Un point tous les 9° : à 18°, les cordes coupaient le tambour jusqu'à 9 mm.
- **Moyeu percé** : `revolution_axe` prend `capots`, comme `revolution` (défaut inchangé, ses 15 autres appels ne bougent pas). Le réa a un profil fermé, avec un moyeu percé au rayon de l'axe plus 0,002 amot de jeu ; l'ancien profil repassait sur ses propres bouts d'alésage.
- **Chapes** : elles finissent en œil (anneau percé) autour de l'axe ; leur tige s'y pose d'un millimètre. La frette devient un collier creux de 32 pans autour de la potence : cylindre plein, elle était traversée par la potence. Les têtes de chapes ne flottent plus sous un pan.
- **Contrôle** : groupe `kiyor` élargi (yeux, frette, axe, tambour), plus aucune traversée déclarée. Résultat : aucune pénétration ; corde posée sur le tambour (20 contacts), chapes sur leurs yeux (32) et sur la frette (9). Axe et alésages ont 1 mm de jeu.

## Photoréalisme ([roadmap_photorealisme.md](roadmap_photorealisme.md))

### P0-1. Cible photographique

- **Références** : 6 photographies (famille `facade` de `modele/references/references.json`, avec auteur, licence et ce qu'on y lit sous `lecture`) : le temple de Bacchus à Baalbek (porche, escalier, soleil haut ou voilé), le mur sud du mont du Temple (meleke au soleil haut), le porche du Panthéon (profondeur, bronze). `python3 modele/references/telecharger.py` les remet dans `render/realisme/references/`.
- **Ce qui rend la pierre lisible sur les photos** :
  - les assises : un joint fin et sombre, et surtout une valeur propre à chaque bloc, à quelques niveaux près ;
  - les faces en retrait et le dessous des corniches : une bande d'ombre nette et dense ;
  - le porche : à l'ombre, il reste chaud (rebond du sol au soleil), à peu près la moitié de la valeur au soleil, puis la lumière décroît vers le fond ; le plafond est la zone la plus sombre ;
  - les marches : bande claire du giron, bande sombre de la contremarche ;
  - l'échelle : les personnages.
- **Témoin** `render/realisme/p0_temoin/` : la visite (haute, 1 280 × 800, exposition fixe 0,68 ; empreinte, navigateur, GPU dans `mesures.json`, réglages de lumière dans `sources_de_lumiere.py` copié à côté), et Cycles au même cadrage pour les 5 vues de contrôle. `marches_rasantes` reçoit `cycles: true`. Planche à l'aveugle `render/realisme/p0_planche/` : `aveugle.html` sans noms, ordre tiré au sort, clé à part dans `cle.html`.
- **Mesures**, façade de l'Oulam, image entière (L de Lab) :

  | | écrêté | L p5 | L médiane | L p95 | contraste local |
  |---|---|---|---|---|---|
  | visite, témoin | 0,0 % | 31 | 80 | 92 | 7,3 |
  | visite, première capture du banc | 0,0 % | 33 | 82 | 93 | 7,1 |
  | Cycles, même soleil | 1,2 % | 34 | 69 | 90 | 7,4 |
  | 6 photographies | 0,3 à 7,9 % | 8 à 47 | 46 à 73 | 87 à 96 | 8,8 à 14,9 |

  Contraste local : écart type de L sur des fenêtres de 32 px, moyenné.
- **Trois défauts prioritaires** (jugement de l'auteur, pas encore de panel) :
  1. **Plage tonale tassée vers le blanc.** Les ombres sont trop claires (p5 31 contre 8 à 18 sur les photos de porche), la médiane trop haute (80 contre 46 à 73). Cycles est aussi tassé (34 et 69) : le défaut vient de la lumière elle-même, pas seulement du moteur web.
  2. **Pas de modelé à grande échelle.** Le soleil frappe la façade presque de face (azimut 110°, la façade regarde à 90°). Les assises ne se lisent que par un liseré, chaque bloc a la même valeur, et rien ne porte ombre sur la façade. Contraste local 7,3, contre 9 à 15.
  3. **Porche sans profondeur.** Dans la visite, l'or du fond est éclairé d'un bout à l'autre ; sur les photos, la lumière décroît vers la porte et le plafond est le plus sombre. Le ciel de la visite est un bleu saturé uniforme, sans le blanchiment vers l'horizon des photos.
  À la miniature, la première capture du banc et le témoin sont presque indiscernables : ce que les étapes 1 à 5 ont apporté ne se voit que de près.

### P0-2. Direction du soleil (Cycles seul)

`beit_hamikdash_reference.py -- <dossier> --soleil hauteur[,azimut]` pose le soleil et le halo du ciel à cette heure. La visite et les cartes cuites n'en savent rien. Matières, caméra, force du soleil et exposition (0,68) fixes ; la lumière du ciel suit la hauteur du soleil, comme à la cuisson (`DIFFUS`).

| Soleil | écrêté | L p5 | L médiane | L p95 | contraste local | dossier |
|---|---|---|---|---|---|---|
| 15°, azimut 110° | 0,8 % | 20 | 47 | 90 | 9,4 | `p0_soleil_15` |
| 25°, azimut 110° | 0,6 % | 29 | 60 | 91 | 9,1 | `p0_soleil_25` |
| 45°, azimut 110° (témoin) | 1,2 % | 34 | 69 | 90 | 7,4 | `p0_temoin` |
| 60°, azimut 110° | 0,0 % | 35 | 67 | 86 | 6,6 | `p0_soleil_60` |
| 25°, azimut 140° | 1,0 % | 27 | 56 | 85 | 7,9 | `p0_soleil_25_az140` |
| 45°, azimut 140° | 1,0 % | 32 | 62 | 84 | 6,8 | `p0_soleil_45_az140` |

- **Ce qu'on voit, image entière** :
  - À 25°, le dessous des ressauts s'assombrit, le mur de l'autel jette son ombre sur les marches, et le soleil entre dans le Heikhal jusqu'au sol (vue `entree_heikhal`).
  - À 15°, on a tout cela, et les objets de la cour portent de longues ombres sur le soubassement ; mais les contremarches, tournées vers l'est, deviennent plus claires que les girons, et le rythme des marches s'inverse.
  - À 60°, la façade s'aplatit.
  - L'azimut plus latéral (140°, par le sud) n'aide pas : la façade reste éclairée de biais, mais le bas passe dans l'ombre de l'Azara, le soleil n'entre plus dans le Heikhal, et la cour à l'ombre s'assombrit. Les murs de l'Azara ne plongent la façade dans l'ombre à aucune des 6 heures. Les blancs gardent leur matière partout (écrêtage au plus 1,2 %).
- **Retenu** : 25°, azimut 110°, le soleil d'un matin d'équinoxe à Jérusalem vers 8 h solaires (azimut calculé 107°) ; 15° en second. Le défaut 2 (modelé) recule : contraste local 7,4 → 9,1, médiane 69 → 60. Le défaut 1 aussi, en partie. Le défaut 3 (porche) reste entier : il tient à l'or et à l'éclairage intérieur, pas à l'heure.
- **Coût d'un changement d'heure dans la visite** : `SOLEIL` de `sources_de_lumiere.py` change l'empreinte de toutes les cartes, d'où une recuisson complète (~1 h). Rien n'est changé ici : à trancher avec P0-3.

### P0-3. Recomposer l'éclairage : ce que pèse chaque apport

- **Variante réversible** : `window.__contributions({ ciel, appoint, cuite, chaleur, reflets, occlusion, calcaire, releve })` dose chaque apport de 0 à 1, à moment et pose fixés. Sans appel, la visite est inchangée.
  - `ciel` : lumière hémisphérique.
  - `appoint` : directionnelle de l'ouest.
  - `cuite` : cartes de lumière.
  - `chaleur` : `chaleurCuite` ×1,28 au profil haute.
  - `reflets` : environnement.
  - `occlusion` : passe d'écran.
  - `calcaire` : `PLANCHER_DU_CALCAIRE` et `REBOND_DU_CALCAIRE`, par l'uniforme `uCalcaire`.
  - `releve` : le relevé des sombres de l'étalonnage, `uReleve` 0,6.
  `banc.mjs --contributions` capture, à exposition figée, chaque cadrage `soleil_seul`, `sans_<apport>`, `seul_<apport>` et `sans_corrections` (sans chaleur, calcaire ni relevé). Dossier `render/realisme/p0_contributions/`.
- **Mesures** (L de Lab, image entière ; cl = contraste local) :

  | Vue | témoin p5 / médiane / cl | sans cuite | sans reflets | sans occlusion | sans chaleur | sans calcaire | sans relevé | sans corrections |
  |---|---|---|---|---|---|---|---|---|
  | façade | 31 / 80 / 7,3 | 8 / 47 / 15,3 | 21 / 80 / 7,6 | 34 / 83 / 6,2 | 30 / 73 / 8,5 | 31 / 80 / 7,3 | 23 / 80 / 7,6 | 22 / 73 / 8,9 |
  | marches | 18 / 74 / 8,0 | 8 / 29 / 8,4 | 8 / 73 / 8,2 | 21 / 77 / 6,9 | 18 / 66 / 8,1 | 18 / 69 / 8,0 | 11 / 74 / 8,6 | 10 / 60 / 8,7 |
  | cour à l'ombre | 16 / 36 / 2,5 | 8 / 8 / 0,2 | 8 / 36 / 2,3 | 24 / 37 / 2,2 | 13 / 33 / 2,4 | 15 / 34 / 2,4 | 9 / 32 / 2,8 | 8 / 23 / 2,3 |
  | entrée du Heikhal | 8 / 32 / 8,0 | 8 / 8 / 4,4 | 8 / 14 / 6,6 | 9 / 35 / 7,9 | 8 / 32 / 7,9 | 8 / 32 / 8,0 | 8 / 24 / 8,7 | 8 / 23 / 8,4 |

- **Ce que ça dit** :
  - Le ciel hémisphérique et l'appoint ne pèsent rien : là où une carte est cuite, elle remplace la lumière sans direction (`mSansDirection`). L'appoint n'agit qu'à la part de ciel de la carte.
  - La lumière cuite fait l'essentiel. Sur la façade, sans elle, la médiane tombe de 80 à 47 et le contraste local double. Elle n'est pas comptée deux fois : la carte porte le ciel direct et les rebonds, et le soleil direct reste à la visite (`cuire_lumiere_de`). Mais trois corrections la gonflent ensuite : `chaleurCuite` ×1,28, le rebond du calcaire jusqu'à ×1,36, puis le relevé des sombres (+60 % sous L ≈ 0,04 de l'écran).
  - Sans ces trois corrections, la cour à l'ombre passe de 36 à 23 de médiane (Cycles : ~19, ΔE témoin 18), la façade gagne en contraste local (7,3 → 8,9), et les ombres des marches se creusent (p5 18 → 10). À l'image entière, la façade change peu : la correction ne suffit pas sans un soleil moins frontal (P0-2).
  - Les reflets portent l'entrée du Heikhal : sans eux, médiane 32 → 14. L'or y est presque tout en reflet.
  - L'occlusion d'écran assombrit d'environ 4 niveaux de médiane, et ajoute 1 à 1,1 point de contraste local.
- **Conflit à trancher** : ces corrections ont été réglées à la main pour rapprocher la cour à l'ombre et le mur de face des retouches gpt-image-2 (commits 51c5445, cfc6419 : cour à l'ombre visée L 78,6). Les photographies de P0-1 et Cycles vont dans l'autre sens : des ombres plus sombres. Je n'ai rien changé au réglage livré ; `sans_corrections` est la variante à juger à l'œil.
- **Quatre éclairages de la façade dans la visite** (la « première décision » de la roadmap) :
  - A : témoin, soleil à 45°.
  - B : A sans les trois corrections.
  - C : soleil à 25° (azimut 110°), toutes les cartes recuites pour lui.
  - D : C sans les corrections.
  C et D sont essayés hors livraison : `visite/` sauvegardé, `SOLEIL = (150.0, 74.4, 54.6)`, `--recuire` (97 cartes, 32 min), captures, puis `visite/` et `sources_de_lumiere.py` remis octet pour octet (md5 des 321 fichiers identiques ; témoin recapturé à 39 et 50 dB de PSNR, le bruit normal entre deux captures). L'état de la visite à 25° est gardé dans `render/realisme/p0_visite_soleil25/etat_de_la_visite/` pour être rejoué sans recuire.

  | Façade | p5 | médiane | p95 | contraste local |
  |---|---|---|---|---|
  | A témoin | 31 | 80 | 92 | 7,3 |
  | B sans corrections | 22 | 73 | 91 | 8,9 |
  | C soleil à 25° | 33 | 71 | 93 | 8,4 |
  | D soleil à 25°, sans corrections | 21 | 62 | 92 | 10,2 |
  | Cycles, soleil à 25° | 29 | 60 | 91 | 9,1 |
  | photographies | 8 à 47 | 46 à 73 | 87 à 96 | 8,8 à 14,9 |

  Marches, D : médiane 42, contre 42,8 dans Cycles à 25° (témoin 74). Cour à l'ombre, D : médiane 17 (témoin 36). Entrée du Heikhal, C : 32, contre 36 dans Cycles.
  - À l'œil : D est la plus photographique. Les montants de la cour jettent leurs ombres longues sur le soubassement, le dessous de chaque ressaut se creuse, et le soleil entre dans le porche jusqu'au cep d'or, comme dans Cycles. A et B ne se distinguent presque pas à la taille de l'image.
- **Recommandation (non appliquée)** : soleil à 25°, et sans `chaleurCuite`, plancher ni rebond du calcaire, ni relevé des sombres. Il faut une recuisson complète (~32 min) et un nouveau réglage d'exposition des salles : la cour à l'ombre tombe à 17. Cela va contre les cibles gpt-image-2 des commits 51c5445 et cfc6419. À trancher par l'utilisateur avant la recuisson générale.

### P0-4. Ciel procédural contre panoramas HDR (Cycles seul)

- **Panoramas** : trois ciels purs de Poly Haven, CC0, pris sur le Highveld (1 500 m, saison sèche), sous `ciels` de `references.json` :
  - `kloofendal_43d_clear_puresky` : clair, soleil à 43° ;
  - `kloofendal_28d_misty_puresky` : voilé, brume du matin, 28° ;
  - `syferfontein_18d_clear_puresky` : matin clair, 18°.
- **Outil** : `beit_hamikdash_reference.py --ciel <hdr>`.
  - Le disque du soleil est ôté de l'image (3° autour du pixel le plus vif, au-dessus du dixième de son éclat) et remplacé par sa couronne : il n'est pas compté deux fois.
  - La lampe Soleil prend sa direction (hauteur détectée : 42,9°, 28,5° et 18,4°, conformes aux noms) et l'azimut 110°.
  - L'ensemble est mis à l'échelle pour poser au sol ce que pose le témoin à cette hauteur (soleil + 0,25 de ciel), en gardant le rapport ciel / soleil de la photographie.
  - Un premier étalonnage sur le seul disque a brûlé le ciel voilé (×10,6) : la brume étale le soleil.
- **Rapport ciel / soleil au sol** : 0,34 (clair, 43°), 0,21 (matin, 18°), 18 (voilé) ; le ciel procédural suppose 0,25.

  | Façade, Cycles | p5 | médiane | contraste local | cour à l'ombre, médiane |
  |---|---|---|---|---|
  | procédural, 45° | 34 | 69 | 7,4 | 19 |
  | clair, 43° | 25 | 71 | 7,9 | 18 |
  | voilé, 28° | 39 | 65 | 8,0 | 31 |
  | matin, 18° | 12 | 59 | 9,7 | 8 |

- **Lecture** :
  - Le panorama clair donne un ciel plus profond vers le zénith et des ombres plus bleues ; le gain reste faible devant celui de l'heure (P0-2).
  - Le ciel voilé efface les ombres portées : façade plate. Écarté.
  - Le matin à 18° creuse le plus, mais noie la cour à l'ombre (médiane 8).
  - Retenu : garder le ciel procédural, dont le rapport 0,25 est dans la plage mesurée. Les panoramas restent disponibles pour les rendus Cycles du film.
- **Perspective aérienne** (`render/realisme/p0_brume/`) : densité de brume ×0, ×1, ×3, ×6 sur la façade, depuis le porche et sur l'esplanade.
  - À l'échelle du Temple, moins de 200 m, elle ne change presque rien au lointain : clarté de la colonnade −5 % à ×6.
  - Elle voile en revanche le porche sombre, à 30 m : le bleu y passe de 0,011 à 0,084 à ×6, soit le voile uniforme sur un premier plan que la roadmap demande d'éviter.
  - Gardée telle quelle (0,0008).

### Fin de P0

- **Rejoué en mouvement** : trajet `approche_oulam` de `cadrages.json` (un pas de côté, puis l'approche du porche, exposition automatique), dans le témoin (`render/realisme/p0_A/`) et dans la variante D (`p0_D/`). D est servi depuis un arbre de liens vers `visite/` et l'état à 25° ; le banc applique `--parts chaleur=0,calcaire=0,releve=0`.
  - Exposition stable à 0,68 dans les deux ; fluidité égale (p95 8,5 contre 8,8 ms).
  - Scintillement : excès 512 → 632 (+23 %), plus d'ombres nettes.
- **Comparaison à l'aveugle** : préparée, pas faite. L'artefact « Façade de l'Oulam : témoin contre soleil bas » (privé) présente X et Y tirés au sort par vue, trois secondes chacune, avec le choix, la note libre, puis la révélation ; il montre aussi les films, les mesures et les références. Le jugement de l'auteur (D plus photographique) est consigné à part, en P0-3.
- **Rien n'est livré** : ni heure du soleil ni corrections. Aucune recuisson globale ne reste dans `visite/`.

## Exécution du photoréalisme ([execution_photorealisme.md](execution_photorealisme.md))

La revue de fin de P0 retient le soleil à 25° et autorise la recuisson et P1 sans validation intermédiaire.

### 1. Soleil du matin intégré — validé

- **Avant** : `SOLEIL = (150, 160, 55)`, 45°. Les 97 cartes à 25° attendaient dans `render/realisme/p0_visite_soleil25/etat_de_la_visite/`.
- **Compatibilité** : `temple.glb` identique octet pour octet (md5) ; seules les empreintes de lumière de `reperes.json` diffèrent, toutes à cause du soleil.
- **Fait** : `SOLEIL = (150.0, 74.4, 54.6)` dans `sources_de_lumiere.py`, `partage.js` regénéré, cartes et `reperes.json` de 25° remis dans `visite/`, puis `beit_hamikdash_visite.py -- --recuire` : « recuisson : 0 concepts sur 97 », cartes et `reperes.json` inchangés. Aucune recuisson.
- **Cohérence** : une seule source, `SOLEIL`. Cycles (`beit_hamikdash_occlusion.py`, `beit_hamikdash_reference.py`), le disque et le halo du ciel (`ciel.js`), les sondes de reflet (`environnement`, refaites depuis le dôme), les ombres (`eclairage.js`) et la lune des nuits de Souccot (`astreDu`) la lisent. `partage.py --verifier` passe.
- **Repli** : l'état à 45° (cartes, `reperes.json`, `partage.js`, `temple.glb`) est gardé dans `render/realisme/p0_visite_soleil45/etat_de_la_visite/` ; Cycles le rejoue par `--soleil 45`.

- **Nuit, fin de nuit, avant l'aube, aube** (`azara_*`, A contre F, `p1_A2` / `p1_F`) : mêmes lueurs, même lune, même lueur de l'est ; sous F, le flanc du kevesh et les cours à l'ombre sont plus sombres d'un cran, ce que veut le rebond réduit. Aucun astre ni ombre à contresens.

### 2. Corrections de la lumière cuite : E retenue — validé

- **Banc** : 23 cadrages dont 8 nouveaux (`har_habayit`, `ezrat_nashim`, `azara_nord`, `portique_est`, `lishkat_hagazit`, `seuil_beit_hamoked`, `facade_nuit`, `azara_nuit`), plus les trajets `approche_oulam` et `aller_retour_beit_hamoked`. A servi depuis l'arbre à 45° (`render/realisme/p1_A/`), D et E à 25° avec `--parts` (`p1_D/`, `p1_E/`).
- **Clarté** (L* médiane, et contraste local de la façade) :

  | Vue | A | D | E |
  |---|---:|---:|---:|
  | façade de l'Oulam | 80,2 (7,3) | 61,5 (10,2) | 64,5 (9,4) |
  | marbre au soleil (zone) | 90,2 | 89,3 | 89,6 |
  | marches (zone) | 87,3 | 43,8 | 51,1 |
  | soubassement (zone) | 90,0 | 89,2 | 89,2 |
  | Kiyor | 59,1 | 39,2 | 46,0 |
  | cour à l'ombre | 36,4 | 17,7 | 25,8 |
  | entrée du Heikhal | 32,2 | 22,7 | 29,7 |
  | Parokhet | 28,8 | 16,5 | 25,3 |
  | Beit HaMoked | 38,2 | 24,8 | 32,8 |
  | Lishkat HaGazit | 32,7 | 24,9 | 31,2 |
  | seuil du Beit HaMoked | 41,5 | 24,3 | 31,3 |
  | Ezrat Nashim | 52,2 | 41,5 | 42,7 |
  | Har HaBayit | 85,5 | 80,9 | 83,3 |
  | Azara de nuit (premier cadrage) | 22,1 | 10,1 | 17,2 |
  | façade de nuit | 25,9 | 16,5 | 23,8 |

- **Lecture** : le marbre au soleil ne bouge pas (89 à 90) ; la baisse de l'image vient des ombres neuves, sur les marches, le dallage et les montants. D noircit les intérieurs et la nuit (Parokhet 29 → 17, Azara de nuit 22 → 10) ; E garde presque tout le contraste de D sur la façade et rend les salles et la nuit à deux ou trois niveaux de A.
- **Personnages** : le Lévi du Doukhan ne reçoit ni carte cuite ni rebond du calcaire ; seul le relevé de l'étalonnage le touche (médiane du cadrage 42 → 32 en D, 39 en E). Il paraît déjà rapporté sur le décor dans les trois variantes : c'est le chantier 6.
- **Retenu : E**, sans variante de plus (aucun défaut ne l'exigeait). Constantes du moteur :
  - `chaleurCuite` du jour (`ciel.js`) : (1,29 1,28 1,24) → (1,07 1,07 1,06), un quart du surplus ;
  - relevé des sombres du profil haute (`qualite.js`) : 0,6 → 0,48 ;
  - `PART_DU_CALCAIRE` (`matieres.js`) : 1 → 0,65 du plancher et du rebond.
  La visite n'appelle plus `__contributions` ; le banc dose désormais chaque apport **par rapport à ces valeurs** (`doser`, le calcaire compris).
- **Profils** : chaleur et relevé n'existent qu'au profil haute (`PROFIL.etalonnage`) ; le calcaire vaut pour tous.

### 3. Scintillement des ombres neuves — corrigé, le « +23 % » venait du trajet

- **Situation** : `approche_oulam` donnait 512 (A) contre 632 (D).
- **Localisé** (`excesParImage`) : l'image 146 portait à elle seule 50 000 (A) et 95 000 (D) niveaux, toute l'image à la fois. Le trajet tracé en P0 passait **à travers le Mizbea'h** (z −3 à 11,6 ; l'œil à z −2) : la caméra sortait du mur de l'autel. Ce n'était ni l'ombre ni la carte d'ombre. Trajet repassé au nord de l'autel (z −5,5 à −6).
- **Sur le trajet corrigé** (excès total, niveaux par image) : A 94,5 · D 86,7 · E 81,5 · F (E intégré, ombres calées) 81,4. Les ombres du matin ne scintillent pas plus ; elles scintillent un peu moins, la façade ayant moins de blanc saturé où le grain se voit.
  - Par segment (A → F) : pas de côté 2 951 → 3 094, approche 25 019 → 20 885. L'excès restant est surtout dans le quart gauche de l'image (56,5 en A, 41,5 en F) : le mur de l'autel, à deux mètres, défile vite ; c'est de la parallaxe sur un mur proche, pas un clignotement.
  - Par cause, d'après `p1_F/approche_oulam/scintillement.png` : en haut à gauche, la fumée de l'autel (animée, attendu) ; à gauche, le mur de l'autel proche (parallaxe) ; sur la façade, quelques traits faibles au bord des ressauts (joints sous le pixel) ; une seule case faible au pied d'une ombre portée sur le dallage. Aucun pic sur l'or du porche (spéculaire) ni le long des grandes ombres de la façade. Le soleil étant fixe, aucune ombre ne bouge d'elle-même.
  - **Recadrage de la fenêtre d'ombre** : la fenêtre (80 m, 2 048 texels) suit l'œil par sauts de 4 m (`PAS_OMBRE`) ; sa grille de texels glissait d'une fraction de texel à chaque saut, et le bord de chaque ombre sautait d'autant. Corrigé : `calerSurLesTexels` (`ombres.js`) ne déplace la fenêtre que d'un nombre entier de texels, dans le repère tourné de la carte (`grilleSurLesMurs` compris). Aux quatre recadrages du trajet (images 136, 166, 196, 226), l'excès de l'image qui précède passe de 181, 278, 302, 406 (E) à 84, 133, 135, 287 (F). Rien n'est flouté ; le PCF et la pénombre restent ceux d'avant.
- **Vidéos** : `render/realisme/p1_comparaisons/approche_oulam_A_gauche_F_droite.mp4` et `_ralenti.mp4` (×¼).

### 4. Banc fiable — validé

- `mesures.json` porte `servi` : empreintes de `partage.js`, `temple.glb`, `reperes.json` et de toutes les cartes **lus sur le serveur** (fetch, sha-256), et par cadrage `lumieres` (`window.__lumieres`) : direction du soleil réellement posée, intensités du soleil, de l'appoint et du ciel, teinte cuite, part du calcaire, exposition à ciel ouvert, part de l'occlusion, réglages de l'étalonnage ; plus `niveau` (profil) et `echelle` de rendu effectifs. `mesures.md` les résume en tête.
- Vérifié : A (arbre à 45°) et F (visite à 25°) ont même révision Git mais `partage.js` et cartes différents dans `servi`, et des directions de soleil (0,663 0,708 0,243) contre (0,852 0,423 0,310).
- `mesurer.py` (skill `realisme`) : clarté L* p5 / médiane / p95, écrêtage et contraste local, image entière et par zone (`zones` de `cadrages.json`), dossier contre dossier ; `clarte.json` par dossier. Sept zones sur la façade : marbre au soleil, dessous des ressauts, assises, porche, soubassement, marches, dallage.
- `scintillement.mjs` écrit aussi `excesParImage` : un pic partagé par toute l'image (saut d'ensemble) se distingue d'une case qui clignote.

### 5. HDR à soleil égal — ciel procédural gardé

- **Méthode** : Cycles, `--soleil` à la hauteur exacte de chaque panorama (42,9°, 28,5°, 18,4°, azimut 110°), contre les rendus `--ciel` de P0-4, même énergie au sol. Dossiers `render/realisme/p1_proc_*`.

  | Façade, L* médiane (contraste local) · cour à l'ombre | procédural | panorama |
  |---|---|---|
  | 43°, clair | 68,4 (7,7) · 18,2 | 71,2 (7,9) · 17,7 |
  | 28°, voilé | 62,6 (8,8) · 14,3 | 64,5 (8,0) · 31,4 |
  | 18°, matin clair | 56,3 (9,4) · 10,5 | 59,0 (9,7) · 8,0 |

- **Lecture** : à hauteur égale, le panorama clair et celui du matin rendent la même façade, au marbre près un peu plus bleu, et le même porche (25 à 28). Ce qui avait séparé les ciels en P0-4 était la hauteur du soleil. Le voilé aplatit toujours (marches : contraste 6,0 contre 12,1).
- **Décision** : ciel procédural gardé. Gain à l'image entière nul, coût d'un panorama de 8 à 16 Mo pour la visite et d'un second éclairage à accorder.

### 6–7. Lévi pilote : kutonet taillée, cousue, tombée — fait, non retenu dans la visite

- **Pilote** : `leviim_6`, le kinor du Doukhan, et lui seul (`role.COUSUS`). Gabarit de la visite : 1,683 m, âge 0,672, cap 178,2°.
- **Patron** (`figurants/couture.py`) : deux panneaux, devant et dos, chacun un T. La longueur va de l'épaule à 5 cm du sol, « עַד לְמַעְלָה מִן הֶעָקֵב », et la manche jusqu'au poignet, « עַד פַּס יָדוֹ » (Rambam, Klei HaMikdash 8:17, vérifié sur Sefaria). Ces cotes sont celles des cohanim ; pour les Léviim, « מְלֻבָּשִׁים בּוּץ » (Divrei HaYamim II 5:12) ne donne aucune cote, d'où un CHOIX. Lin : masse 0,35, flexion 8 ; ceinture resserrée de 25 %.
- **Couture** : corps immobile, bras écartés de 50° ; pesanteur pleine à l'image 15, tombée finie à l'image 60. La tunique est ensuite liée au squelette, poids pris à la peau posée (`genere.ramener_au_repos`, `armer`, ceux de la coque générée), et le geste vient des os. Rien n'est simulé dans le navigateur.
- **Causes mesurées, image par image** (ourlet, bout de manche, épaule) :
  - Sans pesanteur pendant la couture, le frottement du corps (8) gardait la tunique 30 cm trop haut. Remède : pesanteur dès l'image 15, aisance de 0,20 m.
  - La ceinture rétrécissait tout sommet à sa hauteur, y compris le poignet en pose A. Remède : ceinture limitée au corps.
  - La manche partait du bord du panneau, 12 cm au-dessus de l'axe du bras, et le poignet passait dessous. Remède : centrée sur l'axe, posée d'emblée en demi-cylindre autour du bras.
  - Trop juste, la manche (cône) glissait vers l'épaule, comme un anneau sur un cône, dès que la collision l'écartait (saut de 0,25 m entre les images 8 et 10, avec ou sans pesanteur). Remède : emmanchure 0,26, poignet 0,16.
  - Le pli d'une maille de 12 mm était du bruit de solveur. Remède : flexion 2 → 8, deux lissages après la tombée.
  - Simuler le passage de la pose A au geste sortait l'avant-bras de la manche, ou décousait une épaule. Remède : la tunique est liée au squelette au lieu d'être simulée pendant le geste.
- **Écartés** : simuler le geste (instable) ; la largeur « כְּרֹחַב הַיָּד » du même halakha (tube trop étroit pour le bras).

- **Mise en place** (`couture.vetir_de_kutonet`, `tenues.levi_cousu`, `role.COUSUS`) : le kinor, fixé à `spine_03`, est à la même place en pose A qu'en jeu. Il entre dans les obstacles une fois les coutures fermées, par l'avant du monde (dans le repère de l'os, l'axe y montait le long de la colonne). La peau couverte est masquée : restent tête, cou, encolure, mains et pieds. Le Lévi cousu consomme son tour de variante (`genere.passer_son_tour`), pour que les Léviim bâtis après lui gardent leur coque. Une couture fermée devient un sommet commun.
- **Écartée** : une seconde tombée dans la pose de jeu. Partie de couches déjà croisées par le squelette, elle portait les auto-pénétrations de 464 à 1 590 avec auto-collision, et à 1 272 sans, le kinor perçant de 138 mm.

- **Référence Cycles** (`modele/beit_hamikdash_levi.py`, `render/realisme/levi_reference/`) : l'ancien (coque générée) et le nouveau, même gabarit, même geste, même instant, au soleil (Doukhan), à l'ombre (cour) et en salle (Lishkat HaGazit), à 2 m et depuis l'œil du banc.
- **À 2 m** : le nouveau gagne en étoffe, avec manches jusqu'au poignet, vrais plis de lin et tombé des épaules. L'ancien, sculpté d'une pièce, se lit en plâtre.
- **Dans la visite** (`p1_pilote/levi.png` contre `p1_F/levi.png`) : la tête MakeHuman et sa barbe en bloc sont nettement moins bonnes que la tête générée. À trois secondes, l'ancien se lit mieux. Le poids monte aussi : `figures.glb` de 1,4 à 2,2 Mo, `figures_tamid.glb` de 4,8 à 5,9 Mo.
- **Décision** : l'ancien reste dans la visite, GLB d'origine remis (md5 identiques, exports du pilote dans `render/realisme/p1_figures_pilote/`). La suite qui vaut son coût : la tunique cousue sous la tête générée, et une tunique allégée (14 000 sommets aujourd'hui).

### 9. Contacts et contrôle d'intersections étendu au Lévi — partiel

- Groupe `levi` dans `beit_hamikdash_intersections.py`, réservé à son blend (`hors_du_temple`) : `beit_hamikdash_levi.py -- --enregistrer levi.blend`, puis `-- levi`. Une pièce peut déclarer une traversée d'elle-même : le kinor est fait de tubes emboîtés (bras dans la caisse, cordes dans le joug, `ustensiles.kinor`).

  | Paire | Coque liée seule | + peau masquée, kinor dans la couture, poignet 0,13 |
  |---|---|---|
  | corps (auto) | 210 (12 mm) | 0 |
  | corps × kutonet | 229 (23 mm) | 6 (5 mm, encolure) |
  | corps × kinor | 11 (63 mm) | 0 |
  | kutonet × kinor | 16 (45 mm) | 10 (8 mm) |
  | kutonet (auto) | 468 (11 mm) | 458 (35 mm) |

- Les auto-pénétrations de la kutonet sont au buste (z 1,1–1,3 m, 380 sur 464 avant le poignet resserré), là où les bras se referment pour jouer : la manche, menée par les os, se tasse dans le devant. Le contrôle reste en ÉCHEC (code 1), à juste titre.
- Doigts sur les cordes, respiration : non faits. Le geste reste celui de `jouer_kinor`, commun aux Léviim.

### 10. Niveaux de détail du personnage — existants

- Les figurants passent déjà par `detail.confierMobiles` : simplification meshopt au chargement, paliers choisis par écart à l'écran (`simplification.js`, PALIERS 1 cm → 10 m). Rien à ajouter pour le pilote. Ses paliers en triangles ne sont pas mesurés.

### 8. Lumière des personnages — non fait, analyse

- Les figurants sont éclairés par le soleil (ombré), l'appoint et l'hémisphère `cielAmbiant`. Ces deux derniers sont globaux (0,12 et 0,16 le jour) : un figurant en salle reçoit le ciel du dehors, ce que la référence Cycles « salle » ne fait pas.
- Approche proposée : par figurant, un facteur de ciel local tiré de la carte cuite du sol sous ses pieds, ou de la sonde de reflet de sa salle (`sonde.js`), appliqué à l'irradiance de l'hémisphère et de l'appoint dans le nuanceur de ses matières (uniforme par objet). Non engagée : elle touche tous les figurants et demande un banc qui les place à l'ombre et en salle.

### 14. Parokhet : lustre rasant — essayé, écarté

- `MeshPhysicalMaterial` avec `sheen` 1, `sheenRoughness` 0,5 puis 0,35, couleur 0x5a5466 puis 0xc8bcd8, sur `Parokhet_tissee` seule (`p1_lustre`, `p1_lustre_fort`). Sur `parokhet`, `pli_parokhet` et `entree_heikhal`, la médiane de L* bouge de moins d'un point (29,5 → 29,3 ; 25,3 → 23,9) et rien ne se lit sur l'image. Code retiré. Anisotropie, transmission, chaîne et trame : non faits.

### Contrôles avant livraison

- `partage.py --verifier` : à jour. Intersections du Temple : aucune pénétration (code 0). Groupe `levi` : ÉCHEC (code 1), pilote non retenu. GLB des figurants remis à l'identique.
- **Neuf parcours** (`verifier.mjs --parcours`) : 61 transitions, aucun mur frôlé ni traversé. Un `SOL PERDU` : esser_kedushot, fondu 0 → 1, écart −16,48 m, identique sur un export de HEAD (`git archive`), donc antérieur à cette exécution.
- **Profils** : basse, minimale et sobre sans erreur ni artefact (`p1_profil_*`). iPhone 17 simulé, profil basse (`p1_iphone_F`) : 670,6 Mo de GPU, aucune perte de contexte. Pas d'appareil physique.
- **Temps** (`p1_perf_A` / `p1_perf_F`, même session, puis A et F en alternance, `p1_perf2_*`) : ms par vue F/A 0,97 en médiane sur 25 vues. Le soleil bas ajoute 30 à 90 appels et jusqu'à 200 000 triangles d'ombre là où elles s'allongent. Les trajets restent dans le bruit : au p50 de `soleil_ombre_heikhal`, A va de 11,1 à 13,9 ms, F de 11,9 à 18,1 (une passe à 18,1, deux vers 12) ; p95 égaux, zéro saccade. À reprendre sur un iPhone réel si le doute compte. Mémoire GPU : 1 089 Mo des deux côtés. Le chargement varie de 2,9 à 14 s d'une passe à l'autre, sans lien avec la variante.

## Ezrat Nashim et Azara — géométrie et pierre des cours

- **Comparaison** : `render/realisme/cours.html`, sept paires à exposition identique. Contraste local sur les marches : 5,3 → 6,6 à médiane L* 83,9 ; chambre : 9,1 → 9,5 ; dallage : 3,6 → 3,8. Ces mesures concernent la première passe.

- **Témoin** : `render/realisme/cours_avant/`. Trois nouveaux cadrages à hauteur d'œil : `nikanor_marches` pour le nez et la contremarche, `ezrat_nashim_oblique` pour le dallage et la chambre d'angle, `azara_est` pour les pilastres et leur pied. `lateral_nikanor` traverse devant les marches.
- **Défaut du mur est** : le socle intérieur commençait à `Z_AZ`, les pilastres à `Z_EZI`. Le vide de 2,5 amot apparaît sur `azara_est`. Socle descendu sur son sol et retours nord et sud partagés à `X_DOUKHAN`. Pied contrôlé dans le blockout : −2,50 amot.
- **Choix de taille** : gradins de corniche, gorge et tablette du socle, col et échine des pilastres. Les hauteurs totales, les saillies maximales et le filet d'or sont conservés. Les quinze demi-cercles de Nikanor passent de 24 à 72 pans. Les joints rayonnants décalés entre deux marches sont un choix de rendu de la visite.
- **Visite** : sur la pierre de ces deux cours, la rive de la dalle est moins polie, les nuances suivent le lit du bloc et un fût étroit n'est plus fendu au milieu. Pour éclairer le relief, la direction du rebond est approximée à partir de l'astre et de la part de ciel reçue. Les cartes restent des cartes d'irradiance, sans direction précalculée. Les figurants sont inchangés.
- **Marche** : `beit_hamikdash_marche.py -- --zone -18 40 -35 35 --pas 0.09` sur la scène sauvegardée. Sol de l'Ezrat Nashim, quinze marches sondées une à une sur l'axe (−9,5 à −2,5 amot), porche, seuil, Ezrat Israël et Azara sont dans la même zone accessible (#1).

### Deuxième passe — pierre par pierre

`render/realisme/taille.html` compare `taille_avant` et `taille_apres` dans la visite. Huit cadrages identiques, exposition 0,68 sauf dans `cour_ombre` (adaptation 0,738 → 0,751). Les références de jour sont des rendus Cycles du modèle correspondant à chaque passe. Les zones de mesure des PNG ont été recalculées depuis le haut, comme les cadrages ; les moyennes sur l'image entière ne changent pas.

| Écart moyen à Cycles (ΔE) | Avant | Après |
|---|---:|---:|
| Ezrat Nashim | 11,7 | 11,1 |
| Vue oblique | 11,5 | 9,5 |
| Dallage de la vue oblique | 8,3 | 2,0 |
| Chambre de la vue oblique | 5,4 | 5,1 |
| Nikanor | 7,7 | 7,8 |
| Depuis le Doukhan | 8,2 | 7,3 |
| Azara nord | 11,9 | 10,1 |

- **Construction** : 1 274 dalles et 550 blocs fermés dans la scène Blender, contrôle des arêtes et des normales. La taille des rives et les listels du bandeau des chambres sont des choix de restitution. Huit points de marche sur l'axe restent dans la zone #1.
- **Éclairage** : 78 cartes recuites sur 97. Six cartes supplémentaires donnent la direction moyenne du ciel visible en haute qualité ; l'énergie des rebonds reste dans les cartes d'irradiance. Sur les sols avec miroir, la direction reste approximée pour tenir dans les 16 unités de texture de nuit. Les coefficients de rive sont bornés pour éviter les images noires.
- **Contrôle** : huit vues en haute, trois en basse dans Chromium. Sur la première passe, trois fondus signalés après 500 ms ont été rejoués dans la deuxième en attendant la disparition du voile : Bikkourim 0→1, Esser Kedushot 2→3 et 3→4, écart au sol inférieur à 7 mm. Le test ciblé ne couvre pas tous les parcours.

### Troisième passe — façades et galerie

- **Cadrages** : `chambre_facade`, `galerie_nord` et `porte_bekhorot` isolent les montants, la sous-face de la galerie et la porte sud. Témoin dans `render/realisme/facades_avant`. La retouche photographique n'a pas abouti (authentification) ; les références sont celles de Cycles.
- **Sources et restitution** : les chambres restent à ciel ouvert (*Middot* 2:5), les portes de l'Azara gardent leurs cotes et leurs métaux (*Middot* 2:3). Les cadres de pierre, les moulures des jambages et des dés de balustrade, les traverses et les profils d'abaque sont des choix de restitution.
- **Lumière** : deux passes indirectes pondèrent le premier impact selon sa direction. Sur une dalle horizontale devant un mur blanc, la composante est du retour passe de +0,304 à −0,336 quand le mur passe de l'est à l'ouest. C'est une approximation du premier moment par canal, ajoutée au ciel dans la même carte. Le profil léger et le dallage avec miroir gardent leur approximation précédente.
- **Accès** : la grille Blender isole certaines chambres selon le pas. Vérification avec le marcheur de la visite à 60 Hz : les quatre entrées et Sha’ar HaBekhorot se franchissent dans les deux sens. Aucun vide sur 555 sondages. Au raccord du seuil avec l'escalier sud, le rayon descend de 57,6 mm sur une bande de 9 mm (déplacements de 1 mm sur l'axe). Ce défaut local reste visible à la sonde.

- **Comparateur** : `render/realisme/facades.html`, huit vues à 0,68 ; contrôle du curseur, de la juxtaposition et du zoom à 390 et 1 440 px. GLB `ee186cdb88fa`, repères `0f99019c14fe`, neuf cartes directionnelles (4,01 Mo). Dans Chromium, les captures sont lisibles mais le journal du banc signale une saturation des messages WebGL.
- **Écart à Cycles** : chambre en gros plan 8,3 → 8,0 ΔE ; zone chambre de la vue oblique 5,1 → 4,7 ; galerie 10,6 → 10,7 ; porte 12,0 → 11,7 ; Azara nord 10,1 → 9,9. Contraste local de la façade : 5,4 → 5,6. La galerie est proche du témoin.

### Quatrième passe — lumière et calcaire

- `render/realisme/pierre.html` : six triptyques (témoin `facades_apres`, visite `pierre_apres`, références `facades_cycles`), à 0,68. Même GLB, repères et cartes. Le témoin précède le recalcul de visibilité ; les nombres d'appels ne sont donc pas directement comparables. Curseur, zoom et images contrôlés à 390 et 1 440 px.
- Correction de couleur du diffus indirect des murs selon la part de ciel, éclats simulés sur les chanfreins, stries de taille et poli des rives et marches. Pas de nouvelle cuisson ni de modification des personnages. Les rebonds locaux de l'or restent ceux des cartes existantes.
- ΔE : chambre 8,0 → 7,9 ; galerie 10,7 → 10,8 ; Bekhorot 11,7 → 11,6 ; vue oblique 9,3 → 9,1 (chambre 4,7 → 4,4, dallage 2,0 stable) ; ensemble 11,0 stable ; Azara nord 9,9 → 10,0. Sous la galerie, b* passe de 4,6 à 6,3 pour une référence de 8,2.
- Visibilité : le masque conserve les tuiles vues depuis les six cellules adjacentes. Aux trois positions reproduites, cinq erreurs deviennent une (76 pixels de sol du Har HaBayit). Échantillon aléatoire distinct : 4 erreurs sur 173 434 tuiles masquées, 23 pixels au maximum.
- WebGL : avertissements de copie du tampon de lecture du photomètre avec `STREAM_READ` ; aucun dans les journaux haute et basse avec `STREAM_COPY`. Nikanor : deux pas synchronisés au-delà de 100 ms sur le premier essai, aucun au second (p95 21,7 ms, max 26,3 ms). Aucune saccade sur les deux séries de 600 images.

### Cinquième passe — mur extérieur de l'Azara, chambres et dorures

- **Mur extérieur** : ses pierres n'étaient taillées que côté cour. Dehors, leur dos se peignait en fond de joint, brun et sans appareil ; elles sont taillées sur leurs deux faces. À l'ombre, il prenait encore le rebond chaud de la cour, qu'il ne voit pas : au-delà du cœur du mur, `matieres.js` lui rend celui des chambres voisines. Dans la cour, deux vues restent dans le bruit de capture (48 à 49 dB).
- **Chambres** : socle, pilastres, bandeau, corniche, cadres de fenêtre et parapet remplacent les volumes nus. Profils, travées et hauteurs de moulure sont des CHOIX.
- **Dorures** (CHOIX, Rambam, Beit HaBe'hira 1:11) : un filet à la corniche et une bague aux pilastres, sur les murs de l'Azara et ses chambres.
- **Vantaux** : cèdre aux portes des chambres, or à la porte nord du Beit HaMoked. Ouverts et pliés en deux dans l'embrasure, un CHOIX, pour laisser libres escaliers, mobilier et portes voisines. Les petites portes des aliyot restent sans vantail.
- **Contrôle** : marche au clavier par dix-sept portes, mêmes positions d'arrivée que sur `main` ; aucune pénétration ; `temple.glb` 41,6 → 43,6 Mo.

### Profils légers — cartes en ASTC, nuanceurs de `sobre`

- `visite/compression.js` encode les cartes de lumière en ASTC 4 × 4 dans un contexte WebGL à part, au chargement, depuis les mêmes WebP. PSNR 43,8 dB sur les 97 cartes ; la pire, `maarakhot`, 33,3 dB. Sans ASTC, les cartes brutes d'avant.
- Mémoire des cartes : `sobre` et `minimale` 74,8 → 38,7 Mo, de 512 à 1024 ; `basse` 154,8 → 66,7 Mo, de 1024 à la pleine définition. `haute` inchangé.
- **iPad de 6e génération (Safari 17), profil `sobre`** : la pierre des cours avait porté les gros nuanceurs de 23 à 33, et le contexte tombait pendant le chargement (2 fois sur 2 avant l'ASTC). Sans `PIERRE_DE_COUR` ni `MARCHES_NIKANOR` en `sobre`, et toutes les cartes lues en `uv1`, il en reste 20 : aucune perte sur 10 chargements dont 5 à froid. Voile levé à froid, en alternance avec `main` et hors modules : 3 à 12 s de plus selon la série (les 54 à 57 s relevées d'abord ne l'étaient pas en alternance). L'ASTC en explique 0,4 à 3,6 s, le reste ne l'est pas. L'attente est surtout commune : 0,7 à 1,3 s de liaison par gros nuanceur, puis 7 à 13 s de première image ; retirer le code mort d'un nuanceur n'y gagne presque rien.
- MSAA ×2 essayé en `sobre` puis retiré : les tirets noirs des marches disparaissaient, pour 21 à 43 % de temps d'image en plus sur l'iPad.
- Cadence sur l'iPad à 0,7 de définition, `main` → sans MSAA : Azara 50 → 60 ms, Ezrat Nashim 72 → 75 ms. À la définition 1 : 81 → 90 et 110 → 114.

### Pierre et marbre en `sobre`

- `plates` (`qualite.js`) : la pierre, le dallage et le marbre d'Hérode lisent leur photo de 512 en une prise, sur l'axe que la face regarde, sans relief ; elle remplace la moucheture calculée. `Roche_eraflee` ne compile plus sa variante, qui n'y dessinait rien. 21 gros nuanceurs, contre 23 sur `main`.
- iPad de 6e génération, sans → avec, à 0,7 puis à la définition 1 : Ezrat Nashim 79 → 71 et 126 → 110 ms ; Azara 54 à 61 → 60 à 63 et 92 à 95 → 97 à 99 ; Oulam 68 à 74 → 76 à 86 et 116 à 123 → 135 à 140. Aucune perte de contexte, 2,6 Mo de plus, premier chargement pas plus long.
- `minimale` et `basse` inchangés à l'image dans Chromium.

### Définition de `sobre` : plancher à 0,7 et image posée

- L'iPad de 6e génération tournait à 0,55 : 563 × 384 pixels étirés sur 2048 × 1396. Le régulateur y descendait pour 30 images par seconde qu'il n'atteint à aucun palier ; `echelles` s'arrête à 0,7.
- `repos.js` : l'œil, la lampe et l'exposition immobiles depuis 0,5 s, une seule image à la définition 2 remplace la boucle jusqu'au prochain mouvement. Le feu, la fumée et l'eau s'y figent ; `sobre` n'a pas de figurants. Sous un toit, elle attend que l'œil s'adapte.
- Coût d'une image sur cet iPad, à 1 / 1,5 / 2 : Azara 113 / 216 / 372 ms, Heikhal 120 / 239 / 423, Oulam 144 / 339 / 671. Environ 86 Mo de plus à 2.
- Vérifié sur l'iPad : image posée 0,8 à 1,1 s après un saut, trame la plus longue à la pose 99 à 300 ms, première image en repartant 80 à 119 ms. 25 arrêts et départs de suite sans perte de contexte, 346 Mo à l'arrêt contre 253 au chargement. En marche à 0,7 : Azara 63 ms, Oulam 82.
- `__repos(false)` coupe l'image posée : sans lui, `__rythme` à l'arrêt compte des images qui ne se tracent pas, et `parcourir.py` avec.

### Définition au repos sur téléphone : `haute` et `basse`

- En `haute`, un iPhone plafonnait à 1,5 pixel par point sur un écran qui en a 3 ; en `basse`, à 2 au mieux. Seul `sobre` avait une image posée.
- À l'arrêt depuis 0,5 s, un appareil tactile passe à 3 pixels par point, et descend à 2,5 puis 2 s'il n'y tient pas 30 images. La boucle continue : les figurants, le feu et la fumée ne se figent pas. Bureau, `minimale` et `sobre` inchangés.
- Deux prises d'anticrénelage au repos : sans elles, les joints verticaux du Heikhal se lisaient en pointillé noir. Mémoire estimée en `haute` dans l'Azara, simulateur : environ 1 131 Mo en marche, puis 1 224 au repos sans prise, 1 283 à deux, 1 368 à quatre.
- Première version en ligne : la page tombait sur un vrai iPhone. Les cartes de lumière de `haute`, brutes, y prenaient 370 Mo ; encodées en ASTC sur tactile, comme en `basse`, l'Azara passe de 1 131 à 931 Mo en marche et de 1 283 à 1 083 au repos. 20 arrêts et départs sous `?budget=1100` sans perte de contexte.
- Non vérifié : que la mémoire était bien la cause de la chute, et le rythme d'un vrai iPhone à 3.

## Le ciel, l'ombre, la journée et le sommet (27 décembre 2026)

Scène reconstruite et toutes les cartes recuites : 107 (98 avant), 40 min, aucune erreur de mémoire graphique. Lumière du sol et des figurants du tamid refaites ; ceux des autres services gardent la leur, l'écart mesuré sur les figurants qui n'ont pas bougé étant de 0 à 5 %.

- **Ciel** : `modele/beit_hamikdash_atmosphere.py` écrit une table par hauteur de soleil (`atmosphere.bin`), `visite/atmosphere.js` la lit. Aube bleue et dure, brume brune à 17 h 30 : remplacées par le ciel calculé.
- **Lumière d'une cour** : ce qu'elle reçoit du ciel ne compte plus la bande du couchant, que ses murs cachent (`FAITE_DES_MURS`). La carte cuite se teint moitié du ciel, moitié du soleil renvoyé, et perd ce dernier sous 14° de hauteur. Avant, l'ombre de 6 h 14 sortait orange.
- **Œil dehors** : il s'ouvre d'un demi-diaphragme au plus quand la cour est à l'ombre (`CLE_DEHORS`). Luminance mesurée au Doukhan à 8 h : 0,18 contre 0,52 devant la façade.
- **Feu de l'autel** : il s'efface quand le crépuscule civil le couvre. Ses ombres prennent seize prises sur un disque, chacune comparée au plan de la face ; three en prenait neuf dans un demi-texel. Le filet de lumière au pied de l'autel venait de faces arrière seules dans la carte d'ombre : la chaux y projette ses deux faces.
- **Fumée** : seuil des volutes élargi de 0,35 à 0,80, densité de 1,1 à 1,5.
- **Marbres** : une teinte par pierre, vert et bleu rapprochés du blanc : essayé, puis retiré à la demande. La façade garde sa houle et ses couleurs.
- **Troisième personne** : plus de bouton ni de touche V. Le cohen marche devant dès qu'il y a la place ; la vue rentre dans ses yeux à l'étroit, au bâtiment, aux stations et hors du Har HaBayit.
- **Repos** : l'image fine se fond en 0,5 s ; elle arrivait en une image. Finesse mesurée (laplacien moyen) : 10,8 → 14,7 d'un coup avant, 10,1 → 13,7 en rampe après.
- **Journée** : 24 h en 28 min, vingt services, sept chemins de cohanim. Clarté d'une même vue relevée tous les dixièmes d'heure : pas de saut. Chemins : pas d'obstacle à 35 cm, pas de marche de plus de 35 cm, de 0,7 à 1,3 m/s.
- **Temps d'image** pendant que l'heure passe (haute, densité 2, un Blender tournant à côté) : médiane 16 à 20 ms, comme à l'heure arrêtée.
- **Sommet** : voir la fiche, §8a.
- **Blockout** : `_sol_bati` (`modele/blockout/pays/ville.py`) lançait un rayon par angle de maison sur toute la scène. Un seul arbre de triangles le remplace : 36 s au lieu d'une vingtaine de minutes, les 171 tuiles de la ville identiques au sommet près.

### Seconde passe : soixante-dix-huit lieux regardés un à un

- **Couleur de l'œil** : il s'accoutumait à la clarté, pas à la teinte ; les chambres à lampes restaient orange ou olive. `adaptation.js` lit aussi le rouge et le bleu de l'image et en rend 55 %. Chroma de la pierre au soleil : 15. Lishkat HaGazit : 23,5 → 14.
- **Taches arc-en-ciel** des chambres sombres : le WebP à perte partage sa couleur entre pixels voisins, et une île sombre prend celle d'une île claire. Cartes rangées en racine, et sans perte pour les salles. Le premier choix ne protégeait que les cartes des meubles ; les murs de ces salles sont dans celles de l'Azara, de l'Ezrat Nashim et du sol du Har HaBayit (`SALLES_ET_LEURS_MURS`, `beit_hamikdash_occlusion.py`). Écart de teinte dans le sombre contre la lumière brute de Cycles : 0,22 à 0,29 → 0,03. Poids : 3,4 Mo de plus pour quarante-cinq cartes ; `visite/lumiere/` passe en tout de 10,1 à 15,9 Mo. Le tout sans perte en aurait coûté 9 de plus.
- **Lieux noirs** : les ta'im, la mesiba, la fosse des Shitin et l'aliya n'avaient pas de lampe, ou celle d'un autre lieu. La vue de l'aliya déposait à la cote 46, dans le vide du beit dilfa, au lieu de 51 ; les autres vues ont été sondées au rayon, aucune autre n'est fausse.
- **Nuit** : la pierre ne renvoyait rien du feu de l'autel, et tout ce qu'il n'éclairait pas de face était noir. `retourDuFeu` (`matieres.js`) l'ajoute à la lumière cuite des cours, pas au sanctuaire.
- **Beit HaMoked** : les foyers passent de 16 à 5 candelas. Sa carte est recuite.
- **Ronds** : un cercle ne s'écarte plus de plus de 2,5 mm du vrai (`_pans`, `volumes.py`) ; huit pans et moins restent voulus. Scène : 1,85 → 1,94 million de faces.
- **Objets refaits** : chaudron des nazirs posé sur deux barres, tas de sel au talus du sel, billots ronds, literie molle, couvre-joint de la porte Tadi.
- **Petites pièces sans carte** (niche de Bilga, tablettes, tables de l'Oulam, cendres et sel de l'autel) : blanches ou noires dans la pénombre. Elles ont maintenant leur carte.
- **Rejoués** : les neuf parcours, station par station, page vivante ; les profils basse, minimale et sobre sur six vues, puis de nuit après la cuisson.
- **Deux Cycles à la fois** saturent la mémoire graphique : Metal écrit « Insufficient Memory » et la carte sort noire, code de sortie 0. Quatre Léviim y sont passés ; refaits seuls. `beit_hamikdash_sondes.py` prend maintenant le verrou de cuisson, et donne une carte partagée à toutes les troupes qui la montrent.
- **Billot de la Lishkat HaEtzim** : une facette d'écorce trop fine pour la carte lisait sa lumière sous le billot, donc du noir. Vingt texels éclairés à la main dans `lishkat_haetzim.webp` ; dans `volumes.py`, le billot n'a plus de dessous, et la prochaine reconstruction s'en passera. La scène et la visite actuelles l'ont encore.
- **Bande tachetée au bas des murs du Beit HaTevila** : là avant, là encore. Elle demande une carte de l'Ezrat Nashim plus fine.
- **Refaits après la cuisson** : `lumiere_du_sol.json`, `figures_tamid.json` et ses cartes, `niveaux.bin`, `visibilite.json` (485 tuiles d'architecture, 96 de mobilier) et `visibilite_ville.json`. Voilé à tort : 11 tuiles sur 194 061, de 400 points au hasard.
- **Parcours** : les neuf rejoués, 70 stations photographiées.
- **Écart à Cycles**, version commitée puis recuite, même référence, huit cadrages : 9,6 → 9,7 en moyenne, inchangé. Kiyor 6,4 → 7,5 : un cohen s'y lave maintenant, que Cycles n'a pas. Azara nord 9,6 → 8,7. Dossiers `recuisson_avant` et `recuisson_apres`.
- **Poids** au profil basse, 25 s après l'ouverture : 82 → 109 Mo, dont 18,4 pour `figures_tamid.glb`, que la journée charge pour chaque visiteur.
- **Safari, iPhone 17 simulé** : aucune erreur ni contexte perdu, 17 à 24 ms par image comme avant ; mémoire GPU 600 → 646 Mo, WebContent 645 → 714 Mo. Pas de vrai téléphone.
- **Un seul jeu de nuanceurs pour le jour et la nuit** (`ombres.js`). Sur un vrai iPhone, le curseur poussé vers 22 h figeait l'image 7,8 s : la nuit ajoute douze lampes, three les déroule une à une, et chaque matière demandait un second nuanceur. Les lampes du soir sont maintenant dans une boucle à bornes fixes, arrêtée à la dernière allumée ; la Menora, l'Arche et les braises restent déroulées. Plus rien à préparer d'avance : 239 → 140 nuanceurs au téléphone, 261 → 152 sur ordinateur, `changement_de_lampes.js` ne sert plus.
- **Essayé et écarté** : passer par une liste des lampes allumées, 25 à 65 % de plus par image au téléphone ; tout en boucle, jusqu'à 7 % le jour ; toutes les lampes à ombre déroulées, 3 s de plus à l'ouverture d'un ordinateur.
- **Changer d'heure par étapes** (`eclairage.rejoindre`). Le reflet du ciel, puis la carte lointaine en quatre bandes tracées dans une seconde carte, un pas par image ; tout sert ensemble au dernier. Le vrai iPhone tombait à 4-5 images par seconde sous le curseur.
- **Mesuré, deux versions à tour de rôle** : par image, −6 à +4 % le jour et −3 à −14 % la nuit. Safari simulé, visite chargée : 80 ms au pire en changeant d'heure, contre 190 à 230, et la nuit en moins de 0,3 s au lieu de 20. Ouverture à froid : 5,4 s des deux côtés dans Safari, 12,4 → 13,3 s sur ordinateur. Images identiques à quatre heures et cinq vues, hors fumée et flammes. Pas encore de vrai téléphone.
- **Corrigé au passage** : la nuit de Sim'hat Beit HaShoéva, atteinte depuis une autre heure du soir, gardait au sol l'ombre des candélabres sous leurs propres lampes.

### Charger la ville et les figurants sans à-coups (28 décembre 2026)

- **Ce qui figeait.** Au téléphone, visite ouverte : le premier tracé de chaque matière (0,1 à 0,2 s, Metal la prépare à ce moment-là), les boîtes des figurants calculées sommet par sommet (0,8 s d'un bloc pour la grande troupe), leurs soixante images décodées ensemble (240 Mo), la ville maillée par tranches enchaînées.
- **Un contexte à part n'y peut rien.** Safari sert tous ses contextes WebGL d'une seule file : tracer d'avance dans un second contexte, ou dans un ouvrier, retient l'affichage pareil (8 blocages pour 8 programmes dans les trois cas). Alléger les nuanceurs non plus : vidés de toute lumière, il reste 50 ms par matière. Restait à choisir le moment.
- **Le moment** (`accalmie.js`, `coulisses.js`). Une matière entre quand l'image se pose, au plus tard après 0,9 s si elle manque sous les yeux, 4 s sinon. Elles se lient par six, puis se tracent une à une ; tracer pendant que d'autres se lient coûtait jusqu'à 1,3 s, la file de Metal les faisant passer avant.
- **Le partage** (`fil.js`). Ville, arbres, lointain et figurants se partagent 6 ms par image. Les images se décodent dans un ouvrier, une à une, déjà réduites (`decodeur.js`). La boîte d'un figurant se lit sur 600 sommets par maille : 5 cm d'écart au plus.
- **Mesuré à tour de rôle, Safari simulé, nuanceurs jamais vus.** En marche, sur 42 s : 34 et 38 images de plus de 0,1 s avant, 7 et 7 après ; 3,7 s perdues, puis 0,75. Aux pauses, l'inverse (11 et 19, puis 26 et 36) : c'est là qu'on les range. Pendant l'arrivée de la ville et de la grande troupe, un passage chacun : 0,37 s au pire, puis 0,20. Décor complet à 44 s, puis 48.
- **Sans bouger**, rien ne change en nombre : 47 images longues des deux côtés dans Chromium bridé quatre fois, 0,77 s au pire puis 0,31.
- **Pas vérifié** : un vrai téléphone, et la mémoire qu'il y gagne.

### Les deux gels que le téléphone a nommés (28 décembre 2026)

- **Relevé sur l'iPhone**, 71 s de visite, 42 gels, 9,2 s : 17 pour des arbres de collision (4,9 s, 0,78 au pire), 17 au changement d'heure (3 s, 0,38 au pire), 8 pour des matières et des figurants (1,3 s).
- **Les arbres** (`collisions.js`). Construire celui d'une pièce entière coûte 3 ms par millier de triangles, et les chaînes de l'Oulam en ont 222 000. Il ne se construit plus que des lots de 500 triangles, là où un rayon passe. 260 rayons contre 501 maillages : aucun écart de réponse.
- **L'heure.** Ce n'était pas la lumière, mais les cohanim qu'elle fait venir : la sphère de chaque corps calculée os par os au premier tracé, puis le relevé du sol sous leur chemin, qui construisait des arbres entiers. La sphère vient du fichier (`corps_en_mouvement.js`), les corps s'habillent et le sol se relève au fil des images (`fil.js`).
- **Un piège.** La parokhet et les sculptures des murs sont recoupées à l'ouverture. Sans les retrier, 12 tuiles sur 485 ne se reconnaissaient plus, `visibilite.js` ne voilait plus rien, et la cadence tombait de moitié.
- **Mesuré dans Chromium bridé dix-huit fois**, deux passages à tour de rôle. Changement d'heure : 10 et 9 images de plus de 0,2 s, puis aucune ; 0,6 s au pire, puis 0,19. En marche : 19 et 16 gels, puis 10 et 13 ; 0,49 s au pire, puis 0,26. Ouverture : 21,2 s, puis 19,3 à 19,6. Tout chargé, la cadence ne change pas.
- **Sur l'iPhone ensuite**, qualité légère, 113 s, ville comprise : plus aucun gel d'arbre de collision (17 avant), 38 gels et 5,2 s en tout (42 et 9,2 s en 71 s avant), 0,46 s au pire. Ouverture à 9,3 s au lieu de 13.

### L'heure retenue par le chargement (28 décembre 2026)

- **Vu sur l'iPhone en qualité élevée** : aucun personnage ne bougeait. Leurs gestes suivent l'heure, et l'heure attendait la fin de tout le chargement : 107 s pour le décor, puis la ville. Elle passe maintenant dès le voile levé ; seules les sondes de reflet attendent encore la dernière matière. À 12 h 19 pendant le chargement, 2 corps sur 9 bougeaient, puis 9.
- **Coût** dans Chromium bridé, un passage chacun : 14 gels puis 16 en légère, 5 et 5 en élevée.
- **Après un changement de qualité**, l'horloge repartait à 8 h 07 ; elle reprend l'heure quittée.
- **Services voisins** : deux flèches dans la fenêtre de l'heure. L'heure arrêtée, elles montrent quand même qui sert.
- **Reste, en élevée** : 116 gels et 27 s en 120 s, dont 66 premiers tracés de matière (16 s) et 9 images où la mémoire monte de plus de 40 Mo d'un coup (4,3 s, 2,2 au pire).
- **Pas vérifié** : ces changements sur l'iPhone.

### Les arrêts de la qualité élevée (28 décembre 2026)

- **Au premier arrêt**, le miroir du dallage s'allumait et toutes ses matières se préparaient dans la même image : 2,2 s de gel sur l'iPhone. Elles se préparent maintenant une à une, et le miroir s'allume ensuite.
- **En marchant**, une matière cachée n'attendait que 0,9 s avant d'entrer, pour ne pas laisser de trou. Une doublure tient sa place (`doublures.js`) : la matière attend un arrêt, 8 s au plus si elle se voit, 20 s sinon.
- **À froid dans Safari simulé**, la marche et les pauses de l'iPhone rejouées 40 s, sans Blender à côté, un passage chacun :

| | Avant | Après |
|---|---|---|
| Pire gel | 1 636 ms | 213 ms |
| Images de plus de 250 ms | 4 | 0 |
| Images de plus de 100 ms en marche | 6 | 1 |
| Temps gelé, en tout | 7,3 s | 5,7 s |

- **Sur 108 s**, un passage chacun, un export Blender a pu gêner l'un ou l'autre : 21,0 puis 15,1 s de gel, 2,2 puis 0,5 s au pire. La dernière matière entre au même moment (96,6 et 96,5 s), donc la ville aussi.
- **Inchangé** : l'image une fois tout entré (de 0,5 à 2,2 % d'écart moyen, dix vues de jour et de nuit), les tuiles cachées, le rythme (49 et 50 images par seconde en élevée, 38 et 40 en légère), le changement d'heure.
- **Reste** : le premier tracé de chaque matière, 100 à 220 ms, une à la fois et le plus souvent à l'arrêt.
- **Pas vérifié** : l'iPhone réel.

### Le Heikhal qui se finissait trop tard (28 décembre 2026)

- **Mesuré sur l'iPhone en élevée**, avec les doublures : 77 gels et 8,8 s en 76 s (avant : 116 et 26,9 s en 100 s), 372 ms au pire (avant 2 190). Il calculait 1,6 fois plus lentement que la fois d'avant : la même boucle prenait 9 ms au lieu de 5 à 7. Les 18 images par seconde de cette visite ne se comparent donc pas aux 22 de la précédente.
- **Vu par l'utilisateur** : ombres et textures du Heikhal longues à venir. Trois causes. La salle que l'or reflète, qui fait ses ombres, n'était prise qu'après la dernière matière du Temple : pas encore à 76 s. Les doublures, liées après les figurants, arrivaient en 22 s. Chaque matière pouvait ensuite attendre huit secondes.
- **Corrigé** : les sondes se prennent sur les doublures, qui gardent gravure et reflet ; les doublures passent avant les figurants ; l'attente suit ce que coûte un tracé ; ce qui tient le plus de place à l'écran entre d'abord, et la file se refait quand le visiteur a marché.
- **À froid dans Safari simulé**, entrée dans la salle à la sixième seconde, un passage chacun :

| | Avant | Après |
|---|---|---|
| Reflet de la salle | pas encore à 45 s | 5,7 s |
| Parokhet | 35 s passées | dès l'entrée |
| Image encore en doublure ou vide, à 15 s | 50 % | 3 % |

- **Coût** : en élevée, 5,6 puis 5,9 s de gel sur 40 s de promenade rejouée ; en légère, dans la salle, 2,5 puis 4,4 s sur 26 s, la première prise des sondes tombant maintenant au début (440 ms au pire).
- **Pas vérifié** : ces changements sur l'iPhone réel.

### Le cohen dans un Temple à trous (28 décembre 2026)

- **Vu sur l'iPhone en élevée** : un personnage paraissait avant que le Temple soit entier. Le voile levé, les doublures ont mis 26 s à venir : 18 s de liaison, puis 7 s avant leurs premiers tracés. Portes, chandeliers et chapiteaux manquaient jusque-là.
- **Cause** : les 443 doublures se préparaient une à une, à raison d'une petite tranche par image. Sans JIT et à 15 images par seconde, cela dure ; le simulateur, lui, a le JIT et allait six fois plus vite.
- **Corrigé** : elles se préparent sous le voile, une par programme (16 tracés au lieu de 443 liaisons). Le Temple est entier à la première image. Moins de vraies matières attendent l'ouverture, puisque leur doublure les couvre.
- **Rattrapé** : trois calculs de l'ouverture passent par une table de nombres au lieu d'un objet par sommet, résultat identique au bit près.
- **Ouverture**, Chromium sans compilateur JavaScript, réglé sur la boucle de l'iPhone (10 ms) : 10,1 puis 9,6 s ; les trous duraient 8,1 s après le voile, il n'y en a plus. À froid dans Safari simulé, une toute première visite passe de 5,9 à 9,1 s : les programmes des doublures s'y ajoutent à ceux du premier regard.
- **Rythme** sans JIT : 16,8 ms de JavaScript par image avant comme après les doublures.
- **Vérifié ensuite sur l'iPhone** : toutes les doublures tracées 0,3 s après l'ouverture ; 14 % du temps gelé au lieu de 20. À l'arrêt, 15,5 images par seconde contre 18 en marche, en mode économie d'énergie : l'utilisateur garde cette finition.

### L'or terni après une perte de contexte (29 décembre 2026)

- **Vu** par la session des avodot : le contexte WebGL rendu, l'or de l'Oulam et du Beit HaMoked perdait ses reflets.
- **Cause 1** : `refleterDUnCoup` prenait les sondes avant que les ombres du soleil soient retracées ; les cours y étaient à l'ombre, 2 à 4 fois trop sombres. L'ouverture d'un ordinateur avait le même défaut jusqu'au premier relevé de l'heure.
- **Cause 2** : three recrée `renderer.shadowMap` au retour du contexte, et les trois greffes de la visite s'y perdaient. Ce qui est voilé à l'œil manquait alors aux ombres, au miroir et aux sondes : sans son toit, le plafond du Heikhal passait de 9 à 43 de clarté.
- **Corrigé** : les ombres d'abord ; et `passe_des_ombres.js` repose les greffes.
- **Mesuré**, écart moyen à l'image d'avant la perte : 8,9 → 1,4 après la perte, 8,2 → 1,4 au relevé suivant ; deux relevés sans perte diffèrent déjà de 1,4. Au doigt, élevée et légère : 0,8 à 1,6.
- **Trouvé en contrôlant** : un contexte retiré au milieu d'un tracé faisait jeter three, dont la boucle ne repart pas d'une image qui jette. Le contexte rendu, plus une image ne se traçait et le chargement ne finissait jamais. Forcé en élevée, au doigt et à la souris : 0 image par seconde avant, 117 et 65 après, chargement fini. La boucle tient bon (`malgreUnePerte`, `pannes.js`), et `chaine.js` n'interroge plus les programmes du contexte perdu.
- **Reste** : au profil minimale d'un ordinateur, l'or de l'Oulam est un peu trop vif de l'ouverture au premier relevé (écart 6, contre 11 avant).
- **Pas vérifié** : une vraie perte de contexte sur l'iPhone.

### Les corps passés au crible (29 décembre 2026)

- **Demandé** : traquer tout ce qui n'est pas naturel dans les personnages, en commençant par la course du cohen du visiteur. Regardé image par image, relu trois fois par ChatGPT, et compté : pieds qui glissent, mains loin de ce qu'elles tiennent, bras vrillés, peau étirée, vitesse des mains et des têtes, sur les 364 corps animés.
- **Vu, puis corrigé**, pour ceux que le visiteur croise sans cesse :
  - la course laissait la robe se froisser de 24 cm sur le mollet levé et le mettait à nu : elle s'y couche, 2 cm ;
  - sous la robe, la jambe nue ; les cohanim portent maintenant les mikhnasayim jusqu'au genou (Rambam Kelei HaMikdash 8:18).
- **Dans les services** :
  - accroupi, genoux et coudes traversaient la robe ou se croisaient : les genoux s'ouvrent, le coude cherche sa place hors des cuisses, le corps ne se baisse que de ce qu'il faut à la main ;
  - les pieds restent plantés tant qu'ils portent, d'un geste au suivant ;
  - bras levé, l'épaule ne bougeait pas, et il semblait partir de la poitrine : la clavicule monte avec lui (birkat cohanim, prosternés, roue de la Moukhni, soudarin du segan).
- **Dans les fêtes et la foule** :
  - à la she'hita du tamid, les mains restaient à 17 cm au-dessus de la coupe, des pattes et de la tête de l'agneau, et à 7 à celle du pessa'h : elles y sont ;
  - le nazir tendait un bras raide vers un feu à 1,25 m ; il s'approche et passe la main par-dessus le mur du foyer ;
  - les deux qui dépouillent avaient les mains dans la bête, et l'un la manquait de 28 cm : elles sont sur la peau (son ventre sort de 24 cm du crochet, pas de 13) ;
  - les assis avaient les chevilles l'une dans l'autre, ceux de la marche basse les genoux aux coudes, et le roi se tenait au bord de son siège ;
  - les prosternés avaient le bras vrillé de 112° dans l'épaule, qui s'y pinçait : les bras s'ouvrent, l'épaule est pleine ;
  - les torches de la Shoeva tournaient à 1 700° par seconde au poignet : 260 ; la main qui asperge le metzora allait à 8,7 m/s : 1.
- **Reste** : les musiciens et le cohen gadol sont d'un seul bloc avec ce qu'ils tiennent ; seuls leur buste, leur tête et leur bras vivent, pas leurs doigts.
- **Mesuré** après coup : 364 corps, aucun pied ne glisse en marchant, aucune tête ni main brusque, aucune faute relevée sur les 27 avodot. La robe coûte 0,01 ms de plus par corps et par image, 0,1 sans JIT.
- **Vérifié** dans la visite : tous les services à quatre moments en moyenne ; l'ouverture en haute, basse et minimale, et quatre visites au doigt : aucune erreur.
- **Pas vérifié** : l'iPhone réel ; les ombres des robes à deux faces.

## Écart à Cycles (ΔE moyen)

| Vue | Départ | Fin de l'étape 5 | Consolidation |
|---|---|---|---|
| Kiyor | 13,1 | 10,9 | 11,2 |
| Façade de l'Oulam | 11,5 | 11,1 | 11,2 |
| Entrée du Heikhal | 19,0 | 18,5 | 18,5 |
| Cour à l'ombre | 21,0 | 18,4 | 18,5 |
| Mur de meleke à 1 m | 16,3 | 12,2 | 12,2 |

Dossiers : `render/realisme/depart/`, `etape5b/`, puis `consolidation/`. `render/` n'est pas versionné.

## Fichiers

- **Nouveaux** :
  - modèle : `appareil.py`, `facture_des_metaux.py`, `cotes_du_mizbeach.py`, `sources_de_lumiere.py`, `beit_hamikdash_partage.py`, `beit_hamikdash_reference.py`, `cadrages.json`, `unites.py`, `beit_hamikdash_intersections.py`, `references/` (`references.json`, `telecharger.py`) ;
  - visite : `partage.js` (généré ; remplace `finitions.js`, supprimé) ;
  - outils : `.claude/skills/realisme/` (dont `scintillement.mjs`), `chromium.mjs`.
- **Modifiés** :
  - modèle : `pierre.py`, `matieres.py`, `volumes.py`, `siecles.py`, `oulam.py`, `mizbeach.py`, `parokhot.py`, `tissage.py`, `parametres.py`, `beit_hamikdash_perifa.py`, `beit_hamikdash_occlusion.py`, `beit_hamikdash_visite.py`, `beit_hamikdash_marche.py`, `beit_hamikdash_keruvim.py`, `beit_hamikdash_inspect.py` ;
  - visite : `matieres.js`, `chaine.js`, `qualite.js`, `visite.js`, `ciel.js`, `eclairage.js`, `marche.js`, `nappes.js`, `detail.js` ;
  - skills : `publier` (SKILL.md, `verifier.mjs`), `mobile` (SKILL.md, `sonde.js`), `blender` (SKILL.md), `realisme` (`banc.mjs`, `scintillement.mjs`, SKILL.md), `promo-video` (`capter.mjs`).
- **Regénérés** : `beit_hamikdash.blend`, `perifa.blend`, `temple.glb`, `reperes.json`, cartes `visite/lumiere/*.webp` (69 recuites à la consolidation, bronze et Parokhet ; puis 24 et 14 à la consolidation finale, autour de la Parokhet et du Kiyor), `visibilite.json` (416 tuiles d'architecture, 95 de mobilier), `niveaux.bin`, `plan.json`.

Au commit, mettre ensemble les cartes de lumière et `reperes.json`, comme le demande le skill `cuisson`. Sans les empreintes de `reperes.json`, la prochaine recuisson referait tout.

## Non vérifié

- P2 et photoréalisme : `suivreLeChamp`, la retenue au seuil du Heikhal et `window.__contributions` n'ont été vérifiés qu'au profil haute dans Chromium, et la retenue aussi au profil basse dans Safari simulé ; ni minimale, ni sobre, ni téléphone réel. Les neuf parcours guidés n'ont pas été rejoués après ces changements.
- P0 : aucun panel humain. Le test à l'aveugle est prêt dans l'artefact, pas fait.

- Un vrai téléphone : mémoire jetsam, échelle de rendu atteinte, temps.
- Le scintillement des lettres de la tablette d'Hélène et des joints de l'Oulam, plus fins qu'un pixel.
- Le rendu Blender du film.
- Les sept autres parcours guidés après la consolidation finale (Yom Kippour et Tamid rejoués : 27 stations, 25 marches sans sol perdu ni mur frôlé).
