# Roblox Account Manager : version Python open source (non officielle)

Gestionnaire multi-comptes Roblox **open source** (GPL-3.0), réécrit en Python sur le modèle de [Roblox Account Manager](https://github.com/ic3w0lf22/Roblox-Account-Manager) d'ic3w0lf22.

> ⚠️ **Ce n'est pas le projet officiel.** Ce dépôt n'est ni affilié ni approuvé par ic3w0lf22 ni par Roblox Corporation. Le projet original est archivé depuis octobre 2024.

**Roblox continue de tourner quand tu fermes l'app :** les Roblox déjà lancés restent ouverts.

Usage personnel, uniquement avec des comptes **secondaires**. La version publiée est **vierge** : aucun compte, aucun cookie, aucun mot de passe. Chacun ajoute les siens.

Différences avec RAM :
- ce sont de simples scripts Python, sans exe, donc **le Contrôle intelligent des applications reste activé** ;
- **aucun mot de passe Roblox n'est stocké**. Tu te connectes toi-même sur la vraie page roblox.com ;
- les cookies de session sont **chiffrés**, avec Windows DPAPI par défaut, dans `%LOCALAPPDATA%\RobloxComptes\comptes.json` ;
- l'outil ne contacte que les serveurs de Roblox (`*.roblox.com`, et `rbxcdn.com` pour les images).

## Installation sur un nouveau PC

1. Installe **Python 3.12 ou plus récent** depuis [python.org/downloads](https://www.python.org/downloads/), avec les options par défaut. Python est signé, donc le Contrôle intelligent des applications ne le bloque pas.
2. **Avant d'extraire le zip** : clic droit sur le zip → *Propriétés* → coche **Débloquer** → *OK*. Sinon, Windows peut bloquer les fichiers `.bat` venus d'Internet.
0. Sur GitHub : bouton vert **Code → Download ZIP**.
3. Extrais le dossier où tu veux, par exemple dans *Documents*, puis double-clique sur **`Installer.bat`**. Il installe ce qu'il faut et crée le raccourci sur le Bureau.

Le gestionnaire est **vide** au départ. Chacun ajoute ses propres comptes avec *Add Account*, et les données restent sur son PC (`%LOCALAPPDATA%\RobloxComptes`), jamais dans ce dossier.

## Démarrer

Double-clique sur le raccourci **Roblox Account Manager** du Bureau (même logo que RAM). `Lancer.bat` fait la même chose.

## Fichiers

| Fichier | Contenu |
|---|---|
| `Installer.bat` | Installation (une seule fois) et création du raccourci. |
| `Lancer.bat` | Autre façon de démarrer. |
| `icone.ico` | Logo de RAM (repris de son dépôt, GPL-3.0). |
| `roblox_comptes.pyw` | Fenêtre principale. |
| `fenetres.py` | Fenêtres Utilities, Account Utilities et Settings. |
| `roblox_api.py` | Chiffrement, appels à Roblox, lancement, Multi Roblox. |
| `LICENSE` | Licence GPL-3.0. |

## Fenêtre principale

| Élément | Ce qu'il fait |
|---|---|
| **Add Account** | Ouvre la page de connexion roblox.com. Connecte-toi (identifiant, mot de passe, 2FA). La fenêtre se ferme toute seule et le compte apparaît dans la liste. Refais-le si un compte est « expiré ». |
| **▾ (à côté d'Add Account)** | Importer un cookie. Déconseillé : n'importe jamais un cookie qu'on t'a donné. |
| **Remove** | Retire les comptes sélectionnés. |
| **Hide Usernames** | Masque les pseudos, utile si tu partages ton écran. |
| **Open App** | Ouvre Roblox connecté au compte choisi, sans aller dans un jeu. |
| **Current Place** | Affiche le **nom du jeu** correspondant au Place ID. |
| **Place ID** | Le numéro du jeu : `roblox.com/games/`**`4924922222`**`/...`. La flèche ▾ montre les **jeux récents**. Tu peux aussi y coller un **lien de serveur VIP**. |
| **Job ID** | Le numéro d'un **serveur précis** du jeu (chaque jeu a plein de serveurs). Vide = Roblox choisit un serveur. Rempli = tout le monde va dans **le même serveur**, pratique pour mettre tes comptes ensemble. Le plus simple : *Utilities → Servers*, choisis un serveur puis *Set as Job ID*. |
| **⤨ (Shuffle)** | Si le Job ID est vide, l'outil prend un serveur au hasard à chaque lancement. |
| **💾** | Enregistre le Place ID et le Job ID sur le compte sélectionné. Ils reviennent quand tu cliques sur ce compte. |
| **Join Server** (ou double-clic) | Lance le ou les comptes sélectionnés dans le jeu (Ctrl+clic pour en choisir plusieurs). |
| **Utilities** | Serveurs, jeux, favoris, Universe, tenues (voir plus bas). |
| **Follow** | Tape un pseudo pour rejoindre le serveur de ce joueur, si ses paramètres l'autorisent. |
| **Set Alias** | Donne un **surnom** au compte, affiché dans la colonne *Alias* (par exemple « farm » ou « compte de Léo »), pour t'y retrouver. |
| **Multi Roblox** | Permet d'ouvrir plusieurs Roblox en même temps (voir plus bas). |
| **Account Utilities** | Quick Log In : connecter le compte sur un autre appareil grâce au code à 6 caractères. |
| **Open Browser** | Ouvre roblox.com déjà connecté au compte, pour changer le mot de passe, l'e-mail, les paramètres… |
| **Edit Theme** | Change le thème : Sombre, Clair ou Bleu nuit. |
| **⚙** | Settings : Multi Roblox au démarrage, Prevent Duplicate, délai entre deux lancements, chiffrement par mot de passe. |

**Groupes :** clic droit sur un compte → *Groups ▸ Move to* → *Nouveau groupe…*. Un numéro de 0 à 999 devant le nom fixe l'ordre (« 1 Farm » passe avant « 2 Main »), et le numéro n'est pas affiché. Tu peux **glisser-déposer** un compte pour le déplacer, et cliquer sur un en-tête de colonne pour trier.

**Last Used :** affiche la date du dernier lancement de chaque compte. Clique sur l'en-tête pour trier.

## Utilities

| Onglet | Ce qu'il fait |
|---|---|
| **Servers** | Liste les serveurs du jeu en cours (joueurs, ping), petits serveurs d'abord. *Join* rejoint le serveur choisi. *Load Region* affiche l'**IP** et le **ping réel** du serveur. RAM affiche aussi la ville, mais pour ça il envoie l'IP à un site externe : ici, on ne le fait pas. |
| **Games** | Jeux populaires, avec une recherche. Double-clic pour mettre le jeu dans Place ID, ★ pour l'ajouter aux favoris. |
| **Favorites** | Tes jeux favoris. |
| **Universe** | Les sous-lieux du jeu en cours. Double-clic pour y aller directement. |
| **Outfits** | Tape un pseudo pour voir son avatar et ses tenues. |

## Multi Roblox : plusieurs comptes en même temps

1. Démarre l'outil **avant** Roblox, ou ferme Roblox. Si Roblox tourne encore en arrière-plan sans fenêtre visible, l'outil te propose de le fermer.
2. Coche **Multi Roblox**. Tu peux aussi l'activer au démarrage dans ⚙.
3. Sélectionne plusieurs comptes avec Ctrl+clic, puis clique sur **Join Server**. Ils se lancent un par un, à 8 s d'intervalle par défaut.

**Les comptes ne se déconnectent pas entre eux :** chaque compte a sa propre session. En revanche, **le même compte lancé deux fois** se fait déconnecter (« même compte connecté ailleurs »). C'est pour ça que l'option *Prevent Duplicate* ferme d'abord l'ancien Roblox de ce compte.

Le mode reste actif tant que l'outil est ouvert. Si tu fermes l'outil, les Roblox déjà lancés continuent de tourner.

## Risques et règles de Roblox

- **Multi Roblox** : Roblox ne le prend pas officiellement en charge. L'outil utilise la même méthode que RAM : il prend le verrou « une seule instance » à la place de Roblox. Ce n'est pas de la triche, mais une mise à jour peut le casser, et le risque de sanction n'est pas garanti nul.
- **Comptes secondaires** : ils sont autorisés. Il est interdit de s'en servir pour contourner un bannissement, faire de l'AFK farming là où le jeu l'interdit, manipuler des échanges ou des votes, ou harceler quelqu'un.
- **Un cookie = un accès complet au compte.** Ne donne jamais `comptes.json` ni un cookie. Un virus qui tourne sur ta session Windows peut lire les cookies malgré le chiffrement, alors garde ton **compte principal en dehors**.
- **Mot de passe de chiffrement (⚙)** : il remplace DPAPI et rend le fichier utilisable sur un autre PC. Si tu l'oublies, il faudra rajouter tes comptes.

## Ce qui n'a pas été repris de RAM

| Fonction RAM | Pourquoi |
|---|---|
| Account Control / Nexus | Demande un exécuteur de scripts (triche) |
| Aide aux captchas | Contournement de captcha |
| Import identifiant:mot de passe, Save / Copy Password | Aucun mot de passe stocké |
| Copy rbx-player link | Dangereux : quiconque a ce lien peut jouer avec ton compte |
| API web locale | Lourde, et une porte d'entrée pour un malware |
| Join Group en masse | Captchas, et ressemble à du spam |
| FPS Unlocker | Le réglage FPS existe maintenant dans les paramètres de Roblox |
| Player Finder, Close Roblox Beta | Bloqué par Roblox, ou obsolète |
| Refresh automatique des cookies | Il déconnecte tes autres sessions |

L'apparence est proche de RAM, mais pas identique au pixel : c'est du Tkinter, pas du WinForms.

## Dépannage

**« Add Account » ne fait rien, ou affiche une erreur avec « webview » ou « clr » dedans.** La fenêtre de connexion a besoin de `pywebview`, qui s'installe avec Python.
1. Relance **`Installer.bat`** et lis ce qu'il affiche. Il indique la version de Python et vérifie pywebview.
2. Si `Installer.bat` est bloqué par Windows, c'est qu'il n'a pas été **débloqué** (clic droit sur le zip → Propriétés → Débloquer, puis réextraire). Tu peux aussi taper dans un terminal : `py -m pip install pywebview requests`.
3. Si ça échoue toujours, installe Python depuis **python.org**, plutôt que depuis le Microsoft Store, puis relance `Installer.bat`.
4. Il faut aussi **Microsoft Edge WebView2**. Il est déjà présent sous Windows 11. Sous Windows 10, il faut parfois l'installer depuis le site de Microsoft (« WebView2 Runtime »).

## Tout supprimer

Supprime le dossier `%LOCALAPPDATA%\RobloxComptes`. Sur roblox.com, tu peux aussi aller dans *Paramètres → Sécurité → Se déconnecter de toutes les autres sessions*.

## Licence et crédits

Ce projet reprend, traduite en Python, la logique de [Roblox Account Manager](https://github.com/ic3w0lf22/Roblox-Account-Manager) © ic3w0lf22 : lancement, serveurs VIP, Quick Log In, Load Region, verrou Multi Roblox, BrowserTrackerID. Il est distribué sous la même licence, la **GNU GPL v3** (voir `LICENSE`). Si tu le partages, partage aussi le code source et ce fichier.
