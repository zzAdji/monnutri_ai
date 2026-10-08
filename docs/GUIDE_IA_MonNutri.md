# MonNutri — Où tu en es, et ce que tu dois faire pour tes modèles d'IA

## 1. Ce que j'ai vu dans ton projet

- Une **app Flutter** propre (une centaine de fichiers Dart) : connexion par téléphone (Supabase), onboarding, base locale chiffrée, écran « Aujourd'hui », saisie manuelle d'un repas, recherche d'aliments.
- **Déjà porté en Dart** depuis ma référence Python : besoins, feu F1, alertes de santé, règles de santé, base d'aliments et recherche.
  J'ai comparé : ton `assets/config/thresholds.json` et ton `assets/data/foodbase.json` sont **identiques** à ceux de la référence (config 0.2.0). Vous êtes synchronisés.
- Les écrans **Scan, Plan et Progrès** sont encore des placeholders. L'app **n'appelle aucun serveur** pour l'instant.
- **Aucune ligne de Python** : c'est normal. Voir juste après.
- Je n'ai pas vu de dossier `test/` dans l'archive (le journal parle de 800 tests de parité) : sans doute exclu de l'archive ; garde-le dans ton dépôt.

## 2. Pourquoi il n'y a pas de Python dans l'app, et la carte à retenir

Flutter ne fait pas tourner Python. Le projet vit donc à **trois endroits**, qui ne se mélangent pas :

| Où | Langage | Ce qui y tourne | État |
|---|---|---|---|
| **Le téléphone** | Dart | Règles sûres, utilisables **sans internet** : besoins, feu F1, alertes, recherche, puis le moteur de recommandation | Fait pour besoins, F1, alertes, recherche. Reste à porter : recommandation, progression, hydratation |
| **Un serveur IA** | Python | Ce qui demande un gros modèle ou une **clé secrète** : scan photo, assistant, plus tard tes propres modèles | Code prêt dans `monnutri_ai`, **pas encore déployé ni relié à l'app** |
| **Ton PC (ou Colab)** | Python | Entraîner et évaluer **tes** modèles | Script prêt, **attend les photos** |

**Règle simple :** une règle de santé ou quelque chose qui doit marcher hors-ligne → Dart. Un gros modèle ou une clé API → serveur. Entraînement → ton PC.

## 3. Tes modèles : où chacun vit

| Modèle | Où | Quand |
|---|---|---|
| Score F1, besoins, alertes | Dart (fait) | maintenant |
| Recherche d'aliments | Dart (fait) | maintenant |
| **Reconnaissance du plat (photo)** | entraîné sur ton PC, servi par le serveur | d'abord une API de référence, puis ton modèle quand tu as les photos |
| Portions | serveur | règles d'abord, modèle appris plus tard |
| Recommandation de plats | règles en Dart, puis appris | règles à porter pour l'écran Plan |
| Questions sensibles + assistant | serveur | avant tout lancement de l'assistant |
| Voix, corrélations personnelles | serveur | après la v1 |

## 4. Ce que tu fais, dans l'ordre

### A. Cette semaine, toi (environ 1 heure)
1. **Sépare les projets.** Mets `monnutri_ai` dans son **propre dossier**, à côté du projet Flutter (par exemple `C:\projets\monnutri_ai`). **Pas à l'intérieur** de `monnutri`.
2. Installe Python 3.10 ou plus, puis dans ce dossier :
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   pip install -e .
   python -m pytest -q
   uvicorn monnutri.api.app:app --reload
   ```
   Tu dois voir **121 tests verts**. Ouvre ensuite `http://127.0.0.1:8000/docs` et essaie `/v1/foods/search` (tape « ris ») puis `/v1/meal/score`. C'est ton **laboratoire IA**.
3. Mets `monnutri_ai` sous **git, dans un dépôt séparé** de l'app.

### B. À demander à l'autre IA (après la base d'aliments, étape 4)
**Étape 5 : le scan.** Écran Scan (S08) relié à `POST /v1/scan` :
- caméra, compression de l'image (environ 1024 px), envoi en base64 ;
- affichage des éléments « à confirmer » dans l'écran de revue **déjà existant** ;
- si le serveur échoue ou si le téléphone est hors-ligne : **repli vers la saisie manuelle** ;
- le contrat de l'API est dans `docs/openapi.json` ; les identifiants (`F001`, `D001`…) sont **les mêmes** que ta base embarquée.

Ensuite : porter la recommandation (`reco/filters.py`, `reco/engine.py`) pour l'écran Plan, la progression pour l'écran Progrès, la question d'activité, et le consentement **par catégorie** (le journal d'avancement le signale déjà).

**À ne jamais faire :** mettre une clé API dans l'app. Ton `AppConfig` dit déjà « aucun secret en dur » : les clés des fournisseurs restent **sur le serveur**.

### C. Décisions qui sont les tiennes
1. **Fournisseur du modèle de vision et du LLM** pour la référence (clé API, coût maximal acceptable par scan). Inutile d'y répondre avant d'être prêt à tester le scan.
2. **Où héberger le serveur Python** : un petit serveur séparé (ni dans Flutter, ni dans Supabase, qui reste pour la connexion et les données). Le serveur devra **vérifier le jeton de connexion Supabase** : je l'écris quand ton projet Supabase existe.
3. **Un(e) diététicien(ne) relecteur(se)** : elle ou il valide les seuils (`thresholds.json`) et la base d'aliments. C'est ce qui bloque le plus de choses.

### D. Plus tard, avec de vraies données
Collecte de photos avec portions pesées → entraînement (`vision/train_classifier.py`, sur ton PC) → évaluation (`vision/eval_scan.py`) → mode ombre sur le serveur → remplacement de l'API de référence **seulement si ton modèle la bat** sur le jeu de test.

## 5. Qui fait quoi

| Qui | Quoi |
|---|---|
| **Moi (Claude)** | Python : référence, serveur, modèles, évaluation, contrat de l'API |
| **L'autre IA** | Flutter/Dart : écrans, portage des règles, appel du serveur |
| **Toi** | Décisions, données réelles, diététicien(ne), clés et hébergement |

**Source de vérité :** `config/thresholds.json` et la base d'aliments v1 (mêmes identifiants des deux côtés). Si l'un change, l'autre se resynchronise et on relance les vecteurs de parité.

## 6. Ce qui peut casser (à surveiller)

- **Identifiants différents** entre serveur et app : corrigé, l'API charge maintenant la même base v1 que l'app.
- **Base synthétique en production** : `/health` indique `synthetic_data: true` tant que les valeurs sont inventées.
- **Clé API dans l'app** : à interdire.
- **Dérive Dart/Python** : à chaque changement de `config_version`, régénérer les vecteurs de parité (`tools/golden_boundaries.py`) et relancer les tests Dart.

## 7. Pour comprendre le Python sans tout lire

Lis dans cet ordre : `README.md`, `src/monnutri/api/app.py` (les endpoints), `src/monnutri/scan/pipeline.py` (le scan), `src/monnutri/reco/engine.py` (la recommandation), puis un fichier de `tests/`. Les tests sont la meilleure documentation : ils montrent ce que chaque brique doit faire.
