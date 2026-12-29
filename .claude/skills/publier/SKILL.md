---
name: publier
description: Met la visite 3D et le site en ligne sur bethhamikdach.com — vérifie que la source est à jour, commit, push, puis vérifie la page déployée. À utiliser dès qu'une modification de la visite ou du site doit se voir en ligne — « publie la visite », « mets la visite en ligne », « déploie le site », « pousse ça sur le site », « la visite en prod est-elle à jour », « le site montre encore l'ancienne version ». Pour regénérer temple.glb avant de publier, c'est le skill blender.
---

# Publier sur bethhamikdach.com

Un seul dépôt : Netlify déploie `main` à chaque push, en ~3 minutes.

| Chemin | Rôle |
|---|---|
| `site/` | l'accueil (fr, en, he), robots, sitemap, favicon, feuille de style, `accueil.js`. Les trois `index.html` sont **générés** par `python3 site/accueil.py` depuis ses textes : modifier le script, pas les pages |
| `site/images/` | l'affiche (`affiche_*.webp`), l'image de partage (`partage.jpg`), la plongée (`lishkot_*.webp`) et les huit images des degrés (`<degré>_1000` et `_2000.webp`), voir « Les images du site » |
| `visite/` | la visite, servie à `/visite/` |
| `site/fiches.mjs` | une page par fiche et par langue (`/fiche/<id>/`, `/en/…`, `/he/…`) et `sitemap-fiches.xml`, **générées au build** dans `dist/`, jamais commitées ; style `site/fiche.css` |
| `site/journee.mjs` | `/journee/`, `/en/…`, `/he/…` : les services de `visite/journee.json` heure par heure, générés au build ; style `site/journee.css`. `site/gabarit.mjs` : la tête, la barre et le plan de site communs aux deux |
| `site/images/fiches/`, `site/images/services/` | l'image de chaque fiche et de chaque service, 1200 × 630 |
| `site/images/journee/` | les dix services de l'accueil (`SERVICES_MONTRES` dans `site/accueil.py`) en plein cadre, et resserrés pour le téléphone |
| `construire_site.sh` | assemble `dist/` = `site/` + `visite/` filtrée ; c'est la commande de build Netlify |
| `netlify.toml` | dossier publié, redirection `www`, cache des assets |

Le domaine est chez OVH (A `75.2.60.5` sur `@`, CNAME `www` → `bethhamikdach.netlify.app.`) ;
Netlify porte le certificat. `davidbonan.io/visite` redirige en 301 vers ici.

## La séquence

```bash
$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_visite.py -- --recuire   # si le .blend a bougé — skill cuisson
python3 modele/beit_hamikdash_traductions.py                          # doit répondre « traductions à jour »
python3 modele/beit_hamikdash_partage.py --verifier                   # doit répondre « partage à jour » ; sinon le lancer sans --verifier
$BLENDER -b modele/beit_hamikdash.blend -P modele/beit_hamikdash_intersections.py   # si le .blend a bougé — 30 s ; doit finir par « intersections : aucune pénétration »
node .claude/skills/publier/visibilite.mjs <url de la visite servie depuis l'arbre de travail> --etat   # si temple.glb a bougé — 1 min ; « à recuire » seulement → sans --etat : 30 min, GPU laissé libre, écrit visite/visibilite.json, puis --zone place_kotel : 5 min, y ajoute la place ; --verifier 400 chiffre ce qui est voilé à tort
node .claude/skills/publier/visibilite.mjs <même url> --ville   # si temple.glb ou un pays*.glb a bougé — 5 min, puis --ville --zone place_kotel : 4 min, écrit visite/visibilite_ville.json
node .claude/skills/publier/niveaux.mjs <même url>   # si temple.glb a bougé — 1 min, range les triangles de temple.glb sur place et écrit visite/niveaux.bin, à commiter ensemble ; sans lui, l'iPhone recalcule les niveaux à l'ouverture (minutes)
./construire_site.sh && (cd dist && python3 -m http.server 8790)   # relecture locale, facultative
git add -u site visite && git commit && git push origin main
```

**Ne pas commiter `dist/`** : il est ignoré et Netlify le reconstruit. Ce que le site
montre est toujours le HEAD de `main`, jamais l'arbre de travail.

## Ce que `construire_site.sh` filtre, et pourquoi pas de `<base>`

Le script rsync `index.html`, les `.js`, les `.json`, `temple.glb` (compressé en gzip, la page le dépaquette), les troupes `figures*.glb`, `ville.bin`, `arbres.bin`,
`apercu.jpg`, `mini_*.png`, `matieres/*.webp`, `plans/*.webp` et `occlusion/*.webp` vers `dist/visite/`, en
`--delete`. Le reste de `visite/` (scans, profils de navigateur) ne part pas.

Servie à `/visite/` à la racine du domaine, la page résout ses chemins relatifs sans
balise `<base>`. Netlify redirige `/visite` → `/visite/` de lui-même.

## Les empreintes, et pourquoi le déployé n'est pas la source

`site/empreintes.py`, lancé par `construire_site.sh` sur `dist/`, appose sur chaque URL
d'asset l'empreinte de son contenu : `visite.js?v=03a1168a`, `temple.glb?v=7823c773`.
C'est la seule différence entre l'arbre de travail et ce que Netlify sert, et elle est
la raison pour laquelle une modification se voit sans vider le cache — le contenu
change, l'URL change, et rien de vieux ne peut plus être servi sous ce nom. Les pages
gardent leur URL nue et se revalident à chaque visite (`netlify.toml`) ; tout le reste
est `immutable`.

Deux régimes : les médias portent chacun leur propre empreinte, le code et les données
portent un cachet commun calculé sur tout le site. Les chemins que la visite construit à
l'exécution (`contenu_${f}.${code}.json`) échappent à la réécriture : `json()` dans
`encyclopedie.js` relit le cachet dans son `import.meta.url` et l'ajoute lui-même. D'où la
règle — un nouveau média se cite par un littéral entier (`"matieres/pierre_c_1024.webp"`,
pas `` `${nom}_c_1024.webp` ``), sinon `site/empreintes.py` ne le voit pas.

En local, servir `visite/` directement marche comme avant : sans build il n'y a pas
d'empreinte, `import.meta.url` n'a pas de query, et `json()` ajoute une chaîne vide.

## Les images du site

Toutes se prennent dans la visite, à refaire quand la scène, un cadrage, une station ou un service change :

```bash
cd "$TMPDIR" && npm i playwright-core                     # une fois par dossier jetable
P=<dépôt>/.claude/skills/publier URL=http://127.0.0.1:<port>/visite/
node $P/images_accueil.mjs $URL <dossier> [--seulement nom,nom]    # affiche, partage, degrés, lishkot, apercu
node $P/images_services.mjs $URL <dépôt>/site/images/services [--seulement id,id]
node $P/images_services.mjs $URL <dépôt>/site/images/journee --accueil [--seulement id,id]   # un service ajouté à l'accueil : le placer dans SUJETS
node $P/images_fiches.mjs $URL <dépôt>/site/images/fiches [--seulement id,id]
```

Fiches : trois processus de front, un tiers des ids chacun (`--seulement`), 4 min ; services, 40 s.

- **Lumière** : `tirages.mjs` donne faisceaux, halo, brume et tirage de chaque moment ; `pellicule.js`
  les pose dans la page. Une vue ne nomme que ce qu'elle change.
- **Accueil** : cadrages, heures, tirages et lampes dans `VUES`. Sous l'échelle des degrés (à gauche, à droite en hébreu)
  pas de soleil ; au téléphone, seul le tiers du milieu se voit. `kodesh_hakodashim_*.webp` est l'image stylisée du film,
  choisie par l'utilisateur : elle ne se reprend pas dans la visite. Copier les `.webp` et `partage.jpg` dans `site/images/`,
  `apercu.jpg` dans `visite/`. `lishkot` recadrée → reporter les repères qu'il écrit dans `CHAMBRES`
  (`site/accueil.py`), puis `python3 site/accueil.py`.
- **Services** : `INSTANTS` dit à quelle part du service on prend l'image ; `CADRAGES`, où « Y aller » ne donne pas la plus belle vue. `?service=<id>` ouvre la visite à cette heure.
- **Fiches** : la vue de « Voir dans la visite », `?vue=<id>`. Un concept qu'une avoda joue n'a pas d'image à lui
  (`se voit au service <id>`) : `site/fiches.mjs` prend celle du service. Ni l'une ni l'autre : `partage.jpg`, et le
  build le dit (`sans image : <chemin>`).

Regarder les images avant de les commiter : un figurant peut tourner le dos ou sortir du cadre.

`?cinema` (`visite/cinema.js`, `visite/cinema.json`) fait marcher la scène seule le long des degrés ;
`cinema.mjs --film` en rend chaque image à 24/s. L'accueil ne s'en sert plus.

## Vérifier que c'est en ligne

Le 200 ne suffit pas : la page peut se servir et rester noire sur une erreur WebGL ou
un asset manquant. Deux niveaux.

```bash
curl -sIL https://bethhamikdach.com/visite | grep -i "^HTTP\|^location"
for f in visite.js temple.glb ville.bin arbres.bin figures.glb figures_tamid.glb figures_kippour.glb figures_shoeva.glb figures_pessah.glb figures_bikkourim.glb figures_souccot.glb figures_hakhel.glb figures_nazir.glb figures.json concepts.json reperes.json textes.json; do
  curl -s -o /dev/null -w "$f %{http_code}\n" "https://bethhamikdach.com/visite/$f"
done
```

Puis la scène elle-même, qui expose ses points d'accroche (`window.__etat`) une fois
chargée :

```bash
visite=$PWD/.claude/skills/publier/verifier.mjs
cd "$TMPDIR" && npm i playwright-core          # une fois par dossier jetable
node "$visite" https://bethhamikdach.com/visite/ [capture.png]
```

`--mobile` passe en 390 × 844 tactile. `--planche <dossier>` capture en plus chaque
entrée et chaque vue de `reperes.json` puis assemble `planche.html` et `planche.jpg` :
c'est la vérification des cadrages après toute retouche de `modele/beit_hamikdash_visite.py`
(`--seulement id,id` pour n'en refaire que quelques-unes). `--parcours <dossier>` suit
chaque parcours guidé de `parcours.json` (`--seulement tamid` pour un seul) : une capture
par station dans `<dossier>/<parcours>/`, et chaque marche jouée à la main, au rayon —
`SOL PERDU` (code 1) quand un point de passage manque un escalier et que l'œil n'arrive
plus à la hauteur du dallage déclaré — à pas fin (1/30 s) comme à grands pas (0,4 s, l'image
de 0,1 s à l'allure ×4, `ecartVite`) —, `MUR TRAVERSE` ou `MUR FROLE` quand le pas coupe
un mur ou passe à moins de 0,3 m de lui, avec le concept touché et le point en amot.

Il répond `scene prete` et la pose de la caméra (code 0), ou `BLOQUE :` précédé de ce
qui a manqué — 404 d'asset, erreur de module (code 1). Une capture atterrit dans le
dossier courant dans les deux cas. `playwright-core` se résout depuis le dossier
courant, jamais depuis le dépôt ; le Chromium est celui du cache playwright, sinon
`CHROME=<binaire>`.

Sur l'accueil, `node "$visite" https://bethhamikdach.com/` ne trouve pas de scène et le
dit ; la capture montre l'affiche. Vérifier aussi en 200 `/journee/`, `/fiche/leviim/`,
`/images/<degré>_2000.webp` et `/images/services/leviim.jpg`.

## Ce qui a déjà mordu

- **Le cache** : seules les pages HTML se revalident ; tout le reste est `immutable` sous
  son empreinte. Une vieille scène après un push veut dire un `temple.glb` non
  regénéré ou non commité, pas un cache à purger — vérifier `git log -1 -- visite/temple.glb`.
- **Le build Netlify clone le dépôt**, .blend compris : c'est lent mais ça passe. Si un
  jour ça ne passe plus, `netlify deploy --prod --dir=dist` depuis la machine.
- **Un profil Chrome dans `visite/`** (Playwright) a déjà fini stagé : `visite/profil/`
  est ignoré, et le filtre du script ne l'emporterait pas de toute façon.
