from __future__ import annotations
import pandas as pd
import numpy as np
from .config import PipelineConfig
from .utils import ensure_datetime_index
from .schema import RAW_COLS, FLAG_COLS, ensure_columns


def _align_timebase(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	# Ensure tz-aware UTC and set index
	df = df.copy()
	df["ts"] = pd.to_datetime(df["ts"], utc=True, errors="coerce")
	df = df.dropna(subset=["ts", "meter_id"]).copy()
	df = df.sort_values(["meter_id", "ts"]) 
	# Round to nearest 15-min boundary toward floor
	freq = f"{cfg.expected_interval_minutes}min"
	df["ts"] = df["ts"].dt.floor(freq)
	# Deduplicate exact duplicates
	df["flag_duplicate"] = df.duplicated(subset=["meter_id", "ts"], keep=False)
	return df


def _normalize_units(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	# For each point_type, apply behavior
	def behavior_for(pt: str):
		pt_l = (pt or "").lower()
		return cfg.units.get(pt_l) or cfg.units.get(pt) or None

	df = df.copy()
	df["source_uom"] = df["source_uom"].astype(str)
	df["value_kw"] = np.nan
	df["flag_uom_missing"] = df["source_uom"].isin(["None", "nan", "", "NaN"]) | df["source_uom"].isna()

	for pt, sub in df.groupby("point_type"):
		beh = behavior_for(pt)
		idx = sub.index
		if beh is None:
			# Try inference: if uom is kWh, assume interval or cumulative; here assume interval
			is_kwh = sub["source_uom"].str.lower().str.contains("kwh", na=False)
			set_idx = sub.index[is_kwh]
			df.loc[set_idx, "value_kw"] = sub.loc[is_kwh, "value"].astype(float) / 0.25
			continue

		behavior = beh.behavior
		uom = beh.expected_uom.lower()

		if behavior == "instantaneous_power":
			# expect kW; if kWh mistakenly provided, convert assuming 15-min
			vals = sub["value"].astype(float)
			is_kwh = sub["source_uom"].str.lower().str.contains("kwh", na=False)
			kw = np.where(is_kwh, vals / 0.25, vals)
			df.loc[idx, "value_kw"] = kw
		elif behavior == "interval_energy":
			vals = sub["value"].astype(float)
			# kWh per 15-min → kW
			df.loc[idx, "value_kw"] = vals / 0.25
		elif behavior == "cumulative_energy":
			# Non-negative differencing per meter_id
			cum = sub.sort_values("ts").copy()
			cum["val"] = cum["value"].astype(float)
			cum["diff"] = cum.groupby("meter_id")["val"].diff()
			# detect reset: negative jumps
			cum["flag_reset"] = cum["diff"] < 0
			# For negative diffs, set to NaN; for positive, OK
			cum["diff_nonneg"] = cum["diff"].where(cum["diff"] >= 0, np.nan)
			# Convert kWh per 15-min to kW
			cum["value_kw"] = cum["diff_nonneg"] / 0.25
			df.loc[cum.index, ["value_kw", "flag_reset"]] = cum[["value_kw", "flag_reset"]]
		else:
			# unknown behavior; leave NaN
			pass
	return df


def _gap_run_minutes(flag_gap: pd.Series, interval_min: int) -> pd.Series:
	# Compute cumulative run length of True values within contiguous segments
	# Using complement to define segment ids
	segment_ids = (~flag_gap).cumsum()
	return flag_gap.astype(int).groupby(segment_ids).cumsum() * interval_min


def _resample_fill_index(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	# Reindex per meter to complete 15-min grid and compute gap length
	freq = f"{cfg.expected_interval_minutes}min"
	frames = []
	for meter_id, mdf in df.groupby("meter_id"):
		mdf = mdf.sort_values("ts")
		# Drop duplicate timestamps within meter to allow reindex
		mdf = mdf.drop_duplicates(subset=["ts"], keep="first")
		mdf = mdf.set_index("ts").sort_index()
		full_idx = pd.date_range(mdf.index.min().floor(freq), mdf.index.max().ceil(freq), freq=freq, tz="UTC")
		mdf = mdf.reindex(full_idx)
		mdf["meter_id"] = meter_id
		mdf.index.name = "ts"
		frames.append(mdf.reset_index())
	df2 = pd.concat(frames, ignore_index=True)
	# compute gap flags per meter
	df2 = df2.sort_values(["meter_id", "ts"]).reset_index(drop=True)
	df2["flag_gap"] = df2["value_kw"].isna()
	df2["gap_minutes"] = df2.groupby("meter_id")["flag_gap"].transform(lambda s: _gap_run_minutes(s, cfg.expected_interval_minutes))
	return df2


def normalize_dataset(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	df = _align_timebase(df, cfg)
	df = _normalize_units(df, cfg)
	df = _resample_fill_index(df, cfg)
	# Initialize common flags if missing
	df = ensure_columns(df, RAW_COLS + FLAG_COLS)
	return df[[*RAW_COLS, *FLAG_COLS]]
