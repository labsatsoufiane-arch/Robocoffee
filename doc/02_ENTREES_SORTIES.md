00# RoboCoffee — entrées-sorties, adressage et convention de nommage

**Version 1.0 — 25/12/2026**
Dérivé du document `01_CAHIER_DES_CHARGES.md` v1.0, sections 4 et 6.

---

## 1. Le principe qui structure tout le reste

L'exigence `EX-22` demande que le séquenceur **ne sache pas qu'il est simulé**.
C'est la condition pour que ce programme soit portable tel quel sur une machine
réelle, et c'est exactement ce qu'un intégrateur vérifiera.

Le moyen est un découplage strict : le séquenceur ne lit **jamais** `%I` et n'écrit
**jamais** `%Q`. Il travaille uniquement sur deux images en blocs de données, et
deux fonctions de mapping font le pont.

```
  MODE RÉEL                                          MODE SIMULATION
  ---------                                          ---------------
  %I0.x, %IW6x  ──┐                        ┌── DB23 Simulation_Procede
                  │                        │
                  └──►  FC1 Lecture_Entrees  ◄──┘
                               │
                               ▼
                        DB20 Entrees          ← le séquenceur lit ICI, et rien d'autre
                               │
            ┌──────────────────┼──────────────────┐
            ▼                  ▼                  ▼
     FB Modes_Marche    FB Sequenceur_Cafe   FB Gestion_Defauts
            │                  │                  │
            └──────────────────┼──────────────────┘
                               ▼
                        DB21 Sorties          ← le séquenceur écrit ICI, et rien d'autre
                               │
                  ┌────────────┴────────────┐
                  ▼                         ▼
          FC2 Ecriture_Sorties      DB23 Simulation_Procede
                  │                  (les sorties font évoluer les grandeurs)
                  ▼
             %Q0.x
```

Un seul booléen, `Mode_Simulation`, décide de quelle source `FC1` se sert. Pour
passer sur une machine réelle : on met ce bit à faux, on ne touche à rien d'autre.

---

## 2. Convention de nommage

| Préfixe | Usage | Exemple |
|---|---|---|
| `i_` | entrée tout ou rien physique | `i_Gobelet_Present` |
| `iw_` | entrée analogique physique, en valeur brute | `iw_Temp_Chaudiere` |
| `q_` | sortie tout ou rien physique | `q_Moulin` |
| *(aucun)* | membre d'un bloc de données : le nom du bloc porte déjà le sens | `DB20_Entrees.Gobelet_Present` |

Trois règles, non négociables une fois posées :

1. **Pas d'accent, pas d'espace** dans les noms de variables. Les accents passent
   mal entre TIA, les exports SCL et Python.
2. **Nom fonctionnel, jamais positionnel.** `i_Gobelet_Present`, jamais
   `i_Capteur_3`. Dans six mois, `Capteur_3` ne voudra plus rien dire.
3. **Sens positif.** `i_Trappe_Ouverte` et non `i_Trappe_Pas_Fermee` : les doubles
   négations dans les conditions sont une source d'erreurs classique.

---

## 3. Entrées tout ou rien

| Adresse | Nom | Type | État sûr | Rôle | Exigence |
|---|---|---|---|---|---|
| `%I0.0` | `i_Arret_Urgence` | Bool | **0 = urgence** | Contact **normalement fermé** | EX-31 |
| `%I0.1` | `i_Marche` | Bool | 0 | Mise en énergie, départ de A1 vers F1 | EX-30 |
| `%I0.2` | `i_Acquit_Defaut` | Bool | 0 | Acquittement opérateur | EX-42 |
| `%I0.3` | `i_Gobelet_Present` | Bool | 0 | Gobelet en zone de sortie | EX-05, DF5 |
| `%I0.4` | `i_Bac_Marc_Plein` | Bool | 1 = plein | Bac à marc saturé | DF4 |
| `%I0.5` | `i_Trappe_Ouverte` | Bool | 1 = ouverte | Trappe de service | DF6 |

> **L'arrêt d'urgence est câblé normalement fermé.** Au repos le contact conduit,
> donc `%I0.0` vaut 1. Un appui, une rupture de fil ou une perte d'alimentation
> font tomber l'entrée à 0, et le programme part en sécurité. C'est le seul câblage
> acceptable pour une fonction de sécurité, et le programme doit donc tester
> `NOT i_Arret_Urgence` pour détecter l'urgence.

---

## 4. Entrées analogiques

| Adresse | Nom | Type | Brut | Physique | Exigence |
|---|---|---|---|---|---|
| `%IW64` | `iw_Niveau_Eau` | Int | 0 à 27648 | 0 à 100 % | EX-21, DF1 |
| `%IW66` | `iw_Niveau_Cafe` | Int | 0 à 27648 | 0 à 100 % | EX-21, DF2 |
| `%IW68` | `iw_Temp_Chaudiere` | Int | 0 à 27648 | 0 à 150 °C | EX-20, DF3 |

La plage 0 à 27648 est la plage normalisée d'une entrée analogique Siemens pour un
signal 4-20 mA à pleine échelle. La conversion se fait dans `FC1` :

```
NORM_X : brut (0..27648)  →  réel (0.0..1.0)
SCALE_X : réel (0.0..1.0) →  grandeur physique (0..100 % ou 0..150 °C)
```

> La température est mise à l'échelle sur **0 à 150 °C** et non sur 0 à 100 : une
> chaudière peut dépasser 100 °C sous pression, et une échelle saturée à 100
> empêcherait de détecter une surchauffe. Choisir une pleine échelle au-dessus du
> maximum attendu est la règle.

---

## 5. Sorties tout ou rien

| Adresse | Nom | Type | Rôle | Exigence |
|---|---|---|---|---|
| `%Q0.0` | `q_Distrib_Gobelet` | Bool | Largue un gobelet | EX-03 |
| `%Q0.1` | `q_Moulin` | Bool | Mouture de la dose | EX-03, EX-10 |
| `%Q0.2` | `q_Pompe` | Bool | Envoi de l'eau | EX-03, EX-10 |
| `%Q0.3` | `q_Resistance` | Bool | Chauffe de la chaudière | EX-20 |
| `%Q0.4` | `q_Vanne_Distribution` | Bool | Ouvre vers le gobelet | EX-03 |
| `%Q0.5` | `q_Ejection_Marc` | Bool | Évacue la galette | DF4 |
| `%Q0.6` | `q_Voyant_Marche` | Bool | Machine en marche normale | EX-30 |
| `%Q0.7` | `q_Voyant_Defaut` | Bool | Au moins un défaut actif | EX-40 |

Huit sorties, un seul octet. `q_Moulin`, `q_Pompe` et `q_Resistance` ne doivent
jamais être actives simultanément avec la trappe ouverte : c'est la seule
interdiction matérielle du système, et elle sera câblée en dur dans le programme,
pas laissée au séquenceur.

---

## 6. Plan des blocs de données

| Bloc | Nom | Accès | Écrit par | Lu par |
|---|---|---|---|---|
| `DB10` | `Cmd_PC` | **standard** | le PC via snap7 | automate |
| `DB11` | `Etat_API` | **standard** | automate | le PC via snap7 |
| `DB20` | `Entrees` | optimisé | `FC1` | séquenceur, modes, défauts |
| `DB21` | `Sorties` | optimisé | séquenceur, modes, défauts | `FC2`, simulation |
| `DB22` | `Recettes` | optimisé | personne en marche | séquenceur |
| `DB23` | `Simulation_Procede` | optimisé | bloc de simulation | `FC1` |
| `DB24` | `Parametres` | optimisé | personne en marche | tous |

> **Seuls `DB10` et `DB11` sont en accès standard**, parce que Snap7 ne sait pas
> lire un bloc optimisé. Tous les autres restent optimisés : c'est plus rapide et
> plus souple. Mettre tout le projet en non optimisé « pour être tranquille »
> serait une faute de performance.

`DB24 Parametres` regroupe les valeurs du cahier des charges — seuils 15 % et 10 %,
consigne 92 °C, tolérance 2 °C, temporisations 120 s et 180 s, 5 s de surveillance
du PC. Aucune de ces valeurs ne doit apparaître en dur dans le code : une constante
écrite dans une condition est introuvable le jour où il faut la changer.

---

## 7. Récapitulatif

| Catégorie | Nombre | Adressage |
|---|---|---|
| Entrées tout ou rien | 6 | `%I0.0` à `%I0.5` |
| Entrées analogiques | 3 | `%IW64`, `%IW66`, `%IW68` |
| Sorties tout ou rien | 8 | `%Q0.0` à `%Q0.7` |
| Blocs de données | 7 | `DB10`, `DB11`, `DB20` à `DB24` |

Deux octets d'entrées, un octet de sorties, six mots analogiques réservés. Une
CPU 1511-1 PN est très au-dessus du besoin — c'est volontaire : le projet doit
rester crédible pour un recruteur qui travaille sur du S7-1500.

---

## 8. Ce qui reste pour le document 03

- GRAFCET de production et GRAFCET de conduite
- Découpage du programme en blocs, et ordre d'appel dans `OB1`
- Codage des étapes et des états
- Structure détaillée de `DB22 Recettes` et `DB24 Parametres`

C'est ce document-là que **tu** écris. La liste ci-dessus en est la matière
première : chaque entrée doit être consommée quelque part, chaque sortie doit être
pilotée par une étape identifiée.
