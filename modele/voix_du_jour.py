"""Fait dire par ElevenLabs les gestes de la journée, que visite/voix_du_jour.js joue quand ils commencent.

    python3 modele/voix_du_jour.py                                  # ce qui reste à dire et combien de caractères ; n'appelle rien
    python3 modele/voix_du_jour.py --generer --langue fr --seulement payis,barkai
    python3 modele/voix_du_jour.py --generer --voix fr=<id> --voix he=<id>

Écrit visite/voix/<langue>/<phrase>.mp3 et visite/voix.json, l'empreinte de chaque phrase dite :
un texte retouché ou une autre voix la change, et seule cette phrase se redit.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
VISITE = RACINE / "visite"
REGISTRE = VISITE / "voix.json"
LANGUES = ("fr", "en", "he")
API = "https://api.elevenlabs.io/v1/text-to-speech"
A_LA_FOIS = 3
MODELE = "eleven_v4"               # il suit une consigne de jeu ; le multilingue v2 ne dit pas l'hébreu
FORMAT = "mp3_44100_64"
CONSIGNE = "[Engaged tour guide, quick flowing delivery, short pauses]"
PETER, JOSH, ROEE = "GgV5QStPLpmkN7FOHJtY", "nzFihrBIvB34imQBuxub", "54VrwgCiq9f5XaDtdWNK"
VOIX = {"fr": PETER, "en": JOSH, "he": ROEE}

RENVOI = re.compile(r"\s*\([^)]*\d[^)]*\)")


def lire(nom):
    return json.loads((VISITE / nom).read_text(encoding="utf-8"))


def a_dire(texte):
    """Un renvoi entre parenthèses, « (Yoma 25a) », se lit et ne se dit pas."""
    return RENVOI.sub("", texte).strip()


def phrases(langue):
    """Chaque geste d'une avoda ; d'un service qui n'en joue aucune, son récit."""
    dites = {f"{avoda}_{rang}": a_dire(geste["texte"][langue])
             for avoda, fiche in lire("avodot.json").items() for rang, geste in enumerate(fiche["etapes"])}
    tamid = next(p for p in lire("parcours.json")["parcours"] if p["id"] == "tamid")
    stations = {station["id"]: station for station in tamid["stations"]}
    for service in lire("journee.json")["services"]:
        if "avoda" not in service:
            dites[service["id"]] = a_dire({**stations.get(service.get("station"), {}), **service}["texte"][langue])
    return dites


def empreinte(texte, voix):
    return hashlib.sha256(f"{MODELE}|{FORMAT}|{CONSIGNE}|{voix}|{texte}".encode()).hexdigest()[:8]


def clef_api():
    if clef := os.environ.get("ELEVENLABS_API_KEY"):
        return clef
    env = RACINE / ".env"
    for ligne in env.read_text(encoding="utf-8").splitlines() if env.exists() else []:
        if ligne.startswith("ELEVENLABS_API_KEY="):
            return ligne.split("=", 1)[1].strip().strip("\"'")
    sys.exit("ELEVENLABS_API_KEY absente de l'environnement et de .env")


def dire(texte, langue, voix, clef):
    corps = {"text": f"{CONSIGNE} {texte}", "model_id": MODELE, "language_code": langue, "voice_settings": {"stability": 0.5}}
    demande = urllib.request.Request(f"{API}/{voix}?output_format={FORMAT}", method="POST", data=json.dumps(corps).encode(),
                                     headers={"xi-api-key": clef, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(demande, timeout=180) as reponse:
            return reponse.read()
    except urllib.error.HTTPError as erreur:
        sys.exit(f"ElevenLabs {erreur.code}\n{erreur.read().decode('utf-8', 'replace')[:800]}")


def restantes(langue, voix, registre, seulement):
    """Ce qui n'a pas encore été dit sous cette voix, parmi les avodot demandées."""
    return {phrase: texte for phrase, texte in phrases(langue).items()
            if (not seulement or re.sub(r"_\d+$", "", phrase) in seulement)
            and registre.get(langue, {}).get(phrase) != empreinte(texte, voix)}


def generer(langue, voix, registre, manquantes, clef):
    dossier = VISITE / "voix" / langue
    dossier.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(A_LA_FOIS) as pool:
        enregistrements = pool.map(lambda texte: dire(texte, langue, voix, clef), manquantes.values())
        try:
            for (phrase, texte), son in zip(manquantes.items(), enregistrements):
                (dossier / f"{phrase}.mp3").write_bytes(son)
                registre.setdefault(langue, {})[phrase] = empreinte(texte, voix)
                # À chaque phrase : un lot interrompu ne repaie pas ce qu'il a déjà dit.
                REGISTRE.write_text(json.dumps(registre, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                print(f"{langue} {phrase}", flush=True)
        finally:
            pool.shutdown(cancel_futures=True)


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--generer", action="store_true", help="appelle ElevenLabs : payant")
    options.add_argument("--langue", choices=LANGUES, action="append")
    options.add_argument("--seulement", type=lambda noms: set(noms.split(",")), default=set())
    options.add_argument("--voix", action="append", default=[], metavar="LANGUE=ID")
    choix = options.parse_args()
    voix_de = VOIX | dict(paire.split("=", 1) for paire in choix.voix)
    registre = lire("voix.json")
    clef = clef_api() if choix.generer else None
    for langue in choix.langue or LANGUES:
        voix = voix_de[langue]
        manquantes = restantes(langue, voix, registre, choix.seulement)
        print(f"{langue} : {len(manquantes)} phrases à dire, {sum(len(f"{CONSIGNE} {texte}") for texte in manquantes.values())} caractères, consigne comprise")
        if choix.generer:
            generer(langue, voix, registre, manquantes, clef)


main()
