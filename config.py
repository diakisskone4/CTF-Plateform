"""Réglages communs à toute la plateforme."""
import json
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("CTF_DATA", RACINE / "data"))
FICHIERS = DATA / "fichiers"
BASE = DATA / "ctf.sqlite3"
FLAGS = DATA / "flags.json"
SECRET = DATA / "secret.key"
# Présent uniquement quand le CTF est ouvert ou terminé : le serveur
# d'épreuves le consulte pour rester fermé avant le départ.
MARQUEUR_OUVERT = DATA / "ouvert"

NOM_CTF = "CTF Étudiants"
PORT_PLATEFORME = 8000
PORT_EPREUVES = 8001
IP_VPN = "10.66.0.1"


def charger_flags():
    if not FLAGS.exists():
        raise SystemExit("Flags introuvables. Lancez d'abord : python installer.py")
    return json.loads(FLAGS.read_text(encoding="utf-8"))
