import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { execFileSync, execSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { cpus } from 'node:os'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { trouverChrome } from '../publier/chromium.mjs'

const RACINE = resolve(dirname(fileURLToPath(import.meta.url)), '../../..')
// 2 : un rendu par pas de trajet (1 en rendait deux), l'œil relu entre deux images, l'horloge des figurants posée après la stabilisation.
const PROTOCOLE = 2
const { format, cadrages, trajets } = JSON.parse(readFileSync(`${RACINE}/modele/cadrages.json`, 'utf8'))
// 8 s à 30 images/s : plus de six fois la constante de l'œil d'adaptation.js, l'exposition ne bouge plus.
const IMAGES_DE_STABILISATION = 240
const PAS = 1 / 30
const IMAGES_DU_CHRONO = 60

const options = process.argv.slice(2)
const drapeau = (nom) => {
  const i = options.indexOf(nom)
  return i < 0 ? null : options.splice(i, 2)[1] ?? ''
}
const profil = drapeau('--profil') ?? 'haute'
const seulement = drapeau('--seulement')?.split(',')
const appareil = drapeau('--appareil') ?? 'chromium'
const filmes = drapeau('--film')?.split(',') ?? []
const avecLueurs = options.includes('--lueurs') && !!options.splice(options.indexOf('--lueurs'), 1)
const enParts = options.includes('--contributions') && !!options.splice(options.indexOf('--contributions'), 1)
// `--parts chaleur=0,releve=0` : la visite entière, cadrages et trajets, avec ces apports dosés (window.__contributions).
const partsFixees = Object.fromEntries((drapeau('--parts') ?? '').split(',').filter(Boolean).map((p) => p.split('=')).map(([k, v]) => [k, +v]))
// `--format 390x844@3` : le cadre d'un téléphone dans Chromium, pour comparer au simulateur à rapport d'image égal.
const [, largeur, hauteur, densite] = (drapeau('--format') ?? '').match(/^(\d+)x(\d+)(?:@([\d.]+))?$/) ?? []
const [LARGEUR, HAUTEUR] = largeur ? [+largeur, +hauteur] : format
const DENSITE = densite ? +densite : 1
const [url, dossier] = options
if (!url || !dossier || !['chromium', 'simulateur'].includes(appareil)) {
  console.error('usage: node banc.mjs <url de la visite sondée> <dossier> [--profil haute|basse|minimale|sobre] [--seulement id,id] [--appareil chromium|simulateur] [--format LxH[@densité]] [--film trajet,trajet] [--contributions] [--lueurs] [--parts apport=dose,…]')
  process.exit(2)
}
const retenu = (id) => !seulement || seulement.includes(id)
mkdirSync(dossier, { recursive: true })

const git = (...args) => execFileSync('git', args, { cwd: RACINE, maxBuffer: 1 << 26 }).toString()
// Deux états « +modifs » se distinguent par l'empreinte : le commit, puis le contenu de chaque fichier modifié ou nouveau de visite/ et modele/.
function revision() {
  const commit = git('rev-parse', '--short', 'HEAD').trim()
  const touches = git('status', '--porcelain', '-uall', '--', 'visite', 'modele').split('\n').filter(Boolean)
    .map((l) => l.slice(3)).filter((f) => !f.includes('__pycache__')).sort()
  if (!touches.length) return { revision: commit, empreinte: commit }
  const contenus = touches.map((f) => { try { return `${f} ${git('hash-object', f).trim()}` } catch { return `${f} supprimé` } })
  return { revision: `${commit}+modifs`, empreinte: createHash('sha256').update([commit, ...contenus].join('\n')).digest('hex').slice(0, 12) }
}

// Ce que le serveur sert vraiment : deux arbres de visite derrière la même révision Git ne partagent pas ces empreintes.
async function empreintesServies(base) {
  const lire = async (chemin) => Buffer.from(await (await fetch(new URL(chemin, base))).arrayBuffer())
  const empreinte = (octets) => createHash('sha256').update(octets).digest('hex').slice(0, 12)
  const reperes = await lire('reperes.json')
  const cartes = Object.values(JSON.parse(reperes).lumiere).map((c) => c.carte).sort()
  const manifeste = createHash('sha256')
  for (const carte of cartes) manifeste.update(`${carte} ${empreinte(await lire(carte))}\n`)
  return { partage: empreinte(await lire('partage.js')), glb: empreinte(await lire('temple.glb')), reperes: empreinte(reperes),
           cartes: manifeste.digest('hex').slice(0, 12), nombreDeCartes: cartes.length }
}

// Chaque pas d'un trajet, à 1/30 s : l'œil et le regard, interpolés étape par étape ; une étape sans `vers` ni `cible` est une pause.
function posesDu(trajet) {
  let oeil = trajet.depart, cible = trajet.cible
  const poses = [{ oeil, cible }], instantanes = [0]
  const mener = (a, b, k) => a.map((v, n) => v + (b[n] - v) * k)
  for (const etape of trajet.etapes) {
    const n = Math.round(etape.secondes / PAS)
    const [oeil0, cible0] = [oeil, cible]
    oeil = etape.vers ?? oeil
    cible = etape.cible ?? cible
    for (let i = 1; i <= n; i++) poses.push({ oeil: mener(oeil0, oeil, i / n), cible: mener(cible0, cible, i / n) })
    if (etape.vers || etape.cible) instantanes.push(poses.length - 1 - Math.floor(n / 2))
    instantanes.push(poses.length - 1)
  }
  return { poses, instantanes }
}

const adresse = new URL(url)
adresse.searchParams.set('qualite', profil)

// Resource Timing et non CDP : temple.glb, lu en flux par le GLTFLoader, manquait une fois sur deux aux événements réseau.
// Safari garde 250 entrées par défaut : au-delà, le compte serait tronqué, d'où `ressources`.
function octetsRecus(pret) {
  const ressources = performance.getEntriesByType('resource')
  const poids = (liste) => liste.reduce((somme, r) => somme + (r.transferSize || r.encodedBodySize), 0)
  return { octetsAvantPret: poids(ressources.filter((r) => r.responseEnd <= pret)), octetsTotal: poids(ressources), ressources: ressources.length }
}

// Chromium sans tête sur le GPU de la machine, pas SwiftShader : un temps d'image logiciel ne dit rien de la visite.
async function ouvrirChromium() {
  const { chromium } = createRequire(`${process.cwd()}/`)('playwright-core')
  const navigateur = await chromium.launch({ executablePath: trouverChrome(), args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] })
  const version = `Chromium ${navigateur.version()}`
  const page = await navigateur.newPage({ viewport: { width: LARGEUR, height: HAUTEUR }, deviceScaleFactor: DENSITE })
  await page.addInitScript(() => {
    localStorage.setItem('visite.langue', 'fr')
    localStorage.setItem('visite.initiation', 'suivie')
    performance.setResourceTimingBufferSize(5000)
  })
  page.on('pageerror', (e) => console.log('[erreur]', String(e).slice(0, 300)))
  const cdp = await page.context().newCDPSession(page)
  await page.goto(adresse.href, { waitUntil: 'load', timeout: 60000 })
  // Le voile part sur la première image rendue, avant la fin du script : sous charge, `__moteur` n'existait pas encore.
  await page.waitForFunction(() => window.__pret && document.querySelector('#chargement')?.classList.contains('parti'), null, { timeout: 300000, polling: 100 })
  const pret = await page.evaluate(() => window.__voileLeve ?? performance.now())
  await page.evaluate(() => window.__figurants)
  // La ville arrive après le voile : le compte complet attend que le réseau se taise.
  await page.waitForLoadState('networkidle', { timeout: 120000 }).catch(() => {})
  const chargement = { secondes: +(pret / 1000).toFixed(1), ...await page.evaluate(`(${octetsRecus})(${pret})`) }
  return {
    nom: 'Chromium sans tête', navigateur: version, materiel: cpus()[0].model, chargement,
    executer: (fonction, argument) => page.evaluate(fonction, argument),
    async capturer(chemin) {
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png' })
      writeFileSync(chemin, Buffer.from(data, 'base64'))
    },
    fermer: () => navigateur.close(),
  }
}

// Safari du simulateur démarré, par le relais de .claude/skills/mobile/serveur.py, comme parcourir.py.
async function ouvrirSimulateur() {
  const relais = adresse.origin
  const clients = async () => Object.keys(await (await fetch(`${relais}/__clients`)).json())
  let client = null
  const executer = async (fonction, argument) => {
    const reponse = await fetch(`${relais}/__ordonner`, { method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ code: `return await (${fonction})(${JSON.stringify(argument ?? null)})`, delai: 600, client }) })
    const { resultat, erreur } = await reponse.json()
    if (erreur) throw new Error(erreur)
    return resultat
  }
  const avant = new Set(await clients())
  adresse.searchParams.set('t', Date.now())
  execFileSync('xcrun', ['simctl', 'openurl', 'booted', adresse.href])
  for (let essai = 0; essai < 240 && client === null; essai++) {
    client = (await clients()).find((c) => !avant.has(c)) ?? null
    if (client === null) await new Promise((fin) => setTimeout(fin, 500))
  }
  if (client === null) throw new Error("la page du simulateur ne s'est pas annoncée")
  const pret = await executer(async () => {
    while (!window.__complet || !document.querySelector('#chargement')?.classList.contains('parti')) await new Promise((fin) => setTimeout(fin, 100))
    const pret = window.__voileLeve ?? performance.now()
    localStorage.setItem('visite.langue', 'fr')
    localStorage.setItem('visite.initiation', 'suivie')
    for (const bouton of document.querySelectorAll('button')) if (bouton.offsetParent && /^(Entrer|Passer)$/.test(bouton.textContent.trim())) bouton.click()
    await window.__figurants
    await new Promise((fin) => setTimeout(fin, 5000))
    return pret
  })
  const chargement = { secondes: +(pret / 1000).toFixed(1), ...await executer(octetsRecus, pret) }
  return {
    nom: 'iPhone 17 simulé (Safari, GPU du Mac)', navigateur: await executer(() => navigator.userAgent), materiel: `simulateur sur ${cpus()[0].model}`, chargement,
    executer,
    capturer: async (chemin) => execFileSync('xcrun', ['simctl', 'io', 'booted', 'screenshot', '--type=png', chemin], { stdio: 'ignore' }),
    fermer: async () => {},
  }
}

const ecran = appareil === 'chromium' ? await ouvrirChromium() : await ouvrirSimulateur()

// readPixels attend la fin du GPU : le temps d'une image comprend son travail, pas seulement les appels.
// Le photomètre de l'œil ne relit sa grille qu'une fois rendu la main au navigateur (fenceSync) : chaque image cède, sans quoi l'exposition reste figée.
const gpu = await ecran.executer(() => {
  const feuille = document.createElement('style')
  feuille.textContent = 'body *{visibility:hidden!important}'
  document.head.append(feuille)
  window.__moteur.renderer.domElement.style.setProperty('visibility', 'visible', 'important')
  window.__figer()
  const gl = window.__moteur.renderer.getContext()
  const ceder = () => new Promise((fin) => setTimeout(fin))
  window.__banc_attendre = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4))
  window.__banc_stabiliser = async (images, pas) => {
    for (let i = 0; i < images; i++) {
      window.__image(pas)
      await ceder()
    }
  }
  // L'horloge des figurants se pose après la stabilisation, qui l'aurait avancée de huit secondes, et une fois l'œil en place, qui choisit la troupe.
  window.__banc_poser = async (c, images, pas) => {
    await window.__moment(c.moment ?? 'jour')
    window.__focale(c.focale)
    window.__poser(...c.oeil, ...c.cible)
    await window.__banc_stabiliser(images, pas)
    window.__temps(c.temps ?? 3)
  }
  window.__banc_compter = () => {
    const info = window.__moteur.renderer.info
    info.autoReset = false
    info.reset()
    window.__rendre()
    const { calls, triangles } = info.render
    info.autoReset = true
    return { appels: calls, triangles }
  }
  // Coût d'un pas, GPU attendu : un rendu, l'œil posé sans dessiner.
  window.__banc_marcher = async (poses, pas) => {
    const releves = []
    for (const { oeil, cible } of poses) {
      const dessins = window.__dessins()
      const t0 = performance.now()
      window.__poser(...oeil, ...cible)
      window.__image(pas)
      window.__banc_attendre()
      const ms = performance.now() - t0
      const { exposition, luminance, fermeture, lieu } = window.__etat()
      releves.push({ ms, dessins: window.__dessins() - dessins, exposition, luminance, fermeture, lieu })
      await ceder()
    }
    return releves
  }
  // Fluidité : la boucle d'animation du navigateur, sans readPixels ; l'œil suit le trajet au temps réel écoulé.
  window.__banc_fluidite = (poses, pas) => new Promise((fin) => {
    const intervalles = []
    let debut = null, avant = null
    const image = (t) => {
      if (debut === null) debut = avant = t
      const dt = (t - avant) / 1000
      if (t > debut) intervalles.push(t - avant)
      avant = t
      const k = Math.min((t - debut) / 1000 / pas, poses.length - 1)
      const i = Math.floor(k), f = k - i, a = poses[i], b = poses[Math.min(i + 1, poses.length - 1)]
      const mener = (u, v) => u.map((x, n) => x + (v[n] - x) * f)
      window.__poser(...mener(a.oeil, b.oeil), ...mener(a.cible, b.cible))
      window.__image(Math.min(dt, 0.1))
      if (k >= poses.length - 1) return fin(intervalles)
      requestAnimationFrame(image)
    }
    requestAnimationFrame(image)
  })
  const info = gl.getExtension('WEBGL_debug_renderer_info')
  return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)
})

// Les apports de lumière que window.__contributions dose ; le soleil direct reste toujours. Chaleur et calcaire ne corrigent que la lumière cuite.
const PARTS = ['ciel', 'appoint', 'cuite', 'chaleur', 'reflets', 'occlusion', 'calcaire', 'releve']
const seules = (...gardees) => Object.fromEntries(PARTS.map((p) => [p, gardees.includes(p) ? 1 : 0]))
const VARIANTES = {
  soleil_seul: seules(),
  ...Object.fromEntries(PARTS.map((p) => [`sans_${p}`, { ...seules(...PARTS), [p]: 0 }])),
  ...Object.fromEntries(PARTS.map((p) => [`seul_${p}`, ['chaleur', 'calcaire'].includes(p) ? seules('cuite', p) : seules(p)])),
  sans_corrections: { ...seules(...PARTS), chaleur: 0, calcaire: 0, releve: 0 },
}

// À exposition figée : __rendre ne fait pas avancer l'œil.
async function capturerLesParts(id) {
  for (const [nom, parts] of Object.entries(VARIANTES)) {
    await ecran.executer((parts) => window.__contributions(parts), parts)
    await ecran.capturer(`${dossier}/${id}__${nom}.png`)
  }
  await ecran.executer((parts) => window.__contributions(parts), partsFixees)
}

// Neutre par défaut : la référence Cycles et les relevés d'avant n'ont pas l'étalonnage de cinéma.
if (!avecLueurs) await ecran.executer(() => window.__lueurs?.(0))
if (Object.keys(partsFixees).length) await ecran.executer((parts) => window.__contributions(parts), partsFixees)

const releves = []
for (const cadrage of cadrages.filter((c) => retenu(c.id))) {
  const releve = await ecran.executer(async ({ cadrage, images, pas, chrono }) => {
    await window.__banc_poser({ ...cadrage, oeil: cadrage.position }, images, pas)
    window.__rendre()
    window.__banc_attendre()
    const t0 = performance.now()
    for (let i = 0; i < chrono; i++) window.__rendre()
    window.__banc_attendre()
    const ms = +((performance.now() - t0) / chrono).toFixed(2)
    return { ...window.__etat(), ms, ...window.__banc_compter(), lumieres: window.__lumieres?.() ?? null }
  }, { cadrage, images: IMAGES_DE_STABILISATION, pas: PAS, chrono: IMAGES_DU_CHRONO })
  await ecran.capturer(`${dossier}/${cadrage.id}.png`)
  if (enParts) await capturerLesParts(cadrage.id)
  releves.push({ id: cadrage.id, moment: cadrage.moment ?? 'jour', focale: cadrage.focale, position: cadrage.position, cible: cadrage.cible,
    exposition: releve.exposition, luminance: releve.luminance, fermeture: releve.fermeture, lieu: releve.lieu,
    ms: releve.ms, appels: releve.appels, triangles: releve.triangles, niveau: releve.niveau, echelle: releve.echelle, lumieres: releve.lumieres })
  console.log('cadrage', cadrage.id, JSON.stringify(releves.at(-1)))
}

// Les budgets d'une image à 120, 60, 30, 20 et 10 images par seconde.
const SEUILS = [8.33, 16.67, 33.33, 50, 100]
const quantiles = (valeurs) => {
  const tri = [...valeurs].sort((a, b) => a - b)
  const q = (p) => +tri[Math.min(tri.length - 1, Math.floor(p * tri.length))].toFixed(2)
  return { p50: q(0.5), p95: q(0.95), p99: q(0.99), max: +tri.at(-1).toFixed(2),
           audela: Object.fromEntries(SEUILS.map((s) => [s, tri.filter((ms) => ms > s).length])) }
}
const audela = (stat) => SEUILS.map((s) => stat.audela[s]).join(' / ')

// L'exposition, la luminance que l'œil vise et la fermeture du ciel, pas à pas : ce que fait l'adaptation.
function courbes(pas) {
  const [l, h, marge] = [900, 260, 30]
  const x = (i) => marge + (i / Math.max(1, pas.length - 1)) * (l - 2 * marge)
  const trace = (valeur, max, couleur) => `<polyline fill="none" stroke="${couleur}" stroke-width="1.5" points="${
    pas.map((p, i) => `${x(i).toFixed(1)},${(h - marge - (Math.min(valeur(p) ?? 0, max) / max) * (h - 2 * marge)).toFixed(1)}`).join(' ')}"/>`
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${l}" height="${h}" font-family="sans-serif" font-size="11">
<rect width="${l}" height="${h}" fill="#fff"/>
${trace((p) => p.exposition, 1.5, '#c0392b')}${trace((p) => p.luminance, 1.5, '#2c3e50')}${trace((p) => p.fermeture, 1.5, '#27ae60')}
<text x="${marge}" y="16" fill="#c0392b">exposition</text><text x="${marge + 80}" y="16" fill="#2c3e50">luminance</text><text x="${marge + 160}" y="16" fill="#27ae60">fermeture</text>
<text x="${marge}" y="${h - 8}">0</text><text x="${l - marge - 40}" y="${h - 8}">${(pas.length - 1) * PAS} s</text><text x="4" y="${marge + 4}">1,5</text>
</svg>
`
}

const parcourus = []
for (const trajet of trajets.filter((t) => retenu(t.id))) {
  mkdirSync(`${dossier}/${trajet.id}`, { recursive: true })
  const { poses, instantanes } = posesDu(trajet)
  const depart = { ...trajet, oeil: trajet.depart }
  const repartir = () => ecran.executer(({ depart, images, pas }) => window.__banc_poser(depart, images, pas),
    { depart, images: IMAGES_DE_STABILISATION, pas: PAS })
  await repartir()
  const pas = []
  let de = 0
  for (const instantane of instantanes) {
    pas.push(...await ecran.executer(({ poses, pas }) => window.__banc_marcher(poses, pas), { poses: poses.slice(de, instantane + 1), pas: PAS }))
    await ecran.capturer(`${dossier}/${trajet.id}/${String(instantane).padStart(3, '0')}.png`)
    de = instantane + 1
  }
  await repartir()
  const intervalles = await ecran.executer(({ poses, pas }) => window.__banc_fluidite(poses, pas), { poses, pas: PAS })
  const fluidite = quantiles(intervalles)
  const synchronise = quantiles(pas.map((p) => p.ms))
  writeFileSync(`${dossier}/${trajet.id}/courbes.svg`, courbes(pas))
  parcourus.push({ id: trajet.id, images: pas.length, dessinsParPas: [...new Set(pas.map((p) => p.dessins))],
    synchronise, fluidite: { ...fluidite, images: intervalles.length, saccades: intervalles.filter((ms) => ms > 1.5 * fluidite.p50).length },
    pas: pas.map(({ ms, dessins, ...p }) => ({ ms: +ms.toFixed(2), ...p })) })
  console.log('trajet', trajet.id, JSON.stringify({ ...parcourus.at(-1), pas: undefined }))
}

// Chaque image d'un trajet, hors chronométrage : de quoi revoir la marche et y chercher le scintillement.
for (const trajet of trajets.filter((t) => filmes.includes(t.id))) {
  const { poses } = posesDu(trajet)
  mkdirSync(`${dossier}/${trajet.id}/film`, { recursive: true })
  await ecran.executer(({ depart, images, pas }) => window.__banc_poser(depart, images, pas),
    { depart: { ...trajet, oeil: trajet.depart }, images: IMAGES_DE_STABILISATION, pas: PAS })
  for (const [i, pose] of poses.entries()) {
    await ecran.executer(({ pose, pas }) => window.__banc_marcher([pose], pas), { pose, pas: PAS })
    await ecran.capturer(`${dossier}/${trajet.id}/film/${String(i).padStart(4, '0')}.png`)
  }
  console.log('film', trajet.id, poses.length, 'images')
}

// La mémoire GPU de la sonde, rattachée aux objets three.js qui la portent. Les textures que rien ne réclame sont
// celles des cibles de rendu de la chaîne d'image ; les tampons de rendu (MSAA) aussi.
const memoireParPoste = () => {
  const { renderer, scene } = window.__moteur
  if (!window.__allocation) return null
  const postes = {}, vus = new Set(), rattache = { textures: 0, tampons: 0 }
  const ajouter = (poste, objet) => {
    if (!objet || vus.has(objet)) return
    vus.add(objet)
    const allocation = window.__allocation(objet)
    if (!allocation) return
    postes[poste] = (postes[poste] ?? 0) + allocation.taille
    rattache[allocation.famille] = (rattache[allocation.famille] ?? 0) + allocation.taille
  }
  const texture = (poste, t) => t?.isTexture && ajouter(poste, renderer.properties.get(t).__webglTexture)
  const racineDe = (o) => { let r = o; while (r.parent && r.parent !== scene) r = r.parent; return r }
  const habites = new Set()
  scene.traverse((o) => { if (o.isSkinnedMesh) habites.add(racineDe(o)) })
  const posteDe = (o) => {
    if ('groupeCuit' in o.userData) return null
    if (o.isSkinnedMesh) return 'personnages'
    for (let n = o; n; n = n.parent) if (n.name === 'pays') return 'Jérusalem'
    return habites.has(racineDe(o)) ? 'personnages' : 'autres objets'
  }
  const ROLES = { lightMap: 'cartes de lumière', aoMap: 'cartes de lumière', envMap: 'sondes de réflexion' }
  const roleDUniforme = (nom) => /Sonde|Reflet|Cube/i.test(nom) ? 'sondes de réflexion' : /Ombre|shadow/i.test(nom) ? "cartes d'ombre" : null
  // Les tuiles des niveaux de détail partagent les sommets de leur maillage : elles passent après lui, et n'ajoutent que leurs index.
  const tuiles = scene.getObjectByName('niveaux_de_detail')
  const parcourir = (visiter) => { scene.traverse((o) => { if (!tuiles || !o.parent || o.parent !== tuiles) visiter(o) }); tuiles?.children.forEach(visiter) }
  parcourir((o) => {
    if (o.isLight && o.shadow?.map) { texture("cartes d'ombre", o.shadow.map.texture); texture("cartes d'ombre", o.shadow.map.depthTexture) }
    if (!o.geometry) return
    const proprietaire = o.parent === tuiles ? 'niveaux de détail (index allégés)' : posteDe(o)
    const g = o.geometry
    // three garde ses tampons hors de portée : leur taille est celle des tableaux envoyés.
    for (const a of [...Object.values(g.attributes), g.index].filter(Boolean)) {
      const tableau = a.data?.array ?? a.array
      if (vus.has(tableau)) continue
      vus.add(tableau)
      const poste = proprietaire ?? 'géométrie'
      postes[poste] = (postes[poste] ?? 0) + tableau.byteLength
      rattache.tampons += tableau.byteLength
    }
    for (const m of [o.material].flat().filter(Boolean)) {
      for (const [cle, v] of Object.entries(m)) if (v?.isTexture) texture(ROLES[cle] ?? proprietaire ?? 'textures des matières', v)
      for (const [nom, u] of Object.entries(renderer.properties.get(m).uniforms ?? {}))
        for (const v of [u?.value].flat()) if (v?.isTexture) texture(roleDUniforme(nom) ?? proprietaire ?? 'textures des matières', v)
    }
  })
  const total = window.__rythme?.at(-1)
  postes["cibles de la chaîne d'image (textures non rattachées)"] = (total?.texturesMo ?? 0) * 1048576 - rattache.textures
  postes['tampons de rendu (MSAA)'] = (total?.rendusMo ?? 0) * 1048576
  // Négatif : des tableaux comptés ne sont pas sur le GPU ; c'est la marge de la ventilation.
  postes['tampons non rattachés'] = (total?.tamponsMo ?? 0) * 1048576 - rattache.tampons
  // L'échelle de rendu monte tant que l'appareil tient sa cadence : sans elle, deux machines ne se comparent pas.
  return { postes: Object.fromEntries(Object.entries(postes).map(([p, o]) => [p, +(o / 1048576).toFixed(1)])), sondeMo: total?.totalMo ?? null,
    echelle: window.__etat().echelle, toile: [renderer.domElement.width, renderer.domElement.height] }
}

const memoire = await ecran.executer(() => window.__rythme?.at(-1)?.totalMo ?? null)
const parPoste = await ecran.executer(memoireParPoste)
const { chargement } = ecran
const servi = await empreintesServies(new URL('.', adresse))
const mesures = { protocole: PROTOCOLE, date: new Date().toISOString(), url: adresse.href, ...revision(), servi, profil, lueurs: avecLueurs, parts: partsFixees, appareil: ecran.nom,
  navigateur: ecran.navigateur, materiel: ecran.materiel, gpu, format: appareil === 'chromium' ? [LARGEUR, HAUTEUR, DENSITE] : null,
  chargement, memoireGpuMo: memoire, memoireParPoste: parPoste, cadrages: releves, trajets: parcourus }
writeFileSync(`${dossier}/mesures.json`, JSON.stringify(mesures, null, 2))

const mo = (octets) => (octets / 1e6).toFixed(1)
const ligne = (cellules) => `| ${cellules.join(' | ')} |`
writeFileSync(`${dossier}/mesures.md`, [
  `# Banc du réalisme — ${mesures.revision} (empreinte ${mesures.empreinte}), profil ${profil}, protocole ${PROTOCOLE}`, '',
  `Servi : partage.js ${servi.partage} · temple.glb ${servi.glb} · reperes.json ${servi.reperes} · ${servi.nombreDeCartes} cartes ${servi.cartes}` +
    (Object.keys(partsFixees).length ? ` · apports dosés ${JSON.stringify(partsFixees)}` : '') +
    (releves[0]?.lumieres ? ` · soleil ${releves[0].lumieres.soleil.direction.join(' ')} · relevé ${releves[0].lumieres.etalonnage.uReleve} · teinte cuite ${releves[0].lumieres.teinteCuite.join(' ')}` : ''), '',
  `${mesures.date} · ${ecran.nom} · ${ecran.navigateur} · ${ecran.materiel} · ${gpu}${mesures.format ? ` · ${LARGEUR} × ${HAUTEUR}` : ''} · captures automatisées, pas une mesure sur matériel réel`, '',
  `Prête en ${chargement.secondes} s · ${mo(chargement.octetsAvantPret)} Mo avant le voile, ${mo(chargement.octetsTotal)} Mo en tout (${chargement.ressources} ressources)` +
    (memoire === null ? '' : ` · mémoire GPU ${memoire} Mo (sonde)`), '',
  ...(parPoste ? [`Mémoire GPU par poste (Mo, sonde ; toile ${parPoste.toile.join(' × ')}, échelle de rendu ${parPoste.echelle}) : ` + Object.entries(parPoste.postes).map(([p, mo]) => `${p} ${mo}`).join(' · '), ''] : []),
  ligne(['cadrage', 'lieu', 'exposition', 'luminance', 'ms', 'appels', 'triangles']),
  ligne(Array(7).fill('---')),
  ...releves.map((r) => ligne([r.id, r.lieu, r.exposition, r.luminance, r.ms, r.appels, r.triangles])), '',
  'Trajets : « un pas » est un rendu GPU attendu (readPixels) ; « fluidité » l\'intervalle entre deux images de la boucle du navigateur, sans attente ; saccade : plus de 1,5 fois sa médiane.', '',
  ligne(['trajet', 'pas', 'rendus par pas', 'un pas p50 / p95 / p99 / max (ms)', `un pas au-delà de ${SEUILS.join(' / ')} ms`,
    'fluidité p50 / p95 / p99 / max (ms)', `fluidité au-delà de ${SEUILS.join(' / ')} ms`, 'saccades', 'exposition départ → min / max → arrivée']),
  ligne(Array(9).fill('---')),
  ...parcourus.map((t) => {
    const e = t.pas.map((p) => p.exposition)
    return ligne([t.id, t.images, t.dessinsParPas.join(', '), `${t.synchronise.p50} / ${t.synchronise.p95} / ${t.synchronise.p99} / ${t.synchronise.max}`,
      audela(t.synchronise), `${t.fluidite.p50} / ${t.fluidite.p95} / ${t.fluidite.p99} / ${t.fluidite.max}`, audela(t.fluidite),
      `${t.fluidite.saccades} sur ${t.fluidite.images}`,
      `${e[0]} → ${Math.min(...e)} / ${Math.max(...e)} → ${e.at(-1)}`])
  }), '',
].join('\n'))
console.log('banc', resolve(dossier, 'mesures.md'))
await ecran.fermer()
