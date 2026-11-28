# Recovery and current state

The adapter has already been restored. `windows-final.json` records Windows device OK, problem code 0, original `rtwlanu_oldic.inf` version `1027.4.630.2015`, Ethernet Up and Wi-Fi disconnected. `usbipd-final.txt` records Edimax not shared. The test endpoint and temporary firewall rule are absent. All 17 recovery files matched their original SHA-256 entries.

The archive at `../backups/2026-11-02-windows-baseline/` is unchanged. Its historical `RESTORATION.md` remains intact. It contains Windows driver/configuration files and original Linux firmware candidates; it is not a device-ROM/eFuse/EEPROM dump. The standalone Windows catalog was not captured, so reinstalling solely from the copied package has not been verified. Keep the existing signed Windows Driver Store package. No Windows driver replacement was performed.

## Recovery performed by the harness

`hardware_native.sh` installs an EXIT trap before changing the device. It unloads `edimax_h2c`, replaces the isolated CCX module with the installed production CU module if needed, stages the canonical original firmware, reloads only the Edimax interface, verifies the installed module hash, checks stock firmware status, brings `wlu1` down, and restores the recorded firmware search path. It exits 90 on recovery failure; do not run another hardware experiment after that exit.

For ordinary-driver runs, the stock reload uses exact USB interface unbind/bind. For CCX runs, it unloads the isolated CU module and uses `modprobe rtl8192cu` to load the unchanged installed module. It checks that `edimax_report_once` no longer exists. The association process cleanup stops its own supplicant/DHCP processes, removes the test interface's IPv4 address, restores its prior IPv6 RA setting and asserts that default routes and DNS match the starting state.

Recovery evidence is under each `hardware-*/restored-status.jsonl`, `production-module-before.sha256`, `firmware-path-before.txt`, and `experiment-exit-code.txt`. The final successful run is `hardware-throughput02`. Firmware status must include checksum/init-ready and original heartbeat values `c650` and `c750`; experimental `9650` and `9750` must be absent.

## Manual fallback in this WSL environment

Use this only after checking that the exact Edimax still owns USB path `1-1`, interface `1-1:1.0`, and network name `wlu1`. Those names can change. Do not unload a CU module if another adapter is bound. Stop the test's own association/client processes first; do not terminate unrelated network processes.

```bash
set -eu
root=/mnt/c/Lab/edimax-usb/firmware-research
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
target=/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
test "$(cat /sys/bus/usb/devices/1-1/bcdDevice)" = 0200
echo "c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  $original" | sha256sum -c -
if [ -e /sys/module/edimax_h2c ]; then rmmod edimax_h2c; fi
ip link set dev wlu1 down
printf '%s\n' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
```

If the isolated CCX module is loaded, first confirm it is bound only to this device, then:

```bash
rmmod rtl8192cu
cp "$original" "$target"
cmp "$original" "$target"
modprobe rtl8192cu
test ! -e /sys/module/rtl8192cu/parameters/edimax_report_once
```

Otherwise, with the installed driver bound:

```bash
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$original" "$target"
cmp "$original" "$target"
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
```

Complete verification:

```bash
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/read_status.py"
# Require checksum/init ready, c650/c750, and no 9650/9750 before continuing.
ip link set dev wlu1 down
sha256sum -c "$root/native-extension/hardware-throughput02/production-module-before.sha256"
# The recorded path was empty for these tests. A newline is required to clear it.
printf '\n' > /sys/module/firmware_class/parameters/path
test -z "$(cat /sys/module/firmware_class/parameters/path)"
```

Writing zero bytes to the sysfs firmware path does not clear it. For a future run that started with a nonempty path, restore its recorded value instead.

Then use Windows PowerShell:

```powershell
& 'C:\Program Files\usbipd-win\usbipd.exe' detach --busid 2-3
# Administrator PowerShell, after confirming the current Edimax bus ID:
& 'C:\Program Files\usbipd-win\usbipd.exe' unbind --busid 2-3
Get-PnpDevice -InstanceId 'USB\VID_7392&PID_7811\REDACTED_SERIAL'
Get-PnpDeviceProperty -InstanceId 'USB\VID_7392&PID_7811\REDACTED_SERIAL' -KeyName DEVPKEY_Device_ProblemCode
Get-NetAdapter -Name Ethernet,Wi-Fi
```

If reliable stock reload or USB recovery fails, stop device writes and physically unplug only the Edimax for at least five seconds before reconnecting. Verify Windows enumeration, original driver and Ethernet afterward. A physical power-cycle recovery was performed earlier in the project; these new trials recovered through driver reload and ownership return. USB/IP detach alone does not demonstrate power removal.

The separate `run-throughput-server.ps1` owns and removes only `EdimaxNativeLab-d504d40-53521`. It bounds its server lifetime and records cleanup. If manually interrupted, inspect that exact listener/process and rule; do not remove unrelated firewall rules or Python processes. Final live checks found no port-53521 listener and no such rule.
