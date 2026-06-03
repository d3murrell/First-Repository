"""Manhattan Zoning Feasibility — MVP demo (Flask).

Run:  python app.py   ->  http://localhost:5000

Endpoints:
  GET /                      single-page UI
  GET /api/feasibility?q=    address-or-BBL -> feasibility JSON
  GET /api/zoning_geom       lat/lon -> zoning-district boundary GeoJSON (map)
  GET /api/examples          bundled sample lots for the UI buttons
  GET /api/health            status + active data mode
"""

import requests
from flask import Flask, jsonify, render_template, request

from zoning import config, feasibility
from zoning import pluto
from zoning.pluto import LookupError_

app = Flask(__name__)


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "data_mode": config.DATA_MODE})


@app.get("/api/examples")
def examples():
    return jsonify({"examples": pluto.sample_lots()})


@app.get("/api/feasibility")
def api_feasibility():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"error": "Enter a Manhattan address or BBL."}), 400
    try:
        rec = pluto.resolve(query)
    except LookupError_ as exc:
        return jsonify({"error": str(exc)}), 404
    except Exception as exc:  # defensive: never 500 the demo
        return jsonify({"error": f"Unexpected error: {exc}"}), 500

    result = feasibility.analyze(rec)
    result["map"] = {
        "latitude": rec.get("latitude"),
        "longitude": rec.get("longitude"),
    }
    return jsonify(result)


@app.get("/api/zoning_geom")
def zoning_geom():
    """Best-effort zoning-district boundary polygon for the map overlay.

    Queries the NYC DCP Zoning Districts ArcGIS layer by point. Returns
    {geojson: null} (200) on any failure so the map degrades gracefully to a
    plain marker rather than erroring.
    """
    lat = request.args.get("lat", type=float)
    lon = request.args.get("lon", type=float)
    if lat is None or lon is None or not config.use_network():
        return jsonify({"geojson": None})
    try:
        resp = requests.get(
            config.ZONING_GIS_URL,
            params={
                "geometry": f"{lon},{lat}",
                "geometryType": "esriGeometryPoint",
                "inSR": "4326",
                "outSR": "4326",
                "spatialRel": "esriSpatialRelIntersects",
                "outFields": "*",
                "returnGeometry": "true",
                "f": "geojson",
            },
            timeout=config.HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        return jsonify({"geojson": resp.json()})
    except (requests.RequestException, ValueError):
        return jsonify({"geojson": None})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
