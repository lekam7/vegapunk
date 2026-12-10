# FACOLTATIVO. Vegapunk del server raggiungibile dall'app Claude (funzione "Remote Control" di Claude Code).
# ATTENZIONE: chi entra nel tuo account Claude puo' dare ordini a Vegapunk sul server, con i permessi che gli hai dato.
# Usalo solo se il tuo account Claude ha l'accesso in due passaggi e se sul server Vegapunk ha regole prudenti
# (niente dati di lavoro o di salute, niente comandi da amministratore senza la tua conferma).
#
# Pensato per un'attivita' "Vegapunk Remoto" all'avvio e ogni 15 minuti (se e' gia' acceso non ne parte un altro).
# Il registro tiene solo righe utili (senza codici del terminale e animazioni), in UTF-8; oltre 5 MB passa a .log.1.
param(
  [string]$Cartella = "$env:USERPROFILE\Desktop\Vegapunk",    # cartella da cui parte Vegapunk (con il suo CLAUDE.md)
  [string]$NomeSessione = 'Vegapunk casa'
)
if (Get-CimInstance Win32_Process -Filter "Name='claude.exe'" | Where-Object CommandLine -match 'remote-control') { exit 0 }
$claude = (Get-Command claude -ErrorAction SilentlyContinue).Source
if (-not $claude) { $claude = "$env:USERPROFILE\.local\bin\claude.exe" }
Set-Location $Cartella
$log = Join-Path $PSScriptRoot 'vegapunk-remoto.log'
function Ruota { if ((Test-Path $log) -and (Get-Item $log).Length -gt 5MB) { Move-Item $log "$log.1" -Force } }
function Scrivi($m) { Add-Content $log "$(Get-Date -Format 'yyyy-MM-dd HH:mm') $m" -Encoding utf8 }
Ruota
Scrivi 'avvio'
$esc = [char]27
$script:recenti = New-Object System.Collections.Generic.Queue[string]; $script:n = 0
'y' | & $claude remote-control --name $NomeSessione 2>&1 | ForEach-Object {
  $r = ("$_" -replace "$esc\[[0-9;?]*[A-Za-z]", '' -replace "$esc\]8;;[^ ]*", '' -replace '[\x00-\x1f]', ' ').Trim()
  # chiave senza numeri e simboli: "Reconnected after 24s" = "after 25s"; lo schermo ridisegnato ripete le stesse righe
  $chiave = ($r -replace '[^A-Za-z ]', '' -replace '\s+', ' ').Trim()
  if ($chiave -and -not $script:recenti.Contains($chiave)) {
    $script:recenti.Enqueue($chiave); if ($script:recenti.Count -gt 30) { [void]$script:recenti.Dequeue() }
    Scrivi $r
    if ((++$script:n % 200) -eq 0) { Ruota }
  }
}
Scrivi "uscito con $LASTEXITCODE"
