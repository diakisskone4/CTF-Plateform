"""Base SQLite : comptes, réglages, flags trouvés, tentatives."""
import sqlite3

import config
from epreuves.catalogue import PAR_SLUG

SCHEMA = """
CREATE TABLE IF NOT EXISTS joueurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    pseudo TEXT NOT NULL UNIQUE COLLATE NOCASE,
    mdp TEXT NOT NULL,
    admin INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS reussites (
    joueur_id INTEGER NOT NULL REFERENCES joueurs(id) ON DELETE CASCADE,
    slug TEXT NOT NULL,
    quand TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now')),
    UNIQUE (joueur_id, slug)  -- un flag ne rapporte ses points qu'une fois
);
CREATE TABLE IF NOT EXISTS tentatives (
    id INTEGER PRIMARY KEY,
    joueur_id INTEGER NOT NULL REFERENCES joueurs(id) ON DELETE CASCADE,
    slug TEXT NOT NULL,
    reponse TEXT NOT NULL,
    exact INTEGER NOT NULL,
    quand TEXT NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
);
CREATE INDEX IF NOT EXISTS tentatives_joueur ON tentatives (joueur_id, quand);
CREATE TABLE IF NOT EXISTS reglages (cle TEXT PRIMARY KEY, valeur TEXT NOT NULL);
"""

ETATS = ("attente", "ouvert", "termine")


def connexion():
    cx = sqlite3.connect(config.BASE, timeout=10)
    cx.row_factory = sqlite3.Row
    cx.execute("PRAGMA foreign_keys = ON")
    return cx


def creer():
    with connexion() as cx:
        cx.execute("PRAGMA journal_mode = WAL")
        cx.executescript(SCHEMA)
    cx.close()


def lire(cx, cle):
    ligne = cx.execute("SELECT valeur FROM reglages WHERE cle = ?", (cle,)).fetchone()
    return ligne["valeur"] if ligne else None


def ecrire(cx, cle, valeur):
    cx.execute("INSERT INTO reglages VALUES (?, ?) "
               "ON CONFLICT (cle) DO UPDATE SET valeur = excluded.valeur", (cle, valeur))


def synchroniser_marqueur(etat):
    """Ouvre ou ferme aussi le serveur d'épreuves."""
    if etat == "attente":
        config.MARQUEUR_OUVERT.unlink(missing_ok=True)
    else:
        config.MARQUEUR_OUVERT.touch()


def classement(cx):
    """Meilleur score d'abord ; à égalité, le premier arrivé au score l'emporte."""
    joueurs = {j["id"]: dict(id=j["id"], pseudo=j["pseudo"], points=0, dernier="", trouves=[])
               for j in cx.execute("SELECT id, pseudo FROM joueurs WHERE admin = 0")}
    for r in cx.execute("SELECT * FROM reussites ORDER BY quand"):
        j = joueurs.get(r["joueur_id"])
        if j and r["slug"] in PAR_SLUG:
            j["points"] += PAR_SLUG[r["slug"]]["points"]
            j["dernier"] = r["quand"]
            j["trouves"].append(r["slug"])
    tri = sorted(joueurs.values(), key=lambda j: (-j["points"], j["dernier"], j["pseudo"].lower()))
    for rang, j in enumerate(tri, 1):
        j["rang"] = rang
    return tri
