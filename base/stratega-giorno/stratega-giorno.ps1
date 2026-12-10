# Ricerca giornaliera dei miglioramenti (stratega).
# Pensata per un'attivita' pianificata di Windows, per esempio "Calcifer Stratega" ogni giorno alle 5:30.
# Se trova idee le salva in Desktop\Calcifer\proposte\AAAA-MM-GG-giorno.md (Calcifer le mostra all'utente);
# se non trova niente non scrive nulla. Messaggi ed errori vanno solo in stratega-giorno.log, mai nelle proposte.
$qui = Split-Path -Parent $MyInvocation.MyCommand.Path
$log = Join-Path $qui 'stratega-giorno.log'
$errori = Join-Path $qui 'stratega-giorno-errori.tmp'
$cal = "$env:USERPROFILE\Desktop\Calcifer"
$out = Join-Path $cal "proposte\$(Get-Date -Format 'yyyy-MM-dd')-giorno.md"
function Scrivi($m) { Add-Content $log "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $m" -Encoding utf8 }
if (Test-Path $out) { exit 0 }
[Console]::InputEncoding = [Console]::OutputEncoding = $OutputEncoding = New-Object System.Text.UTF8Encoding $false
# Claude Code: prima quello nel PATH, altrimenti la cartella dell'installazione standard.
$claude = (Get-Command claude -ErrorAction SilentlyContinue).Source
if (-not $claude) { $claude = "$env:USERPROFILE\.local\bin\claude.exe" }
try {
  Get-ScheduledTask | ? TaskName -like 'Calcifer*' | % { $i = $_ | Get-ScheduledTaskInfo
    "$($_.TaskName) | $($_.State) | ultimo avvio $($i.LastRunTime) | risultato $($i.LastTaskResult)" } |
    Set-Content (Join-Path $qui 'stratega-attivita.txt') -Encoding utf8
  New-Item -ItemType Directory -Force (Split-Path $out) | Out-Null
  Set-Location $cal
  $prompt = Get-Content (Join-Path $qui 'stratega-giorno.md') -Raw -Encoding utf8
  # Correzione D4: gli avvisi e gli errori (stderr) vanno in un file a parte e poi nel log,
  # non si mescolano piu' al testo delle proposte.
  $r = $prompt | & $claude -p --model sonnet --allowedTools 'Read,Glob,Grep,WebSearch,WebFetch' `
    --add-dir "$env:USERPROFILE\.claude" --add-dir "$env:USERPROFILE\Desktop\quaderno" 2> $errori | Out-String
  if (Test-Path $errori) {
    $avvisi = (Get-Content $errori -Raw -Encoding utf8)
    if ($avvisi -and $avvisi.Trim()) { Scrivi "avvisi di Claude Code: $($avvisi.Trim() -replace '\s+',' ')" }
    Remove-Item $errori -ErrorAction SilentlyContinue
  }
  $r = $r.Trim()
  if (-not $r) { Scrivi 'ERRORE: nessuna risposta'; exit 1 }
  if ($r -match '^\W*NIENTE\W*$') { Scrivi 'niente di nuovo da proporre'; exit 0 }
  if ($r.Length -lt 200) { Scrivi "ERRORE o risposta strana: $($r -replace '\s+',' ')"; exit 1 }
  "# Stratega, ricerca del $(Get-Date -Format 'dd/MM/yyyy')`n`nStato: da approvare.`n`n$r" | Set-Content $out -Encoding utf8
  Scrivi "proposte salvate in $out"
} catch { Scrivi "ERRORE: $($_.Exception.Message)"; exit 1 }
