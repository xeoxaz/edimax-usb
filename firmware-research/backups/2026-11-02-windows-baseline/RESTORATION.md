# Recovery and baseline

Captured 2026-11-02. Device: USB\VID_7392&PID_7811\REDACTED_SERIAL, USB REV_0200. Windows device name: 150Mbps Wireless 802.11bgn Nano USB Adapter. Driver: Microsoft 1027.4.630.2015, rtwlanu_oldic.inf, service RtlWlanu_OldIC. Baseline device status OK; Wi-Fi disconnected; Ethernet up. USB revision does not identify the silicon cut.

## Archive contents

- `windows-driver-store/rtwlanu_oldic.inf_amd64_de1bf895eba0afa5/` contains the installed Driver Store INF, PNF, and SYS. No standalone catalog was present in this directory.
- `windows-active-files/` contains copies of the active INF and SYS; the copied SYS signature validated.
- `linux-originals/` contains A, B, TMSC, and generic upstream files. Their choice for this hardware is not yet known.
- `baseline/` contains read-only Windows device, driver, network, advanced settings, and device registry captures. This is not a backup of device ROM, RAM firmware, EEPROM or eFuse. Registry content may contain device-specific information.
- `SHA256.csv` contains hashes of archive files except itself; hashes alone do not ensure reinstallability.

## Windows restoration

No driver was changed. If a later test has taken the USB device away from Windows, detach it from the guest, remove USB power by unplugging, then reconnect it to Windows. Inspect Device Manager and confirm the same device, driver version, and status against `baseline/`. Do not copy SYS or registry files directly into Windows. If Windows does not automatically bind its original in-box package, use Device Manager to select the existing signed driver in the Windows Driver Store. An administrator may attempt `pnputil /add-driver "<archive>\windows-driver-store\rtwlanu_oldic.inf_amd64_de1bf895eba0afa5\rtwlanu_oldic.inf" /install` after replacing `<archive>` with this folder, but this in-box package has no standalone catalog in the archived folder, so independent installation from the copy is not verified and can be rejected. Use Windows component repair or installation media to recover missing system components if needed. Do not import the registry backup blindly. Full Wi-Fi connectivity was not tested in the baseline.

## Linux restoration after a future experiment

No Linux driver or firmware was modified in this investigation. Before any later test, identify the actual selected variant and back up the test environment original file, record its path/hash and initramfs contents, and keep an independent management connection. If an image is replaced in a test environment, restore that environment-specific original file and any affected initramfs using the distribution's documented procedure, then remove USB power, reconnect and check the driver logs and baseline. The candidate files here are upstream references; none is yet proven to be this device's selected image. No recovery has been tested.
