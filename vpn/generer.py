"""Crée les configurations WireGuard du serveur et des joueurs.

  python vpn/generer.py --adresse 203.0.113.10 --joueurs 30

--adresse : adresse IP (ou nom) à laquelle les étudiants joignent le serveur.
Relancer la commande conserve les clés existantes : utile pour ajouter des
joueurs ou changer d'adresse.
"""
import argparse
import base64
import json
import re
import secrets
from pathlib import Path

from cryptography.hazmat.primitives import serialization as s
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey

DOSSIER = Path(__file__).resolve().parent / "configs"
RESEAU, PORT = "10.66.0", 51820


def paire():
    cle = X25519PrivateKey.generate()
    prive = cle.private_bytes(s.Encoding.Raw, s.PrivateFormat.Raw, s.NoEncryption())
    public = cle.public_key().public_bytes(s.Encoding.Raw, s.PublicFormat.Raw)
    return {"prive": base64.b64encode(prive).decode(), "public": base64.b64encode(public).decode()}


def generer(adresse, nombre, dossier=DOSSIER):
    dossier.mkdir(parents=True, exist_ok=True)
    fichier_cles = dossier / "cles.json"
    cles = (json.loads(fichier_cles.read_text()) if fichier_cles.exists()
            else {"serveur": paire(), "joueurs": []})
    while len(cles["joueurs"]) < nombre:
        cles["joueurs"].append(
            {**paire(), "partage": base64.b64encode(secrets.token_bytes(32)).decode()})
    fichier_cles.write_text(json.dumps(cles, indent=1))

    serveur = [f"[Interface]\nPrivateKey = {cles['serveur']['prive']}\n"
               f"Address = {RESEAU}.1/24\nListenPort = {PORT}\n"]
    for i, c in enumerate(cles["joueurs"], 1):
        ip = f"{RESEAU}.{i + 1}/32"
        serveur.append(f"# joueur{i:03}\n[Peer]\nPublicKey = {c['public']}\n"
                       f"PresharedKey = {c['partage']}\nAllowedIPs = {ip}\n")
        # AllowedIPs limité au serveur : le trafic Internet de l'étudiant reste hors du VPN.
        (dossier / f"ctf-joueur{i:03}.conf").write_text(
            f"[Interface]\nPrivateKey = {c['prive']}\nAddress = {ip}\n\n"
            f"[Peer]\nPublicKey = {cles['serveur']['public']}\nPresharedKey = {c['partage']}\n"
            f"Endpoint = {adresse}:{PORT}\nAllowedIPs = {RESEAU}.1/32\nPersistentKeepalive = 25\n",
            newline="\n")
    (dossier / "ctf-serveur.conf").write_text("\n".join(serveur), newline="\n")
    return len(cles["joueurs"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Crée les configurations VPN")
    p.add_argument("--adresse", required=True, help="IP ou nom du serveur, sans le port")
    p.add_argument("--joueurs", type=int, required=True, help="nombre de joueurs (1 à 250)")
    args = p.parse_args()
    if not 1 <= args.joueurs <= 250:
        p.error("le nombre de joueurs doit être compris entre 1 et 250")
    if not re.fullmatch(r"[A-Za-z0-9.-]+", args.adresse):
        p.error("adresse invalide : indiquez une IPv4 ou un nom de domaine, sans port")
    n = generer(args.adresse, args.joueurs)
    print(f"{n} configurations de joueurs et ctf-serveur.conf sont dans {DOSSIER}\n"
          "Donnez à chaque étudiant UN fichier ctf-joueurXXX.conf différent.\n"
          "Gardez ctf-serveur.conf et cles.json pour vous.")
