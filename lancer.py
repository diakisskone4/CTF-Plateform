"""Lance la plateforme et le serveur d'épreuves.

  python lancer.py        sur cet ordinateur seulement (pour tester)
  python lancer.py vpn    aussi pour les joueurs connectés au VPN
"""
import argparse
import socket
import subprocess
import sys
import threading
import time

from waitress import serve

import config


def adresse_disponible(ip, port):
    with socket.socket() as s:
        try:
            s.bind((ip, port))
        except OSError:
            return False
    return True


def ecoute(port, vpn):
    adresses = ["127.0.0.1"] + ([config.IP_VPN] if vpn else [])
    return " ".join(f"{a}:{port}" for a in adresses)


def surveiller_epreuves(vpn):
    """Le serveur d'épreuves est un processus à part, relancé s'il s'arrête."""
    commande = [sys.executable, __file__, "--epreuves"] + (["vpn"] if vpn else [])
    while True:
        processus = subprocess.Popen(commande, stdin=subprocess.PIPE)
        processus.wait()
        time.sleep(2)


def mourir_avec_le_parent():
    sys.stdin.buffer.read()  # se termine quand le processus principal disparaît
    import os
    os._exit(0)


def main():
    p = argparse.ArgumentParser(description="Lance le CTF")
    p.add_argument("mode", nargs="?", choices=["local", "vpn"], default="local")
    p.add_argument("--epreuves", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args()
    vpn = args.mode == "vpn"
    config.charger_flags()
    if not args.epreuves:
        # Épreuves ajoutées au catalogue depuis l'installation : flags et fichiers créés ici,
        # avant le démarrage des deux serveurs.
        import installer
        if n := installer.completer():
            print(f"{n} nouvelle(s) épreuve(s) ajoutée(s) au CTF. Solutions : data/SOLUTIONS.md")
    if not (config.RACINE / "plateforme" / "web" / "index.html").exists():
        raise SystemExit("Interface React absente. Lancez : cd frontend, npm install, npm run build")

    if args.epreuves:
        from epreuves.serveur import app
        threading.Thread(target=mourir_avec_le_parent, daemon=True).start()
        serve(app, listen=ecoute(config.PORT_EPREUVES, vpn), threads=16, ident=None)
        return

    if vpn and not adresse_disponible(config.IP_VPN, 0):
        raise SystemExit(f"L'adresse VPN {config.IP_VPN} n'existe pas sur cet ordinateur.\n"
                         "Activez d'abord le tunnel WireGuard « ctf-serveur » (voir README.md).")
    for port in (config.PORT_PLATEFORME, config.PORT_EPREUVES):
        if not adresse_disponible("127.0.0.1", port):
            raise SystemExit(f"Le port {port} est déjà utilisé. Le CTF tourne peut-être déjà.")

    from plateforme import db
    from plateforme.app import app
    cx = db.connexion()
    db.synchroniser_marqueur(db.lire(cx, "etat"))
    cx.close()

    threading.Thread(target=surveiller_epreuves, args=(vpn,), daemon=True).start()
    print(f"Professeur : http://127.0.0.1:{config.PORT_PLATEFORME}")
    if vpn:
        print(f"Joueurs    : http://{config.IP_VPN}:{config.PORT_PLATEFORME}")
    print("Ctrl+C pour arrêter.", flush=True)
    serve(app, listen=ecoute(config.PORT_PLATEFORME, vpn), threads=16, ident=None)


if __name__ == "__main__":
    main()
