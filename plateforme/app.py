"""API JSON de la plateforme : comptes, épreuves, flags, classement, administration.

L'interface React (dossier frontend/) est compilée dans plateforme/web et servie ici.
"""
import csv
import functools
import hmac
import io
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, Response, abort, g, jsonify, request, send_from_directory, session
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

import config
from epreuves.catalogue import CATEGORIES, EPREUVES, PAR_SLUG, TOTAL
from plateforme import db

FLAG = config.charger_flags()
PSEUDO = re.compile(r"[^\W_][\w-]{2,19}")
ERREURS_PAR_MINUTE = 10
HACHAGE_FACTICE = generate_password_hash(secrets.token_hex(8))
WEB = Path(__file__).resolve().parent / "web"

app = Flask(__name__, static_folder=str(WEB / "assets"), static_url_path="/assets")
app.config.update(
    SECRET_KEY=config.SECRET.read_bytes(),
    SESSION_COOKIE_NAME="ctf_session",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    MAX_CONTENT_LENGTH=64 * 1024,
)


# --- Connexion à la base, joueur courant, protection CSRF

def cx():
    if "cx" not in g:
        g.cx = db.connexion()
    return g.cx


@app.teardown_appcontext
def fermer(_):
    if "cx" in g:
        g.pop("cx").close()


@app.before_request
def preparer():
    if request.endpoint == "static":
        return
    g.etat = etat_actuel()
    g.joueur = None
    if "joueur" in session:
        g.joueur = cx().execute("SELECT * FROM joueurs WHERE id = ?", (session["joueur"],)).fetchone()
        # Changer le mot de passe ferme les sessions ouvertes avec l'ancien.
        if g.joueur is None or g.joueur["mdp"][-16:] != session.get("v"):
            session.clear()
            g.joueur = None
    if request.method == "POST":
        jeton = session.get("csrf", "")
        if not jeton or not hmac.compare_digest(
                jeton.encode(), request.headers.get("X-CSRF-Token", "").encode()):
            return refus("Votre page avait expiré. Recommencez.", 403, csrf=True)


def etat_actuel():
    """État du CTF. Quand l'heure du chrono est passée, le CTF est terminé ici, côté serveur."""
    etat, fin = db.lire(cx(), "etat"), db.lire(cx(), "fin")
    if fin and etat != "termine" and time.time() * 1000 >= int(fin):
        with cx():
            db.ecrire(cx(), "etat", "termine")
            cx().execute("DELETE FROM reglages WHERE cle IN ('fin', 'debut')")
        db.synchroniser_marqueur("termine")
        etat = "termine"
    return etat


def refus(message, code=400, **plus):
    return jsonify(erreur=message, **plus), code


def champ(nom):
    """Champ texte du corps JSON ; tout autre type devient une chaîne vide."""
    corps = request.get_json(silent=True)
    valeur = corps.get(nom) if isinstance(corps, dict) else None
    if not isinstance(valeur, str):
        return ""
    return valeur.encode("utf-8", "replace").decode()


@app.after_request
def entetes(reponse):
    reponse.headers["X-Frame-Options"] = "DENY"
    reponse.headers["X-Content-Type-Options"] = "nosniff"
    reponse.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    if request.path.startswith("/api/"):
        reponse.headers["Cache-Control"] = "no-store"
    return reponse


def etat_session():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return jsonify(
        nom=config.NOM_CTF, etat=g.etat, total=TOTAL, csrf=session["csrf"],
        # Heure de fin et heure du serveur, en millisecondes : le navigateur corrige ainsi
        # l'écart entre son horloge et celle du serveur.
        fin=int(db.lire(cx(), "fin") or 0) or None, debut=int(db.lire(cx(), "debut") or 0) or None,
        maintenant=int(time.time() * 1000),
        joueur={"pseudo": g.joueur["pseudo"], "admin": bool(g.joueur["admin"])} if g.joueur else None)


def joueur_requis(vue):
    @functools.wraps(vue)
    def enveloppe(*a, **k):
        if g.joueur is None:
            return refus("Connectez-vous pour continuer.", 401)
        return vue(*a, **k)
    return enveloppe


def admin_requis(vue):
    @functools.wraps(vue)
    def enveloppe(*a, **k):
        if g.joueur is None or not g.joueur["admin"]:
            abort(404)
        return vue(*a, **k)
    return enveloppe


# --- Limite des essais (mots de passe, codes d'inscription)

_essais, _verrou = {}, threading.Lock()


def trop_d_essais(cle, maximum=8, duree=300):
    """Compte un essai et indique si la limite est dépassée."""
    maintenant = time.monotonic()
    with _verrou:
        recents = [t for t in _essais.get(cle, []) if maintenant - t < duree]
        if len(recents) >= maximum:
            return True
        _essais[cle] = recents + [maintenant]
        return False


def oublier_essais(cle):
    with _verrou:
        _essais.pop(cle, None)


# --- Comptes

def ouvrir_session(joueur_id):
    session.clear()
    g.joueur = cx().execute("SELECT * FROM joueurs WHERE id = ?", (joueur_id,)).fetchone()
    session["joueur"] = joueur_id
    session["v"] = g.joueur["mdp"][-16:]
    return etat_session()


@app.get("/api/session")
def lire_session():
    return etat_session()


@app.post("/api/inscription")
def inscription():
    pseudo, mdp, code = champ("pseudo").strip(), champ("mdp"), champ("code").strip()
    cle = ("code", request.remote_addr)
    if trop_d_essais(cle, maximum=20):
        return refus("Trop d'essais. Attendez 5 minutes.", 429)
    if not hmac.compare_digest(code.encode(), db.lire(cx(), "code").encode()):
        return refus("Ce code d'inscription est faux. Demandez-le à votre professeur.")
    if not PSEUDO.fullmatch(pseudo):
        return refus("Choisissez un pseudo de 3 à 20 lettres, chiffres, tirets, sans espace.")
    if not 8 <= len(mdp) <= 200:
        return refus("Choisissez un mot de passe d'au moins 8 caractères.")
    try:
        with cx():
            curseur = cx().execute("INSERT INTO joueurs (pseudo, mdp) VALUES (?, ?)",
                                   (pseudo, generate_password_hash(mdp)))
    except sqlite3.IntegrityError:
        return refus("Ce pseudo est déjà pris.")
    oublier_essais(cle)
    return ouvrir_session(curseur.lastrowid)


@app.post("/api/connexion")
def connexion():
    pseudo = champ("pseudo").strip()
    cle = ("connexion", request.remote_addr, pseudo.lower()[:30])
    if trop_d_essais(cle):
        return refus("Trop d'essais. Attendez 5 minutes.", 429)
    j = cx().execute("SELECT * FROM joueurs WHERE pseudo = ?", (pseudo,)).fetchone()
    correct = check_password_hash(j["mdp"] if j else HACHAGE_FACTICE, champ("mdp")[:200])
    if not (j and correct):
        return refus("Pseudo ou mot de passe incorrect.")
    oublier_essais(cle)
    return ouvrir_session(j["id"])


@app.post("/api/deconnexion")
def deconnexion():
    session.clear()
    g.joueur = None
    return etat_session()


# --- Jeu

def mes_reussites():
    return [r["slug"] for r in cx().execute(
        "SELECT slug FROM reussites WHERE joueur_id = ? ORDER BY quand", (g.joueur["id"],))
        if r["slug"] in PAR_SLUG]


def jeu_visible():
    return g.etat != "attente" or g.joueur["admin"]


def resume(e):
    """Ce que le navigateur peut savoir d'une épreuve : jamais le flag ni la solution."""
    return {c: e[c] for c in ("slug", "titre", "categorie", "points", "motif")}


@app.get("/api/epreuves")
@joueur_requis
def epreuves():
    trouves = mes_reussites()
    nombre = {r["slug"]: r["n"] for r in cx().execute(
        "SELECT slug, COUNT(*) n FROM reussites JOIN joueurs ON joueurs.id = joueur_id "
        "WHERE admin = 0 GROUP BY slug")}
    rangs = db.classement(cx())
    return jsonify(
        etat=g.etat, joueurs=len(rangs),
        rang=next((j["rang"] for j in rangs if j["id"] == g.joueur["id"]), None),
        points=sum(PAR_SLUG[s]["points"] for s in trouves),
        trouves=[resume(PAR_SLUG[s]) for s in trouves],
        groupes=[{"categorie": c, "epreuves": [
            {**resume(e), "trouve": e["slug"] in trouves, "nombre": nombre.get(e["slug"], 0)}
            for e in EPREUVES if e["categorie"] == c]} for c in CATEGORIES] if jeu_visible() else [])


def trouver_epreuve(slug):
    if slug not in PAR_SLUG or not jeu_visible():
        abort(404)
    return PAR_SLUG[slug]


@app.get("/api/epreuves/<slug>")
@joueur_requis
def epreuve(slug):
    e = trouver_epreuve(slug)
    hote = urlsplit(request.host_url).hostname
    url_epreuve = f"http://{hote}:{config.PORT_EPREUVES}{e['lien']}" if "lien" in e else None
    # Les petits fichiers texte sont aussi affichés dans la page.
    texte = None
    if "fichier" in e and e["fichier"].endswith((".txt", ".hex", ".log", ".py", ".asm")):
        chemin = config.FICHIERS / e["fichier"]
        if chemin.stat().st_size < 5000:
            texte = chemin.read_text(encoding="utf-8")
    return jsonify(**resume(e), etat=g.etat, description=e["description"], fichier=e.get("fichier"),
                   trouve=slug in mes_reussites(), url=url_epreuve, texte=texte)


@app.get("/api/epreuves/<slug>/fichier")
@joueur_requis
def fichier(slug):
    e = trouver_epreuve(slug)
    if "fichier" not in e:
        abort(404)
    return send_from_directory(config.FICHIERS, e["fichier"], as_attachment=True)


@app.post("/api/epreuves/<slug>")
@joueur_requis
def envoyer(slug):
    trouver_epreuve(slug)
    if g.etat != "ouvert" and not g.joueur["admin"]:
        return refus("Le CTF est terminé : les flags ne sont plus acceptés.")
    if slug in mes_reussites():
        return refus("Vous avez déjà trouvé ce flag. Il ne compte qu'une fois.")
    reponse = champ("flag").strip()[:200]
    if not reponse:
        return refus("Collez le flag avant de l'envoyer.")
    exact = hmac.compare_digest(reponse.encode(), FLAG[slug].encode())
    with cx():
        # Verrou d'écriture : des envois simultanés ne contournent pas la limite.
        cx().execute("BEGIN IMMEDIATE")
        erreurs = cx().execute(
            "SELECT COUNT(*) FROM tentatives WHERE joueur_id = ? AND exact = 0 "
            "AND quand > strftime('%Y-%m-%d %H:%M:%f', 'now', '-1 minute')",
            (g.joueur["id"],)).fetchone()[0]
        if erreurs >= ERREURS_PAR_MINUTE:
            return refus("Trop d'essais faux. Attendez une minute.", 429)
        cx().execute("INSERT INTO tentatives (joueur_id, slug, reponse, exact) VALUES (?, ?, ?, ?)",
                     (g.joueur["id"], slug, reponse, exact))
        if exact:
            cx().execute("INSERT OR IGNORE INTO reussites (joueur_id, slug) VALUES (?, ?)",
                         (g.joueur["id"], slug))
    if not exact:
        return refus("Ce n'est pas le bon flag. Vérifiez qu'il commence par CTF{ et finit par }.")
    return jsonify(message=f"Flag exact : {PAR_SLUG[slug]['points']} points gagnés.")


@app.get("/api/classement")
def classement():
    return jsonify(rangs=[
        {"rang": j["rang"], "pseudo": j["pseudo"], "points": j["points"],
         "motifs": [PAR_SLUG[s]["motif"] for s in j["trouves"]]} for j in db.classement(cx())])


@app.get("/api/regles")
@joueur_requis
def regles():
    return jsonify(flag=FLAG["bienvenue"] if jeu_visible() else None)


# --- Administration

@app.get("/api/admin")
@admin_requis
def admin():
    journal = cx().execute(
        "SELECT t.*, pseudo FROM tentatives t JOIN joueurs j ON j.id = joueur_id "
        "ORDER BY t.id DESC LIMIT 50").fetchall()
    return jsonify(
        etat=g.etat, code=db.lire(cx(), "code"),
        joueurs=[{"id": j["id"], "rang": j["rang"], "pseudo": j["pseudo"], "points": j["points"],
                  "flags": len(j["trouves"])} for j in db.classement(cx())],
        envois=[{"id": t["id"], "heure": t["quand"][11:19], "pseudo": t["pseudo"],
                 "epreuve": PAR_SLUG[t["slug"]]["titre"] if t["slug"] in PAR_SLUG else t["slug"],
                 "reponse": t["reponse"], "exact": bool(t["exact"])} for t in journal])


@app.post("/api/admin/etat")
@admin_requis
def admin_etat():
    etat = champ("etat")
    if etat not in db.ETATS:
        return refus("État inconnu.")
    with cx():
        db.ecrire(cx(), "etat", etat)
        if etat == "termine":
            cx().execute("DELETE FROM reglages WHERE cle IN ('fin', 'debut')")
    db.synchroniser_marqueur(etat)
    return jsonify(message={
        "attente": "Le CTF est en attente : les épreuves sont cachées.",
        "ouvert": "Le CTF est ouvert.",
        "termine": "Le CTF est terminé.",
    }[etat])


@app.post("/api/admin/chrono")
@admin_requis
def admin_chrono():
    corps = request.get_json(silent=True)
    fin = corps.get("fin") if isinstance(corps, dict) else None
    if fin is None:
        with cx():
            cx().execute("DELETE FROM reglages WHERE cle IN ('fin', 'debut')")
        return jsonify(message="Chrono retiré : le CTF ne s'arrêtera plus tout seul.")
    maintenant = time.time() * 1000
    if type(fin) is not int or not maintenant < fin <= maintenant + 7 * 86_400_000:
        return refus("Choisissez une heure de fin dans le futur, à moins de 7 jours.")
    # « ouvrir » : lance le CTF et le chrono d'un seul clic, même après une fin.
    ouvrir = corps.get("ouvrir") is True
    if g.etat == "termine" and not ouvrir:
        return refus("Le CTF est terminé. Ouvrez-le ou remettez-le en attente avant de programmer un chrono.")
    with cx():
        db.ecrire(cx(), "fin", str(fin))
        db.ecrire(cx(), "debut", str(int(maintenant)))
        if ouvrir:
            db.ecrire(cx(), "etat", "ouvert")
    if ouvrir:
        db.synchroniser_marqueur("ouvert")
        return jsonify(message="Le CTF est ouvert et le chrono est lancé.")
    return jsonify(message="Chrono programmé.")


def joueur_cible(numero):
    return cx().execute("SELECT * FROM joueurs WHERE id = ? AND admin = 0",
                        (numero,)).fetchone() or abort(404)


@app.post("/api/admin/joueurs/<int:numero>/mdp")
@admin_requis
def admin_mdp(numero):
    j = joueur_cible(numero)
    nouveau = secrets.token_urlsafe(8)
    with cx():
        cx().execute("UPDATE joueurs SET mdp = ? WHERE id = ?",
                     (generate_password_hash(nouveau), numero))
    return jsonify(message=f"Nouveau mot de passe de {j['pseudo']} : {nouveau} (il ne sera plus affiché)")


@app.post("/api/admin/joueurs/<int:numero>/supprimer")
@admin_requis
def admin_supprimer(numero):
    j = joueur_cible(numero)
    with cx():
        cx().execute("DELETE FROM joueurs WHERE id = ?", (numero,))
    return jsonify(message=f"Le compte {j['pseudo']} est supprimé.")


@app.post("/api/admin/joueurs/supprimer-tous")
@admin_requis
def admin_supprimer_tous():
    with cx():
        n = cx().execute("DELETE FROM joueurs WHERE admin = 0").rowcount
    pluriel = "s" if n > 1 else ""
    return jsonify(message=f"{n} joueur{pluriel} supprimé{pluriel}, avec leurs points et leurs envois.")


@app.get("/api/admin/resultats.csv")
@admin_requis
def admin_csv():
    sortie = io.StringIO()
    w = csv.writer(sortie, delimiter=";")
    w.writerow(["rang", "pseudo", "points", "flags", "dernier flag (UTC)"]
               + [e["titre"] for e in EPREUVES])
    for j in db.classement(cx()):
        w.writerow([j["rang"], j["pseudo"], j["points"], len(j["trouves"]), j["dernier"][:19]]
                   + [int(e["slug"] in j["trouves"]) for e in EPREUVES])
    return Response("﻿" + sortie.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=resultats.csv"})


# --- Erreurs et interface React

@app.errorhandler(HTTPException)
def erreur_http(e):
    if e.code == 404:
        return refus("Cette page n'existe pas, ou le CTF n'a pas encore commencé.", 404)
    if e.code == 500:
        return refus("Erreur du serveur. Prévenez votre professeur.", 500)
    return refus("La requête a échoué.", e.code)


@app.get("/")
@app.get("/<path:chemin>")
def interface(chemin=""):
    """Toute adresse hors de l'API ouvre l'application React, qui choisit la page."""
    if chemin.startswith(("api/", "assets/")):
        abort(404)
    reponse = send_from_directory(WEB, "index.html")
    reponse.headers["Cache-Control"] = "no-cache"
    return reponse
