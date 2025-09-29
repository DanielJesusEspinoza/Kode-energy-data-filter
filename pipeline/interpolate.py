from __future__ import annotations
import pandas as pd
import numpy as np
from .config import PipelineConfig


def _interpolate_meter(mdf: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	mdf = mdf.sort_values("ts").copy()
	interval = cfg.expected_interval_minutes
	# Identify contiguous NaN runs
	is_na = mdf["value_kw"].isna()
	run_id = (~is_na).cumsum()
	run_len = is_na.groupby(run_id).cumsum() * interval
	mdf["flag_interpolated"] = False
	mdf["interp_method"] = None

	# Short gaps (<= 1h)
	short_cap = cfg.thresholds.gap_small_minutes
	medium_cap = cfg.thresholds.gap_medium_minutes
	long_cap = cfg.thresholds.gap_long_minutes

	# Approach: use pandas interpolation then constrain by window sizes
	# Linear for short
	lin = mdf["value_kw"].interpolate(method="linear", limit=int(short_cap / interval), limit_direction="both")
	short_filled = mdf["value_kw"].isna() & lin.notna()
	mdf.loc[short_filled, "value_kw"] = lin[short_filled]
	mdf.loc[short_filled, ["flag_interpolated", "interp_method"]] = [True, "linear_short"]

	# Medium (<= 6h): capped forward-fill
	ff = mdf["value_kw"].fillna(method="ffill", limit=int(cfg.interpolation.medium_cap_forward_fill_minutes / interval))
	medium_filled = mdf["value_kw"].isna() & ff.notna()
	mdf.loc[medium_filled, "value_kw"] = ff[medium_filled]
	mdf.loc[medium_filled, ["flag_interpolated", "interp_method"]] = [True, "ffill_medium_capped"]

	# Long (<= 24h)
	if cfg.interpolation.long_strategy == "tod_neighbor":
		# time-of-day neighbor from previous/next days
		ts = mdf["ts"]
		for i, row in mdf[mdf["value_kw"].isna()].iterrows():
			hour_min = (row["ts"].hour, row["ts"].minute)
			prev = mdf[mdf["ts"] < row["ts"]]
			next_ = mdf[mdf["ts"] > row["ts"]]
			cands = pd.concat([
				prev[prev["ts"].dt.time == row["ts"].time()],
				next_[next_["ts"].dt.time == row["ts"].time()],
			])
			if not cands.empty:
				val = cands["value_kw"].median()
				mdf.loc[i, "value_kw"] = val
				mdf.loc[i, ["flag_interpolated", "interp_method"]] = [True, "tod_neighbor_long"]
	else:
		# leave nulls for long gaps
		pass
	return mdf


def interpolate_nulls(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	frames = []
	for meter_id, mdf in df.groupby("meter_id"):
		frames.append(_interpolate_meter(mdf, cfg))
	return pd.concat(frames, ignore_index=True)
