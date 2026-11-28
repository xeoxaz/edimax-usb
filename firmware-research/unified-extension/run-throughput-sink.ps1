param([Parameter(Mandatory=$true)][string]$PythonPath)
$ErrorActionPreference = 'Stop'
$lab = 'C:\Lab\edimax-usb\firmware-research\unified-extension'
$rule = 'EdimaxUnifiedLab-53521'
$out = Join-Path $lab ('throughput-host-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $out | Out-Null
$owned = $false
$proc = $null
try {
    if (Get-NetFirewallRule -Name $rule -ErrorAction SilentlyContinue) { throw 'Existing rule: refusing to overwrite or remove it' }
    New-NetFirewallRule -Name $rule -DisplayName 'Temporary Edimax unified test' -Direction Inbound -Action Allow -Protocol TCP -LocalAddress 192.0.2.6 -LocalPort 53521 -RemoteAddress 192.0.2.3 -Profile Any | Out-Null
    $owned = $true
    $script = Join-Path $lab 'throughput_sink.py'
    $sinkArgs = @(('"{0}"' -f $script), '--out', ('"{0}"' -f $out))
    $proc = Start-Process -FilePath $PythonPath -WindowStyle Hidden -ArgumentList $sinkArgs -PassThru -RedirectStandardOutput (Join-Path $out 'stdout.txt') -RedirectStandardError (Join-Path $out 'stderr.txt')
    if (-not $proc.WaitForExit(605000)) { throw 'Sink exceeded deadline' }
    $proc.WaitForExit()
    $proc.Refresh()
    $observedExit = $proc.ExitCode
    $records = @(Get-Content -LiteralPath (Join-Path $out 'server-transfers.jsonl') | ForEach-Object { $_ | ConvertFrom-Json })
    if ($records.Count -ne 4 -or @($records | Where-Object { $_.error -or $_.bytes -ne 2097152 -or $_.sha256 -ne '91d3beb88a9b2f778a6c44a1c53b63d3c79931845a9aef84b3fb414610bd1938' }).Count) { throw 'Receiver did not verify all four bounded transfers' }
    if ((Get-Item -LiteralPath (Join-Path $out 'stderr.txt')).Length -ne 0) { throw 'Sink reported an error on stderr' }
    if ($null -ne $observedExit -and $observedExit -ne 0) { throw "Sink exited with $observedExit" }
    @{ObservedExitCode=$observedExit;VerifiedTransfers=$records.Count;ExitCodeAvailable=($null -ne $observedExit)} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'completion-observation.json')
} catch {
    $_.Exception.Message | Set-Content -LiteralPath (Join-Path $out 'host-error.txt')
    throw
} finally {
    if ($proc -and -not $proc.HasExited) { Stop-Process -Id $proc.Id -ErrorAction SilentlyContinue; $proc.WaitForExit() }
    if ($owned) { Remove-NetFirewallRule -Name $rule -ErrorAction Stop }
    'Owned sink stopped and owned firewall rule removed if created.' | Set-Content -LiteralPath (Join-Path $out 'cleanup.txt')
}
