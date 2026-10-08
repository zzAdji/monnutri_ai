# Base Cameroun v0.2 — rapport

**Fichier :** `data/foodbase_cm_v0.2.json` (schéma v1, `base_version: cm-0.2.0-draft`) · **Journal de couverture :** `data/ledger_cm_v0.2.csv` · **Générateur :** `tools/build_cameroon_base_v2.py` · **Tests :** 170 verts
**Statut :** base de travail. **Aucune ligne n'est validée** par un(e) diététicien(ne).

## 1. Ce qu'elle contient

| | v0.1 | v0.2 |
|---|---|---|
| Aliments et plats composés (pour 100 g) | 425 | **914** |
| Recettes avec portion réelle (guide ivoirien) | 41 | 41 |
| **Total d'entrées** | 466 | **955** |
| Sodium connu | aucun aliment (41 recettes seulement) | **408 aliments sur 914** + 41 recettes |
| Fibres connues | 309 | **786** |
| Glucides connus | 347 | **835** |

**L'objectif de plus de 1000 entrées n'est pas atteint : 955**, dont 6 boissons à documenter (sans composition). Ce qui manque : la table de composition d'Afrique de l'Ouest (FAO/INFOODS), à importer avec `foodbase/infoods_import`. Je ne vais pas gonfler le chiffre avec des entrées vides ou inventées.

Sources ajoutées dans cette étape :
- **S6 · Table du bassin du Congo** (`FCT_CBC_database.xlsx`, feuille `UserDB_Abbrev`) : **410 aliments**, avec sodium, fibres et minéraux. Les valeurs ne sont pas toutes camerounaises : l'origine de chaque ligne est dans `extras.biblio_id` (certaines viennent d'autres bases, par exemple américaine, kényane ou nigériane). Je n'ai pas vérifié ligne par ligne.
- **S7 · Kouebou et al. 2013** (article lu en entier, 13 pages) : **117 plats camerounais**, avec leurs ingrédients. Le tableau 2 a été extrait du PDF, puis croisé avec les extrêmes publiés dans le texte (énergie 12 à 403 kcal, eau 29,8 à 95,9 g, potassium maximal 502 mg pour le « Groundnut-pudding », sodium maximal de 78 mg pour les sauces et 150 mg pour les repas). **35 plats** ont une composition **calculée à partir de la base américaine USDA** (Sharma 2007), pas analysée : signalé `VALEUR_CALCULEE_USDA`. Les fibres sont tantôt totales, tantôt brutes selon la ligne : signalé.
- Les autres feuilles du classeur (introduction, composants) ont été lues ; seule la feuille abrégée est importée.

## 2. Zéro doublon, et tout est dedans

**Méthode :** deux enregistrements sont le **même aliment** s'ils ont les mêmes mots-clés **et** un état de cuisson compatible (« sans sel » et « avec sel » sont distincts, « mûr » et « non mûr » aussi ; « bouillie » est un plat, pas une cuisson).

| Décision | Nombre | Règle |
|---|---|---|
| Fusionnés dans une entrée existante | **44** (31 table du Congo, 6 Kouebou, 6 étude de 1984, 1 étude de 2021) | l'entrée la plus complète fournit les valeurs, l'autre est gardée dans `alternatives` ; l'identifiant déjà publié est conservé |
| Lignes en double dans une même source | **3** | lignes identiques de l'Atlas, retirées |
| Identifiants retirés | **10** | consignés dans `meta.id_aliases` (ancien → actuel) ; `GET /v1/foods/{ancien}` renvoie l'entrée actuelle |
| Noms rendus uniques | **51** | même aliment décrit par deux enregistrements distincts : le détail est ajouté entre parenthèses (nom local, nom scientifique, cuisson…) |
| Quasi-doublons à relire | **13** | **jamais fusionnés automatiquement** (ex. bœuf et porc « teneur moyenne en graisse » : noms proches, aliments différents) ; liste dans `docs/build_report_cm_v0.2.json` |

- Un nutriment inconnu d'une entrée peut être **complété** par l'autre source seulement si les énergies sont compatibles (écart de 25 % au plus) ; la provenance est notée (`nutrient_provenance`, drapeau `COMPLETE_PAR`). **14 entrées** ont des sources qui divergent (`SOURCES_DIVERGENTES`) : aucune valeur n'est empruntée dans ce cas.
- **Couverture prouvée par test :** chacun des 952 enregistrements sources (310 Atlas, 41 + 74 études de 2021 et 1984, 410 table du Congo, 117 Kouebou) apparaît dans le journal avec sa décision, et ses valeurs sont retrouvées dans l'entrée finale (valeur retenue ou `alternatives`). Aucun nom ni identifiant en double.

## 3. Plats reliés à leurs ingrédients

Champ `components` sur **192 entrées** (les 41 recettes du guide et 151 plats composés) : **1 201 liens**.

| Type de lien | Nombre | Sens |
|---|---|---|
| Relié à un aliment | 970 | `food_id` ; pour les recettes du guide, avec la **quantité crue** en grammes et l'aliment cru correspondant |
| Espèce non précisée (« poisson », « viande ») | 98 | `group` : liste de candidats, pas de choix arbitraire |
| Ingrédient générique ou sans composition (« épices », « légumes verts », egusi, attiéké) | 128 | `generic` : non relié, avec note |
| Non résolu | 5 | listé dans le rapport de construction |

- **Dans les deux sens :** `GET /v1/foods/{id}` renvoie `components` (plat → ingrédients) et `used_in` (ingrédient → plats).
- Les formes approchées (poudre de feuilles de baobab → feuilles de baobab) sont marquées `approx`.
- Les plats des études n'ont **pas de quantités** : les liens disent de quoi ils sont faits, pas en quelle proportion. Leur composition reste celle publiée.

## 4. Boissons naturelles

**32 boissons, dont 27 étiquetées `boisson_naturelle`** (dont 6 à documenter) : jus d'ananas, d'orange, de citron, de pamplemousse, de pomme, de canne à sucre, de fruit de la passion ; nectars de goyave et de mangue ; **eau de coco** ; **vin de palme frais** ; **bière de millet** et bière traditionnelle ; café, thé ; lait (catégorie produits laitiers). Les 5 autres (boisson gazeuse, bière blonde, vins rouge et blanc, whisky) sont des boissons mais pas « naturelles ».
- **Eau de boisson** : 0 kcal et 0 g de macronutriments par définition ; sodium noté 0 (varie selon l'eau).
- **6 boissons du pays sans composition dans mes sources**, créées pour pouvoir être saisies, **tous nutriments inconnus** (donc « non évalué » dans le feu F1) : bissap (jus d'hibiscus), jus de gingembre, jus de baobab, jus de tamarin, jus de corossol, infusion de citronnelle. Elles portent le drapeau `A_DOCUMENTER` : je n'invente pas leur composition.

## 5. Portions en mesures locales logiques

Chaque entrée (955 sur 955) a une liste de portions avec **une portion par défaut**.

| Catégorie | Unités proposées | Jamais |
|---|---|---|
| Huiles, beurres | cuillère à soupe (10 g), cuillère à café (5 g) | assiette, bol, verre, louche, boule |
| Sel, bouillon, épices | pincée, cuillère à café, cube | assiette, bol, verre… |
| Boissons | verre (250 ml), tasse, petite bouteille de 50 cl, bouteille de 33 ou 65 cl, verre à vin, dose de 4 cl | assiette, boule, morceau |
| Féculents cuits (fufu, couscous, pâte) | **boule**, assiette, cuillère à soupe | verre |
| Bouillies, soupes | **bol de 250 ml**, louche, verre | |
| Sauces | **louche de 250 ml**, bol | |
| Fruits | portion de 150 g : **1 orange, 1/8 de pastèque, 1/2 papaye, 1 petite banane douce, 2 mandarines, 1/4 d'ananas, 1/2 mangue** | assiette, louche |
| Feuilles | **poignée** (100 g de feuilles découpées), bol | verre, boule |
| Légumes | tomate moyenne (30 g), oignon moyen (30 g), gombo (17 g), carotte (100 g)… | verre, boule |
| Poissons, viandes | morceau de 100 g, poisson moyen entier (300 g) | verre, boule |

- **Base de chaque valeur, toujours affichée :** `sourced` (valeur du guide ivoirien : annexe 9 des fruits, équivalences des recettes, liste du matériel), `standard_measure` (mesure normalisée), ou `assumed` (**hypothèse de départ à confirmer par pesée**). Sur les 955 portions par défaut : **530 sourcées, 24 normalisées, 401 supposées**. Un test interdit qu'une valeur supposée porte une source.
- **Le validateur refuse** toute unité illogique pour la catégorie (« une assiette d'huile », « un verre de riz »). Ce garde-fou s'applique aussi aux futures entrées importées.
- **Limite honnête :** la louche (250 ml) et le verre (250 ml) viennent du matériel du guide (cuisine collective) ; une louche ménagère est plus petite. Les poids de « boule », « assiette » et « bol » sont des hypothèses : c'est exactement ce que la collecte avec pesée doit remplacer.

## 6. Autres corrections de données
- Faute de frappe de la source corrigée et signalée : « Huile de palm, rouge » → « Huile de palme, rouge » (`NOM_CORRIGE`).
- L'Atlas classait l'**eau de coco** avec les noix : reclassée en boisson.
- Sel de cuisine (39 340 mg de sodium pour 100 g, par la chimie) et sucre blanc (400 kcal) ajoutés comme corps purs `calculated`, pour que les recettes aient un ingrédient exact.
- Recettes du guide portant le même titre pour des patients différents : distinguées par `(guide : diabète, recette 17)`.

## 7. Ce qui reste inconnu
- **Sucres et graisses saturées : inconnus pour toute la base** (aucune source lue ne les publie). Le feu F1 reste « partiel » : la règle des nutriments inconnus s'applique.
- **Sodium inconnu pour 506 aliments sur 914** (principalement l'Atlas, les études de 1984 et de 2021).
- Aucune ligne n'est validée ; 401 portions par défaut sont supposées ; 6 boissons sont à documenter ; 13 quasi-doublons attendent une relecture.
