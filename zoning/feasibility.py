"""As-of-right residential feasibility analysis for a Manhattan lot.

Turns a normalized PLUTO record (see pluto.py) plus the curated rule reference
(see rules.py) into a developer-facing screen: buildable size, estimated units,
a red/yellow/green indicator, red flags, and standard next steps.

All assumptions are explicit constants so they can be shown in the UI and
adjusted. This is an informational first-pass screen, not an engineered
program.
"""

from . import rules

# --- Transparent assumptions (surfaced in the UI) -------------------------
AVG_GROSS_SF_PER_UNIT = 900   # gross zoning floor area per dwelling unit
EFFICIENCY = 0.85             # gross -> net residential (loss factor)
LOW_FAR_THRESHOLD = 3.0       # residfar below this = lower-density / yellow
SMALL_LOT_SF = 2000           # lots smaller than this constrain massing
BUILTOUT_RATIO = 0.8          # builtfar/residfar above this = little unused FAR

ASSUMPTIONS = {
    "avg_gross_sf_per_unit": AVG_GROSS_SF_PER_UNIT,
    "efficiency_factor": EFFICIENCY,
    "low_far_threshold": LOW_FAR_THRESHOLD,
    "small_lot_sf": SMALL_LOT_SF,
    "notes": (
        "Max buildable = lot area x residential FAR (PLUTO residfar). Estimated "
        "units = buildable / avg unit size. Net SF applies an efficiency factor. "
        "Figures are screening-level and ignore lot geometry, bulk/setback, "
        "yard, and unit-mix constraints."
    ),
}


def _effective_residfar(rec: dict, ref: dict) -> float:
    """Residential FAR to use: trust live PLUTO residfar, else the reference
    table, else 0."""
    if rec.get("residfar") is not None:
        return float(rec["residfar"])
    if ref.get("residfar") is not None:
        return float(ref["residfar"])
    return 0.0


def analyze(rec: dict) -> dict:
    """Build the full feasibility result dict for a normalized lot record."""
    zonedist1 = rec.get("zonedist1") or ""
    ref = rules.lookup(zonedist1)
    dtype = rules.district_type(zonedist1)

    lotarea = rec.get("lotarea") or 0.0
    residfar = _effective_residfar(rec, ref)
    builtfar = rec.get("builtfar") or 0.0

    residential_allowed = residfar > 0 and dtype in ("residential", "commercial")

    max_zfa = lotarea * residfar
    unused_far = max(residfar - builtfar, 0.0)
    unused_zfa = lotarea * unused_far
    net_sf = max_zfa * EFFICIENCY
    est_units = int(max_zfa // AVG_GROSS_SF_PER_UNIT) if max_zfa > 0 else 0

    special_name = rules.special_district_name(rec.get("spdist1"))
    red_flags = _red_flags(rec, ref, dtype, residfar, builtfar, lotarea, special_name)
    indicator, verdict = _indicator(
        residential_allowed, dtype, residfar, builtfar, lotarea, special_name, rec
    )

    return {
        "input": {
            "bbl": rec.get("bbl"),
            "address": rec.get("address"),
            "label": rec.get("label") or rec.get("address"),
            "data_source": rec.get("data_source"),
        },
        "zoning": {
            "zonedist1": zonedist1 or None,
            "zonedist2": rec.get("zonedist2"),
            "overlay1": rec.get("overlay1"),
            "special_district": special_name,
            "district_type": dtype,
            "use": ref.get("use"),
            "known_district": ref.get("known", False),
            "residfar": round(residfar, 2),
            "commfar": rec.get("commfar"),
            "facilfar": rec.get("facilfar"),
            "max_height": rules.height_description(zonedist1),
            "historic_district": rec.get("histdist"),
            "landmark": rec.get("landmark"),
            "e_designation": rec.get("edesignum"),
        },
        "existing": {
            "lot_area_sf": round(lotarea),
            "built_far": round(builtfar, 2),
            "building_area_sf": round(rec.get("bldgarea") or 0),
            "num_floors": rec.get("numfloors"),
            "existing_resi_units": rec.get("unitsres"),
        },
        "feasibility": {
            "residential_allowed": residential_allowed,
            "max_buildable_zfa_sf": round(max_zfa),
            "est_net_residential_sf": round(net_sf),
            "est_units": est_units,
            "unused_far": round(unused_far, 2),
            "unused_buildable_sf": round(unused_zfa),
        },
        "indicator": indicator,            # "green" | "yellow" | "red"
        "verdict": verdict,                # one-line plain-English summary
        "red_flags": red_flags,
        "next_considerations": _next_considerations(rec, dtype, special_name),
        "assumptions": ASSUMPTIONS,
        "disclaimer": (
            "Informational screening only, using public NYC open data. Not a "
            "zoning determination or professional advice. Confirm with DOB/DCP "
            "and a qualified architect or zoning attorney before relying on it."
        ),
    }


def _red_flags(rec, ref, dtype, residfar, builtfar, lotarea, special_name) -> list[str]:
    flags = []
    if dtype == "manufacturing":
        flags.append(
            "Manufacturing district (M): new residential is generally NOT "
            "allowed as-of-right. Would require a special permit, MX/rezoning, "
            "or other discretionary action (out of scope for as-of-right)."
        )
    if dtype == "park":
        flags.append("Mapped parkland / open space: not developable.")
    if residfar == 0 and dtype not in ("manufacturing", "park"):
        flags.append("No residential FAR mapped for this lot.")
    if special_name:
        flags.append(
            f"{special_name}: layers additional use/bulk/streetwall/ground-floor "
            f"controls on top of the base district — review the special-district text."
        )
    if rec.get("landmark"):
        flags.append(
            f"Designated landmark ({rec['landmark']}): exterior work requires "
            f"Landmarks Preservation Commission (LPC) approval."
        )
    if rec.get("histdist"):
        flags.append(
            f"Within {rec['histdist']}: LPC review applies; new construction and "
            f"alterations must meet historic-district standards."
        )
    if rec.get("edesignum"):
        flags.append(
            f"E-designation ({rec['edesignum']}): environmental requirements "
            f"(e.g., hazmat, noise, air quality) attach to development."
        )
    if 0 < residfar < LOW_FAR_THRESHOLD:
        flags.append(
            f"Lower-density district (residential FAR {residfar:.2f}): limited "
            f"buildable area per square foot of land."
        )
    if residfar > 0 and builtfar >= residfar * BUILTOUT_RATIO:
        flags.append(
            f"Already near or above its residential FAR (built {builtfar:.2f} vs "
            f"allowed {residfar:.2f}): little or no unused as-of-right capacity "
            f"without a zoning-lot merger / air rights."
        )
    if 0 < lotarea < SMALL_LOT_SF:
        flags.append(
            f"Small lot ({round(lotarea):,} sf): massing, yard, and unit-layout "
            f"efficiency may be constrained."
        )
    if rec.get("overlay1") and dtype == "residential":
        flags.append(
            f"Commercial overlay ({rec['overlay1']}): ground-floor commercial use "
            f"is allowed/expected; confirm interaction with residential program."
        )
    if not flags:
        flags.append("No major as-of-right red flags detected from open data.")
    return flags


def _indicator(residential_allowed, dtype, residfar, builtfar, lotarea,
               special_name, rec):
    """Return (indicator, one-line verdict)."""
    if not residential_allowed:
        if dtype == "manufacturing":
            return "red", ("As-of-right residential is not permitted in this "
                           "manufacturing district.")
        if dtype == "park":
            return "red", "Mapped parkland — not developable."
        return "red", "No as-of-right residential development capacity at this lot."

    # Viable-but-constrained conditions -> yellow.
    yellow_reasons = []
    if special_name:
        yellow_reasons.append("special-district controls")
    if rec.get("landmark") or rec.get("histdist"):
        yellow_reasons.append("landmark/historic review")
    if residfar < LOW_FAR_THRESHOLD:
        yellow_reasons.append("lower-density FAR")
    if builtfar >= residfar * BUILTOUT_RATIO:
        yellow_reasons.append("little unused FAR")
    if 0 < lotarea < SMALL_LOT_SF:
        yellow_reasons.append("small lot")
    if rec.get("edesignum"):
        yellow_reasons.append("E-designation")

    if yellow_reasons:
        return "yellow", (
            "Residential is allowed as-of-right, but with notable constraints: "
            + ", ".join(yellow_reasons) + "."
        )

    return "green", (
        f"Strong as-of-right residential potential: FAR {residfar:.2f} with "
        f"meaningful unused development capacity and no major flags."
    )


def _next_considerations(rec, dtype, special_name) -> list[str]:
    items = [
        "Confirm the zoning lot vs. tax lot, and whether a zoning-lot merger or "
        "air-rights transfer could add unused FAR from neighbors.",
        "File the building/zoning application with NYC DOB (PW1) and verify the "
        "Zoning Resolution bulk, yard, and parking requirements for the district.",
        "Check Inclusionary Housing / Mandatory Inclusionary Housing (MIH) "
        "eligibility — affordable units can unlock additional FAR in many MN districts.",
        "Order a current survey and title; verify lot frontage, depth, and any "
        "easements or encroachments that affect massing.",
    ]
    if special_name:
        items.insert(1, f"Read the {special_name} text in the Zoning Resolution — "
                        f"its controls override or supplement the base district.")
    if rec.get("landmark") or rec.get("histdist"):
        items.insert(1, "Engage with the Landmarks Preservation Commission (LPC) "
                        "early; design must meet historic standards.")
    if rec.get("edesignum"):
        items.append("Address the E-designation environmental requirements "
                     "(testing/remediation) with DEP/OER as part of DOB sign-off.")
    if dtype == "manufacturing":
        items.append("As-of-right residential is off the table here — any housing "
                     "would need a rezoning/special permit, which is outside this "
                     "as-of-right screen.")
    items.append("Engage an architect and zoning attorney for a formal zoning "
                 "analysis (ZAP/zoning calculations) before committing.")
    return items
