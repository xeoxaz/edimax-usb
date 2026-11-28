# RTL8192CU TMSC offline investigation

## Scope and safety

The simulator-only image modifies bytes in the 8051 vector area and is not
approved for hardware. Its `MOV A,#0xa5` marker is visible only inside uCsim;
it is not an adapter execution result. The source image is kept in the recovery
archive and is checked against a fixed SHA-256 before each build.

## Traced initialization

The firmware has a 32-byte header. Static analysis and at51 support mapping
the subsequent payload at 0x4000. At 0x4000, `LJMP 0x4630`; 0x4630 jumps to
0x466e. That code sets DPTR to 0x4b23 and walks initialization data. The
terminator at 0x4675 leads to 0x4633 and then 0x50c6. These addresses describe
the image and static control flow, not proof of device execution.

at51 kinit parses the table at file offset 0x0b43 (code address 0x4b23),
identifying zero initializers at XDATA 0x8af6, 0x8b05, 0x8b51, and 0x8b53.
The code at 0x50c6 also writes XDATA 0x8acc and 0x8acd. These are *used*
locations; they are not free scratch RAM. Host access, physical mapping and
persistence of those addresses are unverified. Calls below 0x4000, including
0x323d, leave the downloaded image and likely use chip-resident code; their
behavior and safety are unknown.

The driver uses host-to-controller mailboxes (see
`source_rtl8192c_fw_common.c`), but this does not establish a safe firmware-to-
host marker or a harmless host-readable scratch register. Register semantics,
concurrency and lifetime must be proven before hardware writes.

## Integrity observation

For the original TMSC payload, the XOR of all little-endian 16-bit words is
zero. `build_simulator_probe.py` recomputes the final word to preserve this
relationship and checks image size, header, original hash, changed offsets,
and deliberate one-bit corruption. The relationship is an offline invariant,
not proof of the device's checksum algorithm or absence of signature checks.

## Reproduction

Run `python build_simulator_probe.py` from any working directory; it creates
`SIMULATOR_ONLY_DO_NOT_UPLOAD.bin` and `.ihex` in this folder. The logged uCsim
commands set PC to 0x4000 and execute three steps. The resulting accumulator
is 0xa5, and PC returns to 0x4630. Simulator semantics and the no-peripheral
model do not establish behavior on this adapter.

## Hardware gate

Before hardware testing, establish a verified nonpersistent host-observable
marker path and a recovery baseline, then validate the chosen hook and all
modified code areas against interrupt vectors and indirect control flow. Do
not repurpose the XDATA locations above or the simulator-only stub. Preserve
the original image and avoid persistent-memory writes. The last Windows check
showed the device present with its original driver; no Level 2 hardware test
has been performed.
