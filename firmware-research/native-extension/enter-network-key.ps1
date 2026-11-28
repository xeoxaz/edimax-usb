# Local-only masked credential entry. Never prints or stores the passphrase.
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
$form = New-Object System.Windows.Forms.Form
$form.Text = 'Edimax test: REDACTED_NETWORK Wi-Fi key'
$form.ClientSize = New-Object System.Drawing.Size(510,155)
$form.StartPosition = 'CenterScreen'
$form.TopMost = $true
$label = New-Object System.Windows.Forms.Label
$label.Text = 'Enter the WPA2 key for REDACTED_NETWORK. It will stay in a root-only WSL file.'
$label.Location = New-Object System.Drawing.Point(14,15)
$label.Size = New-Object System.Drawing.Size(480,35)
$box = New-Object System.Windows.Forms.TextBox
$box.Location = New-Object System.Drawing.Point(14,54)
$box.Size = New-Object System.Drawing.Size(480,25)
$box.UseSystemPasswordChar = $true
$save = New-Object System.Windows.Forms.Button
$save.Text = 'Save locally'
$save.Location = New-Object System.Drawing.Point(284,105)
$save.Size = New-Object System.Drawing.Size(105,30)
$cancel = New-Object System.Windows.Forms.Button
$cancel.Text = 'Cancel'
$cancel.Location = New-Object System.Drawing.Point(399,105)
$cancel.Size = New-Object System.Drawing.Size(95,30)
$cancel.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
$form.CancelButton = $cancel
$form.AcceptButton = $save
$form.Controls.AddRange(@($label,$box,$save,$cancel))
$save.Add_Click({
    try {
        $secretText = $box.Text
        if ($secretText -match '^[0-9a-fA-F]{64}$') {
            $networkPsk = $secretText.ToLowerInvariant()
        } elseif ($secretText.Length -ge 8 -and $secretText.Length -le 63 -and $secretText -cmatch '^[\x20-\x7e]+$') {
            $salt = [System.Text.Encoding]::UTF8.GetBytes('REDACTED_NETWORK')
            $derive = New-Object System.Security.Cryptography.Rfc2898DeriveBytes($secretText,$salt,4096)
            try { $networkPsk = ([System.BitConverter]::ToString($derive.GetBytes(32))).Replace('-','').ToLowerInvariant() } finally { $derive.Dispose() }
        } else { throw 'Use an 8-63 character WPA2 passphrase or a 64-digit hexadecimal PSK.' }
        # Only the derived credential travels on stdin; it is not a process argument.
        $configText = "ctrl_interface=/run/wpa_supplicant`nupdate_config=0`nnetwork={`n    ssid=`"REDACTED_NETWORK`"`n    key_mgmt=WPA-PSK`n    psk=$networkPsk`n    scan_ssid=1`n}`n"
        $configText | & wsl.exe -d archlinux -u root --exec sh -c 'umask 077; mkdir -p /root/edimax-native-private; chmod 700 /root/edimax-native-private; cat > /root/edimax-native-private/REDACTED_NETWORK.conf; chmod 600 /root/edimax-native-private/REDACTED_NETWORK.conf'
        if ($LASTEXITCODE -ne 0) { throw 'Unable to save the credential in WSL.' }
        $box.Clear(); $secretText = $null; $networkPsk = $null; $configText = $null
        $form.DialogResult = [System.Windows.Forms.DialogResult]::OK
        $form.Close()
    } catch {
        [System.Windows.Forms.MessageBox]::Show($_.Exception.Message,'Credential entry') | Out-Null
    }
})
[void]$form.ShowDialog()
$box.Clear()
$form.Dispose()
