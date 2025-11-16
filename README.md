# github.io

## Toronto Drive Network Extraction

This repository now includes a small Python utility project for downloading and
normalizing the Toronto drive network from OpenStreetMap. The workflow relies
on [OSMnx](https://github.com/gboeing/osmnx) together with GeoPandas, Shapely,
and Pandas.

### Environment setup

Create a dedicated Conda environment using the provided specification:

```bash
conda env create -f environment.yml
conda activate toronto-network
```

Alternatively, use a virtual environment together with `requirements.txt`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Build the GeoPackage

Once the dependencies are installed, run the helper script to download the
Toronto drive network, normalize the baseline attributes (`highway`, `oneway`,
`lanes`, `maxspeed`, `cycleway`), reproject the data to EPSG:2952, and persist
the results to `data/toronto_drive_network.gpkg`:

```bash
python scripts/build_toronto_network.py
```

Use the optional arguments to customise the place query, CRS, or output path.
The resulting GeoPackage contains both the `nodes` and `edges` layers, with a
`tags_raw` column preserving the raw OpenStreetMap tag dictionaries for
fallback analyses.
