# Installazione passo passo

## La strada facile (doppio clic)
1. Sulla pagina GitHub del progetto premi il pulsante verde **Code** > **Download ZIP**.
2. Apri la cartella `Download`, tasto destro su `vegapunk-main.zip` > **Estrai tutto** > **Estrai**.
3. Nella cartella estratta fai **doppio clic su "Installa Vegapunk"**. Se Windows mostra "Windows ha protetto il PC",
   premi **Ulteriori informazioni** e poi **Esegui comunque**.
4. Si apre una finestra che spiega ogni passo e ti fa alcune domande: il tuo nome, se Vegapunk deve parlarti al
   maschile o al femminile, le cartelle che non deve mai aprire, se vuoi il quaderno, se vuoi l'agenda all'accensione.
   Rispondi e premi Invio.

Cosa fa la finestra, in ordine: sblocca i file scaricati; controlla Python (3.10 o più recente), Git e Claude Code
(se mancano Python o Git ti chiede se installarli, e non installa niente senza il tuo sì; se manca Claude Code ti apre
la guida ufficiale e si ferma); fa i passi da 3 a 7 di questa guida; crea sul desktop l'icona **"Vegapunk"** che apre
Claude Code nella cartella giusta. Se hai già una cartella `Desktop\Vegapunk` non la sovrascrive: ti propone di
rinominarla in `Vegapunk-vecchio-AAAAMMGG` oppure si ferma. Non crea attività pianificate e non chiede permessi da
amministratore. Alla fine mostra un riepilogo e cosa fare dopo; se qualcosa va storto spiega il motivo e la finestra
resta aperta.

Vuoi prima vedere cosa farebbe, senza che scriva niente? In PowerShell, dentro la cartella estratta:
```
powershell -NoProfile -ExecutionPolicy Bypass -File .\installa.ps1 -Prova
```

Dopo l'installazione vai al **passo 9 (Primo avvio)**; i passi 8 (quaderno), 10 e 11 restano facoltativi.

---

## La strada manuale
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

## 2. Scarica Vegapunk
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

## 3. Controlla di non avere già una cartella Vegapunk
```
Test-Path "$env:USERPROFILE\Desktop\Vegapunk"
```
**Devi vedere:** `False`. Se vedi `True` **fermati**: i comandi del passo 4 sovrascriverebbero i tuoi file.
Rinomina la cartella che hai (per esempio `Vegapunk-vecchio`) oppure copia a mano solo i file che ti mancano.

## 4. Copia i file al loro posto
Sempre nella cartella `vegapunk-main` (passo 2):
```
$cal = "$env:USERPROFILE\Desktop\Vegapunk"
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

Nota: `youtube` e `wiki` devono restare **una accanto all'altra** dentro `Vegapunk`: le trascrizioni vanno in `wiki\fonti\`.

## 5. Togli ".example" dai file di esempio
```
cd "$env:USERPROFILE\Desktop\Vegapunk"
Rename-Item agenda\agenda.example.json agenda.json
Rename-Item cose-fatte.example.md cose-fatte.md
Rename-Item wiki\indice.example.md indice.md
Get-ChildItem agenda, wiki -Name
```
**Devi vedere:** `agenda.json` e `widget.pyw`; poi `fonti`, `pagine`, `CLAUDE.md`, `indice.md`.

`in-sospeso.example.md` resta così: al primo avvio Vegapunk lo copia nella sua memoria (passo 9).
L'agenda contiene impegni **inventati**: al primo avvio chiedi a Vegapunk di toglierli.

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
   - `{ELENCO_CARTELLE_VIETATE}`: le cartelle che Vegapunk **non deve mai aprire** (lavoro, dati di altre persone,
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
   python "$env:USERPROFILE\Desktop\Vegapunk\youtube\trascrivi.py"
   ```
   **Devi vedere:** `Uso: trascrivi <link YouTube>`. Se vedi `Non trovo yt-dlp` o `Non trovo ffmpeg`, l'installazione non è finita.
   Senza scheda NVIDIA la trascrizione funziona, ma è molto più lenta: lo vedrai scritto quando la usi.

## 8. Il quaderno condiviso (facoltativo, ma consigliato)
Il quaderno permette a Claude in chat (telefono) e a Vegapunk di sapere cosa vi siete detti.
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

In alternativa puoi far fare il passo 3 a Vegapunk: segui `memoria\quaderno\ISTRUZIONI-VEGAPUNK.md`.

## 9. Primo avvio
Se hai usato la strada facile, fai doppio clic sull'icona **"Vegapunk"** del desktop. Altrimenti, in PowerShell:
```
cd "$env:USERPROFILE\Desktop\Vegapunk"
claude
```
Scrivi a Vegapunk:
> Ciao. Leggi le tue regole. Poi copia in-sospeso.example.md nella tua memoria come in-sospeso.md, togli le voci
> d'esempio da lì e dall'agenda, e cancella in-sospeso.example.md.

**Devi vedere:** Vegapunk risponde in italiano, ti dà del tu e ti dice cosa ha fatto.
Le cartelle `proposte` e `turni` le crea Vegapunk quando servono.

## 10. Attività automatiche (facoltative)
**Widget all'accensione del PC:**
```
$s = (New-Object -ComObject WScript.Shell).CreateShortcut("$env:APPDATA\Microsoft\Windows\Start Menu\Programs\Startup\Agenda Vegapunk.lnk")
$s.TargetPath = "$env:USERPROFILE\Desktop\Vegapunk\agenda\widget.pyw"
$s.Save()
```
**Devi vedere:** nessun messaggio. Alla prossima accensione il widget parte da solo (se non parte, fai doppio clic
su `widget.pyw` e scegli "Python" come programma).

**Ricerca giornaliera dello stratega** (usa un po' del tuo abbonamento ogni giorno). Apri PowerShell **come
amministratore** (tasto destro su PowerShell > Esegui come amministratore) e incolla:
```
Set-ExecutionPolicy -Scope Process Bypass -Force
cd "$env:USERPROFILE\Downloads\vegapunk-main\moduli\server-casa"
.\crea-attivita.ps1 -Nome 'Vegapunk Stratega' -Programma "$env:WINDIR\System32\WindowsPowerShell\v1.0\powershell.exe" -Argomenti "-NoProfile -ExecutionPolicy Bypass -File `"$env:USERPROFILE\Desktop\Vegapunk\stratega-giorno\stratega-giorno.ps1`"" -AlleOre '05:30' -Prova
```
**Devi vedere:** `PROVA: creerei l'attivita' 'Vegapunk Stratega'` con programma e orario. Se è giusto, ripeti
l'ultima riga **senza** `-Prova`: devi vedere `Attivita' 'Vegapunk Stratega' creata.`
Le idee arrivano in `Desktop\Vegapunk\proposte\`; messaggi ed errori in `stratega-giorno\stratega-giorno.log`.
`Set-ExecutionPolicy -Scope Process` vale solo per quella finestra: non cambia le impostazioni del PC.

**Diario automatico del quaderno** (solo se hai fatto il passo 8; non usa l'abbonamento: niente IA). Ogni sera
alle 21:30 copia nel diario del quaderno le righe nuove di `Desktop\Vegapunk\cose-fatte.md`, una voce per giorno,
dopo averle passate da un filtro che toglie email, telefoni, IBAN, chiavi, indirizzi IP, targhe, codici e importi.
Il filtro è una rete di sicurezza, non una garanzia (per esempio non riconosce i nomi): in `cose-fatte.md` non
scrivere mai dati di altre persone, e il quaderno deve restare **privato**.
1. Prova del filtro su righe inventate, poi prova "a secco" (mostra cosa scriverebbe, senza scrivere niente):
   ```
   python "$env:USERPROFILE\Desktop\quaderno\strumenti\diario-automatico.py" --test-privacy
   python "$env:USERPROFILE\Desktop\quaderno\strumenti\diario-automatico.py" --prova
   ```
   **Devi vedere:** coppie di righe `PRIMA:` e `DOPO :`, con i dati sostituiti da `[email tolta]`, `[IBAN tolto]`
   e simili; poi una riga che comincia con `[PROVA]` e dice quante righe nuove scriverebbe.
2. L'attività serale (nella finestra normale di PowerShell, non serve l'amministratore):
   ```
   New-Item -ItemType Directory -Force "$env:USERPROFILE\.claude\strumenti" | Out-Null
   $py = (Get-Command python).Source
   $a = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument "--headless cmd /c set PYTHONIOENCODING=utf-8&& `"$py`" `"$env:USERPROFILE\Desktop\quaderno\strumenti\diario-automatico.py`" >> `"$env:USERPROFILE\.claude\strumenti\diario-automatico-uscita.log`" 2>&1"
   $t = New-ScheduledTaskTrigger -Daily -At '21:30'
   $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
   $p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
   Register-ScheduledTask 'Vegapunk Diario Automatico' -Action $a -Trigger $t -Settings $s -Principal $p
   ```
   **Devi vedere:** una tabellina con `Vegapunk Diario Automatico` e `Ready`. Se alle 21:30 il PC è spento,
   l'attività parte appena lo riaccendi e accedi. Cosa ha scritto lo trovi in
   `%USERPROFILE%\.claude\strumenti\diario-automatico.log`. La skill `buonanotte` usa lo stesso script per
   controllare che le cose fatte del giorno siano nel diario. Per toglierla:
   `Unregister-ScheduledTask 'Vegapunk Diario Automatico' -Confirm:$false`.

**App Claude per prima all'accensione** (solo se usi l'app Claude per Windows e la vuoi aperta appena accedi).
Windows avvia i programmi della cartella Esecuzione automatica qualche minuto dopo l'accesso; un'attività
pianificata "all'accesso" la apre subito, con priorità più alta. Nella finestra normale di PowerShell:
```
$a = New-ScheduledTaskAction -Execute "$env:LOCALAPPDATA\AnthropicClaude\claude.exe"
$t = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$s = New-ScheduledTaskSettingsSet -Priority 4 -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
$p = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
Register-ScheduledTask 'Vegapunk Claude Primo' -Action $a -Trigger $t -Settings $s -Principal $p
```
**Devi vedere:** una tabellina con `Vegapunk Claude Primo` e `Ready`. Se vedi "Accesso negato", ripeti in
PowerShell aperto come amministratore. Poi, perché non parta due volte: Gestione attività (Ctrl+Maiusc+Esc) >
**App di avvio** > tasto destro su **Claude** > **Disabilita**. Per tornare indietro:
`Unregister-ScheduledTask 'Vegapunk Claude Primo' -Confirm:$false` e riabilita Claude nelle App di avvio.

**Facoltativo: Agent Skills** (26 skill per programmare di Addy Osmani, licenza MIT:
https://github.com/addyosmani/agent-skills). Servono solo a `buggy`, che le usa secondo l'elenco nel suo file.
In PowerShell:
```
claude plugin marketplace add addyosmani/agent-skills
claude plugin install agent-skills@addy-agent-skills --scope user
```
**Devi vedere:** `Successfully installed plugin: agent-skills@addy-agent-skills`.
Poi blocca le 12 skill che a Vegapunk non servono o che partirebbero da sole in ogni chat (aggiunge solo
righe di blocco a `%USERPROFILE%\.claude\settings.json`, il resto resta com'è):
```
python -c "import json,os;p=os.path.expanduser('~/.claude/settings.json');d=json.load(open(p,encoding='utf-8')) if os.path.exists(p) else {};x=d.setdefault('permissions',{}).setdefault('deny',[]);[x.append(r) for r in ['Skill(agent-skills:%s)'%s for s in 'using-agent-skills context-engineering interview-me doubt-driven-development code-simplification accessibility-engineering api-and-interface-design browser-testing-with-devtools ci-cd-and-automation constraint-driven-development deprecation-and-migration observability-and-instrumentation'.split()] if r not in x];json.dump(d,open(p,'w',encoding='utf-8'),ensure_ascii=False,indent=2);print('bloccate',len(x))"
```
**Devi vedere:** `bloccate` seguito da un numero (almeno 12). Per togliere il pacchetto:
`claude plugin uninstall agent-skills@addy-agent-skills`.

## 11. Moduli
Ognuno ha il suo README con i passi: `moduli\server-casa\`, `moduli\alexa\`, `moduli\fitbit\GUIDA.md`,
`moduli\home-lab\`. Prima leggi [sicurezza.md](sicurezza.md).

## Se qualcosa non va
- **"python" non è riconosciuto:** Python non è nel PATH. Reinstallalo spuntando "Add python.exe to PATH".
- **"l'esecuzione di script è disabilitata":** usa la riga `Set-ExecutionPolicy -Scope Process Bypass -Force` nella stessa finestra.
- **Vegapunk non segue le regole:** controlla di averlo avviato **dentro** `Desktop\Vegapunk` (passo 9).
- Puoi sempre chiedere a Vegapunk: "controlla la mia installazione seguendo docs\installazione-passo-passo.md".
