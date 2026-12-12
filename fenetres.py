"""Fenêtres annexes : Utilities (serveurs, jeux, favoris, univers, tenues),
Account Utilities (Quick Log In) et Settings."""
import base64
import os
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import roblox_api as api


def tableau(parent, colonnes: dict, hauteur=12) -> ttk.Treeview:
    """Petit Treeview avec en-têtes ; colonnes = {clé: (titre, largeur)}."""
    t = ttk.Treeview(parent, columns=list(colonnes), show="headings", height=hauteur)
    for cle, (titre, largeur) in colonnes.items():
        t.heading(cle, text=titre, anchor="w")
        t.column(cle, width=largeur, anchor="w")
    return t


class Utilitaires(tk.Toplevel):
    """Équivalent de la fenêtre « Server List / Utilities » de RAM."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Utilities")
        self.geometry("640x420")
        self.configure(bg=ttk.Style().lookup(".", "background"))
        onglets = ttk.Notebook(self)
        onglets.pack(fill="both", expand=True, padx=6, pady=6)
        for titre, construire in (("Servers", self.onglet_serveurs), ("Games", self.onglet_jeux),
                                  ("Favorites", self.onglet_favoris), ("Universe", self.onglet_univers),
                                  ("Outfits", self.onglet_tenues)):
            cadre = ttk.Frame(onglets, padding=6)
            onglets.add(cadre, text=titre)
            construire(cadre)

    def choisir_jeu(self, place, nom=""):
        self.app.definir_place(str(place), nom)

    # ---------- Servers ----------
    def onglet_serveurs(self, f):
        barre = ttk.Frame(f)
        barre.pack(fill="x")
        self.petits = tk.BooleanVar(value=True)
        ttk.Button(barre, text="Refresh", command=self.charger_serveurs).pack(side="left")
        ttk.Button(barre, text="Load More", command=lambda: self.charger_serveurs(suite=True)).pack(side="left", padx=4)
        ttk.Checkbutton(barre, text="Petits serveurs d'abord", variable=self.petits).pack(side="left", padx=6)
        self.serveurs = tableau(f, {"joueurs": ("Players", 70), "ping": ("Ping", 70),
                                    "region": ("Region (IP)", 170), "job": ("Job ID", 260)})
        self.serveurs.pack(fill="both", expand=True, pady=6)
        self.serveurs.bind("<Double-1>", lambda e: self.rejoindre_serveur())
        bas = ttk.Frame(f)
        bas.pack(fill="x")
        ttk.Button(bas, text="Join", command=self.rejoindre_serveur).pack(side="left")
        ttk.Button(bas, text="Load Region", command=self.charger_region).pack(side="left", padx=4)
        ttk.Button(bas, text="Copy Job ID", command=self.copier_job).pack(side="left")
        ttk.Button(bas, text="Set as Job ID", command=self.mettre_job).pack(side="left", padx=4)
        self.curseur = ""

    def charger_serveurs(self, suite=False):
        place = self.app.place_actuelle()
        if not place.isdigit():
            messagebox.showinfo("Servers", "Mets d'abord un Place ID dans la fenêtre principale.", parent=self)
            return
        if not suite:
            self.serveurs.delete(*self.serveurs.get_children())
            self.curseur = ""

        def afficher(r):
            liste, self.curseur = r
            for s in liste:
                if not self.serveurs.exists(s["id"]):
                    self.serveurs.insert("", "end", iid=s["id"], values=(
                        f"{s.get('playing', 0)}/{s['maxPlayers']}", f"{s.get('ping', '?')} ms", "", s["id"]))
        self.app.en_fond(lambda: api.serveurs(place, self.petits.get(), self.curseur), afficher)

    def job_choisi(self) -> str:
        sel = self.serveurs.selection()
        return sel[0] if sel else ""

    def rejoindre_serveur(self):
        if self.job_choisi():
            self.app.rejoindre(job=self.job_choisi())

    def copier_job(self):
        self.clipboard_clear()
        self.clipboard_append(self.job_choisi())

    def mettre_job(self):
        self.app.job.delete(0, "end")
        self.app.job.insert(0, self.job_choisi())

    def charger_region(self):
        job, place = self.job_choisi(), self.app.place_actuelle()
        comptes = self.app.comptes_choisis(un_seul=True)
        if not job or not comptes:
            return
        cookie = self.app.cookie(comptes[0])

        def travail():
            ip = api.ip_serveur(cookie, place, job)
            return (ip, api.ping(ip)) if ip else ("indisponible", "?")

        def afficher(r):
            if self.serveurs.exists(job):
                self.serveurs.set(job, "region", r[0])
                self.serveurs.set(job, "ping", r[1])
        self.app.en_fond(travail, afficher)

    # ---------- Games ----------
    def onglet_jeux(self, f):
        barre = ttk.Frame(f)
        barre.pack(fill="x")
        self.recherche = ttk.Entry(barre)
        self.recherche.pack(side="left", fill="x", expand=True)
        self.recherche.bind("<Return>", lambda e: self.chercher())
        ttk.Button(barre, text="Search", command=self.chercher).pack(side="left", padx=4)
        self.jeux = tableau(f, {"nom": ("Name", 330), "joueurs": ("Playing", 90), "place": ("Place ID", 120)})
        self.jeux.pack(fill="both", expand=True, pady=6)
        self.jeux.bind("<Double-1>", lambda e: self.jeu_vers_principal(self.jeux))
        ttk.Button(f, text="★ Add to Favorites", command=self.ajouter_favori).pack(anchor="w")
        self.chercher()

    def chercher(self):
        texte = self.recherche.get().strip()

        def afficher(liste):
            self.jeux.delete(*self.jeux.get_children())
            for j in liste:
                if j.get("rootPlaceId"):
                    self.jeux.insert("", "end", values=(j["name"], j.get("playerCount", ""), j["rootPlaceId"]))
        self.app.en_fond(lambda: api.chercher_jeux(texte) if texte else api.jeux_populaires(), afficher)

    def jeu_vers_principal(self, t: ttk.Treeview):
        sel = t.selection()
        if sel:
            v = t.item(sel[0], "values")
            self.choisir_jeu(v[-1], v[0])

    def ajouter_favori(self):
        for i in self.jeux.selection():
            nom, _, place = self.jeux.item(i, "values")
            if all(f["place"] != str(place) for f in self.app.d["favoris"]):
                self.app.d["favoris"].append({"place": str(place), "nom": nom})
        self.app.sauver()
        self.maj_favoris()

    # ---------- Favorites ----------
    def onglet_favoris(self, f):
        self.favoris = tableau(f, {"nom": ("Name", 400), "place": ("Place ID", 150)})
        self.favoris.pack(fill="both", expand=True, pady=(0, 6))
        self.favoris.bind("<Double-1>", lambda e: self.jeu_vers_principal(self.favoris))
        ttk.Button(f, text="Remove", command=self.retirer_favori).pack(anchor="w")
        self.maj_favoris()

    def maj_favoris(self):
        self.favoris.delete(*self.favoris.get_children())
        for fav in self.app.d["favoris"]:
            self.favoris.insert("", "end", values=(fav["nom"], fav["place"]))

    def retirer_favori(self):
        places = {str(self.favoris.item(i, "values")[1]) for i in self.favoris.selection()}
        self.app.d["favoris"] = [f for f in self.app.d["favoris"] if f["place"] not in places]
        self.app.sauver()
        self.maj_favoris()

    # ---------- Universe ----------
    def onglet_univers(self, f):
        ttk.Button(f, text="Load places of current game", command=self.charger_univers).pack(anchor="w")
        self.univers = tableau(f, {"nom": ("Name", 400), "place": ("Place ID", 150)})
        self.univers.pack(fill="both", expand=True, pady=6)
        self.univers.bind("<Double-1>", lambda e: self.jeu_vers_principal(self.univers))

    def charger_univers(self):
        place = self.app.place_actuelle()
        if not place.isdigit():
            return

        def afficher(lieux):
            self.univers.delete(*self.univers.get_children())
            for l in lieux:
                self.univers.insert("", "end", values=(l["name"], l["id"]))
        self.app.en_fond(lambda: api.lieux_univers(place), afficher)

    # ---------- Outfits ----------
    def onglet_tenues(self, f):
        barre = ttk.Frame(f)
        barre.pack(fill="x")
        self.joueur = ttk.Entry(barre)
        self.joueur.pack(side="left", fill="x", expand=True)
        self.joueur.bind("<Return>", lambda e: self.charger_tenues())
        ttk.Button(barre, text="Load Outfits", command=self.charger_tenues).pack(side="left", padx=4)
        corps = ttk.Frame(f)
        corps.pack(fill="both", expand=True, pady=6)
        self.tenues = tableau(corps, {"nom": ("Outfit", 300)})
        self.tenues.pack(side="left", fill="both", expand=True)
        self.tenues.bind("<<TreeviewSelect>>", lambda e: self.afficher_tenue())
        self.apercu = ttk.Label(corps)
        self.apercu.pack(side="left", padx=10)

    def charger_tenues(self):
        nom = self.joueur.get().strip()
        if not nom:
            return

        def travail():
            uid = api.id_utilisateur(nom)
            avatar = api.image_png(f"https://thumbnails.roblox.com/v1/users/avatar?userIds={uid}"
                                   "&size=150x150&format=Png")
            return api.tenues(uid), avatar

        def afficher(r):
            liste, avatar = r
            self.tenues.delete(*self.tenues.get_children())
            self.tenues.insert("", "end", iid="avatar", values=("(avatar actuel)",))
            for t in liste:
                self.tenues.insert("", "end", iid=str(t["id"]), values=(t["name"],))
            self.montrer_image(avatar)
        self.app.en_fond(travail, afficher)

    def afficher_tenue(self):
        sel = self.tenues.selection()
        if not sel or sel[0] == "avatar":
            return
        url = f"https://thumbnails.roblox.com/v1/users/outfits?userOutfitIds={sel[0]}&size=150x150&format=Png"
        self.app.en_fond(lambda: api.image_png(url), self.montrer_image)

    def montrer_image(self, png: bytes | None):
        if png:
            self.image = tk.PhotoImage(data=base64.b64encode(png))  # garder une référence
            self.apercu.config(image=self.image)


class UtilitairesCompte(tk.Toplevel):
    """Account Utilities : Quick Log In. Mot de passe / e-mail : via Open Browser."""

    def __init__(self, app, compte):
        super().__init__(app)
        self.app, self.compte = app, compte
        self.title(f"Account Utilities - {compte['nom']}")
        self.configure(bg=ttk.Style().lookup(".", "background"))
        f = ttk.Frame(self, padding=10)
        f.pack(fill="both", expand=True)
        ttk.Label(f, text="Quick Log In : code à 6 caractères affiché sur l'autre appareil").grid(
            row=0, column=0, columnspan=2, sticky="w")
        self.code = ttk.Entry(f, width=12)
        self.code.grid(row=1, column=0, sticky="w", pady=4)
        ttk.Button(f, text="Log In", command=self.quick_login).grid(row=1, column=1, sticky="ew")
        ttk.Label(f, text="Changer mot de passe, e-mail, confidentialité :\n"
                          "fais-le toi-même sur roblox.com via « Open Browser ».").grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(10, 4))
        ttk.Button(f, text="Open Browser", command=app.ouvrir_navigateur).grid(row=3, column=0, sticky="w")

    def quick_login(self):
        code = self.code.get().strip().upper()
        if len(code) != 6:
            messagebox.showwarning("Quick Log In", "Le code fait 6 caractères.", parent=self)
            return
        cookie = self.app.cookie(self.compte)

        def confirmer(infos):
            if messagebox.askyesno("Quick Log In", "Confirmer la connexion de cet appareil ?\n\n"
                                   f"Appareil : {infos.get('deviceInfo', '?')}\nLieu : {infos.get('location', '?')}",
                                   parent=self):
                self.app.en_fond(lambda: api.quick_login_valider(cookie, code),
                                 lambda _: messagebox.showinfo("Quick Log In", "Connecté.", parent=self))
        self.app.en_fond(lambda: api.quick_login_infos(cookie, code), confirmer)


class Parametres(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app, p = app, app.p
        self.title("Settings")
        self.configure(bg=ttk.Style().lookup(".", "background"))
        f = ttk.Frame(self, padding=10)
        f.pack(fill="both", expand=True)
        self.vars = {}
        for i, (cle, texte) in enumerate((
                ("multi_auto", "Activer Multi Roblox au démarrage"),
                ("fermer_doublon", "Fermer l'ancien Roblox d'un compte qu'on relance (Prevent Duplicate)"))):
            self.vars[cle] = tk.BooleanVar(value=p[cle])
            ttk.Checkbutton(f, text=texte, variable=self.vars[cle], command=self.sauver).grid(
                row=i, column=0, columnspan=2, sticky="w")
        ttk.Label(f, text="Délai entre deux lancements (s)").grid(row=2, column=0, sticky="w", pady=4)
        self.delai = ttk.Spinbox(f, from_=2, to=60, width=5, command=self.sauver)
        self.delai.set(p.get("delai", 8))
        self.delai.grid(row=2, column=1, sticky="w")
        ttk.Label(f, text="Jeux récents gardés").grid(row=3, column=0, sticky="w")
        self.recents = ttk.Spinbox(f, from_=1, to=30, width=5, command=self.sauver)
        self.recents.set(p["max_recents"])
        self.recents.grid(row=3, column=1, sticky="w")

        ttk.Separator(f).grid(row=4, column=0, columnspan=2, sticky="ew", pady=8)
        mode = "mot de passe" if app.d["chiffrement"] == "motdepasse" else "DPAPI (ce PC uniquement)"
        ttk.Label(f, text=f"Chiffrement actuel : {mode}").grid(row=5, column=0, columnspan=2, sticky="w")
        ttk.Button(f, text="Protéger par mot de passe…", command=self.mot_de_passe).grid(
            row=6, column=0, sticky="ew", pady=2)
        ttk.Button(f, text="Revenir à DPAPI", command=self.dpapi).grid(row=6, column=1, sticky="ew", padx=4)
        ttk.Button(f, text="Ouvrir le dossier des données", command=lambda: os.startfile(api.DOSSIER)).grid(
            row=7, column=0, sticky="w", pady=(8, 0))

    def sauver(self):
        for cle, var in self.vars.items():
            self.app.p[cle] = var.get()
        try:
            self.app.p["delai"] = int(self.delai.get())
            self.app.p["max_recents"] = int(self.recents.get())
        except ValueError:
            pass
        self.app.sauver()

    def rechiffrer(self, nouveau):
        for c in self.app.d["comptes"]:
            c["cookie"] = nouveau.chiffrer(self.app.cookie(c))
        self.app.coffre = nouveau
        self.app.sauver()

    def mot_de_passe(self):
        mdp = simpledialog.askstring("Mot de passe", "Nouveau mot de passe de chiffrement :", show="*", parent=self)
        if not mdp:
            return
        if simpledialog.askstring("Mot de passe", "Confirme le mot de passe :", show="*", parent=self) != mdp:
            messagebox.showerror("Mot de passe", "Les deux mots de passe sont différents.", parent=self)
            return
        sel = os.urandom(16)
        coffre = api.CoffreMotDePasse(mdp, sel)
        self.app.d.update(chiffrement="motdepasse", sel=sel.hex(), verif=coffre.chiffrer("ok"))
        self.rechiffrer(coffre)
        messagebox.showinfo("Mot de passe", "C'est fait. Il sera demandé à chaque démarrage.\n"
                            "Si tu l'oublies, il faudra rajouter tes comptes.", parent=self)
        self.destroy()

    def dpapi(self):
        self.app.d["chiffrement"] = "dpapi"
        self.app.d.pop("sel", None)
        self.app.d.pop("verif", None)
        self.rechiffrer(api.CoffreDPAPI())
        messagebox.showinfo("Chiffrement", "Retour au chiffrement DPAPI.", parent=self)
        self.destroy()
