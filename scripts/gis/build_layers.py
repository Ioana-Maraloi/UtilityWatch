"""Genereaza straturile statice de referinta.

Rezultate:
    data/bucharest_sectors.geojson - limitele celor 6 sectoare
    data/infrastructure_nodes.geojson  - puncte termice, centrale, statii electrice, statii de apa

Rulare:
    python scripts/gis/build_layers.py # foloseste datele din cache, daca exista
    python scripts/gis/build_layers.py --refresh  # descarca din nou din Overpass

"""

import argparse
import json
import math
import re
import subprocess
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, shape
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
CACHE_DIR = Path(__file__).resolve().parent / ".cache"

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
MAPSHAPER = "mapshaper@0.8.23"
SIMPLIFY_INTERVAL_M = 5

BUCHAREST_AREA = "area(id:3600377733)->.b;"

SECTORS_QUERY = f"""
[out:json][timeout:120];
{BUCHAREST_AREA}
rel["boundary"="administrative"]["admin_level"="9"]["name"~"^Sector [1-6]$"](area.b);
out geom;
"""

NODES_QUERY = f"""
[out:json][timeout:120];
{BUCHAREST_AREA}
(
  nwr["power"~"^(substation|plant)$"](area.b);
  nwr["substation"="heat-exchanger"](area.b);
  nwr["man_made"~"^(water_works|pumping_station|reservoir_covered)$"](area.b);
  nwr["name"~"punct(ul)? (termic|radet)",i](area.b);
  nwr["operator"~"termoenergetica|radet",i](area.b);
);
out geom;
"""

UTILITY_BY_TYPE = {
    "thermal_point": "heating",
    "heating_plant": "heating",
    "electric_substation": "electricity",
    "water_facility": "water",
}
DEFAULT_NAMES = {
    "thermal_point": "Punct termic",
    "heating_plant": "Centrală termică",
    "electric_substation": "Stație electrică",
    "water_facility": "Stație de apă",
}
MERGE_DISTANCE_M = {
    "thermal_point": 20,
    "heating_plant": 100,
    "electric_substation": 60,
    "water_facility": 150,
}
MIN_SUBSTATION_AREA_M2 = 1500

THERMAL_NAME = re.compile(r"\bpunct(ul)?\s+(termic|radet)\b", re.I)
PLANT_NAME = re.compile(r"\bCET\b|termocentral|central[aă] termic", re.I)
HEAT_OPERATOR = re.compile(r"termoenergetic|radet", re.I)
STATION_NAME = re.compile(r"\bsta[tțţ]i[ae]\b", re.I)
GENERIC_NAME = re.compile(r"^(punct(ul)? (termic|radet)( radet)?|sta[tțţ]ie electric[aă]|zona .*sanitar.*)$", re.I)


def to_meters(geom):
    k = 111_320
    kx = k * math.cos(math.radians(44.43))
    return shapely.transform(geom, lambda xy: xy * (kx, k))


def way_coords(geometry):
    return [(p["lon"], p["lat"]) for p in geometry if p]


def relation_geometry(element):
    def build(roles):
        lines = [
            LineString(way_coords(m["geometry"]))
            for m in element["members"]
            if m["type"] == "way" and m.get("role", "") in roles and len(m.get("geometry", [])) > 1
        ]
        return unary_union(list(polygonize(unary_union(lines)))) if lines else Polygon()

    return build({"outer", ""}).difference(build({"inner"}))


def element_geometry(element):
    if element["type"] == "node":
        return Point(element["lon"], element["lat"])
    if element["type"] == "relation":
        return relation_geometry(element)
    coords = way_coords(element["geometry"])
    if len(coords) >= 4 and coords[0] == coords[-1]:
        return Polygon(coords).buffer(0)
    return LineString(coords)


def overpass(name, query, refresh):
    cache = CACHE_DIR / f"{name}.json"
    if refresh or not cache.exists():
        print(f"Descarc {name} din Overpass...")
        request = urllib.request.Request(
            OVERPASS_URL,
            data=urllib.parse.urlencode({"data": query}).encode(),
            headers={"User-Agent": "osm-extract-script/1.0"},
        )
        with urllib.request.urlopen(request, timeout=180) as response:
            payload = json.load(response)
        # Overpass raspunde cu 200 si un "remark" cand interogarea e intrerupta.
        if "remark" in payload or not payload["elements"]:
            raise RuntimeError(f"Raspuns Overpass incomplet: {payload.get('remark', 'fara elemente')}")
        CACHE_DIR.mkdir(exist_ok=True)
        cache.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return json.loads(cache.read_text(encoding="utf-8"))["elements"]


def build_sectors(elements):
    features = []
    for element in elements:
        number = int(element["tags"]["name"].split()[-1])
        geom = element_geometry(element)
        features.append({
            "type": "Feature",
            "properties": {
                "sector": number,
                "name": f"Sector {number}",
                "area_km2": round(to_meters(geom).area / 1e6, 2),
                "osm_id": f"relation/{element['id']}",
            },
            "geometry": mapping(geom),
        })
    return sorted(features, key=lambda f: f["properties"]["sector"])


def simplify(source, target):
    subprocess.run(
        ["npx", "--yes", MAPSHAPER, str(source),
         "-simplify", f"interval={SIMPLIFY_INTERVAL_M}", "keep-shapes",
         "-clean",
         "-o", str(target), "format=geojson", "precision=0.000001", "rfc7946"],
        check=True,
    )


def max_voltage(tags):
    return max((int(v) for v in re.findall(r"\d+", tags.get("voltage", ""))), default=0)


def classify(tags, area_m2):
    name, operator = tags.get("name", ""), tags.get("operator", "")

    if THERMAL_NAME.search(name) or tags.get("substation") == "heat-exchanger":
        return "thermal_point"
    if tags.get("power") == "plant":
        is_heating = PLANT_NAME.search(name) or operator
        return "heating_plant" if is_heating and tags.get("plant:source") != "solar" else None
    if HEAT_OPERATOR.search(operator):
        is_technical = (
            tags.get("pipeline") == "substation" or "utility" in tags
            or tags.get("power") == "substation" or tags.get("building") in ("service", "industrial")
        )
        return "thermal_point" if is_technical else None
    if tags.get("power") == "substation":
        is_station = (
            max_voltage(tags) >= 110_000
            or tags.get("substation") == "transmission"
            or STATION_NAME.search(name)
            or area_m2 >= MIN_SUBSTATION_AREA_M2
        )
        return "electric_substation" if is_station else None
    if tags.get("man_made") in ("water_works", "pumping_station", "reservoir_covered"):
        return None if tags.get("pumping_station") == "wastewater" else "water_facility"
    return None


def normalize_operator(operator):
    for pattern, current in (
        (r"termoenergetic|radet", "Termoenergetica"),
        (r"electrocentrale|elcen", "ELCEN"),
        (r"enel|e-distribu|ppc|re[tț]ele electrice", "Rețele Electrice Muntenia"),
    ):
        if re.search(pattern, operator, re.I):
            return current
    return operator or None


def build_nodes(elements, sectors):
    candidates = []
    for element in elements:
        tags = element.get("tags", {})
        geom = element_geometry(element)
        metric = to_meters(geom)
        node_type = classify(tags, metric.area)
        if node_type:
            candidates.append((element, tags, geom, metric, node_type))

    candidates.sort(key=lambda c: ("name" not in c[1], -c[3].area, c[0]["id"]))

    kept, features = [], []
    for element, tags, geom, metric, node_type in candidates:
        if any(t == node_type and metric.distance(m) < MERGE_DISTANCE_M[t] for m, t in kept):
            continue
        point = geom.representative_point()
        sector = next((n for n, polygon in sectors.items() if polygon.covers(point)), None)
        if sector is None:
            continue
        kept.append((metric, node_type))
        name = tags.get("name", "")
        if not name or GENERIC_NAME.match(name):
            name = DEFAULT_NAMES[node_type]
        features.append({
            "type": "Feature",
            "properties": {
                "name": name[0].upper() + name[1:],
                "node_type": node_type,
                "utility_type": UTILITY_BY_TYPE[node_type],
                "operator": normalize_operator(tags.get("operator", "")),
                "sector": sector,
                "osm_id": f"{element['type']}/{element['id']}",
            },
            "geometry": {"type": "Point", "coordinates": [round(point.x, 6), round(point.y, 6)]},
        })
    return sorted(features, key=lambda f: (f["properties"]["node_type"], f["properties"]["osm_id"]))


def write_geojson(path, features):
    lines = ",\n".join(json.dumps(f, ensure_ascii=False) for f in features)
    path.write_text(f'{{"type": "FeatureCollection", "features": [\n{lines}\n]}}\n', encoding="utf-8")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def validate(sectors_path, nodes_path, original):
    simplified = {
        f["properties"]["sector"]: shape(f["geometry"])
        for f in json.loads(sectors_path.read_text(encoding="utf-8"))["features"]
    }
    check(sorted(simplified) == [1, 2, 3, 4, 5, 6], f"Sectoare gasite: {sorted(simplified)}")
    for number, geom in simplified.items():
        check(geom.is_valid and geom.geom_type == "Polygon", f"Sector {number}: geometrie invalida")
        before, after = to_meters(original[number]).area, to_meters(geom).area
        check(abs(after - before) / before < 0.005, f"Sector {number}: aria s-a schimbat cu peste 0.5%")

    union = to_meters(unary_union(list(simplified.values())))
    overlap = sum(to_meters(g).area for g in simplified.values()) - union.area
    check(abs(overlap) < 100, f"Sectoarele se suprapun pe {overlap:.0f} mp")
    check(union.geom_type == "Polygon" and not union.interiors, "Exista goluri intre sectoare")

    nodes = json.loads(nodes_path.read_text(encoding="utf-8"))["features"]
    ids = [f["properties"]["osm_id"] for f in nodes]
    check(len(ids) == len(set(ids)), "Noduri duplicate")
    missing = set(UTILITY_BY_TYPE) - {f["properties"]["node_type"] for f in nodes}
    check(not missing, f"Lipsesc tipurile: {missing}")

    print("Varfuri sectoare:", sum(len(g.exterior.coords) for g in original.values()),
          "->", sum(len(g.exterior.coords) for g in simplified.values()))
    print("Noduri pe tip:", dict(Counter(f["properties"]["node_type"] for f in nodes)))
    print("Noduri pe sector:", dict(sorted(Counter(f["properties"]["sector"] for f in nodes).items())))
    print("Validare OK")


def main():
    parser = argparse.ArgumentParser(description="Genereaza straturile GIS de referinta din OSM")
    parser.add_argument("--refresh", action="store_true", help="descarca din nou datele OSM")
    args = parser.parse_args()

    DATA_DIR.mkdir(exist_ok=True)
    sector_features = build_sectors(overpass("sectors", SECTORS_QUERY, args.refresh))
    original = {f["properties"]["sector"]: shape(f["geometry"]) for f in sector_features}

    raw_sectors = CACHE_DIR / "sectors_raw.geojson"
    sectors_path = DATA_DIR / "bucharest_sectors.geojson"
    nodes_path = DATA_DIR / "infrastructure_nodes.geojson"
    write_geojson(raw_sectors, sector_features)
    simplify(raw_sectors, sectors_path)
    write_geojson(nodes_path, build_nodes(overpass("nodes", NODES_QUERY, args.refresh), original))
    validate(sectors_path, nodes_path, original)


if __name__ == "__main__":
    main()
