# RTL8192CU memory ownership investigation

The memory conclusions below remain current: no independent retained SRAM allocation is verified. The final paragraph's earlier pending C2H-validation status was superseded by `hardware-ccx02`; see [RESULT.md](RESULT.md). Native/custom event coexistence was demonstrated under that defined workload, without allocating application SRAM.

Source inspected offline: Microsoft WSL2 Linux tree commit `d504d40ab83839cb61942a812a99d183c42227b9` under `/root/edimax-native-build/linux`. No hardware memory access performed.

## Packet-memory candidate

`drivers/net/wireless/realtek/rtlwifi/rtl8192cu/hw.h:9–17` sets last TX LLT entry 255, `TX_TOTAL_PAGE_NUMBER=0xf8`, `TX_PAGE_BOUNDARY=0xf9`. `mac.c:154–186` links pages 0 through 0xf8 as TX list and 0xf9 through 0xff in a ring described as beacon or local-loopback buffer. `hw.c:480–519` apportions queue pages with RQPN, while `hw.c:523–538` programs beacon, management and loopback boundaries and configures 128-byte pages; the RX boundary is 0x27ff. All TX LLT pages are assigned; a disabled radio or lack of packets is not a reservation.

A possible future design could change LLT, TX queue counts and all relevant boundaries before device operation to exclude a page, but this alone cannot establish firmware/ROM ownership or a safe 8051 mapping. The exact reserved-beacon/firmware behavior, sharing and recovery must be understood first. No page number is approved for a hardware write.

## Diagnostic access candidate

The kernel has names `REG_PKTBUF_DBG_CTRL=0x0140`, `REG_PKTBUF_DBG_DATA_L=0x0144`, `REG_PKTBUF_DBG_DATA_H=0x0148` in other Realtek chipset headers and rtl8xxxu/regs.h, plus `REG_PKT_BUF_ACCESS_CTRL=0x0106`. The exact-tree search found an implementation for RTL8821AE, not a verified RTL8192CU host or 8051 read/write implementation. Register names and cross-chip procedures do not establish CU semantics, write safety, persistence, or a mapping to an exclusively reserved page.

## Firmware CODE and XDATA

The original runtime payload occupies CODE 0x4000–0x7edd under the established load-base interpretation; modified images have been downloaded through the firmware loader. Driver image-size ceilings are not a free-memory allocator or measured data-RAM capacity. Original firmware uses XDATA locations such as 0x8acc; no complete alias, indirect-pointer, interrupt, or ROM analysis establishes a relocation-safe free variable. Preserving or moving a known variable requires proof of every reader/writer including ROM and asynchronous paths. No contiguous general SRAM region or capacity is verified by this work.

## Native event pump and H2C

In this exact source, `rtl8192cu/sw.c` sets `.fill_h2c_cmd=rtl92c_fill_h2c_cmd`; `rtl8192c/fw_common.c:183–402` uses driver-private H2C serialization and exports the sender. CU operations do not define a native C2H mailbox handler. The current experimental `driver/edimax_h2c.c` submits H2C only. The separate experimental `native_client.py` now polls C2H, logs each complete event before acknowledgment, and queues custom events; it does not deliver native events to a Linux network-driver consumer. Its behavior has offline fake-transport tests but has not established hardware coexistence. A native event left pending blocks the stock firmware sender; acknowledging without first delivering or preserving the event loses it. A future pump must coordinate a single consumer, bounded queue and backpressure, lifecycle/detach synchronization, and stock/custom event routing; overflow and ack ordering must be explicit. Do not claim native C2H coexistence until these paths and event delivery are tested.
