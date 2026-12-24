# RoboCoffee — procédure de démarrage et de reprise

> À relire au début de chaque séance. La chaîne compte cinq éléments qui doivent
> démarrer **dans cet ordre** ; démarrés dans le désordre, rien ne fonctionne et
> les messages d'erreur ne pointent pas vers la vraie cause.
>
> Dernière mise à jour : 24/12/2026 — jalon J0 atteint, J0b en cours.

---

## 1. Valeurs de référence

| Élément | Valeur | Où la retrouver |
|---|---|---|
| Projet TIA | `C:\TIA\RoboCoffee_PLC` | hors OneDrive, ne jamais l'y remettre |
| CPU | S7-1500, **1511-1 PN** | — |
| IP de la CPU (X1) | **192.168.10.10** | fenêtre PLCSIM, en face de `X1` |
| IP du pupitre IHM | **192.168.10.20** | doit être dans le même sous-réseau, **jamais la même que la CPU** |
| Rack / Slot | **0 / 1** | instance NetToPLCsim |
| NetToPLCsim | `C:\Tools\NetToPLCsim\Nettoplcsim-S7o-v-1-2-5-0\bin\NetToPLCsim.exe` | version 1.2.5.0 |
| IP de l'hôte Windows vue de WSL | **change à chaque redémarrage** | `ip route show default` dans WSL |
| Dépôt Git | `500. Projet Personnel\Robocoffee` | — |
| Blocs d'échange | `Cmd_PC [DB10]` (PC → API), `Etat_API [DB11]` (API → PC) | accès **standard**, non optimisé |

Offsets validés le 24/12 : `Etat_Num_Etape` en `%DB11.DBW2`, `Etat_Niveau_Eau` en `%DB11.DBD8`.

---

## 2. Ordre de démarrage — à respecter strictement

### a. Point d'accès S7ONLINE
Panneau de configuration → **Régler l'interface PG/PC** → point d'accès
**S7ONLINE (STEP 7)** → jeu de paramètres **PLCSIM S7-1200/S7-1500 (TCP/IP)**.

### b. NetToPLCsim — EN PREMIER, avant tout logiciel Siemens
1. Clic droit sur `NetToPLCsim.exe` → **Exécuter en tant qu'administrateur**.
2. Accepter la libération du port 102, attendre le message de succès.
3. Laisser la fenêtre ouverte, **ne rien configurer pour l'instant**.

> Sans les droits administrateur, la capture du port 102 échoue et le reste ne
> sert à rien. Le bas de la fenêtre doit afficher `Port 102 OK`.

### c. TIA Portal et PLCSIM
1. Ouvrir `C:\TIA\RoboCoffee_PLC`.
2. Démarrer PLCSIM, charger **Matériel ET logiciel** (pas seulement le logiciel).
3. Vérifier la CPU en **RUN** et l'adresse `X1 = 192.168.10.10`.

### d. Instance NetToPLCsim — seulement maintenant
Revenir dans NetToPLCsim → **Add** :

| Champ | Valeur |
|---|---|
| Network address | **IP de la carte `vEthernet (WSL)`** — la relever d'abord, elle change |
| Plcsim address | **192.168.10.10** |
| Rack / Slot | **0 / 1** |

Puis **Start Server** → l'état doit afficher **RUNNING**.

> ⚠️ **Le piège du 24/12.** Si on clique sur `Add` avant que PLCSIM ait chargé le
> projet, les deux champs restent à `255.255.255.255`. Le serveur affiche RUNNING,
> le port 102 est bien capturé, et pourtant **aucun client ne peut se connecter** :
> il écoute sur une adresse de diffusion. Toujours vérifier les deux adresses dans
> la liste avant de lancer le serveur.

### e. Relever l'IP de l'hôte, côté WSL
```bash
ip route show default | awk '{print $3}'
```

---

## 3. Vérifier que la chaîne fonctionne

```bash
cd "/mnt/c/Users/labsa/OneDrive/Bureau/500. Projet Personnel/Robocoffee/gateway"
python3 test_liaison.py
```

Cinq tests verts et « JALON J0 ATTEINT ». En cas d'échec, le script donne la cause
probable et le geste correctif.

Règle de pare-feu, à poser une seule fois, en PowerShell **administrateur** :
```powershell
New-NetFirewallRule -DisplayName "S7 TCP102 depuis WSL" -Direction Inbound `
  -Protocol TCP -LocalPort 102 -RemoteAddress 172.16.0.0/12 -Action Allow -Profile Any
```

---

## 4. Mettre des valeurs vivantes dans DB11

Aucun programme n'écrit encore dans `DB11` : les valeurs restent à zéro tant qu'on
ne les force pas.

> **Table de forçage ≠ table de visualisation.** Sur S7-1500, le *forçage* est
> réservé à la périphérie (`%I:P`, `%Q:P`). Une variable de bloc de données ne peut
> **pas** être forcée. Il faut la **modifier**, depuis une table de visualisation.

1. `Watch and force tables` → **Watch table_1**.
2. Passer en ligne (icône lunettes).
3. Saisir la valeur dans la colonne **Modify value**.
4. Clic droit sur la ligne → **Modify** → **Modify now**.

Valeurs de test habituelles : `Etat_Niveau_Eau = 90.0`, `Etat_Num_Etape = 3`.

---

## 5. Tester l'IHM (jalon J0b — en cours)

**Objectif :** savoir si la simulation WinCC et NetToPLCsim peuvent utiliser le
point d'accès S7ONLINE en même temps. C'est la dernière inconnue du projet.

### Ce qu'il ne faut PAS faire
**Ne jamais faire « Go online » ni « Download » sur l'IHM.** Il n'y a aucun pupitre
physique sur le réseau. TIA va alors chercher un panneau à l'adresse configurée,
tomber sur autre chose, et enchaîner les messages :

```
Connected to HMI_RT_1, via address MAC=FF-FF-C0-A8-0A-0A
The target HMI_RT_1 in the offline project is different from the target in the online project
Connection to HMI_RT_1 terminated
```

`C0-A8-0A-0A` est l'écriture hexadécimale de `192.168.10.10` : TIA tombait sur la
CPU au lieu d'un pupitre. Ces messages ne sont pas un défaut du projet, juste une
tentative de connexion à un appareil inexistant.

### Ce qu'il faut faire
1. Vérifier que l'IHM a **sa propre adresse** : `192.168.10.20`, jamais `.10`.
2. `Devices & networks` → **Network view** → bouton **Connections**, type
   **HMI connection** → tirer un trait du port de l'IHM vers le port de la CPU.
3. `HMI tags` → `Default tag table` → colonne **Connection** : remplacer
   `<Internal tag>` par **`HMI_Connection_1`**. Les colonnes `PLC name` et
   `Address` doivent se remplir seules (`PLC_1`, `%DB11.DBD8`).
4. Clic droit sur l'IHM → **Compile** → **Hardware and software**, et pas seulement
   le logiciel.
5. IHM sélectionnée → **Online** → **Simulation** → **Start**.

La simulation tourne **sur le PC**, sans téléchargement et sans adresse réseau.
Sans licence Runtime elle s'arrête au bout d'une heure : sans importance pour ce test.

### Lecture du résultat
- Le champ affiche **90.00** → les deux usages cohabitent, **J0b atteint**, risque
  R2 fermé, la séance du 20/02 tient telle quelle.
- Le champ reste vide ou affiche `######` → essai de contrôle : **Stop Server**
  dans NetToPLCsim, puis relancer la simulation. Si la valeur apparaît alors, le
  conflit est confirmé et il faudra alterner le réglage S7ONLINE entre les deux
  usages. Le prévenir : la séance du 20/02 est à retravailler.

---

## 6. Arrêt propre en fin de séance

1. Noter la durée réelle et une ligne dans l'onglet **Journal d'essais** du classeur.
2. Cocher ce qui est fait dans **Séances techniques** et **Jalons techniques**.
3. `Save project` dans TIA.
4. **Stop Server** dans NetToPLCsim, puis fermer la fenêtre.
5. Arrêter PLCSIM, fermer TIA.
6. Dans le dépôt : `git add -A`, `git commit`, `git push`.

---

## 7. Pièges déjà rencontrés

| Symptôme | Cause réelle | Correction |
|---|---|---|
| `RUNNING` et `Port 102 OK`, mais le client WSL a un timeout | Adresses de l'instance à `255.255.255.255` | Les saisir après avoir chargé le projet dans PLCSIM |
| Impossible de cocher la case `F` sur une variable de DB | Le forçage S7-1500 ne vise que la périphérie | Utiliser une table de **visualisation** et `Modify now` |
| `The connection for tag ... is not available` | La variable IHM est en `<Internal tag>` | Créer la liaison IHM, puis l'affecter dans la colonne `Connection` |
| `The process tag is invalid. Invalid internal data type` | Conséquence de la ligne précédente | Idem, puis recompiler |
| `The target HMI_RT_1 ... is different from the target in the online project` | Tentative de connexion à un pupitre physique inexistant | Ne pas faire `Go online` sur l'IHM, utiliser **Simulation** |
| `HW configuration was changed but it was not compiled` | Compilation logicielle seule | Compiler **Hardware and software** |
| L'IP de l'hôte ne répond plus du jour au lendemain | L'adresse `vEthernet (WSL)` change au redémarrage | La relever à chaque séance et corriger l'instance |
