"""Zoning-rule reference lookups."""

from zoning import rules


def test_known_district_lookup():
    r = rules.lookup("R8A")
    assert r["known"] is True
    assert r["residfar"] == 6.02
    assert r["max_height_ft"] == 120


def test_unknown_residential_district_classifies_but_no_far():
    r = rules.lookup("R5")  # not in curated table
    assert r["known"] is False
    assert r["residfar"] is None
    assert r["use"] == "Residential"


def test_district_type():
    assert rules.district_type("R7A") == "residential"
    assert rules.district_type("C6-4") == "commercial"
    assert rules.district_type("M1-6") == "manufacturing"
    assert rules.district_type("") == "other"


def test_height_description_contextual_vs_tower():
    assert "70 ft" in rules.height_description("R6A")
    assert "sky-exposure" in rules.height_description("R10")


def test_special_district_name():
    assert rules.special_district_name("HY") == "Special Hudson Yards District"
    assert rules.special_district_name(None) is None
    assert "ZZ" in rules.special_district_name("ZZ")  # unknown code echoed
