# Exécution — photoréalisme, éclairage retenu et P1

Suite de [roadmap_photorealisme.md](roadmap_photorealisme.md) après la revue de fin de P0. Le détail des essais, mesures et choix va dans le [journal](journal_realisme.md) ; ce fichier tient l'ordre, les dépendances, les critères et l'état.

Critère commun à chaque étape : la différence se voit en trois secondes sur l'image entière, tient en mouvement, et son gain justifie son coût. Une baisse de ΔE seule ne valide rien. Une case n'est cochée que si son critère est vérifié.

## Phase 1 — Éclairage retenu

### 1. Soleil du matin, 25°, azimut 110° — priorité 1, sans dépendance

- [x] Cartes de 25° (`render/realisme/p0_visite_soleil25/`) vérifiées contre le modèle courant ; réutilisées sans recuisson si les empreintes concordent.
- [x] `SOLEIL` de `sources_de_lumiere.py`, `partage.js`, ciel, sondes, ombres, cartes et Cycles tirés de la même direction.
- [x] L'état à 45° reste rejouable (`render/realisme/p0_visite_soleil45/`, `beit_hamikdash_reference.py --soleil 45`).
- [x] Moments de nuit, d'aube et de fin de nuit vérifiés avec le nouvel astre (`azara_nuit`, `azara_fin_de_nuit`, `azara_avant_l_aube`, `azara_aube`, `facade_nuit`).

**Validation** — `--recuire` ne trouve rien à recuire ; `partage.py --verifier` passe ; captures de jour et de nuit sans régression.

### 2. Corrections de la lumière cuite : D contre E — priorité 1, après 1

- [x] D (chaleur 0, calcaire 0, relevé 0) et E (0,25 / 0,65 / 0,8) capturés sur les vues de contrôle et les zones ajoutées : Har HaBayit, Ezrat Nashim, Azara, Kiyor, marches, Heikhal, Beit HaMoked, Lishkot, portiques, seuils de salles, nuit.
- [x] Personnages vus sous les deux variantes.
- [x] Au plus deux variantes de plus, seulement si un défaut l'exige.
- [x] Variante retenue écrite dans les constantes du moteur (`ciel.js`, `matieres.js`, `qualite.js`), sans appel à `window.__contributions`.

**Validation** — Planche des vues sous A, D, E ; la retenue sans perte de lisibilité à l'ombre ni dans les salles ; quatre profils.

### 3. Scintillement des nouvelles ombres — priorité 1, après 2

- [x] Excès temporel de `approche_oulam` mesuré pour A, D, E et localisé par zone et par cause (ombre qui bouge, recalage, contour, saut de carte d'ombre, spéculaire, joints).
- [x] Correction des causes visibles dans `ombres.js` ou la chaîne, sans flou général ni perte des contacts.
- [x] Vidéo avant/après à vitesse normale et au ralenti.

**Validation** — Excès ramené au niveau de A ou en dessous, sans perte de netteté mesurée sur une image fixe.

### 4. Banc fiable — priorité 1, sans dépendance

- [x] `mesures.json` : direction solaire, intensités, empreintes de `partage.js`, du GLB et des cartes servis, étalonnage, apports dosés, profil et échelle de rendu effectifs.
- [x] Mesures par zone de la façade : marbre au soleil, dessous des ressauts, joints, porche, soubassement, marches, dallage.

**Validation** — Deux bancs servis depuis deux arbres différents donnent deux empreintes, et le diff des deux `mesures.json` nomme ce qui change.

### 5. HDR à soleil égal — priorité 3, après 1, ne retarde rien

- [x] Procédural, panorama clair, panorama du matin, chacun avec le soleil à la hauteur du panorama.

**Validation** — Gain jugé sur l'image entière ; panorama gardé seulement s'il se voit.

## Phase 2 — Personnage de référence (le Lévi au kinnor)

### 6. Cible humaine — priorité 2, après 2

- [x] Analyse du modèle courant (anatomie, topologie, squelette, mains, peau, cheveux, vêtement, contact, animation, lumière).
- [x] Ressources du dépôt et ressources libres compatibles recensées ; aucune dépense, rien de privé envoyé.
- [x] Référence Cycles du personnage avant optimisation (`render/realisme/levi_reference/`).

### 7. Vêtements cousus et simulés — priorité 2, après 6

- [x] Patrons à plat, couture et simulation hors ligne dans Blender ; dimensions et prescriptions gardées (`figurants/couture.py`).
- [ ] Matière : fibre, rugosité, lustre rasant, sens du tissage. *Non fait : la matière `lin()` existante est gardée.*
- [x] Déformation précalculée exportée (squelette), rien de simulé dans le navigateur. *Exportée puis retirée : la tête MakeHuman perd contre la tête générée (journal 6–7).*

### 8. Lumière du personnage — priorité 2, après 6

- [ ] Sondes d'irradiance spatiales ou équivalent ; même personnage au soleil, à l'ombre, en salle. *Référence Cycles faite aux trois lieux ; sondes non faites (journal 8).*

### 9. Mouvement et contacts — priorité 2, après 7

- [ ] Doigts sur les cordes, prise, poignets, appuis, poids, respiration ; contrôle d'intersections étendu au personnage. *Contrôle étendu (groupe `levi`, en échec sur 458 auto-pénétrations de la tunique) ; gestes non retouchés.*

### 10. Niveaux de détail du personnage — priorité 3, après 7

- [ ] Paliers mesurés en triangles selon la taille à l'écran. *Paliers existants (meshopt au chargement, `detail.confierMobiles`) ; non mesurés.*

**Validation phase 2** — Le Lévi gagne visiblement à 2 m et reste juste à distance de visite, au soleil comme à l'ombre ; coût d'une troupe mesuré avant toute généralisation.

## Phase 3 — Géométrie de finition

### 11. Portion de façade détaillée — priorité 3, après 1

- [ ] Trois marches, un pilastre, un mur, une base, une embrasure, quelques assises de marbre ; cotes nominales gardées.
- [ ] Comparaison en lumière rasante à trois distances.

### 12. Niveaux de détail architecturaux — priorité 3, après 11

- [ ] Paliers < 5 m, 5–20 m, au-delà ; silhouettes, ombres, raccords, appels, triangles, poids, mémoire, collisions, stabilité.

## Phase 4 — Heikhal et textiles

### 13. Reflets du Heikhal — priorité 3, après 1

- [ ] Référence Cycles de l'entrée et de la Menora ; deux sondes locales ; ondulations de l'or ; sondes actuelles gardées en témoin.

### 14. Parokhet — priorité 3, sans dépendance

- [ ] Lustre rasant, anisotropie, chaîne et trame, transmission ; simulation et UV gardées. *Lustre essayé, invisible, retiré (journal 14).*

## Contrôles avant livraison

- [x] Blender et GLB cohérents ; `partage.py --verifier` ; cartes et `reperes.json` ; `niveaux.bin` et `visibilite.json`. *Géométrie inchangée : temple.glb, niveaux et visibilité non regénérés.*
- [x] Neuf parcours guidés rejoués ; contrôle d'intersections en échec bloquant (code de sortie) ; collisions et accès. *Un SOL PERDU antérieur (esser_kedushot), identique à HEAD.*
- [x] Profils haute, basse, minimale, sobre ; simulateur d'iPhone ; appareil physique s'il y en a un. *Pas d'appareil physique.*
- [x] Performances et mémoire ; pas de régression visuelle majeure.
