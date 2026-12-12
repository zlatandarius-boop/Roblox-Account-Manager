"""Roblox Comptes : gestionnaire multi-comptes pour comptes SECONDAIRES,
sur le modèle de Roblox Account Manager (ic3w0lf22, GPL-3.0, voir LICENSE).

- Cookies de session chiffrés (DPAPI par défaut, ou mot de passe) dans
  %LOCALAPPDATA%\\RobloxComptes\\comptes.json. Aucun mot de passe Roblox stocké.
- Seuls les serveurs de Roblox sont contactés.
"""
import json
import os
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import roblox_api as api

THEMES = {  # fond, panneau, texte, bouton, sélection, accent
    "Sombre": ("#1e1e1e", "#2b2b2b", "#e6e6e6", "#333333", "#0a64c8", "#5fb0ff"),
    "Clair": ("#f0f0f0", "#ffffff", "#111111", "#e1e1e1", "#0078d7", "#0063b1"),
    "Bleu nuit": ("#141b2d", "#1f2940", "#dfe6f5", "#2a3655", "#3d5afe", "#8ab4ff"),
}


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Roblox Account Manager")
        self.iconbitmap(default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "icone.ico"))
        self.geometry("820x350")
        self.minsize(760, 330)
        self.d = api.charger_fichier()
        self.p = self.d["parametres"]
        self.coffre = self.ouvrir_coffre()
        self.glisse = None          # compte en cours de glisser-déposer
        self._minuteur_nom = None   # pour ne pas interroger Roblox à chaque touche
        self._construire()
        self.appliquer_theme()
        self.rafraichir()
        if self.p["multi_auto"]:
            self.multi.set(True)
            self.basculer_multi()

    # ======================= Données =======================

    def ouvrir_coffre(self):
        if self.d["chiffrement"] != "motdepasse":
            return api.CoffreDPAPI()
        self.withdraw()
        while True:
            mdp = simpledialog.askstring("Mot de passe", "Mot de passe de chiffrement :", show="*", parent=self)
            if mdp is None:
                sys.exit()
            coffre = api.CoffreMotDePasse(mdp, bytes.fromhex(self.d["sel"]))
            try:
                coffre.dechiffrer(self.d["verif"])
                self.deiconify()
                return coffre
            except ValueError:
                messagebox.showerror("Mot de passe", "Mot de passe incorrect.")

    def sauver(self):
        api.sauver_fichier(self.d)

    def cookie(self, compte: dict) -> str:
        return self.coffre.dechiffrer(compte["cookie"])

    def comptes_choisis(self, un_seul=False) -> list:
        ids = [i for i in self.liste.selection() if not i.startswith("g:")]
        choisis = [c for c in self.d["comptes"] if str(c["id"]) in ids]
        if not choisis:
            messagebox.showinfo("Compte", "Choisis d'abord un compte dans la liste.")
        return choisis[:1] if un_seul else choisis

    # ======================= Interface =======================

    def _construire(self):
        gauche = ttk.Frame(self, padding=(10, 10, 5, 10))
        droite = ttk.Frame(self, padding=(5, 10, 10, 10))
        gauche.pack(side="left", fill="both", expand=True)
        droite.pack(side="right", fill="y")

        # --- Liste des comptes (groupes = lignes parentes) ---
        self.liste = ttk.Treeview(gauche, columns=("alias", "date"), selectmode="extended")
        self.liste.heading("#0", text="Username", anchor="w", command=lambda: self.trier("nom"))
        self.liste.heading("alias", text="Alias", anchor="w", command=lambda: self.trier("alias"))
        self.liste.heading("date", text="Last Used", anchor="w", command=lambda: self.trier("dernier"))
        self.liste.column("#0", width=170)
        self.liste.column("alias", width=150)
        self.liste.column("date", width=95)
        self.liste.pack(fill="both", expand=True)
        self.liste.bind("<<TreeviewSelect>>", lambda e: self.afficher_selection())
        self.liste.bind("<Double-1>", lambda e: self.rejoindre())
        self.liste.bind("<Button-3>", self.menu_compte)
        self.liste.bind("<ButtonPress-1>", self.debut_glisser)
        self.liste.bind("<ButtonRelease-1>", self.fin_glisser)

        bas = ttk.Frame(gauche)
        bas.pack(fill="x", pady=(8, 0))
        ttk.Button(bas, text="Add Account", command=self.ajouter).pack(side="left", expand=True, fill="x")
        fleche = ttk.Menubutton(bas, width=0)
        menu_ajout = tk.Menu(fleche, tearoff=False)
        menu_ajout.add_command(label="Importer un cookie (déconseillé)", command=self.importer_cookie)
        fleche["menu"] = menu_ajout
        fleche.pack(side="left")
        ttk.Button(bas, text="Remove", command=self.supprimer).pack(side="left", expand=True, fill="x", padx=4)
        self.cacher = tk.BooleanVar()
        ttk.Checkbutton(bas, text="Hide Usernames", variable=self.cacher,
                        command=self.rafraichir).pack(side="left", padx=4)
        ttk.Button(bas, text="Open App", command=lambda: self.rejoindre(app=True)).pack(
            side="left", expand=True, fill="x")

        # --- Panneau de droite ---
        haut = ttk.Frame(droite)
        haut.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Label(haut, text="Current Place").pack(side="left")
        self.nom_jeu = ttk.Label(haut, text="", style="Accent.TLabel")
        self.nom_jeu.pack(side="left", padx=6)
        ttk.Button(haut, text="⚙", width=3, command=self.ouvrir_parametres).pack(side="right")

        ttk.Label(droite, text="Place ID").grid(row=1, column=0, sticky="w")
        ttk.Label(droite, text="Job ID").grid(row=1, column=1, sticky="w")
        self.place = ttk.Combobox(droite, width=20)
        self.place.grid(row=2, column=0, sticky="ew", padx=(0, 4))
        self.place.bind("<<ComboboxSelected>>", lambda e: self.choisir_recent())
        self.place.bind("<KeyRelease>", lambda e: self.place_modifiee())
        cadre_job = ttk.Frame(droite)
        cadre_job.grid(row=2, column=1, sticky="ew")
        self.shuffle = tk.BooleanVar(value=self.p["shuffle"])
        ttk.Checkbutton(cadre_job, text="⤨", variable=self.shuffle, command=self.basculer_shuffle).pack(side="left")
        self.job = ttk.Entry(cadre_job, width=20)
        self.job.pack(side="left", fill="x", expand=True)
        ttk.Button(cadre_job, text="💾", width=3, command=self.sauver_place_compte).pack(side="left", padx=(2, 0))

        ttk.Button(droite, text="Join Server", command=self.rejoindre).grid(
            row=3, column=0, sticky="ew", pady=6, padx=(0, 4))
        ttk.Button(droite, text="Utilities", command=self.ouvrir_utilitaires).grid(row=3, column=1, sticky="ew")

        self.suivre = ttk.Entry(droite)
        self.suivre.grid(row=4, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(droite, text="Follow", command=self.suivre_joueur).grid(row=4, column=1, sticky="ew", pady=2)

        self.alias = ttk.Entry(droite)
        self.alias.grid(row=5, column=0, sticky="ew", padx=(0, 4))
        ttk.Button(droite, text="Set Alias", command=self.definir_alias).grid(row=5, column=1, sticky="ew", pady=2)

        self.multi = tk.BooleanVar()
        ttk.Checkbutton(droite, text="Multi Roblox", variable=self.multi,
                        command=self.basculer_multi).grid(row=6, column=0, sticky="w", pady=(10, 2))
        ttk.Button(droite, text="Account Utilities", command=self.ouvrir_utilitaires_compte).grid(
            row=7, column=0, sticky="ew", padx=(0, 4), pady=2)
        ttk.Button(droite, text="Open Browser", command=self.ouvrir_navigateur).grid(
            row=7, column=1, sticky="ew", pady=2)
        ttk.Button(droite, text="Edit Theme", command=self.changer_theme).grid(
            row=8, column=0, sticky="ew", padx=(0, 4), pady=2)
        droite.columnconfigure(1, weight=1)
        self.maj_recents()

    def appliquer_theme(self):
        fond, panneau, texte, bouton, selection, accent = THEMES.get(self.p["theme"], THEMES["Sombre"])
        self.configure(bg=fond)
        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure(".", background=fond, foreground=texte, fieldbackground=panneau, bordercolor="#555")
        st.configure("TButton", background=bouton, foreground=texte, padding=4)
        st.map("TButton", background=[("active", selection)], foreground=[("active", "#fff")])
        st.configure("TMenubutton", background=bouton, foreground=texte)
        st.configure("TCheckbutton", background=fond, foreground=texte)
        st.map("TCheckbutton", background=[("active", fond)])
        st.configure("TEntry", fieldbackground=panneau, foreground=texte, insertcolor=texte)
        st.configure("TCombobox", fieldbackground=panneau, foreground=texte, background=bouton, arrowcolor=texte)
        st.map("TCombobox", fieldbackground=[("readonly", panneau)])
        st.configure("Accent.TLabel", foreground=accent, font=("Segoe UI", 9, "bold"))
        st.configure("Treeview", background=panneau, fieldbackground=panneau, foreground=texte, rowheight=22)
        st.configure("Treeview.Heading", background=bouton, foreground=texte)
        st.map("Treeview", background=[("selected", selection)], foreground=[("selected", "#fff")])
        st.configure("TNotebook", background=fond)
        st.configure("TNotebook.Tab", background=bouton, foreground=texte, padding=(8, 3))
        st.map("TNotebook.Tab", background=[("selected", selection)], foreground=[("selected", "#fff")])
        self.option_add("*Menu.background", panneau)
        self.option_add("*Menu.foreground", texte)

    def changer_theme(self):
        noms = list(THEMES)
        self.p["theme"] = noms[(noms.index(self.p["theme"]) + 1) % len(noms)] if self.p["theme"] in noms else noms[0]
        self.sauver()
        self.appliquer_theme()

    # ======================= Liste / groupes =======================

    @staticmethod
    def cle_groupe(nom: str):
        """Groupes triés par numéro (0 à 999) devant le nom, comme RAM ; le numéro est masqué."""
        m = re.match(r"(\d{1,3})\s*(.*)", nom)
        return (int(m.group(1)), m.group(2)) if m else (1000, nom)

    def rafraichir(self):
        selection = self.liste.selection()
        self.liste.delete(*self.liste.get_children())
        groupes = sorted({c["groupe"] for c in self.d["comptes"]}, key=self.cle_groupe)
        avec_groupes = groupes != ["Default"] and len(groupes) > 0
        for g in groupes if avec_groupes else []:
            self.liste.insert("", "end", iid="g:" + g, text=self.cle_groupe(g)[1] or g, open=True)
        for c in self.d["comptes"]:
            nom = "••••••" if self.cacher.get() else c["nom"]
            date = time.strftime("%d/%m %H:%M", time.localtime(c["dernier"])) if c.get("dernier") else ""
            parent = "g:" + c["groupe"] if avec_groupes else ""
            self.liste.insert(parent, "end", iid=str(c["id"]), text=nom, values=(c.get("alias", ""), date))
        garder = [i for i in selection if self.liste.exists(i)]
        if garder:
            self.liste.selection_set(garder)

    def trier(self, cle: str):
        inverse = cle == "dernier"
        self.d["comptes"].sort(key=lambda c: (c.get(cle) or (0 if inverse else "")) if cle == "dernier"
                               else str(c.get(cle, "")).lower(), reverse=inverse)
        self.sauver()
        self.rafraichir()

    def debut_glisser(self, e):
        ligne = self.liste.identify_row(e.y)
        self.glisse = ligne if ligne and not ligne.startswith("g:") else None

    def fin_glisser(self, e):
        cible = self.liste.identify_row(e.y)
        source, self.glisse = self.glisse, None
        if not source or not cible or cible == source:
            return
        comptes = self.d["comptes"]
        compte = next(c for c in comptes if str(c["id"]) == source)
        comptes.remove(compte)
        if cible.startswith("g:"):           # lâché sur un groupe : on l'y range
            compte["groupe"] = cible[2:]
            comptes.append(compte)
        else:                               # lâché sur un compte : on le place juste avant
            autre = next(c for c in comptes if str(c["id"]) == cible)
            compte["groupe"] = autre["groupe"]
            comptes.insert(comptes.index(autre), compte)
        self.sauver()
        self.rafraichir()

    def menu_compte(self, e):
        ligne = self.liste.identify_row(e.y)
        if not ligne or ligne.startswith("g:"):
            return
        if ligne not in self.liste.selection():
            self.liste.selection_set(ligne)
        menu = tk.Menu(self, tearoff=False)
        groupes = tk.Menu(menu, tearoff=False)
        for g in sorted({c["groupe"] for c in self.d["comptes"]} | {"Default"}, key=self.cle_groupe):
            groupes.add_command(label=g, command=lambda g=g: self.deplacer_groupe(g))
        groupes.add_separator()
        groupes.add_command(label="Nouveau groupe…", command=self.nouveau_groupe)
        menu.add_cascade(label="Groups ▸ Move to", menu=groupes)
        menu.add_command(label="Copy Username", command=lambda: self.copier("nom"))
        menu.add_command(label="Copy User ID", command=lambda: self.copier("id"))
        menu.add_separator()
        menu.add_command(label="Open Browser", command=self.ouvrir_navigateur)
        menu.add_command(label="Quick Log In", command=self.ouvrir_utilitaires_compte)
        menu.add_separator()
        menu.add_command(label="Remove", command=self.supprimer)
        menu.tk_popup(e.x_root, e.y_root)

    def nouveau_groupe(self):
        nom = simpledialog.askstring("Groupe", "Nom du groupe (un numéro 0-999 devant fixe l'ordre, ex. « 1 Farm ») :",
                                     parent=self)
        if nom and nom.strip():
            self.deplacer_groupe(nom.strip())

    def deplacer_groupe(self, groupe: str):
        for c in self.comptes_choisis():
            c["groupe"] = groupe
        self.sauver()
        self.rafraichir()

    def copier(self, champ: str):
        self.clipboard_clear()
        self.clipboard_append("\n".join(str(c[champ]) for c in self.comptes_choisis()))

    def afficher_selection(self):
        sel = [c for c in self.d["comptes"] if str(c["id"]) in self.liste.selection()]
        if len(sel) != 1:
            return
        c = sel[0]
        self.alias.delete(0, "end")
        self.alias.insert(0, c.get("alias", ""))
        if c.get("place"):  # Place / Job sauvegardés pour ce compte (bouton 💾)
            self.definir_place(c["place"])
            self.job.delete(0, "end")
            self.job.insert(0, c.get("job", ""))

    # ======================= Place ID / nom du jeu =======================

    def place_actuelle(self) -> str:
        texte = self.place.get().strip()
        m = re.match(r"(\d+)\s+—", texte)  # entrée « 123 — Nom du jeu » de la liste récente
        return m.group(1) if m else texte

    def definir_place(self, place: str, nom: str = ""):
        self.place.set(place)
        self.place_modifiee(nom)

    def place_modifiee(self, nom: str = ""):
        """Affiche le nom du jeu à côté de « Current Place » (comme RAM)."""
        if self._minuteur_nom:
            self.after_cancel(self._minuteur_nom)
        place = self.place_actuelle()
        if nom:
            self.nom_jeu.config(text=nom)
        elif not place.isdigit():
            self.nom_jeu.config(text="Serveur VIP" if "roblox.com" in place else "")
        else:
            self._minuteur_nom = self.after(500, lambda: self.en_fond(
                lambda: api.nom_jeu(place),
                lambda n: self.place_actuelle() == place and self.nom_jeu.config(text=n or "Jeu introuvable")))

    def choisir_recent(self):
        texte = self.place.get()
        m = re.match(r"(\d+)\s+—\s+(.*)", texte)
        if m:
            self.definir_place(m.group(1), m.group(2))

    def maj_recents(self):
        self.place["values"] = [f"{r['place']} — {r['nom']}" for r in self.d["recents"]]

    def ajouter_recent(self, place: str, nom: str):
        self.d["recents"] = [r for r in self.d["recents"] if r["place"] != place]
        self.d["recents"].insert(0, {"place": place, "nom": nom})
        del self.d["recents"][self.p["max_recents"]:]
        self.sauver()
        self.maj_recents()

    def basculer_shuffle(self):
        self.p["shuffle"] = self.shuffle.get()
        self.sauver()

    def sauver_place_compte(self):
        for c in self.comptes_choisis():
            c["place"], c["job"] = self.place_actuelle(), self.job.get().strip()
        self.sauver()

    # ======================= Tâches en arrière-plan =======================

    def en_fond(self, travail, puis=None):
        """Exécute un appel réseau sans figer la fenêtre, puis `puis(résultat)` dans l'interface."""
        def tache():
            try:
                resultat = travail()
                if puis:
                    self.after(0, lambda: puis(resultat))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Erreur", str(e), parent=self))
        threading.Thread(target=tache, daemon=True).start()

    def sous_processus(self, mode: str, entree: str = "") -> str:
        python = sys.executable.replace("pythonw.exe", "python.exe")  # pythonw n'a pas de sortie standard fiable
        r = subprocess.run([python, os.path.abspath(__file__), mode], input=entree,
                           capture_output=True, text=True, creationflags=api.SANS_FENETRE)
        if r.returncode != 0:  # ex. pywebview absent : on montre la vraie erreur au lieu de rien
            erreur = (r.stderr.strip().splitlines() or ["erreur inconnue"])[-1]
            if "webview" in r.stderr or "clr" in r.stderr or "pythonnet" in r.stderr:
                erreur += "\n\nLa fenêtre de connexion (pywebview) ne marche pas sur ce PC.\nVoir README → « Dépannage »."
            raise RuntimeError(erreur)
        return r.stdout.strip()

    # ======================= Comptes =======================

    def ajouter(self):
        def travail():
            cookie = self.sous_processus("--login")
            return (cookie, api.utilisateur_connecte(cookie)) if cookie else None
        self.en_fond(travail, lambda r: r and self.enregistrer(*r))

    def importer_cookie(self):
        if not messagebox.askyesno("Importer un cookie",
                                   "N'importe jamais un cookie qu'on t'a donné : c'est l'arnaque n°1 sur Roblox.\n"
                                   "Continuer avec un cookie d'un de TES comptes ?"):
            return
        cookie = simpledialog.askstring("Importer un cookie", ".ROBLOSECURITY :", show="*", parent=self)
        if cookie and cookie.strip():
            cookie = cookie.strip()
            self.en_fond(lambda: api.utilisateur_connecte(cookie), lambda infos: self.enregistrer(cookie, infos))

    def enregistrer(self, cookie: str, infos: dict):
        chiffre = self.coffre.chiffrer(cookie)
        for c in self.d["comptes"]:
            if c["id"] == infos["id"]:  # déjà présent : on met juste la session à jour
                c["cookie"], c["nom"] = chiffre, infos["name"]
                break
        else:
            self.d["comptes"].append({"id": infos["id"], "nom": infos["name"], "alias": "", "groupe": "Default",
                                      "cookie": chiffre, "tracker": api.nouveau_tracker()})
        self.sauver()
        self.rafraichir()

    def supprimer(self):
        choisis = self.comptes_choisis()
        if choisis and messagebox.askyesno("Remove", "Retirer " + ", ".join(c["nom"] for c in choisis) + " ?"):
            for c in choisis:
                self.d["comptes"].remove(c)
            self.sauver()
            self.rafraichir()

    def definir_alias(self):
        for c in self.comptes_choisis(un_seul=True):
            c["alias"] = self.alias.get().strip()
        self.sauver()
        self.rafraichir()

    # ======================= Lancement =======================

    def rejoindre(self, app: bool = False, job: str | None = None):
        comptes = self.comptes_choisis()
        if not comptes:
            return
        place = "" if app else self.place_actuelle()
        job = "" if app else (self.job.get().strip() if job is None else job)
        if not app and not (place.isdigit() or "roblox.com" in place):
            messagebox.showwarning("Place ID", "Mets un Place ID (ou un lien de serveur VIP), ou utilise « Open App ».")
            return
        if job and not re.fullmatch(r"[0-9a-fA-F-]{36}", job):
            messagebox.showwarning("Job ID", "Job ID invalide (format : xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx).")
            return
        if len(comptes) > 1 and not self.multi.get():
            messagebox.showwarning("Multi Roblox", "Pour lancer plusieurs comptes, coche d'abord « Multi Roblox ».")
            return
        self.lancer_suite(comptes, place, job)

    def lancer_suite(self, comptes, place="", job="", suivre_id=None):
        """Lance les comptes un par un, avec un délai (Roblox limite les lancements trop rapides)."""
        nom = self.nom_jeu.cget("text")
        avec_cookies = [(c, self.cookie(c)) for c in comptes]
        options = dict(fermer_doublon=self.p["fermer_doublon"], shuffle=self.shuffle.get())

        def travail():
            for i, (c, cookie) in enumerate(avec_cookies):
                if i:
                    time.sleep(self.p.get("delai", 8))
                api.lancer_roblox(c, cookie, place, job, suivre_id, **options)
                c["dernier"] = time.time()

        def fini(_):
            if place.isdigit():
                self.ajouter_recent(place, nom)
            self.sauver()
            self.rafraichir()
        self.en_fond(travail, fini)

    def suivre_joueur(self):
        nom = self.suivre.get().strip()
        comptes = self.comptes_choisis(un_seul=True)
        if comptes and nom:
            self.en_fond(lambda: api.id_utilisateur(nom), lambda uid: self.lancer_suite(comptes, suivre_id=uid))

    def basculer_multi(self):
        if not self.multi.get():
            if api._verrous:
                messagebox.showinfo("Multi Roblox", "Le mode reste actif jusqu'à la fermeture de ce programme.")
                self.multi.set(True)
            return
        if api.activer_multi_roblox():
            return
        restants = api.processus_roblox()
        if restants and messagebox.askyesno(
                "Multi Roblox",
                "Roblox tourne encore en arrière-plan (sans fenêtre visible) :\n" + ", ".join(restants) +
                "\n\nLe fermer maintenant pour activer Multi Roblox ?"):
            api.fermer_tout_roblox()
            if api.activer_multi_roblox():
                return
        self.multi.set(False)
        if not restants:
            messagebox.showwarning("Multi Roblox", "Impossible d'activer Multi Roblox. Redémarre le PC puis réessaie.")

    # ======================= Fenêtres annexes =======================

    def ouvrir_navigateur(self):
        for c in self.comptes_choisis(un_seul=True):
            cookie = self.cookie(c)
            self.en_fond(lambda: self.sous_processus("--browser", cookie))

    def ouvrir_utilitaires(self):
        import fenetres
        fenetres.Utilitaires(self)

    def ouvrir_utilitaires_compte(self):
        import fenetres
        for c in self.comptes_choisis(un_seul=True):
            fenetres.UtilitairesCompte(self, c)

    def ouvrir_parametres(self):
        import fenetres
        fenetres.Parametres(self)


# ======================= Sous-processus web (pywebview) =======================

def mode_connexion():
    """Ouvre roblox.com/login ; TU te connectes ; on renvoie le cookie au programme principal."""
    import webview
    fenetre = webview.create_window("Add Account - Connexion Roblox", "https://www.roblox.com/login",
                                    width=500, height=760)

    def guetter():
        while True:
            time.sleep(1)
            try:
                cookies = fenetre.get_cookies()
            except Exception:
                return  # fenêtre fermée
            for c in cookies:
                if ".ROBLOSECURITY" in c and c[".ROBLOSECURITY"].value:
                    print(c[".ROBLOSECURITY"].value, flush=True)
                    fenetre.destroy()
                    return
    webview.start(guetter, private_mode=True)  # mode privé : le navigateur ne garde rien


def mode_navigateur():
    """« Open Browser » : roblox.com déjà connecté au compte choisi."""
    import webview
    cookie = sys.stdin.readline().strip()
    fenetre = webview.create_window("Roblox - Open Browser", "https://www.roblox.com/robots.txt",
                                    width=1150, height=800)

    def injecter():
        fenetre.events.loaded.wait(20)
        fenetre.evaluate_js("document.cookie = " + json.dumps(
            f".ROBLOSECURITY={cookie}; domain=.roblox.com; path=/; secure; samesite=lax"))
        fenetre.load_url("https://www.roblox.com/home")
    webview.start(injecter, private_mode=True)


if __name__ == "__main__":
    if "--login" in sys.argv:
        mode_connexion()
    elif "--browser" in sys.argv:
        mode_navigateur()
    else:
        # Icône propre dans la barre des tâches (sinon Windows affiche celle de Python)
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("RobloxComptes.AccountManager")
        Application().mainloop()
