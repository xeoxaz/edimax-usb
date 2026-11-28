# Offline development and verification

This repository is a historical Windows development archive. Use Python 3.13+
for the supported offline checks. There is no active feature roadmap.

```powershell
py -B observer/bootstrap.py --setup-only
py -B tools/verify.py
```

Setup creates this checkout's own virtual environment from exact dependency
pins. Verification uses installed packages and never installs drivers, queries
devices, loads firmware, starts scans, or changes network configuration.

The Windows default runs observer tests, portable firmware builder/program
tests, reliability metrics, USB parsers, runtime regressions, and public snapshot
integrity. No Rust or WSL installation is needed. Windows CI runs the same suite.

Linux-specific native client, readiness, and interface-binding tests remain as
historical tests. `--platform all` from Windows invokes them through an existing
WSL environment; `--platform linux` selects them in Linux. They are optional and
do not establish current hardware support. Do not broadly discover simulator or
live experiment directories: old generators can overwrite evidence.

## Evidence rules

Read [publication scope](publication.md). The public inventory verifies this
checkout without private Git history. Original manifests and source-upgrade
hashes are historical receipts; omitted raw files cannot be verified here.
Do not rewrite those receipts to make the public export appear byte-identical.
The original baseline source versions are available in a sanitized archive.

For deliberate public source changes, update reviewed entries in
`publication-files.json` after checking the change. Preserve each original digest.
Add meaningful regression tests where behavior changes. Keep the complete local
original archive separate from this public snapshot.

Historical hardware scripts contain placeholder paths/identities and fixed lab
assumptions. They require a new device-specific plan before use. No live hardware
operation is part of ordinary verification. Complete patched images are withheld;
the published source is not a ready-to-flash release or a recovery package.
