from __future__ import annotations
import pandas as pd

RAW_COLS = [
	"ts",  # UTC timestamp aligned to 15-min boundaries
	"meter_id",  # from device_name
	"point_type",  # ontology_point_field
	"value_kw",  # normalized kW value
	"source_uom",  # original UoM
]

FLAG_COLS = [
	"flag_duplicate",
	"flag_gap",
	"gap_minutes",
	"flag_flatline",
	"flag_spike",
	"flag_step",
	"flag_reset",
	"flag_clock_anomaly",
	"flag_uom_missing",
	"flag_uom_mixed",
]

INTERP_COLS = [
	"flag_interpolated",
	"interp_method",
]


def ensure_columns(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
	for c in cols:
		if c not in df.columns:
			df[c] = None
	return df
