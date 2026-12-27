// Range visite/temple.glb s'il ne l'est pas (`ranger.mjs`), puis précalcule visite/niveaux.bin : les niveaux allégés de chaque maillage, que detail.js calculait sinon à chaque ouverture.
import { readdirSync, existsSync, writeFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { gzipSync } from 'node:zlib'
import { rangerLesTriangles } from './ranger.mjs'

const options = process.argv.slice(2)
const i = options.indexOf('--sortie')
const sortie = resolve(i < 0 ? `${dirname(fileURLToPath(import.meta.url))}/../../../visite/niveaux.bin` : options.splice(i, 2)[1])
const [url] = options
if (!url) {
  console.error('usage: node niveaux.mjs <url de la visite> [--sortie niveaux.bin]   (playwright-core installé dans le dossier courant)')
  process.exit(2)
}

const { chromium } = createRequire(`${process.cwd()}/`)('playwright-core')

function trouverChrome() {
  if (process.env.CHROME) return process.env.CHROME
  const cache = `${process.env.HOME}/Library/Caches/ms-playwright`
  const versions = existsSync(cache) ? readdirSync(cache).filter((d) => d.startsWith('chromium-')).sort((a, b) => a.localeCompare(b, 'en', { numeric: true })) : []
  for (const version of versions.reverse()) {
    const mac = `${cache}/${version}/chrome-mac-arm64`
    const app = existsSync(mac) && readdirSync(mac).find((d) => d.endsWith('.app'))
    if (!app) continue
    const macos = `${mac}/${app}/Contents/MacOS`
    const binaire = readdirSync(macos)[0]
    if (binaire) return `${macos}/${binaire}`
  }
  throw new Error(`aucun Chromium sous ${cache} — poser CHROME=<binaire>`)
}

// Dans la page : attendre que plus rien ne se calcule, puis encoder chaque résultat comme un index de glTF.
async function archiverDepuisLaPage() {
  const { MeshoptEncoder } = await import('https://cdn.jsdelivr.net/npm/meshoptimizer@1.2.0/meshopt_encoder.js')
  await MeshoptEncoder.ready
  const { detail } = window.__moteur
  for (let avant = -1, stable = 0; stable < 4;) {
    await new Promise((suite) => setTimeout(suite, 2000))
    const nombre = detail.archive().length
    stable = nombre === avant ? stable + 1 : 0
    avant = nombre
  }
  const vers64 = (octets) => {
    let texte = ''
    for (let k = 0; k < octets.length; k += 0x8000) texte += String.fromCharCode(...octets.subarray(k, k + 0x8000))
    return btoa(texte)
  }
  return detail.archive().map(({ cle, allege, tuiles }) => {
    const taille = allege.BYTES_PER_ELEMENT
    const code = MeshoptEncoder.encodeGltfBuffer(new Uint8Array(allege.buffer, allege.byteOffset, allege.byteLength), allege.length, taille, 'TRIANGLES')
    return { cle, taille, nombre: allege.length, code: vers64(code), brut: allege.byteLength, tuiles }
  })
}

const navigateur = await chromium.launch({ executablePath: trouverChrome(), args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
await rangerLesTriangles(navigateur, resolve(`${dirname(fileURLToPath(import.meta.url))}/../../../visite/temple.glb`))
const parCle = new Map()
const doubles = new Set()
for (const qualite of ['haute']) {
  const page = await navigateur.newPage({ viewport: { width: 640, height: 360 } })
  await page.addInitScript(() => {
    localStorage.setItem('visite.langue', 'fr')
    localStorage.setItem('visite.initiation', 'suivie')
  })
  page.on('pageerror', (e) => console.log('[erreur]', String(e).slice(0, 300)))
  const adresse = new URL(url)
  adresse.searchParams.set('qualite', qualite)
  adresse.searchParams.set('archiver', '')
  await page.goto(adresse.href)
  await page.waitForFunction(() => window.__pret === true, null, { timeout: 600000 })
  const archives = await page.evaluate(archiverDepuisLaPage)
  for (const archive of archives) {
    const deja = parCle.get(archive.cle)
    if (deja && (deja.code !== archive.code || JSON.stringify(deja.tuiles) !== JSON.stringify(archive.tuiles))) doubles.add(archive.cle)
    parCle.set(archive.cle, archive)
  }
  console.log(`${qualite} : ${archives.length} maillages`)
  await page.close()
}
await navigateur.close()

// Deux maillages de même clé et de niveaux différents : aucun des deux ne se précalcule, l'ouvrier s'en charge.
for (const cle of doubles) parCle.delete(cle)
const morceaux = []
let curseur = 0
const maillages = [...parCle.values()].map(({ cle, taille, nombre, code, tuiles }) => {
  const octets = Buffer.from(code, 'base64')
  morceaux.push(octets)
  curseur += octets.length
  return { cle, taille, nombre, octets: [curseur - octets.length, octets.length], tuiles }
})
const entete = Buffer.from(JSON.stringify({ maillages }))
const longueur = Buffer.alloc(4)
longueur.writeUInt32LE(entete.length)
const bourrage = Buffer.alloc((4 - ((4 + entete.length) % 4)) % 4)
// Netlify sert un binaire tel quel : compressé ici, il se décompresse dans la page.
const fichier = gzipSync(Buffer.concat([longueur, entete, bourrage, ...morceaux]), { level: 9 })
writeFileSync(sortie, fichier)
const brut = [...parCle.values()].reduce((n, a) => n + a.brut, 0)
console.log(`${sortie} : ${maillages.length} maillages (${doubles.size} clés en double écartées), ${(entete.length / 1e6).toFixed(1)} Mo d'en-tête, ${(curseur / 1e6).toFixed(1)} Mo d'index (${(brut / 1e6).toFixed(1)} Mo bruts), ${(fichier.length / 1e6).toFixed(1)} Mo compressés`)
