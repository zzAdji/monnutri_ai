# Base d'aliments MonNutri — schéma v1

**Contrat machine :** `schemas/food_base.schema.json` (JSON Schema 2020-12) · **Validateur de référence :** `monnutri.foodbase.validate` ·
**Exemple (synthétique) :** `data/foodbase_sample.json` · **Modèles de tableurs :** `data/templates/*.csv`

> L'exemple fourni est **entièrement inventé**. Aucune valeur de ce dossier n'est une donnée nutritionnelle réelle.

## 1. Principes

1. **Un seul fichier JSON** (`schema_version: "1.0"`) avec 5 listes : `sources`, `units`, `foods` (ingrédients, valeurs pour 100 g), `dishes` (plats), et un `base_version`.
2. **Chaque valeur a une origine** : `provenance = {source_id, confidence}` avec `confidence` ∈ `measured | table | calculated | estimated`. Une valeur isolée peut avoir une provenance propre dans `nutrient_provenance`.
3. **Chaque ligne a un statut de validation** : `draft | reviewed | validated`. `validated` exige `validation.by` (nom et rôle) et `validation.on` (date ISO).
   La production ne doit utiliser que des lignes `validated` (l'app peut afficher « estimation » pour les autres).
4. **Un plat est soit une recette** (liste `food_id` + grammes → nutriments calculés, sodium caché dérivé automatiquement),
   **soit des valeurs directes par portion** (`nutrients_per_portion` + provenance), jamais les deux.
5. **Les identifiants sont stables** : `S1…` sources, `F001…` aliments, `D001…` plats. Un identifiant ne change jamais et n'est jamais réutilisé.
6. **Noms et synonymes locaux** : `names.fr` obligatoire, `names.en` optionnel, `synonyms: [{text, lang?, region?}]` pour les noms locaux, les graphies et les surnoms.
   La recherche d'aliments (fautes, accents) s'appuie sur ces textes.

## 2. Champs

### Aliment (`foods[]`)
| Champ | Obligatoire | Remarque |
|---|---|---|
| `id` | oui | `^F\d{3,}$` |
| `names.fr` / `names.en` | fr oui | |
| `synonyms` | non | objets `{text, lang?, region?}` |
| `category` | oui | `starch, protein, vegetable, fat, seasoning, fruit, drink, dairy, other` |
| `per_100g` | oui | **les 8 nutriments** : `kcal, carbs_g, sugars_g, fiber_g, protein_g, fat_g, sat_fat_g, sodium_mg` (≥ 0) |
| `provenance` | oui | `{source_id, confidence}` |
| `nutrient_provenance` | non | provenance par nutriment, si elle diffère |
| `tags` | non | allergènes et régimes : `peanut, egg, fish, gluten, vegetarian…` (utilisés par les exclusions) |
| `hidden_sodium_sources` | non | clés du **registre** `config.hidden_sodium.registry` |
| `validation` | oui | `{status, by, on}` |
| `synthetic` | non | `true` = valeurs inventées (refusé en production) |

### Plat (`dishes[]`)
| Champ | Obligatoire | Remarque |
|---|---|---|
| `id`, `names`, `synonyms`, `tags` | `id`, `names.fr` | `variant_of` : `D…` du plat parent (une variante = un plat à part) |
| `reference_portion_g` | oui | masse d'une portion de référence (> 0) |
| `recipe` **ou** `nutrients_per_portion` | un des deux | recette : `[{food_id, grams}]` ; direct : les 8 nutriments **par portion** + `provenance` |
| `hidden_sodium_sources` | non | uniquement pour un plat à valeurs directes (sinon dérivé de la recette) |
| `water_rich` | oui | booléen (bonus d'hydratation) |
| `prep_minutes` | oui | entier ≥ 0 |
| `availability.score` | oui | 0 à 1 (disponibilité locale) |
| `dish_units` | non | unités propres au plat : `{id, label_fr, grams, source_id, confidence}` (ex. une boule de fufu) |
| `validation` | oui | comme pour un aliment |

### Unité (`units[]`) et source (`sources[]`)
- Unité globale : `{id (snake_case), label_fr, label_en?, grams, source_id, confidence}` (louche, cuillère à soupe, poignée…). **À calibrer en pesant de vrais plats.**
- Source : `{id, type, title, year?, url?}` avec `type` ∈ `table | lab | label | recipe_calc | estimate | synthetic`.

## 3. Règle du sodium caché

**Registre** (`config/thresholds.json` → `hidden_sodium.registry`, provisoire) : `bouillon_cube`, `poisson_fume`, `poisson_sale`, `viande_salee`, `sel_ajoute`, `sauce_industrielle`, `conserve`.
Le/la diététicien(ne) peut l'étendre ; une clé hors registre est **refusée** par le validateur.

**Règle de calcul (référence Python : `meal.composition.hidden_sodium_report` et `meal_hidden_sodium`)**
1. Pour chaque ingrédient du repas : `mg = sodium_mg_pour_100g × grammes / 100`.
2. Pour chaque tag `hidden_sodium_sources` de l'ingrédient : on **ajoute** `mg` à la contribution de ce tag (un ingrédient à plusieurs tags compte dans chacun).
3. Un tag est **signalé** si sa contribution ≥ `hidden_sodium.min_contribution_mg` (**150 mg, provisoire**).
4. Le **drapeau** `hidden_sodium` du feu F1 n'est levé que si la situation évalue le volet tension (hypertension, les deux, autre) **et** si le sodium total du repas ≥ `f1.hidden_sodium_flag_min_mg` (350 mg, provisoire). Les raisons et le feu **ne changent pas** : le drapeau sert à expliquer.
5. Fonction pure à porter : `significant_tags(contributions_mg, cfg)` (cas aux limites dans `docs/golden_boundaries.json`).

À faire valider : les valeurs 150 mg et 350 mg, et le registre.

## 4. Contrôles de la validation

**Erreurs (base refusée) :** version, identifiants invalides ou dupliqués, source ou aliment inconnu, nutriment manquant ou négatif, catégorie hors liste, tag de sodium hors registre, statut `validated` sans `by`/`on`, recette vide, plat avec recette **et** valeurs directes, disponibilité hors [0,1].

**Avertissements (à relire) :** kcal incohérent avec les macros (Atwater, tolérance 25 % + 15 kcal), sucres > glucides, graisses saturées > lipides, sodium > 40 000 mg, total de la recette ≠ `reference_portion_g` (±5 %), `SYNTHETIC` (valeurs inventées), `NOT_VALIDATED` (lignes non validées).

## 5. Circuit de remplissage conseillé

1. Remplir les 5 CSV de `data/templates/` (un aliment ou un plat par ligne ; listes séparées par `|` ; recette `F001:200|F010:10` ; synonymes `texte@langue`).
2. `PYTHONPATH=src python -m monnutri.foodbase.csv_import <dossier_csv> base.json <base_version>` : les erreurs indiquent **fichier et ligne**, et rien n'est écrit tant que la base est invalide.
3. Faire relire par le/la diététicien(ne) : passer `status` de `draft` à `reviewed`, puis `validated` avec `by` et `on`.
4. Charger : `monnutri.foodbase.loader.load_foodbase(path, cfg)` → objets `Food` et `Dish` utilisables par les moteurs.

## 6. Sources à envisager (à vérifier par l'équipe)

Tables de composition d'aliments de la région (par exemple celles publiées par la FAO/INFOODS pour l'Afrique de l'Ouest) ; USDA FoodData Central pour les aliments communs ; étiquettes de produits ;
calcul à partir de recettes pesées. Toute valeur doit citer sa source et son niveau de confiance.
