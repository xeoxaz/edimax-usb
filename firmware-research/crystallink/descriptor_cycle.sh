#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
lab="$root/crystallink"
out="$lab/hardware"
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
candidate="$root/unified-extension/manifests/unified-v2.bin"
target=/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
test "$(cat /sys/bus/usb/devices/1-1/bcdDevice)" = 0200
test ! -e /sys/module/edimax_h2c
test ! -e /sys/module/rtl8192cu/parameters/edimax_report_once
echo "c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  $original" | sha256sum -c -
echo "edf34dfa20107fd48501f2cf7a937d85b7fef4e7ea6b325a5471f74851a75a42  $candidate" | sha256sum -c -
sha256sum "$(modinfo -n rtl8192cu)" > "$out/production-module-before.sha256"
old=$(cat /sys/module/firmware_class/parameters/path)
printf '%s\n' "$old" > "$out/firmware-path-before.txt"
load() {
  if [ -L /sys/bus/usb/devices/1-1:1.0/driver ]; then
    ip link set dev wlu1 down
    printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
  fi
  cp "$1" "$target"; cmp "$1" "$target"
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
  sleep 2
}
cleanup() {
  rc=$?;set +e;failed=0
  load "$original" || failed=1
  timeout 25 ip link set dev wlu1 up || failed=1
  python "$root/read_status.py" > "$out/descriptors-restored-status.jsonl" || failed=1
  ip link set dev wlu1 down || failed=1
  printf '%s\n' "$old" > /sys/module/firmware_class/parameters/path || failed=1
  sha256sum -c "$out/production-module-before.sha256" || failed=1
  python - "$out/descriptors-restored-status.jsonl" <<'PY'
import json,sys
r=[json.loads(x) for x in open(sys.argv[1])]
if not (r[0]['checksum_bit'] and r[0]['init_ready_bit']):
    raise AssertionError()
c = r[-1]['counts']
if not (c.get('c650', 0) and c.get('c750', 0)):
    raise AssertionError()
if not (not c.get('9650', 0) and (not c.get('9750', 0))):
    raise AssertionError()
PY
  if [ "$?" != 0 ] || [ "$failed" != 0 ]; then exit 90;fi
  printf '%s\n' "$rc" > "$out/descriptors-exit.txt"
  exit "$rc"
}
mkdir -p /mnt/wsl/edimax-firmware/rtlwifi
trap cleanup EXIT
printf '%s\n' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
python "$lab/descriptor_probe.py" "$out/01-driver-bound-down.json"
ip link set dev wlu1 down
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
python "$lab/descriptor_probe.py" "$out/02-driver-unbound-warm.json"
load "$original"
python "$lab/descriptor_probe.py" "$out/03-stock-before-interface-up.json"
timeout 25 ip link set dev wlu1 up
python "$lab/descriptor_probe.py" "$out/04-stock-running.json"
python "$root/read_status.py" > "$out/stock-status.jsonl"
load "$candidate"
timeout 25 ip link set dev wlu1 up
python "$lab/descriptor_probe.py" "$out/05-unified-running.json"
python "$root/read_status.py" > "$out/unified-status.jsonl"
lsusb -v -d 7392:7811 > "$out/lsusb-unified.txt"
dmesg > "$out/descriptors-kernel.log"
