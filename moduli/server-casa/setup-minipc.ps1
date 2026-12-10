# Prima configurazione del mini PC "server di casa".
# Si lancia SUL MINI PC, da PowerShell aperto come amministratore, una volta sola:
#   powershell -ExecutionPolicy Bypass -File setup-minipc.ps1 -ChiavePubblica "C:\percorso\id_ed25519.pub"
# La chiave pubblica e' quella del PC da cui Vegapunk si colleghera' (file .pub, MAI la chiave privata).
# Cosa fa: rete di casa privata, accesso SSH solo dalla rete di casa con la tua chiave, desktop remoto,
# risposta al ping, mai in sospensione. Alla fine stampa l'indirizzo del mini PC.
param(
  [Parameter(Mandatory = $true)][string]$ChiavePubblica,
  [switch]$SenzaDesktopRemoto
)
$ErrorActionPreference = 'Continue'
$K = if (Test-Path $ChiavePubblica) { (Get-Content $ChiavePubblica -Raw).Trim() } else { $ChiavePubblica.Trim() }
if ($K -notmatch '^ssh-(ed25519|rsa) ') { Write-Host 'La chiave pubblica non sembra valida (deve iniziare con ssh-ed25519 o ssh-rsa).' -ForegroundColor Red; exit 1 }

Write-Host "1/5 Rete di casa come rete privata" -ForegroundColor Cyan
Get-NetConnectionProfile | Set-NetConnectionProfile -NetworkCategory Private

Write-Host "2/5 Accesso SSH (OpenSSH): puo' volerci qualche minuto..." -ForegroundColor Cyan
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0 | Out-Null
Start-Service sshd
Set-Service sshd -StartupType Automatic
Remove-NetFirewallRule -Name sshd-casa -ErrorAction SilentlyContinue
New-NetFirewallRule -Name sshd-casa -DisplayName 'OpenSSH (solo rete di casa)' -Direction Inbound -Protocol TCP -LocalPort 22 -RemoteAddress LocalSubnet -Action Allow | Out-Null
# per gli utenti amministratori Windows legge le chiavi da qui, non da ~\.ssh
$f = "$env:ProgramData\ssh\administrators_authorized_keys"
Set-Content -Path $f -Value $K -Encoding ascii
icacls $f /inheritance:r /grant "*S-1-5-32-544:F" /grant "*S-1-5-18:F" | Out-Null
New-Item -Path HKLM:\SOFTWARE\OpenSSH -Force | Out-Null
New-ItemProperty -Path HKLM:\SOFTWARE\OpenSSH -Name DefaultShell -Value "$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe" -PropertyType String -Force | Out-Null
Write-Host ("   ssh: " + (Get-Service sshd).Status)

if (-not $SenzaDesktopRemoto) {
  Write-Host "3/5 Desktop remoto" -ForegroundColor Cyan
  Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections -Value 0
  Enable-NetFirewallRule -Group '@FirewallAPI.dll,-28752' -ErrorAction SilentlyContinue
} else { Write-Host "3/5 Desktop remoto: lasciato com'e'" -ForegroundColor Cyan }

Write-Host "4/5 Risposta al ping (per vederlo in rete)" -ForegroundColor Cyan
Enable-NetFirewallRule -Name FPS-ICMP4-ERQ-In -ErrorAction SilentlyContinue

Write-Host "5/5 Mai in sospensione (schermo spento dopo 10 minuti)" -ForegroundColor Cyan
powercfg /change standby-timeout-ac 0
powercfg /change hibernate-timeout-ac 0
powercfg /change monitor-timeout-ac 10

# indirizzo nella rete di casa: il primo IPv4 della scheda collegata (niente indirizzi di prova o automatici)
$ip = (Get-NetIPAddress -AddressFamily IPv4 | Where-Object { $_.IPAddress -notlike '127.*' -and $_.IPAddress -notlike '169.254.*' -and $_.PrefixOrigin -ne 'WellKnown' } |
       Select-Object -First 1).IPAddress
Write-Host "FATTO. Nome del mini PC: $env:COMPUTERNAME - indirizzo: $ip - utente: $env:USERNAME" -ForegroundColor Green
Write-Host "Dal tuo PC prova:  ssh $env:USERNAME@$ip" -ForegroundColor Green
