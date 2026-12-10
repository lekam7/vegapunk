# Installazione passo passo

Questa guida è per chi non programma. Ogni passo ha il **comando da incollare** in PowerShell e **cosa devi vedere**.
Se vedi qualcosa di diverso, fermati: non andare avanti a caso.

**Come si apre PowerShell:** tasto Windows, scrivi `PowerShell`, Invio. Per incollare un comando: tasto destro
nella finestra (oppure Ctrl+V), poi Invio. Usa **sempre la stessa finestra** dal passo 2 al passo 7.

`%USERPROFILE%` (nei comandi `$env:USERPROFILE`) è la tua cartella utente di Windows (quella con il tuo nome, che contiene Desktop e Download).

---

## 1. Controlla i programmi necessari
```
python --version
git --version
claude --version
```
**Devi vedere:** `Python 3.12.x`, `git version 2...` e un numero di versione di Claude Code.
- Se manca Python: scaricalo da python.org e durante l'installazione spunta **"Add python.exe to PATH"**. Poi chiudi e riapri PowerShell.
- Se manca Git: `winget install --id Git.Git -e`, poi chiudi e riapri PowerShell.
- Se manca Claude Code: installalo seguendo la guida ufficiale di Anthropic (code.claude.com), poi lancia `claude`
  una volta per fare l'accesso con il tuo abbonamento.

## 2. Scarica Calcifer
1. Sulla pagina GitHub del progetto premi il pulsante verde **Code** > **Download ZIP**. Il file finisce in `Download`
   con il nome `vegapunk-main.zip`.
2. Estrailo e sblocca i file (Windows blocca gli script scaricati da internet):
   ```
   Expand-Archive "$env:USERPROFILE\Downloads\vegapunk-main.zip" "$env:USERPROFILE\Downloads" -Force
   Get-ChildItem "$env:USERPROFILE\Downloads\vegapunk-main" -Recurse -File | Unblock-File
   cd "$env:USERPROFILE\Downloads\vegapunk-main"
   Test-Path base\CLAUDE.example.md
   ```
   **Devi vedere:** `True`.

## 3. Controlla di non avere già una cartella Calcifer
```
Test-Path "$env:USERPROFILE\Desktop\Calcifer"
```
**Devi vedere:** `False`. Se vedi `True` **fermati**: i comandi del passo 4 sovrascriverebbero i tuoi file.
Rinomina la cartella che hai (per esempio `Calcifer-vecchio`) oppure copia a mano solo i file che ti mancano.

## 4. Copia i file al loro posto
Sempre nella cartella `vegapunk-main` (passo 2):
```
$cal = "$env:USERPROFILE\Desktop\Calcifer"
New-Item -ItemType Directory -Force "$cal\.claude\agents", "$env:USERPROFILE\.claude\skills" | Out-Null
Copy-Item base\CLAUDE.example.md "$cal\CLAUDE.md"
Copy-Item base\agents\*.md "$cal\.claude\agents\"
Copy-Item base\in-sospeso.example.md, base\cose-fatte.example.md "$cal\"
Copy-Item base\agenda, base\stratega-giorno, memoria\wiki, memoria\youtube "$cal\" -Recurse
Copy-Item base\skills\* "$env:USERPROFILE\.claude\skills\" -Recurse
Get-ChildItem $cal -Name
```
**Devi vedere:** `.claude`, `agenda`, `stratega-giorno`, `wiki`, `youtube`, `CLAUDE.md`, `cose-fatte.example.md`,
`in-sospeso.example.md`.

Se in `%USERPROFILE%\.claude\skills\` avevi già delle skill con lo stesso nome (`buonanotte`, `controllo-domenica`,
`salva-quaderno`, `trascrivi-video`), controlla che non siano state mescolate.

Nota: `youtube` e `wiki` devono restare **una accanto all'altra** dentro `Calcifer`: le trascrizioni vanno in `wiki\fonti\`.

## 5. Togli ".example" dai file di esempio
```
cd "$env:USERPROFILE\Desktop\Calcifer"
Rename-Item agenda\agenda.example.json agenda.json
Rename-Item cose-fatte.example.md cose-fatte.md
Rename-Item wiki\indice.example.md indice.md
Get-ChildItem agenda, wiki -Name
```
**Devi vedere:** `agenda.json` e `widget.pyw`; poi `fonti`, `pagine`, `CLAUDE.md`, `indice.md`.

`in-sospeso.example.md` resta così: al primo avvio Calcifer lo copia nella sua memoria (passo 9).
L'agenda contiene impegni **inventati**: al primo avvio chiedi a Calcifer di toglierli.

## 6. Scrivi il tuo nome e le tue regole
1. Il tuo nome in tutte le regole e negli agenti (cambia `Mario` con il tuo nome):
   ```
   $nome = "Mario"
   Get-ChildItem "$cal\CLAUDE.md", "$cal\.claude\agents\*.md" | ForEach-Object {
     $t = [IO.File]::ReadAllText($_.FullName) -replace '\{TUO_NOME\}', $nome
     [IO.File]::WriteAllText($_.FullName, $t) }
   ```
   Non deve comparire nessun messaggio.
2. Apri le regole con il Blocco note:
   ```
   notepad "$cal\CLAUDE.md"
   ```
   e cambia a mano:
   - `{maschile/femminile}`: scrivi `maschile` o `femminile`;
   - `{ELENCO_CARTELLE_VIETATE}`: le cartelle che Calcifer **non deve mai aprire** (lavoro, dati di altre persone,
     salute), per esempio `C:\Lavoro\pratiche`. Se non ne hai, scrivi `nessuna per ora`;
   - `{UTENTE}/{QUADERNO}`: il tuo nome utente GitHub e il nome del quaderno (passo 8), per esempio `mario/quaderno`.
     Se non usi il quaderno, cancella tutta la sezione "Memoria unificata".
   - il commento in cima (fra `<!--` e `-->`) puoi cancellarlo.

   Salva e chiudi.
3. Controllo:
   ```
   Select-String -Path "$cal\CLAUDE.md", "$cal\.claude\agents\*.md" -Pattern '\{[A-Z_]+\}|\{maschile'
   ```
   **Devi vedere:** nessuna riga. Se compare una riga, quel segnaposto è ancora da cambiare.

## 7. Prove "a secco" (non toccano niente)
1. I programmi Python si leggono senza errori:
   ```
   python -m py_compile "$cal\agenda\widget.pyw" "$cal\youtube\trascrivi.py" "$cal\youtube\trascrivi_lista.py"
   ```
   **Devi vedere:** nessun messaggio.
2. Lo script dello stratega si legge senza errori:
   ```
   $e = $null; [void][System.Management.Automation.Language.Parser]::ParseFile("$cal\stratega-giorno\stratega-giorno.ps1", [ref]$null, [ref]$e); $e.Count
   ```
   **Devi vedere:** `0`.
3. Il widget dell'agenda:
   ```
   python "$cal\agenda\widget.pyw"
   ```
   **Devi vedere:** una finestra scura con i giorni e, cliccandoci, il calendario con le cose "In sospeso" d'esempio.
   Per chiuderla: tasto destro > **Chiudi**.
4. Trascrizione dei video (facoltativa). Prima installa i programmi che servono:
   ```
   winget install --id yt-dlp.yt-dlp -e
   winget install --id Gyan.FFmpeg -e
   python -m pip install faster-whisper numpy
   ```
   Chiudi e riapri PowerShell, poi:
   ```
   python "$env:USERPROFILE\Desktop\Calcifer\youtube\trascrivi.py"
   ```
   **Devi vedere:** `Uso: trascrivi <link YouTube>`. Se vedi `Non trovo yt-dlp` o `Non trovo ffmpeg`, l'installazione non è finita.
   Senza scheda NVIDIA la trascrizione funziona, ma è molto più lenta: lo vedrai scritto quando la usi.

## 8. Il quaderno condiviso (facoltativo, ma consigliato)
Il quaderno permette a Claude in chat (telefono) e a Calcifer di sapere cosa vi siete detti.
**Deve restare un repository privato.**
1. Su github.com: **New repository**, nome `quaderno`, scegli **Private**, nessun file iniziale, **Create**.
2. Per non mettere la tua email vera nei salvataggi: su GitHub, Settings > Emails, attiva
   "Keep my email addresses private" e copia l'indirizzo `...@users.noreply.github.com`. Poi:
   ```
   git config --global user.name "Mario"
   git config --global user.email "INCOLLA-QUI-L-INDIRIZZO-NOREPLY"
   ```
3. Scarica il quaderno vuoto, copia i file e caricali (cambia `UTENTE` con il tuo nome utente GitHub):
   ```
   git clone https://github.com/UTENTE/quaderno "$env:USERPROFILE\Desktop\quaderno"
   Copy-Item "$env:USERPROFILE\Downloads\vegapunk-main\memoria\quaderno\*" "$env:USERPROFILE\Desktop\quaderno\" -Recurse
   cd "$env:USERPROFILE\Desktop\quaderno"
   Rename-Item profilo.example.md profilo.md
   notepad profilo.md
   ```
   Il clone può dire "You appear to have cloned an empty repository": va bene. Se chiede di accedere a GitHub,
   accedi dal browser che si apre. Nel Blocco note scrivi il tuo profilo (niente password, documenti o dati di salute), salva e chiudi.
   ```
   git add .
   git commit -m "Quaderno: primi file"
   git branch -M main
   git push -u origin main
   ```
   **Devi vedere:** alla fine una riga con `main -> main`. Gli avvisi "LF will be replaced by CRLF" sono normali.
4. Claude in chat (app o sito) può leggere e scrivere il quaderno solo se colleghi GitHub a Claude: segui la guida
   ufficiale di Claude sul collegamento a GitHub e dagli le regole del `CLAUDE.md` del quaderno.

In alternativa puoi far fare il passo 3 a Calcifer: segui `memoria\quaderno\ISTRUZIONI-CALCIFER.md`.

## 9. Primo avvio
```
cd "$env:USERPROFILE\Desktop\Calcifer"
claude
```
Scrivi a Calcifer:
> Ciao. Leggi le tue regole. Poi copia in-sospeso.example.md nella tua memoria come in-sospeso.md, togli le voci
> d'esempio da lì e dall'agenda, e cancella in-sospeso.example.md.

**Devi vedere:** Calcifer risponde in italiano, ti dà del tu e ti dice cosa ha fatto.
Le cartelle `proposte` e `turni` le crea Calcifer quando servono.

## 10. Attività automatiche (facoltative)
**Widget all'accensione del PC:**
```
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\Agenda Calcifer.lnk")
$s.TargetPath = "$env:USERPROFILE\Desktop\Calcifer\agenda\widget.pyw"
$s.Save()
```
**Devi vedere:** nessun messaggio. Alla prossima accensione il widget parte da solo (se non parte, fai doppio clic
su `widget.pyw` e scegli "Python" come programma).

**Ricerca giornaliera dello stratega** (usa un po' del tuo abbonamento ogni giorno). Apri PowerShell **come
amministratore** (tasto destro su PowerShell > Esegui come amministratore) e incolla:
```
Set-ExecutionPolicy -Scope Process Bypass -Force
cd "$env:USERPROFILE\Downloads\vegapunk-main\moduli\server-casa"
.\crea-attivita.ps1 -Nome 'Calcifer Stratega' -Programma "$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe" -Argomenti "-NoProfile -ExecutionPolicy Bypass -File `"$env:USERPROFILE\Desktop\Calcifer\stratega-giorno\stratega-giorno.ps1`"" -AlleOre '05:30' -Prova
```
**Devi vedere:** `PROVA: creerei l'attivita' 'Calcifer Stratega'` con programma e orario. Se è giusto, ripeti
l'ultima riga **senza** `-Prova`: devi vedere `Attivita' 'Calcifer Stratega' creata.`
Le idee arrivano in `Desktop\Calcifer\proposte\`; messaggi ed errori in `stratega-giorno\stratega-giorno.log`.
`Set-ExecutionPolicy -Scope Process` vale solo per quella finestra: non cambia le impostazioni del PC.

## 11. Moduli
Ognuno ha il suo README con i passi: `moduli\server-casa\`, `moduli\alexa\`, `moduli\fitbit\GUIDA.md`,
`moduli\home-lab\`. Prima leggi [sicurezza.md](sicurezza.md).

## Se qualcosa non va
- **"python" non è riconosciuto:** Python non è nel PATH. Reinstallalo spuntando "Add python.exe to PATH".
- **"l'esecuzione di script è disabilitata":** usa la riga `Set-ExecutionPolicy -Scope Process Bypass -Force` nella stessa finestra.
- **Calcifer non segue le regole:** controlla di averlo avviato **dentro** `Desktop\Calcifer` (passo 9).
- Puoi sempre chiedere a Calcifer: "controlla la mia installazione seguendo docs\installazione-passo-passo.md".
