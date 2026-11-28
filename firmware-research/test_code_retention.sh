#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
name=${1:?supply exact built experiment name}
case "$name" in code-table-16-0|code-table-16-1|code-table-32-0|code-table-32-1) ;; *) exit 2;; esac
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
out="$root/retention-experiments/$name-evidence"
test ! -e "$out"; mkdir -p "$out" /mnt/wsl/edimax-firmware/rtlwifi
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
candidate="$root/retention-experiments/$name.bin"
metadata="$root/retention-experiments/$name.json"
python - "$candidate" "$metadata" <<'PY'
import hashlib,json,sys
from pathlib import Path
if not hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() == json.loads(Path(sys.argv[2]).read_text())['sha256']:
    raise AssertionError()
PY
echo 'c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  '"$original" | sha256sum -c -
target=/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
old=$(cat /sys/module/firmware_class/parameters/path)
capture=
cleanup() {
  set +e
  ip link set dev wlu1 down
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
  cp "$original" "$target"
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
  sleep 2
  timeout 25 ip link set dev wlu1 up
  python "$root/read_status.py" > "$out/restored-status.jsonl"
  tail -1 "$out/restored-status.jsonl"
  ip link set dev wlu1 down
  printf '%s' "$old" > /sys/module/firmware_class/parameters/path
  dmesg > "$out/kernel.log"
  if [ -n "$capture" ]; then kill "$capture" 2>/dev/null; wait "$capture" 2>/dev/null; fi
}
trap cleanup EXIT
cat /sys/kernel/debug/usb/usbmon/1u > "$out/usbmon.txt" & capture=$!
printf '%s' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
ip link set dev wlu1 down
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$candidate" "$target"
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/sample_code_table.py" "$metadata" > "$out/early.jsonl"
tail -1 "$out/early.jsonl"
sleep 20
python "$root/sample_code_table.py" "$metadata" > "$out/late.jsonl"
tail -1 "$out/late.jsonl"
