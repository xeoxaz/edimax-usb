#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
lab="$root/crystallink"
label=${1:?Supply a new lowercase evidence label}
[[ "$label" =~ ^[a-z0-9_-]+$ ]] && [ "${#label}" -le 64 ] || exit 2
out="$lab/hardware/$label"
test ! -e "$out";mkdir "$out"
exec > >(tee "$out/run.log") 2>&1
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
capture=
load() {
  ip link set dev wlu1 down
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
  cp "$1" "$target";cmp "$1" "$target"
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
  sleep 2
  timeout 25 ip link set dev wlu1 up
}
check_status() {
  python "$root/read_status.py" > "$1"
  python - "$1" "$2" <<'PY'
import json,sys
r=[json.loads(x) for x in open(sys.argv[1])]
if not (r[0]['checksum_bit'] and r[0]['init_ready_bit']):
    raise AssertionError()
c=r[-1]['counts']; expected=('c650','c750') if sys.argv[2]=='stock' else ('9650','9750')
if not all((c.get(x, 0) > 0 for x in expected)):
    raise AssertionError()
if not not any((c.get(x, 0) for x in (('9650', '9750') if sys.argv[2] == 'stock' else ('c650', 'c750')))):
    raise AssertionError()
PY
}
cleanup() {
  rc=$?;set +e;failed=0
  load "$original" || failed=1
  check_status "$out/restored-status.jsonl" stock || failed=1
  ip link set dev wlu1 down || failed=1
  printf '%s\n' "$old" > /sys/module/firmware_class/parameters/path || failed=1
  test "$(cat /sys/module/firmware_class/parameters/path)" = "$old" || failed=1
  sha256sum -c "$out/production-module-before.sha256" || failed=1
  dmesg > "$out/kernel-final.log"
  if [ -n "$capture" ];then kill "$capture";wait "$capture";fi
  printf '%s\n' "$rc" > "$out/experiment-exit-code.txt"
  printf '%s\n' "$failed" > "$out/recovery-failed.txt"
  if [ "$failed" != 0 ];then exit 90;fi
  exit "$rc"
}
trap cleanup EXIT
printf '%s\n' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
iw reg get > "$out/regulatory.txt"
for n in 1 2 3 4 5 6;do
  if ((n % 2));then profile=stock;image="$original";else profile=patched;image="$candidate";fi
  label="trial-$n-$profile"
  load "$image"
  check_status "$out/$label-status.jsonl" "$profile"
  dmesg > "$out/$label-kernel-before.log"
  cat /sys/kernel/debug/usb/usbmon/1s > "$out/$label-usbmon-before.txt"
  cat /sys/kernel/debug/usb/usbmon/1u > "$out/$label-usbmon.txt" & capture=$!
  python "$lab/reliability/trial.py" "$profile" "$out/$label"
  kill "$capture";wait "$capture" || true;capture=
  cat /sys/kernel/debug/usb/usbmon/1s > "$out/$label-usbmon-after.txt"
  dmesg > "$out/$label-kernel-after.log"
done
python "$lab/reliability/summarize.py" "$out/trial-1-stock" "$out/trial-2-patched" "$out/trial-3-stock" "$out/trial-4-patched" "$out/trial-5-stock" "$out/trial-6-patched" > "$out/summary.json"
