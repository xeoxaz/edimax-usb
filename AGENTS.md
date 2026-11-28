# Historical Edimax archive instructions

Keep all Edimax firmware projects, USB research, and Windows observer/control
tools together. This is a historical archive with no active receiver roadmap.
Keep Atheros audio and Corsair diagnostics independent.

Read `docs/publication.md` before changes. Never add private original Git history,
raw traffic, runtime databases, host backups, redaction keys, or complete patched
firmware images to the public repository. Preserve original hash receipts.

Run `py -B tools/verify.py` after applicable changes. Keep checks offline. Do not
load firmware, change drivers/networking, or run historical evidence generators.
Public integrity checks certify published bytes, not withheld raw evidence.
Update reviewed public inventory entries only after checks. Keep original digests.

Use parallel workers for independent implementation or review when useful, with
explicit file ownership. Report tested facts and unverified hardware separately.
