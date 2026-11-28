#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
out="$root/hardware-evidence"
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
candidate="$root/offline-analysis/heartbeat-tested.bin"
echo '10f6643c3b018b2601bdf5b0565292f8bb3f8805f7cedb05b3047809e4fd6787  '"$candidate" | sha256sum -c -
target=/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
old=$(cat /sys/module/firmware_class/parameters/path)
capture=
cleanup() {
  ip link set dev wlu1 down 2>/dev/null || true
  cp "$original" "$target"
  printf '%s' "$old" > /sys/module/firmware_class/parameters/path
  if [ -n "$capture" ]; then kill "$capture" 2>/dev/null || true; wait "$capture" 2>/dev/null || true; fi
}
trap cleanup EXIT
cat /sys/kernel/debug/usb/usbmon/1u > "$out/experiment-usbmon.txt" & capture=$!
printf '%s' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
ip link set dev wlu1 down
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$candidate" "$target"
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/read_status.py" > "$out/experiment-status.jsonl"
head -1 "$out/experiment-status.jsonl"
tail -1 "$out/experiment-status.jsonl"
ip link set dev wlu1 down
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$original" "$target"
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/read_status.py" > "$out/restored-status.jsonl"
head -1 "$out/restored-status.jsonl"
tail -1 "$out/restored-status.jsonl"
dmesg > "$out/experiment-kernel.log"
