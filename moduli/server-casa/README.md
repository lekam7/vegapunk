# Modulo "server di casa"

Un mini PC sempre acceso che fa girare le automazioni di casa al posto del PC principale,
così il PC principale può restare spento o in standby di notte.

**Facoltativo.** Calcifer funziona anche senza questo modulo.

## Requisiti
- Un mini PC con **Windows 10 o 11** (le attività pianificate si creano con PowerShell: il modulo funziona **solo su Windows**).
- Python 3.12 installato "per tutti gli utenti" (di solito in `C:\Program Files\Python312\`).
- Claude Code installato sul mini PC, se vuoi che Calcifer lavori anche lì.
- Facoltativi: libreria `tinytuya` e un account Tuya IoT (per il controllo del termostato), il pacchetto
  **termostato-turni** (programma della caldaia dai turni), il **Lab** (pagina della casa, vedi `../home-lab/`).

## File
| File | A cosa serve |
|---|---|
| `setup-minipc.ps1` | Prima configurazione: rete privata, SSH solo dalla rete di casa con la tua chiave, desktop remoto, mai in sospensione. |
| `config-server.ps1` | Rende il mini PC un "server": niente sospensione, orologio preciso, aggiornamenti solo di notte, rete sempre attiva, nome a scelta. |
| `crea-attivita.ps1` | Crea le attività pianificate. Non contiene nessun nome utente: usa quello di chi lo lancia. |
| `sentinella-casa.py` | Ogni 15 minuti controlla che le automazioni funzionino e scrive gli avvisi per Calcifer. Solo controlli, non cambia nulla. |
| `config.example.json` | Impostazioni della sentinella (stanze, soglie, percorsi). Si copia come `config.json`. |
| `calcifer-remoto.ps1` | **Facoltativo**: Calcifer del server raggiungibile dall'app Claude. Leggi l'avvertenza più sotto. |

## Installazione passo passo
1. **Sul mini PC**, apri PowerShell come amministratore e lancia (la chiave è il file `.pub` del PC da cui ti colleghi):
   ```
   powershell -ExecutionPolicy Bypass -File setup-minipc.ps1 -ChiavePubblica "C:\percorso\id_ed25519.pub"
   ```
   Alla fine vedi nome, indirizzo e utente del mini PC.
2. **Dal tuo PC** controlla l'accesso: `ssh UTENTE@INDIRIZZO` (deve entrare senza chiedere la password).
   Comodo: in `%USERPROFILE%\.ssh\config` aggiungi un nome breve, per esempio:
   ```
   Host mio-server
     HostName INDIRIZZO
     User UTENTE
   ```
3. Sul mini PC, come amministratore: `powershell -ExecutionPolicy Bypass -File config-server.ps1 -NomeServer mio-server`
   e poi riavvia.
4. Copia la cartella del modulo sul mini PC (per esempio in `%USERPROFILE%\server-casa\`), copia
   `config.example.json` come `config.json` e cambia i valori. Quello che non usi lascialo vuoto: quel controllo viene saltato.
5. **Prova a secco** (stampa i problemi e non scrive niente):
   ```
   python sentinella-casa.py --prova
   ```
6. Crea l'attività della sentinella ogni 15 minuti (come amministratore; prima con `-Prova` per vedere cosa farebbe).
   La prima riga permette di lanciare gli script solo in questa finestra:
   ```
   Set-ExecutionPolicy -Scope Process Bypass -Force
   .\crea-attivita.ps1 -Nome 'Calcifer Sentinella Casa' -Programma 'C:\Program Files\Python312\pythonw.exe' -Argomenti "`"$env:USERPROFILE\server-casa\sentinella-casa.py`"" -OgniMinuti 15 -Prova
   ```
   Se va bene, ripeti il comando senza `-Prova`.

**Consiglio:** quando copi script complicati sul server, copiali come file con `scp` e lanciali con
`ssh mio-server "powershell -File ..."`: scrivere comandi lunghi direttamente dentro `ssh` spesso si rompe per le virgolette.

## Sentinella: cosa controlla
Ogni controllo parte solo se è configurato in `config.json` e se i file che gli servono esistono.
1. **Dati del Lab aggiornati** (se c'è il Lab): `lab.dati` punta a un `dati.json` aggiornato da un tuo raccoglitore.
2. **Termostato in automatico** (Tuya): servono `termostato.id` e il file delle chiavi `tinytuya.json`
   (campi `apiRegion`, `apiKey`, `apiSecret`, `apiDeviceID`). I nomi dei modi (`auto`, `temporary`) sono quelli
   di un termostato BEOK: con altri modelli controlla i valori e cambiali in config.
   Se la prova gratuita di Tuya IoT Core è scaduta, la sentinella mostra il messaggio di Tuya: va rinnovata su platform.tuya.com.
3. **Caldaia che non scalda**: il termostato chiede caldo da 45 minuti ma la media dei sensori scelti non sale di 0,2 °C.
4. **Attività finite con errore** nelle ultime 24 ore, fra quelle che iniziano con `prefisso_attivita`.
5. **Righe "ERRORE" di oggi** nei registri elencati in `registri`.
6. **Programma della caldaia aggiornato** (se usi il pacchetto termostato-turni).
7. **Stanze troppo fredde**: per ogni stanza un sensore del Lab e una temperatura minima.

Gli avvisi vanno nel file `avvisi` (Calcifer lo legge al primo messaggio) e in `sentinella.log`.

### Formato di `dati.json` del Lab (se lo produci tu)
```json
{
  "aggiornato": "2027-01-15T10:30:00",
  "apparecchi": [
    {"id": "termo-camera", "nome": "Termometro camera", "stanza": "Camera", "temperatura": 19.4},
    {"id": "clima-soggiorno", "nome": "Condizionatore", "stanza": "Soggiorno", "acceso": true, "lavora": true}
  ]
}
```

## Calcifer remoto (facoltativo): avvertenza
`calcifer-remoto.ps1` tiene acceso Calcifer sul server e lo rende raggiungibile dall'app Claude (Remote Control).
Chi entra nel tuo account Claude può dare ordini a Calcifer sul server. Usalo solo se:
- il tuo account ha l'accesso in due passaggi;
- sul server Calcifer ha regole prudenti e **non** ci sono dati di lavoro, di salute o chiavi che non servono;
- sai come fermarlo (disattiva l'attività "Calcifer Remoto").

## Sicurezza
- `config.json`, `tinytuya.json`, la cartella `tuya\`, i file `*.log`, `*-stato.json` e `avvisi*.json` restano **solo sul tuo server**:
  sono già nel file `.gitignore` principale.
- L'accesso SSH è aperto solo alla rete di casa (`LocalSubnet`). Lo script installa la tua chiave ma non spegne
  l'accesso con password: se vuoi solo la chiave, in `C:\ProgramData\ssh\sshd_config` metti `PasswordAuthentication no`
  e riavvia il servizio `sshd` (prima controlla che l'accesso con la chiave funzioni).
- Le attività usano l'accesso S4U: girano anche senza nessuno collegato, senza salvare la password.
