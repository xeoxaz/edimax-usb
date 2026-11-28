# CrystalLink recovery

All new experiments use the existing canonical TMSC image at `../backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin`, SHA-256 `c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286`. The unified image is unchanged, SHA-256 `edf34dfa20107fd48501f2cf7a937d85b7fef4e7ea6b325a5471f74851a75a42`.

The descriptor and alternating-trial harnesses restore original runtime firmware through the exact `1-1:1.0` USB interface, verify checksum/init-ready and original heartbeat, bring only `wlu1` down, restore the firmware search path with a newline, and check the installed driver's hash. The alternating trials use no custom H2C helper or replacement CU driver. Association cleanup terminates only its owned processes, removes the test interface's IPv4 configuration and restores its IPv6 RA setting; default route and DNS are checked unchanged.

The preserved [unified recovery procedure](../unified-extension/RECOVERY.md) and [native manual fallback](../native-extension/RECOVERY.md) contain the exact previously verified Linux and Windows commands. Confirm the current USB identity/path before reuse. Recovery failure exits 90 and prohibits additional device writes. A failed experiment is not converted into success by a successful restoration.

For Windows ownership, detach Edimax bus `2-3`, then unbind that exact bus using administrator PowerShell. Verify USB `7392:7811`, instance `USB\VID_7392&PID_7811\REDACTED_SERIAL`, device OK/problem 0, driver `1027.4.630.2015`, INF `rtwlanu_oldic.inf`, USB not shared and independent Ethernet Up. Windows enumeration and Linux functional Wi-Fi tests are separate verification claims.

No archive file is an onboard ROM/eFuse/EEPROM backup. The 17-file archive is verified before and after experiments. Preserve the signed installed Windows Driver Store; the copied archive lacks a standalone catalog and is not a verified standalone reinstall package. No new remote service or firewall rule is needed for these ping-only experiments.

Physical power removal was tested in prior work. A warm USB/IP detach or interface unbind is not proof of power removal and is never labeled a cold boot here. If normal recovery fails, stop writes and arrange a physical unplug for at least five seconds before rechecking Windows.

## Final verification for this mission

`windows-final.json` records 22:58:41 EST, November 2, 2026: original driver/INF, device OK/problem 0, USB not shared, Ethernet Up and Wi-Fi disconnected. `linux-final.txt` records the final installed-module hash check and scoped interface state before detach. `hardware/alternating-02/recovery-failed.txt` is 0; the separate historical mixed-workload attempt failed its stock-quality gate but its `restored-status.jsonl` and `run.log` verify stock readiness and heartbeat afterward.

All 17 archive files matched in `backup-final.json`. Prior native and unified inventories were also read back unchanged. Windows association was not tested; firmware restoration and successful enumeration do not imply the Linux packet-loss issue is solved. No TCP benchmark listener or firewall rule was created during CrystalLink.
