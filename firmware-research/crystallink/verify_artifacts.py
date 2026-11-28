"""Verify preserved evidence and explicitly versioned source upgrades, read-only."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from verify_evidence import main

if __name__ == '__main__':
    raise SystemExit(main())
