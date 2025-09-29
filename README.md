# KODE Energy Meter Data Pipeline

A configurable pipeline to ingest meter time-series data, normalize it, detect anomalies, produce raw/cleansed/interpolated datasets, and generate visual reports.

## Setup

```bash
python -m venv .venv
. .venv/Scripts/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run

```bash
python kode_pipeline.py run --config config.yaml --input data/sample.xlsx --out outputs
```

Or use the helper scripts:

```powershell
# PowerShell
scripts\run_sample.ps1
```
```bat
:: Command Prompt
scripts\run_sample.bat
```

## Input schema
Expected columns (any case/alias):
- `Date_time` / `date_time_local` / `timestamp`
- `device_name` (mapped to `meter_id`)
- `ontology_point_field` (mapped to `point_type`)
- `value` / `number_value`
- `point_unit` (mapped to `source_uom`)

## Outputs
- Folders: `outputs/raw`, `outputs/cleansed`, `outputs/interpolated` (per-meter files, parquet by default)
- Report: `outputs/report/index.html`, plots in `outputs/report/plots`
- Metrics CSVs in `outputs/report`: `metrics_raw.csv`, `metrics_cleansed.csv`, `metrics_interpolated.csv`

## Methodology
- Timebase: Align to 15-min grid, floor timestamps; per-meter reindex to complete grid; compute `gap_minutes` as contiguous-run length of missing values.
- Units & normalization:
  - Interval kWh → kW: divide by 0.25 h
  - Cumulative kWh → kW: non-negative first difference; negative jump → `flag_reset` and null diff
  - Instantaneous kW → kept as is; mistaken kWh labeled points get converted by 0.25
  - Missing/mixed UoM flagged (`flag_uom_missing`, `flag_uom_mixed`)
- Anomaly detection:
  - Spikes: |zscore(value_kw)| > `thresholds.spike_std_multiplier`
  - Steps: |zscore(diff(value_kw))| > `thresholds.step_std_multiplier`
  - Flatlines: rolling std == 0 over window ≥ `flatline_minutes`
  - Gaps: nulls from reindexing; `gap_minutes` recorded
  - Resets: negative diff on cumulative sources
  - Duplicates: same `(meter_id, ts)` after flooring
  - Clock anomalies: non-monotonic `ts` diffs per meter
- Cleansing precedence (null these in order):
  1) `flag_clock_anomaly`
  2) `flag_duplicate`
  3) `flag_reset`
  4) `flag_gap`
  5) `flag_flatline`
  6) `flag_spike`
  7) `flag_step`
- Interpolation rules (deterministic):
  - Short gaps (≤ 1h): linear interpolation (`interp_method=linear_short`)
  - Medium gaps (≤ 6h): capped forward-fill up to `interpolation.medium_cap_forward_fill_minutes` (`interp_method=ffill_medium_capped`)
  - Long gaps (≤ 24h): configurable; default `leave_null` (flag remains missing); optional `tod_neighbor` uses median value at same time-of-day from nearby days
  - >24h: leave null and flagged

## Reproducibility
- Configuration in `config.yaml`
- Pure, ordered stages: load → normalize → detect → cleanse → interpolate → write → report
- Per-record flags retained across raw/cleansed/interpolated for auditability

## Notes
- Parquet requires `pyarrow` (included). Set `output.write_parquet: false` in `config.yaml` to write CSVs instead.
- Timezone handling: set `timezone` in config; processing occurs in UTC alignment.

## License
MIT
