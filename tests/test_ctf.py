"""Résout chaque épreuve comme un joueur, puis vérifie les règles du jeu.

  python -m unittest discover tests
"""
import base64
import contextlib
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import time
import unittest
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))
_tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
os.environ["CTF_DATA"] = str(Path(_tmp.name) / "data")

import config  # noqa: E402
import installer  # noqa: E402

with contextlib.redirect_stdout(io.StringIO()):
    installer.installer()

from epreuves.catalogue import EPREUVES, TOTAL  # noqa: E402
from epreuves.serveur import app as app_epreuves  # noqa: E402
from plateforme import app as module  # noqa: E402

FLAG = config.charger_flags()
ACCES = (config.DATA / "ACCES_PROFESSEUR.txt").read_text(encoding="utf-8")
MDP_PROF = re.search(r"Mot de passe\s+: (\S+)", ACCES)[1]
CODE = re.search(r"étudiants : (\S+)", ACCES)[1]
MOTIF = re.compile(r"CTF\{\w+\}")


class Navigateur:
    def __init__(self):
        self.c = module.app.test_client()

    def get(self, url):
        return self.c.get(url)

    def post(self, url, **champs):
        """Renvoie le message de succès ou d'erreur, sinon tout le corps."""
        jeton = self.c.get("/api/session").json["csrf"]
        corps = self.c.post(url, json=champs, headers={"X-CSRF-Token": jeton}).json
        return corps.get("message") or corps.get("erreur") or corps

    def points(self):
        return self.c.get("/api/epreuves").json["points"]

    def connecte(self):
        return self.c.get("/api/session").json["joueur"] is not None


def joueur(pseudo):
    n = Navigateur()
    n.post("/api/inscription", pseudo=pseudo, mdp="motdepasse", code=CODE)
    return n


class TestCTF(unittest.TestCase):
    def setUp(self):
        module._essais.clear()
        self.prof = Navigateur()
        self.prof.post("/api/connexion", pseudo="professeur", mdp=MDP_PROF)
        self.prof.post("/api/admin/etat", etat="ouvert")
        self.w = app_epreuves.test_client()

    def web(self, url):
        return self.w.get(url).get_data(as_text=True)

    def resoudre(self, n):
        """Trouve chaque flag sans regarder flags.json."""
        f = lambda slug: n.get(f"/api/epreuves/{slug}/fichier").data
        t = {"bienvenue": n.get("/api/regles").json["flag"]}
        t["base64"] = base64.b64decode(f("base64")).decode()
        from epreuves.fichiers import cesar, xor
        t["cesar"] = next(m[0] for d in range(26)
                          if (m := MOTIF.search(cesar(f("cesar").decode(), d))))
        c = bytes.fromhex(f("xor").decode())
        t["xor"] = xor(c, xor(c[:4], b"CTF{")).decode()
        empreinte = re.search(r"[0-9a-f]{32}", self.web("/coffre/"))[0]
        mdp = next(m for m in ("123456", "password", "sunshine1")
                   if hashlib.md5(m.encode()).hexdigest() == empreinte)
        t["coffre"] = self.w.post("/coffre/", data={"mdp": mdp}).text
        t["source"] = self.web("/vitrine/")
        t["robots"] = self.web(re.search(r"Disallow: (\S+)", self.web("/robots.txt"))[1])
        self.w.get("/cookie/")
        profil = json.loads(base64.b64decode(self.w.get_cookie("profil", path="/cookie/").value))
        profil["role"] = "admin"
        self.w.set_cookie("profil", base64.b64encode(json.dumps(profil).encode()).decode(), path="/cookie/")
        t["cookie"] = self.web("/cookie/")
        t["factures"] = "".join(self.web(f"/factures/{i}") for i in range(1001, 1061))
        t["sqli"] = self.w.post("/intranet/", data={"identifiant": "admin' -- ", "mdp": "x"}).text
        t["traversee"] = self.web("/documents/lire?nom=....//prive/flag.txt")
        t["metadonnees"] = f("metadonnees").decode("latin-1")
        with zipfile.ZipFile(io.BytesIO(f("poupee"))) as z:
            t["poupee"] = z.read("secret/flag.txt").decode()
        from urllib.parse import unquote
        parts = re.findall(r"/collecte\?n=(\d+)&d=(\S+)", f("journal").decode())
        t["journal"] = base64.b64decode(
            "".join(unquote(d) for _, d in sorted(parts, key=lambda p: int(p[0])))).decode()
        t["reseau"] = re.search(rb"PASS (\S+)", f("reseau"))[1].decode()
        espace = {"__name__": "x"}
        exec(f("inverse").decode(), espace)
        t["inverse"] = "".join(
            chr(v ^ ((i * 7 + 13) & 255)) for i, v in enumerate(espace["ATTENDU"]))[::-1]
        t.update(self.resoudre_nouvelles(n, f))
        return {k: MOTIF.search(v)[0] for k, v in t.items()}

    def resoudre_nouvelles(self, n, f):
        from epreuves.fichiers import vigenere
        t = {"hexa": bytes.fromhex(f("hexa").decode()).decode(),
             "binaire": "".join(chr(int(b, 2)) for b in f("binaire").split()),
             "vigenere": vigenere(f("vigenere").decode(), "VIGENERE", -1)}
        v = dict(re.findall(r"(\w) = (\d+)", f("rsa").decode()))
        c, bas, haut = int(v["c"]), 0, 1 << 800
        while bas < haut:  # racine cubique entière par dichotomie
            milieu = (bas + haut + 1) // 2
            bas, haut = (milieu, haut) if milieu ** 3 <= c else (bas, milieu - 1)
        t["rsa"] = bas.to_bytes((bas.bit_length() + 7) // 8, "big").decode()
        # Web
        t["entetes"] = self.w.get("/entetes/").headers["X-Secret"]
        self.assertEqual(self.w.get("/agent/").status_code, 403)
        t["agent"] = self.w.get("/agent/", headers={"User-Agent": "NavInterne/2.0"}).text
        self.assertNotIn("CTF{", self.web("/maintenance/"))
        t["sauvegarde"] = self.web("/maintenance/index.html.bak")
        self.assertIn("PUT", self.w.open("/guichet/", method="OPTIONS").headers["Allow"])
        t["methode"] = self.w.put("/guichet/").text
        page = self.web("/verification/")
        codes = json.loads(re.search(r"const k = (\[[^\]]*\])", page)[1])
        mdp = "".join(map(chr, codes))[::-1]
        t["javascript"] = self.web(f"/verification/coffre?mdp={mdp}")
        self.assertIn("insuffisant", self.w.post("/boutique/", data={"article": "flag", "prix": "1000"}).text)
        t["boutique"] = self.w.post("/boutique/", data={"article": "flag", "prix": "1"}).text
        self.w.get("/jeton/")
        jeton = self.w.get_cookie("jeton", path="/jeton/").value
        self.assertNotIn("CTF{", self.web("/jeton/"))
        b64 = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b"=").decode()
        faux = b64({"alg": "HS256"}) + "." + b64({"role": "admin"}) + "." + jeton.split(".")[2]
        self.w.set_cookie("jeton", faux, path="/jeton/")
        self.assertNotIn("CTF{", self.web("/jeton/"))  # signature vérifiée en HS256
        self.w.set_cookie("jeton", b64({"alg": "none"}) + "." + b64({"utilisateur": "moi", "role": "admin"}) + ".",
                          path="/jeton/")
        t["jeton"] = self.web("/jeton/")
        calcul = re.search(r'<pre id="calcul">([\d *+]+)</pre>', self.web("/calcul/"))[1]
        a, b, c = map(int, re.findall(r"\d+", calcul))
        self.assertIn("Faux", self.web(f"/calcul/?r={a * b + c + 1}"))
        calcul = re.search(r'<pre id="calcul">([\d *+]+)</pre>', self.web("/calcul/"))[1]
        a, b, c = map(int, re.findall(r"\d+", calcul))
        t["calcul"] = self.web(f"/calcul/?r={a * b + c}")
        # Investigation
        t["botte"] = MOTIF.search(f("botte").decode("latin-1"))[0]
        basique = re.search(r"Basic (\S+)\"", f("historique").decode())[1]
        t["historique"] = base64.b64decode(basique).decode().split(":", 1)[1]
        with zipfile.ZipFile(io.BytesIO(f("archive"))) as z:
            with self.assertRaises(RuntimeError):
                z.read("flag.txt")
            t["archive"] = z.read("flag.txt", pwd=b"dragon").decode()
        t["steganographie"] = self.lsb_rouge(f("steganographie"))
        # Réseau
        from urllib.parse import unquote
        t["formulaire"] = unquote(re.search(rb"mdp=([%\w.-]+)", f("formulaire"))[1].decode())
        labels = [m[2] for m in re.finditer(rb"([\x01-\x10])([0-9a-f]+)\npirate-cdn", f("dns"))
                  if m[1][0] == len(m[2])]
        t["dns"] = bytes.fromhex(b"".join(labels).decode()).decode()
        # Rétro-ingénierie
        code = f("obfusque").decode().replace("exec(", "print(")
        sortie = io.StringIO()
        with contextlib.redirect_stdout(sortie):
            exec(code, {"__name__": "x"})
        t["obfusque"] = "".join(chr(int(x) - 3) for x in re.search(r"SECRET = \[([^\]]*)\]", sortie.getvalue())[1].split(","))
        blocs = re.findall(r"mov al, 0x(\w+)\n    xor al, 0x(\w+)\n    mov byte \[rdi\+(\d+)\]", f("assembleur").decode())
        t["assembleur"] = "".join(chr(int(a, 16) ^ int(b, 16)) for a, b, _ in sorted(blocs, key=lambda x: int(x[2])))
        return t

    @staticmethod
    def lsb_rouge(donnees):
        """Lit le bit de poids faible du rouge d'un PNG RVB non filtré."""
        import struct
        import zlib
        largeur = struct.unpack(">I", donnees[16:20])[0]
        idat, pos = b"", 8
        while pos < len(donnees):
            taille, nom = struct.unpack(">I4s", donnees[pos:pos + 8])
            if nom == b"IDAT":
                idat += donnees[pos + 8:pos + 8 + taille]
            pos += 12 + taille
        brut = zlib.decompress(idat)
        ligne = 1 + 3 * largeur
        bits = "".join(str(brut[y * ligne + 1 + 3 * x] & 1)
                       for y in range(len(brut) // ligne) for x in range(largeur))
        octets = bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits) - 7, 8))
        return octets.split(b"\0")[0].decode()

    def test_toutes_les_epreuves_se_resolvent(self):
        n = joueur("gagnante")
        trouves = self.resoudre(n)
        self.assertEqual(trouves, FLAG)
        for slug, flag in trouves.items():
            self.assertIn("Flag exact", n.post(f"/api/epreuves/{slug}", flag=flag), slug)
        self.assertEqual(n.points(), TOTAL)
        self.assertEqual(n.get("/api/epreuves").json["rang"], 1)
        self.assertIn("déjà trouvé", n.post("/api/epreuves/robots", flag=FLAG["robots"]))
        self.assertIn(f"gagnante;{TOTAL};{len(EPREUVES)}", self.prof.get("/api/admin/resultats.csv").text)

    def test_chaque_epreuve_a_ses_donnees(self):
        n = joueur("cliqueur")
        for e in EPREUVES:
            d = n.get(f"/api/epreuves/{e['slug']}").json
            self.assertEqual(bool(d["url"]), "lien" in e, e["slug"])
            if d["url"]:
                self.assertTrue(d["url"].startswith("http://localhost:8001/"), d["url"])
                # « Navigateur officiel » et « Mauvaise méthode » refusent volontairement (403, 405).
                self.assertIn(self.w.get(d["url"].split(":8001")[1]).status_code, (200, 403, 405))

    def test_rien_de_secret_dans_le_navigateur(self):
        n = joueur("fouineur")
        reponses = [n.get("/api/epreuves").text, n.get("/api/classement").text]
        reponses += [n.get(f"/api/epreuves/{e['slug']}").text for e in EPREUVES]
        reponses += [f.read_text(encoding="utf-8") for f in module.WEB.rglob("*.*")]
        for contenu in reponses:
            self.assertNotIn('"solution"', contenu)
            for e in EPREUVES:
                self.assertNotIn(FLAG[e["slug"]], contenu)
                self.assertNotIn(e["mot"] + "_", contenu)

    def test_interface_react(self):
        n = Navigateur()
        for url in ("/", "/epreuves/xor", "/classement", "/admin"):
            r = n.get(url)
            self.assertIn('id="root"', r.text)
        script = re.search(r'src="(/assets/[^"]+)"', r.text)[1]
        self.assertEqual(n.get(script).status_code, 200)
        self.assertEqual(n.get("/api/inconnu").status_code, 404)
        self.assertEqual(n.get("/assets/../app.py").status_code, 404)
        for corps in ("[1]", "{", '{"pseudo": 3, "mdp": null}', '{"pseudo": "\\ud800", "mdp": "x"}'):
            jeton = n.get("/api/session").json["csrf"]
            r = n.c.post("/api/connexion", data=corps, content_type="application/json",
                         headers={"X-CSRF-Token": jeton})
            self.assertEqual(r.status_code, 400, corps)

    def test_fichiers_sans_flag_en_clair(self):
        for slug in ("base64", "cesar", "xor", "poupee", "journal", "inverse", "hexa", "binaire",
                     "vigenere", "rsa", "historique", "archive", "steganographie", "formulaire",
                     "dns", "obfusque", "assembleur"):
            nom = next(e["fichier"] for e in EPREUVES if e["slug"] == slug)
            self.assertNotIn(FLAG[slug].encode(), (config.FICHIERS / nom).read_bytes())

    def test_limite_des_essais(self):
        n = joueur("bourrin")
        for _ in range(10):
            self.assertIn("pas le bon flag", n.post("/api/epreuves/xor", flag="CTF{non}"))
        self.assertIn("Trop d'essais", n.post("/api/epreuves/xor", flag=FLAG["xor"]))

    def test_ferme_avant_le_depart_et_apres_la_fin(self):
        n = joueur("pressee")
        self.prof.post("/api/admin/etat", etat="attente")
        self.assertEqual(n.get("/api/epreuves/xor").status_code, 404)
        self.assertEqual(n.get("/api/epreuves/xor/fichier").status_code, 404)
        self.assertIsNone(n.get("/api/regles").json["flag"])
        self.assertEqual(n.get("/api/epreuves").json["groupes"], [])
        self.assertEqual(self.w.get("/vitrine/").status_code, 503)
        self.prof.post("/api/admin/etat", etat="termine")
        self.assertIn("plus acceptés", n.post("/api/epreuves/xor", flag=FLAG["xor"]))
        self.assertEqual(n.points(), 0)

    def test_acces(self):
        n = Navigateur()
        for url in ("/api/epreuves", "/api/epreuves/xor", "/api/epreuves/xor/fichier", "/api/regles"):
            self.assertEqual(n.get(url).status_code, 401)
        self.assertIn("code d'inscription est faux",
                      n.post("/api/inscription", pseudo="intrus", mdp="motdepasse", code="faux"))
        j = joueur("curieux")
        self.assertEqual(j.get("/api/admin").status_code, 404)
        self.assertEqual(j.get("/api/admin/resultats.csv").status_code, 404)
        j.post("/api/admin/etat", etat="termine")
        self.assertIn("déjà pris", n.post("/api/inscription", pseudo="CURIEUX", mdp="motdepasse", code=CODE))
        # Sans jeton CSRF, l'envoi est ignoré.
        r = j.c.post("/api/epreuves/xor", json={"flag": FLAG["xor"]})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(j.points(), 0)

    def test_nouveau_mot_de_passe(self):
        j = joueur("distrait")
        numero = next(x["id"] for x in self.prof.get("/api/admin").json["joueurs"]
                      if x["pseudo"] == "distrait")
        page = self.prof.post(f"/api/admin/joueurs/{numero}/mdp")
        nouveau = re.search(r"distrait : (\S+)", page)[1]
        self.assertFalse(j.connecte())  # ancienne session fermée
        j.post("/api/connexion", pseudo="distrait", mdp=nouveau)
        self.assertTrue(j.connecte())
        self.prof.post(f"/api/admin/joueurs/{numero}/supprimer")
        self.assertFalse(j.connecte())

    def test_chrono(self):
        n = joueur("pressee2")
        maintenant = n.get("/api/session").json["maintenant"]
        for mauvais in (maintenant - 1000, "demain", True, maintenant + 8 * 86_400_000):
            self.assertIn("futur", self.prof.post("/api/admin/chrono", fin=mauvais))
        self.assertIn("n'existe pas", n.post("/api/admin/chrono", fin=maintenant + 60000))
        self.assertIsNone(n.get("/api/session").json["fin"])
        self.assertEqual(self.prof.post("/api/admin/chrono", fin=maintenant + 1500), "Chrono programmé.")
        self.assertEqual(n.get("/api/session").json["fin"], maintenant + 1500)
        time.sleep(1.8)
        s = n.get("/api/session").json
        self.assertEqual((s["etat"], s["fin"]), ("termine", None))
        self.assertIn("plus acceptés", n.post("/api/epreuves/xor", flag=FLAG["xor"]))
        self.assertIn("terminé", self.prof.post("/api/admin/chrono", fin=maintenant + 600000))
        self.prof.post("/api/admin/etat", etat="ouvert")
        self.assertEqual(n.get("/api/session").json["etat"], "ouvert")
        self.prof.post("/api/admin/chrono", fin=maintenant + 600000)
        self.assertIn("retiré", self.prof.post("/api/admin/chrono", fin=None))
        self.assertIsNone(n.get("/api/session").json["fin"])
        # Ouvrir et lancer le chrono d'un seul clic, même après une fin.
        self.prof.post("/api/admin/etat", etat="termine")
        self.assertIn("lancé", self.prof.post("/api/admin/chrono", fin=maintenant + 600000, ouvrir=True))
        s = n.get("/api/session").json
        self.assertEqual((s["etat"], s["fin"]), ("ouvert", maintenant + 600000))
        self.assertLessEqual(maintenant, s["debut"])
        self.assertEqual(self.w.get("/vitrine/").status_code, 200)
        self.prof.post("/api/admin/chrono", fin=None)
        self.assertIsNone(n.get("/api/session").json["debut"])

    def test_supprimer_tous_les_joueurs(self):
        joueur("efface1"), joueur("efface2")
        self.assertIn("n'existe pas", joueur("efface3").post("/api/admin/joueurs/supprimer-tous"))
        self.assertIn("supprimés", self.prof.post("/api/admin/joueurs/supprimer-tous"))
        self.assertEqual(self.prof.get("/api/admin").json["joueurs"], [])
        self.assertTrue(self.prof.connecte())
        self.assertTrue(joueur("efface1").connecte())  # le pseudo est de nouveau libre

    def test_injection_sql_confinee(self):
        for attaque in ("'", "x'; DROP TABLE comptes; -- ", "' UNION SELECT randomblob(900000000), 1 -- ",
                        "' UNION WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) "
                        "SELECT max(x), 1 FROM c -- "):
            r = self.w.post("/intranet/", data={"identifiant": attaque, "mdp": ""})
            self.assertEqual(r.status_code, 200)
            self.assertIn("Erreur SQL", r.text)

    def test_ajout_d_epreuves_a_un_ctf_installe(self):
        avant = config.FLAGS.read_text(encoding="utf-8")
        flags = json.loads(avant)
        del flags["calcul"], flags["dns"]
        config.FLAGS.write_text(json.dumps(flags), encoding="utf-8")
        try:
            self.assertEqual(installer.completer(), 2)
            apres = json.loads(config.FLAGS.read_text(encoding="utf-8"))
            self.assertEqual({k: apres[k] for k in flags}, flags)  # anciens flags conservés
            self.assertRegex(apres["dns"], r"CTF\{tunnel_dns_[0-9a-f]{8}\}")
            self.assertIn(apres["dns"], (config.DATA / "SOLUTIONS.md").read_text(encoding="utf-8"))
            self.assertEqual(installer.completer(), 0)
        finally:
            config.FLAGS.write_text(avant, encoding="utf-8")
            installer.fichiers.generer(config.FICHIERS, json.loads(avant))

    def test_vpn(self):
        from vpn.generer import generer
        d = Path(_tmp.name) / "vpn"
        generer("192.0.2.1", 2, d)
        avant = (d / "ctf-joueur001.conf").read_text()
        generer("192.0.2.1", 3, d)
        self.assertEqual(avant, (d / "ctf-joueur001.conf").read_text())
        serveur = (d / "ctf-serveur.conf").read_text()
        self.assertEqual(serveur.count("[Peer]"), 3)
        self.assertIn("AllowedIPs = 10.66.0.1/32", avant)
        self.assertIn("AllowedIPs = 10.66.0.4/32", serveur)


if __name__ == "__main__":
    unittest.main()
