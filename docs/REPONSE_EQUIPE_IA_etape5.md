# Livraison de l'équipe IA — base Cameroun v0.2 (enrichie, sans doublon, avec portions locales)

**Base :** `data/foodbase_cm_v0.2.json` (`cm-0.2.0-draft`) · **Configuration :** `config_version: "0.3.0"` (**inchangée**) · **Tests :** 170 verts · Détails : `docs/RAPPORT_BASE_cm_v0.2.md`

## 0. Ce que cette livraison remplace

Elle **remplace entièrement** `foodbase_cm_v0.1.json` (devenu un fichier intermédiaire dans `data/sources/`). La v0.1 contenait des **doublons entre sources** (Atlas, étude de 1984, étude de 2021) : la v0.2 les fusionne.

> **Même consigne qu'à l'étape 4 :** ne pas charger la base tant que la règle « nutriment inconnu » n'est pas portée (`docs/REPONSE_EQUIPE_IA_etape4.md`, section 2). Elle est **toujours obligatoire** : sucres et graisses saturées sont inconnus partout, le sodium pour 506 aliments sur 914.
> Rien ne change côté configuration ni vecteurs de parité : `scoring/needs.py`, `scoring/glyco_tension.py` et `config/thresholds.json` ne sont pas modifiés.

## 1. Identifiants : 10 retirés, alias fournis

- Les identifiants `F001`… sont **conservés** ; 10 entrées ont été **fusionnées** dans un autre aliment (même aliment, deux sources). Leur ancien identifiant est dans `meta.id_aliases` (`{"F373": "F037", …}`) et **n'existe plus** dans `foods`.
- **À faire côté app :** si des repas déjà enregistrés référencent un identifiant retiré, le traduire avec `meta.id_aliases` au chargement. `GET /v1/foods/{id}` fait la même traduction.
- Nouveaux aliments : `F426` et suivants. Recettes du guide : `D001`–`D041` (inchangées).
- **Plusieurs noms ont changé** pour être uniques (51) : ne pas s'appuyer sur un nom pour retrouver une entrée, uniquement sur l'identifiant.

## 2. Nouveaux champs (additifs, schéma toujours en version 1.0)

| Champ | Où | Rôle |
|---|---|---|
| `portions` | chaque aliment et recette | liste de mesures locales : `{id, label_fr, grams, basis, ml?, note?, source_id?, default?}` ; **exactement une** portion `default` |
| `components` | plats composés et recettes | ingrédients reliés : `{text, food_id, match, grams?, note?, candidates?}` |
| `merged_from`, `alternatives` | aliments fusionnés | sources fusionnées et leurs valeurs (pour affichage « autre source ») |
| `nutrient_provenance` | aliments complétés | provenance par nutriment quand une valeur vient d'une autre source |
| `meta.id_aliases` | racine | identifiants retirés → identifiant actuel |
| `tags` | boissons | `boisson`, `boisson_naturelle`, `a_documenter` |

Contrat machine : `schemas/food_base.schema.json` (mis à jour). Les champs inconnus de votre lecteur peuvent être ignorés.

## 3. Portions : comment les afficher

- **Afficher la portion par défaut** à la saisie, avec la liste des autres mesures (verre, bol, boule, louche, cuillère, poignée, pièce…). Les unités sont **logiques par catégorie** : jamais d'assiette d'huile ni de verre de riz (le validateur les refuse).
- **Toujours indiquer la base :**
  - `sourced` : valeur du guide de recettes ivoirien (affichage normal) ;
  - `standard_measure` : mesure normalisée (cuillère à soupe 15 ml, bouteille de 33 cl) ;
  - `assumed` : **estimation à confirmer par pesée** (afficher « environ » ou « estimation » ; **401 des 955 portions par défaut**).
- Pour les boissons, les grammes sont des millilitres avec une densité de 1 g/ml supposée (champ `ml` quand la portion est un volume).
- L'utilisateur doit pouvoir **corriger** la quantité (ex. 1,5 boule) : le moteur travaille en grammes.

## 4. Liens plats ↔ ingrédients

- `components[].match` : `alias`, `name`, `approx` (relié, forme approchée), `group` (espèce non précisée : proposer le choix parmi `candidates`), `generic` (non relié, ex. « épices »), `unresolved`.
- Les recettes du guide ont `grams` (quantité **crue**) : afficher la liste d'ingrédients avec les quantités.
- Les plats des études n'ont **pas de quantités** : afficher les ingrédients sans proportion, et ne pas recalculer la composition à partir d'eux (elle est publiée).
- Les deux sens sont disponibles via l'API.

## 5. Nouveaux appels d'API

| Appel | Rôle |
|---|---|
| `POST /v1/foods/search` | renvoie maintenant `category`, `default_portion_g` et `portions` |
| `GET /v1/foods/{id}` | détail : valeurs, nutriments inconnus, signalements de fiabilité, portions, `components`, `used_in`, sources fusionnées ; accepte les identifiants retirés |

Le serveur lit la base indiquée par la variable d'environnement `MONNUTRI_FOODBASE` (sinon l'exemple synthétique, utilisé par les tests).

## 6. À afficher avec prudence
1. Les 6 boissons `a_documenter` (bissap, jus de gingembre, de baobab, de tamarin, de corossol, infusion de citronnelle) : **tous nutriments inconnus**, donc repas « non évalué » ; l'eau de boisson est, elle, complète (0 par définition).
2. Les entrées avec `quality_flags` (ex. `VALEUR_CALCULEE_USDA`, `SOURCES_DIVERGENTES`, `KCAL_INCOHERENT`) : afficher « estimation ».
3. Les recettes du guide viennent de **Côte d'Ivoire** (source `S2`).

## 7. Points à décider par des humains
1. Relecture des **13 quasi-doublons** (`docs/build_report_cm_v0.2.json`) : fusionner ou garder distincts.
2. Pesée de vraies portions (boule, assiette, bol, louche) pour remplacer les valeurs `assumed`.
3. Composition des 6 boissons du pays à documenter, ou retrait de l'application tant qu'elle manque.
4. Importation de la table d'Afrique de l'Ouest pour dépasser 1000 entrées avec sodium.
5. Toujours en attente : validation diététicienne de toutes les lignes, et seuils de glucides du F1 (étape 4).
