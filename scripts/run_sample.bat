@echo off
setlocal enabledelayedexpansion
python -m venv .venv
call .\.venv\Scripts\activate.bat
pip install -r requirements.txt
python kode_pipeline.py run --config config.yaml --input data\sample.xlsx --out outputs
