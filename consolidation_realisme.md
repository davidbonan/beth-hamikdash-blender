# Réalisme — consolidation des étapes 1 à 5

Ce sous-plan complète la [roadmap réalisme](roadmap_realisme.md) et le [journal des étapes 1 à 5](journal_realisme.md). Il reprend les recommandations de la revue du 21 décembre 2026 dans leur ordre d’implémentation.

Traiter d’abord les deux corrections P0. Les points 3 à 8 complètent les validations avant la Parokhet. Le point 9 rejoint l’étape 6 de la roadmap. Le point 10 prépare le travail sur la lumière indirecte.

Pour chaque point, consigner dans le journal les résultats, les fichiers de comparaison et la décision retenue. Conserver les cotes, les accès et les prescriptions de la [fiche technique](fiche_technique_beit_hamikdash.md).

## P0 — Corrections immédiates

### 1. Mesurer un seul rendu par pas

Dans [banc.mjs](.claude/skills/realisme/banc.mjs), le trajet appelle successivement `__cam()` et `__image()`. Les deux déclenchent `dessiner()` dans [visite.js](visite/visite.js). Les temps publiés pour les trajets incluent donc deux rendus et une synchronisation GPU.

- Exposer une fonction qui positionne la caméra sans dessiner. Conserver le comportement de `__cam()` pour ses autres utilisateurs.
- Dans le trajet, positionner la caméra puis appeler `__image(pas)` une seule fois. Distinguer le coût synchronisé par `readPixels` de la fluidité mesurée avec la boucle d’animation normale.
- Refaire les mesures de référence sur les deux trajets. Enregistrer la version du protocole, le navigateur, le profil, le matériel et une empreinte des sources et ressources pour distinguer les états marqués `79ab1fb+modifs`.

- [x] **Validé** quand un compteur confirme un appel à `dessiner()` par pas et que les nouvelles médianes et p95 sont consignées séparément des anciennes. Ne pas diviser les anciens temps par deux.

### 2. Relier la poulie du Kiyor à son axe et guider la corde

Dans [mizbeach.py](modele/blockout/mizbeach.py), le tore laisse environ 6,7 cm de vide radial entre la roue et l’axe. La [vue de la potence](render/realisme/etape5b/potence_du_kiyor.png) montre que la roue reste sans liaison mécanique.

- Ajouter un moyeu traversé par l’axe, puis un disque ou des rayons reliant le moyeu à la jante. Ménager une gorge périphérique et vérifier le dégagement sous la potence.
- Raccorder les deux brins de corde par un arc dans la gorge. Vérifier la tangence côté tambour et côté cuve. Documenter les choix de construction.
- Régénérer les exports et les cartes affectées. Vérifier les vues `potence_du_kiyor`, `pied_du_poteau` et `kiyor`, puis le profil de la poulie.

- [x] **Validé** quand la roue est reliée à l’axe, que la corde suit la gorge sans traverser les chapes et que les parcours et la visibilité restent fonctionnels.

## P1 — Fiabiliser les comparaisons et terminer les essais visuels

### 3. Capturer les figurants à l’instant demandé

Le banc appelle `__temps()` avant les 240 images de stabilisation à 30 images/s. Le mélangeur avance alors de huit secondes supplémentaires.

- Repositionner l’animation après la stabilisation, juste avant le rendu final. Vérifier que les rendus suivants n’avancent plus l’horloge des [figurants](visite/figurants.js).
- [x] **Validé** quand la vue `levi` à trois secondes montre la même pose et les mêmes contacts main–instrument en capture isolée et dans le banc complet.

### 4. Tester l’adaptation lumineuse dans les deux sens

L’exposition reste à 0,68 sur les 361 images de `soleil_ombre_heikhal`. Le Heikhal est volontairement exclu de l’adaptation automatique. Garder ce trajet comme contrôle.

- Ajouter dans [cadrages.json](modele/cadrages.json) un trajet de l’extérieur vers le Beit HaMoked et son retour, avec trois à cinq secondes de pause à chaque extrémité.
- Enregistrer à chaque pas le lieu, la luminance, la fermeture et l’exposition. Vérifier que les extrémités choisies sollicitent effectivement l’adaptation.
- [x] **Validé** quand les courbes montrent une adaptation progressive, une stabilisation à l’intérieur et un retour à l’exposition extérieure sans saut ni oscillation.

### 5. Vérifier le scintillement pendant la marche

- Capturer toutes les images du déplacement latéral au Kiyor dans un passage distinct du chronométrage. Rejouer la séquence à vitesse normale puis au ralenti.
- Examiner les chaînes, le bronze, les joints, les pores du meleke et les arêtes des marches. Ajouter un passage devant les gravures du Heikhal si nécessaire.
- [ ] **Validé** quand les détails restent stables pendant le déplacement. Pour chaque défaut observé, noter le cadrage, le profil et les images concernées, puis rejouer la séquence après correction.

### 6. Vérifier les profils mobiles sur appareil réel

- Rejouer les vues et trajets sur les profils `haute`, `basse`, `minimale` et `sobre` dans Chromium. Vérifier Safari sur simulateur puis au moins un téléphone physique dans son profil automatique.
- Relever modèle, navigateur, résolution, profil effectif, chargement, volume transféré, mémoire estimée et temps de trame. Comparer les versions sur le même appareil dans la même session.
- [ ] **Validé** quand les résultats sur téléphone sont consignés séparément du simulateur, sans perte de contexte ni régression inexpliquée de fluidité ou de lisibilité.

### 7. Constituer des références photographiques de matériaux

- Réunir des photos de meleke scié et piqué, de bronze poli et d’or martelé. Documenter provenance, droits d’usage, échelle et conditions d’éclairage.
- Comparer les surfaces au soleil, à l’ombre et en lumière rasante. Définir des zones de mesure distinctes pour la cuve, la pierre, le bois et le dallage afin qu’une amélioration locale ne masque pas une dégradation ailleurs.
- Tester la rugosité du bronze entre 0,30 et 0,40 face à la valeur actuelle de 0,45. Conserver le réglage qui restitue le mieux les reflets observés sur les photos.
- [x] **Validé** quand chaque famille dispose de références et d’une décision documentée. Utiliser Cycles pour examiner la lumière et le ΔE comme indicateur complémentaire.

### 8. Expérimenter les irrégularités géométriques sur un mur pilote

- Choisir un mur de meleke compatible avec les prescriptions du modèle. Tester séparément de légères variations déterministes de chanfrein, d’affleurement et de planéité. Préserver les cotes, les collisions et l’aspect entretenu.
- Comparer à un mètre, en lumière rasante, depuis la cour et en mouvement. Mesurer le coût en triangles, en poids du GLB et en temps de trame.
- [x] **Validé** quand la comparaison permet de retenir ou d’écarter chaque variation. Limiter l’extension aux effets visibles qui ne créent ni interstices ni scintillement. Garder les autres volées d’escaliers inchangées pendant cet essai.

### 9. Reprendre la roadmap à l’étape 6 — Parokhet

- Suivre le chantier décrit dans la [roadmap](roadmap_realisme.md). Simuler le tombé hors ligne, conserver le passage et le coin relevé, puis faire suivre le motif tissé par les UV du maillage.
- [x] **Validé** quand les plis et les tensions sont crédibles de près et depuis l’entrée du Heikhal, sans glissement du dessin, intersection du tissu ni obstruction du passage.

## P2 — Préparer les travaux d’éclairage

### 10. Poursuivre le partage des paramètres entre Blender et Three.js

- Étendre le [générateur du partage](modele/beit_hamikdash_partage.py) (ancien `beit_hamikdash_finitions.py`) ou créer un module compagnon pour partager la valeur de l’ama, puis les paramètres physiques des lampes, du soleil et du ciel. Garder les corrections propres à chaque moteur explicites.
- Vérifier la parité à valeurs inchangées, puis modifier temporairement un seul paramètre pour contrôler sa propagation dans les deux moteurs. Rétablir la valeur de départ et lancer `python3 modele/beit_hamikdash_partage.py --verifier`.
- Lors de l’étape 8 de la roadmap, isoler les contributions du ciel, des cartes cuites et de l’environnement avant de réduire à nouveau `REBOND_DU_CALCAIRE`.
- [x] **Validé** quand le paramètre testé se propage sans recopie manuelle et que les vues de contrôle restent dans la variabilité mesurée entre deux passages identiques.
