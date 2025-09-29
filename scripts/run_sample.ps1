$ErrorActionPreference = "Stop"
python -m venv .venv
. .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python kode_pipeline.py run --config config.yaml --input data/sample.xlsx --out outputs
