# Réalisme de la visite — ordre d’implémentation

Ce plan complète la [feuille de route de la visite](roadmap.md). Il vise une impression photographique à hauteur d’homme, à l’arrêt et pendant la marche, sur ordinateur et sur téléphone. Le Temple doit rester neuf et entretenu. Les dimensions, les matériaux prescrits et les gestes du service suivent la [fiche technique](fiche_technique_beit_hamikdash.md) et les [règles du projet](README.md#règles-non-négociables).

L’analyse initiale porte sur la visite locale dans Chromium en qualité haute. Les comparaisons avec de nouveaux rendus Cycles, les performances sur téléphone et les animations en mouvement restent à mesurer.

## Ordre recommandé

Commencer par le **Kiyor**. Le même cadrage réunit pierre blanche, marches, métal, bois, chaînes, dallage, soleil et ombre. Garder l’Azara et le Heikhal comme vues de contrôle dès le premier essai pour éviter un réglage qui ne fonctionne qu’au Kiyor.

| Ordre | Priorité | Chantier | Effort estimé | Dépend de |
|---|---|---|---|---|
| 1 | P0 | Constituer les références et mesurer le coût actuel | Moyen | — |
| 2 | P0 | Équilibrer la lumière et le traitement de l’image | Faible | 1 |
| 3 | P1 | Partager les paramètres Blender et Three.js du Kiyor | Moyen | 1 |
| 4 | P1 | Différencier les finitions de la pierre et des métaux | Moyen | 2, 3 |
| 5 | P1 | Détailler les assemblages et les arêtes | Moyen | 4 |
| 6 | P1 | Donner du poids à la Parokhet | Moyen | 1 |
| 7 | P1 | Améliorer un figurant vu de près | Élevé | 2 |
| 8 | P2 | Tester la lumière indirecte directionnelle | Élevé | 4, 5 |
| 9 | P2 | Affiner les reflets de l’or et des foyers | Élevé | 4, 8 évalué |
| 10 | P2 | Harmoniser ciel, atmosphère et heures du jour | Moyen | 8 évalué, 9 |

**P0** établit la référence et corrige les défauts qui affectent toute l’image. **P1** traite les écarts visibles à hauteur d’homme. **P2** regroupe les expériences dont le coût ou le gain dépend du matériel. L’ordre du tableau convient à une seule personne. Les étapes 6 et 7 peuvent avancer indépendamment du travail sur le Kiyor dès que leurs prérequis sont remplis.

## P0 — Mesurer et régler l’image

### 1. Constituer le banc de comparaison — `en cours`

Outillé : dix cadrages et deux trajets dans [cadrages.json](modele/cadrages.json), capturés et mesurés par le skill `realisme` ([banc.mjs](.claude/skills/realisme/banc.mjs)), Kiyor, façade de l’Oulam et entrée du Heikhal rendus dans Cycles par [beit_hamikdash_reference.py](modele/beit_hamikdash_reference.py). Départ consigné dans `render/realisme/depart/` et `depart_iphone/` (non versionnés), révision `79ab1fb` :

| | Chromium, M5 Pro, `haute` | iPhone 17 simulé, `basse` |
|---|---|---|
| voile levé | 2,6 s | 3,4 s |
| transfert avant le voile / en tout | 69,2 / 83,0 Mo | 74,4 / 74,4 Mo |
| mémoire GPU (sonde) | 1 126 Mo | 673 Mo |
| image fixe, 60 rendus | 2,5 à 4,3 ms | 3,4 à 8,3 ms (GPU du Mac, indicatif) |
| trajet latéral au Kiyor, p50 / p95 | 11,4 / 12,4 ms | 13 / 18 ms (indicatif) |
| entrée dans le Heikhal, p50 / p95 | 10,5 / 18,2 ms | 10 / 18 ms (indicatif) |

Écart visite ↔ Cycles (ΔE moyen, blocs de 8 px) : Kiyor 13,1, façade de l’Oulam 11,5, entrée du Heikhal 19,0. La visite est plus claire dehors (L 64,5 contre 57,5 au Kiyor, 73,2 contre 67,7 à la façade). Dans le Heikhal, Cycles est plus chaud et la Menora s’y détache.

Reste : la mesure sur un vrai téléphone, et des photographies de surfaces réelles (meleke, bronze poli, or martelé) pour juger les matières.

- Fixer dix cadrages reproductibles. Commencer par le Kiyor, la façade de l’Oulam et l’entrée du Heikhal. Ajouter une cour à l’ombre, un mur de meleke à un mètre, des marches en lumière rasante, la Menora, la Parokhet, le Beit HaMoked et un Lévi à deux mètres.
- Utiliser `__vue`, `__cam`, `__focale`, `__moment` et `__etat` dans [visite.js](visite/visite.js). Enregistrer position, cible, focale, format, heure, exposition stabilisée, profil et révision Git. Ajouter un court déplacement latéral et une entrée depuis le soleil vers l’ombre.
- Produire les trois premiers cadrages dans Cycles avec la même caméra et les mêmes sources. Comparer les matières à des photographies de surfaces réelles sous un éclairage comparable. Garder les retouches IA comme pistes artistiques.
- Relever le temps de chargement, le volume transféré et les temps de trame médian et au 95e percentile sur un parcours fixe. Identifier les appareils, la résolution et le profil. Distinguer les captures automatisées des mesures sur matériel réel.
- **Terminé quand** les dix vues peuvent être reproduites, les trois comparaisons Cycles sont disponibles et les coûts de départ sont consignés sur ordinateur et sur au moins un téléphone.

### 2. Équilibrer la lumière et le traitement de l’image — `done`

Une retouche à la fois, banc avant/après (`render/realisme/e2_*`, puis `etape2/`) :

| Réglage | Avant → après | Effet mesuré ou vu |
|---|---|---|
| accentuation `uNettete` ([chaine.js](visite/chaine.js)) | 0,5 → 0,25 | chaînes, gravures et contours restent nets ; plus de liseré clair sur les arêtes |
| halo `force` ([qualite.js](visite/qualite.js)) | 0,20 → 0,10 (`haute`), 0,16 → 0,08 (`basse`) | les reliefs d’or de la Menora redeviennent lisibles ; l’entrée du Heikhal brille un peu moins |
| grain `uGrain` | 0,010 → 0,005, essayé | aucune différence visible : gardé à 0,010 |
| `REBOND_DU_CALCAIRE` ([matieres.js](visite/matieres.js)) | moitié du surplus : 1,22 1,26 1,36 (pierre), 1,38 1,40 1,45 (dallage) | mur de meleke L 58,2 → 53,0 (Cycles 44,9), ΔE 16,3 → 12,2 ; Kiyor ΔE 13,1 → 10,8 ; cour à l’ombre ΔE 21,0 → 18,4. Sans rebond, ΔE 8,6 au Kiyor mais l’ombre vire au bleu : la moitié est un compromis avec le réglage de `51c5445` |
| `PLANCHER_DU_CALCAIRE` | isolé, inchangé | 1 à 1,5 L à l’ombre seulement |
| compression des hautes lumières, [adaptation.js](visite/adaptation.js) | inchangées | marches et façade au soleil distinctes, rien d’écrêté ; l’exposition reste à 0,68 en entrant dans le Heikhal, dont la luminance dépasse la clé |

Aucun coût : les écarts de temps de trame (trajets 10–11 ms au départ, 13–14 ms plus tard) se reproduisent avec les réglages d’origine, c’est la machine qui dérive d’une session à l’autre.

- Dans [chaine.js](visite/chaine.js), comparer une modification à la fois. Commencer par réduire de moitié l’accentuation, puis essayer moins de grain et de halo. Vérifier les chaînes, les gravures et les contours pendant la marche.
- Dans [matieres.js](visite/matieres.js), isoler l’effet de `PLANCHER_DU_CALCAIRE` et de `REBOND_DU_CALCAIRE`. Examiner ensuite la compression des hautes lumières et l’adaptation dans [adaptation.js](visite/adaptation.js). Conserver une comparaison à exposition fixe pour distinguer l’effet de chaque réglage.
- **Terminé quand** les pierres au soleil restent distinctes, les reliefs autour de la Menora restent lisibles et les salles vues depuis la cour conservent leur profondeur. Comparer les trois vues avant et après, puis vérifier la transition en marchant.

## P1 — Améliorer ce que le visiteur voit de près

### 3. Partager les paramètres du Kiyor — `done`

Les cotes vivent côté blockout, dans des modules sans `bpy` : [appareil.py](modele/blockout/primitives/appareil.py) (assises, longueurs, joints, dallage, teintes du joint, coulures, bancs du calcaire, table des cinq finitions), [facture_des_metaux.py](modele/blockout/primitives/facture_des_metaux.py) (martelage par métal) et [cotes_du_mizbeach.py](modele/blockout/cotes_du_mizbeach.py) (autel, ma’arakhot et bûchers où la visite pose la suie). [beit_hamikdash_partage.py](modele/beit_hamikdash_partage.py) (ancien `beit_hamikdash_finitions.py`) en écrit [visite/partage.js](visite/partage.js), avec l'ama, le soleil, le ciel et les lampes de [sources_de_lumiere.py](modele/sources_de_lumiere.py) ; l’export (`livrer`) le regénère, `--verifier` dit s’il est à jour (ajouté au skill `publier`). [matieres.js](visite/matieres.js) les interpole dans le GLSL : plus aucune constante recopiée pour ces tables. Les lampes passaient déjà par `reperes.json`.

Vérifié à réglages inchangés : les dix captures du banc ne s’écartent pas plus de l’étape 2 que deux passages du même code entre eux (PSNR 35 à 53 dB, identiques au bruit près) ; le blockout reconstruit donne la même empreinte de maillages que le .blend sauvegardé (16 958 objets). Doubler `JOINT` dans `appareil.py` élargit le joint du mur de meleke dans la visite après génération, puis remis.

Trouvé en chemin : l’export aplati ne gardait des métaux que la rugosité par défaut du Principled, 0,5 pour les dix-sept, alors que Blender les rend de 0,18 (lame) à 0,6 (fer). `metal()` y écrit maintenant sa rugosité (voir étape 4).

- Définir une seule fois les unités, l’échelle des textures, la rugosité, l’intensité du relief et les positions utiles aux effets locaux. Commencer par une pierre et un métal. Générer les données nécessaires aux deux moteurs lors de l’export.
- Conserver les adaptations propres à chaque moteur dans des modules identifiés. Étendre ensuite le principe aux lampes et aux coordonnées des bûchers utilisées pour la suie.
- **Terminé quand** une modification de finition se propage à Blender et à la visite après génération, sans recopier de constante dans le shader. Comparer le résultat à réglages inchangés avant de poursuivre.

### 4. Différencier les finitions — `done`

Pierre : la porosité de la table `FINITIONS` ([appareil.py](modele/blockout/primitives/appareil.py)) s’étale de 0,55 (sciée couchée) à 1,30 (piquée), au lieu de 0,95 à 1,20, et la visite l’applique aussi à la teinte et au lustre des vacuoles de la photo, plus seulement à leur creux. À un mètre, le mur de meleke n’est plus piqué partout de la même façon : les blocs sciés se ferment, les piqués gardent leurs pores ; une face plus fermée est aussi plus lisse. Depuis l’autre côté de la cour (`cour_ombre`), rien ne change, pas de pierre salie.

Métal : [facture_des_metaux.py](modele/blockout/primitives/facture_des_metaux.py) donne à chaque métal son martelage, de 0 (laminé) à 1,3 (`Nehoshet_martele`), qui règle les creux et l’écart de rugosité dans Blender (`metal()`) comme dans la visite (`uMartelage`). Le bronze coulé du Kiyor n’en garde qu’un quart ; l’or reste battu ; les plaques d’or des parois à 0,6. Gravé : les matières `_grave` prennent le martelage de leur métal. L’export garde enfin la rugosité de chaque métal (0,18 à 0,6 au lieu de 0,5) ; sous les sondes, l’or massif tombe à 0,25 et les plaques à 0,33, au lieu de 0,25 pour tous ([visite.js](visite/visite.js)) : les parois du Heikhal se calment derrière la Menora.

Écart Cycles après l’étape (`render/realisme/etape5b`) : Kiyor 10,9, façade 11,1, entrée du Heikhal 18,5 (19,4 après l’étape 2), cour à l’ombre 18,4, mur de meleke 12,2. Traces d’usage : celles du dallage (passage de la cour) restent les seules.

Non vérifié : le scintillement en marchant (le banc ne garde que trois images du trajet latéral) ; des photographies de meleke, de bronze poli et d’or martelé pour juger les matières.

- Dans [les matières Blender](modele/blockout/primitives/matieres.py) et [les shaders de la visite](visite/matieres.js), faire varier le polissage et le sens de taille par bloc. Vérifier la cohérence entre couleur, relief et rugosité. Éviter de renforcer uniformément les pores.
- Traiter séparément métal poli, martelé, gravé et plaques d’or. Tester les variations sur la cuve du Kiyor puis sur une paroi du Heikhal. Réserver les traces d’usage aux zones justifiées.
- **Terminé quand** un déplacement latéral révèle des finitions distinctes, sans répétition évidente, scintillement ni effet de pierre sale. Comparer à un mètre et depuis l’autre côté de la cour.

### 5. Détailler les assemblages — `done`

Trois cadrages de plus dans [cadrages.json](modele/cadrages.json) : `flanc_marches`, `pied_du_poteau`, `potence_du_kiyor`.

- Marche–mur : chaque degré de l’Oulam était un bloc plein jusqu’au sol, six amot de haut pour une de large ; le flanc se lisait en dos de livres serrés, chacun cerné de son biseau. Chaque degré est maintenant une assise d’une demi-ama filant jusqu’au socle ([oulam.py](modele/blockout/bayit/oulam.py)) : même enveloppe, mêmes girons et hauteurs, le flanc se lit en lits.
- Bois–sol : le poteau du mukhni se posait à cru sur le dallage, arrondi par son biseau en piquet ; il s’emboîte dans un dé de pierre de 0,8 ama.
- Bois–métal : les chapes de la poulie flottaient entre deux tiges ; une frette de fer ceinture la potence et un axe tient la poulie ([mizbeach.py](modele/blockout/mizbeach.py)).
- Colonne–sol : les colonnes ont déjà plinthe et base, rien à reprendre.

Coût, mêmes cadrages avant/après : appels de dessin identiques, au plus 3 000 triangles de plus (sur 3,3 millions). Le .blend est reconstruit, la visite exportée avec `--recuire` (90 cartes sur 97, 29 min), `visibilite.json` et `niveaux.bin` regénérés — sans eux, une tuile changée désactive tout le voilage et les appels montent de 30 à 110 %.

Les neuf parcours guidés rejoués par le vérificateur de `publier` : aucun sol perdu, aucun mur traversé ni frôlé.

À faire avant de généraliser : `escalier()` ([ouvrages.py](modele/blockout/primitives/ouvrages.py)) bâtit encore ses degrés pleins jusqu’au sol pour les 22 volées qui l’utilisent.

- Examiner les raccords marche–mur, colonne–sol et bois–métal. Tester de légères variations déterministes des chanfreins, de la planéité et de l’affleurement sur les seules surfaces qui le permettent. Préserver les cotes, les passages et les surfaces réglementées.
- Réserver la géométrie aux détails visibles de profil. Garder les microreliefs dans les textures. Vérifier [l’export de la visite](modele/beit_hamikdash_visite.py), les collisions et les cartes de lumière après modification.
- **Terminé quand** les raccords se lisent à hauteur d’homme, sans interstice, chevauchement ni changement de hauteur de marche. Comparer le coût et la silhouette avant de généraliser.

### 6. Donner du poids à la Parokhet — `fait`

Tout le rideau est simulé en tissu, pendu à ses attaches, et lit le motif là où sa nappe est ([parokhot.py](modele/blockout/bayit/parokhot.py), `modele/beit_hamikdash_perifa.py`).

- Étendre le travail du [coin déjà simulé](modele/blockout/bayit/parokhot.py) au tombé du rideau entier. Simuler hors ligne les tensions des attaches et les plis compatibles avec son épaisseur, sa largeur et son passage. Exporter un maillage statique allégé.
- Faire suivre le dessin tissé par des UV attachés au tissu. Vérifier la continuité avec le coin relevé, le relief des fils et la réponse à la lumière rasante.
- **Terminé quand** le motif épouse les plis sans glisser ni traverser le repli, le passage reste libre et le tissu se distingue d’une paroi depuis l’entrée du Heikhal comme de près.

### 7. Améliorer un figurant proche — Léviim, Shoéva et cohen de la zerika faits

- **Pilote** : le Lévi au kinnor de la visite libre (`leviim_6`), pris en pose d'après photo (`modele/figurants/pris_en_pose.py`), éclairé par la lumière cuite de son lieu (`visite/lumiere_des_figurants.js`), ombre au sol dynamique (`visite/ombre_de_contact.js`), pour toutes les troupes. Validé.
- **Extension** : six autres poses (deux joueurs de kinnor, le nevel, le garde de Nikanor, l'enfant des Léviim, le cohen de la zerika) et le cymbaliste. Les douze Léviim du Doukhan et les deux enfants se les partagent (`visite/doubles.js`) dans le Tamid, les Bikkourim et Pessah, chacun sous la lumière cuite de sa place. Mémoire GPU des personnages, publiée → actuelle : Tamid 297,5 → 268,2 Mo au bureau et 81,5 → 86,2 Mo au profil basse ; visite libre 81,8 → 80,7 et 21,8 → 26,7 Mo. Les autres cohanim restent à faire.
- **Shoéva** : les quinze musiciens des marches reprennent cinq de ces poses, sans nouvelle génération, sous la lumière cuite de leur marche ; leurs talons ne rentrent plus dans la contremarche. Pendant un parcours, la troupe libre cachée rend ses textures au GPU. Personnages, avant → après : 185,5 → 163 Mo au bureau, 59,5 → 52 Mo au profil basse.

- Prendre un Lévi et son instrument comme premier cas. Dans [les figurants Blender](modele/figurants/) et [la visite](visite/figurants.js), traiter d’abord les mains, les appuis, les plis du vêtement et l’éclairage de la peau à l’ombre.
- Vérifier le geste au ralenti, ajouter respiration et transferts de poids discrets. Réutiliser le squelette et les animations entre variantes. Choisir les niveaux de détail selon la taille à l’écran et les mesures sur téléphone.
- **Terminé quand** les mains restent en contact avec l’instrument, les pieds ne glissent pas, le vêtement ne traverse pas le corps et le changement de détail reste discret. Valider une troupe complète avant de décliner les autres rôles.

## P2 — Expérimenter avant de généraliser

### 8. Tester la lumière indirecte directionnelle — `todo`

- Sur une zone du Kiyor, compléter la quantité de lumière cuite par une direction dominante dans [la cuisson Cycles](modele/beit_hamikdash_occlusion.py). La lire dans [matieres.js](visite/matieres.js) à la place de la direction approximée à partir du haut et du regard.
- Comparer les joints, moulures et marches à la référence Cycles en déplaçant la caméra. Mesurer le supplément de mémoire, de transfert et de temps de trame. Tester ensuite la séparation du ciel, des rebonds solaires et des lampes si les écarts selon l’heure le justifient.
- **Décision** — Étendre uniquement si le relief reste plus stable en mouvement et si le gain justifie le coût. Conserver les cartes actuelles sur les profils qui en ont besoin. Documenter aussi une décision d’abandon.

### 9. Affiner les reflets et les foyers — `todo`

- Vérifier les [sondes existantes](visite/sonde.js), leur parallaxe, la rugosité et les intensités avant d’ajouter une passe. Au Beit HaMoked, comparer les variations des braises, de la lumière projetée et de son reflet au sol.
- Si des objets proches manquent encore dans l’or, tester les reflets en espace écran sur les grandes surfaces du profil haute. Revenir aux sondes pour les objets hors champ.
- **Décision** — Conserver l’effet si les reflets restent continus aux bords de l’écran, les gravures lisibles et les foyers crédibles pendant la marche. Écarter la passe si elle introduit des disparitions ou un coût excessif.

### 10. Harmoniser le ciel et les heures du jour — `todo`

- Dans [ciel.js](visite/ciel.js) et [eclairage.js](visite/eclairage.js), accorder le ciel visible, les ombres, la brume, les reflets et les rebonds. Commencer par les moments déjà utilisés dans les parcours. Tester ensuite matin rasant, plein jour, fin d’après-midi, crépuscule et nuit.
- **Terminé quand** la direction des ombres et les reflets concordent avec le ciel, les plans lointains se détachent sans voile laiteux et les lampes conservent une intensité crédible en intérieur.

## Validation avant extension à tout le Temple

- [ ] Comparer les dix cadrages à la référence initiale et au dernier état accepté. Joindre les vues qui justifient le changement et signaler les régressions restantes.
- [ ] Rejouer les déplacements avec les profils `haute`, `basse`, `minimale` et `sobre`. Vérifier sur téléphone les changements qui touchent la mémoire, les shaders ou la géométrie.
- [ ] Comparer les temps de trame, le chargement et le poids des ressources sur le même matériel. Si une amélioration coûte trop cher, la limiter aux profils capables de la soutenir ou conserver le rendu précédent.
- [ ] Vérifier les cotes, les accès, les gestes et les contraintes de mise en scène. Régénérer les exports, cartes de lumière et données de visibilité concernés.
- [ ] Consigner le choix retenu et passer le chantier à `done` ou `backlog` avec sa justification.

## À réexaminer après ces étapes

Conserver Blender et Python pour le modèle paramétrique, Cycles pour les références et les films, Three.js pour la visite publique. Évaluer séparément un mode photo par accumulation à l’arrêt, l’anti-crénelage temporel et une migration progressive des shaders vers WebGPU/TSL. Une réécriture complète du moteur ne conditionne aucun des dix chantiers.
