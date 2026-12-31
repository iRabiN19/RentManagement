# Allow phones on the same private Wi-Fi network to reach the RentApp API on TCP 8443.
#
# Usage (run once in an Administrator PowerShell):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup_firewall.ps1
# To remove the rule again:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup_firewall.ps1 -Remove
#
# The rule allows inbound TCP 8443 on the Private profile only, not on Public networks.

param(
    [switch]$Remove,
    [int]$Port = 8443
)

$RuleName = "RentApp Desktop"

$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Host "This script needs Administrator rights." -ForegroundColor Red
    Write-Host "Open PowerShell as Administrator and run the command again."
    exit 1
}

$existing = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue

if ($Remove) {
    if ($null -eq $existing) {
        Write-Host "Rule '$RuleName' is not present. Nothing to remove."
    } else {
        Remove-NetFirewallRule -DisplayName $RuleName
        Write-Host "Removed rule '$RuleName'."
    }
    exit 0
}

if ($null -ne $existing) {
    Set-NetFirewallRule -DisplayName $RuleName -Enabled True
    Write-Host "Rule '$RuleName' already exists. It is enabled."
    exit 0
}

New-NetFirewallRule `
    -DisplayName $RuleName `
    -Direction Inbound `
    -Action Allow `
    -Protocol TCP `
    -LocalPort $Port `
    -Profile Private | Out-Null
Write-Host "Added rule '$RuleName': allow inbound TCP $Port on the Private network."
Write-Host "Phones on the same Wi-Fi can now reach the PC on port $Port."
