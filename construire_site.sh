#!/bin/sh
# construire_site.sh [dist] — assemble le site : les pages de site/ et la visite filtrée dans dist/visite/
set -eu

racine="$(cd "$(dirname "$0")" && pwd)"
dist="${1:-$racine/dist}"

mkdir -p "$dist/visite"
rsync -a --delete --delete-excluded --exclude='visite/' --exclude='*.py' --exclude='*.mjs' --exclude='.DS_Store' "$racine/site/" "$dist/"
rsync -a --delete \
  --include='index.html' --include='apercu.jpg' --include='temple.glb' --include='niveaux.bin' --include='figures*.glb' --include='marcheur.glb' --include='avodot/' --include='avodot/*.glb' --include='passants.glb' --include='ville.bin' --include='arbres.bin' --include='lointain.bin' --include='atmosphere.bin' \
  --include='*.js' --include='*.json' --include='mini_*.png' \
  --include='matieres/' --include='matieres/*.webp' \
  --include='occlusion/' --include='occlusion/*.webp' \
  --include='voix/' --include='voix/*/' --include='voix/*/*.mp3' \
  --include='lumiere/' --include='lumiere/*.webp' \
  --include='lumiere_des_portes/' --include='lumiere_des_portes/*.webp' \
  --include='lumiere_des_figurants/' --include='lumiere_des_figurants/*.webp' --exclude='*' \
  "$racine/visite/" "$dist/visite/"

# Netlify sert un .glb tel quel : compressé ici de 44 à 16 Mo, visite/telechargement.js le dépaquette.
gzip -9nc "$racine/visite/temple.glb" > "$dist/visite/temple.glb"

node "$racine/site/fiches.mjs" "$dist"
node "$racine/site/journee.mjs" "$dist"
python3 "$racine/site/empreintes.py" "$dist"

echo "site assemblé dans $dist"
