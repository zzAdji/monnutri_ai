"""Validation d'une base d'aliments v1 : ERREURS (la base est refusee) et AVERTISSEMENTS (qualite, a revoir)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from .portions import check_portions
from .spec import CATEGORIES, CONFIDENCE, ID_PATTERNS, NUTRIENT_KEYS, SCHEMA_VERSION, SOURCE_TYPES, VALIDATION_STATUS


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _iso(x) -> bool:
    try:
        date.fromisoformat(x)
        return True
    except (TypeError, ValueError):
        return False


def _check_validation(v, where: str, r: Report) -> None:
    if not isinstance(v, dict) or v.get("status") not in VALIDATION_STATUS:
        r.errors.append(f"{where}: validation.status doit etre parmi {VALIDATION_STATUS}")
        return
    if v["status"] == "validated" and (not v.get("by") or not _iso(v.get("on"))):
        r.errors.append(f"{where}: statut 'validated' exige validation.by et validation.on (date ISO)")


def _check_prov(p, where: str, source_ids: set, r: Report) -> None:
    if not isinstance(p, dict):
        r.errors.append(f"{where}: provenance manquante")
        return
    if p.get("source_id") not in source_ids:
        r.errors.append(f"{where}: source_id inconnu ({p.get('source_id')!r})")
    if p.get("confidence") not in CONFIDENCE:
        r.errors.append(f"{where}: confidence doit etre parmi {CONFIDENCE}")


def _check_nutrients(n, where: str, r: Report) -> bool:
    if not isinstance(n, dict):
        r.errors.append(f"{where}: bloc de nutriments manquant")
        return False
    ok = True
    for k in NUTRIENT_KEYS:
        if not _num(n.get(k)) or n[k] < 0:
            r.errors.append(f"{where}: nutriment '{k}' manquant ou negatif")
            ok = False
    extra = set(n) - set(NUTRIENT_KEYS)
    if extra:
        r.errors.append(f"{where}: nutriments inconnus {sorted(extra)}")
    return ok


def _check_gaps(item: dict, where: str, r: Report) -> set:
    """nutrient_gaps : nutriments INCONNUS de la source. Leur valeur doit etre 0 (convention) ; jamais un zero invente."""
    gaps = item.get("nutrient_gaps") or []
    if not isinstance(gaps, list) or any(g not in NUTRIENT_KEYS for g in gaps):
        r.errors.append(f"{where}: nutrient_gaps doit etre une liste de nutriments parmi {NUTRIENT_KEYS}")
        return set()
    block = item.get("per_100g") or item.get("nutrients_per_portion") or {}
    for g in gaps:
        if block.get(g) not in (0, 0.0):
            r.errors.append(f"{where}: nutriment inconnu '{g}' doit valoir 0 (valeur {block.get(g)!r})")
    return set(gaps)


def _check_flags(item: dict, where: str, r: Report) -> None:
    for key in ("quality_flags",):
        v = item.get(key)
        if v is not None and (not isinstance(v, list) or any(not isinstance(x, str) for x in v)):
            r.errors.append(f"{where}: {key} doit etre une liste de textes")
    if item.get("extras") is not None and not isinstance(item["extras"], dict):
        r.errors.append(f"{where}: extras doit etre un objet")


def _quality(n: dict, where: str, r: Report, per: str, gaps: set = frozenset()) -> None:
    if not ({"kcal", "carbs_g", "protein_g", "fat_g"} & gaps):
        atwater = 4 * (n["carbs_g"] + n["protein_g"]) + 9 * n["fat_g"]
        if abs(n["kcal"] - atwater) > 0.25 * max(n["kcal"], atwater) + 15:
            r.warnings.append(f"{where}: kcal ({n['kcal']:.0f}) incoherent avec les macros (~{atwater:.0f}) {per}")
    if not ({"sugars_g", "carbs_g"} & gaps) and n["sugars_g"] > n["carbs_g"] + 0.01:
        r.warnings.append(f"{where}: sucres > glucides {per}")
    if not ({"sat_fat_g", "fat_g"} & gaps) and n["sat_fat_g"] > n["fat_g"] + 0.01:
        r.warnings.append(f"{where}: graisses saturees > lipides {per}")
    if "sodium_mg" not in gaps and n["sodium_mg"] > 40000:
        r.warnings.append(f"{where}: sodium {per} implausible ({n['sodium_mg']:.0f} mg)")


def _check_synonyms(syn, where: str, r: Report) -> None:
    for i, s in enumerate(syn or []):
        if not isinstance(s, dict) or not str(s.get("text", "")).strip():
            r.errors.append(f"{where}: synonymes[{i}] doit etre un objet {{text, lang?, region?}} non vide")


def _check_unit(u, where: str, source_ids: set, r: Report) -> None:
    import re as _re
    if not isinstance(u, dict) or not _re.match(ID_PATTERNS["unit"], str(u.get("id", ""))):
        r.errors.append(f"{where}: id d'unite invalide")
        return
    if not str(u.get("label_fr", "")).strip():
        r.errors.append(f"{where}: label_fr manquant")
    if not _num(u.get("grams")) or u["grams"] <= 0:
        r.errors.append(f"{where}: grams doit etre > 0")
    _check_prov({"source_id": u.get("source_id"), "confidence": u.get("confidence")}, where, source_ids, r)


def validate_base(base: dict, cfg: dict) -> Report:
    r = Report()
    if base.get("schema_version") != SCHEMA_VERSION:
        r.errors.append(f"schema_version doit valoir {SCHEMA_VERSION!r}")
    if not str(base.get("base_version", "")).strip():
        r.errors.append("base_version manquante (ex. '2026-10-05-draft1')")
    registry = set(cfg["hidden_sodium"]["registry"])

    sources = base.get("sources") or []
    source_ids: set[str] = set()
    for s in sources:
        sid = s.get("id", "")
        if not re.match(ID_PATTERNS["source"], str(sid)) or sid in source_ids:
            r.errors.append(f"source {sid!r}: id invalide ou duplique")
        source_ids.add(sid)
        if s.get("type") not in SOURCE_TYPES or not str(s.get("title", "")).strip():
            r.errors.append(f"source {sid!r}: type (parmi {SOURCE_TYPES}) et title requis")

    unit_ids: set[str] = set()
    for u in base.get("units") or []:
        _check_unit(u, f"unite {u.get('id')!r}", source_ids, r)
        if u.get("id") in unit_ids:
            r.errors.append(f"unite {u.get('id')!r}: id duplique")
        unit_ids.add(u.get("id"))

    foods = {}
    for f in base.get("foods") or []:
        fid = f.get("id", "")
        w = f"aliment {fid!r}"
        if not re.match(ID_PATTERNS["food"], str(fid)) or fid in foods:
            r.errors.append(f"{w}: id invalide ou duplique")
        foods[fid] = f
        if not str((f.get("names") or {}).get("fr", "")).strip():
            r.errors.append(f"{w}: names.fr requis")
        if f.get("category") not in CATEGORIES:
            r.errors.append(f"{w}: category doit etre parmi {CATEGORIES}")
        fgaps = _check_gaps(f, w, r)
        _check_flags(f, w, r)
        if _check_nutrients(f.get("per_100g"), w + " per_100g", r):
            _quality(f["per_100g"], w, r, "pour 100 g", fgaps)
        _check_prov(f.get("provenance"), w, source_ids, r)
        for k, p in (f.get("nutrient_provenance") or {}).items():
            if k not in NUTRIENT_KEYS:
                r.errors.append(f"{w}: nutrient_provenance.{k} inconnu")
            _check_prov(p, f"{w} nutrient_provenance.{k}", source_ids, r)
        bad = set(f.get("hidden_sodium_sources") or []) - registry
        if bad:
            r.errors.append(f"{w}: sources de sodium cache hors registre {sorted(bad)}")
        _check_synonyms(f.get("synonyms"), w, r)
        _check_validation(f.get("validation"), w, r)

    dish_ids: set[str] = set()
    for d in base.get("dishes") or []:
        did = d.get("id", "")
        w = f"plat {did!r}"
        if not re.match(ID_PATTERNS["dish"], str(did)) or did in dish_ids:
            r.errors.append(f"{w}: id invalide ou duplique")
        dish_ids.add(did)
        if not str((d.get("names") or {}).get("fr", "")).strip():
            r.errors.append(f"{w}: names.fr requis")
        ref = d.get("reference_portion_g")
        if not _num(ref) or ref <= 0:
            r.errors.append(f"{w}: reference_portion_g doit etre > 0")
        _check_flags(d, w, r)
        has_recipe, has_direct = "recipe" in d, "nutrients_per_portion" in d
        if has_recipe == has_direct:
            r.errors.append(f"{w}: fournir exactement un de 'recipe' ou 'nutrients_per_portion'")
        if has_recipe:
            total = 0.0
            for i, line in enumerate(d["recipe"] or []):
                if line.get("food_id") not in foods:
                    r.errors.append(f"{w}: recipe[{i}] aliment inconnu {line.get('food_id')!r}")
                if not _num(line.get("grams")) or line["grams"] <= 0:
                    r.errors.append(f"{w}: recipe[{i}] grams doit etre > 0")
                else:
                    total += line["grams"]
            if not d["recipe"]:
                r.errors.append(f"{w}: recipe vide")
            elif _num(ref) and ref > 0 and abs(total - ref) > 0.05 * ref:
                r.warnings.append(f"{w}: total de la recette ({total:.0f} g) differe de reference_portion_g ({ref:.0f} g)")
        if has_direct:
            dgaps = _check_gaps(d, w, r)
            if _check_nutrients(d["nutrients_per_portion"], w + " nutrients_per_portion", r):
                _quality(d["nutrients_per_portion"], w, r, "par portion", dgaps)
            _check_prov(d.get("provenance"), w, source_ids, r)
            bad = set(d.get("hidden_sodium_sources") or []) - registry
            if bad:
                r.errors.append(f"{w}: sources de sodium cache hors registre {sorted(bad)}")
        av = (d.get("availability") or {}).get("score")
        if not _num(av) or not 0 <= av <= 1:
            r.errors.append(f"{w}: availability.score doit etre entre 0 et 1")
        if not isinstance(d.get("water_rich"), bool):
            r.errors.append(f"{w}: water_rich doit etre un booleen")
        if not isinstance(d.get("prep_minutes"), int) or d["prep_minutes"] < 0:
            r.errors.append(f"{w}: prep_minutes doit etre un entier >= 0")
        for u in d.get("dish_units") or []:
            _check_unit(u, f"{w} dish_units", source_ids, r)
        _check_synonyms(d.get("synonyms"), w, r)
        _check_validation(d.get("validation"), w, r)
    for d in base.get("dishes") or []:
        if d.get("variant_of") and d["variant_of"] not in dish_ids:
            r.errors.append(f"plat {d.get('id')!r}: variant_of inconnu {d['variant_of']!r}")

    all_ids = {x["id"] for x in (base.get("foods") or []) + (base.get("dishes") or []) if x.get("id")}
    food_ids = {x["id"] for x in (base.get("foods") or [])}
    no_portion = 0
    for x in (base.get("foods") or []) + (base.get("dishes") or []):
        if "portions" in x:
            for e in check_portions(x):
                r.errors.append(f"{x['id']}: portion : {e}")
        else:
            no_portion += 1
        for c in x.get("components") or []:
            fid = c.get("food_id")
            if fid is not None and fid not in food_ids:
                r.errors.append(f"{x['id']}: composant vers un aliment inconnu {fid!r}")
            if fid is None and not c.get("text"):
                r.errors.append(f"{x['id']}: composant sans texte ni aliment")
    for old, new in ((base.get("meta") or {}).get("id_aliases") or {}).items():
        if new not in all_ids:
            r.errors.append(f"id_aliases: {old} pointe vers un identifiant inconnu {new}")
        if old in all_ids:
            r.errors.append(f"id_aliases: {old} est encore present dans la base (doit etre retire)")
    names = [" ".join(((x.get("names") or {}).get("fr") or "").lower().replace("’", "'").split()) for x in (base.get("foods") or []) + (base.get("dishes") or [])]
    dup_names = {n for n in names if names.count(n) > 1}
    if dup_names:
        r.errors.append(f"noms en double : {sorted(dup_names)[:5]}")
    if no_portion:
        r.warnings.append(f"NO_PORTION: {no_portion} element(s) sans portion en mesure locale")
    n_gaps = sum(1 for x in (base.get("foods") or []) + (base.get("dishes") or []) if x.get("nutrient_gaps"))
    if n_gaps:
        r.warnings.append(f"GAPS: {n_gaps} element(s) avec des nutriments INCONNUS (sodium, sucres... absents de la source) : F1 partiel ou non evalue")
    flagged = [x["id"] for x in (base.get("foods") or []) + (base.get("dishes") or []) if x.get("quality_flags")]
    if flagged:
        r.warnings.append(f"QUALITY_FLAGS: {len(flagged)} element(s) avec un signalement de fiabilite de la source")
    synthetic = [x["id"] for x in (base.get("foods") or []) + (base.get("dishes") or []) if x.get("synthetic")]
    if synthetic:
        r.warnings.append(f"SYNTHETIC: {len(synthetic)} element(s) synthetiques (valeurs inventees) - pas de production")
    not_validated = [x["id"] for x in (base.get("foods") or []) + (base.get("dishes") or [])
                     if (x.get("validation") or {}).get("status") != "validated"]
    if not_validated:
        r.warnings.append(f"NOT_VALIDATED: {len(not_validated)} element(s) non valides par un(e) dieteticien(ne)")
    return r
