"""Prépare le CTF : flags, fichiers d'épreuves, base et compte professeur.

  python installer.py                  première installation, ou ajout des
                                       nouvelles épreuves à un CTF installé
  python installer.py --reinitialiser  nouveau CTF (l'ancien est mis de côté)
"""
import argparse
import json
import secrets
import time

from werkzeug.security import generate_password_hash

import config
from epreuves import fichiers
from epreuves.catalogue import EPREUVES, TOTAL


def nouveau_flag(e):
    return f"CTF{{{e['mot']}_{secrets.token_hex(4)}}}"


def ecrire_solutions(flags):
    lignes = ["# Solutions (professeur uniquement)", ""]
    for e in EPREUVES:
        lignes += [f"## {e['titre']} ({e['categorie']}, {e['points']} points)", "",
                   f"Flag : `{flags[e['slug']]}`", "", e["solution"], ""]
    (config.DATA / "SOLUTIONS.md").write_text("\n".join(lignes), encoding="utf-8")


def completer():
    """Ajoute les épreuves nouvelles du catalogue à un CTF installé.

    Les flags existants, les joueurs et les points sont conservés.
    Renvoie le nombre d'épreuves ajoutées.
    """
    flags = json.loads(config.FLAGS.read_text(encoding="utf-8"))
    manquantes = [e for e in EPREUVES if e["slug"] not in flags]
    if not manquantes:
        return 0
    for e in manquantes:
        flags[e["slug"]] = nouveau_flag(e)
    fichiers.generer(config.FICHIERS, flags)
    ecrire_solutions(flags)
    config.FLAGS.write_text(json.dumps(flags, indent=2), encoding="utf-8")
    return len(manquantes)


def installer():
    from plateforme import db

    config.DATA.mkdir(parents=True)
    flags = {e["slug"]: nouveau_flag(e) for e in EPREUVES}
    config.SECRET.write_bytes(secrets.token_bytes(32))
    fichiers.generer(config.FICHIERS, flags)
    ecrire_solutions(flags)

    mdp, code = secrets.token_urlsafe(12), secrets.token_hex(4)
    db.creer()
    cx = db.connexion()
    with cx:
        cx.execute("INSERT INTO joueurs (pseudo, mdp, admin) VALUES ('professeur', ?, 1)",
                   (generate_password_hash(mdp),))
        db.ecrire(cx, "etat", "attente")
        db.ecrire(cx, "code", code)
    cx.close()
    acces = (f"Compte professeur : professeur\nMot de passe       : {mdp}\n"
             f"Code d'inscription à donner aux étudiants : {code}\n")
    (config.DATA / "ACCES_PROFESSEUR.txt").write_text(acces, encoding="utf-8")
    # Écrit en dernier : sa présence signale une installation complète.
    config.FLAGS.write_text(json.dumps(flags, indent=2), encoding="utf-8")
    print(f"{len(EPREUVES)} flags créés, {TOTAL} points au total.\n\n{acces}\n"
          f"Ces accès sont aussi dans {config.DATA / 'ACCES_PROFESSEUR.txt'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Prépare le CTF")
    p.add_argument("--reinitialiser", action="store_true",
                   help="crée un nouveau CTF et met l'ancien de côté")
    args = p.parse_args()
    if config.DATA.exists():
        if config.FLAGS.exists() and not args.reinitialiser:
            n = completer()
            raise SystemExit(
                (f"{n} nouvelle(s) épreuve(s) ajoutée(s), {len(EPREUVES)} au total ({TOTAL} points). "
                 "Joueurs et points conservés. Redémarrez le serveur.\n" if n else
                 "Le CTF est déjà installé et à jour.\n")
                + "Pour repartir de zéro, arrêtez le serveur puis lancez : python installer.py --reinitialiser")
        sauvegarde = config.DATA.with_name(f"data-sauvegarde-{time.strftime('%Y%m%d-%H%M%S')}")
        try:
            config.DATA.rename(sauvegarde)
        except PermissionError:
            raise SystemExit("Le dossier data est utilisé. Arrêtez d'abord le serveur.")
        print(f"Ancien CTF conservé dans {sauvegarde}")
    installer()
