// Range les triangles de temple.glb tuile par tuile, telles que les découpait l'arbre de collision : `detail.js` les affiche alors sans attendre qu'il soit construit.
// Dans une tuile, l'ordre de gltfpack reste : trié jusqu'au bout, le fichier compressé prenait six mégaoctets de plus.
import { readFileSync, writeFileSync } from 'node:fs'
import { plages } from '../../../visite/tuiles.js'

const BIBLIOTHEQUES = {
  three: 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js',
  'three/addons/': 'https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/',
  'three-mesh-bvh': 'https://cdn.jsdelivr.net/npm/three-mesh-bvh@0.7.8/build/index.module.js',
}
const TRIANGLES = 4

function lireGlb(octets) {
  const longueur = octets.readUInt32LE(12)
  return { json: JSON.parse(octets.subarray(20, 20 + longueur).toString()), binaire: octets.subarray(28 + longueur) }
}

function ecrireGlb(json, binaire) {
  const texte = Buffer.from(JSON.stringify(json))
  const entete = Buffer.concat([texte, Buffer.alloc((4 - (texte.length % 4)) % 4, 0x20)])
  const corps = Buffer.concat([binaire, Buffer.alloc((4 - (binaire.length % 4)) % 4)])
  const mots = (...valeurs) => { const b = Buffer.alloc(4 * valeurs.length); valeurs.forEach((v, i) => b.writeUInt32LE(v, 4 * i)); return b }
  return Buffer.concat([mots(0x46546c67, 2, 28 + entete.length + corps.length), mots(entete.length, 0x4e4f534a), entete, mots(corps.length, 0x004e4942), corps])
}

// Dans la page : chaque index trié par son arbre, remis à sa place dans sa vue, et la vue encodée de nouveau.
async function trierDepuisLaPage({ vues, tuiles }) {
  const [{ GLTFLoader }, { MeshoptDecoder }, { MeshBVH }, { MeshoptEncoder }] = await Promise.all([
    import('three/addons/loaders/GLTFLoader.js'), import('three/addons/libs/meshopt_decoder.module.js'), import('three-mesh-bvh'),
    import('https://cdn.jsdelivr.net/npm/meshoptimizer@1.2.0/meshopt_encoder.js'),
  ])
  await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready])
  const octets = await (await fetch('/temple.glb')).arrayBuffer()
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(octets, '/')
  const { json, associations } = gltf.parser
  const decodees = new Map(await Promise.all(vues.map(async (vue) => [vue, new Uint8Array(await gltf.parser.getDependency('bufferView', vue)).slice()])))
  const faits = new Set()
  const maillages = []
  gltf.scene.traverse((o) => { if (o.isMesh) maillages.push(o) })
  for (const maillage of maillages) {
    const { meshes, primitives } = associations.get(maillage)
    const primitive = json.meshes[meshes].primitives[primitives ?? 0]
    if (!(tuiles[primitive.indices]?.length > 1) || faits.has(primitive.indices)) continue
    faits.add(primitive.indices)
    const ordre = new MeshBVH(maillage.geometry, { maxLeafTris: 24, indirect: true })._indirectBuffer
    const avant = maillage.geometry.index.array, array = avant.slice()
    for (const { debut, nombre } of tuiles[primitive.indices]) {
      ordre.slice(debut, debut + nombre).sort().forEach((triangle, i) => array.set(avant.subarray(triangle * 3, triangle * 3 + 3), (debut + i) * 3))
    }
    const { bufferView, byteOffset = 0 } = json.accessors[primitive.indices]
    decodees.get(bufferView).set(new Uint8Array(array.buffer, array.byteOffset, array.byteLength), byteOffset)
  }
  const vers64 = (tableau) => {
    let texte = ''
    for (let k = 0; k < tableau.length; k += 0x8000) texte += String.fromCharCode(...tableau.subarray(k, k + 0x8000))
    return btoa(texte)
  }
  return { tries: faits.size, codes: vues.map((vue) => {
    const { count, byteStride } = json.bufferViews[vue].extensions.EXT_meshopt_compression
    return vers64(MeshoptEncoder.encodeGltfBuffer(decodees.get(vue), count, byteStride, 'TRIANGLES'))
  }) }
}

/** Range `chemin` sur place ; faux s'il l'était déjà. */
export async function rangerLesTriangles(navigateur, chemin) {
  const octets = readFileSync(chemin)
  const { json, binaire } = lireGlb(octets)
  if (json.asset.extras?.range) return false
  const vues = json.bufferViews.flatMap(({ extensions }, i) => (extensions?.EXT_meshopt_compression?.mode === 'TRIANGLES' ? [i] : []))
  const tuiles = Object.fromEntries(json.meshes.flatMap(({ primitives }) => primitives)
    .filter(({ indices, mode = TRIANGLES }) => indices !== undefined && mode === TRIANGLES)
    .map(({ indices }) => [indices, plages(json.accessors[indices].count / 3)]))
  const page = await navigateur.newPage()
  await page.route('http://ranger.localhost/**', (route) => (route.request().url().endsWith('/temple.glb')
    ? route.fulfill({ body: octets, contentType: 'model/gltf-binary' })
    : route.fulfill({ body: `<script type="importmap">${JSON.stringify({ imports: BIBLIOTHEQUES })}</script>`, contentType: 'text/html' })))
  await page.goto('http://ranger.localhost/')
  const { tries, codes } = await page.evaluate(trierDepuisLaPage, { vues, tuiles })
  await page.close()

  const nouvelles = new Map(vues.map((vue, i) => [vue, Buffer.from(codes[i], 'base64')]))
  const morceaux = []
  let curseur = 0
  json.bufferViews.forEach((vue, i) => {
    const place = vue.extensions?.EXT_meshopt_compression ?? vue
    if (place.buffer !== 0) return
    const contenu = nouvelles.get(i) ?? binaire.subarray(place.byteOffset ?? 0, (place.byteOffset ?? 0) + place.byteLength)
    const bourrage = Buffer.alloc((4 - (contenu.length % 4)) % 4)
    morceaux.push(contenu, bourrage)
    Object.assign(place, { byteOffset: curseur, byteLength: contenu.length })
    curseur += contenu.length + bourrage.length
  })
  json.buffers[0].byteLength = curseur
  json.asset.extras = { ...json.asset.extras, range: true }
  const range = ecrireGlb(json, Buffer.concat(morceaux))
  writeFileSync(chemin, range)
  console.log(`${chemin} : ${tries} index rangés, ${(octets.length / 1e6).toFixed(1)} → ${(range.length / 1e6).toFixed(1)} Mo`)
  return true
}
