"""Fabrique les fichiers à télécharger, à partir des flags de l'installation."""
import base64
import io
import random
import struct
import zipfile
import zlib
from urllib.parse import quote


def cesar(texte, decalage):
    sortie = []
    for c in texte:
        if c.isascii() and c.isalpha():
            base = 65 if c.isupper() else 97
            c = chr((ord(c) - base + decalage) % 26 + base)
        sortie.append(c)
    return "".join(sortie)


def xor(donnees, cle):
    return bytes(b ^ cle[i % len(cle)] for i, b in enumerate(donnees))


def png(largeur, hauteur, pixel, textes=()):
    """PNG RVB ; pixel(x, y) renvoie un triplet de couleurs."""
    def bloc(nom, contenu):
        return (struct.pack(">I", len(contenu)) + nom + contenu
                + struct.pack(">I", zlib.crc32(nom + contenu)))

    lignes = b"".join(
        b"\0" + b"".join(bytes(pixel(x, y)) for x in range(largeur)) for y in range(hauteur))
    return (b"\x89PNG\r\n\x1a\n"
            + bloc(b"IHDR", struct.pack(">IIBBBBB", largeur, hauteur, 8, 2, 0, 0, 0))
            + b"".join(bloc(b"tEXt", k.encode("latin-1") + b"\0" + v.encode("latin-1"))
                       for k, v in textes)
            + bloc(b"IDAT", zlib.compress(lignes, 9))
            + bloc(b"IEND", b""))


def _mer(x, y):
    if (x - 360) ** 2 + (y - 90) ** 2 < 1600:
        return 255, 205, 0
    if y > 180 + (x // 20 % 2) * 6:
        return 10, 42 + y // 6, 94 + y // 4
    return 150 + y // 3, 195 + y // 6, 235


def _affiche(x, y):
    if abs(x - 150) + abs(y - 200) < 120:
        return 211, 34, 42
    return 245, 247, 250


def journal(flag, alea):
    morceaux = base64.b64encode(flag.encode()).decode()
    morceaux = [morceaux[i:i + 6] for i in range(0, len(morceaux), 6)]
    pages = ["/", "/accueil", "/contact", "/style.css", "/logo.png", "/produits?id=%d",
             "/recherche?q=livre", "/connexion", "/favicon.ico"]
    visiteurs = [f"192.168.{alea.randint(1, 9)}.{alea.randint(2, 250)}" for _ in range(40)]
    requetes = []
    for _ in range(1800):
        page = alea.choice(pages)
        if "%d" in page:
            page = page % alea.randint(1, 300)
        requetes.append((alea.choice(visiteurs), page, alea.choice([200] * 8 + [304, 404]),
                         "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"))
    numeros = list(enumerate(morceaux))
    alea.shuffle(numeros)
    positions = sorted(alea.sample(range(300, 1700), len(numeros)), reverse=True)
    for pos, (n, d) in zip(positions, numeros):
        d = d.replace("+", "%2B").replace("/", "%2F").replace("=", "%3D")
        requetes.insert(pos, ("203.0.113.66", f"/collecte?n={n}&d={d}", 200, "python-requests/2.31"))
    lignes = []
    for i, (ip, page, code, agent) in enumerate(requetes):
        s = 8 * 3600 + i * 11
        lignes.append(f'{ip} - - [12/Mar/2026:{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02} +0000] '
                      f'"GET {page} HTTP/1.1" {code} {alea.randint(200, 9000)} "-" "{agent}"')
    return "\n".join(lignes) + "\n"


# --- Capture réseau -------------------------------------------------------

def _somme(donnees):
    if len(donnees) % 2:
        donnees += b"\0"
    s = sum(struct.unpack(f">{len(donnees) // 2}H", donnees))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return ~s & 0xFFFF


def _trame(src, dst, protocole, segment, ident):
    ip = lambda a: bytes(map(int, a.split(".")))
    mac = lambda a: b"\x02\x00" + ip(a)
    entete = struct.pack(">BBHHHBBH4s4s", 0x45, 0, 20 + len(segment), ident, 0x4000, 64,
                         protocole, 0, ip(src), ip(dst))
    entete = entete[:10] + struct.pack(">H", _somme(entete)) + entete[12:]
    pseudo = ip(src) + ip(dst) + struct.pack(">BBH", 0, protocole, len(segment))
    pos = 16 if protocole == 6 else 6
    segment = segment[:pos] + struct.pack(">H", _somme(pseudo + segment)) + segment[pos + 2:]
    return mac(dst) + mac(src) + b"\x08\x00" + entete + segment


def _tcp(sp, dp, seq, ack, drapeaux, donnees=b""):
    return struct.pack(">HHIIBBHHH", sp, dp, seq, ack, 0x50, drapeaux, 64240, 0, 0) + donnees


def _conversation(client, serveur, sp, dp, echanges):
    """echanges : liste de (vient_du_client, octets)."""
    c, s = 1000, 5000
    yield client, serveur, 6, _tcp(sp, dp, c, 0, 0x02)
    yield serveur, client, 6, _tcp(dp, sp, s, c + 1, 0x12)
    c, s = c + 1, s + 1
    yield client, serveur, 6, _tcp(sp, dp, c, s, 0x10)
    for du_client, octets in echanges:
        if du_client:
            yield client, serveur, 6, _tcp(sp, dp, c, s, 0x18, octets)
            c += len(octets)
            yield serveur, client, 6, _tcp(dp, sp, s, c, 0x10)
        else:
            yield serveur, client, 6, _tcp(dp, sp, s, c, 0x18, octets)
            s += len(octets)
            yield client, serveur, 6, _tcp(sp, dp, c, s, 0x10)
    yield client, serveur, 6, _tcp(sp, dp, c, s, 0x11)
    yield serveur, client, 6, _tcp(dp, sp, s, c + 1, 0x11)
    yield client, serveur, 6, _tcp(sp, dp, c + 1, s + 1, 0x10)


def _dns(client, nom, sp, ident):
    question = b"".join(bytes([len(p)]) + p.encode() for p in nom.split(".")) + b"\0\0\x01\0\x01"
    msg = struct.pack(">HHHHHH", ident, 0x0100, 1, 0, 0, 0) + question
    return client, "192.168.1.1", 17, struct.pack(">HHHH", sp, 53, 8 + len(msg), 0) + msg


def ecrire_pcap(paquets):
    sortie = io.BytesIO()
    sortie.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
    for i, (src, dst, proto, segment) in enumerate(paquets):
        t = _trame(src, dst, proto, segment, i + 1)
        sortie.write(struct.pack("<IIII", 1773302400 + i // 20, i % 20 * 50000, len(t), len(t)) + t)
    return sortie.getvalue()


def _web(page, hote="intranet.local"):
    return [(True, f"GET {page} HTTP/1.1\r\nHost: {hote}\r\n\r\n".encode()),
            (False, b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 8\r\n\r\nBonjour\n")]


def capture_formulaire(flag):
    corps = f"identifiant=j.martin&mdp={quote(flag, safe='')}".encode()
    post = [(True, b"POST /connexion HTTP/1.1\r\nHost: compta.local\r\n"
                   b"Content-Type: application/x-www-form-urlencoded\r\n"
                   + f"Content-Length: {len(corps)}\r\n\r\n".encode() + corps),
            (False, b"HTTP/1.1 302 Found\r\nLocation: /accueil\r\nContent-Length: 0\r\n\r\n")]
    paquets = []
    for i in range(25):
        paquets.append(_dns("192.168.1.31", "compta.local", 42000 + i, i + 1))
        paquets += _conversation("192.168.1.31", "192.168.1.12", 52000 + i, 80,
                                 _web(f"/rapport?id={i}", "compta.local"))
        if i == 14:
            paquets += _conversation("192.168.1.31", "192.168.1.12", 53000, 80, post)
    return ecrire_pcap(paquets)


def capture_dns(flag, alea):
    hexa = flag.encode().hex()
    morceaux = [hexa[i:i + 16] for i in range(0, len(hexa), 16)]
    domaines = ["www.wikipedia.org", "mail.ecole.fr", "cdn.jsdelivr.net", "fonts.gstatic.com",
                "www.lemonde.fr", "update.microsoft.com", "api.meteo.fr"]
    paquets, ident = [], 1
    for i in range(140):
        paquets.append(_dns("192.168.1.57", alea.choice(domaines), 43000 + i, ident))
        ident += 1
        if i % 9 == 4 and morceaux:
            paquets.append(_dns("192.168.1.57", f"{morceaux.pop(0)}.pirate-cdn.example",
                                44000 + i, ident))
            ident += 1
    return ecrire_pcap(paquets)


def capture(flag):
    web = lambda page: [
        (True, f"GET {page} HTTP/1.1\r\nHost: intranet.local\r\n\r\n".encode()),
        (False, b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 8\r\n\r\nBonjour\n")]
    ftp = [(False, b"220 Serveur FTP du bureau\r\n"), (True, b"USER m.diallo\r\n"),
           (False, b"331 Mot de passe requis\r\n"), (True, f"PASS {flag}\r\n".encode()),
           (False, b"230 Connexion reussie\r\n"), (True, b"PWD\r\n"),
           (False, b'257 "/" est le dossier courant\r\n'), (True, b"QUIT\r\n"),
           (False, b"221 Au revoir\r\n")]
    paquets = []
    for i in range(30):
        paquets.append(_dns("192.168.1.23", "intranet.local", 40000 + i, i + 1))
        paquets += _conversation("192.168.1.23", "192.168.1.10", 50000 + i, 80, web(f"/page{i}"))
        if i == 19:
            paquets.append(_dns("192.168.1.42", "fichiers.local", 41000, 900))
            paquets += _conversation("192.168.1.42", "192.168.1.15", 51500, 21, ftp)
    return ecrire_pcap(paquets)


# --- Cryptographie --------------------------------------------------------

def vigenere(texte, cle, sens=1):
    sortie, i = [], 0
    for c in texte:
        if c.isascii() and c.isalpha():
            base = 65 if c.isupper() else 97
            decalage = (ord(cle[i % len(cle)].upper()) - 65) * sens
            c = chr((ord(c) - base + decalage) % 26 + base)
            i += 1
        sortie.append(c)
    return "".join(sortie)


def _est_premier(n, alea):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47):
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d, s = d // 2, s + 1
    for _ in range(24):
        x = pow(alea.randrange(2, n - 1), d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _premier(bits, alea):
    """Premier p tel que p - 1 n'est pas divisible par 3 (pour e = 3)."""
    while True:
        p = alea.getrandbits(bits) | (1 << (bits - 1)) | 1
        if p % 3 == 2 and _est_premier(p, alea):
            return p


def rsa(flag, alea):
    p, q = _premier(1024, alea), _premier(1024, alea)
    m = int.from_bytes(flag.encode(), "big")
    return (f"n = {p * q}\ne = 3\nc = {pow(m, 3, p * q)}\n"
            "\n# Chiffrement RSA « manuel » : c = m^e mod n, sans bourrage.\n")


# --- Investigation --------------------------------------------------------

def _table_crc():
    table = []
    for n in range(256):
        c = n
        for _ in range(8):
            c = (c >> 1) ^ 0xEDB88320 if c & 1 else c >> 1
        table.append(c)
    return table


def zip_chiffre(nom, donnees, mdp, alea):
    """Archive ZIP protégée par mot de passe (chiffrement ZipCrypto, sans compression)."""
    table = _table_crc()
    cles = [0x12345678, 0x23456789, 0x34567890]
    crc_octet = lambda crc, b: (crc >> 8) ^ table[(crc ^ b) & 0xFF]

    def avancer(octet):
        cles[0] = crc_octet(cles[0], octet)
        cles[1] = ((cles[1] + (cles[0] & 0xFF)) * 134775813 + 1) & 0xFFFFFFFF
        cles[2] = crc_octet(cles[2], cles[1] >> 24)

    def chiffrer(clair):
        sortie = bytearray()
        for octet in clair:
            t = (cles[2] | 2) & 0xFFFF
            sortie.append(octet ^ (((t * (t ^ 1)) >> 8) & 0xFF))
            avancer(octet)
        return bytes(sortie)

    for octet in mdp.encode():
        avancer(octet)
    crc = zlib.crc32(donnees)
    entete = bytes(alea.getrandbits(8) for _ in range(11)) + bytes([crc >> 24])
    contenu = chiffrer(entete + donnees)
    nom = nom.encode()
    commun = struct.pack("<HHHHHIII", 20, 1, 0, 0x6000, 0x5C6C, crc, len(contenu), len(donnees))
    local = struct.pack("<I", 0x04034B50) + commun + struct.pack("<HH", len(nom), 0) + nom + contenu
    central = (struct.pack("<IH", 0x02014B50, 20) + commun
               + struct.pack("<HHHHHII", len(nom), 0, 0, 0, 0, 0, 0) + nom)
    fin = struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, 1, 1, len(central), len(local), 0)
    return local + central + fin


def _paysage(x, y):
    if y > 130 + (x // 16 % 3) * 4:
        return 40 + y // 3, 110 + y // 4, 40
    if (x - 250) ** 2 + (y - 50) ** 2 < 700:
        return 250, 240, 200
    return 90 + y // 2, 150 + y // 3, 230


def steganographie(flag):
    largeur, hauteur = 320, 200
    bits = "".join(f"{b:08b}" for b in flag.encode() + b"\0")

    def pixel(x, y):
        r, v, b = _paysage(x, y)
        i = y * largeur + x
        if i < len(bits):
            r = (r & 0xFE) | int(bits[i])
        return r, v, b
    return png(largeur, hauteur, pixel)


def botte(flag, alea):
    donnees = bytearray(alea.getrandbits(8) for _ in range(120_000))
    pos = alea.randrange(20_000, 100_000)
    donnees[pos:pos + len(flag)] = flag.encode()
    return bytes(donnees)


def historique(flag):
    jeton = base64.b64encode(f"admin:{flag}".encode()).decode()
    return "\n".join([
        "cd /var/www", "ls -la", "git pull", "sudo systemctl restart nginx", "tail -f /var/log/nginx/error.log",
        "df -h", "du -sh /var/log/*", "sudo apt update", "sudo apt upgrade -y", "htop", "cd ~",
        "nano .bashrc", "source .bashrc", "ping -c 3 10.0.0.5", "ssh sauvegarde@10.0.0.5",
        "curl -s http://10.0.0.5/api/etat",
        f'curl -s -H "Authorization: Basic {jeton}" http://10.0.0.5/api/sauvegarde',
        "history -c", "exit"]) + "\n"


# --- Rétro-ingénierie -----------------------------------------------------

def embrouille(flag):
    interieur = (f"SECRET = {[ord(c) + 3 for c in flag]}\n"
                 "essai = input('Mot de passe : ')\n"
                 "print('Bravo !' if essai == ''.join(chr(c - 3) for c in SECRET) else 'Non.')\n")
    couche = base64.b64encode(zlib.compress(interieur.encode(), 9)).decode()
    return ('"""Programme protégé. Bonne chance."""\nimport base64, zlib\n'
            f'exec(zlib.decompress(base64.b64decode("{couche}")))\n')


def assembleur(flag, alea):
    blocs = []
    for i, c in enumerate(flag):
        cle = alea.randrange(1, 256)
        blocs.append(f"    mov al, 0x{ord(c) ^ cle:02x}\n    xor al, 0x{cle:02x}\n"
                     f"    mov byte [rdi+{i}], al\n")
    alea.shuffle(blocs)
    return ("; Écrit le flag dans le tampon pointé par rdi.\n"
            "section .text\nglobal ecrire_flag\n\necrire_flag:\n"
            + "\n".join(blocs) + f"\n    mov byte [rdi+{len(flag)}], 0\n    ret\n")


# --- Assemblage -----------------------------------------------------------

VERIFICATEUR = '''"""Entrez le flag, je vous dirai s'il est bon."""

ATTENDU = %s


def transformer(texte):
    retourne = texte[::-1]
    return [ord(c) ^ ((i * 7 + 13) & 0xFF) for i, c in enumerate(retourne)]


if __name__ == "__main__":
    essai = input("Flag : ").strip()
    print("Exact !" if transformer(essai) == ATTENDU else "Non, ce n'est pas ca.")
'''


def generer(dossier, flags):
    dossier.mkdir(parents=True, exist_ok=True)

    def texte(nom, contenu):
        (dossier / nom).write_text(contenu, encoding="utf-8", newline="\n")

    texte("message.txt", base64.b64encode(
        f"Rendez-vous au port a minuit. Le mot de passe est {flags['base64']}".encode()).decode() + "\n")
    texte("parchemin.txt", cesar(
        "Legionnaires, la flotte quitte Ostie demain a l'aube.\n"
        f"Le mot de passe du camp est {flags['cesar']}\n"
        "Detruisez ce parchemin apres lecture.\n", 7))
    texte("chiffre.hex", xor(flags["xor"].encode(), b"NAVI").hex() + "\n")
    (dossier / "photo.png").write_bytes(png(480, 270, _mer, [
        ("Title", "Vacances"), ("Author", "M. Diallo"), ("Comment", flags["metadonnees"])]))
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("secret/flag.txt", flags["poupee"] + "\n")
    (dossier / "affiche.png").write_bytes(png(300, 400, _affiche) + archive.getvalue())
    texte("acces.log", journal(flags["journal"], random.Random()))
    (dossier / "capture.pcap").write_bytes(capture(flags["reseau"]))
    attendu = [ord(c) ^ ((i * 7 + 13) & 0xFF) for i, c in enumerate(flags["inverse"][::-1])]
    texte("verificateur.py", VERIFICATEUR % attendu)

    alea = random.SystemRandom()
    texte("hexa.txt", " ".join(f"{b:02x}" for b in flags["hexa"].encode()) + "\n")
    texte("binaire.txt", " ".join(f"{b:08b}" for b in flags["binaire"].encode()) + "\n")
    texte("lettre.txt", vigenere(
        "Cher ami,\nLes plans sont en lieu sur. Ne faites confiance a personne.\n"
        f"Le mot de passe du coffre est {flags['vigenere']}\nBrulez cette lettre.\n", "VIGENERE"))
    texte("rsa.txt", rsa(flags["rsa"], alea))
    (dossier / "botte.bin").write_bytes(botte(flags["botte"], alea))
    texte("bash_history.txt", historique(flags["historique"]))
    (dossier / "archive.zip").write_bytes(
        zip_chiffre("flag.txt", flags["archive"].encode() + b"\n", "dragon", alea))
    (dossier / "paysage.png").write_bytes(steganographie(flags["steganographie"]))
    (dossier / "connexion.pcap").write_bytes(capture_formulaire(flags["formulaire"]))
    (dossier / "dns.pcap").write_bytes(capture_dns(flags["dns"], alea))
    texte("embrouille.py", embrouille(flags["obfusque"]))
    texte("programme.asm", assembleur(flags["assembleur"], alea))
