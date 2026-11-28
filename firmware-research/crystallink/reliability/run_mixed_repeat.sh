#!/bin/bash
# Derived from immutable unified hardware_unified.sh; see mixed-derivation.json.
# Only a new evidence label is accepted: production driver, unified-v2, no TCP.
set -euo pipefail
root=/mnt/c/Lab/edimax-usb/firmware-research
lab="$root/unified-extension"
native="$root/native-extension"
label=${1:?Supply a new evidence label}
test "$#" -eq 1 || { echo "Usage: run_mixed_repeat.sh NEW_LABEL" >&2; exit 2; }
mode=association
driver_mode=production
firmware_profile=unified-v2
workload=normal
case "$workload" in normal|throughput) ;; *) exit 2;; esac
case "$firmware_profile" in unified-v1|unified-v2) ;; *) exit 2;; esac
case "$mode" in association) ;; *) exit 2;; esac
case "$driver_mode" in production|ccx) ;; *) exit 2;; esac
if [ "$driver_mode" = ccx ]; then test "$mode" = association; fi
if [ "$mode" = association ]; then test -s /root/edimax-native-private/REDACTED_NETWORK.conf; fi
[[ "$label" =~ ^[a-z0-9_-]+$ ]] && [ "${#label}" -le 64 ] || exit 2
out="$root/crystallink/hardware/$label"
test ! -e "$out"
test ! -e /sys/module/edimax_h2c
test "$(cat /sys/bus/usb/devices/1-1/idVendor)" = 7392
test "$(cat /sys/bus/usb/devices/1-1/idProduct)" = 7811
test "$(cat /sys/bus/usb/devices/1-1/bcdDevice)" = 0200
test ! -e /sys/module/rtl8192cu/parameters/edimax_report_once
mkdir "$out"
exec > >(tee "$out/run.log") 2>&1
python - "$root" "$root/crystallink/reliability/mixed-derivation.json" <<'PYVERIFY'
import hashlib, json, sys
from pathlib import Path
root = Path(sys.argv[1])
m = json.loads(Path(sys.argv[2]).read_text())
for item in m['source_files']:
    if not hashlib.sha256((root / item['path']).read_bytes()).hexdigest() == item['sha256']:
        raise AssertionError(item['path'])
print('Immutable source files verified')
PYVERIFY
cp "$root/crystallink/reliability/mixed-derivation.json" "$out/source-derivation.json"
original="$root/backups/2026-11-02-windows-baseline/linux-originals/rtl8192cufw_TMSC.bin"
candidate="$lab/manifests/$firmware_profile.bin"
echo "c083f2db36ef33d0ffffc979aba1d40f55fa9dc38dce50f26e0108a21c080286  $original" | sha256sum -c -
python - "$candidate" "$lab/manifests/$firmware_profile.json" "$original" <<'PY'
import hashlib, json, sys
from pathlib import Path
b = Path(sys.argv[1]).read_bytes()
m = json.loads(Path(sys.argv[2]).read_text())
o = Path(sys.argv[3]).read_bytes()
if not hashlib.sha256(b).hexdigest() == m['image_sha256']:
    raise AssertionError()
if not b[32 + 24371 - 16384:32 + 24484 - 16384] == o[32 + 24371 - 16384:32 + 24484 - 16384]:
    raise AssertionError()
PY
cp "$lab/manifests/$firmware_profile.json" "$out/loaded-manifest.json"
old=$(cat /sys/module/firmware_class/parameters/path)
printf '%s\n' "$old" > "$out/firmware-path-before.txt"
cat /proc/sys/kernel/tainted > "$out/kernel-taint-before.txt"
target=/mnt/wsl/edimax-firmware/rtlwifi/rtl8192cufw_TMSC.bin
mkdir -p /mnt/wsl/edimax-firmware/rtlwifi
work=$(mktemp -d /tmp/edimax-native-XXXXXX)
capture=
helper_loaded=0
cu_replaced=0
production_module=$(modinfo -n rtl8192cu)
sha256sum "$production_module" > "$out/production-module-before.sha256"
load_image() {
  ip link set dev wlu1 down || return
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/unbind || return
  cp "$1" "$target" || return
  cmp "$1" "$target" || return
  printf '%s' 1-1:1.0 > /sys/bus/usb/drivers/rtl8192cu/bind || return
  sleep 2
  timeout 25 ip link set dev wlu1 up
}
cleanup() {
  local experiment_rc=$? failed=0
  set +e
  if [ "$helper_loaded" = 1 ]; then rmmod edimax_h2c || failed=1; fi
  if [ "$cu_replaced" = 1 ]; then
    ip link set dev wlu1 down 2>/dev/null
    if [ -e /sys/module/rtl8192cu ]; then rmmod rtl8192cu || failed=1; fi
    cp "$original" "$target" || failed=1
    modprobe rtl8192cu || failed=1
    sleep 2
    timeout 25 ip link set dev wlu1 up || failed=1
    test ! -e /sys/module/rtl8192cu/parameters/edimax_report_once || failed=1
  else
    load_image "$original" || failed=1
  fi
  sha256sum -c "$out/production-module-before.sha256" || failed=1
  python "$root/read_status.py" > "$out/restored-status.jsonl" || failed=1
  ip link set dev wlu1 down || failed=1
  printf '%s\n' "$old" > /sys/module/firmware_class/parameters/path || failed=1
  test "$(cat /sys/module/firmware_class/parameters/path)" = "$old" || failed=1
  cat /sys/kernel/debug/usb/usbmon/1s > "$out/usbmon-statistics-after.txt"
  if [ -n "$capture" ]; then kill "$capture" 2>/dev/null; wait "$capture" 2>/dev/null; fi
  cp -a "$work/." "$out/" || failed=1
  dmesg > "$out/kernel.log"
  cat /proc/sys/kernel/tainted > "$out/kernel-taint-after.txt"
  printf '%s\n' "$experiment_rc" > "$out/experiment-exit-code.txt"
  python - "$out/restored-status.jsonl" <<'PY'
import json, sys
from pathlib import Path
r = [json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]
if not (r[0]['checksum_bit'] and r[0]['init_ready_bit']):
    raise AssertionError()
c = r[-1]['counts']
if not (c.get('c650', 0) > 0 and c.get('c750', 0) > 0):
    raise AssertionError()
if not (not c.get('9650', 0) and (not c.get('9750', 0))):
    raise AssertionError()
print('Stock restoration verified; helper unloaded')
PY
  local checked=$?
  if [ "$checked" != 0 ] || [ "$failed" != 0 ]; then echo 'Recovery failure: stop experiments' >&2;exit 90;fi
  exit "$experiment_rc"
}
trap cleanup EXIT
modprobe usbmon
cat /sys/kernel/debug/usb/usbmon/1s > "$out/usbmon-statistics-before.txt"
cat /sys/kernel/debug/usb/usbmon/1u > "$work/usbmon.txt" & capture=$!
printf '%s\n' /mnt/wsl/edimax-firmware > /sys/module/firmware_class/parameters/path
if [ "$driver_mode" = ccx ]; then
  python - "$native/driver-ccx/rtl8192cu-experimental.ko" "$native/driver-ccx/validation.json" <<'PY'
import hashlib, json, sys
from pathlib import Path
if not hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest() == json.loads(Path(sys.argv[2]).read_text())['sha256']:
    raise AssertionError()
p = Path('/sys/bus/usb/drivers/rtl8192cu')
if not sorted((x.name for x in p.iterdir() if ':' in x.name)) == ['1-1:1.0']:
    raise AssertionError('Another CU device is bound')
PY
  ip link set dev wlu1 down
  rmmod rtl8192cu
  cu_replaced=1
  cp "$original" "$target"
  insmod "$native/driver-ccx/rtl8192cu-experimental.ko"
  sleep 2
  test -e /sys/module/rtl8192cu/parameters/edimax_report_once
fi
load_image "$original"
python "$root/read_status.py" > "$out/stock-status.jsonl"
iw reg get > "$out/regulatory.txt"
if [ "$mode" = scan ]; then
  set +e
  timeout 35 iw dev wlu1 scan > "$out/stock-scan.txt" 2> "$out/stock-scan-stderr.txt"
  printf '%s\n' "$?" > "$out/stock-scan-exit.txt"
  set -e
else
  python "$lab/exercise_association.py" stock "$work/stock-association" "$driver_mode" "$workload" "$firmware_profile"
fi
modinfo "$native/driver/edimax_h2c.ko" > "$out/helper-module.txt"
sha256sum "$native/driver/edimax_h2c.ko" >> "$out/helper-module.txt"
insmod "$native/driver/edimax_h2c.ko" ifname=wlu1
helper_loaded=1
python - "$out/kernel-taint-before.txt" <<'PY'
import sys
from pathlib import Path
before = int(Path(sys.argv[1]).read_text())
after = int(Path('/proc/sys/kernel/tainted').read_text())
if not not after & ~(before | 4096):
    raise AssertionError(f'Unexpected kernel taint: {before} -> {after}')
PY
load_image "$candidate"
python "$root/read_status.py" > "$out/experimental-status.jsonl"
python - "$out/experimental-status.jsonl" <<'PY'
import json, sys
from pathlib import Path
r = [json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]
if not (r[0]['checksum_bit'] and r[0]['init_ready_bit']):
    raise AssertionError()
c = r[-1]['counts']
if not (c.get('9650', 0) > 0 and c.get('9750', 0) > 0):
    raise AssertionError()
print('Native extension heartbeat verified')
PY
if [ "$mode" = scan ]; then
  python "$native/exercise_native.py" "$work/live"
else
  python "$lab/exercise_association.py" native "$work/native-association" "$driver_mode" "$workload" "$firmware_profile"
fi
