"""Summarize an explicit six-trial sequence without selecting successful results."""
import json,sys
from pathlib import Path
from metrics import summarize_trials
if len(sys.argv)!=7:raise SystemExit('Usage: summarize.py stock1 patched1 stock2 patched2 stock3 patched3')
trials=[json.loads((Path(x)/'result.json').read_text()) for x in sys.argv[1:]]
print(json.dumps(summarize_trials(trials),indent=2))
