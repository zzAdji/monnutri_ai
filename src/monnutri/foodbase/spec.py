"""Constantes du schema de base d'aliments v1 (source unique, partagee par le validateur, le chargeur et l'import CSV)."""

SCHEMA_VERSION = "1.0"
NUTRIENT_KEYS = ["kcal", "carbs_g", "sugars_g", "fiber_g", "protein_g", "fat_g", "sat_fat_g", "sodium_mg"]
CATEGORIES = ["starch", "protein", "vegetable", "fat", "seasoning", "fruit", "drink", "dairy", "mixed_dish", "other"]
CONFIDENCE = ["measured", "table", "calculated", "estimated"]
SOURCE_TYPES = ["table", "lab", "label", "recipe_calc", "estimate", "synthetic"]
VALIDATION_STATUS = ["draft", "reviewed", "validated"]
ID_PATTERNS = {"source": r"^S\d+$", "food": r"^F\d{3,}$", "dish": r"^D\d{3,}$", "unit": r"^[a-z][a-z0-9_]*$"}
