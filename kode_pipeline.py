import os
import sys
import json
import click

from pipeline.config import PipelineConfig
from pipeline.load import load_csv
from pipeline.normalize import normalize_dataset
from pipeline.detect import detect_anomalies
from pipeline.cleanse import apply_cleansing
from pipeline.interpolate import interpolate_nulls
from pipeline.report import generate_report


@click.group()
def cli():
	pass


@cli.command()
@click.option("--config", "config_path", required=True, type=click.Path(exists=True))
@click.option("--input", "input_path", required=True, type=click.Path(exists=True))
@click.option("--out", "out_dir", required=True, type=click.Path())
def run(config_path: str, input_path: str, out_dir: str):
	"""Run the full pipeline on an input CSV."""
	cfg = PipelineConfig.from_yaml(config_path)
	os.makedirs(out_dir, exist_ok=True)

	# 1) Load
	df = load_csv(input_path)

	# 2) Normalize (timebase, units, cumulative differencing)
	raw_df = normalize_dataset(df, cfg)

	# 3) Detect anomalies (adds flags)
	raw_df = detect_anomalies(raw_df, cfg)

	# 4) Cleansed
	cleansed_df = apply_cleansing(raw_df, cfg)

	# 5) Interpolated
	interpolated_df = interpolate_nulls(cleansed_df, cfg)

	# 6) Persist
	from pipeline.utils import write_outputs
	write_outputs(raw_df, cleansed_df, interpolated_df, out_dir, cfg)

	# 7) Report
	report_dir = os.path.join(out_dir, "report")
	os.makedirs(report_dir, exist_ok=True)
	generate_report(raw_df, cleansed_df, interpolated_df, cfg, report_dir)
	click.echo(json.dumps({"status": "ok", "out_dir": out_dir}))


if __name__ == "__main__":
	cli()
