# Recovery for unified firmware experiments

The unchanged original is `../backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin`, SHA-256 `c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286`. All original archive files and prior tested images remain separate from experimental artifacts. Nothing here is an onboard ROM, EEPROM or eFuse backup.

The unified harness derives its cleanup from the verified native harness. Its EXIT trap restores the original volatile image even when association, a bytecode assertion or a network probe fails. The `ccx` path also unloads the temporary instrumented CU driver and reloads the unchanged installed module. Required checks are checksum/init-ready, original `c650/c750` heartbeat, no custom `9650/9750`, installed module hash unchanged, H2C helper unloaded, one-shot report parameter absent, and firmware search path restored. Recovery failure exits 90 and prohibits further writes.

Each `hardware-*` directory preserves `restored-status.jsonl`, `production-module-before.sha256`, `firmware-path-before.txt`, USB capture and experiment exit code. A nonzero experiment exit is not hidden by successful recovery. A `mixed-result.json` is only a stage checkpoint; `result.json` and exit code determine whether the whole workload finished.

The exact Linux reload and Windows detach/unshare commands are retained in [the native recovery procedure](../native-extension/RECOVERY.md). They refer to the same canonical original and tested device paths. Confirm the current identity and paths before applying them; do not unload a driver serving another device. An empty firmware search path must be restored with a newline, not a zero-byte write.

For a normal final ownership return in Windows PowerShell:

```powershell
& 'C:\Program Files\usbipd-win\usbipd.exe' detach --busid 2-3
# Administrator PowerShell, after confirming this remains the Edimax bus ID:
& 'C:\Program Files\usbipd-win\usbipd.exe' unbind --busid 2-3
Get-PnpDevice -InstanceId 'USB\VID_7392&PID_7811\REDACTED_SERIAL'
Get-PnpDeviceProperty -InstanceId 'USB\VID_7392&PID_7811\REDACTED_SERIAL' -KeyName DEVPKEY_Device_ProblemCode
Get-NetAdapter -Name Ethernet,Wi-Fi
```

Expected original Windows state: device OK, problem 0, INF `rtwlanu_oldic.inf`, driver `1027.4.630.2015`, Ethernet Up, Wi-Fi disconnected, USB not shared. Final live results belong in `windows-final.json` and `usbipd-final.txt`; Linux functional tests and Windows enumeration checks are distinct claims.

Final verification at 21:15:14 EST on November 2, 2026 matched that state. All 17 recovery files passed readback/hash verification in `backup-verification-final.json`; no benchmark listener or temporary firewall rule remained. The final hardware harness had already restored stock firmware and verified readiness before USB ownership returned to Windows. Windows association was not tested.

If stock reload or enumeration recovery fails, stop device writes and physically unplug only the Edimax for at least five seconds, reconnect and verify its original Windows driver. Prior physical recovery was tested; USB/IP detach alone is not proof of removed power. The copied Windows archive lacks a standalone catalog, so standalone reinstall from those files remains unverified. Preserve the signed installed Driver Store package.

The scoped test DHCP and supplicant processes are stopped by the association harness, the test IPv4 address is removed, and its previous IPv6 RA setting is restored. Default route/DNS checks must match their starting state. Do not stop unrelated network services. Program memory is a host process bytearray and is discarded when that process ends.

The optional TCP launcher owns only `EdimaxUnifiedLab-53521` and its own sink process. It accepts four fixed-size payloads and then exits, or times out after 600 seconds; cleanup removes the owned rule. Confirm no remaining port-53521 listener or named rule before concluding recovery. A sink timeout is an experimental failure, not evidence of failed adapter firmware recovery.
