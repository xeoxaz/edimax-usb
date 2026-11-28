# Offline test scope

Run `py -B tools/verify.py` after observer setup. The Windows suite uses simulated
collectors, temporary SQLite databases, portable firmware/program logic, USB
parser fixtures, runtime guard checks, and public snapshot integrity tests.
Original evidence verifier helpers are tested with temporary fixtures only.
The actual public integrity check requires no private Git history and makes no
claim about withheld original raw files. See `../docs/publication.md`.

Legacy Linux-only transport tests remain optional through `--platform all` with
WSL or `--platform linux` in Linux. No test loads firmware, changes networking,
or regenerates original hardware captures. The receiver has no active suite.
