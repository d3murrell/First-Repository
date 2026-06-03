"""Feasibility math and RAG-indicator behavior."""

from zoning import feasibility


def _rec(**over):
    base = {
        "bbl": "1000000001", "address": "TEST", "zonedist1": "R7A",
        "zonedist2": None, "overlay1": None, "spdist1": None, "histdist": None,
        "landmark": None, "edesignum": None, "lotarea": 10000.0,
        "bldgarea": 15000.0, "builtfar": 1.5, "residfar": 4.0, "commfar": 0.0,
        "facilfar": 4.0, "numfloors": 2, "unitsres": 4, "data_source": "test",
    }
    base.update(over)
    return base


def test_buildable_and_units_math():
    r = feasibility.analyze(_rec(lotarea=10000.0, residfar=4.0))
    f = r["feasibility"]
    assert f["max_buildable_zfa_sf"] == 40000          # 10000 * 4.0
    assert f["est_net_residential_sf"] == 34000        # 40000 * 0.85
    assert f["est_units"] == 44                         # 40000 // 900
    assert f["unused_far"] == 2.5                        # 4.0 - 1.5
    assert f["unused_buildable_sf"] == 25000


def test_green_for_high_far_with_unused_capacity():
    r = feasibility.analyze(_rec(zonedist1="R10", residfar=10.0, builtfar=2.0))
    assert r["indicator"] == "green"
    assert r["feasibility"]["residential_allowed"] is True


def test_yellow_for_low_far():
    r = feasibility.analyze(_rec(zonedist1="R6B", residfar=2.0, builtfar=2.0))
    assert r["indicator"] == "yellow"


def test_yellow_for_special_district():
    r = feasibility.analyze(_rec(zonedist1="C6-4", residfar=10.0, builtfar=2.0,
                                 spdist1="HY"))
    assert r["indicator"] == "yellow"
    assert any("Hudson Yards" in f for f in r["red_flags"])


def test_yellow_for_landmark_historic():
    r = feasibility.analyze(_rec(zonedist1="R8B", residfar=4.0, builtfar=1.0,
                                 histdist="Upper East Side Historic District"))
    assert r["indicator"] == "yellow"
    assert any("Historic" in f or "LPC" in f for f in r["red_flags"])


def test_red_for_manufacturing():
    r = feasibility.analyze(_rec(zonedist1="M1-6", residfar=0.0, builtfar=12.0))
    assert r["indicator"] == "red"
    assert r["feasibility"]["residential_allowed"] is False
    assert any("Manufacturing" in f for f in r["red_flags"])


def test_near_buildout_flagged():
    r = feasibility.analyze(_rec(zonedist1="R8B", residfar=4.0, builtfar=3.9))
    assert any("near or above" in f for f in r["red_flags"])
    assert r["feasibility"]["unused_far"] == 0.1


def test_uses_reference_far_when_pluto_missing():
    # No residfar from data -> falls back to rules table (R7A = 4.0).
    r = feasibility.analyze(_rec(zonedist1="R7A", residfar=None, lotarea=5000.0))
    assert r["zoning"]["residfar"] == 4.0
    assert r["feasibility"]["max_buildable_zfa_sf"] == 20000


def test_result_contains_required_sections():
    r = feasibility.analyze(_rec())
    for key in ("zoning", "existing", "feasibility", "indicator", "verdict",
                "red_flags", "next_considerations", "assumptions", "disclaimer"):
        assert key in r
    assert r["next_considerations"]  # non-empty
