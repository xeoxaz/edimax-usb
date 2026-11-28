$ErrorActionPreference = 'Stop'
$lab = 'C:\Lab\edimax-usb\firmware-research\crystallink'
$instance = 'USB\VID_7392&PID_7811\REDACTED_SERIAL'
$device = Get-PnpDevice -InstanceId $instance
$problem = (Get-PnpDeviceProperty -InstanceId $instance -KeyName DEVPKEY_Device_ProblemCode).Data
$driver = Get-CimInstance Win32_PnPSignedDriver | Where-Object { $_.DeviceID -eq $instance }
$adapters = @(Get-NetAdapter -Name Ethernet,Wi-Fi | Select-Object Name,Status,InterfaceDescription,DriverVersion)
$usb = & 'C:\Program Files\usbipd-win\usbipd.exe' list
$usb | Set-Content "$lab\usbipd-final.txt"
$checks = @(Import-Csv "$lab\..\backups\2026-11-02-windows-baseline\SHA256.csv" | ForEach-Object {
    $actual = (Get-FileHash -LiteralPath $_.Path -Algorithm SHA256).Hash
    [pscustomobject]@{Path=$_.Path;Expected=$_.Hash;Actual=$actual;Match=$actual -eq $_.Hash}
})
$checks | ConvertTo-Json -Depth 4 | Set-Content "$lab\backup-final.json"
$result = [pscustomobject]@{
    Timestamp=(Get-Date -Format o)
    Device=($device | Select-Object Status,FriendlyName,InstanceId)
    ProblemCode=$problem
    Driver=($driver | Select-Object DriverVersion,InfName,DriverProviderName)
    Adapters=$adapters
    BackupFilesVerified=$checks.Count
    BackupMatches=(@($checks | Where-Object {-not $_.Match}).Count -eq 0)
    UsbNotShared=[bool]($usb -match '^2-3\s+7392:7811\s+.*Not shared$')
}
$result | ConvertTo-Json -Depth 6 | Set-Content "$lab\windows-final.json"
if ($device.Status -ne 'OK' -or $problem -ne 0 -or $driver.DriverVersion -ne '1027.4.630.2015' -or $driver.InfName -ne 'rtwlanu_oldic.inf') {throw 'Original Windows device state not verified'}
if (-not $result.UsbNotShared -or -not $result.BackupMatches -or $checks.Count -ne 17) {throw 'USB ownership or archive verification failed'}
if (($adapters | Where-Object Name -eq Ethernet).Status -ne 'Up') {throw 'Independent Ethernet is not Up'}
$result | ConvertTo-Json -Depth 6
