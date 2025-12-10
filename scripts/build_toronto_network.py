#!/usr/bin/env python
"""CLI entry point for building the Toronto drive network GeoPackage."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from toronto_network import build_toronto_drive_network


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Download and normalize the Toronto drive network using OSMnx.",
    )
    parser.add_argument(
        "--place",
        default="Toronto, Ontario, Canada",
        help="Nominatim place query to pass to osmnx.graph_from_place.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/toronto_drive_network.gpkg"),
        help="Path to the GeoPackage that will be created.",
    )
    parser.add_argument(
        "--crs",
        default="EPSG:2952",
        help="Target CRS used when reprojecting the network.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    build_toronto_drive_network(
        place_name=args.place,
        output_path=args.output,
        target_crs=args.crs,
    )


if __name__ == "__main__":
    main()
