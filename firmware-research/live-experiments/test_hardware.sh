#!/bin/bash
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
lab="$root/live-experiments"
version=${1:-1}
case "$version" in 1|2) ;; *) exit 2;; esac
run_label=${2:-0$version}
[[ "$run_label" =~ ^[a-z0-9_-]+$ ]] && [ "${#run_label}" -le 64 ] || exit 2
out="$lab/hardware-$run_label"
test ! -e "$out"
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
test "$(basename "$(readlink /sys/bus/usb/devices/1-1:1.0/driver)")" = rtl8192cu
mkdir "$out"
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
candidate="$lab/OFFLINE_ONLY_mailbox.bin"
manifest="$lab/offline-manifest.json"
if [ "$version" = 2 ]; then candidate="$lab/OFFLINE_ONLY_mailbox_vm.bin"; manifest="$lab/offline-manifest-vm.json"; fi
cp "$manifest" "$out/loaded-manifest.json"
python - "$candidate" "$manifest" <<'PY'
import hashlib,json,sys,struct,functools
from pathlib import Path
b=Path(sys.argv[1]).read_bytes();m=json.loads(Path(sys.argv[2]).read_text())
if not hashlib.sha256(b).hexdigest() == m['experimental_sha256']:
    raise AssertionError()
if not (len(b) <= 16384 and len(b) - 32 == struct.unpack_from('<H', b, 12)[0]):
    raise AssertionError()
if not functools.reduce(int.__xor__, (v[0] for v in struct.iter_unpack('<H', b[32:])), 0) == 0:
    raise AssertionError()
PY
echo "c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  $original" | sha256sum -c -
target=/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
old=$(cat /sys/module/firmware_class/parameters/path)
printf '%s\n' "$old" > "$out/firmware-path-before.txt"
capture=
capture_file=$(mktemp /tmp/edimax-usbmon-XXXXXX)
cleanup() {
  local experiment_rc=$?
  set +e
  local failed=0
  ip link set dev wlu1 down || failed=1
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind || failed=1
  cp "$original" "$target" || failed=1
  cmp "$original" "$target" || failed=1
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind || failed=1
  sleep 2
  timeout 25 ip link set dev wlu1 up || failed=1
  python "$root/read_status.py" > "$out/restored-status.jsonl" || failed=1
  tail -1 "$out/restored-status.jsonl"
  ip link set dev wlu1 down || failed=1
  printf '%s\n' "$old" > /sys/module/firmware_class/parameters/path || failed=1
  test "$(cat /sys/module/firmware_class/parameters/path)" = "$old" || failed=1
  dmesg > "$out/kernel.log"
  cat /sys/kernel/debug/usb/usbmon/1s > "$out/usbmon-statistics-after.txt"
  if [ -n "$capture" ]; then kill "$capture" 2>/dev/null; wait "$capture" 2>/dev/null; fi
  cp "$capture_file" "$out/usbmon.txt" || failed=1
  printf '%s\n' "$experiment_rc" > "$out/experiment-exit-code.txt"
  python - "$out/restored-status.jsonl" <<'PY'
import json,sys
from pathlib import Path
r=[json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]
if not (r[0]['checksum_bit'] and r[0]['init_ready_bit']):
    raise AssertionError()
if not (r[-1]['counts'].get('c650', 0) > 0 and r[-1]['counts'].get('c750', 0) > 0):
    raise AssertionError()
if not (r[-1]['counts'].get('9650', 0) == 0 and r[-1]['counts'].get('9750', 0) == 0):
    raise AssertionError()
print('STOCK RESTORATION VERIFIED')
PY
  local restore_rc=$?
  if [ "$restore_rc" != 0 ] || [ "$failed" != 0 ]; then echo 'RESTORATION FAILURE: stop all experiments' >&2; exit 90; fi
  exit "$experiment_rc"
}
trap cleanup EXIT
modprobe usbmon
cat /sys/kernel/debug/usb/usbmon/1s > "$out/usbmon-statistics-before.txt"
cat /sys/kernel/debug/usb/usbmon/1u > "$capture_file" & capture=$!
printf '%s' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
ip link set dev wlu1 down
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind
cp "$candidate" "$target"
printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind
sleep 2
timeout 25 ip link set dev wlu1 up
python "$root/read_status.py" > "$out/experimental-status.jsonl"
python - "$out/experimental-status.jsonl" <<'PY'
import json,sys
from pathlib import Path
r=[json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]
if not (r[0]['checksum_bit'] and r[0]['init_ready_bit']):
    raise AssertionError()
if not (r[-1]['counts'].get('9650', 0) > 0 and r[-1]['counts'].get('9750', 0) > 0):
    raise AssertionError()
if not (r[-1]['counts'].get('c650', 0) == 0 and r[-1]['counts'].get('c750', 0) == 0):
    raise AssertionError()
print('EXPERIMENTAL HEARTBEAT VERIFIED')
PY
python "$lab/exercise_live.py" "$out" "$version"
