# Mémo GRAFCET — appliqué à RoboCoffee

**Annexe de référence — 25/12/2026**
À lire avant d'écrire le document 03. Norme de référence : **IEC 60848**.

---

## 1. Les éléments, et le vocabulaire exact

| Élément | Représentation | Ce que c'est |
|---|---|---|
| **Étape** | rectangle, numérotée | une situation stable du système |
| **Étape initiale** | double rectangle | active à la mise sous tension |
| **Transition** | barre horizontale | le passage possible entre étapes |
| **Réceptivité** | expression logique à droite de la barre | la condition de franchissement |
| **Action** | rectangle accolé à l'étape | ce que fait le système dans cette situation |
| **Liaison orientée** | trait | sens de haut en bas par défaut, flèche sinon |

Le vocabulaire compte en entretien. Une transition n'est pas une condition : elle
**porte** une réceptivité. Une étape n'est pas une action : elle **associe** des
actions. Dire « l'étape 3 ouvre la vanne » est un raccourci acceptable ; dire
« la condition 3 » ne l'est pas.

---

## 2. Les cinq règles d'évolution

Elles sont peu nombreuses et on te demandera de les connaître.

**R1 — Situation initiale.** À l'instant initial, les étapes initiales sont actives
et elles seules.

**R2 — Franchissement.** Une transition est *franchissable* si **toutes** ses
étapes amont sont actives **et** si sa réceptivité est vraie. Elle est alors
**obligatoirement** franchie. Il n'y a pas de choix : le GRAFCET n'attend pas.

**R3 — Évolution des étapes actives.** Le franchissement désactive **toutes** les
étapes amont et active **toutes** les étapes aval, **simultanément**.

**R4 — Franchissements simultanés.** Toutes les transitions simultanément
franchissables sont simultanément franchies.

**R5 — Activation et désactivation simultanées.** Si une étape est en même temps
activée et désactivée, elle **reste active**.

> La règle 5 est celle qu'on oublie, et c'est celle qui sauve les boucles courtes :
> dans un cycle qui revient sur lui-même, l'étape de retour reste active au lieu de
> clignoter.

---

## 3. Les types d'actions

C'est là que la plupart des GRAFCET d'étudiants sont faux.

| Type | Notation | Comportement | Exemple RoboCoffee |
|---|---|---|---|
| **Continue** | action simple | active **tant que** l'étape est active | `q_Moulin` pendant l'étape mouture |
| **Continue conditionnelle** | action + condition | active si l'étape est active **et** la condition vraie | `q_Resistance` si température < consigne |
| **Mémorisée à l'activation** | `S` ou mise à 1 | reste vraie après la désactivation de l'étape | mise à 1 du bit « café prêt » |
| **Mémorisée à la désactivation** | `R` ou mise à 0 | remise à zéro à la sortie de l'étape | retombée du même bit au réarmement |
| **Retardée** | `D` + durée | démarre après la durée écoulée | — |
| **Limitée dans le temps** | `L` + durée | s'arrête au bout de la durée | — |
| **Impulsionnelle** | `P` | un seul cycle automate | incrément du compteur de cafés |

**Règle de survie :** par défaut, prends une action **continue**. N'utilise une
action mémorisée que si l'effet doit persister au-delà de l'étape — et alors
demande-toi tout de suite **où** elle sera remise à zéro. Une action mémorisée sans
remise à zéro identifiée est un bug qui se déclenchera au deuxième cycle.

---

## 4. Les structures

**Séquence linéaire** — une étape, une transition, une étape.

**Divergence en OU (sélection de séquence)** — plusieurs branches, une seule est
empruntée. C'est ta sélection de recette.

> ⚠️ **Les réceptivités d'une divergence OU doivent être mutuellement exclusives.**
> Si deux peuvent être vraies en même temps, la règle R4 fait franchir les deux et
> tu te retrouves avec deux branches actives. Pour les recettes, écris
> `Recette = 1`, `Recette = 2`, `Recette = 3` : l'exclusivité est structurelle.

**Divergence en ET (séquences simultanées)** — toutes les branches sont activées
ensemble. Une **seule** transition en entrée, une **seule** en sortie. Tu n'en as
probablement pas besoin dans ta production.

**Saut d'étapes** et **reprise de séquence** — raccourcis en avant ou en arrière.
Utile pour « si le gobelet est déjà présent, sauter la distribution ».

---

## 5. Le forçage : le mécanisme qui relie conduite et production

C'est le cœur de ta demande, et c'est ce que presque personne ne maîtrise.

Un GRAFCET de niveau supérieur peut **forcer** un GRAFCET de niveau inférieur dans
une situation donnée. Le forçage est **prioritaire sur toute évolution normale** :
tant qu'il dure, le GRAFCET forcé ne peut pas évoluer.

| Notation | Signification |
|---|---|
| `F/G2:{10}` | G2 est forcé dans la situation où seule l'étape 10 est active |
| `F/G2:{ }` | G2 est **vidé** : aucune étape active, donc aucune action |
| `F/G2:{*}` | G2 est **figé** dans la situation où il se trouve |
| `F/G2:{10,12}` | G2 est forcé avec les étapes 10 et 12 actives |

**Appliqué à toi :**

| Situation de conduite | Forçage sur la production | Pourquoi |
|---|---|---|
| A1 arrêt initial | `F/G_Prod:{ }` | rien ne doit tourner |
| F1 mise en énergie | `F/G_Prod:{ }` | on chauffe, on ne produit pas |
| F2 marche normale | *aucun forçage* | la production évolue librement |
| A2 arrêt en fin de cycle | *aucun forçage* | le cycle doit pouvoir se terminer |
| A5 arrêt d'urgence | `F/G_Prod:{ }` | tout retombe immédiatement |
| D1 défaut | `F/G_Prod:{*}` | on **fige** : on pourra reprendre où on en était |
| A6 remise en état | `F/G_Prod:{étape initiale}` | on repart propre |

Regarde la différence entre `{ }` en A5 et `{*}` en D1 : à l'arrêt d'urgence on
**vide**, parce qu'on ne reprend jamais un cycle après une urgence. Sur défaut on
**fige**, parce qu'après acquittement d'un manque d'eau on peut vouloir reprendre.
Ce seul choix montre que tu as compris le modèle.

> **Conséquence directe :** `i_Arret_Urgence` n'apparaît **nulle part** dans ton
> GRAFCET de production. Le mettre dans chaque réceptivité du cycle serait
> illisible et faux. Il appartient à la conduite, qui force la production.

---

## 6. Où vont tes entrées

| Entrée | GRAFCET concerné | Rôle exact |
|---|---|---|
| `i_Arret_Urgence` | **conduite** uniquement | réceptivité F2 → A5, et depuis n'importe quel état |
| `i_Marche` | **conduite** | réceptivité A1 → F1 |
| `i_Acquit_Defaut` | **conduite** | réceptivité D1 → A6 |
| `i_Trappe_Ouverte` | **conduite** | réceptivité vers D1 (défaut DF6) |
| `i_Bac_Marc_Plein` | **ni l'un ni l'autre** | traité par le bloc défauts, qui remonte un bit à la conduite |
| `i_Gobelet_Present` | **production** | attente de retrait en fin de cycle (EX-05) |
| `Niveau_Eau`, `Niveau_Cafe` | **production** en condition de départ | et bloc défauts pour les seuils |
| `Temp_Chaudiere` | **les deux** | conduite F1 → F2 ; production avant percolation |

La température apparaît dans les deux, et c'est normal : la conduite s'en sert pour
décider que la machine est prête, la production pour décider qu'elle peut percoler.

---

## 7. Où vont tes sorties

| Sortie | Pilotée par | Type d'action |
|---|---|---|
| `q_Distrib_Gobelet` | étape production « distribution » | continue |
| `q_Moulin` | étape production « mouture » | continue |
| `q_Pompe` | étape production « percolation » | continue |
| `q_Vanne_Distribution` | étape production « percolation » | continue |
| `q_Ejection_Marc` | étape production « éjection » | continue |
| `q_Resistance` | **conduite**, états F1 et F2 | **continue conditionnelle** : si `Temp < consigne` |
| `q_Voyant_Marche` | **conduite**, état F2 | continue |
| `q_Voyant_Defaut` | **conduite**, état D1 | continue |

> ⚠️ **Le piège n°1 de ce projet.** `q_Resistance` n'est **pas** une étape de
> production. Si tu en fais une étape du cycle, la chaudière cesse de chauffer dès
> que le cycle passe à l'étape suivante, et la température s'effondre entre deux
> cafés. La chauffe est une action **continue conditionnelle** de la conduite,
> active en permanence dès F1, régulée par la comparaison à la consigne.
> C'est exactement le genre d'erreur qu'un recruteur cherche.

---

## 8. Le codage en SCL

Deux approches, et il faut savoir arbitrer.

**Par bits d'étape** — un booléen par étape. Fidèle à la norme, autorise les
séquences simultanées, mais verbeux et facile à casser.

**Par variable d'étape entière + `CASE`** — une variable `Etape` de type `Int`,
un `CASE` qui traite chaque valeur. Lisible, compact, et surtout le forçage devient
une simple affectation : `G_Prod.Etape := 0;` pour vider, ne rien écrire pour figer.
Limite : pas de séquences simultanées.

**Pour ce projet, prends la variable entière.** Tu n'as pas de séquences
simultanées, et la facilité de forçage est exactement ce dont ta conduite a besoin.

Structure type d'un pas :

```
CASE #Etape OF
    10:  // distribution du gobelet
        #DB21.Distrib_Gobelet := TRUE;
        IF #DB20.Gobelet_Present THEN
            #Etape := 20;
        END_IF;

    20:  // mouture
        ...
END_CASE;
```

> **Deux règles d'écriture.** D'abord, les actions se déduisent de l'étape, jamais
> l'inverse : n'écris jamais une sortie en dehors du `CASE`. Ensuite, le test de
> transition vient **après** les actions dans le même `CASE`, pour que l'étape soit
> au moins exécutée une fois.

---

## 9. Les huit pièges classiques

1. **La chauffe en étape de production** — voir section 7. Le plus fréquent.
2. **L'arrêt d'urgence dans chaque réceptivité** — il appartient à la conduite.
3. **Réceptivités non exclusives sur une divergence OU** — deux branches actives.
4. **Transition à réceptivité toujours vraie** — le GRAFCET traverse plusieurs
   étapes en un seul cycle automate, et tu ne vois jamais les étapes intermédiaires.
   Mets toujours une condition réelle ou une temporisation.
5. **Action mémorisée sans remise à zéro** — fonctionne au premier cycle, casse au
   deuxième.
6. **Temporisation dans la réceptivité sans étape dédiée** — rend le GRAFCET
   illisible. Crée une étape d'attente.
7. **Logique de défaut mélangée au séquenceur** — les défauts ont leur bloc, qui
   remonte des bits à la conduite. La production ne les connaît pas.
8. **Étape fourre-tout** — une étape qui fait quatre choses sans transition entre
   elles n'est pas une étape, c'est un aveu. Découpe.

---

## 10. Ta grille d'auto-vérification

Avant de m'envoyer ton document 03, passe cette liste. Si une seule case ne coche
pas, tu as un vrai problème, pas un détail de forme.

☐ Les deux GRAFCET sont **séparés** : conduite et production, chacun avec sa
numérotation (par exemple 1 à 9 pour la conduite, 10 à 99 pour la production).
☐ Chaque étape a **un seul rôle**, exprimable en trois mots.
☐ Chaque transition porte une réceptivité **réelle**, aucune n'est à `=1`.
☐ Les réceptivités de ta divergence recette sont **exclusives**.
☐ **Chacune des 9 entrées** du document 02 apparaît quelque part. Si l'une ne sert
à rien, soit elle est de trop, soit ton GRAFCET est incomplet.
☐ **Chacune des 8 sorties** est pilotée par une étape ou un état identifié.
☐ `q_Resistance` est une **action continue conditionnelle de la conduite**.
☐ `i_Arret_Urgence` n'apparaît **pas** dans la production.
☐ Les sept situations de conduite précisent leur **forçage** sur la production.
☐ Chaque action mémorisée a sa **remise à zéro** identifiée.
☐ Le cycle revient bien à son étape initiale, et la **règle R5** est respectée sur
la boucle de retour.
☐ Tu sais expliquer **de tête** la différence entre `F/G_Prod:{ }` et `F/G_Prod:{*}`.

---

## 11. Pour aller plus loin

- **IEC 60848** : la norme GRAFCET. Si ton école ou ton entreprise y donne accès,
  lis les sections sur le forçage et sur les types d'actions.
- **Guide GEMMA** : les familles de marches et d'arrêts, et les passages entre
  elles. Les sept situations de ton cahier des charges en viennent.
- Dans ton parcours, tu as déjà manipulé des séquenceurs en BTS CIRA et chez
  Actemium. La nouveauté ici n'est pas le GRAFCET en soi, c'est la **hiérarchie** :
  un GRAFCET qui en force un autre. C'est cette partie-là qu'il faut travailler.
