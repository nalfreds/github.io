"""Download and normalize the Toronto drive network using OSMnx."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, Tuple

import geopandas as gpd
import osmnx as ox
import pandas as pd

PLACE_NAME = "Toronto, Ontario, Canada"
TARGET_CRS = "EPSG:2952"
DEFAULT_OUTPUT_PATH = Path("data/toronto_drive_network.gpkg")


@dataclass(frozen=True)
class NormalizedEdge:
    """Container for normalized edge attributes."""

    highway: str | None
    oneway: bool | None
    lanes: float | None
    maxspeed: float | None
    cycleway: str | None


def _normalize_categorical(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, Iterable) and not isinstance(value, (str, bytes, dict)):
        value = next(iter(value), None)
        if value is None:
            return None
    return str(value).strip().lower()


def _normalize_oneway(value: Any) -> bool | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (list, tuple, set)):
        if not value:
            return None
        value = next(iter(value))
    if isinstance(value, (int, float)):
        return bool(value)
    value_str = str(value).strip().lower()
    if value_str in {"yes", "true", "1", "t"}:
        return True
    if value_str in {"no", "false", "0", "f"}:
        return False
    if value_str == "-1":
        return False
    return None


def _normalize_lanes(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple, set)):
        value = next(iter(value), None)
        if value is None:
            return None
    value_str = str(value).strip()
    if value_str.lower() in {"unknown", "varies"}:
        return None
    if ";" in value_str:
        try:
            parts = [float(part) for part in value_str.split(";") if part]
            return max(parts) if parts else None
        except ValueError:
            return None
    try:
        return float(value_str)
    except ValueError:
        return None


def _normalize_maxspeed(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (list, tuple, set)):
        value = next(iter(value), None)
        if value is None:
            return None
    value_str = str(value).strip().lower()
    if value_str.endswith(" mph"):
        try:
            mph = float(value_str.replace(" mph", ""))
            return round(mph * 1.60934, 3)
        except ValueError:
            return None
    digits = "".join(ch for ch in value_str if (ch.isdigit() or ch == "."))
    if not digits:
        return None
    try:
        return float(digits)
    except ValueError:
        return None


def _normalize_cycleway(value: Any) -> str | None:
    return _normalize_categorical(value)


def _normalize_edge_attributes(edge_row: pd.Series) -> NormalizedEdge:
    return NormalizedEdge(
        highway=_normalize_categorical(edge_row.get("highway")),
        oneway=_normalize_oneway(edge_row.get("oneway")),
        lanes=_normalize_lanes(edge_row.get("lanes")),
        maxspeed=_normalize_maxspeed(edge_row.get("maxspeed")),
        cycleway=_normalize_cycleway(edge_row.get("cycleway")),
    )


def _collect_raw_tags(graph: ox.MultiDiGraph) -> Dict[Tuple[Any, Any, int], Dict[str, Any]]:
    raw_tags: Dict[Tuple[Any, Any, int], Dict[str, Any]] = {}
    for u, v, key, data in graph.edges(keys=True, data=True):
        raw_tags[(u, v, key)] = {
            attr: value
            for attr, value in data.items()
            if attr != "geometry"
        }
    return raw_tags


def _apply_normalization(edges: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    normalized = edges.apply(_normalize_edge_attributes, axis=1, result_type="expand")
    normalized.columns = ["highway", "oneway", "lanes", "maxspeed", "cycleway"]
    for column in normalized.columns:
        edges[column] = normalized[column]
    return edges


def build_toronto_drive_network(
    place_name: str = PLACE_NAME,
    output_path: Path | str = DEFAULT_OUTPUT_PATH,
    target_crs: str = TARGET_CRS,
) -> Dict[str, gpd.GeoDataFrame]:
    """Download, normalize, reproject, and persist the Toronto drive network.

    Parameters
    ----------
    place_name:
        Place query passed to :func:`osmnx.graph_from_place`.
    output_path:
        File path where the GeoPackage will be written.
    target_crs:
        CRS for reprojecting the GeoDataFrames. Defaults to ``EPSG:2952``.

    Returns
    -------
    dict
        Dictionary with ``"nodes"`` and ``"edges"`` GeoDataFrames.
    """

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    graph = ox.graph_from_place(place_name, network_type="drive")
    nodes, edges = ox.graph_to_gdfs(graph, nodes=True, edges=True)

    raw_tags = _collect_raw_tags(graph)
    edges["tags_raw"] = edges.apply(
        lambda row: json.dumps(raw_tags[(row["u"], row["v"], row["key"])], sort_keys=True),
        axis=1,
    )

    edges = _apply_normalization(edges)

    nodes = nodes.to_crs(target_crs)
    edges = edges.to_crs(target_crs)

    nodes.to_file(output_path, layer="nodes", driver="GPKG")
    edges.to_file(output_path, layer="edges", driver="GPKG")

    return {"nodes": nodes, "edges": edges}


__all__ = ["build_toronto_drive_network"]
