# Ouvre le VPN a tous, et la plateforme aux seuls joueurs du VPN.
# A lancer dans PowerShell en administrateur :
#   powershell -ExecutionPolicy Bypass -File vpn\pare-feu.ps1
#   powershell -ExecutionPolicy Bypass -File vpn\pare-feu.ps1 -Supprimer
#Requires -RunAsAdministrator
param([switch]$Supprimer)
$ErrorActionPreference = 'Stop'

Get-NetFirewallRule -Group 'CTF' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
if ($Supprimer) { Write-Host 'Regles CTF supprimees.'; return }

New-NetFirewallRule -Group 'CTF' -DisplayName 'CTF - VPN WireGuard' -Direction Inbound `
    -Action Allow -Protocol UDP -LocalPort 51820 | Out-Null
New-NetFirewallRule -Group 'CTF' -DisplayName 'CTF - Plateforme (VPN seulement)' -Direction Inbound `
    -Action Allow -Protocol TCP -LocalPort 8000,8001 -LocalAddress 10.66.0.1 `
    -RemoteAddress 10.66.0.0/24 | Out-Null
Write-Host 'Pare-feu pret : VPN sur UDP 51820, plateforme reservee au reseau 10.66.0.0/24.'
