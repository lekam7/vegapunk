# Modulo Alexa

Una skill Alexa **privata** che fa parlare Vegapunk dall'Echo:
"Alexa, chiedi al mio assistente che turno ho domani", "...di accendere le luci", "...di mettere le sveglie".

**Facoltativo.** Serve il modulo `../server-casa/` (un computer sempre acceso).

## Cosa fa
- **Risposte veloci** senza intelligenza artificiale: turni dall'agenda di Vegapunk (oggi, domani, stasera, un giorno
  della settimana, "il 12", giorni di riposo).
- **Sonno, battito e passi** solo se hai i dati del bracciale in un file (vedi "Dati del bracciale"). Senza quel file
  queste risposte sono spente e le domande vanno a Vegapunk.
- **Domande libere** a Vegapunk (`claude -p`) con il solo strumento di **lettura** e solo sulle cartelle di agenda
  (ed eventuale salute). Alexa aspetta al massimo circa 8 secondi: se Vegapunk non ha finito, dici
  "Alexa, chiedi al mio assistente la risposta".
- **Comandi di casa** con un elenco chiuso (luci, condizionatori) e un elenco di apparecchi **da non toccare mai**.
- **Sveglie**: legge i turni dei prossimi 7 giorni e mette promemoria Alexa secondo le tue regole.

## File
| File | A cosa serve |
|---|---|
| `alexa_vegapunk.py` | Il programma della skill (Flask + libreria ufficiale Amazon). Ascolta solo su `127.0.0.1`. |
| `casa_alexa.py` | Comandi di casa, elenco chiuso. Si prova anche da solo: `python casa_alexa.py "spegni la luce"`. |
| `modello-it.json` | Modello vocale italiano da incollare nella console Alexa (invocazione "mio assistente"). |
| `config.example.json` | Nome, percorsi, regole delle sveglie, condizionatori, apparecchi da non toccare. Si copia come `config.json`. |
| `alexa-config.example.json` | Lo skill_id della tua skill. Si copia come `alexa-config.json`, che **non** va mai pubblicato. |

## Requisiti
- Il server di casa con Windows, Python 3.12 e Claude Code.
- Un account **Amazon Developer** (gratuito) e un Echo collegato allo stesso account.
- **Tailscale** con la funzione **Funnel** (serve un indirizzo https pubblico per Amazon).
- Librerie in un ambiente Python a parte:
  ```
  python -m venv env
  env\Scripts\pip install ask-sdk-core flask-ask-sdk flask waitress
  ```
- Per i condizionatori: `clima.py` del pacchetto **termostato-turni** (libreria `connectlife`, GPL-3.0, non inclusa qui).
- Per le luci: un tuo script (vedi "Luci").

## Installazione passo passo
1. Su developer.amazon.com crea una skill **Custom**, lingua **Italiano**, "Provision your own" come backend.
2. In **Build > JSON Editor** incolla `modello-it.json`, poi **Save** e **Build**.
3. Copia lo skill_id (inizia con `amzn1.ask.skill.`) in `alexa-config.json` (da `alexa-config.example.json`).
4. Copia `config.example.json` come `config.json` e compila: nome, percorso dell'agenda, regole delle sveglie,
   condizionatori e l'elenco **da_non_toccare**. Quello che non usi lascialo vuoto.
5. Prova i comandi di casa senza Alexa: `python casa_alexa.py "accendi la tv"` deve rispondere che non la tocca.
6. Avvia la skill: `env\Scripts\python.exe alexa_vegapunk.py` (ascolta su `127.0.0.1:8790`).
7. Pubblica **solo** il percorso `/alexa` con Tailscale Funnel, per esempio:
   ```
   tailscale funnel --bg --set-path /alexa http://127.0.0.1:8790/alexa
   ```
   (controlla la sintassi con `tailscale funnel --help`: cambia fra le versioni).
8. Nella console Alexa, **Endpoint**: HTTPS, indirizzo `https://NOME-SERVER.TUA-RETE.ts.net/alexa`,
   certificato "My development endpoint has a certificate from a trusted certificate authority".
9. Scheda **Test**: attiva "Development" e prova "chiedi al mio assistente che turno ho domani".
10. Per le sveglie: nella console abilita il permesso **Reminders**, poi nell'app Alexa accetta il permesso della skill.
11. Avvio automatico con `../server-casa/crea-attivita.ps1` (PowerShell come amministratore, nella cartella di quello script), per esempio:
    ```
    Set-ExecutionPolicy -Scope Process Bypass -Force
    .\crea-attivita.ps1 -Nome 'Vegapunk Alexa' -Programma "$env:USERPROFILE\alexa\env\Scripts\python.exe" -Argomenti "`"$env:USERPROFILE\alexa\alexa_vegapunk.py`"" -AllAvvio
    ```

## Luci
`casa_alexa.py` non comanda le lampadine da solo: lancia un tuo script indicato in `casa.luci.script` così:
`python <script> <argomenti_prima...> accendi|spegni|luminosita [N]`. Lo script deve finire con codice 0 e stampare `ok`.

## Condizionatori
Usa `clima.py` del pacchetto termostato-turni (`casa.clima_modulo`), che deve avere le funzioni `carica()` e `salva(api)`.
Gli `id` dei condizionatori si trovano con quel programma. Il modo "caldo" (`modo_caldo`) dipende dal modello.

## Dati del bracciale (facoltativo)
Se in `config.json` indichi in `salute` un file JSON che un tuo programma aggiorna, la skill risponde anche su sonno,
battito e passi. Formato letto:
```json
{"oggi": {"sonno": {"dormito_min": 430, "inizio": "23:40", "fine": "06:50"}, "punteggio_sonno": 78, "prontezza": 70,
          "steps": 5400, "resting_hr": 60, "hr_avg": 72, "hr_min": 55, "hr_max": 130, "hrv_ms": 40},
 "base": {"battito_riposo": 61}}
```
Questo pacchetto **non** include il programma che crea il file: vedi `../fitbit/GUIDA.md` per collegare Vegapunk al bracciale.
Pensa bene prima di farlo: sono dati di salute, e chiunque in stanza può chiederli ad Alexa.

## Sicurezza: leggi prima di attivare
- **Tailscale Funnel rende pubblico un indirizzo su internet.** Pubblica **solo** `/alexa`, mai altre pagine del server.
  Funnel è ancora in **beta**: può cambiare o avere problemi.
- La libreria ufficiale di Amazon controlla **firma e data** di ogni richiesta, e il programma accetta solo il **tuo skill_id**:
  le richieste false vengono rifiutate. Non togliere questi controlli.
- Il programma ascolta solo su `127.0.0.1`: dalla rete di casa non si raggiunge direttamente.
- **Chiunque sia nella stanza può parlare ad Alexa**: ospiti, bambini, la TV. Non mettere nell'agenda o nei dati letti
  da Vegapunk cose che non diresti ad alta voce, e metti in `da_non_toccare` gli apparecchi critici (presa del PC, caldaia...).
- Vegapunk qui ha solo lo strumento di **lettura** (`--allowedTools Read`) e solo sulle cartelle indicate: non dargli altro.
- `alexa-config.json`, `config.json` e i registri (`alexa.log`, `alexa-casa.log`) restano solo sul server.

## Limiti noti
- **Una sola risposta in sospeso per tutti**: se due persone fanno domande lunghe una dopo l'altra, "la risposta"
  restituisce l'ultima. Va bene per una persona sola.
- Solo italiano. Turni riconosciuti dai titoli dell'agenda che iniziano con "Turno HH:MM" o "Riposo".
- "Domenica" detto di domenica vale oggi, non la prossima.
- Le sveglie si aggiornano solo quando lo chiedi ("Alexa, chiedi al mio assistente di mettere le sveglie"), di solito una volta a settimana.
- I condizionatori usano una libreria non ufficiale: può smettere di funzionare se il produttore cambia il servizio.
