// Ce qui scintille dans une marche filmée par `banc.mjs --film` : chaque case de 32 px est recalée d'une image à la suivante
// (meilleur décalage entier), et ce qui reste après recalage est ce que le mouvement n'explique pas.
// Un pic est une image dont le résidu dépasse PIC fois celui de ses voisines dans le temps : un clignotement. Un résidu fort
// et durable (une chaîne qui passe devant un mur, une arête qui entre dans la case) monte sur plusieurs images et n'en est pas un.
import { execFileSync } from 'node:child_process'
import { readdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'

const [film] = process.argv.slice(2)
if (!film) {
  console.error('usage: node scintillement.mjs <dossier film/ du banc>')
  process.exit(2)
}
const CASE = 32
const PORTEE = 12
const PIC = 3
const VOISINES = 3

const images = readdirSync(film).filter((f) => /^\d+\.png$/.test(f)).sort()
const sonde = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', join(film, images[0])]).toString().trim()
const [L, H] = sonde.split(',').map(Number)
const brut = execFileSync('ffmpeg', ['-v', 'error', '-framerate', '30', '-i', join(film, '%04d.png'), '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], { maxBuffer: L * H * (images.length + 1) })
const trame = (t) => brut.subarray(t * L * H, (t + 1) * L * H)
const CL = Math.floor(L / CASE), CH = Math.floor(H / CASE)

// Écart moyen entre la case de `a` et celle de `b` décalée de (dx, dy), un pixel sur `pas`.
function ecart(a, b, x0, y0, dx, dy, pas) {
  let somme = 0, n = 0
  for (let y = y0; y < y0 + CASE; y += pas) {
    const yb = y + dy
    if (yb < 0 || yb >= H) continue
    for (let x = x0; x < x0 + CASE; x += pas) {
      const xb = x + dx
      if (xb < 0 || xb >= L) continue
      somme += Math.abs(a[y * L + x] - b[yb * L + xb])
      n++
    }
  }
  return n ? somme / n : Infinity
}

function recaler(a, b, x0, y0) {
  let meilleur = { e: Infinity, dx: 0, dy: 0 }
  for (let dy = -PORTEE; dy <= PORTEE; dy += 2)
    for (let dx = -PORTEE; dx <= PORTEE; dx += 2) {
      const e = ecart(a, b, x0, y0, dx, dy, 2)
      if (e < meilleur.e) meilleur = { e, dx, dy }
    }
  let fin = { e: Infinity }
  for (let dy = meilleur.dy - 1; dy <= meilleur.dy + 1; dy++)
    for (let dx = meilleur.dx - 1; dx <= meilleur.dx + 1; dx++) {
      const e = ecart(a, b, x0, y0, dx, dy, 1)
      if (e < fin.e) fin = { e, dx, dy }
    }
  return fin.e
}

const residus = Array.from({ length: CL * CH }, () => [])
for (let t = 0; t + 1 < images.length; t++) {
  const a = trame(t), b = trame(t + 1)
  for (let cy = 0; cy < CH; cy++) for (let cx = 0; cx < CL; cx++) residus[cy * CL + cx].push(recaler(a, b, cx * CASE, cy * CASE))
}

const cases = residus.map((r, i) => {
  const tri = [...r].sort((u, v) => u - v)
  const mediane = tri[Math.floor(tri.length / 2)]
  const autour = (t) => {
    const v = r.slice(Math.max(0, t - VOISINES), t).concat(r.slice(t + 1, t + 1 + VOISINES)).sort((u, w) => u - w)
    return v[Math.floor(v.length / 2)]
  }
  const pics = r.map((e, t) => [e, t]).filter(([e, t]) => e > PIC * Math.max(autour(t), 1)).map(([, t]) => t)
  // L'excès moyen sur ses voisines, en niveaux par image : l'énergie du clignotement, que la médiane ne relativise pas.
  const exces = r.reduce((s, e, t) => s + Math.max(0, e - autour(t)), 0) / r.length
  return { x: (i % CL) * CASE, y: Math.floor(i / CL) * CASE, mediane: +mediane.toFixed(2), max: +tri.at(-1).toFixed(2), exces: +exces.toFixed(3), pics }
})

// Carte : rouge = pics (clignotement), vert = résidu constant (parallaxe), sur l'image du milieu assombrie.
const milieu = trame(Math.floor(images.length / 2))
const carte = Buffer.alloc(L * H * 3)
for (let i = 0; i < L * H; i++) carte.fill(milieu[i] >> 1, i * 3, i * 3 + 3)
for (const c of cases) {
  const rouge = Math.min(255, c.pics.length * 40), vert = Math.min(255, c.mediane * 12)
  for (let y = c.y; y < c.y + CASE; y++) for (let x = c.x; x < c.x + CASE; x++) {
    const p = (y * L + x) * 3
    carte[p] = Math.max(carte[p], rouge)
    carte[p + 1] = Math.max(carte[p + 1], vert)
  }
}
const sortie = join(film, '..')
execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', `${L}x${H}`, '-i', '-', join(sortie, 'scintillement.png')], { input: carte })
for (const [nom, cadence] of [['marche.mp4', 30], ['ralenti.mp4', 7.5]])
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(cadence), '-i', join(film, '%04d.png'), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', join(sortie, nom)])

// L'excès de toutes les cases, image par image : un pic partagé par toute l'image est un saut d'ensemble (carte d'ombre recadrée, exposition, niveau de détail).
const excesParImage = residus[0].map((_, t) => +residus.reduce((s, r) => {
  const v = r.slice(Math.max(0, t - VOISINES), t).concat(r.slice(t + 1, t + 1 + VOISINES)).sort((u, w) => u - w)
  return s + Math.max(0, r[t] - v[Math.floor(v.length / 2)])
}, 0).toFixed(1))
const suspectes = cases.filter((c) => c.pics.length).sort((u, v) => v.pics.length - u.pics.length)
const excesTotal = +cases.reduce((s, c) => s + c.exces, 0).toFixed(1)
writeFileSync(join(sortie, 'scintillement.json'), JSON.stringify({ images: images.length, case: CASE, seuilDePic: PIC, excesTotal, excesParImage, suspectes, cases }, null, 1))
console.log(`${images.length} images, ${cases.length} cases ; ${suspectes.length} avec des pics ; excès total ${excesTotal} niveaux par image`)
for (const c of suspectes.slice(0, 12)) console.log(`  (${c.x}, ${c.y}) médiane ${c.mediane}, max ${c.max}, pics aux images ${c.pics.join(' ')}`)
console.log(join(sortie, 'scintillement.png'))
