"""Data access: address/BBL -> normalized lot record.

Primary path uses the live NYC open-data APIs (GeoSearch + PLUTO). When the
network is unavailable or a host can't be reached, and the data mode allows it,
this falls back to the bundled real-lot sample set. Every record is tagged with
`data_source` so the UI can be honest about provenance.
"""

import json
import os
import re

import requests

from . import config

_DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "sample_lots.json")

# Fields we pull from PLUTO (and mirror in the sample set).
_NUMERIC_FIELDS = (
    "lotarea", "bldgarea", "builtfar", "residfar", "commfar", "facilfar",
    "numfloors", "unitsres", "latitude", "longitude",
)
_TEXT_FIELDS = (
    "bbl", "address", "borough", "zonedist1", "zonedist2", "overlay1",
    "spdist1", "histdist", "landmark", "edesignum",
)


class LookupError_(Exception):
    """Raised when a site cannot be resolved in the active data mode."""


def _load_samples() -> dict:
    with open(os.path.normpath(_DATA_FILE), encoding="utf-8") as fh:
        data = json.load(fh)
    return {str(lot["bbl"]): lot for lot in data.get("lots", [])}


_SAMPLES = _load_samples()


def _to_float(val):
    if val in (None, ""):
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _normalize(raw: dict, data_source: str) -> dict:
    """Coerce a raw PLUTO/sample dict into a typed, predictable record."""
    rec = {"data_source": data_source}
    for f in _TEXT_FIELDS:
        v = raw.get(f)
        rec[f] = (str(v).strip() if v not in (None, "") else None)
    for f in _NUMERIC_FIELDS:
        rec[f] = _to_float(raw.get(f))
    # PLUTO sometimes nests lat/lon; tolerate both flat and absent.
    if rec.get("latitude") is None:
        rec["latitude"] = _to_float(raw.get("lat") or raw.get("ycoord"))
    if rec.get("longitude") is None:
        rec["longitude"] = _to_float(raw.get("lon") or raw.get("xcoord"))
    return rec


def is_bbl(text: str) -> bool:
    """A 10-digit BBL (boro+block+lot), optionally with separators."""
    digits = re.sub(r"\D", "", text or "")
    return len(digits) == 10


def normalize_bbl(text: str) -> str:
    return re.sub(r"\D", "", text or "")


# --------------------------------------------------------------------------
# Geocoding (address -> bbl + lat/lon)
# --------------------------------------------------------------------------
def geocode(address: str) -> dict:
    """Resolve a free-text Manhattan address to {bbl, latitude, longitude,
    label} via NYC GeoSearch. Raises LookupError_ on failure."""
    if not config.use_network():
        raise LookupError_("Address geocoding requires the live GeoSearch API "
                           "(set DATA_MODE=auto/live, or search by BBL).")
    try:
        resp = requests.get(
            config.GEOSEARCH_URL,
            params={"text": address, "size": 1},
            timeout=config.HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        feats = resp.json().get("features", [])
    except (requests.RequestException, ValueError) as exc:
        raise LookupError_(f"GeoSearch request failed: {exc}") from exc
    if not feats:
        raise LookupError_(f"No match found for address: {address!r}")
    feat = feats[0]
    props = feat.get("properties", {})
    bbl = (props.get("addendum", {}).get("pad", {}) or {}).get("bbl")
    coords = feat.get("geometry", {}).get("coordinates", [None, None])
    return {
        "bbl": str(bbl) if bbl else None,
        "longitude": _to_float(coords[0]),
        "latitude": _to_float(coords[1]),
        "label": props.get("label") or address,
    }


# --------------------------------------------------------------------------
# PLUTO lookup (bbl -> lot record)
# --------------------------------------------------------------------------
def _fetch_pluto_live(bbl: str) -> dict | None:
    select = ",".join(_TEXT_FIELDS + _NUMERIC_FIELDS)
    headers = {}
    if config.SOCRATA_APP_TOKEN:
        headers["X-App-Token"] = config.SOCRATA_APP_TOKEN
    resp = requests.get(
        config.PLUTO_URL,
        params={"bbl": bbl, "$select": select, "$limit": 1},
        headers=headers,
        timeout=config.HTTP_TIMEOUT,
    )
    resp.raise_for_status()
    rows = resp.json()
    if not rows:
        return None
    return _normalize(rows[0], data_source="live")


def lookup_by_bbl(bbl: str) -> dict:
    """Return a normalized lot record for a BBL, honoring the data mode."""
    bbl = normalize_bbl(bbl)
    if config.use_network():
        try:
            rec = _fetch_pluto_live(bbl)
            if rec is not None:
                return rec
            # Not found live: fall through to sample only if allowed.
            if not config.allow_fallback():
                raise LookupError_(f"BBL {bbl} not found in PLUTO.")
        except (requests.RequestException, ValueError) as exc:
            if not config.allow_fallback():
                raise LookupError_(f"PLUTO request failed: {exc}") from exc
            # else: network problem -> try the bundled set below.
    if bbl in _SAMPLES:
        return _normalize(_SAMPLES[bbl], data_source="offline_sample")
    raise LookupError_(
        f"BBL {bbl} is not in the offline sample set and the live PLUTO API "
        f"is unreachable from this environment."
    )


def resolve(query: str) -> dict:
    """Resolve an address-or-BBL query to a normalized lot record, attaching
    `latitude`/`longitude`/`label` from geocoding when an address was given."""
    query = (query or "").strip()
    if not query:
        raise LookupError_("Please enter a Manhattan address or BBL.")

    if is_bbl(query):
        rec = lookup_by_bbl(query)
        rec.setdefault("label", rec.get("address") or query)
        return rec

    # Address path: geocode -> BBL -> PLUTO. If geocoding is unavailable but the
    # text matches a bundled sample address, use that so the demo still works.
    try:
        geo = geocode(query)
    except LookupError_:
        match = _match_sample_address(query)
        if match is not None:
            return _normalize(match, data_source="offline_sample")
        raise
    if not geo.get("bbl"):
        raise LookupError_(f"Could not determine a BBL for: {query!r}")
    rec = lookup_by_bbl(geo["bbl"])
    # Prefer geocoder coordinates/label when present.
    if geo.get("latitude") is not None:
        rec["latitude"] = geo["latitude"]
    if geo.get("longitude") is not None:
        rec["longitude"] = geo["longitude"]
    rec["label"] = geo.get("label") or rec.get("address") or query
    return rec


def _match_sample_address(query: str) -> dict | None:
    q = re.sub(r"[^a-z0-9 ]", "", query.lower()).strip()
    for lot in _SAMPLES.values():
        addr = re.sub(r"[^a-z0-9 ]", "", str(lot.get("address", "")).lower()).strip()
        if addr and (addr in q or q in addr):
            return lot
    return None


def sample_lots() -> list[dict]:
    """Lightweight list of bundled lots for UI example buttons."""
    return [
        {"bbl": lot["bbl"], "address": lot["address"], "zonedist1": lot["zonedist1"]}
        for lot in _SAMPLES.values()
    ]
