param([Parameter(Mandatory=$true)][string]$PythonPath,[ValidatePattern('^[a-z0-9_-]+$')][string]$RunLabel='throughput-host')
$ErrorActionPreference='Stop'
$lab='C:\Lab\edimax-usb\firmware-research\native-extension'
$ruleName='EdimaxNativeLab-d504d40-53521'
$outputDirectory=Join-Path $lab $RunLabel
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null
$owned=$false
$serverProcess=$null
try {
    if(Get-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue){throw 'Refusing to overwrite an existing firewall rule'}
    New-NetFirewallRule -Name $ruleName -DisplayName 'Temporary Edimax throughput test' -Direction Inbound -Action Allow -Protocol TCP -LocalAddress 192.0.2.6 -LocalPort 53521 -RemoteAddress 192.0.2.3 -Profile Any | Out-Null
    $owned=$true
    $serverProcess=Start-Process -FilePath $PythonPath -WindowStyle Hidden -ArgumentList "$lab\throughput_server.py",'--host','192.0.2.6','--peer','192.0.2.3','--out',$outputDirectory -PassThru
    if(-not $serverProcess.WaitForExit(180000)){Stop-Process -Id $serverProcess.Id;throw 'Benchmark server exceeded its deadline'}
    if($serverProcess.ExitCode -ne 0){throw "Benchmark server exited with $($serverProcess.ExitCode)"}
} catch {
    $_.Exception.Message | Set-Content "$outputDirectory\host-error.txt"
} finally {
    if($owned){Remove-NetFirewallRule -Name $ruleName}
    'Temporary firewall rule removed; benchmark endpoint stopped.' | Set-Content "$outputDirectory\cleanup.txt"
}
