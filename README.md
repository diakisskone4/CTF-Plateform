# Plateforme CTF

Plateforme de Capture the Flag pour une classe. Les étudiants se connectent par VPN, résolvent des épreuves et envoient les flags trouvés pour gagner des points. Le classement se met à jour en direct.

- 36 épreuves, 4935 points au total, réparties en 7 catégories
- Un flag aléatoire par épreuve, créé à l'installation
- Inscription protégée par un code, classement en direct, export des résultats en CSV
- Accès des joueurs par VPN WireGuard, avec un fichier de connexion par étudiant

Le guide à donner aux étudiants est [GUIDE-JOUEURS.md](GUIDE-JOUEURS.md).

## Sommaire

1. [Fonctionnement](#fonctionnement)
2. [Les épreuves](#les-épreuves)
3. [Essayer sur votre ordinateur](#essayer-sur-votre-ordinateur)
4. [Ouvrir le CTF aux étudiants](#ouvrir-le-ctf-aux-étudiants)
5. [Le jour du CTF](#le-jour-du-ctf)
6. [Entretien](#entretien)
7. [Modifier la plateforme](#modifier-la-plateforme)
8. [Sécurité](#sécurité)
9. [Dépannage](#dépannage)

## Fonctionnement

```
Étudiant ── VPN WireGuard (UDP 51820) ──> Serveur 10.66.0.1
                                            ├── port 8000 : plateforme
                                            │     interface React + API Flask
                                            │     comptes, envoi des flags, classement, administration
                                            └── port 8001 : serveur d'épreuves
                                                  sites volontairement vulnérables
```

Les deux serveurs tournent dans des processus séparés. Le serveur d'épreuves n'a accès ni aux comptes ni aux scores.

Le CTF passe par trois états, que vous choisissez depuis la page Administration :

| État | Ce que voient les joueurs |
|---|---|
| En attente | Ils peuvent s'inscrire. Les épreuves sont cachées et le port 8001 est fermé. |
| Ouvert | Ils voient les épreuves et peuvent envoyer des flags. |
| Terminé | Ils peuvent relire les épreuves, mais plus envoyer de flag. |

## Les épreuves

| Catégorie | Épreuve | Points | Forme |
|---|---|---|---|
| Échauffement | Bienvenue à bord | 10 | Page Règles |
| Cryptographie | Message encodé | 50 | Fichier |
| Cryptographie | Le secret de César | 75 | Fichier |
| Cryptographie | Le coffre-fort | 100 | Page web |
| Cryptographie | Ou exclusif | 200 | Fichier |
| Cryptographie | Langage machine | 50 | Fichier |
| Cryptographie | Que des 0 et des 1 | 50 | Fichier |
| Cryptographie | Le chiffre indéchiffrable | 125 | Fichier |
| Cryptographie | Petit exposant | 250 | Fichier |
| Web | Derrière le décor | 50 | Page web |
| Web | Interdit aux robots | 75 | Page web |
| Web | Cookie maison | 100 | Page web |
| Web | La facture du voisin | 150 | Page web |
| Web | Connexion forcée | 200 | Page web |
| Web | Hors des sentiers | 250 | Page web |
| Web | Lire entre les lignes | 75 | Page web |
| Web | Navigateur officiel | 100 | Page web |
| Web | Copie oubliée | 100 | Page web |
| Web | Mauvaise méthode | 100 | Page web |
| Web | Vérification côté client | 125 | Page web |
| Web | Bonne affaire | 150 | Page web |
| Web | Jeton sans signature | 250 | Page web |
| Investigation | Une image bavarde | 100 | Fichier |
| Investigation | Poupée russe | 150 | Fichier |
| Investigation | Le journal du serveur | 150 | Fichier |
| Investigation | Une aiguille dans une botte de foin | 50 | Fichier |
| Investigation | Historique bavard | 100 | Fichier |
| Investigation | Archive verrouillée | 150 | Fichier |
| Investigation | Pixels discrets | 200 | Fichier |
| Réseau | Oreille indiscrète | 200 | Fichier |
| Réseau | Formulaire intercepté | 150 | Fichier |
| Réseau | Fuite par DNS | 250 | Fichier |
| Rétro-ingénierie | À l'envers | 250 | Fichier |
| Rétro-ingénierie | Code embrouillé | 150 | Fichier |
| Rétro-ingénierie | Lecture d'assembleur | 200 | Fichier |
| Programmation | Calcul éclair | 200 | Page web |

Pour une épreuve « Page web », le bouton « Ouvrir l'épreuve » mène au serveur d'épreuves. Pour une épreuve « Fichier », le fichier se télécharge depuis la plateforme. Les petits fichiers texte et les images s'affichent aussi dans la page.

Les épreuves n'ont pas d'indice. Les flags et les solutions sont dans `data/SOLUTIONS.md`, pour vous seulement. Le corrigé détaillé sous Kali est `data/CORRIGE-KALI.pdf` ; après une réinitialisation, refaites-le avec `pip install reportlab` puis `python corrige.py`.

Un flag ressemble à `CTF{ave_cesar_0bdac203}`. Il ne rapporte ses points qu'une fois par joueur. À égalité de points, le joueur arrivé le premier à ce score passe devant.

## Essayer sur votre ordinateur

Il faut **Python 3.11 ou plus récent**.

1. Double-cliquez sur `demarrer.bat`. La première fois, il installe ce qu'il faut et crée les flags.
2. Ouvrez http://127.0.0.1:8000.
3. Connectez-vous avec les accès de `data/ACCES_PROFESSEUR.txt`.
4. Dans Administration, cliquez sur « Ouvrir le CTF » pour voir les épreuves.

Pour arrêter le CTF, fermez la fenêtre noire ou appuyez sur `Ctrl+C`.

> Ne partagez jamais le dossier `data` : il contient les flags, les solutions et votre mot de passe.

## Ouvrir le CTF aux étudiants

### Où héberger le CTF

| Situation | Solution | Adresse à donner au VPN |
|---|---|---|
| Tout le monde est dans la même salle | Votre PC, sur le Wi-Fi de la salle | IP locale de votre PC (`ipconfig`) |
| Étudiants à distance | Un petit serveur Linux loué (VPS) | IP publique du VPS |
| Étudiants à distance, sans VPS | Votre PC et une redirection du port UDP 51820 sur votre box | IP publique de votre box |

Un partage de connexion de téléphone ne convient pas : il accepte peu d'appareils et pas de redirection de port. Certains Wi-Fi d'école empêchent aussi les appareils de communiquer entre eux. Faites un essai avec un étudiant avant le jour J.

### Sur votre PC Windows

1. Installez WireGuard : https://www.wireguard.com/install/
2. Créez les fichiers VPN. Remplacez l'adresse par la vôtre et 30 par le nombre d'étudiants :
   ```
   .venv\Scripts\python vpn\generer.py --adresse 192.168.1.20 --joueurs 30
   ```
   Les fichiers sont créés dans `vpn\configs\`.
3. Dans WireGuard, cliquez sur « Importer tunnel(s) depuis un fichier », choisissez `vpn\configs\ctf-serveur.conf`, puis cliquez sur « Activer ».
4. Ouvrez PowerShell **en administrateur** dans le dossier du projet, puis lancez :
   ```
   powershell -ExecutionPolicy Bypass -File vpn\pare-feu.ps1
   ```
5. Double-cliquez sur `demarrer-vpn.bat`.

Après le CTF, désactivez le tunnel et retirez les règles du pare-feu :

```
powershell -ExecutionPolicy Bypass -File vpn\pare-feu.ps1 -Supprimer
```

### Sur un VPS (Debian ou Ubuntu)

Copiez le projet sur le serveur **sans** les dossiers `.venv`, `data` et `frontend/node_modules`. Ensuite, dans le dossier du projet :

```bash
sudo apt install -y python3-venv wireguard ufw tmux
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python installer.py
.venv/bin/python vpn/generer.py --adresse IP_PUBLIQUE_DU_VPS --joueurs 31
sudo install -m 600 vpn/configs/ctf-serveur.conf /etc/wireguard/
sudo systemctl enable --now wg-quick@ctf-serveur

sudo ufw allow OpenSSH
sudo ufw allow 51820/udp
sudo ufw allow in on ctf-serveur to any port 8000:8001 proto tcp
sudo ufw enable

tmux new -s ctf .venv/bin/python lancer.py vpn
```

`installer.py` affiche votre mot de passe professeur et le code d'inscription. Pour quitter tmux sans arrêter le CTF, appuyez sur `Ctrl+B` puis sur `D`.

Si votre hébergeur a son propre pare-feu, ouvrez-y aussi le port UDP 51820. La plateforme n'est joignable que par le VPN : gardez un des fichiers `ctf-joueurXXX.conf` pour vous, c'est lui qui vous donnera accès à l'administration.

## Le jour du CTF

1. Donnez à chaque étudiant **un fichier `ctf-joueurXXX.conf` différent** et le guide des joueurs. Deux personnes qui utilisent le même fichier se déconnectent l'une l'autre.
2. Donnez le code d'inscription, affiché dans la page Administration.
3. Quand tout le monde est inscrit, cliquez sur « Ouvrir le CTF ». Les épreuves apparaissent chez les joueurs sans qu'ils rechargent la page.
4. Projetez la page Classement : elle se met à jour toutes les 10 secondes.
5. À la fin, cliquez sur « Terminer le CTF », puis téléchargez les résultats en CSV.

### Le chrono

Dans Administration, partie « Chrono », choisissez une durée (30 min à 3 h) ou une heure précise. Les joueurs voient alors « Fin dans … » en haut de leur écran, en rouge pendant les 5 dernières minutes. À l'heure dite, le serveur termine le CTF de lui-même : les flags sont refusés et les joueurs voient « CTF arrêté. Veuillez vérifier le classement. »

- Le compte à rebours démarre dès que vous le programmez, même si le CTF est encore en attente.
- Modifier l'heure de son ordinateur ne prolonge pas le CTF : c'est l'horloge du serveur qui compte.
- « Retirer le chrono » annule l'arrêt automatique. « Terminer le CTF » arrête tout de suite et retire le chrono.

### Gérer les joueurs

Dans la page Administration, vous pouvez aussi :

- **donner un nouveau mot de passe à un étudiant :** le nouveau mot de passe s'affiche une seule fois, et l'ancienne session de l'étudiant est fermée ;
- **supprimer un joueur**, avec ses points et ses envois, après confirmation ;
- **supprimer tous les joueurs** d'un coup, par exemple avant un nouveau groupe. Votre compte professeur est conservé ;
- **suivre les 50 derniers flags envoyés**, exacts ou faux.

## Entretien

| Je veux… | Commande ou action |
|---|---|
| Ajouter des joueurs au VPN | Relancez `vpn/generer.py` avec un nombre plus grand. Les fichiers déjà distribués restent valables. Réimportez ensuite `ctf-serveur.conf` dans WireGuard (Windows), ou recopiez-le et lancez `sudo systemctl restart wg-quick@ctf-serveur` (Linux). |
| Changer l'adresse du VPN | Relancez `vpn/generer.py` avec la nouvelle adresse : les clés sont conservées, mais il faut redistribuer les fichiers aux joueurs. |
| Préparer un nouveau CTF | Arrêtez le serveur, puis lancez `.venv\Scripts\python installer.py --reinitialiser`. Les flags sont recréés et les comptes effacés. L'ancien CTF est conservé dans un dossier `data-sauvegarde-…`. |
| Retrouver mon mot de passe | Il est dans `data/ACCES_PROFESSEUR.txt`. |
| Vérifier que tout fonctionne | `.venv\Scripts\python -m unittest discover tests` : les tests résolvent les 36 épreuves comme le ferait un joueur. |

## Modifier la plateforme

### Organisation des fichiers

```
CTF-Platform/
├── demarrer.bat, demarrer-vpn.bat   lancement en un double-clic
├── installer.py                     crée les flags, les fichiers d'épreuves, la base et le compte professeur
├── lancer.py                        lance la plateforme et le serveur d'épreuves
├── config.py                        ports, adresse du VPN, nom du CTF
├── plateforme/
│   ├── app.py                       API JSON (/api/...) et service de l'interface
│   ├── db.py                        base SQLite et calcul du classement
│   └── web/                         interface React compilée (ne pas modifier à la main)
├── frontend/                        code source de l'interface React
│   └── src/pages/                   une page par fichier
├── epreuves/
│   ├── catalogue.py                 liste des épreuves
│   ├── fichiers.py                  fabrication des fichiers à télécharger
│   ├── serveur.py                   serveur d'épreuves volontairement vulnérable
│   └── templates/                   pages HTML de ce serveur
├── vpn/
│   ├── generer.py                   création des fichiers WireGuard
│   └── pare-feu.ps1                 règles du pare-feu Windows
├── tests/test_ctf.py
└── data/                            créé par installer.py ; secret, jamais publié
```

### Changer le nom du CTF

Modifiez `NOM_CTF` dans `config.py`, puis redémarrez le serveur.

### Ajouter ou modifier une épreuve

1. Ajoutez une entrée dans `epreuves/catalogue.py`. Les commentaires en haut du fichier décrivent chaque champ.
2. Une épreuve à fichier se fabrique dans `epreuves/fichiers.py`. Une épreuve web se code dans `epreuves/serveur.py`.
3. Lancez `installer.py --reinitialiser` : cela crée les nouveaux flags, mais **efface les comptes**. Faites-le avant le CTF.

### Modifier l'interface (React)

L'interface est une application React construite avec Vite. Flask sert la version compilée dans `plateforme/web`, donc **Node.js n'est nécessaire que pour modifier l'interface**, pas pour faire tourner le CTF.

```
cd frontend
npm install
npm run dev      # aperçu en direct sur http://localhost:5173, avec demarrer.bat lancé à côté
npm run build    # met à jour plateforme/web
```

Après chaque modification, lancez `npm run build`, puis rechargez la page avec `Ctrl+F5`.

Les pages du serveur d'épreuves (port 8001) restent en HTML simple, dans `epreuves/templates/`, car leurs failles en dépendent.

## Sécurité

- N'ouvrez jamais les ports 8000 et 8001 sur Internet. Seul le port UDP 51820 du VPN doit l'être.
- Les failles des épreuves sont confinées : base SQL en mémoire recréée à chaque requête, fichiers fictifs, aucune commande système exécutée. Ce n'est pas pour autant une machine virtuelle : évitez de lancer le CTF sur un PC qui contient des données sensibles.
- Le VPN ne donne accès qu'au serveur, et le trafic Internet des étudiants n'y passe pas. Les étudiants ne peuvent pas se joindre entre eux tant que le routage IP est désactivé sur le serveur, ce qui est le réglage par défaut. Docker et le partage de connexion Windows l'activent.
- Les mots de passe sont hachés. Les connexions et les envois de flags sont limités pour empêcher de les deviner en masse.
- Aucun flag ni aucune solution n'est envoyé au navigateur avant d'avoir été trouvé : un test le vérifie.

## Dépannage

| Problème | Que vérifier |
|---|---|
| WireGuard n'affiche aucune « dernière poignée de main » | L'adresse du VPN est fausse, le port UDP 51820 est bloqué, ou le Wi-Fi isole les appareils. |
| Le VPN est connecté, mais la page ne s'ouvre pas | Avez-vous lancé `demarrer-vpn.bat` et `pare-feu.ps1` ? Une règle du pare-feu Windows qui bloque `python.exe` reste prioritaire : supprimez-la. |
| « L'adresse VPN n'existe pas » | Activez le tunnel `ctf-serveur` dans WireGuard avant de lancer la plateforme. |
| « Le port 8000 est déjà utilisé » | Le CTF tourne déjà dans une autre fenêtre : fermez-la. |
| « Interface React absente » | Lancez `npm install` puis `npm run build` dans `frontend`. |
| « Ouvrir l'épreuve » affiche « Les épreuves ouvriront au départ du CTF » | Le CTF est encore en attente : ouvrez-le depuis l'administration. |
| Une modification de l'interface n'apparaît pas | Lancez `npm run build`, puis rechargez avec `Ctrl+F5`. |
# CTF-Plateform
