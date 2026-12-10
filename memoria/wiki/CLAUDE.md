# Wiki delle conoscenze di Calcifer

Schema "LLM Wiki" di Karpathy. Calcifer scrive e mantiene; l'utente la sfoglia, per esempio in Obsidian.

## Cartelle
- `fonti/`: materiale grezzo (trascrizioni YouTube, articoli). **Non si modifica mai.** Le trascrizioni arrivano qui da sole con `youtube\trascrivi.bat <link>`.
- `pagine/`: una pagina per argomento, scritta da Calcifer in italiano semplice, con collegamenti `[[nome-pagina]]`.
- `indice.md`: elenco di tutte le pagine, ognuna con una riga di riassunto (si parte da `indice.example.md`).

## Regole
1. Quando arriva una nuova fonte, **aggiorna le pagine esistenti** invece di crearne doppioni. Crea una pagina nuova solo per un argomento davvero nuovo. Poi aggiorna `indice.md`.
2. Ogni pagina finisce con una sezione **Fonti** che elenca i file di `fonti/` da cui viene (`[[nome-file-fonte]]`).
3. Se due fonti si contraddicono, **scrivilo nella pagina** (cosa dice l'una, cosa dice l'altra) invece di scegliere a caso. Se una cosa è stata verificata davvero (per esempio provata sul PC), scrivi "verificato il AAAA-MM-GG".
4. Su richiesta ("controlla la wiki"): cerca contraddizioni, pagine superate, doppioni, collegamenti `[[...]]` rotti e pagine assenti dall'indice; proponi le correzioni all'utente.
5. **Niente dati di lavoro né di persone**: niente pratiche di lavoro, dati di altre persone, colleghi, dati di salute. La wiki è solo per conoscenze generali (tutorial, tecniche, idee).
6. Nomi dei file delle pagine: minuscolo con trattini (es. `claude-code-agenti.md`). Titolo della pagina in italiano.
7. Le fonti in inglese si riassumono in italiano; i termini tecnici (nomi di funzioni, dispositivi, codice) restano come sono.

## Forma di una pagina
```
# Titolo
Riassunto in 2-3 righe.

## Cosa sapere
...
## Come lo usiamo noi
(collegamento ai progetti dell'utente)
## Collegamenti
[[altra-pagina]]
## Fonti
- [[nome-file-fonte]]
```
