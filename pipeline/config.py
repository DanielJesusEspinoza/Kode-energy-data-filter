from __future__ import annotations
from pydantic import BaseModel
import yaml


class UnitsBehavior(BaseModel):
	expected_uom: str
	behavior: str  # interval_energy | instantaneous_power | cumulative_energy


class Thresholds(BaseModel):
	spike_std_multiplier: float = 5.0
	step_std_multiplier: float = 5.0
	flatline_minutes: int = 120
	gap_small_minutes: int = 60
	gap_medium_minutes: int = 360
	gap_long_minutes: int = 1440


class InterpolationConfig(BaseModel):
	medium_cap_forward_fill_minutes: int = 180
	long_strategy: str = "leave_null"  # leave_null | tod_neighbor


class OutputConfig(BaseModel):
	write_parquet: bool = True


class PipelineConfig(BaseModel):
	timezone: str = "UTC"
	expected_interval_minutes: int = 15
	units: dict[str, UnitsBehavior]
	thresholds: Thresholds = Thresholds()
	interpolation: InterpolationConfig = InterpolationConfig()
	output: OutputConfig = OutputConfig()

	@staticmethod
	def from_yaml(path: str) -> "PipelineConfig":
		with open(path, "r", encoding="utf-8") as f:
			raw = yaml.safe_load(f)
		return PipelineConfig(**raw)
