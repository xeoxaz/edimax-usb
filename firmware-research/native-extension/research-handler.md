# Native H2C-to-C2H handler design — offline analysis

Historical design note. Later implementation and hardware validation are documented in [RESULT.md](RESULT.md) and [PROTOCOL.md](PROTOCOL.md). The proposed early busy check below was tested, caused a dropped custom request, and was removed in `native-wait`. Memory-ownership limitations remain in force.

This is a design, not a validated patch or an ownership claim. Addresses are firmware CODE/XDATA addresses for the original TMSC image.

## Dispatch and lifetime

The stock H2C handler at CODE 0x5559 disables interrupts, collects a pending four-slot mailbox, and copies the command to XDATA 0x8ad1 and arguments to 0x8ad2 onward. It masks the command byte to seven bits at 0x5653 and dispatches via the switch table at 0x54b0. Unknown IDs use the two-byte default pointer at CODE 0x54dc, currently 0x5551. That routine sets a diagnostic bit and returns. After dispatch returns, 0x565f onward clears the serviced mailbox and advances the slot, then 0x56a1 restores interrupt state and returns.

A custom default hook must compare the original command byte at 0x8ad1 with a selected, independently audited ID and chain to 0x5551 for all other unknown IDs. Command ownership is temporary: data in 0x8ad1..0x8ad6 is overwritten during a later command. No ID is yet certified collision-free across all supported host drivers.

## Response construction

The stock C2H sender at 0x5f33 receives a generic header pointer in R3:R2:R1; its payload pointer is stored at 0x8b48..0x8b4a. It increments the sequence at 0x8b53 and writes it to header byte 1 via the generic pointer; it copies two header bytes to 0x01a0 and the number of payload bytes encoded in the upper nibble of header byte 0 to 0x01a2, then publishes 0xff to 0x01af. It toggles 0x01cb bit 7. The host-visible event ID and handling must be verified with the real receiving driver, not guessed.

A possible short-lived construction uses XDATA 0x8ad1..0x8ad2 as header and 0x8ad3..0x8ad6 as a four-byte tag/nonce/result payload: establish the custom ID first, move any needed H2C nonce out of the header area, set the payload generic pointer to bytes 01 8a d3, set R3:R2:R1 to 01:8a:d1, and call 0x5f33. The stock sender overwrites header byte 1, so the sender sequence is not an application nonce. Use the payload for it. Restore or preserve any state actually required by the original dispatcher before RET; compare instruction trace and simulated register/stack behavior, not just the values returned by a single run.

## Scheduling, collision and safety

0x5f33 disables interrupts while using shared C2H scratch and waits for the C2H flag to clear via 0x743b. The wait loops up to 1000 iterations and calls a ROM delay at 0x3754; timeout sets a diagnostic bit and returns without publishing. Calling it inside the already interrupt-disabled H2C dispatcher can hold interrupts off for a substantial, as-yet unmeasured time. A pre-check of 0x01af for idle can avoid a known busy wait, but cannot alone prove a race-free sender or establish that no device-specific side effect occurs. Serialize host use through the driver's own H2C lock and slot lifecycle; a parallel raw USB mailbox write can collide with the stock driver.

## Retained storage

The dispatcher scratch above is valid only during command handling and must not be described as retained independent SRAM. The initialization and heartbeat use 0x8acc; 0x8acd is initialized, but absence of a literal pointer does not establish ownership or freedom from indirect/ROM access. The observed idle stack pointer is 0xc1, and a documented interrupt path requires at least 19 more stack bytes; raising SP to reserve 16 bytes is not justified by this lower bound. To establish a persistent region, trace allocation and all accesses including generic pointers and ROM, then prove that the region is excluded from active firmware, DMA and interrupt/host ownership under the intended operating modes. None is established here.

## Required validation

Use the unmodified sender; preserve every stock switch entry and original unknown handler. Validate exact stack depth, register effects, event header and payload with emulator and driver source, then instrument non-invasive host capture. Prove code storage bounds, C2H flag semantics, hardware recovery and serialized four-slot driver operation before hardware testing. No patch or hardware test was performed for this design.
