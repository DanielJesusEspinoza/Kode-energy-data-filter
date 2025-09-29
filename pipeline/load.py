from __future__ import annotations
import pandas as pd


def load_csv(path: str) -> pd.DataFrame:
	# Support CSV and Excel transparently based on extension
	lower = path.lower()
	if lower.endswith(".csv"):
		df = pd.read_csv(path)
	elif lower.endswith(".xlsx") or lower.endswith(".xls"):
		df = pd.read_excel(path)
	else:
		raise ValueError(f"Unsupported input format for {path}. Use .csv or .xlsx")
	# Map expected columns with multiple aliases
	aliases = {
		"ts": ["date_time", "date_time_utc", "date_time_local", "timestamp", "ts"],
		"meter_id": ["device_name", "meter_id", "meter", "device"],
		"point_type": ["ontology_point_field", "point_type", "point", "ontology"],
		"value": ["value", "number_value", "reading", "val"],
		"source_uom": ["point_unit", "unit", "uom", "source_uom"],
	}
	rename = {}
	lower_map = {c.lower(): c for c in df.columns}
	for target, options in aliases.items():
		found = next((lower_map[c] for c in options if c in lower_map), None)
		if found is not None:
			rename[found] = target
		df = df.rename(columns=rename)
	# Parse ts
	df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
	return df[["ts", "meter_id", "point_type", "value", "source_uom"]]
