from __future__ import annotations
import os
import pandas as pd


def ensure_datetime_index(df: pd.DataFrame, tz: str) -> pd.DataFrame:
	if not pd.api.types.is_datetime64_any_dtype(df["ts"]):
		df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
	if tz and tz.upper() != "UTC":
		# Convert to target tz then back to UTC for storage
		df["ts_local"] = df["ts"].dt.tz_convert(tz)
		df["ts"] = df["ts_local"].dt.tz_convert("UTC")
	df = df.set_index(["meter_id", "ts"]).sort_index()
	return df


def write_outputs(raw_df: pd.DataFrame, cleansed_df: pd.DataFrame, interpolated_df: pd.DataFrame, out_dir: str, cfg) -> None:
	# Partition by meter for practical file sizes
	for name, frame in [("raw", raw_df), ("cleansed", cleansed_df), ("interpolated", interpolated_df)]:
		dir_path = os.path.join(out_dir, name)
		os.makedirs(dir_path, exist_ok=True)
		if cfg.output.write_parquet:
			for meter_id, mdf in frame.groupby("meter_id", sort=False):
				out_path = os.path.join(dir_path, f"{meter_id}.parquet")
				mdf.to_parquet(out_path, index=False)
		else:
			for meter_id, mdf in frame.groupby("meter_id", sort=False):
				out_path = os.path.join(dir_path, f"{meter_id}.csv")
				mdf.to_csv(out_path, index=False)
