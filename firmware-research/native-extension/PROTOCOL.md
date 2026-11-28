# Native protocol and memory ownership

This protocol applies only to the tested TMSC image and `native-wait` extension. It is a local research protocol, not an official Realtek API.

## Execution hook and lifetime

The stock H2C dispatcher at CODE `0x5559` copies a request into XDATA `0x8ad1..0x8ad6` with interrupts disabled. Its switch default pointer at CODE `0x54dc..0x54dd` changes from `0x5551` to appended CODE `0x7ede`. The extension accepts only extended command byte `0xfe` (logical ID `0x7e`); other unknown commands chain to the original `0x5551`. Known stock switch entries are unchanged. After the extension returns, the original dispatcher acknowledges and advances its H2C slot and restores interrupt state.

The request scratch is reused only during this synchronous handler. It is not retained application memory. The extension builds a header and four-byte response there, sets the stock generic payload pointer at `0x8b48..0x8b4a`, and calls unchanged sender CODE `0x5f33`. The sender supplies its own sequence byte from `0x8b53`.

## Wire format

| Direction | Format |
|---|---|
| H2C | Native ID `0x7e`, five payload bytes: `op nonce a b check` |
| H2C integrity | XOR of the five payload bytes equals `0xa7` |
| C2H | `4f sequence status nonce result check` |
| C2H integrity | XOR of the four payload bytes equals `0xa7` |
| Status | `d5` success, `d6` bad integrity, `d7` unsupported operation |
| Op 1 | PING returns protocol marker/version `3` |
| Op 2 | INFO returns fixed family marker `88` decimal; not a chip-revision probe |
| Op 6 | ADD returns `(a+b) mod 256` |

ID 15, four-byte payload, recognized status and valid integrity distinguish custom responses. This ID choice has been exercised with the exact inspected image/driver, not certified against every Realtek firmware. This checksum is error detection, not authentication. Native sender sequence and application nonce serve different purposes. The client permits one outstanding request, checks nonce/status, detects sequence gaps, and times out after two seconds. No automatic retries are currently implemented.

## C2H arbitration

Stock `0x5f33` waits for host ownership flag `0x01af` to become zero through `0x743b`, copies the frame to `0x01a0`, publishes `0xff` to `0x01af`, and toggles `0x01cb` bit 7. The stock wait is bounded at 1,000 iterations with ROM delay `0x3754`; its wall-clock bound is not established. On timeout it sets diagnostic bit 4 at `0x01c6` and returns without publishing. Sequence allocation occurs before the wait, so a timeout can leave a gap.

The collector sees flag `ff`, reads header and full frame twice, confirms stable bytes and ownership, validates custom integrity, logs and flushes the event, then writes only `00` to `0x01af`. It never writes C2H payload bytes. All native events, including unknown IDs, are preserved in the raw event log before acknowledgment. Log flush is not a disk `fsync` guarantee. A torn frame, invalid checksum, unexpected flag or full custom queue stops processing rather than silently acknowledging lost data.

`native` originally returned immediately if the mailbox was busy. A real native-event collision then dropped one custom request in `hardware-ccx01`. `native-wait` removes that precheck and uses stock bounded arbitration. `hardware-ccx02` verifies all 301 custom responses and three native frames with zero sequence gaps, plus three stock-baseline native frames. This does not establish behavior under arbitrary event rates or a stalled host. The ROM timing remains a limitation.

## Verified and reserved regions

| Space / region | Evidence and allowed use |
|---|---|
| CODE `0x4000..0x7edd` | Original payload including original terminal checksum; preserved except explicit manifest patches |
| CODE `0x7ede..0x7f6e` | 145-byte extension executed on hardware; loader-initialized volatile code storage |
| CODE `0x7f6f` | Added alignment byte |
| CODE `0x7f70..0x7f71` | Updated terminal XOR word |
| XDATA `0x8ad1..0x8ad6` | Stock H2C scratch, borrowed synchronously with interrupts disabled; no retained allocation |
| XDATA `0x8b48..0x8b4a`, `0x8b53` | Native sender pointer and sequence; active stock state |
| Host-visible `0x1a0..0x1ae` | C2H frame registers; native/shared ownership, not application SRAM |
| Host-visible `0x1af` | Native ownership/acknowledgment register |
| Host-visible H2C `0x1d0..0x1df`, extensions `0x88..0x8f` | Four native slots owned by Linux's H2C sender |
| IRAM `0x56..0x5d` | Active native TX-report scratch from interrupt path; not free |
| Internal stack / other XDATA | Full depth, alias, indirect and ROM ownership not established; no new allocation |
| TX LLT pages `0x00..0xf8` | Stock TX list; allocated |
| TX LLT pages `0xf9..0xff` | Stock beacon/local-loopback ring; allocated |
| EEPROM/eFuse/OTP/ROM | No reads constituting a verified backup and no writes performed |

**Independently owned retained application SRAM: 0 bytes verified.** This is a limit of the evidence, not proof that no SRAM exists. The prior four mailbox bytes and 32 loader-initialized bytes retain their original narrow claims. They cannot be added together into a general-purpose capacity figure. All known TX pages are assigned; cross-chip diagnostic-register names do not prove safe RTL8188CU mapping or ownership. No speculative RAM sweep was performed.

The next memory milestone is a source-supported reservation that removes a region from every firmware, DMA, interrupt and ROM owner, with verified host/8051 mapping. Only then can bounded read/write retention tests and an extended bytecode interpreter begin. Current native ADD is request arithmetic, not an uploaded program. The previous ADD8 uploaded-program implementation is preserved in the legacy profile.
