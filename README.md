# MonNutri - modeles et moteurs d'IA (reference Python)

Implementation de reference des briques decrites dans `Moteur de recommandation v1`, `Protocole d'evaluation du scan v1`
et `Plan de creation des modeles v1`. **Tout ce qui ne depend pas de la vraie base de donnees est code et teste.**

## Lancer

```bash
python -m venv .venv                      # Windows : .venv\Scripts\activate   |  Mac/Linux : source .venv/bin/activate
pip install -r requirements.txt
pip install -e .                          # rend le package `monnutri` importable partout
python -m pytest -q                       # 170 tests
python -m monnutri.demo                   # exemple de recommandation
uvicorn monnutri.api.app:app --reload     # API : http://127.0.0.1:8000/docs
```
Le contrat de l'API (pour l'app et l'autre IA) est dans `docs/openapi.json`.

## Contenu

| Module | Role | Etat |
|---|---|---|
| `scoring/needs.py` | Mifflin-St Jeor, facteur d'activite qui vieillit, plancher calorique | teste |
| `scoring/glyco_tension.py` | Score F1 (feu tricolore + raisons) et sodium cache | teste |
| `safety/health_alerts.py` | Alertes glycemie / tension, conversions d'unites | teste |
| `safety/sensitive_questions.py` + `train_sensitive_classifier.py` | Questions traitement / dose (regles FR/EN + classifieur appris par OU logique) | teste (petit jeu de depart) |
| `reco/` | Filtres durs, score transparent, diversite, hydratation conditionnelle, progression, question d'activite, explications FR/EN | teste (dont 500 profils fictifs) |
| `reco/bandit.py` | Apprentissage v1.5 des preferences (Thompson), applique apres les filtres durs | teste en simulation |
| `meal/` | Repas -> nutriments -> feu F1 ; F2 "mon plat en mieux" (un petit pas, verifie par recalcul) | teste |
| `search/food_search.py` | Recherche d'aliments tolerante (fautes, accents, synonymes) | teste |
| `scan/` | Prompts des strategies A/B/C/D, lecture robuste de la sortie du modele, pipeline avec repli manuel, **mode ombre** | teste avec faux backends |
| `vision/eval_scan.py` | Metriques du protocole d'evaluation + seuil "a confirmer" | teste |
| `vision/train_classifier.py` | Affinage d'un classifieur de plats (MobileNetV3) | **NON EXECUTE** : a lancer sur ta machine avec de vraies photos |
| `assistant/` | Urgence -> redirection traitement -> reponse ancree dans une base validee -> controle de sortie | teste avec faux LLM |
| `insights/correlations.py` | F6 (v1.5) : motifs personnels prudents (bootstrap, taille minimale) | teste sur donnees simulees |
| `voice/dictation.py` | F7 (v1.5) : repas dicte -> elements + grammes | teste |
| `foodbase/` | **Schema v1 de la base d'aliments** : validateur, chargeur (recettes -> nutriments, sodium cache derive), import CSV avec erreurs par ligne | teste |
| `meal/composition.py` | Rapport et regle du sodium cache (`significant_tags`) | teste |
| `foodbase/derive.py`, `sources/`, `tools/build_cameroon_base.py` | **Base Cameroun v0.1** : 466 entrees tirees de 4 documents (Atlas, guide de recettes ivoirien, Kombou 1984, Nyangono 2021), nutriments inconnus declares, valeurs derivees tracees | teste |
| `foodbase/infoods_import.py` | Import d'une table INFOODS (WAFCT, bassin du Congo) exportee en CSV : chemin vers 1000+ entrees avec sodium | teste |
| `scoring/glyco_tension.evaluate_meal` | Feu F1 avec nutriments INCONNUS : complete / partial / not_evaluated, jamais de faux vert | teste |
| `tools/calibrate_f1.py` | Compare les seuils F1 aux recettes cliniques du guide | execute |
| `tools/golden_boundaries.py` | Vecteurs de parite aux limites pour tester un port (Dart) | teste |
| `api/app.py` | Service FastAPI : scan, score de repas, recommandation, alertes, assistant, dictee, recherche | teste |

## A lire avant de s'en servir

1. **Base d'aliments** : schema dans `schemas/food_base.schema.json` et `docs/SCHEMA_BASE_ALIMENTS_v1.md` ; modeles de tableurs dans `data/templates/` ; exemple `data/foodbase_sample.json`.
2. **Donnees synthetiques** : `data/foodbase_sample.json`, `sample_dishes.json`, `sample_foods.json`, `portion_units.json`, `knowledge_seed.json` contiennent des valeurs **inventees** pour tester le code. Remplacer par la base validee (source, date, confiance). L'endpoint `/health` indique `synthetic_data: true` tant que c'est le cas.
3. **Seuils provisoires** : `config/thresholds.json` (F1, plancher calorique, deficit max, alertes) est a valider par un(e) dieteticien(ne) et le conseil medical. Aucune valeur de sante n'est codee en dur.
4. **Assistant** : sans passage `validated_by` renseigne, la base de connaissances est vide et l'assistant ne repond a rien d'invente (il reste sur urgence / redirection / "pas d'information"). Les textes d'urgence et de redirection (`assistant/messages.py`) et `emergency_text` sont a faire relire et a adapter au pays.
5. **Backends** : aucun fournisseur de vision ou de LLM n'est branche. Il suffit d'implementer `VisionBackend.analyze(image, prompt)` et `LLM.generate(system, user)` puis de les passer a `create_app(backend=..., llm=...)`.
6. **Classifieur de questions sensibles** : les 50 phrases de `data/sensitive_seed.csv` servent seulement a verifier que la chaine tourne. Les regles sur-redirigent volontairement.
7. **Unites de portion** (`portion_units.json`) : a calibrer en pesant de vrais plats.
8. Le moteur est deterministe et sans reseau : il peut etre porte dans l'app (Flutter/Dart) pour le plan hors-ligne ; les tests servent de contrat.

## Ce qui ne peut pas etre fait sans les vraies donnees

Entrainer et evaluer le modele de reconnaissance de plats (M1), les portions apprises (M3), fixer les poids du score et les seuils de sante, mesurer le rappel reel du classifieur de questions sensibles, calibrer le seuil "a confirmer".

## Config

`config/thresholds.json` porte `config_version` (actuellement 0.2.0) : un port (Dart) doit verifier qu'il utilise la meme version et regenerer ses vecteurs de parite quand elle change.

## Base Cameroun v0.1 (a lire en premier)

`data/foodbase_cm_v0.1.json` : 310 aliments (Atlas) + 41 plats (Nyangono 2021) + 74 plats (Kombou 1984) + 41 recettes (guide ivoirien). **Aucune ligne n'est validee.**
Les nutriments absents des sources (sodium, sucres, graisses saturees...) sont dans `nutrient_gaps` et valent 0 = INCONNU. Voir `docs/RAPPORT_SOURCES_ET_DONNEES_cm_v0.1.md`
(lecture des sources, anomalies, feuille de route) et `docs/REPONSE_EQUIPE_IA_etape4.md` (regle a porter dans l'app avant de charger cette base).
Regenerer : `PYTHONPATH=src python tools/build_cameroon_base.py`.

## Base Cameroun v0.2 (version courante)

`data/foodbase_cm_v0.2.json` : **914 aliments et plats composés + 41 recettes = 955 entrees**, sans doublon, avec plats relies a leurs ingredients (`components`),
portions en mesures locales logiques (`portions`), boissons naturelles du pays. Sources : Atlas, guide de recettes ivoirien, Kombou 1984, Nyangono 2021,
**table du bassin du Congo (410 aliments, avec sodium)** et **Kouebou 2013 (117 plats)**. Aucune ligne n'est validee.
Voir `docs/RAPPORT_BASE_cm_v0.2.md` et `docs/REPONSE_EQUIPE_IA_etape5.md`. Regenerer : `PYTHONPATH=src python tools/build_cameroon_base_v2.py`.
La table du Congo est lue en flux depuis le .xlsx (90 Mo) : `python tools/extract_cbc_xlsx.py FCT_CBC_database.xlsx data/sources/cbc_foods.json`.
