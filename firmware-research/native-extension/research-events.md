# Stock C2H event research

Historical offline note. A later source-supported one-shot TX report experiment produced native frames on this physical adapter; see [RESULT.md](RESULT.md), `research-ccx.md`, and `coexistence-verification.json`. The earlier no-hardware-evidence statements below describe the research stage, not the final project status.

Static analysis of upstream TMSC image (header 32 bytes, assumed CODE base 0x4000). No hardware tests performed.

- Vector at 0x4013 jumps to interrupt handler 0x60f2. The handler saves accumulator, B, DPTR, PSW and R0–R7, and reads XDATA 0x0134–0x0137 masked against direct bytes 0x28–0x2b.
- If bit 1 of the first masked byte is set, 0x628e writes 0x02 to 0x0134, then copies SFR 0xd1–0xd7 and 0xd9 into direct addresses 0x56–0x5d and calls wrapper 0x5fa4 at 0x62ac.
- Wrapper sets header byte to 0x83 (length 8, ID 3), sets payload generic pointer to internal RAM 0x56, then tail-jumps to stock sender 0x5f33. Linux generic rtlwifi calls event ID 3 TX_REPORT, but the exact semantics of these SFR payload bytes have not been proven.
- The sender sequences a 2-byte header and 8-byte payload into C2H mailbox, signals 0xff at 0x1af, and XORs 0x80 at 0x1cb. The latter address is adjacent to REG_FMETHR 0x1c8; its exact signaling semantics and native WSL Linux consumption path are unverified. Do not write it as a guessed interrupt trigger.
- No safe native H2C command that provably triggers this event without RF or undocumented register writes was found. ID 3 may be a TX report; provoking transmission would require explicit scope and would not be a no-radio baseline. Natural-event coexistence must remain unverified until actual event generation and safe observation are established.

Sources: original firmware disassembly `offline-analysis/tmsc-original.ihex`; Linux generic rtlwifi https://github.com/torvalds/linux/blob/master/drivers/net/wireless/realtek/rtlwifi/wifi.h ; native C2H host format https://git.umycode.com/Github/rtl8192eu-linux-driver/src/commit/f016814f0f046a964161add261450d70017634de/hal/hal_com.c . Source versions and chip families differ; exact event meaning requires additional evidence.
