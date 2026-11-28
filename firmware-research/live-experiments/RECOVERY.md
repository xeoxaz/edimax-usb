# Recovery for the tested live-mailbox images

The immutable archive's RESTORATION.md describes the initial investigation.
This document records the later, tested TMSC recovery path. Do not edit or
replace archived originals to update those historical notes.

## Actual recovery performed

`test_hardware.sh` restored original firmware after each of the two hardware
runs. It brought only `wlu1` down, unbound only `1-1:1.0` from `rtl8192cu`,
copied the verified original into the temporary firmware directory, compared
the files, rebound the same interface, and brought it up for verification.
Checksum-ready and init-ready bits passed; original `c650/c750` heartbeat
returned and experimental `9650/9750` was absent. It then brought `wlu1` down
and restored the previous firmware search path. Every recovery step is
checked, and any failure exits 90 to stop further experiments.

The search-path restore uses a newline even for an empty value. Writing zero
bytes to a sysfs attribute does not clear it. The initial baseline script's
empty-value restore was corrected during this run, and the path was cleared
before both hardware experiments. Both experimental harnesses verified the
restored value against their recorded `firmware-path-before.txt`.

USB/IP ownership was released and the adapter unshared. Windows reported
device OK, problem code 0, driver `1027.4.630.2015`, INF `rtwlanu_oldic.inf`.
Wi-Fi remained disconnected and independent Intel Ethernet remained Up.
No association or network traffic test was performed through the Edimax.

## Exact recovery inputs

Workspace:
`C:\Lab\edimax-usb\firmware-research`

Original image:
`backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin`

SHA-256:
`c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286`

Temporary WSL target:
`/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin`

Device identity: USB `7392:7811`, Windows instance
`USB\VID_7392&PID_7811\REDACTED_SERIAL`. WSL device path was `1-1`, driver
interface `1-1:1.0`, network name `wlu1`; recheck those before reuse.

## Manual fallback if a harness is interrupted

Do not continue writing experimental firmware after a failed recovery.
The following is the same sequence used by the checked harness, with the
known paths. Run only after confirming this device still owns these paths.
If an unbind step reports already unbound, inspect sysfs before proceeding.

```bash
set -eu
root=/mnt/c/Lab/edimax-usb/firmware-research
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
echo "c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  $original" | sha256sum -c -
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
printf '%s\n' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
ip link set dev wlu1 down
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$original" /mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
cmp "$original" /mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
ip link set dev wlu1 up
python "$root/read_status.py"
# Require checksum/init ready, c650 and c750, and no 9650/9750.
ip link set dev wlu1 down
# The recorded pre-test path was empty in both completed runs:
printf '\n' > /sys/module/firmware_class/parameters/path
```

Then in Windows PowerShell:

```powershell
& 'C:\Program Files\usbipd-win\usbipd.exe' detach --busid 2-3
# Administrator PowerShell:
& 'C:\Program Files\usbipd-win\usbipd.exe' unbind --busid 2-3
Get-PnpDevice -InstanceId 'USB\VID_7392&PID_7811\REDACTED_SERIAL'
Get-NetAdapter -Name Ethernet,Wi-Fi
```

If stock reload or USB recovery fails, stop writes, unplug only the Edimax
for at least five seconds, reconnect, and verify Windows enumeration and the
original driver. That physical recovery was tested in the earlier project;
these two runs recovered through the driver reload path. USB/IP detach alone
is not evidence of power removal.

The original Windows package was never replaced. All 17 archived files were
read and their SHA-256 values matched at the start and end. The archive is
not an onboard ROM/eFuse/EEPROM backup. Its standalone Windows catalog is
absent, so reinstalling solely from the copied package remains unverified;
retain the existing signed Windows Driver Store package.
