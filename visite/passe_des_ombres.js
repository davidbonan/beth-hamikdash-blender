// Three refait sa passe d'ombres quand un contexte perdu revient : ce qu'on y avait greffé se perdait, et le toit du Heikhal, voilé à l'œil, manquait aux sondes et aux ombres.
const greffes = [];

function greffer(passe, greffe) {
  const tracer = passe.render.bind(passe);
  passe.render = (...tracees) => greffe(tracer, ...tracees);
}

/** `greffe(tracer, lampes, vue, oeil)` prend la place de la passe d'ombres ; `tracer` mène à celle qu'elle enveloppe. */
export function grefferSurLesOmbres(renderer, greffe) {
  greffes.push(greffe);
  greffer(renderer.shadowMap, greffe);
}

export function regrefferLesOmbres(renderer) {
  for (const greffe of greffes) greffer(renderer.shadowMap, greffe);
}
