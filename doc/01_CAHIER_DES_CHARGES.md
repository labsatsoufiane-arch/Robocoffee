# RoboCoffee — cahier des charges fonctionnel

**Version 1.1 — 25/12/2026 — validé par Soufiane Labsat**

> Les valeurs **en gras** sont les choix de conception retenus. Toute évolution
> passe par une nouvelle version datée, jamais par une correction silencieuse.
>
> Chaque exigence porte un identifiant `EX-xx` et un **critère de vérification**.
> Une exigence qu'on ne sait pas vérifier n'est pas une exigence, c'est un souhait.

---

## 1. Objet

Simuler une machine à café automatisée d'entreprise, pilotée par un automate
Siemens S7-1500, capable de préparer trois boissons à la demande, de signaler ses
défauts, et de dialoguer avec un bras robotisé chargé d'évacuer le gobelet vers une
zone de retrait.

L'intérêt du projet n'est pas le café : c'est la **chaîne complète** entre une
commande opérateur, un automate industriel, et un système robotique hétérogène.

### Périmètre

| Dans le périmètre | Hors périmètre |
|---|---|
| Programme automate complet, modes de marche et défauts | Tout matériel réel |
| Interface opérateur WinCC | Circuit de lait et boissons lactées |
| Procédé simulé : eau, café, température, marc | Régulation de pression (9 bar espresso) |
| Dialogue automate ↔ robot | Paiement, badge, gestion de comptes |
| Application web de commande (v3) | Détartrage, maintenance préventive |

---

## 2. Fonctionnement général

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-01 | Une commande est acceptée uniquement si la machine est en marche normale, sans défaut bloquant, et qu'aucun cycle n'est en cours. | Commander pendant un cycle : la demande est refusée et signalée. |
| EX-02 | Une commande est caractérisée par un identifiant unique, un numéro de recette et un nombre de sucres. | Trois commandes successives portent trois identifiants différents. |
| EX-03 | Le cycle se déroule sans intervention : distribution du gobelet, mouture, chauffe, percolation, éjection du marc, signalement « café prêt ». | Un cycle complet s'exécute de bout en bout sans action manuelle. |
| EX-04 | La machine signale l'étape en cours sous forme d'un numéro d'étape lisible par l'IHM et par le PC. | Le numéro d'étape évolue de façon strictement croissante au cours du cycle. |
| EX-05 | Le cycle ne se termine, et la machine ne se réarme, qu'après retrait effectif du gobelet. | Sans retrait, la machine reste en attente et refuse toute nouvelle commande. |
| EX-06 | Le nombre de cafés préparés depuis minuit est compté et remis à zéro au changement de jour. | Le compteur s'incrémente à chaque cycle terminé. |

---

## 3. Recettes

| Id | Recette | Dose café | Volume d'eau | Temps de percolation |
|---|---|---|---|---|
| R1 | Expresso | **7 g** | **25 ml** | **25 s** |
| R2 | Allongé | **7 g** | **50 ml** | **30 s** |
| R3 | Café long | **10 g** | **110 ml** | **45 s** |

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-10 | Les paramètres de chaque recette sont regroupés dans un bloc de données dédié, modifiables sans toucher au séquenceur. | Changer un volume dans le bloc change le comportement du cycle, sans recompiler le séquenceur. |
| EX-11 | Le nombre de sucres est compris entre 0 et 3. Toute valeur hors plage est ramenée à 0 et signalée. | Commander 7 sucres : la commande est acceptée avec 0 sucre et un avertissement. |
| EX-12 | Un numéro de recette inconnu est refusé sans démarrer de cycle. | Commander la recette 9 : refus immédiat, aucune action sur les actionneurs. |

---

## 4. Grandeurs simulées

Aucun capteur n'est réel. Un bloc de simulation dédié fait évoluer ces grandeurs,
et n'est appelé qu'en mode simulation : le séquenceur, lui, ne sait pas qu'il est
simulé. C'est ce qui permettra de le porter tel quel sur une machine réelle.

| Grandeur | Type | Plage | Évolution simulée |
|---|---|---|---|
| Niveau d'eau | Réel, % | 0 à 100 | décroît du volume de la recette ; réservoir **1500 ml** |
| Niveau de café en grains | Réel, % | 0 à 100 | décroît de la dose ; contenance **250 g** |
| Température de chaudière | Réel, °C | 15 à 100 | monte à **2 °C/s** sous chauffe, descend à **0,2 °C/s** sinon |
| Présence gobelet en sortie | Booléen | — | vrai après distribution, faux après retrait |
| Bac à marc plein | Booléen | — | vrai au-delà de **15 galettes** |
| Trappe de service ouverte | Booléen | — | commandée manuellement pour les essais |

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-20 | La température cible est de **92 °C**, avec une tolérance de **± 2 °C**. | La percolation ne démarre pas tant que la température est hors plage. |
| EX-21 | Le seuil bas du niveau d'eau est de **15 %**, celui du café de **10 %**. | Descendre sous le seuil déclenche le défaut correspondant. |
| EX-22 | La simulation des capteurs est isolée dans un bloc appelé uniquement en mode simulation. | Désactiver ce bloc fige les grandeurs, sans affecter la logique du séquenceur. |

---

## 5. Modes de marche

Modèle GEMMA simplifié à sept situations. **C'est la partie qui distinguera ce projet
d'un exercice d'école** : presque personne ne traite les modes de marche, et c'est
la première chose qu'un intégrateur regarde.

| État | Signification | Transition vers |
|---|---|---|
| A1 Arrêt initial | Machine hors énergie, aucune action possible | F1 par mise en énergie |
| F1 Mise en énergie | Chauffe initiale jusqu'à la température cible | F2 quand température atteinte |
| F2 Marche normale | Prête à recevoir une commande, ou cycle en cours | A2, A5 ou D1 |
| A2 Arrêt demandé en fin de cycle | Le cycle en cours se termine, aucun nouveau n'est accepté | A1 |
| A5 Arrêt d'urgence | Toutes les sorties retombent immédiatement | A6 par acquittement |
| D1 Défaut | Attente d'acquittement opérateur | A6 ou F2 selon le défaut |
| A6 Remise en état | Vérification des conditions initiales | F1 |

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-30 | L'état courant est accessible à l'IHM et au PC sous forme d'un code numérique unique. | Chaque transition se lit à l'IHM en temps réel. |
| EX-31 | Un arrêt d'urgence fait retomber **toutes** les sorties en moins d'un cycle automate, quel que soit l'état. | Déclencher l'arrêt en pleine percolation : toutes les sorties sont à zéro au cycle suivant. |
| EX-32 | Un arrêt demandé en fin de cycle n'interrompt jamais un cycle en cours. | Demander l'arrêt pendant la percolation : le café est servi, puis la machine s'arrête. |
| EX-33 | Aucune transition d'état n'est possible sans passer par les états intermédiaires prévus. | Aucun saut direct de A5 vers F2 dans le journal des transitions. |

---

## 6. Défauts

Un défaut qui arrête tout n'est pas un défaut bien pensé. Chacun a un comportement
propre, et c'est ce tableau qui le définit.

| Code | Défaut | Détection | Comportement | Acquittement |
|---|---|---|---|---|
| DF1 | Niveau d'eau bas | niveau < **15 %** | termine le cycle en cours, refuse le suivant | automatique au réapprovisionnement |
| DF2 | Niveau de café bas | niveau < **10 %** | termine le cycle en cours, refuse le suivant | automatique au réapprovisionnement |
| DF3 | Température hors plage | hors cible pendant > **120 s** | met le cycle en attente, puis passe en D1 | opérateur |
| DF4 | Bac à marc plein | > **15 galettes** | refuse tout nouveau cycle | automatique après vidage |
| DF5 | Gobelet non retiré | présent depuis > **180 s** | passe en D1, cycle bloqué | opérateur |
| DF6 | Trappe de service ouverte | entrée à vrai | arrêt immédiat des parties mobiles | automatique à la fermeture |
| DF7 | Perte de liaison avec le PC | absence de signe de vie > **5 s** | refuse les commandes distantes, l'IHM reste opérante | automatique au rétablissement |

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-40 | Les défauts actifs sont regroupés dans un mot de défaut, un bit par défaut, lisible par l'IHM et le PC. | Provoquer DF1 et DF4 ensemble : deux bits distincts à vrai. |
| EX-41 | Un défaut à acquittement automatique disparaît dès que sa cause disparaît, sans action opérateur. | Réapprovisionner l'eau : DF1 retombe seul. |
| EX-42 | Un défaut à acquittement opérateur persiste tant qu'il n'est pas acquitté, même si sa cause a disparu. | Retirer le gobelet après DF5 : le défaut reste jusqu'à acquittement. |
| EX-43 | Chaque défaut est horodaté et visible dans le bandeau d'alarmes de l'IHM. | Le bandeau affiche l'heure d'apparition et de disparition. |
| EX-44 | La perte de liaison avec le PC ne doit jamais empêcher l'utilisation locale de la machine. | Couper la passerelle en plein cycle : le cycle se termine normalement. |

---

## 7. Interface avec le robot

Reprend le contrat d'échange défini dans le dossier technique : `DB10 Cmd_PC`
écrit par le PC, `DB11 Etat_API` écrit par l'automate, tous deux en accès standard.

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-50 | L'automate demande le robot par un bit **maintenu**, jamais par une impulsion. | Le bit reste à vrai tant que le PC n'a pas acquitté. |
| EX-51 | La poignée de main est à trois temps : demande, acquittement, fin de tâche. | Les trois bits se succèdent dans cet ordre, vérifiable au journal. |
| EX-52 | L'automate reste **seul maître** des sécurités. Aucune commande venant du PC ne peut forcer une sortie ni contourner un défaut. | Envoyer une commande pendant un défaut bloquant : elle est ignorée. |
| EX-53 | L'automate détecte la perte du PC par absence de signe de vie pendant **5 s**. | Arrêter la passerelle : DF7 apparaît au bout de 5 s. |

---

## 8. Performance

| Id | Exigence | Critère de vérification |
|---|---|---|
| EX-60 | Temps de cycle expresso ≤ **45 s**, hors intervention du robot, machine déjà en température. | Chronométrer trois cycles consécutifs. |
| EX-61 | Durée de mise en énergie depuis l'état froid ≤ **120 s**. | Chronométrer depuis A1 jusqu'à l'entrée en F2. |
| EX-62 | Le temps de réaction à un arrêt d'urgence est inférieur à un cycle automate. | Vérifier à la table de visualisation. |
| EX-63 | Le programme tourne sans dépassement de temps de cycle sous PLCSIM. | Aucun défaut de temps de cycle sur 30 minutes de fonctionnement continu. |

---

## 9. Ce que ce cahier des charges ne dit pas encore

À traiter dans les documents suivants, pas ici :

- **Liste des entrées-sorties, adressage et convention de nommage** → document 02
- **GRAFCET de production et de conduite** → document 03, séance du 16/01
- **Architecture du programme en blocs** → document 03
- **Maquette des écrans IHM** → séance du 28/01

---

## 10. Validation

| Point | Statut | Date |
|---|---|---|
| Périmètre et exclusions | ✅ validé | 25/12/2026 |
| Trois recettes et leurs paramètres | ✅ validé | 25/12/2026 |
| Grandeurs simulées et seuils | ✅ validé | 25/12/2026 |
| Sept situations de conduite | ✅ validé | 25/12/2026 |
| Sept défauts et leurs comportements | ✅ validé | 25/12/2026 |
| Exigences de performance | ✅ validé | 25/12/2026 |

**Document de référence à compter du 25/12/2026.** Les 29 exigences `EX-xx` sont
opposables : le programme automate sera recetté contre elles, une par une, à la
séance de démonstration v1 du 27/02/2027.

### Historique des versions

| Version | Date | Changement |
|---|---|---|
| 0.1 | 25/12/2026 | Rédaction initiale, six points soumis à validation |
| 1.0 | 25/12/2026 | Six points validés, document de référence |
| 1.1 | 25/12/2026 | Correction : le modèle de conduite compte **sept** situations et non six — le tableau de la section 5 en a toujours listé sept (A1, F1, F2, A2, A5, D1, A6), seul le texte d'introduction disait six. Aucune exigence modifiée. |
