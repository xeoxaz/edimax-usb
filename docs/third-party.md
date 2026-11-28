# Third-party provenance

This repository combines original host tooling/research with upstream references.
No single blanket license is applied to all files. Existing copyright and SPDX
notices remain in the source. Repository publication does not imply affiliation
with or endorsement by a vendor.

## Realtek stock firmware

The unmodified `rtl8192cufw.bin`, `_A.bin`, `_B.bin`, and `_TMSC.bin` stock images
are linux-firmware references. The upstream
[WHENCE record](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/refs/tags/20250917/WHENCE)
identifies these images and `LICENCE.rtlwifi_firmware.txt`. A byte-preserved copy
of that notice is in `licenses/LICENCE.rtlwifi_firmware.txt`; its
[upstream source](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/refs/tags/20250917/LICENCE.rtlwifi_firmware.txt)
is pinned to the same release tag. Duplicate stock images are identified by hash.
Complete modified images are withheld. The original archive retains its own
image receipts and research history.

## Linux driver references

Kernel source excerpts and downloaded driver references retain their notices and
source-index URLs/revisions. GPL-2.0 text is included in `licenses/GPL-2.0` from
the [upstream Linux license collection](https://github.com/torvalds/linux/blob/master/LICENSES/preferred/GPL-2.0).
Consult individual files for the applicable terms. Compiled experimental kernel
modules are not included in the public export.

## Windows recovery records

Installed Microsoft/Realtek driver binaries and host-specific registry/state
backups remain in the private original archive. Public hash receipts identify
the original observations but do not distribute those installed packages or
provide a standalone Windows driver installer.

## Original project material

No new project-wide source license is selected by this publication cleanup.
Third-party notices do not license unrelated original host code or documents.
The original evidence and public snapshot are distinguished by the publication
inventory and [publication policy](publication.md).
