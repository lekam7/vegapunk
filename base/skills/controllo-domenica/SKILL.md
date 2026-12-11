---
name: controllo-domenica
description: Controllo settimanale di memoria, quaderno, agenda, cose in sospeso e cartelle fatto dall'agente custode. Usala la domenica alla prima conversazione (se l'ultimo controllo è di almeno 6 giorni fa) o quando l'utente chiede un check generale o di fare ordine.
---

# Controllo della domenica

1. Leggi la data in `%USERPROFILE%\.claude\strumenti\ultimo-controllo-memoria.txt`. Se è di meno di 6 giorni fa e l'utente non l'ha chiesto, non fare nulla.
2. Avvia l'agente `custode` in background con il compito: controllare memoria, `MEMORY.md`, quaderno condiviso (`%USERPROFILE%\Desktop\quaderno`), agenda, `in-sospeso.md` (Vita, Officina e In attesa) e cartelle; SOLO proposte, non modificare nulla e non scrivere ancora la data; elenco breve "cosa non va → correzione proposta", solo le voci che vale la pena correggere. Ricordagli le regole fisse: niente `config.env` né file con chiavi, niente cartelle vietate (vedi `CLAUDE.md`).
3. Intanto mostra all'utente le voci di **Vita** e, essendo domenica, anche quelle di **Officina** e **In attesa** di `in-sospeso.md`.
4. Quando il custode risponde, mostra all'utente l'elenco in breve e chiedi quali voci approva.
5. Passa al custode SOLO le voci approvate. Ricordagli di scrivere la data di oggi in `ultimo-controllo-memoria.txt` e, se tocca il quaderno, di fare `git pull --rebase`, commit e push solo di quello.
6. Riporta all'utente in breve cosa è stato cambiato e cosa no.

Passo fisso per il custode (da includere nel compito del punto 2): per ogni scheda della memoria di Vegapunk cambiata nella settimana (data `modified` o righe con data recente), cercare lo stesso argomento nel quaderno (`profilo.md` e il file giusto in `progetti/`) e proporre di allineare le differenze (stati, date, cose superate). Le correzioni si applicano solo dopo l'ok dell'utente.

## Novità per migliorare Vegapunk
7. Insieme al custode, avvia in background l'agente `stratega` con il compito: (a) leggere in `%USERPROFILE%\.claude\cache\changelog.md` le novità di Claude Code uscite dopo la data di `ultimo-controllo-memoria.txt`; (b) cercare su YouTube video recenti (ultima settimana) su novità di Claude Code, risparmio di token, agenti e automazioni, scartando quelli già presenti in `%USERPROFILE%\Desktop\Vegapunk\wiki\fonti\`; (c) scegliere AL MASSIMO 3 video, solo da titolo e descrizione, e restituirne i link; (d) dire quali novità del changelog servono a Vegapunk o ai programmi dell'utente. SOLO proposte, non cambiare nulla.
8. Trascrivi i video scelti con la skill `trascrivi-video` (riassunto e wiki). Controlla ogni promessa dei video sul changelog o sulla guida ufficiale.
9. Mostra all'utente poche righe: cosa vale la pena provare, cosa è solo pubblicità. Non attivare nulla senza il suo ok.
