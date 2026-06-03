"""Central configuration for data sources.

Everything that controls whether the tool talks to the live NYC open-data APIs
or uses the bundled real-lot sample set lives here, read from environment
variables. "Going live" requires no code change -- just run on a network that
can reach the NYC hosts (see README) and, optionally, set a Socrata app token.
"""

import os

# --- Data mode -------------------------------------------------------------
# auto    : try live APIs, fall back to the bundled sample set on any failure
# live    : live APIs only (errors surface instead of falling back)
# offline : never hit the network; always use the bundled sample set
DATA_MODE = os.environ.get("DATA_MODE", "auto").strip().lower()

# --- Live endpoints (free, public NYC open data) ---------------------------
# NYC Planning Labs GeoSearch: address -> lat/lon + BBL. No key required.
GEOSEARCH_URL = os.environ.get(
    "GEOSEARCH_URL", "https://geosearch.planninglabs.nyc/v2/search"
)

# NYC Open Data PLUTO (Socrata). The resource id below is the tabular PLUTO
# dataset on data.cityofnewyork.us; override if a newer release is published.
PLUTO_URL = os.environ.get(
    "PLUTO_URL", "https://data.cityofnewyork.us/resource/64uk-42ks.json"
)

# Optional Socrata app token raises rate limits. Anonymous access works for a
# demo, so this is not required.
SOCRATA_APP_TOKEN = os.environ.get("SOCRATA_APP_TOKEN", "").strip()

# NYC DCP Zoning Districts ArcGIS REST layer -- used to draw the district
# boundary polygon on the map. Optional; the map degrades to a marker if it is
# unreachable.
ZONING_GIS_URL = os.environ.get(
    "ZONING_GIS_URL",
    "https://services5.arcgis.com/GfwWNkhOj9bNBqoJ/arcgis/rest/services/NYC_Zoning_Districts/FeatureServer/0/query",
)

# Network timeout (seconds) for any single external call.
HTTP_TIMEOUT = float(os.environ.get("HTTP_TIMEOUT", "8"))

MANHATTAN_BOROUGH_CODE = "1"


def use_network() -> bool:
    """True when live API calls should be attempted at all."""
    return DATA_MODE in ("auto", "live")


def allow_fallback() -> bool:
    """True when failures may fall back to the bundled sample set."""
    return DATA_MODE in ("auto", "offline")
