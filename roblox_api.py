"""Tout ce qui n'est pas de l'interface : chiffrement, stockage, API Roblox, lancement.

Logique de lancement, VIP, Quick Log In, Load Region et doublons traduite en Python
depuis Roblox Account Manager (ic3w0lf22, GPL-3.0). Voir LICENSE.
Seuls les serveurs *.roblox.com (et leur CDN rbxcdn.com pour les images) sont contactés.
"""
import base64
import ctypes
import ctypes.wintypes as wt
import hashlib
import hmac
import json
import os
import random
import re
import subprocess
import time
import uuid
from urllib.parse import quote

import requests

DOSSIER = os.path.join(os.environ["LOCALAPPDATA"], "RobloxComptes")
FICHIER = os.path.join(DOSSIER, "comptes.json")
NAVIGATEUR = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
SANS_FENETRE = subprocess.CREATE_NO_WINDOW


# ======================= Chiffrement =======================

class _Blob(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi(donnees: bytes, chiffrer: bool) -> bytes:
    tampon = ctypes.create_string_buffer(donnees, len(donnees))
    entree = _Blob(len(donnees), ctypes.cast(tampon, ctypes.POINTER(ctypes.c_char)))
    sortie = _Blob()
    crypt32 = ctypes.windll.crypt32
    fonction = crypt32.CryptProtectData if chiffrer else crypt32.CryptUnprotectData
    if not fonction(ctypes.byref(entree), None, None, None, None, 1, ctypes.byref(sortie)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(sortie.pbData, sortie.cbData)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.cast(sortie.pbData, ctypes.c_void_p))


class CoffreDPAPI:
    """Par défaut : seul ton compte Windows, sur ce PC, peut déchiffrer."""
    def chiffrer(self, texte: str) -> str:
        return base64.b64encode(_dpapi(texte.encode(), True)).decode()

    def dechiffrer(self, texte: str) -> str:
        return _dpapi(base64.b64decode(texte), False).decode()


class CoffreMotDePasse:
    """Option « mot de passe » (comme RAM) : le fichier marche sur n'importe quel PC.
    Clé tirée du mot de passe par scrypt ; chiffrement HMAC-SHA256 en mode compteur
    + HMAC d'authentification (encrypt-then-MAC). Uniquement la bibliothèque standard."""
    def __init__(self, mot_de_passe: str, sel: bytes):
        cle = hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1, dklen=64)
        self.cle_chiffrement, self.cle_mac = cle[:32], cle[32:]

    def _flux(self, nonce: bytes, taille: int) -> bytes:
        bloc, i = b"", 0
        while len(bloc) < taille:
            bloc += hmac.new(self.cle_chiffrement, nonce + i.to_bytes(8, "big"), hashlib.sha256).digest()
            i += 1
        return bloc[:taille]

    def chiffrer(self, texte: str) -> str:
        nonce, clair = os.urandom(16), texte.encode()
        chiffre = bytes(a ^ b for a, b in zip(clair, self._flux(nonce, len(clair))))
        tag = hmac.new(self.cle_mac, nonce + chiffre, hashlib.sha256).digest()
        return base64.b64encode(nonce + chiffre + tag).decode()

    def dechiffrer(self, texte: str) -> str:
        brut = base64.b64decode(texte)
        nonce, chiffre, tag = brut[:16], brut[16:-32], brut[-32:]
        attendu = hmac.new(self.cle_mac, nonce + chiffre, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, attendu):
            raise ValueError("Mot de passe incorrect.")
        return bytes(a ^ b for a, b in zip(chiffre, self._flux(nonce, len(chiffre)))).decode()


# ======================= Stockage =======================

PARAMETRES_DEFAUT = {"multi_auto": False, "fermer_doublon": True, "shuffle": False,
                     "max_recents": 8, "theme": "Sombre"}


def nouveau_tracker() -> str:
    """BrowserTrackerID propre à chaque compte (même format que RAM) : sert à
    retrouver la fenêtre Roblox de ce compte (« Prevent Duplicate Instances »)."""
    return f"{random.randint(100000, 174999)}{random.randint(100000, 899999)}"


def charger_fichier() -> dict:
    try:
        with open(FICHIER, encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        d = {}
    d.setdefault("chiffrement", "dpapi")
    d.setdefault("comptes", [])
    d.setdefault("recents", [])   # [{"place": "123", "nom": "Brookhaven"}]
    d.setdefault("favoris", [])
    d["parametres"] = {**PARAMETRES_DEFAUT, **d.get("parametres", {})}
    for c in d["comptes"]:
        c.setdefault("groupe", "Default")
        c.setdefault("tracker", nouveau_tracker())
        c.pop("description", None)  # ancienne version : la description n'est plus utilisée
    d.pop("place", None)
    return d


def sauver_fichier(donnees: dict):
    os.makedirs(DOSSIER, exist_ok=True)
    temporaire = FICHIER + ".tmp"
    with open(temporaire, "w", encoding="utf-8") as f:
        json.dump(donnees, f, indent=2, ensure_ascii=False)
    os.replace(temporaire, FICHIER)  # écriture atomique : pas de fichier corrompu


# ======================= API Roblox =======================

def session_roblox(cookie: str | None = None) -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = NAVIGATEUR
    if cookie:
        s.cookies.set(".ROBLOSECURITY", cookie, domain=".roblox.com")
    return s


def post_csrf(s: requests.Session, url: str, **kw) -> requests.Response:
    """POST qui gère le jeton anti-CSRF de Roblox (1er essai = 403 + jeton)."""
    r = s.post(url, timeout=15, **kw)
    if r.status_code == 403 and "x-csrf-token" in r.headers:
        s.headers["X-CSRF-TOKEN"] = r.headers["x-csrf-token"]
        r = s.post(url, timeout=15, **kw)
    return r


def get_json(url: str, cookie: str | None = None):
    r = session_roblox(cookie).get(url, timeout=15)
    r.raise_for_status()
    return r.json()


def utilisateur_connecte(cookie: str) -> dict:
    return get_json("https://users.roblox.com/v1/users/authenticated", cookie)


def id_utilisateur(nom: str) -> int:
    r = requests.post("https://users.roblox.com/v1/usernames/users",
                      json={"usernames": [nom], "excludeBannedUsers": True}, timeout=15)
    r.raise_for_status()
    if not r.json()["data"]:
        raise RuntimeError(f"Utilisateur « {nom} » introuvable.")
    return r.json()["data"][0]["id"]


def ticket_authentification(cookie: str) -> str:
    s = session_roblox(cookie)
    r = post_csrf(s, "https://auth.roblox.com/v1/authentication-ticket",
                  headers={"Referer": "https://www.roblox.com/", "Content-Type": "application/json"})
    ticket = r.headers.get("rbx-authentication-ticket")
    if not ticket:
        raise RuntimeError(f"Ticket refusé (code {r.status_code}).\n"
                           "La session a sans doute expiré : refais « Add Account » pour ce compte.")
    return ticket


# ---------- Jeux / serveurs ----------

def nom_jeu(place: str) -> str:
    try:
        univers = get_json(f"https://apis.roblox.com/universes/v1/places/{place}/universe")["universeId"]
        return get_json(f"https://games.roblox.com/v1/games?universeIds={univers}")["data"][0]["name"]
    except Exception:
        return ""


def serveurs(place: str, petits_dabord=True, curseur="") -> tuple[list, str]:
    ordre = "Asc" if petits_dabord else "Desc"
    d = get_json(f"https://games.roblox.com/v1/games/{place}/servers/Public"
                 f"?sortOrder={ordre}&limit=100&excludeFullGames=true&cursor={curseur}")
    return d["data"], d.get("nextPageCursor") or ""


def job_au_hasard(place: str) -> str:
    """Shuffle JobId : un serveur public au hasard (non plein)."""
    liste, _ = serveurs(place, petits_dabord=False)
    return random.choice(liste)["id"] if liste else ""


def jeux_populaires() -> list:
    d = get_json(f"https://apis.roblox.com/explore-api/v1/get-sorts?sessionId={uuid.uuid4()}")
    for tri in d["sorts"]:
        if tri.get("games"):
            return tri["games"]
    return []


def chercher_jeux(texte: str) -> list:
    d = get_json(f"https://apis.roblox.com/search-api/omni-search?searchQuery={quote(texte)}"
                 f"&sessionId={uuid.uuid4()}&pageType=all")
    return [j for groupe in d.get("searchResults", []) if groupe.get("contentGroupType") == "Game"
            for j in groupe["contents"]]


def lieux_univers(place: str) -> list:
    univers = get_json(f"https://apis.roblox.com/universes/v1/places/{place}/universe")["universeId"]
    return get_json(f"https://develop.roblox.com/v1/universes/{univers}/places?limit=100")["data"]


def tenues(id_joueur: int) -> list:
    return get_json(f"https://avatar.roblox.com/v1/users/{id_joueur}/outfits?page=1&itemsPerPage=50")["data"]


def image_png(url_api: str) -> bytes | None:
    """Télécharge une miniature (API thumbnails -> CDN rbxcdn.com)."""
    d = get_json(url_api)["data"]
    if not d or not d[0].get("imageUrl"):
        return None
    return requests.get(d[0]["imageUrl"], timeout=15).content


def ip_serveur(cookie: str, place: str, job: str) -> str:
    """« Load Region » de RAM : demande à Roblox l'adresse du serveur.
    RAM envoie ensuite l'IP à un site de géolocalisation : on ne le fait PAS
    (règle « rien hors de Roblox »), on affiche juste l'IP et le ping."""
    s = session_roblox(cookie)
    s.headers["User-Agent"] = "Roblox/WinInet"
    r = post_csrf(s, "https://gamejoin.roblox.com/v1/join-game-instance",
                  json={"gameId": job, "placeId": int(place)})
    script = (r.json() or {}).get("joinScript") or {}
    ip = script.get("MachineAddress") or ""
    if not ip and script.get("UdmuxEndpoints"):
        ip = script["UdmuxEndpoints"][0].get("Address", "")
    return ip


def ping(ip: str) -> str:
    sortie = subprocess.run(["ping", "-n", "1", "-w", "1500", ip], capture_output=True,
                            text=True, creationflags=SANS_FENETRE).stdout
    m = re.search(r"[=<](\d+)\s?ms", sortie)
    return f"{m.group(1)} ms" if m else "?"


# ---------- VIP / partage ----------

def lire_lien_vip(texte: str) -> tuple[str, str]:
    """Accepte un lien de serveur VIP. Renvoie (place, linkCode)."""
    m = re.search(r"games/(\d+).*privateServerLinkCode=([\w-]+)", texte)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r"share\?code=(\w+)&type=Server", texte)
    if m:  # nouveaux liens « share » de Roblox
        r = requests.post("https://apis.roblox.com/sharelinks/v1/resolve-link",
                          json={"linkId": m.group(1), "linkType": "Server"}, timeout=15)
        d = r.json().get("privateServerInviteData") or {}
        if d:
            return str(d["placeId"]), d["linkCode"]
    return "", ""


def code_acces_vip(cookie: str, place: str, code_lien: str) -> str:
    s = session_roblox(cookie)
    r = s.get(f"https://www.roblox.com/games/{place}?privateServerLinkCode={code_lien}", timeout=15)
    m = re.search(r"Roblox\.GameLauncher\.joinPrivateGame\(\d+\,\s*'(\w+-\w+-\w+-\w+-\w+)'", r.text)
    return m.group(1) if m else ""


# ---------- Lancement ----------

def fermer_ancienne_instance(tracker: str):
    """« Prevent Duplicate Instances » : ferme le Roblox déjà ouvert par ce compte."""
    cmd = ("Get-CimInstance Win32_Process -Filter \"Name='RobloxPlayerBeta.exe'\" | "
           "ForEach-Object { \"$($_.ProcessId)`t$($_.CommandLine)\" }")
    sortie = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                            text=True, creationflags=SANS_FENETRE).stdout
    for ligne in sortie.splitlines():
        pid, _, ligne_cmd = ligne.partition("\t")
        m = re.search(r"-b (\d+)", ligne_cmd)
        if m and m.group(1) == tracker:
            subprocess.run(["taskkill", "/PID", pid], capture_output=True, creationflags=SANS_FENETRE)
            time.sleep(0.5)
            subprocess.run(["taskkill", "/F", "/PID", pid], capture_output=True, creationflags=SANS_FENETRE)


def lancer_roblox(compte: dict, cookie: str, place="", job="", suivre_id=None,
                  fermer_doublon=True, shuffle=False):
    """Équivalent de Account.JoinServer() de RAM."""
    tracker = compte["tracker"]
    code_lien = code_acces = ""
    if place and not place.isdigit():  # lien VIP collé dans « Place ID »
        place, code_lien = lire_lien_vip(place)
        if not place:
            raise RuntimeError("Lien VIP non reconnu.")
        code_acces = code_acces_vip(cookie, place, code_lien)
    if shuffle and place and not job and not code_lien and not suivre_id:
        job = job_au_hasard(place)

    ticket = ticket_authentification(cookie)
    if fermer_doublon:
        fermer_ancienne_instance(tracker)

    heure = int(time.time() * 1000)
    lanceur = "https://assetgame.roblox.com/game/PlaceLauncher.ashx?"
    if code_lien:
        lanceur += f"request=RequestPrivateGame&placeId={place}&accessCode={code_acces}&linkCode={code_lien}"
    elif suivre_id:
        lanceur += f"request=RequestFollowUser&userId={suivre_id}"
    elif place:
        lanceur += (f"request=RequestGame{'Job' if job else ''}&browserTrackerId={tracker}"
                    f"&placeId={place}{'&gameId=' + job if job else ''}&isPlayTogetherGame=false")
    else:
        lanceur = ""
    url = f"roblox-player:1+launchmode:{'play' if lanceur else 'app'}+gameinfo:{ticket}+launchtime:{heure}"
    if lanceur:
        url += f"+placelauncherurl:{quote(lanceur, safe='')}"
    url += f"+browsertrackerid:{tracker}+robloxLocale:fr_fr+gameLocale:fr_fr+channel:+LaunchExp:InApp"
    os.startfile(url)
    return place


# ---------- Quick Log In ----------

def quick_login_infos(cookie: str, code: str) -> dict:
    s = session_roblox(cookie)
    r = post_csrf(s, "https://apis.roblox.com/auth-token-service/v1/login/enterCode", json={"code": code})
    if not r.ok:
        raise RuntimeError(f"Code refusé ({r.status_code}).")
    return r.json()


def quick_login_valider(cookie: str, code: str):
    s = session_roblox(cookie)
    r = post_csrf(s, "https://apis.roblox.com/auth-token-service/v1/login/validateCode", json={"code": code})
    if not r.ok:
        raise RuntimeError(f"Validation refusée ({r.status_code}).")


# ======================= Multi Roblox =======================

_verrous = []


def processus_roblox() -> list[str]:
    """Roblox reste parfois ouvert en arrière-plan, sans fenêtre visible."""
    sortie = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True,
                            text=True, creationflags=SANS_FENETRE).stdout
    return sorted({l.split(",")[0].strip('"') for l in sortie.splitlines()
                   if l.lower().startswith('"roblox')})


def fermer_tout_roblox():
    for nom in processus_roblox():
        subprocess.run(["taskkill", "/F", "/IM", nom], capture_output=True, creationflags=SANS_FENETRE)
    time.sleep(1)


def activer_multi_roblox() -> bool:
    """Comme RAM : on prend le verrou « une seule instance » avant Roblox.
    Roblox doit être fermé, sinon c'est lui qui le détient déjà."""
    if _verrous:
        return True
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)  # GetLastError fiable
    k32.CreateMutexW.restype = wt.HANDLE
    k32.CreateMutexW.argtypes = [ctypes.c_void_p, wt.BOOL, wt.LPCWSTR]
    for nom in ("ROBLOX_singletonMutex", "ROBLOX_singletonEvent"):
        handle = k32.CreateMutexW(None, True, nom)
        if not handle or ctypes.get_last_error() == 183:  # 183 = existe déjà
            for h in _verrous + ([handle] if handle else []):
                k32.CloseHandle(h)
            _verrous.clear()
            return False
        _verrous.append(handle)
    return True
