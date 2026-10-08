# Livraison de l'équipe IA — base Cameroun v0.1 et règle des nutriments inconnus

**Version de configuration :** `config_version: "0.3.0"` · **Base :** `data/foodbase_cm_v0.1.json` (`base_version: cm-0.1.0-draft`) · **Tests :** 143 verts

## 0. À lire avant de charger la nouvelle base

> **Ne pas charger `foodbase_cm_v0.1.json` dans l'app tant que la règle « nutriment inconnu » (section 2) n'est pas portée.**
> Les nutriments absents des sources (sodium, sucres, graisses saturées, parfois fibres ou glucides) valent **0 dans le fichier**
> (convention de format) mais signifient **inconnu**. Sans traitement, un repas sans sodium connu apparaîtrait **vert** pour un hypertendu.

Le fichier porte `meta.requires_gap_handling: true` pour permettre à l'app de refuser de le charger si elle ne sait pas traiter `nutrient_gaps`.

## 1. Ce qui change dans le format (additif, schéma toujours en version 1.0)

Champs optionnels ajoutés aux aliments et aux plats : le reste du format est inchangé.

| Champ | Rôle |
|---|---|
| `nutrient_gaps` | liste des nutriments **inconnus** de l'entrée (parmi les 8) ; leur valeur est 0 |
| `quality_flags` | liste de textes : signalements de fiabilité de la source (à afficher en « estimation ») |
| `extras` | objet libre : minéraux, portions, ingrédients texte, page de la source… (peut être ignoré) |
| catégorie `mixed_dish` | nouvelle valeur de `category` pour les plats cuisinés exprimés pour 100 g |

Contrat machine : `schemas/food_base.schema.json` mis à jour. Les identifiants changent : **`F001` à `F425` (aliments) et `D001` à `D041` (plats) désignent maintenant les données réelles**, pas l'ancien exemple synthétique.
Les identifiants des plats du guide suivent le numéro de recette (`D001` = recette 1, …). **À partir d'ici les identifiants sont stables.**

## 2. Règle à porter : évaluation du feu F1 avec nutriments inconnus

Référence Python : `scoring/glyco_tension.evaluate_meal`. **Le calcul existant `score_meal` n'est pas modifié** (vos vecteurs de parité restent valides).

Entrées : nutriments du repas, ensemble `gaps` (union des `nutrient_gaps` de tous les éléments du repas : un seul ingrédient au nutriment inconnu rend le total inconnu), situation.

1. Règles applicables selon la situation : volet glycémie = `HIGH_CARBS` (glucides), `HIGH_SUGARS` (sucres), `LOW_FIBER` (fibres) ; volet tension = `HIGH_SODIUM` (sodium), `HIGH_SAT_FAT` (graisses saturées). Situation « autre » : les deux volets.
2. `unevaluated` = règles applicables dont le nutriment est dans `gaps`.
3. Si `unevaluated` est vide → statut **complete**, feu normal.
4. Sinon, si le feu calculé est **rouge** → statut **partial**, **le rouge est affirmé** (un inconnu compté à 0 ne peut qu'aggraver).
5. Sinon, si `HIGH_CARBS` (volet glycémie) **ou** `HIGH_SODIUM` (volet tension) est dans `unevaluated` → statut **not_evaluated**, **aucun feu** (afficher « données incomplètes »).
6. Sinon → statut **partial** : feu affiché avec la liste `unevaluated` (« sucres non évalués », etc.).

Conséquences d'interface :
- afficher le statut et la liste des règles non évaluées ; ne jamais colorer un repas `not_evaluated` ;
- le moteur de recommandation **exclut** tout plat `not_evaluated` et marque `data_status: "partial"` sur les autres ;
- exemple concret : un repas d'aliments de l'Atlas (sans sodium) est `not_evaluated` pour l'hypertension et `partial` pour le diabète (sucres inconnus).

**Vecteurs de parité :** `docs/golden_boundaries.json`, nouvelle rubrique `f1_gaps` (160 cas : 4 situations × 5 repas × 8 combinaisons de nutriments inconnus). Régénérer avec `tools/golden_boundaries.py`.

## 3. Resynchronisation de la configuration

`config/thresholds.json` : `config_version` passe à **0.3.0**. Changements : **deux clés ajoutées au registre du sodium caché** (`natron`, `crustaces_secs`) ; **aucune valeur existante modifiée** (besoins, F1, alertes, macros inchangés). Procédure :

```
cp monnutri_ai/config/thresholds.json  <app>/assets/config/thresholds.json
cp monnutri_ai/data/foodbase_cm_v0.1.json  <app>/assets/data/foodbase.json   # APRES avoir porte la regle de la section 2
PYTHONPATH=<chemin>/monnutri_ai/src python3 tools/golden_boundaries.py <app>/test/golden_boundaries.json
flutter test
```

Vos écarts précédents (macros 45/20/35, âge, activité) restent valables. Nouveauté du côté des sources : le guide de recettes ivoirien cite des repères qui diffèrent de la configuration (voir le rapport de données, section 4.3) ; **aucun n'a été appliqué**, ils sont à trancher avec le/la diététicien(ne).

## 4. Ce que contient la base

| Contenu | Nombre | Remarque |
|---|---|---|
| Aliments et plats de l'Atlas | 310 | 100 g ; glucides, lipides, protéines, fibres, énergie |
| Plats de Yaoundé, étude de 2021 | 41 | 100 g frais ; 4 sans glucides (données incohérentes) ; 19 avec protéines suspectes |
| Plats de Yaoundé, étude de 1984 | 74 | protéines et minéraux seulement : **jamais évalués par le F1** |
| Recettes du guide ivoirien | 41 | portions réelles et **sodium** : ce sont les seuls plats que le moteur peut recommander pour l'instant |

Détails, anomalies et feuille de route vers plus de 1000 entrées : `docs/RAPPORT_SOURCES_ET_DONNEES_cm_v0.1.md`.

## 5. Attention : ce que l'app ne doit pas faire avec ces données

1. Afficher la valeur 0 d'un nutriment dont le nom figure dans `nutrient_gaps`. Afficher « inconnu ».
2. Présenter comme fiable une entrée portant `quality_flags` (afficher « estimation »).
3. Utiliser les portions d'enfants de l'étude de 1984 (non fournies dans la base, elles sont dans `sources/kombou1984.py`).
4. Recommander des plats d'une source étrangère sans l'indiquer : les recettes du guide viennent de Côte d'Ivoire (`extras.book_page`, source `S2`).

## 6. Points à décider par des humains

1. **Seuils de glucides du F1** : les seuils absolus (60 / 90 g par repas) classent **8 recettes sur 12 du guide pour diabétiques en rouge**. Les exprimer en part de l'énergie du repas ? Quelles valeurs ? (analyse : `tools/calibrate_f1.py`).
2. Répartition des repas, déficit maximal, plancher calorique : conserver la configuration ou suivre le guide.
3. Source du sodium par aliment (tables de l'Afrique de l'Ouest et du bassin du Congo) et importation : `foodbase.infoods_import`.
4. Validation par un(e) diététicien(ne) : statut `draft` sur 100 % des lignes.
5. Que faire des 19 plats à protéines suspectes et des 4 plats à glucides non calculables : exclure de l'app ou garder avec avertissement.
