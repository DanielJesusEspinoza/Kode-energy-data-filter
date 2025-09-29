from __future__ import annotations
import pandas as pd
from .config import PipelineConfig

# Precedence (higher means more severe → null first)
PRECEDENCE = [
	"flag_clock_anomaly",
	"flag_duplicate",
	"flag_reset",
	"flag_gap",
	"flag_flatline",
	"flag_spike",
	"flag_step",
]


def apply_cleansing(df: pd.DataFrame, cfg: PipelineConfig) -> pd.DataFrame:
	cl = df.copy()
	mask = False
	for flag in PRECEDENCE:
		if flag in cl.columns:
			mask = mask | cl[flag].fillna(False)
	# Null-out values where any severe anomaly
	cl["value_kw"] = cl["value_kw"].where(~mask)
	return cl
