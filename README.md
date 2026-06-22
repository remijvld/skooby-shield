# 🛡️ Skooby Shield

Logiciel de sécurité Windows léger, moderne et fonctionnel — interface
sombre inspirée de Windows 11, scanner de fichiers avec base de signatures,
analyse comportementale, protection en temps réel, quarantaine, historique
et rapports.

---

## Installer le logiciel (en 3 étapes, sur Windows)

Il y a deux façons d'obtenir le vrai fichier `Setup.exe` final. Choisissez
celle qui vous convient — les deux produisent exactement le même résultat.

### Option A — Construire sur votre PC (`build.bat`)

Vous n'avez besoin que de **Python** et, pour l'installateur final,
**Inno Setup** (gratuit). Le script `build.bat` fait tout le reste
automatiquement.

1. **Installez Python** (si ce n'est pas déjà fait) : https://www.python.org/downloads/
   → cochez bien la case **"Add python.exe to PATH"** pendant l'installation.

2. **Installez Inno Setup** (gratuit, pour générer le vrai installateur) :
   https://jrsoftware.org/isdl.php → installation par défaut, suivant-suivant-terminer.

3. **Double-cliquez sur `build.bat`** dans ce dossier.
   Le script va :
   - créer un environnement Python isolé (`venv`)
   - installer les dépendances (PySide6, psutil, watchdog, PyInstaller)
   - compiler l'application en `.exe`
   - générer l'installateur final dans `dist_installer\SkoobyShield_Setup_1.0.0.exe`

4. **Double-cliquez sur `SkoobyShield_Setup_1.0.0.exe`** → installation classique
   (suivant, suivant, terminer), avec :
   - raccourci dans le menu Démarrer
   - raccourci Bureau (optionnel, case à cocher pendant l'installation)
   - icône personnalisée (le bouclier bleu)
   - entrée propre dans *Paramètres → Applications installées* pour désinstaller
   - option "lancer au démarrage de Windows" (case à cocher pendant l'installation)

Vous pouvez relancer `build.bat` à chaque fois que vous modifiez le code
pour régénérer une nouvelle version de l'installateur (utile pour les mises
à jour : le numéro de version est dans `installer/skooby_shield.iss`).

### Option B — Construire dans le cloud (zéro installation sur votre PC)

Si vous préférez ne rien installer sur votre PC, GitHub peut compiler le
`.exe` à votre place sur ses propres serveurs Windows, gratuitement :

1. Créez un compte GitHub (gratuit) si vous n'en avez pas : https://github.com/signup
2. Créez un nouveau dépôt (repository), par exemple nommé `skooby-shield`
3. Mettez-y tout le contenu de ce dossier (glisser-déposer via l'interface
   web GitHub, ou `git push` si vous connaissez Git)
4. Allez dans l'onglet **Actions** du dépôt → le workflow
   "Build Skooby Shield Installer" se lance automatiquement
   (ou cliquez sur "Run workflow" pour le lancer manuellement)
5. Une fois terminé (~3-4 minutes), cliquez sur le run terminé puis sur
   **"SkoobyShield-Setup"** dans la section *Artifacts* en bas de page :
   ça télécharge un `.zip` contenant le vrai `Setup.exe`, prêt à installer.

Le fichier de configuration de cette construction automatique se trouve
dans `.github/workflows/build.yml`.



### Lancer l'app directement sans installateur (mode développement)

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app\main.py
```

---

## Ce que fait réellement le logiciel

| Fonctionnalité demandée | Statut | Détail |
|---|---|---|
| Interface Windows 11 sombre | ✅ | Thème complet QSS, navigation par sidebar, cartes, badges |
| Tableau de bord (statut, stats, dernier scan) | ✅ | Page d'accueil avec bannière de statut animée par couleur |
| Analyse rapide / complète | ✅ | Scan en arrière-plan (thread dédié), progression en direct |
| Scanner un fichier | ✅ | Glisser-déposer ou parcourir ; métadonnées + hash + verdict |
| Hash SHA-256, signature numérique | ✅ | Calcul réel ; vérification Authenticode via PowerShell sous Windows |
| Base de menaces locale (JSON) | ✅ | `app/data/threat_db.json` — inclut la signature EICAR (test standard de l'industrie) |
| Analyse comportementale | ✅ (utilisateur, sans driver noyau) | Détection de modifications massives de fichiers, ajout au démarrage Windows, processus inconnus |
| Protection temps réel | ✅ | Surveillance des dossiers (nouveaux fichiers), scan automatique, notification Quarantaine/Autoriser |
| Quarantaine | ✅ | Isolement (renommage + permissions), restauration, suppression définitive |
| Historique + rapports | ✅ | Base SQLite locale, export JSON, génération de rapport texte |
| Paramètres (temps réel, démarrage, exclusions, dossiers) | ✅ | Persistés en JSON, démarrage Windows via clé de registre Run |
| Processus actifs / logiciels inconnus | ✅ | Onglet dédié dans Paramètres (via `psutil`) |
| Surveillance réseau | ✅ | Connexions actives + détection de ports suspects connus |
| Export de rapports | ✅ | JSON, depuis la page Historique |
| Système de mise à jour | ✅ (câblé, pas de serveur fourni) | `app/core/updater.py` compare à un manifeste JSON distant dès que vous en hébergez un |
| Statistiques de sécurité | ✅ | Onglet Statistiques dans Paramètres |
| Installateur Windows réel | ✅ | PyInstaller + Inno Setup → `Setup.exe` avec raccourcis et désinstallation propre |

### Limite honnête à connaître

Les vrais antivirus commerciaux (Windows Defender, Bitdefender, etc.)
utilisent des **drivers noyau (minifilter)** pour intercepter chaque
exécution de fichier et chaque écriture disque *avant* qu'elles n'aient
lieu. Cela demande une signature de driver par Microsoft et des mois de
certification — hors de portée d'un projet personnel.

Skooby Shield utilise à la place une approche **utilisateur** tout à fait
réelle et fonctionnelle (c'est aussi ce que font beaucoup d'outils de
surveillance légers) :
- il **réagit très vite** (1-2 secondes) à un nouveau fichier téléchargé/créé,
  plutôt que de le bloquer *avant* son écriture complète sur le disque ;
- la corrélation "ce fichier a été modifié par ce processus" se fait par
  **fenêtre temporelle**, pas par interception noyau exacte.

C'est suffisant pour un vrai usage personnel (détection de fichiers
téléchargés dangereux, alertes sur comportement ransomware, blocage de
démarrage automatique suspect) — mais ce n'est pas un remplacement
certifié pour Windows Defender sur une machine exposée à des menaces
sérieuses. Gardez Windows Defender activé en complément.

---

## Architecture du projet

```
SkoobyShield/
├── app/
│   ├── main.py                 # Point d'entree
│   ├── app_context.py          # Cablage central (DB menaces, quarantaine, historique, temps reel)
│   ├── core/
│   │   ├── scanner.py          # Hash, metadonnees, heuristiques, verdict
│   │   ├── threat_db.py        # Base de signatures locale (JSON)
│   │   ├── behavior.py         # Surveillance comportementale (fichiers, demarrage, processus)
│   │   ├── realtime.py         # Orchestration protection temps reel
│   │   ├── quarantine.py       # Isolement / restauration / suppression
│   │   ├── history.py          # Historique SQLite + rapports
│   │   ├── settings.py         # Parametres persistes + demarrage Windows
│   │   ├── processes.py        # Liste des processus actifs
│   │   ├── network.py          # Connexions reseau actives
│   │   └── updater.py          # Verification de mise a jour
│   ├── ui/                     # Toutes les pages PySide6 (Qt)
│   ├── data/threat_db.json     # Signatures de menaces (modifiable)
│   └── resources/              # icon.ico, logo.png, style.qss
├── installer/skooby_shield.iss # Script Inno Setup
├── skooby_shield.spec          # Configuration PyInstaller
├── build.bat                   # Build en un clic
└── requirements.txt
```

## Enrichir la base de menaces

`app/data/threat_db.json` est un simple fichier JSON. Ajoutez vos propres
signatures (par exemple exportées d'un flux de threat intelligence ou
d'un autre antivirus) :

```json
{
  "name": "Nom.De.La.Menace",
  "sha256": "hash_sha256_en_minuscules",
  "danger_level": "faible | moyen | eleve | critique",
  "description": "Description courte",
  "category": "trojan | ransomware | ..."
}
```

## Mises à jour futures

`app/core/updater.py` est prêt à fonctionner dès que vous hébergez un
fichier `manifest.json` (GitHub Pages, S3, votre site...) au format :

```json
{ "version": "1.1.0", "download_url": "https://.../SkoobyShield_Setup_1.1.0.exe" }
```

Passez son URL à `check_for_updates(manifest_url=...)`.
