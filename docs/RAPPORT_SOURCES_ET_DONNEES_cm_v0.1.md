# Base Cameroun v0.1 — fiche de lecture des sources et rapport de données

**Fichier produit :** `data/foodbase_cm_v0.1.json` (schéma v1, `base_version: cm-0.1.0-draft`) · **Générateur :** `tools/build_cameroon_base.py` ·
**Statut :** base de travail. **Aucune ligne n'est validée** par un(e) diététicien(ne).

## 1. Lecture des quatre documents

Les quatre documents ont été lus **en entier** : texte de chaque page extrait et relu, tableaux des deux articles vérifiés sur l'image de la page pour les cellules ambiguës.

| Document | Pages lues | Contenu utile | Limites |
|---|---|---|---|
| **S1 · Atlas** (`Atlas-Design-FR-17-avril-2021`) | 228 / 228 | **310 fiches** (12 parties : céréales, racines et tubercules, légumineuses, légumes, fruits, noix et graines, viandes et œufs, poissons, laits, huiles, boissons, produits sucrés). Valeurs **pour 100 g** : glucides, lipides, protéines, fibres, énergie. Aliments simples et plats cuisinés (ndolé, koki, eru, sauces…). | **Pas de sodium, sucres ni graisses saturées.** 7 fiches avec plage (ex. 50-75 g), 2 « traces », 1 sans fibres, 4 énergies incohérentes. Pas de portions en grammes. |
| **S2 · Guide de recettes** (`CdI-Adulte-Recipe-Book-Jul2017`, Côte d'Ivoire) | 136 / 136 | **41 recettes** (8 obésité, 12 diabète, 8 hypertension, 13 VIH) avec **quantités d'ingrédients, portions réelles et SODIUM**, énergie, glucides, lipides, protéines, minéraux, vitamines. Repères cliniques : sodium 2 à 3 g/jour, déficit énergétique, planchers caloriques, répartition des repas, activité physique. | **Côte d'Ivoire** (pas le Cameroun). Pas de sucres, fibres ni graisses saturées. Valeurs **calculées** par les auteurs et **incluant une portion de fruit**. |
| **S3 · Kombou & Joseph 1984** (`20456.pdf`, 14 pages) | 14 / 14 | **74 plats et sauces de Yaoundé** : matière sèche, protéines, cendres, P, Ca, Mg, Fe. Apports journaliers moyens (enfants de 6 à 10 ans), 7 menus équilibrés. | **Par matière sèche.** Ni lipides, glucides, sodium ni énergie. Apports mesurés chez des **enfants** : inutilisables comme portions d'adulte. |
| **S4 · Nyangono et al. 2021** (`articlefed8.pdf`, 7 pages) | 7 / 7 | **41 plats de 6 communautés** (Bamougoum, Dschang, Bafia, Eton, Mbo, Haoussa) avec **liste d'ingrédients** et noms locaux ; matière sèche, cendres, protéines, lipides, humidité. | Valeurs par matière sèche, **plusieurs valeurs invraisemblables** (voir section 3). Pas de glucides ni sodium. |

## 2. Ce qui est dans la base

| Contenu | Nombre | Source | Unité | Ce qui est connu |
|---|---|---|---|---|
| Aliments et plats de l'Atlas | 310 | S1 | 100 g | glucides, lipides, protéines, fibres, énergie |
| Plats de Yaoundé (étude 2021) | 41 | S4 + calculs S5 | 100 g frais | protéines, lipides **mesurés** ; glucides et énergie **calculés** (37 sur 41) |
| Plats et sauces de Yaoundé (étude 1984) | 74 | S3 | 100 g frais | protéines + minéraux (Ca, Fe, Mg, P) |
| Recettes du guide ivoirien | 41 | S2 | portion | énergie, glucides, lipides, protéines, **sodium**, minéraux |
| **Total** | **466 entrées** | | | |

**Objectif de plus de 1000 : non atteint, et ce n'est pas faisable avec ces quatre sources seules** (466 entrées, dont beaucoup sans sodium). La section 5 donne le chemin.

### Règles de traitement (aucune valeur inventée)
1. **Nutriment absent de la source = INCONNU**, déclaré dans `nutrient_gaps` (valeur 0 par convention). Jamais un zéro « inventé ».
2. **Valeurs dérivées signalées `calculated`** : matière sèche → frais, glucides « par différence » (100 − eau − protéines − lipides − cendres), énergie d'Atwater 4/9/4.
3. **Incohérence = refus** : si eau + protéines + lipides + cendres dépasse 100 g/100 g, les glucides ne sont pas calculés (4 plats de Bafia).
4. **Plages** (ex. glucides 50-75 g) : côté prudent pour la santé (glucides : borne haute ; fibres : borne basse ; énergie : milieu).
5. **Aucune correction silencieuse** : les anomalies de la source sont conservées et signalées dans `quality_flags`.

## 3. Anomalies trouvées dans les sources (signalées dans la base)

| Signalement | Nb | Détail |
|---|---|---|
| `PROTEINES_FAIBLES` | 19 | Plats de l'étude 2021 pour lesquels la protéine publiée est de 0 à 2 g/100 g frais alors qu'ils contiennent du bœuf, du poisson, de l'arachide ou du pois bambara (tous les plats haoussa, tous les koki de Mbo). **À confirmer avant tout usage.** |
| `KCAL_INCOHERENT` | 9 | Énergie publiée très éloignée de 4/9/4 : 4 fiches de l'Atlas ; recettes 18, 19, 26, 32 et 38 du guide (ex. recette 19 : 643 kcal publiées, 905 calculées). |
| `SODIUM_SOUS_LE_SEL` | 3 | Recettes 5, 7 et 13 du guide : sodium publié de 125 à 149 mg alors que 2 g de sel iodé apportent à eux seuls environ 786 mg. |
| `SOP_OVER_100` | 4 | Plats de Bafia (cacao, melon, palmier, chenilles) : la somme des constituants dépasse 100 g. Glucides non calculés. |
| `MOISTURE_MISMATCH` | 2 | Humidité publiée ≠ 100 − matière sèche (feuilles de melon d'Eton : 99,61 % d'humidité pour 6,39 % de matière sèche). |
| `SOURCE` / `EXCLU` | 5 | Kombou : protéines illisibles pour l'« akwan » (5,1 ou 5,7) ; sauce d'arachide au poulet avec **cendres à 21,1 %** (inversion probable avec les protéines, ligne exclue) ; fer manquant pour le ndolé ; sauce « nkui » aux cendres à 48,7 %. |
| `PLAGE` / `VALEUR_TRACES` | 10 | Plages et « traces » de l'Atlas, traitées comme décrit plus haut. |

Autre écart de transcription : la discussion de Kombou donne Mg = 80,2 pour le « kpem » alors que le tableau donne 80,1 (valeur du tableau retenue).

## 4. Ce que ces données changent pour les règles et les modèles

### 4.1 Nutriments inconnus : un nouveau comportement obligatoire
Aucune source ne publie les sucres ni les graisses saturées, et seul le guide publie le sodium. **Sans règle explicite, ces valeurs à 0 produiraient de faux verts.** Règle ajoutée (`scoring/glyco_tension.evaluate_meal`) :

- **complete** : tous les nutriments utiles au profil sont connus, feu F1 normal ;
- **partial** : des nutriments non décisifs manquent (sucres, fibres, graisses saturées) ; le feu est affiché avec la liste des règles non évaluées ;
- **not_evaluated** : un nutriment **décisif** manque (glucides pour la glycémie, **sodium pour la tension**) ; **aucun feu**. **Exception : un rouge reste affirmé**, car un nutriment inconnu compté à 0 ne peut qu'aggraver le résultat ;
- le moteur de recommandation **ne propose jamais** un plat « non évalué ».

Conséquence directe : **avec cette base, un repas fait d'aliments de l'Atlas n'a pas de feu pour un profil hypertension** (pas de sodium). Pour que le feu F1 redevienne complet, il faut du sodium par aliment (section 5).

### 4.2 Calibration des seuils F1 (`tools/calibrate_f1.py`)
Les 41 recettes du guide, conçues pour des patients, passées dans les seuils provisoires :

| Groupe du guide | Glucides par repas (min / méd. / max) | Part de l'énergie | Feu F1 « diabète » | Feu F1 « hypertension » |
|---|---|---|---|---|
| Diabète (12) | 63 / 108 / 137 g | 38 / 61 / 75 % | **8 rouges**, 4 oranges, 0 vert | 3 rouges, 8 oranges, 1 vert |
| Obésité (8) | 68 / 78 / 106 g | 39 / 49 / 67 % | 2 rouges, 6 oranges | 1 rouge, 5 oranges, 2 verts |
| Hypertension (8) | 66 / 77 / 138 g | 39 / 42 / 74 % | 1 rouge, 7 oranges | **8 verts sur 8** (sodium 285 à 685 mg) |
| VIH (13) | 60 / 109 / 242 g | 30 / 54 / 72 % | 10 rouges, 3 oranges | 6 rouges, 6 oranges, 1 vert |

- **Sodium** : les seuils (700 / 1000 mg par repas) sont **cohérents** avec le guide : ses 8 recettes pour l'hypertension sont toutes vertes.
- **Glucides** : les seuils absolus (60 / 90 g par repas) sont **incompatibles** avec le guide : **aucune des 12 recettes pour diabétiques n'est verte**. Les glucides y représentent 61 % de l'énergie en médiane. Proposition à soumettre au/à la diététicien(ne) : exprimer le seuil en **part de l'énergie du repas** (et non en grammes), puis le recaler. **Aucun seuil n'a été modifié.**

### 4.3 Autres repères du guide (à confronter à la configuration)
Le guide cite un sodium de 2 à 3 g/jour (configuration : 2000 mg, plus strict), un déficit de l'ordre de 600 kcal/jour pour l'obésité (configuration : plafond 500, plus prudent), un plancher de 1200 à 1400 kcal/jour, et une répartition des repas (petit-déjeuner 20-25 %, déjeuner 40-45 %, dîner 30-35 %) différente de la configuration (25 / 35 / 30 / 10 %). Ces différences sont **à trancher**, la configuration est inchangée sauf deux clés de registre (`natron`, `crustaces_secs`, `config_version` 0.3.0).

### 4.4 Autres éléments utiles
- **Sodium caché** : les sources citent le bouillon (cubes « Maggi »), le sel, les poissons secs ou fumés, les crevettes séchées et le **natron (potasse)**. Deux clés ajoutées au registre : `natron`, `crustaces_secs`.
- **Portions** : le guide fournit des portions réelles (recette complète), l'Atlas aucune, les enfants de Kombou ne sont pas transposables. Les unités locales (louche, boule…) restent à peser.

## 5. Comment atteindre plus de 1000 entrées, avec du sodium

| Étape | Source | Apport | Statut |
|---|---|---|---|
| 1 | Table de composition d'Afrique de l'Ouest (FAO/INFOODS, 2019) | environ 1000 aliments traditionnels, **avec le sodium** (identifiant NA) | à télécharger par l'équipe |
| 2 | Table de composition des pays du bassin du Congo (CIFOR, université de Yaoundé 1, IRAD) | première table pour le Cameroun et ses voisins, plats composés inclus | à télécharger par l'équipe |
| 3 | Kouebou et al. 2013, *Food Chemistry* 140:483-494 | revue de **117 plats camerounais** : énergie, glucides, protéines, lipides, fibres, cendres, minéraux dont le **sodium** | à lire en entier puis transcrire |
| 4 | Article PMC5011377 : composition de plats traditionnels de Yaoundé | proximaux, minéraux, acides aminés, vitamine A | à lire en entier puis transcrire |
| 5 | Recettes décomposées en ingrédients (avec quantités) | plats « calculés » depuis les ingrédients de l'Atlas + sodium des tables ci-dessus | travail avec le/la diététicien(ne) |

**Outil prêt :** `monnutri.foodbase.infoods_import` importe une table INFOODS exportée en CSV (identifiants ENERC, WATER, PROTCNT, FAT, CHOAVLDF, FIBTG, NA…), gère les `[valeurs estimées]`, `tr`, `<x` et déclare tout nutriment absent comme **inconnu**. Je n'ai pas pu télécharger ces fichiers (accès réseau restreint) : ils sont à déposer dans le dépôt, puis importés avec ce script.
**Doublons :** un même aliment apparaîtra dans plusieurs sources. La fusion (garder la source la plus complète, conserver les autres comme références) est à faire avec le/la diététicien(ne).

## 6. Limites à connaître
- Le guide de recettes vient de **Côte d'Ivoire** : ses recettes inspirent mais ne sont pas des plats camerounais.
- Les 74 plats de 1984 n'ont **aucun glucide connu** : ils ne seront jamais évalués par le feu F1 (utiles pour les protéines et minéraux).
- Les 19 plats de 2021 à protéines suspectes ne doivent pas être affichés comme fiables.
- Aucune ligne n'est validée. Statut `draft` partout.
