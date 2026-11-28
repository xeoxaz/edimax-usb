> Historical public export. Some original raw records and full modified images are withheld.
> Read the [publication scope](../../docs/publication.md) before using original hash receipts or hardware instructions.

# Host-backed program session

`edimax_program.py` validates a JSON session without touching the adapter by default:

```sh
python edimax_program.py example-session.json
```

On the prepared Linux test environment, `--execute --out /new/directory` opts into device operations. The parent of the output directory must already exist; the output directory itself must not. Execution requires a unified-v2 firmware response to PING with value 5. It writes separate action, instruction, transport, attempt and event logs inside the new directory. Stop and investigate on any error.

The client makes at most three attempts for known stateless, valid operations when the expected response is success, with a fresh nonce for each attempt. A timed-out nonce is quarantined for the remainder of the session; a late response is logged and discarded. Unknown operations, deliberately malformed requests, and expected error responses are never retried. Exhaustion, unexpected responses, event sequence gaps, or transport errors fail the session. A transport timeout cannot establish whether an operation executed, so this behavior does not provide an exactly-once guarantee. Host state is committed only once after the final successful response.

The top-level JSON object has only an `actions` array with 1–32 items. Actions are `{"action":"upload","version":1|2,"hex":"..."}`, `{"action":"run"}`, and `{"action":"host-memory"}`. The file must be at most 8 KiB. Uploads are completely validated before the client opens the adapter. See `programs.py` for instruction validation and `example-session.json` for a short v2 store/load session.

The program and 16-byte state are host RAM. Firmware receives individual validated operations and operands; this is not on-adapter SRAM or retained adapter program storage. The CLI does not load firmware or change Wi-Fi settings.
