# Bounded stack-memory experiment

## Result

Hardware demonstrated a one-byte transient stack allocation with firmware
PUSH/POP and USB-observed returned patterns. This is a narrow Level 3 result,
not a free-standing scratch buffer, general RAM access, or proof of maximum
capacity. Full Level 4 remains unachieved. No host command can write arbitrary
addresses and no such interface was added.

## Measurement and method

The observer changes the diagnostic high-byte instruction at code 0x513c
from MOV A,#0x50 to MOV A,SP. All main-loop samples reported SP=0xc1 before
and after the experiments. It reads SP; it does not write RAM or SP.

The roundtrip replaces exactly ten diagnostic bytes at code 0x5136 with:

```
ADD A,#pattern_base    ; c6 or 96, existing toggle input is 0 or 1
MOV DPTR,#0x01c5       ; already-established diagnostic output
PUSH ACC              ; allocate/write one native internal-stack byte
POP ACC               ; read it back and restore SP
MOVX @DPTR,A          ; report the popped value to the host
```

This uses the processor's native stack rather than selecting an unknown
XDATA location. With observed idle SP=c1, the frame uses internal stack
address c2. Interrupts can interleave but save and restore their frames above
the live SP. The added depth is one byte; the original main loop already
makes calls needing two return-address bytes with interrupts enabled. That
supports this narrow test, not arbitrary extension of stack depth. The ISR
itself saves at least 13 registers plus return state, so the numerical gap
between SP and ff must not be called free RAM.

The original ADD arithmetic and flags are preserved for the expected toggle
states; DPTR is 01c5 at continuation. The next original MOV A,0x55 replaces
the temporary accumulator value. No interrupt vectors or initialization
tables were patched. Header, image length, and original data remain intact;
the final checksum word is adjusted. Original SHA256 is enforced by builders.

Hardware observations over 250 reads per image:

| Experiment | Diagnostic samples | Readiness |
|---|---|---|
| SP before | c7c1:124, c6c1:126 | Checksum and init ready |
| Stack roundtrip C6/C7 | f3c7:138, f3c6:112 | Checksum and init ready |
| Stack roundtrip 96/97 | f396:124, f397:126 | Checksum and init ready |
| SP after | c7c1:131, c6c1:118, f260:1 | Checksum and init ready |

Only the high diagnostic byte carries the returned memory value in the
roundtrip images. Low f3 is residual diagnostic state, not a test pattern.
Stock interrupt handler writes f260; it accounts for the isolated interleaved
observation. Each experimental load was followed by a verified stock reload.
The final restored run returned c650:97 and c750:153.

The hardware roundtrip does not explicitly clobber ACC between PUSH and POP.
The disassembled executed sequence reads ACC from stack via POP; an offline
uCsim control additionally clobbers ACC between those instructions and confirms
the returned pattern is recovered from the stack. This control is simulation,
not additional hardware evidence. No RAM retention time was measured.

## Memory map and ownership

| Space | Status | Ownership / limitation |
|---|---|---|
| Native internal stack c2 | Tested transient one-byte frame | Live stack; immediately release, no retained allocation |
| SP c1 | Measured at main-loop observation point | Not an interrupt high-water mark |
| Native stack above c2 | Untested capacity | IRQ/call growth; no free-space claim |
| XDATA/host 01c4–01c5 | Verified diagnostic output | Shared firmware/ISR register state, not scratch RAM |
| Host 0080 | Verified status read | MCU firmware control, not RAM |
| XDATA 8acc | Firmware-owned toggle in static disassembly | Not available for scratch allocation |
| XDATA 8af6,8b05,8b51,8b53 | Initialization-table references | Active firmware data; physical layout/capacity not established |
| CODE 4000–7edd | Current payload mapping supported by execution | No inference of free memory beyond the image |
| Lower CODE / ROM | Calls leave downloaded image | Not dumped; ownership incomplete |
| EEPROM, eFuse, OTP | Untouched | No dump or recovery claim |

Measured usable allocation in this test: **1 byte, transient**. It is a lower
bound on demonstrated capability, not maximum independently usable RAM.
Larger tests require a verified allocation contract and space for a bounded
test routine; the current ten-byte hook cannot provide that. Ordinary Wi-Fi
traffic and deep/nested-interrupt stack capacity were not tested.

## Artifacts and reproduction

Build: build_stack_observer.py, build_stack_roundtrip.py.
Firmware and logs: memory-experiments/.
Harnesses: test_stack_observer.sh, test_stack_roundtrip_c6.sh,
test_stack_roundtrip_96.sh, test_post_stack.sh.
Offline verification: python verify_memory_evidence.py.
All harnesses assume the inspected USB path 1-1:1.0 and interface wlu1; verify
device identity before reuse. The inherited sampler sends only fixed-address
USB IN status reads. No PING/WRITE_TEST command protocol has been implemented.

## Restoration

After each test the stock TMSC file was restored, reloaded and checked for
checksum/init readiness and stock heartbeat. At completion USB/IP was detached
and unshared; Windows reported device OK / CM_PROB_NONE with driver
1027.4.630.2015, Wi-Fi disconnected, Ethernet Up. All 17 recovery archive
hashes matched. No test Wi-Fi network was identified, so association and RF
performance were not tested. No explicit scans or association were requested;
RF silence was not instrumentally measured.
