# Installazione guidata di Vegapunk (la "strada facile" di docs\installazione-passo-passo.md).
# Si avvia con un doppio clic su "Installa Vegapunk.bat". Fa i passi 1-7 della guida e chiede prima di
# installare programmi o di toccare una cartella che esiste gia'. Non crea attivita' pianificate e non
# chiede permessi da amministratore.
#   -Prova         mostra cosa farebbe, senza scrivere nulla.
# Parametri nascosti, solo per provare l'installatore:
#   -Destinazione  cartella usata al posto del Desktop (le skill vanno in ..\.claude\skills accanto a lei)
#   -Risposte      risposte gia' pronte, separate da |, nell'ordine in cui vengono fatte le domande
param(
  [switch]$Prova,
  [Parameter(DontShow)][string]$Destinazione,
  [Parameter(DontShow)][string]$Risposte
)
$ErrorActionPreference = 'Stop'
$qui = $PSScriptRoot
$script:coda = $null
if ($PSBoundParameters.ContainsKey('Risposte')) { $script:coda = [Collections.Generic.Queue[string]]::new([string[]]$Risposte.Split('|')) }
$script:fatto = New-Object Collections.Generic.List[string]
$script:avvisi = New-Object Collections.Generic.List[string]
$utf8 = New-Object Text.UTF8Encoding $false

# ------------------------------------------------------------------ aiuti per parlare con la persona
function Titolo($t) { Write-Host ''; Write-Host "== $t ==" -ForegroundColor Cyan }
function Info($t) { Write-Host "   $t" }
function Bene($t) { Write-Host "   OK: $t" -ForegroundColor Green }
function Attenzione($t) { Write-Host "   ATTENZIONE: $t" -ForegroundColor Yellow; $script:avvisi.Add($t) }
function Chiedi($domanda) {
  if ($null -ne $script:coda) {
    if ($script:coda.Count -eq 0) { throw "manca la risposta alla domanda: $domanda" }
    $r = $script:coda.Dequeue(); Write-Host "   $domanda $r"; return $r.Trim()
  }
  return (Read-Host "   $domanda").Trim()
}
function ChiediSN($domanda) {
  while ($true) {
    $r = (Chiedi "$domanda (S/N)").ToLower()
    if ($r -in 's', 'si', "s$([char]0xEC)", 'y', 'yes') { return $true }
    if ($r -in 'n', 'no') { return $false }
    if ($null -ne $script:coda) { throw "risposta non valida: '$r' (serve S o N)" }
    Info 'Scrivi S per si'' oppure N per no, poi premi Invio.'
  }
}
function AspettaInvio($t) { if ($null -eq $script:coda) { [void](Read-Host "   $t") } }
# Esegue un'azione che scrive qualcosa; con -Prova la descrive soltanto.
function Fai($descrizione, [scriptblock]$azione) {
  if ($Prova) { Write-Host "   PROVA: $descrizione" -ForegroundColor DarkYellow; return }
  & $azione
  $script:fatto.Add($descrizione)
}
function AggiornaPath {
  $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' + [Environment]::GetEnvironmentVariable('Path', 'User')
}

# ------------------------------------------------------------------ ricerca dei programmi
function TrovaPython {
  $candidati = @('python', 'py')
  $candidati += @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | Sort-Object FullName -Descending | ForEach-Object FullName)
  foreach ($c in $candidati) {
    if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { continue }
    try {
      $a = if ($c -eq 'py') { @('-3') } else { @() }
      $v = (& $c @a --version 2>&1 | Out-String)
      if ($v -match 'Python (\d+)\.(\d+)') {
        $exe = (& $c @a -c 'import sys; print(sys.executable)' 2>$null | Out-String).Trim()
        return [pscustomobject]@{ Exe = $exe; Maggiore = [int]$Matches[1]; Minore = [int]$Matches[2]; Testo = $v.Trim() }
      }
    } catch { }
  }
  return $null
}
function TrovaGit {
  $g = Get-Command git -ErrorAction SilentlyContinue
  if ($g) { return $g.Source }
  if (Test-Path "$env:ProgramFiles\Git\cmd\git.exe") { return "$env:ProgramFiles\Git\cmd\git.exe" }
  return $null
}
function TrovaClaude {
  $c = Get-Command claude -ErrorAction SilentlyContinue
  if ($c) { return $c.Source }
  if (Test-Path "$env:USERPROFILE\.local\bin\claude.exe") { return "$env:USERPROFILE\.local\bin\claude.exe" }
  return $null
}
function InstallaConWinget($nome, $id) {
  if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
    throw "su questo PC manca winget, il programma di Windows che installa le app. Installa $nome a mano (vedi docs\installazione-passo-passo.md, passo 1) e poi rifai il doppio clic su 'Installa Vegapunk'."
  }
  if ($Prova) { Write-Host "   PROVA: installerei $nome con: winget install --id $id -e" -ForegroundColor DarkYellow; return }
  Info "Installo $nome con winget: puo' volerci qualche minuto e Windows potrebbe chiederti una conferma."
  & winget install --id $id -e --accept-source-agreements --accept-package-agreements
  AggiornaPath
}

# ------------------------------------------------------------------ percorsi
if ($Destinazione) {
  $desktop = [IO.Path]::GetFullPath($Destinazione)
  $profilo = Split-Path $desktop -Parent
  $desktopVisibile = $desktop
  $avvioAutomatico = Join-Path $profilo 'Esecuzione automatica'
} else {
  $profilo = $env:USERPROFILE
  $desktop = Join-Path $profilo 'Desktop'          # come nella guida e negli script (es. stratega-giorno.ps1)
  $desktopVisibile = [Environment]::GetFolderPath('Desktop')
  $avvioAutomatico = [Environment]::GetFolderPath('Startup')
}
$cal = Join-Path $desktop 'Vegapunk'
$skills = Join-Path $profilo '.claude\skills'

try {
  Write-Host ''
  Write-Host '  Installazione di Vegapunk' -ForegroundColor Cyan
  Write-Host '  -------------------------'
  Info 'Ti guido passo passo. Prima di installare programmi o toccare cartelle che hai gia'' ti chiedo sempre.'
  Info "Vegapunk andra' in: $cal"
  if ($Prova) { Write-Host '   MODALITA'' PROVA: ti mostro cosa farei, senza scrivere niente.' -ForegroundColor DarkYellow }
  if (-not (Test-Path (Join-Path $qui 'base\CLAUDE.example.md'))) {
    throw "non trovo i file di Vegapunk accanto a questo programma. Estrai tutto lo ZIP (tasto destro > Estrai tutto) e fai doppio clic su 'Installa Vegapunk' dentro la cartella estratta."
  }

  # 1. Sblocco dei file
  Titolo 'Passo 1 di 8 - Sblocco i file scaricati'
  Info 'Windows blocca gli script scaricati da internet: li sblocco, solo quelli di Vegapunk.'
  Fai 'Sbloccati i file del pacchetto' { Get-ChildItem $qui -Recurse -File | Unblock-File }
  if (-not $Prova) { Bene 'file sbloccati.' }

  # 2. Programmi necessari
  Titolo 'Passo 2 di 8 - Controllo i programmi necessari'
  $py = TrovaPython
  if (-not $py -or $py.Maggiore -lt 3 -or ($py.Maggiore -eq 3 -and $py.Minore -lt 10)) {
    if ($py) { Info "Hai $($py.Testo): serve Python 3.10 o piu' recente." } else { Info 'Python non c''e''.' }
    if (ChiediSN 'Vuoi che installi Python 3.12 adesso?') {
      InstallaConWinget 'Python 3.12' 'Python.Python.3.12'
      if (-not $Prova) {
        $py = TrovaPython
        if (-not $py) { throw "Python e' installato ma questa finestra non lo vede ancora. Chiudi la finestra e rifai il doppio clic su 'Installa Vegapunk'." }
      }
    } else { throw "senza Python 3.10 o piu' recente Vegapunk non puo' funzionare. Puoi installarlo da python.org (spunta 'Add python.exe to PATH') e poi riprovare." }
  }
  if ($py) { Bene "$($py.Testo)" }

  $git = TrovaGit
  if (-not $git) {
    Info 'Git non c''e'' (serve per il quaderno e per gli aggiornamenti).'
    if (ChiediSN 'Vuoi che installi Git adesso?') {
      InstallaConWinget 'Git' 'Git.Git'
      if (-not $Prova) {
        $git = TrovaGit
        if (-not $git) { throw "Git e' installato ma questa finestra non lo vede ancora. Chiudi la finestra e rifai il doppio clic su 'Installa Vegapunk'." }
      }
    } else { throw "senza Git non posso continuare. Puoi installarlo da git-scm.com e poi riprovare." }
  }
  if ($git) { Bene ((& $git --version 2>&1 | Out-String).Trim()) }

  $claude = TrovaClaude
  if (-not $claude) {
    Write-Host ''
    Write-Host '   Manca Claude Code, il programma su cui lavora Vegapunk.' -ForegroundColor Yellow
    Info 'Ti apro la guida ufficiale di Anthropic nel browser: segui le istruzioni per Windows,'
    Info 'poi apri una nuova finestra, scrivi  claude  e fai l''accesso con il tuo abbonamento.'
    Info 'Quando hai finito, rifai il doppio clic su "Installa Vegapunk".'
    if ($null -eq $script:coda) { Start-Process 'https://code.claude.com/docs' }
    AspettaInvio 'Premi Invio per chiudere'
    exit 3
  }
  Bene "Claude Code trovato ($claude)."

  # 3. Cartella gia' presente?
  Titolo 'Passo 3 di 8 - Controllo che non ci sia gia'' una cartella Vegapunk'
  $vecchia = $null
  if (Test-Path $cal) {
    $nomeVecchia = "Vegapunk-vecchio-$(Get-Date -Format 'yyyyMMdd')"
    if (Test-Path (Join-Path $desktop $nomeVecchia)) { $nomeVecchia += "-$(Get-Date -Format 'HHmmss')" }
    Info "La cartella $cal esiste gia'. Non sovrascrivo niente."
    if (ChiediSN "Vuoi che la rinomini in '$nomeVecchia' (i file restano tutti li') e installi una copia nuova?") {
      $vecchia = $nomeVecchia   # la rinomino solo dopo il riepilogo, se confermi
    } else {
      Info 'Va bene, non tocco niente. Se ti mancano solo alcuni file, segui la strada manuale della guida.'
      AspettaInvio 'Premi Invio per chiudere'
      exit 0
    }
  } else { Bene 'nessuna cartella Vegapunk: posso installare.' }

  # 4. Domande
  Titolo 'Passo 4 di 8 - Due domande per le regole'
  do { $nome = Chiedi 'Come ti chiami? (il nome con cui Vegapunk ti chiamera'')' } while (-not $nome)
  $nome = $nome -replace '[{}<>`|]', ''
  do {
    $g = (Chiedi 'Vegapunk deve parlarti al maschile o al femminile? (M/F)').ToUpper()
    if ($null -ne $script:coda -and $g -notin 'M', 'F') { throw "risposta non valida: '$g' (serve M o F)" }
  } while ($g -notin 'M', 'F')
  $genere = if ($g -eq 'M') { 'maschile' } else { 'femminile' }
  Info 'Cartelle vietate: cartelle che Vegapunk non deve MAI aprire (lavoro, dati di altre persone, salute).'
  Info 'Scrivile separate da ;  (esempio: C:\Lavoro\pratiche; D:\Salute). Se non ne hai, premi solo Invio.'
  $vietate = Chiedi 'Cartelle vietate:'
  $elenco = @($vietate -split ';' | ForEach-Object { $_.Trim().Trim('"') } | Where-Object { $_ })
  $testoVietate = if ($elenco.Count) { ($elenco | ForEach-Object { "``$_``" }) -join ', ' } else { 'nessuna per ora' }
  Info 'Il quaderno e'' facoltativo: un repository GitHub PRIVATO che Vegapunk condivide con Claude sul telefono.'
  $quaderno = ChiediSN 'Vuoi usare il quaderno?'
  if ($quaderno) {
    do { $utenteGH = Chiedi 'Il tuo nome utente GitHub:' } while (-not $utenteGH)
    $repo = Chiedi 'Nome del repository del quaderno (Invio = quaderno):'
    if (-not $repo) { $repo = 'quaderno' }
  }
  $widget = ChiediSN 'Vuoi che l''agenda compaia sul desktop a ogni accensione del PC?'

  Write-Host ''
  Info "Riepilogo: nome $nome, $genere; cartelle vietate: $testoVietate"
  Info "Quaderno: $(if ($quaderno) { "si', $utenteGH/$repo" } else { 'no' }); agenda all'accensione: $(if ($widget) { "si'" } else { 'no' })"
  if ($vecchia) { Info "La cartella Vegapunk che hai gia' diventera' '$vecchia'." }
  if (-not (ChiediSN 'Procedo con l''installazione?')) {
    Info 'Va bene, non ho installato niente e non ho toccato le tue cartelle.'; AspettaInvio 'Premi Invio per chiudere'; exit 0
  }
  if ($vecchia) { Fai "Rinominata la vecchia cartella in $vecchia" { Rename-Item $cal $vecchia } }

  # 5. Copia dei file (passo 4 della guida)
  Titolo 'Passo 5 di 8 - Copio i file al loro posto'
  Fai "Copiati regole, agenti, agenda, stratega, wiki e youtube in $cal" {
    New-Item -ItemType Directory -Force "$cal\.claude\agents" | Out-Null
    Copy-Item "$qui\base\CLAUDE.example.md" "$cal\CLAUDE.md"
    Copy-Item "$qui\base\agents\*.md" "$cal\.claude\agents\"
    Copy-Item "$qui\base\in-sospeso.example.md", "$qui\base\cose-fatte.example.md" "$cal\"
    Copy-Item "$qui\base\agenda", "$qui\base\stratega-giorno", "$qui\memoria\wiki", "$qui\memoria\youtube" "$cal\" -Recurse
  }
  foreach ($s in Get-ChildItem "$qui\base\skills" -Directory) {
    $dest = Join-Path $skills $s.Name
    if (Test-Path $dest) { Attenzione "la skill '$($s.Name)' esiste gia' in ${skills}: l'ho lasciata com'era." ; continue }
    Fai "Copiata la skill $($s.Name) in $skills" {
      New-Item -ItemType Directory -Force $skills | Out-Null
      Copy-Item $s.FullName $dest -Recurse
    }
  }

  # 6. Togli ".example" (passo 5 della guida)
  Titolo 'Passo 6 di 8 - Preparo i file di esempio'
  Fai 'Rinominati agenda.json, cose-fatte.md e wiki\indice.md' {
    Rename-Item "$cal\agenda\agenda.example.json" 'agenda.json'
    Rename-Item "$cal\cose-fatte.example.md" 'cose-fatte.md'
    Rename-Item "$cal\wiki\indice.example.md" 'indice.md'
  }
  Info 'L''agenda contiene impegni inventati: al primo avvio Vegapunk li togliera''.'

  # 7. Nome e regole (passo 6 della guida)
  Titolo 'Passo 7 di 8 - Scrivo il tuo nome nelle regole'
  Fai "Scritti nome, genere, cartelle vietate$(if ($quaderno) { ' e quaderno' } else { ' e tolta la sezione del quaderno' }) nelle regole" {
    $file = @("$cal\CLAUDE.md", "$cal\in-sospeso.example.md") + @(Get-ChildItem "$cal\.claude\agents\*.md" | ForEach-Object FullName)
    foreach ($f in $file) {
      $t = [IO.File]::ReadAllText($f, $utf8)
      if ($f -like '*\CLAUDE.md') {
        $t = ([regex]'(?s)<!--.*?-->\r?\n(\r?\n)?').Replace($t, '', 1)
        $t = $t.Replace('{maschile/femminile}', $genere).Replace('{ELENCO_CARTELLE_VIETATE}', $testoVietate)
        if ($quaderno) { $t = $t.Replace('{UTENTE}', $utenteGH).Replace('{QUADERNO}', $repo) }
        else { $t = [regex]::Replace($t, '(?ms)^## Memoria unificata\r?\n.*?(?=^## )', '') }
      }
      $t = $t.Replace('{TUO_NOME}', $nome)
      if ($genere -eq 'femminile') {   # [char]0xE8 = e accentata: lo script resta solo ASCII
        $t = $t.Replace("non $([char]0xE8) un programmatore", "non $([char]0xE8) una programmatrice").Replace('chiedergli', 'chiederle')
      }
      [IO.File]::WriteAllText($f, $t, $utf8)
    }
  }
  if (-not $Prova) {
    $rimasti = Select-String -Path "$cal\CLAUDE.md", "$cal\in-sospeso.example.md", "$cal\.claude\agents\*.md" -Pattern '\{[A-Z_]+\}|\{maschile'
    if ($rimasti) { $rimasti | ForEach-Object { Attenzione "segnaposto ancora da cambiare in $($_.Path), riga $($_.LineNumber)" } }
    else { Bene 'nessun segnaposto rimasto.' }
  }

  # 8. Prove a secco (passo 7 della guida): leggono i file senza eseguirli e senza scrivere nulla
  Titolo 'Passo 8 di 8 - Controllo che i programmi si leggano senza errori'
  $base = if ($Prova) { @{ w = "$qui\base\agenda\widget.pyw"; y = "$qui\memoria\youtube"; s = "$qui\base\stratega-giorno\stratega-giorno.ps1" } }
          else { @{ w = "$cal\agenda\widget.pyw"; y = "$cal\youtube"; s = "$cal\stratega-giorno\stratega-giorno.ps1" } }
  $pyFile = @($base.w, "$($base.y)\trascrivi.py", "$($base.y)\trascrivi_lista.py")
  if ($py) {
    $out = & $py.Exe -I -c "import sys`nfor f in sys.argv[1:]: compile(open(f, encoding='utf-8').read(), f, 'exec')" @pyFile 2>&1 | Out-String
    if ($LASTEXITCODE -ne 0) { throw "un programma Python non si legge: $($out.Trim())" }
    Bene 'i programmi Python si leggono senza errori.'
  }
  $err = $null; [void][Management.Automation.Language.Parser]::ParseFile($base.s, [ref]$null, [ref]$err)
  if ($err.Count) { throw "lo script dello stratega ha $($err.Count) errori di lettura." }
  Bene 'lo script dello stratega si legge senza errori.'

  # Collegamenti
  Titolo 'Ultimi ritocchi - collegamenti'
  $sh = New-Object -ComObject WScript.Shell
  if ($widget) {
    $pyw = if ($py) { Join-Path (Split-Path $py.Exe) 'pythonw.exe' } else { $null }
    Fai "Creato il collegamento 'Agenda Vegapunk' in $avvioAutomatico (parte all'accensione)" {
      New-Item -ItemType Directory -Force $avvioAutomatico | Out-Null
      $l = $sh.CreateShortcut((Join-Path $avvioAutomatico 'Agenda Vegapunk.lnk'))
      if ($pyw -and (Test-Path $pyw)) { $l.TargetPath = $pyw; $l.Arguments = "`"$cal\agenda\widget.pyw`"" }
      else { $l.TargetPath = "$cal\agenda\widget.pyw" }
      $l.WorkingDirectory = "$cal\agenda"
      $l.Save()
    }
  }
  Fai "Creato sul desktop il collegamento 'Vegapunk' (apre Claude Code nella cartella $cal)" {
    $l = $sh.CreateShortcut((Join-Path $desktopVisibile 'Vegapunk.lnk'))
    $l.TargetPath = "$env:WINDIR\System32\cmd.exe"
    $l.Arguments = '/k claude'
    $l.WorkingDirectory = $cal
    $l.Description = 'Apre Vegapunk (Claude Code) nella sua cartella'
    $l.Save()
  }

  # Riepilogo
  Write-Host ''
  if ($Prova) {
    Write-Host '  PROVA FINITA: non ho scritto niente. Per installare davvero fai doppio clic su "Installa Vegapunk".' -ForegroundColor Green
  } else {
    Write-Host '  INSTALLAZIONE FINITA' -ForegroundColor Green
    foreach ($f in $script:fatto) { Info "- $f" }
  }
  foreach ($a in $script:avvisi) { Write-Host "   Da controllare: $a" -ForegroundColor Yellow }
  if (-not $Destinazione -and $desktopVisibile -ne $desktop) {
    Info "Nota: il tuo Desktop e' in $desktopVisibile; la cartella Vegapunk e' in $cal, come prevedono la guida e gli script."
  }
  Write-Host ''
  Info 'Cosa fare adesso:'
  Info '1. Fai doppio clic sull''icona "Vegapunk" del desktop e scrivi:'
  Info '   Ciao. Leggi le tue regole. Poi copia in-sospeso.example.md nella tua memoria come in-sospeso.md,'
  Info '   togli le voci d''esempio da li'' e dall''agenda, e cancella in-sospeso.example.md.'
  if ($quaderno) { Info "2. Crea il quaderno su GitHub ($utenteGH/$repo, PRIVATO): docs\installazione-passo-passo.md, passo 8." }
  Info 'Facoltativi: ricerca giornaliera dello stratega e moduli, vedi la fine della guida (passi 10 e 11).'
  Write-Host ''
  AspettaInvio 'Premi Invio per chiudere'
  exit 0
} catch {
  Write-Host ''
  Write-Host '  Mi sono fermato: qualcosa non e'' andato.' -ForegroundColor Red
  Write-Host "   Motivo: $($_.Exception.Message)" -ForegroundColor Red
  if ($script:fatto.Count) {
    Info 'Prima di fermarmi avevo fatto:'
    foreach ($f in $script:fatto) { Info "- $f" }
  }
  Info 'Non ho cancellato niente. Puoi chiedere aiuto a Claude incollando il messaggio qui sopra,'
  Info 'oppure seguire la strada manuale in docs\installazione-passo-passo.md.'
  AspettaInvio 'Premi Invio per chiudere'
  exit 2
}
