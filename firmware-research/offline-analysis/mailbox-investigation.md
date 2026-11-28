# TMSC mailbox and hook investigation

The TMSC image contains an apparent controller-to-host sender at 0x5f33–0x5fa3.
Its code increments XDATA 0x8b53, checks mailbox state via 0x743b, copies a
two-byte header to the generic-pointer address 0x01a0 and a payload to 0x01a2,
writes 0xff to XDATA 0x01af, and toggles bit 7 of XDATA 0x01cb while protecting
the sequence with interrupt-state save/restore. This corresponds to the C2H
mailbox mechanism in Realtek host driver source. See
`mailbox-and-table-disassembly.txt`. Ownership, lifetime, calling convention,
and concurrency must still be traced before using the routine for a marker.

The firmware also reads XDATA 0x01cc and accesses 0x01d0 in its host-command
processing path at 0x5559 onward. These findings corroborate host-visible
communication but do not identify unused memory.

The startup LCALL at 0x50f2 is a possible trampoline site, not an approved
hook. No safe trampoline location has been established. In particular,
the zero-filled region near 0x41dc is adjacent to a code table indexed from
0x708a, so static absence of direct branch references is not proof of free
space. See `cave_audit.py`.

The previous interface-up baseline does not establish firmware readiness:
`rtl92c_download_fw()` returns success even if its internal readiness poll
fails. Passive usbmon capture of stock firmware checksum and ready bits is a
candidate next check. A verified readiness observation still would not prove
execution of a modified marker.
