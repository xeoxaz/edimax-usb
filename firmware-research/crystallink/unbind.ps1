$ErrorActionPreference = 'Stop'
$lab = 'C:\Lab\edimax-usb\firmware-research\crystallink'
$devices = & 'C:\Program Files\usbipd-win\usbipd.exe' list
if (-not ($devices -match '^2-3\s+7392:7811\s+')) { throw 'Edimax identity/bus changed; refusing unbind' }
& 'C:\Program Files\usbipd-win\usbipd.exe' unbind --busid 2-3 *> "$lab\unbind.log"
exit $LASTEXITCODE
