"""Compatibility entry point for read-only checks; no evidence regeneration."""
from pathlib import Path
import subprocess
import sys

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[2]
    raise SystemExit(subprocess.call([sys.executable, '-B', str(root / 'tools/verify.py')], cwd=root))
