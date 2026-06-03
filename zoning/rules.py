"""Curated Manhattan zoning-rule reference.

PLUTO gives the FAR by use directly, but not max height, typical permitted use,
or the human-readable meaning of special-district codes. This module fills that
gap for the residential and mixed/commercial districts common in Manhattan.

Heights are the as-of-right maximums for the contextual (A/B/D/X) districts,
which have hard caps in the Zoning Resolution. Non-contextual R6-R10 are
governed by the sky-exposure plane / tower regulations and have no single fixed
cap, so height is reported descriptively.

Sources: NYC Zoning Resolution and DCP zoning district summaries (public).
Values are reference defaults; the live PLUTO `residfar` always takes
precedence for the buildable calculation.
"""

# max_height_ft: numeric cap in feet, or None when governed by sky-exposure
# plane / tower rules (no single fixed cap).
DISTRICTS = {
    # --- Lower / medium-density residential ---
    "R6":  {"residfar": 2.43, "max_height_ft": None, "use": "Residential", "context": False},
    "R6A": {"residfar": 3.0,  "max_height_ft": 70,   "use": "Residential", "context": True},
    "R6B": {"residfar": 2.0,  "max_height_ft": 50,   "use": "Residential", "context": True},
    "R7-1": {"residfar": 3.44, "max_height_ft": None, "use": "Residential", "context": False},
    "R7-2": {"residfar": 3.44, "max_height_ft": None, "use": "Residential", "context": False},
    "R7A": {"residfar": 4.0,  "max_height_ft": 80,   "use": "Residential", "context": True},
    "R7B": {"residfar": 3.0,  "max_height_ft": 75,   "use": "Residential", "context": True},
    "R7D": {"residfar": 4.2,  "max_height_ft": 100,  "use": "Residential", "context": True},
    "R7X": {"residfar": 5.0,  "max_height_ft": 125,  "use": "Residential", "context": True},
    # --- High-density residential ---
    "R8":  {"residfar": 6.02, "max_height_ft": None, "use": "Residential", "context": False},
    "R8A": {"residfar": 6.02, "max_height_ft": 120,  "use": "Residential", "context": True},
    "R8B": {"residfar": 4.0,  "max_height_ft": 75,   "use": "Residential", "context": True},
    "R8X": {"residfar": 6.02, "max_height_ft": 150,  "use": "Residential", "context": True},
    "R9":  {"residfar": 7.52, "max_height_ft": None, "use": "Residential", "context": False},
    "R9A": {"residfar": 7.52, "max_height_ft": 145,  "use": "Residential", "context": True},
    "R9X": {"residfar": 9.0,  "max_height_ft": 175,  "use": "Residential", "context": True},
    "R10": {"residfar": 10.0, "max_height_ft": None, "use": "Residential", "context": False},
    "R10A": {"residfar": 10.0, "max_height_ft": 185, "use": "Residential", "context": True},
    # --- Commercial districts with residential equivalents (common in MN) ---
    # These permit residential at the listed residential-equivalent FAR.
    "C1-6": {"residfar": 3.44, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C1-7": {"residfar": 6.02, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C1-8": {"residfar": 6.02, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C1-9": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C2-6": {"residfar": 3.44, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C2-7": {"residfar": 6.02, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C2-8": {"residfar": 6.02, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C4-4": {"residfar": 3.44, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C4-5": {"residfar": 4.0,  "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C4-6": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C4-7": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C5-3": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C5-5": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C6-2": {"residfar": 6.02, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C6-3": {"residfar": 7.52, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C6-4": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C6-6": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    "C6-7": {"residfar": 10.0, "max_height_ft": None, "use": "Commercial / Residential", "context": False},
    # --- Manufacturing: residential generally NOT as-of-right ---
    "M1-1": {"residfar": 0.0, "max_height_ft": None, "use": "Manufacturing / Commercial", "context": False},
    "M1-4": {"residfar": 0.0, "max_height_ft": None, "use": "Manufacturing / Commercial", "context": False},
    "M1-5": {"residfar": 0.0, "max_height_ft": None, "use": "Manufacturing / Commercial", "context": False},
    "M1-6": {"residfar": 0.0, "max_height_ft": None, "use": "Manufacturing / Commercial", "context": False},
    "M2-3": {"residfar": 0.0, "max_height_ft": None, "use": "Manufacturing", "context": False},
    "M3-1": {"residfar": 0.0, "max_height_ft": None, "use": "Heavy Manufacturing", "context": False},
}

# Manhattan special purpose districts (PLUTO spdist1 codes -> readable name).
# Presence of any of these is a feasibility red flag: special districts layer
# extra controls (use, height, ground-floor, transparency, contribution, etc.)
# on top of the base district.
SPECIAL_DISTRICTS = {
    "MID": "Special Midtown District",
    "LM": "Special Lower Manhattan District",
    "HY": "Special Hudson Yards District",
    "CL": "Special Clinton District",
    "LI": "Special Little Italy District",
    "GC": "Special Garment Center District",
    "TA": "Special Transit Land Use District",
    "125th": "Special 125th Street District",
    "WCh": "Special West Chelsea District",
    "HRP": "Special Hudson River Park District",
    "TMU": "Special Tribeca Mixed Use District",
    "LC": "Special Lincoln Square District",
    "U": "Special United Nations Development District",
    "MMU": "Special Manhattanville Mixed Use District",
    "HP": "Special Hudson Square District",
    "MP": "Special Madison Avenue Preservation District",
    "PI": "Special Park Improvement District",
    "FH": "Special Fifth Avenue / Madison District",
    "SRI": "Special Stuyvesant / Riverside controls",
    "EHC": "Special Enhanced Commercial District",
    "C": "Special Limited Commercial District",
}


def district_type(zonedist1: str) -> str:
    """Coarse classification: 'residential', 'commercial', 'manufacturing',
    'park', or 'other'."""
    if not zonedist1:
        return "other"
    z = zonedist1.strip().upper()
    if z.startswith("M"):
        return "manufacturing"
    if z.startswith("C"):
        return "commercial"
    if z.startswith("R"):
        return "residential"
    if z.startswith("PARK") or z == "PARK":
        return "park"
    return "other"


def lookup(zonedist1: str) -> dict:
    """Return the reference entry for a zoning district, with sensible
    defaults if the exact district isn't in the curated table."""
    if not zonedist1:
        return {"residfar": None, "max_height_ft": None, "use": "Unknown", "context": False, "known": False}
    z = zonedist1.strip().upper()
    entry = DISTRICTS.get(z)
    if entry:
        out = dict(entry)
        out["known"] = True
        return out
    # Unknown but classifiable district: provide a use label, leave FAR to PLUTO.
    dt = district_type(z)
    use = {
        "residential": "Residential",
        "commercial": "Commercial / Residential",
        "manufacturing": "Manufacturing / Commercial",
        "park": "Parkland / Open Space",
    }.get(dt, "Mixed / Other")
    return {"residfar": None, "max_height_ft": None, "use": use, "context": False, "known": False}


def height_description(zonedist1: str) -> str:
    """Human-readable max-height statement for the district."""
    ref = lookup(zonedist1)
    h = ref.get("max_height_ft")
    if h:
        return f"~{h} ft max (contextual district)"
    if district_type(zonedist1) == "residential":
        return "No fixed cap — governed by sky-exposure plane / tower setback rules"
    if district_type(zonedist1) == "commercial":
        return "No fixed cap — governed by sky-exposure plane / tower rules"
    return "n/a"


def special_district_name(code: str) -> str | None:
    """Readable name for a PLUTO spdist1 code, or None if absent/unknown."""
    if not code:
        return None
    return SPECIAL_DISTRICTS.get(code.strip(), f"Special district ({code.strip()})")
