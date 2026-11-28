#!/bin/bash
set -euo pipefail
base=/root/edimax-native-build
artifact=/mnt/c/Lab/edimax-usb/firmware-research/native-extension/driver-ccx
kernel=$base/linux
source=$base/driver-source/rtlwifi
[ "$(git -C "$kernel" rev-parse HEAD)" = d504d40ab83839cb61942a812a99d183c42227b9 ]
[ ! -e "$source" ] || { echo "Refusing to overwrite existing isolated source tree" >&2; exit 1; }
mkdir -p "$base/driver-source"
cp -a "$kernel/drivers/net/wireless/realtek/rtlwifi" "$source"
patch -d "$source" -p1 < "$artifact/ccx.patch"
make -C "$kernel" -j4 LOCALVERSION= M="$source/rtl8192cu" CONFIG_RTL8192CU=m rtl8192cu.o
python "$artifact/generate-symvers.py"
make -C "$kernel" -j4 LOCALVERSION= M="$source/rtl8192cu" CONFIG_RTL8192CU=m KBUILD_EXTRA_SYMBOLS="$base/ccx-runtime-imports.symvers" modules
cp "$source/rtl8192cu/rtl8192cu.ko" "$artifact/rtl8192cu-experimental.ko"
python "$artifact/validate.py"
