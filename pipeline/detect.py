from __future__ import annotations
import pandas as pd
import numpy as np
from .config import PipelineConfig


def _zscore(series: pd.Series) -> pd.Series:
	mu = series.mean(skipna=True)
	sigma = series.std(skipna=True)
	if sigma == 0 or np.isnan(sigma):
		return pd.Series(np.zeros(len(series)), index=series.index)
	return (series - mu) / sigma


def detect_anomalies(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	df = df.copy()
	# Spikes/steps per meter
	frames = []
	for meter_id, mdf in df.groupby("meter_id", sort=False):
		mdf = mdf.sort_values("ts").copy()
		z = _zscore(mdf["value_kw"])  # spikes
		mdf["flag_spike"] = z.abs() > cfg.thresholds.spike_std_multiplier
		# steps via diff z-score
		dz = _zscore(mdf["value_kw"].diff())
		mdf["flag_step"] = dz.abs() > cfg.thresholds.step_std_multiplier
		# flatline: rolling std == 0 over window >= flatline_minutes
		w = max(1, int(cfg.thresholds.flatline_minutes / cfg.expected_interval_minutes))
		roll_std = mdf["value_kw"].rolling(window=w, min_periods=w).std()
		mdf["flag_flatline"] = (roll_std == 0) & (mdf["value_kw"].notna())
		# clock anomalies: non-monotonic timestamps
		mdf["flag_clock_anomaly"] = mdf["ts"].diff().dt.total_seconds().fillna(1) <= 0
		frames.append(mdf)
	df = pd.concat(frames, ignore_index=True)
	# duplicates already present from normalization
	# resets already present for cumulative type; fill missing column if absent
	if "flag_reset" not in df.columns:
		df["flag_reset"] = False
	# mixed uom: per meter, more than one uom
	df["flag_uom_mixed"] = df.groupby("meter_id")["source_uom"].transform(lambda s: s.nunique(dropna=True) > 1)
	return df
