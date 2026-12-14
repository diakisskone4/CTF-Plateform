# Participer au CTF

Un CTF (Capture the Flag) est un jeu de sécurité informatique. Chaque épreuve cache un flag, un petit texte secret. Trouvez-le, envoyez-le sur la plateforme et gagnez des points.

Votre professeur vous donne deux choses :

- un fichier `ctf-joueurXXX.conf`, rien que pour vous ;
- un code d'inscription.

## 1. Se connecter au VPN

La plateforme n'est accessible que par un VPN. Votre fichier `.conf` contient votre accès.

**Windows ou macOS**

1. Installez WireGuard : https://www.wireguard.com/install/
2. Cliquez sur « Importer tunnel(s) depuis un fichier » et choisissez votre fichier `.conf`.
3. Cliquez sur « Activer ».

**Linux (Kali, Ubuntu…)**

```bash
sudo apt install -y wireguard
sudo install -m 600 ctf-joueurXXX.conf /etc/wireguard/
sudo wg-quick up ctf-joueurXXX
```

Pour vous déconnecter : `sudo wg-quick down ctf-joueurXXX`

**Téléphone :** installez l'application WireGuard, appuyez sur « + », puis importez le fichier.

Ne prêtez pas votre fichier. S'il sert à deux endroits en même temps, les deux connexions se coupent. Votre navigation Internet habituelle ne passe pas par ce VPN.

## 2. Créer votre compte

1. Allez sur **http://10.66.0.1:8000**. Tapez bien `http`, sans « s », et `:8000` à la fin.
2. Cliquez sur « Créer un compte ».
3. Choisissez un pseudo et un mot de passe d'au moins 8 caractères, puis entrez le code d'inscription.

Tant que le CTF n'a pas commencé, la page indique « Le CTF n'a pas encore commencé ». Les épreuves s'affichent d'elles-mêmes au départ, sans recharger la page.

## 3. Jouer

Les épreuves sont présentées en cartes, classées par catégorie. Chaque carte a un drapeau, gris tant que vous n'avez pas trouvé son flag.

1. Cliquez sur une carte pour ouvrir l'épreuve.
2. Selon l'épreuve :
   - **« Ouvrir l'épreuve »** ouvre un site à attaquer dans un nouvel onglet ;
   - **« Télécharger »** donne un fichier à analyser. Un petit texte ou une image s'affiche aussi directement dans la page.
3. Le flag ressemble à `CTF{texte_1a2b3c4d}`. Copiez-le en entier, accolades comprises.
4. Collez-le dans le champ « Flag » et cliquez sur « Envoyer le flag ».

Si le flag est exact, vos points s'ajoutent aussitôt et le drapeau rejoint votre collection en haut de la page. Chaque flag compte une seule fois.

## Le chrono

Si votre professeur a programmé un chrono, « Fin dans … » s'affiche en haut de l'écran, en rouge pendant les 5 dernières minutes. L'heure qui compte est celle du serveur, pas celle de votre appareil : envoyez vos flags avant la fin.

À la fin, la page affiche **« CTF arrêté. Veuillez vérifier le classement. »** Les flags ne sont plus acceptés. Cliquez sur « Voir le classement » pour connaître votre rang.

## Conseils

Les épreuves n'ont pas d'indice : lisez bien leur description. Commencez par **« Bienvenue à bord »** : le flag est dans la page Règles.

## Le classement

La page Classement se met à jour toute seule. À égalité de points, le premier arrivé à ce score passe devant.

## Les règles

- Le jeu est individuel : ne partagez ni flag ni solution.
- Après 10 flags faux en une minute, vous devez patienter.
- N'attaquez que le serveur d'épreuves (port 8001), celui qu'ouvre le bouton « Ouvrir l'épreuve ». La plateforme (port 8000), le VPN et les ordinateurs des autres joueurs sont interdits.
- Pas de déni de service ni de scan massif : aucune épreuve n'en a besoin.
- N'utilisez ces techniques que sur des systèmes pour lesquels vous avez une autorisation. Ailleurs, c'est illégal.

## Outils utiles

- les outils de développement du navigateur : touche `F12`, et `Ctrl+U` pour le code source d'une page ;
- [CyberChef](https://gchq.github.io/CyberChef/), pour décoder et transformer du texte ;
- Wireshark, pour les captures réseau ;
- Python, pour écrire de petits scripts.

Kali Linux est pratique, mais pas obligatoire.

## En cas de problème

| Problème | Que faire |
|---|---|
| La page ne s'ouvre pas | Vérifiez que le tunnel est activé dans WireGuard, et que l'adresse est bien `http://10.66.0.1:8000`. |
| WireGuard n'affiche pas de « dernière poignée de main » | Essayez un autre réseau, ou prévenez votre professeur. |
| « Ce code d'inscription est faux » | Redemandez le code à votre professeur. |
| Mot de passe oublié | Votre professeur peut vous en donner un nouveau. |
| « Ce n'est pas le bon flag » | Vérifiez que vous avez copié le flag en entier, de `CTF{` jusqu'à `}`, sans espace. |
| « CTF arrêté » | Le chrono est arrivé à zéro ou le professeur a terminé le CTF : consultez le classement. |
| « Les épreuves ouvriront au départ du CTF » | Le CTF n'a pas encore commencé : attendez le signal. |
