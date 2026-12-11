# Vegapunk · il tuo second brain con l'IA, in italiano

<p align="center"><img src="docs/marchio/copertina.png" alt="Vegapunk, second brain in italiano: un assistente, cinque aiutanti" width="720"></p>

**Un assistente, cinque aiutanti.** Un secondo cervello per Claude Code con memoria, agenda e aiutanti già
pronti: niente prompt da riscrivere ogni volta, meno token sprecati, e lo modifichi come vuoi.
Sito e video: https://lekam7.github.io/vegapunk/

## Cos'è
Vegapunk è un **assistente personale in italiano** costruito sopra **Claude Code** (il programma di Anthropic
che fa lavorare Claude sul tuo computer). Non è un programma nuovo da installare: è un insieme di **regole,
agenti e comandi pronti** che trasformano Claude Code in un aiutante che ricorda le cose, tiene una lista dei
lavori aperti, mostra l'agenda sul desktop e, se vuoi, comanda alcune cose di casa.

Esempio di una conversazione (dati inventati):
```
Tu:       buongiorno
Vegapunk: Vita: rinnovo assicurazione entro venerdì; prenotare la revisione della bici (ferma da 14 giorni:
          faccio, rimando o chiudo?). Lo stratega ha un'idea da approvare: unire due promemoria doppi.
```

## Per chi è
Per chi **non programma**, usa (o vuole usare) Claude Code in italiano e vuole un assistente ordinato, prudente
e sempre uguale da una sessione all'altra. Tutto si fa copiando file e incollando comandi: questa guida dice
ogni volta cosa incollare e cosa si deve vedere.

## Requisiti
**Per la base (obbligatori):**
- **Windows 10 o 11** (le attività pianificate e gli script sono per Windows).
- **Python 3.12** da python.org (durante l'installazione spunta "Add python.exe to PATH").
- **Git** (`winget install --id Git.Git -e`).
- Un **abbonamento che comprende Claude Code** e Claude Code installato.

**Per i moduli (facoltativi):**
- **Server di casa:** un mini PC con Windows sempre acceso.
- **Termostato e sensori:** un account sviluppatore **Tuya IoT** (platform.tuya.com).
- **Alexa:** un account **Amazon Developer** (gratuito) e un Echo.
- **Tailscale** (rete privata; per Alexa serve la funzione Funnel).
- **Scheda video NVIDIA**, solo per trascrivere i video più in fretta con Whisper (senza funziona lo stesso, ma molto più lentamente).
- **Agent Skills** di Addy Osmani (gratuite, MIT): 26 skill per programmare che `buggy` usa solo quando servono; installazione e blocco di quelle inutili in `docs/installazione-passo-passo.md`.

## Costi possibili
- Vegapunk è gratuito. **Claude Code no:** serve un abbonamento Anthropic a pagamento (prezzi su claude.com/pricing).
- **Tuya IoT Core:** la prova è gratuita ma **scade dopo circa un mese** e va rinnovata a mano; Tuya può cambiare le condizioni.
- Amazon Developer e Tailscale hanno piani gratuiti per l'uso personale (controlla sui loro siti: possono cambiare).
- Il mini PC sempre acceso consuma corrente.

## Cosa c'è dentro
```
vegapunk/
  README.md                 questa pagina
  LICENSE                   licenza MIT
  .gitignore                file che non devono mai finire su GitHub
  Installa Vegapunk.bat     installazione con doppio clic (avvia installa.ps1)
  installa.ps1              l'installazione guidata, in italiano
  base/                     il cuore di Vegapunk
    CLAUDE.example.md         le regole (da compilare con il tuo nome)
    agents/                   5 agenti: buggy, organizzatore, stratega, custode, investimenti
    skills/                   4 comandi pronti: buonanotte, controllo-domenica, salva-quaderno, trascrivi-video
    in-sospeso.example.md     esempio della lista dei lavori aperti (Vita, Officina, In attesa)
    cose-fatte.example.md     esempio dell'elenco delle cose chiuse
    agenda/                   widget dell'agenda sul desktop + agenda d'esempio
    stratega-giorno/          ricerca giornaliera di miglioramenti (facoltativa)
  memoria/
    quaderno/                 quaderno condiviso con Claude in chat (da tenere in un repository PRIVATO)
    wiki/                     wiki delle conoscenze (cartelle fonti/ e pagine/ vuote)
    youtube/                  trascrizione dei video YouTube nella wiki
  moduli/                   facoltativi, ognuno con il suo README
    server-casa/              mini PC sempre acceso, sentinella, attività pianificate
    alexa/                    skill Alexa privata che parla con Vegapunk
    fitbit/                   guida per leggere i dati del bracciale (nessun codice)
    home-lab/                 pagina d'esempio della casa con dati finti
  docs/
    installazione-passo-passo.md
    sicurezza.md
```

## Dove vanno le cose dopo l'installazione
| Dal pacchetto | Sul tuo PC |
|---|---|
| `base\CLAUDE.example.md` | `%USERPROFILE%\Desktop\Vegapunk\CLAUDE.md` |
| `base\agents\*.md` | `%USERPROFILE%\Desktop\Vegapunk\.claude\agents\` |
| `base\skills\*` | `%USERPROFILE%\.claude\skills\` |
| `base\agenda\` | `%USERPROFILE%\Desktop\Vegapunk\agenda\` |
| `base\in-sospeso.example.md`, `base\cose-fatte.example.md` | `%USERPROFILE%\Desktop\Vegapunk\` |
| `base\stratega-giorno\` | `%USERPROFILE%\Desktop\Vegapunk\stratega-giorno\` |
| `memoria\wiki\` e `memoria\youtube\` | `%USERPROFILE%\Desktop\Vegapunk\wiki\` e `...\Vegapunk\youtube\` |
| `memoria\quaderno\` | un tuo repository GitHub **privato**, scaricato in `%USERPROFILE%\Desktop\quaderno\` |

`%USERPROFILE%` è la tua cartella utente di Windows (quella con il tuo nome, che contiene Desktop e Download).
**Importante:** `youtube\` e `wiki\` devono stare **una accanto all'altra** nella stessa cartella:
`trascrivi.py` salva i testi in `..\wiki\fonti\`.

## Installazione
**La strada facile (doppio clic):**
1. premi il pulsante verde **Code** > **Download ZIP** in cima a questa pagina;
2. tasto destro sullo ZIP scaricato > **Estrai tutto**;
3. nella cartella estratta fai **doppio clic su "Installa Vegapunk"** e rispondi alle domande della finestra.

La finestra controlla i programmi necessari (e chiede prima di installare Python o Git), copia i file, scrive il
tuo nome nelle regole, fa le prove "a secco" e crea sul desktop l'icona **"Vegapunk"**. Non sovrascrive cartelle
che hai già, non crea attività pianificate e non chiede permessi da amministratore.

**La strada manuale:** la guida completa, con ogni comando e cosa devi vedere, è in
**[docs/installazione-passo-passo.md](docs/installazione-passo-passo.md)**. In breve:
1. scarichi lo ZIP e lo estrai;
2. copi i file nelle cartelle della tabella qui sopra;
3. togli ".example" dai file di esempio;
4. scrivi il tuo nome e le tue cartelle vietate nelle regole;
5. fai le prove "a secco" (non toccano niente);
6. crei le attività pianificate che ti servono;
7. apri Claude Code nella cartella `Vegapunk` e saluti.

I moduli si installano dopo, ognuno con il suo README.

## Sicurezza
Leggi **[docs/sicurezza.md](docs/sicurezza.md)** prima di installare i moduli. In breve: chiavi e token mai su
GitHub, il quaderno resta privato, con Tailscale Funnel pubblichi solo `/alexa`, chiunque in stanza può parlare
ad Alexa, niente dati di lavoro o di salute nella wiki.

## Limiti noti
- **Solo Windows.** Su macOS o Linux le regole e gli agenti funzionano, ma script e attività pianificate no.
- **Turni:** il tipo di turno si capisce solo dall'orario di inizio (le sveglie di Alexa usano regole tipo
  "turno prima delle 12"). Il programma del termostato è un progetto a parte (vedi sotto) ed è provato solo con
  il termostato **BEOK W506**.
- **Alexa:** una sola risposta "in sospeso" per tutti: va bene per una persona sola. "Domenica" detto di
  domenica vale oggi, non la prossima.
- **Librerie non ufficiali:** `tinytuya` (Tuya) e `connectlife` (condizionatori Hisense) non sono dei produttori:
  possono smettere di funzionare senza preavviso.
- **Whisper senza scheda NVIDIA** funziona, ma un video lungo può richiedere molto tempo.
- Tutti i testi, le regole e i comandi sono **in italiano**.

## Progetto fratello: termostato-turni
Un programma che scrive sul termostato Tuya il programma della settimana secondo i tuoi turni di lavoro, con
condizionatori facoltativi: https://github.com/lekam7/termostato-turni (licenza GPL-3.0).

## Contribuire
Segnalazioni e proposte sono benvenute nelle Issues. Prima di allegare registri o configurazioni, togli nomi,
chiavi, indirizzi e dati personali.

## Sostieni il progetto
Se Vegapunk ti è utile, potrai sostenerlo con **GitHub Sponsors**: il pulsante "Sponsor" comparirà in cima a questa
pagina appena sarà attivo.
<!-- SEGNAPOSTO: aggiungere .github/FUNDING.yml e il link a GitHub Sponsors dopo l'approvazione. -->

## Licenza
MIT (vedi [LICENSE](LICENSE)). Il server MCP per Fitbit citato nella guida è di terzi (licenza MIT) e non è incluso.

## Il nome
È un omaggio al Dr. Vegapunk di One Piece, il genio diviso in più personalità: qui un assistente con cinque
aiutanti. Progetto indipendente, non affiliato a One Piece, ai suoi autori o editori, né ad Anthropic.

---

## English summary
**Vegapunk** is a personal assistant for **Claude Code**, written entirely in **Italian**: a set of rules
(`CLAUDE.md`), five sub-agents, four skills, a desktop agenda widget, a shared notebook with Claude chat and a
YouTube-to-wiki transcriber. Optional modules add a home server (Windows mini PC with a watchdog), a private
Alexa skill, a Fitbit guide and a demo home dashboard.
**Requirements:** Windows 10/11, Python 3.12, Git and a paid plan that includes Claude Code; the modules may need
Tuya IoT, Amazon Developer, Tailscale and an NVIDIA GPU (optional, for Whisper).
**Install:** download the ZIP, extract it and double-click `Installa Vegapunk.bat` (guided setup in Italian).
**License:** MIT. **Warning:** never commit your keys, tokens or personal files (see `.gitignore`), keep the
notebook repository private, and expose only `/alexa` through Tailscale Funnel.
