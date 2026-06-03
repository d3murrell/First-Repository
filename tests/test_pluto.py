"""Data layer: offline resolution, BBL parsing, and normalization.

These tests force DATA_MODE=offline so they never touch the network.
"""

import importlib
import os

import pytest


@pytest.fixture()
def offline_pluto(monkeypatch):
    monkeypatch.setenv("DATA_MODE", "offline")
    from zoning import config as cfg
    importlib.reload(cfg)
    from zoning import pluto as p
    importlib.reload(p)
    yield p
    # restore default for other tests
    monkeypatch.delenv("DATA_MODE", raising=False)
    importlib.reload(cfg)
    importlib.reload(p)


def test_is_bbl_and_normalize(offline_pluto):
    p = offline_pluto
    assert p.is_bbl("1016680020")
    assert p.is_bbl("1-01668-0020")
    assert not p.is_bbl("215 East 117 Street")
    assert p.normalize_bbl("1-01668-0020") == "1016680020"


def test_lookup_by_bbl_offline_normalizes_types(offline_pluto):
    rec = offline_pluto.lookup_by_bbl("1016680020")
    assert rec["data_source"] == "offline_sample"
    assert rec["zonedist1"] == "R7A"
    assert isinstance(rec["residfar"], float) and rec["residfar"] == 4.0
    assert isinstance(rec["lotarea"], float)


def test_resolve_by_address_offline_fallback(offline_pluto):
    # Geocoding is unavailable offline, but the bundled address should match.
    rec = offline_pluto.resolve("215 East 117 Street")
    assert rec["bbl"] == "1016680020"
    assert rec["data_source"] == "offline_sample"


def test_resolve_unknown_bbl_raises(offline_pluto):
    with pytest.raises(offline_pluto.LookupError_):
        offline_pluto.resolve("9999999999")


def test_sample_lots_listing(offline_pluto):
    lots = offline_pluto.sample_lots()
    assert len(lots) >= 5
    assert {"bbl", "address", "zonedist1"} <= set(lots[0].keys())
