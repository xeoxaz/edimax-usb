#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
out="$root/memory-experiments/roundtrip-96-evidence"
mkdir -p "$out"
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
candidate="$root/memory-experiments/stack-roundtrip-96.bin"
echo '674b97c85977398c24481786f0edd6c9c41d4c22c2a5b50088608a1ec7b47b94  '"$candidate" | sha256sum -c -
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
