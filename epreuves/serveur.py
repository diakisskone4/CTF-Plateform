"""Serveur d'épreuves web : VOLONTAIREMENT VULNÉRABLE.

Il tourne dans un processus séparé de la plateforme et n'accède ni aux comptes
ni aux scores. Les failles sont confinées : base SQL en mémoire recréée à
chaque requête, système de fichiers fictif, aucune commande système exécutée.
Ne l'exposez jamais directement sur Internet : uniquement à travers le VPN.
"""
import base64
import binascii
import hashlib
import hmac
import json
import posixpath
import secrets
import sqlite3
import time

from flask import Flask, abort, make_response, render_template, request, session

import config

FLAG = config.charger_flags()
app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=16 * 1024,
    # Session du « Calcul éclair » seulement ; nom distinct du cookie de la plateforme.
    SECRET_KEY=secrets.token_bytes(32), SESSION_COOKIE_NAME="calcul", SESSION_COOKIE_PATH="/calcul/")


def page(titre, gabarit, **valeurs):
    return render_template(f"{gabarit}.html", titre=titre, **valeurs)


@app.before_request
def verifier_ouverture():
    if not config.MARQUEUR_OUVERT.exists():
        return page("Fermé", "message", texte="Les épreuves ouvriront au départ du CTF."), 503


@app.get("/")
def accueil():
    return page("Serveur d'épreuves", "message",
                texte="Rien à voir ici. Les robots, eux, en savent peut-être plus.")


# --- Interdit aux robots
@app.get("/robots.txt")
def robots():
    return "User-agent: *\nDisallow: /zone-interdite-7f3/\n", 200, {"Content-Type": "text/plain"}


@app.get("/zone-interdite-7f3/")
def zone_interdite():
    return page("Zone interdite", "message", texte=FLAG["robots"])


# --- Derrière le décor
@app.get("/vitrine/")
def vitrine():
    return page("Boulangerie du Port", "vitrine", flag=FLAG["source"])


# --- Le coffre-fort
COFFRE = hashlib.md5(b"sunshine1").hexdigest()


@app.route("/coffre/", methods=["GET", "POST"])
def coffre():
    message = None
    if request.method == "POST":
        essai = hashlib.md5(request.form.get("mdp", "").encode()).hexdigest()
        message = f"Coffre ouvert : {FLAG['coffre']}" if essai == COFFRE else "Mot de passe refusé."
    return page("Coffre-fort", "coffre", empreinte=COFFRE, message=message)


# --- Cookie maison (FAILLE : le rôle vient d'un cookie non signé)
@app.get("/cookie/")
def cookie():
    defaut = {"utilisateur": "invite", "role": "visiteur"}
    brut = request.cookies.get("profil")
    try:
        profil = json.loads(base64.b64decode(brut)) if brut else defaut
        role = str(profil["role"])
    except (binascii.Error, ValueError, KeyError, TypeError):
        brut, role = None, "visiteur"
    reponse = make_response(page("Espace membre", "cookie", role=role,
                                 flag=FLAG["cookie"] if role == "admin" else None))
    if not brut:
        reponse.set_cookie("profil", base64.b64encode(json.dumps(defaut).encode()).decode(),
                           path="/cookie/")
    return reponse


# --- La facture du voisin (FAILLE : aucun contrôle du propriétaire)
@app.get("/factures/")
def factures():
    return page("Mes factures", "factures", numero=None)


@app.get("/factures/<int:numero>")
def facture(numero):
    if not 1001 <= numero <= 1060:
        abort(404)
    noms = ["A. Traoré", "B. Martin", "C. Keïta", "D. Nguyen", "E. Coulibaly", "F. Bernard"]
    client, objet = noms[numero % 6], "Fournitures de bureau"
    if numero == 1042:
        client = "Vous"
    if numero == 1017:
        client, objet = "Le directeur", FLAG["factures"]
    return page(f"Facture {numero}", "factures", numero=numero, client=client, objet=objet,
                montant=(numero * 37) % 900 + 45)


# --- Connexion forcée (FAILLE : requête SQL construite par concaténation)
def base_intranet():
    cx = sqlite3.connect(":memory:")
    cx.execute("CREATE TABLE comptes (identifiant TEXT, mot_de_passe TEXT, role TEXT)")
    cx.executemany("INSERT INTO comptes VALUES (?, ?, ?)", [
        ("admin", secrets.token_hex(16), "admin"), ("stagiaire", secrets.token_hex(16), "employé")])
    cx.execute("PRAGMA query_only = ON")
    # Garde-fous : une requête injectée ne doit pas pouvoir bloquer le serveur.
    cx.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 100_000)
    cx.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
    fin = time.monotonic() + 1
    cx.set_progress_handler(lambda: time.monotonic() > fin, 10_000)
    return cx


@app.route("/intranet/", methods=["GET", "POST"])
def intranet():
    message = requete = None
    if request.method == "POST":
        requete = ("SELECT identifiant, role FROM comptes WHERE identifiant = '"
                   + request.form.get("identifiant", "") + "' AND mot_de_passe = '"
                   + request.form.get("mdp", "") + "'")
        cx = base_intranet()
        try:
            compte = cx.execute(requete).fetchone()
            if compte is None:
                message, requete = "Identifiant ou mot de passe incorrect.", None
            elif compte[0] == "admin":
                message, requete = f"Bienvenue admin. {FLAG['sqli']}", None
            else:
                message, requete = f"Bienvenue {compte[0]}. Seul admin voit le flag.", None
        except (sqlite3.Error, sqlite3.Warning, ValueError) as erreur:
            message = f"Erreur SQL : {erreur}"
        finally:
            cx.close()
    return page("Intranet", "intranet", message=message, requete=requete)


# --- Hors des sentiers (FAILLE : filtre « ../ » appliqué une seule fois)
DISQUE = {
    "/srv/www/docs/reglement.txt": "Règlement de la bibliothèque : silence, et pas de café.",
    "/srv/www/docs/horaires.txt": "Ouvert du lundi au vendredi, de 8 h à 18 h.",
    "/srv/www/prive/flag.txt": FLAG["traversee"],
    "/etc/passwd": "root:x:0:0:root:/root:/bin/bash\nwww:x:33:33:www:/srv/www:/usr/sbin/nologin",
}


@app.get("/documents/")
def documents():
    return page("Bibliothèque", "documents", contenu=None)


@app.get("/documents/lire")
def lire():
    nom = request.args.get("nom", "").replace("../", "")
    chemin = posixpath.normpath(posixpath.join("/srv/www/docs", nom))
    contenu = DISQUE.get(chemin, f"Fichier introuvable : {chemin}")
    return page("Bibliothèque", "documents", contenu=contenu)


# --- Lire entre les lignes (le flag est dans un en-tête HTTP)
@app.get("/entetes/")
def entetes():
    reponse = make_response(page("Page blanche", "message",
                                 texte="Il n'y a rien à lire sur cette page. Vraiment rien."))
    reponse.headers["X-Secret"] = FLAG["entetes"]
    return reponse


# --- Navigateur officiel (FAILLE : l'accès dépend du User-Agent, choisi par le client)
@app.get("/agent/")
def agent():
    navigateur = request.headers.get("User-Agent", "")
    if navigateur.startswith("NavInterne/2.0"):
        return page("Portail interne", "message", texte=f"Bienvenue. {FLAG['agent']}")
    return page("Portail interne", "message",
                texte="Accès réservé au navigateur de l'entreprise, « NavInterne/2.0 ».\n"
                      f"Votre navigateur : {navigateur[:200]}"), 403


# --- Copie oubliée (FAILLE : fichier de sauvegarde laissé sur le serveur)
SOURCE_MAINTENANCE = """<!doctype html>
<html lang="fr">
<head><meta charset="utf-8"><title>Maintenance</title></head>
<body>
<h1>Site en maintenance</h1>
<p>Nous revenons très vite.</p>
<!-- Accès administrateur provisoire : %s -->
</body>
</html>
"""


@app.get("/maintenance/")
@app.get("/maintenance/index.html")
def maintenance():
    return page("Site en maintenance", "message",
                texte="Nous revenons très vite. Le webmaster travaille sur index.html.")


@app.get("/maintenance/index.html.bak")
@app.get("/maintenance/index.html~")
def maintenance_copie():
    return SOURCE_MAINTENANCE % FLAG["sauvegarde"], 200, {"Content-Type": "text/plain; charset=utf-8"}


# --- Mauvaise méthode (Flask répond lui-même à OPTIONS avec la liste des méthodes)
@app.route("/guichet/", methods=["GET", "PUT"])
def guichet():
    if request.method == "PUT":
        return page("Guichet", "message", texte=f"Dépôt accepté. {FLAG['methode']}")
    return page("Guichet", "message",
                texte="Méthode GET refusée. Demandez au serveur ce qu'il accepte."), 405


# --- Vérification côté client (FAILLE : le mot de passe est dans le script de la page)
MDP_VERIFICATION = "client_jamais_fiable"


@app.get("/verification/")
def verification():
    codes = [ord(c) for c in reversed(MDP_VERIFICATION)]
    return page("Zone protégée", "verification", codes=codes)


@app.get("/verification/coffre")
def verification_coffre():
    if request.args.get("mdp") == MDP_VERIFICATION:
        return page("Zone protégée", "message", texte=f"Accès autorisé. {FLAG['javascript']}")
    return page("Zone protégée", "message", texte="Mot de passe refusé."), 403


# --- Bonne affaire (FAILLE : le prix vient du formulaire, donc du client)
ARTICLES = {"autocollant": ("Autocollant « Je hacke éthique »", 2),
            "tasse": ("Tasse du CTF", 8), "flag": ("Le flag", 1000)}


@app.route("/boutique/", methods=["GET", "POST"])
def boutique():
    message = None
    if request.method == "POST":
        article = request.form.get("article", "")
        try:
            prix = int(request.form.get("prix", ""))
        except ValueError:
            prix = None
        if article not in ARTICLES or prix is None or prix < 0:
            message = "Commande invalide."
        elif prix > 10:
            message = f"Solde insuffisant : vous avez 10 €, il faut {prix} €."
        elif article == "flag":
            message = f"Merci pour votre achat ! {FLAG['boutique']}"
        else:
            message = f"Merci pour votre achat : {ARTICLES[article][0]}."
    return page("Boutique", "boutique", articles=ARTICLES, message=message)


# --- Jeton sans signature (FAILLE : l'algorithme « none » est accepté)
CLE_JETON = secrets.token_bytes(32)


def b64url(donnees):
    return base64.urlsafe_b64encode(donnees).rstrip(b"=").decode()


def de_b64url(texte):
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def signer_jeton(charge):
    corps = b64url(b'{"alg":"HS256","typ":"JWT"}') + "." + b64url(json.dumps(charge).encode())
    return corps + "." + b64url(hmac.new(CLE_JETON, corps.encode(), hashlib.sha256).digest())


def lire_jeton(jeton):
    try:
        entete, charge, signature = jeton.split(".")
        algo = json.loads(de_b64url(entete)).get("alg", "")
        attendue = b64url(hmac.new(CLE_JETON, f"{entete}.{charge}".encode(), hashlib.sha256).digest())
        if algo.lower() == "none" or (algo == "HS256" and hmac.compare_digest(signature, attendue)):
            contenu = json.loads(de_b64url(charge))
            return contenu if isinstance(contenu, dict) else None
    except (ValueError, AttributeError, binascii.Error):
        pass
    return None


@app.get("/jeton/")
def jeton():
    brut = request.cookies.get("jeton", "")
    charge = lire_jeton(brut) if brut else None
    nouveau = charge is None
    if nouveau:
        charge = {"utilisateur": "invite", "role": "invite"}
    role = str(charge.get("role", "invite"))
    texte = f"Connecté en tant que {charge.get('utilisateur', '?')}, rôle : {role}.\n"
    texte += f"Zone admin : {FLAG['jeton']}" if role == "admin" else "La zone admin vous est fermée."
    reponse = make_response(page("Espace sécurisé", "message", texte=texte))
    if nouveau:
        reponse.set_cookie("jeton", signer_jeton(charge), path="/jeton/")
    return reponse


# --- Calcul éclair (il faut écrire un programme)
@app.get("/calcul/")
def calcul():
    message = None
    if "r" in request.args:
        attendu, debut = session.get("calcul", (None, 0))
        if attendu is None:
            message = "Demandez d'abord un calcul."
        elif time.time() - debut > 2:
            message = "Trop lent ! Plus de 2 secondes."
        elif request.args["r"].strip() == str(attendu):
            message = f"Bravo, machine ! {FLAG['calcul']}"
        else:
            message = "Faux."
    a, b, c = secrets.randbelow(9000) + 1000, secrets.randbelow(9000) + 1000, secrets.randbelow(90000) + 10000
    session["calcul"] = (a * b + c, time.time())
    return page("Calcul éclair", "calcul", calcul=f"{a} * {b} + {c}", message=message)
