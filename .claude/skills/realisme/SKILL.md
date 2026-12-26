---
name: realisme
description: Banc de comparaison du réalisme de la visite 3D (roadmap_realisme.md) — cadrages fixes et trajets capturés et mesurés dans la visite (Chromium GPU ou iPhone simulé), puis rendus dans Cycles avec la même caméra et les mêmes sources, avec l'écart Lab entre les deux. À utiliser avant et après toute retouche de lumière, de matière, de traitement d'image ou de géométrie qui vise le réalisme — « refais le banc », « compare à Cycles », « mesure avant/après », « est-ce que ça régresse sur le Kiyor », « temps d'image sur le parcours fixe », « étape N de la roadmap réalisme ».
---

# Banc du réalisme

`modele/cadrages.json` est la source : cadrages et trajets en mètres, repère de la visite. Un cadrage marqué `cycles` a sa référence Cycles.

```bash
d=$PWD b=$PWD/.claude/skills/realisme/banc.mjs
python3 .claude/skills/mobile/serveur.py --journal "$TMPDIR/journal.jsonl" &   # sonde injectée : mémoire GPU au rapport
(cd "$TMPDIR" && npm i playwright-core)                                        # une fois ; playwright se résout depuis le dossier courant
(cd "$TMPDIR" && node $b http://127.0.0.1:8791/visite/ $d/render/realisme/<nom>)   # Chromium GPU, profil haute, ~2 min
(cd "$TMPDIR" && node $b http://127.0.0.1:8791/visite/ $d/render/realisme/<nom>_iphone --appareil simulateur --profil basse)   # simulateur démarré, Safari fermé
$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_reference.py -- render/realisme/<nom>   # après le banc, ~2 min
(cd "$TMPDIR" && node $b <url> $d/render/realisme/<nom> --seulement <trajet> --film <trajet>)   # chaque image du trajet, hors chrono
node .claude/skills/realisme/scintillement.mjs render/realisme/<nom>/<trajet>/film   # marche.mp4, ralenti.mp4, carte des cases qui clignotent
$BLENDER -b -P .claude/skills/realisme/mesurer.py -- render/realisme/<a> render/realisme/<b> [--suffixe _cycles]   # clarté par zone → clarte.json
```

| Sortie | Contenu |
|---|---|
| `<id>.png`, `<trajet>/000…png` | captures, interface masquée, exposition stabilisée (240 images à 1/30 s) ; un trajet est capturé au départ, au milieu et à la fin de chaque étape |
| `mesures.json`, `mesures.md` | `servi` : empreintes de `partage.js`, du GLB, de `reperes.json` et des cartes que le serveur a donnés ; par cadrage `lumieres` (soleil, appoint, ciel, calcaire, étalonnage effectifs) ; protocole, révision Git et empreinte des fichiers modifiés, navigateur, machine, GPU, chargement (s, octets), mémoire GPU ; par cadrage exposition, luminance, ms, appels, triangles ; mémoire par poste avec toile et échelle de rendu ; par trajet rendus par pas (1 attendu), coût d'un pas GPU attendu et fluidité dans la boucle du navigateur (p50 / p95 / p99 / max, images au-delà de 8,33 à 100 ms), et lieu, luminance, fermeture, exposition pas à pas |
| `<trajet>/courbes.svg` | exposition, luminance et fermeture le long du trajet : l'adaptation de l'œil |
| `<trajet>/scintillement.png`, `.json` | `scintillement.mjs` : en rouge les cases qui clignotent (pic isolé après recalage), en vert la parallaxe ; comparer deux films par `exces` (niveaux par image au-dessus des voisines ; `excesParImage` situe le saut), pas par le nombre de cases à pics |
| `<id>_cycles.exr`, `_cycles.png` | radiance linéaire ; PNG en PBR Neutral à l'exposition que la visite a prise (lue dans `mesures.json`) |
| `comparaison.json`, `comparaison.html` | Lab moyen et ΔE moyen (blocs de 8 px) visite ↔ Cycles, et par zone (`zones` du cadrage) |
| `clarte.json` | `mesurer.py` : par cadrage et par zone, L* p5 / médiane / p95, part écrêtée, contraste local |

`--seulement id,id` restreint cadrages et trajets ; Blender prend aussi `--seulement` et `--echantillons`.
`--format LxH@densité` : un cadre de téléphone dans Chromium. `--lueurs` : avec l'étalonnage et les lueurs de cinéma, coupés par défaut. `--contributions` : chaque cadrage aussi en `<id>__soleil_seul`, `__sans_<apport>`, `__seul_<apport>`, `__sans_corrections`, à exposition figée (apports de `window.__contributions` dans `visite.js`). `--parts apport=dose,…` : toute la visite avec ces doses, relatives aux valeurs du moteur (1 = inchangé).
Blender : `--soleil hauteur[,azimut]` essaie une autre heure ; `--ciel <panorama.hdr>` remplace le ciel par un panorama de `render/realisme/ciels/` (`modele/references/telecharger.py`), son soleil devenant la lampe. La visite n'en sait rien.

## Lire les chiffres

- `ms` d'un cadrage : 60 rendus enchaînés, GPU attendu. Un pas de trajet compte en plus la marche, l'œil et les ombres. La fluidité plafonne à la cadence de l'écran (8,3 ms à 120 Hz) : elle ne dit que les saccades.
- Protocole 1 (avant `protocole` dans `mesures.json`) : deux rendus par pas, et l'œil figé sur la luminance du cadrage précédent. Ne pas comparer ses temps ni ses expositions au protocole 2.
- Simulateur : mémoire, appels et triangles fiables ; temps non (GPU du Mac). Le vrai temps se lit sur un iPhone — `serveur.py --reseau` et le même banc ne sont pas encore câblés pour un appareil réel.
- Toujours comparer deux dossiers du même appareil et du même profil. Sous 20 % d'écart de temps, ne rien conclure.
- Les temps dérivent d'une session à l'autre (11 → 14 ms, même code) : un avant/après de temps se capture dans la même session. Deux captures du même code diffèrent déjà de 35 à 53 dB de PSNR (fumée, flammes) ; « pixels identiques » veut dire « pas plus loin que ça ».
- La référence Cycles ne connaît que le jour, et prend les matières entières du blockout : un écart peut venir de `matieres.js` autant que de la lumière.
- La visite seule a la fumée de l'autel, le grain et le halo : un ΔE ne descend pas à zéro.
