// Un binaire du site, avec la progression de sa descente. Netlify sert les .glb tels quels : construire_site.sh les compresse, et ils se dépaquettent ici.
const estGzip = (octets) => octets[0] === 0x1f && octets[1] === 0x8b;

/** Les octets de `adresse`, dépaquetés s'ils sont en gzip ; `suivre(recus, total)` compte ce qui passe sur le réseau. */
export async function telecharger(adresse, suivre = () => {}) {
  const reponse = await fetch(adresse);
  if (!reponse.ok) throw new Error(`${adresse} : ${reponse.status}`);
  const total = Number(reponse.headers.get("content-length"));
  const lecteur = reponse.body.getReader();
  let recus = 0;
  const lire = async () => {
    const { done, value } = await lecteur.read();
    recus += value?.length ?? 0;
    if (total) suivre(recus, total);
    return done ? null : value;
  };
  const debut = await lire();
  const flux = new ReadableStream({
    start: (sortie) => sortie.enqueue(debut),
    async pull(sortie) {
      const octets = await lire();
      if (octets) sortie.enqueue(octets);
      else sortie.close();
    },
  });
  return new Response(estGzip(debut) ? flux.pipeThrough(new DecompressionStream("gzip")) : flux).arrayBuffer();
}
