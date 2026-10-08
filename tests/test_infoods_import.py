from monnutri.foodbase.infoods_import import import_rows, parse_cell

CSV = """Table de test (fictive),,,,,,,
Food name,Code,Energy,Water,Protein,Fat,Carbs,Fibre,Sodium
,,ENERC (kcal),WATER (g),PROTCNT (g),FAT (g),CHOAVLDF (g),FIBTG (g),NA (mg)
Aliment fictif A,A1,130,68.0,2.7,0.3,28,[0.4],1
Aliment fictif B,A2,89,tr,1.1,<0.1,22,-,
,,,,,,,,
Aliment fictif C,A3,300,10,8,[2.5],60,5.5,350
"""


def test_parse_cell_conventions():
    assert parse_cell("12,5") == (12.5, None)
    assert parse_cell("[0.4]") == (0.4, "estimated")
    assert parse_cell("tr") == (0.0, "trace") and parse_cell("<0.1") == (0.0, "trace")
    assert parse_cell("-") == (None, None) and parse_cell("") == (None, None)


def test_import_maps_tagnames_and_declares_gaps():
    foods = import_rows(CSV, "S6", "Food name")
    assert [f["names"]["fr"] for f in foods] == ["Aliment fictif A", "Aliment fictif B", "Aliment fictif C"]
    a, b, c = foods
    assert a["per_100g"]["carbs_g"] == 28 and a["per_100g"]["sodium_mg"] == 1 and a["extras"]["moisture_g"] == 68.0
    assert a["provenance"]["confidence"] == "estimated"                         # une valeur [entre crochets] rend la ligne 'estimated'
    assert {"sugars_g", "sat_fat_g"} <= set(a["nutrient_gaps"]) and "sodium_mg" not in a["nutrient_gaps"]
    assert "sodium_mg" in b["nutrient_gaps"] and "fiber_g" in b["nutrient_gaps"]    # cellule vide / '-' => INCONNU, jamais 0
    assert any("VALEUR_TRACES" in q for q in b["quality_flags"])
    assert c["per_100g"]["sodium_mg"] == 350 and c["id"] == "F003"


def test_unknown_table_is_refused():
    import pytest
    with pytest.raises(ValueError):
        import_rows("a,b,c\n1,2,3\n", "S6", "a")
