# Configurazione "da server" del mini PC. Si lancia sul mini PC come amministratore (anche via SSH), dopo setup-minipc.ps1:
#   powershell -ExecutionPolicy Bypass -File config-server.ps1 -NomeServer mio-server
# Obiettivo: mai dormire, orologio preciso, riavvii solo a orario fisso, rete sempre attiva.
param(
  [string]$NomeServer = '',          # nuovo nome del PC (vuoto = lascia quello attuale)
  [int]$OraAggiornamenti = 4,        # Windows Update installa e riavvia solo a quest'ora
  [string]$ServerOra = '0.pool.ntp.org,0x9 1.pool.ntp.org,0x9 time.windows.com,0x9'
)
$ErrorActionPreference = 'Continue'
function Passo($t) { Write-Output "== $t" }

Passo 'Alimentazione: Bilanciato (consuma poco), niente sospensione, ibernazione o avvio rapido'
powercfg /setactive SCHEME_BALANCED
foreach ($x in 'standby-timeout-ac','hibernate-timeout-ac','disk-timeout-ac') { powercfg /change $x 0 }
powercfg /change monitor-timeout-ac 10
powercfg /hibernate off
New-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -Value 0 -PropertyType DWord -Force | Out-Null
# sospensione selettiva USB off, risparmio PCIe (ASPM) off
powercfg /setacvalueindex SCHEME_CURRENT 2a737441-1930-4402-8d77-b2bebba308a3 48e6b7a6-50f5-4782-a5d4-53bb8f07e226 0
powercfg /setacvalueindex SCHEME_CURRENT 501a4d13-42af-4429-9fd1-a8218c268e20 ee12f906-d277-404b-b6da-e5fa1a576df5 0
powercfg /setactive SCHEME_CURRENT

Passo 'Scheda di rete: mai spenta per risparmio energetico'
Get-NetAdapter -Physical | Where-Object Status -eq 'Up' | ForEach-Object {
  Set-NetAdapterPowerManagement -Name $_.Name -AllowComputerToTurnOffDevice Disabled -ErrorAction SilentlyContinue
  foreach ($p in 'Energy-Efficient Ethernet','Green Ethernet','Power Saving Mode','Advanced EEE','Gigabit Lite') {
    $v = Get-NetAdapterAdvancedProperty -Name $_.Name -DisplayName $p -ErrorAction SilentlyContinue
    if ($v) { Set-NetAdapterAdvancedProperty -Name $_.Name -DisplayName $p -DisplayValue 'Disabled' -ErrorAction SilentlyContinue }
  }
}

Passo 'Orologio: sincronizzazione automatica ogni ora'
Set-Service w32time -StartupType Automatic
Start-Service w32time
w32tm /config /manualpeerlist:"$ServerOra" /syncfromflags:manual /update | Out-Null
Set-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Services\W32Time\TimeProviders\NtpClient' -Name SpecialPollInterval -Value 3600
# su Windows il servizio parte solo "a richiesta": lo rendo automatico anche dopo i riavvii
sc.exe triggerinfo w32time delete | Out-Null
Restart-Service w32time
w32tm /resync /force | Out-Null

Passo "Windows Update: installa e riavvia solo alle $($OraAggiornamenti):00"
$wu = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU'
New-Item $wu -Force | Out-Null
foreach ($kv in @{AUOptions=4; ScheduledInstallDay=0; ScheduledInstallTime=$OraAggiornamenti; NoAutoUpdate=0; AlwaysAutoRebootAtScheduledTime=1; AlwaysAutoRebootAtScheduledTimeMinutes=15}.GetEnumerator()) {
  New-ItemProperty $wu -Name $kv.Key -Value $kv.Value -PropertyType DWord -Force | Out-Null }
$ux = 'HKLM:\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings'
New-ItemProperty $ux -Name ActiveHoursStart -Value 6 -PropertyType DWord -Force | Out-Null
New-ItemProperty $ux -Name ActiveHoursEnd -Value 23 -PropertyType DWord -Force | Out-Null

Passo 'Niente app pubblicitarie installate da sole'
$cc = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\CloudContent'
New-Item $cc -Force | Out-Null
New-ItemProperty $cc -Name DisableWindowsConsumerFeatures -Value 1 -PropertyType DWord -Force | Out-Null

Passo 'Registri di sistema piu grandi (per capire eventuali problemi)'
foreach ($l in 'System','Application') { wevtutil sl $l /ms:67108864 }

if ($NomeServer -and $env:COMPUTERNAME -ne $NomeServer.ToUpper()) {
  Passo "Nome: $NomeServer (attivo dopo il riavvio)"
  Rename-Computer -NewName $NomeServer -Force -WarningAction SilentlyContinue
}

Passo 'Controllo'
powercfg /getactivescheme
powercfg /a | Select-Object -First 6
w32tm /query /status | Select-String 'Origine|Source|Ultima|Last'
Get-NetAdapterPowerManagement | Select-Object Name, AllowComputerToTurnOffDevice | Format-Table -AutoSize | Out-String
