"""Fusion des doublons : même aliment (mêmes mots-clés) ET même état de cuisson, venant de sources différentes.

Règles :
- Un seul enregistrement par aliment : l'identifiant déjà publié est CONSERVÉ (stabilité) ; les autres sources sont tracées dans `merged_from`.
- Les valeurs retenues viennent de l'enregistrement le plus COMPLET (le moins de nutriments inconnus) ; l'autre est gardé dans `alternatives`.
- Un nutriment inconnu du retenu peut être complété par l'autre SEULEMENT si l'énergie des deux est compatible (écart <= 25 %) ; la provenance est notée.
- Deux enregistrements de la MÊME source ne sont fusionnés que s'ils sont identiques (ligne en double) ; sinon ils restent distincts et leurs noms sont désambiguïsés.
- Les quasi-doublons (noms proches mais pas identiques) ne sont PAS fusionnés : ils sont listés pour relecture humaine.
"""
from __future__ import annotations

from copy import deepcopy

from .names import fold, similarity, split_state

PRIORITY = {"CBC": 0, "KOU": 1, "ATLAS": 2, "NYA": 3, "KOM": 4}
KEYS = ("kcal", "carbs_g", "fiber_g", "protein_g", "fat_g", "sodium_mg")


def completeness(e: dict) -> int:
    return 8 - len(e["nutrient_gaps"])


def compat_states(a: str, b: str) -> bool:
    return a == b or "unspecified" in (a, b)


def same_values(a: dict, b: dict) -> bool:
    return all(abs(a["per_100g"][k] - b["per_100g"][k]) < 1e-9 for k in KEYS) and a["nutrient_gaps"] == b["nutrient_gaps"]


def kcal_ratio(a: dict, b: dict) -> float | None:
    ka, kb = a["per_100g"]["kcal"], b["per_100g"]["kcal"]
    if "kcal" in a["nutrient_gaps"] or "kcal" in b["nutrient_gaps"] or max(ka, kb) == 0:
        return None
    return abs(ka - kb) / max(ka, kb)


def snapshot(e: dict) -> dict:
    return {"source": e["_src"], "key": e["_key"], "name": e["names"]["fr"], "source_id": e["provenance"]["source_id"], "per_100g": dict(e["per_100g"]),
            "nutrient_gaps": list(e["nutrient_gaps"]), "confidence": e["provenance"]["confidence"], "quality_flags": list(e["quality_flags"])}


def merge_into(target: dict, other: dict, ledger: list[dict]) -> None:
    """Fusionne `other` dans `target` (l'identifiant et le nom de `target` sont conservés)."""
    ratio = kcal_ratio(target, other)
    compatible = ratio is None or ratio <= 0.25
    target.setdefault("merged_from", []).append({"source": other["_src"], "key": other["_key"], "name": other["names"]["fr"]})
    # le plus complet devient la référence des valeurs
    if (completeness(other), -PRIORITY[other["_src"]]) > (completeness(target), -PRIORITY[target["_src"]]):
        old = snapshot(target)
        for k in ("per_100g", "nutrient_gaps", "provenance", "quality_flags"):
            target[k] = deepcopy(other[k])
        target["_src"], target["_key"] = other["_src"], other["_key"]
        target.setdefault("alternatives", []).append(old)
        target["quality_flags"] = list(target["quality_flags"])
        other_snapshot_added = False
        src_for_fill = old
        # compléter par l'ancien retenu les nutriments encore inconnus (si compatible)
        gaps_now = set(target["nutrient_gaps"])
        if compatible:
            for g in sorted(gaps_now & (set(KEYS) | {"sugars_g", "sat_fat_g"})):
                if g not in old["nutrient_gaps"]:
                    target["per_100g"][g] = old["per_100g"][g]
                    target["nutrient_gaps"].remove(g)
                    target.setdefault("nutrient_provenance", {})[g] = {"source_id": old["source_id"], "confidence": "table"}
                    target["quality_flags"].append(f"COMPLETE_PAR: {g} repris de {old['source']} ({old['name']})")
        # les infos annexes de l'ancien (extras) sont conservées côté fusion
        target.setdefault("extras", {}).setdefault("merged_extras", {})[old["source"]] = {k: v for k, v in (target.get("extras") or {}).items() if k != "merged_extras"}
        for k, v in other.get("extras", {}).items():
            target["extras"][k] = v
    else:
        target.setdefault("alternatives", []).append(snapshot(other))
        gaps_now = set(target["nutrient_gaps"])
        if compatible:
            for g in sorted(gaps_now):
                if g not in other["nutrient_gaps"]:
                    target["per_100g"][g] = other["per_100g"][g]
                    target["nutrient_gaps"].remove(g)
                    target.setdefault("nutrient_provenance", {})[g] = {"source_id": other["provenance"]["source_id"], "confidence": "table"}
                    target["quality_flags"].append(f"COMPLETE_PAR: {g} repris de {other['_src']} ({other['names']['fr']})")
        target.setdefault("extras", {}).setdefault("merged_extras", {})[other["_src"]] = other.get("extras", {})
    if ratio is not None and ratio > 0.25:
        target["quality_flags"].append(f"SOURCES_DIVERGENTES: énergie {ratio * 100:.0f} % d'écart entre {target.get('alternatives', [{}])[-1].get('source', '?')} et la valeur retenue")
    # synonymes et noms
    seen = {fold(s["text"]) for s in target["synonyms"]} | {fold(target["names"]["fr"])}
    for s in other.get("synonyms", []) + ([{"text": other["names"]["fr"], "lang": "fr"}] if fold(other["names"]["fr"]) not in seen else []):
        if fold(s["text"]) not in seen:
            target["synonyms"].append(s); seen.add(fold(s["text"]))
    if other["names"].get("en") and not target["names"].get("en"):
        target["names"]["en"] = other["names"]["en"]
    target["hidden_sodium_sources"] = sorted(set(target["hidden_sodium_sources"]) | set(other["hidden_sodium_sources"]))
    if target["category"] in ("other", "mixed_dish") and other["category"] not in ("other",) and target["category"] == "other":
        target["category"] = other["category"]
    ledger.append({"source": other["_src"], "key": other["_key"], "name": other["names"]["fr"], "decision": "merged", "into": target})


def dedup(existing: list[dict], incoming: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Passe UNIQUE sur toutes les entrées (existantes puis entrantes). Le premier enregistrement rencontré pour un aliment garde son identifiant ;
    les suivants y sont fusionnés (leur ancien identifiant est consigné dans le journal : `retired_id`).
    -> (entrées finales, journal de couverture, [])"""
    pool: list[dict] = []
    index: dict[frozenset, list[dict]] = {}
    ledger: list[dict] = []
    for e in list(existing) + list(incoming):
        core, st = split_state(e["names"]["fr"], e.get("_cooking"))
        e["_core"], e["_state"] = core, st
        target = None
        for c in index.get(core, []):
            if not compat_states(c["_state"], st):
                continue
            if c["_src"] == e["_src"] and not same_values(c, e):
                continue                            # même source, valeurs différentes : deux enregistrements distincts
            target = c
            break
        if target is not None:
            if target["_src"] == e["_src"]:
                ledger.append({"source": e["_src"], "key": e["_key"], "name": e["names"]["fr"], "decision": "duplicate_row", "into": target, "retired_id": e.get("id")})
                target.setdefault("merged_from", []).append({"source": e["_src"], "key": e["_key"], "name": e["names"]["fr"], "note": "ligne en double"})
            else:
                merge_into(target, e, ledger)
                ledger[-1]["retired_id"] = e.get("id")
            continue
        pool.append(e)
        index.setdefault(core, []).append(e)
        ledger.append({"source": e["_src"], "key": e["_key"], "name": e["names"]["fr"], "decision": "kept" if e.get("id") else "new", "into": e})
    return pool, ledger, []


def disambiguate(entries: list[dict]) -> list[dict]:
    """Rend uniques les noms ET les aliments « mêmes mots-clés + états compatibles » : ajoute entre parenthèses l'élément distinctif
    (nom local, nom scientifique, description anglaise, cuisson, étude), puis la clé source en dernier recours."""
    changes = []
    to_rename: set[int] = set()
    by_core: dict[frozenset, list[dict]] = {}
    by_name: dict[str, list[dict]] = {}
    for e in entries:
        core, st = split_state(e["names"]["fr"], e.get("_cooking"))
        e["_core"], e["_state"] = core, st
        by_core.setdefault(core, []).append(e)
        by_name.setdefault(fold(e["names"]["fr"]).strip(), []).append(e)
    for es in by_core.values():
        for i, a in enumerate(es):
            if any(compat_states(a["_state"], b["_state"]) for j, b in enumerate(es) if j != i):
                to_rename.add(id(a))
    for es in by_name.values():
        if len(es) > 1:
            to_rename.update(id(e) for e in es)
    for e in entries:
        if id(e) not in to_rename:
            continue
        ex = e.get("extras", {})
        sci = next((s["text"] for s in e["synonyms"] if s.get("lang") == "la"), None)
        loc = next((s["text"] for s in e["synonyms"] if s.get("lang") == "local"), None)
        cook = f"cuisson : {ex['cooking']}" if ex.get("cooking") else None
        extra = loc or sci or ex.get("description_en") or cook or ex.get("study") or e["_src"]
        new = f"{e['names']['fr']} ({extra})"
        changes.append({"id": e["id"], "from": e["names"]["fr"], "to": new, "reason": "même aliment décrit par deux enregistrements distincts"})
        e["names"]["fr"] = new
    # dernier recours : unicité stricte des noms
    seen: dict[str, int] = {}
    for e in entries:
        k = fold(e["names"]["fr"]).strip()
        if k in seen:
            e["names"]["fr"] += f" [{e['_key']}]"
            changes.append({"id": e["id"], "from": e["names"]["fr"], "to": e["names"]["fr"], "reason": "unicité stricte"})
        seen[k] = 1
    return changes
