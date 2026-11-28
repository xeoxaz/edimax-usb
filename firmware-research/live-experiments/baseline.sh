#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
out="$root/live-experiments/baseline"
test ! -e "$out"
mkdir -p "$out" /mnt/wsl/edimax-firmware/rtlwifi
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
echo "c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  $original" | sha256sum -c -
old=$(cat /sys/module/firmware_class/parameters/path)
trap 'ip link set dev wlu1 down; printf "%s\n" "$old" > /sys/module/firmware_class/parameters/path' EXIT
printf '%s' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$original" /mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/read_status.py" > "$out/stock-status.jsonl"
python - "$root/live-experiments" > "$out/mailbox.jsonl" <<'PY'
import sys,json,time
sys.path.insert(0,sys.argv[1])
from edimaxctl import USB
usb=USB()
try:
    for i in range(200):
        print(json.dumps({'time':time.time(),'frame':usb.read(0x1a0,10).hex(),'flag':usb.read(0x1af,1).hex()}),flush=True)
        time.sleep(.01)
finally: usb.close()
PY
uname -a > "$out/kernel-version.txt"
modinfo rtl8192cu > "$out/module.txt"
sha256sum "$(modinfo -n rtl8192cu)" >> "$out/module.txt"
dmesg > "$out/kernel.log"
tail -1 "$out/stock-status.jsonl"
head -1 "$out/mailbox.jsonl"
