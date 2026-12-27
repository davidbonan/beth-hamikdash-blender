// Injectée par serveur.py avant le module de la visite : ce que la page vit, rapporté au terminal.
(() => {
  const client = Math.random().toString(36).slice(2, 8);
  const ua = /iPhone|iPad/.test(navigator.userAgent) ? "ios" : /Mobile/.test(navigator.userAgent) ? "mobile" : "bureau";
  const depart = performance.now();
  // Safari ne garde que 250 entrées : la visite en charge davantage, et le banc de réalisme les compte.
  performance.setResourceTimingBufferSize(5000);
  // L'heure où le visiteur voit la scène : un ordre du terminal arrive trop tard pour la relever lui-même.
  new MutationObserver((_, guet) => {
    if (!document.querySelector("#chargement.parti")) return;
    window.__voileLeve = performance.now();
    guet.disconnect();
    raconterLOuverture();
  }).observe(document, { subtree: true, attributes: true, attributeFilter: ["class"] });
  const file = [];
  const noter = (type, donnees) => file.push({ client, ua, t: +((performance.now() - depart) / 1000).toFixed(2), type, ...donnees });
  const vider = () => {
    if (!file.length) return;
    const lot = file.splice(0);
    fetch("/__journal", { method: "POST", body: JSON.stringify(lot), keepalive: true }).catch(() => {});
  };
  setInterval(vider, 500);
  addEventListener("pagehide", vider);

  // Où passe l'attente : la fin de chaque étape, les gels de la page, et ce que le réseau a porté avant la première image.
  const gels = [];
  let battement = performance.now();
  const battre = setInterval(() => {
    const maintenant = performance.now();
    if (maintenant - battement > 400) gels.push([Math.round(battement), Math.round(maintenant - battement)]);
    battement = maintenant;
  }, 50);
  // Sans JIT (le mode Isolement d'iOS le coupe), le JavaScript va dix à trente fois moins vite : 300 000 tours prennent alors des dizaines de millisecondes au lieu d'une.
  function dureeDUneBoucle() {
    const debut = performance.now();
    let somme = 0;
    for (let i = 0; i < 3e5; i++) somme += Math.sqrt(i) * 0.5;
    return somme > 0 && +(performance.now() - debut).toFixed(1);
  }
  function raconterLOuverture() {
    clearInterval(battre);
    const etapes = {};
    for (const { name, startTime } of performance.getEntriesByType("mark")) if (name.startsWith("ouverture:")) etapes[name.slice(10)] ??= Math.round(startTime);
    const recus = performance.getEntriesByType("resource").filter((r) => r.responseEnd > 0 && r.responseEnd <= window.__voileLeve);
    const temple = recus.find((r) => r.name.includes("temple.glb"));
    noter("ouverture", { voile: Math.round(window.__voileLeve), etapes, gels, banc: window.__banc, boucles: [1, 2, 3, 4].map(dureeDUneBoucle),
                         mo: +(recus.reduce((somme, r) => somme + r.encodedBodySize, 0) / 1048576).toFixed(1),
                         temple: temple && [Math.round(temple.startTime), Math.round(temple.responseEnd)], dernier: Math.round(Math.max(...recus.map((r) => r.responseEnd))) });
  }

  // Un doigt qui se pose sans que la tête tourne : le verrou que ce journal cherchait.
  for (const type of ["pointerdown", "pointerup", "pointercancel"]) addEventListener(type, (e) => {
    if (e.pointerType === "touch") noter("doigt", { geste: type, id: e.pointerId, premier: e.isPrimary, x: Math.round(e.clientX), y: Math.round(e.clientY), sur: e.target.id || e.target.tagName });
  }, true);
  document.addEventListener("visibilitychange", () => { noter("onglet", { cache: document.hidden }); vider(); });

  const texte = (v) => {
    if (v instanceof Error) return `${v.message}\n${v.stack ?? ""}`;
    if (typeof v === "object") { try { return JSON.stringify(v).slice(0, 500); } catch { return String(v); } }
    return String(v);
  };
  for (const niveau of ["log", "info", "warn", "error"]) {
    const original = console[niveau].bind(console);
    console[niveau] = (...args) => {
      noter("console", { niveau, message: args.map(texte).join(" ").slice(0, 2000) });
      original(...args);
    };
  }
  addEventListener("error", (e) => noter("erreur", { message: e.message, source: `${e.filename}:${e.lineno}:${e.colno}`,
                                                     pile: e.error?.stack?.slice(0, 2000) }));
  addEventListener("unhandledrejection", (e) => noter("rejet", { message: texte(e.reason).slice(0, 2000) }));

  // La mémoire GPU que la page réserve, estimée à chaque allocation : c'est elle qui fait perdre le contexte sur iPhone.
  const octets = { textures: 0, tampons: 0, rendus: 0 };
  const tailles = new Map();
  // `?budget=<Mo>` : le contexte tombe dès que la page en réserve davantage — la limite qu'un vieil iPad a et que le simulateur n'a pas.
  const budget = (Number(new URLSearchParams(location.search).get("budget")) || Infinity) * 1048576;
  let retirerLeContexte = null;
  const compter = (famille, objet, taille, forme = "") => {
    if (!objet) return;
    octets[famille] += taille - (tailles.get(objet)?.taille ?? 0);
    tailles.set(objet, { famille, taille, forme });
    if (octets.textures + octets.tampons + octets.rendus > budget) retirerLeContexte?.();
  };
  const oublier = (famille, objet) => {
    if (!objet || !tailles.has(objet)) return;
    octets[famille] -= tailles.get(objet).taille;
    tailles.delete(objet);
  };
  window.__allocation = (objet) => tailles.get(objet);
  // Les plus grosses allocations vivantes, pour savoir qui paie la mémoire.
  window.__allocations = (n = 30) => [...tailles.values()].sort((a, b) => b.taille - a.taille).slice(0, n)
    .map(({ famille, taille, forme }) => `${famille} ${(taille / 1048576).toFixed(1)} Mo ${forme}`);
  const ASTC_4x4 = 0x93b0, ASTC_4x4_SRGB = 0x93d0;
  const parTexel = (gl, format) => {
    const f = {
      [gl.RGBA8]: 4, [gl.SRGB8_ALPHA8]: 4, [gl.RGBA16F]: 8, [gl.RGBA32F]: 16, [gl.R8]: 1, [gl.RG8]: 2,
      [gl.R16F]: 2, [gl.RG16F]: 4, [gl.R32F]: 4, [gl.DEPTH_COMPONENT24]: 4, [gl.DEPTH24_STENCIL8]: 4,
      [gl.DEPTH_COMPONENT16]: 2, [gl.DEPTH_COMPONENT32F]: 4, [gl.RGB8]: 4, [gl.RGBA]: 4, [gl.RGB]: 4,
      [ASTC_4x4]: 1, [ASTC_4x4_SRGB]: 1,
    }[format];
    return f ?? 4;
  };
  let appels = 0, triangles = 0, perdu = false;
  // Ce qu'une image rendue à la main a tracé : remis à zéro par l'appel.
  window.__compter = (rendre) => {
    const a0 = appels, t0 = triangles;
    rendre();
    return { appels: appels - a0, triangles: Math.round(triangles - t0) };
  };

  function instrumenter(gl, toile) {
    if (gl.__sonde) return;
    gl.__sonde = true;
    // Le banc de `qualite.js` jette son contexte, sur une toile jamais posée dans la page : ce n'est pas une perte.
    toile.addEventListener("webglcontextlost", () => { if (!toile.isConnected) return; perdu = true; noter("contexte_perdu", { ...memoire() }); vider(); });
    toile.addEventListener("webglcontextrestored", () => {
      perdu = false;
      tailles.clear();
      for (const famille in octets) octets[famille] = 0;
      noter("contexte_rendu", {});
    });
    const liee = (cible) => gl.getParameter({ [gl.TEXTURE_2D]: gl.TEXTURE_BINDING_2D, [gl.TEXTURE_CUBE_MAP]: gl.TEXTURE_BINDING_CUBE_MAP,
      [gl.TEXTURE_3D]: gl.TEXTURE_BINDING_3D, [gl.TEXTURE_2D_ARRAY]: gl.TEXTURE_BINDING_2D_ARRAY }[cible] ?? gl.TEXTURE_BINDING_2D);
    const envelopper = (nom, avant) => {
      const original = gl[nom].bind(gl);
      gl[nom] = (...args) => { avant?.(...args); return original(...args); };
      return original;
    };
    envelopper("texStorage2D", (cible, niveaux, format, l, h) => {
      const faces = cible === gl.TEXTURE_CUBE_MAP ? 6 : 1;
      compter("textures", liee(cible), l * h * parTexel(gl, format) * faces * (niveaux > 1 ? 4 / 3 : 1), `${l}x${h}x${faces} f${format} n${niveaux}`);
    });
    envelopper("texStorage3D", (cible, _niveaux, format, l, h, p) => compter("textures", liee(cible), l * h * p * parTexel(gl, format)));
    envelopper("texImage2D", (cible, niveau, format, ...reste) => {
      if (niveau !== 0) return;
      const [l, h] = reste.length > 3 ? reste : [reste[2]?.width ?? 0, reste[2]?.height ?? 0];
      const faces = cible >= gl.TEXTURE_CUBE_MAP_POSITIVE_X && cible <= gl.TEXTURE_CUBE_MAP_NEGATIVE_Z ? 6 : 1;
      const texture = liee(faces === 6 ? gl.TEXTURE_CUBE_MAP : cible);
      if (faces === 6 && cible !== gl.TEXTURE_CUBE_MAP_POSITIVE_X) return;
      compter("textures", texture, l * h * parTexel(gl, format) * faces * 4 / 3, `${l}x${h}x${faces} f${format} img`);
    });
    envelopper("deleteTexture", (t) => oublier("textures", t));
    envelopper("bufferData", (cible, taille) => {
      const liaison = cible === gl.ELEMENT_ARRAY_BUFFER ? gl.ELEMENT_ARRAY_BUFFER_BINDING
        : cible === gl.ARRAY_BUFFER ? gl.ARRAY_BUFFER_BINDING : null;
      if (liaison === null) return;
      compter("tampons", gl.getParameter(liaison), typeof taille === "number" ? taille : taille?.byteLength ?? 0, cible === gl.ELEMENT_ARRAY_BUFFER ? "index" : "sommets");
    });
    envelopper("deleteBuffer", (b) => oublier("tampons", b));
    envelopper("renderbufferStorageMultisample", (_c, prises, format, l, h) =>
      compter("rendus", gl.getParameter(gl.RENDERBUFFER_BINDING), l * h * Math.max(prises, 1) * parTexel(gl, format), `${l}x${h} x${prises} f${format}`));
    envelopper("renderbufferStorage", (_c, format, l, h) =>
      compter("rendus", gl.getParameter(gl.RENDERBUFFER_BINDING), l * h * parTexel(gl, format), `${l}x${h} f${format}`));
    envelopper("deleteRenderbuffer", (r) => oublier("rendus", r));
    envelopper("drawElements", (mode, n) => { appels++; if (mode === gl.TRIANGLES) triangles += n / 3; });
    envelopper("drawArrays", (mode, _p, n) => { appels++; if (mode === gl.TRIANGLES) triangles += n / 3; });
    envelopper("drawElementsInstanced", (mode, n, _t, _o, k) => { appels++; if (mode === gl.TRIANGLES) triangles += n / 3 * k; });
    // `?perte=<n>` : le contexte tombe au n-ième nuanceur, en pleine compilation — le crash qu'un iPhone fait au lancement.
    const perteAu = Number(new URLSearchParams(location.search).get("perte")) || Infinity;
    let nuanceurs = 0;
    const createShader = gl.createShader.bind(gl);
    gl.createShader = (type) => {
      if (++nuanceurs === perteAu) gl.getExtension("WEBGL_lose_context").loseContext();
      const s = createShader(type);
      if (!s) noter("shader_nul", { perdu: gl.isContextLost(), ...memoire() });
      return s;
    };
    // `?froid` : des nuanceurs que l'appareil n'a jamais vus, sans quoi son cache cache le coût d'un premier chargement.
    if (new URLSearchParams(location.search).has("froid")) {
      const envoyer = gl.shaderSource.bind(gl), jeton = 1 + Math.floor(Math.random() * 1e6);
      gl.shaderSource = (nuanceur, source) => envoyer(nuanceur, gl.getShaderParameter(nuanceur, gl.SHADER_TYPE) === gl.FRAGMENT_SHADER
        ? source.replace(/void main\s*\(\s*(void)?\s*\)\s*\{/, `$& if (gl_FragCoord.x < -${jeton}.0) discard;`) : source);
    }
    // `?autopsie` : chaque programme se nomme au journal puis se lie sans attendre — le dernier nommé sans « programme_lie » est celui qui fait tomber le contexte.
    if (new URLSearchParams(location.search).has("autopsie")) {
      const sources = new WeakMap(), fragments = new WeakMap(), sommets = new WeakMap();
      window.__programmes ??= [];
      envelopper("shaderSource", (nuanceur, source) => sources.set(nuanceur, source));
      envelopper("attachShader", (programme, nuanceur) => {
        (gl.getShaderParameter(nuanceur, gl.SHADER_TYPE) === gl.FRAGMENT_SHADER ? fragments : sommets).set(programme, sources.get(nuanceur) ?? "");
      });
      const lier = gl.linkProgram.bind(gl);
      const pause = Number(new URLSearchParams(location.search).get("autopsie"));
      let rang = 0;
      gl.linkProgram = (programme) => {
        const fragment = fragments.get(programme) ?? "";
        noter("programme", { rang: ++rang, nom: /#define SHADER_NAME (\S+)/.exec(fragment)?.[1], matiere: /#define SHADER_TYPE (\S+)/.exec(fragment)?.[1],
                             octets: fragment.length, definitions: (fragment.match(/^#define \w+/gm) ?? []).map((d) => d.slice(8)).join(" ") });
        vider();
        window.__programmes.push({ sommet: sommets.get(programme), fragment });
        lier(programme);
        const lie = gl.getProgramParameter(programme, gl.LINK_STATUS);
        noter("programme_lie", { rang, lie, perdu: gl.isContextLost() });
        for (const fin = performance.now() + pause; performance.now() < fin;);
      };
    }
    // Le coût d'une image entière, GPU compris : la lecture d'un pixel attend que tout soit tracé. Médiane de `n` images.
    // Le coût d'une image en régime, GPU compris : `n` images enchaînées, puis la lecture d'un pixel d'une
    // cible à part attend que toutes soient tracées. Le plus lent de CPU et GPU fixe ce débit.
    let temoin = null;
    const attendreLeGPU = () => {
      if (!temoin) {
        const t = gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, 1, 1);
        temoin = gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER, temoin);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, temoin);
      gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    };
    window.__chrono = (n = 60) => {
      window.__rendre();
      attendreLeGPU();
      const t0 = performance.now();
      for (let i = 0; i < n; i++) window.__rendre();
      attendreLeGPU();
      return +((performance.now() - t0) / n).toFixed(2);
    };
    // Ce qu'un iPhone à court de mémoire fait subir à la page, à la demande.
    // iOS rend parfois le contexte qu'il a retiré : ce que la page devient alors se vérifie ici.
    const perte = gl.getExtension("WEBGL_lose_context");
    retirerLeContexte = () => { if (!gl.isContextLost()) perte.loseContext(); };
    window.__perdreContexte = () => perte.loseContext();
    window.__restituerContexte = () => perte.restoreContext();
    noter("contexte", { version: gl.getParameter(gl.VERSION), rendu: gl.getParameter(gl.RENDERER),
                        maxTexture: gl.getParameter(gl.MAX_TEXTURE_SIZE), samples: gl.getParameter(gl.MAX_SAMPLES),
                        floatColor: !!gl.getExtension("EXT_color_buffer_float"), halfColor: !!gl.getExtension("EXT_color_buffer_half_float"),
                        floatBlend: !!gl.getExtension("EXT_float_blend"), parallele: !!gl.getExtension("KHR_parallel_shader_compile"),
                        banc: window.__banc ?? null, largeur: toile.width, hauteur: toile.height, dpr: devicePixelRatio });
  }
  const getContext = HTMLCanvasElement.prototype.getContext;
  HTMLCanvasElement.prototype.getContext = function (type, ...reste) {
    const gl = getContext.call(this, type, ...reste);
    if (gl && /webgl/.test(type)) instrumenter(gl, this);
    return gl;
  };
  const mo = (n) => +(n / 1048576).toFixed(1);
  const memoire = () => ({ texturesMo: mo(octets.textures), tamponsMo: mo(octets.tampons), rendusMo: mo(octets.rendus),
                           totalMo: mo(octets.textures + octets.tampons + octets.rendus) });

  // Le rythme : chaque intervalle entre deux images, résumé toutes les deux secondes.
  let durees = [], derniere = performance.now(), appelsParImage = [], trianglesParImage = [];
  const image = (maintenant) => {
    durees.push(maintenant - derniere);
    derniere = maintenant;
    appelsParImage.push(appels);
    trianglesParImage.push(triangles);
    appels = 0;
    triangles = 0;
    requestAnimationFrame(image);
  };
  requestAnimationFrame(image);
  const quantile = (t, q) => t.length ? t[Math.min(t.length - 1, Math.floor(q * t.length))] : 0;
  const moyenne = (t) => t.length ? t.reduce((a, b) => a + b, 0) / t.length : 0;
  window.__rythme = [];
  setInterval(() => {
    if (!durees.length) return;
    const tri = [...durees].sort((a, b) => a - b);
    const etat = (() => { try { return window.__etat?.(); } catch { return null; } })();
    const mesure = {
      ips: +(1000 / moyenne(durees)).toFixed(1), p50: +quantile(tri, 0.5).toFixed(1), p95: +quantile(tri, 0.95).toFixed(1),
      max: +tri[tri.length - 1].toFixed(1), saccades: durees.filter((d) => d > 50).length,
      appels: Math.round(moyenne(appelsParImage)), triangles: Math.round(moyenne(trianglesParImage)),
      ...memoire(), perdu, echelle: etat?.echelle, lieu: etat?.lieu, pret: !!window.__pret,
    };
    window.__rythme.push(mesure);
    noter("rythme", mesure);
    durees = []; appelsParImage = []; trianglesParImage = [];
  }, 2000);

  // Ce que ordre.py demande : un corps de fonction asynchrone, dont le retour revient au terminal.
  const Asynchrone = Object.getPrototypeOf(async () => {}).constructor;
  async function ecouter() {
    for (;;) {
      try {
        const r = await fetch(`/__ordre?client=${client}&ua=${ua}`);
        if (r.status !== 200) continue;
        const { id, code } = await r.json();
        let resultat, erreur;
        try { resultat = await new Asynchrone(code)(); } catch (e) { erreur = texte(e); }
        await fetch("/__resultat", { method: "POST", body: JSON.stringify({ id, resultat, erreur }) });
      } catch {
        await new Promise((r) => setTimeout(r, 1000));
      }
    }
  }
  ecouter();
  noter("demarrage", { url: location.href, navigateur: navigator.userAgent, ecran: `${innerWidth}x${innerHeight}@${devicePixelRatio}` });
})();
