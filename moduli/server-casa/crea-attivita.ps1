# Crea (o aggiorna) un'attivita' pianificata di Windows per le automazioni di casa.
# Si lancia sul server come amministratore. Nel file non c'e' nessun utente scritto: usa l'utente che lo lancia,
# con accesso "S4U" (l'attivita' gira anche quando nessuno e' collegato e non serve salvare la password).
# Limite di S4U: l'attivita' non puo' aprire cartelle condivise di rete; internet e i file locali funzionano.
#
# Esempi (cambia i percorsi con i tuoi):
#   # sentinella ogni 15 minuti
#   .\crea-attivita.ps1 -Nome 'Vegapunk Sentinella Casa' -Programma 'C:\Program Files\Python312\pythonw.exe' `
#       -Argomenti "`"$env:USERPROFILE\server-casa\sentinella-casa.py`"" -OgniMinuti 15
#   # skill Alexa all'avvio del server, riavviata se si ferma
#   .\crea-attivita.ps1 -Nome 'Vegapunk Alexa' -Programma "$env:USERPROFILE\alexa\env\Scripts\python.exe" `
#       -Argomenti "`"$env:USERPROFILE\alexa\alexa_vegapunk.py`"" -AllAvvio
#   # aggiungi -Prova per vedere cosa verrebbe creato senza creare niente
param(
  [Parameter(Mandatory = $true)][string]$Nome,
  [Parameter(Mandatory = $true)][string]$Programma,
  [string]$Argomenti = '',
  [string]$Cartella = '',
  [int]$OgniMinuti = 0,             # ripete ogni N minuti, per sempre
  [string]$AlleOre = '',            # una volta al giorno, es. '20:00'
  [switch]$AllAvvio,                # all'avvio del server (con 1 minuto di attesa)
  [switch]$Prova
)
$ErrorActionPreference = 'Stop'
if (-not ($OgniMinuti -or $AlleOre -or $AllAvvio)) { throw 'Indica quando: -OgniMinuti, -AlleOre o -AllAvvio.' }
if (-not (Test-Path $Programma)) { Write-Warning "Programma non trovato: $Programma" }

$azione = if ($Cartella) { New-ScheduledTaskAction -Execute $Programma -Argument $Argomenti -WorkingDirectory $Cartella }
          elseif ($Argomenti) { New-ScheduledTaskAction -Execute $Programma -Argument $Argomenti }
          else { New-ScheduledTaskAction -Execute $Programma }
$quando = @()
if ($OgniMinuti) {
  $quando += New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $OgniMinuti)
}
if ($AlleOre) { $quando += New-ScheduledTaskTrigger -Daily -At $AlleOre }
if ($AllAvvio) { $t = New-ScheduledTaskTrigger -AtStartup; $t.Delay = 'PT1M'; $quando += $t }

$chi = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType S4U -RunLevel Highest
# riparte se fallisce, parte appena puo' se un orario e' stato saltato, funziona anche a batteria, nessun limite di durata
$impostazioni = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) `
  -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew

if ($Prova) {
  Write-Output "PROVA: creerei l'attivita' '$Nome'"
  Write-Output "  programma: $Programma $Argomenti"
  Write-Output ("  quando: " + (($quando | ForEach-Object { $_.CimClass.CimClassName }) -join ', '))
  Write-Output "  utente: quello che lancia lo script, accesso S4U"
  exit 0
}
Register-ScheduledTask -TaskName $Nome -Action $azione -Trigger $quando -Principal $chi -Settings $impostazioni -Force | Out-Null
Write-Output "Attivita' '$Nome' creata."
