# Public snapshot and original evidence

This is a reviewed export with fresh Git history. The original mixed-project
history, observer database, and unredacted captures are not pushed to GitHub.
The complete original Edimax working archive remains separate and unchanged.

## Included work

The source, scripts, assembly, experiment definitions, parsers, tests, research
documents, and selected results remain together. Unmodified upstream firmware
images are retained with the upstream Realtek notice. Host names, local user
paths, device serials, real MAC addresses, private network addresses, interface
GUIDs in records, and the identified network name are removed or replaced.
Published aliases are not actual network endpoints. Some sample test addresses
and standard identifiers are deliberately synthetic.

`historical/baseline-sources.zip` contains sanitized versions of the 67 original
source blobs needed to explain later reviewed changes. Its index records both
the original digest and the public digest. It is not the original Git history.
`retired/ps4-receiver.zip` contains the discontinued controller records; it has
no active role or test discovery. Neither archive is a hardware image.

## Withheld records

- Raw USB/packet captures, operational logs, and line-oriented telemetry.
- The observer runtime database, registry captures, machine-specific recovery
  baselines, installed Windows driver binaries, and compiled Linux modules.
- Complete modified firmware images and full-image Intel HEX/disassembly outputs.

The firmware patch source and recorded image hashes remain available. The stock
firmware notice permits redistribution without modification; this public export
does not distribute complete modified images. Local machine backups are not
verified standalone reinstall packages and are not needed by the offline tests.

`publication-files.json` lists every public file with its current size and SHA-256.
Where a file comes from the original working tree, it also records the original
digest. Its `omitted` section records the relative path, size, original digest,
and reason for every withheld original file. It contains no redaction key.

## What verification means

`py -B tools/verify_evidence.py` verifies the published bytes and rejects missing,
changed, duplicated, escaping, or unexpected files. It does not require the
private baseline Git commit. It explicitly reports that withheld original raw
artifacts were not verified by the public snapshot check.

Original `ARTIFACT-SHA256.json` inventories, source-upgrade receipts, and recovery
hash records describe the original private evidence. They do not certify the
sanitized public bytes, and some inventoried files are deliberately absent.
Use the publication inventory for this checkout. Do not run old evidence
generators or repair historical manifests to force them to match this export.

The original local archive was separately verified against its historical
inventories before publication. That local result is not a claim that public
readers can independently inspect withheld packet payloads or machine backups.
