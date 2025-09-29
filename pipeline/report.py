from __future__ import annotations
import os
import pandas as pd
import matplotlib.pyplot as plt
from .config import PipelineConfig


def _summary_metrics(df: pd.DataFrame, expected_interval_minutes: int) -> pd.DataFrame:
	g = df.groupby("meter_id")
	out = pd.DataFrame({
		"rows": g.size(),
		"num_nulls": g["value_kw"].apply(lambda s: s.isna().sum()),
		"gaps": g["flag_gap"].apply(lambda s: s.sum() if "flag_gap" in df.columns else 0),
		"spikes": g["flag_spike"].apply(lambda s: s.sum() if "flag_spike" in df.columns else 0),
		"flatlines": g["flag_flatline"].apply(lambda s: s.sum() if "flag_flatline" in df.columns else 0),
	})
	out["null_pct"] = (out["num_nulls"] / out["rows"]).round(4)
	return out.reset_index()


def _plot_meter_series(mdf: pd.DataFrame, title: str, out_path: str) -> None:
	plt.figure(figsize=(10, 4))
	plt.plot(mdf["ts"], mdf["value_kw"], label="kW")
	plt.title(title)
	plt.xlabel("Time")
	plt.ylabel("kW")
	plt.tight_layout()
	plt.savefig(out_path)
	plt.close()


def generate_report(raw_df: pd.DataFrame, cleansed_df: pd.DataFrame, interpolated_df: pd.DataFrame, cfg: PipelineConfig, out_dir: str) -> None:
	os.makedirs(out_dir, exist_ok=True)
	plots_dir = os.path.join(out_dir, "plots")
	os.makedirs(plots_dir, exist_ok=True)

	# Metrics
	raw_metrics = _summary_metrics(raw_df, cfg.expected_interval_minutes)
	clean_metrics = _summary_metrics(cleansed_df, cfg.expected_interval_minutes)
	interp_metrics = _summary_metrics(interpolated_df, cfg.expected_interval_minutes)

	raw_metrics.to_csv(os.path.join(out_dir, "metrics_raw.csv"), index=False)
	clean_metrics.to_csv(os.path.join(out_dir, "metrics_cleansed.csv"), index=False)
	interp_metrics.to_csv(os.path.join(out_dir, "metrics_interpolated.csv"), index=False)

	# Plots: per meter small samples
	for meter_id, mdf in raw_df.groupby("meter_id"):
		title = f"{meter_id} - Raw"
		_plot_meter_series(mdf.sort_values("ts"), title, os.path.join(plots_dir, f"{meter_id}_raw.png"))
	for meter_id, mdf in cleansed_df.groupby("meter_id"):
		title = f"{meter_id} - Cleansed"
		_plot_meter_series(mdf.sort_values("ts"), title, os.path.join(plots_dir, f"{meter_id}_cleansed.png"))
	for meter_id, mdf in interpolated_df.groupby("meter_id"):
		title = f"{meter_id} - Interpolated"
		_plot_meter_series(mdf.sort_values("ts"), title, os.path.join(plots_dir, f"{meter_id}_interpolated.png"))

	# Minimal HTML index
	with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
		f.write("<html><body><h1>KODE Pipeline Report</h1>")
		f.write("<p>See CSV metrics and plots/ directory for visuals.</p>")
		f.write("</body></html>")
