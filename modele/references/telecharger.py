"""python3 modele/references/telecharger.py [--toutes] — remet les photographies de references.json dans render/realisme/references/,
et ses ciels HDR (Poly Haven) dans render/realisme/ciels/.

Une image déjà là n'est pas retéléchargée, sauf avec --toutes. Le fichier vient de Wikimedia Commons par Special:FilePath,
en 1280 px de large : assez pour juger une matière, sans alourdir. Wikimedia limite le débit : une image toutes les deux
secondes, et une reprise après un refus.
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
DESTINATION = ICI.parents[1] / "render" / "realisme" / "references"
CIELS = ICI.parents[1] / "render" / "realisme" / "ciels"
LARGEUR = 1280
AGENT = "avoda-references/1.0 (script de reprise des références photographiques)"


def adresse(titre):
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{urllib.parse.quote(titre[len('File:'):])}?width={LARGEUR}"


def telecharger(url, chemin, essais=4):
    for essai in range(essais):
        try:
            requete = urllib.request.Request(url, headers={"User-Agent": AGENT})
            with urllib.request.urlopen(requete, timeout=60) as reponse:
                chemin.write_bytes(reponse.read())
            return True
        except urllib.error.HTTPError as erreur:
            if erreur.code not in (429, 503):
                print(f"  {chemin.name} : HTTP {erreur.code}")
                return False
            time.sleep(10 * (essai + 1))
    return False


def main():
    toutes = "--toutes" in sys.argv
    catalogue = json.loads((ICI / "references.json").read_text())
    references = catalogue["references"]
    DESTINATION.mkdir(parents=True, exist_ok=True)
    manquees = 0
    for ref in references:
        chemin = DESTINATION / ref["fichier"]
        if chemin.exists() and not toutes:
            continue
        print(f"{ref['famille']:<11} {ref['fichier']}  ({ref['licence']}, {ref['auteur']})")
        manquees += not telecharger(adresse(ref["titre"]), chemin)
        time.sleep(2)
    print(f"{len(references) - manquees}/{len(references)} références dans {DESTINATION}")
    CIELS.mkdir(parents=True, exist_ok=True)
    for ciel in catalogue.get("ciels", []):
        chemin = CIELS / ciel["fichier"]
        if chemin.exists() and not toutes:
            continue
        print(f"ciel        {ciel['fichier']}  ({ciel['licence']}, {ciel['auteur']})")
        telecharger(ciel["url"], chemin)


if __name__ == "__main__":
    main()
