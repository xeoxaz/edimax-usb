#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
out="$root/hardware-evidence"
mkdir -p "$out" /mnt/wsl/edimax-firmware/rtlwifi
src="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
echo 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  '"$src" | sha256sum -c -
cp "$src" /mnt/wsl/edimax-firmware/rtlwifi/
old=$(cat /sys/module/firmware_class/parameters/path)
capture=
cleanup() {
  ip link set dev wlu1 down 2>/dev/null || true
  printf '%s' "$old" > /sys/module/firmware_class/parameters/path
  if [ -n "$capture" ]; then kill "$capture" 2>/dev/null || true; wait "$capture" 2>/dev/null || true; fi
}
trap cleanup EXIT
cat /sys/kernel/debug/usb/usbmon/1u > "$out/original-usbmon.txt" & capture=$!
printf '%s' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/read_status.py" > "$out/original-status.jsonl"
dmesg > "$out/original-kernel.log"
lsusb -v -d 7392:7811 > "$out/original-lsusb.txt"
cat "$out/original-status.jsonl" | head -1
tail -1 "$out/original-status.jsonl"
