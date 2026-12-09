#!/bin/bash
# Runs the seven notebooks in order on the kernel lorawan-loss-ledger and writes the executed cells in place.
# Notebook 01 builds the frame table (Data_Files/frames.parquet) that the others read; notebook 07 draws the figures.
set -e
cd "$(dirname "$0")"
for nb in 01_*.ipynb 02_*.ipynb 03_*.ipynb 04_*.ipynb 05_*.ipynb 06_*.ipynb 07_*.ipynb; do
    echo "$(date '+%F %T')  $nb"
    python - "$nb" <<'PY'
import sys, nbformat
from nbclient import NotebookClient
path = sys.argv[1]
nb = nbformat.read(path, as_version=4)
NotebookClient(nb, kernel_name="lorawan-loss-ledger", timeout=None, resources={"metadata": {"path": "."}}).execute()
nbformat.write(nb, path)
PY
done
