# Unified v2 firmware control-flow review

Offline comparison of `firmware/unified_v2.asm`, `native-extension/firmware/native_wait.asm`, and original TMSC disassembly. No hardware tests or changes performed in this review.

## Result and limits

The invalid-opcode, bad-CRC, out-of-range-index and reserved-byte cases do not visibly perform a new memory access at the supplied operand address. Each sets an error marker and enters the same response-composition and stock-C2H-sender path as valid operations. This does **not** prove that they cannot affect Wi-Fi through timing or shared state. The reported loss under the v2 workload is a real observation but does not establish its cause.

## Dispatch and shared state

The original H2C dispatcher at 0x5559 handles a command with interrupts disabled and saves PSW. It calls the command switch via 0x565d; the custom switch hook receives the existing H2C buffer and leaves stock sender 0x5f33 intact. The v2 handler uses existing H2C staging XDATA 0x8ad1–0x8ad6 for a four-byte C2H response and the stock sender's pointer scratch at 0x8b48. LOAD/STORE validate the host-supplied index and echo a value; they do not write an application buffer in adapter RAM.

After return from the handler, original code at 0x565f–0x56a3 reads 0x8acf and 0x8b51, clears the completed H2C slot at 0x1cc, advances the box index, restores PSW and the saved interrupt-enable state. No read of overwritten 0x8ad1–0x8ad6 appears in that straight-line post-handler path. This is local static evidence, not a complete analysis of ROM aliases or all asynchronous hardware effects.

The custom handler and stock sender clobber A, B, DPTR and R3–R7, as well as stock scratch and direct locations. Subsequent dispatcher code overwrites registers for its own calculations; a complete register ABI, all caller liveness, stack high-water and ROM side effects have not been proven. Arithmetic and comparisons alter PSW flags transiently, but the 0x5559 prologue/epilogue saves/restores PSW, including the saved prior EA state, along the inspected path.

## Timing and errors

Valid and rejected requests alike publish through sender 0x5f33. If C2H is busy, the stock routine polls up to 1,000 iterations while EA is disabled, calling undumped ROM routine 0x3754 with argument 0x000a. Its real duration, USB timing and interrupt-latency impact are unknown. Increased request rate concurrent with CCX reports and data traffic is a plausible hypothesis for interference, not a demonstrated root cause. A timeout can lose a custom response and increment the event sequence; it is not proof whether a command took effect.

The offline 103-case dispatcher simulator exercises results, error markers and stack return under explicitly substituted ROM routines. It does not model hardware interrupts, DMA, USB timing, write-one-to-clear register behavior or Wi-Fi operation; it does not establish ABI correctness for all hardware states.

## Investigation priorities

Compare stock, unchanged native-wait firmware and v2 with identical driver, AP, sink, ping cadence, command rate and CCX conditions; repeat trials. Include command-free v2 association, v2 valid-only commands, and, separately, deliberately rejected commands. Log event latency, retries/timeouts, firmware diagnostics, traffic timing and post-reassociation results. Avoid attributing differences to a specific invalid command without a controlled comparison.
