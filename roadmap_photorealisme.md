# Photoréalisme de la visite — l’Oulam vu depuis l’Azara

## Objectif

Obtenir une façade de l’Oulam qui évoque une photographie dès les premières secondes, à hauteur d’homme. Le visiteur doit percevoir la hauteur du bâtiment, la profondeur du porche et la différence entre le marbre, la pierre et le métal, même en regardant l’image en petit.

La revue du 21 décembre 2026 a montré des progrès visibles sur le meleke de près, les marches et les gravures autour de la Menora. La façade de l’Oulam et l’entrée du Heikhal ont peu changé dans leur ensemble. La priorité passe donc à la lumière, au ciel et à la perception de l’échelle.

Ce plan prend temporairement le relais de la [roadmap réalisme](roadmap_realisme.md) et du [plan de consolidation](consolidation_realisme.md). Conserver le modèle paramétrique Blender, la visite Three.js et le banc existant. Poursuivre le suivi dans le [journal](journal_realisme.md).

**Première décision à prendre** — Comparer quatre éclairages de la même façade avant de lancer une recuisson générale ou de retoucher d’autres matériaux. Garder la version actuelle comme témoin pendant toute l’expérience.

## Scène pilote et méthode de comparaison

Le cadrage de référence est `facade_oulam` dans [modele/cadrages.json](modele/cadrages.json). Le fichier fait foi si le cadrage évolue.

| Paramètre | Valeur au début du chantier |
|---|---|
| Position de l’œil, en mètres | `[-8, 1.55, -9]` |
| Cible | `[-40, 14, -1]` |
| Focale | 20 mm sur 24 × 36 |
| Image de comparaison | 1 280 × 800, qualité haute, de jour |
| Vues de contrôle | `marches_rasantes`, `kiyor`, `cour_ombre`, `entree_heikhal` |

1. Refaire une capture témoin dans l’état courant du dépôt. Archiver l’empreinte des fichiers, le profil, le navigateur, le matériel, l’exposition et les réglages de la lumière. Les premières captures du projet servent de repère historique.
2. Garder la caméra, le format et l’exposition fixes pour isoler chaque modification. Rejouer ensuite les variantes retenues avec l’exposition automatique et un court déplacement latéral suivi d’une approche du porche.
3. Produire une planche dès le premier essai. Regarder les images entières, puis leurs miniatures, avant de zoomer sur les détails. Présenter les variantes dans un ordre aléatoire, sans nom de moteur ni indication de version.
4. Montrer chaque image pendant trois secondes. Demander quelle vue paraît la plus photographique, quels éléments donnent l’échelle et ce qui trahit encore la synthèse. Consigner les réponses séparément du jugement de l’auteur.
5. Mesurer ensuite les hautes lumières écrêtées, le contraste local, la stabilité en mouvement et le coût de rendu. Le ΔE avec Cycles aide à localiser les différences. Une baisse du ΔE ne suffit pas à valider une variante.

Respecter la [fiche technique](fiche_technique_beit_hamikdash.md) et les [règles du projet](README.md#règles-non-négociables). Conserver l’aspect neuf et entretenu du Temple, les cotes, les accès et les prescriptions propres aux moments du service. Identifier explicitement les hypothèses artistiques.

## P0 — Obtenir une différence visible sur la façade

### 1. Définir la cible photographique

- [x] Réunir des photographies d’édifices monumentaux en pierre claire sous une lumière comparable. Chercher des vues en contre-plongée avec marches, porche profond, métal et repères d’échelle. Documenter provenance et droits dans [modele/references](modele/references/).
- [x] Sur chaque référence, relever ce qui rend lisibles les assises, les faces en retrait, le dessous des corniches et la transition entre cour et porche.
- [x] Produire une première image Cycles du modèle actuel au cadrage témoin. Identifier les écarts avec les photographies avant de régler le moteur web.

**Livrable** — Une planche réunissant les références, le témoin Three.js et le rendu Cycles, accompagnée de trois défauts visuels prioritaires à corriger.

### 2. Tester la direction du soleil

Commencer dans Cycles sur la scène pilote. Garder les matériaux et la caméra identiques. Utiliser [sources_de_lumiere.py](modele/sources_de_lumiere.py) comme référence et conserver les variantes séparément.

| Variante | Élévation | Effet à examiner |
|---|---:|---|
| Témoin | Direction actuelle, environ 45° | Équilibre actuel entre façade et porche |
| Matin bas | 15° | Ombres longues et séparation des assises |
| Matin avancé | 25° | Relief des marches et profondeur du porche |
| Soleil haut | 60° | Lisibilité du marbre clair et des retraits |

- [x] Comparer les quatre élévations à azimut constant. Pour les deux plus prometteuses, tester un azimut plus latéral.
- [x] Vérifier que les murs de l’Azara ne plongent pas toute la façade dans l’ombre. Contrôler aussi les reflets des métaux et les détails dans les blancs.
- [x] Retenir une ou deux directions et expliquer ce qu’elles améliorent à l’échelle de l’image entière. Un essai avec des rebonds cuits pour une autre direction reste exploratoire.

### 3. Recomposer l’éclairage de la scène pilote

- [x] Dans Cycles, partir du soleil, du ciel, des rebonds calculés et d’une exposition photographique. Obtenir une image cible convaincante avant de chercher à la reproduire dans Three.js.
- [x] Dans la visite, créer une variante réversible. Isoler l’influence de la lumière hémisphérique, de l’appoint directionnel, des cartes précalculées, de l’environnement de réflexion, de l’occlusion et des corrections du calcaire.
- [x] Comparer le rendu de base avec chaque contribution réintroduite séparément. Examiner notamment les ombres trop remplies et le rapport de luminosité entre le marbre, les marches et le fond du porche.
- [ ] Recalculer les cartes nécessaires à la variante retenue sur le périmètre pilote. Vérifier la concordance entre lumière directe, rebonds, ombres et sondes.

**Validation** — Le porche reste profond et lisible, les assises se distinguent sans bandes excessives et les parties éclairées conservent leur matière. Documenter les corrections conservées et leur rôle dans l’image.

### 4. Comparer le ciel procédural à des environnements HDR

- [x] Comparer le ciel actuel à un panorama clair, un ciel légèrement voilé et une ambiance matinale avec une légère brume sèche. Choisir des environnements compatibles avec Jérusalem et documenter leurs licences.
- [x] Aligner le soleil du panorama sur les ombres de la scène. Éviter de compter deux fois le disque solaire dans l’éclairage. Comparer le ciel visible, les zones à l’ombre et les reflets du bronze et de l’or.
- [x] Tester la perte progressive de contraste et de saturation avec la distance. Contrôler la vue depuis le porche pour éviter un voile uniforme sur les premiers plans.

**Décision à la fin de P0** — Comparer à l’aveugle le témoin et la meilleure variante, puis les revoir en mouvement. Si le gain exige un zoom ou une explication technique, reprendre la direction artistique sur l’Oulam. Si le gain est immédiat, valider les vues de contrôle avant d’étendre le réglage. Ne lancer aucune recuisson globale à ce stade.

## P1 — Traiter les éléments qui trahissent encore la synthèse

> État (exécution de décembre 2026, [execution_photorealisme.md](execution_photorealisme.md), [journal](journal_realisme.md)) : soleil du matin et lumière cuite E retenus, ombres calées sur les texels, banc à empreintes. Point 5 : Lévi cousu et référence Cycles faits, non retenus dans la visite (tête). Point 8 : lustre de la Parokhet essayé, sans effet visible. Points 6 et 7 : non engagés.

### 5. Créer un personnage humain de référence

- [ ] Commencer par le Lévi déjà cadré dans le banc. Travailler l’anatomie des mains, le contact avec l’instrument, les appuis, les plis du vêtement et la lumière sur la peau. Respecter les règles de représentation propres à chaque support.
- [ ] Tester respiration, transferts de poids et déformation des manches sur une séquence courte. Comparer une pose identique à deux mètres et à distance de visite.
- [ ] Tester des sondes d’irradiance pour rapprocher l’éclairage indirect du personnage mobile de celui des murs et du sol. Prévoir des niveaux de détail selon la taille à l’écran.

**Validation** — Le personnage donne l’échelle, reste intégré au lieu au soleil et à l’ombre, et garde ses points de contact pendant le geste. Mesurer le coût d’une troupe avant de décliner le modèle.

### 6. Tester une géométrie de finition réelle

- [ ] Limiter l’essai à trois marches, un pilastre, une portion de mur, une base de colonne et une embrasure. Comparer les joints et les arêtes modélisés au relief simulé actuel, notamment de profil et en lumière rasante.
- [ ] Tester comme hypothèse une géométrie détaillée à moins de 5 m, une version simplifiée avec normales précalculées entre 5 et 20 m et le rendu procédural actuel au-delà. Ajuster les transitions selon la taille à l’écran.
- [ ] Contrôler silhouettes, ombres portées, raccords, collisions et stabilité en mouvement. Relever triangles, poids du GLB et temps de trame.

**Validation** — Garder uniquement les détails qui améliorent la lecture depuis un trajet normal sans modifier les dimensions prescrites.

### 7. Donner de la profondeur aux reflets du Heikhal

- [ ] Obtenir une référence Cycles convaincante depuis l’entrée et près de la Menora.
- [ ] Comparer les sondes actuelles à des sondes locales autour de la Menora, de la Table, de l’autel d’or, des portes et de la Parokhet. Commencer par deux zones et vérifier l’interpolation avant d’en ajouter.
- [ ] Tester de légères ondulations des plaques d’or sur plusieurs dizaines de centimètres, indépendamment du martelage fin.

**Validation** — Les reflets restent continus en marchant, les objets se détachent des parois et les gravures restent lisibles. Vérifier aussi la transition d’exposition en entrant depuis l’Oulam.

### 8. Améliorer la réponse lumineuse des textiles

- [ ] Conserver la simulation et les UV corrigés de la Parokhet. Tester séparément le lustre rasant des fibres, l’orientation chaîne–trame et la transmission compatible avec l’épaisseur prescrite.
- [ ] Examiner la tension aux attaches, les ourlets et les lisières justifiés. Vérifier le résultat depuis l’entrée du Heikhal, au pied du pli et en déplacement latéral.

**Validation** — Le rideau évoque une étoffe lourde à distance de visite. Le dessin reste solidaire des plis. Rejouer le contrôle des intersections et le passage de Yom Kippour si la géométrie change.

## P2 — Généraliser et choisir le moteur sur pièces

### 9. Étendre les améliorations validées

- [ ] Étendre un changement à la fois, par famille de matériaux ou par zone. Conserver un témoin et une solution de repli pour chaque profil.
- [ ] Rejouer les dix cadrages d’origine et les trajets du banc. Vérifier les profils haute, basse, minimale et sobre, puis un téléphone physique. Séparer les résultats du simulateur des mesures sur appareil.
- [ ] Comparer le chargement, la mémoire estimée, les temps de trame p50, p95 et p99, les saccades et le scintillement. Vérifier les neuf parcours après régénération des exports, des cartes de lumière, des niveaux et de la visibilité concernés.
- [ ] Archiver les variantes retenues et écartées dans le journal avec les captures, les conditions d’essai, les limites et le coût constaté.

### 10. Évaluer un prototype Unreal Engine 5 si nécessaire

- [ ] Si la meilleure version web reste nettement en retrait de la cible Cycles et qu’une expérience haut de gamme sur ordinateur est envisagée, importer uniquement la scène pilote dans Unreal Engine 5.
- [ ] Reprendre les mêmes cotes, la même caméra, la même lumière et les mêmes matériaux de départ. Comparer à l’aveugle la qualité visuelle, puis mesurer fluidité, coût de production et contraintes de diffusion.

**Décision finale** — Conserver Blender et Python comme source architecturale. Décider sur les résultats si une version haut de gamme distincte mérite son coût. La visite publique doit rester accessible depuis le navigateur.
