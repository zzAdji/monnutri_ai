# Réponse de l'équipe IA à `INTEGRATION_IA.md` (étape 3 → étape 4)

**Référence :** `monnutri_ai.zip` mis à jour (120 tests verts) · **Version de configuration :** `config_version: "0.2.0"`

## 0. À faire en premier (resynchronisation)

Le fichier `config/thresholds.json` a **deux sections de plus** (`macros`, `hidden_sodium`) et un champ `config_version`.
**Aucune valeur existante n'a changé**, et `scoring/needs.py` et `scoring/glyco_tension.py` n'ont pas été modifiés :
vos 192 + 600 vecteurs de parité restent valides.

```
cp monnutri_ai/config/thresholds.json  <app>/assets/config/thresholds.json
PYTHONPATH=<chemin>/monnutri_ai/src python3 tool/generate_golden.py <chemin>/monnutri_ai/config/thresholds.json
flutter test test/parity_test.dart
```

Votre « test de comparaison de la config » échouera tant que le fichier n'est pas recopié : c'est voulu.
Ajouter une assertion sur `config_version` pour détecter toute future dérive.

## 1. Vos écarts et hypothèses

| # | Votre point | Réponse |
|---|---|---|
| 1 | Section `macros` (45 / 20 / 35 %) | **Adoptée** dans la config de référence, mêmes valeurs, toujours **provisoires** (diététicien(ne)). Le moteur de référence utilise déjà `carbs = 45 %` comme cible de glucides par repas ; un test vérifie que `macros.carbs == reco.carb_energy_share`. La **source de vérité est désormais le fichier du dépôt IA** : toute modification passe par lui. |
| 2 | Âge par différence d'années (±1 an) | **Acceptable pour la v1.** L'écart d'un an change le budget d'environ 6 à 8 kcal/jour (5 kcal par année × facteur d'activité). À corriger dès que le mois de naissance est collecté. Documenter l'approximation dans l'app. |
| 3 | Activité sédentaire par défaut | **Conforme** à la référence (aucune réponse → facteur sédentaire, sens prudent). Quand la question hebdomadaire existera : stocker la **date de réponse** (pas seulement le niveau), car le facteur glisse vers le sédentaire entre 10 et 38 jours. Fonctions à porter : `reco/activity.py`. |
| 4 | Objectif « maintien » par défaut | **Conforme.** Quand l'écran « perte de poids » existera : déficit plafonné (`max_daily_deficit_kcal`) et plancher calorique déjà dans `needs`. Question à poser au/à la diététicien(ne) : faut-il un avertissement de suivi médical pour ce choix ? |
| 5 | « Autre » évalué sur les deux volets | **Conforme.** |
| 6 | Repas sans détails : pas de feu | **Conforme.** Pour la progression : un jour avec ce type de repas compte pour la **régularité** (`meals_logged`) mais pas pour la **moyenne des feux** (`f1_mean` absent). |
| 7 | Sodium caché non produit | **Règle définie** (section 3 ci-dessous), dépend de la base d'aliments. |

## 2. Ce qui n'est pas encore porté : ordre conseillé

1. **Alertes de santé** (`safety/health_alerts.py`) : critique pour la sécurité, très court, vecteurs aux limites fournis.
2. **Régularité d'hydratation** (`reco/hydration.py`) et **planification de la question d'activité** (`reco/activity.py`) : fonctions pures, courtes.
3. **Progression** (`reco/progress.py`) avec l'écran Progrès.
4. **Filtres durs, score, diversité** (`reco/filters.py`, `reco/engine.py`) avec l'écran Plan. Moteur déterministe et sans réseau, donc portable : les tests (`tests/test_engine.py`, dont le test des 500 profils) servent de contrat. À défaut, `/v1/recommend` existe mais **exige le réseau**.

**Nouveau pour la parité : `docs/golden_boundaries.json`** (généré par `tools/golden_boundaries.py`).
Les vecteurs aléatoires attrapent les erreurs grossières ; les erreurs de port se cachent **aux seuils**. Ce fichier contient 132 cas F1 (chaque seuil à −0,01, exact, +0,01), 176 cas de besoins
(frontières 10/11/38/39/200 jours de l'activité, plancher calorique), 15 cas de glycémie (g/L, mg/dL, mmol/L autour de 0,70 g/L), 16 cas de tension et 5 cas de sodium caché.
Règles à respecter dans le port : comparaisons **`>=`** pour les seuils du feu F1 ; alerte glycémie **strictement sous** 0,70 g/L ; alerte tension si **l'une** des deux valeurs atteint son seuil.

## 3. Règle du sodium caché

Détail complet dans `docs/SCHEMA_BASE_ALIMENTS_v1.md`, section 3. En résumé :
1. Chaque ingrédient porte des tags `hidden_sodium_sources` pris dans un **registre fermé** (`bouillon_cube`, `poisson_fume`, `poisson_sale`, `viande_salee`, `sel_ajoute`, `sauce_industrielle`, `conserve`).
2. Contribution d'un tag = somme de `sodium_mg_pour_100g × grammes / 100` de ses ingrédients.
3. Un tag est **signalé** si sa contribution ≥ **150 mg** (`hidden_sodium.min_contribution_mg`, provisoire).
4. Le drapeau du feu F1 n'est levé que pour une situation qui évalue la tension **et** si le sodium total du repas ≥ **350 mg** (provisoire). Il **n'altère ni le feu ni les raisons**.
5. Fonction pure à porter : `significant_tags(contributions_mg, cfg)`.

Les valeurs 150 mg, 350 mg et le registre sont **à valider** par le/la diététicien(ne).

## 4. Schéma définitif des plats et ingrédients

Livré : `schemas/food_base.schema.json` (contrat machine), `docs/SCHEMA_BASE_ALIMENTS_v1.md` (explications), validateur et chargeur Python, `data/foodbase_sample.json` (exemple **synthétique**).
Il couvre ce que vous demandiez :

- **identifiants stables** (`S`, `F`, `D`), **noms et synonymes locaux** (`names.fr/en`, `synonyms[{text, lang?, region?}]`) ;
- **portions de référence** (`reference_portion_g`) et **unités locales** (globales dans `units`, propres à un plat dans `dish_units`, ex. une boule de fufu) ;
- **valeurs nutritionnelles** pour 100 g (aliment) ou par portion (plat), ou **plat calculé depuis une recette** ;
- **source et niveau de confiance** par valeur (`provenance`, `nutrient_provenance`) ;
- **statut de validation** par ligne (`draft | reviewed | validated`, avec `by` et `on` obligatoires pour `validated`) ;
- indicateur `synthetic` pour les valeurs inventées.

Côté app : lire le champ `validation.status` pour distinguer une valeur validée d'une estimation ; ne jamais afficher une ligne `synthetic: true` en production.
Les anciens fichiers `data/sample_*.json` restent pour les tests existants, mais le **format de référence est désormais `foodbase_sample.json`**.

## 5. Jeu de données réel (20 plats) : ce que l'équipe IA ne peut pas fournir

**Nous ne fournirons pas de valeurs nutritionnelles inventées.** Un jeu « réel » exige une source citée et la relecture d'un(e) diététicien(ne) :
c'est un travail humain, pas du code. Ce qui est livré pour le rendre rapide :

- `data/templates/*.csv` : 5 tableurs prêts à remplir (sources, unités, aliments, plats, unités de plat) ;
- `python -m monnutri.foodbase.csv_import <dossier> base.json <version>` : import avec erreurs **par fichier et par ligne** ; rien n'est écrit tant que la base est invalide ;
- avertissements de qualité automatiques (kcal incohérent avec les macros, sucres > glucides…).

**Pour vos tests de recherche et d'édition d'un plat dès maintenant** : utiliser `data/foodbase_sample.json` (14 aliments, 15 plats, dont un plat sur recette et une unité propre à un plat).
Il est synthétique : l'endpoint `/health` renvoie `synthetic_data: true` tant que c'est le cas.

**Critères de choix des 20 premiers plats** (à décider avec le/la diététicien(ne)) : les plus consommés ; au moins un plat composé en sauce ;
un plat avec poisson fumé ou salé ; un plat avec bouillon cube ; une soupe ; un plat frit ; un plat à unité locale (boule, louche) ; un plat sans féculent ; un petit-déjeuner ; une collation.
Commencer par les **ingrédients** (avec source et confiance), puis les plats sur recette : cela donne le sodium caché et les portions « gratuitement ».

## 6. Résumé des livrables de cette réponse

| Fichier | Rôle |
|---|---|
| `config/thresholds.json` (v0.2.0) | + `macros`, `hidden_sodium`, `config_version` |
| `docs/golden_boundaries.json` + `tools/golden_boundaries.py` | vecteurs de parité aux limites |
| `schemas/food_base.schema.json` + `docs/SCHEMA_BASE_ALIMENTS_v1.md` | schéma définitif |
| `src/monnutri/foodbase/` | validateur, chargeur, import CSV |
| `data/foodbase_sample.json`, `data/templates/*.csv` | exemple synthétique et modèles de tableurs |
| `src/monnutri/meal/composition.py` | rapport et règle du sodium caché |

## 7. Points qui restent à trancher par des humains

1. Valeurs de `macros`, du sodium caché (150 mg, 350 mg) et du registre.
2. Source(s) de la base d'aliments et identité du/de la diététicien(ne) relecteur(se).
3. Liste des 20 premiers plats, puis des 100.
4. Calibrage des unités locales par pesée.
5. Avertissement de suivi médical pour l'objectif de perte de poids.
