# Manhattan Zoning Feasibility — As-of-Right Screening (MVP)

A fast, credible first-pass screening tool for midsize multifamily developers
evaluating **as-of-right residential** development sites in **Manhattan**. Enter
an address or BBL and get, in seconds:

- The **zoning district** and its key rules (FAR by use, max height, permitted use)
- A **buildable estimate** — max zoning floor area and rough unit count, with
  transparent assumptions
- **Key constraints / red flags** (special districts, landmarks/historic
  districts, manufacturing zones, near-built-out FAR, E-designations, small lots)
- A clear **🟢 / 🟡 / 🔴 As-of-Right Feasibility** indicator with a one-line verdict
- **Next considerations** (DOB filing, zoning-lot merger, Inclusionary Housing, LPC, etc.)
- A **map** of the site with the zoning-district boundary overlay

> **Informational only.** This is a screening aid built on public NYC open data.
> It is not a zoning determination or professional advice, and it does not model
> discretionary actions (rezonings, ULURP, variances, special permits). Confirm
> everything with NYC DOB/DCP and a qualified architect or zoning attorney.

## Quick start

```bash
pip install -r requirements.txt
python app.py
# open http://localhost:5000
```

Click an example site, or type a Manhattan address ("215 East 117 Street") or a
10-digit BBL ("1016680020").

Run the tests (fully offline, no network needed):

```bash
pytest
```

## Data sources (free, public NYC open data)

| Purpose | Source |
| --- | --- |
| Address → location + BBL | [NYC Planning Labs GeoSearch](https://geosearch.planninglabs.nyc) |
| BBL → zoning & lot facts (FAR, lot area, built FAR, special district, landmark…) | [NYC Open Data PLUTO](https://data.cityofnewyork.us/resource/64uk-42ks.json) (Socrata) |
| Zoning-district boundary for the map | NYC DCP Zoning Districts (ArcGIS REST) |

`residfar` from PLUTO is the residential FAR used for the buildable calculation;
the curated `zoning/rules.py` reference adds height/use detail and decodes
special-district codes that PLUTO doesn't spell out.

## Live data vs. offline fallback

The tool is built so **going live requires no code change** — only network
access. Behavior is controlled by the `DATA_MODE` environment variable:

| `DATA_MODE` | Behavior |
| --- | --- |
| `auto` *(default)* | Try the live NYC APIs; fall back to the bundled real-lot sample set on any network/HTTP failure. Each result is tagged `live` or `offline sample` in the UI. |
| `live` | Live NYC APIs only — errors surface instead of falling back. |
| `offline` | Never touch the network; always use the bundled sample set (great for demos/tests). |

```bash
DATA_MODE=live python app.py     # force live data
DATA_MODE=offline python app.py  # force the bundled sample set
```

**To enable live data**, run on a network that can reach these hosts:

- `geosearch.planninglabs.nyc`
- `data.cityofnewyork.us`
- `services5.arcgis.com` (map overlay; optional)

Optionally set a [Socrata app token](https://data.cityofnewyork.us/profile/edit/developer_settings)
to raise rate limits:

```bash
export SOCRATA_APP_TOKEN=your_token_here
```

All endpoints/timeouts are configurable via env vars — see `zoning/config.py`.

> The bundled `data/sample_lots.json` is a point-in-time snapshot of real
> Manhattan tax lots using PLUTO field names, chosen to exercise the green /
> yellow / red cases. In live mode the tool fetches current PLUTO values.

## How the feasibility estimate is computed

All assumptions live in `zoning/feasibility.py` and are shown in the UI:

- **Max buildable (ZFA)** = lot area × residential FAR
- **Estimated units** = max ZFA ÷ avg gross SF/unit (default **900 sf**)
- **Net residential SF** = max ZFA × efficiency factor (default **0.85**)
- **Unused FAR** = residential FAR − existing built FAR (development headroom)

The RAG indicator: **red** when as-of-right residential isn't permitted (M-zones,
zero residential FAR, parkland); **yellow** when allowed but constrained (special
district, landmark/historic, low FAR, little unused FAR, small lot,
E-designation); **green** otherwise.

## Project layout

```
app.py                  Flask app + JSON API
zoning/
  config.py             data-source config & DATA_MODE switch (env-driven)
  pluto.py              address/BBL -> normalized lot record (geocode, live + fallback)
  rules.py              curated Manhattan zoning-rule reference
  feasibility.py        buildable math, RAG indicator, red flags, next steps
data/sample_lots.json   bundled real-lot snapshot (fallback + tests)
templates/index.html    single-page UI
static/app.js, styles.css
tests/                  pytest suite (offline)
```

## Scope

In scope: Manhattan, as-of-right residential, informational screening, public
data only. Out of scope: other boroughs, discretionary actions/ULURP/variances,
approval-odds prediction, workflow automation, paid datasets.
