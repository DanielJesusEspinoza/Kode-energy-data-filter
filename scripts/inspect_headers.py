import pandas as pd
import json
import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'data/sample.xlsx'
df = pd.read_excel(path, nrows=1)
print(json.dumps([str(c) for c in df.columns]))

